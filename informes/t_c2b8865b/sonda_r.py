#!/usr/bin/env python3
"""Sonda R: buscar los 1408 b en el save real (y en root.rdb/root.rdx y rdx)."""
import os, struct, sys, glob

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
import numpy as np

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])

bset = set()
for i in range(12878, 12895):
    A, B = load(i)
    bset.update(B)
bs = np.array(sorted(bset), dtype=np.uint32)
print("b distintos:", len(bs))

SAVE = os.path.expandvars(r"%APPDATA%\eden\nand\user\save\0000000000000000\F10E468CB820AC187BC31F0843C1398B\0400A3A01EE4C000")
print("save:", SAVE, os.path.isdir(SAVE))
if os.path.isdir(SAVE):
    tot = 0
    for base, dirs, fs in os.walk(SAVE):
        for f in fs:
            p = os.path.join(base, f)
            datos = open(p, "rb").read()
            tot += len(datos)
            n4 = len(datos) // 4
            arr = np.frombuffer(datos[:n4 * 4], dtype="<u4")
            m = np.isin(arr, bs)
            if m.any():
                vals = sorted(set(int(v) for v in arr[m]))
                print("  %s (%d B): %d hits, %d b distintos: %s" % (
                    os.path.relpath(p, SAVE), len(datos), int(m.sum()), len(vals),
                    ["0x%08x" % v for v in vals[:8]]))
            # tambien a valores (los a_max)
    print("save total:", tot)
