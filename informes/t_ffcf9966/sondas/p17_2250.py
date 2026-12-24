# -*- coding: utf-8 -*-
import sys, struct
from collections import Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
for tid in (2250, 2251, 2258, 534, 1068, 2259):
    if tid >= len(idx): continue
    e = idx[tid]; b = ktgl.unpack_entry(bd, e, tid)
    print("\n#%d raw=%d len=%d reg=%s rec64=%s" % (tid, e.raw_size, len(b), registry.TABLES.get(tid), next((t for t in censo300.RECORDS64 if t[0]==tid), None)))
    print("  head", b[:100].hex())
    if len(b) > 200:
        for r in range(6): print("   ", b[64+r*9:64+r*9+9].hex())
print("\ncuentas de #2250..2258:")
for tid in range(2250, 2259):
    b = ktgl.unpack_entry(bd, idx[tid], tid)
    print(tid, len(b), b[:16].hex())
