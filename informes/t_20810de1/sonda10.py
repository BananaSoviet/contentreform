#!/usr/bin/env python3
"""Sonda 10: periodicidad de la secuencia de deltas y de los bloques."""
import os, struct, sys, collections

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return c0, arr[0::2], arr[1::2]

for i in (12878, 12879):
    _, A, B = load(i)
    print("==== #%d N=%d" % (i, len(A)))
    for W in (4, 8, 16, 32, 64, 160, 26):
        c = collections.Counter(x % W for x in A)
        top = c.most_common(6)
        print("  a%%%-3d: %d residuos, top %s" % (W, len(c), top))
    # periodo de la secuencia de deltas
    d = [A[k+1] - A[k] for k in range(len(A)-1)]
    for P in (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 26, 32, 40, 48, 64, 80, 160, 320):
        # fraccion de posiciones donde d[k] == d[k+P]
        n = len(d) - P
        eq = sum(1 for k in range(n) if d[k] == d[k+P])
        if eq / n > 0.5:
            print("  periodo delta P=%d: %.3f iguales" % (P, eq/n))
    # periodicidad de b
    for P in (2, 3, 4, 5, 8, 9, 10, 11, 12, 15, 16, 20, 32, 64, 160, 187, 256, 512):
        n = len(B) - P
        eq = sum(1 for k in range(n) if B[k] == B[k+P])
        if eq / n > 0.3:
            print("  periodo b P=%d: %.3f iguales" % (P, eq/n))
    # bloques de 160: cuantos valores por bloque, cuantos bloques
    blocks = collections.Counter(x // 160 for x in A)
    print("  bloques 160: n=%d  por bloque top=%s  min=%d max=%d" % (
        len(blocks), collections.Counter(blocks.values()).most_common(8), min(blocks), max(blocks)))
    # bloques de 160 con su b-set
    byblk = collections.defaultdict(list)
    for a, bb in zip(A, B):
        byblk[a // 160].append((a % 160, bb))
    bl = sorted(byblk)
    print("  primer bloque idx", bl[0], "msize", len(byblk[bl[0]]), "residuos", [r for r, _ in byblk[bl[0]]])
    print("  segundo bloque", bl[1], [r for r, _ in byblk[bl[1]]])
    print("  bloque 25", bl[25], [r for r, _ in byblk[bl[25]]])
    print("  ultimo bloque", bl[-1], len(byblk[bl[-1]]), [r for r, _ in byblk[bl[-1]]][:20])
    # delta 160: cuantos bloques contiguos
    zero = [k for k in bl if len(byblk[k]) == 0]
    print("  bloques vacios totales:", len(zero), "de", max(bl)+1)
