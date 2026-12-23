#!/usr/bin/env python3
"""Sonda S: contexto en pkp.exe de los b que aparecen como constante (0x85451fef x49)
y en exefs main (0x885401c0); donde estan esos b en las 17 tablas; ids 12878..12894 en el exe."""
import os, struct, sys, collections
import numpy as np

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    _, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])


T = {i: load(i) for i in range(12878, 12895)}
frec = collections.Counter()
for i, (A, B) in T.items():
    for b in B:
        frec[b] += 1
print("b distintos:", len(frec), " top:", [("0x%08x" % v, c) for v, c in frec.most_common(6)])
for v in (0x85451fef, 0x885401c0, 0x3f4f9, 0xa6df200c, 0x3ee9591a):
    if v not in frec:
        print("  b 0x%08x: NO esta en las 17 tablas" % v)
        continue
    where = []
    for i, (A, B) in T.items():
        idx = [k for k, b in enumerate(B) if b == v]
        if idx:
            where.append((i, len(idx), A[idx[0]], A[idx[-1]]))
    print("  b 0x%08x total=%d repartido: %s" % (v, frec[v], where))

PKP = r"C:/games/switch2/Recompia-0.25.5/pkp.exe"
datos = open(PKP, "rb").read()
bs = np.array(sorted(frec), dtype=np.uint32)
n = len(datos) // 4
arr = np.frombuffer(datos[:n * 4], dtype="<u4")
m = np.isin(arr, bs)
idx = np.nonzero(m)[0]
print("\npkp.exe hits=%d" % len(idx))
for k in idx:
    off = int(k) * 4
    v = int(arr[k])
    ctx = datos[max(0, off - 24):off + 28]
    prev4 = [int(x) for x in struct.unpack_from("<6I", datos, off - 24)] if off >= 24 else []
    print("  off=0x%x b=0x%08x  u32_antes=%s  hex=%s" % (off, v, ["0x%08x" % p for p in prev4], ctx.hex()))

# ids de tabla como constantes (u32 y u16) en pkp.exe
for tid in (12878, 12894, 12892, 12881):
    pat32 = struct.pack("<I", tid)
    pos = []
    s = 0
    while True:
        j = datos.find(pat32, s)
        if j < 0 or len(pos) >= 8:
            break
        pos.append(hex(j)); s = j + 1
    print("id %d u32 en pkp.exe: %s" % (tid, pos))

EX = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/exefs/main"
d2 = open(EX, "rb").read()
print("\nmagic exefs main:", d2[:4])
n2 = len(d2) // 4
arr2 = np.frombuffer(d2[:n2 * 4], dtype="<u4")
m2 = np.isin(arr2, bs)
idx2 = np.nonzero(m2)[0]
cnt = collections.Counter(int(arr2[k]) for k in idx2)
print("exefs main b-hits=%d distintos=%d %s" % (len(idx2), len(cnt), [("0x%08x" % v, c) for v, c in cnt.most_common(10)]))
for v, c in cnt.most_common(3):
    if c > 3 and v in frec:
        offs = [int(k) * 4 for k in idx2 if int(arr2[k]) == v][:6]
        print("   0x%08x offs=%s" % (v, [hex(o) for o in offs]))
