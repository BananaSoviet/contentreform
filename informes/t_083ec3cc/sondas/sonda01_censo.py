# -*- coding: utf-8 -*-
"""t_083ec3cc — cabeceras y censo basico de #48 (3.0.0) y #46 (3.0.0) / #44/#42 (2.0.1a)."""
import os
import sys
import struct
from collections import Counter

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, raw48, raw46, t44, t43, u16, u32, g3, g2  # noqa: E402

SEP = "=" * 78

print(SEP)
print("013 #48 3.0.0: len=%d count=%d version=%d" % (len(raw48), u32(raw48, 0), u32(raw48, 4)))
print("  cabecera 64 B: %s" % raw48[:64].hex())
print("#46 3.0.0: len=%d count=%d version=%d" % (len(raw46), u32(raw46, 0), u32(raw46, 4)))
print("  cabecera 64 B: %s" % raw46[:64].hex())

print(SEP)
print("014 #46 filas (256 x 4): rango y cola")
col = [Counter(t46[r][c] for r in range(256)) for c in range(4)]
for c in range(4):
    print("  +%d dv=%d top=%s" % (c, len(col[c]), col[c].most_common(8)))
nz = [r for r in range(256) if any(t46[r])]
print("  filas != 0: %d ; rango %s ; fila 0 = %s ; fila 255 = %s" % (len(nz), (min(nz), max(nz)), t46[0].hex(), t46[255].hex()))
for r in list(range(0, 20)) + [250, 251, 252, 253, 254, 255]:
    print("    #46[%3d] = %s" % (r, tuple(t46[r][:3])))

print(SEP)
print("015 #48 filas no nulas y su +0")
nz48 = [r for r in range(4096) if any(t48[r])]
print("  filas != 0: %d ; rango %s ; fila 0 = %s" % (len(nz48), (min(nz48), max(nz48)), t48[0].hex()))
print("  +0 u32 dv=%d ; valores: %s" % (len(set(u32(t48[r], 0) for r in range(4096))),
                                         Counter(u32(t48[r], 0) for r in range(4096)).most_common(8)))
print("  +1 / +2 / +3 u8: %s / %s / %s" % (Counter(t48[r][1] for r in range(4096)).most_common(4),
                                          Counter(t48[r][2] for r in range(4096)).most_common(4),
                                          Counter(t48[r][3] for r in range(4096)).most_common(4)))
# filas con +0 != 0
for r in [r for r in range(4096) if u32(t48[r], 0)][:8]:
    print("    #48[%4d] +0=%d : %s" % (r, u32(t48[r], 0), t48[r].hex()))
# filas que usa #45
from comun_aa import v3
pob = [r for r in range(4096) if any(v3[r])]
mods = sorted(set(u16(v3[r], 0) for r in pob))
print("  modelId usados (1713?): %d ; de ellos con +0 != 0: %d" % (len(mods), sum(1 for m in mods if u32(t48[m], 0))))
print("  fila 0 de #48: %s" % t48[0].hex())
print("  filas 1..6 de #48:")
for r in range(1, 7):
    print("    #48[%4d] = %s" % (r, t48[r].hex()))
print(SEP)
print("016 #48 columnas +88..+99 y +60..+99 (las que no salieron en sonda15)")
for d in range(100):
    cc = Counter(t48[r][d] for r in range(4096))
    if d >= 60 or len(cc) <= 2:
        print("  +%-2d dv=%-4d %s" % (d, len(cc), cc.most_common(5)))
