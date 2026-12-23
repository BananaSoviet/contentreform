# -*- coding: utf-8 -*-
"""#1097 3.0.0: estructura de +16, +32, +38, +30/+24, +20/+30 y clases.

Solo lectura. Cifras y hex; ningun texto del juego.
"""
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import f3, rows3  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]


def v(r, off, w=2):
    return rows3[r][off] if w == 1 else struct.unpack_from("<H", rows3[r], off)[0]


print("== +16: top 12 valores y su tupla (+18,+40 b43 b51, +20, +30, +24, +28, +42)")
c = Counter(v(r, 16) for r in vivas)
for val, n in c.most_common(12):
    rs = [r for r in vivas if v(r, 16) == val]
    print("  +16=%5d (%4d filas): +18=%s +40=%s b43=%s b51=%s +20=%s +30=%s +24=%s +28=%s b42=%s"
          % (val, n, Counter(v(r, 18) for r in rs).most_common(3),
             Counter(v(r, 40) for r in rs).most_common(3),
             Counter(v(r, 43, 1) for r in rs).most_common(3),
             Counter(v(r, 51, 1) for r in rs).most_common(3),
             Counter(v(r, 20) for r in rs).most_common(3),
             Counter(v(r, 30) for r in rs).most_common(3),
             Counter(v(r, 24) for r in rs).most_common(3),
             Counter(v(r, 28) for r in rs).most_common(3),
             Counter(v(r, 42, 1) for r in rs).most_common(3)))

print("\n== +16 -> +18: mapa completo (valor +18 -> filas, rango de +16, ejemplos)")
by18 = defaultdict(list)
for r in vivas:
    by18[v(r, 18)].append(r)
for k in sorted(by18, key=lambda k: -len(by18[k])):
    rs = by18[k]
    v16 = sorted({v(r, 16) for r in rs})
    print("  +18=%-5d filas=%4d ; +16: n=%d min=%d max=%d ; +16 top=%s ; +42=%s"
          % (k, len(rs), len(v16), v16[0], v16[-1] if v16 else -1,
             Counter(v(r, 16) for r in rs).most_common(4),
             Counter(v(r, 42, 1) for r in rs).most_common(3)))

print("\n== +30 -> +24 (tabla)")
by30 = defaultdict(list)
for r in vivas:
    by30[v(r, 30)].append(r)
for k in sorted(by30, key=lambda k: -len(by30[k])):
    rs = by30[k]
    print("  +30=%-4d filas=%4d +24=%s +28=%s +42=%s +20=%s"
          % (k, len(rs), Counter(v(r, 24) for r in rs).most_common(3),
             Counter(v(r, 28) for r in rs).most_common(3),
             Counter(v(r, 42, 1) for r in rs).most_common(3),
             Counter(v(r, 20) for r in rs).most_common(4)))

print("\n== +20 top 12 con su perfil")
c = Counter(v(r, 20) for r in vivas)
for val, n in c.most_common(12):
    rs = [r for r in vivas if v(r, 20) == val]
    print("  +20=%-4d filas=%4d +22=%s +30=%s +24=%s +28=%s +42=%s +8=%s"
          % (val, n, Counter(v(r, 22) for r in rs).most_common(2),
             Counter(v(r, 30) for r in rs).most_common(3),
             Counter(v(r, 24) for r in rs).most_common(3),
             Counter(v(r, 28) for r in rs).most_common(3),
             Counter(v(r, 42, 1) for r in rs).most_common(3),
             Counter(v(r, 8) for r in rs).most_common(3)))

print("\n== +38: byte alto (+39) y byte bajo (+38)")
hi = Counter(rows3[r][39] for r in vivas)
lo = Counter(rows3[r][38] for r in vivas)
print("  byte alto (+39):", sorted(hi.items()))
print("  byte bajo (+38) top 20:", lo.most_common(20))
print("  filas con +39 != 0: %d" % sum(n for k, n in hi.items() if k))

print("\n== +38 low con su perfil (top 10)")
for val, n in lo.most_common(10):
    rs = [r for r in vivas if rows3[r][38] == val]
    print("  lo=%-3d filas=%4d +39=%s +16=%s +32=%s +42=%s +46=%s b54=%s +8=%s"
          % (val, n, Counter(rows3[r][39] for r in rs).most_common(3),
             Counter(v(r, 16) for r in rs).most_common(3),
             Counter(v(r, 32) for r in rs).most_common(3),
             Counter(rows3[r][42] for r in rs).most_common(3),
             Counter(v(r, 46) for r in rs).most_common(3),
             Counter(rows3[r][54] for r in rs).most_common(3),
             Counter(v(r, 8) for r in rs).most_common(3)))

print("\n== b42=9 (119 filas) perfil de fila muestra (hex) y campos")
rs9 = [r for r in vivas if rows3[r][42] == 9]
for r in rs9[:4]:
    print("  fila %4d: %s" % (r, rows3[r].hex()))
print("  +34 top:", Counter(v(r, 34) for r in rs9).most_common(5), " +26:", Counter(v(r, 26) for r in rs9).most_common(5))
print("  +16 top:", Counter(v(r, 16) for r in rs9).most_common(5), " +32 top:", Counter(v(r, 32) for r in rs9).most_common(5))
print("  +20 top:", Counter(v(r, 20) for r in rs9).most_common(5), " +30 top:", Counter(v(r, 30) for r in rs9).most_common(5))

print("\n== +18 (31 valores) agrupado por +42 b43")
for k in sorted({v(r, 18) for r in vivas}):
    rs = [r for r in vivas if v(r, 18) == k]
    if len(rs) >= 3:
        print("  +18=%-5d n=%4d +42=%s +43=%s +16 n=%d ; +30=%s +8=%s"
              % (k, len(rs), Counter(rows3[r][42] for r in rs).most_common(3),
                 Counter(rows3[r][43] for r in rs).most_common(3),
                 len({v(r, 16) for r in rs}),
                 Counter(v(r, 30) for r in rs).most_common(2),
                 Counter(v(r, 8) for r in rs).most_common(2)))
