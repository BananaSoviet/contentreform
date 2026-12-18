"""Contrato de salida: `compiled_payload`, versión aceptada y ZIP reproducible."""

from __future__ import annotations

import hashlib
import json
import os
import zipfile

import pytest

from pokopia import bases, cli
from pokopia.mod import compile_payload as cp
from pokopia.mod.f21_validate import LineMap, validate_contract
from pokopia.mod.manifest import parse_mod
from pokopia.mod.toml_manifest import from_toml, loads

ITEM_TABLE = bases.current().item_table

BASE = """id = "salida"
version = "0.1.0"
name = "Salida"
authors = ["tests"]
description = "contrato de salida"
game = ["{game}"]
title = "pokopia"
container_md5 = {{ "LD_C0_R.BIN" = "{md5bin}", "LI_C0_R.IDX" = "{md5idx}" }}
contract = "1"

[[set]]
table = {table}
row = 63
offset = 34
type = "u16"
value = 2998
"""


def mod_toml(destino, *, game="2.0.1", extra="", name="mod.toml"):
    destino.mkdir(parents=True, exist_ok=True)
    texto = BASE.format(game=game, md5bin="0" * 32, md5idx="1" * 32, table=ITEM_TABLE)
    texto = texto.replace('description = "contrato de salida"',
                          'description = "contrato de salida"\nwhy = "prueba del contrato"')
    if extra:
        # Antes de la primera tabla de arrays: si se añade al final, TOML lo
        # deja dentro de `[[set]]` y no es una clave de primer nivel.
        texto = texto.replace("\n[[", "\n" + extra + "\n[[", 1)
    ruta = destino / name
    ruta.write_text(texto, encoding="utf-8", newline="\n")
    return ruta


def report_de(ruta_toml, paquete):
    texto = ruta_toml.read_text(encoding="utf-8")
    return validate_contract(parse_mod(loads(texto), str(ruta_toml)),
                             LineMap(texto, str(ruta_toml)), str(paquete))


def test_game_acepta_2_0_1_y_rechaza_2_0_1a(tmp_path, capsys):
    ruta = mod_toml(tmp_path / "bueno")
    assert cli.main(["mod", "validate", str(tmp_path / "bueno"),
                     "--no-container", "--json"]) == 0
    capsys.readouterr()

    ruta = mod_toml(tmp_path / "malo", game="2.0.1a")
    assert cli.main(["mod", "validate", str(tmp_path / "malo"),
                     "--no-container", "--json"]) == 1
    doc = json.loads(capsys.readouterr().out)
    assert doc["ok"] is False
    fallos = [e for e in doc["errors"] if e["code"] == "f21.game"]
    assert len(fallos) == 1
    linea = next(i for i, text in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1)
                 if "game =" in text)
    assert fallos[0]["line"] == linea
    assert "2.0.1" in fallos[0]["message"]


def test_mod_declarativo_sigue_sin_poder_traer_el_contenedor(tmp_path):
    ruta = mod_toml(tmp_path / "declarativo")
    (tmp_path / "declarativo" / "LD_C0_R.BIN").write_bytes(b"contenedor")
    assert [e.code for e in report_de(ruta, tmp_path / "declarativo").errors] == [
        "f21.container_en_paquete"]


def test_paquete_compilado_valida_payload_y_detecta_tamper(tmp_path):
    extra = """
compiled_payload = true

[[romfs]]
path = "LD_C0_R.BIN"
file = "payload/LD_C0_R.BIN"
why = "contenedor compilado"
size = 4
sha256 = "%s"

[[romfs]]
path = "LI_C0_R.IDX"
file = "payload/LI_C0_R.IDX"
why = "indice compilado"
size = 4
sha256 = "%s"
""" % (hashlib.sha256(b"LD12").hexdigest(), hashlib.sha256(b"IX12").hexdigest())
    directorio = tmp_path / "compilado"
    ruta = mod_toml(directorio, extra=extra)
    payload = directorio / "payload"
    payload.mkdir()
    (payload / "LD_C0_R.BIN").write_bytes(b"LD12")
    (payload / "LI_C0_R.IDX").write_bytes(b"IX12")
    assert report_de(ruta, directorio).errors == []

    # El mismo contenido dentro de un .pkmod se valida sin extraerlo.
    paquete = tmp_path / "compilado.pkmod"
    with zipfile.ZipFile(paquete, "w") as zf:
        zf.write(ruta, "mod.toml")
        zf.writestr("payload/LD_C0_R.BIN", b"LD12")
        zf.writestr("payload/LI_C0_R.IDX", b"IX12")
    assert report_de(ruta, paquete).errors == []
    assert cli.main(["mod", "validate", str(paquete), "--no-container"]) == 0

    (payload / "LD_C0_R.BIN").write_bytes(b"roto")
    assert [e.code for e in report_de(ruta, directorio).errors] == [
        "f21.compiled_payload"]


