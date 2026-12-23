# -*- coding: utf-8 -*-
"""Barrido de columnas con match EXACTO al mapa de no vacias del bloque (mismo count) y global."""
import sys, json, struct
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
    tx = t.textos(blob)
    info[i] = (t.count, frozenset(r for r, s in enumerate(tx) if s))
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"] + 1))
    es = g[5] if len(g) == 9 else g[0]
    c, ne = info[es]
    blocks.append({"start": b["start"], "ids": g, "count": c, "ne": ne})
# rejilla de tablas estructuradas
TABS = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records":
        TABS[tid] = (s.count, s.stride)
for (tid, cnt, stride, ver, tail) in censo300.RECORDS64:
    TABS.setdefault(tid, (cnt, stride))
print("tablas estructuradas:", len(TABS))
bycount = defaultdict(list)
for tid, (cnt, stride) in TABS.items():
    bycount[cnt].append(tid)

def cols(tid):
    cnt, stride = TABS[tid]
    blob = ktgl.unpack_entry(bin_data, idx[tid], tid)
    out = []
    for off in range(0, max(1, stride - 1)):
        vals = [struct.unpack_from("<H", blob, 64 + r * stride + off)[0] for r in range(cnt)]
        ds = frozenset(v for v in vals if v)
        out.append(ds)
    return out

def ident(ds):
    return sorted(ds) == list(range(len(ds))) or sorted(ds) == list(range(1, len(ds) + 1))

exact_blocks = {}
for b in blocks:
    ne = b["ne"]; N = b["count"]
    if len(ne) < 3: continue
    for tid in bycount.get(N, []):
        for off, ds in enumerate(cols(tid)):
            if len(ds) < 2 or max(ds) >= N: continue
            if ds == ne:
                exact_blocks.setdefault(b["start"], []).append((tid, off, len(ds), ident(ds)))
print("bloques con columna de tabla del mismo count con ds == no-vacias:", len(exact_blocks))
for k in sorted(exact_blocks):
    v = exact_blocks[k]
    ne = len(dict((x["start"], x) for x in blocks)[k]["ne"])
    N = dict((x["start"], x) for x in blocks)[k]["count"]
    print("  blk", k, "N=%d ne=%d" % (N, ne), [( "#%d+%d" % (t, o), "id" if idn else "no-id") for t, o, d, idn in v][:8])
json.dump({str(k): v for k, v in exact_blocks.items()}, open(KIT + "/informes/t_6f7eefdb/out/exact_samecount.json", "w"), default=list)
