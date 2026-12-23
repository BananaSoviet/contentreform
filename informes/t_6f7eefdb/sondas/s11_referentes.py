# -*- coding: utf-8 -*-
"""Barrido estricto de columnas de tablas estructuradas contra el mapa de filas no vacias de cada bloque."""
import sys, json, struct
from collections import defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bd, idx[i], i)
    t = textpool.parse(i, blob); tx = t.textos(blob)
    info[i] = frozenset(r for r, s in enumerate(tx) if s)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
REJ = {2358,2475,2484,3591,4131,4176,4932,4959,4374,4833,5094,5184,5202,4752,4761}
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1)); es = g[5] if len(g) == 9 else g[0]
    blocks.append({"start": b["start"], "N": b["count"], "ne": info[es], "rej": b["start"] in REJ})
TABS = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records": TABS[tid] = (s.count, s.stride)
for (tid, cnt, stride, ver, tail) in censo300.RECORDS64:
    TABS.setdefault(tid, (cnt, stride))
cand = defaultdict(list)
for tid, (cnt, stride) in TABS.items():
    if cnt < 8 or tid in tp: continue
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    for width in (2, 4):
        for off in range(0, stride - width + 1, 2 if width == 2 else 2):
            fmt = "<H" if width == 2 else "<I"
            vals = [struct.unpack_from(fmt, blob, 64 + r * stride + off)[0] for r in range(cnt)]
            nz = [(r, v) for r, v in enumerate(vals) if v]
            if not nz: continue
            ds = set(v for _, v in nz)
            if len(ds) < 10: continue
            same_row = sum(1 for r, v in nz if v == r) / len(nz)
            if same_row >= 0.8: continue
            dmin, dmax = min(ds), max(ds)
            if len(ds) == dmax - dmin + 1 and same_row >= 0.5: continue
            for B in blocks:
                if max(ds) >= B["N"] or len(B["ne"]) < 8: continue
                inter = len(ds & B["ne"])
                hitd = inter / len(ds); cov = inter / len(B["ne"])
                if hitd >= 0.9 and cov >= 0.5:
                    cand[B["start"]].append({"tab": tid, "off": off, "w": width, "dist": len(ds),
                                             "hitd": round(hitd,3), "cov": round(cov,3)})
print("bloques con candidato estricto:", len(cand))
for k in sorted(cand):
    B = next(x for x in blocks if x["start"] == k)
    v = sorted(cand[k], key=lambda c: (-c["cov"], -c["dist"]))[:6]
    print("blk %d N=%d ne=%d %s" % (k, B["N"], len(B["ne"]), "REJ" if B["rej"] else ""))
    for c in v:
        print("   #%d +%d u%d dist=%d hitd=%.2f cov=%.2f" % (c["tab"], c["off"], c["w"], c["dist"], c["hitd"], c["cov"]))
json.dump({str(k): v for k, v in cand.items()}, open(KIT + "/informes/t_6f7eefdb/out/referentes_cand.json", "w"))
print("sin candidato:", sum(1 for B in blocks if B["start"] not in cand), "de", len(blocks))
print("pares:", sum(len(v) for v in cand.values()))
