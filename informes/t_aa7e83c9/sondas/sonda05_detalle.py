# -*- coding: utf-8 -*-
"""Relacion entre #44.+6 y los objetos que apuntan a esa pieza. Muestras legibles."""
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, rows3, N, u16, f3, viva, nombre  # noqa: E402

print("=" * 78)
print("Muestras: objeto -> variacion -> pieza -> item de la pieza")
muestras = []
for r in range(N):
    v = f3(rows3[r], 12)
    if v and v < 4096 and any(v3[v]):
        muestras.append((r, v, u16(v3[v], 4)))
elegidas = muestras[::max(1, len(muestras) // 16)][:16]
for r, v, p in elegidas:
    it = u16(p3[p], 6)
    print(" obj %-4d %-26s g=%-2d +12=%-4d #45[%4d]=%s #44[%4d]=%s -> +6=%d %s"
          % (r, nombre(r)[:26], rows3[r][42], v, v, v3[v].hex(), p, p3[p][:24].hex(),
             it, nombre(it)[:22] if it < N else "(fuera)"))

print("=" * 78)
print("Cierres: la pieza p a la que apunta la variacion de r, su item i=#44[p].+6")
# 1) cuantos i son a su vez objetos con +12 que vuelven a p
vuelve_p = 0
vta_any = 0
tot = 0
for r, v, p in muestras:
    i = u16(p3[p], 6)
    if i >= N:
        continue
    tot += 1
    vi = f3(rows3[i], 12)
    if vi:
        vta_any += 1
        if vi < 4096 and u16(v3[vi], 4) == p:
            vuelve_p += 1
print("muestras cadena completa=%d ; el item de la pieza tiene +12: %d ; y vuelve a la misma pieza: %d"
      % (tot, vta_any, vuelve_p))

# 2) direccion contraria: para cada pieza usada, que objetos la referencian
por_pieza = defaultdict(set)
for r, v, p in muestras:
    por_pieza[p].add(r)
multi = sum(1 for p, s in por_pieza.items() if len(s) > 1)
print("piezas distintas referenciadas: %d ; con >1 objeto: %d" % (len(por_pieza), multi))
print("max objetos por pieza:", max(len(s) for s in por_pieza.values()))
top = sorted(((len(s), p) for p, s in por_pieza.items()), reverse=True)[:5]
for n, p in top:
    it = u16(p3[p], 6)
    print("   pieza %d referenciada por %d objetos ; su +6=%d %s" % (p, n, it, nombre(it)[:24] if it < N else ""))
    for r in list(por_pieza[p])[:6]:
        print("       obj %d %s (+12=%d)" % (r, nombre(r)[:28], f3(rows3[r], 12)))

print("=" * 78)
print("Cuanto #44.+6 coincide con un objeto de la misma pieza")
# para cada p usado: cuantos objetos apuntan a p y si #44[p].+6 esta entre ellos
en_su_pieza = 0
for p, s in por_pieza.items():
    if u16(p3[p], 6) in s:
        en_su_pieza += 1
print("piezas cuyo +6 es uno de los objetos que apuntan a la pieza: %d de %d"
      % (en_su_pieza, len(por_pieza)))
