# -*- coding: utf-8 -*-
"""Compara el mapa de filas no vacias del bloque con columnas de tablas del MISMO count:
   S = {r : col(r) != 0}; Jaccard(S, ne). Busca coincidencia exacta o >=0.85."""
import sys, json, struct
from collections import defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bd, idx[i], i); t = textpool.parse(i, blob); tx = t.textos(blob)
    info[i] = frozenset(r for r, s in enumerate(tx) if s)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
REJ = {2358,2475,2484,3591,4131,4176,4932,4959,4374,4833,5094,5184,5202,4752,4761}
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1)); es = g[5] if len(g) == 9 else g[0]
    blocks.append({"start": b["start"], "end": b["end"], "N": b["count"], "ne": info[es], "rej": b["start"] in REJ})
TABS = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records": TABS[tid] = (s.count, s.stride)
for (tid, cnt, stride, ver, tail) in censo300.RECORDS64:
    TABS.setdefault(tid, (cnt, stride))
bycount = defaultdict(list)
for tid, (cnt, st) in TABS.items(): bycount[cnt].append(tid)
res = []
for B in blocks:
    ne = B["ne"]; N = B["N"]
    if len(ne) < 4: continue
    for tid in bycount.get(N, []):
        cnt, st = TABS[tid]
        blob = ktgl.unpack_entry(bd, idx[tid], tid)
        base = 64
        for off in range(0, max(1, st)):
            col = blob[base + off: base + cnt * st + off: st]
            if len(col) != cnt: continue
            S = frozenset(r for r, v in enumerate(col) if v)
            if not S: continue
            j = len(S & ne) / len(S | ne)
            if j >= 0.85:
                res.append((B["start"], B["end"], N, len(ne), tid, off, len(S), round(j, 3)))
    # tambien: comparar con tabla de pares #? no
print("pares mapa-columna Jaccard>=0.85:", len(res))
from collections import Counter
c = Counter(r[0] for r in res)
print("bloques:", len(c))
for r in sorted(res, key=lambda x: (-x[7], x[0]))[:120]:
    print("  blk %d-%d N=%d ne=%d <- #%d +%d |S|=%d J=%.2f" % r)
json.dump(res, open(KIT + "/informes/t_6f7eefdb/out/mapas.json", "w"))
