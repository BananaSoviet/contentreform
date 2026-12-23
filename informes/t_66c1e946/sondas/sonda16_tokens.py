# -*- coding: utf-8 -*-
"""Sonda 16: palabras distintivas por valor de cada campo (filas vivas)."""
import sys, os, re
from collections import Counter, defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

STOP = set("de la el en los las un una y a con para que por al del se su sus lo como mas sin no".split())

def tokens(r):
    n = nombre(r).split(" / ")[0].lower()
    ts = [t for t in re.findall(r"[a-záéíóúñü0-9]+", n) if t not in STOP and len(t) > 2]
    return set(ts) or {n[:8]}

def v(r, off):
    return rows3[r][off] if off in (42, 43, 54, 48, 51, 46, 47, 52, 53) else f3(rows3[r], off)

def analizar(off, minpair=1):
    by = defaultdict(list)
    for r in range(N):
        if viva(r):
            by[v(r, off)].append(r)
    tot = Counter()
    for rs in by.values():
        for r in rs:
            tot.update(tokens(r))
    print("### +%d" % off)
    for val, rs in sorted(by.items(), key=lambda x: -len(x[1]))[:14]:
        c = Counter()
        for r in rs:
            c.update(tokens(r))
        # lift
        sc = [(t, (n + 1) / (c_t := tot[t]) * 1000.0) for t, n in c.most_common(60) if tot[t] >= 3]
        top = sorted(sc, key=lambda x: -x[1])[:8]
        print("  %-6s n=%4d  %s" % (val, len(rs), ", ".join("%s(%.0f)" % t for t in top)))
    print()

for off in (42, 43, 46, 47, 48, 51, 54, 24, 28, 30, 52):
    analizar(off)
