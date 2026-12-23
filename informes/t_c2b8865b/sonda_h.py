#!/usr/bin/env python3
"""Sonda H: diferencias entre hermanas de la misma forma; subconjuntos; cola compartida."""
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

tabs = {i: load(i) for i in range(12878, 12895)}
formas = {"A": [12878, 12885, 12888, 12891], "B": [12879, 12882, 12883, 12884, 12886, 12889, 12892],
          "C": [12881, 12887, 12890, 12894], "D": [12880, 12893]}

for forma, ids in formas.items():
    print("==== forma", forma)
    for a in ids:
        for b in ids:
            if a >= b:
                continue
            A1, B1 = tabs[a]
            A2, B2 = tabs[b]
            d1 = dict(zip(A1, B1))
            d2 = dict(zip(A2, B2))
            k1, k2 = set(d1), set(d2)
            comunes = k1 & k2
            iguales = sum(1 for k in comunes if d1[k] == d2[k])
            # primer indice donde difiere el contenido
            n = min(len(A1), len(A2))
            pref = 0
            while pref < n and A1[pref] == A2[pref] and B1[pref] == B2[pref]:
                pref += 1
            print("  #%d vs #%d: N=%d/%d prefijo_igual=%d  claves_comunes=%d  b_iguales=%d  b_distintos=%d  solo1=%d solo2=%d" % (
                a, b, len(A1), len(A2), pref, len(comunes), iguales, len(comunes) - iguales,
                len(k1 - k2), len(k2 - k1)))
