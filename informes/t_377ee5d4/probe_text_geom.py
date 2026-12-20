#!/usr/bin/env python3
import os, sys, struct, collections
KIT = r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0, KIT)
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bindata = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for tid in (4905, 4909, 4910, 4913, 4914, 4919):
    blob = ktgl.unpack_entry(bindata, entries[tid], tid)
    c, v = struct.unpack_from("<II", blob, 0)
    print("=== #%d len=%d count=%d ver=%d" % (tid, len(blob), c, v))
    print("  u32[2..8]", struct.unpack_from("<6I", blob, 8))
    print("  u32 at 64..96", struct.unpack_from("<8I", blob, 64))
    for base in (64 + 8*c, 64 + 32*c):
        print("  at %d: %r" % (base, blob[base:base+40]))
    # formula desc 8B: row r has a at 64+8r; ini = a - 8*(c-r)
    for stride, pool in ((8, 64 + 8*c), (32, 64 + 32*c)):
        ok = 0; total = 0; nonempty = 0
        poolb = blob[pool:]
        for r in range(c):
            a = struct.unpack_from("<I", blob, 64 + r*stride)[0]
            ini = a - stride * (c - r)
            total += 1
            if 0 <= ini < len(poolb) and (ini == 0 or poolb[ini-1] == 0):
                ok += 1
            if 0 <= ini < len(poolb):
                fin = poolb.find(b"\x00", ini)
                if fin > ini: nonempty += 1
        print("  stride=%d pool=%d: formula ok=%d/%d nonempty=%d poolbytes=%d" % (stride, pool, ok, total, nonempty, len(poolb)))
    # how many NULs in ranges
    print("  NUL count 64..%d: %d" % (64+32*c, blob[64:64+32*c].count(b"\x00")))
    print("  NUL count in pool 128064..: %d" % blob[128064:].count(b"\x00"))
    print("  NUL count 32064..: %d" % blob[32064:].count(b"\x00"))
