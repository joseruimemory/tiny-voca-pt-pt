"""Constrói pronuncia_pt/trema.txt: as formas em que o u de «qu»/«gu» antes de e ou i se diz em Portugal («sequela»
sɨˈkwɛlɐ, «frequente», «cinquenta», «tranquilo», «aguentar», «pinguim», «bilingue»), escritas com o trema que o
português perdeu em 1945 («seqüela») e que o pronuncia-pt lê como [kw]/[ɡw] (24 Nov 2026).

Fonte das formas: os dicionários Hunspell AO e pré-AO do Natura (pt_PT 20251001, Universidade do Minho), com as
flexões todas (expandidas como em natura_ao.py) e as partes com hífen em separado. Entram as formas que casam com uma
das RAIZES abaixo (feitas à mão, pela pronúncia de Portugal; onde Portugal e o Brasil divergem, segue-se Portugal),
menos as de FORA, e as formas dos verbos em -guar e -quar em que o u fica antes de e («averiguei», «apazigue»,
«adequei»), que é a vogal do radical e se diz. O u leva trema só no troço que a raiz apanha («quinquénio»: os dois).
As raízes em DUVIDOSAS (Portugal hesita, ou não se sabe ao certo) não entram: vão para ferramentas/trema-duvidosas.txt,
para decidir de ouvido. Uso: python3 ferramentas/trema.py dados/natura pronuncia_pt   (na pasta do pronuncia-pt)"""
import glob, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from natura_ao import expandir

V = "[eéêií]"
RAIZES = [rf"sequ(?=el)", rf"prequ(?=el)", rf"sequ(?=[eê]nci)", rf"sequ(?=ent)", rf"frequ(?=[eê]n)", rf"cinqu(?=ent)",
          rf"eloqu(?=[eê]n)", rf"delinqu(?={V})", rf"^equ(?=estr)", rf"^equ(?=in[oa]s?$)", rf"tranqu(?=il)",
          rf"quinqu(?=[eé]n)", rf"^qu(?=inq[uü][eé]n)", rf"^qu(?=inquag)", rf"^(?:des)?agu(?=ent)", rf"^ungu(?=ent)", rf"lingu(?=iç)",
          rf"pingu(?=i(?:m|ns)$|inzinh)", rf"lingu(?=es?$)", rf"lingu(?=ism)", rf"lingu(?=[ií]st)", rf"ambigu(?=idad)",
          rf"contigu(?=idad)", rf"exigu(?=idad)", rf"^(?:red)?argu(?={V})", rf"^sagu(?=i[ms]?$)", rf"iniqu(?=idad)",
          rf"ubiqu(?=idad)", rf"exequ(?=[ií]b|ív)"]
# formas que o Natura não tem
EXTRA = {"sagui", "saguis", "saguim", "saguins", "prequela", "prequelas"}
FORA = re.compile(r"argueir|linguet|cinquecent")
# Portugal hesita (ou o Natura não chega para decidir): ficam como estão, mudo o u, e vão para a lista das duvidosas
DUVIDOSAS = [r"antiguidad", r"^equidad", r"^inequidad", r"equidist", r"equitaç|equitativ", r"l[ií]quid", r"liquef",
             r"sequestr", r"sangu[ií]n", r"ensanguent", r"obliquidad", r"aqu[ií]fer|aqu[ií]col", r"linguin",
             r"^equ[ií]de", r"quinquilh", r"propinqu", r"sanguent"]


def main():
    pasta, saida = Path(sys.argv[1]), Path(sys.argv[2])
    ao, _, _ = expandir(glob.glob(str(pasta / "ao/*/pt_PT.dic"))[0], glob.glob(str(pasta / "ao/*/pt_PT.aff"))[0])
    pre, _, _ = expandir(glob.glob(str(pasta / "preao/*/pt_PT-preao.dic"))[0], glob.glob(str(pasta / "preao/*/pt_PT-preao.aff"))[0])
    formas = {x for f in ao | pre for x in f.split("-") if x} | EXTRA
    trema = {}
    for f in sorted(formas):
        if FORA.search(f): continue
        s = f
        for r in RAIZES:
            s = re.sub(r, lambda m: m[0][:-1] + "ü", s)
        if s != f: trema[f] = s
    # os verbos em -guar/-quar: as formas com o u antes de e, dos lemas do dicionário
    from natura_ao import entradas, ler_aff, formas_de
    for dic, aff in ((glob.glob(str(pasta / "ao/*/pt_PT.dic"))[0], glob.glob(str(pasta / "ao/*/pt_PT.aff"))[0]),):
        regras = ler_aff(aff)
        for raiz, flags, _ in entradas(dic):
            r = raiz.lower()
            if not re.search(r"[gq]uar$", r) or "-" in r: continue
            for x in formas_de(r, flags, regras):
                if re.search(r"[gq]u[eéê]", x) and x not in trema:
                    trema[x] = re.sub(r"([gq])u(?=[eéê])", r"\1ü", x)
    duv = sorted(f for f in formas if any(re.search(r, f) for r in DUVIDOSAS) and re.search(r"[gq]u[eéêií]", f))
    cab = ("# Formas em que o u de «qu»/«gu» antes de e ou i se diz em Portugal, com o trema que o lê como [kw]/[ɡw]:\n"
           "# forma, tab, forma com trema. Gerado por ferramentas/trema.py a partir dos dicionários Hunspell do Natura\n"
           "# (pt_PT 20251001 e pt_PT-preao 20251001, Universidade do Minho; GPL/LGPL/MPL) e de uma lista de raízes feita\n"
           "# à mão (sequela, frequente, cinquenta, tranquilo, aguentar, pinguim, bilingue, linguística, ambiguidade, arguir,\n"
           "# ...) mais os verbos em -guar/-quar. Lido por _palavra_regras() em pronuncia_pt/__init__.py.\n")
    with open(saida / "trema.tsv", "w", encoding="utf-8") as o:
        o.write(cab)
        for f in sorted(trema): o.write(f"{f}\t{trema[f]}\n")
    (saida.parent / "ferramentas" / "trema-duvidosas.txt").write_text(
        "# Formas com «qu»/«gu» antes de e/i em que Portugal hesita: o pronuncia-pt cala o u (como antes). Para\n"
        "# decidir de ouvido. Gerado por ferramentas/trema.py.\n" + "\n".join(duv) + "\n", encoding="utf-8")
    print("formas com trema:", len(trema), " duvidosas:", len(duv))
    raizes = {}
    for f, s in trema.items(): raizes.setdefault(re.sub(r"(s|a|o|as|os|es|mente)$", "", f)[:8], f)
    print(" ".join(sorted(raizes.values())))


if __name__ == "__main__":
    main()
