#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Traza los pixeles blancos/grises del render v6: que triangulo, submalla, UV y texel."""
import os, sys, json
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, KIT)
import piezas as PZ
import probe

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
MATS = {0: 0x68f55f96, 1: 0xfd33cf35}
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
V6 = r"C:/Proyectos/dev/contentreform-kit/build/shinydex-gyarados/payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"


def clasifica(rgb):
    pal = {"rojo": (239, 53, 58), "azul": (52, 181, 233), "azul_osc": (25, 97, 148),
           "blanco": (235, 235, 235), "crema": (228, 215, 126)}
    nom = list(pal)
    c = np.array([pal[n] for n in nom], np.float32)
    d = ((rgb[..., None, :].astype(np.float32) - c) ** 2).sum(-1)
    k = d.argmin(-1)
    k[d.min(-1) > 60 ** 2] = len(nom)
    return np.array(nom + ["otro"])[k]


def main():
    g1m = PZ.leer_entrada(ROMFS, REL, G1M)
    mallas = PZ.mallas(g1m)
    alb = {}
    for mat, h in MATS.items():
        alb[mat] = (probe.mip0_rgba(probe.read_g1t(os.path.join(ROMFS, *REL.split("/")), h)[0])[0][..., :3],
                    probe.mip0_rgba(probe.read_g1t(V6, h)[0])[0][..., :3])
    # por submalla y componente: cuantos pixeles UV caen en texeles que en dump eran azul* y en v6 blanco
    res = []
    for si, m in mallas.items():
        mat = m["material"]
        if mat not in alb:
            res.append({"submalla": si, "material": mat, "nota": "skip (sin albedo en render)"})
            continue
        H, W = alb[mat][0].shape[:2]
        pos, uv, idx = m["pos"], m["uv"], m["idx"]
        comp = PZ.componentes(idx)
        troot = comp[idx[:, 0]]
        for rt in sorted(set(troot.tolist())):
            tris = idx[troot == rt]
            # muestrea UV de los vertices y un punto medio de cada triangulo
            pts = np.concatenate([uv[tris].reshape(-1, 2),
                                  uv[tris].mean(1) * 0.0 + uv[tris].mean(1)])
            px = np.clip((np.mod(pts[:, 0], 1.0) * W).astype(int), 0, W - 1)
            py = np.clip((np.mod(pts[:, 1], 1.0) * H).astype(int), 0, H - 1)
            cd = alb[mat][0][py, px]
            c6 = alb[mat][1][py, px]
            kd = clasifica(cd)
            k6 = clasifica(c6)
            azul_d = np.isin(kd, ["azul", "azul_osc"])
            blanco_6 = k6 == "blanco"
            res.append({"submalla": si, "material": mat, "root": int(rt),
                        "tris": int(len(tris)),
                        "muestras": int(len(pts)),
                        "dump_azul": int(azul_d.sum()),
                        "v6_blanco": int(blanco_6.sum()),
                        "azul_a_blanco": int((azul_d & blanco_6).sum()),
                        "uv_x": [round(float(np.mod(uv[np.unique(tris)][:, 0], 1).min()), 3),
                                 round(float(np.mod(uv[np.unique(tris)][:, 0], 1).max()), 3)],
                        "uv_y": [round(float(np.mod(uv[np.unique(tris)][:, 1], 1).min()), 3),
                                 round(float(np.mod(uv[np.unique(tris)][:, 1], 1).max()), 3)],
                        "pos_x": [round(float(pos[np.unique(tris)][:, 0].min()), 2),
                                  round(float(pos[np.unique(tris)][:, 0].max()), 2)],
                        "pos_y": [round(float(pos[np.unique(tris)][:, 1].min()), 2),
                                  round(float(pos[np.unique(tris)][:, 1].max()), 2)],
                        "pos_z": [round(float(pos[np.unique(tris)][:, 2].min()), 2),
                                  round(float(pos[np.unique(tris)][:, 2].max()), 2)]})
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)
    bad = [r for r in res if r.get("azul_a_blanco", 0) > 0]
    print("componentes con azul->blanco:", len(bad))
    for r in sorted(bad, key=lambda r: -r["azul_a_blanco"]):
        print("SM%d mat%d root %5d tris %4d m %5d dump_azul %5d v6_blanco %5d azul->blanco %5d  uv_x %s uv_y %s"
              % (r["submalla"], r["material"], r["root"], r["tris"], r["muestras"],
                 r["dump_azul"], r["v6_blanco"], r["azul_a_blanco"], r["uv_x"], r["uv_y"]))


if __name__ == "__main__":
    main()
