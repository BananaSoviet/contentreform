#!/usr/bin/env python3
"""Sonda 8: cortes en medio de las tablas grandes + busqueda de b en BIN/exefs."""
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
    print("==== #%d" % i)
    for start in (1000, 50000, 500000):
        print("  [%d:%d] a:" % (start, start + 50), list(A[start:start+50]))
        print("           b:", [hex(x) for x in B[start:start+50]])
        print("           d:", [A[k+1]-A[k] for k in range(start, start+49)])

# b en el binario y en exefs
bs = set()
for i in range(12878, 12895):
    _, A, B = load(i)
    bs.update(B)
sample = sorted(bs)[:200]
hits = 0
for v in sample:
    pat = struct.pack("<I", v)
    p = bd.find(pat)
    if p >= 0:
        hits += 1
        if hits <= 10:
            print("b 0x%08x aparece en BIN offset %d" % (v, p))
print("de %d b probados, en BIN: %d" % (len(sample), hits))

mainp = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/exefs/main"
if os.path.exists(mainp):
    mn = open(mainp, "rb").read()
    print("main size", len(mn))
    h2 = 0
    for v in sample:
        if mn.find(struct.pack("<I", v)) >= 0:
            h2 += 1
    print("de %d b probados, en exefs/main: %d" % (len(sample), h2))
