"""Testes dos acentos que o Acordo tirou («flavonoides» saía com o o fechado).
Corre com: PYTHONPATH=. python -m unittest discover -s tests"""
import unittest
import pronuncia_pt as p

PARES = [("heroico", "heróico"), ("heroicas", "heróicas"), ("asteroide", "asteróide"), ("jiboia", "jibóia"),
         ("boia", "bóia"), ("joia", "jóia"), ("paranoico", "paranóico"), ("paranoia", "paranóia"),
         ("estoico", "estóico"), ("polos", "pólos"), ("introito", "intróito"), ("leem", "lêem")]


class TestAcentos(unittest.TestCase):
    def test_pares(self):
        for ao, pre in PARES:
            with self.subTest(ao=ao):
                self.assertEqual(p.fonemas(ao), p.fonemas(pre))

    def test_oide_fora_do_dicionario(self):
        # «flavonoides» não está no Natura: vai pela terminação grega, com o ói aberto
        self.assertEqual(p.fonemas("flavonoides"), "flɐvunˈɔjdɨʃ")
        self.assertEqual(p.fonemas("flavonoides"), p.fonemas("flavonóides"))

    def test_homografos_ficam(self):
        # só o contexto os separa: ficam fora do mapa (ao90-acentos-colisoes.tsv)
        for w in ("para", "pelo", "pelos", "polo", "coa"):
            self.assertNotIn(w, p._AO)
        self.assertEqual(p.fonemas("apoio"), "ɐpˈoju")


if __name__ == "__main__":
    unittest.main()
