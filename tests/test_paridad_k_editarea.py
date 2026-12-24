"""Lote K — EditImage/EditMap declarativos (Content Patcher 2.9.0).

Todo sintetico: un `.g1t` rgba8 construido aqui, una entrada de variaciones con la
geometria declarada y un PNG propio. No se lee el dump para construirlos; la
copia real del contenedor se usa solo si el test de integracion corre.
"""
from __future__ import annotations

import os
import shutil
import struct
import zipfile

import pytest

#: El intérprete fijado del repo no trae numpy/PIL; el venv de Hermes sí.
#: Si faltan, estos seis tests se saltan en vez de romper la suite unificada.
np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")

from pokopia import bases, g1t, paths, tables, textures
from pokopia.container import compare_payloads, read_container, unpack_entry, verify
from pokopia.mod import toml_manifest
from pokopia.mod.apply import apply_mod
from pokopia.mod.overlay import Origen, empaquetar
from tests import helpers

#: Tabla de variaciones de la base activa (2.0.1a: #41; 3.0.0: #45).
VARIACIONES = bases.current().variations_table


def _cuerpo(mip_sys: int, fmt: int, dxdy: int, pixeles: bytes) -> bytes:
    return bytes((mip_sys, fmt, dxdy)) + b"\x00" * 5 + pixeles


def _g1t(width: int, height: int, fmt: int, pixeles: bytes) -> bytes:
    cuerpo = _cuerpo(0x10, fmt, ((height.bit_length() - 1) << 4)
                     | (width.bit_length() - 1), pixeles)
    tabla = struct.pack("<I", 4)  # offset relativo a header_size, como en el dump
    total = 0x1C + 4 + len(cuerpo)
    cabecera = b"GT1G" + b"0600" + struct.pack("<5I", total, 0x1C, 1, 0x18, 0)
    return cabecera + tabla + cuerpo


def _base_rgba():
    img = np.zeros((4, 4, 4), dtype=np.uint8)
    img[..., :3] = (200, 100, 50)
    img[..., 3] = 255
    return img


def _g1t_base():
    fmt = g1t.format_of(0x01)
    return _g1t(4, 4, 0x01,
                textures.encode_rgba(_base_rgba(), 4, 4, fmt))


def _png(rgba) -> bytes:
    buf = __import__("io").BytesIO()
    Image.fromarray(rgba, "RGBA").save(buf, format="PNG")
    return buf.getvalue()


def _estructuras41() -> bytes:
    spec = tables.get(VARIACIONES)
    assert spec is not None and spec.kind == "records"
    buf = bytearray(spec.records_end)
    struct.pack_into("<II", buf, 0, spec.count, 3)
    struct.pack_into("<H", buf, spec.row_offset(2) + 4, 100)
    return bytes(buf)


def _modo(container: paths.Container, *, area_mapa: bool = False) -> dict:
    doc = helpers.base_doc(container, name="paridad-k")
    img = np.zeros((2, 2, 4), dtype=np.uint8)
    img[..., :3] = (10, 20, 30)
    img[0, 0, 3] = 0
    img[1, 1, 3] = 128
    doc["edit_image"] = [{
        "target": 7, "texture": 0, "from_file": "assets/parche.png",
        "from_area": {"x": 0, "y": 0, "width": 2, "height": 2},
        "to_area": {"X": 2, "Y": 2, "Width": 2, "Height": 2},
        "patch_mode": "Overlay", "why": "area declarativa sobre g1t propio",
    }]
    mapa: dict = {
        "target": VARIACIONES, "why": "propiedad medida de la tabla de variaciones",
        "properties": [{"row": 2, "offset": 4, "type": "u16",
                        "expect": "100", "value": "1768",
                        "why": "mismo campo que el lote D"}],
    }
    if area_mapa:
        mapa["from_area"] = {"x": 0, "y": 0, "width": 1, "height": 1}
        mapa["to_area"] = {"x": 1, "y": 1, "width": 1, "height": 1}
        mapa["patch_mode"] = "ReplaceByLayer"
    doc["edit_map"] = [mapa]
    return doc


def _carpeta_mod(tmp_path, container, *, area_mapa: bool = False) -> str:
    root = os.path.join(str(tmp_path), "mod")
    os.makedirs(os.path.join(root, "assets"), exist_ok=True)
    rgba = np.zeros((2, 2, 4), dtype=np.uint8)
    rgba[..., :3] = (10, 20, 30)
    rgba[0, 0, 3] = 0
    rgba[1, 1, 3] = 128
    with open(os.path.join(root, "assets", "parche.png"), "wb") as fh:
        fh.write(_png(rgba))
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(toml_manifest.dumps(_modo(container, area_mapa=area_mapa)))
    return root


