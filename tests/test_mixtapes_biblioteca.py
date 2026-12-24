"""Pruebas de la biblioteca GBSound: varios packs -> un .pkmod que convive.

Solo logica pura (sin dump, sin audio): composicion de proyectos, reparto y
choques. El banco con dump y Modtopia real vive en la tarjeta t_4f482591
(banco_varios_packs.py), no en la suite.
"""
from __future__ import annotations

import json
import os
import sys

import pytest

KIT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from tools.mixtapes import biblioteca as B  # noqa: E402


def _proy(mod_id="pack-a", nombre="Pack A", discos=None, retirar=None, autores=None):
    if discos is None:
        discos = [{"nombre": "Disco %s" % mod_id, "descripcion": "Desc del disco", "apariencia": 3674,
                   "versiones": [{"titulo": "Tema A1", "ruta": "C:/tmp/no-existe-a1.wav"}]}]
    return {
        "format": B.FORMAT_PROY,
        "romfs": "",
        "mod": {"id": mod_id, "name": nombre, "version": "0.1.0",
                "authors": autores if autores is not None else ["Edu"],
                "descripcion": ""},
        "discos": discos,
        "retirar": list(retirar or []),
    }


def test_componer_fusiona_discos_en_orden_y_reparte_indices():
    a = _proy("pack-a", "Pack A", discos=[
        {"nombre": "Disco A1", "descripcion": "d", "apariencia": 3674,
         "versiones": [{"titulo": "a1", "ruta": "x1.wav"},
                       {"titulo": "a2", "ruta": "x2.wav"}]}])
    b = _proy("pack-b", "Pack B", discos=[
        {"nombre": "Disco B1", "descripcion": "d", "apariencia": 3675,
         "versiones": [{"titulo": "b1", "ruta": "x3.wav"}]}], autores=["David"])
    fusion, reparto = B.componer([("Pack A [pack-a]", a), ("Pack B [pack-b]", b)])
    assert [d["nombre"] for d in fusion["discos"]] == ["Disco A1", "Disco B1"]
    assert fusion["mod"]["id"] == B.MOD_ID_DEF
    assert "biblioteca (2 packs)" in fusion["mod"]["name"]
    assert fusion["mod"]["authors"] == ["Edu", "David"]
    assert "Pack A" in fusion["mod"]["descripcion"] and "Pack B" in fusion["mod"]["descripcion"]
    assert reparto["discos_globales"] == 2
    assert reparto["canciones_totales"] == 3
    assert [p["discos"] for p in reparto["packs"]] == [[0], [1]]
    assert [p["canciones"] for p in reparto["packs"]] == [2, 1]
    assert reparto["packs"][0]["etiqueta"] == "Pack A [pack-a]"
    # el proyecto fusionado es un proyecto valido para el builder
    assert fusion["format"] == B.FORMAT_PROY


def test_componer_sin_tupla_usa_etiqueta_del_pack():
    fusion, reparto = B.componer([_proy("pack-a", "Pack A")])
    assert reparto["packs"][0]["etiqueta"] == "Pack A [pack-a]"
    assert fusion["mod"]["name"].endswith("(1 pack)")


def test_mod_personalizado_no_lo_pisa_la_biblioteca():
    a = _proy()
    fusion, _ = B.componer([a], mod={"id": "mi-biblioteca", "name": "Mi biblio",
                                     "version": "1.2.3", "authors": ["Edu", "Ana"],
                                     "descripcion": "hecha a mano"})
    assert fusion["mod"] == {"id": "mi-biblioteca", "name": "Mi biblio",
                             "version": "1.2.3", "authors": ["Edu", "Ana"],
                             "descripcion": "hecha a mano"}


def test_nombre_de_disco_repetido_entre_packs():
    a = _proy("pack-a", "Pack A")
    b = _proy("pack-b", "Pack B", discos=[
        {"nombre": "Disco pack-a", "descripcion": "d", "apariencia": 3674,
         "versiones": [{"titulo": "t", "ruta": "x.wav"}]}])
    with pytest.raises(B.BibliotecaError) as e:
        B.componer([("Pack A [pack-a]", a), ("Pack B [pack-b]", b)])
    assert "Disco pack-a" in str(e.value)
    assert "Pack A [pack-a]" in str(e.value) and "Pack B [pack-b]" in str(e.value)


def test_retirar_repetido_entre_packs():
    a = _proy("pack-a", "Pack A", retirar=[5])
    b = _proy("pack-b", "Pack B", retirar=[5])
    with pytest.raises(B.BibliotecaError) as e:
        B.componer([("Pack A [pack-a]", a), ("Pack B [pack-b]", b)])
    assert "5" in str(e.value)


def test_retirar_se_une_sin_repetir_dentro_del_mismo_pack():
    a = _proy("pack-a", "Pack A", retirar=[5, 5, 7])
    b = _proy("pack-b", "Pack B", retirar=[9])
    fusion, reparto = B.componer([a, b])
    assert fusion["retirar"] == [5, 7, 9]
    assert reparto["retirar"] == [5, 7, 9]


