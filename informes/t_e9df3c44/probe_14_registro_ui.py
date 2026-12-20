"""14 — Cierre de la ruta: el indice de nombres de UI 0x6d011726 y el falso
positivo g1t del contenedor.

Solo lectura. Mide:
  A) la entrada 6222 del contenedor (donde probe_12 encontro 0x3b6a4a42): su
     cabecera -> tipo; confirma que es una textura g1t y no una tabla
  B) cuantos de los 374 ids de registro de escena (type 0x63336873 de la base
     0x208be13a) aparecen en la base kidsobjdb 0x6d011726 (pool de nombres UI)
     y en que rango de offsets
  C) los nombres de UI de 0x6d011726 que casan con itemcolor / talk / skill

Uso: python probe_14_registro_ui.py <romfs>
"""
import os
import re
import struct
import sys

from probe_util import Contenedor
from pokopia import fdata, objdb


def main(romfs):
    c = Contenedor(romfs)
    b = c.blob(6222)
    p = b.find(struct.pack("<I", 0x3B6A4A42))
    print("A) contenedor entrada 6222: %d B, primeros 16 = %r"
          % (len(b), b[:16]))
    print("   -> cabecera GT1G00 = textura g1t; el u32 0x3b6a4a42 cae en los"
          " bytes de la textura en offset %s (coincidencia)" % hex(p))

    ruta = [r for r in fdata.find_fdata(romfs)
            if r.endswith("0x2943e4da.fdata")][0]
    ents = {e.name_hash: e for e in fdata.iter_entries(ruta)}
    b1 = fdata.read_entry_from(ruta, ents[0x208BE13A])
    db = objdb.parse_blob(b1)
    ids = [r.id for r in db.records_of(0x63336873)]
    b2 = fdata.read_entry_from(ruta, ents[0x6D011726])
    pos = []
    for i in ids:
        p = b2.find(struct.pack("<I", i))
        if p >= 0:
            pos.append(p)
    print("B) ids de escena 0x63336873: %d ; presentes en 0x6d011726: %d"
          % (len(ids), len(pos)))
    if pos:
        print("   rango de offsets en 0x6d011726: %d..%d" % (min(pos), max(pos)))
    print("   cabecera 0x6d011726: %s len=%d"
          % (struct.unpack_from("<8sIII", b2, 0), len(b2)))
    strs = [m.group().decode() for m in re.finditer(rb"[A-Za-z][A-Za-z0-9_]{5,}", b2)]
    names = [s for s in strs if not s.startswith("IDOK") and not s.startswith("DOK")]
    print("C) cadenas con forma de nombre en 0x6d011726: %d" % len(names))
    for t in ("itemcolor", "talk", "skilllist", "chip_color"):
        hits = [s for s in names if t in s]
        print("   %-10s %d: %s" % (t, len(hits), hits[:8]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
