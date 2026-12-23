# -*- coding: utf-8 -*-
"""#1097 3.0.0: estructura interna de campos: clases, familias, dependencias, rachas.

Solo lectura; solo cifras.
"""
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import f3, rows3  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]
print("vacias (plantilla exacta):", 6000 - len(vivas), "vivas:", len(vivas))

FIELDS = [
    ("u8@8", 8, 2), ("+12", 12, 2), ("+16", 16, 2), ("+18", 18, 2), ("+20", 20, 2),
    ("+22", 22, 2), ("+24", 24, 2), ("+26", 26, 2), ("+28", 28, 2), ("+30", 30, 2),
    ("+32", 32, 2), ("+34", 34, 2), ("+36", 36, 2), ("+38", 38, 2), ("+40", 40, 2),
    ("+42", 42, 1), ("+43", 43, 1), ("+44", 44, 2), ("+46", 46, 2), ("b48", 48, 1),
    ("b51", 51, 1), ("+52", 52, 2), ("b54", 54, 1),
]


def val(r, off, w):
    row = rows3[r]
    if w == 1:
        return row[off]
    return struct.unpack_from("<H", row, off)[0]


print("\n== Pares (b42,b43) en vivas:", Counter((rows3[r][42], rows3[r][43]) for r in vivas).most_common())
print("== Pares (b42,b43) en TODAS:", Counter((rows3[r][42], rows3[r][43]) for r in range(6000)).most_common())

print("\n== Perfil por par (b42,b43): top valores de campos selectos")
for k, n in Counter((rows3[r][42], rows3[r][43]) for r in vivas).most_common():
    rs = [r for r in vivas if (rows3[r][42], rows3[r][43]) == k]
    print("\n clase %s: %d filas" % (k, len(rs)))
    for name, off, w in FIELDS:
        if name in ("+42", "+43"):
            continue
        c = Counter(val(r, off, w) for r in rs)
        print("   %-5s d=%3d top %s" % (name, len(c), c.most_common(6)))

# Familias: +26 = 11238 + cabeza? buscar base optima por punto fijo
print("\n== +26: barrido de base (punto fijo: v == base + r)")
col26 = [f3(rows3[r], 26) for r in range(6000)]
best = []
for base in range(10000, 12200):
    hits = 0
    for r in range(6000):
        v = col26[r]
        if v >= base and v - base < 6000 and col26[v - base] == v:
            hits += 1
    best.append((hits, base))
best.sort(reverse=True)
print("   top 5 bases:", best[:5])

for base in (best[0][1],):
    heads = [r for r in range(6000) if col26[r] == base + r]
    fam = defaultdict(list)
    for r in range(6000):
        if col26[r]:
            h = col26[r] - base
            if 0 <= h < 6000:
                fam[h].append(r)
    print("   base %d: cabezas (fila con +26==base+fila): %d ; valores distintos de +26: %d"
          % (base, len(heads), len(set(col26))))
    print("   familias (vivas, con +26!=0): %d ; tamanos top: %s"
          % (len(fam), Counter(len(v) for v in fam.values()).most_common(8)))
    # ¿los miembros comparten nameIndex? etc
    for name, off, w in FIELDS:
        if name in ("+26",):
            continue
        const = 0
        tot = 0
        for h, rs in fam.items():
            if len(rs) < 2:
                continue
            tot += 1
            if len({val(r, off, w) for r in rs}) == 1:
                const += 1
        print("   familias>=2: %d ; %-5s constante dentro: %4d (%.1f%%)" % (tot, name, const, 100.0 * const / max(tot, 1)))
    # la cabeza esta dentro de su familia?
    en = sum(1 for h, rs in fam.items() if h in rs)
    print("   cabeza en su propia familia: %d de %d" % (en, len(fam)))

# Dependencias funcionales: b = f(a) al 100%
print("\n== determinismo (a -> b) = 1.000 en vivas")
cols = {n: [val(r, o, w) for r in vivas] for n, o, w in FIELDS}
for a in cols:
    if len(set(cols[a])) < 2:
        continue
    for b in cols:
        if a == b or len(set(cols[b])) < 2:
            continue
        d = defaultdict(Counter)
        for va, vb in zip(cols[a], cols[b]):
            d[va][vb] += 1
        det = sum(c.most_common(1)[0][1] for c in d.values()) / len(vivas)
        if det >= 0.999:
            print("   %-5s -> %-5s  %.4f (%d valores origen)" % (a, b, det, len(d)))

# +16 y +32: rachas de valores consecutivos
for name in ("+16", "+32", "+38"):
    off = {"+16": 16, "+32": 32, "+38": 38}[name]
    vals = sorted({f3(rows3[r], off) for r in vivas})
    runs = []
    s = p = vals[0]
    for v in vals[1:]:
        if v == p + 1:
            p = v
        else:
            runs.append((s, p, p - s + 1))
            s = p = v
    runs.append((s, p, p - s + 1))
    runs.sort(key=lambda t: -t[2])
    print("\n== %s: %d valores distintos ; rachas consecutivas mayores: %s" % (name, len(vals), runs[:10]))
    print("   histograma por centenar: %s" % sorted(Counter(v // 100 * 100 for v in vals).items()))
