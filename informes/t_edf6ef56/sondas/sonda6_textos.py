#!/usr/bin/env python3
"""t_edf6ef56 sonda 6 — los 6 slots de nombre por idioma (formas del nombre) y textos de los discos."""
from __future__ import annotations
import json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry
from pokopia.tables import registry, textpool

ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))
LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
NOMBRES0, DESC0 = 4914, 4905


def main():
    bases.set_active("3.0.0")
    discos = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))["discos"]
    e, d = read_container(os.path.join(ROMFS, "LI_C0_R.IDX"), os.path.join(ROMFS, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)
    nombres = {}
    for i, lg in enumerate(LANGS):
        sp = registry.get(NOMBRES0 + i, "3.0.0")
        blob = g(NOMBRES0 + i)
        nombres[lg] = blob[sp.pool_start:].split(b"\0")

    print("== slots por id (=nameIndex+3) de los 58 discos: no vacios y longitudes ==")
    for lg in ("es", "en", "jp", "de"):
        sl = nombres[lg]
        pat = Counter()
        lens = defaultdict(list)
        for x in discos:
            k = 6 * ((x["nameIndex"] + 3) - 4)
            six = [sl[k + j] if k + j < len(sl) else b"" for j in range(6)]
            pat[tuple(1 if s else 0 for s in six)] += 1
            for j, s in enumerate(six):
                if s:
                    lens[j].append(len(s.decode("utf-8", "replace")))
        print("  %s: patrones(no vacio) %s" % (lg, dict(pat)))
        print("     longitudes por slot:", {j: (min(v), max(v)) for j, v in sorted(lens.items())})

    print("\n== formas del nombre: prefijos de cada slot (ES) ==")
    sl = nombres["es"]
    prev = defaultdict(Counter)
    for x in discos:
        k = 6 * ((x["nameIndex"] + 3) - 4)
        for j in range(6):
            s = sl[k + j].decode("utf-8", "replace")
            if not s:
                continue
            if s.startswith("\u266a"):
                sh = "♪…"
            elif s.startswith("CD"):
                sh = "CD …"
            else:
                sh = s[:3]
            prev[j][sh] += 1
    for j in range(6):
        print("  slot %d: %s" % (j, dict(prev[j].most_common(4))))
    # ejemplo de un disco: estructura (sin texto): longitudes y prefijos
    def forma(s):
        t = s.decode("utf-8", "replace")
        if not t:
            return "vacio"
        if t.startswith("\u266a"):
            return "\u266a<cadena>\u266a"
        if t.startswith("CD "):
            return "CD \u266a<cadena>\u266a"
        return "otra"
    x = discos[0]
    k = 6 * ((x["nameIndex"] + 3) - 4)
    print("  ejemplo fila %d ni %d: %s" % (x["row"], x["nameIndex"],
          [(j, len(sl[k + j]), forma(sl[k + j])) for j in range(6)]))

    print("\n== ids libres: bloques de 6 slots vacios en los 9 idiomas ==")
    descs = {}
    for i, lg in enumerate(LANGS):
        tp = textpool.parse(DESC0 + i, g(DESC0 + i))
        descs[lg] = tp.slots(g(DESC0 + i))
    usados_ni = {x["nameIndex"] for x in discos}
    libres = []
    for ni in range(4000):
        k = 6 * ((ni + 3) - 4)
        if k < 0 or k + 5 >= min(len(nombres[lg]) for lg in LANGS):
            continue
        if any(nombres[lg][k + j] for lg in LANGS for j in range(6)):
            continue
        if any(ni < len(descs[lg]) and descs[lg][ni] for lg in LANGS):
            continue
        libres.append(ni)
    print("  nameIndex libres (9 idiomas + desc):", len(libres), "primeros:", libres[:12], "158 libre:", 158 in libres)
    print("  id de texto 161 (ni 158) en el dump: es slot0=%r" % (nombres["es"][6 * (161 - 4)][:20],))
    print("  desc es[158]=%r" % (descs["es"][158][:20],))
    # longitudes maximas de texto que caben? (informativo: sizes de pool)
    print("  pool nombres es:", len(g(4919)) - registry.get(4919, "3.0.0").pool_start,
          " desc es pool:", len(g(4910)) - textpool.parse(4910, g(4910)).pool_start)


if __name__ == "__main__":
    main()
