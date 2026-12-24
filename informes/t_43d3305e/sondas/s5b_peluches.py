#!/usr/bin/env python3
"""Sonda 5b (solo lectura, 3.0.0): los peluches (objetos con 'peluche' en su descripcion ES).

Por fila r de #4910 (desc ES): texto r, id de inventario = fila de #1097 con nameIndex == r-3.
Nombre del objeto = slot 6*(text_id-4) de #4919 (docs/SPEC-NAMES.md §6.1).
Solo cifras salvo --mostrar (texto a terminal).
"""
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import tables
from pokopia.container import ktgl

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
MOSTRAR = "--mostrar" in sys.argv
DESC_ES, NAMES_ES, ITEMS = 4910, 4919, 1097


def payload(i):
    return ktgl.unpack_entry(bin_data, entries[i], i)


def main():
    desc_sp = tables.get(DESC_ES)
    desc_slots, _ = tables.parse_pool(desc_sp, payload(DESC_ES))
    name_sp = tables.get(NAMES_ES)
    name_slots, _ = tables.parse_pool(name_sp, payload(NAMES_ES))
    items = payload(ITEMS)
    n_items = struct.unpack_from("<I", items, 0)[0]
    stride = 56

    # fila de #1097 -> nameIndex (+34)
    idx2fila = {}
    for fi in range(n_items):
        ni = struct.unpack_from("<H", items, 64 + fi * stride + 34)[0]
        idx2fila.setdefault(ni, []).append(fi)

    filas = []
    for r, s in enumerate(desc_slots):
        if s and ("peluche" in s.decode("utf-8", "replace").lower()):
            text_id = r + 4
            k = 6 * (text_id - 4)
            nombre = name_slots[k].decode("utf-8", "replace") if k < len(name_slots) else ""
            items_fila = idx2fila.get(text_id - 3, [])
            filas.append((r, text_id, nombre, len(s), items_fila))
    print("filas de desc ES con 'peluche':", len(filas))
    for r, tid, nombre, ln, fil in filas:
        print("  desc r=%-4d text_id=%-4d len=%-4d filas#1097=%-8s %s"
              % (r, tid, ln, fil[:3],
                 (nombre + " | " + desc_slots[r].decode("utf-8", "replace")[:90]) if MOSTRAR else ""))

    # tamano de la tabla de nombres: nombres no vacios (slot singular) por fila
    n_sing = sum(1 for r in range(len(desc_slots))
                 if 6 * r < len(name_slots) and name_slots[6 * r])
    print("nombres singulares no vacios (#4919 slot 0 de cada fila):", n_sing)
    print("descs ES no vacias:", sum(1 for s in desc_slots if s), "de", len(desc_slots))


if __name__ == "__main__":
    main()
