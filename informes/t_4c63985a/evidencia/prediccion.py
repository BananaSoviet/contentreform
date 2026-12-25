#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_4c63985a: prediccion por pieza del color que muestrearia cada una.

Aritmetica sobre textura (v7) y UV del g1m; NO es un render del juego ni vale
como prueba de pantalla. Por pieza (definiciones de
informes/t_38d2d865/evidencia/receta_v5.json, solo diagnostico) muestrea el
atlas con peso por area 3D en:
  - 'actual': el atlas que usa hoy cada submalla (mat0 -> 0x68f55f96;
              mat1 -> 0xfd33cf35)
  - 'tras_cambiar_mat1': sub0 y sub2 pasan a leer el atlas de mat1
              (0xfd33cf35); sub1 y sub5 no cambian.
Clases = colores de la paleta v7 (rojo, coral, granate, crema, blanco).

Uso: .venv/Scripts/python.exe informes/t_4c63985a/evidencia/prediccion.py
"""
import os
import sys
import json
import argparse
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piezas as PZ      # noqa: E402
import uv_mat1 as U      # noqa: E402
from pokopia import fdata  # noqa: E402

G1M = 0x709613eb
ATL_HEAD, ATL_BODY = 0x68f55f96, 0xfd33cf35
V7 = os.path.join(KIT, "build", "shinydex-gyarados", "payload",
                  "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x738d2a35.fdata")
V5 = os.path.join(KIT, "informes", "t_38d2d865", "evidencia", "receta_v5.json")


def sample_area(al, uv, tris, pos):
    """Devuelve (clases_pct, media_rgb, area_total)."""
    e1 = pos[tris[:, 1]] - pos[tris[:, 0]]
    e2 = pos[tris[:, 2]] - pos[tris[:, 0]]
    area = 0.5 * np.linalg.norm(np.cross(e1, e2), axis=1) + 1e-12
    pts = np.concatenate([
        (uv[tris[:, 0]] + uv[tris[:, 1]] + uv[tris[:, 2]]) / 3.0,
        (uv[tris[:, 0]] + uv[tris[:, 1]]) / 2.0,
        (uv[tris[:, 1]] + uv[tris[:, 2]]) / 2.0,
        (uv[tris[:, 2]] + uv[tris[:, 0]]) / 2.0,
        uv[tris[:, 0]], uv[tris[:, 1]], uv[tris[:, 2]],
    ])
    w = np.concatenate([area / 3.0] + [area / 6.0] * 3 + [area / 18.0] * 3)
    rgb = U.sample(al, pts)
    cl, nom, _ = U.clases(rgb)
    wsum = {}
    for ci, wi in zip(cl, w):
        wsum[ci] = wsum.get(ci, 0.0) + float(wi)
    tot = sum(wsum.values())
    pct = {nom[int(k)]: round(100.0 * v / tot, 1)
           for k, v in sorted(wsum.items(), key=lambda kv: -kv[1])}
    med = (rgb.astype(np.float64) * w[:, None]).sum(0) / w.sum()
    return pct, [round(float(x), 1) for x in med], float(area.sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fdata", default=V7)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "prediccion.json"))
    a = ap.parse_args()
    blob = fdata.read_entry_from(a.fdata, fdata.find_entry(a.fdata, G1M))
    mallas = PZ.mallas(blob)
    v5 = json.load(open(V5, encoding="utf-8"))
    comp = {si: PZ.componentes(m["idx"]) for si, m in mallas.items()}
    pieza_de = {}
    for nombre, d in v5["piezas"]["definiciones"].items():
        si = int(d["submalla"])
        for rt in d["raices"]:
            pieza_de[(si, int(rt))] = nombre
    alb = {ATL_HEAD: U.load_tex(a.fdata, ATL_HEAD)[..., :3],
           ATL_BODY: U.load_tex(a.fdata, ATL_BODY)[..., :3]}

    res = {}
    print("%-14s %2s %8s  %-34s -> %s" % ("pieza", "sm", "area", "ACTUAL (atlas/clases%)",
                                          "TRAS sub0/sub2->mat1"))
    for nombre, d in v5["piezas"]["definiciones"].items():
        si = int(d["submalla"])
        m = mallas[si]
        if si in (3, 4):
            continue
        pos, uv, idx = m["pos"], m["uv"], m["idx"]
        raiz_tri = np.array([comp[si][t[0]] for t in idx])
        sel = np.isin(raiz_tri, [int(r) for r in d["raices"]])
        tris = idx[sel]
        if len(tris) == 0:
            print("%-14s %2d  (sin triangulos)" % (nombre, si))
            continue
        actual = ATL_HEAD if si in (0, 2) else ATL_BODY
        pct_a, med_a, area = sample_area(alb[actual], uv, tris, pos)
        pct_b, med_b, _ = sample_area(alb[ATL_BODY], uv, tris, pos)
        res[nombre] = {"sub": si, "area": round(area, 1),
                       "actual": {"atlas": "0x%08x" % actual, "clases_pct": pct_a,
                                  "media_rgb": med_a},
                       "tras_mat1": {"atlas": "0x%08x" % ATL_BODY, "clases_pct": pct_b,
                                     "media_rgb": med_b}}
        print("%-14s %2d %8.0f  %s %-28s -> %s %s" % (
            nombre, si, area, "0x%08x" % actual, json.dumps(pct_a, ensure_ascii=False),
            "0x%08x" % ATL_BODY, json.dumps(pct_b, ensure_ascii=False)))
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    print("escrito", a.out)


if __name__ == "__main__":
    main()
