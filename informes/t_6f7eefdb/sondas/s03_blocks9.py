# -*- coding: utf-8 -*-
import sys, os, json
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool

ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
# tramos
tramos, ini, prev = [], tp[0], tp[0]
for i in tp[1:]:
    if i == prev + 1:
        prev = i; continue
    tramos.append((ini, prev)); ini = prev = i
tramos.append((ini, prev))
bloques, sueltos = [], []
for a, b in tramos:
    k = a
    while k + 8 <= b:
        bloques.append(list(range(k, k + 9))); k += 9
    sueltos.extend(range(k, b + 1))
print("tramos", len(tramos), "bloques9", len(bloques), "sueltos", sueltos)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bin_data, idx[i], i)
    t = textpool.parse(i, blob)
    textos = t.textos(blob)
    ne = [r for r, s in enumerate(textos) if s]
    info[i] = {"count": t.count, "size": len(blob), "ne": len(ne),
               "bytes": sum(len(s.encode()) for s in textos if s),
               "maxlen": max((len(s.encode()) for s in textos), default=0),
               "mapa": ne, "lang": censo300.idioma(i)}
res = []
for b in bloques:
    es = b[5]
    res.append({"start": b[0], "end": b[-1], "count": info[b[0]]["count"],
                "ne": [info[i]["ne"] for i in b],
                "bytes_es": info[es]["bytes"], "bytes_all": sum(info[i]["bytes"] for i in b),
                "maxlen_es": info[es]["maxlen"], "maxlen_all": max(info[i]["maxlen"] for i in b),
                "size_sum": sum(info[i]["size"] for i in b),
                "mapa_igual": len({tuple(info[i]["mapa"]) for i in b}) == 1,
                "lang": [info[i]["lang"] for i in b]})
json.dump({"bloques": res, "sueltos": sueltos,
           "sueltos_info": {str(i): {k: v for k, v in info[i].items() if k != "mapa"} for i in sueltos}},
          open(KIT + "/informes/t_6f7eefdb/out/blocks9.json", "w"), indent=0)
print("total bytes es bloques", sum(r["bytes_es"] for r in res))
print("bloques con mapa igual", sum(1 for r in res if r["mapa_igual"]), "/", len(res))
for r in sorted(res, key=lambda z: (z["count"], z["start"])):
    print(f"{r['start']:5d}-{r['end']:5d} count={r['count']:5d} ne(es)={r['ne'][5]:4d} ne(jp)={r['ne'][0]:4d} bytes_es={r['bytes_es']:7d} maxlen_es={r['maxlen_es']:4d} mapa_igual={r['mapa_igual']} lang0={r['lang'][0]}")
