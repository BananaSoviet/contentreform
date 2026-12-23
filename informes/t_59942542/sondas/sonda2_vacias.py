# -*- coding: utf-8 -*-
"""Estructura de filas vacias/plantilla en #1097 3.0.0 y reparto de +16/+32.

Solo lectura. Imprime cifras y hex (sin texto del juego).
"""
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from pokopia.container import read_container, unpack_entry  # noqa: E402
from rutas import R3  # noqa: E402

e, d = read_container(os.path.join(R3, "LI_C0_R.IDX"), os.path.join(R3, "LD_C0_R.BIN"))
raw = unpack_entry(d, e[1097], index=1097)
rows = [raw[64 + 56 * r:64 + 56 * (r + 1)] for r in range(6000)]


def u16(r, o):
    return struct.unpack_from("<H", r, o)[0]


print("== Filas con +16==9999 o +32==9999")
a = [r for r in range(6000) if u16(rows[r], 16) == 9999]
b = [r for r in range(6000) if u16(rows[r], 32) == 9999]
print("+16==9999:", len(a), "+32==9999:", len(b), "ambos:", len(set(a) & set(b)),
      "solo +16:", len(set(a) - set(b)), "solo +32:", len(set(b) - set(a)))

# filas con +16==9999 y +32==9999 y nombre 0: que tienen?
for label, s in (("+16=9999", a), ("+32=9999", b)):
    print("\n--", label, "muestra de 5 filas (hex)")
    for r in s[:5]:
        print("  fila %4d: %s" % (r, rows[r].hex()))

# Hipotesis de fila plantilla/vacia: la descrita en informes (16 B + 0x270f + 14 B + 0x270f + 22 B)
PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
print("\n== filas iguales a PLANTILLA (16B + 270f + 14B + 270f + 22B):",
      sum(1 for r in rows if r == PLANTILLA))
print("== filas con todo cero:", sum(1 for r in rows if r == bytes(56)))

# fila con +16=9999 y +32!=9999: que campos no son cero
solo16 = sorted(set(a) - set(b))
print("\n== solo +16=9999: %d filas; primeros 10: %s" % (len(solo16), solo16[:10]))
for r in solo16[:10]:
    f = rows[r]
    print("  fila %4d: %s" % (r, f.hex()))
solo32 = sorted(set(b) - set(a))
print("\n== solo +32=9999: %d filas; primeros 10: %s" % (len(solo32), solo32[:10]))
for r in solo32[:10]:
    f = rows[r]
    print("  fila %4d: %s" % (r, f.hex()))

# Cuantos campos no nulos en las filas +16=9999 / +32=9999
for label, s in (("+16=9999", a), ("+32=9999", b)):
    c = Counter()
    for r in s:
        f = rows[r]
        c[(f[8], u16(f, 12), u16(f, 26), u16(f, 34), f[42])] += 1
    print("\n== %s: top (u8@8, +12, +26, nameIndex, b42) x filas: %s" % (label, c.most_common(8)))
    print("   de esas, nameIndex!=0: %d ; +42!=0: %d ; +8!=0: %d ; +12!=0: %d"
          % (sum(1 for r in s if u16(rows[r], 34)), sum(1 for r in s if rows[r][42]),
             sum(1 for r in s if rows[r][8]), sum(1 for r in s if u16(rows[r], 12))))

# filas "en uso" candidatas
vac = [r for r in range(6000) if rows[r] == PLANTILLA]
print("\n== PLANTILLA exacta: %d ; filas restantes %d" % (len(vac), 6000 - len(vac)))
