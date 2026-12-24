# -*- coding: utf-8 -*-
"""Shinydex: receta declarativa por especie + motor de repintado, y regresion Gyarados.

Dos capas:

* **Sin dump** (datos sinteticos, sin ningun byte del juego): la receta
  `tools/modelos/recetas/gyarados.json` pasa la validacion de esquema; las reglas
  de color son la plantilla de serie (ronda 4, `t_38d2d865`): **color del normal
  -> color del shiny** sin piezas anatomicas (cabeza: azul claro/oscuro y
  blanco/gris -> rojo vivo (233,52,58), boca y lengua originales conservadas;
  cuerpo: azul -> rojo vivo, crema intacta, blancos -> blanco neutro; sombra
  solida blanca = identidad) y **se niegan** si dos reglas reclaman el mismo
  pixel sin declarar `pisa`.
* **Con dump** (`PKP_ROMFS=<romfs 3.0.0>`): el motor reproduce **byte a byte** el
  piloto Gyarados v7 (ronda 4) desde el JSON: los sha256 de los 5 g1t DXT1
  1024x1024 y el del `.fdata` de mundo (719.767.549 B), y los conteos de pixeles
  repintados. Los iconos (0x00011c54.fdata, G3 firmado) no entran en la receta.
  Si falta `PKP_ROMFS`, faltan los backends (numpy/imagecodecs/etcpak) o la zlib
  no es 1.3.2, se salta con motivo en vez de mentir (misma regla que `run-tests.py`).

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
import piezas  # noqa: E402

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
    # ronda 4: plantilla de serie por color; sin mapa anatomico y sin iconos
    # (los iconos son el G3 firmado de 0x00011c54.fdata y no se tocan)
    assert "piezas" not in rec
    assert "iconos" not in rec
    for region in rec["regiones"]:
        for regla in region["reglas"]:
            assert "piezas" not in regla and "resto" not in regla
    # la receta guarda el resultado medido: sin el, no hay regresion que firmar
    reg = rec["regresion"]
    assert len(reg["g1t"]) == 5
    assert set(reg["g1t"]) == {
        "0x68f55f96", "0x255da9c0", "0xb25fcecf", "0xfd33cf35", "0xb99c195f",
    }
    assert len(reg["fdata_sha256"]) == 1
    assert set(reg["fdata_original_sha256"]) == set(reg["fdata_sha256"])
    for rel in reg["fdata_sha256"]:
        assert reg["fdata_original_sha256"][rel] != reg["fdata_sha256"][rel]
    for h, g in reg["g1t"].items():
        assert g["sha256_antes"] != g["sha256_despues"], h
        assert g["repintados"] == 1048576, h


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


def test_cabeza_azul_y_blanco_a_rojo_del_cuerpo_y_boca_intacta():
    """Region cabeza (mat0): todo lo opaco que no es boca (azul claro, azul oscuro
    = corona/cuernos, blanco y gris = aletas de cabeza, dorsales y cola) al MISMO
    rojo del cuerpo; boca y lengua originales."""
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][0]["reglas"]          # cabeza: proyeccion + conservar
    azul = (52, 181, 233, 255)
    blanco = (214, 217, 214, 255)
    azul_osc = (25, 97, 148, 255)                  # corona/cresta del normal
    gris = (173, 174, 173, 255)
    boca = (129, 50, 55, 255)
    lengua = (225, 123, 118, 255)
    img = _px(azul, blanco, azul_osc, gris, boca, lengua)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["solapes"] == 0
    assert info["mascara"].tolist() == [[True, True, True, True, True, True]]
    rojo = [233, 52, 58]
    assert nuevo[0, 0].tolist()[:3] == rojo, "azul claro -> rojo vivo"
    assert nuevo[0, 1].tolist()[:3] == rojo, "blanco (aletas) -> mismo rojo"
    assert nuevo[0, 2].tolist()[:3] == rojo, "azul oscuro (corona) -> mismo rojo"
    assert nuevo[0, 3].tolist()[:3] == rojo, "gris (aletas) -> mismo rojo"
    # reserva: boca y lengua quedan intactas
    assert nuevo[0, 4].tolist() == list(boca)
    assert nuevo[0, 5].tolist() == list(lengua)


def test_todos_los_azules_y_blancos_de_cabeza_van_al_mismo_rojo_del_cuerpo():
    rec = shinificar.cargar_receta(RECETA)
    reglas_cab = rec["regiones"][0]["reglas"]
    reglas_cuer = rec["regiones"][1]["reglas"]
    azules = [(52, 181, 233), (25, 97, 148), (76, 144, 184), (8, 80, 155)]
    img = _px(*[a + (255,) for a in azules])
    cab, _ = shinificar.aplicar_reglas(img, reglas_cab)
    cuer, _ = shinificar.aplicar_reglas(img, reglas_cuer)
    rojos = {tuple(cab[0, i, :3].tolist()) for i in range(len(azules))}
    assert rojos == {(233, 52, 58)}, "todos los azules -> un solo rojo"
    for i in range(len(azules)):
        assert cab[0, i, :3].tolist() == cuer[0, i, :3].tolist(), (
            "cabeza y cuerpo usan el MISMO rojo")
    # v7: el blanco/gris del atlas de cabeza (aletas de cabeza, dorsales y cola)
    # tambien va al mismo rojo; antes (v6) se quedaba blanco y se leia gris
    claros = [(214, 217, 214), (173, 174, 173), (255, 253, 254), (190, 190, 190)]
    imgc = _px(*[a + (255,) for a in claros])
    cabc, _ = shinificar.aplicar_reglas(imgc, reglas_cab)
    assert {tuple(cabc[0, i, :3].tolist()) for i in range(len(claros))} == {(233, 52, 58)}


def test_proyeccion_cuantizada_manda_toda_la_mezcla_al_rojo():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][0]["reglas"]
    azul = (52, 181, 233)
    blanco = (214, 217, 214)
    cerca_azul = tuple(int(round(0.75 * a + 0.25 * b)) for a, b in zip(azul, blanco)) + (255,)
    cerca_blanco = tuple(int(round(0.25 * a + 0.75 * b)) for a, b in zip(azul, blanco)) + (255,)
    img = _px(cerca_azul, cerca_blanco)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["mascara"].tolist() == [[True, True]]
    # extremos del destino iguales: cualquier t (mezcla/antialias) cae en el rojo
    assert nuevo[0, 0].tolist()[:3] == [233, 52, 58]
    assert nuevo[0, 1].tolist()[:3] == [233, 52, 58]


def test_solido_neutraliza_el_mapa_de_sombra():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][2]["reglas"]          # sombra: mapa uniforme blanco
    sombra = (6, 103, 239, 255)
    rgba = _px(sombra, (10, 10, 10, 0))
    nuevo, info = shinificar.aplicar_reglas(rgba, reglas)
    assert info["mascara"].tolist() == [[True, False]]
    assert nuevo[0, 0].tolist() == [255, 255, 255, 255]
    assert nuevo[0, 1].tolist() == [10, 10, 10, 0], "el transparente no se toca"


def test_cuerpo_proyecta_azul_a_rojo_crema_intacta_y_blancos_neutros():
    rec = shinificar.cargar_receta(RECETA)
    reglas = rec["regiones"][1]["reglas"]          # cuerpo: azul<->crema + escala blancos
    azul = (52, 181, 233, 255)
    crema = (228, 215, 126, 255)
    blanco = (214, 216, 214, 255)
    gris = (172, 194, 176, 255)
    img = _px(azul, crema, blanco, gris)
    nuevo, info = shinificar.aplicar_reglas(img, reglas)
    assert info["mascara"].tolist() == [[True, True, True, True]]
    assert nuevo[0, 0].tolist()[:3] == [233, 52, 58], "azul -> rojo vivo"
    assert nuevo[0, 1].tolist() == list(crema), "la crema no se toca"
    # blancos y grises (poca saturacion) -> blanco neutro, no crema ni rosa
    assert nuevo[0, 2].tolist()[:3] == [252, 252, 252]
    assert nuevo[0, 3].tolist()[:3] == [252, 252, 252]
    for i in range(4):
        r, g, b = [int(x) for x in nuevo[0, i, :3]]
        assert r >= b, "ningun pixel del cuerpo queda frio/azulado"
    r, g, b = [int(x) for x in nuevo[0, 0, :3]]
    assert r > b + 10, "el azul del cuerpo va a rojo, no a blanco"


def test_dos_reglas_sin_pisa_que_reclaman_el_mismo_pixel_se_niegan():
    rec = shinificar.cargar_receta(RECETA)
    regla = dict(rec["regiones"][0]["reglas"][0])
    regla.pop("pisa", None)
    doble = [dict(regla), dict(regla)]
    img = _px((52, 181, 233, 255))
    with pytest.raises(SystemExit, match="solapad"):
        shinificar.aplicar_reglas(img, doble)


def test_dilatar_mascara_da_margen_uv():
    np = pytest.importorskip("numpy")
    m = np.zeros((7, 7), bool)
    m[3, 3] = True
    d = piezas.dilatar_mascara(m, 2)
    assert int(d.sum()) == 25, "dilatar 2 texeles en 8 vecinos = cuadrado 5x5"
    assert bool(d[1:6, 1:6].all()) and not bool(d[0, 0])


def test_gate_sin_clasificar_falla_si_queda_una_pieza_sin_regla():
    rec = shinificar.cargar_receta(RECETA)
    assert shinificar.umbrales(rec)["sin_clasificar_max"] == 0
    mip = {"w": 4, "h": 4, "alfa_transparentes_pintados": 0, "solapes": 0,
           "diff_fuera_visible_max": 0.0, "diff_medio_fuera": 0.0,
           "diff_fuera_bloques_max": 0, "alfa_fuera_bloques_max": 0,
           "familia_restante": 0, "verifica_residuo": False, "exige_color": True,
           "azules_restantes": 0, "palidos_frios_restantes": 0,
           "sin_clasificar": 17, "sin_clasificar_piezas": {"corona": 17},
           "repintados": 10}
    fallos = shinificar.comprobar_gates({"mips": [mip]}, rec, "0xtest")
    assert any("sin clasificar" in f and "corona=17" in f for f in fallos)


def test_regla_de_icono_gira_solo_la_banda_con_saturacion_minima():
    """Regla de iconos del metodo de serie (no va en la receta de la ronda 4:
    los iconos son el G3 firmado de 0x00011c54.fdata y no se tocan)."""
    reglas = [{"tipo": "giro_banda", "nombre": "icono", "hue_min": 170.0,
               "hue_max": 230.0, "shift": 160.0, "min_sat": 0.2}]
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


@pytest.mark.skipif(not DUMP, reason="sin PKP_ROMFS (dump 3.0.0) para la regresion")
def test_regresion_gyarados_v7_byte_a_byte(tmp_path):
    """`shinificar construir --comprobar-regresion` reproduce la ronda 4 (v7) desde el JSON.

    Se exige identico el sha256 de cada g1t repintado (y el de antes), el del
    `.fdata` de mundo y el conteo de pixeles repintados; la validacion en frio del
    mod escrito (cabeceras identicas al dump, bytes fuera de ranura iguales) corre
    dentro del propio comando y su resultado tiene que ser OK. Los iconos
    (0x00011c54.fdata, G3 firmado) quedan fuera: el mod solo trae 1 bundle.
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
        assert len(datos["fdata_iconos"]) == 0
        g1t = list(datos["grupos"])
        assert len(g1t) == 5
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
        assert len(toml["romfs"]) == 1
    finally:
        shutil.rmtree(str(tmp_path), ignore_errors=True)
