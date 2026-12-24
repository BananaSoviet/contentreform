# -*- coding: utf-8 -*-
import sys, json, struct
from collections import Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
b = ktgl.unpack_entry(bd, idx[1180], 1180)
print("#1180 len", len(b), "rows1000x8")
for r in list(range(12))+[255,256,257,511,512,999]:
    row = b[64+r*8:64+r*8+8]
    print(r, row.hex(), struct.unpack("<4H", row), struct.unpack("<2I", row))
for off in range(8):
    col=[b[64+r*8+off] for r in range(1000)]
    print("byte+%d dist=%d nz=%d" % (off, len(set(col)), sum(1 for x in col if x)))
for w,off in ((2,0),(2,2),(2,4),(2,6),(4,0),(4,4)):
    vals=[int.from_bytes(b[64+r*8+off:64+r*8+off+w],'little') for r in range(1000)]
    print("u%d+%d dist=%d min=%d max=%d nz=%d top=%s" % (w*8,off,len(set(vals)),min(vals),max(vals),sum(1 for v in vals if v),Counter(vals).most_common(4)))
def mask(st):
    x = ktgl.unpack_entry(bd, idx[st], st); t = textpool.parse(st, x); tx = t.textos(x)
    return frozenset(r for r,s in enumerate(tx) if s)
for st in (5166, 5193, 5184, 5202):
    ne = mask(st+5 if st not in (5184, 5202) else st)
    print("bloque", st, "ne", len(ne))
    for w,off in ((2,0),(2,2),(2,4),(2,6),(4,0),(4,4)):
        vals=[int.from_bytes(b[64+r*8+off:64+r*8+off+w],'little') for r in range(1000)]
        S=frozenset(r for r,v in enumerate(vals) if v)
        j=len(S&ne)/max(1,len(S|ne))
        if j>=0.8: print("   match u%d+%d J=%.3f nz=%d" % (w*8,off,j,len(S)))
# distribucion de frames por valor
print("masks equal 5166 vs 5193:", mask(5171)==mask(5198))
