#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Piezas anatomicas de un modelo G1M en su atlas de albedo (mascaras UV por componente).

Un G1M se descompone en *componentes conexas* de su buffer de indices: cada
componente es una pieza cosida (escamas, cuernos, aletas, dientes...). Su huella
en el atlas de albedo es la rasterizacion de sus triangulos en UV (modulo 1, porque
esta textura repite en 0..1). Lo que la receta llama `piezas` es exactamente esto:
un nombre anatomico y la lista de componentes que lo forman, identificados por la
raiz de su componente (`raices`, enteros estables para un g1m dado).

Los numeros de las raices salen de `componentes()`: union-find sobre los triangulos
en el orden del buffer de indices (par[raiz_y] = raiz_x, sin rango). Es
determinista y no depende de numpy ni del orden de iteracion de sets.

Uso de linea de ordenes (tabla de anatomias reproducible, sin escribir nada):

    python tools/modelos/piezas.py --romfs <romfs> --receta tools/modelos/recetas/gyarados.json \
        [--build build/shinydex-gyarados] [--json salida.json]
"""
from __future__ import annotations

import argparse
import json
import os
import struct
import sys

_KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _KIT not in sys.path:
    sys.path.insert(0, _KIT)
_AQUI = os.path.dirname(os.path.abspath(__file__))
if _AQUI not in sys.path:
    sys.path.insert(0, _AQUI)

from pokopia import fdata  # noqa: E402
import g1m as G  # noqa: E402

#: Semantica de atributos de vertex buffer (indice de `sem` en VERTEX_ATTRIBUTES).
#: Medido en Gyarados (0x709613eb): 0=POSITION(3f, off 0), 1=NORMAL(3f, off 12),
#: 2=?(4B, off 24), 3=?(3f, off 28), 5=TEXCOORD(2f, off 44), 6=?(3f, off 52),
#: 10=COLOR(4B, off 40). Stride 48.
_SEMANTICAS = {0: "POSITION", 1: "NORMAL", 5: "TEXCOORD", 10: "COLOR"}


def _np():
    import numpy as np
    return np


def leer_entrada(romfs: str, rel_fdata: str, name_hash: int) -> bytes:
    """Bytes de la entrada `name_hash` del .fdata relativo a romfs (solo lectura)."""
    ruta = os.path.join(romfs, *rel_fdata.split("/"))
    e = fdata.find_entry(ruta, name_hash)
    if e is None:
        raise SystemExit("piezas: no existe la entrada 0x%08x en %s" % (name_hash, ruta))
    return fdata.read_entry_from(ruta, e)


def _attrs(gmraw: bytes, secs: list[dict]) -> dict[int, list[tuple]]:
    """buffer_index -> [(offset, datatype, semantica, capa)] de VERTEX_ATTRIBUTES.

    Cada bloque de VERTEX_ATTRIBUTES trae `buflist` (indices de buffer que comparten
    el formato) y la lista de atributos; `bid` dentro del atributo es el indice
    dentro de ese bloque, no el buffer global.
    """
    out: dict[int, list[tuple]] = {}
    for s in secs:
        if s["tipo"] != "VERTEX_ATTRIBUTES":
            continue
        p = s["offset"] + 12
        for _j in range(s["count"]):
            lc = struct.unpack_from("<I", gmraw, p)[0]
            p += 4
            bl = struct.unpack_from("<%dI" % lc, gmraw, p)
            p += 4 * lc
            ac = struct.unpack_from("<I", gmraw, p)[0]
            p += 4
            for _k in range(ac):
                _bid, off, dt, _dum, sem, layer = struct.unpack_from("<2H4B", gmraw, p)
                p += 8
                nom = _SEMANTICAS.get(int(sem), "SEM%d" % sem)
                for vb_idx in bl:
                    out.setdefault(int(vb_idx), []).append((int(off), int(dt), nom, int(layer)))
    return out


def mallas(g1m_datos: bytes) -> dict[int, dict]:
    """submalla -> {pos (nv,3), uv (nv,2), idx (t,3), material}.

    `idx` son los triangulos reales en el orden de `g1m.indice_a_triangulos`
    (los degenerados se descartan, igual que en `g1m.geometria`).
    """
    np = _np()
    doc = G.parse_g1m(g1m_datos)
    gm = G.chunk(doc, "GM1G") or G.chunk(doc, "G1MG")
    if gm is None:
        raise SystemExit("piezas: el G1M no lleva chunk GM1G")
    gmraw = gm["datos"]
    secs = G.parse_g1mg(gmraw)["secciones"]
    vb = next(s for s in secs if s["tipo"] == "VERTEX_BUFFERS")["buffers"]
    ibs = next(s for s in secs if s["tipo"] == "INDEX_BUFFER")["buffers"]
    subs = next(s for s in secs if s["tipo"] == "SUBMESH")["submeshes"]
    atrs = _attrs(gmraw, secs)
    out = {}
    for i, sub in enumerate(subs):
        b = vb[sub["vb_index"]]
        a = {nom: (off, dt) for off, dt, nom, layer in atrs.get(sub["vb_index"], [])
             if layer == 0}
        if "POSITION" not in a or "TEXCOORD" not in a:
            raise SystemExit("piezas: submalla %d sin POSITION/TEXCOORD" % i)
        po, pdt = a["POSITION"]
        uo, udt = a["TEXCOORD"]
        if pdt != 2 or udt != 1:
            raise SystemExit("piezas: submalla %d con tipos inesperados pos=%d uv=%d"
                             % (i, pdt, udt))
        n = sub["vertex_count"]
        pos = np.empty((n, 3), np.float64)
        uv = np.empty((n, 2), np.float64)
        for k in range(n):
            off = b["offset"] + k * b["stride"]
            pos[k] = struct.unpack_from("<3f", gmraw, off + po)
            uv[k] = struct.unpack_from("<2f", gmraw, off + uo)
        ib = ibs[sub["ib_index"]]
        ancho = ib["bits"] // 8
        raw = gmraw[ib["offset"]:ib["offset"] + ancho * ib["count"]]
        dt = np.uint16 if ancho == 2 else np.uint32
        idx = np.frombuffer(raw, dtype=dt).astype(np.int64)
        idx = idx[sub["ib_offset"]:sub["ib_offset"] + sub["index_count"]]
        topo = G.TOPOLOGIA.get(sub["primitiva"], "?%d" % sub["primitiva"])
        tris = np.array([t for t in G.indice_a_triangulos(list(map(int, idx)), topo)
                         if len(set(t)) == 3], np.int64).reshape(-1, 3)
        out[i] = {"pos": pos, "uv": uv, "idx": tris, "material": int(sub["material_index"]),
                  "topologia": topo}
    return out


def componentes(idx) -> "object":
    """Raiz de la componente conexa de cada vertice (union-find del buffer de indices)."""
    np = _np()
    n = int(idx.max()) + 1 if len(idx) else 0
    par = list(range(n))

    def find(a: int) -> int:
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    for t in idx:
        for x, y in ((t[0], t[1]), (t[1], t[2])):
            rx, ry = find(int(x)), find(int(y))
            if rx != ry:
                par[ry] = rx
    return np.array([find(i) for i in range(n)], np.int64)


def rasteriza(uv, tris, w: int, h: int, pos=None):
    """Mascara (h,w) bool de la huella UV (mod 1) de los triangulos dados.

    Muestrea centros de texel ((x+0.5)/w, (y+0.5)/h). Si se pasa `pos` (nv,3)
    devuelve tambien (suma_pos (h,w,3), cuenta (h,w)) con la posicion 3D
    interpolada, para saber DONDE cae en el modelo cada zona del atlas.
    """
    np = _np()
    m = np.zeros((h, w), bool)
    cuenta = np.zeros((h, w), np.float64) if pos is not None else None
    suma = np.zeros((h, w, 3), np.float64) if pos is not None else None
    for t in tris:
        u = uv[t]
        ux = np.mod(u[:, 0], 1.0)
        uy = np.mod(u[:, 1], 1.0)
        x0 = max(0, int(np.floor(ux.min() * w)))
        x1 = min(w - 1, int(np.ceil(ux.max() * w)))
        y0 = max(0, int(np.floor(uy.min() * h)))
        y1 = min(h - 1, int(np.ceil(uy.max() * h)))
        if x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        den = (ux[1] - ux[0]) * (uy[2] - uy[0]) - (ux[2] - ux[0]) * (uy[1] - uy[0])
        if abs(den) < 1e-12:
            continue
        px = (gx + 0.5) / w
        py = (gy + 0.5) / h
        w1 = ((px - ux[0]) * (uy[2] - uy[0]) - (ux[2] - ux[0]) * (py - uy[0])) / den
        w2 = ((ux[1] - ux[0]) * (py - uy[0]) - (px - ux[0]) * (uy[1] - uy[0])) / den
        w0 = 1.0 - w1 - w2
        ins = (w0 >= -0.001) & (w1 >= -0.001) & (w2 >= -0.001)
        if not ins.any():
            continue
        ys = gy[ins]
        xs = gx[ins]
        m[ys, xs] = True
        if pos is not None:
            ww = np.stack([w0[ins], w1[ins], w2[ins]], 1)
            pp = (ww[:, 0, None] * pos[t[0]] + ww[:, 1, None] * pos[t[1]]
                  + ww[:, 2, None] * pos[t[2]])
            np.add.at(suma, (ys, xs), pp)
            np.add.at(cuenta, (ys, xs), 1.0)
    if pos is None:
        return m
    return m, suma, cuenta


def dilatar_mascara(m, r: int):
    """Dilata una mascara bool `r` texeles en 8 vecinos (relleno UV / sangrado).

    El atlas del dump trae los islas sin margen: un texel fuera de la huella de
    una pieza lo muestrea el filtrado bilineal y los mips del juego, y en la
    recompresion BC1 entra en el mismo bloque 4x4 que la pieza. Sin margen, ese
    texel de fondo (rojo/blanco del `resto`) se ve como motas dentro de la aleta
    o de la cresta. Dilatar `r` texeles da el margen que el atlas no tiene.
    """
    np = _np()
    out = m.copy()
    for _ in range(int(r)):
        a = out.copy()
        out[1:, :] |= a[:-1, :]
        out[:-1, :] |= a[1:, :]
        out[:, 1:] |= a[:, :-1]
        out[:, :-1] |= a[:, 1:]
        out[1:, 1:] |= a[:-1, :-1]
        out[1:, :-1] |= a[:-1, 1:]
        out[:-1, 1:] |= a[1:, :-1]
        out[:-1, :-1] |= a[1:, 1:]
    return out


def mascaras_por_pieza(g1m_datos: bytes, definiciones: dict, w: int, h: int,
                       dilatar: int = 0) -> dict:
    """nombre -> mascara bool (h,w) de la union de sus componentes.

    `dilatar` > 0 añade el margen UV (ver `dilatar_mascara`); la receta lo declara
    en `piezas.dilatar` y la tabla anatomica usa el mismo valor que el pintor.
    """
    np = _np()
    ms = mallas(g1m_datos)
    comp = {}
    for si in {int(d["submalla"]) for d in definiciones.values()}:
        comp[si] = componentes(ms[si]["idx"])
    out = {}
    for nombre, d in definiciones.items():
        si = int(d["submalla"])
        ms_m = ms[si]
        troot = comp[si][ms_m["idx"][:, 0]]
        m = np.zeros((h, w), bool)
        for rt in d["raices"]:
            tris = ms_m["idx"][troot == int(rt)]
            if len(tris):
                m |= rasteriza(ms_m["uv"], tris, w, h)
        if dilatar:
            m = dilatar_mascara(m, dilatar)
        out[nombre] = m
    return out


def _clases(rgba, paleta: dict | None = None):
    np = _np()
    if paleta is None:
        paleta = {"azul_claro": (52, 181, 233), "azul_oscuro": (25, 97, 148),
                  "blanco": (215, 216, 215), "gris": (185, 187, 185),
                  "boca": (129, 50, 55), "lengua": (225, 123, 118),
                  "crema": (227, 216, 126), "lavanda": (224, 228, 238)}
    nom = list(paleta)
    cen = np.array([paleta[n] for n in nom], np.float32)
    c = rgba[..., :3].astype(np.float32)
    dd = ((c[..., None, :] - cen) ** 2).sum(-1)
    k = dd.argmin(-1)
    k[dd.min(-1) > 50.0 ** 2] = len(nom)
    return k, nom


def _decodifica(romfs: str, rel: str, h: int):
    from pokopia import g1t as g1t_mod, textures
    datos = leer_entrada(romfs, rel, h)
    gf = g1t_mod.parse(datos, source_name=hex(h))
    t = gf.textures[0]
    pay = bytes(gf.payload(t))
    off, w, hh, occ = t.mip_layout()[0]
    return textures.decode_rgba(pay[off:off + occ], w, hh, t.format)


def tabla(romfs: str, rec: dict, builddir: str | None = None) -> dict:
    """Anatomia g1t/pieza + colores antes/despues (si `builddir` tiene payload)."""
    np = _np()
    rel = rec.get("fdata_mundo", "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata")
    pies = rec.get("piezas") or {}
    g1m_hex = pies.get("g1m") or rec["cadena"]["g1m"]
    g1m_datos = leer_entrada(romfs, rel, int(str(g1m_hex), 0))
    ms = mallas(g1m_datos)
    w, h = int(rec["seleccion"]["ancho"]), int(rec["seleccion"]["alto"])
    dilatar = int(pies.get("dilatar", 0) or 0)
    masks = mascaras_por_pieza(g1m_datos, pies["definiciones"], w, h, dilatar=dilatar)
    # g1t de albedo de cada material (lo declara cada region en `materiales`)
    rol_mat = {}
    for reg in rec["regiones"]:
        for k, v in (reg.get("materiales") or {}).items():
            rol_mat[int(k)] = v
    salida = {"g1m": str(g1m_hex), "fdata": rel, "tamano": [w, h],
              "dilatar": dilatar, "piezas": {},
              "solapes": [], "g1t": {}, "fuera_de_piezas": {}}
    # mapa material -> (g1t dump, g1t build)
    tex = {}
    for mat, hashes in rol_mat.items():
        for hx in ([hashes] if isinstance(hashes, str) else hashes):
            hh = int(str(hx), 0)
            antes = _decodifica(romfs, rel, hh)
            despues = None
            if builddir:
                p = os.path.join(builddir, "payload", *rel.split("/"))
                if os.path.isfile(p):
                    from pokopia import g1t as g1t_mod, textures
                    e = fdata.find_entry(p, hh)
                    gf = g1t_mod.parse(fdata.read_entry_from(p, e), source_name=hex(hh))
                    t = gf.textures[0]
                    pay = bytes(gf.payload(t))
                    off, ww, hh2, occ = t.mip_layout()[0]
                    despues = textures.decode_rgba(pay[off:off + occ],
                                                   ww, hh2, t.format)
            tex[hh] = (antes, despues, mat)
    nombres = list(pies["definiciones"])
    # material de cada pieza (el de su submalla): los solapes entre piezas de
    # materiales distintos no existen, viven en texturas distintas
    mat_pieza = {n: int(ms[int(pies["definiciones"][n]["submalla"])]["material"])
                 for n in nombres}
    # solapes entre piezas del MISMO material
    for i, a in enumerate(nombres):
        for b in nombres[i + 1:]:
            if mat_pieza[a] != mat_pieza[b]:
                continue
            ov = int((masks[a] & masks[b]).sum())
            if ov:
                salida["solapes"].append({"a": a, "b": b, "px": ov,
                                          "pct_a": round(100.0 * ov / max(1, int(masks[a].sum())), 1),
                                          "pct_b": round(100.0 * ov / max(1, int(masks[b].sum())), 1)})
    # piezas: componentes, texeles, caja 3D y clases de color antes/despues
    for nombre, d in pies["definiciones"].items():
        si = int(d["submalla"])
        mm = ms[si]
        roots = componentes(mm["idx"])
        troot = roots[mm["idx"][:, 0]]
        tris = mm["idx"][np.isin(troot, d["raices"])]
        vid = np.unique(tris)
        p = mm["pos"][vid]
        m = masks[nombre]
        hx = rol_mat.get(mm["material"])
        fila = {"submalla": si, "material": mm["material"], "raices": d["raices"],
                "componentes": len([r for r in d["raices"] if (troot == r).any()]),
                "vertices": int(len(vid)), "triangulos": int(len(tris)),
                "texeles": int(m.sum()),
                "bbox": {"x": [round(float(p[:, 0].min()), 1), round(float(p[:, 0].max()), 1)],
                         "y": [round(float(p[:, 1].min()), 1), round(float(p[:, 1].max()), 1)],
                         "z": [round(float(p[:, 2].min()), 1), round(float(p[:, 2].max()), 1)]},
                "clases_antes": {}, "clases_despues": {}, "g1t": {}}
        hs = [hx] if isinstance(hx, str) else list(hx or [])
        for hh_s in hs:
            hh = int(str(hh_s), 0)
            antes, despues, _ = tex[hh]
            k, nom = _clases(antes)
            reg = {"texeles": int(m.sum()), "clases_antes": {}, "clases_despues": {}}
            for ci, nm in enumerate(nom + ["otro"]):
                sel = m & (k == ci)
                n = int(sel.sum())
                if not n:
                    continue
                rgb_a = antes[..., :3][sel].mean(0, dtype=np.float64)
                reg["clases_antes"][nm] = {"px": n, "rgb": [round(float(x), 1) for x in rgb_a]}
                if despues is not None:
                    rgb_d = despues[..., :3][sel].mean(0, dtype=np.float64)
                    reg["clases_despues"][nm] = {"px": n, "rgb": [round(float(x), 1) for x in rgb_d]}
            if despues is not None and m.any():
                ca = antes[..., :3][m].astype(np.float32)
                cd = despues[..., :3][m].astype(np.float32)
                reg["media_antes"] = [round(float(x), 1) for x in ca.mean(0, dtype=np.float64)]
                reg["media_despues"] = [round(float(x), 1) for x in cd.mean(0, dtype=np.float64)]
                reg["cambiados"] = int((np.abs(cd - ca).max(-1) > 8).sum())
            fila["g1t"][str(hh_s)] = reg
            if hh_s == hs[0]:
                # el resumen de la pieza es el del primer g1t de su material
                # (el segundo es casi identico: se guarda entero en `g1t`)
                fila["clases_antes"] = reg["clases_antes"]
                fila["clases_despues"] = reg["clases_despues"]
                for clave in ("media_antes", "media_despues", "cambiados"):
                    if clave in reg:
                        fila[clave] = reg[clave]
        salida["piezas"][nombre] = fila
    # texeles del atlas que no caen en ninguna pieza
    for hh, (antes, despues, mat) in tex.items():
        # solo las piezas del material de esta textura
        union = np.zeros((h, w), bool)
        for nombre, d in pies["definiciones"].items():
            if ms[int(d["submalla"])]["material"] == mat:
                union |= masks[nombre]
        k, nom = _clases(antes)
        fila = {"texeles": int((~union).sum()),
                "clases_antes": {nm: int(((~union) & (k == ci)).sum())
                                 for ci, nm in enumerate(nom + ["otro"])
                                 if ((~union) & (k == ci)).any()}}
        if despues is not None:
            fila["clases_despues"] = {nm: int(((~union) & (k == ci)).sum())
                                      for ci, nm in enumerate(nom + ["otro"])
                                      if ((~union) & (k == ci)).any()}
            fila["cambia_fuera"] = int((np.abs(despues[..., :3].astype(np.int32)
                                               - antes[..., :3].astype(np.int32)).max(-1)[~union] > 0).sum())
        salida["fuera_de_piezas"]["0x%08x" % hh] = fila
    return salida


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--romfs", default=os.environ.get("PKP_ROMFS", ""))
    ap.add_argument("--receta", default=os.path.join(_AQUI, "recetas", "gyarados.json"))
    ap.add_argument("--build", default="", help="carpeta del mod construido (para el despues)")
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    if not a.romfs:
        ap.error("falta --romfs (o PKP_ROMFS)")
    with open(a.receta, "r", encoding="utf-8") as fh:
        rec = json.load(fh)
    t = tabla(a.romfs, rec, a.build or None)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(t, fh, indent=1, ensure_ascii=False)
        print("json: %s" % a.json)
    for nombre, f in t["piezas"].items():
        print("== %-14s SM%d mat%d  %d comp  v%4d t%4d tex%6d  x%s y%s z%s"
              % (nombre, f["submalla"], f["material"], f["componentes"], f["vertices"],
                 f["triangulos"], f["texeles"], f["bbox"]["x"], f["bbox"]["y"], f["bbox"]["z"]))
        for clave in ("clases_antes", "clases_despues"):
            if f.get(clave):
                print("   %s: %s" % (clave, ", ".join(
                    "%s %d %s" % (k, v["px"], v["rgb"]) for k, v in sorted(f[clave].items()))))
    for s in t["solapes"]:
        print("solape %s x %s: %d px (%.1f%% / %.1f%%)" % (s["a"], s["b"], s["px"], s["pct_a"], s["pct_b"]))
    for hh, f in t["fuera_de_piezas"].items():
        print("fuera de piezas %s: %d texeles  %s  cambia_fuera=%s"
              % (hh, f["texeles"], f["clases_antes"], f.get("cambia_fuera")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
