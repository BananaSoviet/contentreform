#!/usr/bin/env python3
"""Sonda del atlas de iconos de item en 3.0.0 y su relacion con las 58 filas disco.

Lee todas las tablas texinfo con nombres item_* en 0x00011c54.fdata (y demas .fdata),
lista los item_NNNN presentes, cruza con #1097 (+16, +34 nameIndex, fila) y mira
que g1t antecede a cada tabla (dimensiones/codec).
Solo lectura. Uso: python probe_atlas.py <romfs>
"""
from __future__ import annotations
import json, os, re, struct, sys
from collections import defaultdict

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, KIT)
from pokopia import fdata
from pokopia.container import read_container, unpack_entry

TEXINFO = 0xF20DE437
G1T = 0xAFBEC60C


def parse_texinfo(blob):
    n = struct.unpack_from("<I", blob, 0)[0]
    if 4 + n * 104 != len(blob):
        return None
    out = []
    for i in range(n):
        rec = blob[4 + 104 * i: 4 + 104 * (i + 1)]
        nm = rec[:64].split(b"\0", 1)[0].decode("ascii", "replace")
        page = struct.unpack_from("<I", rec, 64)[0]
        uv = struct.unpack_from("<8f", rec, 68)
        out.append((nm, page, uv))
    return out


def main():
    romfs = sys.argv[1]
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items = g(1097)
    ords = g(537)
    ord_rows = {r for r in range(201) if ords[64+24*r:64+24*(r+1)] != bytes(24)}
    discs = [r for r in range(6000) if items[64+56*r+39] in ord_rows]

    atlases = []
    for ruta in fdata.find_fdata(romfs):
        rel = os.path.relpath(ruta, romfs)
        ent = list(fdata.iter_entries(ruta))
        for i, en in enumerate(ent):
            if en.type_ktid != TEXINFO:
                continue
            try:
                blob = fdata.read_entry_from(ruta, en)
            except Exception:
                continue
            rows = parse_texinfo(blob)
            if not rows:
                continue
            names = [r[0] for r in rows]
            nitems = sum(1 for n in names if re.fullmatch(r"item_\d{4}", n))
            if nitems:
                prev = ent[i - 1] if i > 0 else None
                info = {"fdata": rel, "texinfo_hash": "0x%08x" % en.name_hash,
                        "idx": i, "n": len(rows), "n_items": nitems,
                        "prev_hash": ("0x%08x" % prev.name_hash) if prev else None,
                        "prev_type": prev.type_name if prev else None,
                        "prev_idx": (i - 1) if prev else None}
                atlases.append((info, rows, ruta, prev))
    print("tablas texinfo con item_NNNN:", len(atlases))
    item_to_sprite = {}
    for info, rows, ruta, prev in atlases:
        ids = sorted(int(n[5:]) for n, _, _ in rows if re.fullmatch(r"item_\d{4}", n))
        print("%s %s idx %d n=%d items=%d rango=%s..%s prev=%s %s"
              % (info["fdata"], info["texinfo_hash"], info["idx"], info["n"],
                 info["n_items"], ids[0] if ids else None, ids[-1] if ids else None,
                 info["prev_hash"], info["prev_type"]))
        # info del g1t previo
        if prev is not None and prev.type_ktid == G1T:
            try:
                gb = fdata.read_entry_from(ruta, prev)
                # cabecera G1T: ver pokopia/g1t.py; sacar w/h/codec basicos
                print("   g1t prev:", prev.name_hash and "0x%08x" % prev.name_hash,
                      "usize", prev.uncompressed_size, "csize", prev.compressed_size)
            except Exception as ex:
                print("   g1t prev ilegible:", ex)
        for nm, page, uv in rows:
            m = re.fullmatch(r"item_(\d{4})", nm)
            if m:
                item_to_sprite.setdefault(int(m.group(1)), []).append(
                    {"tabla": info["texinfo_hash"], "page": page,
                     "uv": [round(x, 4) for x in uv], "fdata": info["fdata"]})
    print("item_NNNN distintos:", len(item_to_sprite))
    print("primeros:", sorted(item_to_sprite)[:20], "...", sorted(item_to_sprite)[-10:])

    # cruce con discos: +16 de cada disco y si existe item_<+16>
    print("\nDiscos: fila, ord, +16, sprite item_<+16>?")
    for r in discs:
        f = items[64+56*r:64+56*(r+1)]
        k16 = struct.unpack_from("<H", f, 16)[0]
        k32 = struct.unpack_from("<H", f, 32)[0]
        pre = "item_%04d" % k16
        hit = any(pre == nm for _, _, _ in [(x[0], 0, 0) for a in atlases for x in a[1]])
        print("fila %4d ord %2d +16=%4d item_%04d=%s +32=%4d" % (r, f[39], k16, k16, hit, k32))
    # guardar json
    with open(os.path.join("informes", "t_eac0e123", "evidencia", "atlas_items.json"), "w", encoding="utf-8") as fh:
        json.dump(item_to_sprite, fh, indent=0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
