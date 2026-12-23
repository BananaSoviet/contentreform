#!/usr/bin/env python3
"""Sonda 13: cruzar b con kt_hash de los nombres del catalogo (IDOK 2.043) y nombres de .fdata."""
import os, struct, sys, collections, hashlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import catalog

R3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))
bs = set()
for i in range(12878, 12895):
    x = ktgl.unpack_entry(b3, e3[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bs.update(arr[1::2])

# catalogo 2.0.1a: recorrer el .fdata del catalogo con fdata
from pokopia import fdata
R2 = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
import glob
names = set()
recs = 0
for ruta in glob.glob(os.path.join(R2, "**", "*.fdata"), recursive=True):
    if "2943e4da" not in ruta:
        continue
    print("fdata:", ruta)
    for en in fdata.iter_entries(ruta):
        try:
            blob = en.read(ruta) if hasattr(en, "read") else None
        except Exception:
            blob = None
    break
print("catalog funcs:", [x for x in dir(catalog) if not x.startswith("_")])
