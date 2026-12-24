# -*- coding: utf-8 -*-
"""Tablas cuyos campos u16/u32 contienen ids base de bloques (starts) como valores."""
import sys, json, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = set(i for i, _ in censo300.TEXTPOOL)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = [(b["start"], b["end"]) for b in bl["bloques"]]
starts = set(b[0] for b in blocks)
# candidatos base: tambien st-9 (bloque anterior)? incluimos st y st+9 etc no. Solo starts.
tabs = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records" and tid not in tp: tabs[tid] = (s.count, s.stride, s.header)
for tid, cnt, stride, ver, tail in censo300.RECORDS64:
    if tid not in tp: tabs.setdefault(tid, (cnt, stride, 64))
hits = []
for tid, (cnt, stride, hdr) in tabs.items():
    if cnt < 2: continue
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    if len(blob) < hdr + cnt*stride: continue
    for w in (2, 4):
        fmt = "<H" if w == 2 else "<I"
        for off in range(0, stride - w + 1):
            vals = [struct.unpack_from(fmt, blob, hdr + r*stride + off)[0] for r in range(cnt)]
            inb = [(r, v) for r, v in enumerate(vals) if v in starts]
            if len(inb) >= 2 and len(set(v for _, v in inb)) >= 2:
                hits.append((tid, stride, cnt, w, off, len(inb), len(set(v for _, v in inb)), inb[:8]))
print("columnas con >=2 ids base distintos:", len(hits))
for h in sorted(hits, key=lambda x: -x[6])[:40]:
    print("  #%d stride=%d cnt=%d u%d +%d hits=%d dist=%d %s" % h)
