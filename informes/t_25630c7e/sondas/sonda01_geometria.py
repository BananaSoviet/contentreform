# -*- coding: utf-8 -*-
"""Sonda 01: geometria de #537, #69, #1227 (3.0.0) y sus candidatas en 2.0.1a."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import E3, E2, D3, D2, g3, g2, rows, u16, u32

print("entradas 3.0.0:", len(E3), " 2.0.1a:", len(E2))
print("BIN 3.0.0:", len(D3), " 2.0.1a:", len(D2))

for base, E, g in ((3, E3, g3), (2, E2, g2)):
    print("=" * 70)
    print("base", base, "md5 no calculado")
    for i in ([537, 69, 1227, 23, 1097, 983] if base == 3 else [533, 65, 1223, 19, 1097, 983]):
        e = E[i]
        try:
            blob = g(i)
            n = u16(blob, 0) if len(blob) >= 2 else None
            ver = u16(blob, 4) if len(blob) >= 6 else None
            print("#%-5d raw=%-7d packed=%-7d flag=%d bytes=%d hdr count=%-6s ver=%-3s c0=%s"
                  % (i, e.raw_size, e.packed_size, e.flag, len(blob), n, ver,
                     blob[:16].hex()))
        except Exception as ex:
            print("#%-5d ERROR %s" % (i, ex))

# barrido: tablas de 2.0.1a con tamano 64 + 201*24, 64 + 512*12, 64 + 5500*28
objetivos = [(201, 24), (512, 12), (5500, 28), (512, 12), (1001, 12)]
print("=" * 70)
print("barrido 2.0.1a por bytes exactos (count,stride):")
for i, e in enumerate(E2):
    blob = None
    try:
        esz = e.size if hasattr(e, "size") else None
    except Exception:
        esz = None
    obj = getattr(e, "size", None)
# usar unpack de cada entrada es caro (12k); mirar raw_size razonable para tablas pequenas
for i, e in enumerate(E2):
    for (cnt, st) in ((201, 24), (512, 12), (5500, 28)):
        if e.raw_size in (64 + cnt * st, 64 + cnt * st + 4):
            try:
                b = g2(i)
            except Exception as ex:
                print("  #%d raw=%d -> no desempaqueta: %s" % (i, e.raw_size, ex))
                continue
            n = u16(b, 0)
            ver = u16(b, 4)
            print("  #%-5d raw=%-7d flag=%d 64+cnt*st  hdr count=%d ver=%d b0..15=%s"
                  % (i, e.raw_size, e.flag, n, ver, b[:16].hex()))
print("barrido 3.0.0 por bytes exactos:")
for i, e in enumerate(E3):
    for (cnt, st) in ((201, 24), (512, 12), (5500, 28)):
        if e.raw_size in (64 + cnt * st, 64 + cnt * st + 4):
            try:
                b = g3(i)
            except Exception as ex:
                print("  #%d raw=%d -> no desempaqueta: %s" % (i, e.raw_size, ex))
                continue
            n = u16(b, 0)
            ver = u16(b, 4)
            print("  #%-5d raw=%-7d flag=%d  hdr count=%d ver=%d b0..15=%s"
                  % (i, e.raw_size, e.flag, n, ver, b[:16].hex()))
