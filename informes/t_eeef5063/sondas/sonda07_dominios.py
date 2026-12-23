# -*- coding: utf-8 -*-
"""Dominio completo de las columnas de baja cardinalidad y vistas u16 candidatas."""
from comun_ee import p3, u16
from collections import Counter

print("=== columnas u8 con <= 40 valores distintos ===")
for o in range(84):
    c = Counter(r[o] for r in p3)
    if len(c) <= 40:
        vals = ", ".join("%d:%d" % kv for kv in sorted(c.items()))
        print("  +%02d (%2d dv, nz=%4d): %s" % (o, len(c), 4096 - c.get(0, 0), vals))

print("\n=== u16 en desplazamientos pares (solo baja cardinalidad <= 40) ===")
for o in range(0, 84, 2):
    v = [int.from_bytes(r[o:o+2], "little") for r in p3]
    c = Counter(v)
    if len(c) <= 40:
        vals = ", ".join("%d:%d" % kv for kv in sorted(c.items()))
        print("  +%02d (%2d dv): %s" % (o, len(c), vals))

print("\n=== u32 en desplazamientos 4-alineados: cardinalidad ===")
for o in range(0, 84, 4):
    if o + 4 > 84: break
    v = [int.from_bytes(r[o:o+4], "little") for r in p3]
    print("  +%02d dv=%d nz=%d max=%d" % (o, len(set(v)), sum(1 for x in v if x), max(v)))
