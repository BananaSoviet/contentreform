"""Paridad G · `[[include]]` declarativo.

Sigue la guía oficial de Content Patcher 2.9.0 (`action-include.md`): `FromFile`
relativo al manifiesto, `When`, `LogName`, `Update` y `LocalTokens` heredados por
los parches cargados. El fichero incluido contiene solo `Changes`, con fragmentos
del esquema del kit (sección -> lista de parches).

Los tests que necesitan el dump se saltan sin `PKP_ROMFS`; el dump es solo lectura.
"""
from __future__ import annotations

import json
import os
import shutil
import zipfile

import pytest

from pokopia import bases, paths
from pokopia.container import compare_payloads, read_container, unpack_entry
from pokopia.mod import ModError, apply_mod, load_mod
from pokopia.mod.errors import ModError as _ModError
from pokopia.mod.overlay import Origen, empaquetar

assert ModError is _ModError

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUMP = os.environ.get("PKP_ROMFS")
_B = bases.current()
ITEM = _B.item_table
COUNT = _B.item_count
STRIDE = _B.item_stride
BUILD = "3.0.0" if _B.name == "3.0.0" else "2.0.1"
MD5S = ('container_md5 = { "LI_C0_R.IDX" = "%s", '
        '"LD_C0_R.BIN" = "%s" }' % (_B.idx_md5, _B.bin_md5))
CELDA = {
    "table": ITEM, "row": 1324, "offset": 34, "type": "u16",
    "expect": "2278", "value": "{{NuevoValor}}",
    "why": "G: celda medida de la tabla de items, fila 1324 +34",
}


def _manifiesto(from_file="parches/objeto.json", when='{ filas983 = ["%d"] }' % COUNT,
                logname="include-G", update='"OnDayStart, OnLocationChange"',
                locales='{ NuevoValor = "2279" }'):
    return "\n".join((
        'id = "crf-paridad-g"',
        'version = "1.0.0"',
        'name = "crf-paridad-g"',
        'authors = ["ContentReForm"]',
        'game = ["%s"]' % BUILD,
        'mod_format = 1',
        'title = "pokopia"',
        MD5S,
        'data = "payload"',
        '',
        '[[include]]',
        'FromFile = "%s"' % from_file,
        'When = %s' % when,
        'LogName = "%s"' % logname,
        'Update = %s' % update,
        'LocalTokens = %s' % locales,
        '',
        '[[tokens]]',
        'name = "filas983"',
        'table = %d' % ITEM,
        'row = 0',
        'offset = 0',
        'type = "u32"',
        'why = "count de la tabla de items medido en +0"',
        '',
        '[[romfs]]',
        'path = "contentreform/paridad-g.txt"',
        'file = "payload/contentreform/paridad-g.txt"',
        'why = "Marcador propio; hace empaquetable el .pkmod sin bytes del juego."',
        '',
    ))