# ---------------------------------------------------------------------------
# Rojo 1: composicion por area y modo (semantica de la guia oficial)
# ---------------------------------------------------------------------------

def test_composite_rgba_aplica_replace_overlay_y_mask():
    from pokopia.mod.area_edit import Area, composite_rgba

    base = _base_rgba()
    src = np.zeros((2, 2, 4), dtype=np.uint8)
    src[..., :3] = (10, 20, 30)
    src[0, 0, 3] = 0
    src[1, 1, 3] = 128
    frm, to = Area(0, 0, 2, 2), Area(1, 1, 2, 2)

    rep = composite_rgba(base, src, frm, to, "Replace")
    assert tuple(rep[1, 1]) == (10, 20, 30, 0)
    assert tuple(rep[2, 2]) == (10, 20, 30, 128)
    assert tuple(rep[0, 0]) == tuple(base[0, 0])

    over = composite_rgba(base, src, frm, to, "Overlay")
    assert tuple(over[1, 1]) == tuple(base[1, 1])       # alpha 0 no tapa
    assert tuple(over[2, 2]) == (105, 60, 40, 255)     # mezcla 128/255

    mask = composite_rgba(base, src, frm, to, "Mask")
    assert mask[1, 1, 3] == 255                        # alpha 0 no resta
    assert mask[2, 2, 3] == 127                        # 255 - 128
    assert np.array_equal(mask[..., :3], base[..., :3])


def test_composite_rechaza_area_fuera_y_modo_desconocido():
    from pokopia.mod.area_edit import Area, composite_rgba

    with pytest.raises(ValueError, match="fuera"):
        composite_rgba(_base_rgba(), np.zeros((2, 2, 4), np.uint8),
                       Area(3, 0, 2, 2), Area(0, 0, 2, 2), "Replace")
    with pytest.raises(ValueError, match="PatchMode"):
        composite_rgba(_base_rgba(), np.zeros((2, 2, 4), np.uint8),
                       Area(0, 0, 2, 2), Area(0, 0, 2, 2), "Raro")


# ---------------------------------------------------------------------------
# Rojo 2: el manifiesto lleva areas, modos y propiedades de mapa
# ---------------------------------------------------------------------------

def test_manifiesto_parsea_edit_image_y_edit_map(tmp_path):
    container = helpers.make_container(os.path.join(str(tmp_path), "cont"),
                                       {7: _g1t(4, 4, 0x01, bytes(4 * 4 * 4)),
                                        VARIACIONES: _estructuras41()})
    root = _carpeta_mod(tmp_path, container)
    from pokopia.mod.manifest import load_mod

    mod = load_mod(os.path.join(root, "mod.toml"))
    assert mod.report.ok, [str(i) for i in mod.report.errors]
    img = mod.images[0]
    assert (img.target, img.texture) == (7, 0)
    assert (img.from_area.x, img.from_area.width) == (0, 2)
    assert (img.to_area.x, img.to_area.y, img.to_area.width) == (2, 2, 2)
    assert img.patch_mode == "Overlay"
    prop = mod.maps[0].properties[0]
    assert (prop.row, prop.offset, prop.type, prop.value) == (2, 4, "u16", "1768")


def test_edit_map_sin_geometria_rechaza_areas(tmp_path):
    container = helpers.make_container(os.path.join(str(tmp_path), "cont"),
                                       {7: _g1t(4, 4, 0x01, bytes(4 * 4 * 4)),
                                        VARIACIONES: _estructuras41()})
    root = _carpeta_mod(tmp_path, container, area_mapa=True)
    from pokopia.mod.manifest import load_mod

    mod = load_mod(os.path.join(root, "mod.toml"))
    assert any("geometria de mapa" in str(i) for i in mod.report.errors)


# ---------------------------------------------------------------------------
# Rojo 3: pack declarativo aplicado a copia, con diff y BC6H documentado
# ---------------------------------------------------------------------------