def test_pack_sin_discos_y_fichero_invalido(tmp_path):
    with pytest.raises(B.BibliotecaError):
        B.componer([{"format": B.FORMAT_PROY, "mod": {"id": "x"}, "discos": []}])
    malo = tmp_path / "malo.json"
    malo.write_text('{"format": "otra-cosa", "mod": {}, "discos": []}', encoding="utf-8")
    with pytest.raises(B.BibliotecaError):
        B.leer_pack(str(malo))
    roto = tmp_path / "roto.json"
    roto.write_text("{no es json", encoding="utf-8")
    with pytest.raises(B.BibliotecaError):
        B.leer_pack(str(roto))


def test_guardar_y_cargar_biblioteca(tmp_path):
    pa = tmp_path / "a.proyecto.json"
    pb = tmp_path / "b.proyecto.json"
    pa.write_text(json.dumps(_proy("pack-a", "Pack A")), encoding="utf-8")
    pb.write_text(json.dumps(_proy("pack-b", "Pack B", discos=[
        {"nombre": "Disco B1", "descripcion": "d", "apariencia": 3674,
         "versiones": [{"titulo": "b", "ruta": "b.wav"}]}])), encoding="utf-8")
    bib_path = tmp_path / "biblioteca.json"
    B.guardar_biblioteca(str(bib_path), [str(pa), str(pb)])
    bib, proyectos = B.cargar_biblioteca(str(bib_path))
    assert bib["format"] == B.FORMAT_BIB
    assert len(proyectos) == 2
    assert [p["mod"]["id"] for p in proyectos] == ["pack-a", "pack-b"]
    fusion, reparto = B.componer(proyectos, mod=bib.get("mod") or None)
    assert [d["nombre"] for d in fusion["discos"]] == ["Disco pack-a", "Disco B1"]
    assert reparto["discos_globales"] == 2


def _plan_disco(i, fila, ordinal, ni, cues, cids, banco, nombre="D"):
    return {"i": i, "nombre": nombre, "fila": fila, "ordinal": ordinal,
            "name_index": ni, "apariencia": 3674,
            "versiones": [{"n": j + 1, "titulo": "t%d" % (j + 1),
                           "cue_id": cids[j], "cue_rows": cues[j],
                           "banco_nombre": banco[j]}
                          for j in range(len(cids))]}


def test_asignacion_lee_el_reparto_y_es_disjunta():
    plan = [
        _plan_disco(0, 100, 10, 500, [{"A": 1, "B": 2, "C": 3}], [0xAA01], ["N0"]),
        _plan_disco(1, 101, 11, 501, [{"A": 4, "B": 5, "C": 6}], [0xAA02], ["N1"]),
    ]
    reparto = {"discos_globales": 2, "packs": [
        {"n": 1, "etiqueta": "Pack A [pack-a]", "mod_id": "pack-a", "version": "0.1.0",
         "discos": [0], "canciones": 1},
        {"n": 2, "etiqueta": "Pack B [pack-b]", "mod_id": "pack-b", "version": "0.1.0",
         "discos": [1], "canciones": 1}]}
    asig = B.asignacion(plan, reparto)
    assert asig["disjunto"] is True
    assert asig["packs"][0]["filas_1097"] == [100]
    assert asig["packs"][1]["ordinales_537"] == [11]
    assert asig["packs"][1]["cue_ids"] == [0xAA02]
    assert asig["packs"][0]["discos"][0]["nombre"] == "D"
    assert asig["packs"][1]["discos"][0]["pistas"][0]["cue_id"] == 0xAA02


def test_asignacion_detecta_choque_de_fila_entre_packs():
    plan = [
        _plan_disco(0, 100, 10, 500, [{"A": 1, "B": 2, "C": 3}], [0xAA01], ["N0"]),
        _plan_disco(1, 100, 11, 501, [{"A": 4, "B": 5, "C": 6}], [0xAA02], ["N1"]),
    ]
    reparto = {"discos_globales": 2, "packs": [
        {"n": 1, "etiqueta": "Pack A [pack-a]", "mod_id": "pack-a", "version": "0.1.0",
         "discos": [0], "canciones": 1},
        {"n": 2, "etiqueta": "Pack B [pack-b]", "mod_id": "pack-b", "version": "0.1.0",
         "discos": [1], "canciones": 1}]}
    with pytest.raises(B.BibliotecaError) as e:
        B.asignacion(plan, reparto)
    assert "choque de reparto en fila=100" in str(e.value)
    assert "Pack A [pack-a]" in str(e.value) and "Pack B [pack-b]" in str(e.value)


def test_asignacion_detecta_choque_de_cue_id():
    plan = [
        _plan_disco(0, 100, 10, 500, [{"A": 1, "B": 2, "C": 3}], [0xAA01], ["N0"]),
        _plan_disco(1, 101, 11, 501, [{"A": 4, "B": 5, "C": 6}], [0xAA01], ["N1"]),
    ]
    reparto = {"discos_globales": 2, "packs": [
        {"n": 1, "etiqueta": "A", "mod_id": "a", "version": "0.1.0", "discos": [0], "canciones": 1},
        {"n": 2, "etiqueta": "B", "mod_id": "b", "version": "0.1.0", "discos": [1], "canciones": 1}]}
    with pytest.raises(B.BibliotecaError) as e:
        B.asignacion(plan, reparto)
    assert "cue_id" in str(e.value)
