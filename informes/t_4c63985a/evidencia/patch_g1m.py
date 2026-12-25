#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_4c63985a: parche del g1m 0x709613eb (Gyarados forma 121, 3.0.0).

Cambios, y solo estos:
  1. MATERIALS: el bloque de mat0 (76 B: 5 texturas, sin DIRT) pasa a ser una
     copia exacta del bloque de mat1 (88 B: 6 texturas, con DIRT). La seccion
     crece 12 B (352 -> 364); los bloques de mat2/mat3 no se tocan.
  2. SUBMESH: sub0 y sub2 pasan de material 0 a material 1 en los dos campos que
     lo expresan: materialIndex (campo 6; fmt_g1m lo llama TextureID) y
     shaderParamIndex (campo 5; fmt_g1m lo llama MaterialID). En las 6 submallas
     del original ambos campos coinciden siempre (0/0, 1/1, 0/0, 2/2, 3/3, 1/1)
     y los bloques 0 y 1 de SHADER_PARAMS son identicos byte a byte.
  3. sub3/sub4 (ojos) quedan intactos en mat2/mat3.
Las secciones se recorren por tamano (la cabecera GM1G no guarda offsets
absolutos), GM1G es el ultimo chunk, asi que el crecimiento solo toca el tamano
de MATERIALS, el del chunk GM1G y el total del G1M.

Uso:
  .venv/Scripts/python.exe informes/t_4c63985a/evidencia/patch_g1m.py \
      --fdata <0x738d2a35.fdata v7> --out build/t_4c63985a/g1m_709613eb.mat1.bin
