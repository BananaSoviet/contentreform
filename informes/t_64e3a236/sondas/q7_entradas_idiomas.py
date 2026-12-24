#!/usr/bin/env python3
"""q7 (solo lectura): crecimiento 3.0.0 vs 2.0.1a (entradas del contenedor,
nombres por idioma), cobertura de los nombres del DLC en los 9 idiomas y
tablas nuevas de 3.0.0 (ids que no existian) con columna de grupo."""
from __future__ import annotations
import os, struct, sys
from collections import Counter
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry
ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = "C:/Proyectos/dev/" + "Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
LANGS = ("jp","en","fr","it","de","es","zh-TW","kr","zh-CN")
def u16(d,o): return struct.unpack_from("<H",d,o)[0]
def main():
    for rom, bn in ((ROM3, "3.0.0"), (ROM2, "2.0.1a")):
        registry.activate(bn)
        e = ktgl.read_index(os.path.join(rom, "LI_C0_R.IDX"))
        ne = sum(1 for x in e if x.raw_size > 0)
        print("%s: entradas=%d; con payload=%d; ultimas 5 no vacias: %s"
              % (bn, len(e), ne, [i for i, x in enumerate(e) if x.raw_size > 0][-5:]))
    # nombres por idioma y cobertura DLC
    registry.activate("3.0.0"); b = bases.by_name("3.0.0")
    ents3 = ktgl.read_index(os.path.join(ROM3, "LI_C0_R.IDX")); blob3 = ktgl.read_file(os.path.join(ROM3, "LD_C0_R.BIN"))
    g3 = lambda i: ktgl.unpack_entry(blob3, ents3[i], i)
    items = g3(b.item_table)
    grupos = [items[64+56*r+42] for r in range(b.item_count)]
    nis = {}
    for grp in (1, 9, 10, 11):
        nis[grp] = sorted({u16(items, 64+56*r+34) for r in range(b.item_count) if grupos[r] == grp})
    print("\nbase 3.0.0: tabla de nombres por idioma (id, slots, no_vacios, singulares DLC10/DLC11 con texto)")
    for li, lg in enumerate(LANGS):
        tid = b.text_names_start + li; sp = registry.get(tid, "3.0.0")
        raw = g3(tid); slots = raw[sp.pool_start:].split(b"\0")
        def tiene(ni, slot=0):
            k = 6*((ni+3)-4)+slot
            return bool(slots[k]) if 0 <= k < len(slots) else False
        c10 = sum(1 for ni in nis[10] if tiene(ni)); c11 = sum(1 for ni in nis[11] if tiene(ni))
        print("   %-5s #%-5d slots=%6d no_vacios=%5d | DLC10 %3d/%3d  DLC11 %3d/%3d"
              % (lg, tid, len(slots), sum(1 for s in slots if s), c10, len(nis[10]), c11, len(nis[11])))
    # tablas nuevas de 3.0.0: ids >= n_entradas(2.0.1a) con payload y su tamano
    e2 = ktgl.read_index(os.path.join(ROM2, "LI_C0_R.IDX"))
    n2 = len(e2)
    nuevas = [(i, e.raw_size) for i, e in enumerate(ents3) if i >= n2 and e.raw_size > 0]
    print("\nentradas de 3.0.0 con id >= %d (las que no existian en 2.0.1a): %d con payload; mayores: %s"
          % (n2, len(nuevas), sorted(nuevas, key=lambda x: -x[1])[:8]))
if __name__ == "__main__":
    main()
