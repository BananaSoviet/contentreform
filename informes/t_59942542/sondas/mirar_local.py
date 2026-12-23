# -*- coding: utf-8 -*-
"""Muestra interna (no se guarda): imprime nombres/desc de filas selectas para
entender la semantica. NO se copia a informes."""

import os
import sys
import struct

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import rows3, f3, nombres3, descs3, LANGS  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]

nok, slots, _ = nombres3("es")
dok, drows = descs3("es")


def nombre_es(r):
    ni = f3(rows3[r], 34)
    if not ni:
        return "<ni=0>"
    k = 6 * (ni + 3 - 4)
    if k < len(slots) and slots[k]:
        return slots[k].decode("utf-8", "replace")
    return "<vacio %d>" % ni


def desc_es(r):
    ni = f3(rows3[r], 34)
    if 0 <= ni < len(drows) and drows[ni]:
        return drows[ni].decode("utf-8", "replace")
    return "<vacia %d>" % ni


mode = sys.argv[1] if len(sys.argv) > 1 else "g18"
if mode == "g18":
    for k in sorted({f3(rows3[r], 18) for r in vivas}):
        rs = [r for r in vivas if f3(rows3[r], 18) == k]
        print("== +18=%d (n=%d)" % (k, len(rs)))
        for r in rs:
            print("  fila %4d +16=%5d +8=%4d +42=%2d +30=%3d +34=%4d +26=%5d : %s" % (
                r, f3(rows3[r], 16), f3(rows3[r], 8), rows3[r][42], f3(rows3[r], 30),
                f3(rows3[r], 34), f3(rows3[r], 26), nombre_es(r)))
elif mode == "filas":
    for a in sys.argv[2:]:
        r = int(a)
        print("fila %4d: %s" % (r, rows3[r].hex()))
        print("   +8=%d +12=%d +16=%d +18=%d +20=%d +22=%d +24=%d +26=%d +28=%d +30=%d +32=%d +34=%d +36=%d +38=%d +40=%d b42=%d b43=%d +44=%d +46=%d b48=%d b51=%d +52=%d b54=%d"
              % (f3(rows3[r], 8), f3(rows3[r], 12), f3(rows3[r], 16), f3(rows3[r], 18),
                 f3(rows3[r], 20), f3(rows3[r], 22), f3(rows3[r], 24), f3(rows3[r], 26),
                 f3(rows3[r], 28), f3(rows3[r], 30), f3(rows3[r], 32), f3(rows3[r], 34),
                 f3(rows3[r], 36), f3(rows3[r], 38), f3(rows3[r], 40), rows3[r][42],
                 rows3[r][43], f3(rows3[r], 44), f3(rows3[r], 46), rows3[r][48],
                 rows3[r][51], f3(rows3[r], 52), rows3[r][54]))
        print("   nombre: %s" % nombre_es(r))
        print("   desc  : %s" % desc_es(r))
elif mode == "clase":
    k = int(sys.argv[2])
    rs = [r for r in vivas if rows3[r][42] == k]
    print("clase b42=%d: %d filas" % (k, len(rs)))
    for r in rs[:40]:
        print("  fila %4d +8=%4d +16=%5d +20=%3d +24=%3d +26=%5d +30=%3d +32=%5d +34=%4d +38=%4d +46=%4d b48=%d b54=%d : %s"
              % (r, f3(rows3[r], 8), f3(rows3[r], 16), f3(rows3[r], 20), f3(rows3[r], 24),
                 f3(rows3[r], 26), f3(rows3[r], 30), f3(rows3[r], 32), f3(rows3[r], 34),
                 f3(rows3[r], 38), f3(rows3[r], 46), rows3[r][48], rows3[r][54], nombre_es(r)))
elif mode == "fmt":
    k = int(sys.argv[2])
    off = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    rs = [r for r in vivas if f3(rows3[r], off) == k]
    print("off +%d == %d: %d filas" % (off, k, len(rs)))
    for r in rs[:40]:
        print("  fila %4d +8=%4d +12=%d +16=%5d +18=%d +20=%3d +22=%5d +24=%3d +26=%5d +28=%3d +30=%3d +32=%5d +34=%4d +38=%4d +42=%d +44=%4d +46=%4d b48=%d +52=%5d b54=%d : %s"
              % (r, f3(rows3[r], 8), f3(rows3[r], 12), f3(rows3[r], 16), f3(rows3[r], 18),
                 f3(rows3[r], 20), f3(rows3[r], 22), f3(rows3[r], 24), f3(rows3[r], 26),
                 f3(rows3[r], 28), f3(rows3[r], 30), f3(rows3[r], 32), f3(rows3[r], 34),
                 f3(rows3[r], 38), rows3[r][42], f3(rows3[r], 44), f3(rows3[r], 46),
                 rows3[r][48], f3(rows3[r], 52), rows3[r][54], nombre_es(r)))
