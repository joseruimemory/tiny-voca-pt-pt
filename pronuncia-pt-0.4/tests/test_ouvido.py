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


    def test_molho_044(self):
        # 0.4.4 (30 Nov 2026): o verbo molhar nas formas de tónica aberta (e o molhe) sempre abertos; 0.4.5: o «de molho»
        # (pôr, deixar, ficar, estar de molho) é fechado, como no Priberam e no Wiktionary
        casos = {"A chuva molha tudo.": "mˈɔʎɐ", "Não molhes os pés.": "mˈɔʎɨz", "Eles molham o pão.": "mˈɔʎɐ̃ʊ̃",
                 "Molho o pão no café.": "mˈɔʎu", "Eu molho o pão.": "mˈɔʎu", "Não molho o pão.": "mˈɔʎu",
                 "Pus o feijão de molho.": "mˈoʎu", "Deixa a roupa de molho em água fria.": "mˈoʎu",
                 "O bacalhau fica de molho dois dias.": "mˈoʎu", "Estou de molho com gripe.": "mˈoʎu", "Ainda tens aquele bacalhau de molho?": "mˈoʎu",
                 "O melhor é deixá-las de molho numa mistura.": "mˈoʎu", "Molhe um pano em vinagre.": "mˈɔʎɨ", "Tenho um frasco de molho.": "mˈoʎu", "Pus um fio de molho.": "mˈoʎu",
                 "O molhe do porto.": "mˈɔʎɨ", "Um molho de chaves.": "mˈɔʎu", "Os molhos de lenha.": "mˈɔʎuʒ",
                 "Gosto de molho picante.": "mˈoʎu", "Comprei um frasco de molho.": "mˈoʎu", "Um pouco de molho.": "mˈoʎu",
                 "O cheiro de molho enche a casa.": "mˈoʎu", "Molho de tomate caseiro.": "mˈoʎu", "Prova o molho.": "mˈoʎu",
                 "Os molhos de tomate.": "mˈoʎuʒ",
                 # 0.4.6: o «de molho» seguido de «de» continua fechado; o feixe com erva continua aberto
                 "Pôr o bacalhau de molho de véspera.": "mˈoʎu", "Deixa o grão de molho de um dia para o outro.": "mˈoʎu",
                 "Um molho de coentros.": "mˈɔʎu"}
        for texto, palavra in casos.items():
            self.assertIn(palavra, p.fonemas(texto), texto)

    def test_padeiro_046(self):
        # 0.4.6 (1 Dez 2026): o a pretónico aberto de «padeiro» e «padaria», da crase
        casos = {"O padeiro chega cedo.": "padˈɐjɾu", "As padeiras.": "padˈɐjɾɐʃ", "A padaria abre às sete.": "padɐɾˈiɐ"}
        for texto, palavra in casos.items():
            self.assertIn(palavra, fon(texto).split(), texto)


    def test_o_aberto_045(self):
        # 0.4.5 (30 Nov 2026): o «o» tónico aberto das formas rizotónicas de -olher e de olhar e das palavras em -ola, -ole e
        # -olhe (o Priberam e o Wiktionary); ficam fechados a 1.ª pessoa e o conjuntivo de -olher, o nome «olho» e a cebola
        abertos = {"Ele escolhe sempre o melhor.": "ɨʃkˈɔʎɨ", "Eles escolhem.": "ɨʃkˈɔʎɐ̃j", "Ela recolhe a roupa.": "ʁɨkˈɔʎɨ",
                   "O gato encolhe-se.": "ẽkˈɔʎɨ", "A casa acolhe todos.": "ɐkˈɔʎɨ", "Ele colhe as uvas.": "kˈɔʎɨ",
                   "Para onde olhas?": "ˈɔʎɐʃ", "Olhe bem.": "ˈɔʎɨ", "Eu olho para o mar.": "ˈɔʎu", "Olho para ti.": "ˈɔʎu",
                   "O pão está mole.": "mˈɔlɨ", "A mola partiu.": "mˈɔlɐ", "A cola secou.": "kˈɔlɐ", "Ele cola o cartaz.": "kˈɔlɐ",
                   "Usa uma sola de borracha.": "sˈɔlɐ", "Bebeu um gole de água.": "ɡˈɔlɨ", "Ele engole tudo.": "ẽɡˈɔlɨ",
                   "Eu sempre molho o pão no café.": "mˈɔʎu", "Molho-me na chuva.": "mˈɔʎu", "Um molho de salsa.": "mˈɔʎu"}
        fechados = {"Eu escolho este.": "ɨʃkˈoʎu", "Foi uma boa escolha.": "ɨʃkˈoʎɐ", "Que ele escolha bem.": "ɨʃkˈoʎɐ",
                    "Vou colher as uvas.": "kuʎˈeɾ", "Tenho um olho vermelho.": "ˈoʎu", "A cebola e as cebolas.": "sɨbˈolɐ",
                    "O molho de amendoim é picante.": "mˈoʎu", "Ponho molho a ferver.": "mˈoʎu", "Há molho a mais.": "mˈoʎu",
                    "O molho a ferver.": "mˈoʎu", "Nos molhos de tomate.": "mˈoʎuʒ", "Uma folha e uma rolha.": "fˈoʎɐ",
                    "Perdeu o controle.": "kõtɾˈolɨ", "Está fora de controle.": "kõtɾˈolɨ", "Eu não tinha controle.": "kõtɾˈolɨ",
                    "Sem controle nenhum.": "kõtɾˈolɨ", "Uma ampola de vidro.": "ɐ̃pˈolɐ", "Ele arrolhe a garrafa.": "ɐʁˈoʎɨ"}
        # os plurais com metafonia que o Priberam dá abertos; os que ele dá com as duas leituras ficam fechados
        for texto, palavra in {"Os poços secaram.": "pˈɔsuʃ", "Os caroços da azeitona.": "kɐɾˈɔsuʒ", "Os ossos e os jogos.": "ˈɔsuz",
                               "Os povos e os fornos.": "pˈɔvuz", "Os famosos chegaram.": "fɐmˈɔzuʃ"}.items():
            self.assertIn(palavra, fon(texto).split(), texto)
        # os adjectivos em -oso: plural e feminino abertos, o singular fechado; os nomes esposa e raposa fechados
        for texto, palavra in {"Uma sopa gostosa.": "ɡuʃtˈɔzɐ", "Umas crianças teimosas.": "tɐjmˈɔzɐʃ", "Uns dias chuvosos.": "ʃuvˈɔzuʃ"}.items():
            self.assertIn(palavra, fon(texto).split(), texto)
        for texto, palavra in {"Um dia chuvoso.": "ʃuvˈozu", "A esposa dele.": "ɨʃpˈozɐ", "A raposa fugiu.": "ʁɐpˈozɐ", "Os esposos.": "ɨʃpˈozuʃ"}.items():
            self.assertIn(palavra, fon(texto).split(), texto)
        for texto, palavra in {"Os almoços de domingo.": "ɐlmˈosuʒ", "Todos os dias.": "tˈoduz", "Os acordos.": "ɐkˈoɾduʃ"}.items():
            self.assertIn(palavra, fon(texto).split(), texto)
        # a tónica é outra quando há acento gráfico antes do -ol-: nada se abre (sêmola, pérola)
        self.assertIn("sˈemulɐ", fon("Um pudim de sêmola.").split())
        self.assertIn("pˈɛɾulɐ", fon("Uma pérola.").split())
        abertos.update({"Que ele controle tudo.": "kõtɾˈɔlɨ", "Não se controle.": "kõtɾˈɔlɨ", "Espero que controle a febre.": "kõtɾˈɔlɨ",
                        "É preciso que o controle bem.": "kõtɾˈɔlɨ", "Eles controlam o jogo.": "kõtɾˈɔlɐ̃ʊ̃"})
        for casos in (abertos, fechados):
            for texto, palavra in casos.items():
                self.assertIn(palavra, fon(texto).split(), texto)


if __name__ == "__main__":
    unittest.main()
