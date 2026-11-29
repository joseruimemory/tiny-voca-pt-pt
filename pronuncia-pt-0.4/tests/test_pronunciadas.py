"""Testes do c e do p que se dizem em Portugal («secção» é sɛkˈsɐ̃w, o c ouve-se).
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unicodedata
import unittest
import pronuncia_pt as p


def fon(w):
    return unicodedata.normalize("NFC", " ".join(("ˈ" if a else "") + f for f, a in p._palavra(w)))


# a consoante diz-se (o dicionário AO guardou-a), e o e/o antes dela abre
DITAS = {"secção": "s ɛ k s ˈɐ̃ʊ̃", "secções": "s ɛ k s ˈõ j S", "seção": "s ɛ k s ˈɐ̃ʊ̃", "seções": "s ɛ k s ˈõ j S",
         "seccional": "s ɛ k s j u n ˈa l", "secional": "s ɛ k s j u n ˈa l",
         "adaptar": "ɐ d ɐ p t ˈa ɾ", "optar": "ɔ p t ˈa ɾ", "opção": "ɔ p s ˈɐ̃ʊ̃", "facto": "f ˈa k t u",
         "ficção": "f i k s ˈɐ̃ʊ̃", "lactose": "l ɐ k t ˈo z ɨ", "adepto": "ɐ d ˈɛ p t u", "hectare": "ɛ k t ˈa ɾ ɨ",
         "intelectual": "ĩ t ɨ l ɛ k t w ˈa l", "núpcias": "n ˈu p s j ɐ S"}
# a consoante cala-se, e a vogal antes dela abre
CALADAS = {"acção": "a s ˈɐ̃ʊ̃", "óptimo": "ˈɔ t i m u", "director": "d i ɾ ɛ t ˈo ɾ", "factura": "f a t ˈu ɾ ɐ",
           "factor": "f a t ˈo ɾ"}


class TestPronunciadas(unittest.TestCase):
    def test_ditas(self):
        for w, f in DITAS.items():
            with self.subTest(w=w):
                self.assertEqual(fon(w), unicodedata.normalize("NFC", f))

    def test_caladas(self):
        for w, f in CALADAS.items():
            with self.subTest(w=w):
                self.assertEqual(fon(w), unicodedata.normalize("NFC", f))

    def test_brasileiras(self):
        # a grafia brasileira lê-se como a portuguesa, com o c dito
        self.assertEqual(p.fonemas("A seção de desporto."), p.fonemas("A secção de desporto."))
        self.assertEqual(p._BR_PT["seções"], "secções")

    def test_facultativas(self):
        # duplas do Acordo: fica como estava. «sector» cala o c (como «setor»); «característica» diz o k pela lista
        # à mão (_PRONUNCIADAS), e «caraterística» não; nenhuma está em pronunciadas.txt
        self.assertEqual(fon("sector"), fon("setor"))
        self.assertEqual(fon("característica"), "k ɐ ɾ ɐ k t ɨ ɾ ˈi ʃ t i k ɐ")
        for w in ("sector", "característica", "intersecção", "infecta"):
            self.assertFalse(w in p.PRONUNCIADAS, w)

    def test_lista(self):
        self.assertGreater(len(p.PRONUNCIADAS), 2000)
        for w in ("secção", "adaptar", "egípcio", "lactose", "pacto"):
            self.assertIn(w, p.PRONUNCIADAS)
        for w in ("acção", "director", "fato", "seção"):
            self.assertFalse(w in p.PRONUNCIADAS, w)


if __name__ == "__main__":
    unittest.main()
