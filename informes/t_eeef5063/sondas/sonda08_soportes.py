# -*- coding: utf-8 -*-
"""Soportes (filas != 0) de las columnas y agrupamiento por Jaccard; contingencias de grupos."""
from comun_ee import p3, u16
from collections import Counter, defaultdict

S = {o: frozenset(i for i in range(4096) if p3[i][o] != 0) for o in range(84)}
print("=== pares de columnas con soporte casi identico (Jaccard >= 0.85) ===")
for i in range(84):
    if not S[i]: continue
    for j in range(i + 1, 84):
        if not S[j]: continue
        jac = len(S[i] & S[j]) / len(S[i] | S[j])
        if jac >= 0.85:
            print("  +%02d nz=%4d  ~  +%02d nz=%4d  J=%.3f  (int=%d, solo_i=%d, solo_j=%d)" % (
                i, len(S[i]), j, len(S[j]), jac, len(S[i] & S[j]),
                len(S[i] - S[j]), len(S[j] - S[i])))

print("\n=== triples 71..79: contingencias fila a fila ===")
for a, b in ((71, 74), (71, 77), (74, 77), (72, 75), (72, 78), (75, 78), (73, 76), (73, 79), (76, 79)):
    c = Counter((p3[i][a], p3[i][b]) for i in range(4096))
    print("  (+%d,+%d): %s" % (a, b, dict(sorted(c.items()))))

print("\n=== grupo +24,+44,+47,+54: contingencias ===")
for a in (44, 45, 47, 48, 54, 52, 25, 34, 36, 26, 22):
    c = Counter((p3[i][24] != 0, p3[i][a] != 0) for i in range(4096))
    print("  (+24!=0, +%02d!=0): %s" % (a, dict(c)))
print("\n  filas +24!=0: cuantas con +44!=0:", len(S[24] & S[44]), " de", len(S[24]))
print("  cont +44 vs +47:", Counter((p3[i][44], p3[i][47]) for i in S[24]))
print("  cont +44 vs +54:", Counter((p3[i][44], p3[i][54]) for i in S[24]).most_common(12))
print("  cont +54 vs +52:", Counter((p3[i][54] != 0, p3[i][52] != 0) for i in range(4096)))
print("  cont +24 vs +34:", Counter((p3[i][24], p3[i][34]) for i in range(4096)).most_common(14))

print("\n=== filas 71/72/73: valores de otros campos ===")
for grp, offs in (("71=1", 71), ("72=1", 72), ("73!=0", 73)):
    rows = [i for i in range(4096) if p3[i][offs]]
    print(" %s: %d filas" % (grp, len(rows)))
    for o in (71, 72, 73, 74, 75, 76, 77, 78, 79, 20, 24, 28, 32, 43):
        print("    +%02d: %s" % (o, dict(sorted(Counter(p3[i][o] for i in rows).items())[:8])))
