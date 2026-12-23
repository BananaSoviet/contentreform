# -*- coding: utf-8 -*-
"""t_083ec3cc — #46 completa y estructura interna de #48 (floats, bytes, u16)."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, t44, t47  # noqa: E402

SEP = "=" * 78


def f32(row, o):
    return struct.unpack_from("<f", row, o)[0]


print(SEP)
print("020 #46 completa (255 filas): agrupada por x=+0")
gr = defaultdict(list)
for r in range(255):
    w, h, d = t46[r][0], t46[r][1], t46[r][2]
    gr[w].append((r, h, d))
for w in sorted(gr):
    print("  x=%2d n=%2d : %s" % (w, len(gr[w]), gr[w]))
uniq = set(tuple(t46[r][:3]) for r in range(255))
print("  filas 0..254: %d ; tuplas distintas: %d ; max %s ; min %s" % (255, len(uniq),
      max(tuple(t46[r][:3]) for r in range(255)), min(tuple(t46[r][:3]) for r in range(255))))
dup = Counter(tuple(t46[r][:3]) for r in range(255))
print("  tuplas repetidas: %s" % [(k, c) for k, c in dup.items() if c > 1])

print(SEP)
print("021 #48 como 25 palabras u32 y como float, filas elegidas")
for r in (0, 1, 2, 3, 5, 6, 35, 91, 1984, 2246, 2531, 2702, 3305, 3306, 1, 4095):
    row = t48[r]
    print("  #48[%4d] +0..+3=%d" % (r, u32(row, 0)))
    for o in range(0, 100, 4):
        w = u32(row, o)
        f = f32(row, o)
        if w:
            print("     +%-2d u32=%-12d 0x%08x float=%g" % (o, w, w, f))
    print("     bytes: %s" % row.hex())

print(SEP)
print("022 #48: columnas de 4 B con interpretacion float plausible (finito, |f|<=1000, distinto 0) que NO cruzan bytes")
# comprobar alineacion 4: cada u32 con >0 y valor float en rango plausible
for o in range(0, 100, 4):
    vals = [u32(t48[r], o) for r in range(4096)]
    fl = [struct.unpack("<f", struct.pack("<I", v))[0] for v in vals]
    nz = sum(1 for v in vals if v)
    if not nz:
        continue
    okf = sum(1 for x in fl if x == x and abs(x) < 1e6 and x != 0)
    smallint = sum(1 for v in vals if v < 100000)
    # heuristica: float si casi todos los no ceros son floats "limpios" y no ints pequenos
    fs = sorted(set(round(x, 4) for x in fl if x == x and abs(x) < 1e6))
    print("  +%-2d nz=%-4d int<100k=%-4d floats_dist=%d muestra=%s" % (o, nz, smallint, len(fs), fs[:10]))

print(SEP)
print("023 #48: campos u16/u8 no constantes con desplazamiento exacto")
base = 64
for o in range(0, 100, 2):
    c16 = Counter(u16(t48[r], o) for r in range(4096))
    if len(c16) > 1 and len(c16) < 80:
        print("  u16 +%-2d dv=%-3d top=%s" % (o, len(c16), c16.most_common(6)))
for o in range(100):
    c8 = Counter(t48[r][o] for r in range(4096))
    if len(c8) > 1 and len(c8) < 40:
        print("  u8  +%-2d dv=%-3d top=%s" % (o, len(c8), c8.most_common(6)))
