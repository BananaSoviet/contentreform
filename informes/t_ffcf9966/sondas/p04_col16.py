# -*- coding: utf-8 -*-
import sys, json, struct
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rec64 = {t[0]: t for t in censo300.RECORDS64}
def J(a,b):
    a=set(a); b=set(b); return len(a&b)/max(1,len(a|b))
for tid, bstart in ((1380, 2565), (1393, 2682), (1543, 4032), (1432, 3519)):
    _, cnt, stride, ver, tail = rec64[tid]
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    es = textpool.parse(bstart+5, ktgl.unpack_entry(bd, idx[bstart+5], bstart+5))
    tx = es.textos(ktgl.unpack_entry(bd, idx[bstart+5], bstart+5))
    ne = frozenset(r for r,s in enumerate(tx) if s)
    print("== #%d cnt=%d ver=%d -> bloque %d ne=%d ==" % (tid, cnt, ver, bstart, len(ne)))
    for off in range(stride):
        col = [(blob[64+r*stride+off]) for r in range(cnt)]
        S = frozenset(r for r,v in enumerate(col) if v)
        j = J(S, ne)
        if j > 0.7:
            print("   byte +%d: j=%.3f nz=%d" % (off, j, len(S)))
    # u16 cols aligned and unaligned
    for w in (2,4):
        for off in range(0, stride-w+1):
            vals = [int.from_bytes(blob[64+r*stride+off:64+r*stride+off+w],'little') for r in range(cnt)]
            S = frozenset(r for r,v in enumerate(vals) if v)
            j = J(S, ne)
            if j > 0.85:
                print("   u%d +%d: j=%.3f nz=%d dist=%d" % (w*8, off, j, len(S), len(set(vals))))
    # campos: contar distintos y rango de cada u16 alineado
    for off in range(0, stride, 2):
        vals=[int.from_bytes(blob[64+r*stride+off:64+r*stride+off+2],'little') for r in range(cnt)]
        print("   u16 +%d: dist=%d min=%d max=%d top=%s" % (off, len(set(vals)), min(vals), max(vals), sorted(set(vals))[:6]))
