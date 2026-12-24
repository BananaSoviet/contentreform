#!/usr/bin/env python3
"""q12 (solo lectura, 3.0.0): el «cesped nuevo» del DLC 1 en el suelo y en el texto.

Mide, para las filas candidatas del DLC 1 (grupo 10) del terreno/vegetacion marina:
  A) ficha de cada fila: nombre ES, +38, +8, +12 (id de bloque), +26, descripcion ES.
  B) si los STGDAT de los DOS saves 3.0.0 usan esos +12 (terreno marino 500, 514,
     527, 529, 503, 504, 200-202, 430-431 y todos los bloques de filas g10):
     cuenta celdas por id de bloque (11 bits bajos) en cada STGDAT (solo los que
     tienen version 0x0300018b, la geometria medida en pokopia/save/mapgrid.py).
  C) control: bloques de grupo 1 con nombre de cesped usados en los mismos ficheros.

No escribe nada en el dump ni en el save. Solo lectura.
"""
from __future__ import annotations
import os, struct, sys, zlib
from collections import Counter
import numpy as np

KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import ktgl
from pokopia.tables import registry, textpool

ROM = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
SAVES = [
    "C:/Games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341",
    "C:/Games/switch2/Recompia-0.25.5/save/account/7e1dc468cceac8f4cddfc8811ec5020e",
]
CHUNK_MAP = 0x58571B
GRID = 0x23FFEDC
CHUNK_CELLS = 0x20000
CELL = 3
VER_LEIBLE = 0x0300018B

# +12 (id de bloque) de las filas g10 candidatas: terreno/agua/arrecife
MARINOS = {
    500: "hierba alta marina / estrato de algas",
    514: "tierra musgosa marina",
    527: "hierbajos marinos",
    529: "musgo marino",
    503: "algas frondosas",
    504: "hiedra acuatica",
    200: "coral pequeno",
    201: "corales coloridos",
    202: "coral vertical",
    430: "bloque arrecife de coral",
    431: "bloque corales coloridos",
}
FILAS_CAND = [499, 500, 505, 506, 545, 547, 698, 440, 441, 442, 834, 835]
# +12 de las filas base (grupo 1) cuyo nombre es de cesped (control, de A2)
CESPED_BASE = {3: "cesped de prado", 161: "cesped de costa", 163: "cesped de montana",
               165: "cesped celestial", 81: "cesped de prado seco", 407: "suelo de cesped"}
TODOS = dict(MARINOS)
TODOS.update(CESPED_BASE)