"""
import os
import sys
import json
import struct
import hashlib
import argparse

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import g1m as G          # noqa: E402
from pokopia import fdata  # noqa: E402

G1M = 0x709613eb
SEC_MATERIALS = 0x00010002
SEC_SUBMESH = 0x00010008


def parse_materiales(d):
    p = 0
    out = []
    while p < len(d):
        ini = p
        u0, ntex, a, b = struct.unpack_from("<iIii", d, p)
        p += 16
        tex = []
        for _ in range(ntex):
            tid, layer, tipo, subt, tx, ty = struct.unpack_from("<6H", d, p)
            p += 12
            tex.append({"id": tid, "layer": layer, "type": tipo, "subtype": subt,
                        "tile": (tx, ty)})
        out.append({"ini": ini, "fin": p, "i0": u0, "a": a, "b": b,
                    "tex": tex, "raw": d[ini:p]})
    return out


def resumen_materiales(d):
    return [{"bytes": m["fin"] - m["ini"], "n_tex": len(m["tex"]),
             "tipos": [t["type"] for t in m["tex"]],
             "ids": [t["id"] for t in m["tex"]]} for m in parse_materiales(d)]


def bloque_mat0_variante_b(mat1_bloque: bytes) -> bytes:
    """mat0 := bloque de mat1 (6 texturas, con DIRT) pero con los ids de albedo
    de mat0: COLOR id 5 -> 0 (0x68f55f96) y type19 id 6 -> 1 (0x255da9c0);
    SHADING 10, NORMAL 8, DIRT 9 y type73 -> 2 se quedan en los de mat1 (el
    type73 0xff13f726 es el mismo g1t en las ranuras 2,7,13,19)."""
    b = bytearray(mat1_bloque)
    assert len(b) == 88 and struct.unpack_from("<iI", b, 0)[1] == 6
    ids = []
    for i in range(6):
        off = 16 + i * 12
        tid, layer, tipo, subt = struct.unpack_from("<4H", b, off)
        assert tipo == (1, 2, 3, 5, 19, 73)[i], (i, tipo)
        nuevo = {1: 0, 2: 10, 3: 8, 5: 9, 19: 1, 73: 2}[tipo]
        struct.pack_into("<H", b, off, nuevo)
        ids.append(nuevo)
    return bytes(b)


def parchear(g1m: bytes, variante: str = "a"):
    """Devuelve (nuevo_g1m, informe). Determinista; no toca disco.

    variante 'a' (la pedida): mat0 := copia literal de mat1; sub0/sub2 -> (1,1).
    variante 'b' (alternativa medida): mat0 := bloque de mat1 con los ids de
    albedo de mat0 (0 y 1); sub0/sub2 siguen en (0,0). Conserva el atlas de
    cabeza (0x68f55f96, 100 % rojo en v7) y adopta SHADING/DIRT/NORMAL de mat1.
    """
    if variante not in ("a", "b"):
        raise SystemExit("variante desconocida %r" % variante)
    doc = G.parse_g1m(g1m, 0)
    if doc["problemas"]:
        raise SystemExit("g1m de entrada con problemas: %s" % doc["problemas"])
    gm = G.chunk(doc, "GM1G")
    if gm is None:
        raise SystemExit("g1m sin chunk GM1G")
    base_gm = gm["offset"]                     # absoluto en el fichero
    gmraw = gm["datos"]
    mg = G.parse_g1mg(gmraw)
    if mg["problemas"]:
        raise SystemExit("GM1G de entrada con problemas: %s" % mg["problemas"])
    secs = mg["secciones"]
    if [s["tipo"] for s in secs][-1] != "MESH_LOD":
        raise SystemExit("GM1G no acaba en MESH_LOD: el crecimiento no seria seguro")
    ultimo = secs[-1]
    if ultimo["offset"] + ultimo["tamano"] != len(gmraw):
        raise SystemExit("la ultima seccion no acaba al final del chunk GM1G")

    # --- 1. MATERIALS ------------------------------------------------------
    sm = next(s for s in secs if s["magic"] == SEC_MATERIALS)
    moff = sm["offset"]
    d_ini = moff + 12
    d_fin = moff + sm["tamano"]
    viejo = gmraw[d_ini:d_fin]
    mats = parse_materiales(viejo)
    if len(mats) != sm["count"] or sm["count"] != 4:
        raise SystemExit("MATERIALS: se esperaban 4 bloques y hay %d (count=%d)"
                         % (len(mats), sm["count"]))
    if len(mats[0]["raw"]) != 76 or len(mats[1]["raw"]) != 88:
        raise SystemExit("MATERIALS: tamanos inesperados mat0=%d mat1=%d (76/88)"
                         % (len(mats[0]["raw"]), len(mats[1]["raw"])))
    if mats[2]["raw"] == mats[1]["raw"] or mats[3]["raw"] == mats[1]["raw"]:
        raise SystemExit("MATERIALS: mat2/mat3 no deberian ser copia de mat1")
    if variante == "a":
        mat0_nuevo = mats[1]["raw"]
    else:
        mat0_nuevo = bloque_mat0_variante_b(mats[1]["raw"])
    nuevo_d = mat0_nuevo + mats[1]["raw"] + mats[2]["raw"] + mats[3]["raw"]
    if len(nuevo_d) != len(viejo) + 12:
        raise SystemExit("MATERIALS: el nuevo bloque mide %d (esperado %d)"
                         % (len(nuevo_d), len(viejo) + 12))
    # offsets absolutos del corte
    abs_d_ini = base_gm + d_ini
    abs_d_fin = base_gm + d_fin

    # --- 2. SUBMESH --------------------------------------------------------
    ss = next(s for s in secs if s["magic"] == SEC_SUBMESH)
    subs_abs = base_gm + ss["offset"] + 12          # antes del desplazamiento
    subs = []
    for i in range(ss["count"]):
        v = list(struct.unpack_from("<14I", g1m, subs_abs + i * 56))
        subs.append(v)
    esperado = [(0, 0), (1, 1), (0, 0), (2, 2), (3, 3), (1, 1)]
    real = [(s[5], s[6]) for s in subs]
    if real != esperado:
        raise SystemExit("SUBMESH: (shaderParamIndex, materialIndex) = %s y se esperaba %s"
                         % (real, esperado))

    # --- construir bytes nuevos -------------------------------------------
    out = bytearray(g1m[:abs_d_ini] + nuevo_d + g1m[abs_d_fin:])
    delta = 12
    # desplazamiento: tras MATERIALS todo se mueve +12; SUBMESH estaba despues
    for i in ((0, 2) if variante == "a" else ()):
        p = subs_abs + i * 56 + delta
        shader, material = struct.unpack_from("<II", out, p + 20)
        if (shader, material) != (0, 0):
            raise SystemExit("sub%d: campos inesperados %d/%d" % (i, shader, material))
        struct.pack_into("<II", out, p + 20, 1, 1)
    # cabecera GM1G (size en +8)
    gm_size = struct.unpack_from("<I", out, base_gm + 8)[0]
    struct.pack_into("<I", out, base_gm + 8, gm_size + delta)
    # cabecera G1M (total en +8)
    tot = struct.unpack_from("<I", out, 8)[0]
    struct.pack_into("<I", out, 8, tot + delta)
    # tamano de la seccion MATERIALS
    struct.pack_into("<I", out, base_gm + moff + 4, sm["tamano"] + delta)

    out = bytes(out)
    if len(out) != len(g1m) + 12:
        raise SystemExit("tamano final inesperado %d" % len(out))

    # --- validacion completa del resultado --------------------------------
    doc2 = G.parse_g1m(out, 0)
    if doc2["problemas"]:
        raise SystemExit("g1m de salida con problemas: %s" % doc2["problemas"])
    if doc2["tamano"] != len(out):
        raise SystemExit("tamano declarado %d != %d" % (doc2["tamano"], len(out)))
    if [(c["magic"], c["offset"]) for c in doc2["chunks"]] != \
       [(c["magic"], c["offset"]) for c in doc["chunks"]]:
        raise SystemExit("cambian los chunks: %s" % [c["magic"] for c in doc2["chunks"]])
    gm2 = G.chunk(doc2, "GM1G")
    gmraw2 = gm2["datos"]
    mg2 = G.parse_g1mg(gmraw2)
    if mg2["problemas"]:
        raise SystemExit("GM1G de salida con problemas: %s" % mg2["problemas"])
    if [(s["magic"], s["count"]) for s in mg2["secciones"]] != \
       [(s["magic"], s["count"]) for s in secs]:
        raise SystemExit("cambia la tabla de secciones")
    fin2 = mg2["secciones"][-1]["offset"] + mg2["secciones"][-1]["tamano"]
    if fin2 != len(gmraw2):
        raise SystemExit("la ultima seccion de salida acaba en %d y el chunk mide %d"
                         % (fin2, len(gmraw2)))
    # geometria identica
    g1 = {k: v for k, v in G.geometria(doc).items() if k != "secciones"}
    g2 = {k: v for k, v in G.geometria(doc2).items() if k != "secciones"}
    if g1 != g2:
        raise SystemExit("la geometria cambia tras el parche")
    if [s for s in g1["mallas"] if s["submesh"] in (0, 2)] != \
       [s for s in g2["mallas"] if s["submesh"] in (0, 2)]:
        raise SystemExit("cambian las mallas 0/2")
    # materiales resultantes
    sm2 = next(s for s in mg2["secciones"] if s["magic"] == SEC_MATERIALS)
    d2 = gmraw2[sm2["offset"] + 12:sm2["offset"] + sm2["tamano"]]
    mats2 = parse_materiales(d2)
    if mats2[0]["raw"] != mat0_nuevo:
        raise SystemExit("mat0 no es el bloque esperado de la variante %s" % variante)
    if mats2[1]["raw"] != mats[1]["raw"]:
        raise SystemExit("mat1 cambio")
    if mats2[2]["raw"] != mats[2]["raw"] or mats2[3]["raw"] != mats[3]["raw"]:
        raise SystemExit("mat2/mat3 cambiaron")
    # submallas resultantes
    ss2 = next(s for s in mg2["secciones"] if s["magic"] == SEC_SUBMESH)
    subs2 = [list(struct.unpack_from(
        "<14I", gmraw2, ss2["offset"] + 12 + i * 56)) for i in range(ss2["count"])]
    real2 = [(s[5], s[6]) for s in subs2]
    esperado2 = ([(1, 1), (1, 1), (1, 1), (2, 2), (3, 3), (1, 1)] if variante == "a"
                 else [(0, 0), (1, 1), (0, 0), (2, 2), (3, 3), (1, 1)])
    if real2 != esperado2:
        raise SystemExit("SUBMESH de salida inesperado: %s" % real2)
    for i in range(6):
        if subs2[i][:5] != subs[i][:5] or subs2[i][7:] != subs[i][7:]:
            raise SystemExit("sub%d: cambiaron campos que no tocaban" % i)
    # SHADER_PARAMS intactos
    for tipo in ("GEOMETRY_SOCKETS", "SHADER_PARAMS", "JOINT_PALETTES", "MESH_LOD"):
        a = next(s for s in secs if s["tipo"] == tipo)
        b = next(s for s in mg2["secciones"] if s["tipo"] == tipo)
        if gmraw[a["offset"]:a["offset"] + a["tamano"]] != \
           gmraw2[b["offset"]:b["offset"] + b["tamano"]]:
            raise SystemExit("la seccion %s no es identica" % tipo)
    # vertex/index buffers identicos
    for tipo in ("VERTEX_BUFFERS", "VERTEX_ATTRIBUTES", "INDEX_BUFFER"):
        a = next(s for s in secs if s["tipo"] == tipo)
        b = next(s for s in mg2["secciones"] if s["tipo"] == tipo)
        if gmraw[a["offset"]:a["offset"] + a["tamano"]] != \
           gmraw2[b["offset"]:b["offset"] + b["tamano"]]:
            raise SystemExit("la seccion %s no es identica" % tipo)

    inf = {
        "variante": variante,
        "g1m_antes": {"bytes": len(g1m), "sha256": hashlib.sha256(g1m).hexdigest(),
                      "gm1g_size": gm["tamano"], "secciones": [
                          {"tipo": s["tipo"], "offset": s["offset"],
                           "tamano": s["tamano"], "count": s["count"]} for s in secs],
                      "materiales": resumen_materiales(viejo),
                      "submesh_shader_material": real},
        "g1m_despues": {"bytes": len(out), "sha256": hashlib.sha256(out).hexdigest(),
                        "gm1g_size": gm2["tamano"], "secciones": [
                            {"tipo": s["tipo"], "offset": s["offset"],
                             "tamano": s["tamano"], "count": s["count"]}
                            for s in mg2["secciones"]],
                        "materiales": resumen_materiales(d2),
                        "submesh_shader_material": real2},
        "delta_bytes": delta,
    }
    return out, inf


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fdata", default=os.path.join(
        KIT, "build", "shinydex-gyarados", "payload",
        "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x738d2a35.fdata"))
    ap.add_argument("--out", default=os.path.join(KIT, "build", "t_4c63985a",
                                                  "g1m_709613eb.mat1.bin"))
    ap.add_argument("--informe", default="")
    ap.add_argument("--variante", choices=("a", "b"), default="a")
    a = ap.parse_args()
    g1m = fdata.read_entry_from(a.fdata, fdata.find_entry(a.fdata, G1M))
    nuevo, inf = parchear(g1m, a.variante)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    with open(a.out, "wb") as fh:
        fh.write(nuevo)
    if a.informe:
        with open(a.informe, "w", encoding="utf-8") as fh:
            json.dump(inf, fh, indent=1, ensure_ascii=False)
    print("g1m original: %d B  sha256 %s" % (len(g1m), hashlib.sha256(g1m).hexdigest()))
    print("g1m parcheado: %d B  sha256 %s" % (len(nuevo), hashlib.sha256(nuevo).hexdigest()))
    print("MATERIALS antes :", inf["g1m_antes"]["materiales"])
    print("MATERIALS despues:", inf["g1m_despues"]["materiales"])
    print("submesh (shaderParamIndex, materialIndex) antes:", inf["g1m_antes"]["submesh_shader_material"])
    print("submesh (shaderParamIndex, materialIndex) despues:", inf["g1m_despues"]["submesh_shader_material"])
    print("validacion estructural: OK (chunks, secciones, geometria, buffers y SHADER_PARAMS identicos)")
    print("escrito", a.out)


if __name__ == "__main__":
    main()
