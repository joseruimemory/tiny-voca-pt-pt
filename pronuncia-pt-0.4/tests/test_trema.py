"""Testes do u dito de «qu»/«gu» antes de e e i («sequela» saía «sekela»).
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unicodedata
import unittest
import pronuncia_pt as p


def fon(w):
    return unicodedata.normalize("NFC", " ".join(("ˈ" if a else "") + f for f, a in p._palavra(w)))


DITO = {"sequela": "s ɨ k w ˈɛ l ɐ", "frequente": "f ɾ ɨ k w ˈẽ t ɨ", "cinquenta": "s ĩ k w ˈẽ t ɐ",
        "tranquilo": "t ɾ ɐ̃ k w ˈi l u", "aguentar": "ɐ ɡ w ẽ t ˈa ɾ", "pinguim": "p ĩ ɡ w ˈĩ",
        "bilingue": "b i l ˈĩ ɡ w ɨ", "linguística": "l ĩ ɡ w ˈi ʃ t i k ɐ", "ambiguidade": "ɐ̃ b i ɡ w i d ˈa d ɨ",
        "arguido": "ɐ ɾ ɡ w ˈi d u", "quinquénio": "k w ĩ k w ˈɛ n j u", "consequência": "k õ s ɨ k w ˈẽ s j ɐ",
        "sagui": "s ɐ ɡ w ˈi", "averiguei": "ɐ v ɨ ɾ i ɡ w ˈɐ j"}
CALADO = {"questão": "k ɨ ʃ t ˈɐ̃ʊ̃", "quente": "k ˈẽ t ɨ", "quilo": "k ˈi l u", "guerra": "ɡ ˈɛ ʁ ɐ",
          "guitarra": "ɡ i t ˈa ʁ ɐ", "aqui": "ɐ k ˈi", "quinta": "k ˈĩ t ɐ", "seguir": "s ɨ ɡ ˈi ɾ",
          "equinócio": "ɨ k i n ˈɔ s j u", "pinguinha": "p ĩ ɡ ˈi ɲ ɐ", "praguento": "p ɾ ɐ ɡ ˈẽ t u"}


class TestTrema(unittest.TestCase):
    def test_dito(self):
        for w, f in DITO.items():
            with self.subTest(w=w):
                self.assertEqual(fon(w), unicodedata.normalize("NFC", f))

    def test_calado(self):
        for w, f in CALADO.items():
            with self.subTest(w=w):
                self.assertEqual(fon(w), unicodedata.normalize("NFC", f))

    def test_duvidosas_calam(self):
        # Portugal hesita: fica o u calado até se decidir de ouvido (ferramentas/trema-duvidosas.txt)
        for w in ("antiguidade", "equidade", "líquido", "sequestro"):
            self.assertNotIn(w, p._TREMA)


if __name__ == "__main__":
    unittest.main()
