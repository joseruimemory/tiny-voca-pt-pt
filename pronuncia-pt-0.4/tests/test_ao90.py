"""Testes da 0.4.0: a grafia do Acordo de 1990 lê-se como a de antes (24 Nov 2026).
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unicodedata
import unittest
import pronuncia_pt as p

# (AO 1990, pré-AO): têm de dar os mesmos fonemas
PARES = [("fatura", "factura"), ("faturas", "facturas"), ("arquiteto", "arquitecto"), ("arquitetos", "arquitectos"),
         ("atual", "actual"), ("atualmente", "actualmente"), ("ação", "acção"), ("ações", "acções"),
         ("direção", "direcção"), ("diretor", "director"), ("diretora", "directora"), ("projeto", "projecto"),
         ("aspeto", "aspecto"), ("correto", "correcto"), ("correta", "correcta"), ("corretamente", "correctamente"),
         ("exato", "exacto"), ("exatamente", "exactamente"), ("ótimo", "óptimo"), ("adotar", "adoptar"),
         ("adotámos", "adoptámos"), ("atuar", "actuar"), ("receção", "recepção"), ("exceção", "excepção"),
         ("perspetiva", "perspectiva"), ("conceção", "concepção"), ("espetáculo", "espectáculo"),
         ("coleção", "colecção"), ("eletricidade", "electricidade"), ("objetivo", "objectivo"), ("noturno", "nocturno"),
         ("batismo", "baptismo"), ("infeção", "infecção"), ("seleção", "selecção"), ("selecionar", "seleccionar"),
         ("setor", "sector"), ("setores", "sectores"), ("coação", "coacção"), ("atos", "actos"), ("reta", "recta")]

# ficam como estão: a consoante diz-se em Portugal, ou a forma sem ela é outra palavra
FICAM = {"facto": "f ˈa k t u", "fato": "f ˈa t u", "pacto": "p ˈa k t u", "pato": "p ˈa t u",
         "compacto": "k õ p ˈa k t u", "ficção": "f i k s ˈɐ̃ʊ̃", "convicção": "k õ v i k s ˈɐ̃ʊ̃",
         "apto": "ˈa p t u", "rato": "ʁ ˈa t u", "retrato": "ʁ ɨ t ɾ ˈa t u", "crítica": "k ɾ ˈi t i k ɐ",
         "colete": "k u l ˈe t ɨ", "contacto": "k õ t ˈa k t u", "ártico": "ˈa ɾ t i k u",
         "acupuntura": "ɐ k u p ũ t ˈu ɾ ɐ"}


def fon(w):
    """Os fonemas da palavra, em NFC (o pronuncia-pt escreve o til de «õ» à parte)."""
    return unicodedata.normalize("NFC", " ".join(("ˈ" if a else "") + f for f, a in p._palavra(w)))


class TestAO90(unittest.TestCase):
    def test_versao(self):
        self.assertEqual(p.VERSAO, "0.4.6")

    def test_pares_iguais(self):
        for ao, pre in PARES:
            with self.subTest(ao=ao):
                self.assertEqual(fon(ao), fon(pre))

    def test_vogal_aberta(self):
        self.assertEqual(fon("fatura"), "f a t ˈu ɾ ɐ")
        self.assertEqual(fon("arquiteto"), "ɐ ɾ k i t ˈɛ t u")
        self.assertEqual(fon("direção"), "d i ɾ ɛ s ˈɐ̃ʊ̃")
        self.assertEqual(fon("atual"), "a t w ˈa l")
        self.assertEqual(fon("adotar"), "ɐ d ɔ t ˈa ɾ")

    def test_ficam(self):
        for w, f in FICAM.items():
            with self.subTest(w=w):
                self.assertEqual(fon(w), unicodedata.normalize("NFC", f))

    def test_duplas_sem_a_consoante(self):
        # «caraterística»: sem o k que «característica» tem nas regras, e com o a aberto
        self.assertEqual(fon("caraterística"), "k ɐ ɾ a t ɨ ɾ ˈi ʃ t i k ɐ")
        self.assertEqual(fon("característica"), "k ɐ ɾ ɐ k t ɨ ɾ ˈi ʃ t i k ɐ")
        self.assertEqual(fon("setor"), "s ɛ t ˈo ɾ")

    def test_hifen_e_frase(self):
        self.assertEqual(p.fonemas("Vou faturá-lo já."), p.fonemas("Vou facturá-lo já."))
        self.assertEqual(p.fonemas("O diretor do projeto atual."), p.fonemas("O director do projecto actual."))

    def test_mapa(self):
        self.assertGreater(len(p._AO), 5000)
        for w in ("fato", "pato", "rato", "retrato", "crítica", "colete", "contrato", "corretor"):
            self.assertNotIn(w, p._AO)


if __name__ == "__main__":
    unittest.main()