def _prepara_fuentes(tmp_path, monkeypatch):
    """Contenedor sintético y `apply_mod` sustituido: prueba el pegamento."""
    contenedor = tmp_path / "contenedor"
    contenedor.mkdir()
    (contenedor / "LD_C0_R.BIN").write_bytes(b"bin-original")
    (contenedor / "LI_C0_R.IDX").write_bytes(b"idx-original")
    fuente = tmp_path / "fuente"
    mod_toml(fuente, extra='\n[[edits]]\ntable = %d\nrow = 63\noffset = 34\n'
             'type = "u16"\nexpect = "0"\nvalue = 2\nwhy = "celda sintetica %d/63"\n'
             % (ITEM_TABLE, ITEM_TABLE))

    originales = {"LD_C0_R.BIN": b"bin-original", "LI_C0_R.IDX": b"idx-original"}

    def falso_apply(mod, copia, *, write=True, keep_backup=False):
        for nombre, datos in originales.items():
            with open(os.path.join(copia, nombre), "wb") as fh:
                fh.write(datos + b"-editado")
        return {"ok": True, "written": True, "tables": [{"table": ITEM_TABLE}],
                "issues": [], "cambios": []}

    monkeypatch.setattr(cp, "apply_mod", falso_apply)
    return fuente, contenedor, originales


def test_compila_payload_real_es_reproducible(tmp_path, monkeypatch):
    fuente, contenedor, originales = _prepara_fuentes(tmp_path, monkeypatch)
    salida = tmp_path / "paquetes"
    datos = []
    for _ in range(2):
        resultado = cp.compilar(str(fuente), salida=str(salida),
                                container_dir=str(contenedor),
                                work=str(tmp_path / "trabajo"))
        datos.append(resultado)
        with zipfile.ZipFile(resultado["package"]) as zf:
            assert zf.namelist() == sorted(zf.namelist())
            assert "payload/LD_C0_R.BIN" in zf.namelist()
            assert "payload/LI_C0_R.IDX" in zf.namelist()
            assert zf.read("payload/LD_C0_R.BIN") == b"bin-original-editado"
            doc = from_toml(loads(zf.read("mod.toml").decode("utf-8")))
            assert doc["game"]["version"] == "2.0.1"
            assert doc["compiled_payload"] is True
            entradas = {e["path"]: e for e in doc["romfs"]}
            assert entradas["LD_C0_R.BIN"]["original_sha256"] == \
                hashlib.sha256(originales["LD_C0_R.BIN"]).hexdigest()
            assert entradas["LI_C0_R.IDX"]["file"] == "payload/LI_C0_R.IDX"
    assert datos[0]["sha256"] == datos[1]["sha256"]
    assert datos[0]["tables_changed"] == [ITEM_TABLE]
    assert datos[0]["game"] == "2.0.1"


def test_compilar_rechaza_mod_sin_ediciones(tmp_path):
    fuente = tmp_path / "vacio"
    ruta = mod_toml(fuente)
    # Un `[[set]]` se normaliza a `Edit` en `manifest.py` (integracion), asi
    # que para un mod de verdad sin ediciones se quita la tabla entera.
    ruta.write_text(ruta.read_text(encoding="utf-8").split("\n[[set]]")[0] + "\n",
                    encoding="utf-8", newline="\n")
    with pytest.raises(Exception, match="no declara ediciones"):
        cp.compilar(str(fuente))
