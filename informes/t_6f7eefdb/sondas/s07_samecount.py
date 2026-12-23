# -*- coding: utf-8 -*-
"""Para cada bloque textpool: tablas con el mismo count y columnas que encajan."""
import sys, os, json, struct
from collections import defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bin_data, idx[i], i)
    t = textpool.parse(i, blob)
    textos = t.textos(blob)
    info[i] = {"count": t.count, "ne": frozenset(r for r, s in enumerate(textos) if s)}
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    blocks.append({"start": b["start"], "ids": g, "count": b["count"], "ne": info[es]["ne"]})

TABS = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records":
        TABS[tid] = (s.count, s.stride, "spec")
for (tid, cnt, stride, ver, tail) in censo300.RECORDS64:
    if tid not in TABS:
        TABS[tid] = (cnt, stride, "r64")
bycount = defaultdict(list)
for tid, (cnt, stride, src) in TABS.items():
    bycount[cnt].append(tid)
bc = {b["count"] for b in blocks}
inter = sorted(set(bycount) & bc)
print("counts de bloque con tabla del mismo count:", len(inter), "de", len(bc), "counts distintos")
print("bloques cuya count coincide con >=1 tabla:", sum(1 for b in blocks if bycount.get(b["count"])))
for c in sorted(inter):
    nb = sum(1 for b in blocks if b["count"] == c)
    print(f"  count={c}: bloques={nb} tablas={len(bycount[c])} {bycount[c][:20]}")

# column fit for same-count pairs
cache = {}
def blob_of(tid):
    if tid not in cache:
        cache[tid] = ktgl.unpack_entry(bin_data, idx[tid], tid)
    return cache[tid]

res = []
for b in blocks:
    N = b["count"]; ne = b["ne"]; nne = len(ne)
    for tid in bycount.get(N, []):
        cnt, stride, src = TABS[tid]
        blob = blob_of(tid)
        for off in range(0, stride - 1):
            vals = [struct.unpack_from("<H", blob, 64 + r * stride + off)[0] for r in range(cnt)]
            ds = set(v for v in vals if v)
            if len(ds) < 2 or max(ds) >= N: continue
            inside = ds & ne
            if not inside: continue
            hitd = len(inside) / len(ds); cov = len(inside) / nne
            if hitd >= 0.8 and cov >= 0.4:
                res.append((b["start"], N, tid, off, len(ds), round(hitd,3), round(cov,3)))
print("pares mismo-count con columna que encaja:", len(res), "bloques:", len(set(r[0] for r in res)))
for r in sorted(res, key=lambda x: (-x[6], -x[4]))[:120]:
    print("  blk %d N=%d <- tab #%d +%d dist=%d hitd=%.2f cov=%.2f" % r)
json.dump(res, open(KIT + "/informes/t_6f7eefdb/out/samecount.json", "w"))
