# -*- coding: utf-8 -*-
"""Ida y vuelta en 2.0.1a (#983 -> #41 -> #40 -> #983) y comparacion con 3.0.0."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, v2, p2, rows2, rows3, u16, f3, viva, N  # noqa: E402

N2 = 4600


def viva2(r):
    # fila viva de #983: +42 (byte dentro de 68 B? 2.0.1a: +60?) -- usamos nombreIndex != 0
    return f3(rows2[r], 34) != 0


print("=" * 78)
print("2.0.1a: #983[r].+12 -> #41[v].+4 -> #40[p].+6 -> item")
mismo = otro = fuera = 0
ej = []
for r in range(N2):
    v = f3(rows2[r], 12)
    if not v or v >= 4096:
        continue
    if not any(v2[v]):
        fuera += 1
        continue
    p = u16(v2[v], 4)
    if p >= 4096:
        fuera += 1
        continue
    i2 = u16(p2[p], 6)
    if i2 == r:
        mismo += 1
    else:
        otro += 1
        if len(ej) < 10:
            ej.append((r, v, p, i2))
print("mismo=%d otro=%d fuera=%d (de %d filas con +12)" % (mismo, otro, fuera, mismo + otro + fuera))
for e in ej:
    print("   ej: item %d v=%d p=%d -> +6=%d" % e)

print("=" * 78)
print("2.0.1a: #41[+4] partId -> rango y #40[+6] < 4600")
pp = [u16(v2[r], 4) for r in range(4096) if any(v2[r])]
print("pobladas #41=%d ; max partId=%d ; partId >= 4096: %d" % (len(pp), max(pp), sum(1 for x in pp if x >= 4096)))
it = [u16(p2[r], 6) for r in range(4096) if u16(p2[r], 6)]
print("#40 +6 != 0: %d ; max=%d ; >= 4600: %d" % (len(it), max(it), sum(1 for x in it if x >= 4600)))

print("=" * 78)
print("3.0.0: #44[+6] vs #40[+6] en filas homonimas (valores < 4600)")
eq = diff = 0
for r in range(4096):
    a, b = u16(p3[r], 6), u16(p2[r], 6)
    if a < 4600 and b < 4600:
        if a == b:
            eq += 1
        else:
            diff += 1
print("igual=%d distinto=%d" % (eq, diff))

print("=" * 78)
print("3.0.0: de los 'otro' en la cadena, que %6 tiene el item (mismo nombre?)")
# cuantos pares (r, i2) tienen el mismo nombreIndex en #1097
ni = lambda r: f3(rows3[r], 34)
mismo_ni = 0
tot = 0
for r in range(N):
    v = f3(rows3[r], 12)
    if not v or v >= 4096 or not any(v3[v]):
        continue
    p = u16(v3[v], 4)
    i2 = u16(p3[p], 6)
    if i2 >= N:
        continue
    if i2 != r:
        tot += 1
        if ni(i2) == ni(r):
            mismo_ni += 1
print("pares 'otro' con mismo nameIndex: %d de %d" % (mismo_ni, tot))
