# -*- coding: utf-8 -*-
"""Cruces por variacion: invariantes por variacion, homonimos, y campos #45 vs pieza."""
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, rows3, N, u16, f3  # noqa: E402

SEP = "=" * 78
usos = defaultdict(list)
for r in range(N):
    v = f3(rows3[r], 12)
    if v and v < 4096:
        usos[v].append(r)
pob = set(r for r in range(4096) if any(v3[r]))
usados = {v: rs for v, rs in usos.items() if v in pob}
print("variaciones distintas usadas (pobladas): %d ; objetos: %d" % (len(usados), sum(len(x) for x in usados.values())))
print("objetos cuya variacion NO esta poblada: %d (en %d variaciones distintas)"
      % (sum(len(rs) for v, rs in usos.items() if v not in pob),
         len(set(v for v in usos if v not in pob))))
mult = Counter(len(rs) for v, rs in usados.items())
print("tamano de los grupos de objetos por variacion: %s" % sorted(mult.items()))

print(SEP)
print("A. invariantes dentro de cada grupo de objetos que comparten variacion (grupos >= 2)")
grupos = [(v, rs) for v, rs in usados.items() if len(rs) >= 2]
print("grupos >= 2: %d ; filas implicadas: %d" % (len(grupos), sum(len(rs) for v, rs in grupos)))
offs = list(range(0, 56, 2)) + [40, 41, 42, 43, 44, 46, 47, 48, 51, 54]
const = Counter()
vari = Counter()
for v, rs in grupos:
    for o in offs:
        vals = set(rows3[r][o] if o in (40, 41, 42, 43, 44, 46, 47, 48, 51, 54) else f3(rows3[r], o) for r in rs)
        if len(vals) == 1:
            const[o] += 1
        else:
            vari[o] += 1
print("offset : constante en el grupo / variable")
for o in offs:
    if const[o] or vari[o]:
        print("   +%-2d : %-5d / %-5d" % (o, const[o], vari[o]))

print(SEP)
print("B. homonimos: filas con el mismo nameIndex comparten +12?")
gr = defaultdict(list)
for r in range(N):
    if rows3[r][42] != 0:
        gr[f3(rows3[r], 34)].append(r)
comparten = sum(1 for k, rs in gr.items() if len(rs) > 1 and len(set(f3(rows3[r], 12) for r in rs)) == 1)
total_multi = sum(1 for k, rs in gr.items() if len(rs) > 1)
print("nameIndex vivos con >1 fila: %d ; todos con el mismo +12: %d" % (total_multi, comparten))
# los 30 grupos con nameGroupHead != 0
cabeza = [r for r in range(N) if f3(rows3[r], 18)]
hgr = defaultdict(list)
for r in range(N):
    for c in cabeza:
        if f3(rows3[r], 34) == f3(rows3[c], 34):
            break
print("filas con nameGroupHead != 0 (cabezas): %d" % len(cabeza))

print(SEP)
print("C. campos de la variacion frente a campos de su pieza (#45[c] == #44[partId][d], solo filas con ambos != 0)")
pares = []
for c in range(0, 16, 2):
    for d in range(0, 84, 2):
        ok = n = 0
        for v in pob:
            a = u16(v3[v], c)
            b = u16(p3[u16(v3[v], 4)], d)
            if a and b:
                n += 1
                if a == b:
                    ok += 1
        if n >= 50 and ok >= 0.5 * n:
            pares.append((ok / n, ok, n, c, d))
for ratio, ok, n, c, d in sorted(pares, reverse=True):
    print("   #45 +%-2d == #44 +%-2d : %d / %d (%.1f %%)" % (c, d, ok, n, 100 * ratio))
if not pares:
    print("   ninguna coincidencia >= 50 % entre no nulos")

print(SEP)
print("D. +6 (u16) de #45 frente a columnas de su pieza")
c6 = [v for v in pob if u16(v3[v], 6)]
print("variaciones con +6 != 0: %d" % len(c6))
for d in range(0, 84, 2):
    eq = sum(1 for v in c6 if u16(p3[u16(v3[v], 4)], d) == u16(v3[v], 6))
    if eq:
        print("   #44 +%-2d == +6: %d / %d" % (d, eq, len(c6)))

print(SEP)
print("E. +6: modelos y grupos de las filas que lo llevan")
por6 = defaultdict(list)
for v in pob:
    por6[u16(v3[v], 6)].append(v)
for k in [137, 24, 115, 116, 5]:
    vs = por6.get(k, [])
    print("  +6=%-3d -> %d variaciones ; modelos distintos %d ; grupos %s ; +8 %s ; +14 %s"
          % (k, len(vs), len(set(u16(v3[v], 0) for v in vs)),
             Counter(v3[v][10] for v in vs).most_common(4),
             Counter(hex(u16(v3[v], 8)) for v in vs).most_common(4),
             Counter(hex(u16(v3[v], 14)) for v in vs).most_common(4)))
    print("       piezas distintas: %d ; ej partId %s"
          % (len(set(u16(v3[v], 4) for v in vs)), sorted(set(u16(v3[v], 4) for v in vs))[:8]))

print(SEP)
print("F. +11 (u8, 124 no nulos): contra que se parece")
nz11 = [v for v in pob if v3[v][11]]
print("variaciones con +11 != 0: %d ; valores %s" % (len(nz11), Counter(v3[v][11] for v in nz11).most_common(8)))
print("  grupos: %s ; +10 %s" % (Counter(v3[v][10] for v in nz11).most_common(),
                                Counter(v3[v][10] for v in pob).most_common()))
print("  +11 == +9: %d ; +11 == +6: %d" % (sum(1 for v in nz11 if v3[v][11] == v3[v][9]),
                                          sum(1 for v in nz11 if v3[v][11] == u16(v3[v], 6))))
