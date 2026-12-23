# -*- coding: utf-8 -*-
"""Referencias de #44 a filas de #1097: +10/+12/+14/+16/+18 (u16) frente a +6."""
import sys
from collections import Counter
sys.path.insert(0, "informes/t_eeef5063/sondas")
from comun_ee import p3, p2, u16, rows3, N, viva, nombre

for base, tab in (("3.0.0", p3), ("2.0.1a", p2)):
    print("\n== base", base)
    for o in (10, 12, 14, 16, 18):
        if base == "2.0.1a" and o >= 38:
            continue
        nz = [r for r in range(4096) if u16(tab[r], o)]
        live = [r for r in nz if 0 < u16(tab[r], o) < N and viva(u16(tab[r], o))]
        same = []
        for r in live:
            it = u16(tab[r], 6)
            if 0 < it < N and viva(it) and nombre(it) == nombre(u16(tab[r], o)):
                same.append(r)
        print("  +%02d u16: nz=%d  destino #1097 vivo=%d  mismo nombre que +6=%d" %
              (o, len(nz), len(live), len(same)))

print("\n== +14 3.0.0: diferencias de la fila destino frente a la fila +6 (#1097)")
difs = Counter()
for r in range(4096):
    v = u16(p3[r], 14); it = u16(p3[r], 6)
    if v and 0 < it < N and 0 < v < N and viva(it) and viva(v):
        d = tuple(i for i in range(56) if rows3[it][i] != rows3[v][i])
        difs[d] += 1
for d, n in difs.most_common(8):
    print("  difiere en %-20s : %d pares" % (str(d), n))
print("  pares vivos con +14:", sum(difs.values()), " patrones distintos:", len(difs))

print("\n== +14 y +30 iguales entre bases")
print("  +14 iguales 3.0.0/2.0.1a: %d/4096 (2.0.1a nz=%d)" % (
    sum(1 for r in range(4096) if u16(p3[r], 14) == u16(p2[r], 14)),
    sum(1 for r in range(4096) if u16(p2[r], 14))))
print("  +30 iguales 3.0.0/2.0.1a: %d/4096" % sum(1 for r in range(4096) if p3[r][30:32] == p2[r][30:32]))