def u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def cargar():
    registry.activate("3.0.0")
    b = bases.by_name("3.0.0")
    ents = ktgl.read_index(os.path.join(ROM, "LI_C0_R.IDX"))
    blob = ktgl.read_file(os.path.join(ROM, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
    items = g(b.item_table)
    sp = registry.get(4919, "3.0.0")
    nslots = g(4919)[sp.pool_start:].split(b"\0")
    dslots = textpool.parse(4910, g(4910)).slots(g(4910))
    return b, items, nslots, dslots


def nombre(nslots, ni, slot=0):
    k = 6 * ((ni + 3) - 4) + slot
    return nslots[k].decode("utf-8", "replace") if 0 <= k < len(nslots) else ""


def main():
    b, items, nslots, dslots = cargar()
    print("== q12 cesped/terreno marino g10: descripciones ES y uso en STGDAT (solo lectura) ==")
    print("romfs:", ROM, " item_table #%d count=%d stride=%d" % (b.item_table, b.item_count, b.item_stride))

    # catalogo bloque (+12) -> lista de filas
    bid_rows = {}
    for r in range(b.item_count):
        f = items[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        bid = u16(f, 12)
        if 1 <= bid <= 2046:
            bid_rows.setdefault(bid, []).append((r, f[42], u16(f, 34)))

    def desc(ni):
        return dslots[ni].decode("utf-8", "replace") if ni < len(dslots) and dslots[ni] else ""

    print("\n-- A) fichas ES de las filas candidatas (grupo 10)")
    for r in FILAS_CAND:
        f = items[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        ni = u16(f, 34)
        print("fila %4d grp %2d +8=%-4d +12=%-4d +26=%-5d +38=%-2d ni=%-4d %r" %
              (r, f[42], u16(f, 8), u16(f, 12), u16(f, 26), f[38], ni, nombre(nslots, ni)))
        print("      desc ES: %r" % desc(ni))
    print("\n-- A2) control base (grupo 1): filas cuyo nombre contiene 'cesped'")
    for r in range(b.item_count):
        f = items[64 + b.item_stride * r:64 + b.item_stride * (r + 1)]
        if f[42] != 1:
            continue
        nm = nombre(nslots, u16(f, 34))
        if "césped" in nm.lower() or "cesped" in nm.lower():
            print("fila %4d grp %2d +12=%-4d +38=%-2d %r | desc ES: %r"
                  % (r, f[42], u16(f, 12), f[38], nm, desc(u16(f, 34))[:120]))

    print("\n-- A3) bloques con id marino en el catalogo +12 (todas las filas que los llevan)")
    for bid in sorted(MARINOS):
        rs = bid_rows.get(bid, [])
        print("bid %4d %-34s filas: %s" % (bid, MARINOS[bid],
              ", ".join("%d(g%d,%s)" % (r, g_, nombre(nslots, ni)) for r, g_, ni in rs) or "NINGUNA"))

    # B) STGDAT de los dos saves
    print("\n-- B) STGDAT de los dos saves 3.0.0: celdas por id de bloque marino (solo ver 0x0300018b)")
    total_marino = Counter()
    for save in SAVES:
        print("### save", os.path.basename(save))
        for page in ("G00", "B00", "E00", "S00"):
            d = os.path.join(save, page)
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                if not (fn.upper().startswith("STGDAT") and fn.upper().endswith(".BIN")):
                    continue
                p = os.path.join(d, fn)
                raw = open(p, "rb").read()
                ver = u32(raw, 4)
                if ver != VER_LEIBLE:
                    print("  %s/%s ver %#010x NO leible con la geometria medida (no medido)" % (page, fn, ver))
                    continue
                declared = struct.unpack_from("<i", raw, 0x10)[0]
                payload = zlib.decompress(raw[0x124:declared])
                cmap = np.frombuffer(payload, dtype="<u2", count=4096, offset=CHUNK_MAP)
                used = np.flatnonzero(cmap != 0xFFFF)
                cells = np.frombuffer(payload, dtype=np.uint8, count=len(used) * CHUNK_CELLS * CELL, offset=GRID)
                cells = cells.reshape(-1, CELL)
                bid = cells[:, 0].astype(np.uint16) | ((cells[:, 1].astype(np.uint16) & 0x07) << 8)
                cnt = np.bincount(bid, minlength=2048)
                mar = {k: int(cnt[k]) for k in sorted(TODOS)}
                for k, v in mar.items():
                    total_marino[(fn, k)] += v
                nz = int(cnt.sum()) - int(cnt[0])
                # bloques de filas g10 usados
                g10 = []
                for k in np.flatnonzero(cnt):
                    k = int(k)
                    for r, g_, ni in bid_rows.get(k, []):
                        if g_ == 10:
                            g10.append((k, r, int(cnt[k]), nombre(nslots, ni)))
                g10.sort(key=lambda x: -x[2])
                print("  %s/%s ver %#010x chunks %3d celdas %8d no_cero %8d" % (page, fn, ver, len(used), int(cnt.sum()), nz))
                print("      celdas por id marino: %s" % (" ".join("%d=%d" % (k, v) for k, v in mar.items())))
                print("      bloques de filas g10 usados (%d): %s" % (len(g10), g10[:12]))
    print("\n-- B2) suma de celdas con id marino / cesped base en TODOS los STGDAT de los dos saves")
    for bid in sorted(TODOS):
        s = sum(v for (fn, k), v in total_marino.items() if k == bid)
        print("bid %4d %-34s celdas=%d" % (bid, TODOS[bid], s))
    print("== fin q12 ==")


if __name__ == "__main__":
    main()
