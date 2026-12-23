#!/usr/bin/env python3
"""Sonda M: buscar entradas fdata cuyo tamano (crudo/entrada) caiga en [a_max, a_max+600]."""
import os, sys, time

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia import fdata

AMAX = [("A", 12878, 4125660), ("A", 12885, 4127891), ("A", 12888, 4656364), ("A", 12891, 4700836),
        ("C", 12881, 1171), ("C", 12887, 1939), ("C", 12890, 1944), ("C", 12894, 1949),
        ("B", 12879, 4903300), ("B", 12882, 4903304), ("B", 12883, 4972296), ("B", 12884, 4975624),
        ("B", 12886, 4989836), ("B", 12889, 5797663), ("B", 12892, 5842934),
        ("D", 12880, 48133634), ("D", 12893, 48204661)]

rutas = fdata.find_fdata(ROMFS)
t0 = time.time()
n = 0
cands = []
for r in rutas:
    for en in fdata.iter_entries(r):
        n += 1
        for forma, tid, mx in AMAX:
            for campo, val in (("raw", en.uncompressed_size), ("entry", en.entry_size)):
                if mx <= val <= mx + 600:
                    cands.append((forma, tid, mx, campo, val, en.type_name, "0x%08x" % en.name_hash,
                                  os.path.basename(r)))
print("entradas:", n, "t=%.1fs" % (time.time() - t0))
print("candidatas:", len(cands))
for c in cands:
    print("  forma=%s tabla=#%d a_max=%d %s=%d (+%d) tipo=%s hash=%s archivo=%s" % (
        c[0], c[1], c[2], c[3], c[4], c[4] - c[2], c[5], c[6], c[7]))
