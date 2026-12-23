# -*- coding: utf-8 -*-
"""#44: busca relaciones exactas campo<->campo del item (#1097) y de #45."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, v3, rows3, N, u16, f3  # noqa: E402

SEP = "=" * 78
# filas de #44 con item valido
filas = [r for r in range(4096) if u16(p3[r], 6) and u16(p3[r], 6) < N]
print("filas #44 con item valido: %d" % len(filas))
campos1097 = {
    "+8 tradeValue": 8, "+12 variation": 12, "+16 designId": 16, "+18 nameGroupHead": 18,
    "+20 designGroup": 20, "+22 templateId": 22, "+24": 24, "+26 familyHead": 26,
    "+28": 28, "+30 typeCode": 30, "+32 bagSortOrder": 32, "+34 nameIndex": 34,
    "+36 variantGroup": 36, "+40 colorVariant": 40, "+41 dishKind": 41,
    "+42 classCode": 42, "+43 classSubCode": 43, "+44 materialClass": 44,
    "+46 useKind": 46, "+47 useSubKind": 47, "+48": 48, "+51 foodFlavor": 51,
    "+52 mask": 52, "+54": 54,
}


def campo1097(r, o):
    if o in (40, 41, 42, 43, 44, 46, 47, 48, 51, 54):
        return rows3[r][o]
    return f3(rows3[r], o)


print(SEP)
print("A. igualdad exacta #44[+c] == #1097[item][+f]")
res = []
for c in range(0, 84 - 1, 2):
    vals = [u16(p3[r], c) for r in filas]
    if len(set(vals)) < 2:
        continue
    for nom, o in campos1097.items():
        eq = sum(1 for r in filas if u16(p3[r], c) == campo1097(u16(p3[r], 6), o))
        if eq > 0.3 * len(filas):
            res.append((eq, c, nom))
for eq, c, nom in sorted(res, reverse=True):
    print("  #44 +%-2d == #1097 %-18s : %d / %d (%.1f %%)" % (c, nom, eq, len(filas), 100.0 * eq / len(filas)))
if not res:
    print("  ninguna igualdad >= 30 %%")

print(SEP)
print("B. igualdad exacta #44[+c] == #45[variacion][+f] (objetos con variacion poblada)")
usos = [(r, f3(rows3[r], 12)) for r in range(N) if f3(rows3[r], 12) and f3(rows3[r], 12) < 4096
        and any(v3[f3(rows3[r], 12)])]
print("objetos con variacion poblada: %d" % len(usos))
res = []
for c in range(0, 84 - 1, 2):
    vals = set(u16(p3[u16(v3[v], 4)], c) for r, v in usos)
    if len(vals) < 2:
        continue
    for f in (0, 4, 6, 8, 10, 12, 14):
        eq = sum(1 for r, v in usos if u16(p3[u16(v3[v], 4)], c) == u16(v3[v], f))
        if eq > 0.3 * len(usos):
            res.append((eq, c, f))
for eq, c, f in sorted(res, reverse=True):
    print("  #44 +%-2d == #45 +%-2d : %d / %d (%.1f %%)" % (c, f, eq, len(usos), 100.0 * eq / len(usos)))
if not res:
    print("  ninguna igualdad >= 30 %")

print(SEP)
print("C. los 5 bytes nuevos +38..+42 frente al item: grupo, useKind, pocket, clase")
con = [r for r in range(4096) if any(p3[r][38:43])]
sin = [r for r in range(4096) if not any(p3[r][38:43])]


def dist(rs, fn):
    return Counter(fn(r) for r in rs).most_common(6)


def it(r):
    return u16(p3[r], 6)


print("filas con algun byte nuevo != 0: %d ; a cero: %d" % (len(con), len(sin)))
for nom, fn in (
    ("useKind", lambda r: rows3[it(r)][46] if 0 < it(r) < N else -1),
    ("pocket", lambda r: rows3[it(r)][38] if 0 < it(r) < N else -1),
    ("classCode", lambda r: rows3[it(r)][42] if 0 < it(r) < N else -1),
    ("useSubKind", lambda r: rows3[it(r)][47] if 0 < it(r) < N else -1),
    ("item==0", lambda r: it(r) == 0),
    ("grupo variacion +10", lambda r: None),
):
    if nom.startswith("grupo"):
        continue
    print("  %-10s con: %s | sin: %s" % (nom, dist(con, fn), dist(sin, fn)))

# por valor del byte +38
for b in range(38, 43):
    for k in (1, 2):
        rs = [r for r in range(4096) if p3[r][b] == k]
        if not rs:
            continue
        u = Counter(rows3[it(r)][46] if 0 < it(r) < N else -1 for r in rs).most_common(4)
        print("  +%d=%d: %d filas ; useKind %s ; +6==0 %d" % (b, k, len(rs), u, sum(1 for r in rs if it(r) == 0)))
