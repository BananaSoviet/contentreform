#!/usr/bin/env python3
"""Sonda 2 (solo lectura): localiza la tabla de zonas en 3.0.0 por contenido exacto de fila
y lista las familias de textpool de 501 filas (habitats).

Imprime ids, filas, longitudes y digests; con --mostrar, texto (solo terminal).
"""
import hashlib
import os
import sys
from collections import defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
MOSTRAR = "--mostrar" in sys.argv

ZONAS = ["Cuenca Coralina", "Isla Ensueño", "Pradera Paleta", "Estepa Estéril",
         "Bahía Borrasca", "Riscos Rocosos", "Islas Aisladas", "Isla Nube"]
OBJECT = [z.encode("utf-8") for z in ZONAS]


def main():
    hits = defaultdict(list)     # target -> [(tabla, fila, count)]
    familias = defaultdict(list)  # count -> [(id, nonempty)]
    muestras = {}
    for i, e in enumerate(entries):
        if e.raw_size == 0 or e.raw_size > 4_000_000:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        tp = textpool.es_tabla(blob, i)
        if tp is None:
            continue
        slots = tp.slots(blob)
        ne = sum(1 for s in slots if s)
        if 400 <= tp.count <= 900:
            familias[tp.count].append((i, ne))
            if i not in muestras:
                for r, s in enumerate(slots):
                    if s:
                        muestras[i] = (r, s)
                        break
        if ne and ne < 200:
            for r, s in enumerate(slots):
                if s in OBJECT:
                    hits[ZONAS[OBJECT.index(s)]].append((i, r, tp.count))
    print("== familias 400..900 filas ==")
    for c in sorted(familias):
        print(" count=%d n=%d ids=%s" % (c, len(familias[c]), familias[c]))
    print("== hits de nombres de zona ==")
    for z in ZONAS:
        print(" ", z, "->", hits.get(z, [])[:8])
    print("== muestra (len, sha, texto con --mostrar) ==")
    for c in sorted(familias):
        ids = [x[0] for x in familias[c]]
        for i in sorted(ids):
            if i in muestras and (i in (ids[0], ids[4], ids[8], ids[9], ids[13], ids[17])):
                r, s = muestras[i]
                print(" #%d count=%d first= r%d len=%d sha=%s %s" % (
                    i, c, r, len(s), hashlib.sha256(s).hexdigest()[:12],
                    repr(s[:60]) if MOSTRAR else ""))


if __name__ == "__main__":
    main()
