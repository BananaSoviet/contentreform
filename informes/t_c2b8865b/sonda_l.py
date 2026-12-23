#!/usr/bin/env python3
"""Sonda L: buscar ficheros del dump cuyo tamano/rango contenga los a_max de las 17 tablas."""
import os, sys

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
MAXIMOS = [4125660, 4127891, 4656364, 4700836, 1171, 1939, 1944, 1949,
           4903300, 4903304, 4972296, 4975624, 4989836, 5797663, 5842934,
           48133634, 48204661]
files = []
for base, dirs, fs in os.walk(ROMFS):
    for f in fs:
        p = os.path.join(base, f)
        try:
            files.append((os.path.getsize(p), p))
        except OSError:
            pass
print("ficheros:", len(files))
for m in MAXIMOS:
    cerca = sorted(files, key=lambda x: abs(x[0] - m))[:3]
    print("a_max=%d -> mas cercanos:" % m, [(s, os.path.basename(p)) for s, p in cerca])
