# -*- coding: utf-8 -*-
"""t_083ec3cc — cola de #48 como campos u16/u8; candidatos de referencia y cruces con #45/#44/#1097."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, t44, t47, rows3, N, viva, f3, nombre, g3  # noqa: E402

SEP = "=" * 78
pob = [r for r in range(4096) if any(v3[r])]
U = sorted(set(u16(v3[r], 0) for r in pob))
Ns = [r for r in range(4096) if r not in set(U)]
par = {u16(v3[r], 0): u16(v3[r], 4) for r in pob}  # ojo: solo uno si hay varios

print(SEP)
print("040 #48: igualdad de columnas (pares de bytes) y campos u16 desde +64")
for o in range(64, 88, 2):
    cU = Counter(u16(t48[r], o) for r in U)
    cN = Counter(u16(t48[r], o) for r in Ns)
    print("  u16 +%-2d |U| dv=%-4d top=%-52s | |N| dv=%-4d top=%s"
          % (o, len(cU), cU.most_common(5), len(cN), cN.most_common(3)))
print("  +64==+66: %d/4096 ; +65==+67: %d/4096" % (
    sum(1 for r in range(4096) if t48[r][64] == t48[r][66]),
    sum(1 for r in range(4096) if t48[r][65] == t48[r][67])))

print(SEP)
print("041 valores de +70/+72/+74 para filas U (primeras 40 por modelId)")
for m in U[:40]:
    print("  m=%-4d +64=%-5d +66=%-5d +68=%-5d +70=%-5d +72=%-5d +74=%-5d | +76..+85: %s | +86..+99: %s"
          % (m, u16(t48[m], 64), u16(t48[m], 66), u16(t48[m], 68), u16(t48[m], 70),
             u16(t48[m], 72), u16(t48[m], 74),
             " ".join("%d" % u16(t48[m], o) for o in range(76, 86, 2)),
             " ".join("%02x" % b for b in t48[m][86:100])))

print(SEP)
print("042 candidatos: cada campo u16 de #48 frente a tablas")
vivas = set(r for r in range(N) if viva(r))
piezas = set(r for r in range(4096) if u16(p3[r], 6) != 0)
for o in range(64, 76, 2):
    vals = [u16(t48[m], o) for m in U]
    nz = [v for v in vals if v]
    dv = len(set(nz))
    print("  +%d U nz=%d dv=%d max=%d" % (o, len(nz), dv, max(nz) if nz else 0))
    for nom, lim in (("#1097 fila", 6000), ("#1097 viva", None), ("#44 pieza", 4096),
                     ("#45 fila", 4096), ("#48 fila", 4096), ("#47 fila", 4096), ("#46 forma", 255)):
        if lim is None:
            en = sum(1 for v in nz if v in vivas)
            print("     en %-12s: %d de %d" % (nom, en, len(nz)))
        else:
            en = sum(1 for v in nz if 0 < v < lim)
            print("     en %-12s (1..%d): %d de %d" % (nom, lim - 1, en, len(nz)))

print(SEP)
print("043 +70/+72/+74: coinciden con item/nombre/forma del propio modelo?")
# para cada par (m, partId) de #45: item = #44.partId.+6 ; nombre y useKind de #1097[item]
for nom, col in (("+70", 70), ("+72", 72), ("+74", 74)):
    ok_item = ok_name = ok_row = ok_shape = tot = 0
    for r in pob:
        m, p = u16(v3[r], 0), u16(v3[r], 4)
        v = u16(t48[m], col)
        if not v:
            continue
        tot += 1
        it = u16(p3[p], 6)
        if v == it:
            ok_item += 1
        if v < N and v == p:
            ok_row += 1
        if v < 256 and v == t48[m][91]:
            ok_shape += 1
        if it and it < N and v == f3(rows3[it], 34):
            ok_name += 1
    print("  %s !=0 en pares=%d ; ==item %d ; ==partId %d ; ==shape %d ; ==nameIndex(item) %d"
          % (nom, tot, ok_item, ok_row, ok_shape, ok_name))

print(SEP)
print("044 campos +70/+72/+74 frente a columnas de #1097[item] y #44[partId]")
cols1097 = [(8, "tradeValue"), (12, "variationIndex"), (16, "designId"), (20, "designGroupId"),
            (22, "templateId"), (24, "familyHead"), (26, "familyGroup"), (30, "diseno?"),
            (34, "nameIndex"), (40, "colorVariantId"), (42, "grupo"), (44, "materialClass"),
            (46, "useKind"), (48, "subUseKind")]
for col in (64, 66, 68, 70, 72, 74):
    best = []
    for off, nm in cols1097:
        ok = tot = 0
        for r in pob:
            m, p = u16(v3[r], 0), u16(v3[r], 4)
            v = u16(t48[m], col)
            it = u16(p3[p], 6)
            if v and it and it < N:
                tot += 1
                if v == f3(rows3[it], off):
                    ok += 1
        if tot and ok > 0.15 * tot:
            best.append((nm, ok, tot))
    print("  +%d vs #1097 campo: %s" % (col, best))
