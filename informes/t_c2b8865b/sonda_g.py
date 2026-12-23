#!/usr/bin/env python3
"""Sonda G: modelo 'b es funcion de a mod W' — anchura W por ventana; perfil de regiones."""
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

def ancho(A, B, lo, hi, wmax=600):
    """menor W tal que b = f(a mod W) en la ventana [lo,hi) de indices."""
    m = {}
    for k in range(lo, hi):
        r = A[k] % w
        v = m.get(r)
        if v is None:
            m[r] = B[k]
        elif v != B[k]:
            return None
    return (w, len(m), len(set(B[lo:hi])))

for i in (12878, 12879, 12880, 12881):
    A, B = load(i)
    N = len(A)
    print("==== #%d N=%d" % (i, N))
    paso = max(1, N // 24)
    for lo in range(0, N, paso):
        hi = min(N, lo + min(paso, 20000))
        if hi - lo < 50:
            continue
        encontrado = None
        for w in list(range(2, 64)) + [84, 123, 160, 186, 256, 373, 26, 49, 52, 154, 187]:
            r = ancho(A, B, lo, hi, w)
            if r:
                encontrado = (w, r[1], r[2])
                break
        # deltas de a y b
        da = collections.Counter(A[k + 1] - A[k] for k in range(lo, hi - 1))
        print("  idx %-8d a=%-9d..%-9d  W=%-14s distinct_b=%-4d da_top=%s" % (
            lo, A[lo], A[hi - 1], (("%d(%d res)" % (encontrado[0], encontrado[1])) if encontrado else "no<=373"),
            len(set(B[lo:hi])), da.most_common(3)))
