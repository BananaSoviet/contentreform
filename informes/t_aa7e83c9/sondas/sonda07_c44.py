# -*- coding: utf-8 -*-
"""#44 (pieza, 4096x84): estructura interna, diferencias con 2.0.1a y solape con #45."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, p2, v3, t47, t48, t46, rows3, N, u16, u32, f3, nombre  # noqa: E402

SEP = "=" * 78
print(SEP)
print("A. +0 u16 = id propio de la fila?")
eq = [(r, u16(p3[r], 0)) for r in range(4096)]
print("u16 +0 == fila: %d de 4096 ; +0 != 0: %d" % (sum(1 for r, x in eq if r == x),
                                                   sum(1 for r, x in eq if x)))
nz_no = [r for r, x in eq if x and x != r]
print("no nulos y != fila: %d (ej %s)" % (len(nz_no), nz_no[:8]))
if nz_no:
    r = nz_no[0]
    print("   fila %d -> +0=%d ; #44[+0]=%s" % (r, u16(p3[r], 0), p3[u16(p3[r], 0)][:20].hex()))

print(SEP)
print("B. igualdades entre columnas del registro (#44)")
cols = {}
for o in range(0, 80, 2):
    cols[("u16", o)] = b"".join(p3[r][o:o + 2] for r in range(4096))
for o in range(84):
    cols[("u8", o)] = bytes(p3[r][o] for r in range(4096))
keys = list(cols)
for i in range(len(keys)):
    for j in range(i + 1, len(keys)):
        a, b = keys[i], keys[j]
        if cols[a] == cols[b]:
            print("  identicas: %s %s" % (a, b))

print(SEP)
print("C. 3.0.0 #44 vs 2.0.1a #40: desplazamiento de las columnas comunes")
# [0:38] igual ; +38..+42 nuevos ; +43..+83 == #40[+38:+78]
for o in range(0, 38):
    eqn = sum(1 for r in range(4096) if p3[r][o] == p2[r][o])
    if eqn < 4096 * 0.98:
        print("  +%-2d igual 3.0.0 vs 2.0.1a: %d / 4096" % (o, eqn))
print("  (solo se listan los offsets <38 con <98 % de filas iguales)")
for o in range(38, 79):
    eqn = sum(1 for r in range(4096) if p3[r][o + 5] == p2[r][o])
    if eqn < 4096 * 0.98:
        print("  #44 +%-2d vs #40 +%-2d: iguales %d / 4096" % (o + 5, o, eqn))

print(SEP)
print("D. los 5 bytes nuevos +38..+42")
for o in range(38, 43):
    print("  +%d: %s" % (o, Counter(p3[r][o] for r in range(4096)).most_common()))
# combinaciones
comb = Counter(bytes(p3[r][38:43]) for r in range(4096))
print("  combinaciones (ordenadas por frecuencia): %s" % comb.most_common(8))
print("  filas con alguno de los 5 != 0: %d" % sum(1 for r in range(4096) if any(p3[r][38:43])))

print(SEP)
print("E. byte +43 (2.0.1a +38) y la prueba 'soft' de PokoHex (part[0x26]==1 && model[0x5F]==2)")
print("  +43 (3.0.0): %s" % Counter(p3[r][43] for r in range(4096)).most_common(6))
print("  +38 (2.0.1a #40): %s" % Counter(p2[r][38] for r in range(4096)).most_common(6))
print("  #48 +0x5F: %s" % Counter(t48[r][0x5F] for r in range(4096)).most_common(6))

print(SEP)
print("F. solape #45 <-> #44: misma fila = misma cosa?")
pobl45 = sum(1 for r in range(4096) if any(v3[r]))
print("  #45 pobladas %d ; #44 +6 != 0 %d ; #44 filas todo-cero 0"
      % (pobl45, sum(1 for r in range(4096) if u16(p3[r], 6))))
ambos = sum(1 for r in range(4096) if any(v3[r]) and u16(p3[r], 6))
print("  filas i con #45[i] poblada Y #44[i].+6 != 0: %d" % ambos)
print("  #45[i] poblada e i en partId de alguna variacion: %d"
      % sum(1 for i in range(4096) if any(v3[i]) and any(u16(v3[r], 4) == i for r in range(4096))))
print("  #44.+6 != 0 y fila usada como partId por alguna variacion: %d"
      % sum(1 for i in range(4096) if u16(p3[i], 6) and any(u16(v3[r], 4) == i for r in range(4096))))
print("  #44[i].+0 == #45[i].+0 (modelo): %d de 4096" % sum(1 for i in range(4096) if u16(p3[i], 0) == u16(v3[i], 0)))
print("  #44[i].+0 == #45[i].+4 (pieza): %d de 4096" % sum(1 for i in range(4096) if u16(p3[i], 0) == u16(v3[i], 4)))

print(SEP)
print("G. volcado de filas #44 contiguas (ejemplos para ver el patron)")
for r in list(range(0, 6)) + [116, 598, 1001, 1013, 1282]:
    print("  #44[%4d] %s" % (r, p3[r].hex()))
    print("          +0=%4d +2=%4d +4=%4d +6=%4d +8=%3d +10=%5d +18=%5d +20=%2d +22=%4d +24=%4d +26=%4d +32=%2d"
          % (u16(p3[r], 0), u16(p3[r], 2), u16(p3[r], 4), u16(p3[r], 6), u16(p3[r], 8),
             u16(p3[r], 10), u16(p3[r], 18), u16(p3[r], 20), u16(p3[r], 22), u16(p3[r], 24),
             u16(p3[r], 26), p3[r][32]))
