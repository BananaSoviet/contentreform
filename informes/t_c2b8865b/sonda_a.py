#!/usr/bin/env python3
"""Sonda A: estructura en bloques de b y de a en las 17 tablas de pares (3.0.0)."""
import os, struct, sys, collections

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])

for i in (12881, 12880, 12878, 12879):
    A, B = load(i)
    print("==== #%d N=%d  a=%d..%d  b_dist=%d" % (i, len(A), A[0], A[-1], len(set(B))))
    # RLE de b: (b, n, a_first, a_last, primer_delta)
    runs = []
    k = 0
    while k < len(B):
        j = k
        while j < len(B) and B[j] == B[k]:
            j += 1
        runs.append((B[k], j - k, A[k], A[j - 1]))
        k = j
    print("  runs de b: %d" % len(runs))
    print("  longitudes de run:", collections.Counter(r[1] for r in runs).most_common(12))
    for r in runs[:24]:
        print("    b=0x%08x n=%-7d a=%d..%d" % r)
    if len(runs) > 24:
        print("    ...")
        for r in runs[-8:]:
            print("    b=0x%08x n=%-7d a=%d..%d" % r)
    # deltas dentro del primer run y del run mas largo
    for idx in (0, max(range(len(runs)), key=lambda t: runs[t][1])):
        b, n, a0, a1 = runs[idx]
        # localizar
        k = A.index(a0)
        ds = [A[k + t + 1] - A[k + t] for t in range(min(n - 1, 40))]
        print("  run[%d] b=0x%08x n=%d: deltas primeros %d = %s" % (
            idx, b, n, len(ds), collections.Counter(ds).most_common(6)))
        print("    a[0..12]=%s" % (A[k:k + 13],))
    # deltas globales
    d = collections.Counter(A[t + 1] - A[t] for t in range(len(A) - 1))
    print("  deltas globales:", d.most_common(10))
