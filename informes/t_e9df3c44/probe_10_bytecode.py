"""10 — La capa de codigo real en 3.0.0: los 36 scripts de bytecode KTGL
(`mud`) embebidos en entradas `kidsobjdb`, parseados con la estructura de
RDBExplorer `ScriptParser` (MIT, Core/Formats/Bytecode/ScriptParser.cs).

Solo lectura. Mide:
  A) los 36 scripts: nombres, simbolos, externos, literales, bytecode; caminado
     de opcodes (mismo mapa de argumentos que RDBExplorer)
  B) TODOS los nombres de host invocados (tabla `names`) y los literales de
     cada script: busqueda de paint / color / speciality / skill / talk /
     dialog / menu / screen / ui
  C) cuantos scripts tocan algo de pintura, especialidades o UI

Uso: python probe_10_bytecode.py <romfs>
"""
import os
import re
import struct
import sys

from probe_util import KIT
from pokopia import fdata

FECHA = b"2011-04-29T14:26:48+0900"
TOKENS = ("paint", "color", "special", "skill", "talk", "dialog", "skit",
          "menu", "screen", "itemcolor", "wheel", "ui::", "::ui")

OPS = set(range(1, 20)) | {21, 22, 25, 27, 28, 29, 31, 34, 35, 36, 37, 38,
                           39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50,
                           51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62,
                           63, 64, 65, 67, 68, 73, 74, 76, 77, 78, 80, 81, 82}
ARG_U16 = {1, 25, 27, 28, 29, 31, 47, 58, 59, 60, 61, 62, 64, 77, 78, 80, 81}
ARG_I32 = {5, 17, 34, 35, 36, 41, 49}
ARG_U32 = {48}
ARG_F32 = {45}


class Fallo(Exception):
    pass


def leer_str(b, pos, ln):
    if pos + ln > len(b):
        raise Fallo("cadena fuera de rango")
    return b[pos:pos + ln].decode("utf-8", "replace"), pos + ln


def parsear(b, inicio):
    pos = inicio
    n = b[pos]
    pos += 1
    ver, pos = leer_str(b, pos, n)
    if FECHA.decode() not in ver:
        raise Fallo("version inesperada")
    names_count = struct.unpack_from("<H", b, pos)[0]
    pos += 2
    names = []
    for _ in range(names_count):
        ln, h = struct.unpack_from("<HI", b, pos)
        pos += 6
        s, pos = leer_str(b, pos, ln + 1)
        names.append((h, s.rstrip("\x00")))
    syms_count = struct.unpack_from("<H", b, pos)[0]
    pos += 2 + syms_count * 6
    exts_count = struct.unpack_from("<H", b, pos)[0]
    pos += 2 + exts_count * 4
    tablas = []
    for _ in range(3):
        c = struct.unpack_from("<H", b, pos)[0]
        pos += 2 + 2 * c
        tablas.append(c)
    built_count = struct.unpack_from("<H", b, pos)[0]
    pos += 2 + built_count * 4
    lits_count = struct.unpack_from("<H", b, pos)[0]
    pos += 2
    lits = []
    for _ in range(lits_count):
        ln = struct.unpack_from("<H", b, pos)[0]
        pos += 2
        s, pos = leer_str(b, pos, ln + 1)
        lits.append(s.rstrip("\x00"))
    bcs = struct.unpack_from("<I", b, pos)[0]
    pos += 4
    if pos % 2:
        pos += 1
    bc = b[pos:pos + bcs]
    return {"version": ver, "names": names, "syms": syms_count,
            "exts": exts_count, "tablas": tablas, "builtins": built_count,
            "lits": lits, "bc": bc, "fin": pos + bcs, "total": len(b)}


