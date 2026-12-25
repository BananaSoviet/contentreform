#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Muestrea, por submalla y por componente conexa, el color del atlas v7 (y del dump)
en las UV de sus vertices, y la mascara SHADING original. Solo lectura.

Uso: python uv_piezas.py [--out json]
"""
import sys, os, json, struct
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT); sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import g1m as G, piezas as P
from pokopia import fdata, g1t, textures

DUMP = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
MOD = r"C:/games/switch2/Recompia-0.25.5/mods/.modtopia/shinydex-gyarados-0.1.0-d60a210bf2e0/payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"


def load_tex(path, h):
    e = fdata.find_entry(path, h)
    d = fdata.read_entry_from(path, e)
    gf = g1t.parse(d)
    t = gf.textures[0]
    raw = gf.payload(t); off, w, hh, oc = t.mip_layout()[0]
    return textures.decode_rgba(raw[off:off + oc], w, hh, t.format), t.width, t.height


def sample(img, w, h, uv):
    # UV V orientation: G1T rows top-down o bottom-up? probamos top-down (v*height)
    x = np.clip((uv[:, 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
    return img[y, x]


def main():
    b = open("build/t_f30ca1a4/g1m_709613eb.bin", "rb").read()
    doc = G.parse_g1m(b, 0); gm = G.chunk(doc, "GM1G"); gmraw = gm["datos"]; mg = G.parse_g1mg(gmraw)
    secs = mg["secciones"]
    vb = [x for x in secs if x["tipo"] == "VERTEX_BUFFERS"][0]
    p = vb["offset"] + 12; bufs = []
    for i in range(6):
        unk, stride, cnt, u2 = struct.unpack_from("<4I", gmraw, p); p += 16
        bufs.append(gmraw[p:p + stride * cnt]); p += stride * cnt
    ma = P.mallas(b)

    # texturas: (mapa de color por material)
    tex = {}
    for nom, path in (("dump", DUMP), ("v7", MOD)):
        tex[nom] = {}
        for lbl, h in (("mat0_color", 0x68f55f96), ("mat0_mask", 0xb25fcecf),
                       ("mat1_color", 0xfd33cf35), ("mat0_t19", 0x255da9c0), ("mat1_t19", 0xb99c195f)):
            img, w, hh = load_tex(path, h)
            tex[nom][lbl] = (img, w, hh)

    res = []
    print("sub  comp   nv  ntri  vcolor        bbox_c            centro",
          " | v7:mat_color(mean)  v7:color@vert  dump:color@vert  dump:mask@vert")
    for i, m in ma.items():
        n = len(m["pos"]); raw = bufs[i]
        col = np.frombuffer(raw, dtype=np.uint8).reshape(n, 68)[:, 40:44]
        uv = m["uv"]
        mat = m["material"]
        lbl = "mat0_color" if mat == 0 else ("mat1_color" if mat == 1 else "ojo")
        root = P.componentes(m["idx"])
        for r in sorted(set(root)):
            vids = np.where(root == r)[0]
            if len(vids) < 6:
                continue
            if lbl == "ojo":
                c7 = cd = mm = np.zeros(4)
            else:
                img7, w, hh = tex["v7"][lbl]
                imgd, _, _ = tex["dump"][lbl]
                imgt, _, _ = tex["v7"]["mat0_mask" if mat == 0 else "mat1_color"]
                c7 = sample(img7, w, hh, uv[vids])[..., :3].mean(0)
                cd = sample(imgd, w, hh, uv[vids])[..., :3].mean(0)
                if mat == 0:
                    mm = sample(tex["dump"]["mat0_mask"][0], w, hh, uv[vids])[..., :3].mean(0)
                else:
                    mm = np.array([0, 0, 0])
            pos = m["pos"][vids]
            ctrl = pos.mean(0)
            cc = {}
            for b4 in col[vids]:
                k = bytes(b4).hex(); cc[k] = cc.get(k, 0) + 1
            top = sorted(cc.items(), key=lambda kv: -kv[1])[:2]
            vc = ",".join("%s:%d" % (k, v) for k, v in top)
            ntri = int(np.isin(m["idx"][:, 0], vids).sum())
            res.append({"sub": i, "comp": int(r), "nv": len(vids), "ntri": ntri,
                        "vcolor": top, "centro": [round(float(x), 1) for x in ctrl],
                        "v7_color": [int(round(float(x))) for x in c7],
                        "dump_color": [int(round(float(x))) for x in cd],
                        "dump_mask": [int(round(float(x))) for x in mm]})
            print("%2d %5d %5d %5d  %-13s (%6.1f,%5.1f,%6.1f) (%6.1f,%5.1f,%6.1f) | %-18s %-16s %-16s %s" % (
                i, r, len(vids), ntri, vc, pos[:, 0].min(), pos[:, 1].min(), pos[:, 2].min(),
                ctrl[0], ctrl[1], ctrl[2],
                str([int(round(float(x))) for x in c7]),
                str([int(round(float(x))) for x in cd]),
                str([int(round(float(x))) for x in mm]), ""))
    with open(os.path.join(os.path.dirname(__file__), "uv_piezas.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
