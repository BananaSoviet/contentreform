#!/usr/bin/env python3
"""Sonda K: lista de campos (offset, tamano, b) de las 6 tablas pequenas."""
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

for i in (12881, 12887, 12894, 12880, 12893):
    A, B = load(i)
    print("==== #%d N=%d a=%d..%d  b_dist=%d" % (i, len(A), A[0], A[-1], len(set(B))))
    # agrupar por bloques de 64 de 'a' para ver donde hay densidad
    bloques = collections.defaultdict(list)
    for k, v in enumerate(A):
        bloques[v // 64].append(k)
    for blq in sorted(bloques):
        ks = bloques[blq]
        bs = sorted(set(B[k] for k in ks))
        print("  a[%d..%d) n=%-3d b_dist=%d  b=%s" % (
            blq * 64, blq * 64 + 64, len(ks), len(bs), [hex(v) for v in bs[:4]]))