def test_pack_declarativo_se_aplica_a_copia_con_diff(tmp_path):
    original = helpers.make_container(os.path.join(str(tmp_path), "original"),
                                      {7: _g1t_base(),
                                       VARIACIONES: _estructuras41()})
    root = _carpeta_mod(tmp_path, original)
    paquete = empaquetar(root, salida=os.path.join(str(tmp_path), "paquete"))
    with zipfile.ZipFile(paquete["package"]) as zf:
        assert "assets/parche.png" in zf.namelist()
    origen = Origen(paquete["package"])
    mod = origen.leer_manifest()
    assert mod.report.ok, [str(i) for i in mod.report.errors]

    copia = os.path.join(str(tmp_path), "copia")
    shutil.copytree(original.dir, copia)
    antes = paths.container_md5(original)
    resultado = apply_mod(mod, copia, write=True)
    assert resultado["ok"], resultado["issues"]
    assert resultado["written"] is True
    cmp = compare_payloads(original.idx, original.bin,
                           os.path.join(copia, paths.IDX_NAME),
                           os.path.join(copia, paths.BIN_NAME))
    assert cmp["different"] == [7, VARIACIONES] and cmp["different_count"] == 2
    assert verify(os.path.join(copia, paths.IDX_NAME),
                  os.path.join(copia, paths.BIN_NAME), verbose=False)["problems"] == []
    assert paths.container_md5(original) == antes

    entries, data = read_container(os.path.join(copia, paths.IDX_NAME),
                                   os.path.join(copia, paths.BIN_NAME))
    doc = g1t.parse(unpack_entry(data, entries[7], index=7))
    tex = doc.textures[0]
    pix = textures.decode_rgba(doc.payload(tex)[:tex.mip0_store_size],
                               tex.width, tex.height, tex.format)
    assert tuple(pix[3, 3]) == (105, 60, 40, 255)     # ToArea(2,2) <- FromArea(1,1)
    assert tuple(pix[2, 2]) == (200, 100, 50, 255)    # FromArea(0,0) es transparente
    assert struct.unpack_from("<H", unpack_entry(data, entries[VARIACIONES],
                                                 index=VARIACIONES),
                              tables.get(VARIACIONES).row_offset(2) + 4)[0] == 1768
    origen.cerrar()


def test_bc6h_sin_helper_da_mensaje_claro(monkeypatch, tmp_path):
    from pokopia import textures_bc6h as bc6h
    from pokopia.mod.area_edit import TextureEditError, apply_image_patch

    monkeypatch.setattr(bc6h, "ruta_por_defecto",
                        lambda: os.path.join(str(tmp_path), "no-existe.exe"))
    monkeypatch.delenv(bc6h.ENV, raising=False)
    doc = g1t.parse(_g1t(4, 4, 0x65, bytes(16)))
    assert doc.textures[0].format.name == "bc6h"
    with pytest.raises(TextureEditError, match="BC6H"):
        apply_image_patch(_g1t(4, 4, 0x65, bytes(16)), 0, _png(_base_rgba()),
                          None, None, "Replace")


def test_bc6h_con_helper_se_edita_y_relee(monkeypatch):
    """BC6H (0x65) con el helper vendorizado: se sustituye el bloque y se relee."""
    from pokopia import textures_bc6h as bc6h
    from pokopia.mod import area_edit

    if os.environ.get(bc6h.ENV):
        pass
    elif not bc6h.available():
        pytest.skip("sin helper BC6H compilado (tools/bc6h_enc/compile.bat)")
    fmt = g1t.format_of(0x65)
    assert fmt.code == 0x65
    # 8x8 con cuatro bloques planos a distintos grises, hechos con el helper.
    bloques = []
    for gris in (0, 60, 120, 240):
        bloque = np.zeros((4, 4, 4), dtype=np.uint8)
        bloque[..., :3] = gris
        bloque[..., 3] = 255
        bloques.append((bloque.astype(np.float32) / 255.0).tobytes())
    payload = textures.encode_rgba(
        np.zeros((8, 8, 4), dtype=np.uint8), 8, 8, fmt)  # 4 bloques utiles en GOB
    assert len(payload) == 512 == g1t.store_size(8, 8, fmt)
    doc = g1t.parse(_g1t(8, 8, 0x65, payload))
    assert doc.textures[0].width == 8 and doc.textures[0].height == 8
    parche = np.zeros((4, 4, 4), dtype=np.uint8)
    parche[..., 0] = 250
    parche[..., 1] = 20
    parche[..., 2] = 20
    parche[..., 3] = 255
    nuevo = area_edit.apply_image_patch(_g1t(8, 8, 0x65, payload), 0,
                                        _png(parche),
                                        area_edit.Area(0, 0, 4, 4),
                                        area_edit.Area(0, 0, 4, 4), "Replace")
    doc2 = g1t.parse(nuevo)
    tex = doc2.textures[0]
    pix = textures.decode_rgba(doc2.payload(tex)[:tex.mip0_store_size], 8, 8, tex.format)
    assert abs(int(pix[1, 1, 0]) - 250) <= 16
    assert abs(int(pix[1, 1, 1]) - 20) <= 16
    assert len(nuevo) == len(_g1t(8, 8, 0x65, payload))


