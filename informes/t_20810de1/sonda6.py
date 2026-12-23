#!/usr/bin/env python3
"""Sonda 6: buscar tablas de pares equivalentes en 2.0.1a y comparar b."""
import os, struct, sys, collections

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

R2 = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
R3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"

def scan(romfs, label):
    e = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    bd = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    found = []
    for i in range(len(e)):
        en = e[i]
        if en.raw_size < 64 or en.raw_size > 40_000_000:
            continue
        if en.flag != 0:
            # cabecera comprimida nooo: descomprimir solo candidatos por tamano? probamos todos >=64
            pass
        try:
            blob = ktgl.unpack_entry(bd, en, i)
        except Exception:
            continue
        if len(blob) < 64:
            continue
        c0, n = struct.unpack_from("<II", blob, 0)
        if c0 != 1 or n < 10:
            continue
        if 8 + 8 * n != len(blob):
            continue
        arr = struct.unpack_from("<%dI" % (2 * n), blob, 8)
        A = arr[0::2]
        inc = all(A[k] < A[k+1] for k in range(n - 1))
        if inc:
            B = arr[1::2]
            found.append((i, n, A[0], A[-1], len(set(B)), len(blob)))
    print("== %s: %d tablas de pares" % (label, len(found)))
    for f in found:
        print("   #%d N=%d a=%d..%d bdist=%d size=%d" % f)
    return found

f2 = scan(R2, "2.0.1a")
f3 = scan(R3, "3.0.0")
