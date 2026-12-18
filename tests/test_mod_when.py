"""Lote B · motor `When` sobre campos declarativos medidos del contenedor.

Un token es una lectura declarada `(entrada, fila, offset, tipo)` sobre el
payload **original**. Una edición con `when` solo se aplica si todos sus
tokens toman uno de los valores declarados (OR dentro de un token, AND entre
tokens), como `When` de Content Patcher 2.9.0 (`CP-fuentes/tokens.md:67-91`).

Los tokens de los tests sintéticos redeclaran la tabla de items activa con 8 filas.
El test con dump usa los dos campos medidos de la tabla de items (2.0.1a `#983`
4600×68; 3.0.0 `#1097` 6000×56): `count` en `+0` y `version` en `+4`, ambos
`u32` (`docs/CATALOGO-SISTEMAS.md:75,140`).
"""

from __future__ import annotations

import os
import struct

import pytest

from pokopia import bases, paths, tables
from pokopia.container import read_container, unpack_entry
from pokopia.mod import apply_mod, load_mod, validate

from tests import helpers

#: Tabla de items de la base activa; el test sintético la redeclara con 8
#: filas (stride 68) sólo para no copiar el payload real entero.
_B = bases.current()
TABLE = _B.item_table
COUNT = _B.item_count
STRIDE = _B.item_stride
#: Tabla de etiqueta de texto medida (identica en ambas bases, 13×2, 312 B).
LABEL_TABLE = {"2.0.1a": 5010, "3.0.0": 5288}[_B.name]


def _doc(contenedor, nombre, *, tokens, edits):
    doc = helpers.base_doc(contenedor, nombre)
    doc["tokens"] = tokens
    doc["edits"] = edits
    return doc


def _token(name="version", table=None, row=0, offset=4, typ="u32"):
    return {"name": name, "table": table or TABLE, "row": row,
            "offset": offset, "type": typ,
            "why": "campo medido de la tabla de prueba"}


def _edit(when, *, expect="42", value="43"):
    return {"table": TABLE, "row": 1, "offset": 0, "type": "u16",
            "expect": expect, "value": value, "why": "edición de prueba",
            "when": when}


def _guardar(tmp_path, doc, name="mod.json"):
    return os.path.dirname(helpers.write_mod(
        str(tmp_path / "mods" / doc["name"]), doc, name))


@pytest.fixture()
def contenedor(tmp_path):
    with helpers.records_spec(index=TABLE, count=helpers.REC_COUNT,
                              stride=helpers.REC_STRIDE, version=3):
        payload = helpers.records_payload(
            {1: b"\x2a\x00" + b"\x00" * 66}, version=3)
        yield helpers.make_container(
            str(tmp_path / "copia"), {TABLE: payload}, entries=TABLE + 1)


def test_when_verdadero_aplica_solo_la_edicion_activa(contenedor, tmp_path):
    cont = contenedor
    mod = load_mod(_guardar(tmp_path, _doc(
        cont, "when-si", tokens=[_token()],
        edits=[_edit({"version": ["3"]})])))
    assert mod.report.ok, [i.message for i in mod.report.issues]

    antes = paths.container_md5(cont)
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"], res["issues"]
    assert res["written"]
    assert paths.container_md5(cont) != antes
    assert helpers.u32(helpers.read_payload(cont, TABLE),
                       64 + 68) == 43
    assert res["when"]["active"] == [f"edits[0] #{TABLE} fila 1 +0 u16"]
    assert res["when"]["skipped"] == []
    check = res["when"]["checks"][0]
    assert check["token"] == "version"
    assert check["field"] == f"#{TABLE} fila 0 +4 u32"
    assert check["value"] == "3" and check["expected"] == ["3"]
    assert check["matched"] is True


def test_when_falso_no_escribe_nada(contenedor, tmp_path):
    cont = contenedor
    mod = load_mod(_guardar(tmp_path, _doc(
        cont, "when-no", tokens=[_token()],
        edits=[_edit({"version": ["9", "10"]})])))
    antes = paths.container_md5(cont)
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"], res["issues"]
    assert not res["written"] and res["tables"] == []
    assert paths.container_md5(cont) == antes
    assert res["when"]["active"] == []
    assert res["when"]["skipped"] == [f"edits[0] #{TABLE} fila 1 +0 u16"]
    assert res["when"]["checks"][0]["matched"] is False


