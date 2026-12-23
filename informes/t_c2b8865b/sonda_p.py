#!/usr/bin/env python3
"""Sonda P: mapa de 'bloques' (inicio, tamano, b) de las cuatro C, y donde difieren 12881/12887."""
import os, struct, sys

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

def bloques(A, B):
    """corta en tramos de 64 en 'a' (bloques de 64) resumiendo b dominante y cuenta."""
    res = []
    k = 0
    n = len(A)
    while k < n:
        # bloques de 64 unidades de a: agrupamos pares con a < (A[k]//64+1)*64... simplemente
        lim = (A[k] // 64 + 1) * 64
        j = k
        while j < n and A[j] < lim:
            j += 1
        bs = {}
        for t in range(k, j):
            bs[B[t]] = bs.get(B[t], 0) + 1
        dom = max(bs.items(), key=lambda x: x[1])
        res.append((A[k], lim, j - k, "0x%08x" % dom[0], dom[1], len(bs)))
        k = j
    return res

for i in (12881, 12887, 12890, 12894):
    A, B = load(i)
    bl = bloques(A, B)
    print("==== #%d N=%d a_max=%d bloques64=%d" % (i, len(A), A[-1], len(bl)))
    if i in (12881, 12887):
        for t in bl:
            print("   a=%-6d..%-6d n=%-4d dom=%s x%-4d dist=%d" % t)
