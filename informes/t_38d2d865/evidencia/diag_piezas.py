#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Diagnostico ronda 4: que le paso a cada pieza anatomica en v5 y en v6.

Mide, por pieza (mascara UV del g1m, dilatar=3) y sobre el atlas mat0/mat1:
  - cuantos texeles son AZULES en el dump y a que RGB van en v5 y en v6
  - cuantos texeles siguen siendo gris/blanco/azul en v6 (debe ser 0 en azul)
"""
import json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe  # noqa: E402

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import piezas as PZ  # noqa: E402

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--receta-v5", required=True)
    ap.add_argument("--v5", required=True)
    ap.add_argument("--v6", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rec5 = json.load(open(a.receta_v5, encoding="utf-8"))
    defs = rec5["piezas"]["definiciones"]
    dil = int(rec5["piezas"].get("dilatar", 0))
    g1m = PZ.leer_entrada(a.romfs, REL, int(rec5["piezas"]["g1m"], 16))
    masks = PZ.mascaras_por_pieza(g1m, defs, 1024, 1024, dilatar=dil)

    dump_fdata = os.path.join(a.romfs, *REL.split("/"))
    res = {}
    for mat, h, piezas_mat in (("mat0", 0x68f55f96, ["cabeza","frillo","mandibulas","boca_fondo","espigas",
                                                      "aleta_mejilla","aleta_dorsal","aleta_cola","corona"]),
                               ("mat1", 0xfd33cf35, ["cuerpo","boca_dientes","bigotes"])):
        rd, _, _ = probe.mip0_rgba(probe.read_g1t(dump_fdata, h)[0])
        r5, _, _ = probe.mip0_rgba(probe.read_g1t(a.v5, h)[0])
        r6, _, _ = probe.mip0_rgba(probe.read_g1t(a.v6, h)[0])
        _, md = probe.clases(rd)
        _, m5 = probe.clases(r5)
        _, m6 = probe.clases(r6)
        for p in piezas_mat:
            m = masks[p]
            out = {"texeles": int(m.sum())}
            for cl in ("azul", "blanco", "gris", "crema", "rojo"):
                mm = m & md[cl]
                n = int(mm.sum())
                if n:
                    out["dump_" + cl] = {
                        "n": n,
                        "rgb": [round(float(x), 1) for x in rd[..., :3][mm].mean(0, dtype=np.float64)],
                        "v5": [round(float(x), 1) for x in r5[..., :3][mm].mean(0, dtype=np.float64)],
                        "v6": [round(float(x), 1) for x in r6[..., :3][mm].mean(0, dtype=np.float64)],
                        "v6_azules": int((m6["azul"] & mm).sum()),
                        "v6_gris": int((m6["gris"] & mm).sum()),
                        "v6_blancos": int((m6["blanco"] & mm).sum()),
                        "v5_blancos": int((m5["blanco"] & mm).sum()),
                        "v6_rojos": int((m6["rojo"] & mm).sum()),
                    }
            res.setdefault(mat, {})[p] = out
        res[mat]["_todo"] = {"dump": {k: v["n"] for k, v in probe.clases(rd)[0].items() if isinstance(v, dict)},
                             "v5": {k: v["n"] for k, v in probe.clases(r5)[0].items() if isinstance(v, dict)},
                             "v6": {k: v["n"] for k, v in probe.clases(r6)[0].items() if isinstance(v, dict)}}
        with open(os.path.join(a.out, "%s_v6.png" % mat), "wb") as fh:
            fh.write(probe.textures.png_encode(r6))
    with open(os.path.join(a.out, "diag_piezas.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)

    for mat in ("mat0", "mat1"):
        print("==", mat)
        for p, o in res[mat].items():
            if p == "_todo":
                print("  todo dump:", {k: v for k, v in o["dump"].items() if v})
                print("  todo v5  :", {k: v for k, v in o["v5"].items() if v})
                print("  todo v6  :", {k: v for k, v in o["v6"].items() if v})
                continue
            print("  %-14s texeles %6d" % (p, o["texeles"]))
            for k, v in o.items():
                if k.startswith("dump_"):
                    print("     %s n=%6d rgb=%s -> v5 %s -> v6 %s  (v6 azul %d gris %d blanco %d rojo %d | v5 blanco %d)"
                          % (k, v["n"], v["rgb"], v["v5"], v["v6"], v["v6_azules"], v["v6_gris"],
                             v["v6_blancos"], v["v6_rojos"], v["v5_blancos"]))

if __name__ == "__main__":
    main()
