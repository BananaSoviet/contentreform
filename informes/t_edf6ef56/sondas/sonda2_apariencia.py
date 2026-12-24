#!/usr/bin/env python3
"""t_edf6ef56 sonda 2 — apariencia/icono/modelo de los discos + campos de grupo.

Lee #1097 (fila disco, fila cabeza de +26, filas de +16), #44/#45/#40/#41 y las
tablas texinfo item_NNNN de los .fdata (solo lectura). Sin texto del juego.
"""
from __future__ import annotations
import json, os, re, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases, fdata
from pokopia.container import read_container, unpack_entry

TEXINFO = 0xF20DE437
G1T = 0xAFBEC60C
ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))


def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]


def parse_texinfo(blob):
    n = struct.unpack_from("<I", blob, 0)[0]
    if n == 0 or 4 + n * 104 != len(blob):
        return None
    out = []
    for i in range(n):
        rec = blob[4 + 104 * i: 4 + 104 * (i + 1)]
        nm = rec[:64].split(b"\0", 1)[0].decode("ascii", "replace")
        page = struct.unpack_from("<I", rec, 64)[0]
        uv = struct.unpack_from("<8f", rec, 68)
        out.append((nm, page, uv))
    return out


def scan_atlas():
    """{item_NNNN: [info]} de todas las tablas texinfo del dump."""
    res = defaultdict(list)
    tablas = []
    for ruta in fdata.find_fdata(ROMFS):
        rel = os.path.relpath(ruta, ROMFS).replace("\\", "/")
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
            its = [(nm, page, uv) for nm, page, uv in rows if re.fullmatch(r"item_\d{4}", nm)]
            if not its:
                continue
            prev = ent[i - 1] if i > 0 else None
            gt = None
            if prev is not None and prev.type_ktid == G1T:
                gt = {"hash": "0x%08x" % prev.name_hash, "usize": prev.uncompressed_size}
            tablas.append({"fdata": rel, "tabla": "0x%08x" % en.name_hash, "idx": i,
                           "n": len(rows), "n_items": len(its), "g1t_prev": gt})
            for nm, page, uv in its:
                res[nm].append({"tabla": "0x%08x" % en.name_hash, "fdata": rel,
                                "page": page, "uv": [round(x, 4) for x in uv], "g1t_prev": gt})
    return res, tablas


