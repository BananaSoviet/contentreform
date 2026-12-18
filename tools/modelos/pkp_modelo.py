#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""pkp_modelo.py - ciclo completo modelo: contenedor -> G1M -> editable -> G1M -> contenedor.

**Que hace.** Extrae una entrada `G1M` del contenedor, la saca a un formato
editable con la herramienta de la comunidad, la vuelve a empaquetar y comprueba
que la malla es la misma. No reimplementa el G1M: llama a `gust_stuff` (GPL-3.0)
como dependencia declarada. Los binarios y el codigo de terceros **no** se
copian al repo.

**Dependencia externa** (no vendorizada):

    eArmada8/gust_stuff   GPL-3.0   https://github.com/eArmada8/gust_stuff
    necesita numpy y pyquaternion en un Python 3.10+

Se declara por variable de entorno o por argumento:

    PKP_GUST_STUFF=<carpeta del clone de gust_stuff>
    PKP_GUST_PYTHON=<python con numpy y pyquaternion>

**Formato intermedio.** `.fmt` (declaracion de atributos de vertice),
`.vb` (vertices), `.ib` (indices) y `mesh_metadata.json` (todo lo que no es
geometria). Es el que usa `gust_stuff` y el que entiende el plugin de Blender de
3DMigoto; se puede editar con cualquier editor binario o volver a exportar.

**Los tres numeros del ciclo** los mide `g1m.geometria()` sobre el fichero
original y sobre el reempaquetado, no sobre lo que diga la herramienta: vertice
declarado, indices y triangulos (con los degenerados de la tira separados).

Subcomandos:

    extraer    <entrada>            saca la entrada a un .g1m suelto (+ sidecar .json)
    exportar   <g1m>                llama a gust_stuff -> .fmt/.ib/.vb/mesh_metadata.json
    importar   <g1m>                llama a gust_stuff -> reempaqueta el .g1m en su sitio
    comparar   <a.g1m> <b.g1m>      cifras de malla y diferencia byte a byte
    meter      <entrada> <g1m>      devuelve el .g1m al contenedor (copia nueva) y verifica
    roundtrip  <entrada>            los cinco pasos seguidos, con informe JSON
    roundtrip-fdata <fdata> --nombre 0x...  el mismo ciclo sobre un modelo de un .fdata

Solo escribe en `--workdir` (por defecto `build/modelos/<entrada>`). El dump
nunca se abre en escritura: `pokopia.paths.guard_writable` lo bloquea y el
contenedor de salida se escribe donde diga `--out-dir`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ_REPO = os.path.dirname(os.path.dirname(AQUI))
if RAIZ_REPO not in sys.path:
    sys.path.insert(0, RAIZ_REPO)
if AQUI not in sys.path:
    sys.path.insert(0, AQUI)

import g1m  # noqa: E402
from pokopia.container import (  # noqa: E402
    read_container,
    read_file,
    read_index,
    unpack_entry,
    verify,
    write_container,
)

IDX_NAME = "LI_C0_R.IDX"
BIN_NAME = "LD_C0_R.BIN"
SIDECAR = ".pkp-modelo.json"


# ---------------------------------------------------------------------------
# Rutas y entorno
# ---------------------------------------------------------------------------

def resolver_romfs(args) -> tuple[str, str]:
    if args.idx and args.bin:
        return args.idx, args.bin
    romfs = args.romfs or os.environ.get("PKP_ROMFS")
    if not romfs:
        raise SystemExit("falta --romfs (o PKP_ROMFS), o bien --idx y --bin")
    return os.path.join(romfs, IDX_NAME), os.path.join(romfs, BIN_NAME)


def resolver_gust(args) -> tuple[str, str]:
    gust = args.gust or os.environ.get("PKP_GUST_STUFF")
    py = args.python or os.environ.get("PKP_GUST_PYTHON")
    if not gust:
        raise SystemExit("falta --gust o PKP_GUST_STUFF (clone de eArmada8/gust_stuff)")
    guion_exp = os.path.join(gust, "g1m_export_meshes.py")
    guion_imp = os.path.join(gust, "g1m_import_meshes.py")
    for ruta in (guion_exp, guion_imp):
        if not os.path.isfile(ruta):
            raise SystemExit("no existe %s: el clone de gust_stuff esta incompleto" % ruta)
    if not py:
        raise SystemExit("falta --python o PKP_GUST_PYTHON (interprete con numpy y pyquaternion)")
    return gust, py


