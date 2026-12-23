#!/usr/bin/env python3
"""Sonda X: el conjunto de `a` como bitmask: ocupacion por bloques y autocorrelacion
(periodo p: |A & (A+p)| / |A|) en #12878 (A), #12879 (B), #12880 (D), #12881 (C)."""
import os, struct, sys
import numpy as np

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    _, n = struct.unpack_from("<II", x, 0)
    arr = np.frombuffer(x, dtype="<u4", count=2 + 2 * n, offset=0)[2:]
    return arr[0::2].copy(), arr[1::2].copy()


for tid in (12878, 12879, 12880, 12881):
    A, B = load(tid)
    n = len(A)
    am = int(A[-1])
    mask = np.zeros(am + 1, dtype=np.int8)
    mask[A] = 1
    print("== #%d N=%d a_max=%d densidad=%.4f" % (tid, n, am, n / (am + 1)))
    for bs in (160, 320, 512, 1024, 4096):
        nb = (am + 1) // bs
        occ = mask[:nb * bs].reshape(nb, bs).sum(axis=1)
        u, c = np.unique(occ, return_counts=True)
        top = sorted(zip(c.tolist(), u.tolist()), reverse=True)[:6]
        print("   bloque %-5d nb=%-6d ocupacion top (veces, ocupacion): %s" % (bs, nb, top))
    # autocorrelacion: p candidatos
    base = n
    best = []
    for p in list(range(1, 400)) + [512, 1024, 1600, 234, 373]:
        if p >= am:
            continue
        ov = int((mask[:am + 1 - p] & mask[p:]).sum())
        best.append((ov / base, p))
    best.sort(reverse=True)
    print("   autocorr top:", [("%.4f" % f, p) for f, p in best[:8]])
    # periodicidad estricta en la ventana inicial: A contiene x y x+p para x<hi
    for p in (373, 234, 160, 80, 1600):
        if p > am:
            continue
        lim = min(am + 1 - p, 4_000_000)
        sub = mask[:lim]
        ok = int(((mask[p:p + lim] == sub) ).sum())
        print("      p=%-5d ventana=%-8d iguales=%.4f" % (p, lim, ok / lim))