def test_when_and_entre_tokens_y_or_dentro_de_un_token(contenedor, tmp_path):
    cont = contenedor
    tokens = [_token(), _token(name="filas", offset=0)]
    mod = load_mod(_guardar(tmp_path, _doc(
        cont, "when-and", tokens=tokens,
        edits=[_edit({"version": ["9", "3"], "filas": ["8"]})])))
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    assert len(res["when"]["checks"]) == 2

    mod2 = load_mod(_guardar(tmp_path, _doc(
        cont, "when-and-no", tokens=tokens,
        edits=[_edit({"version": ["3"], "filas": ["7"]})])))
    res2 = apply_mod(mod2, cont.dir, write=True)
    assert res2["ok"] and not res2["written"], res2["issues"]
    assert [c["matched"] for c in res2["when"]["checks"]] == [True, False]


def test_token_desconocido_y_fuera_de_rango_se_rechazan(contenedor, tmp_path):
    cont = contenedor
    malo = load_mod(_guardar(tmp_path, _doc(
        cont, "when-token-malo", tokens=[_token()],
        edits=[_edit({"inexistente": ["3"]})])))
    rep = validate(malo, cont)
    assert not rep.ok
    assert any(i.code == "when.token" and "inexistente" in i.message
               for i in rep.issues), [i.as_dict() for i in rep.issues]

    fuera = load_mod(_guardar(tmp_path, _doc(
        cont, "when-rango", tokens=[_token(offset=200)],
        edits=[_edit({"version": ["3"]})])))
    rep2 = validate(fuera, cont)
    assert not rep2.ok
    assert any(i.code == "schema.range" for i in rep2.issues), \
        [i.as_dict() for i in rep2.issues]


