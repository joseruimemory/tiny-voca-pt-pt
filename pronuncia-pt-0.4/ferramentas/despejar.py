"""Fonemas de cada palavra do corpus v3 (frases.tsv, coluna texto) pela versão do pronuncia_pt que o sys.path der."""
import csv, json, re, sys, collections
from pathlib import Path
import pronuncia_pt as p
T = Path.home() / "Projects/tiny-voca-ptpt/v3/frases.tsv"
fr = list(csv.DictReader(open(T, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))
pal = collections.Counter(); frase = {}
for r in fr:
    frase[r["id"]] = p.fonemas(r["texto"])
    for w in p._ortografia(p._normalizar(r["texto"])): pal[w] += 1
json.dump({"versao": p.VERSAO, "frase": frase, "palavra": {w: [n, " ".join(("ˈ" if a else "") + f for f, a in p._palavra(w))] for w, n in pal.items()}},
          open(sys.argv[1], "w"), ensure_ascii=False)
print(p.VERSAO, len(frase), len(pal))
