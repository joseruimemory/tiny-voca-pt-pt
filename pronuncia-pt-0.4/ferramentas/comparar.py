import json, sys, collections
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
dif_f = [i for i in a["frase"] if a["frase"][i] != b["frase"][i]]
dif_w = {w: (a["palavra"][w], b["palavra"][w][1]) for w in a["palavra"] if a["palavra"][w][1] != b["palavra"][w][1]}
print(a["versao"], "→", b["versao"], " frases que mudam:", len(dif_f), " palavras distintas que mudam:", len(dif_w),
      " ocorrências:", sum(v[0][0] for v in dif_w.values()))
for w, ((n, x), y) in sorted(dif_w.items(), key=lambda t: -t[1][0][0]): print(f"{n}\t{w}\t{x}\t→\t{y}")
