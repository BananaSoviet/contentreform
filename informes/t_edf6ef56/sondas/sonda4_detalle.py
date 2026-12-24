#!/usr/bin/env python3
"""t_edf6ef56 sonda 4 — tail k, banderas B, listas por ordinal, #45/#44 en las cabezas."""
from __future__ import annotations
import json, os, struct, sys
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

    print("== A/B/C por ordinal (ord: A | B | C | tail) ==")
    for x in sorted(discos, key=lambda z: z["ord"]):
        tails = x["trip"][9:]
        print("ord%2d fila%4d: A%s B%s C%s tail%s flagsB=%s" % (
            x["ord"], x["row"], x["A"], x["B"], x["C"], tails,
            [hex(x["cues"][str(v)]["flags"]) for v in x["B"] if v]))

    print("\n== k (tail) vs flags B, duracion ==")
    rel = defaultdict(Counter)
    for x in discos:
        nv = sum(1 for v in x["A"] if v)
        tb = struct.pack("<3H", *x["trip"][9:])
        k = tb[0]
        flB = tuple(hex(x["cues"][str(v)]["flags"]) for v in x["B"] if v)
        rel[k][flB] += 1
        if nv and nv < 3 and False:
            pass
    for k, c in sorted(rel.items()):
        print("k=%d -> %s" % (k, dict(c)))

    print("\n== dur distintas entre A/B/C ==")
    for x in discos:
        for i in range(3):
            a, b, cc = x["A"][i], x["B"][i], x["C"][i]
            if not a:
                continue
            da = x["cues"][str(a)]["dur_s"]; db = x["cues"][str(b)]["dur_s"]; dc = x["cues"][str(cc)]["dur_s"]
            if not (da == db == dc):
                print("  fila %d ord %d v%d: A=%d B=%d C=%d  flags %s/%s/%s" % (
                    x["row"], x["ord"], i + 1, da, db, dc,
                    hex(x["cues"][str(a)]["flags"]), hex(x["cues"][str(b)]["flags"]), hex(x["cues"][str(cc)]["flags"])))

    print("\n== #45/#44 en las cabezas de apariencia ==")
    t45, t44 = g(45), g(44)
    heads = sorted({x["u16_26"] - 11238 for x in discos})
    for h in heads:
        r45 = t45[64 + 16 * h:64 + 16 * (h + 1)]
        pid = u16(r45, 4)
        print("  cabeza %4d #45=%s partId=%d" % (h, r45.hex(), pid))
        if pid < 4096:
            print("      #44[%d]=%s" % (pid, t44[64 + 84 * pid:64 + 84 * (pid + 1)].hex()))
    print("  #45 filas no nulas:", sum(1 for r in range(4096) if any(t45[64 + 16 * r:64 + 16 * (r + 1)])),
          " #44 filas no nulas:", sum(1 for r in range(4096) if any(t44[64 + 84 * r:64 + 84 * (r + 1)])))
    # #45 fila de los +16 de discos: cuantas no nulas
    p16 = sorted({x["u16_16"] for x in discos})
    nz16 = [v for v in p16 if any(t45[64 + 16 * v:64 + 16 * (v + 1)])]
    print("  #45[+16] no nulas:", len(nz16), "de", len(p16), "cuales:", nz16[:10])
    # #47 (4096x8), #48 (4096x100), #40..#43: filas en cabezas/+16?
    for t in (40, 41, 42, 43, 47, 48):
        b = g(t)
        st = {40: 4, 41: 16, 42: 4, 43: 4, 47: 8, 48: 100}[t]
        n = u32(b, 0)
        def rownz(r):
            return 64 + st * r < len(b) and any(b[64 + st * r:64 + st * (r + 1)])
        print("  #%d (n=%d, stride %d): cabezas no nulas %d/%d ; +16 no nulas %d/%d" % (
            t, n, st, sum(1 for h in heads if rownz(h)), len(heads),
            sum(1 for v in p16 if rownz(v)), len(p16)))

    print("\n== #1097 filas 1303..1310 (valores de +16 de discos) ==")
    for r in (1303, 1304, 1345, 2280, 2289, 2595, 2599):
        f = items[64 + 56 * r:64 + 56 * (r + 1)]
        print("  fila %4d: +8=%d +16=%d +20=%d +26=%d +32=%d ni=%d" % (
            r, u16(f, 8), u16(f, 16), u32(f, 20), u16(f, 26), u16(f, 32), u16(f, 34)))
    # que filas de #1097 contienen +16 == fila (auto-referencia) y cuantas
    allf = [items[64 + 56 * r:64 + 56 * (r + 1)] for r in range(6000)]
    print("  filas con +16 == fila:", sum(1 for r in range(6000) if u16(allf[r], 16) == r))
    print("  filas con +16 == fila+1:", sum(1 for r in range(6000) if u16(allf[r], 16) == r + 1))
    print("  distribucion +16 (top 10):", Counter(u16(f, 16) for f in allf).most_common(10))
    print("  cuantas filas con +16 == 9999:", sum(1 for f in allf if u16(f, 16) == 9999))
    print("  +12 distintos top:", Counter(u16(f, 12) for f in allf).most_common(8))
    # filas que comparten +16 con discos
    d16 = set(p16)
    print("  otras filas con +16 en el conjunto de discos:", [r for r in range(6000) if r not in {x["row"] for x in discos} and u16(allf[r], 16) in d16])
    d32 = {x["u16_32"] for x in discos}
    print("  otras filas con +32 en el conjunto de discos:", [r for r in range(6000) if r not in {x["row"] for x in discos} and u16(allf[r], 32) in d32])
    print("  rango +32 en toda la tabla: min %d max %d" % (min(u16(f, 32) for f in allf if u16(f, 32) != 9999), max(u16(f, 32) for f in allf if u16(f, 32) != 9999)))


if __name__ == "__main__":
    main()
