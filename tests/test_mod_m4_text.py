"""M4 · `[[text]]` de alto nivel (F19 §3): id/langs/singular/plural.

Caso de prueba: el ejemplo FIRMADO por Edu (unidades A1 y A2, 10-nov-2026,
`docs/SESION-DE-PRUEBA-A1-A2-A7.md`, `ejemplos/a1-texto-hueco0/` y
`ejemplos/a2-nameindex-hueco0/`):

    save hueco 0 -> #983 fila 63 -> +34 nameIndex 2281 -> id de texto 2284 (A1)
    A2 cambia ese nameIndex 2281 -> 2282, que apunta al id de texto 2285.

No se inventa ningún marcador propio (CANON regla 2 / D-017): el texto es
`MOD-PRUEBA` y los números son los del banco firmado. Contenedores sintéticos:
ninguna ruta del dump, ningún contenido del juego. La repetición contra el
dump real y su evidencia están en `informes/t_82e4ee1b/`.
"""

from __future__ import annotations

import argparse
import os
import struct
from contextlib import ExitStack

import pytest

from pokopia import cli, nombres, paths, tables
from pokopia.container import compare_payloads
from pokopia.mod import apply_mod, load_mod, validate
from pokopia.mod.toml_manifest import dumps

from tests import helpers

LANGS = tables.NAMES_LANGS
# El CLI de `mod apply` corre en otro proceso y no hereda monkeypatches; las
# specs sintéticas se registran solo mientras dura el test y se restauran.
INDICES = dict(nombres.TEXT_TABLES)

# Cadena firmada (unidades A1/A2), no un marcador propio.
TABLA_ITEMS = 983
FILA_HUECO_CERO = 63
OFFSET_NAMEINDEX = 34
NAMEINDEX_FIRMADO = 2281
NAMEINDEX_A2 = 2282
ID_FIRMADO = NAMEINDEX_FIRMADO + 3       # 2284, el id de texto de A1
ID_TRAS_A2 = NAMEINDEX_A2 + 3            # 2285, al que apunta A2
TEXTO_FIRMADO = "MOD-PRUEBA"

TEXT_COUNT = ID_FIRMADO - tables.TEXT_FIRST_ID + 1   # 2281 filas (4..2284)
TEXT_SLOTS = tables.SLOTS_PER_BLOCK * TEXT_COUNT
REC_COUNT = FILA_HUECO_CERO + 1
REC_STRIDE = 68
NAMEINDEX_ABS = 64 + FILA_HUECO_CERO * REC_STRIDE + OFFSET_NAMEINDEX   # 4382

ID_NUEVO = ID_TRAS_A2                    # siguiente libre tras el id firmado
ID_HUECO = ID_NUEVO + 2


@pytest.fixture()
def mundo(tmp_path):
    """Nueve tablas de nombres sintéticas con el caso firmado ya dentro."""
    base = {lang: [("%s-%05d" % (lang, i)).encode("ascii")
                   for i in range(TEXT_SLOTS)] for lang in LANGS}
    fila = bytearray(REC_STRIDE)
    struct.pack_into("<H", fila, OFFSET_NAMEINDEX, NAMEINDEX_FIRMADO)
    payloads = {TABLA_ITEMS: helpers.records_payload(
        {FILA_HUECO_CERO: bytes(fila)}, count=REC_COUNT,
        stride=REC_STRIDE, version=3)}
    with ExitStack() as stack:
        stack.enter_context(helpers.temp_spec(
            TABLA_ITEMS, kind="records", header=64, stride=REC_STRIDE,
            count=REC_COUNT, version=3, confidence="verified", source="tests"))
        for lang, idx in INDICES.items():
            stack.enter_context(helpers.temp_spec(
                idx, kind="text", header=64, stride=32,
                count=TEXT_COUNT, version=2,
                pool_start=64 + 32 * TEXT_COUNT,
                language=lang, confidence="verified", source="tests"))
            payloads[idx] = helpers.text_payload(base[lang], count=TEXT_COUNT)
        cont = helpers.make_container(str(tmp_path / "copia"), payloads)
        antes = {idx: bytes(blob) for idx, blob in payloads.items()}
        yield cont, base, antes


