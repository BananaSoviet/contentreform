#!/usr/bin/env python3
"""Sonda 12: diferencias entre tablas hermanas del mismo tipo; igualdad 2.0.1a vs 3.0.0."""
import os, struct, sys, collections, hashlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

R3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))
e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))

def raw(idx, bd, i):
    return ktgl.unpack_entry(bd, idx[i], i)

def load(idx, bd, i):
    x = raw(idx, bd, i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return arr[0::2], arr[1::2]

# 2.0.1a vs 3.0.0 igualdad byte a byte
pairs = [(12283,12878),(12284,12879),(12285,12880),(12286,12881),(12287,12882),(12288,12883),(12289,12884),(12290,12885),(12291,12886),(12292,12887),(12293,12888),(12294,12889),(12295,12890)]
print("2.0.1a vs 3.0.0 identicos:")
for i2, i3 in pairs:
    h2 = hashlib.sha256(raw(e2, b2, i2)).hexdigest()
    h3 = hashlib.sha256(raw(e3, b3, i3)).hexdigest()
    print("  #%d vs #%d igual=%s" % (i2, i3, h2 == h3))

# diferencias entre hermanas A: 12878 vs 12885 vs 12888 vs 12891
A = [12878, 12885, 12888, 12891]
B = [12879, 12882, 12883, 12884, 12886, 12889, 12892]
for group, name in ((A, "A"), (B, "B")):
    print("== grupo", name)
    datos = {}
    for i in group:
        aa, bb = load(e3, b3, i)
        datos[i] = dict(zip(aa, bb))
    base = group[0]
    for i in group[1:]:
        a0, ai = set(datos[base]), set(datos[i])
        comunes = a0 & ai
        iguales = sum(1 for k in comunes if datos[base][k] == datos[i][k])
        solo0 = len(a0 - ai); soloi = len(ai - a0)
        dif = len(comunes) - iguales
        print("  #%d vs #%d: claves comunes=%d  iguales=%d  b_distintos=%d  solo_%d=%d solo_%d=%d" % (
            base, i, len(comunes), iguales, dif, base, solo0, i, soloi))
