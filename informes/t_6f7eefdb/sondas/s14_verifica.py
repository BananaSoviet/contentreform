# -*- coding: utf-8 -*-
"""Comprobaciones numericas de los referentes ya documentados (y de los nuevos por mapa)."""
import sys, struct, hashlib
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
def blob(t): return ktgl.unpack_entry(bd, idx[t], t)
def tx(t):
    b = blob(t); return textpool.parse(t, b).textos(b)
def u16(t, off, cnt, st):
    b = blob(t); return [struct.unpack_from("<H", b, 64 + r * st + off)[0] for r in range(cnt)]
# 1) #1097 nameIndex -> #4910 (desc) y #4919 (nombres, id = nameIndex+3)
s = registry.TABLES[1097]
ni = u16(1097, 34, s.count, s.stride)
vals = [v for v in ni if v]
print("#1097 rows=%d nameIndex!=0: %d, distintos: %d, max=%d" % (s.count, len(vals), len(set(vals)), max(vals)))
desc = tx(4910); names_b = blob(4919)
def name_slot(i):
    # #4919: 4000 registros de 32 B, pool @128070; mirar si hay cadena en el id
    return names_b[64 + i*32: 64 + i*32 + 32]
nz_desc = {r for r, x in enumerate(desc) if x}
print("#4910 (desc ES) filas no vacias: %d; nameIndex con texto en fila=nameIndex: %d/%d" %
      (len(nz_desc), sum(1 for v in set(vals) if v in nz_desc), len(set(vals))))
# nombres: tabla 'text' 4000x32: contar celdas no nulas por id
nonempty_ids = set()
for i in range(4000):
    rec = names_b[64 + i*32: 64 + i*32 + 32]
    if any(rec): nonempty_ids.add(i)
ids_name = {v + 3 for v in vals}
print("#4919 ids no vacios: %d; ids que caen: %d/%d" % (len(nonempty_ids), len(ids_name & nonempty_ids), len(ids_name)))
# 2) #70 -> bloques 2412 (desc) y 2421 (titulos)
s70 = registry.TABLES[70]
b70 = blob(70)
own = {r for r in range(s70.count) if struct.unpack_from("<H", b70, 64 + r*s70.stride + 18)[0]}
root = {r for r in range(s70.count) if struct.unpack_from("<H", b70, 64 + r*s70.stride + 12)[0] == struct.unpack_from("<H", b70, 64 + r*s70.stride + 18)[0]}
t_desc = {r for r, x in enumerate(tx(2417)) if x}   # ES desc  (bloque 2412: ES = 2412+5)
t_tit = {r for r, x in enumerate(tx(2426)) if x}    # ES titulos (bloque 2421: ES = 2421+5)
print("#70 filas con id propio (+18!=0): %d | raices (+12==+18): %d" % (len(own), len(root)))
print("ne #2417 (desc): %d | J con raices=%.3f J con id propio=%.3f" % (len(t_desc), len(t_desc & root)/len(t_desc | root), len(t_desc & own)/len(t_desc | own)))
print("ne #2426 (titulos): %d | J con id propio=%.3f J con raices=%.3f" % (len(t_tit), len(t_tit & own)/len(t_tit | own), len(t_tit & root)/len(t_tit | root)))
# fila 963: titulo no vacio y desc no vacia
print("fila 963: titulo no vacio=%s desc no vacia=%s; 1193: %s/%s" % (963 in t_tit, 963 in t_desc, 1193 in t_tit, 1193 in t_desc))
print("md5 titulo[963]=%s" % hashlib.md5(tx(2426)[963].encode()).hexdigest()[:12])
# 3) #1187 (61) -> 5225 / 5234 (ES de 5220 y 5229): fila 6
print("bloque 5220 ES=5225 fila6 md5=%s; bloque 5229 ES=5234 fila6 md5=%s" %
      (hashlib.md5(tx(5225)[6].encode()).hexdigest()[:12], hashlib.md5(tx(5234)[6].encode()).hexdigest()[:12]))
print("5225 filas no vacias=%s" % sorted(r for r, x in enumerate(tx(5225)) if x))
print("5234 filas no vacias=%s" % sorted(r for r, x in enumerate(tx(5234)) if x))
# 4) #1654 -> 5216 (ES de 5211), 402 filas con nombre
t_esp = {r for r, x in enumerate(tx(5216)) if x}
g = None
print("5216 filas con nombre=%d; fila 466 no vacia=%s; filas 400..411 y 450..503 con nombre=%d" %
      (len(t_esp), 466 in t_esp, sum(1 for r in list(range(400, 412)) + list(range(450, 504)) if r in t_esp)))
# 5) 5355 ES=5360: fila 21
t_sp = {r for r, x in enumerate(tx(5360)) if x}
print("5360 filas con nombre=%d; fila 21 no vacia=%s md5=%s" % (len(t_sp), 21 in t_sp, hashlib.md5(tx(5360)[21].encode()).hexdigest()[:12]))
# 6) 4806 ES=4811: 501 filas, 277
t_hab = {r for r, x in enumerate(tx(4811)) if x}
print("4811 filas con texto=%d de 501" % len(t_hab))
# 7) 5409 ES=5414: 354 filas, 290
t_msg = {r for r, x in enumerate(tx(5414)) if x}
print("5414 filas con texto=%d de 354" % len(t_msg))
# 8) 5454/5463: ES 5459/5468
print("5459 no vacias=%d de 501; 5468=%d de 501" % (len({r for r,x in enumerate(tx(5459)) if x}), len({r for r,x in enumerate(tx(5468)) if x})))
# 9) 4905 ES=4910: 1746 de 4000
print("4910 no vacias=%d de 4000" % len(nz_desc))
