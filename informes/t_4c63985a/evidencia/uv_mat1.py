#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Sonda t_4c63985a: que atlas muestrearia cada submalla al pasar a material 1.

Solo lectura. Lee el g1m 0x709613eb del fdata v7 (build/shinydex-gyarados/payload)
y las dos texturas de color candidatas del mismo fdata v7:
  mat0 COLOR slot 0 -> g1t 0x68f55f96 (atlas de cabeza/cola, actual de sub0/sub2)
  mat1 COLOR slot 5 -> g1t 0xfd33cf35 (atlas de cuerpo, el de mat1)
Muestrea en UV (vertice, centroide y puntos medios) con peso por area 3D del
triangulo, y clasifica el texel muestreado. Es aritmetica sobre textura y UV,
NO un render del juego (no vale como prueba de pantalla; solo predice).

Uso: .venv/Scripts/python.exe informes/t_4c63985a/evidencia/uv_mat1.py
"""
import os
import sys
import json
import struct
import argparse
import numpy as np

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import g1m as G          # noqa: E402
import piezas as PZ      # noqa: E402
from pokopia import fdata, g1t, textures  # noqa: E402

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
ATLAS = {0: 0x68f55f96, 1: 0xfd33cf35}
PAL = {
    "rojo_239_53_58": (239, 53, 58),
    "coral_230_121_115": (230, 121, 115),
    "granate_132_49_49": (132, 49, 49),
    "crema_230_215_123": (230, 215, 123),
    "blanco_255": (255, 255, 255),
    "lengua_225_123_118": (225, 123, 118),
}


def load_tex(path, h):
    e = fdata.find_entry(path, h)
    d = fdata.read_entry_from(path, e)
    gf = g1t.parse(d)
    t = gf.textures[0]
    raw = gf.payload(t)
    off, w, hh, oc = t.mip_layout()[0]
    return textures.decode_rgba(raw[off:off + oc], w, hh, t.format)


def sample(img, uv):
    h, w = img.shape[:2]
    x = np.clip((uv[:, 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
    return img[y, x, :3]


def clases(rgb):
    nom = list(PAL)
    c = np.array([PAL[n] for n in nom], np.float32)
    d = ((rgb.astype(np.float32)[:, None, :] - c) ** 2).sum(-1)
    k = d.argmin(-1)
    lejos = d.min(-1) > 60 ** 2
    return k, nom + ["otro"], lejos


def materiales(g1m_bytes):
    doc = G.parse_g1m(g1m_bytes, 0)
    gm = G.chunk(doc, "GM1G")["datos"]
    mg = G.parse_g1mg(gm)
    sec = [s for s in mg["secciones"] if s["tipo"] == "MATERIALS"][0]
    d = gm[sec["offset"] + 12:sec["offset"] + sec["tamano"]]
    p = 0
    out = []
    for _ in range(sec["count"]):
        u0, ntex, a, b = struct.unpack_from("<iIii", d, p)
        p += 16
        tex = []
        for _j in range(ntex):
            tid, layer, tipo, subt, tx, ty = struct.unpack_from("<6H", d, p)
            p += 12
            tex.append({"id": tid, "layer": layer, "type": tipo, "subtype": subt})
        out.append({"i0": u0, "n_tex": ntex, "a": a, "b": b, "tex": tex,
                    "bytes": p})
    return out, sec, mg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fdata", default=os.path.join(KIT, "build", "shinydex-gyarados",
                                                    "payload", *REL.split("/")))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                  "uv_mat1.json"))
    a = ap.parse_args()

    blob = fdata.read_entry_from(a.fdata, fdata.find_entry(a.fdata, G1M))
    mats, sec_mat, mg = materiales(blob)
    print("MATERIALS sec tamano=%d count=%d  offsets de bloque:" % (sec_mat["tamano"], sec_mat["count"]))
    off = 0
    for i, m in enumerate(mats):
        print("  mat%d: %d B en off %d  n_tex=%d  tipos=%s  ids=%s"
              % (i, m["bytes"] - off, off, m["n_tex"],
                 [t["type"] for t in m["tex"]], [t["id"] for t in m["tex"]]))
        off = m["bytes"]

    mallas = PZ.mallas(blob)
    comp = {si: PZ.componentes(m["idx"]) for si, m in mallas.items()}
    alb = {}
    for k, h in ATLAS.items():
        rgba = load_tex(a.fdata, h)
        alb[k] = rgba[..., :3]
        px = alb[k].reshape(-1, 3)
        u, c = np.unique(px, axis=0, return_counts=True)
        o = np.argsort(-c)[:5]
        print("atlas mat%d 0x%08x: media %s top %s" % (
            k, h, [round(float(x), 1) for x in px.mean(0)],
            [([int(v) for v in u[i]], int(c[i])) for i in o]))

    res = {}
    for si, m in sorted(mallas.items()):
        mat = int(m["material"])
        pos, uv, idx = m["pos"], m["uv"], m["idx"]
        tris = idx
        # area 3D por triangulo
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
        wts = np.concatenate([area / 3.0] + [area / 6.0] * 3 + [area / 18.0] * 3)
        fila = {"mat_actual": mat, "ntri": int(len(tris)),
                "area": round(float(area.sum()), 1), "atlas": {}}
        print("\n== sub%d  mat=%d  nv=%d ntri=%d area=%.0f" % (
            si, mat, len(pos), len(tris), area.sum()))
        for k, al in alb.items():
            rgb = sample(al, pts)
            cl, nom, lejos = clases(rgb)
            dist = {}
            wsum = {}
            for ci, w in zip(cl, wts):
                wsum[ci] = wsum.get(ci, 0.0) + float(w)
            tot = sum(wsum.values())
            for ci, w in wsum.items():
                dist[nom[int(ci)]] = round(100.0 * w / tot, 2)
            med = (rgb.astype(np.float64) * wts[:, None]).sum(0) / wts.sum()
            fila["atlas"]["mat%d" % k] = {
                "media_rgb": [round(float(x), 1) for x in med],
                "clases_pct": dict(sorted(dist.items(), key=lambda kv: -kv[1])),
                "otro_pct": round(100.0 * float(wts[np.array(lejos)].sum()) / float(wts.sum()), 2),
            }
            print("   sobre atlas mat%d: media %s  clases%% %s  lejos %s" % (
                k, [round(float(x), 1) for x in med], fila["atlas"]["mat%d" % k]["clases_pct"],
                fila["atlas"]["mat%d" % k]["otro_pct"]))
        res[si] = fila
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
    print("\nescrito", a.out)


if __name__ == "__main__":
    main()
