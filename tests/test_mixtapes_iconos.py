"""Pruebas con los dumps reales: apariencias y miniaturas de ambas bases (2.0.1a y 3.0.0).

Se saltan solas si el dump no está en esta máquina (rutas de las copias de lectura).
"""
from __future__ import annotations

import os

import pytest

from tools.mixtapes import construir as nucleo
from tools.mixtapes import iconos, inventario

ROMFS_300 = r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROMFS_201A = r"C:/Games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"

pytestmark = pytest.mark.skipif(
    not (os.path.isfile(os.path.join(ROMFS_300, "LD_C0_R.BIN"))
         or os.path.isfile(os.path.join(ROMFS_201A, "LD_C0_R.BIN"))),
    reason="sin dump de Pokopia en esta máquina")


@pytest.fixture(scope="module")
def inv_300():
    if not os.path.isfile(os.path.join(ROMFS_300, "LD_C0_R.BIN")):
        pytest.skip("sin dump 3.0.0")
    return inventario.cargar(ROMFS_300)


@pytest.fixture(scope="module")
def inv_201a():
    if not os.path.isfile(os.path.join(ROMFS_201A, "LD_C0_R.BIN")):
        pytest.skip("sin dump 2.0.1a")
    return inventario.cargar(ROMFS_201A)


def _no_vacia(im):
    from PIL import Image  # noqa: PLC0415
    assert isinstance(im, Image.Image)
    assert im.mode == "RGBA"
    colores = im.getcolors(maxcolors=1 << 20) or []
    return len(colores) > 8


@pytest.mark.parametrize("base,romfs,n_discos", [
    ("3.0.0", ROMFS_300, 58),
    ("2.0.1a", ROMFS_201A, 53),
])
def test_inventario_de_las_dos_bases(base, romfs, n_discos, request):
    if not os.path.isfile(os.path.join(romfs, "LD_C0_R.BIN")):
        pytest.skip("sin dump %s" % base)
    inv = request.getfixturevalue("inv_300" if base == "3.0.0" else "inv_201a")
    assert inv.base_name == base
    assert len(inv.discos) == n_discos
    usadas = inv.apariencias_usadas()
    propias = inv.apariencias_propias()
    # [P] t_db6b111a: las 11 apariencias que usan los discos del juego son
    # cabezas con fila en #1097/#537/#23 y nombre ♪ (3.0.0: 3674..3683, 3748).
    assert len(usadas) == 11
    assert {a.head_row for a in usadas} == set(range(3674, 3684)) | {3748}
    # 3694 (tienda con rayo) y 3700 (cloche) existen en el dump pero NO son
    # discos: fuera del catálogo. 3700 ni siquiera es cabeza anónima (ni=2831);
    # 3694 sí pasa el filtro de fila y lo para el icono (silueta no redonda).
    assert 3694 in inv.cd_visual and 3695 in inv.cd_visual
    assert 3700 not in inv.cd_visual
    assert {3694, 3700, 3695}.isdisjoint({a.head_row for a in usadas})
    assert {3694, 3700, 3695}.isdisjoint({a.head_row for a in propias})
    if iconos.backend_disponible():
        assert {a.head_row for a in propias} == set(range(3684, 3694))
    else:
        assert propias == []  # sin decodificador no se ofrece icono sin verificar
    assert {a.head_row for a in usadas}.isdisjoint({a.head_row for a in propias})
    cap = inv.capacidad()
    assert cap["base"] == base
    assert cap["filas_libres_cues"] > 0


@pytest.mark.skipif(not iconos.backend_disponible(),
                    reason="sin numpy/imagecodecs en este Python (el programa empaquetado los lleva dentro)")
@pytest.mark.parametrize("base", ["3.0.0", "2.0.1a"])
def test_miniaturas_reales_de_las_apariencias(base, request):
    if not os.path.isfile(os.path.join(
            ROMFS_300 if base == "3.0.0" else ROMFS_201A, "LD_C0_R.BIN")):
        pytest.skip("sin dump %s" % base)
    inv = request.getfixturevalue("inv_300" if base == "3.0.0" else "inv_201a")
    usadas = inv.apariencias_usadas()
    propias = inv.apariencias_propias()
    for a in usadas + propias:
        im = iconos.miniatura(inv.romfs, a.sprite_info, 96)
        assert im is not None, a.head_row
        assert im.size == (96, 96)
        assert _no_vacia(im), a.head_row
    # cada apariencia tiene un dibujo distinto de las demás
    firmas = set()
    for a in usadas + propias:
        b = iconos.miniatura(inv.romfs, a.sprite_info, 64).tobytes()
        firmas.add(hash(b))
    assert len(firmas) == len(usadas) + len(propias)


def test_construir_rechaza_2_0_1a_con_mensaje_claro(inv_201a, tmp_path):
    with pytest.raises(nucleo.BuilderError) as exc:
        nucleo.construir(inv_201a.romfs, [{"nombre": "x", "descripcion": "y",
                                           "apariencia": 3674, "versiones": []}],
                         str(tmp_path))
    assert "3.0.0" in str(exc.value)


@pytest.mark.skipif(not iconos.backend_disponible(),
                    reason="sin numpy/imagecodecs en este Python (el programa empaquetado los lleva dentro)")
def test_icono_de_disco_medido(inv_300):
    """Criterio medido del icono: los 21 discos lo cumplen y 3694/3700 no."""
    discos = inv_300.apariencias_usadas() + inv_300.apariencias_propias()
    assert len(discos) == 21
    for a in discos:
        m = iconos.medida_icono(inv_300.romfs, a.sprite_info)
        assert m is not None, a.head_row
        assert iconos.es_icono_de_disco(inv_300.romfs, a.sprite_info), (a.head_row, m)
        assert 0.90 <= m["aspecto"] <= 1.10 and m["en_circulo"] >= 0.90, (a.head_row, m)
    fuera = inventario._mapa_sprites(inv_300.romfs, {"item_3694", "item_3700"})
    for head in (3694, 3700):
        si = fuera.get("item_%04d" % head)
        assert si is not None, head
        m = iconos.medida_icono(inv_300.romfs, si)
        assert m is not None and not iconos.es_icono_de_disco(inv_300.romfs, si), (head, m)


@pytest.mark.parametrize("head", [3694, 3700, 3695])
def test_construir_rechaza_apariencia_que_no_es_disco(inv_300, tmp_path, head):
    with pytest.raises(nucleo.BuilderError) as exc:
        nucleo.construir(inv_300.romfs, [{"nombre": "x", "descripcion": "y",
                                          "apariencia": head, "versiones": []}],
                         str(tmp_path))
    assert "apariencia" in str(exc.value)
