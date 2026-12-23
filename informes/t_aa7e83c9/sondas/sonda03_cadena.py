# -*- coding: utf-8 -*-
"""Cadena #1097.+12 -> #45.+4 -> #44.+6 -> #1097. Cierres y solapes."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, rows3, N, u16, f3, viva, nombre  # noqa: E402

SEP = "=" * 78
print(SEP)
print("A. #1097.+12 -> fila de #45")

usos = Counter()
for r in range(N):
    x = f3(rows3[r], 12)
    if x:
        usos[x] += 1
print("filas #1097 con +12 != 0 : %d ; valores distintos %d ; min %d max %d"
      % (sum(usos.values()), len(usos), min(usos), max(usos)))
en_rango = sum(c for v, c in usos.items() if v < 4096)
print("valores < 4096: %d filas (%.1f %%)" % (en_rango, 100.0 * en_rango / sum(usos.values())))
pob45 = sum(1 for r in v3 if any(r))
print("filas #45 pobladas: %d / 4096" % pob45)
hit = sum(c for v, c in usos.items() if v < 4096 and any(v3[v]))
print("filas #1097 cuyo +12 cae en fila poblada de #45: %d de %d (%.1f %%); base %.1f %%"
      % (hit, sum(usos.values()), 100.0 * hit / sum(usos.values()), 100.0 * pob45 / 4096))

# filas de #45 usadas
usadas = set(v for v in usos if v < 4096 and any(v3[v]))
print("filas distintas de #45 usadas: %d de %d pobladas" % (len(usadas), pob45))
# cuantas de las pobladas NO se usan
print("pobladas de #45 que ningun +12 usa: %d" % (pob45 - len(usadas)))

print(SEP)
print("B. #45.+4 partId -> #44")
partes = [(r, u16(v3[r], 4)) for r in range(4096) if any(v3[r])]
en44 = [p for r, p in partes if p < 4096]
print("filas pobladas #45: %d ; partId != 0: %d ; partId < 4096: %d (%.1f %%)"
      % (len(partes), sum(1 for r, p in partes if p), len(en44),
         100.0 * len(en44) / len(partes)))
print("partId distintos: %d de %d ; valores 0: %d ; max %d"
      % (len(set(en44)), len(partes), sum(1 for r, p in partes if p == 0), max(en44)))

print(SEP)
print("C. #44.+6 item -> #1097")
it44 = [(r, u16(p3[r], 6)) for r in range(4096)]
nz = [(r, i) for r, i in it44 if i]
print("#44 filas: 4096 ; +6 != 0: %d ; +6 < 6000: %d ; distintas %d ; max %d"
      % (len(nz), sum(1 for r, i in nz if i < 6000), len(set(i for r, i in nz)), max(i for r, i in nz)))
hit_item = sum(1 for r, i in nz if i < N and viva(i))
print("+6 cae en fila viva de #1097: %d de %d (%.1f %%)" % (hit_item, len(nz), 100.0 * hit_item / max(1, len(nz))))

print(SEP)
print("D. ida y vuelta: #1097[r].+12 = v ; #45[v].+4 = p ; #44[p].+6 = ?")
ok = mismo = otro = fuera = 0
ejemplos = []
for r in range(N):
    v = f3(rows3[r], 12)
    if not v or v >= 4096 or not any(v3[v]):
        continue
    p = u16(v3[v], 4)
    if p >= 4096:
        fuera += 1
        continue
    i2 = u16(p3[p], 6)
    if i2 == r:
        mismo += 1
    else:
        otro += 1
        if len(ejemplos) < 12:
            ejemplos.append((r, v, p, i2))
    ok += 1
print("objetos con cadena completa: %d ; #44[p].+6 == r: %d ; otro: %d ; partId fuera: %d"
      % (ok, mismo, otro, fuera))
for e in ejemplos:
    print("   ej: item %d (v=%d, p=%d) -> #44.+6 = %d %s" % (e[0], e[1], e[2], e[3], nombre(e[0])[:30]))
