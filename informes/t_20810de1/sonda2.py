#!/usr/bin/env python3
"""Sonda 2: estructura de a y b en las 17 tablas de pares."""
import os, struct, sys, collections

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g = lambda i: ktgl.unpack_entry(b, e[i], i)

def load(i):
    x = g(i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return c0, arr[0::2], arr[1::2]

for i in (12880, 12881, 12887, 12890, 12893, 12894):
    c0, A, B = load(i)
    print("==== #%d N=%d a=%d..%d  b_dist=%d" % (i, len(A), A[0], A[-1], len(set(B))))
    print(" dA:", collections.Counter(A[k+1]-A[k] for k in range(len(A)-1)).most_common(12))
    cb = collections.Counter(B)
    print(" b counts:", cb.most_common(20))
    # b run-length: how many contiguous equal-b runs
    runs = []
    cur = B[0]; cnt = 1
    for v in B[1:]:
        if v == cur: cnt += 1
        else: runs.append((cur, cnt)); cur = v; cnt = 1
    runs.append((cur, cnt))
    print(" runs:", len(runs), " top run lengths:", collections.Counter(c for _, c in runs).most_common(8))
    print(" first 25 runs:", [(hex(c), n) for c, n in runs[:25]])
    # mostrar primeras 60 (a,b) en bruto para ver el patron
    print(" first 60 pairs:", [(A[k], hex(B[k])) for k in range(min(60, len(A)))])
    # ultimas 10
    print(" last 10 pairs:", [(A[k], hex(B[k])) for k in range(len(A)-10, len(A))])
