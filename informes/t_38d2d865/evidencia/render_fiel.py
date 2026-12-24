#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render del g1m de Gyarados con mapeo de textura real (UV por pixel) y auditoria de lo visible.

- Usa los 4 materiales del g1m (submallas 0..5): 0->0x68f55f96, 1->0xfd33cf35,
  2->0xe49f318e, 3->0x5e4ffa24 (los 256x256 son los ojos; se cogen del mismo fdata).
- Vistas: frente, lado, trescuartos (giro 35 grados en Y).
- Guarda PNG por variante y un JSON con, por pieza anatomica (definiciones de la receta v5,
  solo diagnostico), cuantos pixeles visibles caen en cada clase de color y cuanto valen.
"""
import os, sys, json, argparse
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, KIT)
import piezas as PZ
import probe

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
MATS = {0: 0x68f55f96, 1: 0xfd33cf35, 2: 0xe49f318e, 3: 0x5e4ffa24}
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
PAL = {"rojo_cuerpo": (239, 53, 58), "azul": (52, 181, 233), "azul_oscuro": (25, 97, 148),
       "blanco": (240, 240, 240), "gris": (180, 180, 180), "crema": (228, 215, 126),
       "boca": (129, 50, 55), "lengua": (225, 123, 118)}


def clases(rgb):
    nom = list(PAL)
    c = np.array([PAL[n] for n in nom], np.float32)
    d = ((rgb.astype(np.float32)[..., None, :] - c) ** 2).sum(-1)
    k = d.argmin(-1)
    k[d.min(-1) > 60 ** 2] = len(nom)
    return k, nom + ["otro"]


def render(mallas, albedos, vista, size=900):
    pts = np.concatenate([m["pos"] for m in mallas.values()])
    # giro opcional en Y
    ang = 0.0
    if vista == "trescuartos":
        ang = np.deg2rad(-35.0)
    ca, sa = np.cos(ang), np.sin(ang)
    def xf(p):
        if ang == 0.0:
            return p
        q = p.copy()
        q[:, 0] = p[:, 0] * ca + p[:, 2] * sa
        q[:, 2] = -p[:, 0] * sa + p[:, 2] * ca
        return q
    P = xf(pts)
    if vista == "lado":
        u_i, v_i, d_i = 2, 1, 0        # desde +x: se ven (z, y), profundidad x
    else:
        u_i, v_i, d_i = 0, 1, 2        # desde +z: se ven (x, y), profundidad z
    umin, umax = P[:, u_i].min(), P[:, u_i].max()
    vmin, vmax = P[:, v_i].min(), P[:, v_i].max()
    esc = (size - 20) / max(umax - umin, vmax - vmin)
    img = np.zeros((size, size, 3), np.uint8)
    img[:] = (24, 28, 34)
    ids = np.full((size, size), -1, np.int64)
    raw = np.zeros((size, size, 3), np.uint8)
    meta = {}
    zbuf = np.full((size, size), -1e18, np.float32)
    luz = np.array([0.35, 0.55, 0.76]); luz = luz / np.linalg.norm(luz)
    for si, m in mallas.items():
        mat = int(m["material"])
        if mat not in albedos:
            continue
        alb = albedos[mat]  # (H,W,3) uint8
        H, W = alb.shape[:2]
        pos, uv, idx = xf(m["pos"]), m["uv"], m["idx"]
        for ti, t in enumerate(idx):
            p = pos[t]
            e1 = p[1] - p[0]; e2 = p[2] - p[0]
            n = np.cross(e1, e2); nn = np.linalg.norm(n)
            lam = 0.72 + 0.28 * abs(float(n @ luz) / nn) if nn > 0 else 0.85
            tri = np.empty((3, 2))
            tri[:, 0] = 10 + (p[:, u_i] - umin) * esc
            tri[:, 1] = size - 10 - (p[:, v_i] - vmin) * esc
            z = p[:, d_i]
            x0 = max(int(np.floor(tri[:, 0].min())), 0); x1 = min(int(np.ceil(tri[:, 0].max())), size - 1)
            y0 = max(int(np.floor(tri[:, 1].min())), 0); y1 = min(int(np.ceil(tri[:, 1].max())), size - 1)
            if x1 < x0 or y1 < y0:
                continue
            xs = np.arange(x0, x1 + 1) + 0.5; ys = np.arange(y0, y1 + 1) + 0.5
            X, Y = np.meshgrid(xs, ys)
            (xa, ya), (xb, yb), (xc, yc) = tri
            den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc)
            if abs(den) < 1e-9:
                continue
            wa = ((yb - yc) * (X - xc) + (xc - xb) * (Y - yc)) / den
            wb = ((yc - ya) * (X - xc) + (xa - xc) * (Y - yc)) / den
            wc = 1.0 - wa - wb
            ms = (wa >= -1e-6) & (wb >= -1e-6) & (wc >= -1e-6)
            if not ms.any():
                continue
            zz = wa * z[0] + wb * z[1] + wc * z[2]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            vis = ms & (zz > sub)
            if not vis.any():
                continue
            uvt = uv[t]
            uu = (wa * uvt[0, 0] + wb * uvt[1, 0] + wc * uvt[2, 0]) % 1.0
            vv = (wa * uvt[0, 1] + wb * uvt[1, 1] + wc * uvt[2, 1]) % 1.0
            px = np.clip((uu * W).astype(int), 0, W - 1)
            py = np.clip((vv * H).astype(int), 0, H - 1)
            al = alb[py, px]
            col = np.clip(np.rint(al.astype(np.float32) * lam), 0, 255).astype(np.uint8)
            sub[vis] = zz[vis]
            reg = (slice(y0, y1 + 1), slice(x0, x1 + 1))
            img[reg][vis] = col[vis]
            raw[reg][vis] = al[vis]
            ids[reg][vis] = si * 100000 + ti
    return img, ids, raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fdata", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--receta-v5", required=True)
    ap.add_argument("--vistas", default="frente,lado,trescuartos")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    g1m = PZ.leer_entrada(ROMFS, REL, G1M)
    mallas = PZ.mallas(g1m)
    rec = json.load(open(a.receta_v5, encoding="utf-8"))
    # pieza de cada (submalla, raiz)
    comp = {si: PZ.componentes(m["idx"]) for si, m in mallas.items()}
    pieza_de = {}
    for nombre, d in rec["piezas"]["definiciones"].items():
        si = int(d["submalla"])
        for rt in d["raices"]:
            pieza_de[(si, int(rt))] = nombre
    alb = {}
    for mat, h in MATS.items():
        rgba, _, _ = probe.mip0_rgba(probe.read_g1t(a.fdata, h)[0])
        alb[mat] = rgba[..., :3]
    res = {}
    for vista in a.vistas.split(","):
        img, ids, raw = render(mallas, alb, vista)
        ruta = os.path.join(a.out, "render_%s_%s.png" % (a.tag, vista))
        with open(ruta, "wb") as fh:
            fh.write(probe.textures.png_encode(np.dstack([img, np.full(img.shape[:2], 255, np.uint8)])))
        k, nom = clases(img)
        kr, _ = clases(raw)
        vis = ids >= 0
        por_pieza = {}
        ys, xs = np.nonzero(vis)
        for y, x in zip(ys, xs):
            zid = int(ids[y, x])
            si, ti = divmod(zid, 100000)
            rt = int(comp[si][mallas[si]["idx"][ti][0]])
            nombre = pieza_de.get((si, rt), "SM%d_root%d" % (si, rt))
            d = por_pieza.setdefault(nombre, {"px": 0, "clases": {}, "albedo": {}, "rgb_suma": np.zeros(3)})
            d["px"] += 1
            cn = nom[int(k[y, x])]
            d["clases"][cn] = d["clases"].get(cn, 0) + 1
            ca = nom[int(kr[y, x])]
            d["albedo"][ca] = d["albedo"].get(ca, 0) + 1
            d["rgb_suma"] += raw[y, x]
        out = {}
        for nombre, d in sorted(por_pieza.items(), key=lambda kv: -kv[1]["px"]):
            out[nombre] = {"px": d["px"], "albedo": d["albedo"], "clases_con_luz": d["clases"],
                           "albedo_medio": [round(float(x), 1) for x in d["rgb_suma"] / max(1, d["px"])]}
        res[vista] = out
        print("==", a.tag, vista, "visibles", int(vis.sum()))
        for nombre, d in out.items():
            print("   %-16s %6d px  albedo %s  medio %s" % (nombre, d["px"], d["albedo"], d["albedo_medio"]))
    with open(os.path.join(a.out, "render_%s_audit.json" % a.tag), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
