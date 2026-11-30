"""ONNX export of free-running synthesis.

    python -m tiny_voca.export --checkpoint inference.pt --output tiny-voca.onnx

The exported graph speaks one utterance: phoneme ids and stress in, waveform
out. Text is turned into ids outside the graph (``tiny_voca.text.phonemize``).

``Exportable`` computes the same audio as ``TinyVoca.synthesize`` for a single
utterance, written with operations ONNX has: the short-time Fourier transforms
of the source-filter head become real convolutions with fixed kernels, the
complex filter responses are kept as separate real and imaginary parts, and
the frame expansion uses a comparison instead of a sorted search.

Inputs
    tokens       int64 [1, N]   phoneme ids, with the edge tokens
    stress       int64 [1, N]
    voice        int64 [1]      index into ``voices`` in the metadata
    speed        float32 [1]    1.0 = as predicted, larger is faster
    pitch_shift  float32 [1]    added to log F0 (0.058 is about a semitone)
    pitch_range  float32 [1]    scales pitch movement around the mean
Outputs
    audio        float32 [1, samples]
    durations    int64 [1, N]   frames per token (``hop`` samples each)

With ``--rise-inputs`` (28 Nov 2026, the 2.0 demo) the graph takes two more
inputs, after ``noise`` when there is one, and gives five more outputs, so that
the European Portuguese question rise and the reinforcement of a whispered
question ending (``TinyVoca.question_rise`` and ``_boost_lost_rise``) can be
computed outside the graph exactly as ``TinyVoca.synthesize`` computes them:
    pitch_offset float32 [1, K]  added to the oscillator's log F0, frame by frame
                                 (K frames or fewer; missing frames are 0)
    voice_boost  float32 [1, K]  dB more harmonic over noise, frame by frame
    pitch        float32 [1, F]  predicted log F0 (what the decoder sees)
    voicing      float32 [1, F]  predicted voicing (> 0 is voiced)
    energy       float32 [1, F]  predicted normalized log energy
    voice_ratio  float32 [1, F]  ``SourceFilter.voice_ratio`` of the frames
    f0           float32 [1, F]  the oscillator's F0 in Hz, offset included
"""

import argparse
import json
import math
from pathlib import Path

import torch
from torch import nn
import torch.nn.functional as F

from . import model as tm
from .infer import load_model, match_frontend
from .text import SYMBOLS, frontend_fingerprint, frontend_identity

INPUTS = ("tokens", "stress", "voice", "speed", "pitch_shift", "pitch_range")
OUTPUTS = ("audio", "durations")
RISE_INPUTS = ("pitch_offset", "voice_boost")
RISE_OUTPUTS = ("pitch", "voicing", "energy", "voice_ratio", "f0")


def _cepstrum_matrices(positions, fft):
    """Real and imaginary parts of rfft for unit coefficients at ``positions``."""
    buffer = torch.zeros(len(positions), fft, dtype=torch.float64)
    buffer[torch.arange(len(positions)), torch.tensor(positions)] = 1
    spectrum = torch.fft.rfft(buffer, dim=-1)
    return spectrum.real.float(), spectrum.imag.float()


def _analysis_kernels(window):
    """Convolution kernels [bins, 1, fft] giving the real and imaginary STFT."""
    fft = len(window)
    spectrum = torch.fft.rfft(torch.eye(fft, dtype=torch.float64) * window.double(), dim=-1)
    return spectrum.real.T[:, None].float().contiguous(), spectrum.imag.T[:, None].float().contiguous()


def _synthesis_kernel(window):
    """Transposed-convolution kernel [2 * bins, 1, fft]: windowed inverse rfft
    of the real parts (first half of the channels) and imaginary parts."""
    fft = len(window)
    bins = fft // 2 + 1
    unit = torch.eye(bins, dtype=torch.complex128)
    real = torch.fft.irfft(unit, n=fft, dim=-1)
    imaginary = torch.fft.irfft(unit * 1j, n=fft, dim=-1)
    return (torch.cat((real, imaginary)) * window.double())[:, None].float().contiguous()


