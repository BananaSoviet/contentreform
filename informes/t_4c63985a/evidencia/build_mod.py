#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""t_4c63985a: construye el mod (fdata + mod.toml) del Gyarados rojo con material unico.

Base: el .fdata del mod v7 ya construido (build/shinydex-gyarados/payload/...),
sin volver a repintar nada; se sustituye SOLO la entrada g1m 0x709613eb por la
version parcheada por patch_g1m.py, en la variante pedida:
  a (pedida)  mat0 := copia literal de mat1; sub0/sub2 -> (1,1) (material 1).
  b (medida)  mat0 := bloque de mat1 con los ids de albedo de mat0 (0 y 1);
              sub0/sub2 siguen en (0,0).

Comprobaciones antes de escribir y despues de escribir (aprender de cada byte):
  - el g1m del payload v7 es identico al del dump (el parche parte del original);
  - el fdata nuevo mide lo mismo que el v7 y solo difiere en la ranura del g1m;
  - cada una de las 7.711 entradas: payload identico al v7 salvo 0x709613eb,
    que es exactamente el g1m parcheado.

Uso:
  .venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante a
  .venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante b
"""
import os
import sys
import mmap
import json
import hashlib
import argparse
import zlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools", "modelos"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pokopia import fdata  # noqa: E402
import patch_g1m as PG     # noqa: E402

REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
G1M = 0x709613eb
DUMP = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs/" + REL
V7 = os.path.join(KIT, "build", "shinydex-gyarados", "payload", *REL.split("/"))
V7_SHA = "1ef6f12f0d4943536491541685e03958d1f78e64e62bb9aae81ded44aaf66234"
DUMP_SHA = "d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba"
G1T_KEYS = [0x68f55f96, 0x255da9c0, 0xfd33cf35, 0xb99c195f, 0xb25fcecf,
            0xa11f03a4, 0x469e3e6e, 0x355d7343, 0x4839f17d, 0xe49f318e,
            0x5e4ffa24, 0x51c9d3c0, 0x3948b442, 0xff13f726]

VARIANTES = {
    "a": {
        "id": "shinydex-gyarados-mat1",
        "name": "Shinydex piloto: Gyarados (material unico)",
        "description": ("Gyarados rojo con un solo material para todas las piezas: cabeza, corona, "
                        "aletas, cola, cuerpo y bigotes usan el mismo material del cuerpo; los mapas "
                        "de color del normal al rojo ya estan pintados (vientre crema, dientes blancos, "
                        "boca y lengua originales). Solo se cambia el modelo 0x709613eb dentro de "
                        "0x738d2a35.fdata; ojos e iconos no se tocan."),
        "cabecera": """# Shinydex piloto - Gyarados con un solo material para todas las piezas.
# El .fdata parte del mod v7 (cinco mapas de color repintados al rojo del
# cuerpo) y solo cambia el modelo 0x709613eb:
#   - MATERIALS: el bloque de mat0 (5 texturas, sin DIRT) pasa a ser copia del
#     de mat1 (6 texturas, con DIRT); los bloques de los ojos no se tocan.
#   - SUBMESH: las submallas 0 y 2 (corona/cresta, aletas de la cabeza, cola y
#     cabeza) pasan de material 0 a material 1, el mismo del cuerpo y bigotes.
#   - Las submallas 3 y 4 (ojos) siguen en sus materiales 2 y 3.
# Todo lo demas del .fdata (entradas y bytes) es igual al del mod v7; el dump
# y el save no se tocan.""",
        "why": ("bundle de personajes con el modelo de Gyarados 0x709613eb cambiado a un solo "
                "material (las submallas de corona, aletas de la cabeza, cola y cabeza usan el "
                "material del cuerpo, mat1) y los cinco mapas de color repintados al rojo del "
                "cuerpo; el resto de entradas del bundle es identico al original."),
    },
    "b": {
        "id": "shinydex-gyarados-mat1b",
        "name": "Shinydex piloto: Gyarados (mapas de mat1, atlas de cabeza)",
        "description": ("Gyarados rojo en el que cabeza, corona, aletas y cola usan los mapas de "
                        "sombreado, normal y suciedad del cuerpo conservando su propio atlas de "
                        "color; cuerpo y bigotes no cambian; ojos e iconos no se tocan."),
        "cabecera": """# Shinydex piloto - Gyarados con los mapas de mat1 en las piezas de cabeza.
# El .fdata parte del mod v7 (cinco mapas de color repintados al rojo del
# cuerpo) y solo cambia el modelo 0x709613eb:
#   - MATERIALS: mat0 pasa a tener 6 texturas como mat1 (con SHADING 1x1,
#     NORMAL y DIRT de mat1) pero conserva los ids de su atlas de color
#     (COLOR 0 = 0x68f55f96; type19 1 = 0x255da9c0) y su type73 (2).
#   - SUBMESH: sin cambios (sub0/sub2 siguen en material 0; ojos en mat2/mat3).
# Todo lo demas del .fdata (entradas y bytes) es igual al del mod v7; el dump
# y el save no se tocan.""",
        "why": ("bundle de personajes con el modelo de Gyarados 0x709613eb: las submallas de "
                "corona, aletas de la cabeza, cola y cabeza pasan a usar los mapas de sombreado, "
                "normal y suciedad del cuerpo conservando el atlas de color de la cabeza; los "
                "cinco mapas de color repintados al rojo y el resto de entradas no cambian."),
    },
}

