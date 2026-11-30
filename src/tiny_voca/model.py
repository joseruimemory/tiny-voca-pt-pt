"""tiny-voca v2: feed-forward transformer with a pitch-driven source-filter head.

All weights start random. Tensor conventions: hidden [B,T,C], frame features
[B,T], waveform [B,S]. Acoustic frame i is centred on sample ``i * hop``.

    phoneme + stress + voice -> transformer encoder -> duration predictor
        -> repeat tokens by duration (supervised durations while training)
        -> frame transformer A -> pitch / voicing / energy
        -> frame transformer B -> filter parameters
        -> harmonic pulse train (from pitch) and noise, each shaped by its
           time-varying filter in the STFT domain -> 24 kHz waveform

The waveform head has no neural upsampling network. The oscillator supplies the
periodicity that a tiny decoder cannot render reliably on its own; the network
only has to predict slowly varying spectral envelopes (complex cepstra), which
is what keeps the voice from sounding buzzy or unstable at this size.
"""

import math
import torch
from torch import nn
from torch.nn import functional as F
from .config import Config
from .text import PHONE_IDS, SYMBOL_TO_ID, VOWELS
from .wave_head import WaveHead


# European Portuguese yes/no questions fall to a low on the last stressed vowel
# and rise to the end (H+L* LH%). Only about 2 % of the training questions
# carried that rise, and the models did not learn it, so ``synthesize`` can draw
# it on the predicted contour (``question_rise``; 25 Nov 2026). The target is
# the one the teacher's clips were modified to for the C training data
# (v3/gerar/ajustes/calibracao-subida.json, "alvo"): the median contour of the
# macOS Joana voice's yes/no questions, its rise after the low point scaled by
# 1.5, approved by ear. Semitones relative to the utterance's median voiced
# pitch, at points from 0 = start of the last stressed vowel to 1 = last voiced
# frame. Raising the oscillator's pitch here, before the waveform is made,
# leaves the envelopes alone like PSOLA does, without its artefacts.
RISE_POINTS = tuple(i / 20 for i in range(21))
RISE_TARGET = (0.7, -0.14, -1.29, -2.55, -3.58, -4.38, -4.85, -5.21, -5.04, -4.64, -3.09,
               -2.55, -1.67, -1.21, 0.35, 2.02, 3.94, 6.35, 7.79, 9.27, 10.04)
RISE_SCALE = 0.40       # the whole contour scaled down: at full size it rose about 9.5 semitones, above the teacher x1.5
                        # clips approved by ear (6.4), and «Porto» rose too much
RISE_LEAD = 0.08        # seconds before the stressed vowel over which the offset fades in
RISE_SHORTEST = 0.06    # seconds: a last stressed vowel with less voice after it gets no rise
RISE_GATE_DB = 25.0     # the rise ends on the last frame that is heard as voice, as the data side measured it in
                        # the audio: within this of the loud frames (95th percentile of the predicted energy) and
RISE_VOICE_DB = 0.0     # with the harmonic gain above the noise gain by this (``SourceFilter.voice_ratio``). The
                        # final unstressed vowel is often whispered ("noi-te", "Por-to"): voiced for the predictor,
                        # breathy in the audio, and a rise drawn there is not heard


# The male voice of the 2.0 (M02) whispers the last syllable of some yes/no
# questions, and the rise drawn there is not heard (28 Nov 2026: 4 of 8 test
# questions; the female voice F07 rose in all 8). For the voices listed here,
# and only when the ending of the rise is not heard as voice in the audio
# (the YIN aperiodicity at the pitch period, ``_rise_heard``), the harmonic gain
# is raised and the noise gain lowered, half each, over the voiced frames of the
# rise, until the harmonic-to-noise ratio of the source-filter heads reaches
# VOICE_TARGET_DB (at most VOICE_MAX_DB more). The boost is then scaled down
# until the boosted ending is no louder than the loudest sample of the rest of
# the sentence, so that a peak limiter applied afterwards scales the audio
# exactly as it would have without it; and every sample outside the boosted
# ending is the one the unboosted synthesis gives.
VOICE_BOOST_SPEAKERS = ("M02",)
VOICE_TARGET_DB = 20.0
VOICE_MAX_DB = 20.0
VOICE_HEARD_APERIODICITY = 0.4  # the rise is lost when the median YIN aperiodicity of the second half of its voiced frames is above this
VOICE_BOOST_SCALES = (1.0, 0.8, 0.6, 0.45, 0.3, 0.2)   # tried in this order against the peak of the rest of the sentence


# The male voice of the 2.0 sounded metallic and wavered; smoothing its predicted pitch from frame to frame before
# the oscillator, within each voiced run, was preferred by ear. The decoder still sees the predicted
# contour, and the question rise is added after the smoothing.
PITCH_SMOOTH_SPEAKERS = ("M02",)
PITCH_SMOOTH_TAPS = (1.0, 2.0, 3.0, 2.0, 1.0)


