#!/usr/bin/env python3
"""Sonda 1: volcar las 17 tablas de pares hex:01000000 de 3.0.0 y mirar sus formas."""
import os, struct, sys, collections

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g = lambda i: ktgl.unpack_entry(b, e[i], i)

for i in range(12878, 12895):
    x = g(i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    A = arr[0::2]; B = arr[1::2]
    cb = collections.Counter(B)
    print("#%d size=%d hdr=%d N=%d a=%d..%d bs=%d top_b=%s" % (
        i, len(x), c0, n, A[0], A[-1], len(cb),
        [(hex(k), v) for k, v in cb.most_common(3)]))
    print("   A[:12]=%s" % (A[:12],))
    print("   B[:12]=%s" % ([hex(v) for v in B[:12]],))
    if len(x) < 40000:
        print("   FULL A:", A)
        print("   FULL B:", [hex(v) for v in B])