def caminar(bc):
    pos = instr = desc = 0
    ops = {}
    while pos + 2 <= len(bc):
        op = struct.unpack_from("<H", bc, pos)[0]
        pos += 2
        instr += 1
        if op in (0, 0xFFFF):
            continue
        if op in ARG_U16:
            pos += 2
        elif op in ARG_I32 or op in ARG_U32 or op in ARG_F32:
            pos += 4
        elif op == 53:
            if pos + 2 > len(bc):
                break
            k = struct.unpack_from("<H", bc, pos)[0]
            pos += 2 + k * 8
        elif op == 44:
            k = struct.unpack_from("<H", bc, pos)[0]
            pos += 2 + k * 4
        elif op == 46:
            k = struct.unpack_from("<H", bc, pos)[0]
            pos += 2 + k * 4
        if op not in OPS:
            desc += 1
            ops[op] = ops.get(op, 0) + 1
        if pos > len(bc):
            break
    return {"instr": instr, "fin_exacto": pos == len(bc), "desc": desc,
            "ops": ops}


def main(romfs):
    scripts = []
    aqui = os.path.dirname(os.path.abspath(__file__))
    lista = None
    ruta_json = os.path.join(aqui, "salidas", "08-barrido.json")
    if os.path.exists(ruta_json):
        import json
        with open(ruta_json, encoding="utf-8") as fh:
            lista = {(h["fdata"], int(h["name_hash"], 16))
                     for h in json.load(fh)["bytecode"]}
        print("lista de entradas tomada de salidas/08-barrido.json: %d" % len(lista))
    for ruta in fdata.find_fdata(romfs):
        for ent in fdata.iter_entries(ruta):
            if lista is not None:
                clave = (os.path.basename(os.path.dirname(ruta)) + "/"
                         + os.path.basename(ruta), ent.name_hash)
                if clave not in lista:
                    continue
            blob = fdata.read_entry_from(ruta, ent)
            p = blob.find(FECHA)
            if p < 0:
                continue
            ini = p - 1
            if blob[ini] != len(FECHA):
                continue
            s = parsear(blob, ini)
            s["fdata"] = os.path.basename(ruta)
            s["name_hash"] = ent.name_hash
            s["bytes_entrada"] = len(blob)
            s["resto"] = len(blob) - s["fin"]
            scripts.append(s)
    print("A) scripts de bytecode KTGL (fecha %s) en 3.0.0: %d"
          % (FECHA.decode(), len(scripts)))
    tot_i = tot_d = 0
    all_names = {}
    for s in scripts:
        w = caminar(s["bc"])
        s["walk"] = w
        tot_i += w["instr"]
        tot_d += w["desc"]
        for h, nm in s["names"]:
            all_names.setdefault(nm, set()).add(s["name_hash"])
        print("   %s 0x%08x entrada=%d B names=%d syms=%d exts=%d tablas=%s "
              "builtins=%d lits=%d bc=%d instr=%d fin_exacto=%s desc=%d resto=%d"
              % (s["fdata"], s["name_hash"], s["bytes_entrada"],
                 len(s["names"]), s["syms"], s["exts"], s["tablas"],
                 s["builtins"], len(s["lits"]), len(s["bc"]), w["instr"],
                 w["fin_exacto"], w["desc"], s["resto"]))
    print("   total: %d instrucciones, %d fuera del enum (%.2f%% conocidas), "
          "%d nombres de host distintos"
          % (tot_i, tot_d, 100 * (1 - tot_d / max(1, tot_i)), len(all_names)))
    print()
    print("B) nombres de host (tabla names) que casan con los tokens buscados:")
    hits = 0
    for nm in sorted(all_names):
        low = nm.lower()
        if any(t in low for t in TOKENS):
            hits += 1
            print("   %r  en %d script(s)" % (nm, len(all_names[nm])))
    print("   coincidencias: %d de %d nombres distintos" % (hits, len(all_names)))
    print()
    print("C) muestra de nombres de host (primeros 60, para ver el dominio):")
    for nm in sorted(all_names)[:60]:
        print("   %r" % nm)
    print()
    print("D) literales de cadena de los 36 scripts (todos, max 20 por script):")
    for s in scripts:
        if s["lits"]:
            print("   0x%08x: %s" % (s["name_hash"], [x[:40] for x in s["lits"][:20]]))
    print()
    print("E) suma de tokens en literales:")
    for t in TOKENS:
        n = sum(1 for s in scripts for x in s["lits"] if t in x.lower())
        print("   %-10s %d" % (t, n))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
