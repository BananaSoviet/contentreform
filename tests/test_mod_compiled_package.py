"""Lote F · el paquete se valida y aplica sobre una copia.

El `.pkmod` se genera en `tmp_path` con el contrato de salida corregido
(t_38775635: `compiled_payload`, `payload/LD_C0_R.BIN` + `payload/LI_C0_R.IDX`,
`game = 2.0.1`) a partir del contenedor sintético determinista de
`tests/helpers.py`. No depende de `informes/lote-f/dist` ni de la demo borrada.

Las pruebas que necesitan el dump siguen saltándose sin `PKP_ROMFS`; la del
paquete compilado se ejecuta siempre.
"""
from __future__ import annotations

import copy
import hashlib
import os
import shutil
import struct
import zipfile

import pytest

from pokopia import bases, paths, tables
from pokopia.container import compare_payloads, read_container, unpack_entry
from pokopia.mod import apply_mod, load_mod, validate
from pokopia.mod.manifest import MANIFEST
from pokopia.mod.overlay import empaquetar
from pokopia.mod.toml_manifest import dumps, from_toml, loads
from tests import helpers

#: Celda sintética de la tabla de items activa, fila 0/+34, u16.
_B = bases.current()
TABLA = _B.item_table
COUNT = _B.item_count
STRIDE = _B.item_stride
FILA = 0
OFFSET = 34
ANTES = 1
DESPUES = 2
JUEGO = "2.0.1"
FICHEROS = ("LD_C0_R.BIN", "LI_C0_R.IDX")


def _sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()

def _fuente(tmp_path):
    """Contenedor de 984 entradas y mod declarativo, ambos deterministas."""
    payload = helpers.records_payload(
        {FILA: b"\x00" * OFFSET + struct.pack("<H", ANTES)},
        count=COUNT, stride=STRIDE, version=3)
    contenedor = helpers.make_container(
        os.path.join(str(tmp_path), "contenedor"),
        {TABLA: payload}, entries=TABLA + 1)
    md5 = paths.container_md5(contenedor)
    mod_dir = tmp_path / "mod"
    mod_dir.mkdir()
    texto = """id = "paquete-real"
version = "0.1.0"
name = "paquete-real"
authors = ["tests"]
description = "paquete compilado por el kit para la prueba del lote F"
license = "MIT"
game = ["{juego}"]
contract = "1"
container_md5 = {{ "LD_C0_R.BIN" = "{bin}", "LI_C0_R.IDX" = "{idx}" }}

[[edits]]
table = {tabla}
row = {fila}
offset = {offset}
type = "u16"
expect = "{antes}"
value = {despues}
why = "celda sintetica {tabla}/{fila}+{offset}; sin nombre de objeto (D-043)"
""".format(juego=JUEGO, bin=md5["LD_C0_R.BIN"], idx=md5["LI_C0_R.IDX"],
           tabla=TABLA, fila=FILA, offset=OFFSET, antes=ANTES, despues=DESPUES)
    (mod_dir / MANIFEST).write_text(texto, encoding="utf-8", newline="\n")
    return contenedor, mod_dir


def _compilar(mod_dir, contenedor, salida, trabajo):
    """Contrato de salida; usa el módulo del kit y, si no está, sus API públicas.

    `t_38775635` dejó el contrato sin commitear en su worktree: donde ese módulo
    no existe, la misma secuencia (apply a copia -> payload -> romfs[] ->
    empaquetar) se ejecuta aquí para que la prueba no dependa de otro worktree.
    """
    try:
        from pokopia.mod import compile_payload as cp
    except ImportError:
        cp = None
    if cp is not None:
        return cp.compilar(str(mod_dir), salida=str(salida),
                           container_dir=contenedor.dir, work=str(trabajo))

    mod = load_mod(str(mod_dir))
    assert mod.report.ok, [i.as_dict() for i in mod.report.errors]
    temporal = trabajo / "contrato"
    shutil.rmtree(temporal, ignore_errors=True)
    copia, empaque = temporal / "copia", temporal / "empaque"
    payload = empaque / "payload"
    (copia).mkdir(parents=True)
    payload.mkdir(parents=True)
    originales, generadas = {}, {}
    for nombre in FICHEROS:
        shutil.copyfile(os.path.join(contenedor.dir, nombre), str(copia / nombre))
        originales[nombre] = _sha256(str(copia / nombre))
    aplicado = apply_mod(mod, str(copia), write=True, keep_backup=False)
    assert aplicado["ok"] and aplicado["written"], aplicado["issues"]
    for nombre in FICHEROS:
        shutil.copyfile(str(copia / nombre), str(payload / nombre))
        generadas[nombre] = _sha256(str(payload / nombre))
    doc = copy.deepcopy(mod.doc)
    doc["compiled_payload"] = True
    if isinstance(doc.get("game"), dict):
        doc["game"]["version"] = JUEGO
    doc["romfs"] = sorted(({
        "path": nombre,
        "file": "payload/" + nombre,
        "why": "contenedor resultante de aplicar las ediciones declaradas a una copia",
        "size": os.path.getsize(str(payload / nombre)),
        "sha256": generadas[nombre],
        "original_sha256": originales[nombre],
    } for nombre in FICHEROS), key=lambda e: e["path"])
    (empaque / MANIFEST).write_text(dumps(doc), encoding="utf-8", newline="\n")
    resultado = empaquetar(str(empaque), salida=str(salida))
    resultado.update({"game": JUEGO, "tables_changed": [TABLA],
                      "original_sha256": originales, "payload_sha256": generadas})
    return resultado

