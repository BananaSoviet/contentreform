"""01 — Censo de tablas del contenedor 3.0.0: esquema de texto (pool 8 B) y
tablas de registros con cabecera de 64 B.

Uso: python probe_01_textpool.py <romfs>
Salida: recuento, reparto de count, y tablas de 61 filas.
"""
import collections
import struct
import sys

from probe_util import Contenedor
from pokopia.tables import textpool

c = Contenedor(sys.argv[1])
tpt = []
rec = []
for i, e in enumerate(c.entries):
    if e.raw_size <= 0:
        continue
    blob = c.blob(i)
    tb = textpool.es_tabla(blob, i)
    if tb is not None:
        tpt.append((i, tb.count, tb.version, len(blob), sum(1 for s in tb.textos(blob) if s)))
        continue
    if len(blob) < 64:
        continue
    count, version = struct.unpack_from("<II", blob, 0)
    if not (1 <= count <= 5000) or version > 10 or any(blob[8:64]):
        continue
    rem = len(blob) - 64
    if rem % count:
        continue
    rec.append((i, count, version, rem // count, len(blob)))

print("entradas con payload:", sum(1 for e in c.entries if e.raw_size > 0))
print("tablas textpool (esquema pool 8 B):", len(tpt))
print("  registros totales:", sum(t[1] for t in tpt))
print("  cadenas no vacias:", sum(t[4] for t in tpt))
print("tablas de registros (cabecera 64 B, count<=5000):", len(rec))
print("tablas de registros con count=61:")
for r in rec:
    if r[1] == 61:
        print("  #%d count=%d version=%d stride=%d payload=%d" % r)
print("tablas textpool con count=61:")
for t in tpt:
    if t[1] == 61:
        print("  #%d count=%d version=%d payload=%d nonempty=%d" % t)
print("tablas textpool con count=64 (familia de 9 = id..id+8):")
for t in tpt:
    if t[1] == 64 and t[4] == 34:
        print("  #%d count=%d version=%d payload=%d nonempty=%d" % t)
