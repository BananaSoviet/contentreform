#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Auditoria texel a texel: huella UV real de TODO el g1m (todas las submallas) por material,
clases de color en dump vs build, y desglose por pieza anatomica de la receta v5 (solo diagnostico)."""
import os, sys, json
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, KIT)
import piezas as PZ
import probe

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
MATS = {0: [0x68f55f96, 0x255da9c0], 1: [0xfd33cf35, 0xb99c195f]}
PALETA = {"rojo_cuerpo": (239, 53, 58), "azul_claro": (52, 181, 233), "azul_oscuro": (25, 97, 148),
          "blanco": (214, 217, 214), "gris": (173, 176, 173),
          "boca": (129, 50, 55), "lengua": (225, 123, 118), "crema": (228, 215, 126)}


def clases(rgba, tol=55.0):
    c = rgba[..., :3].astype(np.float32)
    nom = list(PALETA)
    cen = np.array([PALETA[n] for n in nom], np.float32)
    dd = ((c[..., None, :] - cen) ** 2).sum(-1)
    k = dd.argmin(-1)
    k[dd.min(-1) > tol ** 2] = len(nom)
    return k, np.array(nom + ["otro"])


def resumen(k, nombres, sel):
    out = {}
    for i, n in enumerate(nombres):
        c = int((sel & (k == i)).sum())
        if c:
            out[n] = c
    return out


def main():
    build = sys.argv[1]
    rec_v5 = json.load(open(sys.argv[2], encoding="utf-8"))
    g1m = PZ.leer_entrada(ROMFS, REL, G1M)
    ms = PZ.mallas(g1m)
    comp = {si: PZ.componentes(m["idx"]) for si, m in ms.items()}
    # huella UV por material (todas las submallas de ese material), mod 1
    huella = {}
    for si, m in ms.items():
        mat = m["material"]
        if mat not in MATS:
            continue
        w = h = 1024
        mk = PZ.rasteriza(m["uv"], m["idx"], w, h)
        huella[mat] = huella.get(mat, np.zeros((h, w), bool)) | mk
    # piezas v5 (diagnostico)
    pz = {}
    for nombre, d in rec_v5["piezas"]["definiciones"].items():
        si = int(d["submalla"])
        m = ms[si]
        troot = comp[si][m["idx"][:, 0]]
        tris = m["idx"][np.isin(troot, d["raices"])]
        pz[nombre] = (si, m["material"], PZ.rasteriza(m["uv"], tris, 1024, 1024))
    salida = {}
    for mat, hashes in MATS.items():
        for hh in hashes:
            ruta_d = os.path.join(ROMFS, *REL.split("/"))
            ruta_b = os.path.join(build, "payload", *REL.split("/"))
            fd = probe.mip0_rgba(probe.read_g1t(ruta_d, hh)[0])[0]
            fb = probe.mip0_rgba(probe.read_g1t(ruta_b, hh)[0])[0]
            kd, nom = clases(fd)
            kb, _ = clases(fb)
            H = huella[mat]
            fila = {"mat": mat, "g1t": "0x%08x" % hh, "huella_px": int(H.sum()),
                    "dump_huella": resumen(kd, nom, H), "build_huella": resumen(kb, nom, H),
                    "dump_total": resumen(kd, nom, np.ones_like(H)),
                    "build_total": resumen(kb, nom, np.ones_like(H)),
                    "piezas": {}}
            for nombre, (si, mmat, mk) in pz.items():
                if mmat != mat:
                    continue
                if not mk.any():
                    continue
                rgb_b = fb[..., :3][mk].astype(np.float64)
                rojo = np.array([239.0, 53.0, 58.0])
                dev = np.abs(rgb_b - rojo).max(1)
                unif = {"pct_rojo_pm2": round(100.0 * float((dev <= 2.0).sum()) / len(dev), 2),
                        "pct_rojo_pm4": round(100.0 * float((dev <= 4.0).sum()) / len(dev), 2),
                        "max_dev": round(float(dev.max()), 1),
                        "moda": [int(x) for x in np.bincount(rgb_b[:, 0].astype(int)).argmax().item() for _ in range(1)][0] if False else None}
                rgb_d = fd[..., :3][mk].astype(np.float64)
                fila["piezas"][nombre] = {
                    "submalla": si, "px": int(mk.sum()),
                    "dump_clases": resumen(kd, nom, mk), "build_clases": resumen(kb, nom, mk),
                    "build_media": [round(float(x), 1) for x in rgb_b.mean(0)],
                    "build_p90": [round(float(x), 1) for x in np.percentile(rgb_b, 90, axis=0)],
                    "dump_media": [round(float(x), 1) for x in rgb_d.mean(0)],
                    "uniformidad_rojo": unif,
                }
            salida["%s_%08x" % ("mat%d" % mat, hh)] = fila
    with open(sys.argv[3], "w", encoding="utf-8") as fh:
        json.dump(salida, fh, indent=1)
    for k, f in salida.items():
        print("==", k, "huella", f["huella_px"])
        print("  dump huella:", f["dump_huella"])
        print("  build huella:", f["build_huella"])
        print("  build total:", f["build_total"])
        for n, p in f["piezas"].items():
            print("   %-14s px%7d dump %s -> build %s media %s uniformidad %s"
                  % (n, p["px"], p["dump_clases"], p["build_clases"], p["build_media"], p["uniformidad_rojo"]))


if __name__ == "__main__":
    main()
