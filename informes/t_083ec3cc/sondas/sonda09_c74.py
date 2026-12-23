# -*- coding: utf-8 -*-
"""t_083ec3cc — +74 como puntero (destinos en U/N, cadenas), +70/+72 y #47."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, t47, rows3, nombre  # noqa: E402

SEP = "=" * 78
pob = [r for r in range(4096) if any(v3[r])]
por_m = defaultdict(set)
for r in pob:
    por_m[u16(v3[r], 0)].add(u16(v3[r], 4))
U = sorted(por_m)


def items_de(m):
    out = []
    for p in sorted(por_m[m]):
        it = u16(p3[p], 6)
        out.append("%d(%s)" % (it, nombre(it)[:24] if it and it < 6000 else ""))
    return "; ".join(out)


print(SEP)
print("070 filas 0..260: m U? shape b95 +64 +68 +70 +72 +74 +76..+84 | +92..+99 hex | items")
for m in list(range(0, 261)) + [330, 500, 1000, 1700, 2000, 3000, 3308]:
    print("  %-4d %s sh=%-3d b95=%d +64=%-4d +68=%-4d +70=%-4d +72=%-4d +74=%-4d +76..=%-16s %s | %s"
          % (m, "U" if m in por_m else "-", t48[m][91], t48[m][95],
             u16(t48[m], 64), u16(t48[m], 68), u16(t48[m], 70), u16(t48[m], 72), u16(t48[m], 74),
             " ".join("%d" % u16(t48[m], o) for o in range(76, 86, 2)),
             " ".join("%02x" % b for b in t48[m][92:100]),
             items_de(m)[:70] if m in por_m else ""))

print(SEP)
print("071 +74: destinos y cadenas")
nz = [(m, u16(t48[m], 74)) for m in U if u16(t48[m], 74)]
tg = Counter()
for m, v in nz:
    tg[v] += 1
en_U = sum(1 for v in tg if v in por_m)
en_N = sum(1 for v in tg if v not in por_m and v < 4096)
print("  destinos distintos %d ; en U %d ; en N %d ; >=4096 %d"
      % (len(tg), en_U, en_N, sum(1 for v in tg if v >= 4096)))
print("  destinos repetidos: %s" % [(v, c) for v, c in tg.most_common(12) if c > 1])
# cadenas max
def sig(m, campo):
    v = u16(t48[m], campo)
    return v if v and v < 4096 else None
largas = []
for m, v in nz:
    if v == m:
        continue
    cad = [m]
    x = v
    while x and x < 4096 and x not in cad and len(cad) < 8:
        cad.append(x)
        x = u16(t48[x], 74)
    largas.append((len(cad), cad))
largas.sort(reverse=True)
print("  cadenas mas largas: %s" % largas[:8])
print("  cadena termina en 0: %d ; en auto (v==si): %d ; en ciclo: %d"
      % (sum(1 for n, c in largas if u16(t48[c[-1]], 74) == 0),
         sum(1 for n, c in largas if u16(t48[c[-1]], 74) == c[-1]),
         sum(1 for n, c in largas if u16(t48[c[-1]], 74) != 0 and u16(t48[c[-1]], 74) != c[-1])))

print(SEP)
print("072 +74 frente a #47 (4096x8): relacion")
nzU = [(m, u16(t48[m], 74)) for m in U if u16(t48[m], 74)]
print("  #47 filas !=0: %d" % sum(1 for r in range(4096) if any(t47[r])))
for col in (70, 72, 74):
    # en la fila +74 destino, mira #47[destino]
    pass
ok = sum(1 for m, v in nzU if v < 4096 and any(t47[m]) and t47[m] == t47[v])
print("  #47[m] == #47[+74] (ambos no vacios): %d de %d" % (ok, sum(1 for m, v in nzU if v < 4096 and any(t47[m]))))
print("  #47[m] no vacio en U: %d ; #47[+74] no vacio: %d" % (
    sum(1 for m in U if any(t47[m])), sum(1 for m, v in nzU if v < 4096 and any(t47[v]))))
# quizas +74 es fila de #47? cuantos valores de +74 con #47[v] no vacio
print("  #47[+74] no vacio: %d de %d" % (sum(1 for m, v in nzU if v < 4096 and any(t47[v])), len(nzU)))

print(SEP)
print("073 +74 frente a item: +74 == nameIndex o designId del item del modelo?")
ok_ni = ok_di = ok_dg = 0
tot = 0
for m, v in nzU:
    for p in por_m.get(m, ()):
        it = u16(p3[p], 6)
        if it and it < 6000:
            tot += 1
            if v == u16(rows3[it], 34):
                ok_ni += 1
            if v == u16(rows3[it], 16):
                ok_di += 1
            if v == u16(rows3[it], 20):
                ok_dg += 1
print("  pares=%d ; +74==nameIndex %d ; ==designId %d ; ==designGroupId %d" % (tot, ok_ni, ok_di, ok_dg))

print(SEP)
print("074 +70/+72: lista completa de filas U no nulas")
for col in (68, 70, 72):
    print("  --- +%d" % col)
    for m in U:
        v = u16(t48[m], col)
        if v:
            print("    m=%-4d v=%-4d sh=%-3d b95=%d +74=%-4d | %s"
                  % (m, v, t48[m][91], t48[m][95], u16(t48[m], 74), items_de(m)[:70]))
