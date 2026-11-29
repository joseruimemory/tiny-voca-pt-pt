"""Constrói pronuncia_pt/pronunciadas.txt, as formas em que o c ou o p antes de c, ç, t se dizem em Portugal, e
pronuncia_pt/br-pt.tsv, as grafias brasileiras que lhes tiram essa consoante («seção» → «secção») (24 Nov 2026).

O dicionário Hunspell AO do Natura (pt_PT 20251001, Universidade do Minho) segue o Acordo de 1990, que em Portugal só
deixou o c e o p que se pronunciam: «adaptar», «optar», «facto», «secção», «ficção», «lactose», «egípcio», «núpcias».
Uma forma entra em pronunciadas.txt se:
  1. está no dicionário AO, com as flexões todas (expandidas pelas regras de afixos, como em natura_ao.py), e tem um
     c ou p depois de vogal e antes de c, ç, t (a mesma MUDA de natura_ao.py);
  2. não é uma das duplas facultativas que o Acordo deixou («sector»/«setor», «característica»/«caraterística»,
     «contacto»/«contato»): nenhuma forma sem uma dessas consoantes está no dicionário AO sem estar no pré-AO, nem
     vem como pré-AO facultativa no ao90.tsv. Nessas a consoante oscila, e o pronuncia-pt fica como estava
     (_PRONUNCIADAS decide); a lista delas sai em pronunciadas-facultativas.txt, para decidir de ouvido;
  3. não é nome estrangeiro ou sigla que lá está por acaso (EXCLUIR).
As partes com hífen entram em separado, porque o pronuncia-pt parte as palavras no hífen.

br-pt.tsv: as formas brasileiras da família de «secção» (BR «seção», «secional», «secionar»), feitas das formas de
pronunciadas.txt que lhe pertencem, tirando o primeiro c; só entram as que não são palavra em nenhum dos dicionários.
É a única família do corpus (v3, 24 Nov 2026) em que o Brasil escreve sem a consoante que Portugal diz; «fato»
(«facto» no Brasil) fica de fora porque em Portugal é outra palavra, e «contato» é dupla facultativa no AO.
Uso: python3 ferramentas/pronunciadas.py dados/natura pronuncia_pt   (na pasta do pronuncia-pt)"""
import glob, itertools, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from natura_ao import MUDA, expandir

EXCLUIR = {"fibonacci", "javascript", "postscript", "ipc", "baptiste", "victor", "victoria", "victória"}
FAMILIA_BR = re.compile(r"^(?:sub|bis)?sec(?:ç|cion)")


def main():
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    ao, _, _ = expandir(glob.glob(str(pasta / "ao/*/pt_PT.dic"))[0], glob.glob(str(pasta / "ao/*/pt_PT.aff"))[0])
    pre, _, _ = expandir(glob.glob(str(pasta / "preao/*/pt_PT-preao.dic"))[0], glob.glob(str(pasta / "preao/*/pt_PT-preao.aff"))[0])
    ao = {x for f in ao for x in f.split("-") if x}
    pre = {x for f in pre for x in f.split("-") if x}
    fac_tsv = {c[1] for c in (l.rstrip("\n").split("\t") for l in open(saida / "ao90.tsv", encoding="utf-8"))
               if len(c) > 2 and c[2] == "facultativo"}
    com = {f for f in ao if MUDA.search(f)}
    fac = {f for f in com if f in fac_tsv}
    for f in com:
        pos = [m.start() for m in MUDA.finditer(f)]
        for k in range(1, len(pos) + 1):
            for sub in itertools.combinations(pos, k):
                a = "".join(ch for i, ch in enumerate(f) if i not in sub)
                if a in ao and a not in pre: fac.add(f)
    pron = sorted(com - fac - EXCLUIR)
    cab = ("# Formas em que o c ou o p antes de c, ç, t se dizem em Portugal («secção», «adaptar», «facto»), uma por\n"
           "# linha, em minúsculas. Gerado por ferramentas/pronunciadas.py a partir do dicionário Hunspell AO 1990 do Natura\n"
           "# (pt_PT 20251001, Universidade do Minho; GPL/LGPL/MPL): as formas do dicionário AO, flexões incluídas, com\n"
           "# essa consoante depois de vogal, tiradas as duplas facultativas do Acordo (sector/setor) e alguns nomes\n"
           "# estrangeiros. Lido por _mudas() em pronuncia_pt/__init__.py.\n")
    (saida / "pronunciadas.txt").write_text(cab + "\n".join(pron) + "\n", encoding="utf-8")
    (saida.parent / "ferramentas" / "pronunciadas-facultativas.txt").write_text(
        "# Duplas facultativas do Acordo com c/p antes de c, ç, t (as formas com a consoante): o pronuncia-pt deixa-as\n"
        "# como estavam (_PRONUNCIADAS). Gerado por ferramentas/pronunciadas.py, para rever de ouvido.\n"
        + "\n".join(sorted(fac)) + "\n", encoding="utf-8")
    br = {}
    for f in pron:
        if not FAMILIA_BR.match(f): continue
        m = MUDA.search(f); a = f[:m.start()] + f[m.start() + 1:]
        if a not in ao and a not in pre: br[a] = f
    with open(saida / "br-pt.tsv", "w", encoding="utf-8") as o:
        o.write("# Grafias brasileiras sem a consoante que Portugal diz → forma portuguesa («seção» → «secção»). Gerado por\n"
                "# ferramentas/pronunciadas.py (família de «secção», do dicionário AO do Natura). Colunas: br, pt.\n")
        for a in sorted(br): o.write(f"{a}\t{br[a]}\n")
    print("com consoante no AO:", len(com), " facultativas:", len(fac), " pronunciadas:", len(pron), " BR→PT:", len(br))


if __name__ == "__main__":
    main()
