"""Testes das frases do teste de ouvido da 2.0 (28 Nov 2026): o que se ouviu mal no modelo final e o que o
pronuncia-pt pede. O «molho» já saía certo na 0.4.0 (o erro é do modelo, que aprendeu com um professor que diz
«mólho» nas duas); o «novecentos» passa a abrir na 0.4.1.
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unicodedata, unittest
import pronuncia_pt as p


def fon(t):
    return unicodedata.normalize("NFC", p.fonemas(t))


class TestOuvido(unittest.TestCase):
    def test_molho_par(self):
        f = fon("Trouxe um molho de lenha e o molho de tomate.").split()
        self.assertEqual(f[2], "mˈɔʎu")      # o feixe, aberto
        self.assertEqual(f[7], "mˈoʎu")      # o da cozinha, fechado

    def test_novecentos(self):
        self.assertIn("nɔvɨsˈẽtuz", fon("Em 1942 custava cinco escudos e dez centavos."))

    def test_amanha(self):
        # 0.4.2: o a inicial aberto, como em Portugal (/a.mɐˈɲɐ̃/); o «àmànhã» com as duas abertas é do Porto
        self.assertEqual(fon("Vens amanhã?"), "vˈɐ̃jz amɐɲˈɐ̃ ?")
        self.assertEqual(fon("manhã"), "mɐɲˈɐ̃")

    def test_resto_igual(self):
        # o que já se ouvia bem na 0.4.0 não muda
        self.assertEqual(fon("Tenho sede; vou à sede da junta beber água."),
                         "tˈɐɲu sˈedɨ ; vˈo a sˈɛdɨ dɐ ʒˈũtɐ bɨbˈeɾ ˈaɡwɐ .")
        self.assertEqual(fon("A seca deste ano foi grande. A roupa seca ao sol."),
                         "ɐ sˈekɐ dˈeʃtɨ ˈɐnu fˈoj ɡɾˈɐ̃dɨ . ɐ ʁˈopɐ sˈɛkɐ aw sˈɔl .")

    def test_homografos_043(self):
        # 0.4.3 (29 Nov 2026): «colher» aberta no nome e fechada no verbo; «gosto», «almoço», «acordo» fechados no nome e
        # abertos no verbo na 1.ª pessoa
        casos = {"Uma colher de sopa.": "kuʎˈɛɾ", "Pega na colher.": "kuʎˈɛɾ", "Duas colheres de açúcar.": "kuʎˈɛɾɨʒ",
                 "Vou colher as uvas.": "kuʎˈeɾ", "Estão a colher as uvas.": "kuʎˈeɾ",
                 "Eu gosto de ti.": "ɡˈɔʃtu", "Não gosto disso.": "ɡˈɔʃtu", "Gosto muito de música.": "ɡˈɔʃtu",
                 "Tenho muito gosto em conhecê-lo.": "ɡˈoʃtu", "O gosto é amargo.": "ɡˈoʃtu", "Tem bom gosto.": "ɡˈoʃtu", "Tinham o mesmo gosto.": "ɡˈoʃtu", "É a que eu mais gosto.": "ɡˈɔʃtu",
                 "Melhor sem colher do que sem sopa.": "kuʎˈɛɾ",
                 "O almoço está pronto.": "ɐlmˈosu", "Depois do almoço.": "ɐlmˈosu", "Eu almoço cedo.": "ɐlmˈɔsu",
                 "Não almoço hoje.": "ɐlmˈɔsu", "Chegámos a acordo.": "ɐkˈoɾdu", "O acordo ortográfico.": "ɐkˈoɾdu",
                 "Eu acordo cedo.": "ɐkˈɔɾdu", "Acordo cedo todos os dias.": "ɐkˈɔɾdu", "Quando acordo, tomo café.": "ɐkˈɔɾdu"}
        for texto, palavra in casos.items():
            self.assertIn(palavra, fon(texto).split(), texto)


if __name__ == "__main__":
    unittest.main()
