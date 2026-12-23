# -*- coding: utf-8 -*-
"""Verificaciones de #1097 (3.0.0): desc=nameIndex, familia +26, +12->#45,
+39->#537, vacia, reservados, clases. Solo lectura; solo cifras."""
import os
import struct
import sys
from collections import Counter, defaultdict
from collections import defaultdict as dd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import (LANGS, descs3, f3, g2, g3, nombres3, rows2, rows3, texto_es)  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]


def sec(t):
    print("\n" + t)


# ---- 1. geometria / cabecera / vacias
sec("1. Geometria y fila vacia")
raw = None
print("filas 6000 x 56 + 64 =", 64 + 6000 * 56)
print("filas == PLANTILLA:", sum(1 for r in range(6000) if rows3[r] == PLANTILLA))
print("filas con b42==0:", sum(1 for r in range(6000) if rows3[r][42] == 0),
      "; == PLANTILLA y b42==0:", sum(1 for r in range(6000) if rows3[r] == PLANTILLA and rows3[r][42] == 0),
      "; PLANTILLA con b42!=0:", sum(1 for r in range(6000) if rows3[r] == PLANTILLA and rows3[r][42] != 0))
zero_off = [o for o in range(56) if all(rows3[r][o] == 0 for r in range(6000))]
print("bytes siempre 0 en las 6000 filas:", zero_off)

# ---- 2. desc index = nameIndex
sec("2. Descripcion: fila = nameIndex (3.0.0, ES)")
nok, _, _ = nombres3("es")
dok, drows = descs3("es")
ni = Counter(f3(rows3[r], 34) for r in range(6000))
used = set(ni) - {0}
print("|dok|=%d |nok|=%d |nameIndex usados (distintos, !=0)|=%d" % (len(dok), len(nok), len(used)))
print("|dok & used|=%d  (azar %.1f)" % (len(dok & used), len(dok) * len(used) / 4000.0))
print("desc filas usadas por algun nameIndex: %d de %d" % (len(dok & used), len(dok)))
# recall / precision sobre filas con nameIndex != 0
nz = [r for r in range(6000) if f3(rows3[r], 34) != 0]
hit = sum(1 for r in nz if f3(rows3[r], 34) in dok)
print("filas con nameIndex!=0 cuyo nameIndex esta en dok: %d de %d = %.3f" % (hit, len(nz), hit / len(nz)))
print("tasa esperada por azar con margen |dok|/4000: %.3f" % (len(dok) / 4000.0))
huerf = sorted(d for d in dok if d not in used)
print("desc con texto y fila no usada por ningun nameIndex: %d ; primeras: %s" % (len(huerf), huerf[:10]))
# desc filas con texto: las 3079 filas usan cuantas desc distintas
print("nameIndex distintos usados con desc: %d" % len(dok & used))
# ¿desc alguna vez con nameIndex=0?
print("desc fila 0 con texto:", 0 in dok)

# ---- 3. +26 familia
sec("3. +26 -> cabeza de familia (base 11238)")
col26 = [struct.unpack_from("<H", rows3[r], 26)[0] for r in range(6000)]
base = 11238
heads = [r for r in range(6000) if col26[r] == base + r]
nz26 = [r for r in range(6000) if col26[r]]
ptr_ok = sum(1 for r in nz26 if base <= col26[r] < base + 6000)
dest = Counter(col26[r] - base for r in nz26)
head_set = set(heads)
print("base 11238: cabezas (+26==11238+r) %d ; filas con +26!=0 %d ; en rango %d" % (len(heads), len(nz26), ptr_ok))
print("puntos fijos de la cabeza (h en heads y h es destino): %d" % len(head_set & set(dest)))
print("filas cuyo destino es cabeza: %d de %d" % (sum(n for h, n in dest.items() if h in head_set), len(nz26)))
print("filas cuyo destino NO es cabeza: %d ; destinos: %s" % (len(nz26) - sum(n for h, n in dest.items() if h in head_set),
      [(h, n) for h, n in dest.items() if h not in head_set][:10]))
print("familias (destinos distintos): %d ; tam top: %s" % (len(dest), Counter(dest.values()).most_common(8)))
# barrido de bases vecinas
scores = []
for b in range(11230, 11247):
    s = sum(1 for r in nz26 if b <= col26[r] < b + 6000 and col26[col26[r] - b] == col26[r])
    scores.append((b, s))
