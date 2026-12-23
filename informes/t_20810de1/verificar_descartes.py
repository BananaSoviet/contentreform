#!/usr/bin/env python3
"""Descarte reproducible de b contra los espacios de hash/id del kit (solo lectura)."""
import os
import struct
import sys

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia import catalog, fdata, objdb
from pokopia.container import ktgl

R3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"

e = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))
bs = set()
for i in range(12878, 12895):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bs.update(arr[1::2])
print("b distintos en las 17 (3.0.0):", len(bs))

cat = catalog.read_catalog(
    os.path.join(R2, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x2943e4da.fdata"))
hs = set(cat.hashes.values())
print("catalogo kt_hash (%d) -> b: %d" % (len(hs), len(hs & bs)))

nh, kt = set(), set()
for ruta in fdata.find_fdata(R2):
    for en in fdata.iter_entries(ruta):
        nh.add(en.name_hash)
        kt.add(en.type_ktid)
print("fdata name_hash (%d) -> b: %d ; type_ktid (%d) -> b: %d"
      % (len(nh), len(nh & bs), len(kt), len(kt & bs)))

src = objdb.largest(R3)
db = objdb.parse_blob(objdb.read_source(src), origin=src.fdata, source_entry=src.entry)
th = set(t.type_hash for t in db.by_type)
ids, ph, vals = set(), set(), set()
for rec in db.records():
    ids.add(rec.id)
    for p in rec.pairs:
        ph.add(p.hash)
        vals.update(p.values)
print("kidsobjdb type_hash (%d) -> b: %d ; pair hash (%d) -> b: %d ; id (%d) -> b: %d ; valores (%d) -> b: %d"
      % (len(th), len(th & bs), len(ph), len(ph & bs), len(ids), len(ids & bs),
         len(vals), len(vals & bs)))
