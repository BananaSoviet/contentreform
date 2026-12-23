# -*- coding: utf-8 -*-
"""Sonda 03: #69 vs #64 (2.0.1a), #537 vs #486, #1227 vs #1107 en detalle."""
import sys
import os
import struct
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import E3, E2, g3, g2, rows, u16, u32

it2 = g2(983)
r2 = rows(it2, 68, 4600)
disc2 = {r for r, x in enumerate(r2) if u16(x, 20) == 48}
it3 = g3(1097)
r3 = rows(it3, 56, 6000)
disc3 = {r for r, x in enumerate(r3) if u16(x, 20) == 48}

print("=== #64 (2.0.1a) filas: hex de muestras ===")
b64 = g2(64)
r64 = rows(b64, 12, 512)
for i in (0, 1, 2, 3, 14, 50, 100, 150, 200, 250, 300, 470):
    print("  [%3d] %s" % (i, r64[i].hex()))
print("no nulas:", sum(1 for x in r64 if any(x)), "todo cero:", sum(1 for x in r64 if not any(x)))
# formas de fila
formas = Counter(x.hex() for x in r64 if not u16(x, 0))
print("formas de fila con item=0 (top):", formas.most_common(10))
print("item=0 total:", sum(1 for x in r64 if not u16(x, 0)), "de esas todo-cero:", sum(1 for x in r64 if not any(x)))

# grupos #64 y #69 con filas
print("\n=== #69 (3.0.0) fila hex muestras ===")
b69 = g3(69)
r69 = rows(b69, 12, 512)
for i in (0, 2, 14, 56, 57, 150, 280, 300, 470):
    print("  [%3d] %s" % (i, r69[i].hex()))

# pertenencia de grupos a discos
def grupos_de(rows_, fn_item, fn_grupo):
    d = defaultdict(list)
    for i, x in enumerate(rows_):
        it = fn_item(x)
        if it:
            d[fn_grupo(x)].append((i, it))
    return d

print("\n=== #69 (3.0.0) grupos ===")
g69 = grupos_de(r69, lambda x: u16(x, 0), lambda x: u16(x, 10))
for g, l in sorted(g69.items()):
    its = sorted(set(it for _, it in l))
    ords = sorted(set(u16(r3[i - 0], 0) for _ in []))  # placeholder
    print("  grupo 0x%04x: %3d celdas, %2d items distintos, filas %s, items(primeros)=%s"
          % (g, len(l), len(its), [i for i, _ in l][:8], its[:6]))
print("\n=== #64 (2.0.1a) grupos ===")
g64 = grupos_de(r64, lambda x: u16(x, 0), lambda x: u16(x, 10))
for g, l in sorted(g64.items()):
    its = sorted(set(it for _, it in l))
    print("  grupo 0x%04x: %3d celdas, %2d items distintos, filas %s, items(primeros)=%s"
          % (g, len(l), len(its), [i for i, _ in l][:8], its[:6]))

# diffs campo a campo entre #64 y #69 en celdas con item (por item y orden)
print("\n=== forma #64 vs #69 de celdas con item ===")
c64 = Counter(tuple(struct.unpack_from("<HHHHBBH", x, 0)) for x in r64 if u16(x, 0))
c69 = Counter(tuple(struct.unpack_from("<HHHHBBH", x, 0)) for x in r69 if u16(x, 0))
print("#69 formas (a,b,c,d,e,grupo) top:", Counter((a, b, c, d, e, hex(g)) for (it, a, b, c, d, e, g) in c69.elements()).most_common(12))
print("#64 formas top:", Counter((a, b, c, d, e, hex(g)) for (it, a, b, c, d, e, g) in c64.elements()).most_common(12))
# campos a,b,c,d,e por grupo en #64
print("#64 a:", Counter(u16(x, 2) for x in r64 if u16(x, 0)).most_common())
print("#64 b nz:", Counter(u16(x, 4) for x in r64 if u16(x, 0) and u16(x, 4) != 0xFFFF).most_common(5))
print("#64 c:", Counter(u16(x, 6) for x in r64 if u16(x, 0)).most_common(5))
print("#64 d:", Counter(x[8] for x in r64 if u16(x, 0)).most_common())
print("#64 e:", Counter(x[9] for x in r64 if u16(x, 0)).most_common())