print("barrido base: %s" % (scores,))
# cabeza en su familia
print("cabezas con su propia fila en su familia: %d de %d" % (sum(1 for h in heads if h in dest or h == h), len(heads)))

# ---- 4. +12 -> #45
sec("4. +12 -> #45 (variaciones, 4096 x 16)")
b45 = g3(45)
r45 = [b45[64 + 16 * i:64 + 16 * (i + 1)] for i in range(4096)]
pop45 = [any(x) for x in r45]
base = sum(pop45) / 4096.0
vals12 = [struct.unpack_from("<H", rows3[r], 12)[0] for r in range(6000)]
nz12 = [v for v in vals12 if v]
print("#45 3.0.0: pobladas %d/4096 = %.3f ; +12: distintos %d, no nulos %d, max %d"
      % (sum(pop45), base, len(set(vals12)), len(nz12), max(vals12)))
hit = sum(1 for v in nz12 if pop45[v])
print("+12 no nulo -> #45[v] poblada: %d/%d = %.3f (base %.3f)" % (hit, len(nz12), hit / len(nz12), base))
for sh in range(-3, 4):
    h = sum(1 for v in nz12 if 0 <= v + sh < 4096 and pop45[v + sh])
    print("  shift %+d: %.3f" % (sh, h / len(nz12)))
# bloques: familias decoradas con valores contiguos?
fams = dd(list)
for r in range(6000):
    if col26[r]:
        fams[col26[r]].append(r)
cnt_blocks = 0
for k, rs in fams.items():
    vs = sorted(set(struct.unpack_from("<H", rows3[r], 12)[0] for r in rs if struct.unpack_from("<H", rows3[r], 12)[0]))
    if len(vs) > 1 and vs == list(range(vs[0], vs[-1] + 1)) and vs[0] % 16 == 0:
        cnt_blocks += 1
print("familias con >1 +12 en bloque contiguo alineado a 16: %d de %d" % (cnt_blocks, sum(1 for rs in fams.values() if len(rs) > 1)))
# prueba: cada fila de una familia con +12 distinto -> #45 distinta
ok = 0; tot = 0
for k, rs in fams.items():
    vs = [struct.unpack_from("<H", rows3[r], 12)[0] for r in rs if struct.unpack_from("<H", rows3[r], 12)[0]]
    if len(rs) > 1 and len(vs) == len(rs):
        tot += 1
        if len(set(vs)) == len(vs):
            ok += 1
print("familias con +12 no nulo en todas sus filas y distintos por fila: %d de %d" % (ok, tot))
# valores de +12 no usados que caen en #45 poblada
print("#45 pobladas no referenciadas por +12: %d" % sum(1 for i, p in enumerate(pop45) if p and i not in set(vals12)))

# ---- 5. +39 -> #537 ordinal
sec("5. +39 (byte alto de +38) -> #537 ordinal (discos)")
b537 = g3(537)
n537 = (len(b537) - 64) // 24
rows537 = [b537[64 + 24 * i:64 + 24 * (i + 1)] for i in range(n537)]
ord_nn = [i for i, r in enumerate(rows537) if any(r)]
hi = [rows3[r][39] for r in range(6000)]
nz39 = [r for r in range(6000) if rows3[r][39]]
print("#537: %d filas, no nulas %d, max ordinal %d" % (n537, len(ord_nn), max(ord_nn)))
print("filas con +39 != 0: %d ; todos en ord_nn: %s ; ord_nn sin fila: %s"
      % (len(nz39), all(rows3[r][39] in ord_nn for r in nz39),
         sorted(set(ord_nn) - set(hi))))
print("+39 de las filas no nulas: %s" % sorted(rows3[r][39] for r in nz39))
# en 2.0.1a: byte +39 (68 B rows)
hi2 = [rows2[r][39] for r in range(4600)]
nz39_2 = [r for r in range(4600) if rows2[r][39]]
print("2.0.1a: filas con byte +39 != 0: %d ; valores: %s" % (len(nz39_2), sorted(set(hi2))[:12]))
b537_2 = g2(537)
n537_2 = (len(b537_2) - 64) // 24
ord2 = [i for i in range(n537_2) if any(b537_2[64 + 24 * i:64 + 24 * (i + 1)])]
print("2.0.1a #537: %d filas, no nulas %d" % (n537_2, len(ord2)))

# ---- 6. clases b42/b43 y +42==0
sec("6. Clases (+42,+43) en 6000 filas")
print(Counter((rows3[r][42], rows3[r][43]) for r in range(6000)).most_common())
