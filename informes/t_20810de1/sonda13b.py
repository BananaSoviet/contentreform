#!/usr/bin/env python3
"""Sonda 13b: cruzar b con kt_hash de los 2.043 nombres de objeto del catalogo."""
import os, struct, sys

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

p = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs/motor_asset_re/KIDS_PLATFORM_OUNCE/0x2943e4da.fdata"
try:
    cat = catalog.read_catalog(p)
    print("catalogo:", len(cat.names))
    hits = [n for n, h in cat.hashes.items() if h in bs]
    print("aciertos kt_hash catalogo -> b:", len(hits), hits[:10])
except Exception as ex:
    print("error:", type(ex).__name__, ex)

# tambien los nombres de tipos de fdata y nombre de ficheros
from pokopia import fdata
nh = set()
for ruta in fdata.find_fdata(r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"):
    for en in fdata.iter_entries(ruta):
        nh.add(en.name_hash)
print("name_hash fdata 2.0.1a:", len(nh), "interseccion con b:", len(nh & bs))