def _shift(x, d, fill=0.0):
    """[B, F] -> out[:, i] = x[:, i + d], ``fill`` outside."""
    if d > 0:
        return F.pad(x, (0, d), value=fill)[:, d:]
    return F.pad(x, (-d, 0), value=fill)[:, :d]


def smooth_voiced_pitch(pitch, voiced, taps=PITCH_SMOOTH_TAPS):
    """[B, F] ``pitch`` averaged with ``taps`` over the neighbours of the same voiced run; other frames unchanged."""
    v = voiced.float()
    run = torch.cumsum(torch.cat((torch.ones_like(v[:, :1]), (v[:, 1:] != v[:, :-1]).float()), dim=1), dim=1)
    half = len(taps) // 2
    num, den = torch.zeros_like(pitch), torch.zeros_like(pitch)
    for j, w in enumerate(taps):
        d = j - half
        if d == 0:
            same, p = v, pitch
        else:
            same, p = (_shift(run, d, -1.0) == run).float() * _shift(v, d) * v, _shift(pitch, d)
        num = num + w * same * p
        den = den + w * same
    return torch.where(v > 0, num / den.clamp_min(1e-6), pitch)


class UtteranceTooLong(ValueError):
    """The utterance needs more frames than ``max_frames``: split the input."""


def length_mask(lengths, size=None):
    size = int(lengths.max()) if size is None else size
    return torch.arange(size, device=lengths.device)[None, :] < lengths[:, None]


def rotary_table(size, width, device):
    inverse = 1.0 / (10000 ** (torch.arange(0, width, 2, device=device, dtype=torch.float32) / width))
    angle = torch.arange(size, device=device, dtype=torch.float32)[:, None] * inverse[None]
    return angle.cos(), angle.sin()


def rotate(x, table):
    cos, sin = table[0].to(x.dtype), table[1].to(x.dtype)
    a, b = x[..., 0::2], x[..., 1::2]
    return torch.stack((a * cos - b * sin, a * sin + b * cos), dim=-1).flatten(-2)


