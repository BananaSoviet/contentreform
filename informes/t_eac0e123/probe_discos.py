#!/usr/bin/env python3
"""Sonda de inventario de discos de 3.0.0 (solo lectura del dump).

Lee el contenedor (LI_C0_R.IDX / LD_C0_R.BIN) y las tablas:
  #1097 items (6000 x 56), #537 ordinales (201 x 24), #23 cues (1001 x 12),
  #4914..#4922 nombres (9 idiomas), #4905..#4913 descripciones (9 idiomas).
Imprime una fila por disco: fila #1097, ordinal, filas #23, cues, duracion,
nameIndex, id de texto, nombre ES, descripcion ES y los campos de la ficha.
Uso: python probe_discos.py <romfs> [--json out.json]
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KIT)

from pokopia import bases  # noqa: E402
from pokopia.container import read_container, unpack_entry  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
ITEMS, ORDS, CUES = 1097, 537, 23
NAMES0, DESC0 = 4914, 4905


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("romfs")
    ap.add_argument("--json", default="")
    args = ap.parse_args()
    romfs = args.romfs
    base = bases.detect_romfs(romfs)
    if base is None:
        raise SystemExit("romfs no reconocido como base conocida: %s" % romfs)
    print("base:", base.name)
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"),
                          os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)  # noqa: E731
    items = g(ITEMS)
    ords = g(ORDS)
    cues = g(CUES)
    print("#1097 len=%d count=%d ver=%d stride=%d" % (len(items), u32(items, 0), u32(items, 4), 56))
    print("#537  len=%d count=%d ver=%d stride=%d" % (len(ords), u32(ords, 0), u32(ords, 4), 24))
    print("#23   len=%d count=%d ver=%d stride=%d" % (len(cues), u32(cues, 0), u32(cues, 4), 12))

    # nombres ES y EN: slots de 6; descripciones: fila = nameIndex
    n_es = g(NAMES0 + LANGS.index("es"))
    n_en = g(NAMES0 + LANGS.index("en"))
    d_es = g(DESC0 + LANGS.index("es"))
    d_en = g(DESC0 + LANGS.index("en"))
    sp_es = registry.get(NAMES0 + LANGS.index("es"), base.name)
    sp_en = registry.get(NAMES0 + LANGS.index("en"), base.name)
    slots_es = n_es[sp_es.pool_start:].split(b"\0")
    slots_en = n_en[sp_en.pool_start:].split(b"\0")
    tp_es = textpool.parse(DESC0 + LANGS.index("es"), d_es)
    sl_es = tp_es.slots(d_es)
    tp_en = textpool.parse(DESC0 + LANGS.index("en"), d_en)
    sl_en = tp_en.slots(d_en)

    def nombre(slots, ni):
        r = ni + 3
        k = 6 * (r - 4)
        if k < 0 or k >= len(slots):
            return None
        return slots[k].decode("utf-8", "replace")

    def desc(sl, ni):
        if ni < 0 or ni >= len(sl):
            return None
        return sl[ni].decode("utf-8", "replace")

    # filas de #537 no nulas
    ord_rows = {}
    for r in range(201):
        f = ords[64 + 24 * r:64 + 24 * (r + 1)]
        if f != bytes(24):
            ord_rows[r] = f
    print("#537 filas no nulas:", len(ord_rows), "->", sorted(ord_rows))

    # filas de #1097 cuyo +39 (u8) es ordinal con fila en #537
    discs = []
    for r in range(6000):
        f = items[64 + 56 * r:64 + 56 * (r + 1)]
        o = f[39]
        if o in ord_rows:
            discs.append((r, bytes(f)))
    print("#1097 filas con +39 -> #537 no nula:", len(discs))

    # ¿hay discos con ordinal 0 u otro criterio? enumerar +20=48
    cls48 = [r for r in range(6000) if u32(items, 64 + 56 * r + 20) == 48]
    print("#1097 filas con +20=48:", len(cls48))
    print("interseccion con +39->537:", len(set(r for r, _ in discs) & set(cls48)))

    out = []
    for r, f in discs:
        ordv = f[39]
        fr = ord_rows[ordv]
        trip = struct.unpack("<12H", fr)
        cue_rows = sorted({x for x in trip[:9] if x})
        tail = trip[9:]
        cue_info = []
        for cr in cue_rows:
            c = cues[64 + 12 * cr:64 + 12 * (cr + 1)]
            cid, dur, loop, flags = struct.unpack("<IHHI", c)
            cue_info.append({"row": cr, "cue_id": "0x%08X" % cid, "dur_s": dur,
                             "loop_s": loop, "flags": "0x%X" % flags})
        ni = u16(f, 34)
        ref_a = u16(f, 12)
        item = {
            "row": r, "ordinal": ordv, "ord_triplets": list(trip),
            "cue_rows": cue_rows, "cues": cue_info, "tail": list(tail),
            "nameIndex": ni, "text_id": ni + 3, "ref_a": ref_a,
            "u16_16": u16(f, 16), "u32_20": u32(f, 20), "u16_32": u16(f, 32),
            "u16_38": u16(f, 38),
            "u8_42": f[42], "u8_43": f[43],
            "u8_44": f[44], "u8_45": f[45], "u8_46": f[46], "u8_47": f[47],
            "u32_48": u32(f, 48), "u8_52": f[52], "u8_53": f[53],
            "u8_54": f[54], "u8_55": f[55],
            "nombre_es": nombre(slots_es, ni), "nombre_en": nombre(slots_en, ni),
            "desc_es": desc(sl_es, ni), "desc_en": desc(sl_en, ni),
            "fila_hex": f.hex(),
        }
        out.append(item)

    for it in out:
        print("fila %4d ord %3d cues %-16s ni %4d txt %4d %-28r %r"
              % (it["row"], it["ordinal"], ",".join(map(str, it["cue_rows"])),
                 it["nameIndex"], it["text_id"], it["nombre_es"], it["desc_es"]))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print("json:", args.json)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
