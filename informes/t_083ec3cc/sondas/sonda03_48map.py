# -*- coding: utf-8 -*-
"""t_083ec3cc — anatomia de #48: region flotante, cola +64..+99, cruces con #45/#44/#46."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, t44, t47, t43  # noqa: E402

SEP = "=" * 78


def f32(row, o):
    return struct.unpack_from("<f", row, o)[0]


print(SEP)
print("030 region +0..+63: filas con algun byte != 0 y sus 16 floats")
nz = [r for r in range(4096) if any(t48[r][:64])]
print("  filas con +0..+63 != 0: %d ; lista %s" % (len(nz), nz))
for r in nz:
    fl = [f32(t48[r], o) for o in range(0, 64, 4)]
    print("  #48[%4d] shape=%-3d byte95=%-2d : %s" % (r, t48[r][91], t48[r][95],
          " ".join("%g" % x for x in fl)))

print(SEP)
print("031 mapa byte a byte de la cola +64..+99 sobre las 4096 filas")
for o in range(64, 100):
    c = Counter(t48[r][o] for r in range(4096))
    print("  +%-2d dv=%-4d top=%s" % (o, len(c), c.most_common(8)))

print(SEP)
print("032 cola como u16 (offsets pares) y u32 (+64,+68,+72,+76,+80,+84,+88,+92,+96)")
for o in range(64, 100, 2):
    c = Counter(u16(t48[r], o) for r in range(4096))
    print("  u16 +%-2d dv=%-5d top=%s" % (o, len(c), c.most_common(6)))
for o in range(64, 100, 4):
    c = Counter(u32(t48[r], o) for r in range(4096))
    print("  u32 +%-2d dv=%-5d top=%s" % (o, len(c), c.most_common(6)))

print(SEP)
print("033 filas tipicas +64..+99 en bytes (r: +64..+99)")
for r in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 100, 500, 1713, 2000, 3308, 4095):
    row = t48[r]
    print("  #48[%4d] %s" % (r, " ".join("%02x" % b for b in row[64:])))
    print("           u16: %s" % " ".join("%d" % u16(row, o) for o in range(64, 100, 2)))

print(SEP)
print("034 filas de #48 usadas por #45 (U) vs no usadas (N)")
pob = [r for r in range(4096) if any(v3[r])]
U = set(u16(v3[r], 0) for r in pob)
N = set(range(4096)) - U
print("  |U|=%d |N|=%d ; fila 0 en U? %s" % (len(U), len(N), 0 in U))
for o in range(64, 100):
    cu = Counter(t48[r][o] for r in U)
    cn = Counter(t48[r][o] for r in N)
    print("  +%-2d U: %-30s N: %s" % (o, cu.most_common(4), cn.most_common(3)))

print(SEP)
print("035 cruce modelo<->pieza: (modelId, partId) de #45 y uso de #48[m]")
pares = [(u16(v3[r], 0), u16(v3[r], 4)) for r in pob]
print("  pares: %d ; modelos distintos: %d ; piezas distintas: %d ; pares distintos: %d"
      % (len(pares), len(set(m for m, p in pares)), len(set(p for m, p in pares)), len(set(pares))))
por_m = defaultdict(set)
por_p = defaultdict(set)
for m, p in pares:
    por_m[m].add(p)
    por_p[p].add(m)
print("  modelos con >1 pieza: %d (max %d) ; piezas con >1 modelo: %d (max %d)"
      % (sum(1 for s in por_m.values() if len(s) > 1), max(len(s) for s in por_m.values()),
         sum(1 for s in por_p.values() if len(s) > 1), max(len(s) for s in por_p.values())))
print("  ejemplos modelo con varias piezas: %s"
      % [(m, sorted(s)) for m, s in por_m.items() if len(s) > 1][:5])
print("  ejemplos pieza con varios modelos: %s"
      % [(p, sorted(s)[:6]) for p, s in por_p.items() if len(s) > 1][:5])

# la misma pareja (m,p) con varios indices de variacion?
mult = Counter(pares)
print("  pares repetidos en varias filas de #45: %d ; max %d" % (sum(1 for c in mult.values() if c > 1), max(mult.values())))
# shape (+91) y byte95 para cada par
print("  shape (+91) por modelo: distintos %d ; rango %s" % (len(set(t48[m][91] for m in U)), (min(t48[m][91] for m in U), max(t48[m][91] for m in U))))
print("  byte95 por modelo: %s" % Counter(t48[m][95] for m in U).most_common())
print("  shape de filas no usadas: %s" % Counter(t48[m][91] for m in N).most_common(10))
