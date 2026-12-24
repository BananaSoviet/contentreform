#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda ronda 4: lee los g1t de Gyarados del dump y del build v5, mide clases y guarda PNG.

Uso (con PYTHONPATH del repo y de build/t_e2e9b03f/pylib):
  python probe.py --romfs <romfs> --build <payload/.../0x738d2a35.fdata> --out <dir>
"""
import os, sys, json, hashlib
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, g1t, textures

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1TS = {
    "cabeza0": 0x68f55f96,
    "cabeza1": 0x255da9c0,
    "sombra":  0xb25fcecf,
    "cuerpo0": 0xfd33cf35,
    "cuerpo1": 0xb99c195f,
}

def read_g1t(path, h):
    e = fdata.find_entry(path, h)
    if e is None:
        raise SystemExit("no existe 0x%08x en %s" % (h, path))
    d = fdata.read_entry_from(path, e)
    gf = g1t.parse(d, source_name=path)
    return gf, d

def mip0_rgba(gf):
    t = gf.textures[0]
    fmt = t.format
    raw = gf.payload(t)
    lay = t.mip_layout()
    off, w, h, ocupado = lay[0]
    datos = raw[off:off + ocupado]
    return textures.decode_rgba(datos, t.width, t.height, fmt), t.width, t.height

def hsv(rgb):
    a = rgb.astype(np.float32) / 255.0
    mx = a.max(-1); mn = a.min(-1); d = mx - mn
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    h = np.zeros_like(mx)
    m = d > 1e-6
    rr = m & (mx == r); gg = m & (mx == g) & ~rr; bb = m & (mx == b) & ~rr & ~gg
    h[rr] = ((g[rr] - b[rr]) / d[rr]) % 6.0
    h[gg] = (b[gg] - r[gg]) / d[gg] + 2.0
    h[bb] = (r[bb] - g[bb]) / d[bb] + 4.0
    h = h * 60.0
    s = np.where(mx > 1e-6, d / np.maximum(mx, 1e-6), 0.0)
    return h, s, mx

def clases(rgba):
    """Clases por color, a la vista: recuento y RGB medio."""
    rgb = rgba[..., :3]
    h, s, v = hsv(rgb)
    op = rgba[..., 3] > 0
    out = {}
    azul = op & (s >= 0.12) & (h >= 150) & (h < 255) & (v >= 0.10)
    azul_osc = azul & (v < 0.70)
    azul_claro = azul & (v >= 0.70)
    blanco = op & (s < 0.12) & (v >= 0.70) & (rgb[..., 2] >= rgb[..., 0] - 4)
    gris = op & (s < 0.12) & (v >= 0.35) & (v < 0.70)
    crema = op & (s >= 0.12) & (h >= 20) & (h < 75) & (v >= 0.5)
    rojo = op & ((h < 20) | (h >= 340)) & (s >= 0.25)
    resto = op & ~(azul | blanco | gris | crema | rojo)
    for nom, m in (("azul_oscuro", azul_osc), ("azul_claro", azul_claro), ("blanco", blanco),
                   ("gris", gris), ("crema", crema), ("rojo", rojo), ("resto", resto)):
        n = int(m.sum())
        out[nom] = {"n": n, "rgb": [round(float(x), 1) for x in rgb[m].mean(0, dtype=np.float64)] if n else None}
    out["transparentes"] = int((~op).sum())
    return out, {"azul": azul, "azul_oscuro": azul_osc, "azul_claro": azul_claro, "blanco": blanco,
                 "gris": gris, "crema": crema, "rojo": rojo, "resto": resto}

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--build", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dump_fdata = os.path.join(a.romfs, *REL.split("/"))
    res = {}
    for nom, h in G1TS.items():
        gf_d, dbytes = read_g1t(dump_fdata, h)
        gf_v, _ = read_g1t(a.build, h)
        rd, w, ht = mip0_rgba(gf_d)
        rv, _, _ = mip0_rgba(gf_v)
        cd, md = clases(rd)
        cv, mv = clases(rv)
        res[nom] = {"hash": "0x%08x" % h, "dump": cd, "v5": cv,
                    "sha256_dump_g1t": hashlib.sha256(dbytes).hexdigest()}
        # PNG del dump y del v5 (mip0)
        with open(os.path.join(a.out, "dump_%s.png" % nom), "wb") as fh:
            fh.write(textures.png_encode(rd))
        with open(os.path.join(a.out, "v5_%s.png" % nom), "wb") as fh:
            fh.write(textures.png_encode(rv))
        # cruce: que paso con cada texel azul del dump
        cruce = {}
        for cl in ("azul_oscuro", "azul_claro", "blanco", "gris", "crema", "rojo", "resto"):
            m = md[cl]
            n = int(m.sum())
            cruce[cl] = {"n": n, "rgb_v5": [round(float(x), 1) for x in rv[..., :3][m].mean(0, dtype=np.float64)] if n else None}
        res[nom]["cruce_dump_a_v5"] = cruce
        print(nom, "0x%08x" % h)
        for et, c in (("dump", cd), ("v5", cv)):
            print("  ", et, {k: (v["n"], v["rgb"]) for k, v in c.items() if isinstance(v, dict) and v["n"]})
        print("   cruce:", {k: (v["n"], v["rgb_v5"]) for k, v in cruce.items() if v["n"]})
    with open(os.path.join(a.out, "probe.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    print("escrito", os.path.join(a.out, "probe.json"))

if __name__ == "__main__":
    main()
