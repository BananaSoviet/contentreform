#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render plano del g1m de Gyarados con el albedo muestreado en las UV.

No es el motor del juego: es una comprobacion visual de que el color que tiene
la textura cae en la pieza correcta (z-buffer, lambert suave, uv*w % w).
Escribe PNG frontal y lateral de dump y del build.
"""
import os, sys
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, KIT)
import piezas as PZ  # noqa: E402
import probe  # noqa: E402

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
MATS = {0: 0x68f55f96, 1: 0xfd33cf35}   # material -> g1t albedo


def rasteriza(tri2d, w, h, z, color, img, zbuf):
    """tri2d: 3 x 2 en pixeles; z: 3 profundidades (mayor = mas cerca)."""
    x0 = max(int(np.floor(tri2d[:, 0].min())), 0)
    x1 = min(int(np.ceil(tri2d[:, 0].max())), w - 1)
    y0 = max(int(np.floor(tri2d[:, 1].min())), 0)
    y1 = min(int(np.ceil(tri2d[:, 1].max())), h - 1)
    if x1 < x0 or y1 < y0:
        return
    xs = np.arange(x0, x1 + 1) + 0.5
    ys = np.arange(y0, y1 + 1) + 0.5
    X, Y = np.meshgrid(xs, ys)
    (xa, ya), (xb, yb), (xc, yc) = tri2d
    den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
    if abs(den) < 1e-9:
        return
    wa = ((yb - yc) * (X - xc) + (xc - xb) * (Y - yc)) / den
    wb = ((yc - ya) * (X - xc) + (xa - xc) * (Y - yc)) / den
    wc = 1.0 - wa - wb
    m = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6)
    if not m.any():
        return
    zz = wa * z[0] + wb * z[1] + wc * z[2]
    sub = zbuf[y0:y1 + 1, x0:x1 + 1]
    vis = m & (zz > sub)
    if not vis.any():
        return
    sub[vis] = zz[vis]
    img[y0:y1 + 1, x0:x1 + 1][vis] = color


def render(mallas, albedos, vista, size=900):
    """vista: 'frente' (x,y) mirando desde +z; 'lado' (z,y) mirando desde +x."""
    pts = np.concatenate([m["pos"] for m in mallas.values()])
    if vista == "frente":
        u_i, v_i, d_i, sgn = 0, 1, 2, 1.0
    elif vista == "lado":
        u_i, v_i, d_i, sgn = 2, 1, 0, 1.0
    else:
        u_i, v_i, d_i, sgn = 0, 2, 1, 1.0
    umin, umax = pts[:, u_i].min(), pts[:, u_i].max()
    vmin, vmax = pts[:, v_i].min(), pts[:, v_i].max()
    esc = (size - 20) / max(umax - umin, vmax - vmin)
    img = np.zeros((size, size, 3), np.uint8)
    img[:] = (24, 28, 34)
    zbuf = np.full((size, size), -1e18, np.float32)
    luz = np.array([0.35, 0.55, 0.76], np.float64)
    luz = luz / np.linalg.norm(luz)
    for si, m in mallas.items():
        mat = int(m.get("material", 0))
        alb = albedos.get(mat)
        if alb is None:
            continue
        H, W = alb.shape[:2]
        pos, uv, idx = m["pos"], m["uv"], m["idx"]
        for t in idx:
            p = pos[t]
            e1 = p[1] - p[0]
            e2 = p[2] - p[0]
            n = np.cross(e1, e2)
            nn = np.linalg.norm(n)
            lam = 0.72 + 0.28 * abs(float(n @ luz) / nn) if nn > 0 else 0.85
            tuv = uv[t] % 1.0
            px = np.clip((tuv[:, 0] * W).astype(int), 0, W - 1)
            py = np.clip((tuv[:, 1] * H).astype(int), 0, H - 1)
            col = alb[py, px, :3].astype(np.float64).mean(0) * lam
            col = tuple(int(min(255, max(0, round(c)))) for c in col)
            tri = np.empty((3, 2))
            tri[:, 0] = 10 + (p[:, u_i] - umin) * esc
            tri[:, 1] = size - 10 - (p[:, v_i] - vmin) * esc
            z = p[:, d_i] * sgn
            rasteriza(tri, size, size, z, col, img, zbuf)
    return img


def albedos_de(fdata_path):
    out = {}
    for mat, h in MATS.items():
        rgba, _, _ = probe.mip0_rgba(probe.read_g1t(fdata_path, h)[0])
        out[mat] = rgba
    return out


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
    ap.add_argument("--v6", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    dump_fdata = os.path.join(a.romfs, *REL.split("/"))
    g1m = PZ.leer_entrada(a.romfs, REL, G1M)
    mallas = PZ.mallas(g1m)
    print("submallas:", {k: (len(m["pos"]), len(m["idx"]), m.get("material")) for k, m in mallas.items()})
    al_d = albedos_de(dump_fdata)
    al_6 = albedos_de(a.v6)
    for nom, al in (("dump", al_d), ("v6", al_6)):
        for vista in ("frente", "lado"):
            img = render(mallas, al, vista)
            ruta = os.path.join(a.out, "render_%s_%s.png" % (nom, vista))
            with open(ruta, "wb") as fh:
                fh.write(probe.textures.png_encode(np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])))
            print("escrito", ruta)


if __name__ == "__main__":
    main()
