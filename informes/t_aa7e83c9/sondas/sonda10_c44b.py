# -*- coding: utf-8 -*-
"""#44: campos candidatos y cruces con #1097/#45. Volcado por campos de filas clave."""
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, v3, t48, t46, t47, rows3, N, u16, f3, nombre  # noqa: E402

SEP = "=" * 78


def volcado(r):
    row = p3[r]
    print("  #44[%d] len=%d" % (r, len(row)))
    for o in range(0, 84, 2):
        print("     +%-2d u16=%-6d bytes %s" % (o, u16(row, o), row[o:o + 2].hex()), end="")
        if o % 4 == 2:
            print()
    print()


print(SEP)
print("A. +0 u16: auto-id, padre u otro")
propia = [r for r in range(4096) if u16(p3[r], 0) == r]
otra = [r for r in range(4096) if u16(p3[r], 0) not in (0, r)]
cero = [r for r in range(4096) if u16(p3[r], 0) == 0]
print("propia=%d otra=%d cero=%d" % (len(propia), len(otra), len(cero)))
print("en 'otra', #44[+0].+6 == #44[fila].+6: %d de %d"
      % (sum(1 for r in otra if u16(p3[u16(p3[r], 0)], 6) == u16(p3[r], 6)), len(otra)))
print("en 'otra', +0 apunta a fila menor: %d" % sum(1 for r in otra if u16(p3[r], 0) < r))
for r in otra[:8]:
    t = u16(p3[r], 0)
    print("   fila %d (item %d %s) -> +0=%d (item %d %s)"
          % (r, u16(p3[r], 6), nombre(u16(p3[r], 6))[:22], t, u16(p3[t], 6), nombre(u16(p3[t], 6))[:22]))
print("en 'cero', +6 != 0: %d ; en 'propia', +6 != 0: %d ; en 'otra', +6 != 0: %d"
      % (sum(1 for r in cero if u16(p3[r], 6)), sum(1 for r in propia if u16(p3[r], 6)),
         sum(1 for r in otra if u16(p3[r], 6))))

print(SEP)
print("B. +2 u16 (316 valores, max 331): contra que se parece")
c2 = Counter(u16(p3[r], 2) for r in range(4096))
print("top: %s" % c2.most_common(12))
# filas con +2=269
g = [r for r in range(4096) if u16(p3[r], 2) == 269]
print("filas con +2=269: %d ; items distintos %d ; ej %s"
      % (len(g), len(set(u16(p3[r], 6) for r in g)),
         [(r, u16(p3[r], 6), nombre(u16(p3[r], 6))[:20]) for r in g[:6]]))
print("  comparten +4? %s ; +24? %s ; +20? %s"
      % (Counter(u16(p3[r], 4) for r in g).most_common(3),
         Counter(u16(p3[r], 24) for r in g).most_common(3),
         Counter(u16(p3[r], 20) for r in g).most_common(3)))

print(SEP)
print("C. +24 u16: multiplos de 50 y relacion con el item")
print("valores: %s" % Counter(u16(p3[r], 24) for r in range(4096)).most_common(20))

print(SEP)
print("D. +20 u16 frente a campos del item (#1097) y al grupo de la variacion")
por_part = defaultdict(list)
for r in range(4096):
    if any(v3[r]):
        por_part[u16(v3[r], 4)].append(r)
cruces = defaultdict(Counter)
for p, vs in por_part.items():
    it = u16(p3[p], 6)
    if it and it < N:
        cruces[u16(p3[p], 20)][rows3[it][42]] += 1
for k in sorted(cruces):
    print("  +20=%d -> grupo del item que usa la pieza: %s (n=%d)"
          % (k, dict(cruces[k]), sum(cruces[k].values())))
# y contra +46 useKind / +38 pocket
for k in sorted(cruces):
    cc = Counter()
    for p, vs in por_part.items():
        if u16(p3[p], 20) != k:
            continue
        it = u16(p3[p], 6)
        if it and it < N:
            cc[rows3[it][46]] += 1
    print("  +20=%d -> useKind de los items: %s" % (k, dict(cc.most_common(6))))

print(SEP)
print("E. +43 (2.0.1a +38) y la prueba 'soft' de PokoHex")
n = 0
for r in range(4096):
    if not any(v3[r]):
        continue
    p = u16(v3[r], 4)
    m = u16(v3[r], 0)
    if p3[p][43] == 1 and t48[m][0x5F] == 2:
        n += 1
print("variaciones con #44[partId].+43==1 y #48[modelId].+0x5F==2: %d de %d pobladas"
      % (n, sum(1 for r in range(4096) if any(v3[r]))))
print("  +43==1: %d variaciones ; +43==1 en #44: %d filas"
      % (sum(1 for r in range(4096) if any(v3[r]) and p3[u16(v3[r], 4)][43] == 1),
         sum(1 for r in range(4096) if p3[r][43] == 1)))

print(SEP)
print("F. filas de #44 con +6 == 0: que son")
sin_item = [r for r in range(4096) if u16(p3[r], 6) == 0]
print("filas +6 == 0: %d" % len(sin_item))
usadas = set(u16(v3[r], 4) for r in range(4096) if any(v3[r]))
print("  de ellas usadas como partId: %d ; no usadas: %d"
      % (sum(1 for r in sin_item if r in usadas), sum(1 for r in sin_item if r not in usadas)))
print("  +0 propia en las +6==0: %d ; +20 == 1: %d ; +0 != 0: %d"
      % (sum(1 for r in sin_item if u16(p3[r], 0) == r),
         sum(1 for r in sin_item if u16(p3[r], 20) == 1),
         sum(1 for r in sin_item if u16(p3[r], 0))))

print(SEP)
print("G. volcado de filas #44 clave")
for r in (2, 116, 598, 3857):
    volcado(r)
