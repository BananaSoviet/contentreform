#!/usr/bin/env python3
"""Sonda 15: bits de a y b; bloques alineados de 160; correlacion."""
import os, struct, sys, collections
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl

R3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), arr[1::2]

for i in (12878, 12879, 12880, 12881):
    A, B = load(i)
    print("==== #%d N=%d" % (i, len(A)))
    for k in range(0, 5):
        ones = sum(1 for v in A if (v >> k) & 1)
        print("  bit%d de a: %d (%.3f)" % (k, ones, ones / len(A)))
        onesb = sum(1 for v in B if (v >> k) & 1)
        print("  bit%d de b: %d (%.3f)" % (k, onesb, onesb / len(A)))
    # bloques de 160 alineados
    c = collections.Counter(v // 160 for v in A)
    mx = A[-1] // 160 + 1
    sizes = collections.Counter(c.get(k, 0) for k in range(mx))
    print("  bloques de 160: total=%d  reparto de ocupacion: %s" % (mx, sizes.most_common(8)))
    empty = sum(1 for k in range(mx) if c.get(k, 0) == 0)
    print("  bloques vacios:", empty)
    # primer bloque no lleno a partir de 0: patron de bits
    for k in list(range(mx))[:4]:
        vals = [v - 160 * k for v in A if 160 * k <= v < 160 * (k + 1)]
        print("   bloque %d: n=%d  %s" % (k, len(vals), vals[:40]))
