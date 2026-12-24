#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mapa de piezas sobre el modelo: cada pieza anatomica de la receta v5 pintada
con un color de depuracion en su huella UV y renderizada (frente/lado). Sirve
para decir "que pieza es que" en el informe."""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import render_modelo as R  # noqa: E402
import probe  # noqa: E402

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import piezas as PZ  # noqa: E402

COLORES = {
    "corona": (255, 0, 255), "cabeza": (0, 255, 0), "frillo": (0, 255, 255),
    "mandibulas": (255, 136, 0), "boca_fondo": (136, 68, 0), "espigas": (255, 255, 0),
    "aleta_mejilla": (0, 64, 255), "aleta_dorsal": (0, 160, 255), "aleta_cola": (0, 255, 128),
    "cuerpo": (255, 0, 0), "boca_dientes": (255, 255, 255), "bigotes": (136, 0, 255),
}


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--receta-v5", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rec5 = json.load(open(a.receta_v5, encoding="utf-8"))
    defs = rec5["piezas"]["definiciones"]
    g1m = PZ.leer_entrada(a.romfs, R.REL, int(rec5["piezas"]["g1m"], 16))
    masks = PZ.mascaras_por_pieza(g1m, defs, 1024, 1024, dilatar=0)
    mallas = PZ.mallas(g1m)
    img = {0: np.full((1024, 1024, 4), 30, np.uint8), 1: np.full((1024, 1024, 4), 30, np.uint8)}
    for k in img:
        img[k][..., 3] = 255
    for nom, m in masks.items():
        col = COLORES.get(nom, (200, 200, 200))
        for k in (0, 1):
            img[k][m, :3] = col
    for vista in ("frente", "lado"):
        out = R.render(mallas, img, vista)
        ruta = os.path.join(a.out, "piezas_%s.png" % vista)
        with open(ruta, "wb") as fh:
            fh.write(probe.textures.png_encode(np.dstack([out, np.full(out.shape[:2], 255, np.uint8)])))
        print("escrito", ruta)
    print("leyenda:", COLORES)


if __name__ == "__main__":
    main()
