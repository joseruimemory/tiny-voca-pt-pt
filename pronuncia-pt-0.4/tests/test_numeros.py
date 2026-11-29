"""Testes dos números que guardam a vogal aberta da base («novecentos» saía «nuvecentos»).
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unittest
import pronuncia_pt as p

PALAVRAS = {"novecentos": "nɔvɨsˈẽtuʃ", "novecentas": "nɔvɨsˈẽtɐʃ", "setecentos": "sɛtɨsˈẽtuʃ",
            "setecentas": "sɛtɨsˈẽtɐʃ", "quatrocentos": "kwatɾusˈẽtuʃ", "quatrocentas": "kwatɾusˈẽtɐʃ",
            "oitocentos": "ojtusˈẽtuʃ", "oitocentas": "ojtusˈẽtɐʃ", "oitenta": "ojtˈẽtɐ",
            "dezassete": "dɨzɐsˈɛtɨ", "dezanove": "dɨzɐnˈɔvɨ"}


class TestNumeros(unittest.TestCase):
    def test_palavras(self):
        for w, f in PALAVRAS.items():
            with self.subTest(w=w):
                self.assertEqual(p.fonemas(w), f)

    def test_algarismos(self):
        # os algarismos passam a extenso antes da pronúncia, e apanham a mesma correcção
        self.assertEqual(p.fonemas("Em 1942 custava 790 euros."), p.fonemas(
            "Em mil novecentos e quarenta e dois custava setecentos e noventa euros."))
        self.assertIn("nɔvɨsˈẽtuz", p.fonemas("Em 1942 custava"))
        self.assertIn("dɨzɐnˈɔvɨ", p.fonemas("Às 19h17."))
        self.assertIn("dɨzɐsˈɛtɨ", p.fonemas("Às 19h17."))
        self.assertIn("kwatɾusˈẽtuz", p.fonemas("Custa 400 €."))
        self.assertIn("ojtˈẽtɐ", p.fonemas("Tem 80 anos."))

    def test_ficam_reduzidas(self):
        # as fontes dão-nas com a pretónica reduzida
        self.assertEqual(p.fonemas("setenta"), "sɨtˈẽtɐ")
        self.assertEqual(p.fonemas("noventa"), "nuvˈẽtɐ")
        self.assertEqual(p.fonemas("sessenta"), "sɨsˈẽtɐ")
        self.assertEqual(p.fonemas("trezentos"), "tɾɨzˈẽtuʃ")
        self.assertEqual(p.fonemas("seiscentos"), "sɐjʃsˈẽtuʃ")

    def test_versao(self):
        self.assertEqual(p.VERSAO, "0.4.3")


if __name__ == "__main__":
    unittest.main()
