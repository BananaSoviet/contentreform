# -*- coding: utf-8 -*-
import sys, json, struct, os
import numpy as np
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = set(i for i, _ in censo300.TEXTPOOL)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = [(b["start"], b["end"]) for b in bl["bloques"]]
starts = np.array([b[0] for b in blocks], dtype=np.uint32)
seqhit = []
hits16 = defaultdict(list); hits32 = defaultdict(list)
for i in range(len(idx)):
    if idx[i].raw_size == 0 or i in tp: continue
    blob = ktgl.unpack_entry(bd, idx[i], i)
    n = len(blob) // 2
    a16 = np.frombuffer(blob[:n*2], dtype="<u2")
    m = np.isin(a16, starts.astype(np.uint16))
    for k in np.nonzero(m)[0]:
        v = int(a16[k])
        if v == int(blocks[np.searchsorted([b[0] for b in blocks], v)][0]):
            hits16[v].append((i, int(k)))
    n4 = len(blob) // 4
    a32 = np.frombuffer(blob[:n4*4], dtype="<u4")
    m4 = np.isin(a32, starts)
    for k in np.nonzero(m4)[0]:
        hits32[int(a32[k])].append((i, int(k)))
    for st, en in blocks:
        ids = list(range(st, en+1))
        if len(ids) == 9:
            if struct.pack("<9H", *ids) in blob or struct.pack("<9I", *ids) in blob:
                seqhit.append((st, i))
print("contenedor: secuencias de 9 ids en blob no-textpool:", len(seqhit), seqhit[:10])
print("bloques con id base u16 en algun blob:", len(hits16), "u32:", len(hits32))
print("u16 mediana de blobs por bloque:", sorted(len(v) for v in hits16.values())[len(hits16)//2] if hits16 else None)
for st, v in list(hits16.items())[:6]:
    print("  ej u16 #%d: %d blobs %s" % (st, len(v), [x[0] for x in v[:8]]))
for st, v in list(hits32.items())[:6]:
    print("  ej u32 #%d: %d blobs %s" % (st, len(v), [x[0] for x in v[:8]]))
json.dump({"seq9": seqhit, "h16": {str(k): v for k, v in hits16.items()}, "h32": {str(k): v for k, v in hits32.items()}}, open(KIT+"/informes/t_ffcf9966/out/p06.json", "w"))
# exefs
EX = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/exefs"
for fn in ("main", "sdk", "subsdk0"):
    p = EX + "/" + fn
    if not os.path.exists(p): continue
    d = open(p, "rb").read()
    print("\n== exefs/%s magic=%s len=%d ==" % (fn, d[:4].hex(), len(d)))
    n9 = 0
    for st, en in blocks:
        ids = list(range(st, en+1))
        if len(ids) == 9 and (struct.pack("<9H", *ids) in d or struct.pack("<9I", *ids) in d):
            n9 += 1
    print(" secuencias 9 ids:", n9)
    n = len(d)//2
    a16 = np.frombuffer(d[:n*2], dtype="<u2")
    m = np.isin(a16, starts.astype(np.uint16)); h = Counter(int(a16[k]) for k in np.nonzero(m)[0])
    print(" bloques (u16) presentes:", len(h), "de", len(blocks), "  top:", h.most_common(8))
    n4 = len(d)//4
    a32 = np.frombuffer(d[:n4*4], dtype="<u4")
    m4 = np.isin(a32, starts); h4 = Counter(int(a32[k]) for k in np.nonzero(m4)[0])
    print(" bloques (u32) presentes:", len(h4), "de", len(blocks), "  top:", h4.most_common(8))
    print(" u16 total hits:", int(m.sum()), " u32 total hits:", int(m4.sum()))
