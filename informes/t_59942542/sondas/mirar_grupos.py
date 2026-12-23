# -*- coding: utf-8 -*-
"""Vista interna por grupos de campos (no se guarda): nombres para entender."""
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import rows3, f3, texto_es  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]


def nom(r):
    return texto_es(r)[0] or "<sin nombre>"


mode = sys.argv[1]
if mode == "campo":
    off = int(sys.argv[2])
    nshow = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    grupos = defaultdict(list)
    for r in vivas:
        grupos[f3(rows3[r], off)].append(r)
    for k in sorted(grupos, key=lambda k: -len(grupos[k])):
        rs = grupos[k]
        print("== +%d=%d (%d filas) b42=%s +30=%s +24=%s +28=%s +20=%s b54=%s +46=%s"
              % (off, k, len(rs), Counter(rows3[r][42] for r in rs).most_common(4),
                 Counter(f3(rows3[r], 30) for r in rs).most_common(3),
                 Counter(f3(rows3[r], 24) for r in rs).most_common(3),
                 Counter(f3(rows3[r], 28) for r in rs).most_common(3),
                 Counter(f3(rows3[r], 20) for r in rs).most_common(4),
                 Counter(rows3[r][54] for r in rs).most_common(3),
                 Counter(f3(rows3[r], 46) for r in rs).most_common(3)))
        for r in rs[:nshow]:
            print("     %4d: %s" % (r, nom(r)))
elif mode == "b42":
    for k in sorted({rows3[r][42] for r in vivas}):
        rs = [r for r in vivas if rows3[r][42] == k]
        print("== b42=%d (%d filas)" % (k, len(rs)))
        for r in rs[::max(1, len(rs) // 25)][:25]:
            print("     %4d +8=%4d +16=%5d +20=%3d +24=%3d +30=%4d +32=%5d +34=%4d +46=%4d b54=%d b48=%d : %s"
                  % (r, f3(rows3[r], 8), f3(rows3[r], 16), f3(rows3[r], 20), f3(rows3[r], 24),
                     f3(rows3[r], 30), f3(rows3[r], 32), f3(rows3[r], 34), f3(rows3[r], 46),
                     rows3[r][54], rows3[r][48], nom(r)))