class Attention(nn.Module):
    """Self-attention with rotary (relative) positions: no absolute position
    table, so utterances longer than those seen in training stay in range."""

    def __init__(self, channels, heads, dropout):
        super().__init__()
        self.heads, self.dropout = heads, dropout
        self.qkv = nn.Linear(channels, 3 * channels)
        self.out = nn.Linear(channels, channels)

    def forward(self, x, mask, table):
        b, t, c = x.shape
        q, k, v = self.qkv(x).view(b, t, 3, self.heads, c // self.heads).permute(2, 0, 3, 1, 4)
        y = F.scaled_dot_product_attention(rotate(q, table), rotate(k, table), v, attn_mask=mask[:, None, None, :],
                                           dropout_p=self.dropout if self.training else 0.0)
        return self.out(y.transpose(1, 2).reshape(b, t, c))


class Block(nn.Module):
    def __init__(self, c):
        super().__init__()
        self.norm1 = nn.LayerNorm(c.channels)
        self.attention = Attention(c.channels, c.heads, c.dropout)
        self.norm2 = nn.LayerNorm(c.channels)
        self.depthwise = nn.Conv1d(c.channels, c.channels, c.kernel, padding=c.kernel // 2, groups=c.channels)
        self.expand = nn.Linear(c.channels, c.feedforward)
        self.project = nn.Linear(c.feedforward, c.channels)
        self.dropout = nn.Dropout(c.dropout)

    def forward(self, x, mask, table):
        keep = mask[..., None]
        x = (x + self.dropout(self.attention(self.norm1(x), mask, table))) * keep
        # Mask before the convolution so padded positions cannot leak back in.
        y = self.depthwise((self.norm2(x) * keep).transpose(1, 2)).transpose(1, 2)
        y = self.project(self.dropout(F.gelu(self.expand(y))))
        return (x + self.dropout(y)) * keep


class Stack(nn.Module):
    def __init__(self, c, layers):
        super().__init__()
        self.blocks = nn.ModuleList(Block(c) for _ in range(layers))
        self.norm = nn.LayerNorm(c.channels)
        self.width = c.channels // c.heads

    def forward(self, x, mask):
        table = rotary_table(x.shape[1], self.width, x.device)
        for block in self.blocks:
            x = block(x, mask, table)
        return self.norm(x) * mask[..., None]


class Predictor(nn.Module):
    def __init__(self, c, outputs):
        super().__init__()
        p = c.predictor_channels
        self.conv1 = nn.Conv1d(c.channels, p, 3, padding=1)
        self.conv2 = nn.Conv1d(p, p, 3, padding=1)
        self.norm1, self.norm2 = nn.LayerNorm(p), nn.LayerNorm(p)
        self.drop = nn.Dropout(c.dropout)
        self.out = nn.Linear(p, outputs)

    def forward(self, x, mask):
        x = self.conv1((x * mask[..., None]).transpose(1, 2)).transpose(1, 2)
        x = self.drop(self.norm1(F.gelu(x))) * mask[..., None]
        x = self.conv2(x.transpose(1, 2)).transpose(1, 2)
        x = self.drop(self.norm2(F.gelu(x)))
        return self.out(x) * mask[..., None]


def pulse_train(f0, sample_rate, hop, limit=0.47, phase=None):
    """Band-limited pulse train [B, T*hop] with unit power for f0 [B, T] in Hz.

    Frame values sit at samples i*hop and are interpolated in the log domain.
    The sum of all harmonics below ``limit * sample_rate`` has the closed form
    sin((K+1/2)x) / (2 sin(x/2)) - 1/2; the top harmonic fades in and out so the
    signal stays continuous while the pitch glides. Float64 keeps the phase exact.
    """
    if f0.device.type == "mps":
        # A placa da Apple não tem float64 (18 Nov 2026): a fase faz-se no processador,
        # exacta como no original, e o resultado volta à placa.
        return pulse_train(f0.cpu(), sample_rate, hop, limit, None if phase is None else phase.cpu()).to(f0.device)
    frames = f0.shape[1]
    knots = torch.log(f0.double().clamp_min(1.0))
    knots = torch.cat((knots, knots[:, -1:]), dim=1)
    position = torch.arange(frames * hop, device=f0.device, dtype=torch.float64) / hop
    low = position.floor().long()
    weight = position - low
    frequency = torch.exp(knots[:, low] * (1 - weight) + knots[:, low + 1] * weight)
    theta = 2 * math.pi * torch.cumsum(frequency / sample_rate, dim=1)
    if phase is not None:
        theta = theta + phase.double()[:, None]
    theta = torch.remainder(theta, 2 * math.pi)
    harmonics = (limit * sample_rate / frequency).clamp_min(1.0)
    whole = torch.floor(harmonics)
    denominator = 2 * torch.sin(theta / 2)
    tiny = denominator.abs() < 1e-7
    core = torch.where(tiny, whole, torch.sin((whole + 0.5) * theta) / torch.where(tiny, torch.ones_like(denominator), denominator) - 0.5)
    wave = core + (harmonics - whole) * torch.cos((whole + 1) * theta)
    return (wave * torch.sqrt(2.0 / harmonics)).float()


def filtered(source, response, fft, hop, window):
    """Time-varying filtering: response [B, frames, bins] multiplies the STFT."""
    spectrum = torch.stft(source, fft, hop, window=window, center=True, pad_mode="constant", return_complex=True)
    if spectrum.shape[-1] != response.shape[1]:
        raise ValueError("filter frames do not match the source")
    return torch.istft(spectrum * response.transpose(1, 2), fft, hop, window=window, center=True, length=source.shape[-1])


def cepstrum_response(causal, anticausal, fft):
    """Complex frequency response exp(FFT(cepstrum)). Causal coefficients give a
    minimum-phase filter; anticausal ones add a maximum-phase part (glottal pulse)."""
    buffer = causal.new_zeros(*causal.shape[:-1], fft)
    buffer[..., :causal.shape[-1]] = causal
    if anticausal is not None:
        buffer[..., fft - anticausal.shape[-1]:] = anticausal.flip(-1)
    spectrum = torch.fft.rfft(buffer, dim=-1)
    return torch.polar(torch.exp(spectrum.real.clamp(-14, 6)), spectrum.imag)


class SourceFilter(nn.Module):
    """Harmonic-plus-noise synthesis controlled per frame by two linear heads."""

    def __init__(self, c):
        super().__init__()
        self.config = c
        self.harmonic_steps, self.noise_steps = c.hop // c.synth_hop, c.hop // c.noise_hop
        self.harmonic = nn.Linear(c.channels, c.cep_causal + c.cep_anti + self.harmonic_steps)
        self.noise = nn.Linear(c.channels, c.noise_cep + self.noise_steps)
        for head, level in ((self.harmonic, -1.5), (self.noise, -2.5)):   # start quiet and spectrally flat
            nn.init.zeros_(head.weight)
            nn.init.zeros_(head.bias)
            head.bias.data[0] = level

        def lifter(size, first):
            scale = 1.0 / (1.0 + torch.arange(first, first + size, dtype=torch.float32) / 4)
            if first == 0:
                scale[0] = 2.0      # coefficient 0 is the log gain and needs range
            return scale
        self.register_buffer("causal_lifter", lifter(c.cep_causal, 0), persistent=False)
        self.register_buffer("anti_lifter", lifter(c.cep_anti, 1), persistent=False)
        self.register_buffer("noise_lifter", lifter(c.noise_cep, 0), persistent=False)
        self.register_buffer("synth_window", torch.hann_window(c.synth_fft), persistent=False)
        self.register_buffer("noise_window", torch.hann_window(c.noise_fft), persistent=False)

    def voice_ratio(self, hidden):
        """[B, frames] harmonic gain over noise gain in dB, from the two heads'
        log gains (coefficient 0 plus the mean sub-frame gain): below 0 the
        frame sounds breathy or whispered rather than voiced."""
        c = self.config
        h, n = self.harmonic(hidden.float()), self.noise(hidden.float())
        harmonic = h[..., 0] * self.causal_lifter[0] + h[..., c.cep_causal + c.cep_anti:].mean(-1)
        noise = n[..., 0] * self.noise_lifter[0] + n[..., c.noise_cep:].mean(-1)
        return 20 / math.log(10) * (harmonic - noise)

    @staticmethod
    def _take(values, index):
        return values.gather(1, index[..., None].expand(-1, -1, values.shape[-1]))

    def _subframes(self, frames, lengths, steps):
        """Sub-frame j uses frame j // steps; indices past an utterance's end
        repeat its last sub-frame so padding never changes real audio. Two extra
        sub-frames cover the half window of zeros appended to the source."""
        sub = torch.arange(steps * frames + 3, device=lengths.device)[None].expand(len(lengths), -1)
        return torch.minimum(sub, (steps * lengths - 1).clamp_min(0)[:, None])

    @staticmethod
    def _shape(source, response, fft, hop, window):
        # Half a window of trailing zeros: the frames around an utterance's end are
        # then the same whether it stands alone or is padded inside a batch.
        return filtered(F.pad(source, (0, fft // 2)), response, fft, hop, window)[:, :source.shape[-1]]

    def forward(self, hidden, f0, lengths, noise=None, phase=None, voice_boost=None):
        c = self.config
        frames = hidden.shape[1]
        samples = frames * c.hop
        with torch.autocast(device_type=hidden.device.type, enabled=False):
            hidden = hidden.float()
            audible = length_mask(lengths * c.hop, samples)
            last = (lengths - 1).clamp_min(0)[:, None]
            # Harmonic branch: envelope interpolated between frames, one gain per sub-frame.
            h = self.harmonic(hidden)
            split = c.cep_causal + c.cep_anti
            sub = self._subframes(frames, lengths, self.harmonic_steps)
            here, following = sub // self.harmonic_steps, torch.minimum((sub + 1) // self.harmonic_steps, last)
            causal = 0.5 * (self._take(h[..., :c.cep_causal], here) + self._take(h[..., :c.cep_causal], following)) * self.causal_lifter
            anti = 0.5 * (self._take(h[..., c.cep_causal:split], here) + self._take(h[..., c.cep_causal:split], following)) * self.anti_lifter
            causal = torch.cat((causal[..., :1] + h[..., split:].flatten(1).gather(1, sub)[..., None], causal[..., 1:]), dim=-1)
            if voice_boost is not None:   # [B, frames] dB more harmonic over noise: half up here, half down in the noise
                lift = 0.5 * math.log(10) / 20 * voice_boost.float()[..., None]
                causal = torch.cat((causal[..., :1] + self._take(lift, here), causal[..., 1:]), dim=-1)
            harmonic_response = cepstrum_response(causal, anti, c.synth_fft)
            # Noise branch: one envelope per frame, four gains per frame for sharp consonants.
            n = self.noise(hidden)
            sub = self._subframes(frames, lengths, self.noise_steps)
            shape = self._take(n[..., :c.noise_cep], sub // self.noise_steps) * self.noise_lifter
            shape = torch.cat((shape[..., :1] + n[..., c.noise_cep:].flatten(1).gather(1, sub)[..., None], shape[..., 1:]), dim=-1)
            if voice_boost is not None:
                shape = torch.cat((shape[..., :1] - self._take(lift, sub // self.noise_steps), shape[..., 1:]), dim=-1)
            noise_response = cepstrum_response(shape, None, c.noise_fft)
            # Hold the last real pitch value through padding: the pitch glide inside an
            # utterance's final frame must not depend on what the batch was padded with.
            f0 = f0.float().gather(1, torch.minimum(torch.arange(frames, device=f0.device)[None], last))
            pulses = pulse_train(f0, c.sample_rate, c.hop, c.harmonic_limit, phase) * audible
            if noise is None:
                noise = torch.randn(hidden.shape[0], samples, device=hidden.device)
            wave = (self._shape(pulses, harmonic_response, c.synth_fft, c.synth_hop, self.synth_window)
                    + self._shape(noise * audible, noise_response, c.noise_fft, c.noise_hop, self.noise_window))
            return wave * audible


class TinyVoca(nn.Module):
    def __init__(self, config=Config()):
        super().__init__()
        self.config = c = config
        self.tokens = nn.Embedding(c.vocab_size, c.channels, padding_idx=0)
        self.stress = nn.Embedding(3, c.channels)
        self.voices = nn.Embedding(len(c.speakers), c.channels)
        self.encoder = Stack(c, c.encoder_layers)
        # Outputs per token: log(1 + frames) and, for pause-capable tokens, a
        # "has frames at all" logit. A pause is absent more often than present, so
        # one regression would average both cases into a pause that is too short.
        self.duration = Predictor(c, 2)
        self.frame_voices = nn.Embedding(len(c.speakers), c.channels)
        self.frame_position = nn.Linear(3, c.channels)
        self.prosody_stack = Stack(c, c.prosody_layers)
        # Outputs: continuous log(F0/reference), voiced logit, normalized log RMS energy.
        self.prosody_head = nn.Linear(c.channels, 3)
        self.prosody_projection = nn.Linear(3, c.channels)
        self.acoustic_stack = Stack(c, c.acoustic_layers)
        self.vocoder = SourceFilter(c)
        # Optional neural wave heads after the vocoder, one per voice at most (attach_wave_head; not part of training).
        # 2.0 had one, for M02; 2.1 has one for each voice.
        self.wave_heads, self.wave_head_voices, self.wave_head_speakers = nn.ModuleList(), [], ()
        phones = torch.zeros(c.vocab_size, dtype=torch.bool)
        phones[sorted(PHONE_IDS)] = True
        self.register_buffer("phone_tokens", phones, persistent=False)
        vowels = torch.zeros(c.vocab_size, dtype=torch.bool)
        vowels[[SYMBOL_TO_ID[v] for v in VOWELS]] = True
        self.register_buffer("vowel_tokens", vowels, persistent=False)

    @property
    def wave_head(self):
        """The first wave head (the only one in 2.0), or None."""
        return self.wave_heads[0] if len(self.wave_heads) else None

    def attach_wave_head(self, entry):
        """Put a trained WaveHead after the vocoder for ``entry["speakers"]``; the other voices are unchanged. Can be
        called once per head; a voice cannot have two."""
        speakers = tuple(entry["speakers"])
        if set(speakers) & set(self.wave_head_speakers):
            raise ValueError(f"a voice would have two wave heads: {sorted(set(speakers) & set(self.wave_head_speakers))}")
        head = WaveHead(**entry["shape"])
        head.load_state_dict(entry["weights"], strict=True)
        self.wave_heads.append(head.to(self.phone_tokens.device).eval())
        self.wave_head_voices.append(speakers)
        self.wave_head_speakers = self.wave_head_speakers + speakers

    def _vocode(self, acoustic, f0, lengths, noise, speakers, voice_boost=None):
        """The vocoder, then on each row the wave head of its voice, if it has one."""
        wave = self.vocoder(acoustic, f0, lengths, noise=noise, voice_boost=voice_boost)
        for head, voices in zip(self.wave_heads, self.wave_head_voices):
            rows = torch.tensor([self.config.speakers[int(s)] in voices for s in speakers], device=wave.device)
            if bool(rows.any()):
                wave = torch.where(rows[:, None], head(wave, acoustic, lengths), wave)
        return wave

    def encode(self, tokens, stress, lengths, speakers):
        if tokens.ndim != 2 or stress.shape != tokens.shape or lengths.shape != (tokens.shape[0],) or speakers.shape != lengths.shape:
            raise ValueError("expected tokens[B,N], stress[B,N], lengths[B], speakers[B]")
        if tokens.shape[1] > self.config.max_tokens or bool((lengths < 1).any()) or bool((lengths > tokens.shape[1]).any()):
            raise ValueError("invalid token length")
        mask = length_mask(lengths, tokens.shape[1])
        x = (self.tokens(tokens) + self.stress(stress) + self.voices(speakers)[:, None]) * mask[..., None]
        return self.encoder(x, mask), mask

    def expand(self, hidden, durations, token_mask, speakers):
        """Repeat token states by integer durations (zero is allowed for pause
        tokens) and add each frame's position inside its token."""
        if durations.shape != token_mask.shape or bool((durations < 0).any()) or bool((durations[~token_mask] != 0).any()):
            raise ValueError("invalid durations")
        lengths = durations.sum(1)
        if bool((lengths < 1).any()):
            raise ValueError("utterance has no frames")
        if bool((lengths > self.config.max_frames).any()):
            raise UtteranceTooLong("utterance exceeds max_frames; split the input")
        size = int(lengths.max())
        ends = durations.cumsum(1)
        frame = torch.arange(size, device=hidden.device)[None].expand(hidden.shape[0], size).contiguous()
        index = torch.searchsorted(ends, frame, right=True).clamp(max=durations.shape[1] - 1)
        owned = durations.gather(1, index).clamp_min(1)
        offset = frame - (ends.gather(1, index) - durations.gather(1, index))
        relative = (offset.to(hidden.dtype) + 0.5) / owned
        features = torch.stack((relative, 1 - relative, torch.log1p(owned.to(hidden.dtype)) / 4), dim=-1)
        mask = frame < lengths[:, None]
        expanded = hidden.gather(1, index[..., None].expand(-1, -1, hidden.shape[-1]))
        expanded = expanded + self.frame_position(features) + self.frame_voices(speakers)[:, None]
        return expanded * mask[..., None], mask, lengths

    def predict_prosody(self, frames, frame_mask):
        hidden = self.prosody_stack(frames, frame_mask)
        return hidden, self.prosody_head(hidden) * frame_mask[..., None]

    @staticmethod
    def hard_prosody(prediction):
        """What the decoder is conditioned on when it is not teacher-forced."""
        return torch.stack((prediction[..., 0].clamp(-2.0, 1.5), (prediction[..., 1] > 0).to(prediction.dtype),
                            prediction[..., 2].clamp(-4.5, 3.0)), dim=-1)

    def decode(self, prosody_hidden, condition, frame_mask):
        return self.acoustic_stack((prosody_hidden + self.prosody_projection(condition)) * frame_mask[..., None], frame_mask)

    def frequency(self, log_f0):
        c = self.config
        return (c.pitch_reference_hz * torch.exp(log_f0.float())).clamp(c.f0_min, c.f0_max)

    def predict_durations(self, hidden, mask, tokens, speed=1.0):
        output = self.duration(hidden, mask).float()
        frames = torch.round(torch.expm1(output[..., 0].clamp(0, math.log1p(400))) / speed).long().clamp_min(1)
        # Every phoneme is audible for at least one frame. A pause-capable token
        # (edge, punctuation, word boundary) lasts its predicted length when the
        # presence logit says there is a pause, and vanishes otherwise.
        present = self.phone_tokens[tokens] | (output[..., 1] > 0)
        return torch.where(present, frames, torch.zeros_like(frames)) * mask

    @staticmethod
    def widen_pitch(prosody, frame_mask, pitch_range):
        """Scale the predicted pitch movement around each utterance's voiced mean.
        Regression predicts a flatter contour than the recordings; values above 1
        restore range (1.0 leaves the prediction untouched)."""
        if pitch_range == 1.0:
            return prosody
        voiced = ((prosody[..., 1] > 0) & frame_mask).to(prosody.dtype)
        mean = (prosody[..., 0] * voiced).sum(1, keepdim=True) / voiced.sum(1, keepdim=True).clamp_min(1)
        pitch = mean + (prosody[..., 0] - mean) * pitch_range
        return torch.cat((pitch[..., None], prosody[..., 1:]), dim=-1) * frame_mask[..., None]

    @staticmethod
    def pitch_wobble(shape, semitones, seed, device):
        """Small random pitch movement for the oscillator only (log-F0 units).
        Recorded pitch has cycle-to-cycle irregularity that a predicted contour
        lacks; two thirds of the wobble is slow drift, one third frame-level."""
        generator = torch.Generator().manual_seed(seed + 7919)
        fast = torch.randn(shape, generator=generator)
        slow = F.avg_pool1d(torch.randn(shape[0], 1, shape[1] + 16, generator=generator), 17, stride=1)[:, 0]
        slow = slow / slow.std().clamp_min(1e-6)
        return ((2 * slow + fast) / 5 ** 0.5 * semitones * math.log(2) / 12).to(device)

    def question_rise(self, prosody, acoustic, frame_mask, tokens, stress, durations, rows):
        """([B, frames] log-F0 offsets, [(first, last) frame or None per row]):
        the offsets bring the end of each row in ``rows``
        (bools) to RISE_TARGET, as the data-side rise did (v3/gerar/ajustar.py,
        ``contorno_alvo``): from the last stressed vowel to the last voiced frame
        the pitch only goes up, to the target over the utterance median where
        the smoothed prediction is below it; the offset fades in over RISE_LEAD
        before the vowel and is held after the last voiced frame. Rows without
        a stressed vowel or with too little voice after it are left as they are.
        The last voiced frame is the last one heard as voice (RISE_GATE_DB,
        RISE_VOICE_DB), as the data side measured it in the audio."""
        frame_seconds = self.config.hop / self.config.sample_rate
        decibels = 20 / math.log(10) * self.config.energy_scale     # per unit of normalized log energy
        semitone = math.log(2) / 12
        points = torch.tensor(RISE_POINTS, device=prosody.device)
        target = torch.tensor(RISE_TARGET, device=prosody.device) * semitone * RISE_SCALE
        starts = durations.cumsum(1) - durations
        rise, spans = torch.zeros_like(prosody[..., 0]), [None] * len(tokens)
        ratio = self.vocoder.voice_ratio(acoustic)
        for row in range(len(tokens)):
            stressed = torch.nonzero(self.vowel_tokens[tokens[row]] & (stress[row] == 1)).flatten()
            voiced = torch.nonzero((prosody[row, :, 1] > 0) & frame_mask[row]).flatten()
            if not rows[row] or not len(stressed) or len(voiced) < 3:
                continue
            energy = prosody[row, :, 2].float()
            loud = torch.quantile(energy[frame_mask[row]], 0.95)
            heard = voiced[(energy[voiced] > loud - RISE_GATE_DB / decibels) & (ratio[row, voiced] > RISE_VOICE_DB)]
            first, last = int(starts[row, stressed[-1]]), int(heard[-1]) if len(heard) else int(voiced[-1])
            if (last - first) * frame_seconds <= RISE_SHORTEST:
                continue
            pitch = prosody[row, :, 0].float()
            smooth = F.avg_pool1d(pitch[None, None], 3, 1, 1, count_include_pad=False)[0, 0]
            frame = torch.arange(len(pitch), device=pitch.device)
            tau = ((frame - first) / (last - first)).clamp(0, 1)
            right = torch.searchsorted(points, tau).clamp(1, len(points) - 1)
            weight = (tau - points[right - 1]) / (points[right] - points[right - 1])
            wanted = pitch[voiced].median() + target[right - 1] + weight * (target[right] - target[right - 1])
            offset = (wanted - smooth).clamp_min(0)
            lead = max(1, round(RISE_LEAD / frame_seconds))
            fade = ((frame - (first - lead)) / lead).clamp(0, 1) * offset[first]
            offset = torch.where(frame < first, fade, torch.where(frame > last, offset[last], offset))
            rise[row], spans[row] = offset * frame_mask[row], (first, last)
        return rise, spans

    def _rise_heard(self, wave, f0, span, voiced):
        """Whether the second half of a rise ``span`` (frames) sounds voiced in
        ``wave`` (one row): the median, over its voiced frames, of the YIN
        cumulative-mean-normalized difference at the pitch period (low for a
        periodic sound, near 1 for a whisper), against VOICE_HEARD_APERIODICITY."""
        c = self.config
        frames = [i for i in range(span[0], span[1] + 1) if voiced[i]]
        frames = frames[len(frames) // 2:]
        values = []
        for i in frames:
            lag = max(2, round(c.sample_rate / float(f0[i])))
            centre = i * c.hop + c.hop // 2
            x = wave[max(0, centre - 512):centre + 512].double()
            if len(x) <= lag + 2:
                continue
            d = torch.stack([((x[:-k] - x[k:]) ** 2).sum() for k in range(1, lag + 2)])
            normalized = d * torch.arange(1, len(d) + 1, dtype=d.dtype) / d.cumsum(0).clamp_min(1e-12)
            values.append(float(normalized[lag - 2:lag + 1].min()))
        return not values or float(torch.tensor(values).median()) <= VOICE_HEARD_APERIODICITY

    def _boost_lost_rise(self, wave, acoustic, f0, frame_lengths, noise, prosody, frame_mask, spans, speakers):
        """``wave`` with the ending of each lost rise reinforced (see
        VOICE_BOOST_SPEAKERS), and {row: scale used} for the rows changed."""
        used = {}
        ratio = None
        for row, span in enumerate(spans):
            if span is None or self.config.speakers[int(speakers[row])] not in VOICE_BOOST_SPEAKERS:
                continue
            voiced = (prosody[row, :, 1] > 0) & frame_mask[row]
            n = int(frame_lengths[row]) * self.config.hop
            w0 = wave[row, :n]
            if self._rise_heard(w0, f0[row], span, voiced):
                continue
            if ratio is None:
                ratio = self.vocoder.voice_ratio(acoustic)
            a, b = span
            ends = torch.nonzero(voiced[a:]).flatten()
            b = a + int(ends[-1]) if len(ends) else b
            frame = torch.arange(ratio.shape[1], device=ratio.device)
            inside = (frame >= a) & (frame <= b) & voiced
            boost = torch.where(inside, (VOICE_TARGET_DB - ratio[row]).clamp(0, VOICE_MAX_DB), torch.zeros_like(ratio[row]))
            boost = F.avg_pool1d(boost[None, None], 5, 1, 2, count_include_pad=False)[0]

            def speak(scale):
                return self._vocode(acoustic[row:row + 1], f0[row:row + 1], frame_lengths[row:row + 1],
                                    noise[row:row + 1], speakers[row:row + 1], voice_boost=scale * boost)[0, :n]

            w1 = speak(1.0)
            changed = torch.nonzero(w1 != w0).flatten()
            if not len(changed):
                continue
            lo, hi = int(changed[0]), int(changed[-1]) + 1
            rest = max(float(w0[:lo].abs().max()) if lo else 0.0, float(w0[hi:].abs().max()) if hi < n else 0.0)
            if float(w0[lo:hi].abs().max()) > rest:
                continue        # the loudest sample is in the ending itself: leave the sentence as it is
            for scale in VOICE_BOOST_SCALES:
                w = w1 if scale == 1.0 else speak(scale)
                if float(w[lo:hi].abs().max()) <= rest:
                    wave[row, lo:hi] = w[lo:hi]
                    used[row] = scale
                    break
        return wave, used

    @torch.inference_mode()
    def synthesize(self, tokens, stress, lengths, speakers, speed=1.0, pitch_shift=0.0, seed=0, pitch_range=1.0, pitch_jitter=0.0,
                   voiced_vowels=True, question_rise=False):
        """Free-running synthesis: predicted durations, pitch, voicing and energy.
        ``question_rise`` (a bool, or one per row) adds the European Portuguese
        yes/no question rise to the oscillator's pitch (``question_rise``
        method); the decoder still sees the predicted contour."""
        if not math.isfinite(speed) or not 0.25 <= speed <= 4 or not math.isfinite(pitch_shift) or not 0 <= pitch_range <= 3:
            raise ValueError("speed must be between 0.25 and 4, pitch_shift finite and pitch_range between 0 and 3")
        hidden, mask = self.encode(tokens, stress, lengths, speakers)
        durations = self.predict_durations(hidden, mask, tokens, speed)
        frames, frame_mask, frame_lengths = self.expand(hidden, durations, mask, speakers)
        prosody_hidden, prosody = self.predict_prosody(frames, frame_mask)
        if voiced_vowels:
            # The pitch tracker missed creaky vowels in the recordings, and the
            # voicing predictor learned to drop whole vowels (heard as a whispered
            # word). A vowel is voiced by definition, so its frames are kept voiced.
            ends = durations.cumsum(1)
            frame = torch.arange(frames.shape[1], device=tokens.device)[None].expand(len(lengths), -1).contiguous()
            owner = torch.searchsorted(ends, frame, right=True).clamp(max=tokens.shape[1] - 1)
            vowel = self.vowel_tokens[tokens].gather(1, owner) & frame_mask
            prosody = torch.cat((prosody[..., :1], torch.where(vowel, prosody[..., 1].clamp_min(2.0), prosody[..., 1])[..., None],
                                 prosody[..., 2:]), dim=-1)
        prosody = self.widen_pitch(prosody, frame_mask, pitch_range)
        acoustic = self.decode(prosody_hidden, self.hard_prosody(prosody), frame_mask)
        # One noise stream per row, drawn at the row's own length, so batching or
        # padding never changes a row's audio.
        noise = nn.utils.rnn.pad_sequence([torch.randn(int(n) * self.config.hop, generator=torch.Generator().manual_seed(seed + row))
                                           for row, n in enumerate(frame_lengths)], batch_first=True)
        pitch = prosody[..., 0] + pitch_shift
        smooth = torch.tensor([self.config.speakers[int(sp)] in PITCH_SMOOTH_SPEAKERS for sp in speakers], device=pitch.device)
        if bool(smooth.any()):
            pitch = torch.where(smooth[:, None], smooth_voiced_pitch(pitch, (prosody[..., 1] > 0) & frame_mask), pitch)
        rows = [bool(question_rise)] * len(lengths) if isinstance(question_rise, bool) else [bool(r) for r in question_rise]
        rise, spans = (self.question_rise(prosody, acoustic, frame_mask, tokens, stress, durations, rows) if any(rows)
                       else (torch.zeros_like(pitch), [None] * len(lengths)))
        pitch = pitch + rise
        if pitch_jitter > 0:
            pitch = pitch + self.pitch_wobble(pitch.shape, pitch_jitter, seed, pitch.device)
        f0 = self.frequency(pitch)
        noise = noise.to(hidden.device)
        wave = self._vocode(acoustic, f0, frame_lengths, noise, speakers)
        boosted = {}
        if any(span is not None for span in spans):
            wave, boosted = self._boost_lost_rise(wave, acoustic, f0, frame_lengths, noise, prosody, frame_mask, spans, speakers)
        return wave, frame_lengths * self.config.hop, {"durations": durations, "prosody": prosody, "frame_mask": frame_mask, "rise": rise,
                                                         "rise_span": spans, "voice_boost": boosted}
