# -*- coding: utf-8 -*-
"""Censo de bloques textpool 3.0.0: agrupa en bloques de 9 y mide contenido."""
import sys, os, json, struct, hashlib
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
os.environ.setdefault("PKP_ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool

ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX")
bin_data = ktgl.read_file(ROM + "/LD_C0_R.BIN")
print("entries", len(idx))

tp = dict(censo300.TEXTPOOL)  # id -> count
blocks = []  # list of lists of ids
ids_sorted = sorted(tp)
cur = []
for i in ids_sorted:
    if cur and i == cur[-1] + 1 and tp[i] == tp[cur[0]]:
        cur.append(i)
    else:
        if cur: blocks.append(cur)
        cur = [i]
if cur: blocks.append(cur)

out = []
for b in blocks:
    ids = b
    # read payloads
    row = {"start": ids[0], "end": ids[-1], "n": len(ids), "count": tp[ids[0]], "tables": []}
    for i in ids:
        e = idx[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        t = textpool.parse(i, blob)
        slots = t.slots(blob)
        ne = sum(1 for s in slots if s)
        bl = sum(len(s) for s in slots)
        ml = max((len(s) for s in slots), default=0)
        row["tables"].append({"id": i, "size": len(blob), "count": t.count,
                              "nonempty": ne, "bytes": bl, "maxlen": ml,
                              "lang": censo300.idioma(i)})
    out.append(row)
print("blocks", len(out), "tables", sum(x["n"] for x in out))
# histogram blocks by count
from collections import Counter
hc = Counter(x["count"] for x in out)
print("counts histogram (count: blocks):", dict(sorted(hc.items())))
json.dump(out, open(KIT + "/informes/t_6f7eefdb/out/blocks.json", "w"), indent=0)
# Print summary, blocks grouped by count
for x in sorted(out, key=lambda z: (z["count"], z["start"])):
    e = x["tables"][5 if x["n"] == 9 else 0]
    print(f"{x['start']:5d}-{x['end']:5d} n={x['n']} count={x['count']:5d} nonempty(es)={e['nonempty']:5d} bytes(es)={e['bytes']:7d} maxlen={e['maxlen']:5d} lang={e['lang']}")