# correspondencia de item -> filas de #1097/#983 y ordinal
print("\n=== item 3764 en #69: fila y ordinal de #1097 ===")
print("3764 es disco en 3.0.0:", 3764 in disc3, "ordinal:", u16(r3[3764], 38) >> 8)
print("filas #69 con item 3764:", [(i, struct.unpack_from("<HHHHBBH", r69[i], 0)) for i in range(512) if u16(r69[i], 0) == 3764])
print("filas #64 con item 3764? (2.0.1a):", [(i, struct.unpack_from("<HHHHBBH", r64[i], 0)) for i in range(512) if u16(r64[i], 0) == 3764])
# ordinales de items de #64
print("ordinales #983 (2.0.1a) de items #64:", sorted({u16(r2[it], 38) >> 8 for it in {u16(x, 0) for x in r64 if u16(x, 0)}}))
# ordinales #69
print("ordinales #1097 (3.0.0) de items #69:", sorted({u16(r3[it], 38) >> 8 for it in {u16(x, 0) for x in r69 if u16(x, 0)}}))

# #537 vs #486
print("\n=== #486 (2.0.1a) primeras filas hex ===")
b486 = g2(486)
print("len", len(b486), "hdr count", u16(b486, 0), "ver", u16(b486, 4), "hdr[8:64]", b486[8:64].hex())
print("primeros 64 hdr:", b486[:64].hex())
print("tail 8:", b486[-8:].hex())
r486 = rows(b486, 12, 201)
print("no nulas 486:", sum(1 for x in r486 if any(x)), "no nulas 537:", sum(1 for x in rows(g3(537), 24, 201) if any(x)))
nz486 = [i for i, x in enumerate(r486) if any(x)]
nz537 = [i for i, x in enumerate(rows(g3(537), 24, 201)) if any(x)]
print("ords no nulas 2.0.1a:", nz486)
print("ords no nulas 3.0.0:", nz537)
t537 = rows(g3(537), 24, 201)
for r in (1, 2, 44, 50, 51, 55, 70, 74, 75):
    print("  ord %3d  #486=%s  #537=%s" % (r, r486[r].hex(), t537[r].hex()))
# comparar lista unica de 486 con alguna de A/B/C de 537
coinc = Counter()
for r in range(201):
    x = tuple(u16(r486[r], o) for o in (0, 2, 4)) if r < 201 else ()
    if r486[r][6:12]:
        t = tuple(r486[r][6:12])
    for nm, offs in (("A", (0, 2, 4)), ("B", (6, 8, 10)), ("C", (12, 14, 16))):
        if tuple(u16(t537[r], o) for o in offs) == x and any(x):
            coinc[nm] += 1
print("lista 486 == A/B/C de 537:", dict(coinc))
print("cola 486 == cola 537:", sum(1 for r in range(201) if r486[r][6:12] == t537[r][18:24]), "/201")
print("no nulas en 486 y no en 537:", sorted(set(nz486) - set(nz537)))
print("no nulas en 537 y no en 486:", sorted(set(nz537) - set(nz486)))

# #1227 vs #1107 diffs
print("\n=== #1227 vs #1107 diffs ===")
t1227 = rows(g3(1227), 28, 5500)
t1107 = rows(g2(1107), 28, 5500)
dif = [i for i in range(5500) if t1227[i] != t1107[i]]
print("filas distintas:", len(dif), "primeras:", dif[:15])
for i in dif[:5]:
    print("  %d  1227=%s\n       1107=%s" % (i, t1227[i].hex(), t1107[i].hex()))