def _pack(tmp_path, *, changes=None, manifiesto=None, ficheros=None):
    """Carpeta de mod con un include y su fichero de parches."""
    raiz = os.path.join(str(tmp_path), "pack")
    os.makedirs(os.path.join(raiz, "parches"), exist_ok=True)
    os.makedirs(os.path.join(raiz, "payload", "contentreform"), exist_ok=True)
    with open(os.path.join(raiz, "mod.toml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(manifiesto if manifiesto is not None else _manifiesto())
    with open(os.path.join(raiz, "parches", "objeto.json"), "w",
              encoding="utf-8", newline="\n") as fh:
        json.dump({"Changes": changes if changes is not None
                   else [{"edits": [dict(CELDA)]}]}, fh, ensure_ascii=False)
    with open(os.path.join(raiz, "payload", "contentreform", "paridad-g.txt"), "w",
              encoding="utf-8", newline="\n") as fh:
        fh.write("marcador propio\n")
    for rel, contenido in (ficheros or {}).items():
        destino = os.path.join(raiz, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with open(destino, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(contenido)
    return raiz


def _copia(tmp_path):
    if not DUMP:
        pytest.skip("falta PKP_ROMFS")
    origen = paths.resolve_container(DUMP)
    destino = os.path.join(str(tmp_path), "copia")
    os.makedirs(destino, exist_ok=True)
    for nombre in (paths.IDX_NAME, paths.BIN_NAME):
        shutil.copy2(os.path.join(origen.dir, nombre),
                     os.path.join(destino, nombre))
    return origen, paths.resolve_container(destino)


def test_include_se_expande_y_registra_los_campos(tmp_path):
    mod = load_mod(_pack(tmp_path))
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert len(mod.includes) == 1
    inc = mod.includes[0]
    assert inc.from_file == "parches/objeto.json"
    assert inc.files == ["parches/objeto.json"]
    assert inc.log_name == "include-G"
    assert inc.update == ["OnDayStart", "OnLocationChange"]
    assert inc.local_tokens == {"NuevoValor": "2279"}
    assert inc.when == {"filas983": [str(COUNT)]}
    # `LocalTokens` se sustituye en los parches incluidos; `When` del include
    # se hereda (AND) por la edición que viene del fichero.
    assert len(mod.edits) == 1
    assert mod.edits[0].value == "2279"
    assert mod.edits[0].when == {"filas983": [str(COUNT)]}


def test_pack_lleva_el_json_incluido_y_carga_desde_paquete(tmp_path):
    raiz = _pack(tmp_path)
    salida = os.path.join(str(tmp_path), "dist")
    res = empaquetar(raiz, salida=salida, img=None)
    with zipfile.ZipFile(res["package"]) as zf:
        assert "parches/objeto.json" in zf.namelist()
    mod = Origen(res["package"]).leer_manifest()
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert len(mod.includes) == 1
    assert mod.edits[0].value == "2279"
    assert mod.edits[0].when == {"filas983": [str(COUNT)]}


def test_include_anidado_hereda_local_tokens(tmp_path):
    raiz = _pack(
        tmp_path,
        manifiesto=_manifiesto(from_file="parches/hijos/padre.json",
                               locales='{ NuevoValor = "2279", Hijo = "parches/hijos/nieto.json" }'),
        ficheros={
            "parches/hijos/padre.json": json.dumps({"Changes": [
                {"include": [{"FromFile": "{{Hijo}}"}]}]}),
            "parches/hijos/nieto.json": json.dumps({"Changes": [
                {"edits": [dict(CELDA)]}]}),
        })
    mod = load_mod(raiz)
    assert mod.report.ok, [i.as_dict() for i in mod.report.issues]
    assert len(mod.includes) == 2
    assert [i.files for i in mod.includes] == [
        ["parches/hijos/padre.json"], ["parches/hijos/nieto.json"]]
    assert mod.edits[0].value == "2279"
    assert mod.edits[0].when == {"filas983": [str(COUNT)]}


def test_ciclo_de_includes_se_rechaza(tmp_path):
    raiz = _pack(tmp_path, manifiesto=_manifiesto(from_file="parches/a.json"))
    with open(os.path.join(raiz, "parches", "a.json"), "w", encoding="utf-8") as fh:
        json.dump({"Changes": [{"include": [{"FromFile": "parches/b.json"}]}]}, fh)
    with open(os.path.join(raiz, "parches", "b.json"), "w", encoding="utf-8") as fh:
        json.dump({"Changes": [{"include": [{"FromFile": "parches/a.json"}]}]}, fh)
    with pytest.raises(ModError) as exc:
        load_mod(raiz)
    assert exc.value.code == "include.cycle"


def test_include_no_puede_salir_de_la_carpeta_del_pack(tmp_path):
    raiz = _pack(tmp_path, manifiesto=_manifiesto(from_file="../fuera.json"))
    with pytest.raises(ModError) as exc:
        load_mod(raiz)
    assert exc.value.code == "include.path"


def test_el_fichero_incluido_solo_acepta_changes(tmp_path):
    raiz = _pack(tmp_path)
    with open(os.path.join(raiz, "parches", "objeto.json"), "w", encoding="utf-8") as fh:
        json.dump({"ConfigSchema": {}}, fh)
    with pytest.raises(ModError) as exc:
        load_mod(raiz)
    assert exc.value.code == "include.changes"


@pytest.mark.skipif(not DUMP, reason="falta PKP_ROMFS")
def test_include_aplicado_a_copia_cambia_solo_la_celda_incluida(tmp_path):
    origen, copia = _copia(tmp_path)
    antes = paths.container_md5(origen)
    res = apply_mod(load_mod(_pack(tmp_path)), copia.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    cmp = compare_payloads(origen.idx, origen.bin, copia.idx, copia.bin)
    assert cmp["different"] == [ITEM], cmp
    assert cmp["different_count"] == 1
    e0, b0 = read_container(origen.idx, origen.bin)
    e1, b1 = read_container(copia.idx, copia.bin)
    at = 64 + 1324 * STRIDE + 34  # cabecera (64 B) + fila + offset
    assert int.from_bytes(unpack_entry(b0, e0[ITEM], ITEM)[at:at + 2], "little") == 2278
    assert int.from_bytes(unpack_entry(b1, e1[ITEM], ITEM)[at:at + 2], "little") == 2279
    assert paths.container_md5(origen) == antes, "el dump se ha tocado"


@pytest.mark.skipif(not DUMP, reason="falta PKP_ROMFS")
def test_when_falso_en_include_no_aplica_nada(tmp_path):
    origen, copia = _copia(tmp_path)
    raiz = _pack(tmp_path, manifiesto=_manifiesto(when='{ filas983 = ["9999"] }'))
    res = apply_mod(load_mod(raiz), copia.dir, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    assert any("edits[0]" in s for s in res["when"]["skipped"]), res["when"]
    cmp = compare_payloads(origen.idx, origen.bin, copia.idx, copia.bin)
    assert cmp["different"] == [], cmp
