"""Contrato de salida: `compiled_payload`, versión aceptada y ZIP reproducible."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import zipfile

import pytest

from pokopia import bases, cli, paths, tables
from pokopia.container import read_container, unpack_entry
from pokopia.mod import compile_payload as cp
from pokopia.mod.f21_validate import LineMap, validate_contract
from pokopia.mod.manifest import parse_mod
from pokopia.mod.toml_manifest import from_toml, loads
from tests import helpers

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

    def falso_apply(mod, copia, *, write=True, keep_backup=False, romfs_dir=None):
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


def test_compila_overlay_fuera_de_payload_lo_mueve_y_declara_data(tmp_path, monkeypatch):
    """Un [[romfs]] con `file` en otra carpeta (p. ej. audio/) se sirve desde
    el arbol de datos de Modtopia: el compilado lo copia a payload/<path> y
    declara data = "payload" (mt_manifest.c:145; mt_loader.c:398-400,942)."""
    fuente, contenedor, _ = _prepara_fuentes(tmp_path, monkeypatch)
    (fuente / "audio").mkdir()
    (fuente / "audio" / "0x9d464c3c.file").write_bytes(b"pista-propia")
    ruta = fuente / "mod.toml"
    extra = (
        "\r\n"
        "[[romfs]]\r\n"
        "path = \"motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x9d464c3c.file\"\r\n"
        "file = \"audio/0x9d464c3c.file\"\r\n"
        "why = \"overlay fuera de payload\"\r\n")
    texto = ruta.read_text(encoding="utf-8")
    assert "\n[[" in texto
    ruta.write_text(texto.replace("\n[[", "\n" + extra + "\n[[", 1),
                    encoding="utf-8", newline="\n")

    resultado = cp.compilar(str(fuente), salida=str(tmp_path / "paquetes"),
                            container_dir=str(contenedor),
                            work=str(tmp_path / "trabajo"))
    with zipfile.ZipFile(resultado["package"]) as zf:
        nombres = zf.namelist()
        doc = from_toml(loads(zf.read("mod.toml").decode("utf-8")))
        assert doc["data"] == "payload"
        entradas = {e["path"]: e for e in doc["romfs"]}
        overlay = entradas["motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x9d464c3c.file"]
        assert overlay["file"] == (
            "payload/motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x9d464c3c.file")
        assert overlay["file"] in nombres
        assert "audio/0x9d464c3c.file" not in nombres
        assert zf.read(overlay["file"]) == b"pista-propia"
        for entrada in doc["romfs"]:
            assert entrada["file"].startswith("payload/")
            assert entrada["file"] in nombres


def test_compilar_rechaza_mod_sin_ediciones(tmp_path):
    fuente = tmp_path / "vacio"
    ruta = mod_toml(fuente)
    # Un `[[set]]` se normaliza a `Edit` en `manifest.py` (integracion), asi
    # que para un mod de verdad sin ediciones se quita la tabla entera.
    ruta.write_text(ruta.read_text(encoding="utf-8").split("\n[[set]]")[0] + "\n",
                    encoding="utf-8", newline="\n")
    with pytest.raises(Exception, match="no declara ediciones"):
        cp.compilar(str(fuente))


# ---------------------------------------------------------------------------
# Hallazgo A (informe t_b5319072 §2.7): `compile` reconoce como ediciones las
# mismas secciones que `apply_mod` (text_ops, edit_image, edit_map, load), no
# solo edits/text/high_texts/add/copy.
# ---------------------------------------------------------------------------

def _desempaqueta_payload(paquete, destino):
    """Escribe `payload/LD_C0_R.BIN` e `LI_C0_R.IDX` del .pkmod y los devuelve."""
    destino.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(paquete) as zf:
        (destino / paths.BIN_NAME).write_bytes(zf.read("payload/" + paths.BIN_NAME))
        (destino / paths.IDX_NAME).write_bytes(zf.read("payload/" + paths.IDX_NAME))
    return read_container(str(destino / paths.IDX_NAME), str(destino / paths.BIN_NAME))


def test_compila_mod_de_solo_text_ops(tmp_path):
    """Un mod con solo `[[text_ops]]` se empaqueta y el payload cambia."""
    with contextlib.ExitStack() as stack:
        spec = stack.enter_context(helpers.text_spec(helpers.TEXT_TABLE))
        slots = [b"MARK-%02d" % i for i in range(60)]
        slot = tables.slot_ordinal(spec, 4, tables.SINGULAR_SLOT)
        slots[slot] = b"BASE-A"
        cont = helpers.make_container(
            str(tmp_path / "cont"),
            {helpers.TEXT_TABLE: helpers.text_payload(slots, count=10)})
        doc = helpers.base_doc(cont, "solo-textops")
        doc["text_ops"] = [{
            "operation": "Append", "target": "%d.4.singular" % helpers.TEXT_TABLE,
            "value": "ADD-B", "delimiter": "|",
            "expect_sha256": tables.block_sha256(spec, slots, 4),
            "why": "hallazgo A: mod de solo text_ops",
        }]
        fuente = tmp_path / "mod"
        helpers.write_mod(str(fuente), doc)

        resultado = cp.compilar(str(fuente), salida=str(tmp_path / "paquetes"),
                                container_dir=cont.dir,
                                work=str(tmp_path / "trabajo"))
        assert resultado["edits"] == 1
        assert resultado["tables_changed"] == [helpers.TEXT_TABLE]
        assert (resultado["payload_sha256"]["LD_C0_R.BIN"]
                != resultado["original_sha256"]["LD_C0_R.BIN"])

        entries, data = _desempaqueta_payload(resultado["package"],
                                              tmp_path / "extraido")
        finales, terminado = tables.parse_pool(
            spec, unpack_entry(data, entries[helpers.TEXT_TABLE],
                               index=helpers.TEXT_TABLE))
        assert terminado
        assert finales[slot] == b"BASE-A|ADD-B"


def test_compila_mod_de_solo_edit_map(tmp_path):
    """Un mod con solo `[[edit_map]]` se empaqueta y escribe la propiedad."""
    lote = bases.current().lote_tables[0]
    with helpers.temp_spec(lote, kind="records", header=64, stride=68, count=8,
                           version=0, confidence="verified", source="tests"):
        payload = helpers.records_payload({1: b"\x00" * 8})
        cont = helpers.make_container(str(tmp_path / "cont"), {lote: payload})
        doc = helpers.base_doc(cont, "solo-editmap")
        doc["edit_map"] = [{
            "target": lote, "why": "hallazgo A: mod de solo edit_map",
            "properties": [{"row": 1, "offset": 0, "type": "u32",
                            "expect": "0", "value": "9",
                            "why": "propiedad medida de la fila 1"}],
        }]
        fuente = tmp_path / "mod"
        helpers.write_mod(str(fuente), doc)

        resultado = cp.compilar(str(fuente), salida=str(tmp_path / "paquetes"),
                                container_dir=cont.dir,
                                work=str(tmp_path / "trabajo"))
        assert resultado["edits"] == 1
        assert resultado["tables_changed"] == [lote]

        entries, data = _desempaqueta_payload(resultado["package"],
                                              tmp_path / "extraido")
        nuevo = unpack_entry(data, entries[lote], index=lote)
        assert helpers.u32(nuevo, 64 + 1 * 68) == 9


def test_compilado_lleva_includes_carga_config_e_i18n(tmp_path, monkeypatch):
    """Regresión: `compile` copia al empaque los adjuntos que lee `empaquetar`.

    Un `[[include]]` exige su JSON al recargar el empaque; un `[[load]]` exige
    su `FromFile`; `config.json` e `i18n/*.json` viajan en el `.pkmod` (Lote C).
    """
    contenedor = tmp_path / "contenedor"
    contenedor.mkdir()
    (contenedor / paths.BIN_NAME).write_bytes(b"bin-original")
    (contenedor / paths.IDX_NAME).write_bytes(b"idx-original")
    fuente = tmp_path / "mod"
    (fuente / "parches").mkdir(parents=True)
    (fuente / "assets").mkdir()
    (fuente / "i18n").mkdir()
    (fuente / "parches" / "a.json").write_text(
        json.dumps({"Changes": []}), encoding="utf-8")
    (fuente / "assets" / "carga.bin").write_bytes(b"PAYLOAD-CARGA")
    (fuente / "config.json").write_text(
        json.dumps({"modo": "B"}), encoding="utf-8")
    (fuente / "i18n" / "default.json").write_text(
        json.dumps({"clave": "DEFECTO"}), encoding="utf-8")
    (fuente / "i18n" / "es.json").write_text(
        json.dumps({"clave": "ES"}), encoding="utf-8")
    helpers.write_mod(str(fuente), {
        "mod_format": 1, "name": "adjuntos-compile", "version": "0.1.0",
        "authors": ["tests"], "description": "",
        "game": {"title": "pokopia", "version": "2.0.1",
                 "container_md5": {paths.BIN_NAME: "0" * 32,
                                   paths.IDX_NAME: "1" * 32}},
        "requires": [], "edits": [], "text": [], "files": [],
        "ConfigSchema": {"modo": {"Default": "A", "AllowValues": ["A", "B"]}},
        "include": [{"FromFile": "parches/a.json", "LogName": "inc"}],
        "load": [{"Target": "#1", "FromFile": "assets/carga.bin"}],
    })

    def falso_apply(mod, copia, *, write=True, keep_backup=False, romfs_dir=None):
        for nombre, datos in ((paths.BIN_NAME, b"bin-original"),
                              (paths.IDX_NAME, b"idx-original")):
            with open(os.path.join(copia, nombre), "wb") as fh:
                fh.write(datos + b"-editado")
        return {"ok": True, "written": True, "tables": [{"table": 1}],
                "issues": [], "cambios": []}

    monkeypatch.setattr(cp, "apply_mod", falso_apply)
    resultado = cp.compilar(str(fuente), salida=str(tmp_path / "paquetes"),
                            container_dir=str(contenedor),
                            work=str(tmp_path / "trabajo"))
    with zipfile.ZipFile(resultado["package"]) as zf:
        nombres = set(zf.namelist())
        assert {"parches/a.json", "assets/carga.bin", "config.json",
                "i18n/default.json", "i18n/es.json"} <= nombres
        assert zf.read("assets/carga.bin") == b"PAYLOAD-CARGA"
        assert json.loads(zf.read("config.json")) == {"modo": "B"}
        assert json.loads(zf.read("i18n/es.json")) == {"clave": "ES"}


def test_compila_mod_de_solo_edit_image(tmp_path, monkeypatch):
    """Un mod con solo `[[edit_image]]` pasa la guarda y llega a `apply_mod`.

    `apply_mod` se sustituye por uno falso (como en `_prepara_fuentes`) porque
    componer pixeles pide numpy/PIL; lo que se mide aqui es que `compilar` ya
    no rechaza el mod por «no declara ediciones».
    """
    contenedor = tmp_path / "contenedor"
    contenedor.mkdir()
    (contenedor / paths.BIN_NAME).write_bytes(b"bin-original")
    (contenedor / paths.IDX_NAME).write_bytes(b"idx-original")
    fuente = tmp_path / "mod"
    (fuente / "assets").mkdir(parents=True)
    (fuente / "assets" / "x.png").write_bytes(b"PNG-falso")
    helpers.write_mod(str(fuente), {
        "mod_format": 1, "name": "solo-editimage", "version": "0.1.0",
        "authors": ["tests"], "description": "",
        "game": {"title": "pokopia", "version": "2.0.1",
                 "container_md5": {"LD_C0_R.BIN": "0" * 32,
                                   "LI_C0_R.IDX": "1" * 32}},
        "requires": [], "edits": [], "text": [], "files": [],
        "edit_image": [{
            "target": 7, "texture": 0, "from_file": "assets/x.png",
            "patch_mode": "Replace", "why": "hallazgo A: solo edit_image",
        }],
    })

    llamadas = []

    def falso_apply(mod, copia, *, write=True, keep_backup=False, romfs_dir=None):
        llamadas.append(len(mod.images))
        for nombre, datos in (("LD_C0_R.BIN", b"bin-original"),
                              ("LI_C0_R.IDX", b"idx-original")):
            with open(os.path.join(copia, nombre), "wb") as fh:
                fh.write(datos + b"-editado")
        return {"ok": True, "written": True, "tables": [{"table": 7}],
                "issues": [], "cambios": []}

    monkeypatch.setattr(cp, "apply_mod", falso_apply)
    resultado = cp.compilar(str(fuente), salida=str(tmp_path / "paquetes"),
                            container_dir=str(contenedor),
                            work=str(tmp_path / "trabajo"))
    assert llamadas == [1]
    assert resultado["edits"] == 1
    assert resultado["tables_changed"] == [7]
    with zipfile.ZipFile(resultado["package"]) as zf:
        assert "assets/x.png" in zf.namelist()
        assert zf.read("assets/x.png") == b"PNG-falso"
