# -*- coding: utf-8 -*-
"""Busca en TODO blob no-textpool cualquier racha de >=3 ids consecutivos que empiece en el inicio
de un bloque de 9 (u16 o u32), y cuenta la longitud de la racha."""
import sys, json, struct
import numpy as np
from collections import defaultdict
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
starts = np.array([b[0] for b in blocks], dtype=np.uint32)
starts_set = set(int(x) for x in starts)
res = []
for i in range(len(idx)):
    if idx[i].raw_size == 0 or i in tp: continue
    blob = ktgl.unpack_entry(bd, idx[i], i)
    for w, dt, fmt in ((2, "<u2", "<H"), (4, "<u4", "<I")):
        n = len(blob) // w
        if n < 4: continue
        a = np.frombuffer(blob[:n*w], dtype=dt)
        m = np.isin(a, starts)
        for k in np.nonzero(m)[0]:
            v = int(a[k])
            if v not in starts_set: continue
            L = 1
            while k+L < n and int(a[k+L]) == v+L and L < 12:
                L += 1
            if L >= 3:
                res.append((i, w, v, L, int(k)*w, idx[i].raw_size))
print("rachas >=3 halladas:", len(res))
from collections import Counter
for i, w, v, L, pos, raw in sorted(res, key=lambda x: (-x[3], x[0])):
    print("  blob #%d u%d len=%d inicio=%d pos=%d raw=%d reg=%s" % (i, w, L, v, pos, raw, (lambda s: None if s is None else (s.kind, s.count, s.stride))(registry.TABLES.get(i))))
# bloques con racha >=3
withb = defaultdict(set)
for i, w, v, L, pos, raw in res: withb[v].add((i, w, L))
print("bloques con racha >=3:", len(withb), "de", len(blocks))
json.dump(res, open(KIT+"/informes/t_ffcf9966/out/p11.json", "w"))
