#!/usr/bin/env python3
"""Sonda 5: mapa b -> rango de a en las tablas pequenas (C y D)."""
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

for i in (12881, 12880):
    c0, A, B = load(i)
    print("==== #%d N=%d  a=%d..%d" % (i, len(A), A[0], A[-1]))
    pos = collections.defaultdict(list)
    for k, v in enumerate(B):
        pos[v].append(k)
    for v, ks in sorted(pos.items(), key=lambda kv: -len(kv[1]))[:40]:
        aa = [A[k] for k in ks]
        print(" b=0x%08x n=%-4d a_min=%-9d a_max=%-9d  prim_a=%s%s" % (
            v, len(aa), min(aa), max(aa), aa[:8], " ..." if len(aa) > 8 else ""))
    # comprimir la secuencia de a en intervalos contiguos (delta 1) y rachas de paso constante
    segs = []
    start = A[0]; prev = A[0]; step = None; count = 1
    for k in range(1, len(A)):
        d = A[k] - A[k-1]
        if d == 1 and (step in (None, 1)):
            prev = A[k]; count += 1; step = 1
        else:
            if count > 1:
                segs.append(("run", start, prev, count))
            else:
                segs.append(("pt", start, start, 1))
            start = A[k]; prev = A[k]; count = 1; step = None
    if count > 1:
        segs.append(("run", start, prev, count))
    else:
        segs.append(("pt", start, start, 1))
    print(" segmentos contiguos (delta 1) count:", len(segs))
    print(" primeros 60:", segs[:60])
    # deltas distintos de 1 en orden
    nd = [(A[k] - A[k-1], A[k-1], A[k]) for k in range(1, len(A)) if A[k] - A[k-1] != 1]
    print(" deltas!=1 (total %d) primeros 80: %s" % (len(nd), nd[:80]))
    print(" deltas!=1 ultimos 20:", nd[-20:])
    # B en funcion de bloques: b de las posiciones de las rachas
    print(" b en el arranque de los primeros 30 segmentos:", [hex(B[A.index(s[1])]) for s in segs[:30]])
