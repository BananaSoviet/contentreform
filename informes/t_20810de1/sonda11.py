#!/usr/bin/env python3
"""Sonda 11: regiones periodicas en #12878 y #12879."""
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
    N = len(A)
    print("==== #%d N=%d" % (i, N))
    for P in (21, 26, 5, 11, 42, 52):
        d = collections.Counter(A[k+P]-A[k] for k in range(0, N-P, max(1, N//200000)))
        print("  P=%d: diff top %s" % (P, d.most_common(5)))
    # encontrar regiones donde A[k+21]-A[k] constante y B[k+21]==B[k]
    P = 21
    runs = []
    k = 0
    while k < N - P:
        dd = A[k+P] - A[k]
        ok = B[k+P] == B[k]
        if ok:
            j = k
            while j < N - P and A[j+P] - A[j] == dd and B[j+P] == B[j]:
                j += 1
            if j - k > 30:
                runs.append((k, j, dd))
            k = j
        else:
            k += 1
    print("  regiones periodicas P=21 con B igual:", len(runs))
    tot = sum(j - k for k, j, _ in runs)
    print("  cubren %d de %d indices (%.1f%%)" % (tot, N, 100.0*tot/N))
    for r in runs[:12]:
        print("    idx %d..%d  (len %d)  salto=%d  a=%d..%d  b0=0x%08x" % (
            r[0], r[1], r[1]-r[0], r[2], A[r[0]], A[r[1]-1], B[r[0]]))
    if len(runs) > 12:
        print("    ...")
        for r in runs[-6:]:
            print("    idx %d..%d  (len %d)  salto=%d  a=%d..%d  b0=0x%08x" % (
                r[0], r[1], r[1]-r[0], r[2], A[r[0]], A[r[1]-1], B[r[0]]))
    # distribucion de longitudes de region
    print("  longitudes:", collections.Counter(j-k for k, j, _ in runs).most_common(8))
    print("  saltos:", collections.Counter(dd for _, _, dd in runs).most_common(8))
