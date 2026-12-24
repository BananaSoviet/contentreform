"""Lote C · `config.json` del jugador e `i18n` del pack sobre 9 idiomas.

Contrato bajo prueba (guías oficiales CP 2.9.0 en `CP-fuentes/config.md` y
`CP-fuentes/translations.md`, leídas en esta tarjeta):

* el pack declara opciones (`ConfigSchema`), el jugador las cambia en
  `config.json`, y un token `{{config:clave}}` cambia el resultado aplicado;
* `{{i18n:clave}}` resuelve por idioma, cae a `i18n/default.json` y, si la clave
  no existe en ninguno, **deja el texto original** (no inventa uno);
* las nueve tablas de nombres `#4645`–`#4653` se escriben por idioma, sin usar
  nombres de objetos como identificador (D-043: NO REPLICABLE).

Contenedores sintéticos salvo el último test, que se salta sin `PKP_ROMFS` y
nunca escribe en el dump.
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import zipfile
from contextlib import ExitStack

import pytest

from pokopia import nombres, paths, tables
from pokopia.container import compare_payloads
from pokopia.mod import apply_mod, load_mod
from pokopia.mod.overlay import Origen, empaquetar
from pokopia.mod.unpack import desempaquetar
from pokopia.mod.toml_manifest import dumps

from tests import helpers

LANGS = tables.NAMES_LANGS
INDICES = dict(nombres.TEXT_TABLES)

TABLA_ITEMS = 983
FILA = 63
OFFSET_NAMEINDEX = 34
NAMEINDEX = 2281
ID_FIRMADO = NAMEINDEX + 3            # 2284, id de texto firmado (A1)
ID_ANTERIOR = ID_FIRMADO - 1          # 2283, tambien existente en el banco
REC_STRIDE = 68
TEXT_COUNT = ID_FIRMADO - tables.TEXT_FIRST_ID + 1   # 2281 filas
TEXT_SLOTS = tables.SLOTS_PER_BLOCK * TEXT_COUNT
CODIGO_CONFIG = "config."   # todos los códigos del esquema/config del jugador


@pytest.fixture()
def mundo(tmp_path):
    """Nueve tablas de nombres sintéticas con dos ids existentes."""
    base = {lang: [("%s-%05d" % (lang, i)).encode("ascii")
                   for i in range(TEXT_SLOTS)] for lang in LANGS}
    fila = bytearray(REC_STRIDE)
    struct.pack_into("<H", fila, OFFSET_NAMEINDEX, NAMEINDEX)
    payloads = {TABLA_ITEMS: helpers.records_payload(
        {FILA: bytes(fila)}, count=FILA + 1, stride=REC_STRIDE, version=3)}
    with ExitStack() as stack:
        stack.enter_context(helpers.temp_spec(
            TABLA_ITEMS, kind="records", header=64, stride=REC_STRIDE,
            count=FILA + 1, version=3, confidence="verified", source="tests"))
        for lang, idx in INDICES.items():
            stack.enter_context(helpers.temp_spec(
                idx, kind="text", header=64, stride=32,
                count=TEXT_COUNT, version=2,
                pool_start=64 + 32 * TEXT_COUNT,
                language=lang, confidence="verified", source="tests"))
            payloads[idx] = helpers.text_payload(base[lang], count=TEXT_COUNT)
        cont = helpers.make_container(str(tmp_path / "copia"), payloads)
        yield cont, base, payloads


def _copia(tmp_path, cont, nombre):
    """Copia completa del contenedor (nunca el original compartido)."""
    destino = os.path.join(str(tmp_path), nombre)
    os.makedirs(destino, exist_ok=True)
    for name in (paths.BIN_NAME, paths.IDX_NAME):
        shutil.copy2(os.path.join(cont.dir, name), os.path.join(destino, name))
    return destino


def _doc(cont, nombre, alto=None, explicito=None, config_schema=None) -> dict:
    doc = helpers.base_doc(cont, nombre)
    if alto is not None:
        doc["text"] = [alto]
    if explicito is not None:
        doc["text"] = [explicito]
    if config_schema is not None:
        doc["ConfigSchema"] = config_schema
    return doc


def _pack(tmp_path, cont, nombre, doc, config=None, i18n=None) -> str:
    carpeta = os.path.join(str(tmp_path), "packs", nombre)
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    if config is not None:
        with open(os.path.join(carpeta, "config.json"), "w", encoding="utf-8") as fh:
            json.dump(config, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    for lang, tabla in (i18n or {}).items():
        sub = os.path.join(carpeta, "i18n")
        os.makedirs(sub, exist_ok=True)
        with open(os.path.join(sub, "%s.json" % lang), "w", encoding="utf-8") as fh:
            json.dump(tabla, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    return carpeta


def _slots(dir_container, idx, count=TEXT_COUNT) -> list[bytes]:
    cont = paths.Container(dir_container,
                           os.path.join(dir_container, paths.IDX_NAME),
                           os.path.join(dir_container, paths.BIN_NAME))
    spec = tables.con_conteo(tables.get(idx), count)
    return tables.parse_pool(spec, helpers.read_payload(cont, idx))[0]


def _ordinal(idx, text_id):
    return tables.slot_ordinal(tables.get(idx), text_id, tables.SINGULAR_SLOT)


# -------------------------------------------------------------------------
# config.json
# -------------------------------------------------------------------------

def test_el_config_del_jugador_cambia_el_pack_aplicado(mundo, tmp_path):
    cont, _base, _antes = mundo
    schema = {"modo": {"Default": "A", "AllowValues": ["A", "B"]}}
    alto = {"id": ID_FIRMADO, "langs": ["es"],
            "singular": "{{config:modo}}", "plural": ""}
    doc = _doc(cont, "lote-c-config", alto=alto, config_schema=schema)

    c1 = _copia(tmp_path, cont, "config-A")
    p1 = _pack(tmp_path, cont, "config-A", doc, config={"modo": "A"})
    m1 = load_mod(p1)
    assert m1.report.ok, [i.as_dict() for i in m1.report.issues]
    assert apply_mod(m1, c1, write=True, keep_backup=False)["ok"]

    c2 = _copia(tmp_path, cont, "config-B")
    p2 = _pack(tmp_path, cont, "config-B", doc, config={"modo": "B"})
    m2 = load_mod(p2)
    assert apply_mod(m2, c2, write=True, keep_backup=False)["ok"]

    idx = INDICES["es"]
    at = _ordinal(idx, ID_FIRMADO)
    assert _slots(c1, idx)[at] == b"A"
    assert _slots(c2, idx)[at] == b"B"
    assert helpers.read_payload(paths.Container(c1, os.path.join(c1, paths.IDX_NAME),
                                                os.path.join(c1, paths.BIN_NAME)), idx) != \
           helpers.read_payload(paths.Container(c2, os.path.join(c2, paths.IDX_NAME),
                                                os.path.join(c2, paths.BIN_NAME)), idx)


def test_sin_config_json_se_usa_el_default_declarado(mundo, tmp_path):
    cont, _base, _antes = mundo
    schema = {"modo": {"Default": "A", "AllowValues": ["A", "B"]}}
    doc = _doc(cont, "lote-c-default",
               alto={"id": ID_FIRMADO, "langs": ["es"],
                     "singular": "{{config:modo}}", "plural": ""},
               config_schema=schema)
    mod = load_mod(_pack(tmp_path, cont, "default", doc))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    destino = _copia(tmp_path, cont, "default-copy")
    assert apply_mod(mod, destino, write=True, keep_backup=False)["ok"]
    assert _slots(destino, INDICES["es"])[_ordinal(INDICES["es"], ID_FIRMADO)] == b"A"


def test_config_json_rechaza_clave_desconocida_y_valor_fuera_de_lista(mundo, tmp_path):
    cont, _base, _antes = mundo
    schema = {"modo": {"Default": "A", "AllowValues": ["A", "B"]}}
    doc = _doc(cont, "lote-c-mal", config_schema=schema)
    malo = load_mod(_pack(tmp_path, cont, "malo", doc, config={"otra": "x"}))
    assert any(i.code.startswith(CODIGO_CONFIG) and "desconocida" in i.message
               for i in malo.report.errors)

    fuera = load_mod(_pack(tmp_path, cont, "fuera", doc, config={"modo": "C"}))
    assert any(i.code.startswith(CODIGO_CONFIG) and "AllowValues" in i.message
               for i in fuera.report.errors)


def test_token_de_config_sin_declarar_se_rechaza(mundo, tmp_path):
    cont, _base, _antes = mundo
    doc = _doc(cont, "lote-c-token-malo",
               alto={"id": ID_FIRMADO, "langs": ["es"],
                     "singular": "{{config:inexistente}}", "plural": ""})
    mod = load_mod(_pack(tmp_path, cont, "token-malo", doc))
    assert any(i.code.startswith(CODIGO_CONFIG) for i in mod.report.errors)


# -------------------------------------------------------------------------
# i18n sobre #4645–#4653
# -------------------------------------------------------------------------

def test_i18n_resuelve_por_idioma_cae_al_default_y_deja_el_original(mundo, tmp_path):
    cont, base, _antes = mundo
    alta = {"id": ID_FIRMADO, "langs": list(LANGS),
            "singular": "{{i18n:clave}}", "plural": ""}
    # Segunda declaracion: clave que solo existe en es.json. En los otros ocho
    # idiomas no hay ni traduccion ni default: el slot debe quedar como estaba.
    hueca = {"id": ID_ANTERIOR, "langs": list(LANGS),
             "singular": "{{i18n:solo.es}}", "plural": ""}
    doc = helpers.base_doc(cont, "lote-c-i18n")
    doc["text"] = [alta, hueca]
    i18n = {
        "default": {"clave": "POR-DEFECTO"},
        "es": {"clave": "SOLO-ES", "solo.es": "EN-ES"},
    }
    mod = load_mod(_pack(tmp_path, cont, "i18n", doc, i18n=i18n))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]

    destino = _copia(tmp_path, cont, "i18n-copy")
    res = apply_mod(mod, destino, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert sorted(t["table"] for t in res["tables"]) == sorted(INDICES.values())

    for lang in LANGS:
        idx = INDICES[lang]
        slots = _slots(destino, idx)
        esperado = b"SOLO-ES" if lang == "es" else b"POR-DEFECTO"
        assert slots[_ordinal(idx, ID_FIRMADO)] == esperado
        if lang == "es":
            assert slots[_ordinal(idx, ID_ANTERIOR)] == b"EN-ES"
        else:
            assert slots[_ordinal(idx, ID_ANTERIOR)] == \
                base[lang][_ordinal(idx, ID_ANTERIOR)]


def test_el_config_elige_idioma_en_texto_explicito(mundo, tmp_path):
    cont, base, _antes = mundo
    idx = INDICES["es"]
    ordinal = tables.slot_ordinal(tables.get(idx), ID_FIRMADO, tables.SINGULAR_SLOT)
    sha = tables.block_sha256(tables.get(idx), base["es"], ID_FIRMADO)
    explicito = {"table": idx, "id": ID_FIRMADO, "slot": 0,
                 "expect_sha256": sha, "value": "{{i18n:saludo}}",
                 "why": "texto explicito gobernado por config"}
    schema = {"language": {"Default": "default",
                           "AllowValues": list(LANGS) + ["default"]}}
    doc = _doc(cont, "lote-c-idioma-config", explicito=explicito,
               config_schema=schema)
    i18n = {"default": {"saludo": "HOLA-DEFAULT"}, "en": {"saludo": "HOLA-EN"}}
    d1 = _copia(tmp_path, cont, "idioma-default")
    m1 = load_mod(_pack(tmp_path, cont, "idioma-default", doc,
                        config={"language": "default"}, i18n=i18n))
    assert apply_mod(m1, d1, write=True, keep_backup=False)["ok"]
    d2 = _copia(tmp_path, cont, "idioma-en")
    m2 = load_mod(_pack(tmp_path, cont, "idioma-en", doc,
                        config={"language": "en"}, i18n=i18n))
    assert apply_mod(m2, d2, write=True, keep_backup=False)["ok"]

    assert _slots(d1, idx)[ordinal] == b"HOLA-DEFAULT"
    assert _slots(d2, idx)[ordinal] == b"HOLA-EN"


def test_i18n_zh_tw_y_zh_cn_se_cargan_sin_avisos(mundo, tmp_path):
    """Regresión: los dos idiomas CJK se reconocen con mayúsculas y guión."""
    cont, _base, _antes = mundo
    schema = {"language": {"Default": "default",
                           "AllowValues": list(LANGS) + ["default"]}}
    doc = _doc(cont, "lote-c-cjk", config_schema=schema)
    i18n = {
        "default": {"saludo": "HOLA-DEFAULT"},
        "zh-TW": {"saludo": "HOLA-ZH-TW"},
        "zh-CN": {"saludo": "HOLA-ZH-CN"},
    }
    mod = load_mod(_pack(tmp_path, cont, "cjk", doc,
                         config={"language": "zh-TW"}, i18n=i18n))
    assert mod.settings is not None
    # Antes del fix aquí aparecía `i18n.language` por zh-TW/zh-CN y
    # `config.language` por language="zh-TW".
    assert [i.as_dict() for i in mod.report.issues
            if i.code in ("i18n.language", "config.language")] == []
    assert {"i18n/zh-TW.json", "i18n/zh-CN.json"} <= set(mod.settings.files)
    assert mod.settings.language == "zh-tw"
    assert mod.settings.translate("saludo") == "HOLA-ZH-TW"
    assert mod.settings.translate("saludo", "zh-TW") == "HOLA-ZH-TW"
    assert mod.settings.translate("saludo", "zh-CN") == "HOLA-ZH-CN"


@pytest.mark.parametrize("lang,esperado", [
    ("zh-TW", b"HOLA-ZH-TW"),
    ("zh-CN", b"HOLA-ZH-CN"),
])
def test_config_cjk_resuelve_el_texto_en_su_tabla(mundo, tmp_path, lang, esperado):
    """`language: "zh-TW"/"zh-CN"` elige la traducción y escribe en esa tabla."""
    cont, base, _antes = mundo
    idx = INDICES[lang]
    ordinal = tables.slot_ordinal(tables.get(idx), ID_FIRMADO, tables.SINGULAR_SLOT)
    sha = tables.block_sha256(tables.get(idx), base[lang], ID_FIRMADO)
    explicito = {"table": idx, "id": ID_FIRMADO, "slot": 0,
                 "expect_sha256": sha, "value": "{{i18n:saludo}}",
                 "why": "idioma CJK elegido en config.json"}
    schema = {"language": {"Default": "default",
                           "AllowValues": list(LANGS) + ["default"]}}
    doc = _doc(cont, "lote-c-cjk-" + lang.lower().replace("-", "_"),
               explicito=explicito, config_schema=schema)
    i18n = {"default": {"saludo": "HOLA-DEFAULT"},
            "zh-TW": {"saludo": "HOLA-ZH-TW"},
            "zh-CN": {"saludo": "HOLA-ZH-CN"}}
    mod = load_mod(_pack(tmp_path, cont, "cjk-" + lang, doc,
                         config={"language": lang}, i18n=i18n))
    assert [i.as_dict() for i in mod.report.issues
            if i.code in ("i18n.language", "config.language")] == []
    destino = _copia(tmp_path, cont, "cjk-copy-" + lang)
    res = apply_mod(mod, destino, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert _slots(destino, idx)[ordinal] == esperado


def test_clave_i18n_ausente_en_todos_los_ficheros_deja_el_original(mundo, tmp_path):
    cont, base, _antes = mundo
    idx = INDICES["fr"]
    ordinal = tables.slot_ordinal(tables.get(idx), ID_FIRMADO, tables.SINGULAR_SLOT)
    sha = tables.block_sha256(tables.get(idx), base["fr"], ID_FIRMADO)
    doc = _doc(cont, "lote-c-ausente", explicito={
        "table": idx, "id": ID_FIRMADO, "slot": 0, "expect_sha256": sha,
        "value": "{{i18n:no-existe}}", "why": "sin traduccion"})
    mod = load_mod(_pack(tmp_path, cont, "ausente", doc, i18n={"default": {}}))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    destino = _copia(tmp_path, cont, "ausente-copy")
    res = apply_mod(mod, destino, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert _slots(destino, idx)[ordinal] == base["fr"][ordinal]
    assert helpers.read_payload(paths.Container(
        destino, os.path.join(destino, paths.IDX_NAME),
        os.path.join(destino, paths.BIN_NAME)), idx) == \
        helpers.read_payload(cont, idx)


# -------------------------------------------------------------------------
# pack .pkmod
# -------------------------------------------------------------------------

def test_pack_incluye_config_e_i18n_y_es_reproducible(mundo, tmp_path):
    cont, base, _antes = mundo
    payload = b"LOTE-C-PAYLOAD"
    ruta = "motor_asset_re/lote-c.bin"
    doc = helpers.base_doc(cont, "lote-c-pack")
    doc["romfs"] = [{"path": ruta, "file": "payload/" + ruta,
                     "why": "fichero propio para empaquetar"}]
    doc["ConfigSchema"] = {"modo": {"Default": "A", "AllowValues": ["A", "B"]}}
    carpeta = _pack(tmp_path, cont, "pack", doc, config={"modo": "B"},
                    i18n={"default": {"clave": "POR-DEFECTO"},
                          "es": {"clave": "SOLO-ES"}})
    os.makedirs(os.path.join(carpeta, "payload", "motor_asset_re"), exist_ok=True)
    with open(os.path.join(carpeta, "payload", ruta), "wb") as fh:
        fh.write(payload)

    salida = os.path.join(str(tmp_path), "paquetes")
    r1 = empaquetar(carpeta, salida)
    r2 = empaquetar(carpeta, salida + "-otro")
    assert r1["sha256"] == r2["sha256"]
    with zipfile.ZipFile(r1["package"]) as zf:
        nombres_zip = set(zf.namelist())
    assert {"mod.toml", "config.json", "i18n/default.json", "i18n/es.json",
            "payload/" + ruta} <= nombres_zip
    extraido = os.path.join(str(tmp_path), "extraido")
    info = desempaquetar(r1["package"], extraido)
    assert info["ficheros"] == len(nombres_zip)
    assert os.path.isfile(os.path.join(extraido, "config.json"))
    assert os.path.isfile(os.path.join(extraido, "i18n", "default.json"))
    # Regresión: cargar el `.pkmod` sin descomprimir lee config.json e i18n
    # del ZIP (si no, `{{config}}`/`{{i18n}}` avisan de clave ausente).
    with Origen(r1["package"]) as origen:
        mod = origen.leer_manifest()
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert mod.settings.values == {"modo": "B"}
    assert mod.settings.translations["default"]["clave"] == "POR-DEFECTO"
    assert mod.settings.translations["es"]["clave"] == "SOLO-ES"
    assert {"config.json", "i18n/default.json", "i18n/es.json"} <= set(mod.settings.files)


# -------------------------------------------------------------------------
# Dump real (solo lectura); se salta si no hay PKP_ROMFS
# -------------------------------------------------------------------------

def test_pack_i18n_sobre_las_nueve_tablas_reales(tmp_path):
    romfs = paths.configured_romfs()
    if not all(os.path.isfile(os.path.join(romfs, n))
               for n in (paths.BIN_NAME, paths.IDX_NAME)):
        pytest.skip("sin dump configurado (PKP_ROMFS)")
    original = paths.Container(romfs, os.path.join(romfs, paths.IDX_NAME),
                               os.path.join(romfs, paths.BIN_NAME))
    md5_antes = paths.container_md5(original)
    destino = _copia(tmp_path, original, "dump-copy")

    count = helpers.u32(helpers.read_payload(original, INDICES["es"]), 0)
    nuevo_id = count + 4
    doc = helpers.base_doc(original, "lote-c-dump")
    doc["text"] = [{"id": nuevo_id, "langs": list(LANGS),
                    "singular": "{{i18n:lote-c}}", "plural": ""}]
    mod = load_mod(_pack(tmp_path, original, "dump", doc, i18n={
        "default": {"lote-c": "LOTE-C-DEFAULT"},
        "es": {"lote-c": "LOTE-C-ES"}}))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    res = apply_mod(mod, destino, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert sorted(t["table"] for t in res["tables"]) == sorted(INDICES.values())

    copia = paths.Container(destino, os.path.join(destino, paths.IDX_NAME),
                            os.path.join(destino, paths.BIN_NAME))
    for lang in LANGS:
        idx = INDICES[lang]
        esperado = b"LOTE-C-ES" if lang == "es" else b"LOTE-C-DEFAULT"
        assert helpers.u32(helpers.read_payload(copia, idx), 0) == count + 1
        slots = tables.parse_pool(tables.con_conteo(tables.get(idx), count + 1),
                                  helpers.read_payload(copia, idx))[0]
        at = tables.slot_ordinal(tables.con_conteo(tables.get(idx), count + 1),
                                 nuevo_id, tables.SINGULAR_SLOT)
        assert slots[at] == esperado
    comp = compare_payloads(original.idx, original.bin, copia.idx, copia.bin)
    assert comp["errors"] == []
    assert sorted(comp["different"]) == sorted(INDICES.values())
    assert paths.container_md5(original) == md5_antes
