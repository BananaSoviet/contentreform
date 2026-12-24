#!/usr/bin/env python3
"""Sonda 5 (solo lectura, 3.0.0): donde aparece el DLC 1 en los datos.

Busca agujas UTF-8 (nombres de zona, peluches) en TODAS las tablas del contenedor:
cuenta tablas e filas que las contienen. Solo ids, filas y recuentos: nunca el texto.
"""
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

AGUJAS = {
    "cuenca": "Cuenca Coralina".encode(),
    "isla_ensueno": "Isla Ensueño".encode(),
    "starmie": "Starmie".encode(),
    "peluche": "peluche".encode(),
    "peluche_M": "Peluche".encode(),
}


def main():
    por_aguja = defaultdict(list)
    for i, e in enumerate(entries):
        if e.raw_size == 0 or e.raw_size > 4_000_000:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        tp = textpool.es_tabla(blob, i)
        if tp is not None:
            slots = tp.slots(blob)
            for k, needle in AGUJAS.items():
                filas = [r for r, s in enumerate(slots) if s and needle in s]
                if filas:
                    por_aguja[k].append((i, "tp", len(filas), filas[:8]))
        else:
            for k, needle in AGUJAS.items():
                n = blob.count(needle)
                if n:
                    por_aguja[k].append((i, "bin", n, []))
    for k in AGUJAS:
        v = por_aguja.get(k, [])
        print("==", k, "tablas=", len(v))
        for row in v[:20]:
            print("   ", row)
        if len(v) > 20:
            print("    ... y %d tablas mas" % (len(v) - 20))


if __name__ == "__main__":
    main()
