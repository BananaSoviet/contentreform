# -*- coding: utf-8 -*-
"""#44: enums candidatos (+28, +20, +24, +81, +32) con los nombres de sus filas."""
import sys
import os
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, rows3, N, u16, nombre  # noqa: E402


def enum(off, tam=2, top=10):
    d = defaultdict(list)
    for r in range(4096):
        k = u16(p3[r], off) if tam == 2 else p3[r][off]
        d[k].append(r)
    print("== +%d : %d valores" % (off, len(d)))
    for k, rs in sorted(d.items(), key=lambda kv: -len(kv[1]))[:top]:
        nom = [nombre(u16(p3[r], 6)) if 0 < u16(p3[r], 6) < N else "(sin item)" for r in rs]
        c = Counter(nom).most_common(5)
        print("   %-5d n=%-4d %s" % (k, len(rs), [n[:28] for n, _ in c]))


enum(28)
enum(20)
enum(24)
enum(81, tam=1)
enum(32, tam=1)
