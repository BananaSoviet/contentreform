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
for tid, bstart in ((1380, 2565),):
    _, cnt, stride, ver, tail = rec64[tid]
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    print("#%d count=%d stride=%d ver=%d tail=%d len=%d header=%s" % (tid, cnt, stride, ver, tail, len(blob), blob[:16].hex()))
    # bloque
    tp = []
    for i in range(bstart, bstart+9):
        b = ktgl.unpack_entry(bd, idx[i], i); t = textpool.parse(i, b); tx = t.textos(b)
        tp.append(tx)
    print("bloque %d-%d count=%d idiomas no vacias=%s" % (bstart, bstart+8, len(tp[0]), [sum(1 for s in x if s) for x in tp]))
    es = tp[5]
    for r in range(cnt):
        row = blob[64 + r*stride: 64 + (r+1)*stride]
        u16 = struct.unpack('<8H', row); u32 = struct.unpack('<4I', row)
        nz = sum(1 for s in es if False)
        have = bool(es[r]) if r < len(es) else None
        lenr = len(es[r]) if r < len(es) else -1
        print("%3d have=%d len=%3d | %s | %s" % (r, have, lenr, row.hex(), ' '.join('%d' % x for x in u32)))
