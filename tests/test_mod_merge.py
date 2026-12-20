"""Composicion de mods: conflictos, avisos y mod compuesto aplicable."""

from __future__ import annotations

import json
import os

import pytest

from pokopia import bases
from pokopia.mod import apply_mod, load_mod, merge_mods, validate

from tests import helpers


@pytest.fixture()
def contenedor(tmp_path):
    with helpers.records_spec():
        payload = helpers.records_payload({1: b"\x00" * 8, 2: b"\x00" * 8})
        cont = helpers.make_container(str(tmp_path / "copia"),
                                     {helpers.REC_TABLE: payload})
        yield cont


def _mod(cont, nombre, edits) -> str:
    doc = helpers.base_doc(cont, nombre)
    doc["edits"] = edits
    ruta = helpers.write_mod(str(cont.dir + "-mods-" + nombre), doc)
    return os.path.dirname(ruta)


def _edit(row, offset, expect="0", value="7", typ="u32"):
    return {"table": helpers.REC_TABLE, "row": row, "offset": offset, "type": typ,
            "expect": expect, "value": value, "why": "prueba"}


def test_filas_distintas_se_componen(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
    out = str(tmp_path / "compuesto")
    res = merge_mods(a, b, out, container_dir=contenedor.dir)
    assert res.ok, [str(i) for i in res.report.issues]
    assert len(res.doc["edits"]) == 2
    assert res.written and os.path.isfile(res.written)
    assert res.report.warnings == []

    mod = load_mod(out)
    assert validate(mod, contenedor).ok
    aplicado = apply_mod(mod, contenedor.dir, write=True)
    assert aplicado["ok"], aplicado["issues"]
    payload = helpers.read_payload(contenedor, helpers.REC_TABLE)
    assert helpers.u32(payload, 64 + 1 * 68) == 7
    assert helpers.u32(payload, 64 + 2 * 68) == 9


def test_misma_fila_mismo_offset_valores_distintos_es_conflicto(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(1, 0, value="9")])
    res = merge_mods(a, b, str(tmp_path / "conf"), container_dir=contenedor.dir)
    assert not res.ok
    texto = "\n".join(str(i) for i in res.report.issues)
    assert "solape exacto" in texto
    # no se escribe ninguno de los dos manifiestos (ni el adoptado ni el legado)
    for nombre in ("mod.toml", "mod.json"):
        assert not os.path.exists(os.path.join(str(tmp_path / "conf"), nombre))


def test_mismo_valor_tambien_es_conflicto(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(1, 0, value="7")])
    res = merge_mods(a, b, None, container_dir=contenedor.dir)
    assert not res.ok and any("solape exacto" in str(i) for i in res.report.issues)


def test_solape_parcial_es_conflicto(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])          # bytes 0..4
    b = _mod(contenedor, "mod-b", [_edit(1, 2, value="9")])          # bytes 2..6
    res = merge_mods(a, b, None, container_dir=contenedor.dir)
    assert not res.ok and any("solape parcial" in str(i) for i in res.report.issues)


def test_misma_fila_offsets_distintos_avisa_y_compone(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(1, 4, value="9")])
    res = merge_mods(a, b, None, container_dir=contenedor.dir)
    assert res.ok, [str(i) for i in res.report.issues]
    assert any("misma fila" in str(i) for i in res.report.warnings)


