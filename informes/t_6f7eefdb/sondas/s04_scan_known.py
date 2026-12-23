# -*- coding: utf-8 -*-
"""Barrido de columnas de las tablas conocidas contra los bloques textpool."""
import sys, os, json, struct
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")

ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")

bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
# rebuild block nonempty maps
tp = sorted(i for i, _ in censo300.TEXTPOOL)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bin_data, idx[i], i)
    t = textpool.parse(i, blob)
    textos = t.textos(blob)
    info[i] = {"count": t.count, "size": len(blob),
               "ne": frozenset(r for r, s in enumerate(textos) if s),
               "bytes": sum(len(s.encode()) for s in textos if s)}
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    blocks.append({"start": b["start"], "ids": g, "count": b["count"],
                   "ne": info[es]["ne"], "ne_jp": info[g[0]]["ne"]})
# desc block
for off, name in ((4905, "desc"), (4914, "names")):
    pass
print("bloques", len(blocks))

KNOWN = [1097, 45, 44, 48, 46, 40, 42, 41, 43, 537, 69, 1227, 23, 47]
data = {}
for tid in KNOWN:
    blob = ktgl.unpack_entry(bin_data, idx[tid], tid)
    s = registry.TABLES.get(tid)
    if s is not None:
        data[tid] = (blob, s.count, s.stride, "spec")
    else:
        # infer from known geometry in censo? skip
        print("sin spec", tid)

def scan_blob(blob, count, stride, hdr=64):
    """devuelve columnas (off,size,vals) para u16 y u32"""
    cols = []
    for off in range(0, stride - 1):
        vals = [struct.unpack_from("<H", blob, hdr + r * stride + off)[0] for r in range(count)]
        cols.append((off, 2, vals))
    for off in range(0, stride - 3, 2):
        vals = [struct.unpack_from("<I", blob, hdr + r * stride + off)[0] for r in range(count)]
        cols.append((off, 4, vals))
    return cols

results = []
for tid, (blob, count, stride, _) in data.items():
    cols = scan_blob(blob, count, stride)
    for off, size, vals in cols:
        nz = [(v, ) for v in vals if v != 0]
        if len(nz) < 3: continue
        mx = max(vals)
        ds = set(v for v in vals if v)
        if len(ds) < 2: continue
        for b in blocks:
            N = b["count"]
            if mx >= N: continue
            ne = b["ne"]
            hit = sum(1 for v in vals if v and v in ne)
            hitnz = sum(1 for v in vals if v)
            ndist_hit = sum(1 for v in ds if v in ne)
            base = len(ne) / N
            hr = hit / hitnz if hitnz else 0
            if hitnz >= 5 and ndist_hit >= 2 and hr >= 0.7 and (base == 0 or hr / max(base, 1e-9) >= 1.3):
                results.append((tid, off, size, b["start"], N, hitnz, len(ds), round(hr, 3),
                                round(base, 3), round(hr / max(base, 1e-9), 2)))
# sort by table, hr
for r in sorted(results, key=lambda x: (-x[9], -x[5])):
    print("tab=#%d off=+%d u%d -> bloque %d (N=%d) nz=%d dist=%d hit=%.3f base=%.3f ratio=%.2f"
          % r)
json.dump(results, open(KIT + "/informes/t_6f7eefdb/out/scan_known.json", "w"))
