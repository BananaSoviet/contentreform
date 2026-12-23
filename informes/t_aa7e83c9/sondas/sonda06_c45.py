# -*- coding: utf-8 -*-
"""#45 (variacion): que es cada campo. Cadenas con #48/#46/#44 y con #1097."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, t47, t48, t46, rows3, N, u16, f3, nombre  # noqa: E402

SEP = "=" * 78
pob = [r for r in range(4096) if any(v3[r])]
print(SEP)
print("poblacion #45: %d pobladas / %d ; 1933 todo-cero" % (len(pob), 4096))
# invariantes de bytes en las pobladas
ceros = [o for o in range(16) if all(v3[r][o] == 0 for r in pob)]
print("bytes cero en TODAS las pobladas: %s" % ceros)

print(SEP)
print("A. +0 modelId -> #48 (modelos/aspecto, 4096x100)")
mod = [u16(v3[r], 0) for r in pob]
print("valores distintos %d ; min %d max %d ; >=4096: %d ; ==0: %d"
      % (len(set(mod)), min(mod), max(mod), sum(1 for x in mod if x >= 4096), mod.count(0)))
shapes = Counter(t48[m][0x5B] for m in mod if m < 4096)
print("shape = #48[modelId][+0x5B]: distintos %d ; valores %s"
      % (len(shapes), shapes.most_common(8)))
dim_ok = 0
dim_bad = 0
for m in set(mod):
    sh = t48[m][0x5B]
    d = t46[sh][:3] if sh < 256 else b""
    if len(d) == 3 and all(x > 0 for x in d):
        dim_ok += 1
    else:
        dim_bad += 1
print("shape con dimensiones >0 en #46: %d de %d ; malos %d" % (dim_ok, dim_ok + dim_bad, dim_bad))
# modelos distintos, cuantos usados por varias variaciones
mult = Counter(mod)
print("modelos usados por 1 variacion: %d ; por >1: %d ; max %d"
      % (sum(1 for k, c in mult.items() if c == 1), sum(1 for k, c in mult.items() if c > 1),
         max(mult.values())))

print(SEP)
print("B. +4 partId -> #44 (piezas)")
part = [u16(v3[r], 4) for r in pob]
print("distintos %d ; max %d ; >=4096: %d ; ==0: %d" % (len(set(part)), max(part),
                                                       sum(1 for x in part if x >= 4096), part.count(0)))
# partId == fila de la variacion?
print("partId == fila de #45: %d de %d" % (sum(1 for r in pob if u16(v3[r], 4) == r), len(pob)))
# #44[part].+0 == part ?
print("#44[partId].+0 == partId: %d de %d" % (sum(1 for r in pob if u16(p3[u16(v3[r], 4)], 0) == u16(v3[r], 4)), len(pob)))

print(SEP)
print("C. +6 u16 (980 no nulos)")
c6 = Counter(u16(v3[r], 6) for r in pob)
print("valores: %s" % c6.most_common(10))
print("rango: min %d max %d ; distintos %d" % (min(c6), max(c6), len(c6)))
# candidatos: indice en #47/#48/#44/#46/#1097?
for nombre_t, tab, lim in (("#44", p3, 4096), ("#47", t47, 4096), ("#48", t48, 4096),
                           ("#46", t46, 256), ("#1097", rows3, 6000)):
    ok = sum(1 for k in c6 if k != 0 and k < lim)
    print("  valores de +6 dentro de %s (1..%d): %d de %d distintos" % (nombre_t, lim - 1, ok, len(c6) - 1))

print(SEP)
print("D. +8/+9: (u16 +8) y su descomposicion")
print("u16 +8 valores: %s" % Counter(u16(v3[r], 8) for r in pob).most_common(20))
print("u8 +8: %s" % Counter(v3[r][8] for r in pob).most_common())
print("u8 +9: %s" % Counter(v3[r][9] for r in pob).most_common())

print(SEP)
print("E. +10 u8 grupo y +11")
print("+10: %s" % Counter(v3[r][10] for r in pob).most_common())
print("+11: nz=%d dv=%d max=%d ; top %s"
      % (sum(1 for r in pob if v3[r][11]), len(set(v3[r][11] for r in pob)), max(v3[r][11] for r in pob),
         Counter(v3[r][11] for r in pob).most_common(6)))

print(SEP)
print("F. +12 u16 y +14 u16: mascaras")
print("+12: %s" % Counter(u16(v3[r], 12) for r in pob).most_common(10))
print("+14: %s" % Counter(u16(v3[r], 14) for r in pob).most_common(12))
bits12 = Counter()
bits14 = Counter()
for r in pob:
    x = u16(v3[r], 12)
    for b in range(16):
        if x >> b & 1:
            bits12[b] += 1
    x = u16(v3[r], 14)
    for b in range(16):
        if x >> b & 1:
            bits14[b] += 1
print("bits +12: %s" % sorted(bits12.items()))
print("bits +14: %s" % sorted(bits14.items()))
