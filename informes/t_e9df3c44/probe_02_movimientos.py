"""02 — Movimientos (habilidades de Ditto) y su registro en 3.0.0.

Uso: python probe_02_movimientos.py <romfs>
Mide:
  A) familia de nombres #5220-#5228 (9 idiomas) count=61: filas no vacias por tabla
  B) tabla de registros #1187 (61 x 48 B): filas con cuerpo, campos u16
  C) busqueda exacta de los 15 nombres de la wiki en TODO el textpool (count<=2000)
"""
import struct
import sys

from probe_util import Contenedor
from pokopia.tables import textpool

c = Contenedor(sys.argv[1])

print("== A) nombres de movimiento #5220-#5228 (count=61, stride 8 B)")
for i in range(5220, 5229):
    tb, blob = c.tb(i)
    tx = tb.textos(blob)
    ne = [r for r, s in enumerate(tx) if s]
    print("#%d count=%d version=%d nonempty=%d filas=%s" % (i, tb.count, tb.version, len(ne), ne))
tb, blob = c.tb(5225)
for r, s in enumerate(tb.textos(blob)):
    if s:
        fl = tb.flags(blob)[r]
        print("  ES #5225 fila %d flags=%d" % (r, fl))

print()
print("== B) registros #1187 count=61 x 48 B (24 u16): filas con algo != 0/3709")
blob = c.blob(1187)
rows = [struct.unpack_from("<24H", blob, 64 + 48 * r) for r in range(61)]
for r, row in enumerate(rows):
    if any(v not in (0, 3709) for v in row):
        print("  fila %2d: %s" % (r, " ".join(str(v) for v in row)))
mx = max(v for row in rows for v in row)
print("  max u16 en #1187:", mx, " (hay hashes/ punteros de 32 bits?: no, todos u16)")

print()
print("== C) busqueda exacta de nombres de movimiento en todas las tablas textpool")
NOMBRES = ["Follaje", "Arar", "Pistola Agua", "Golpe Roca", "Corte", "Camuflaje",
           "Planeo", "Rodar", "Levitón", "Surf", "Salpicadura", "Fuerza",
           "Guardar agua", "Cascada", "Buceo"]
as_a = set(NOMBRES)
as_b = {"Camouflage", "Mimic", "モノまね"}
for i, e in enumerate(c.entries):
    if e.raw_size <= 0:
        continue
    b2 = c.blob(i)
    tb = textpool.es_tabla(b2, i)
    if tb is None or tb.count > 2000:
        continue
    for r, s in enumerate(tb.textos(b2)):
        if s in as_a or s in as_b:
            print("  #%d[%d] count=%d nodo_exacto" % (i, r, tb.count))
