#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda t_f30ca1a4: texturas del g1m 0x709613eb (Gyarados forma 121) en dump vs mod r4 (v7).

Solo lectura. Uso:
  python probe_texturas.py --dump-fdata <0x738d2a35.fdata del dump> --mod-fdata <...del payload> --out <json>
"""
import sys, os, json, hashlib
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, g1t, textures

G1TS = {
    "cabeza_COLOR(0x68f55f96)": 0x68f55f96,
    "cabeza_t19(0x255da9c0)":   0x255da9c0,
    "mat0_SHADING(0xb25fcecf)": 0xb25fcecf,
    "mat0_NORMAL(0xa11f03a4)":  0xa11f03a4,
    "cuerpo_COLOR(0xfd33cf35)": 0xfd33cf35,
    "cuerpo_t19(0xb99c195f)":   0xb99c195f,
    "mat1_SHADING(0x469e3e6e)": 0x469e3e6e,
    "mat1_NORMAL(0x355d7343)":  0x355d7343,
    "mat1_DIRT(0x4839f17d)":    0x4839f17d,
    "mat0_t73(0xff13f726)":     0xff13f726,
    "ojo_COLOR(0xe49f318e)":    0xe49f318e,
    "ojo_t19(0x5e4ffa24)":      0x5e4ffa24,
    "ojo_NORMAL(0x51c9d3c0)":   0x51c9d3c0,
    "ojo_t73(0x3948b442)":      0x3948b442,
}


def read_g1t(path, h):
    e = fdata.find_entry(path, h)
    if e is None:
        return None
    d = fdata.read_entry_from(path, e)
    return g1t.parse(d, source_name=path), d


def mip0(gf):
    t = gf.textures[0]
    raw = gf.payload(t)
    lay = t.mip_layout()
    off, w, h, ocupado = lay[0]
    return textures.decode_rgba(raw[off:off + ocupado], t.width, t.height, t.format)


def stats(rgba):
    op = rgba[..., 3] > 0
    rgb = rgba[..., :3]
    if op.sum() == 0:
        return {"op": 0}
    px = rgb[op].astype(np.uint8)
    u, c = np.unique(px.reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort(-c)[:8]
    return {
        "op": int(op.sum()),
        "rgb_mean": [round(float(x), 2) for x in px.mean(0)],
        "unicos": int(len(u)),
        "top": [{"rgb": [int(v) for v in u[i]], "n": int(c[i])} for i in order],
    }


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--dump-fdata", default=r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata")
    ap.add_argument("--mod-fdata", default=r"C:/games/switch2/Recompia-0.25.5/mods/.modtopia/shinydex-gyarados-0.1.0-d60a210bf2e0/payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "texturas.json"))
    a = ap.parse_args()
    res = {}
    for nom, h in G1TS.items():
        rd = read_g1t(a.dump_fdata, h)
        rv = read_g1t(a.mod_fdata, h)
        if rd is None:
            print(nom, "AUSENTE en dump"); continue
        gd, bd = rd
        r = {"hash": "0x%08x" % h, "dump_sha256": hashlib.sha256(bd).hexdigest()}
        t = gd.textures[0]
        r["formato"] = {"fmt": t.format.code if hasattr(t, "format") else t.format, "w": t.width, "h": t.height,
                        "mips": len(t.mip_layout())}
        if t.width <= 4 and t.height <= 4:
            img = mip0(gd)
            r["1x1_dump"] = [[round(float(x), 6) for x in px] for px in img.reshape(-1, 4)]
            if rv:
                gv, bv = rv
                img2 = mip0(gv)
                r["1x1_mod"] = [[round(float(x), 6) for x in px] for px in img2.reshape(-1, 4)]
        else:
            r["dump"] = stats(mip0(gd))
            if rv:
                gv, bv = rv
                r["mod_sha_igual"] = (hashlib.sha256(bv).hexdigest() == r["dump_sha256"])
                r["mod"] = stats(mip0(gv))
                # mip chain del mod: media por nivel
                tv = gv.textures[0]; rawv = gv.payload(tv); layv = tv.mip_layout()
                ml = []
                for off, w, h, oc in layv:
                    try:
                        im = textures.decode_rgba(rawv[off:off + oc], w, h, tv.format)
                        px = im[..., :3][im[..., 3] > 0]
                        ml.append({"w": w, "h": h, "rgb_mean": [round(float(x), 1) for x in px.mean(0)] if len(px) else None})
                    except Exception as ex:
                        ml.append({"w": w, "h": h, "err": str(ex)[:60]})
                r["mod_mips"] = ml
        res[nom] = r
        print(nom, json.dumps({k: v for k, v in r.items() if k not in ("dump", "mod")}, ensure_ascii=False)[:400])
        if "dump" in r:
            print("   dump top:", r["dump"].get("top", [])[:3])
        if "mod" in r:
            print("   mod  top:", r["mod"].get("top", [])[:3])
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    print("escrito", a.out)


if __name__ == "__main__":
    main()
