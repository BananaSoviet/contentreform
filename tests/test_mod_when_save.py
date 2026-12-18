"""Banco 2 · token de save para `when` sobre `Save.weather`.

El campo medido por U3 vive en el save cargado (`SaveRoot + 0x13d3a56`), no en
el payload del contenedor: el token declara `source = "save"` y el estado de
runtime entrega el bloque de memoria (`state["save_root"]`). No se abre el
juego ni se escribe ningún save: los bytes son sintéticos.

Semántica heredada del motor `When`: OR dentro de un token, AND entre tokens;
los tokens de contenedor siguen leyendo el payload pristino.
"""

from __future__ import annotations

import os

import pytest

from pokopia import paths
from pokopia.mod import apply_mod, load_mod

from tests import helpers

TABLE = 983
#: `Save.weather` medido por U3: 1 byte en SaveRoot + 0x13d3a56.
WEATHER_OFFSET = 0x13D3A56
STATE_KEY = "save_root"


def _state(weather: int, *, base: int = 0) -> dict:
    # `save_root` empieza en SaveRoot + base: el offset del token es absoluto.
    pos = WEATHER_OFFSET - base
    assert pos >= 0
    blob = bytearray(pos + 1)
    blob[pos] = weather
    return {STATE_KEY: bytes(blob), "save_root_base": base}


def _token_save(name="clima", *, offset=WEATHER_OFFSET, typ="u8", **extra):
    token = {"name": name, "source": "save", "offset": offset, "type": typ,
             "why": "Save.weather medido por U3 (mapping 2.0.1 de Modtopia)"}
    token.update(extra)
    return token


def _token_container(name="version", *, offset=4, typ="u32"):
    return {"name": name, "table": TABLE, "row": 0, "offset": offset,
            "type": typ, "why": "campo medido de la tabla de prueba"}


def _edit(when, *, expect="42", value="43"):
    return {"table": TABLE, "row": 1, "offset": 0, "type": "u16",
            "expect": expect, "value": value, "why": "edición de prueba",
            "when": when}


def _guardar(tmp_path, doc, name="mod.json"):
    return os.path.dirname(helpers.write_mod(
        str(tmp_path / "mods" / doc["name"]), doc, name))


def _doc(contenedor, nombre, *, tokens, edits):
    doc = helpers.base_doc(contenedor, nombre)
    doc["tokens"] = tokens
    doc["edits"] = edits
    return doc


@pytest.fixture()
def contenedor(tmp_path):
    with helpers.records_spec(index=TABLE, count=helpers.REC_COUNT,
                              stride=helpers.REC_STRIDE, version=3):
        payload = helpers.records_payload(
            {1: b"\x2a\x00" + b"\x00" * 66}, version=3)
        yield helpers.make_container(
            str(tmp_path / "copia"), {TABLE: payload}, entries=TABLE + 1)


@pytest.mark.parametrize("weather", [1, 2, 3])
def test_token_save_devuelve_el_id_del_byte(contenedor, tmp_path, weather):
    """El token lee 1/2/3 del byte medido y el `when` decide en consecuencia."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-%d" % weather, tokens=[_token_save()],
        edits=[_edit({"clima": [str(weather)]})])))
    assert mod.report.ok, [i.message for i in mod.report.issues]

    res = apply_mod(mod, contenedor.dir, write=True, state=_state(weather))
    assert res["ok"], res["issues"]
    check = res["when"]["checks"][0]
    assert check["token"] == "clima"
    assert check["field"] == "SaveRoot+0x13d3a56 u8"
    assert check["value"] == str(weather)
    assert check["matched"] is True
    assert res["when"]["active"] == ["edits[0] #983 fila 1 +0 u16"]


@pytest.mark.parametrize("byte_weather,expected,activa", [
    (1, "2", False),
    (2, "2", True),
    (3, "3", True),
])
def test_when_sobre_save_activa_o_salta_el_parche(contenedor, tmp_path,
                                                  byte_weather, expected, activa):
    """Un `when` sobre el token de save aplica o salta según el byte leído."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-when-%d-%s" % (byte_weather, expected),
        tokens=[_token_save()], edits=[_edit({"clima": [expected]})])))
    assert mod.report.ok, [i.message for i in mod.report.issues]

    antes = paths.container_md5(contenedor)
    res = apply_mod(mod, contenedor.dir, write=True, state=_state(byte_weather))
    assert res["ok"], res["issues"]
    assert bool(res["when"]["active"]) is activa
    assert bool(res["when"]["skipped"]) is not activa
    assert res["when"]["checks"][0]["matched"] is activa
    assert res["written"] is activa
    if activa:
        assert paths.container_md5(contenedor) != antes
    else:
        assert paths.container_md5(contenedor) == antes


