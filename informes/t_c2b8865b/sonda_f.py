#!/usr/bin/env python3
"""Sonda F: volcar con detalle las tablas pequenas C y D (12880, 12881, 12893, 12894, 12887, 12890)."""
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

def presentar(i, detalle_max=120, solo_delta12=False):
    A, B = load(i)
    print("==== #%d N=%d a=%d..%d b_dist=%d" % (i, len(A), A[0], A[-1], len(set(B))))
    # composicion por b: cuenta, min/max a, y deltas del conjunto de a
    per = collections.defaultdict(list)
    for k, v in enumerate(B):
        per[v].append(A[k])
    for b, aa in sorted(per.items(), key=lambda kv: (-len(kv[1]), kv[1][0])):
        da = collections.Counter(aa[t + 1] - aa[t] for t in range(len(aa) - 1)) if len(aa) > 1 else {}
        print("  b=0x%08x n=%-5d a=%d..%d  deltas=%s" % (
            b, len(aa), aa[0], aa[-1], (list(da.most_common(4)) if da else [])))
    # lista de segmentos: agrupar pares por (b) y mostrar los primeros 60 pares en formato a:b
    print("  primeros %d pares:" % detalle_max)
    line = []
    for k in range(min(detalle_max, len(A))):
        line.append("%d:%08x" % (A[k], B[k]))
    for j in range(0, len(line), 6):
        print("    " + "  ".join(line[j:j + 6]))

for i in (12881, 12880):
    presentar(i, 90)
