# -*- coding: utf-8 -*-
import sys, json, struct
from collections import defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rec64 = {t[0]: t for t in censo300.RECORDS64}
mapas = json.load(open(KIT + "/informes/t_6f7eefdb/out/mapas.json"))
per = defaultdict(list)
for r in mapas:
    start, end, N, ne, tid, off, nS, j = r
    per[start].append(r)
firma = {f["start"]: f for f in json.load(open(KIT + "/informes/t_6f7eefdb/out/firma.json"))}
# busqueda de 16B/fila con version=0 en mapas
c16 = defaultdict(set)
for r in mapas:
    start, end, N, ne, tid, off, nS, j = r
    t = rec64.get(tid) or registry.TABLES.get(tid)
    if tid in rec64:
        _, cnt, stride, ver, tail = rec64[tid]
    else:
        s = registry.TABLES[tid]; cnt, stride, ver = s.count, s.stride, s.version
    if stride == 16:
        c16[tid].add((start, N, j, off, ver))
print("tablas 16B/fila que salen como candidatas en mapas:", len(c16))
for tid in sorted(c16):
    inf = c16[tid]
    _, cnt, stride, ver, tail = rec64.get(tid, (tid, None, 16, None, 0))
    print("  #%d count=%s ver=%s tail=%s -> %d bloques: %s" % (tid, cnt, ver, tail, len(inf), sorted(inf)))
