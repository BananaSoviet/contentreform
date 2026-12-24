#!/usr/bin/env python3
"""t_edf6ef56 sonda 1 — censo de atributos de los 58 discos vanilla de 3.0.0 (solo lectura).

Lee el contenedor y las tablas #1097 (items), #537 (ordinales), #23 (cues),
#4914..#4922 (nombres x9), #4905..#4913 (descripciones x9). Escribe JSON en
--out; por pantalla solo cifras (nada de texto del juego).
"""
from __future__ import annotations
import argparse, hashlib, json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry
from pokopia.tables import registry, textpool

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
ITEMS, ORDS, CUES = 1097, 537, 23
NOMBRES0, DESC0 = 4914, 4905


def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("romfs")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    romfs = os.path.abspath(a.romfs)
    base = bases.detect_romfs(romfs)
    print("base", base.name if base else None)
    bases.set_active(base.name)
    print("md5 BIN", md5(os.path.join(romfs, "LD_C0_R.BIN")), "IDX", md5(os.path.join(romfs, "LI_C0_R.IDX")))
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items, ords, cues = g(ITEMS), g(ORDS), g(CUES)
    print("#1097", len(items), u32(items, 0), u32(items, 4))
    print("#537", len(ords), u32(ords, 0), u32(ords, 4))
    print("#23", len(cues), u32(cues, 0), u32(cues, 4))

    # --- #537 filas no nulas
    ord_rows = {}
    for r in range(201):
        f = ords[64 + 24 * r:64 + 24 * (r + 1)]
        if f != bytes(24):
            ord_rows[r] = f
    print("#537 no nulas:", len(ord_rows), sorted(ord_rows))

    # --- discos = filas de #1097 con +39 en ord_rows
    disc_rows = [r for r in range(6000) if items[64 + 56 * r + 39] in ord_rows]
    disc_rows.sort()
    print("filas disco:", len(disc_rows))
    # control: otras vias de identificacion
    cls48 = [r for r in range(6000) if u32(items, 64 + 56 * r + 20) == 48]
    plus26 = defaultdict(list)
    for r in range(6000):
        plus26[u16(items, 64 + 56 * r + 26)].append(r)
    print("filas con +20=48:", len(cls48), "igual conjunto:", set(cls48) == set(disc_rows))
    # ordinales de #537 usados por alguna fila
    usados_ord = Counter(items[64 + 56 * r + 39] for r in disc_rows)
    print("ordinales usados:", len(usados_ord), "repetidos:", {k: v for k, v in usados_ord.items() if v > 1})
    print("ordinales de #537 SIN fila de disco:", sorted(set(ord_rows) - set(usados_ord)))

    # --- nombres / descripciones
    nombres, descs = {}, {}
    for i, lg in enumerate(LANGS):
        sp = registry.get(NOMBRES0 + i, base.name)
        nombres[lg] = (g(NOMBRES0 + i), sp.pool_start)
        descs[lg] = textpool.parse(DESC0 + i, g(DESC0 + i))

    def nombre_slots(lg):
        blob, pool = nombres[lg]
        return blob[pool:].split(b"\0")

    nslots = {lg: nombre_slots(lg) for lg in LANGS}
    dslots = {lg: descs[lg].slots(g(DESC0 + LANGS.index(lg))) for lg in LANGS}

    out = []
    for r in disc_rows:
        f = items[64 + 56 * r:64 + 56 * (r + 1)]
        o = f[39]
        trip = list(struct.unpack("<12H", ord_rows[o]))
        tri_A, tri_B, tri_C, tail = trip[0:3], trip[3:6], trip[6:9], trip[9:12]
        cue_rows = sorted({x for x in trip[:9] if x})
        cinfo = {}
        for cr in cue_rows:
            cid, dur, loop, flags = struct.unpack("<IHHI", cues[64 + 12 * cr:64 + 12 * (cr + 1)])
            cinfo[cr] = {"cue_id": cid, "dur_s": dur, "loop_s": loop, "flags": flags}
        ni = u16(f, 34)
        tid = ni + 3
        k = 6 * (tid - 4)
        nm = {}
        for lg in LANGS:
            sl = nslots[lg]
            nm[lg] = sl[k].decode("utf-8", "replace") if 0 <= k < len(sl) else None
        ds = {}
        for lg in LANGS:
            sl = dslots[lg]
            ds[lg] = sl[ni].decode("utf-8", "replace") if 0 <= ni < len(sl) else None
        out.append({
            "row": r, "ord": o, "trip": trip, "A": tri_A, "B": tri_B, "C": tri_C, "tail": tail,
            "cue_rows": cue_rows, "cues": cinfo,
            "u8_0_8": list(f[0:8]), "u16_8": u16(f, 8), "u16_10": u16(f, 10), "ref_a_12": u16(f, 12),
            "u16_14": u16(f, 14), "u16_16": u16(f, 16), "u16_18": u16(f, 18), "u32_20": u32(f, 20),
            "u16_24": u16(f, 24), "u16_26": u16(f, 26), "u16_28": u16(f, 28), "u16_30": u16(f, 30),
            "u16_32": u16(f, 32), "nameIndex": ni, "text_id": tid,
            "u16_36": u16(f, 36), "u16_38": u16(f, 38), "u8_40": f[40], "u8_41": f[41],
            "u8_42": f[42], "u8_43": f[43], "u8_44": f[44], "u8_45": f[45], "u8_46": f[46],
            "u8_47": f[47], "u8_48": f[48], "u8_49": f[49], "u8_50": f[50], "u8_51": f[51],
            "u8_52": f[52], "u8_53": f[53], "u8_54": f[54], "u8_55": f[55],
            "hex": f.hex(), "nombres": nm, "descs": ds,
        })

    # --- estadisticas por campo
    campos = ["u16_8", "u16_10", "ref_a_12", "u16_14", "u16_16", "u16_18", "u32_20", "u16_24",
              "u16_26", "u16_28", "u16_30", "u16_32", "nameIndex", "u16_36", "u16_38",
              "u8_40", "u8_41", "u8_42", "u8_43", "u8_44", "u8_45", "u8_46", "u8_47",
              "u8_48", "u8_49", "u8_50", "u8_51", "u8_52", "u8_53", "u8_54", "u8_55"]
    stats = {}
    for c in campos:
        cs = Counter(x[c] for x in out)
        vals = sorted(cs)
        stats[c] = {"distintos": len(vals), "min": vals[0], "max": vals[-1],
                    "const": {str(k): v for k, v in cs.items()} if len(vals) <= 12 else None}
        print("campo %-10s distintos=%3d  min=%-6d max=%-8d %s" % (
            c, len(vals), vals[0], vals[-1],
            dict(cs) if len(vals) <= 6 else ""))
    print("f[0:8] distintos:", Counter(tuple(x["u8_0_8"]) for x in out).most_common(3))
    print("+38 = 256*ord+6 en", sum(1 for x in out if x["u16_38"] == 256 * x["ord"] + 6), "de", len(out))
    print("+16 -> #45?", Counter(x["u16_16"] for x in out).most_common(2))
    print("+32 rango:", min(x["u16_32"] for x in out), max(x["u16_32"] for x in out),
          "consecutivos:", sorted(x["u16_32"] for x in out) == list(range(min(x["u16_32"] for x in out), min(x["u16_32"] for x in out) + 58)))
    print("+26 distintos:", len(set(x["u16_26"] for x in out)), sorted(set(x["u16_26"] for x in out))[:10])

    # --- #537 estructura
    print("\n== #537 ==")
    for x in out[:6] + out[-4:]:
        print("fila %4d ord %2d A%s B%s C%s tail%s cues=%s" % (x["row"], x["ord"], x["A"], x["B"], x["C"], x["tail"], x["cue_rows"]))
    print("A==B:", sum(1 for x in out if x["A"] == x["B"]), "A==C:", sum(1 for x in out if x["A"] == x["C"]), "de", len(out))
    print("no nulos por triplete: A", Counter(sum(1 for v in x["A"] if v) for x in out),
          "B", Counter(sum(1 for v in x["B"] if v) for x in out),
          "C", Counter(sum(1 for v in x["C"] if v) for x in out))
    print("tail:", Counter(tuple(x["tail"]) for x in out))
    print("tail[0] == nversiones?", Counter((x["tail"][0], max(sum(1 for v in x["A"] if v), sum(1 for v in x["B"] if v), sum(1 for v in x["C"] if v))) for x in out))
    allrows = sorted({v for x in out for v in x["trip"][:9] if v})
    print("filas #23 usadas por discos:", len(allrows), "rango", allrows[0], allrows[-1])
    comp = lambda s: (min(s), max(s), len(s)) if s else None
    print("A rows:", comp([v for x in out for v in x["A"] if v]),
          "B rows:", comp([v for x in out for v in x["B"] if v]),
          "C rows:", comp([v for x in out for v in x["C"] if v]))
    print("filas #23 usadas por discos:", allrows)

    # --- #23 campos por lista
    print("\n== #23 ==")
    for nm, key in (("A", "A"), ("B", "B"), ("C", "C")):
        rows = [v for x in out for v in x[key] if v]
        fl = Counter(cues[64 + 12 * r + 8:64 + 12 * r + 12].hex() for r in rows)
        durs = [u16(cues, 64 + 12 * r + 4) for r in rows]
        loops = Counter(u16(cues, 64 + 12 * r + 6) for r in rows)
        cid0 = sum(1 for r in rows if u32(cues, 64 + 12 * r) == 0)
        print("%s: filas=%d  flags=%s  dur[%d..%d]  loops=%s  cue_id==0:%d" % (
            nm, len(rows), dict(fl), min(durs), max(durs), dict(loops), cid0))
    # filas #23 NO usadas por discos: cuantas no vacias
    usadas = set(allrows)
    nz = [r for r in range(1001) if cues[64 + 12 * r:64 + 12 * (r + 1)] != bytes(12)]
    print("#23 filas no nulas:", len(nz), "no usadas por discos:", len([r for r in nz if r not in usadas]))
    print("#23 filas no usadas por discos (rango):", [r for r in nz if r not in usadas][:40])
    # duplicados de cue_id
    cids = Counter(u32(cues, 64 + 12 * r) for r in nz)
    print("cue_id duplicados:", {k: v for k, v in cids.items() if v > 1})

    # --- nombres/descs longitudes
    print("\n== textos ==")
    for lg in ("es", "en", "jp"):
        ln = [len(x["nombres"][lg]) for x in out]
        ld = [len(x["descs"][lg]) for x in out]
        print("nombre %-2s len[%d..%d]  desc %-2s len[%d..%d]" % (lg, min(ln), max(ln), lg, min(ld), max(ld)))
        # el nombre del juego: primeros y ultimos bytes (no el texto): prefijo U+266A?
        pre = sum(1 for x in out if x["nombres"][lg].startswith("\u266a"))
        print("   prefix ♪:", pre, " sufijo ♪:", sum(1 for x in out if x["nombres"][lg].rstrip().endswith("\u266a")))
    # slots libres por idioma para un id nuevo y capacidad del bloque (6 slots por id)
    for lg in ("es", "en", "jp"):
        sl = nslots[lg]
        print("nombres %-2s slots=%d" % (lg, len(sl)))
    # H0: id 161 (ni 158) y desc fila 158 en el dump (debe estar vacio)
    print("H0 dump: nombre es id161:", repr(nslots["es"][6 * (161 - 4)]), "desc es[158]:", repr(dslots["es"][158])[:20])

    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump({"md5": {"BIN": md5(os.path.join(romfs, "LD_C0_R.BIN")),
                           "IDX": md5(os.path.join(romfs, "LI_C0_R.IDX"))},
                   "discos": out, "stats": stats,
                   "ord_rows_no_usados": sorted(set(ord_rows) - set(usados_ord)),
                   "cue_rows_discos": allrows}, fh, ensure_ascii=False)
    print("json ->", a.out)


if __name__ == "__main__":
    main()
