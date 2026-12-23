#!/usr/bin/env python3
"""Sonda B: cuadro compacto de las 17 tablas y regiones de a."""
import os, struct, sys, collections, hashlib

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

ids = list(range(12878, 12895))
tabs = {}
print("id      N        a_max      bdist  primer_a  a[:8]                                b[:4]")
for i in ids:
    A, B = load(i)
    tabs[i] = (A, B)
    print("#%-5d %-8d %-10d %-6d %-9d %-36s %s" % (
        i, len(A), A[-1], len(set(B)), A[0], str(A[:8]), [hex(v) for v in B[:4]]))

# firma de cada tabla: sha de los primeros 16 pares
print("\nfirmas de arranque (16 pares):")
sig = {}
for i in ids:
    A, B = tabs[i]
    s = hashlib.sha256(repr(list(zip(A[:16], B[:16]))).encode()).hexdigest()[:12]
    sig[i] = s
print("  grupos:", collections.Counter(sig.values()))

# regiones de las tablas grandes: cortar por bloques de 100k indices y ver rango de a y b distintos
for i in (12878, 12879):
    A, B = tabs[i]
    print("\n==== #%d N=%d" % (i, len(A)))
    for start in range(0, len(A), 100000):
        chunk = A[start:start + 100000]
        cb = B[start:start + 100000]
        print("  idx %-8d a=%-9d..%-9d deltas_top=%-28s b_dist=%d b_top=%s" % (
            start, chunk[0], chunk[-1],
            str(collections.Counter(chunk[k+1]-chunk[k] for k in range(len(chunk)-1)).most_common(3)),
            len(set(cb)), [(hex(k), v) for k, v in collections.Counter(cb).most_common(2)]))
