#!/usr/bin/env python3
"""Sonda 8 (solo lectura, 3.0.0): censo de las filas del grupo 10 (DLC 1) de #1097.

Imprime un resumen (recuentos, nameIndex distintos, columnas medidas) y la lista
completa de filas con: fila, nameIndex, nombre ES, plural ES (slot 2), +8 u32,
+12 u16, +38 u8, +39 u8, +45 u8, +46 u8, +47 u8, +54 u16 y si tiene descripcion.
Con --solo-cuenta resume. Con --csv RUTA escribe la tabla.
"""
from __future__ import annotations

import csv
import os
import struct
import sys
from collections import Counter

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia import bases  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
BASE = "2.0.1a" if "2.0.1a" in ROMFS else "3.0.0"


def cargar(romfs, base):
    registry.activate(base)
    b = bases.by_name(base)
    ents = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)  # noqa: E731
    items = g(b.item_table)
    ci = b.text_names_start + 5  # es
    spec = registry.get(ci, base)
    slots = g(ci)[spec.pool_start:].split(b"\0")
    cd = b.text_desc_start + 5
    dslots = textpool.parse(cd, g(cd)).slots(g(cd))
    return b, items, slots, dslots


def main():
    b, items, slots, dslots = cargar(ROMFS, BASE)
    stride = b.item_stride
    count = b.item_count
    # nameIndex: +34 u16 (medido en 3.0.0; equivalente en 2.0.1a)

    def nom(ni, slot=0):
        k = 6 * ((ni + 3) - 4) + slot
        return slots[k].decode("utf-8", "replace") if 0 <= k < len(slots) else ""

    filas = []
    for r in range(count):
        f = items[64 + stride * r:64 + stride * (r + 1)]
        if f[42] != 10:
            continue
        ni = struct.unpack_from("<H", f, 34)[0]
        filas.append(dict(
            fila=r, ni=ni, nombre=nom(ni, 0), plural=nom(ni, 2),
            c8=struct.unpack_from("<I", f, 8)[0], c12=struct.unpack_from("<H", f, 12)[0],
            c38=f[38], c39=f[39], c45=f[45], c46=f[46], c47=f[47],
            c54=struct.unpack_from("<H", f, 54)[0] if stride > 54 else 0,
            desc=(dslots[ni].decode("utf-8", "replace")[:200] if ni < len(dslots) else ""),
        ))
    print("base %s: filas grupo 10 = %d" % (BASE, len(filas)))
    print("con nombre ES: %d; con plural: %d; con desc: %d; nameIndex distintos: %d"
          % (sum(1 for x in filas if x["nombre"]), sum(1 for x in filas if x["plural"]),
             sum(1 for x in filas if x["desc"]), len({x["ni"] for x in filas})))
    for col in ("c8", "c12", "c38", "c39", "c45", "c46", "c47", "c54"):
        if col == "c12":
            c = Counter(x[col] for x in filas if x[col])
            print("  %s (u16, !=0): %d valores distintos, top %s" % (col, len(c), c.most_common(12)))
        else:
            c = Counter(x[col] for x in filas)
            print("  %s: %s" % (col, dict(sorted(c.items()))))
    rep = Counter(x["ni"] for x in filas)
    print("  nameIndex repetidos (mismo nombre en varias filas): %d; top %s"
          % (sum(1 for v in rep.values() if v > 1), rep.most_common(10)))
    sin = [x for x in filas if not x["nombre"]]
    print("  filas sin nombre ES (%d): filas %s  ni %s" % (len(sin), [x["fila"] for x in sin][:40],
                                                           sorted({x["ni"] for x in sin})))
    # prefijos del nombre
    pre = Counter(x["nombre"].split(" ")[0] for x in filas if x["nombre"])
    print("  primera palabra del nombre (top 15): %s" % pre.most_common(15))
    for p in ('kit', 'bloque', 'papel', 'set', 'CD', 'semilla'):
        sel = [x for x in filas if x["nombre"].startswith(p + " ") or x["nombre"].startswith(p + " \"")]
        print("  prefijo %-8r: %d" % (p, len(sel)))
    if "--csv" in sys.argv:
        ruta = sys.argv[sys.argv.index("--csv") + 1]
        with open(ruta, "w", newline="", encoding="utf-8") as fo:
            w = csv.DictWriter(fo, fieldnames=list(filas[0]))
            w.writeheader()
            w.writerows(filas)
        print("csv ->", ruta)
    if "--solo-cuenta" not in sys.argv:
        for x in filas:
            print("f%-5d ni%-5d +8=%-5d +12=%-5d +38=%-3d +39=%-3d +45=%-2d +46=%-2d +47=%-2d +54=%-4d %-38r %s"
                  % (x["fila"], x["ni"], x["c8"], x["c12"], x["c38"], x["c39"], x["c45"], x["c46"], x["c47"],
                     x["c54"], x["nombre"], "desc" if x["desc"] else ""))


if __name__ == "__main__":
    main()
