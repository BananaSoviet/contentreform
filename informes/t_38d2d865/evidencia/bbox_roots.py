#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""BBox 3D por raiz (componente) del g1m, con los nombres de piezas de la receta v5 como pista."""
import os, sys, json
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, KIT)
import piezas as PZ

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"


def main():
    rec = json.load(open(sys.argv[1], encoding="utf-8"))
    g1m = PZ.leer_entrada(ROMFS, REL, G1M)
    ms = PZ.mallas(g1m)
    print("submallas:", {k: (len(m["pos"]), len(m["idx"]), m["material"], m["topologia"]) for k, m in ms.items()})
    nombre_por_root = {}
    for n, d in rec["piezas"]["definiciones"].items():
        for r in d["raices"]:
            nombre_por_root[(int(d["submalla"]), int(r))] = n
    for si, m in ms.items():
        comp = PZ.componentes(m["idx"])
        troot = comp[m["idx"][:, 0]]
        pos = m["pos"]
        rows = []
        for rt in sorted(set(troot.tolist())):
            vid = np.unique(m["idx"][troot == rt])
            p = pos[vid]
            c = p.mean(0)
            rows.append((int(rt), len(vid), int((troot == rt).sum()),
                         [round(float(x), 2) for x in p.min(0)],
                         [round(float(x), 2) for x in p.max(0)],
                         [round(float(x), 1) for x in c],
                         nombre_por_root.get((si, int(rt)), "")))
        print("== SM%d mat%d  %d componentes" % (si, m["material"], len(rows)))
        for r in sorted(rows, key=lambda r: -r[1]):
            if r[6] or r[1] >= 20:
                print("  root %5d v%4d t%4d  min %s max %s  ctr %s  %s" % r)


if __name__ == "__main__":
    main()