def test_bloque_comprimido_cambia_solo_su_bloque():
    """BC7 (0x66): un parche 4x4 no toca los bytes de los demas bloques."""
    ep = pytest.importorskip("etcpak")
    from pokopia.mod import area_edit

    fmt = g1t.format_of(0x66)
    img = np.zeros((8, 8, 4), dtype=np.uint8)
    img[..., :3] = 40
    img[..., 3] = 255
    img[:4, :4, :3] = (10, 20, 30)
    payload = textures.encode_rgba(img, 8, 8, fmt)
    base = _g1t(8, 8, 0x66, payload)
    parche = np.zeros((4, 4, 4), dtype=np.uint8)
    parche[..., :3] = (240, 230, 10)
    parche[..., 3] = 255
    nuevo = area_edit.apply_image_patch(base, 0, _png(parche),
                                        area_edit.Area(0, 0, 4, 4),
                                        area_edit.Area(4, 4, 4, 4), "Replace")
    doc = g1t.parse(nuevo)
    tex = doc.textures[0]
    a = doc.payload(tex)[:tex.mip0_store_size]
    original = g1t.parse(base)
    b = original.payload(original.textures[0])[:original.textures[0].mip0_store_size]
    # bloque (1,1) = indice lineal 3; su offset en fichero sale de tile_map
    mapa = g1t.tile_map(8, 8, fmt, almacen=tex.mip0_store_size)
    tocado = mapa[3]
    for i, f in enumerate(mapa):
        if f == tocado:
            continue
        assert a[f * 16:(f + 1) * 16] == b[f * 16:(f + 1) * 16], "bloque %d cambio" % i
    assert a[tocado * 16:(tocado + 1) * 16] != b[tocado * 16:(tocado + 1) * 16]
    pix = textures.decode_rgba(a, 8, 8, fmt)
    assert pix[4, 4, 0] > 200 and pix[4, 4, 2] < 60


def test_gob_con_relleno_bc7_4x128_edita_solo_sus_bloques():
    """BC7 4x128 (1x32 bloques en 4 GOB de 512 B): el parche va al hueco GOB.

    Regresion de `edit_image`: antes `tile_map` caia a orden de filas en estas
    texturas y escribia los bloques y>=8 en el hueco equivocado en silencio.
    """
    ep = pytest.importorskip("etcpak")
    from pokopia.mod import area_edit

    fmt = g1t.format_of(0x66)
    assert g1t.tiled_size(4, 128, fmt) == 2048
    img = np.zeros((128, 4, 4), dtype=np.uint8)
    img[..., :3] = (30, 40, 50)
    img[..., 3] = 255
    payload = textures.encode_rgba(img, 4, 128, fmt)
    assert len(payload) == 2048
    base = _g1t(4, 128, 0x66, payload)
    parche = np.zeros((4, 4, 4), dtype=np.uint8)
    parche[..., :3] = (240, 10, 90)
    parche[..., 3] = 255
    nuevo = area_edit.apply_image_patch(
        base, 0, _png(parche),
        area_edit.Area(0, 0, 4, 4),
        area_edit.Area(0, 40, 4, 4), "Replace")
    doc = g1t.parse(nuevo)
    tex = doc.textures[0]
    a = doc.payload(tex)[:tex.mip0_store_size]
    b = g1t.parse(base).payload(g1t.parse(base).textures[0])[:2048]
    mapa = g1t.tile_map(4, 128, fmt, almacen=2048)
    tocados = {mapa[10]}
    assert tocados == {34}
    for i, f in enumerate(mapa):
        chunk_a = a[f * 16:(f + 1) * 16]
        chunk_b = b[f * 16:(f + 1) * 16]
        if i == 10:
            assert chunk_a != chunk_b, "bloque y=%d no cambio" % (i * 4)
        else:
            assert chunk_a == chunk_b, "bloque y=%d cambio de mas" % (i * 4)
    # fuera de los bloques tocados el fichero queda byte a byte igual
    for off in range(0, 2048, 16):
        if off // 16 not in tocados:
            assert a[off:off + 16] == b[off:off + 16]
    pix = textures.decode_rgba(a, 4, 128, fmt)
    assert pix[41, 1, 0] > 200 and pix[41, 1, 2] < 130
    assert tuple(pix[21, 1, :3]) == (30, 40, 50)
    assert tuple(pix[1, 1, :3]) == (30, 40, 50)