MOD_TOML = """{cabecera}
id = "{id}"
version = "0.1.0"
name = "{name}"
authors = ["ContentReForm"]
description = "{description}"
license = "GPL-3.0-or-later"
game = ["3.0.0"]
mod_format = 1
title = "pokopia"
contract = "1"
data = "payload"
container_md5 = {{ "LD_C0_R.BIN" = "13b92e73cb22de116762d9a838a7e4a3", "LI_C0_R.IDX" = "4b20a3165d10e7eb672d527754a5e328" }}

[[romfs]]
path = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
file = "payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata"
why = "{why}"
size = {size}
sha256 = "{sha}"
original_sha256 = "{orig}"
"""


def sha256_file(path, buf=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb", buffering=0) as fh:
        while True:
            b = fh.read(buf)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def diff_ranges(a, b, chunk=1 << 24):
    """Tramos [ini, fin) donde a y b difieren (mismo tamano)."""
    if os.path.getsize(a) != os.path.getsize(b):
        raise SystemExit("tamanos distintos: %d != %d" % (os.path.getsize(a), os.path.getsize(b)))
    tramos = []
    with open(a, "rb", buffering=0) as fa, open(b, "rb", buffering=0) as fb:
        ma = mmap.mmap(fa.fileno(), 0, access=mmap.ACCESS_READ)
        mb = mmap.mmap(fb.fileno(), 0, access=mmap.ACCESS_READ)
        try:
            n = len(ma)
            pos = 0
            while pos < n:
                trozo_a = ma[pos:pos + chunk]
                if trozo_a == mb[pos:pos + chunk]:
                    pos += chunk
                    continue
                fin = min(pos + chunk, n)
                i = pos
                while i < fin:
                    if ma[i] != mb[i]:
                        j = i
                        while j < fin and ma[j] != mb[j]:
                            j += 1
                        tramos.append((i, j))
                        i = j
                    else:
                        i += 1
                pos = fin
        finally:
            ma.close()
            mb.close()
    unidos = []
    for t in tramos:
        if unidos and t[0] <= unidos[-1][1]:
            unidos[-1] = (unidos[-1][0], max(unidos[-1][1], t[1]))
        else:
            unidos.append(t)
    return unidos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variante", choices=("a", "b"), default="a")
    ap.add_argument("--v7-fdata", default=V7)
    ap.add_argument("--dump-fdata", default=DUMP)
    ap.add_argument("--moddir", default="")
    ap.add_argument("--informe", default="")
    a = ap.parse_args()
    v = VARIANTES[a.variante]
    moddir = a.moddir or os.path.join(KIT, "build", "t_4c63985a", v["id"])
    informe = a.informe or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "build_mod_%s.json" % a.variante)

    # --- 1. la base es la que se declara ----------------------------------
    sha_dump = sha256_file(a.dump_fdata)
    sha_v7 = sha256_file(a.v7_fdata)
    print("dump 0x738d2a35.fdata   %d B  sha256 %s" % (os.path.getsize(a.dump_fdata), sha_dump))
    print("v7   0x738d2a35.fdata   %d B  sha256 %s" % (os.path.getsize(a.v7_fdata), sha_v7))
    if sha_dump != DUMP_SHA:
        raise SystemExit("el dump no es el esperado (%s != %s)" % (sha_dump, DUMP_SHA))
    if sha_v7 != V7_SHA:
        raise SystemExit("el fdata v7 no es el esperado (%s != %s)" % (sha_v7, V7_SHA))

    e_v7 = fdata.find_entry(a.v7_fdata, G1M)
    g1m_v7 = fdata.read_entry_from(a.v7_fdata, e_v7)
    g1m_dump = fdata.read_entry_from(a.dump_fdata, fdata.find_entry(a.dump_fdata, G1M))
    if g1m_v7 != g1m_dump:
        raise SystemExit("el g1m del payload v7 no es el del dump: el parche partiria de otra cosa")
    print("g1m 0x%08x: %d B en ambos (v7 == dump) sha256 %s"
          % (G1M, len(g1m_v7), hashlib.sha256(g1m_v7).hexdigest()))

    # --- 2. parche y repack en la misma ranura ----------------------------
    nuevo_g1m, inf_g1m = PG.parchear(g1m_v7, a.variante)
    print("variante %s: g1m %d B sha256 %s" % (
        a.variante, len(nuevo_g1m), hashlib.sha256(nuevo_g1m).hexdigest()))
    blob = fdata.slot_entry(a.v7_fdata, e_v7, nuevo_g1m,
                            strategies=(zlib.Z_DEFAULT_STRATEGY, zlib.Z_FILTERED))
    out_fdata = os.path.join(moddir, "payload", *REL.split("/"))
    os.makedirs(os.path.dirname(out_fdata), exist_ok=True)
    res = fdata.repack(a.v7_fdata, out_fdata, {G1M: blob})
    print("repack: %d entradas, %d B, sha256 %s  reemplazos %s"
          % (res.entries, res.size, res.sha256, ["0x%08x" % h for h in res.replaced]))

    # --- 3. comprobaciones sobre el fdata escrito -------------------------
    if os.path.getsize(out_fdata) != os.path.getsize(a.v7_fdata):
        raise SystemExit("el fdata nuevo mide distinto que el v7")
    e_new = fdata.find_entry(out_fdata, G1M)
    if (e_new.offset, e_new.entry_size) != (e_v7.offset, e_v7.entry_size):
        raise SystemExit("la entrada del g1m cambio de ranura")
    leido = fdata.read_entry_from(out_fdata, e_new)
    if leido != nuevo_g1m:
        raise SystemExit("el g1m leido del fdata nuevo no es el parcheado")
    ent_v7 = list(fdata.iter_entries(a.v7_fdata))
    ent_new = list(fdata.iter_entries(out_fdata))
    if [e.name_hash for e in ent_v7] != [e.name_hash for e in ent_new]:
        raise SystemExit("cambia la lista de entradas del fdata")
    distintos = []
    with open(a.v7_fdata, "rb") as f7, open(out_fdata, "rb") as fn:
        for ev, en in zip(ent_v7, ent_new):
            f7.seek(ev.offset)
            fn.seek(en.offset)
            if f7.read(ev.entry_size) != fn.read(en.entry_size):
                distintos.append(en.name_hash)
    if distintos != [G1M]:
        raise SystemExit("cambian entradas que no tocaban: %s" % ["0x%08x" % x for x in distintos])
    tramos = diff_ranges(a.v7_fdata, out_fdata)
    ini, fin = e_v7.offset, e_v7.offset + e_v7.entry_size
    fuera = [(t0, t1) for t0, t1 in tramos if t0 < ini or t1 > fin]
    if fuera:
        raise SystemExit("hay bytes distintos fuera de la ranura del g1m: %s" % fuera[:5])
    print("entradas: %d; distintas del v7: 1 (0x%08x, su ranura [%d, %d)); "
          "bytes distintos fuera de la ranura: 0; tramos distintos dentro: %d"
          % (len(ent_new), G1M, ini, fin, len(tramos)))
    for h in G1T_KEYS:
        b7 = fdata.read_entry_from(a.v7_fdata, fdata.find_entry(a.v7_fdata, h))
        bn = fdata.read_entry_from(out_fdata, fdata.find_entry(out_fdata, h))
        if b7 != bn:
            raise SystemExit("cambio el g1t 0x%08x" % h)
    print("g1t del modelo (%d): identicos al v7" % len(G1T_KEYS))

    # --- 4. mod.toml -------------------------------------------------------
    size = os.path.getsize(out_fdata)
    sha = sha256_file(out_fdata)
    toml = MOD_TOML.format(cabecera=v["cabecera"], id=v["id"], name=v["name"],
                           description=v["description"], why=v["why"],
                           size=size, sha=sha, orig=sha_dump)
    with open(os.path.join(moddir, "mod.toml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(toml)
    print("moddir: %s" % moddir)
    print("payload: %s  %d B  sha256 %s" % (out_fdata, size, sha))

    inf = {"variante": a.variante, "mod_id": v["id"], "g1m": inf_g1m, "fdata": {
        "v7_sha256": sha_v7, "dump_sha256": sha_dump, "sha256": sha, "size": size,
        "entradas": len(ent_new), "entrada_g1m": {"offset": e_new.offset,
                                                  "entry_size": e_new.entry_size},
        "tramos_distintos": tramos}, "moddir": moddir}
    with open(informe, "w", encoding="utf-8") as fh:
        json.dump(inf, fh, indent=1, ensure_ascii=False)
    print("informe:", informe)


if __name__ == "__main__":
    main()
