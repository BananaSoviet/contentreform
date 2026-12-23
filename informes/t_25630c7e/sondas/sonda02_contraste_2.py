# -*- coding: utf-8 -*-
"""Sonda 02: contraste 3.0.0 <-> 2.0.1a de las tablas de discos y reparto."""
import sys
import os
import struct
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import E3, E2, g3, g2, rows, u16, u32

print("=== 2.0.1a #486 y 3.0.0 #537 geometria ===")
for base, E, g, i in ((3, E3, g3, 537), (2, E2, g2, 486)):
    e = E[i]
    b = g(i)
    print("base %d #%d raw=%d packed=%d bytes=%d count=%d ver=%d" % (
        base, i, e.raw_size, e.packed_size, len(b), u16(b, 0), u16(b, 4)))

# #983 discos en 2.0.1a y #1097 discos en 3.0.0
it2 = g2(983)
r2 = rows(it2, 68, 4600)
it3 = g3(1097)
r3 = rows(it3, 56, 6000)
disc2 = [r for r, x in enumerate(r2) if u16(x, 20) == 48]
disc3 = [r for r, x in enumerate(r3) if u16(x, 20) == 48]
print("\ndiscos por +20==48: 2.0.1a %d ; 3.0.0 %d" % (len(disc2), len(disc3)))
print("2.0.1a +39 (discOrdinal) de esos:", sorted(u16(r2[r], 38) >> 8 for r in disc2))
print("3.0.0 +39:", sorted(u16(r3[r], 38) >> 8 for r in disc3))

print("\n=== #537 (3.0.0) vs #486 (2.0.1a) filas ===")
b537 = g3(537)
b486 = g2(486)
t537 = rows(b537, 24, 201)
t486 = rows(b486, 12, 201) if len(b486) == 64 + 201 * 12 else None
print("486 len", len(b486), "rows12?", t486 is not None)
if t486:
    nz3 = [r for r in range(201) if any(t537[r])]
    nz2 = [r for r in range(201) if any(t486[r])]
    print("no nulas 3.0.0 %d ; 2.0.1a %d" % (len(nz3), len(nz2)))
    print("3.0.0 ords:", nz3)
    print("2.0.1a ords:", nz2)
    print("solo3:", sorted(set(nz3) - set(nz2)), "solo2:", sorted(set(nz2) - set(nz3)))
    # comparar listas: 3.0.0 A=+0..5, B=+6..11, C=+12..17, tail +18..23
    coinc = Counter()
    for r in nz3:
        a = tuple(u16(t537[r], o) for o in (0, 2, 4))
        b = tuple(u16(t537[r], o) for o in (6, 8, 10))
        c = tuple(u16(t537[r], o) for o in (12, 14, 16))
        x = tuple(u16(t486[r], o) for o in (0, 2, 4))
        for nm, l in (("A", a), ("B", b), ("C", c)):
            if l == x:
                coinc[nm] += 1
    print("listas 3.0.0 iguales a la lista unica de 2.0.1a (por ordinal):", dict(coinc))
    # cola
    cola_igual = sum(1 for r in range(201) if t486[r][6:12] == t537[r][18:24])
    print("cola igual 2.0.1a vs 3.0.0: %d/201" % cola_igual)

print("\n=== tablas 512x12 en 2.0.1a: cual es la de celdas de disco ===")
cands = [64, 496, 995, 1001, 1192, 1572]
for idx in cands:
    b = g2(idx)
    rws = rows(b, 12, 512)
    items = [u16(x, 0) for x in rws]
    con = [x for x in items if x]
    en_disc2 = sum(1 for x in con if x in disc2)
    distintos = len(set(con))
    # forma de casillas
    vacias = sum(1 for x in rws if x == struct.pack("<HHHHBBH", 0, 0, 0xFFFF, 0xFFFF, 0, 0, 0x0A00))
    print("#%-5d nover=%s  con_item=%-4d items<=? max=%-5s en_filas_disco_2.0.1a=%-4d distintos=%-4d vacia_0A00=%d"
          % (idx, u16(b, 4), len(con), max(con) if con else 0, en_disc2, distintos, vacias))
    # grupos presentes
    gr = Counter(struct.unpack_from("<HHHHBBH", x, 0)[6] for x in rws if struct.unpack_from("<HHHHBBH", x, 0)[0])
    print("    grupos con item:", sorted((hex(k), v) for k, v in gr.items()))
    # muestras de items
    print("    muestra items:", sorted(con)[:12])

