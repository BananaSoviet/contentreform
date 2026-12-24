"""Estructura de 0x6d011726: registros y el que contiene la serie de 374 ids."""
import os
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
if KIT not in sys.path:
    sys.path.insert(0, KIT)
from pokopia import fdata, objdb

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")


def main():
    ruta = [r for r in fdata.find_fdata(ROMFS) if r.endswith("0x2943e4da.fdata")][0]
    ents = {e.name_hash: e for e in fdata.iter_entries(ruta)}
    b2 = fdata.read_entry_from(ruta, ents[0x6D011726])
    db = objdb.parse_blob(b2)
    print("0x6d011726: records=%d pairs=%d" % (db.count, db.pair_count))
    for r in db.records():
        mark = ""
        if r.offset <= 34660 < r.end + 4:
            mark = "  <-- contiene la serie de 374 ids"
        print("  off=%6d size=%6d id=0x%08x type=0x%08x pairs=%2d%s" % (r.offset, r.size, r.id, r.type_hash, r.n_pairs, mark))
        if mark:
            for p in r.pairs:
                vs = p.values
                print("     pair kind=%d hash=0x%08x n=%d vals[:6]=%s%s" % (
                    p.kind, p.hash, len(vs), [hex(v) for v in vs[:6]], " ..." if len(vs) > 6 else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