def _guardar_toml(doc: dict, tmp_path: str, sufijo: str) -> str:
    carpeta = os.path.join(str(tmp_path), "mods", doc["name"] + "-" + sufijo)
    os.makedirs(carpeta, exist_ok=True)
    with open(os.path.join(carpeta, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    return carpeta


def _doc(cont, nombre: str, texto: dict) -> dict:
    doc = helpers.base_doc(cont, nombre)
    doc["text"] = [texto]
    return doc


def _payload(cont, idx: int) -> bytes:
    return helpers.read_payload(cont, idx)


def _slots(cont, idx: int, count: int) -> list[bytes]:
    spec = tables.con_conteo(tables.get(idx), count)
    return tables.parse_pool(spec, _payload(cont, idx))[0]


def test_caso_firmado_a1_mod_prueba_se_escribe_y_se_lee_de_vuelta(mundo, tmp_path):
    cont, base, antes = mundo
    # La cadena firmada se comprueba en el propio contenedor, no se supone.
    assert struct.unpack_from("<H", _payload(cont, TABLA_ITEMS),
                              NAMEINDEX_ABS)[0] == NAMEINDEX_FIRMADO
    doc = _doc(cont, "m4-a1-mod-prueba",
               {"id": ID_FIRMADO, "langs": ["es"],
                "singular": TEXTO_FIRMADO, "plural": TEXTO_FIRMADO})
    mod = load_mod(_guardar_toml(doc, tmp_path, "a1"))
    assert len(mod.high_texts) == 1 and not mod.texts
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert validate(mod, cont).ok

    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert [t["table"] for t in res["tables"]] == [INDICES["es"]]

    idx = INDICES["es"]
    ordinal = tables.slot_ordinal(tables.get(idx), ID_FIRMADO, 0)
    leidos = _slots(cont, idx, TEXT_COUNT)
    assert leidos[ordinal] == b"MOD-PRUEBA"
    assert leidos[ordinal + 2] == b"MOD-PRUEBA"
    # El intérprete de alto nivel escribe el primer grupo (+0/+2); el segundo
    # grupo (+3/+5) queda como estaba.
    for slot in (1, 3, 4, 5):
        assert leidos[ordinal + slot] == base["es"][ordinal + slot]
    assert helpers.u32(_payload(cont, idx), 0) == TEXT_COUNT
    # A1 y A2 se prueban por separado: este mod no toca la fila del hueco 0.
    assert _payload(cont, TABLA_ITEMS) == antes[TABLA_ITEMS]


def test_cli_apply_caso_firmado_termina_con_exit_cero(mundo, tmp_path):
    cont, _base, _antes = mundo
    carpeta = _guardar_toml(
        _doc(cont, "m4-a1-cli", {"id": ID_FIRMADO, "langs": ["es"],
                                 "singular": TEXTO_FIRMADO,
                                 "plural": TEXTO_FIRMADO}),
        tmp_path, "cli")
    args = argparse.Namespace(mod=carpeta, container=cont.dir, yes=True,
                              dry_run=False, no_backup=True, json=False)
    assert cli.cmd_mod_apply(args) == 0
    idx = INDICES["es"]
    ordinal = tables.slot_ordinal(tables.get(idx), ID_FIRMADO, 0)
    assert _slots(cont, idx, TEXT_COUNT)[ordinal] == b"MOD-PRUEBA"


def test_a2_nameindex_2281_a_2282_apunta_al_id_nuevo_de_m4(mundo, tmp_path):
    cont, _base, antes = mundo
    assert ID_NUEVO == ID_TRAS_A2 == NAMEINDEX_A2 + 3 == 2285
    doc = helpers.base_doc(cont, "m4-a2-nameindex")
    doc["edits"] = [{"table": TABLA_ITEMS, "row": FILA_HUECO_CERO,
                     "offset": OFFSET_NAMEINDEX, "type": "u16",
                     "expect": str(NAMEINDEX_FIRMADO),
                     "value": str(NAMEINDEX_A2),
                     "why": "unidad A2 firmada: objeto del hueco 0"}]
    mod = load_mod(helpers.write_mod(
        os.path.join(str(tmp_path), "mods", "m4-a2-nameindex"), doc))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert validate(mod, cont).ok
    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]

    assert struct.unpack_from("<H", _payload(cont, TABLA_ITEMS),
                              NAMEINDEX_ABS)[0] == NAMEINDEX_A2
    for idx in INDICES.values():
        assert _payload(cont, idx) == antes[idx]


def test_forma_explicita_no_se_rompe(mundo, tmp_path):
    cont, base, _antes = mundo
    idx = INDICES["es"]
    spec = tables.get(idx)
    ordinal = tables.slot_ordinal(spec, ID_FIRMADO, 0)
    sha = tables.block_sha256(spec, base["es"], ID_FIRMADO)
    doc = helpers.base_doc(cont, "m4-explicito")
    doc["text"] = [
        {"table": idx, "id": ID_FIRMADO, "slot": 0,
         "expect_sha256": sha, "value": "EXPLICITO-SHA", "why": "bloque"},
        {"table": idx, "id": ID_FIRMADO, "slot": 1,
         "expect": base["es"][ordinal + 1].decode("ascii"),
         "value": "EXPLICITO-TEXTO", "why": "slot suelto"},
    ]
    mod = load_mod(helpers.write_mod(
        os.path.join(str(tmp_path), "mods", "m4-explicito"), doc))
    assert len(mod.texts) == 2 and not mod.high_texts
    assert validate(mod, cont).ok
    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    leidos = _slots(cont, idx, TEXT_COUNT)
    assert leidos[ordinal] == b"EXPLICITO-SHA"
    assert leidos[ordinal + 1] == b"EXPLICITO-TEXTO"
    assert leidos[ordinal + 2] == base["es"][ordinal + 2]


def test_renombrar_en_es_deja_los_otros_ocho_idiomas_byte_a_byte(mundo, tmp_path):
    cont, _base, antes = mundo
    original = os.path.join(str(tmp_path), "original")
    os.makedirs(original, exist_ok=True)
    for name in (paths.BIN_NAME, paths.IDX_NAME):
        with open(os.path.join(cont.dir, name), "rb") as src, \
                open(os.path.join(original, name), "wb") as dst:
            dst.write(src.read())
    doc = _doc(cont, "m4-ocho-intactos",
               {"id": ID_FIRMADO, "langs": ["es"],
                "singular": TEXTO_FIRMADO, "plural": TEXTO_FIRMADO})
    mod = load_mod(_guardar_toml(doc, tmp_path, "ocho"))
    assert apply_mod(mod, cont.dir, write=True, keep_backup=False)["ok"]

    for lang, idx in INDICES.items():
        despues = _payload(cont, idx)
        if lang == "es":
            assert despues != antes[idx]
        else:
            assert despues == antes[idx]

    comp = compare_payloads(os.path.join(original, paths.IDX_NAME),
                            os.path.join(original, paths.BIN_NAME),
                            cont.idx, cont.bin)
    assert comp["errors"] == []
    assert comp["different"] == [INDICES["es"]]


def test_id_nuevo_tras_a2_sube_count_en_las_nueve_tablas(mundo, tmp_path):
    cont, base, antes = mundo
    doc = _doc(cont, "m4-id-nuevo",
               {"id": ID_NUEVO, "langs": ["es"],
                "singular": TEXTO_FIRMADO, "plural": TEXTO_FIRMADO})
    mod = load_mod(_guardar_toml(doc, tmp_path, "nuevo"))
    assert validate(mod, cont).ok
    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]

    primero = tables.SLOTS_PER_BLOCK * (ID_NUEVO - tables.TEXT_FIRST_ID)
    for lang, idx in INDICES.items():
        assert helpers.u32(_payload(cont, idx), 0) == TEXT_COUNT + 1
        leidos = _slots(cont, idx, TEXT_COUNT + 1)
        assert leidos[:TEXT_SLOTS] == base[lang]
        if lang == "es":
            assert leidos[primero] == b"MOD-PRUEBA"
            assert leidos[primero + 2] == b"MOD-PRUEBA"
        else:
            assert leidos[primero:primero + tables.SLOTS_PER_BLOCK] == \
                [b""] * tables.SLOTS_PER_BLOCK
        assert _payload(cont, idx) != antes[idx]


