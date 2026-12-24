"""Sonda de datos: catalogo de escenas 0x208be13a y base UI 0x6d011726.

Solo lectura del dump. Busca la clase u16 de la pantalla itemcolor en el
registro de escenas y su relacion con el orden/indice de los 374 registros.
"""
import collections
import os
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from pokopia import fdata, objdb
from pokopia.catalog import kt_hash

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
TIPO = 0x63336873
IDX_ITEM = [0x3B6A4A42, 0x8E97A64D, 0xE38E17C7]


def main():
    ruta = [r for r in fdata.find_fdata(ROMFS) if r.endswith("0x2943e4da.fdata")][0]
    ents = {e.name_hash: e for e in fdata.iter_entries(ruta)}
    b1 = fdata.read_entry_from(ruta, ents[0x208BE13A])
    db = objdb.parse_blob(b1)
    regs = list(db.records_of(TIPO))
    print("A) 0x208be13a: %d registros tipo 0x63336873 (en orden de fichero)" % len(regs))
    for r in regs:
        if r.id in IDX_ITEM:
            print("   idx=%3d id=0x%08x off=%d pairs=%d" % (regs.index(r), r.id, r.offset, len(r.pairs)))
            for p in r.pairs:
                print("      kind=%d hash=0x%08x vals=%s" % (p.kind, p.hash, [hex(v) for v in p.values]))
    # variacion de cada par a lo largo de los 374
    por_hash = collections.defaultdict(collections.Counter)
    for r in regs:
        for p in r.pairs:
            por_hash[p.hash][tuple(p.values)] += 1
    print("B) pares y valores distintos en los 374:")
    for h, c in sorted(por_hash.items()):
        vals = list(c.items())
        if len(vals) <= 4:
            print("   par 0x%08x distintos=%d %s" % (h, len(vals), [(k, n) for k, n in vals]))
        else:
            print("   par 0x%08x distintos=%d (ej %s)" % (h, len(vals), [hex(v) for v in vals[0][0]]))
    print("C) kt_hash de nombres candidatos:")
    for n in ("0200_prt_itemcolor_base", "Win_0200_prt_itemcolor_base", "itemcolor_base",
              "0200_prt_itemcolor_base.kscl", "itemcolor"):
        print("   %-32s 0x%08x" % (n, kt_hash(n)))
    # base UI 0x6d011726: estructura
    b2 = fdata.read_entry_from(ruta, ents[0x6D011726])
    print("D) 0x6d011726 len=%d cabecera=%s" % (len(b2), struct.unpack_from("<8sIII", b2, 0)))
    for ident in IDX_ITEM:
        p = b2.find(struct.pack("<I", ident))
        print("   id 0x%08x en offset=%s" % (ident, p))
    # el array de ids: posiciones consecutivas
    pos = None
    for ident in IDX_ITEM:
        p = b2.find(struct.pack("<I", ident))
        if p >= 0:
            pos = p
            break
    # encontrar arranque de la serie: retroceder mientras los u32 parezcan ids presentes en regs
    ids_set = {r.id for r in regs}
    i = pos
    while i >= 4 and struct.unpack_from("<I", b2, i - 4)[0] in ids_set:
        i -= 4
    print("   arranque de la serie de ids en u32: offset=%d (en el medio hay %d ids antes del de itemcolor)" % (i, (pos - i) // 4))
    # volcado de indices clave
    nombres = {}
    # mapear id->kscl hash
    for r in regs:
        p = next((p for p in r.pairs if p.hash == 0x15BE61AD), None)
        if p:
            nombres[r.id] = p.values[0]
    for k in range(0, 380):
        off = i + 4 * k
        if off + 4 > len(b2):
            break
        v = struct.unpack_from("<I", b2, off)[0]
        if k in (0, 1, 2, 0x2D, 0x62, 0x65, 0x73, 0x8D, 0xA2, 0xA9, 0xBA, 0xC3, 0xCB, 0xD8, 0xDD, 0x10A, 0x110, 0x111, 0x12D, 0x165, 0x16D) or v in IDX_ITEM:
            print("   idx=%3d (0x%03x) id=0x%08x  kscl=%s" % (k, k, v, ("0x%08x" % nombres[v]) if v in nombres else "-"))
    print("   total u32 desde arranque: %d" % ((len(b2) - i) // 4))


if __name__ == "__main__":
    main()
