# -*- coding: utf-8 -*-
"""#45 a fondo: grupos por pieza, +6, +8/+9, +14 vs campos de #1097."""
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, t48, t46, rows3, N, u16, f3, nombre  # noqa: E402

pob = [r for r in range(4096) if any(v3[r])]
SEP = "=" * 78

print(SEP)
print("A. +10 (grupo de la variacion) frente a +42 de los objetos que la usan")
ok = bad = 0
ej = []
for r in range(N):
    v = f3(rows3[r], 12)
    if v and v < 4096 and any(v3[v]):
        g45 = v3[v][10]
        g1097 = rows3[r][42]
        if g45 == g1097:
            ok += 1
        else:
            bad += 1
            if len(ej) < 8:
                ej.append((r, v, g45, g1097))
print("objetos con variacion poblada: %d ; +10 == +42: %d (%.2f %%) ; distinto %d"
      % (ok + bad, ok, 100.0 * ok / max(1, ok + bad), bad))
print("  ejemplos distintos: %s" % ej)
print("  +10 de #45: %s" % Counter(v3[r][10] for r in pob).most_common())

print(SEP)
print("B. grupo de variaciones que apuntan a la MISMA pieza (partId)")
por_pieza = defaultdict(list)
for r in pob:
    por_pieza[u16(v3[r], 4)].append(r)
multi = {p: s for p, s in por_pieza.items() if len(s) > 1}
print("piezas con >1 variacion: %d (de %d piezas usadas)" % (len(multi), len(por_pieza)))
top = sorted(multi.items(), key=lambda kv: -len(kv[1]))[:3]
for p, s in top:
    print("  pieza %d (%d variaciones) ; #44[%d] item=%d %s"
          % (p, len(s), p, u16(p3[p], 6), nombre(u16(p3[p], 6))[:24]))
    for r in s[:14]:
        row = v3[r]
        print("     v=%-5d +0(model)=%-5d +4(part)=%-5d +6=%-6d +8=0x%04x +10=%-2d +11=%-3d +12=0x%04x +14=0x%04x"
              % (r, u16(row, 0), u16(row, 4), u16(row, 6), u16(row, 8), row[10], row[11],
                 u16(row, 12), u16(row, 14)))
    # que campos son constantes / varian dentro del grupo
    varian = [o for o in range(0, 16, 2) if len(set(u16(v3[r], o) for r in s)) > 1]
    print("     u16 que varian dentro del grupo: %s" % varian)

print(SEP)
print("C. +6 u16: descomposicion")
c6 = Counter(u16(v3[r], 6) for r in pob)
print("no nulos: %d ; distintos sin 0: %d" % (sum(c for k, c in c6.items() if k), len(c6) - (1 if 0 in c6 else 0)))
altos = Counter(k >> 8 for k in c6 if k)
bajos = Counter(k & 0xFF for k in c6 if k)
print("  byte alto: %s" % altos.most_common(12))
print("  byte bajo: %s" % bajos.most_common(12))
print("  con byte alto != 0: %d filas" % sum(c for k, c in c6.items() if k >> 8))
# +6 y partId: es un segundo indice? dentro de #1097? nombres?
sin0 = [k for k in c6 if k]
print("  +6 >= 4096: %s" % sorted(k for k in sin0 if k >= 4096)[:20])

print(SEP)
print("D. +8/+9 y dimensiones del modelo (#48[modelId][+0x5B] -> #46)")
for r in pob[:12]:
    m = u16(v3[r], 0)
    sh = t48[m][0x5B]
    d = tuple(t46[sh][:3]) if sh < 256 else ()
    print("  v=%-5d model=%-5d shape=%-3d dims=%-12s +8=0x%04x +9=%d +10=%d +14=0x%04x"
          % (r, m, sh, d, u16(v3[r], 8), v3[r][9], v3[r][10], u16(v3[r], 14)))
# +9 frente al volumen / dimensiones
vs = defaultdict(Counter)
for r in pob:
    m = u16(v3[r], 0)
    sh = t48[m][0x5B]
    if sh < 256:
        d = tuple(t46[sh][:3])
        vs[v3[r][9]][d] += 1
for k in sorted(vs):
    print("  +9=%d -> dims mas frecuentes %s" % (k, vs[k].most_common(4)))

print(SEP)
print("E. bits de +14 frente a campos de #1097 (lift simple)")
usos = []
for r in range(N):
    v = f3(rows3[r], 12)
    if v and v < 4096 and any(v3[v]):
        usos.append((r, v))
base_pocket = Counter(rows3[r][38] for r, v in usos)
base_use = Counter(rows3[r][46] for r, v in usos)
print("base: pocket %s" % base_pocket.most_common(6))
print("base: useKind %s" % base_use.most_common(6))
for b in range(16):
    filas = [(r, v) for r, v in usos if u16(v3[v], 14) >> b & 1]
    if not filas:
        continue
    pk = Counter(rows3[r][38] for r, v in filas).most_common(4)
    uk = Counter(rows3[r][46] for r, v in filas).most_common(4)
    va = len(set(v for r, v in filas))
    print("  bit %-2d: %-5d objetos (%d var.) pocket %s | use %s"
          % (b, len(filas), va, pk, uk))

print(SEP)
print("F. bits de +12 frente a campos de #1097")
for b in range(16):
    filas = [(r, v) for r, v in usos if u16(v3[v], 12) >> b & 1]
    if not filas:
        continue
    pk = Counter(rows3[r][38] for r, v in filas).most_common(4)
    uk = Counter(rows3[r][46] for r, v in filas).most_common(4)
    print("  bit %-2d: %-5d objetos (%d var.) pocket %s | use %s"
          % (b, len(filas), len(set(v for r, v in filas)), pk, uk))