def test_id_con_hueco_se_rechaza_sin_escribir(mundo, tmp_path):
    cont, _base, antes = mundo
    doc = _doc(cont, "m4-hueco",
               {"id": ID_HUECO, "langs": ["es"],
                "singular": "NO-DEBE-ENTRAR", "plural": ""})
    mod = load_mod(_guardar_toml(doc, tmp_path, "hueco"))
    assert not validate(mod, cont).ok
    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert not res["ok"]
    assert any("siguiente libre" in i["message"] for i in res["issues"])
    for idx, blob in antes.items():
        assert _payload(cont, idx) == blob


def test_varias_declaraciones_y_varios_idiomas_en_un_mod(mundo, tmp_path):
    cont, base, _antes = mundo
    doc = helpers.base_doc(cont, "m4-varias")
    doc["text"] = [
        {"id": ID_FIRMADO, "langs": ["es", "en"],
         "singular": TEXTO_FIRMADO, "plural": TEXTO_FIRMADO},
        {"id": ID_NUEVO, "langs": ["fr"],
         "singular": "MOD-PRUEBA-FR", "plural": "MOD-PRUEBA-FR"},
    ]
    mod = load_mod(_guardar_toml(doc, tmp_path, "varias"))
    assert len(mod.high_texts) == 2
    assert validate(mod, cont).ok
    res = apply_mod(mod, cont.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]

    firma = tables.SLOTS_PER_BLOCK * (ID_FIRMADO - tables.TEXT_FIRST_ID)
    nuevo = tables.SLOTS_PER_BLOCK * (ID_NUEVO - tables.TEXT_FIRST_ID)
    for lang in LANGS:
        idx = INDICES[lang]
        leidos = _slots(cont, idx, TEXT_COUNT + 1)
        # El bloque firmado y el nuevo son los dos únicos que pueden cambiar.
        assert leidos[:firma] == base[lang][:firma]
        if lang in ("es", "en"):
            assert leidos[firma] == b"MOD-PRUEBA"
            assert leidos[firma + 2] == b"MOD-PRUEBA"
            assert leidos[nuevo:nuevo + tables.SLOTS_PER_BLOCK] == \
                [b""] * tables.SLOTS_PER_BLOCK
        elif lang == "fr":
            assert leidos[firma:firma + tables.SLOTS_PER_BLOCK] == \
                base[lang][firma:firma + tables.SLOTS_PER_BLOCK]
            assert leidos[nuevo] == b"MOD-PRUEBA-FR"
            assert leidos[nuevo + 2] == b"MOD-PRUEBA-FR"
        else:
            assert leidos[firma:firma + tables.SLOTS_PER_BLOCK] == \
                base[lang][firma:firma + tables.SLOTS_PER_BLOCK]
            assert leidos[nuevo:nuevo + tables.SLOTS_PER_BLOCK] == \
                [b""] * tables.SLOTS_PER_BLOCK
        assert helpers.u32(_payload(cont, idx), 0) == TEXT_COUNT + 1


def test_idioma_desconocido_y_forma_mixta_se_rechazan_en_el_parseo(mundo, tmp_path):
    cont, _base, _antes = mundo
    malo = load_mod(_guardar_toml(
        _doc(cont, "m4-malo", {"id": ID_FIRMADO, "langs": ["xx"],
                               "singular": "X", "plural": "Y"}),
        tmp_path, "malo"))
    assert any(i.code == "schema.text.langs" for i in malo.report.issues)

    mezcla = _doc(cont, "m4-mezcla",
                  {"id": ID_FIRMADO, "langs": ["es"],
                   "singular": "X", "plural": "Y"})
    mezcla["text"][0]["table"] = INDICES["es"]
    mezclado = load_mod(_guardar_toml(mezcla, tmp_path, "mezcla"))
    assert any(i.code == "schema.text.form" for i in mezclado.report.issues)