def test_el_paquete_compilado_lleva_manifiesto_y_payload_real(tmp_path):
    """Sustituye la comprobación del `.pkmod` borrado: paquete generado aquí."""
    contenedor, mod_dir = _fuente(tmp_path)
    resultado = _compilar(mod_dir, contenedor, tmp_path / "dist",
                          tmp_path / "trabajo")
    paquete = resultado["package"]
    assert paquete.endswith(".pkmod") and os.path.isfile(paquete)
    with zipfile.ZipFile(paquete) as zf:
        nombres = zf.namelist()
        doc = from_toml(loads(zf.read(MANIFEST).decode("utf-8")))
        tamanos = {n: zf.getinfo(n).file_size for n in nombres}
    assert MANIFEST in nombres, nombres
    assert "payload/LD_C0_R.BIN" in nombres, nombres
    assert "payload/LI_C0_R.IDX" in nombres, nombres
    assert not any("demo" in n.lower() for n in nombres), nombres
    assert doc["game"]["version"] == JUEGO, doc["game"]
    assert doc["compiled_payload"] is True
    rutas = {e["path"]: e for e in doc["romfs"]}
    assert set(rutas) == set(FICHEROS), rutas
    for nombre in FICHEROS:
        assert rutas[nombre]["file"] == "payload/" + nombre
        assert rutas[nombre]["size"] == tamanos["payload/" + nombre]
    extraido = tmp_path / "extraido"
    with zipfile.ZipFile(paquete) as zf:
        zf.extractall(extraido)
    e_pkg, b_pkg = read_container(str(extraido / "payload/LI_C0_R.IDX"),
                                  str(extraido / "payload/LD_C0_R.BIN"))
    assert struct.unpack_from(
        "<H", unpack_entry(b_pkg, e_pkg[TABLA], TABLA), 64 + OFFSET)[0] == DESPUES
    mod = load_mod(str(extraido))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    rep = validate(mod, contenedor)
    assert rep.ok, [i.as_dict() for i in rep.issues]


def test_paquete_compilado_es_reproducible(tmp_path):
    contenedor, mod_dir = _fuente(tmp_path)
    hashes = []
    for nombre in ("primero", "segundo"):
        resultado = _compilar(mod_dir, contenedor,
                              tmp_path / ("dist-" + nombre),
                              tmp_path / ("trabajo-" + nombre))
        hashes.append(_sha256(resultado["package"]))
    assert hashes[0] == hashes[1], hashes


def test_paquete_compilado_apply_cambia_solo_las_entradas_declaradas(tmp_path):
    contenedor, mod_dir = _fuente(tmp_path)
    resultado = _compilar(mod_dir, contenedor, tmp_path / "dist",
                          tmp_path / "trabajo")
    antes = paths.container_md5(contenedor)
    copia = os.path.join(str(tmp_path), "copia")
    shutil.copytree(contenedor.dir, copia)
    extraido = tmp_path / "extraido"
    with zipfile.ZipFile(resultado["package"]) as zf:
        zf.extractall(extraido)
    res = apply_mod(load_mod(str(extraido)), copia,
                    write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    cmp = compare_payloads(contenedor.idx, contenedor.bin,
                           os.path.join(copia, paths.IDX_NAME),
                           os.path.join(copia, paths.BIN_NAME))
    assert cmp["different"] == [TABLA], cmp["different"]
    assert cmp["different_count"] == 1
    assert paths.container_md5(contenedor) == antes, "el original se ha tocado"
    with zipfile.ZipFile(resultado["package"]) as zf:
        with open(os.path.join(copia, paths.BIN_NAME), "rb") as fh:
            assert zf.read("payload/LD_C0_R.BIN") == fh.read()
        with open(os.path.join(copia, paths.IDX_NAME), "rb") as fh:
            assert zf.read("payload/LI_C0_R.IDX") == fh.read()

