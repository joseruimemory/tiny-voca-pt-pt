"""The wave head (tiny-voca-pt-pt 2.0, 29 Nov 2026): untrained it is the identity, and attached to a voice it changes
that voice only."""
import unittest
import torch
from tiny_voca.config import Config
from tiny_voca.model import TinyVoca
from tiny_voca.wave_head import WaveHead, from_training


class WaveHeadTests(unittest.TestCase):
    def test_untrained_head_is_the_identity(self):
        head = WaveHead().eval()
        wave = torch.randn(2, 40 * 256) * 0.1
        lengths = torch.tensor([40, 31])
        audible = (torch.arange(wave.shape[-1])[None] < (lengths * 256)[:, None]).float()
        out = head(wave, torch.randn(2, 40, 192), lengths)
        self.assertLess(float((out - wave * audible).abs().max()), 1e-5)

    def test_training_names_are_renamed(self):
        names = {"entrada.weight": 0, "norm_entrada.bias": 0, "blocos.0.dw.weight": 0, "saida.bias": 0, "norm.weight": 0}
        self.assertEqual(set(from_training(names)), {"input.weight", "input_norm.bias", "blocks.0.dw.weight", "output.bias", "norm.weight"})

    def test_attached_head_changes_its_voice_only(self):
        torch.manual_seed(0)
        c = Config()
        model = TinyVoca(c).eval()
        head = WaveHead(acoustic=c.channels, fft=c.n_fft, hop=c.hop)
        with torch.no_grad():
            head.output.weight.normal_(0, 0.05)
        voice = c.speakers[1]
        tokens = torch.randint(5, c.vocab_size, (1, 12)); stress = torch.zeros_like(tokens); lengths = torch.tensor([12])
        before = {v: model.synthesize(tokens, stress, lengths, torch.tensor([i]), seed=3)[0] for i, v in enumerate(c.speakers)}
        model.attach_wave_head({"speakers": [voice], "shape": {"acoustic": c.channels, "fft": c.n_fft, "hop": c.hop},
                                "weights": head.state_dict()})
        after = {v: model.synthesize(tokens, stress, lengths, torch.tensor([i]), seed=3)[0] for i, v in enumerate(c.speakers)}
        self.assertTrue(torch.equal(before[c.speakers[0]], after[c.speakers[0]]))
        self.assertFalse(torch.equal(before[voice], after[voice]))


if __name__ == "__main__":
    unittest.main()
