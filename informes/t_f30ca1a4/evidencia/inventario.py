#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Inventario del modelo (g1m) de la forma 121 en 3.0.0: chunks, secciones, submallas,
materiales (crudo), parametros de shader (crudo) y atributos de vertice (color incluido).

Solo lectura sobre el dump. Uso:
  .venv/Scripts/python.exe informes/t_f30ca1a4/evidencia/inventario.py
"""
import os, sys, struct, json, collections

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
import g1m as G
import piezas as PZ

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb


def hexdump(b, n=256):
    out = []
    for i in range(0, min(len(b), n), 16):
        ch = b[i:i + 16]
        hx = " ".join("%02x" % c for c in ch)
        asc = "".join(chr(c) if 32 <= c < 127 else "." for c in ch)
        out.append("%04x  %-48s  %s" % (i, hx, asc))
    return "\n".join(out)


def main():
    blob = PZ.leer_entrada(ROMFS, REL, G1M)
    print("g1m 0x%08x entrada %d B (envoltorio 12 + cuerpo)" % (G1M, len(blob)))
    ver, off, tam = struct.unpack_from("<III", blob, 0)
    print("envoltorio: version=%d offset=%d tamano=%d" % (ver, off, tam))
    print("primeros 16:", blob[:16])
    doc = G.parse_g1m(blob, base=0)
    print("g1m: version=%r tamano=%d primer_chunk=%d n_chunks=%d" % (
        doc["version"], doc["tamano"], doc["offset_primer_chunk"], doc["n_chunks"]))
    for c in doc["chunks"]:
        print("  chunk %-5r version=%r tamano=%d offset=%d" % (
            c["magic"], c["version"], c["tamano"], c["offset"]))
    gm = G.chunk(doc, "GM1G")
    gmraw = gm["datos"]
    mg = G.parse_g1mg(gmraw)
    print("GM1G: version=0x%08x tamano=%d plataforma=%r caja=%s n_secciones=%d" % (
        mg["version"], mg["tamano"], mg["plataforma"],
        [round(x, 3) for x in mg["caja"]], mg["n_secciones"]))
    for i, s in enumerate(mg["secciones"]):
        extra = ""
        if s["tipo"] == "VERTEX_BUFFERS":
            extra = " buffers=" + str([(b["stride"], b["count"]) for b in s.get("buffers", [])])
        if s["tipo"] == "INDEX_BUFFER":
            extra = " buffers=" + str([(b["count"], b["bits"]) for b in s.get("buffers", [])])
        print("  sec[%2d] %-20s magic=0x%08x tamano=%6d count=%4d offset=%d%s" % (
            i, s["tipo"], s["magic"], s["tamano"], s["count"], s["offset"], extra))

    for tipo in ("MATERIALS", "SHADER_PARAMS", "GEOMETRY_SOCKETS"):
        s = next((x for x in mg["secciones"] if x["tipo"] == tipo), None)
        if not s:
            continue
        datos = gmraw[s["offset"] + 12:s["offset"] + s["tamano"]]
        print("\n== %s: %d B tras cabecera, count=%d" % (tipo, len(datos), s["count"]))
        print("primero 64 u32:", struct.unpack_from("<%dI" % min(64, len(datos) // 4), datos, 0))
        print(hexdump(datos, 512))

    subs = next(s for s in mg["secciones"] if s["tipo"] == "SUBMESH")["submeshes"]
    print("\n== SUBMESH %d" % len(subs))
    for i, sub in enumerate(subs):
        print("  sub[%2d] flags=%d vb=%d paleta=%d hueso=%d desc=%d shader=%d material=%d ib=%d prim=%d vb_off=%d nv=%d ib_off=%d ni=%d" % (
            i, sub["flags"], sub["vb_index"], sub["paleta_index"], sub["hueso_index"],
            sub["desconocido"], sub["shader_index"], sub["material_index"], sub["ib_index"],
            sub["primitiva"], sub["vb_offset"], sub["vertex_count"], sub["ib_offset"], sub["index_count"]))

    # atributos por buffer
    atrs = PZ._attrs(gmraw, mg["secciones"])
    print("\n== VERTEX_ATTRIBUTES por buffer")
    for vb, lst in sorted(atrs.items()):
        print("  vb %d: %s" % (vb, lst))

    # color por vertice por submalla (semantica COLOR, 4 B)
    np = __import__("numpy")
    vb_bufs = next(s for s in mg["secciones"] if s["tipo"] == "VERTEX_BUFFERS")["buffers"]
    print("\n== COLOR por vertice (u32 LE) por submalla")
    res = {}
    for i, sub in enumerate(subs):
        a = {nom: (off, dt, layer) for off, dt, nom, layer in atrs.get(sub["vb_index"], [])}
        if "COLOR" not in a:
            print("  sub[%2d] sin semantica COLOR" % i)
            continue
        co = a["COLOR"][0]
        b = vb_bufs[sub["vb_index"]]
        n = sub["vertex_count"]
        vals = collections.Counter()
        for k in range(n):
            o = b["offset"] + k * b["stride"] + co
            vals[struct.unpack_from("<I", gmraw, o)[0]] += 1
        top = vals.most_common(8)
        print("  sub[%2d] mat=%d shader=%d vb=%d stride=%d off=%d nv=%d  distintos=%d  top=%s" % (
            i, sub["material_index"], sub["shader_index"], sub["vb_index"], b["stride"], co, n,
            len(vals), [("0x%08x" % v, c, bytes([v & 255, (v >> 8) & 255, (v >> 16) & 255, (v >> 24) & 255])) for v, c in top]))
        res[i] = {"mat": sub["material_index"], "shader": sub["shader_index"], "nv": n,
                  "distintos": len(vals), "top": [["0x%08x" % v, c] for v, c in top]}
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventario.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
