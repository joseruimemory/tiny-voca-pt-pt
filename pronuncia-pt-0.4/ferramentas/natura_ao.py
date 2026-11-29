"""Constrói o mapa AO 1990 → grafia de antes do Acordo, para as consoantes mudas (c, p antes de c, ç, t), a partir dos
dicionários Hunspell do projecto Natura (Universidade do Minho), pré-AO e AO, com as flexões todas (24 Nov 2026).

Um par «AO → pré-AO» só entra se a forma pré-AO tiver uma ou mais mudas que o Acordo tirou, e:
  estrito      a forma AO está no dicionário AO e não no pré-AO, e a pré-AO está no pré-AO e não no AO
               («fatura» → «factura»; assim «pato»/«pacto» e «fato»/«facto» nunca se cruzam)
  facultativo  o mesmo, mas a forma pré-AO continua no dicionário AO, porque o Acordo deixou as duas («setor» e
               «sector», «caraterística» e «característica»)
Segunda fonte, as anotações do próprio Natura: as entradas AO com PREAO90=, as pré-AO com AO90= e as duplas com
EQAO90= dão pares de lemas, que se expandem com as mesmas flags; um par de formas entra se as duas vierem do mesmo
lema e a AO não estiver no pré-AO (nem a pré-AO no AO, salvo nas duplas). Apanha o que falta a um dos dicionários
(o pré-AO não tem «correcto», só «correctivo»).
Uso: python3 -I natura_ao.py PASTA_NATURA SAIDA.tsv [--acentos]   (PASTA_NATURA com ao/ e preao/ desembrulhados;
escreve também ao90-acentos.tsv e ao90-acentos-colisoes.tsv ao lado; com --acentos, só esses)"""
import collections, glob, itertools, re, sys
from pathlib import Path


def ler_aff(f):
    """As regras de afixos: {flag: (tipo, cruza, [(tira, junta, condição)])}."""
    regras, linhas = {}, open(f, encoding="utf-8").read().splitlines()
    for l in linhas:
        c = l.split()
        if len(c) >= 4 and c[0] in ("SFX", "PFX") and c[3].isdigit() and len(c) == 4:
            regras[c[1]] = (c[0], c[2] == "Y", [])
        elif len(c) >= 5 and c[0] in ("SFX", "PFX") and c[1] in regras:
            tira = "" if c[2] == "0" else c[2]
            junta = "" if c[3] == "0" else c[3]
            assert "/" not in junta, l                     # o Natura não usa classes de continuação
            cond = "" if c[4] == "." else c[4]
            padrao = re.compile((cond + "$") if c[0] == "SFX" else ("^" + cond))
            regras[c[1]][2].append((tira, junta, padrao))
    return regras


def sufixar(p, entradas):
    for tira, junta, cond in entradas:
        if p.endswith(tira) and cond.search(p):
            yield p[:len(p) - len(tira)] + junta


def prefixar(p, entradas):
    for tira, junta, cond in entradas:
        if p.startswith(tira) and cond.search(p):
            yield junta + p[len(tira):]


def formas_de(raiz, flags, regras):
    """As formas de um lema: a raiz, as sufixadas, as prefixadas e as duas coisas."""
    sfx = [regras[f] for f in flags if f in regras and regras[f][0] == "SFX"]
    pfx = [regras[f] for f in flags if f in regras and regras[f][0] == "PFX"]
    base = {raiz}
    cruzam = {raiz}
    for _, cruza, e in sfx:
        novas = set(sufixar(raiz, e)); base |= novas
        if cruza: cruzam |= novas
    out = set(base)
    for _, cruza, e in pfx:
        out |= set(prefixar(raiz, e))
        if cruza:
            for b in cruzam: out |= set(prefixar(b, e))
    return {x.lower() for x in out}


def entradas(dic):
    """(raiz, flags, anotações) de cada linha do .dic."""
    for l in open(dic, encoding="utf-8").read().splitlines()[1:]:
        cab, _, morf = l.partition("\t")
        cab = cab.strip()
        if not cab: continue
        raiz, _, flags = cab.partition("/")
        yield raiz, flags, dict(re.findall(r"(PREAO90|EQAO90|AO90)=([^,\]$]*)", morf))


def expandir(dic, aff):
    """Todas as formas do dicionário, em minúsculas, e os pares de lemas anotados [(ao, pré-AO, flags, dupla)]."""
    regras = ler_aff(aff); formas = set(); anot = []
    for raiz, flags, a in entradas(dic):
        formas |= formas_de(raiz, flags, regras)
        for k, v in a.items():
            if not v or " " in v: continue
            if k == "PREAO90": anot.append((raiz, v, flags, False))
            elif k == "AO90": anot.append((v, raiz, flags, False))
            elif k == "EQAO90" and MUDA.search(raiz.lower()): anot.append((v, raiz, flags, True))
            elif k == "EQAO90": anot.append((raiz, v, flags, True))
    return formas, anot, regras


# só a muda depois de vogal: depois de consoante («árctico», «acupunctura») a vogal não muda, e as regras do
# pronuncia-pt diriam o k da forma pré-AO
MUDA = re.compile(r"(?<=[aeiouáàâãéêíóôõú])[cp](?=[cçt])")

