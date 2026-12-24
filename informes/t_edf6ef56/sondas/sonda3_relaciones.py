#!/usr/bin/env python3
"""t_edf6ef56 sonda 3 — correlaciones de campos de los discos (#1097, #537, #23) y baseline."""
from __future__ import annotations
import json, os, re, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry

ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))


def u16(d, o): return struct.unpack_from("<H", d, o)[0]
def u32(d, o): return struct.unpack_from("<I", d, o)[0]


def main():
    bases.set_active("3.0.0")
    discos = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))["discos"]
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"), os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    items, ords, cues = g(1097), g(537), g(23)
    rows = [x["row"] for x in discos]
    allf = [items[64 + 56 * r:64 + 56 * (r + 1)] for r in range(6000)]

    print("== por disco: fila ord ni nvers tail (b42,b45,b48) cabeza +16 +32 n.º(desc es) ==")
    for x in sorted(discos, key=lambda z: z["row"]):
        m = re.search(r"n\.\u00ba\s*(\d+)", x["descs"]["es"] or "")
        num = m.group(1) if m else "-"
        nvers = sum(1 for v in x["A"] if v)
        print("%4d ord%2d ni%4d v%d tail%-14s g(%2d,%d,%d) cab%4d +16=%4d +32=%d n.%s"
              % (x["row"], x["ord"], x["nameIndex"], nvers, x["tail"], x["u8_42"], x["u8_45"], x["u8_48"],
                 x["u16_26"] - 11238, x["u16_16"], x["u16_32"], num))

    # --- combinaciones (b42,b45,b48) en las 6000 filas
    print("\n== (b42,b45,b48) top en #1097 (6000 filas) ==")
    c = Counter((f[42], f[45], f[48]) for f in allf)
    for k, v in c.most_common(12):
        print("  ", k, v)
    print("  combos de discos:", sorted({(x["u8_42"], x["u8_45"], x["u8_48"]) for x in discos}),
          "cuenta en baseline:", {k: c[k] for k in {(x["u8_42"], x["u8_45"], x["u8_48"]) for x in discos}})

    print("\n== filas con b44=35 (67 en total) ==")
    b44 = [r for r in range(6000) if allf[r][44] == 35]
    print("total:", len(b44), "discos en ellas:", len(set(b44) & set(rows)), "otras:", sorted(set(b44) - set(rows)))
    for r in sorted(set(b44) - set(rows))[:12]:
        f = allf[r]
        print("   fila %4d: +8=%d +20=%d +26=%d +32=%d ni=%d b42=%d b45=%d b46=%d b48=%d b54=%d"
              % (r, u16(f, 8), u32(f, 20), u16(f, 26), u16(f, 32), u16(f, 34), f[42], f[45], f[46], f[48], f[54]))

    print("\n== head rows (3674..3683, 3748): son 'cd_visual'? ==")
    cdv = [r for r in range(6000)
           if u16(allf[r], 26) == 11238 + r and u16(allf[r], 16) == 9900 and u32(allf[r], 20) == 0
           and u16(allf[r], 12) == 0 and u16(allf[r], 32) == 9900 and allf[r][42] in (1, 10) and allf[r][45] == 0]
    print("cd_visual (filtro):", len(cdv), cdv[:30])
    heads = sorted({x["u16_26"] - 11238 for x in discos})
    print("cabezas de discos:", heads, "todas en cd_visual:", set(heads) <= set(cdv))
    # iconos: cuantas cabezas comparten UV
    atlas = json.load(open(os.path.join(WS, "atlas_items.json"), encoding="utf-8"))
    for h in heads:
        info = atlas.get("item_%04d" % h)
        print("  cab%4d sprite=%s" % (h, bool(info)), (info[0]["fdata"].split("/")[-1], info[0]["tabla"], info[0]["page"], info[0]["uv"]) if info else "")
    # distribucion discos por cabeza
    dist = Counter(x["u16_26"] - 11238 for x in discos)
    print("discos por cabeza:", dict(sorted(dist.items())))

    # --- #537: estructura por lista y dupla con #23
    print("\n== #537/#23: coherencia por version ==")
    igual_dur = igual_loop = 0
    for x in discos:
        for i in range(3):
            a, b, cc = x["A"][i], x["B"][i], x["C"][i]
            if not a:
                continue
            da = (x["cues"][str(a)]["dur_s"], x["cues"][str(a)]["loop_s"])
            db = (x["cues"][str(b)]["dur_s"], x["cues"][str(b)]["loop_s"])
            dc = (x["cues"][str(cc)]["dur_s"], x["cues"][str(cc)]["loop_s"])
            igual_dur += (da[0] == db[0] == dc[0])
            igual_loop += (da[1] == db[1] == dc[1])
    tot = sum(sum(1 for v in x["A"] if v) for x in discos)
    print("versiones (de 58 discos):", tot, " dur igual A=B=C:", igual_dur, " loop igual A=B=C:", igual_loop)

    print("\n== #23: filas de cada lista (rangos y flags) ==")
    for nm in ("A", "B", "C"):
        rr = [(x["ord"], v) for x in discos for v in x[nm] if v]
        rr.sort(key=lambda z: z[1])
        fl = Counter(x["cues"][str(v)]["flags"] for x in discos for v in x[nm] if v)
        print("%s: n=%d  filas[%d..%d]  flags=%s" % (nm, len(rr), rr[0][1], rr[-1][1], {hex(k): v for k, v in fl.items()}))
    # #23 filas 300..618 usadas: hay huecos?
    usadas = [v for x in discos for v in x["trip"][:9] if v]
    print("huecos en 300..618 no usados:", sorted(set(range(300, 619)) - set(usadas)))

    print("\n== #23 filas fuera de 300..618 ==")
    nz = [r for r in range(1001) if cues[64 + 12 * r:64 + 12 * (r + 1)] != bytes(12)]
    fuera = [r for r in nz if r < 300 or r > 618]
    print("no nulas total:", len(nz), "fuera de 300..618:", len(fuera), "rango:", (fuera[0], fuera[-1]) if fuera else None)
    print("muestra:", fuera[:10], fuera[-10:])
    for r in fuera[:5]:
        cid, dur, loop, fl = struct.unpack("<IHHI", cues[64 + 12 * r:64 + 12 * (r + 1)])
        print("   fila %4d cue=0x%08X dur=%d loop=%d flags=0x%X" % (r, cid, dur, loop, fl))

    print("\n== #23: filas con cue_id duplicado (fuera de cue==0) ==")
    cc = defaultdict(list)
    for r in nz:
        cid = u32(cues, 64 + 12 * r)
        if cid:
            cc[cid].append(r)
    dups = {k: v for k, v in cc.items() if len(v) > 1}
    print("ids repetidos:", len(dups))
    for k, v in list(dups.items())[:12]:
        print("   0x%08X en filas %s ; flags %s" % (k, v, [hex(u32(cues, 64 + 12 * r + 8)) for r in v]))

    print("\n== tail de #537: bytes ==")
    tb = Counter((x["tail"][0] & 0xFF, x["tail"][0] >> 8, x["tail"][1] & 0xFF, x["tail"][1] >> 8, x["tail"][2]) for x in discos)
    for k, v in sorted(tb.items()):
        print("   tail bytes:", k, "n=", v)
    # relacion tail con versiones y con grupo
    print("por (grupo, nvers) -> tails:")
    rel = defaultdict(Counter)
    for x in discos:
        nvers = sum(1 for v in x["A"] if v)
        rel[(x["u8_42"], nvers)][tuple(x["tail"])] += 1
    for k, v in sorted(rel.items()):
        print("   grupo %2d nvers %d -> %s" % (k[0], k[1], dict(v)))

    # --- H0: fila 54 tal como la genera la receta (clon 2283, ni 158, +38 19206, +39 75)
    print("\n== H0 fila 54 vs donante 2283 ==")
    don = bytearray(allf[2283])
    h0 = bytearray(allf[2283])
    h0[34:36] = struct.pack("<H", 158)
    h0[38:40] = struct.pack("<H", 19206)
    print("clon 2283 hex:", bytes(don).hex())
    print("H0   fila54 hex:", bytes(h0).hex())
    print("bytes distintos vs donante:", [i for i in range(56) if don[i] != h0[i]])
    print("H0 row 54 +39=75 -> #537[75] (la escribe el mod): (619,620,0)x3 tail(2,0,0)")
    # H0 con respecto a un disco vanilla cualquiera: diferencias por offset
    for r in (2279, 3751, 2283, 2599):
        dif = [i for i in range(56) if allf[r][i] != h0[i]]
        print("  H0 vs fila %d: offsets distintos %s" % (r, dif))
    # capacidad: filas 1097 libres con plantilla
    plant = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
    libres = [r for r in range(6000) if allf[r] == plant]
    print("\nfilas #1097 libres (plantilla exacta):", len(libres), "primeras:", libres[:16], "fila 54 libre:", 54 in libres)
    print("filas con +20=48:", sum(1 for f in allf if u32(f, 20) == 48))
    print("ordinales #537 libres:", len([r for r in range(201) if ords[64 + 24 * r:64 + 24 * (r + 1)] == bytes(24)]))
    print("#23 filas == (0,0,0,0x100):", sum(1 for r in range(1001) if cues[64 + 12 * r:64 + 12 * (r + 1)] == struct.pack("<IHHI", 0, 0, 0, 256)),
          " primera:", next(r for r in range(1001) if cues[64 + 12 * r:64 + 12 * (r + 1)] == struct.pack("<IHHI", 0, 0, 0, 256)))


if __name__ == "__main__":
    main()
