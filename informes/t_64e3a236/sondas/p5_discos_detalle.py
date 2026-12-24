#!/usr/bin/env python3
"""Sonda 5 (solo lectura, 3.0.0): los discos del DLC 1 con todo su rastro.

Lista los 58 discos con su grupo de contenido (+42 de #1097), y para el DLC 1
(grupo 10) detalla: nombre ES/EN, fila y nameIndex, ordinal en #537 (fila y
tripletas), filas #23 (cue_id u32, dur u16, loop u16, flags u16), presencia del
cue en el srst 0x272c6efb, celdas de #69 (grupo y posicion) y sets de #1227.
Lee la copia del dump de Recompia, nunca escribe.
"""
from __future__ import annotations

import os
import struct
import sys

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402
from pokopia import srst  # noqa: E402
from tools.mixtapes.inventario import cargar  # noqa: E402

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")


def main():
    inv = cargar(ROMFS)
    ents = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)  # noqa: E731
    items = g(1097)
    t537 = g(537)
    t23 = g(23)
    t69 = g(69)
    t1227 = g(1227)

    # srst: todos los .file del directorio data/ de KIDS_PLATFORM_OUNCE que
    # parseen como srst; se indexa sound_id -> (fichero, n de pista)
    data_dir = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "data")
    srst_idx = {}
    for fn in sorted(os.listdir(data_dir)):
        try:
            serst, _ = srst.read(os.path.join(data_dir, fn))
        except Exception:  # noqa: BLE001
            continue
        print("srst %s: %d pistas" % (fn, len(serst.tracks)))
        for k, t in enumerate(serst.tracks, 1):
            srst_idx[t.sound_id] = (fn, k)
    srst_ids = set(srst_idx)

    # #69: celdas con item de disco
    c69 = {}
    for r in range(512):
        it, a, b, c, d, e, grp = struct.unpack_from("<HHHHBBH", t69, 64 + 12 * r)
        if it:
            c69.setdefault(it, []).append((r, grp, a, b, c, d, e))
    # #1227: sets con 1 item peso 10000
    sets1227 = {}
    for r in range(5500):
        o = 64 + 28 * r
        cnt = struct.unpack_from("<4B", t1227, o)
        wt = struct.unpack_from("<4H", t1227, o + 4)
        its = struct.unpack_from("<4H", t1227, o + 12)
        flags = struct.unpack_from("<H", t1227, o + 20)[0]
        for k in range(4):
            if its[k]:
                sets1227.setdefault(its[k], []).append((r, k, wt[k], flags, cnt))

    por_grupo = {}
    filas = []
    for d in inv.discos:
        f = items[64 + 56 * d.row:64 + 56 * (d.row + 1)]
        grp = f[42]
        por_grupo[grp] = por_grupo.get(grp, 0) + 1
        filas.append((d, grp, f))
    print("discos:", len(inv.discos), "por grupo +42:", dict(sorted(por_grupo.items())))

    for grp in (10, 11, 1):
        sel = [(d, f) for d, gv, f in filas if gv == grp]
        print("\n=== GRUPO %d: %d discos ===" % (grp, len(sel)))
        for d, f in sorted(sel, key=lambda x: x[0].row):
            ni = struct.unpack_from("<H", f, 34)[0]
            o = 64 + 24 * d.ordinal
            tri = struct.unpack_from("<9H", t537, o)
            cola = struct.unpack_from("<3H", t537, o + 18)
            print("fila %4d ni %4d ord %2d +45=%d +46=%2d +47=%d +38=%5d +26=%6d  ES=%r EN=%r"
                  % (d.row, ni, d.ordinal, f[45], f[46], f[47], struct.unpack_from("<H", f, 38)[0],
                     struct.unpack_from("<H", f, 26)[0], d.nombre_es, d.nombre_en))
            print("    #537 r%d trip=%s cola=%s" % (d.ordinal, tri, cola))
            for cr in d.cue_rows:
                cid, dur, loop, flags = struct.unpack_from("<IHHI", t23, 64 + 12 * cr)
                print("    #23 r%-4d cue 0x%08X(%u) dur %3d loop %d flags 0x%04X srst=%s"
                      % (cr, cid, cid, dur, loop, flags, ("%s#%d" % srst_idx[cid]) if cid in srst_ids else "NO"))
            celdas = c69.get(d.row, [])
            print("    #69 celdas: %s" % ([(r, "0x%04X" % gr, a, b, c, dd, ee) for r, gr, a, b, c, dd, ee in celdas],))
            st = sets1227.get(d.row, [])
            print("    #1227 sets: %s  estatico=%s" % ([(r, k, w, fl) for r, k, w, fl, _ in st][:8], d.estatico))
            if d.desc_es:
                print("    Detalle: %r" % d.desc_es)


if __name__ == "__main__":
    main()