def test_md5_distinto_entre_mods_es_conflicto(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
    ruta_b = os.path.join(b, "mod.json")
    doc = json.load(open(ruta_b, encoding="utf-8"))
    doc["game"]["container_md5"] = {"LD_C0_R.BIN": "a" * 32, "LI_C0_R.IDX": "b" * 32}
    json.dump(doc, open(ruta_b, "w", encoding="utf-8"))
    res = merge_mods(a, b, None, container_dir=contenedor.dir, check_container=False)
    assert not res.ok
    assert any("contenedores distintos" in str(i) for i in res.report.issues)


# ---------------------------------------------------------------------------
# Hallazgo C (informe t_b5319072 §2.7): `compose()` solo escribe edits/text/
# files. Una seccion que no compone ya no se pierde en silencio con ok=True.
# ---------------------------------------------------------------------------

def _secciones_no_compuestas():
    """(codigo, seccion extra del doc) para cada seccion que merge no compone."""
    lote = bases.current().lote_tables[0]
    return [
        ("text_ops", {"text_ops": [{
            "operation": "Append", "target": "%d.4.singular" % helpers.TEXT_TABLE,
            "value": "X", "delimiter": "|", "expect_sha256": "0" * 64,
            "why": "seccion text_ops para el merge"}]}),
        ("high_texts", {"text": [{
            "id": 5, "langs": ["es"], "singular": "x",
            "why": "seccion de texto de alto nivel"}]}),
        ("images", {"edit_image": [{
            "target": 7, "texture": 0, "from_file": "assets/x.png",
            "why": "seccion edit_image"}]}),
        ("maps", {"edit_map": [{
            "target": lote, "why": "seccion edit_map",
            "properties": [{"row": 1, "offset": 0, "type": "u32",
                            "expect": "0", "value": "9", "why": "propiedad"}]}]}),
        ("loads", {"load": [{"Target": "#5", "FromFile": "assets/x.bin"}]}),
        ("aoc", {"aoc": [{
            "index": 2, "name": "mapa", "grid": "STGDAT02",
            "why": "seccion aoc"}]}),
        ("migrate_ids", {"migrate_ids": [{
            "type": "Items", "pairs": [[1, 2]]}]}),
        ("config_schema", {"ConfigSchema": {
            "Opcion": {"AllowValues": "a, b", "Default": "a"}}}),
        ("tokens", {"tokens": [{
            "name": "tok", "source": "save", "type": "u32", "offset": 0,
            "why": "seccion tokens"}]}),
        ("token_context", {"token_context": [{
            "name": "ctx", "category": "date", "values": ["a"],
            "why": "seccion token_context"}]}),
        ("aliases", {"alias_token_names": {"Atajo": "Otro"}}),
    ]


def _mod_con(cont, nombre, extra, edits=None) -> str:
    doc = helpers.base_doc(cont, nombre)
    doc["edits"] = edits or []
    doc.update(extra)
    ruta = helpers.write_mod(str(cont.dir + "-mods-" + nombre), doc)
    return os.path.dirname(ruta)


@pytest.mark.parametrize("codigo, extra", _secciones_no_compuestas(),
                         ids=[c for c, _ in _secciones_no_compuestas()])
def test_seccion_que_merge_no_compone_da_error_explicito(contenedor, tmp_path,
                                                         codigo, extra):
    with helpers.text_spec(helpers.TEXT_TABLE):
        a = _mod_con(contenedor, "mod-a", extra, [_edit(1, 0, value="7")])
        b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
        out = tmp_path / "compuesto"
        res = merge_mods(a, b, str(out), container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        codigos = [i.code for i in res.report.errors]
        assert "merge.%s" % codigo in codigos, [str(i) for i in res.report.issues]
        mensaje = " ".join(str(i) for i in res.report.issues)
        assert codigo in mensaje and "en silencio" in mensaje
        assert not (out / "mod.toml").exists()


def test_text_ops_en_el_segundo_mod_tambien_para(contenedor):
    with helpers.text_spec(helpers.TEXT_TABLE):
        extra = dict(_secciones_no_compuestas())["text_ops"]
        a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
        b = _mod_con(contenedor, "mod-b", extra, [_edit(2, 0, value="9")])
        res = merge_mods(a, b, None, container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        assert [i.code for i in res.report.errors] == ["merge.text_ops"]


def test_includes_y_settings_tambien_paran(contenedor, tmp_path):
    """Las dos secciones que necesitan ficheros del mod: include y config.json."""
    with helpers.text_spec(helpers.TEXT_TABLE):
        # include: hace falta el fichero incluido para que el mod cargue
        doc_a = helpers.base_doc(contenedor, "mod-a")
        doc_a["edits"] = [_edit(1, 0, value="7")]
        doc_a["include"] = [{"FromFile": "parches/p.json"}]
        carpeta_a = str(contenedor.dir + "-mods-inc")
        helpers.write_mod(carpeta_a, doc_a)
        os.makedirs(os.path.join(carpeta_a, "parches"), exist_ok=True)
        with open(os.path.join(carpeta_a, "parches", "p.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"Changes": []}, fh)
        b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
        res = merge_mods(carpeta_a, b, None, container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        assert [i.code for i in res.report.errors] == ["merge.includes"]

        # settings: ConfigSchema + config.json
        extra = dict(_secciones_no_compuestas())["config_schema"]
        carpeta_c = str(contenedor.dir + "-mods-config")
        doc_c = helpers.base_doc(contenedor, "mod-c")
        doc_c["edits"] = [_edit(1, 0, value="7")]
        doc_c.update(extra)
        helpers.write_mod(carpeta_c, doc_c)
        with open(os.path.join(carpeta_c, "config.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"Opcion": "a"}, fh)
        res = merge_mods(carpeta_c, b, None, container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        codigos = [i.code for i in res.report.errors]
        assert "merge.config_schema" in codigos
        assert "merge.settings" in codigos


def test_merge_con_contract_mantiene_su_codigo_merge_f19(contenedor):
    """Hallazgo B: el orden de guardas no cambia el error de los mods actuales."""
    with helpers.text_spec(helpers.TEXT_TABLE):
        extra = dict(_secciones_no_compuestas())["text_ops"]
        doc_a = helpers.base_doc(contenedor, "mod-a")
        doc_a["edits"] = [_edit(1, 0, value="7")]
        doc_a["contract"] = "1"
        doc_a.update(extra)
        carpeta_a = str(contenedor.dir + "-mods-contract")
        helpers.write_mod(carpeta_a, doc_a)
        b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
        res = merge_mods(carpeta_a, b, None, container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        assert [i.code for i in res.report.errors] == ["merge.f19"]


def test_claves_no_compuestas_del_doc_paran(contenedor, tmp_path):
    """Guarda por claves de `mod.doc`: `compose()` construye el doc desde cero
    y borraria con `ok=True` cualquier clave fuera de su allowlist, incluidas
    `data` (MOD-FORMAT §1 regla 8), `compiled_payload`, `settings`/`hooks`
    (regla 6) y claves desconocidas."""
    casos = [
        ("data", {"data": "payload"}),
        ("compiled_payload", {"compiled_payload": True}),
        ("hooks", {"hooks": [{"event": "OnStart", "run": "x.py"}]}),
        ("settings", {"settings": {"files": ["config.json"]}}),
        ("mi_clave", {"mi_clave": {"a": 1}}),
    ]
    for clave, extra in casos:
        a = _mod_con(contenedor, "mod-a-" + clave, extra,
                     [_edit(1, 0, value="7")])
        b = _mod(contenedor, "mod-b-" + clave, [_edit(2, 0, value="9")])
        out = tmp_path / ("out-" + clave)
        res = merge_mods(a, b, str(out), container_dir=contenedor.dir)
        assert not res.ok and res.doc is None, (clave, str(res.report.issues))
        assert [i.code for i in res.report.errors] == ["merge.%s" % clave]
        assert "en silencio" in " ".join(str(i) for i in res.report.issues)
        assert not (out / "mod.toml").exists()

        # En el segundo mod tambien para.
        b2 = _mod_con(contenedor, "mod-b2-" + clave, extra,
                      [_edit(2, 0, value="9")])
        a2 = _mod(contenedor, "mod-a2-" + clave, [_edit(1, 0, value="7")])
        res = merge_mods(a2, b2, None, container_dir=contenedor.dir)
        assert not res.ok and res.doc is None
        assert [i.code for i in res.report.errors] == ["merge.%s" % clave]


def test_license_distinta_para_y_misma_licencia_se_conserva(contenedor, tmp_path):
    a = _mod(contenedor, "mod-a", [_edit(1, 0, value="7")])
    b = _mod(contenedor, "mod-b", [_edit(2, 0, value="9")])
    for carpeta, licencia in ((a, "GPL-3.0-or-later"), (b, "MIT")):
        ruta = os.path.join(carpeta, "mod.json")
        doc = json.load(open(ruta, encoding="utf-8"))
        doc["license"] = licencia
        json.dump(doc, open(ruta, "w", encoding="utf-8"))
    res = merge_mods(a, b, None, container_dir=contenedor.dir)
    assert not res.ok and res.doc is None
    assert [i.code for i in res.report.errors] == ["merge.license"]

    # Misma licencia: se compone y viaja en el doc compuesto.
    ruta = os.path.join(b, "mod.json")
    doc = json.load(open(ruta, encoding="utf-8"))
    doc["license"] = "GPL-3.0-or-later"
    json.dump(doc, open(ruta, "w", encoding="utf-8"))
    res = merge_mods(a, b, str(tmp_path / "ok"), container_dir=contenedor.dir)
    assert res.ok, [str(i) for i in res.report.issues]
    assert res.doc["license"] == "GPL-3.0-or-later"
