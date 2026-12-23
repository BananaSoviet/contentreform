# -*- coding: utf-8 -*-
"""t_083ec3cc — nombres de objeto por modelo; muestras de +70/+72/+74; transform flotante."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, rows3, nombre, f3  # noqa: E402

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
        nm = nombre(it) if it and it < 6000 else ""
        out.append("%d(%s)" % (it, nm))
    return "; ".join(out)


print(SEP)
print("060 modelos con campo flotante +0..+63 no nulo: item y campos")
for m in sorted(set(m for m in U if any(t48[m][:64])) | set(r for r in range(4096) if any(t48[r][:64]) and r not in U))[:60]:
    fl = [struct.unpack_from("<f", t48[m], o)[0] for o in range(0, 64, 4)]
    nz = [(o // 4, round(x, 4)) for o, x in enumerate(fl) if x != 0]
    marca = "" if m in por_m else " [no usada]"
    print("  m=%-4d shape=%-3d b95=%d +64=%d +68=%d +70=%d +72=%d +74=%d%s\n        floats(nz)=%s\n        items: %s"
          % (m, t48[m][91], t48[m][95], u16(t48[m], 64), u16(t48[m], 68), u16(t48[m], 70),
             u16(t48[m], 72), u16(t48[m], 74), marca, nz, items_de(m) if m in por_m else "-"))

print(SEP)
print("061 campos raros: +68, +70, +72, +74 (U), con nombre e item")
for col in (68, 70, 72, 74):
    vals = [(m, u16(t48[m], col)) for m in U if u16(t48[m], col)]
    print("  --- +%d : %d filas U no nulas" % (col, len(vals)))
    for m, v in vals[:40]:
        print("    m=%-4d v=%-5d shape=%-3d b95=%d | items: %s" % (m, v, t48[m][91], t48[m][95], items_de(m)))

print(SEP)
print("062 byte75 y byte74 de +74 en U: cruce con shape/byte95/+70")
print("  byte75: %s" % Counter(t48[m][75] for m in U).most_common())
for b75 in sorted(set(t48[m][75] for m in U)):
    ms = [m for m in U if t48[m][75] == b75]
    print("  byte75=%-3d n=%-4d shape top=%s b95=%s +70 nz=%d +72 nz=%d b74 dv=%d items ej: %s"
          % (b75, len(ms), Counter(t48[m][91] for m in ms).most_common(4),
             Counter(t48[m][95] for m in ms).most_common(),
             sum(1 for m in ms if u16(t48[m], 70)), sum(1 for m in ms if u16(t48[m], 72)),
             len(set(t48[m][74] for m in ms)), items_de(ms[0])[:60]))

print(SEP)
print("063 +74 como modelo destino: propiedades del destino")
nz = [(m, u16(t48[m], 74)) for m in U if u16(t48[m], 74)]
mismos_shape = sum(1 for m, v in nz if v < 4096 and t48[v][91] == t48[m][91])
mismos_b95 = sum(1 for m, v in nz if v < 4096 and t48[v][95] == t48[m][95])
print("  nz=%d ; destino <4096: %d ; mismo shape: %d ; mismo b95: %d"
      % (len(nz), sum(1 for _, v in nz if 4096 > v), mismos_shape, mismos_b95))
tgt_in_U = sum(1 for m, v in nz if v in set(U))
tgt_self = sum(1 for m, v in nz if v == m)
print("  destino en U: %d ; destino == m: %d ; destino == 0: %d"
      % (tgt_in_U, tgt_self, sum(1 for m, v in nz if v == 0)))
# muestra de no-auto con destino
for m, v in [(m, v) for m, v in nz if v != m][:25]:
    if v < 4096:
        print("  m=%-4d -> %-4d | m: shape=%-3d b95=%d +64=%d +70=%d | v: shape=%-3d b95=%d +64=%d +70=%d +74=%d | items v: %s"
              % (m, v, t48[m][91], t48[m][95], u16(t48[m], 64), u16(t48[m], 70),
                 t48[v][91], t48[v][95], u16(t48[v], 64), u16(t48[v], 70), u16(t48[v], 74),
                 items_de(v)[:50] if v in U else "-"))

print(SEP)
print("064 +70 / +72 valores: propiedades de la fila con ese indice en #48")
for col in (70, 72):
    vals = sorted(set(u16(t48[m], col) for m in U) - {0})
    print("  +%d U valores=%s" % (col, vals))
    ej = 0
    for m in U:
        v = u16(t48[m], col)
        if v and ej < 20:
            ej += 1
            if v < 4096:
                print("    m=%-4d v=%-4d | A: shape=%-3d b95=%d +74=%d | B: shape=%-3d b95=%d +74=%d | itemsA=%s"
                      % (m, v, t48[m][91], t48[m][95], u16(t48[m], 74),
                         t48[v][91], t48[v][95], u16(t48[v], 74), items_de(m)[:45]))
