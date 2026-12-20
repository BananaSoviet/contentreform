#!/usr/bin/env python3
"""La familia hex:01000000 (678 entradas, 161,3 MB) del contenedor 3.0.0: que estructura tiene."""
import json, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8") if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    fam = []
    for i in unk:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        if blob[:4] == b"\x01\x00\x00\x00":
            fam.append(i)
    print("familia hex:01000000:", len(fam), "entradas")
    rows = []
    for i in fam:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        n = len(blob)
        c0, c1 = struct.unpack_from("<II", blob, 0)
        rows.append({"id": i, "size": n, "c0": c0, "c1": c1, "eq8": 8 + 8 * c1 == n,
                     "eq64": 64 + 8 * c1 == n, "eq4": 4 + 8 * c1 == n})
    rows.sort(key=lambda r: -r["size"])
    print("c0 distintos:", Counter(r["c0"] for r in rows).most_common(5))
    print("eq 8+8*c1==size:", sum(r["eq8"] for r in rows), "de", len(rows))
    big = [r for r in rows if r["size"] > 100000]
    small = [r for r in rows if r["size"] <= 100000]
    print("grandes (>100 KB):", len(big), "bytes", sum(r["size"] for r in big),
          "  pequenas:", len(small), "bytes", sum(r["size"] for r in small))
    print("== grandes: eq8:", sum(r["eq8"] for r in big), "de", len(big), " eq64:", sum(r["eq64"] for r in big))
    print("== top 40 grandes ==")
    for r in rows[:40]:
        print("#%-6d size=%-10d c0=%-3d c1=%-10d eq8=%s eq64=%s" % (
            r["id"], r["size"], r["c0"], r["c1"], r["eq8"], r["eq64"]))
    # analisis de contenido de los grandes
    print("== contenido de los 5 mayores ==")
    for r in rows[:5]:
        blob = ktgl.unpack_entry(bin_data, entries[r["id"]], r["id"])
        n = r["c1"]
        recs = [struct.unpack_from("<II", blob, 8 + 8 * k) for k in range(min(n, 200000))]
        a = [x[0] for x in recs]
        b = [x[1] for x in recs]
        print("#%d size=%d n=%d" % (r["id"], r["size"], n))
        print("   primeros 8 regs:", [(hex(x), hex(y)) for x, y in recs[:8]])
        print("   a: distintos %d rango %d..%d  creciente=%s  delta_top=%s" % (
            len(set(a)), min(a), max(a), all(a[k] <= a[k + 1] for k in range(len(a) - 1)),
            Counter(a[k + 1] - a[k] for k in range(len(a) - 1)).most_common(3)))
        print("   b: distintos %d rango %d..%d  b0=cnt %s" % (len(set(b)), min(b), max(b),
              sum(1 for x in b if x == 0)))
        # interpretar a como offset en bytes o como indice
        inb = sum(1 for x in a[:1000] if x < r["size"])
        print("   a < size (1000 primeros):", inb)
    # las pequenas: que son?
    print("== pequenas: (c0,c1) y tamanos ==")
    print(Counter((r["c0"], r["c1"]) for r in small).most_common(10))
    print("tamanos:", Counter(r["size"] for r in small).most_common(10))
    for r in small[:5]:
        blob = ktgl.unpack_entry(bin_data, entries[r["id"]], r["id"])
        print("#%d size=%d hex=%s" % (r["id"], r["size"], blob[:120].hex()))
    # hipotesis: 8 + 8*n con n grande = tabla de pares (u32,u32); probar si c1 = n y hay cola
    with open(os.path.join(OUT, "familia-01000000.json"), "w", encoding="utf-8") as fh:
        json.dump({"n": len(rows), "rows": rows}, fh, ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
