#!/usr/bin/env python3
"""Sonda 2 (solo lectura): el byte +42 de #1097 (grupos 0/1/9/10/11) y su reparto.

Compara 3.0.0 (#1097, 56 B) con 2.0.1a (#983, 68 B) si hay copia local del dump
2.0.1a en build/dump-2.0.1a/romfs. Lista recuentos por grupo (filas, con nombre
ES), y muestra nombres de cada grupo con --muestra N. Con --csv escribe la tabla
fila/grupo/nameIndex/texto a evidencia (fuera del repo de docs).
"""
from __future__ import annotations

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
ROMFS_VIEJO = os.path.join(KIT, "build", "dump-2.0.1a", "romfs")
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def cargar(romfs, base_name):
    registry.activate(base_name)
    b = bases.by_name(base_name)
    ents = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)  # noqa: E731
    items = g(b.item_table)
    sp = registry.get(b.text_names_start + LANGS.index("es"), base_name)
    slots = g(b.text_names_start + LANGS.index("es"))[sp.pool_start:].split(b"\0")
    desc = textpool.parse(b.text_desc_start + LANGS.index("es"), g(b.text_desc_start + LANGS.index("es")))
    dslots = desc.slots(g(b.text_desc_start + LANGS.index("es")))
    return b, items, slots, dslots


def nombre(slots, ni, slot=0):
    k = 6 * ((ni + 3) - 4) + slot
    if k < 0 or k >= len(slots):
        return None
    return slots[k].decode("utf-8", "replace")


def filas(b, items):
    out = []
    for r in range(b.item_count):
        f = items[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        out.append((r, bytes(f)))
    return out


def main():
    muestra = 0
    if "--muestra" in sys.argv:
        muestra = int(sys.argv[sys.argv.index("--muestra") + 1])
    solo_grupo = None
    if "--grupo" in sys.argv:
        solo_grupo = int(sys.argv[sys.argv.index("--grupo") + 1])
    csv = None
    if "--csv" in sys.argv:
        csv = sys.argv[sys.argv.index("--csv") + 1]

    for romfs, bn in ((ROMFS, "3.0.0"), (ROMFS_VIEJO, "2.0.1a")):
        if not os.path.isdir(romfs):
            print("== %s: no hay dump en %s" % (bn, romfs))
            continue
        b, items, slots, dslots = cargar(romfs, bn)
        rs = filas(b, items)
        print("== base %s tabla #%d stride %d count %d" % (bn, b.item_table, b.item_stride, b.item_count))
        grp = Counter()
        named = Counter()
        descs = Counter()
        for r, f in rs:
            gv = f[42]
            grp[gv] += 1
            ni = u16(f, 34)
            if ni and nombre(slots, ni):
                named[gv] += 1
            if ni < len(dslots) and dslots[ni]:
                descs[gv] += 1
        print("   grupos +42 (todas): %s" % dict(sorted(grp.items())))
        print("   grupos +42 (con nombre ES): %s" % dict(sorted(named.items())))
        print("   grupos +42 (con desc ES): %s" % dict(sorted(descs.items())))
        for gv in sorted(grp):
            if gv in (0,):
                continue
            fila_g = [(r, f) for r, f in rs if f[42] == gv]
            con_n = [(r, f) for r, f in fila_g if u16(f, 34) and nombre(slots, u16(f, 34))]
            print("   grupo %2d: filas %4d%+4d  con nombre %4d  primer/ultima fila %s..%s  nameIndex min/max %s/%s"
                  % (gv, len(fila_g), grp[gv], len(con_n),
                     fila_g[0][0] if fila_g else '-', fila_g[-1][0] if fila_g else '-',
                     min((u16(f, 34) for _, f in con_n), default=None),
                     max((u16(f, 34) for _, f in con_n), default=None)))
        if solo_grupo is not None:
            sel = [(r, f) for r, f in rs if f[42] == solo_grupo]
            print("   -- grupo %d: %d filas; primeras 10 filas y su nameIndex/+46/+45/+47/+08:" % (solo_grupo, len(sel)))
            for r, f in sel[:10]:
                ni = u16(f, 34)
                print("      fila %4d ni %4d +8=%3d +45=%d +46=%2d +47=%d +53=%d +54=%d %r"
                      % (r, ni, f[8], f[45], f[46], f[47], f[53], f[54], nombre(slots, ni) if ni else None))
        if muestra:
            for gv in sorted(grp):
                if gv in (0,):
                    continue
                fila_g = [(r, f) for r, f in rs if f[42] == gv and u16(f, 34) and nombre(slots, u16(f, 34))]
                print("   -- grupo %d muestra de %d con nombre:" % (gv, len(fila_g)))
                for r, f in fila_g[:muestra]:
                    ni = u16(f, 34)
                    print("      %4d ni %4d %-34r  desc=%r" % (r, ni, nombre(slots, ni),
                                                               (dslots[ni].decode("utf-8", "replace")[:60]
                                                                if ni < len(dslots) and dslots[ni] else None)))
        if csv:
            import csv as _csv
            with open(csv, "w", encoding="utf-8", newline="") as fh:
                w = _csv.writer(fh)
                w.writerow(["fila", "grupo42", "nameIndex", "nombre_es", "plural_es", "desc_es"])
                for r, f in rs:
                    ni = u16(f, 34)
                    w.writerow([r, f[42], ni, nombre(slots, ni) or "",
                                nombre(slots, ni, 2) or "",
                                (dslots[ni].decode("utf-8", "replace") if ni < len(dslots) and dslots[ni] else "")])
            print("   csv:", csv)


if __name__ == "__main__":
    main()