def test_or_dentro_del_token_de_save_y_and_con_token_de_contenedor(contenedor,
                                                                  tmp_path):
    """OR dentro de un token y AND entre tokens, también con fuente mixta."""
    tokens = [_token_save(), _token_container()]
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-and", tokens=tokens,
        edits=[_edit({"clima": ["2", "3"], "version": ["3"]})])))
    assert mod.report.ok, [i.message for i in mod.report.issues]

    bueno = apply_mod(mod, contenedor.dir, write=True, state=_state(3))
    assert bueno["ok"] and bueno["written"], bueno["issues"]
    assert [c["matched"] for c in bueno["when"]["checks"]] == [True, True]
    assert bueno["when"]["checks"][1]["field"] == "#983 fila 0 +4 u32"

    # OR: el primer token sigue cumpliendo con 2; AND: el segundo falla.
    malo = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-and-no", tokens=tokens,
        edits=[_edit({"clima": ["2", "3"], "version": ["7"]})])))
    res = apply_mod(malo, contenedor.dir, write=True, state=_state(2))
    assert res["ok"] and not res["written"], res["issues"]
    assert [c["matched"] for c in res["when"]["checks"]] == [True, False]


def test_token_save_acepta_base_del_volcado(contenedor, tmp_path):
    """Un volcado que empieza antes de SaveRoot declara su base."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-base", tokens=[_token_save()],
        edits=[_edit({"clima": ["3"]})])))
    res = apply_mod(mod, contenedor.dir, write=True,
                    state=_state(3, base=0x1000))
    assert res["ok"] and res["written"], res["issues"]
    assert res["when"]["checks"][0]["value"] == "3"


def test_token_save_sin_estado_falla_sin_inventar_valor(contenedor, tmp_path):
    """Sin `save_root` el motor falla con `when.save`: no lee RomFS ni save."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-sin-estado", tokens=[_token_save()],
        edits=[_edit({"clima": ["1"]})])))
    res = apply_mod(mod, contenedor.dir, write=True, state=None)
    assert not res["ok"] and not res["written"]
    assert res["issues"][0]["code"] == "when.save"
    assert "save_root" in res["issues"][0]["message"]


def test_token_save_fuera_del_bloque_falla_con_codigo(contenedor, tmp_path):
    """Un offset que no cabe en el bloque entregado no se recorta ni se inventa."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-corto", tokens=[_token_save()],
        edits=[_edit({"clima": ["1"]})])))
    res = apply_mod(mod, contenedor.dir, write=True,
                    state={"save_root": b"\x01" * 16})
    assert not res["ok"]
    assert res["issues"][0]["code"] == "when.save_range"


def test_base_mayor_que_el_offset_se_rechaza(contenedor, tmp_path):
    """Si el bloque empieza después de Save.weather no se lee otro byte."""
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-base-malo", tokens=[_token_save()],
        edits=[_edit({"clima": ["1"]})])))
    res = apply_mod(mod, contenedor.dir, write=True,
                    state={"save_root": b"\x01" * 32,
                           "save_root_base": WEATHER_OFFSET + 1})
    assert not res["ok"]
    assert res["issues"][0]["code"] == "when.save_range"


def test_atajo_save_y_tipos_rechazados_en_carga(contenedor, tmp_path):
    """`save = "SaveRoot"` funciona como atajo; text/bytes no son tipos de save."""
    atajo = dict(_token_save())
    atajo.pop("source")
    atajo["save"] = "SaveRoot"
    mod = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-atajo", tokens=[atajo],
        edits=[_edit({"clima": ["1"]})])))
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert mod.tokens[0].source == "save"
    res = apply_mod(mod, contenedor.dir, write=True, state=_state(1))
    assert res["ok"] and res["when"]["checks"][0]["value"] == "1"

    for typ in ("text", "bytes"):
        malo = load_mod(_guardar(tmp_path, _doc(
            contenedor, "clima-tipo-" + typ, tokens=[_token_save(typ=typ)],
            edits=[_edit({"clima": ["1"]})])))
        assert not malo.report.ok
        assert any(i.code == "schema.type" for i in malo.report.issues)

    desconocido = load_mod(_guardar(tmp_path, _doc(
        contenedor, "clima-origen", tokens=[_token_save(source="ram")],
        edits=[_edit({"clima": ["1"]})])))
    assert not desconocido.report.ok
    assert any(i.code == "schema.source" for i in desconocido.report.issues)


def test_token_save_sobrevive_al_puente_toml(contenedor, tmp_path):
    """`[[tokens]]` conserva `source` y el offset en el formato adoptado."""
    from pokopia.mod.toml_manifest import dumps

    doc = _doc(contenedor, "clima-toml", tokens=[_token_save()],
               edits=[_edit({"clima": ["2"]})])
    ruta = _guardar(tmp_path, doc, "mod.toml")
    with open(os.path.join(ruta, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    mod = load_mod(ruta)
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert mod.tokens[0].source == "save"
    assert mod.tokens[0].offset == WEATHER_OFFSET
    res = apply_mod(mod, contenedor.dir, write=True, state=_state(2))
    assert res["ok"] and res["written"], res["issues"]
    assert res["when"]["checks"][0]["field"] == "SaveRoot+0x13d3a56 u8"
