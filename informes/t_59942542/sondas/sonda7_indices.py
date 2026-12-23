# -*- coding: utf-8 -*-
"""#1097 3.0.0: barrido de «campo -> indice de tabla destino» (3.0.0).

Para cada campo numerico de la fila y cada tabla candidata de 3.0.0, mide la
tasa de filas cuyo valor cae en una fila POBLADA de la tabla (fila con algun
byte != 0), frente a la tasa base (pobladas/total) y con desplazamientos
-2..+2.  Un campo que es indice de la tabla tiene que superar la base con
maximo en el desplazamiento 0.

Solo lectura; solo cifras.
"""
import os
import struct
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import rows3, g3, f3, nombres3, descs3  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]

# tablas candidatas: (id, stride, count)
CAND = [
    (40, 4, 256), (41, 16, 32), (42, 4, 256), (43, 4, 64),
    (44, 84, 4096), (45, 16, 4096), (46, 4, 256), (47, 8, 4096), (48, 100, 4096),
    (537, 24, 201), (23, 12, 1001), (69, 12, 512), (1227, 28, 5500),
]
POPS = {}
for eid, stride, count in CAND:
    blob = g3(eid)
    rows = [blob[64 + stride * r:64 + stride * (r + 1)] for r in range(count)]
    POPS[eid] = [any(r) for r in rows]
# textos: nombres (slot singular) y desc
nok, _, _ = nombres3("es")
dok, drows = descs3("es")
POPS[4919] = [i in nok for i in range(4000)]
POPS[4910] = [(i in dok) for i in range(4000)]
NC = {4919: 4000, 4910: 4000}

FIELDS = [("+8", 8, 2), ("+12", 12, 2), ("+16", 16, 2), ("+18", 18, 2), ("+20", 20, 2),
          ("+22", 22, 2), ("+24", 24, 2), ("+26", 26, 2), ("+28", 28, 2), ("+30", 30, 2),
          ("+32", 32, 2), ("+34", 34, 2), ("+36", 36, 2), ("+38", 38, 2), ("+40", 40, 2),
          ("+44", 44, 2), ("+46", 46, 2), ("+52", 52, 2),
          ("b42", 42, 1), ("b43", 43, 1), ("b48", 48, 1), ("b51", 51, 1), ("b54", 54, 1)]

print("Base poblada por tabla (en vivas y global):")
for eid in [c[0] for c in CAND] + [4919, 4910]:
    pop = POPS[eid]
    n = NC.get(eid, len(pop))
    print("  #%-4d count=%4d pobladas=%4d (%.3f)" % (eid, n, sum(pop), sum(pop) / n))

print("\nBarrido: campo x tabla. Se imprime solo si tasa(desp 0) > base + 0.08 y z >= 4")
print("campo  tabla  base   tasa0  ratio  z      n_validos  distintos")
res = []
for name, off, w in FIELDS:
    vals = [f3(rows3[r], off) if w == 2 else rows3[r][off] for r in range(6000)]
    for eid in [c[0] for c in CAND] + [4919, 4910]:
        pop = POPS[eid]
        n = len(pop)
        base = sum(pop) / n
        ok = [(v) for r, v in zip(range(6000), vals) if 0 <= v < n]
        if len(ok) < 50:
            continue
        for shift in (0,):
            hit = sum(1 for v in ok if pop[(v + shift) % n])
            rate = hit / len(ok)
            if rate <= base + 0.08:
                continue
            z = (rate - base) / ((base * (1 - base) / len(ok)) ** 0.5)
            if z < 4:
                continue
            res.append((z, name, eid, base, rate, rate / base if base else 0, len(ok), len(set(ok))))
res.sort(reverse=True)
for z, name, eid, base, rate, ratio, nv, dv in res:
    print("%-5s #%-5d %.3f  %.3f  x%5.2f %6.1f  %5d  %5d" % (name, eid, base, rate, ratio, z, nv, dv))

# Desplazamientos: para los campos que pasan, detalle -3..+3
print("\nDetalle de desplazamiento -3..+3 de los candidatos con z>=4:")
for z, name, eid, base, rate, ratio, nv, dv in res[:20]:
    off = dict((n, o) for n, o, w in FIELDS)[name]
    w = dict((n, w) for n, o, w in FIELDS)[name]
    vals = [f3(rows3[r], off) if w == 2 else rows3[r][off] for r in range(6000)]
    pop = POPS[eid]
    n = len(pop)
    ok = [v for v in vals if 0 <= v < n]
    line = "  %-5s -> #%-5d base %.3f :" % (name, eid, base)
    for sh in range(-3, 4):
        hit = sum(1 for v in ok if 0 <= v + sh < n and pop[v + sh])
        line += " %+d:%.3f" % (sh, hit / len(ok))
    print(line)
