#!/usr/bin/env python3
"""Sonda 7: patrones de a en las tablas grandes A y B."""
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
    c0, A, B = load(i)
    print("==== #%d N=%d a=%d..%d" % (i, len(A), A[0], A[-1]))
    print(" A[:120] gutters=200:")
    line = []
    for k in range(120):
        line.append("%d(0x%x)" % (A[k], A[k]))
    print("  " + " ".join(line))
    print(" B[:40]:", [hex(x) for x in B[:40]])
    d = collections.Counter(A[k+1]-A[k] for k in range(len(A)-1))
    print(" deltas:", d.most_common(20))
    print(" n deltas distintos:", len(d))
    # histograma de a en 16 bins
    nb = 16
    step = (A[-1] + 1) / nb
    hist = [0]*nb
    for v in A:
        hist[min(nb-1, int(v/step))] += 1
    print(" hist a (16 bins):", hist)
    # b por bins
    histb = [set() for _ in range(nb)]
    for v, bb in zip(A, B):
        histb[min(nb-1, int(v/step))].add(bb)
    print(" b distintos por bin:", [len(s) for s in histb])
    # deltas raros: donde delta >= 100
    big = [(k, A[k], A[k+1], A[k+1]-A[k]) for k in range(len(A)-1) if A[k+1]-A[k] >= 100]
    print(" saltos >=100:", len(big), " primeros 30:", big[:30])
    # cuantos b distintos tienen >= 1000 apariciones
    cb = collections.Counter(B)
    print(" top b:", [(hex(k), v) for k, v in cb.most_common(10)])
    print(" b con 1 aparicion:", sum(1 for v in cb.values() if v == 1), "de", len(cb))
    print(" A[0:6]:", A[:6], " A[-6:]:", A[-6:], " B[-6:]:", [hex(x) for x in B[-6:]])
