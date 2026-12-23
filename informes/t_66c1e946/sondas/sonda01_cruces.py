# -*- coding: utf-8 -*-
"""Sonda 01: tablas cruzadas de los offsets sin nombre de #1097 (3.0.0)."""
import sys, os
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

OFFS = {
    "+16": (16, 2), "+20": (20, 2), "+22": (22, 2), "+24": (24, 2),
    "+28": (28, 2), "+30": (30, 2), "+36": (36, 2), "+40": (40, 2),
    "+42": (42, 1), "+43": (43, 1), "+44": (44, 2), "+46": (46, 2),
    "+47": (47, 1), "+48": (48, 1), "+51": (51, 1), "+52": (52, 2),
    "+54": (54, 1),
}


def val(r, off):
    st = rows3[r]
    return st[off] if off in (42, 43, 47, 48, 51, 54) else f3(st, off)


print("=== +30: bloques por clase 2/3, bolsillo, ejemplos ===")
by30 = defaultdict(list)
for r in range(N):
    by30[f3(rows3[r], 30)].append(r)
for t in sorted(by30):
    rs = by30[t]
    vivos = [r for r in rs if viva(r)]
    if not vivos:
        print("+30=%-4d n=%4d (todas vacias)" % (t, len(rs)))
        continue
    pk = Counter(rows3[r][38] for r in vivos).most_common(4)
    cls = Counter((rows3[r][42], rows3[r][43]) for r in vivos).most_common(4)
    ej = []
    for r in vivos[:3]:
        n = nombre(r).split(" / ")[0][:28]
        ej.append("%d:%s" % (r, n))
    print("+30=%-4d n=%4d  pock=%s  cls=%s  %s" % (t, len(vivos), pk, cls, " | ".join(ej)))

print()
print("=== +42,+43: clases y sus rasgos ===")
bycls = defaultdict(list)
for r in range(N):
    bycls[(rows3[r][42], rows3[r][43])].append(r)
for k in sorted(bycls, key=lambda k: -len(bycls[k])):
    rs = bycls[k]
    viv = [r for r in rs if viva(r)]
    if not viv:
        print("cls=%s n=%d (vacias)" % (k, len(rs)))
        continue
    c30 = Counter(f3(rows3[r], 30) for r in viv).most_common(6)
    cpk = Counter(rows3[r][38] for r in viv).most_common(6)
    ej = ["%d:%s" % (r, nombre(r).split(" / ")[0][:24]) for r in viv[:4]]
    print("cls=%s n=%d pock=%s +30=%s\n     ej: %s" % (k, len(rs), cpk, c30, " | ".join(ej)))

print()
print("=== +38 bolsillo x +42/+43 ===")
ct = Counter((rows3[r][38], rows3[r][42], rows3[r][43]) for r in range(N))
for k in sorted(ct):
    print("pock=%2d cls=%s n=%d" % (k[0], k[1:], ct[k]))