print("\n=== #69 (3.0.0) censo ===")
b69 = g3(69)
r69 = rows(b69, 12, 512)
print("vacia 0A00:", sum(1 for x in r69 if x == struct.pack("<HHHHBBH", 0, 0, 0xFFFF, 0xFFFF, 0, 0, 0x0A00)))
con69 = [x for x in r69 if u16(x, 0)]
print("con item:", len(con69), "distintos:", len(set(u16(x, 0) for x in con69)),
      "en discos 3.0.0:", sum(1 for x in con69 if u16(x, 0) in disc3))
print("grupos:", sorted((hex(k), v) for k, v in Counter(u16(x, 10) for x in con69).items()))
print("a:", Counter(u16(x, 2) for x in con69).most_common())
print("b:", Counter(u16(x, 4) for x in con69).most_common(5))
print("c:", Counter(u16(x, 6) for x in con69).most_common(5))
print("d:", Counter(x[8] for x in con69).most_common())
print("e:", Counter(x[9] for x in con69).most_common())
print("no con item, forma:", Counter(x.hex() for x in r69 if not u16(x, 0)).most_common(8))
# filas 0 y especiales
print("fila0:", r69[0].hex())
esp = [i for i, x in enumerate(r69) if u16(x, 2) not in (0, 1)]
print("filas con a not in (0,1):", [(i, r69[i].hex(), struct.unpack_from("<HHHHBBH", r69[i], 0)) for i in esp])

print("\n=== #1227 (3.0.0) vs #1107 (2.0.1a) ===")
for base, E, g, i in ((3, E3, g3, 1227), (2, E2, g2, 1107)):
    e = E[i]
    b = g(i)
    print("base %d #%d raw=%d bytes=%d count=%d ver=%d md5?" % (base, i, e.raw_size, len(b), u16(b, 0), u16(b, 4)))
b1107 = g2(1107)
t1107 = rows(b1107, 28, 5500)
t1227 = rows(g3(1227), 28, 5500)
print("identicas byte a byte 1227 vs 1107: %d/5500" % sum(1 for a, b in zip(t1227, t1107) if a == b))
def resumen(t):
    c = Counter()
    for x in t:
        c[x[:24] == bytes(24)] += 1
    nover = [i for i, x in enumerate(t) if any(x)]
    return len(nover), nover[:20], (nover[-1] if nover else None)
print("1227 no vacias:", resumen(t1227))
print("1107 no vacias:", resumen(t1107))
# campos item en una y otra
it1227 = sorted({u16(x, 16 + 2 * j) for x in t1227 for j in range(4) if u16(x, 16 + 2 * j)})
it1107 = sorted({u16(x, 16 + 2 * j) for x in t1107 for j in range(4) if u16(x, 16 + 2 * j)})
print("items 1227 distintos=%d max=%d ; items 1107 distintos=%d max=%d ; comunes=%d"
      % (len(it1227), max(it1227), len(it1107), max(it1107), len(set(it1227) & set(it1107))))
print("items 1227 en discos 3.0.0:", sum(1 for x in it1227 if x in disc3), "/", len(it1227))
print("items 1107 en discos 2.0.1a:", sum(1 for x in it1107 if x in disc2), "/", len(it1107))
print("muestra items 1227:", it1227[:20])
print("muestra items 1107:", it1107[:20])
