# -*- coding: utf-8 -*-
"""Mira las tablas de 16 B/fila version=0 candidatas (#1374, #1380...) y su relacion con bloques."""
import sys, json, struct
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rec64 = {t[0]: t for t in censo300.RECORDS64}
tp = sorted(i for i, _ in censo300.TEXTPOOL)
TP = {i: textpool.parse(i, ktgl.unpack_entry(bd, idx[i], i)) for i in [p for p in tp]} if False else None
# bloques9
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
mapas = json.load(open(KIT + "/informes/t_6f7eefdb/out/mapas.json"))
from collections import defaultdict
per = defaultdict(list)
for r in mapas:
    start, end, N, ne, tid, off, nS, j = r
    per[start].append((tid, off, j, nS, N, ne))
# tablas de 16 B candidatas
cands = sorted(set((r[4], r[5], r[2]) for r in mapas))
print("candidatos (tid, off, N):", len(cands))
tabs = {}
for tid, off, N in cands:
    if tid in rec64:
        t = rec64[tid]
        print("  #%d rec64 count=%d stride=%d version=%d tail=%d  (off=%d, N=%d)" % (tid, t[1], t[2], t[3], t[4], off, N))
    else:
        s = registry.TABLES.get(tid)
        print("  #%d registry? %s" % (tid, None if s is None else (s.kind, s.count, s.stride, s.version)))
# volcado hex de #1374, #1380
for tid in (1374, 1380, 1381, 1393, 1553, 1180):
    t = rec64.get(tid)
    if not t: print("#%d no rec64" % tid); continue
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    print("\n== #%d count=%d stride=%d ver=%d tail=%d len=%d ==" % (tid, t[1], t[2], t[3], t[4], len(blob)))
    print(blob[:64].hex())
    for r in range(min(8, t[1])):
        row = blob[64 + r*t[2]: 64 + (r+1)*t[2]]
        print(r, row.hex(), [struct.unpack_from('<I', row, o)[0] for o in range(0, t[2], 4)])
