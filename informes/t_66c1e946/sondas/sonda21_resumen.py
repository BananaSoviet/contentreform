# -*- coding: utf-8 -*-
"""Sonda 21: resumen cifrado de la fila #1097 (3.0.0) para el informe."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

f2 = lambda r, o: int.from_bytes(r[o:o + 2], "little")
L = []
def p(*a):
    L.append(" ".join(str(x) for x in a))

p("# filas 6000; vacias (+42==0):", sum(1 for r in range(N) if not viva(r)),
  "; vivas:", sum(1 for r in range(N) if viva(r)))

# --- filas gemelas +38 == 18
gem = [r for r in range(N) if viva(r) and rows3[r][38] == 18]
p("\n## +38 == 18 (gemelas): n =", len(gem))
p("  +20==0:", sum(1 for r in gem if f3(rows3[r], 20) == 0),
  " +30==0:", sum(1 for r in gem if f3(rows3[r], 30) == 0),
  " +46==15:", sum(1 for r in gem if rows3[r][46] == 15),
  " +52==0:", sum(1 for r in gem if f3(rows3[r], 52) == 0),
  " +54==0:", sum(1 for r in gem if rows3[r][54] == 0),
  " +8==1:", sum(1 for r in gem if f3(rows3[r], 8) == 1))
p("  todas las 6 condiciones:", sum(1 for r in gem if f3(rows3[r], 20) == 0 and f3(rows3[r], 30) == 0
                                   and rows3[r][46] == 15 and f3(rows3[r], 52) == 0
                                   and rows3[r][54] == 0 and f3(rows3[r], 8) == 1))
p("  +42:", Counter(rows3[r][42] for r in gem).most_common())
p("  +16:", Counter(f3(rows3[r], 16) for r in gem).most_common(8))
p("  +47:", Counter(rows3[r][47] for r in gem).most_common())
by16 = defaultdict(list)
for r in range(N):
    if viva(r) and f3(rows3[r], 34):
        by16[f3(rows3[r], 34)].append(r)
pares = 0
for ni, rs in by16.items():
    if len(rs) == 2 and any(rows3[r][38] == 18 for r in rs) and any(rows3[r][38] != 18 for r in rs):
        pares += 1
p("  nameIndex con exactamente 2 vivas (una gemela y una primaria):", pares)
p("  gemelas cuyo nameIndex no tiene primaria:", sum(1 for r in gem if f3(rows3[r], 34) and not any(
    x != r and rows3[x][38] != 18 for x in by16.get(f3(rows3[r], 34), []))))
p("  gemelas con nameIndex == 0:", sum(1 for r in gem if f3(rows3[r], 34) == 0))

# --- +16
v16 = [f3(rows3[r], 16) for r in range(N) if viva(r)]
p("\n## +16: distintos vivas", len(set(v16)), " 9999 vivas", sum(1 for x in v16 if x == 9999),
  " 0 vivas", sum(1 for x in v16 if x == 0))
p("  top:", Counter(v16).most_common(12))
p("  max no-9999:", max(x for x in v16 if x != 9999))
p("  filas +16==fila:", sum(1 for r in range(N) if viva(r) and f3(rows3[r], 16) == r))
# bloques: valores consecutivos por familia -> cuantos valores tienen vecino +-1
s16 = set(v16) - {9999}
p("  valores con vecino consecutivo (+1 o -1):", sum(1 for v in s16 if (v + 1) in s16 or (v - 1) in s16), "/", len(s16))
# cross-base por nameIndex (solo filas primarias)
m3 = defaultdict(list)
for r in range(N):
    if viva(r) and f3(rows3[r], 34) and rows3[r][38] != 18:
        m3[f3(rows3[r], 34)].append(r)
m2 = defaultdict(list)
for r in range(len(rows2)):
    ni = f2(rows2[r], 34)
    if ni and rows2[r][26] != 0:  # heuristica de fila viva en 2.0.1a
        m2[ni].append(r)
ig = dif = 0
ej = []
for ni, r2s in m2.items():
    for r3 in m3.get(ni, []):
        for r2 in r2s:
            a, b = f2(rows2[r2], 16), f3(rows3[r3], 16)
            if a == b:
                ig += 1
            else:
                dif += 1
                if len(ej) < 6:
                    ej.append((ni, r2, a, r3, b))
p("  mismo nameIndex 2.0.1a<->3.0.0 (primarias): +16 igual %d, distinto %d (%.1f%% igual)" % (ig, dif, 100.0 * ig / max(1, ig + dif)))
p("  ejemplos distintos:", ej)

# --- +20 y +30
v20 = Counter(f3(rows3[r], 20) for r in range(N) if viva(r))
v30 = Counter(f3(rows3[r], 30) for r in range(N) if viva(r))
p("\n## +20: distintos", len(v20), "top", v20.most_common(10))
p("## +30: distintos", len(v30), "todos:", sorted(v30.items(), key=lambda x: -x[1]))

# --- +22
p22 = [r for r in range(N) if viva(r) and f3(rows3[r], 22)]
g22 = defaultdict(list)
for r in p22:
    g22[f3(rows3[r], 22)].append(r)
p("\n## +22: filas", len(p22), "valores", len(g22), "max", max(f3(rows3[r], 22) for r in p22),
  "grupos>1:", sum(1 for v, rs in g22.items() if len(rs) > 1))
p("  top grupos:", [(v, len(rs)) for v, rs in sorted(g22.items(), key=lambda x: -len(x[1]))[:6]])

# --- bytes 40..55: censo vivido
p("\n## bytes 40..55 (vivas)")
for off in range(40, 56):
    c = Counter(rows3[r][off] for r in range(N) if viva(r))
    p("  +%d: %d valores, %d no ceros, top %s" % (off, len(c), sum(n for v, n in c.items() if v), c.most_common(5)))

# --- gasto de bytes
p("\n## recuento de bytes de la fila (56 B)")
# verificados: 8..9,12..13,18..19,26..27,32..33,34..35,38,39
ver = list(range(8, 10)) + list(range(12, 14)) + list(range(18, 20)) + list(range(26, 28)) + \
      list(range(32, 36)) + [38, 39]
cero = [0, 1, 2, 3, 4, 5, 6, 7, 10, 11, 14, 15, 25, 29, 49, 50, 55]
p("  verificados:", len(ver), ver)
p("  ceros siempre:", len(cero), cero)
p("  resto:", 56 - len(ver) - len(cero), sorted(set(range(56)) - set(ver) - set(cero)))

print("\n".join(L))