def test_when_sobrevive_al_puente_toml(contenedor, tmp_path):
    """`mod.toml` (formato adoptado) conserva tokens y conditions."""
    from pokopia.mod.toml_manifest import dumps

    cont = contenedor
    doc = _doc(cont, "when-toml", tokens=[_token()],
               edits=[_edit({"version": ["3"]})])
    ruta = _guardar(tmp_path, doc, "mod.toml")
    with open(os.path.join(ruta, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    mod = load_mod(ruta)
    assert mod.report.ok
    assert mod.tokens[0].name == "version"
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    assert res["when"]["checks"][0]["matched"] is True


@pytest.mark.skipif(not os.environ.get("PKP_ROMFS"),
                    reason="sin PKP_ROMFS: el test de campos reales se salta")
def test_when_sobre_campos_medidos_de_la_tabla_de_items(tmp_path):
    """Demostración sobre payload real: count/version medidos de la tabla activa."""
    romfs = os.environ["PKP_ROMFS"]
    cont0 = paths.Container(os.path.dirname(os.path.join(romfs, paths.BIN_NAME)),
                            os.path.join(romfs, paths.IDX_NAME),
                            os.path.join(romfs, paths.BIN_NAME))
    entries, bin_data = read_container(cont0.idx, cont0.bin)
    payload = unpack_entry(bin_data, entries[TABLE], index=TABLE)
    assert len(payload) == 64 + COUNT * STRIDE
    assert struct.unpack_from("<II", payload, 0) == (COUNT, 3)

    # Copia sintética que conserva la entrada real #983 y su índice.
    cont = helpers.make_container(str(tmp_path / "copia-items"),
                                  {TABLE: payload}, entries=TABLE + 1)
    token_count = {"name": "fichas", "table": TABLE, "row": 0, "offset": 0,
                   "type": "u32", "why": "count medido en la tabla de items +0"}
    token_ver = {"name": "version", "table": TABLE, "row": 0, "offset": 4,
                 "type": "u32", "why": "version medida en la tabla de items +4"}
    valor_fila = struct.unpack_from("<H", payload, 64 + STRIDE)[0]
    edicion = {"table": TABLE, "row": 1, "offset": 0, "type": "u16",
               "expect": str(valor_fila), "value": str((valor_fila + 1) % 65536),
               "why": "demostración: condición lee +0/+4 y escribe una celda real",
               "when": {"fichas": [str(COUNT)], "version": ["3"]}}
    mod = load_mod(_guardar(tmp_path, _doc(
        cont, "when-983", tokens=[token_count, token_ver], edits=[edicion])))
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    checks = {c["token"]: c for c in res["when"]["checks"]}
    assert checks["fichas"]["field"] == f"#{TABLE} fila 0 +0 u32"
    assert checks["fichas"]["value"] == str(COUNT)
    assert checks["version"]["field"] == f"#{TABLE} fila 0 +4 u32"
    assert checks["version"]["value"] == "3"
    final = struct.unpack_from("<H", helpers.read_payload(cont, TABLE), 64 + STRIDE)[0]
    assert final == (valor_fila + 1) % 65536

    edicion_falsa = dict(edicion, when={"fichas": [str(COUNT - 1)], "version": ["3"]})
    mod2 = load_mod(_guardar(tmp_path, _doc(
        cont, "when-983-no", tokens=[token_count, token_ver],
        edits=[edicion_falsa])))
    res2 = apply_mod(mod2, cont.dir, write=True)
    assert res2["ok"] and not res2["written"], res2["issues"]
    assert struct.unpack_from("<H", helpers.read_payload(cont, TABLE), 64 + STRIDE)[0] == final


@pytest.mark.skipif(not os.environ.get("PKP_ROMFS"),
                    reason="sin PKP_ROMFS: el test de etiquetas reales se salta")
def test_when_sobre_etiqueta_de_texto_medida(tmp_path):
    """Etiqueta medida en offset 222: condición por sha256, sin imprimir el texto."""
    romfs = os.environ["PKP_ROMFS"]
    entries, bin_data = read_container(
        os.path.join(romfs, paths.IDX_NAME), os.path.join(romfs, paths.BIN_NAME))
    p5010 = unpack_entry(bin_data, entries[LABEL_TABLE], index=LABEL_TABLE)
    p983 = unpack_entry(bin_data, entries[TABLE], index=TABLE)
    assert len(p5010) == 312 and struct.unpack_from("<II", p5010, 0) == (13, 2)
    assert p5010[235] == 0  # slot de 13 B terminado en NUL

    cont = helpers.make_container(str(tmp_path / "copia-texto"),
                                  {TABLE: p983, LABEL_TABLE: p5010},
                                  entries=max(TABLE, LABEL_TABLE) + 1)
    token = {"name": "calor", "table": LABEL_TABLE, "row": 0, "offset": 222,
             "type": "text",
             "why": "etiqueta medida, slot en offset 222 del payload"}
    valor = struct.unpack_from("<H", p983, 64 + STRIDE)[0]
    edicion = {"table": TABLE, "row": 1, "offset": 0, "type": "u16",
               "expect": str(valor), "value": str((valor + 1) % 65536),
               "why": "edición de demostración sobre celda real de la tabla de items",
               "when": {"calor": [
                   "7b14998f5b307830d37827b776537ed1cdddca8f0bcbcf6bfe380b8648cdb15e"]}}
    mod = load_mod(_guardar(tmp_path, _doc(
        cont, "when-texto", tokens=[token], edits=[edicion])))
    assert mod.report.ok, [i.message for i in mod.report.issues]
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    check = res["when"]["checks"][0]
    assert check["field"] == f"#{LABEL_TABLE} fila 0 +222 text"
    assert check["value"] == \
        "7b14998f5b307830d37827b776537ed1cdddca8f0bcbcf6bfe380b8648cdb15e"
    assert check["matched"] is True

    edicion_falsa = dict(edicion, when={"calor": ["0" * 64]})
    mod2 = load_mod(_guardar(tmp_path, _doc(
        cont, "when-texto-no", tokens=[token], edits=[edicion_falsa])))
    res2 = apply_mod(mod2, cont.dir, write=True)
    assert res2["ok"] and not res2["written"], res2["issues"]
    assert res2["when"]["checks"][0]["matched"] is False
