#!/usr/bin/env python3
"""Sonda Q: solapamiento de b entre formas y busqueda del 'header' de C dentro de A y B."""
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

T = {i: load(i) for i in range(12878, 12895)}
formas = {"A": [12878, 12885, 12888, 12891], "B": [12879, 12882, 12883, 12884, 12886, 12889, 12892],
          "C": [12881, 12887, 12890, 12894], "D": [12880, 12893]}

setb = {f: set() for f in formas}
for f, ids in formas.items():
    for i in ids:
        setb[f] |= set(T[i][1])
for f in formas:
    print("forma %s: b_dist=%d" % (f, len(setb[f])))
for f in formas:
    for g in formas:
        if f < g:
            print("  interseccion %s & %s: %d" % (f, g, len(setb[f] & setb[g])))

# firma del header de C (#12894 primeros pares)
sig = [T[12894][1][k] for k in range(0, 12)]
print("header C (12 primeros b):", ["0x%08x" % v for v in sig])

# buscar esa firma como subsecuencia contigua en A y B (y en todo el contenedor rapido)
for nombre, idxs in (("A", formas["A"]), ("B", formas["B"])):
    for i in idxs:
        B = T[i][1]
        pos = None
        for k in range(len(B) - len(sig)):
            if B[k:k + len(sig)] == sig:
                pos = k
                break
        print("  firma C en #%s: %s" % (i, pos))
# y buscar los 8 b del header de C (en cualquier orden) dentro de A/B: contar cuantos
hdrC = set(sig[:8])
for f in ("A", "B", "D"):
    for i in formas[f]:
        B = T[i][1]
        c = sum(1 for v in B if v in hdrC)
        if c:
            print("  en #%d (%s) hay %d pares con b del header C" % (i, f, c))
