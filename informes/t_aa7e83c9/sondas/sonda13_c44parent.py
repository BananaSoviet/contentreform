# -*- coding: utf-8 -*-
"""Filas #44 con +0 no nulo y distinto de si mismas: volcado comparativo."""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, v3, rows3, N, u16, f3, nombre  # noqa: E402

filas = [108, 109, 110, 111, 112, 113, 4, 793]
cols = ["+6 item", "+2", "+4", "+8", "+10", "+18", "+20", "+22", "+24", "+26", "+28", "+32",
        "+34", "+36", "+38", "+39", "+40", "+41", "+42", "+43", "+44", "+46", "+48", "+50",
        "+52", "+54", "+56", "+58", "+60", "+62", "+64", "+66", "+68", "+70", "+72", "+80", "+81", "+82"]
offs = [6, 2, 4, 8, 10, 18, 20, 22, 24, 26, 28, 32, 34, 36, 38, 39, 40, 41, 42, 43, 44, 46, 48, 50, 52, 54, 56, 58, 60, 62, 64, 66, 68, 70, 72, 80, 81, 82]

print("fila  " + " ".join("%6s" % c for c in cols))
for r in filas:
    print("%-5d " % r + " ".join("%6d" % u16(p3[r], o) for o in offs))
print()
print("nombre del item de cada fila:")
for r in filas:
    it = u16(p3[r], 6)
    print("  %-5d +0=%-5d item=%-5d %s" % (r, u16(p3[r], 0), it, nombre(it)[:34] if it < N else ""))

# cuantas filas tienen +0 = fila y cuantas +0 no nulo -> item igual a la propia
otra = [r for r in range(4096) if u16(p3[r], 0) not in (0, r)]
print("\nfilas con +0 distinto de 0 y de si misma: %d" % len(otra))
mismo_item = sum(1 for r in otra if u16(p3[u16(p3[r], 0)], 6) == u16(p3[r], 6))
print("  con el mismo item que el destino: %d" % mismo_item)
print("  destino con +0 == su propia fila: %d" % sum(1 for r in otra if u16(p3[u16(p3[r], 0)], 0) == u16(p3[r], 0)))
print("  destino con +0 == 0: %d" % sum(1 for r in otra if u16(p3[u16(p3[r], 0)], 0) == 0))

# variaciones asociadas a esas filas
print("\nvariaciones que apuntan a esas filas (partId):")
for r in filas:
    vs = [v for v in range(4096) if any(v3[v]) and u16(v3[v], 4) == r]
    print("  #44[%d]: %d variaciones %s" % (r, len(vs), vs[:6]))
