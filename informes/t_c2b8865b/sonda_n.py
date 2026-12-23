#!/usr/bin/env python3
"""Sonda N: lista ordenada de campos (offset, tamano hasta el siguiente, b) para #12881, #12894, #12880."""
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

for i in (12881, 12894):
    A, B = load(i)
    print("==== #%d N=%d a_max=%d" % (i, len(A), A[-1]))
    # comprimir: runs consecutivos con b igual y delta 1 (o delta constante)
    k = 0
    n = len(A)
    while k < n:
        j = k
        paso = (A[k + 1] - A[k]) if k + 1 < n else 0
        while j + 1 < n and B[j + 1] == B[k] and (A[j + 1] - A[j]) == paso:
            j += 1
        cnt = j - k + 1
        if cnt >= 4:
            print("  a=%-6d paso=%-3d n=%-4d b=0x%08x" % (A[k], paso, cnt, B[k]))
        else:
            for t in range(k, j + 1):
                sig = A[t + 1] - A[t] if t + 1 < n else 0
                print("  a=%-6d \+%-4d b=0x%08x" % (A[t], sig, B[t]))
        k = j + 1