def main():
    bases.set_active("3.0.0")
    discos = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))["discos"]
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"), os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items = g(1097)
    rows = [x["row"] for x in discos]
    head_of = {x["row"]: x["u16_26"] - 11238 for x in discos}
    print("cabezas (+26-11238):", sorted(set(head_of.values())))
    by_head = defaultdict(list)
    for r, h in head_of.items():
        by_head[h].append(r)
    for h in sorted(by_head):
        print("  cabeza %4d : %2d discos, filas %s" % (h, len(by_head[h]), sorted(by_head[h])[:6]))

    print("\n== filas cabeza en #1097 (hex y campos) ==")
    for h in sorted(by_head):
        f = items[64 + 56 * h:64 + 56 * (h + 1)]
        print("cabeza %4d: %s | +8=%d +12=%d +16=%d +20=%d +26=%d +32=%d +34=%d +38=%d b42=%d b45=%d b48=%d b44=%d b46=%d b54=%d"
              % (h, f.hex(), u16(f, 8), u16(f, 12), u16(f, 16), u32(f, 20), u16(f, 26),
                 u16(f, 32), u16(f, 34), u16(f, 38), f[42], f[45], f[48], f[44], f[46], f[54]))

    print("\n== +16 de los discos: a que tabla apunta? ==")
    p16 = sorted({x["u16_16"] for x in discos})
    print("rango +16:", p16[0], p16[-1])
    for t in (40, 41, 42, 43, 44, 45, 46, 47, 48):
        try:
            b = g(t)
        except Exception as ex:
            print("tabla", t, "ilegible", ex); continue
        n = u32(b, 0)
        print("#%d len=%d count=%d ver=%d" % (t, len(b), n, u32(b, 4)))
    # #45 (variaciones? 4096x16) filas +16 y #44 (piezas 4096x84) fila partId
    t45 = g(45); t44 = g(44)
    print("\n#45 filas de +16 de discos (primeras 8) -> partId(+4)?")
    for x in discos[:8]:
        r = x["u16_16"]
        fr = t45[64 + 16 * r:64 + 16 * (r + 1)]
        print("  disco fila %d +16=%d -> #45[%d]=%s u16@4=%d" % (x["row"], r, r, fr.hex(), u16(fr, 4)))
    pids = sorted({u16(t45, 64 + 16 * x["u16_16"] + 4) for x in discos})
    print("partId distintos via #45[+16]:", pids)
    for pid in pids[:5]:
        if pid < 4096:
            print("  #44[%d] = %s" % (pid, t44[64 + 84 * pid:64 + 84 * (pid + 1)].hex()))
    print("#44 filas:", (len(t44) - 64) // 84, "count", u32(t44, 0))

    print("\n== baseline de campos en las 6000 filas de #1097 ==")
    allf = [items[64 + 56 * r:64 + 56 * (r + 1)] for r in range(6000)]
    c8 = Counter(u16(f, 8) for f in allf)
    print("+8=500 en total:", c8[500], "top:", c8.most_common(6))
    c20 = Counter(u32(f, 20) for f in allf)
    print("+20=48 en total:", c20[48])
    c44 = Counter(f[44] for f in allf); print("b44 top:", c44.most_common(6))
    c46 = Counter(f[46] for f in allf); print("b46 top:", c46.most_common(6))
    c54 = Counter(f[54] for f in allf); print("b54 top:", c54.most_common(6))
    sig = lambda f: (u16(f, 8), u32(f, 20), f[44], f[46], f[54])
    sd = {sig(allf[r]) for r in rows}
    print("firmas (u16_8,u32_20,b44,b46,b54) de discos:", sd)
    otros = [r for r in range(6000) if r not in set(rows) and sig(allf[r]) in sd]
    print("no-discos con la misma firma:", len(otros), otros[:30])
    # +16 y +32 patrones: cuantas filas tienen +16 == row+k, +32 en 7647..7704
    en_rango32 = [r for r in range(6000) if 7647 <= u16(allf[r], 32) <= 7704]
    print("filas de #1097 con +32 en 7647..7704:", len(en_rango32), "son discos:", set(en_rango32) == set(rows))
    # +16: vecino? relacion con ni
    print("\n+16 vs fila y nameIndex (primeras 12):")
    for x in discos[:12] + discos[-6:]:
        print("  fila %d ord %d +16=%d ni=%d (+16-fila=%d)" % (x["row"], x["ord"], x["u16_16"], x["nameIndex"], x["u16_16"] - x["row"]))

    print("\n== atlas texinfo ==")
    atlas, tablas = scan_atlas()
    sides = os.path.join(WS, "atlas_items.json")
    with open(sides, "w", encoding="utf-8") as fh:
        json.dump(atlas, fh)
    print("tablas con item_NNNN:", len(tablas))
    for t in tablas:
        print("  ", t)
    print("item_NNNN distintos:", len(atlas))
    print("\nicono de cada cabeza:")
    for h in sorted(by_head):
        spr = "item_%04d" % h
        print("  cabeza %4d %s -> %s" % (h, spr, atlas.get(spr)))
    print("\n+sprite propio de cada fila disco (item_<fila>)?")
    propios = {r: atlas.get("item_%04d" % r) for r in rows if atlas.get("item_%04d" % r)}
    print("  filas disco con item_<fila> en atlas:", propios)
    print("\nitem_<+16> de discos en atlas:")
    hit16 = {v: atlas.get("item_%04d" % v) for v in p16 if atlas.get("item_%04d" % v)}
    print("  aciertos:", len(hit16), hit16)


if __name__ == "__main__":
    main()
