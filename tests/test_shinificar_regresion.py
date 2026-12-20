# -*- coding: utf-8 -*-
"""Shinydex: receta declarativa por especie + motor de repintado, y regresion Gyarados.

Dos capas:

* **Sin dump** (datos sinteticos, sin ningun byte del juego): la receta
  `tools/modelos/recetas/gyarados.json` pasa la validacion de esquema; las reglas
  de color mapean por proyeccion total sobre rectas RGB (cabeza azul->blanco,
  cuerpo azul->crema con palidos, sombra solida blanca, icono por banda) y
  **se niegan** si dos regiones reclaman el mismo pixel.
* **Con dump** (`PKP_ROMFS=<romfs 3.0.0>`): el motor reproduce **byte a byte** el
  piloto Gyarados v3 de `t_130cbd5b` desde el JSON: los sha256 de los 7 g1t
  (5 DXT1 1024x1024 + 2 iconos BC7), los de los dos `.fdata` (719.767.549 B y
  142.246.378 B) y los conteos de pixeles repintados. Si falta `PKP_ROMFS`, faltan
  los backends (numpy/imagecodecs/etcpak) o la zlib no es 1.3.2, se salta con
  motivo en vez de mentir (misma regla que `run-tests.py`).

El caso real no vive en el repo: la receta son datos y el binario se genera en
`build/` a partir del dump.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tomllib
import zlib

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELOS = os.path.join(RAIZ, "tools", "modelos")
if not os.path.isfile(os.path.join(MODELOS, "shinificar.py")):
    pytest.skip(
        "tools/ no viaja en la release: el motor de repintado no esta en este arbol",
        allow_module_level=True,
    )
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)
if MODELOS not in sys.path:
    sys.path.insert(0, MODELOS)

import shinificar  # noqa: E402

RECETA = os.path.join(MODELOS, "recetas", "gyarados.json")
DUMP = os.environ.get("PKP_ROMFS", "")
ZLIB_DECLARADA = "1.3.2"


# --------------------------------------------------------------------------- receta
def test_receta_gyarados_es_valida_y_cubre_la_seleccion():
    rec = shinificar.cargar_receta(RECETA)
    assert rec["esquema"] == 1
    assert rec["id"] == "gyarados" and rec["forma"] == 121
    assert rec["cadena"]["paquete"] == "PM00130_GYARADOSU_00_00"
    assert rec["cadena"]["ktid"] == "0xefb6f7f0"
    assert rec["objetivo"]["tono"] == pytest.approx(357.24)
    assert rec["seleccion"] == {"formato": "dxt1", "ancho": 1024, "alto": 1024}
    # las 3 regiones cubren los 5 g1t de la seleccion, sin repetir
    roles = shinificar.roles_de_receta(rec)
    assert len(roles) == 5
    assert [r["nombre"] for r in rec["regiones"]] == ["cabeza", "cuerpo", "sombra"]
    assert rec["iconos"]["numeros"] == ["0130"]
    # la receta guarda el resultado medido: sin el, no hay regresion que firmar
    reg = rec["regresion"]
    assert len(reg["g1t"]) == 7
    assert set(reg["g1t"]) == {
        "0x68f55f96", "0x255da9c0", "0xb25fcecf", "0xfd33cf35", "0xb99c195f",
        "0x1969d79c", "0x41a54d0b",
    }
    assert len(reg["fdata_sha256"]) == 2
    assert set(reg["fdata_original_sha256"]) == set(reg["fdata_sha256"])
    for rel in reg["fdata_sha256"]:
        assert reg["fdata_original_sha256"][rel] != reg["fdata_sha256"][rel]


def test_receta_sin_regiones_se_rechaza(tmp_path):
    rec = json.loads(open(RECETA, "r", encoding="utf-8").read())
    rec["regiones"] = []
    mala = tmp_path / "mala.json"
    mala.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit):
        shinificar.cargar_receta(str(mala))


def test_receta_con_g1t_repetido_en_dos_regiones_se_rechaza(tmp_path):
    rec = json.loads(open(RECETA, "r", encoding="utf-8").read())
    rec["regiones"][0]["g1t"] = list(rec["regiones"][1]["g1t"])
    mala = tmp_path / "repetida.json"
    mala.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit):
        shinificar.cargar_receta(str(mala))


def test_receta_sin_fuente_del_shiny_se_rechaza(tmp_path):
    rec = json.loads(open(RECETA, "r", encoding="utf-8").read())
    rec["objetivo"].pop("fuente_shiny")
    mala = tmp_path / "sinfuente.json"
    mala.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(SystemExit):
        shinificar.cargar_receta(str(mala))


# --------------------------------------------------------------------------- reglas
def _px(*rgba):
    np = pytest.importorskip("numpy")
    return np.array([[list(p) for p in rgba]], dtype=np.uint8)


def _tono_de(pixel_rgba):
    np = pytest.importorskip("numpy")
    rgb = np.array([[pixel_rgba[:3]]], dtype=np.float32) / 255.0
    h, s, v = shinificar._hsv(rgb)
    return float(h[0, 0]), float(s[0, 0]), float(v[0, 0])


def test_proyeccion_cabeza_pinta_azul_a_rojo_y_blanco_a_blanco():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][0]["reglas"]          # cabeza: proyeccion azul->blanco a rojo->blanco
    azul = (52, 181, 233, 255)
    blanco = (214, 216, 214, 255)
    img = _px(azul, blanco)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["solapes"] == 0
    assert info["mascara"].tolist() == [[True, True]]
    # el azul llega al destino rojo de la receta conservando S y V del ancla
    h, s, v = _tono_de(nuevo[0, 0])
    assert h == pytest.approx(357.24, abs=1.5)
    assert 233 - 1 <= int(nuevo[0, 0][0]) and int(nuevo[0, 0][2]) <= 59
    assert s == pytest.approx(0.777, abs=0.03) and v == pytest.approx(0.914, abs=0.03)
    # el blanco de aleta pasa al blanco destino (252), no queda en 214 gris
    assert all(int(x) >= 250 for x in nuevo[0, 1, :3])
    # reserva: boca y lengua quedan intactas
    boca = (129, 50, 55, 255)
    lengua = (225, 123, 118, 255)
    nuevo2, info2 = shinificar.aplicar_reglas(_px(boca, lengua), reglas)
    assert info2["mascara"].tolist() == [[False, False]]
    assert nuevo2.tolist() == [[list(boca), list(lengua)]]


def test_mezcla_azul_blanco_se_recolorea_por_la_recta_y_no_por_el_tono():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][0]["reglas"]
    azul = (52, 181, 233, 255)
    blanco = (214, 216, 214, 255)
    medio = tuple(int(round((a + b) / 2)) for a, b in zip(azul[:3], blanco[:3])) + (255,)
    img = _px(medio)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["mascara"].tolist() == [[True]]
    # la mezcla se proyecta sobre la recta rojo<->blanco destino
    assert nuevo[0, 0].tolist() != list(medio)
    r, g, b = [int(x) for x in nuevo[0, 0, :3]]
    assert r > 200 and r >= g and r >= b, "la mezcla cae entre rojo y blanco"


def test_solido_neutraliza_el_mapa_de_sombra():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][2]["reglas"]          # sombra: mapa uniforme blanco
    sombra = (6, 103, 239, 255)
    rgba = _px(sombra, (10, 10, 10, 0))
    nuevo, info = shinificar.aplicar_reglas(rgba, reglas)
    assert info["mascara"].tolist() == [[True, False]]
    assert nuevo[0, 0].tolist() == [255, 255, 255, 255]
    assert nuevo[0, 1].tolist() == [10, 10, 10, 0], "el transparente no se toca"


def test_cuerpo_proyecta_mezclas_y_palidos_a_la_familia_roja():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][1]["reglas"]          # cuerpo: azul->crema a rojo->crema + palidos
    azul = (52, 181, 233, 255)
    crema = (228, 215, 126, 255)
    blanco = (214, 216, 214, 255)
    gris = (172, 194, 176, 255)
    img = _px(azul, crema, blanco, gris)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["mascara"].tolist() == [[True, True, True, True]]
    assert nuevo[0, 1].tolist() == list(crema), "la crema no se toca"
    for i in range(4):
        r, g, b = [int(x) for x in nuevo[0, i, :3]]
        assert r > b + 10, "ningun pixel del cuerpo queda frio/azulado"


def test_dos_regiones_que_reclaman_el_mismo_pixel_se_niegan():
    rec = shinificar.cargar_receta(RECETA)
    regla = next(r for r in rec["regiones"][1]["reglas"])   # cuerpo: azul<->crema
    doble = [dict(regla), dict(regla)]
    img = _px((52, 181, 233, 255))
    with pytest.raises(SystemExit, match="solapad"):
        shinificar.aplicar_reglas(img, doble)


def test_regla_de_icono_gira_solo_la_banda_con_saturacion_minima():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["iconos"]["reglas"]
    azul = (52, 181, 233, 255)
    gris = (120, 120, 120, 255)
    rgba = _px(azul, gris, (52, 181, 233, 0))
    nuevo, info = shinificar.aplicar_reglas(rgba, reglas)
    assert info["mascara"].tolist() == [[True, False, False]]
    h, _s, _v = _tono_de(nuevo[0, 0])
    h0, _, _ = _tono_de(azul)
    assert (h - h0) % 360 == pytest.approx(160.0, abs=1.5)
    assert nuevo[0, 1].tolist() == list(gris)
    assert nuevo[0, 2].tolist() == [52, 181, 233, 0]


# --------------------------------------------------------------------------- regresion
def _por_que_no_corre_la_regresion() -> str:
    if not DUMP or not os.path.isdir(DUMP):
        return "sin PKP_ROMFS (dump 3.0.0) para la regresion"
    faltan = [k for k, v in shinificar.textures.backend_status().items() if not v]
    if faltan:
        return "faltan backends de texturas: %s" % ", ".join(faltan)
    if zlib.ZLIB_RUNTIME_VERSION != ZLIB_DECLARADA:
        return "zlib %s != %s declarada: la identidad byte a byte no se firma" % (
            zlib.ZLIB_RUNTIME_VERSION, ZLIB_DECLARADA)
    return ""


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


@pytest.mark.skipif(not DUMP, reason="sin PKP_ROMFS (dump 3.0.0) para la regresion")
def test_dump_base_coincide_con_la_regresion_declarada():
    """El dump es la base de la receta: si cambio, la regresion no significa nada."""
    motivo = _por_que_no_corre_la_regresion()
    if motivo:
        pytest.skip(motivo)
    rec = shinificar.cargar_receta(RECETA)
    for rel, sha in rec["regresion"]["fdata_original_sha256"].items():
        ruta = os.path.join(DUMP, *rel.split("/"))
        assert os.path.isfile(ruta), "falta %s en el dump" % rel
        assert _sha256_file(ruta) == sha, "el dump no es la base de la receta (%s)" % rel
    r, cad = shinificar.resolver(DUMP, rec["forma"])
    shinificar.comprobar_cadena(r, cad, rec)
    grupos = shinificar.seleccionar(cad, rec["seleccion"])
    assert {("0x%08x" % g["g1t"]) for g in grupos} == {
        "0x68f55f96", "0x255da9c0", "0xb25fcecf", "0xfd33cf35", "0xb99c195f",
    }
    rel_mundo = rec.get("fdata_mundo", shinificar.REL_FDATA_MUNDO)
    src = os.path.join(DUMP, *rel_mundo.split("/"))
    for g in grupos:
        e = shinificar.fdata.find_entry(src, g["g1t"])
        datos = shinificar.fdata.read_entry_from(src, e)
        esperado = rec["regresion"]["g1t"]["0x%08x" % g["g1t"]]
        assert hashlib.sha256(datos).hexdigest() == esperado["sha256_antes"]
    iconos = shinificar.descubrir_iconos(DUMP, rec)
    assert [i["nombre"] for i in iconos] == [
        "icon_poke_0130_00_00_00", "icon_poke_uni_0130_00_00_00"]
    for it in iconos:
        p = os.path.join(DUMP, *it["fdata"].split("/"))
        e = shinificar.fdata.find_entry(p, it["g1t"])
        datos = shinificar.fdata.read_entry_from(p, e)
        esperado = rec["regresion"]["g1t"]["0x%08x" % it["g1t"]]
        assert hashlib.sha256(datos).hexdigest() == esperado["sha256_antes"]


@pytest.mark.skipif(not DUMP, reason="sin PKP_ROMFS (dump 3.0.0) para la regresion")
def test_regresion_gyarados_v3_byte_a_byte(tmp_path):
    """`shinificar construir --comprobar-regresion` reproduce el piloto v3 desde el JSON.

    Se exige identico el sha256 de cada g1t repintado (y el de antes), el de los
    dos `.fdata` y el conteo de pixeles repintados; la validacion en frio del mod
    escrito (cabeceras identicas al dump, bytes fuera de ranura iguales) corre
    dentro del propio comando y su resultado tiene que ser OK.
    """
    motivo = _por_que_no_corre_la_regresion()
    if motivo:
        pytest.skip(motivo)
    rec = shinificar.cargar_receta(RECETA)
    moddir = tmp_path / "mod"
    informe = tmp_path / "informe.json"
    try:
        rc = shinificar.main([
            "construir", "--romfs", DUMP, "--receta", RECETA,
            "--salida", str(moddir), "--informe", str(informe),
            "--comprobar-regresion",
        ])
        assert rc == 0, "construir devolvio %d" % rc
        datos = json.loads(informe.read_text(encoding="utf-8"))
        esperado = rec["regresion"]
        rel_mundo = rec.get("fdata_mundo", shinificar.REL_FDATA_MUNDO)
        assert datos["fdata"]["rel"] == rel_mundo
        assert datos["fdata"]["sha256"] == esperado["fdata_sha256"][rel_mundo]
        assert datos["fdata"]["size"] == 719767549
        assert len(datos["fdata_iconos"]) == 1
        b = datos["fdata_iconos"][0]
        assert b["sha256"] == esperado["fdata_sha256"][b["rel"]]
        assert b["size"] == 142246378
        g1t = list(datos["grupos"]) + list(datos["iconos"])
        assert len(g1t) == 7
        for g in g1t:
            k = "0x%08x" % g["g1t"]
            e = esperado["g1t"][k]
            assert g["g1t_sha256_antes"] == e["sha256_antes"], "%s: original" % k
            assert g["g1t_sha256_despues"] == e["sha256_despues"], "%s: repintado" % k
            assert g["repintados"] == e["repintados"], "%s: repintados" % k
        assert datos["validacion_construido"]["ok"] is True
        assert datos["validacion_construido"]["errores"] == []
        toml = tomllib.loads((moddir / "mod.toml").read_text(encoding="utf-8"))
        assert toml["id"] == rec["mod"]["id"]
        assert len(toml["romfs"]) == 2
    finally:
        shutil.rmtree(str(tmp_path), ignore_errors=True)
