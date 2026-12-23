# -*- coding: utf-8 -*-
"""+0 de #44 como 'pieza canonica': filas que apuntan a otra se le parecen?"""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, u16  # noqa: E402

otra = [r for r in range(4096) if u16(p3[r], 0) not in (0, r)]
print("filas con +0 -> otra fila: %d" % len(otra))
cols = [o for o in range(0, 84, 2) if o != 0]
dif = []
for r in otra:
    t = u16(p3[r], 0)
    d = tuple(o for o in cols if p3[r][o:o + 2] != p3[t][o:o + 2])
    dif.append((len(d), r, t, d))
dif.sort()
print("u16 distintos frente al destino: min %d mediana %d max %d"
      % (dif[0][0], dif[len(dif) // 2][0], dif[-1][0]))
print("filas con <=3 u16 distintos: %d ; <=6: %d ; >15: %d"
      % (sum(1 for n, *_ in dif if n <= 3), sum(1 for n, *_ in dif if n <= 6),
         sum(1 for n, *_ in dif if n > 15)))
print("offsets que suelen diferir (top): %s"
      % Counter(o for n, r, t, d in dif for o in d).most_common(12))
for n, r, t, d in dif[:6]:
    print("  fila %d -> %d ; %d difs en %s" % (r, t, n, d[:10]))

# control: pares al azar de filas, cuantos u16 difieren
import random
random.seed(1)
ctrl = []
for _ in range(300):
    a, b = random.sample(range(4096), 2)
    ctrl.append(sum(1 for o in cols if p3[a][o:o + 2] != p3[b][o:o + 2]))
ctrl.sort()
print("control (pares al azar): mediana %d u16 distintos ; <=3: %d de 300"
      % (ctrl[150], sum(1 for n in ctrl if n <= 3)))

# filas con +0 == self: cuantas son 'clon destino' de alguien
tgt = Counter(u16(p3[r], 0) for r in otra)
print("filas con +0==self que son destino de algun clon: %d" % sum(1 for r in range(4096) if u16(p3[r], 0) == r and tgt.get(r)))
print("filas con +0==0 que son destino de algun clon: %d" % sum(1 for r in range(4096) if u16(p3[r], 0) == 0 and tgt.get(r)))
print("filas destino distintas: %d" % len(tgt))
