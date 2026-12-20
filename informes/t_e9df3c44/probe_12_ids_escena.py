"""12 — Los ids de registro de las 3 escenas itemcolor en TODO el dump:
contenedor KTGL (12.897 payloads) y los 31 .fdata (85.189 entradas).

Solo lectura. Busca como u32 little endian:
  0x3b6a4a42, 0x8e97a64d, 0xe38e17c7  (ids de los 3 registros kidsobjdb
  tipo 0x63336873 que apuntan a los kscl itemcolor en la base 0x208be13a)

Uso: python probe_12_ids_escena.py <romfs>
"""
import os
import struct
import sys

from probe_util import Contenedor
from pokopia import fdata

IDS = {0x3B6A4A42: "0200_prt_itemcolor_base (es) 0x63fbda46",
       0x8E97A64D: "Win_0200_prt_itemcolor_base 0xbaa3f21b",
       0xE38E17C7: "0200_prt_itemcolor_base 0xd0dd82e1"}


def main(romfs):
    c = Contenedor(romfs)
    print("A) contenedor: %d entradas" % len(c.entries))
    for k, v in IDS.items():
        pat = struct.pack("<I", k)
        n = 0
        where = []
        for i, e in enumerate(c.entries):
            if e.raw_size <= 0:
                continue
            b = c.blob(i)
            p = b.find(pat)
            if p >= 0:
                n += 1
                if len(where) < 5:
                    where.append((i, p))
        print("   0x%08x (%s): %d entradas %s" % (k, v, n, where))
    print("B) .fdata: 31 ficheros")
    total = 0
    hits = {k: [] for k in IDS}
    for ruta in fdata.find_fdata(romfs):
        base = os.path.basename(os.path.dirname(ruta)) + "/" + os.path.basename(ruta)
        for ent in fdata.iter_entries(ruta):
            total += 1
            blob = fdata.read_entry_from(ruta, ent)
            for k in IDS:
                p = blob.find(struct.pack("<I", k))
                if p >= 0 and len(hits[k]) < 20:
                    hits[k].append((base, "0x%08x" % ent.name_hash,
                                    ent.type_name, p))
    print("   entradas recorridas: %d" % total)
    for k, v in IDS.items():
        print("   0x%08x (%s): %d acierto(s)" % (k, v, len(hits[k])))
        for h in hits[k][:10]:
            print("      %s %s tipo=%s offset=%d" % h)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
