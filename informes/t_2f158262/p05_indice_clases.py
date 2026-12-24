"""Que kscl hay en cada indice del array de 374 ids de 0x6d011726: nombres internos."""
import os
import re
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
if KIT not in sys.path:
    sys.path.insert(0, KIT)
from pokopia import fdata, objdb

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
TIPO = 0x63336873
IDX_ITEM = [0x3B6A4A42, 0x8E97A64D, 0xE38E17C7]
CLASES = [0x2D, 0x37, 0x4C, 0x5C, 0x61, 0x62, 0x65, 0x73, 0x8D, 0x99, 0xA2, 0xA9, 0xBA, 0xC3, 0xCB, 0xD8, 0xDD,
          0x10A, 0x110, 0x111, 0x12D, 0x165, 0x167, 0x168, 0x16D]


def main():
    ruta = [r for r in fdata.find_fdata(ROMFS) if r.endswith("0x2943e4da.fdata")][0]
    ents = list(fdata.iter_entries(ruta))
    by = {e.name_hash: e for e in ents}
    db = objdb.parse_blob(fdata.read_entry_from(ruta, by[0x208BE13A]))
    regs = [r for r in db.records() if r.type_hash == TIPO]
    kscl_de = {}
    for r in regs:
        p = next((p for p in r.pairs if p.hash == 0x15BE61AD), None)
        if p:
            kscl_de[r.id] = p.values[0]
    b2 = fdata.read_entry_from(ruta, by[0x6D011726])
    # localizar la serie de ids: el offset 34660 encontrado antes
    base = 34660
    # comprobar que los 374 u32 siguientes son ids de escena
    ids = [struct.unpack_from("<I", b2, base + 4 * k)[0] for k in range(374)]
    ok = sum(1 for v in ids if v in kscl_de)
    print("serie en %d: 374 u32, %d son ids de escena 0x63336873" % (base, ok))
    for k in sorted(set(CLASES) | {0, 1, 2}):
        ident = ids[k]
        print("  idx 0x%03x (%3d): id=0x%08x kscl=%s" % (k, k, ident, ("0x%08x" % kscl_de.get(ident)) if ident in kscl_de else "-"))
    for k, ident in enumerate(ids):
        if ident in IDX_ITEM:
            print("  itemcolor en idx 0x%03x (%d): id=0x%08x kscl=0x%08x" % (k, k, ident, kscl_de[ident]))
    # nombres internos de los kscl de indices de clase conocidos
    hashes = {}
    for k in sorted(set(CLASES)):
        ident = ids[k]
        h = kscl_de.get(ident)
        if h:
            hashes[h] = k
    print("kscl a inspeccionar: %d" % len(hashes))
    for r in [r for r in fdata.find_fdata(ROMFS)]:
        for e in fdata.iter_entries(r):
            if e.name_hash in hashes:
                blob = fdata.read_entry_from(r, e)
                ss = [m.group().decode("ascii", "replace") for m in re.finditer(rb"[ -~]{6,}", blob[:4000])]
                ss = [s for s in ss if "LCSK" in s or "prt_" in s or "Win_" in s or "screen" in s or "parts" in s or " " not in s]
                k = hashes[e.name_hash]
                print("  idx 0x%03x kscl 0x%08x %s len=%d: %s" % (k, e.name_hash, os.path.basename(r), len(blob), ss[:10]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