# Colisões resolvidas à mão (24 Nov 2026): a forma AO é também forma pré-AO de outra palavra, mas a outra é rara e a
# leitura difere. «correto» é também «eu correto» de corretar (rara); «coação» é também a de coar. As outras colisões
# ficam de fora (fato/facto, pato/pacto, rato/rapto, retrato/retracto, crítica/críptica, colete/colecte,
# corretor de seguros/corrector, letão/leptão): ver ao90-colisoes.tsv.
FORCADOS = {"correto": "correcto", "correta": "correcta", "corretas": "correctas", "coação": "coacção",
            "coações": "coacções"}


def main():
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    ao, anot_ao, regras_ao = expandir(glob.glob(str(pasta / "ao/*/pt_PT.dic"))[0], glob.glob(str(pasta / "ao/*/pt_PT.aff"))[0])
    pre, anot_pre, _ = expandir(glob.glob(str(pasta / "preao/*/pt_PT-preao.dic"))[0], glob.glob(str(pasta / "preao/*/pt_PT-preao.aff"))[0])
    print("formas AO:", len(ao), " formas pré-AO:", len(pre), file=sys.stderr)
    pares = collections.defaultdict(set)                  # forma AO → {(pré-AO, tipo)}
    rejeitados = collections.Counter(); colisoes = set()
    for p in pre:
        pos = [m.start() for m in MUDA.finditer(p)]
        if not pos or "-" in p: continue
        for k in range(1, len(pos) + 1):
            for sub in itertools.combinations(pos, k):
                a = "".join(ch for i, ch in enumerate(p) if i not in sub)
                if a not in ao: continue
                if a in pre: rejeitados["a forma AO também é pré-AO (fato/facto)"] += 1; colisoes.add((a, p)); continue
                pares[a].add((p, "facultativo" if p in ao else "estrito"))
    por_dic = {a: set(v) for a, v in pares.items()}
    # a segunda fonte: os lemas anotados
    anotados = collections.defaultdict(set)
    for la, lp, flags, dupla in set(anot_ao + anot_pre):
        la, lp = la.lower(), lp.lower()
        if "-" in la or "-" in lp or not MUDA.search(lp): continue
        fa = formas_de(la, flags, regras_ao)
        for p in formas_de(lp, flags, regras_ao):
            pos = [m.start() for m in MUDA.finditer(p)]
            for k in range(1, len(pos) + 1):
                for sub in itertools.combinations(pos, k):
                    a = "".join(ch for i, ch in enumerate(p) if i not in sub)
                    if a not in fa or a in pre: continue
                    if p in ao and not dupla: continue
                    anotados[a].add((p, "facultativo" if (dupla or p in ao) else "estrito"))
    so_anot = {a: v for a, v in anotados.items() if a not in pares}
    so_dic = [a for a in pares if a not in anotados]
    for a, v in anotados.items(): pares[a] |= v
    print("pelos dicionários:", len(por_dic), " pelas anotações:", len(anotados), " só nas anotações:", len(so_anot),
          " só pelos dicionários:", len(so_dic), file=sys.stderr)
    print("  exemplos só nas anotações:", sorted(so_anot)[:: max(1, len(so_anot) // 25)], file=sys.stderr)
    print("  exemplos só pelos dicionários:", sorted(so_dic)[:: max(1, len(so_dic) // 25)], file=sys.stderr)
    for a, p in FORCADOS.items():
        assert (a, p) in colisoes, (a, p)
        pares[a].add((p, "estrito"))
    # o pronuncia-pt parte as palavras no hífen («faturá-lo» → «faturá», «lo»): os pares com hífen passam às partes
    pre_partes = {x for f in pre for x in f.split("-")}
    com_hifen = [a for a in pares if "-" in a]
    for a in com_hifen:
        for p, t in pares.pop(a):
            pa, pp = a.split("-"), p.split("-")
            if len(pa) != len(pp): continue
            for x, y in zip(pa, pp):
                if x != y and x not in pre_partes: pares[x].add((y, t))
    print("com hífen:", len(com_hifen), "→ partes; pares sem hífen:", len(pares), file=sys.stderr)
    ambiguos = {a: v for a, v in pares.items() if len({p for p, _ in v}) > 1}
    with open(saida, "w", encoding="utf-8") as f:
        f.write("# Mapa AO 1990 → pré-AO das consoantes mudas, gerado por ferramentas/natura_ao.py a partir dos dicionários\n"
                "# Hunspell do Natura (pt_PT 20251001 e pt_PT-preao 20251001; GPL/LGPL/MPL). Colunas: ao, pre_ao, tipo, fonte.\n")
        for a in sorted(pares):
            v = sorted(pares[a], key=lambda t: (t[1] != "estrito", t[0]))  # na dúvida, o estrito
            fonte = "+".join(x for x, d in (("dic", por_dic), ("anot", anotados), ("mão", FORCADOS)) if a in d) or "hífen"
            f.write(f"{a}\t{v[0][0]}\t{v[0][1]}\t{fonte}\n")
    c = collections.Counter(min(v, key=lambda t: t[1] != "estrito")[1] for v in pares.values())
    print("pares:", len(pares), dict(c), "ambíguos:", len(ambiguos), dict(rejeitados), file=sys.stderr)
    for a, v in list(ambiguos.items())[:30]: print("  ambíguo", a, sorted(v), file=sys.stderr)
    with open(saida.with_name("ao90-colisoes.tsv"), "w", encoding="utf-8") as f:
        f.write("# Formas AO que também são formas pré-AO de outra palavra («fato»/«facto»): ficam fora do mapa.\n")
        for a, p in sorted(colisoes): f.write(f"{a}\t{p}\n")


# Os acentos que o Acordo tirou e que mudam a leitura (24 Nov 2026): o ói aberto das graves («heróico» → «heroico»,
# «jóia», «bóia», «asteróide», «paranóia»), o ê de «crêem», «dêem», «lêem», «vêem», e os diferenciais («pára»,
# «pêlo», «pólo», «pêra»). A mesma regra de segurança das mudas: a forma AO está no dicionário AO e não no pré-AO, e a
# pré-AO no pré-AO e não no AO; as anotações PREAO90=/AO90= dão a segunda fonte. As colisões («para»: preposição e
# «pára» de parar; «pelo»: «pelo» e «pêlo») ficam fora e vão para ao90-acentos-colisoes.tsv, para decidir de ouvido.
SEM_ACENTO = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "â": "a", "ê": "e", "ô": "o"}


def sem_acentos(p):
    """As formas de p sem um ou mais dos acentos agudos e circunflexos."""
    pos = [i for i, ch in enumerate(p) if ch in SEM_ACENTO]
    for k in range(1, len(pos) + 1):
        for sub in itertools.combinations(pos, k):
            yield "".join(SEM_ACENTO[ch] if i in sub else ch for i, ch in enumerate(p))


def acentos(ao, pre, anot, regras_ao):
    pares, colisoes, fonte = {}, set(), {}
    for p in pre:
        if "-" in p or p in ao: continue
        for a in sem_acentos(p):
            if a not in ao: continue
            if a in pre: colisoes.add((a, p)); continue
            pares.setdefault(a, set()).add(p); fonte.setdefault(a, set()).add("dic")
    for la, lp, flags, dupla in set(anot):
        la, lp = la.lower(), lp.lower()
        if dupla or "-" in la or "-" in lp or la not in set(sem_acentos(lp)): continue
        fa = formas_de(la, flags, regras_ao)
        for p in formas_de(lp, flags, regras_ao):
            if p in ao: continue
            for a in sem_acentos(p):
                if a not in fa: continue
                if a in pre: colisoes.add((a, p)); continue
                pares.setdefault(a, set()).add(p); fonte.setdefault(a, set()).add("anot")
    return pares, colisoes, fonte


def main_acentos(pasta, saida):
    ao, anot_ao, regras_ao = expandir(glob.glob(str(pasta / "ao/*/pt_PT.dic"))[0], glob.glob(str(pasta / "ao/*/pt_PT.aff"))[0])
    pre, anot_pre, _ = expandir(glob.glob(str(pasta / "preao/*/pt_PT-preao.dic"))[0], glob.glob(str(pasta / "preao/*/pt_PT-preao.aff"))[0])
    pares, colisoes, fonte = acentos(ao, pre, anot_ao + anot_pre, regras_ao)
    ambiguos = {a: v for a, v in pares.items() if len(v) > 1}
    with open(saida.with_name("ao90-acentos.tsv"), "w", encoding="utf-8") as f:
        f.write("# Mapa AO 1990 → pré-AO dos acentos que o Acordo tirou e mudam a leitura («heroico» → «heróico», «leem» →\n"
                "# «lêem»), gerado por ferramentas/natura_ao.py dos dicionários do Natura (pt_PT 20251001 e pt_PT-preao\n"
                "# 20251001; GPL/LGPL/MPL), com a regra de segurança do ao90.tsv. Colunas: ao, pre_ao, tipo, fonte.\n")
        for a in sorted(pares):
            if a in ambiguos: continue
            f.write(f"{a}\t{min(pares[a])}\testrito\t{'+'.join(sorted(fonte[a]))}\n")
    with open(saida.with_name("ao90-acentos-colisoes.tsv"), "w", encoding="utf-8") as f:
        f.write("# Formas AO sem acento que também são outra palavra pré-AO («para»/«pára», «pelo»/«pêlo»), ou que vêm de\n"
                "# duas pré-AO: ficam fora do mapa; só o contexto as separa. Colunas: ao, pre_ao.\n")
        for a, p in sorted(colisoes | {(a, p) for a, v in ambiguos.items() for p in v}): f.write(f"{a}\t{p}\n")
    print("acentos: pares", len(pares) - len(ambiguos), " ambíguos", len(ambiguos), " colisões", len(colisoes), file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "--acentos":
        main_acentos(Path(sys.argv[1]), Path(sys.argv[2]))
    else:
        main()
        main_acentos(Path(sys.argv[1]), Path(sys.argv[2]))