def sha256_bytes(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def sha256_file(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for trozo in iter(lambda: fh.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# extraer
# ---------------------------------------------------------------------------

def extraer(idx_path: str, bin_path: str, entrada: int, salida: str) -> dict:
    """Saca una entrada del contenedor a un fichero suelto con su sidecar."""
    entries, bin_data = read_container(idx_path, bin_path)
    if not 0 <= entrada < len(entries):
        raise SystemExit("entrada %d fuera de rango (0..%d)" % (entrada, len(entries) - 1))
    blob = unpack_entry(bin_data, entries[entrada], entrada)
    clase = g1m.clasificar(blob)
    if clase["tipo"] not in ("g1m", "g1t"):
        raise SystemExit("la entrada %d no es G1M ni G1T (%s)" % (entrada, clase["tipo"]))
    off = clase.get("offset", 0)
    cuerpo = blob[off:]
    os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
    with open(salida, "wb") as fh:
        fh.write(cuerpo)
    meta = {
        "entrada": entrada,
        "tipo": clase["tipo"],
        "desplazamiento": off,
        "envoltorio_hex": blob[:off].hex(),
        "bytes_entrada": len(blob),
        "bytes_fichero": len(cuerpo),
        "flag_indice": entries[entrada].flag,
        "sha256_entrada": sha256_bytes(blob),
        "sha256_fichero": sha256_bytes(cuerpo),
        "idx": os.path.abspath(idx_path),
        "bin": os.path.abspath(bin_path),
    }
    with open(salida + SIDECAR, "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=1)
    return meta


# ---------------------------------------------------------------------------
# gust_stuff
# ---------------------------------------------------------------------------

def _ejecutar(cmd: list[str], que: str) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise SystemExit("%s fallo (exit %d):\n%s\n%s"
                         % (que, res.returncode, res.stdout, res.stderr))
    return res.stdout


def exportar(gust: str, python: str, g1m_path: str) -> dict:
    """Exporta la malla a .fmt/.ib/.vb + mesh_metadata.json junto al .g1m."""
    g1m_abs = os.path.abspath(g1m_path)
    carpeta = g1m_abs[:-4] if g1m_abs.lower().endswith(".g1m") else g1m_abs
    if os.path.isdir(carpeta):
        shutil.rmtree(carpeta)
    salida = _ejecutar([python, os.path.join(gust, "g1m_export_meshes.py"), "-o", g1m_abs],
                       "g1m_export_meshes.py")
    if not os.path.isfile(os.path.join(carpeta, "mesh_metadata.json")):
        raise SystemExit("la exportacion no dejo mesh_metadata.json en %s" % carpeta)
    return {"carpeta": carpeta, "salida": salida.strip(), "ficheros": sorted(os.listdir(carpeta))}


def importar(gust: str, python: str, g1m_path: str) -> dict:
    """Reempaqueta el .g1m desde su carpeta editable (deja un .bak al lado)."""
    g1m_abs = os.path.abspath(g1m_path)
    antes = sha256_file(g1m_abs)
    salida = _ejecutar([python, os.path.join(gust, "g1m_import_meshes.py"), g1m_abs],
                       "g1m_import_meshes.py")
    despues = sha256_file(g1m_abs)
    return {"salida": salida.strip(), "sha256_antes": antes, "sha256_despues": despues,
            "cambio": antes != despues, "bytes": os.path.getsize(g1m_abs)}


# ---------------------------------------------------------------------------
# comparar
# ---------------------------------------------------------------------------

def campos_u32(buf: bytes) -> list[dict]:
    """Lista de campos u32 con nombre y valor: cabeceras, chunks y secciones.

    Sirve para explicar una diferencia sin decir «difieren 104 bytes»: se compara
    campo a campo y se ve cual cambio y cuanto.
    """
    out = []
    g = g1m.parse_g1m(buf)
    tamano, primer, reservado, n = struct.unpack_from("<IIII", buf, 8)
    out += [{"nombre": "G1M.tamano", "offset": 8, "valor": tamano},
            {"nombre": "G1M.offset_primer_chunk", "offset": 12, "valor": primer},
            {"nombre": "G1M.reservado", "offset": 16, "valor": reservado},
            {"nombre": "G1M.n_chunks", "offset": 20, "valor": n}]
    for c in g["chunks"]:
        ver = struct.unpack_from("<I", buf, c["offset"] + 4)[0]
        out += [{"nombre": "chunk %s.version" % c["magic"], "offset": c["offset"] + 4, "valor": ver},
                {"nombre": "chunk %s.tamano" % c["magic"], "offset": c["offset"] + 8,
                 "valor": c["tamano"]}]
    gm = g1m.chunk(g, "GM1G")
    if gm is None:
        return out
    gmg = g1m.parse_g1mg(gm["datos"])
    base = gm["offset"]
    # `GM1G.version` y `GM1G.tamano` son los mismos u32 que el chunk GM1G: no se
    # repiten aqui. El offset de cada seccion tampoco es un campo del fichero
    # (se deduce encadenando tamanos), asi que se compara aparte, en `secciones`.
    out.append({"nombre": "GM1G.n_secciones", "offset": base + 44,
                "valor": gmg["n_secciones"]})
    for s in gmg["secciones"]:
        off = base + s["offset"]
        out += [{"nombre": "%s.tamano" % s["tipo"], "offset": off + 4, "valor": s["tamano"]},
                {"nombre": "%s.count" % s["tipo"], "offset": off + 8, "valor": s["count"]}]
        for k, b in enumerate(s.get("buffers", [])):
            if s["tipo"] == "INDEX_BUFFER":
                out += [{"nombre": "INDEX_BUFFER[%d].count" % k, "offset": off + 12,
                         "valor": b["count"]},
                        {"nombre": "INDEX_BUFFER[%d].bits" % k, "offset": off + 16,
                         "valor": b["bits"]}]
            else:
                out += [{"nombre": "VERTEX_BUFFERS[%d].stride" % k, "offset": off + 16,
                         "valor": b["stride"]},
                        {"nombre": "VERTEX_BUFFERS[%d].count" % k, "offset": off + 20,
                         "valor": b["count"]}]
        for k, sub in enumerate(s.get("submeshes", [])):
            nombres = ("flags", "vb_index", "paleta_index", "hueso_index", "desconocido",
                       "shader_index", "material_index", "ib_index", "desconocido2",
                       "primitiva", "vb_offset", "vertex_count", "ib_offset", "index_count")
            for j, nombre in enumerate(nombres):
                out.append({"nombre": "SUBMESH[%d].%s" % (k, nombre),
                            "offset": off + 12 + 4 * j, "valor": sub[nombre]})
    return out


def regiones(buf: bytes) -> list[dict]:
    """Trozos con nombre de un G1M: cabeceras, datos de cada chunk y de cada seccion."""
    out = []
    g = g1m.parse_g1m(buf)
    out.append({"nombre": "G1M.cabecera", "inicio": 0, "fin": g["offset_primer_chunk"]})
    for c in g["chunks"]:
        out.append({"nombre": "chunk %s.cabecera" % c["magic"], "inicio": c["offset"],
                    "fin": c["offset"] + 12})
        out.append({"nombre": "chunk %s.datos" % c["magic"], "inicio": c["offset"] + 12,
                    "fin": c["offset"] + c["tamano"]})
    gm = g1m.chunk(g, "GM1G")
    if gm is None:
        return out
    gmg = g1m.parse_g1mg(gm["datos"])
    base = gm["offset"]
    out.append({"nombre": "GM1G.cabecera", "inicio": base, "fin": base + 48})
    for s in gmg["secciones"]:
        off = base + s["offset"]
        fin = min(off + s["tamano"], len(buf))
        out.append({"nombre": "GM1G.seccion %s" % s["tipo"], "inicio": off + 12, "fin": fin})
    out.sort(key=lambda r: r["inicio"])
    return out


def comparar_estructura(a: bytes, b: bytes) -> dict:
    """Diferencias explicadas por campo y por region, no por tramos de bytes.

    Las regiones se comparan **enmascarando** los u32 que ya salen en
    `campos_distintos`: asi «regiones distintas» dice donde cambia el contenido y
    no donde cambia un campo de tamano que ya esta listado arriba.
    """
    campos_a = {c["nombre"]: c for c in campos_u32(a)}
    campos_b = {c["nombre"]: c for c in campos_u32(b)}
    campos = []
    mascara = set()
    for nombre, ca in campos_a.items():
        va = ca["valor"]
        vb = campos_b.get(nombre, {}).get("valor")
        if va != vb:
            campos.append({"campo": nombre, "offset": ca["offset"],
                           "a": va, "b": vb, "delta": (vb - va) if vb is not None else None})
            mascara.update(range(ca["offset"], ca["offset"] + 4))

    # Donde ha quedado cada seccion: los offsets no son campos del fichero, se
    # deducen encadenando tamanos, asi que se comparan como posiciones.
    def secciones(buf):
        g = g1m.parse_g1m(buf)
        gm = g1m.chunk(g, "GM1G")
        if gm is None:
            return {}
        gmg = g1m.parse_g1mg(gm["datos"])
        return {s["tipo"]: gm["offset"] + s["offset"] for s in gmg["secciones"]}

    sa, sb = secciones(a), secciones(b)
    movidas = [{"seccion": t, "offset_a": sa[t], "offset_b": sb.get(t),
                "delta": (sb[t] - sa[t]) if t in sb else None}
               for t in sa if t not in sb or sa[t] != sb[t]]

    regiones_a = {r["nombre"]: r for r in regiones(a)}
    regiones_b = {r["nombre"]: r for r in regiones(b)}
    regs = []
    for nombre, ra in regiones_a.items():
        rb = regiones_b.get(nombre)
        if rb is None:
            regs.append({"region": nombre, "estado": "solo en A"})
            continue
        to_a = a[ra["inicio"]:ra["fin"]]
        to_b = b[rb["inicio"]:rb["fin"]]
        if len(to_a) != len(to_b):
            regs.append({"region": nombre, "bytes_a": len(to_a), "bytes_b": len(to_b),
                         "iguales": False, "motivo": "cambia de longitud"})
            continue
        iguales = True
        for k in range(len(to_a)):
            if ra["inicio"] + k in mascara:
                continue
            if to_a[k] != to_b[k]:
                iguales = False
                break
        regs.append({"region": nombre, "bytes_a": len(to_a), "bytes_b": len(to_b),
                     "iguales": iguales})
    return {"campos_distintos": campos,
            "secciones_movidas": movidas,
            "regiones_distintas": [r for r in regs if not r.get("iguales")],
            "regiones_iguales": [r["region"] for r in regs if r.get("iguales")],
            "total_regiones": len(regs)}


def comparar(a_path: str, b_path: str) -> dict:
    """Cifras de malla de los dos ficheros y diferencia byte a byte."""
    a = read_file(a_path)
    b = read_file(b_path)
    ga = g1m.parse_g1m(a)
    gb = g1m.parse_g1m(b)
    geo_a = g1m.geometria(ga)
    geo_b = g1m.geometria(gb)
    res = {
        "a": os.path.abspath(a_path),
        "b": os.path.abspath(b_path),
        "bytes_a": len(a),
        "bytes_b": len(b),
        "sha256_a": sha256_bytes(a),
        "sha256_b": sha256_bytes(b),
        "identicos": a == b,
        "problemas_a": g1m.problemas(a),
        "problemas_b": g1m.problemas(b),
        "vertices_a": geo_a["vertices"],
        "vertices_b": geo_b["vertices"],
        "indices_a": geo_a["indices"],
        "indices_b": geo_b["indices"],
        "triangulos_a": geo_a["triangulos"],
        "triangulos_b": geo_b["triangulos"],
        "mallas_a": [{k: v for k, v in m.items()
                      if k not in ("conjunto_triangulos", "secuencia_triangulos")}
                     for m in geo_a["mallas"]],
        "mallas_b": [{k: v for k, v in m.items()
                      if k not in ("conjunto_triangulos", "secuencia_triangulos")}
                     for m in geo_b["mallas"]],
        "mismo_conjunto_triangulos": all(
            ma["conjunto_triangulos"] == mb["conjunto_triangulos"]
            for ma, mb in zip(geo_a["mallas"], geo_b["mallas"])),
        "mismo_orden_triangulos": all(
            ma["secuencia_triangulos"] == mb["secuencia_triangulos"]
            for ma, mb in zip(geo_a["mallas"], geo_b["mallas"])),
        "tramos_distintos": g1m.diferencias(a, b),
        "estructura": comparar_estructura(a, b),
        "chunks_a": [{"magic": c["magic"], "tamano": c["tamano"], "offset": c["offset"]}
                     for c in ga["chunks"]],
        "chunks_b": [{"magic": c["magic"], "tamano": c["tamano"], "offset": c["offset"]}
                     for c in gb["chunks"]],
    }
    res["ok_estructural"] = not res["problemas_a"] and not res["problemas_b"]
    res["ok_malla"] = (res["vertices_a"] == res["vertices_b"]
                       and res["triangulos_a"] == res["triangulos_b"]
                       and res["mismo_conjunto_triangulos"])
    return res


def imprimir_comparacion(res: dict) -> None:
    print("A: %s  (%d B, sha256 %s)" % (res["a"], res["bytes_a"], res["sha256_a"][:16]))
    print("B: %s  (%d B, sha256 %s)" % (res["b"], res["bytes_b"], res["sha256_b"][:16]))
    print("ficheros identicos: %s" % res["identicos"])
    print("vertices     : %d  vs  %d" % (res["vertices_a"], res["vertices_b"]))
    print("indices      : %d  vs  %d" % (res["indices_a"], res["indices_b"]))
    print("triangulos   : %d  vs  %d  (reales, sin los degenerados de la tira)"
          % (res["triangulos_a"], res["triangulos_b"]))
    for ma, mb in zip(res["mallas_a"], res["mallas_b"]):
        print("  malla %d: %s vtx %d/%d, idx %d/%d, tris %d/%d (degenerados %d/%d)"
              % (ma["submesh"], ma["topologia"], ma["vertices"], mb["vertices"],
                 ma["indices"], mb["indices"], ma["triangulos"], mb["triangulos"],
                 ma["triangulos_degenerados"], mb["triangulos_degenerados"]))
    print("mismo conjunto de triangulos: %s" % res["mismo_conjunto_triangulos"])
    print("estructura valida: A %s / B %s"
          % ("si" if not res["problemas_a"] else res["problemas_a"],
             "si" if not res["problemas_b"] else res["problemas_b"]))
    print("chunks A: %s" % [(c["magic"], c["tamano"]) for c in res["chunks_a"]])
    print("chunks B: %s" % [(c["magic"], c["tamano"]) for c in res["chunks_b"]])
    est = res["estructura"]
    print("campos u32 con valor distinto: %d" % len(est["campos_distintos"]))
    for c in est["campos_distintos"]:
        delta = "" if c["delta"] is None else "  (%+d)" % c["delta"]
        print("  %-32s offset %-6d %s -> %s%s" % (c["campo"], c["offset"], c["a"], c["b"], delta))
    if est["secciones_movidas"]:
        print("secciones que cambian de posicion (no son campos, se deducen):")
        for s in est["secciones_movidas"]:
            print("  %-18s %s -> %s  (%+d)"
                  % (s["seccion"], s["offset_a"], s["offset_b"], s["delta"]))
    print("regiones con contenido distinto: %d de %d"
          % (len(est["regiones_distintas"]), est["total_regiones"]))
    for r in est["regiones_distintas"]:
        print("  %-28s %s" % (r["region"], r.get("motivo") or r.get("estado") or
                              "%d -> %d bytes" % (r["bytes_a"], r["bytes_b"])))
    print("tramos de bytes que difieren (sin alinear): %d" % len(res["tramos_distintos"]))


# ---------------------------------------------------------------------------
# meter
# ---------------------------------------------------------------------------

def meter(idx_path: str, bin_path: str, entrada: int, g1m_path: str,
          out_dir: str, sidecar: str | None = None) -> dict:
    """Devuelve el .g1m al contenedor en una copia nueva y comprueba la entrada."""
    side_path = sidecar or (g1m_path + SIDECAR)
    if not os.path.isfile(side_path):
        raise SystemExit("falta el sidecar %s: usa `extraer` para sacar la entrada" % side_path)
    with open(side_path, encoding="utf-8") as fh:
        side = json.load(fh)
    if side["entrada"] != entrada:
        raise SystemExit("el sidecar dice entrada %d y se pide %d" % (side["entrada"], entrada))
    envoltorio = bytes.fromhex(side["envoltorio_hex"])
    cuerpo = read_file(g1m_path)
    blob = envoltorio + cuerpo

    os.makedirs(out_dir, exist_ok=True)
    out_idx = os.path.join(out_dir, IDX_NAME)
    out_bin = os.path.join(out_dir, BIN_NAME)
    if os.path.exists(out_idx):
        os.remove(out_idx)
    if os.path.exists(out_bin):
        os.remove(out_bin)
    write_container(idx_path, bin_path, out_idx, out_bin, replace={entrada: blob})

    informe = verify(out_idx, out_bin, verbose=False)
    nuevos, datos = read_container(out_idx, out_bin)
    leido = unpack_entry(datos, nuevos[entrada], entrada)
    res = {
        "out_idx": os.path.abspath(out_idx),
        "out_bin": os.path.abspath(out_bin),
        "bytes_blob": len(blob),
        "bytes_entrada_releida": len(leido),
        "entrada_identica": leido == blob,
        "problemas_contenedor": informe.get("problemas", informe.get("problems", [])),
        "contenedor": informe,
    }
    return res


# ---------------------------------------------------------------------------
# roundtrip
# ---------------------------------------------------------------------------

def roundtrip(args) -> dict:
    idx_path, bin_path = resolver_romfs(args)
    gust, python = resolver_gust(args)
    entrada = args.entrada
    work = os.path.abspath(args.workdir or os.path.join("build", "modelos", str(entrada)))
    os.makedirs(work, exist_ok=True)

    orig = os.path.join(work, "origen.g1m")
    ciclo_dir = os.path.join(work, "ciclo")
    if os.path.isdir(ciclo_dir):
        shutil.rmtree(ciclo_dir)
    os.makedirs(ciclo_dir)
    ciclo = os.path.join(ciclo_dir, "modelo.g1m")

    print("== 1/6 extraer #%d del contenedor" % entrada)
    meta = extraer(idx_path, bin_path, entrada, orig)
    print("   %s (%d B, envoltorio %d B)" % (orig, meta["bytes_fichero"], meta["desplazamiento"]))
    shutil.copy2(orig, ciclo)

    print("== 2/6 exportar a formato editable (gust_stuff)")
    exp1 = exportar(gust, python, ciclo)
    print("   %s" % ", ".join(exp1["ficheros"]))

    print("== 3/6 reempaquetar desde lo editable")
    imp = importar(gust, python, ciclo)
    print("   %s -> %d B (cambio: %s)" % (os.path.basename(ciclo), imp["bytes"], imp["cambio"]))

    print("== 4/6 volver a abrir el reempaquetado con la misma herramienta")
    ver_dir = os.path.join(work, "verificacion")
    if os.path.isdir(ver_dir):
        shutil.rmtree(ver_dir)
    os.makedirs(ver_dir)
    ver = os.path.join(ver_dir, "modelo.g1m")
    shutil.copy2(ciclo, ver)
    exp2 = exportar(gust, python, ver)
    print("   %s" % ", ".join(exp2["ficheros"]))

    print("== 5/6 comparar malla y bytes")
    comp = comparar(orig, ciclo)
    imprimir_comparacion(comp)

    met = None
    if not args.sin_contenedor:
        print("== 6/6 devolver al contenedor y verificar")
        out_dir = os.path.join(work, "contenedor")
        met = meter(idx_path, bin_path, entrada, ciclo, out_dir, sidecar=orig + SIDECAR)
        print("   entrada releida %d B, identica: %s"
              % (met["bytes_entrada_releida"], met["entrada_identica"]))
        conteo = met["contenedor"]
        print("   contenedor: %s" % {k: conteo[k] for k in list(conteo)[:6] if k != "detalles"})
    else:
        print("== 6/6 devolver al contenedor: OMITIDO (--sin-contenedor)")

    informe = {
        "entrada": entrada,
        "workdir": work,
        "extraccion": meta,
        "exportacion": exp1,
        "importacion": imp,
        "verificacion_export": exp2,
        "comparacion": comp,
        "contenedor": met,
        "resultado": {
            "vertices_iguales": comp["vertices_a"] == comp["vertices_b"],
            "indices_iguales": comp["indices_a"] == comp["indices_b"],
            "triangulos_iguales": comp["triangulos_a"] == comp["triangulos_b"],
            "mismos_triangulos": comp["mismo_conjunto_triangulos"],
            "estructura_valida": comp["ok_estructural"],
            "vuelve_a_abrir": bool(exp2["ficheros"]),
            "entra_en_el_contenedor": met["entrada_identica"] if met else None,
        },
    }
    ruta = os.path.join(work, "roundtrip.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(informe, fh, indent=1)
    print("\ninforme: %s" % ruta)
    return informe


# ---------------------------------------------------------------------------
# roundtrip sobre un modelo de un .fdata
# ---------------------------------------------------------------------------

def extraer_de_fdata(fdata_path: str, nombre: str, salida: str) -> dict:
    """Saca de un `.fdata` la entrada `g1m` con ese `name_hash`.

    El `.fdata` se abre en lectura; lo unico que se escribe es `salida`.
    `nombre` acepta `0x03e55abe` o `03e55abe` (el id que usa `pkp fdata list` y
    el que aparece en el nombre de fichero que deja `pkp fdata extract`).
    """
    from pokopia import fdata as fdata_mod

    texto = nombre.strip().lower()
    if texto.startswith("0x"):
        texto = texto[2:]
    try:
        objetivo = int(texto, 16)
    except ValueError:
        raise SystemExit("nombre no interpretable como hex: %r" % nombre)
    wanted = fdata_mod.parse_type("g1m")
    disponibles = []
    for entry in fdata_mod.iter_entries(fdata_path):
        if entry.type_ktid != wanted:
            continue
        disponibles.append("0x%08x" % entry.name_hash)
        if entry.name_hash != objetivo:
            continue
        datos = fdata_mod.read_entry_from(fdata_path, entry)
        os.makedirs(os.path.dirname(os.path.abspath(salida)), exist_ok=True)
        with open(salida, "wb") as fh:
            fh.write(datos)
        return {"fdata": os.path.abspath(fdata_path), "nombre": "0x%08x" % objetivo,
                "salida": os.path.abspath(salida), "bytes": len(datos),
                "comprimido": entry.is_compressed,
                "sha256": sha256_bytes(datos)}
    raise SystemExit("no hay g1m 0x%08x en %s; hay %d: %s"
                     % (objetivo, os.path.abspath(fdata_path), len(disponibles),
                        ", ".join(disponibles[:8]) + (" ..." if len(disponibles) > 8 else "")))


def roundtrip_fdata(args) -> dict:
    """Ciclo completo sobre un modelo que vive dentro de un `.fdata`."""
    gust, python = resolver_gust(args)
    work = os.path.abspath(args.workdir or os.path.join("build", "modelos", "fdata-rt"))
    os.makedirs(work, exist_ok=True)
    orig = os.path.join(work, "origen.g1m")
    ciclo = os.path.join(work, "ciclo.g1m")
    ver = os.path.join(work, "verificacion.g1m")

    print("== 1/5 sacar el modelo del .fdata")
    meta = extraer_de_fdata(args.fdata, args.nombre, orig)
    print("   %s (%d B, comprimido: %s)" % (orig, meta["bytes"], meta["comprimido"]))
    with open(orig, "rb") as fh:
        cuerpo = fh.read()
    if not g1m.problemas(cuerpo):
        print("   estructura valida: si")
    else:
        print("   estructura valida: NO %s" % g1m.problemas(cuerpo))
    shutil.copy2(orig, ciclo)
    if os.path.exists(ciclo + ".bak"):
        os.remove(ciclo + ".bak")

    print("== 2/5 exportar a formato editable (gust_stuff)")
    exp1 = exportar(gust, python, ciclo)
    print("   %s" % ", ".join(exp1["ficheros"]))

    print("== 3/5 reempaquetar desde lo editable")
    imp = importar(gust, python, ciclo)
    print("   %d B (cambio: %s)" % (imp["bytes"], imp["cambio"]))

    print("== 4/5 volver a abrir el reempaquetado con la misma herramienta")
    shutil.copy2(ciclo, ver)
    exp2 = exportar(gust, python, ver)
    print("   %s" % ", ".join(exp2["ficheros"]))
    # Los .vb/.ib exportados de los dos ficheros tienen que dar el mismo md5: es
    # la prueba de que los valores por vertice y los indices no han cambiado.
    iguales = {}
    for fichero in sorted(os.listdir(exp1["carpeta"])):
        if not fichero.endswith((".vb", ".ib")):
            continue
        a = sha256_file(os.path.join(exp1["carpeta"], fichero))
        b = sha256_file(os.path.join(exp2["carpeta"], fichero))
        iguales[fichero] = {"sha256_a": a, "sha256_b": b, "iguales": a == b}
        print("   %-6s %s" % (fichero, "identico" if a == b else "DISTINTO"))

    print("== 5/5 comparar malla y bytes")
    comp = comparar(orig, ciclo)
    imprimir_comparacion(comp)

    informe = {
        "fdata": os.path.abspath(args.fdata),
        "modelo": meta["nombre"],
        "workdir": work,
        "extraccion": meta,
        "exportacion": exp1,
        "importacion": imp,
        "verificacion_export": exp2,
        "vb_ib_reexportados": iguales,
        "comparacion": comp,
        "resultado": {
            "vertices_iguales": comp["vertices_a"] == comp["vertices_b"],
            "indices_iguales": comp["indices_a"] == comp["indices_b"],
            "triangulos_iguales": comp["triangulos_a"] == comp["triangulos_b"],
            "mismos_triangulos": comp["mismo_conjunto_triangulos"],
            "vb_ib_identicos": all(v["iguales"] for v in iguales.values()) if iguales else None,
            "estructura_valida": comp["ok_estructural"],
        },
    }
    ruta = os.path.join(work, "roundtrip-fdata.json")
    with open(ruta, "w", encoding="utf-8") as fh:
        json.dump(informe, fh, indent=1)
    print("\ninforme: %s" % ruta)
    return informe


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Ciclo modelo G1M: contenedor <-> editable <-> contenedor.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def comunes(p):
        p.add_argument("--romfs")
        p.add_argument("--idx")
        p.add_argument("--bin")
        p.add_argument("--gust")
        p.add_argument("--python")

    p = sub.add_parser("extraer", help="saca una entrada a un .g1m suelto")
    comunes(p)
    p.add_argument("entrada", type=int)
    p.add_argument("--salida", required=True)

    p = sub.add_parser("exportar", help="llama a gust_stuff para sacar .fmt/.ib/.vb")
    comunes(p)
    p.add_argument("g1m")

    p = sub.add_parser("importar", help="llama a gust_stuff para reempaquetar el .g1m")
    comunes(p)
    p.add_argument("g1m")

    p = sub.add_parser("comparar", help="cifras de malla y diferencia byte a byte")
    p.add_argument("a")
    p.add_argument("b")

    p = sub.add_parser("meter", help="devuelve el .g1m al contenedor, en una copia nueva")
    comunes(p)
    p.add_argument("entrada", type=int)
    p.add_argument("g1m")
    p.add_argument("--out-dir", required=True)
    p.add_argument("--sidecar", help="sidecar .pkp-modelo.json del `extraer` original")

    p = sub.add_parser("roundtrip", help="el ciclo completo, con informe JSON")
    comunes(p)
    p.add_argument("entrada", type=int)
    p.add_argument("--workdir")
    p.add_argument("--sin-contenedor", action="store_true",
                   help="no reempaquetar el contenedor (solo el ciclo del G1M)")

    p = sub.add_parser("roundtrip-fdata",
                       help="el ciclo sobre un modelo que vive dentro de un .fdata")
    comunes(p)
    p.add_argument("fdata", help="fichero .fdata (PDRK/IDRK) de donde sale el modelo")
    p.add_argument("--nombre", required=True,
                   help="name_hash del modelo: 0x03e55abe (lo lista `pkp fdata list`)")
    p.add_argument("--workdir")

    args = ap.parse_args(argv)

    if args.cmd == "extraer":
        idx_path, bin_path = resolver_romfs(args)
        meta = extraer(idx_path, bin_path, args.entrada, args.salida)
        print(json.dumps(meta, indent=1))
        return 0
    if args.cmd == "exportar":
        gust, python = resolver_gust(args)
        print(json.dumps(exportar(gust, python, args.g1m), indent=1))
        return 0
    if args.cmd == "importar":
        gust, python = resolver_gust(args)
        print(json.dumps(importar(gust, python, args.g1m), indent=1))
        return 0
    if args.cmd == "comparar":
        res = comparar(args.a, args.b)
        imprimir_comparacion(res)
        return 0 if res["ok_malla"] and res["ok_estructural"] else 1
    if args.cmd == "meter":
        idx_path, bin_path = resolver_romfs(args)
        print(json.dumps(meter(idx_path, bin_path, args.entrada, args.g1m, args.out_dir,
                              sidecar=args.sidecar), indent=1))
        return 0
    if args.cmd == "roundtrip-fdata":
        res = roundtrip_fdata(args)
        return 0 if all(v for k, v in res["resultado"].items() if v is not None) else 1
    return 0 if roundtrip(args) else 1


if __name__ == "__main__":
    raise SystemExit(main())
