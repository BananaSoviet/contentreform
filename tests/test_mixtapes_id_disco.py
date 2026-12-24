"""Planta: el disco nuevo no puede salir con id, ordinal ni fila de #23 en 0.

En el guardado el id del objeto es `raw & 0x1FFF` y 0 = hueco vacío
(`pokopia/save/items.py`); en `#69` `item=0` es la casilla vacía. El builder
asigna al disco nuevo su fila de `#1097`, su ordinal de `#537` y sus filas de
`#23`: nunca usa la 0 (en `#537` el ordinal 0 es «sin disco» y en sus listas
A/B/C el 0 es «sin fila») y salta las celdas del disco H0 del banco único
firmado (`discos.BANCO_H0_*`).
"""
from __future__ import annotations

import json
import os

import pytest

from pokopia import discos, paths
from tools.mixtapes import construir as nucleo
from tools.mixtapes import inventario

#: Dump configurado (`PKP_ROMFS` o `./romfs`), como el resto de tests del kit:
#: nada de rutas absolutas en un fichero que viaja en la release.
ROMFS_300 = paths.configured_romfs()


@pytest.fixture(scope="module")
def inv_300():
    if not os.path.isfile(os.path.join(ROMFS_300, "LD_C0_R.BIN")):
        pytest.skip("sin dump 3.0.0 (exporta PKP_ROMFS)")
    return inventario.cargar(ROMFS_300)


def _version(cue_id=0xC0FFEE03, cr=(2, 4, 6)):
    return {"cue_id": cue_id, "cue_rows": {"A": cr[0], "B": cr[1], "C": cr[2]}}


def _plan(fila=1, ordinal=44, ni=252, versiones=None):
    return [{"i": 0, "nombre": "prueba", "fila": fila, "ordinal": ordinal,
             "name_index": ni, "text_id": ni + 3,
             "versiones": versiones if versiones is not None else [_version()]}]


def _prep(titulo, dur_s):
    return {"titulo": titulo, "dur_s": dur_s, "loop_s": 0, "bytes": 0,
            "sample_rate": 48000, "channels": 2, "num_samples": dur_s * 48000,
            "duration": float(dur_s), "wav": ""}


# ---------------------------------------------------------------- validación pura


def test_plan_valido_pasa():
    assert nucleo.validar_asignacion(_plan(fila=1, ordinal=44, ni=252)) is True


def test_fila_0_es_id_invalido():
    with pytest.raises(nucleo.BuilderError, match="id 0 es hueco vacío"):
        nucleo.validar_asignacion(_plan(fila=0))


def test_ordinal_0_es_sin_disco():
    with pytest.raises(nucleo.BuilderError, match="ordinal 0 de #537 es «sin disco»"):
        nucleo.validar_asignacion(_plan(ordinal=0))


def test_fila_23_0_es_sin_fila():
    with pytest.raises(nucleo.BuilderError, match="fila 0 de #23 es «sin fila»"):
        nucleo.validar_asignacion(_plan(versiones=[_version(cr=(0, 2, 4))]))


def test_fila_del_banco_unico_no_se_usa():
    with pytest.raises(nucleo.BuilderError, match="disco H0 del banco único firmado"):
        nucleo.validar_asignacion(_plan(fila=discos.BANCO_H0_FILA))


def test_ordinal_del_banco_unico_no_se_usa():
    with pytest.raises(nucleo.BuilderError, match="ordinal 75 de #537"):
        nucleo.validar_asignacion(_plan(ordinal=discos.BANCO_H0_ORDINAL))


def test_nameindex_del_banco_unico_no_se_usa():
    with pytest.raises(nucleo.BuilderError, match="nameIndex 158"):
        nucleo.validar_asignacion(_plan(ni=discos.BANCO_H0_NAME_INDEX))


def test_filas_23_del_banco_unico_no_se_usan():
    for fila in discos.BANCO_H0_CUE_ROWS:
        with pytest.raises(nucleo.BuilderError, match="disco H0 del banco único firmado"):
            nucleo.validar_asignacion(_plan(versiones=[_version(cr=(fila, 2, 4))]))


def test_cue_ids_del_banco_unico_no_se_usan():
    for cid in discos.BANCO_H0_CUE_IDS:
        with pytest.raises(nucleo.BuilderError, match="disco H0 del banco único firmado"):
            nucleo.validar_asignacion(_plan(versiones=[_version(cue_id=cid)]))


def test_celdas_repetidas_entre_discos_fallan():
    dos = _plan() + [_plan()[0] | {"i": 1, "nombre": "otro"}]
    with pytest.raises(nucleo.BuilderError, match="repetido en #1097"):
        nucleo.validar_asignacion(dos)


