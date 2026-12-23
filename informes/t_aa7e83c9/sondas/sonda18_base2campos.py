# -*- coding: utf-8 -*-
"""2.0.1a (#41 variaciones, #40 piezas): mismos campos y offsets que 3.0.0."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v2, p2, raw2, u16, f3, g2  # noqa: E402

def tabla2(i, stride, count):
    raw = g2(i)
    return [raw[64 + stride * r:64 + stride * (r + 1)] for r in range(count)]

t42 = tabla2(42, 4, 256)
t44 = tabla2(44, 100, 4096)
pob = [r for r in range(4096) if any(v2[r])]
print("2.0.1a #41 pobladas: %d" % len(pob))
print("  +2 siempre 0: %s" % all(v2[r][2] == 0 and v2[r][3] == 0 for r in pob))
mods = [u16(v2[r], 0) for r in pob]
parts = [u16(v2[r], 4) for r in pob]
print("  +0 modelId: distintos %d, max %d, ceros %d" % (len(set(mods)), max(mods), mods.count(0)))
print("  +4 partId : distintos %d, max %d, ceros %d" % (len(set(parts)), max(parts), parts.count(0)))
ok = sum(1 for m in set(mods) if m < 4096 and t44[m][0x5B] < 256 and any(t42[t44[m][0x5B]][:3]))
print("  modelId -> #44[+0x5B] -> #42 dims >0: %d de %d modelos distintos" % (ok, len(set(mods))))
print("  +10: %s" % __import__("collections").Counter(v2[r][10] for r in pob).most_common())

it = [u16(p2[r], 6) for r in range(4096)]
print("#40 piezas: +6 item no nulo %d ; distintos %d ; max %d" % (sum(1 for x in it if x), len(set(it)) - (1 if 0 in it else 0), max(it)))
self0 = sum(1 for r in range(4096) if u16(p2[r], 0) == r)
print("#40 +0 == fila: %d ; +0 != 0 y != fila: %d ; +0 == 0: %d"
      % (self0, sum(1 for r in range(4096) if u16(p2[r], 0) not in (0, r)),
         sum(1 for r in range(4096) if u16(p2[r], 0) == 0)))
nz = [r for r in range(4096) if u16(p2[r], 0) not in (0, r)]
cols = [o for o in range(0, 80, 2) if o != 0]
dif = sorted(sum(1 for o in cols if p2[r][o:o + 2] != p2[u16(p2[r], 0)][o:o + 2]) for r in nz)
print("  clon: u16 distintos mediana %d (de %d filas)" % (dif[len(dif) // 2] if dif else -1, len(nz)))
