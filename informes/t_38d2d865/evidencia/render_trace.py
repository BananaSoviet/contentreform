#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render con traza: para cada pixel visible guarda submalla/tri/texel/color. Informa de donde salen los blancos de v6."""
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


def rasteriza(tri2d, w, h, z, col, img, zbuf, ids, zid):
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
    img[y0:y1 + 1, x0:x1 + 1][vis] = col
    ids[y0:y1 + 1, x0:x1 + 1][vis] = zid


def render(mallas, albedos, vista, size=900):
    pts = np.concatenate([m["pos"] for m in mallas.values()])
    if vista == "frente":
        u_i, v_i, d_i, sgn = 0, 1, 2, 1.0
    else:
        u_i, v_i, d_i, sgn = 2, 1, 0, 1.0
    umin, umax = pts[:, u_i].min(), pts[:, u_i].max()
    vmin, vmax = pts[:, v_i].min(), pts[:, v_i].max()
    esc = (size - 20) / max(umax - umin, vmax - vmin)
    img = np.zeros((size, size, 3), np.uint8)
    img[:] = (24, 28, 34)
    ids = np.full((size, size), -1, np.int64)
    meta = {}
    zbuf = np.full((size, size), -1e18, np.float32)
    luz = np.array([0.35, 0.55, 0.76])
    luz = luz / np.linalg.norm(luz)
    for si, m in mallas.items():
        mat = int(m.get("material", 0))
        if mat not in albedos:
            continue
        H, W = albedos[mat][0].shape[:2]
        pos, uv, idx = m["pos"], m["uv"], m["idx"]
        for ti, t in enumerate(idx):
            p = pos[t]
            e1 = p[1] - p[0]
            e2 = p[2] - p[0]
            n = np.cross(e1, e2)
            nn = np.linalg.norm(n)
            lam = 0.72 + 0.28 * abs(float(n @ luz) / nn) if nn > 0 else 0.85
            tuv = uv[t] % 1.0
            px = np.clip((tuv[:, 0] * W).astype(int), 0, W - 1)
            py = np.clip((tuv[:, 1] * H).astype(int), 0, H - 1)
            cd = albedos[mat][0][py, px, :3].astype(np.float64)
            c6 = albedos[mat][1][py, px, :3].astype(np.float64)
            col = (c6.mean(0) * lam).round().astype(int)
            zid = len(meta)
            meta[zid] = {"sm": si, "tri": ti, "mat": mat,
                         "tuv": tuv.round(3).tolist(),
                         "texel": [(int(a), int(b)) for a, b in zip(px, py)],
                         "cd": cd.round(0).astype(int).tolist(),
                         "c6": c6.round(0).astype(int).tolist(),
                         "col": col.tolist()}
            tri = np.empty((3, 2))
            tri[:, 0] = 10 + (p[:, u_i] - umin) * esc
            tri[:, 1] = size - 10 - (p[:, v_i] - vmin) * esc
            z = p[:, d_i] * sgn
            rasteriza(tri, size, size, z, col, img, zbuf, ids, zid)
    return img, ids, meta


def main():
    g1m = PZ.leer_entrada(ROMFS, REL, G1M)
    mallas = PZ.mallas(g1m)
    comp = {si: PZ.componentes(m["idx"]) for si, m in mallas.items()}
    alb = {}
    for mat, h in MATS.items():
        alb[mat] = (probe.mip0_rgba(probe.read_g1t(os.path.join(ROMFS, *REL.split("/")), h)[0])[0][..., :3],
                    probe.mip0_rgba(probe.read_g1t(V6, h)[0])[0][..., :3])
    img, ids, meta = render(mallas, alb, "lado")
    # stats por submalla/tri: cuantos pixeles blancos en v6 y que dump color tenian
    from collections import Counter
    c = Counter()
    for y, x in zip(*np.nonzero(ids >= 0)):
        zid = int(ids[y, x])
        col = img[y, x]
        if col.min() > 170 and abs(int(col[0]) - int(col[1])) < 25 and abs(int(col[1]) - int(col[2])) < 25:
            m = meta[zid]
            comp_root = int(comp[m["sm"]][mallas[m["sm"]]["idx"][m["tri"]][0]])
            key = (m["sm"], comp_root, tuple(np.mean(m["cd"], 0).round(-1).astype(int).tolist()),
                   tuple(np.mean(m["c6"], 0).round(-1).astype(int).tolist()),
                   tuple(m["texel"][0]))
            c[key] += 1
    print("blancos v6 por (sm, root, dump_rgb, v6_rgb, texel_v0):")
    for k, v in c.most_common(25):
        print("  %s -> %d px" % (k, v))
    print("total blancos v6:", sum(c.values()))


if __name__ == "__main__":
    main()
