# -*- coding: utf-8 -*-
import sys, json, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rec64 = {t[0]: t for t in censo300.RECORDS64}
tp = sorted(i for i, _ in censo300.TEXTPOOL)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"]+1)); es = g[5] if len(g)==9 else g[0]
    tb = ktgl.unpack_entry(bd, idx[es], es); t = textpool.parse(es, tb); tx = t.textos(tb)
    blocks.append((b["start"], b["count"], frozenset(r for r,s in enumerate(tx) if s), g))
bycount = defaultdict(list)
for st, N, ne, g in blocks: bycount[N].append((st, ne))
# todas las tablas con stride 16 y version 0
s16 = [(tid, cnt, ver, tail) for tid, cnt, stride, ver, tail in censo300.RECORDS64 if stride == 16 and ver == 0]
print("rec64 stride16 ver0:", len(s16), "rango ids:", min(t[0] for t in s16), max(t[0] for t in s16))
ok_own = 0; other = []
for tid, cnt, ver, tail in s16:
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    f4 = set(int.from_bytes(blob[64+r*16+4:64+r*16+6], 'little') for r in range(cnt))
    if f4 == {tid - 1378}: ok_own += 1
    else: other.append((tid, cnt, sorted(f4)[:5], tid-1378))
print("con +4 == tid-1378 en TODAS las filas:", ok_own, " otras:", len(other), other[:10])
# para cada tabla de la serie: bloques con su mismo count y su mejor J por byte
def J(a,b):
    a=set(a); b=set(b); return len(a&b)/max(1,len(a|b)) if (a or b) else 1.0
pairs = []
for tid, cnt, ver, tail in s16:
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    f4 = set(int.from_bytes(blob[64+r*16+4:64+r*16+6], 'little') for r in range(cnt))
    if f4 != {tid - 1378}: continue
    best = []
    for st, ne in bycount.get(cnt, []):
        for off in range(16):
            S = frozenset(r for r in range(cnt) if blob[64+r*16+off])
            best.append((round(J(S, ne), 3), st, off, len(S)))
    best.sort(reverse=True)
    pairs.append((tid, cnt, best[:3]))
print("\nseries stride16 v0 con campo propio; emparejamientos por count:")
covered = {}
for tid, cnt, best in pairs:
    j, st, off, nS = best[0] if best else (0, None, None, None)
    if j >= 0.85 and st is not None:
        covered.setdefault(st, []).append((tid, j, off, cnt))
print("bloques con pareja J>=0.85:", len(covered))
for st in sorted(covered):
    print("  bloque %d <- %s" % (st, covered[st]))
# resumen de series: rango de ids, counts
tids = sorted(t[0] for t in s16)
runs=[]; s=tids[0]; p=tids[0]
for o in tids[1:]:
    if o != p+1: runs.append((s,p)); s=o
    p=o
runs.append((s,p))
print("\nrachas de ids stride16v0:", runs[:20], "total", len(tids))
json.dump({"pairs": [(t, c, b) for t, c, b in pairs], "covered": {str(k): v for k, v in covered.items()}}, open(KIT+"/informes/t_ffcf9966/out/p10.json", "w"))
