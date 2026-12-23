# -*- coding: utf-8 -*-
"""Sonda 08: reglas de la gemela (+16/+32), +40 caso a caso, y pruebas de prediccion por descripcion de +52."""
import sys, os, re
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
d = por_nameindex()
pares = []
for ni, rs in d.items():
    if len(rs) == 2:
        g = [r for r in rs if rows3[r][38] == 18]
        p = [r for r in rs if rows3[r][38] != 18]
        if len(g) == 1 and len(p) == 1:
            pares.append((p[0], g[0]))
gem = [r for r in V if rows3[r][38] == 18]

print("=== gemela +16 frente a bolsillo +16 (por bloques de 1000) ===")
t = defaultdict(Counter)
for p, g in pares:
    t[(f3(rows3[p], 16) // 1000) * 1000][f3(rows3[g], 16)] += 1
for k in sorted(t):
    print("  bolsillo +16 en %5d..%5d -> gemela +16 %s" % (k, k + 999, t[k].most_common(4)))

print("\n=== gemela +16 sin bloque (valores sueltos) ===")
suel = [(p, g) for p, g in pares if f3(rows3[g], 16) not in (8000, 8400, 8800, 8900, 9600, 9800, 9900, 9999, 9700)]
print("pares con gemela +16 suelto: %d" % len(suel))
print(Counter((rows3[p][42], rows3[p][45], rows3[p][46]) for p, g in suel).most_common(8))
for p, g in suel[:10]:
    print("  P %4d +16=%-5d +20=%-3d +42=%-2d +45=%-2d +46=%-2d %-22s -> G +16=%-5d +32=%s G+12=%d"
          % (p, f3(rows3[p], 16), f3(rows3[p], 20), rows3[p][42], rows3[p][45], rows3[p][46],
             nombre(p).split(" / ")[0][:22], f3(rows3[g], 16), f3(rows3[g], 32), f3(rows3[g], 12)))

print("\n=== gemela +32 por gemela +16 y bolsillo +42 ===")
print(sorted(Counter((f3(rows3[g], 16) in (8000, 8400, 8800, 8900), f3(rows3[g], 32)) for p, g in pares).items()))
print("twin +32=9999 y twin +16 de bloque:", sum(1 for p, g in pares if f3(rows3[g], 32) == 9999 and f3(rows3[g], 16) in (8000, 8400, 8800, 8900)))
print("twin +32=9999 por (bolsillo+42, bolsillo+45):", Counter((rows3[p][42], rows3[p][45]) for p, g in pares if f3(rows3[g], 32) == 9999).most_common(8))
print("twin +32=9600 por (bolsillo+42, bolsillo+45):", Counter((rows3[p][42], rows3[p][45]) for p, g in pares if f3(rows3[g], 32) == 9600).most_common(8))

print("\n=== +40: cobertura y grupos ===")
v40 = sorted(Counter(rows3[r][40] for r in V if rows3[r][40]).items())
print("valores no nulos: %d distintos: %s" % (len(v40), [v for v, n in v40]))
print("filas totales con +40 != 0:", sum(n for v, n in v40))
falt = [x for x in range(1, 54) if x not in [v for v, n in v40]]
print("faltan de 1..53:", falt)
# por nameIndex: cuantas filas y valores
g40 = defaultdict(list)
for r in V:
    if rows3[r][40]:
        g40[f3(rows3[r], 34)].append((rows3[r][40], r))
multi = {k: v for k, v in g40.items() if len(v) > 1}
print("nameIndex con +40 != 0: %d; con varias filas: %d" % (len(g40), len(multi)))
for k, v in list(multi.items())[:6]:
    print("  ni=%d: %s" % (k, [(x, nombre(r).split(" / ")[0]) for x, r in v]))
# filas sin +40 con variantes de color (multi-fila mismo nameIndex)
print("filas con +40=0 en nameIndex de 5 filas:", sum(1 for ni, rs in d.items() if len(rs) == 5 and all(rows3[r][40] == 0 for r in rs)))
print("nameIndex de 5 vivas:", sum(1 for ni, rs in d.items() if len(rs) == 5), " de 4:", sum(1 for ni, rs in d.items() if len(rs) == 4), " de 3:", sum(1 for ni, rs in d.items() if len(rs) == 3))

print("\n=== +52: pruebas de prediccion por descripcion ===")
def dt(r):
    return re.sub(r"<[^>]+>", " ", (desc(r) or "")).lower()
reglas = [
    ("bit9 conecta", 9, r"conect|seguidos|encaj|en l\b|cadena|unir|uniendo"),
    ("bit10 come", 10, r"cóme|tóma|sabor|inger|amargo|picante|potenciar"),
    ("bit12 crece", 12, r"crecer|crece|germin|brotar|regar|riega|madurar|florec|planta"),
    ("bit14 germina/riega", 14, r"germin|brotar|riégalo|riega|marchitado|crecimiento"),
    ("bit13 coloca", 13, r"coloca|decora|colgar|cuelga|adorno|mobiliario"),
    ("bit15 arbolito", 15, r"crecimiento|todavía no|tardará|pronto"),
    ("bit11 sin nombre", 11, None),
]
for nom, bit, rx in reglas:
    rs = [r for r in V if (f3(rows3[r], 52) >> bit) & 1]
    if rx is None:
        print("%-22s n=%4d sin nombre %d  sin desc %d" % (nom, len(rs), sum(1 for r in rs if not nombre(r).strip()), sum(1 for r in rs if not (desc(r) or "").strip())))
        continue
    hit = [r for r in rs if re.search(rx, dt(r))]
    allhit = [r for r in V if re.search(rx, dt(r))]
    print("%-22s n=%4d con patron %4d (%.0f%%)  base patron %4d/%d=%.0f%%  lift %.1f"
          % (nom, len(rs), len(hit), 100.0 * len(hit) / len(rs), len(allhit), len(V),
             100.0 * len(allhit) / len(V), (len(hit) / len(rs)) / (len(allhit) / len(V))))

print("\n=== +54: who is 12 ===")
rs12 = [r for r in V if rows3[r][54] == 12]
print("+54=12 por +46:", Counter(rows3[r][46] for r in rs12))
print("nombres +46=5:", "; ".join(nombre(r).split(" / ")[0][:16] for r in rs12 if rows3[r][46] == 5)[:400])
print("nombres +46=2:", "; ".join(nombre(r).split(" / ")[0][:16] for r in rs12 if rows3[r][46] == 2)[:400])
print("+54=12 por +42:", Counter(rows3[r][42] for r in rs12))
print("+54=12 por +48:", Counter(rows3[r][48] for r in rs12))
