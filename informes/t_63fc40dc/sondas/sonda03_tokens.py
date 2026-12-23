# -*- coding: utf-8 -*-
"""Sonda 03: tokens de la descripcion ES por valor/bit (lift) para los 10 B sin nombre."""
import sys, os, re
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa

V = vivas()
STOP = set("""para que con una unos unas como está están está el la los las del por más pero
también este esta estos estas otro otra entre cuando muy todo toda todos todas son ser
puede pueden hacer hace sobre desde hasta donde sin cada cual sus su los al en de y
se lo le un una es al a o e u ni con no""".split())
tok = {}
for r in V:
    t = desc(r) or ""
    t = re.sub(r"<[^>]+>", " ", t.lower())
    tok[r] = set(w for w in re.findall(r"[a-záéíóúüñ]{4,}", t) if w not in STOP)

base = Counter()
for r in V:
    for w in tok[r]:
        base[w] += 1
TOT = len(V)
basep = {w: n / TOT for w, n in base.items()}

def lift(rs, k=10, minc=6):
    c = Counter()
    for r in rs:
        for w in tok[r]:
            c[w] += 1
    n = len(rs)
    out = []
    for w, m in c.items():
        if m < minc or base[w] < 5:
            continue
        p = m / n
        out.append((p / basep[w], w, m, base[w]))
    out.sort(reverse=True)
    return ["%s×%.1f(%d/%d)" % (w, l, m, b) for l, w, m, b in out[:k]]

print("=== +52 bits ===")
for bit in range(16):
    rs = [r for r in V if (f3(rows3[r], 52) >> bit) & 1] if bit != 0 else [r for r in V if (f3(rows3[r], 52) >> 0) & 1]
    if not rs:
        continue
    print("bit %2d n=%4d  %s" % (bit, len(rs), " ".join(lift(rs, 12, 4))))

print("\n=== +45 ===")
for v in sorted(set(rows3[r][45] for r in V)):
    rs = [r for r in V if rows3[r][45] == v]
    print("+45=%d n=%4d  %s" % (v, len(rs), " ".join(lift(rs, 12, 10))))

print("\n=== +48 ===")
for v in (1, 2):
    rs = [r for r in V if rows3[r][48] == v]
    print("+48=%d n=%4d  %s" % (v, len(rs), " ".join(lift(rs, 12, 6))))

print("\n=== +54 ===")
for v in sorted(set(rows3[r][54] for r in V)):
    rs = [r for r in V if rows3[r][54] == v]
    print("+54=%2d n=%4d  %s" % (v, len(rs), " ".join(lift(rs, 12, 10))))

print("\n=== (24,28) ===")
d = defaultdict(list)
for r in V:
    d[(f3(rows3[r], 24), f3(rows3[r], 28))].append(r)
for k in sorted(d, key=lambda k: -len(d[k])):
    rs = d[k]
    print("(%3d,%3d) n=%4d  %s" % (k[0], k[1], len(rs), " ".join(lift(rs, 10, 5))))