class Exportable(nn.Module):
    """Single-utterance synthesis in ONNX-friendly operations."""

    def __init__(self, model, external_noise=False, rise_inputs=False):
        super().__init__()
        self.model = model
        self.external_noise = external_noise
        self.rise_inputs = rise_inputs
        c = model.config
        v = model.vocoder
        causal = list(range(c.cep_causal))
        anti = [c.synth_fft - 1 - i for i in range(c.cep_anti)]
        for name, (real, imaginary) in (("harmonic", _cepstrum_matrices(causal + anti, c.synth_fft)),
                                        ("noise", _cepstrum_matrices(list(range(c.noise_cep)), c.noise_fft))):
            self.register_buffer(f"{name}_real", real, persistent=False)
            self.register_buffer(f"{name}_imaginary", imaginary, persistent=False)
        for name, window in (("synth", v.synth_window), ("noise", v.noise_window)):
            real, imaginary = _analysis_kernels(window)
            self.register_buffer(f"{name}_analysis_real", real, persistent=False)
            self.register_buffer(f"{name}_analysis_imaginary", imaginary, persistent=False)
            self.register_buffer(f"{name}_synthesis", _synthesis_kernel(window), persistent=False)
            self.register_buffer(f"{name}_envelope", (window.double() ** 2).float()[None, None].contiguous(), persistent=False)
        self.register_buffer("ramp", torch.arange(c.hop, dtype=torch.float32) / c.hop, persistent=False)
        self.phase_steps = 1 << 24
        # the optional wave heads (TinyVoca.attach_wave_head), with their STFT as convolutions. 2.1: one head per voice, kept
        # as a bank (each weight stacked over the heads) from which the voice input picks its own, so that an utterance
        # runs one head, never all of them.
        heads = list(model.wave_heads)
        self.wave_head_ids = [c.speakers.index(s) for s in model.wave_head_speakers]
        if heads:
            head = heads[0]
            if any((h.fft, h.hop, h.bins) != (head.fft, head.hop, head.bins) or set(h.state_dict()) != set(head.state_dict())
                   or any(h.state_dict()[k].shape != v.shape for k, v in head.state_dict().items()) for h in heads):
                raise ValueError("the wave heads of a bank must have the same shape")
            real, imaginary = _analysis_kernels(head.window)
            self.register_buffer("head_analysis_real", real, persistent=False)
            self.register_buffer("head_analysis_imaginary", imaginary, persistent=False)
            self.register_buffer("head_synthesis", _synthesis_kernel(head.window), persistent=False)
            self.register_buffer("head_envelope", (head.window.double() ** 2).float()[None, None].contiguous(), persistent=False)
            self.register_buffer("head_voices", torch.tensor(self.wave_head_ids), persistent=False)
            slot = [-1] * len(c.speakers)
            for k, voices in enumerate(model.wave_head_voices):
                for v in voices:
                    slot[c.speakers.index(v)] = k
            self.register_buffer("head_slot", torch.tensor(slot), persistent=False)
            self.head_names = list(head.state_dict())
            for name in self.head_names:
                self.register_buffer("bank_" + name.replace(".", "_"), torch.stack([h.state_dict()[name].detach().float() for h in heads]),
                                     persistent=False)
            self.head_blocks, self.head_channels = len(head.blocks), head.norm.normalized_shape[0]
            self.head_kernel = head.blocks[0].dw.kernel_size[0]

    def _filter(self, source, real, imaginary, name, fft, hop):
        """Multiply the STFT of ``source`` [1, samples] by a response given as
        real and imaginary parts [1, frames, bins], and resynthesize."""
        samples = source.shape[1]
        padded = F.pad(source[:, None], (fft // 2, fft))
        s_real = F.conv1d(padded, getattr(self, f"{name}_analysis_real"), stride=hop)
        s_imaginary = F.conv1d(padded, getattr(self, f"{name}_analysis_imaginary"), stride=hop)
        real, imaginary = real.transpose(1, 2), imaginary.transpose(1, 2)
        product = torch.cat((s_real * real - s_imaginary * imaginary, s_real * imaginary + s_imaginary * real), dim=1)
        wave = F.conv_transpose1d(product, getattr(self, f"{name}_synthesis"), stride=hop)
        envelope = F.conv_transpose1d(torch.ones_like(s_real[:, :1]), getattr(self, f"{name}_envelope"), stride=hop)
        return (wave / envelope)[:, 0, fft // 2:fft // 2 + samples]

    @staticmethod
    def _response(cepstrum, real, imaginary):
        magnitude = torch.exp((cepstrum @ real).clamp(-14, 6))
        angle = cepstrum @ imaginary
        return magnitude * torch.cos(angle), magnitude * torch.sin(angle)

    def _pulses(self, f0):
        """``pulse_train`` for one utterance, without 64-bit floats (the web
        runtime has none). The phase is summed inside each frame in float32,
        where it stays below a few cycles, and across frames as 24-bit integer
        fractions of a cycle, which wrap exactly however long the utterance is."""
        c = self.model.config
        knots = torch.log(f0.clamp_min(1.0))
        knots = torch.cat((knots, knots[:, -1:]), dim=1)
        low, high = knots[:, :-1, None], knots[:, 1:, None]
        frequency = torch.exp(low * (1 - self.ramp) + high * self.ramp)
        within = torch.cumsum(frequency / c.sample_rate, dim=2)
        whole_frame = within[:, :, -1]
        steps = torch.round((whole_frame - torch.floor(whole_frame)) * self.phase_steps).long()
        start = torch.remainder(torch.cumsum(steps, dim=1) - steps, self.phase_steps).to(within.dtype) / self.phase_steps
        cycles = within + start[:, :, None]
        theta = (2 * math.pi * (cycles - torch.floor(cycles))).reshape(1, -1)
        frequency = frequency.reshape(1, -1)
        harmonics = (c.harmonic_limit * c.sample_rate / frequency).clamp_min(1.0)
        whole = torch.floor(harmonics)
        denominator = 2 * torch.sin(theta / 2)
        tiny = denominator.abs() < 1e-6
        core = torch.where(tiny, whole, torch.sin((whole + 0.5) * theta) / torch.where(tiny, torch.ones_like(denominator), denominator) - 0.5)
        wave = core + (harmonics - whole) * torch.cos((whole + 1) * theta)
        return wave * torch.sqrt(2.0 / harmonics)

    def _vocoder(self, hidden, f0, total, noise, boost=None):
        c = self.model.config
        v = self.model.vocoder
        last = total - 1
        # Harmonic branch.
        h = v.harmonic(hidden)
        split = c.cep_causal + c.cep_anti
        steps = v.harmonic_steps
        sub = torch.minimum(torch.arange(steps * total + 3, device=hidden.device), steps * total - 1)
        here = torch.div(sub, steps, rounding_mode="floor")
        following = torch.minimum(torch.div(sub + 1, steps, rounding_mode="floor"), last)
        envelope = 0.5 * (h[..., :split].index_select(1, here) + h[..., :split].index_select(1, following))
        envelope = envelope * torch.cat((v.causal_lifter, v.anti_lifter))
        gain = h[..., split:].flatten(1).index_select(1, sub)[..., None]
        envelope = torch.cat((envelope[..., :1] + gain, envelope[..., 1:]), dim=-1)
        if boost is not None:   # as SourceFilter(voice_boost=): half up in the harmonic gain, half down in the noise
            lift = 0.5 * math.log(10) / 20 * boost[..., None]
            envelope = torch.cat((envelope[..., :1] + lift.index_select(1, here), envelope[..., 1:]), dim=-1)
        harmonic_real, harmonic_imaginary = self._response(envelope, self.harmonic_real, self.harmonic_imaginary)
        # Noise branch.
        n = v.noise(hidden)
        steps = v.noise_steps
        sub = torch.minimum(torch.arange(steps * total + 3, device=hidden.device), steps * total - 1)
        shape = n[..., :c.noise_cep].index_select(1, torch.div(sub, steps, rounding_mode="floor")) * v.noise_lifter
        gain = n[..., c.noise_cep:].flatten(1).index_select(1, sub)[..., None]
        shape = torch.cat((shape[..., :1] + gain, shape[..., 1:]), dim=-1)
        if boost is not None:
            shape = torch.cat((shape[..., :1] - lift.index_select(1, torch.div(sub, steps, rounding_mode="floor")), shape[..., 1:]), dim=-1)
        noise_real, noise_imaginary = self._response(shape, self.noise_real, self.noise_imaginary)
        pulses = self._pulses(f0)
        if noise is None:
            noise = torch.randn_like(pulses)
        else:
            noise = noise.index_select(1, torch.arange(c.hop * total, device=hidden.device))
        return (self._filter(pulses, harmonic_real, harmonic_imaginary, "synth", c.synth_fft, c.synth_hop)
                + self._filter(noise, noise_real, noise_imaginary, "noise", c.noise_fft, c.noise_hop))

    def _wave_head(self, audio, acoustic, voice):
        """WaveHead.forward for one utterance (torch.stft and istft with center=True as convolutions), on the
        voices that have it; the others get ``audio`` unchanged (plus exactly zero)."""
        if not self.wave_head_ids:
            return audio
        head = self.model.wave_head
        fft, hop = head.fft, head.hop
        slot = self.head_slot.index_select(0, voice).clamp_min(0)
        samples = audio.shape[1]
        padded = F.pad(audio[:, None], (fft // 2, fft // 2))
        s_real = F.conv1d(padded, self.head_analysis_real, stride=hop)          # [1, bins, frames + 1]
        s_imaginary = F.conv1d(padded, self.head_analysis_imaginary, stride=hop)
        magnitude = torch.sqrt(s_real * s_real + s_imaginary * s_imaginary)
        a = acoustic.transpose(1, 2)
        a = torch.cat((a, a[..., -1:]), dim=-1)
        gain, rotation, real, imaginary = self._bank_correction(magnitude, a, slot, head.bins)
        energy = torch.sqrt((magnitude * magnitude).mean(1, keepdim=True) + 1e-8)
        g = torch.exp(gain.clamp(-6.0, 3.0))
        cos, sin = g * torch.cos(rotation), g * torch.sin(rotation)
        product = torch.cat((s_real * cos - s_imaginary * sin + real * energy, s_real * sin + s_imaginary * cos + imaginary * energy), dim=1)
        wave = F.conv_transpose1d(product, self.head_synthesis, stride=hop)
        envelope = F.conv_transpose1d(torch.ones_like(s_real[:, :1]), self.head_envelope, stride=hop)
        refined = (wave / envelope)[:, 0, fft // 2:fft // 2 + samples]
        selected = (voice[:, None] == self.head_voices[None]).any(1).to(audio.dtype)[:, None]
        return audio + selected * (refined - audio)

    def _bank_correction(self, magnitude, acoustic, slot, bins):
        """WaveHead.correction with the weights of the head in ``slot`` (one utterance, every frame audible)."""
        def w(name):
            return getattr(self, "bank_" + name.replace(".", "_")).index_select(0, slot)[0]
        ch = self.head_channels
        h = F.conv1d(torch.cat((torch.log(magnitude + 1e-4) / 4, acoustic), dim=1), w("input.weight"), w("input.bias"))
        h = F.layer_norm(h.transpose(1, 2), (ch,), w("input_norm.weight"), w("input_norm.bias")).transpose(1, 2)
        for i in range(self.head_blocks):
            b = f"blocks.{i}."
            y = F.conv1d(h, w(b + "dw.weight"), w(b + "dw.bias"), padding=self.head_kernel // 2, groups=ch).transpose(1, 2)
            y = F.layer_norm(y, (ch,), w(b + "norm.weight"), w(b + "norm.bias"))
            y = F.linear(F.gelu(F.linear(y, w(b + "up.weight"), w(b + "up.bias"))), w(b + "down.weight"), w(b + "down.bias")) * w(b + "gamma")
            h = h + y.transpose(1, 2)
        out = F.linear(F.layer_norm(h.transpose(1, 2), (ch,), w("norm.weight"), w("norm.bias")), w("output.weight"), w("output.bias"))
        return out.transpose(1, 2).split(bins, dim=1)

    def forward(self, tokens, stress, voice, speed, pitch_shift, pitch_range, *extra):
        extra = list(extra)
        noise = extra.pop(0) if self.external_noise and extra else None
        pitch_offset, voice_boost = (extra + [None, None])[:2] if self.rise_inputs else (None, None)
        m = self.model
        c = m.config
        token_mask = torch.ones_like(tokens, dtype=torch.bool)
        hidden = m.encoder(m.tokens(tokens) + m.stress(stress) + m.voices(voice)[:, None], token_mask)
        # Durations.
        output = m.duration(hidden, token_mask)
        frames = torch.round((torch.exp(output[..., 0].clamp(0, math.log1p(400))) - 1) / speed).long().clamp_min(1)
        present = m.phone_tokens[tokens] | (output[..., 1] > 0)
        durations = torch.where(present, frames, torch.zeros_like(frames))
        # Repeat token states by duration.
        ends = durations.cumsum(1)
        total = ends[0, -1]
        frame = torch.arange(total, device=tokens.device)[None]
        index = (ends[:, None, :] <= frame[:, :, None]).sum(-1)
        owned = durations.gather(1, index).clamp_min(1)
        offset = frame - (ends.gather(1, index) - durations.gather(1, index))
        relative = (offset.to(hidden.dtype) + 0.5) / owned
        features = torch.stack((relative, 1 - relative, torch.log1p(owned.to(hidden.dtype)) / 4), dim=-1)
        expanded = hidden.gather(1, index[..., None].expand(-1, -1, hidden.shape[-1]))
        expanded = expanded + m.frame_position(features) + m.frame_voices(voice)[:, None]
        frame_mask = torch.ones_like(frame, dtype=torch.bool)
        # Pitch, voicing, energy.
        prosody_hidden = m.prosody_stack(expanded, frame_mask)
        prosody = m.prosody_head(prosody_hidden)
        vowel = m.vowel_tokens[tokens].gather(1, index)
        voicing = torch.where(vowel, prosody[..., 1].clamp_min(2.0), prosody[..., 1])
        voiced = (voicing > 0).to(prosody.dtype)
        mean = (prosody[..., 0] * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1)
        pitch = mean + (prosody[..., 0] - mean) * pitch_range
        condition = torch.stack((pitch.clamp(-2.0, 1.5), voiced, prosody[..., 2].clamp(-4.5, 3.0)), dim=-1)
        acoustic = m.acoustic_stack(prosody_hidden + m.prosody_projection(condition), frame_mask)
        # the oscillator's pitch, smoothed for the voices of PITCH_SMOOTH_SPEAKERS, as TinyVoca.synthesize does
        oscillator = pitch + pitch_shift
        smooth_ids = [c.speakers.index(s) for s in tm.PITCH_SMOOTH_SPEAKERS if s in c.speakers]
        if smooth_ids:
            smooth = (voice[:, None] == torch.tensor(smooth_ids, device=voice.device)[None]).any(1)[:, None]
            oscillator = torch.where(smooth, tm.smooth_voiced_pitch(oscillator, voiced > 0), oscillator)
        if not self.rise_inputs:
            f0 = (c.pitch_reference_hz * torch.exp(oscillator)).clamp(c.f0_min, c.f0_max)
            return self._wave_head(self._vocoder(acoustic, f0, total, noise), acoustic, voice), durations
        # the rise and the reinforcement, given per frame from outside (zeros past the given length)
        frames_now = torch.arange(total, device=tokens.device)
        offset = F.pad(pitch_offset, (0, c.max_frames)).index_select(1, frames_now)
        boost = F.pad(voice_boost, (0, c.max_frames)).index_select(1, frames_now)
        f0 = (c.pitch_reference_hz * torch.exp(oscillator + offset)).clamp(c.f0_min, c.f0_max)
        ratio = m.vocoder.voice_ratio(acoustic)
        audio = self._wave_head(self._vocoder(acoustic, f0, total, noise, boost), acoustic, voice)
        return audio, durations, pitch, voicing, prosody[..., 2], ratio, f0


def example_inputs(length=24):
    tokens = torch.randint(5, len(SYMBOLS), (1, length))
    one = lambda value: torch.tensor([value], dtype=torch.float32)
    return tokens, torch.zeros_like(tokens), torch.tensor([0]), one(1.0), one(0.0), one(1.0)


def export(model, path, external_noise=False, opset=17, rise_inputs=False):
    wrapper = Exportable(model, external_noise, rise_inputs).eval()
    inputs = example_inputs()
    names = list(INPUTS)
    outputs = list(OUTPUTS) + (list(RISE_OUTPUTS) if rise_inputs else [])
    axes = {"tokens": {1: "tokens"}, "stress": {1: "tokens"}, "audio": {1: "samples"}, "durations": {1: "tokens"}}
    if external_noise:
        inputs = (*inputs, torch.randn(1, model.config.hop * model.config.max_frames))
        names.append("noise")
        axes["noise"] = {1: "noise_samples"}
    if rise_inputs:
        inputs = (*inputs, torch.zeros(1, 4), torch.zeros(1, 4))
        names += list(RISE_INPUTS)
        axes.update({"pitch_offset": {1: "offset_frames"}, "voice_boost": {1: "boost_frames"}})
        axes.update({name: {1: "frames"} for name in RISE_OUTPUTS})
    with torch.no_grad():
        torch.onnx.export(wrapper, inputs, str(path), input_names=names, output_names=outputs, dynamic_axes=axes,
                          opset_version=opset, do_constant_folding=True, dynamo=False)
    return path


def metadata(model, checkpoint, external_noise=False, rise_inputs=False):
    c = model.config
    state = torch.load(checkpoint, map_location="cpu", weights_only=True)
    out = {"sample_rate": c.sample_rate, "hop": c.hop, "voices": list(c.speakers), "symbols": list(SYMBOLS),
           "max_tokens": c.max_tokens, "max_frames": c.max_frames, "step": state.get("step"),
           "frontend": frontend_identity().get("phonemizer", "espeak"), "frontend_fingerprint": frontend_fingerprint(),
           "inputs": list(INPUTS) + (["noise"] if external_noise else []) + (list(RISE_INPUTS) if rise_inputs else []),
           "outputs": list(OUTPUTS) + (list(RISE_OUTPUTS) if rise_inputs else [])}
    if rise_inputs:
        # the numbers of the question rise and of the reinforcement, so that the demo uses exactly the model's
        from . import model as tm
        out["rise"] = {"points": list(tm.RISE_POINTS), "target": list(tm.RISE_TARGET), "scale": tm.RISE_SCALE, "lead": tm.RISE_LEAD,
                       "shortest": tm.RISE_SHORTEST, "gate_db": tm.RISE_GATE_DB, "voice_db": tm.RISE_VOICE_DB,
                       "energy_scale": c.energy_scale, "vowel_tokens": [int(i) for i in torch.nonzero(model.vowel_tokens).flatten()]}
        out["voice_boost"] = {"speakers": list(tm.VOICE_BOOST_SPEAKERS), "target_db": tm.VOICE_TARGET_DB, "max_db": tm.VOICE_MAX_DB,
                              "aperiodicity": tm.VOICE_HEARD_APERIODICITY, "scales": list(tm.VOICE_BOOST_SCALES)}
    if model.wave_head is not None:
        out["wave_heads"] = [{"speakers": list(v), "parameters": sum(p.numel() for p in h.parameters())}
                             for h, v in zip(model.wave_heads, model.wave_head_voices)]
    return out


def main():
    parser = argparse.ArgumentParser(description="Export a tiny-voca inference checkpoint to ONNX")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--external-noise", action="store_true", help="Take the noise signal as an input (for exact comparisons)")
    parser.add_argument("--opset", type=int, default=17)
    parser.add_argument("--rise-inputs", action="store_true", help="Take the question rise and the voice boost as inputs (the 2.0 demo)")
    args = parser.parse_args()
    match_frontend(args.checkpoint)
    model = load_model(args.checkpoint, "cpu")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    export(model, args.output, args.external_noise, args.opset, args.rise_inputs)
    args.output.with_suffix(".json").write_text(json.dumps(metadata(model, args.checkpoint, args.external_noise, args.rise_inputs),
                                                           ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {args.output} ({args.output.stat().st_size / 1e6:.1f} MB) and {args.output.with_suffix('.json').name}")


if __name__ == "__main__":
    main()