def test_filas_23_repetidas_entre_versiones_fallan():
    with pytest.raises(nucleo.BuilderError, match="filas de #23 repetidas"):
        nucleo.validar_asignacion(_plan(versiones=[_version(cr=(2, 4, 6)),
                                                   _version(cue_id=0xC0FFEE05, cr=(2, 8, 10))]))


def test_cue_id_repetido_falla():
    with pytest.raises(nucleo.BuilderError, match="cue_id repetidos"):
        nucleo.validar_asignacion(_plan(versiones=[_version(cr=(2, 4, 6)),
                                                   _version(cr=(8, 10, 12))]))


# ---------------------------------------------------------------- con el dump 3.0.0


def test_capacidad_no_cuenta_fila_0_ni_celdas_del_banco(inv_300):
    cap = inv_300.capacidad()
    assert 0 not in cap["primeras_filas_items"]
    assert discos.BANCO_H0_FILA not in cap["primeras_filas_items"]
    assert cap["primeras_filas_items"][:2] == [1, 2]
    assert 0 not in cap["primeros_ordinales"]
    assert cap["primeros_ordinales"][:2] == [44, 45]
    assert discos.BANCO_H0_ORDINAL not in cap["primeros_ordinales"]
    assert discos.BANCO_H0_NAME_INDEX not in cap["nameindex_libres_muestra"]
    assert 0 not in cap["primeras_filas_cues"]
    assert cap["primeras_filas_cues"][:2] == [2, 4]
    assert cap["filas_libres_cues"] == 555
    assert all(r not in cap["primeras_filas_cues"] for r in discos.BANCO_H0_CUE_ROWS)


def test_construir_asigna_fila_1_y_evita_el_banco_unico(inv_300, tmp_path):
    discos_ = [
        {"nombre": "Disco de prueba uno", "descripcion": "Prueba del id del disco uno",
         "apariencia": 3674,
         "versiones": [{"titulo": "Tema uno A", "ruta": "x1a.wav", "prep": _prep("Tema uno A", 3)},
                       {"titulo": "Tema uno B", "ruta": "x1b.wav", "prep": _prep("Tema uno B", 4)}]},
        {"nombre": "Disco de prueba dos", "descripcion": "Prueba del id del disco dos",
         "apariencia": 3675,
         "versiones": [{"titulo": "Tema dos A", "ruta": "x2a.wav", "prep": _prep("Tema dos A", 5)}]},
    ]
    pack = tmp_path / "pack"
    res = nucleo.construir(
        inv_300.romfs, discos_, str(pack), mod_id="prueba-id-disco",
        mod_name="Prueba id de disco", version="0.1.0", authors=("Edu",),
        descripcion="Prueba del id del disco", saltar_audio=True, log=lambda *_a: None)

    filas = [d["fila"] for d in res["discos"]]
    assert filas == [1, 2], "el primer id libre ≥ 1 es la fila 1; la fila 0 nunca"
    assert 0 not in filas
    assert discos.BANCO_H0_FILA not in filas
    assert [d["ordinal"] for d in res["discos"]] == [44, 45]
    assert all(d["ordinal"] >= 1 and d["ordinal"] != discos.BANCO_H0_ORDINAL for d in res["discos"])
    assert [d["name_index"] for d in res["discos"]] == [252, 284]
    for d in res["discos"]:
        assert d["name_index"] != discos.BANCO_H0_NAME_INDEX
        assert d["text_id"] == d["name_index"] + 3
        for v in d["versiones"]:
            assert v["cue_id"] not in discos.BANCO_H0_CUE_IDS
            assert all(v["cue_rows"][k] >= 1 for k in "ABC")
            assert all(v["cue_rows"][k] not in discos.BANCO_H0_CUE_ROWS for k in "ABC")
    assert len({v["cue_id"] for d in res["discos"] for v in d["versiones"]}) == 3

    toml = (pack / "mod.toml").read_text(encoding="utf-8")
    i = toml.index("table = 1097")
    bloque = toml[i:i + 900]
    assert "row = 1\n" in bloque
    assert "expect = \"000000000000000000000000000000000f2700000000000000000000000000000f2700000000000000000000000000000000000000000000\"" in bloque
    assert "=256*44+6" in bloque
    assert "=256*45+6" in toml
    assert "=256*0+6" not in toml
    datos = json.loads((pack / "construccion.json").read_text(encoding="utf-8"))
    assert [d["fila"] for d in datos["discos"]] == [1, 2]
    assert datos["discos"][0]["name_index"] not in (None, discos.BANCO_H0_NAME_INDEX)
