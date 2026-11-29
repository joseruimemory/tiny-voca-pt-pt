"""Neural wave head: a small refinement of the source-filter output (tiny-voca-pt-pt 2.0, male voice).

The harmonic-plus-noise vocoder drives a band-limited pulse train through cepstral filters; with every harmonic in
phase, the male voice sounds metallic. The head takes the vocoder's waveform and corrects it in the STFT domain
(1024 points, hop 256, the model's frame rate): per bin and frame, a complex gain (log magnitude and phase rotation)
and an added spectrum relative to the frame's energy, computed by ConvNeXt blocks from the log magnitude and the
decoder's acoustic frames. The rest of the model is frozen while it trains.

Its output layer starts at zero, so an untrained head is the identity; and the base phase is the vocoder's, so the
pitch stays the oscillator's: the question rise, the voice reinforcement and the smoothed pitch pass through it.
"""
import torch
from torch import nn
from torch.nn import functional as F


class Block(nn.Module):
    """1-D ConvNeXt block: depthwise convolution, layer norm, pointwise expansion with GELU, scaled residual."""

    def __init__(self, c, expand=3, kernel=7, scale=0.1):
        super().__init__()
        self.dw = nn.Conv1d(c, c, kernel, padding=kernel // 2, groups=c)
        self.norm = nn.LayerNorm(c)
        self.up = nn.Linear(c, expand * c)
        self.down = nn.Linear(expand * c, c)
        self.gamma = nn.Parameter(torch.full((c,), scale))

    def forward(self, x, mask):           # x [B, C, T], mask [B, 1, T]
        y = self.dw(x * mask).transpose(1, 2)
        y = self.down(F.gelu(self.up(self.norm(y)))) * self.gamma
        return x + y.transpose(1, 2)


class WaveHead(nn.Module):
    def __init__(self, acoustic=192, channels=192, blocks=4, expand=3, fft=1024, hop=256):
        super().__init__()
        self.fft, self.hop, self.bins = fft, hop, fft // 2 + 1
        self.input = nn.Conv1d(self.bins + acoustic, channels, 1)
        self.input_norm = nn.LayerNorm(channels)
        self.blocks = nn.ModuleList(Block(channels, expand) for _ in range(blocks))
        self.norm = nn.LayerNorm(channels)
        self.output = nn.Linear(channels, 4 * self.bins)   # log gain, phase rotation, added real and imaginary parts
        nn.init.zeros_(self.output.weight)
        nn.init.zeros_(self.output.bias)
        self.register_buffer("window", torch.hann_window(fft), persistent=False)

    def correction(self, magnitude, acoustic, mask):
        """Per-bin log gain, rotation and added spectrum [B, bins, frames] from the log magnitude [B, bins, frames]
        and the acoustic frames [B, C, frames]. Shared with the ONNX export."""
        h = self.input(torch.cat((torch.log(magnitude + 1e-4) / 4, acoustic), dim=1))
        h = self.input_norm(h.transpose(1, 2)).transpose(1, 2)
        for block in self.blocks:
            h = block(h, mask)
        return self.output(self.norm(h.transpose(1, 2))).transpose(1, 2).split(self.bins, dim=1)

    def forward(self, wave, acoustic, lengths):
        """``wave`` [B, T*hop] from the vocoder, ``acoustic`` [B, T, C] from the decoder, ``lengths`` [B] in frames."""
        with torch.autocast(device_type=wave.device.type, enabled=False):
            wave, acoustic = wave.float(), acoustic.float()
            samples = wave.shape[-1]
            spectrum = torch.stft(wave, self.fft, self.hop, window=self.window, center=True, pad_mode="constant", return_complex=True)
            frames = spectrum.shape[-1]                            # T + 1
            a = acoustic.transpose(1, 2)
            a = torch.cat((a, a[..., -1:].expand(-1, -1, frames - a.shape[-1])), dim=-1) if frames > a.shape[-1] else a[..., :frames]
            # a frame counts while its window touches audible samples (centre less than half a window past the end)
            mask = (torch.arange(frames, device=wave.device)[None] < (lengths + self.fft // (2 * self.hop))[:, None]).float()[:, None]
            magnitude = spectrum.abs()
            gain, rotation, real, imaginary = self.correction(magnitude, a, mask)
            energy = magnitude.square().mean(1, keepdim=True).add(1e-8).sqrt()
            spectrum = spectrum * torch.polar(torch.exp(gain.clamp(-6.0, 3.0)), rotation) + torch.complex(real, imaginary) * energy
            out = torch.istft(spectrum * mask, self.fft, self.hop, window=self.window, center=True, length=samples)
            audible = (torch.arange(samples, device=wave.device)[None] < (lengths * self.hop)[:, None]).float()
            return out * audible


# Parameter names of the training script (v3/onda/onda.py, 28 Nov 2026) → names here.
TRAINING_NAMES = (("norm_entrada.", "input_norm."), ("entrada.", "input."), ("blocos.", "blocks."), ("saida.", "output."))


def from_training(weights):
    renamed = {}
    for key, value in weights.items():
        for old, new in TRAINING_NAMES:
            if key.startswith(old):
                key = new + key[len(old):]
                break
        renamed[key] = value
    return renamed
