"""Registro multi-base: selector por huella del contenedor y geometria por base.

Lo medido el 18-dic-2026:

- 2.0.1a: 12.298 entradas, IDX 393.536 B, BIN 247.317.504 B; items `#983`
  64+4600x68; nombres ES `#4650` 3001x32 pool 96.102; piezas `#40` 80 B.
- 3.0.0:  12.897 entradas, IDX 412.704 B, BIN 281.570.304 B; items `#1097`
  64+6000x56; nombres ES `#4919` 4000x32 pool 128.070; piezas `#44` 84 B.

`tables.get()` solo sirve la base activa: en 3.0.0 `#983` es otra tabla (no la
de items), asi que no se busca en otras bases. Todo sintetico (ficheros de
tamano declarado con `truncate`), sin dump.
"""

from __future__ import annotations

import os

import pytest

from pokopia import bases, estructuras, nombres, tables

#: (nombre -> (entradas, idx_size, bin_size, item, item_stride, item_count,
#:             text_names_start, text_count, text_pool_names, piezas_stride))
MEDIDO = {
    "2.0.1a": (12298, 393536, 247317504, 983, 68, 4600, 4645, 3001, 96102, 80),
    "3.0.0": (12897, 412704, 281570304, 1097, 56, 6000, 4914, 4000, 128070, 84),
}


@pytest.fixture()
def base_restaurada():
    previa = bases.active_name()
    yield
    tables.activate(previa)


@pytest.fixture()
def romfs_tamano(tmp_path):
    """Carpeta con IDX/BIN de solo tamano (truncate), suficiente para detectar."""
    def crear(nombre: str) -> str:
        entradas, idx_size, bin_size, *_ = MEDIDO[nombre]
        raiz = tmp_path / nombre
        raiz.mkdir()
        with open(raiz / "LI_C0_R.IDX", "wb") as fh:
            fh.truncate(idx_size)
        with open(raiz / "LD_C0_R.BIN", "wb") as fh:
            fh.truncate(bin_size)
        return str(raiz)

    return crear


# ---------------------------------------------------------------------------
# Registro
# ---------------------------------------------------------------------------

def test_el_registro_trae_las_dos_bases():
    assert set(bases.names()) == {"2.0.1a", "3.0.0"}
    assert bases.DEFAULT == "3.0.0"


def test_base_desconocida_es_error():
    with pytest.raises(ValueError, match="base desconocida"):
        bases.by_name("9.9.9")


@pytest.mark.parametrize("nombre", sorted(MEDIDO))
def test_la_huella_de_cada_base_es_la_medida(nombre):
    b = bases.by_name(nombre)
    entradas, idx_size, bin_size, item, stride, count, names, tcount, pool, pz = MEDIDO[nombre]
    assert (b.entries, b.idx_size, b.bin_size) == (entradas, idx_size, bin_size)
    assert (b.item_table, b.item_stride, b.item_count) == (item, stride, count)
    assert (b.text_names_start, b.text_count, b.text_pool_names) == (names, tcount, pool)


# ---------------------------------------------------------------------------
# Selector
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("nombre", sorted(MEDIDO))
def test_match_identifica_por_entradas_y_tamanos(nombre):
    entradas, idx_size, bin_size, *_ = MEDIDO[nombre]
    assert bases.match(entradas, idx_size, bin_size).name == nombre


def test_match_desempata_por_md5_y_rechaza_el_equivocado():
    entradas, idx_size, bin_size, *_ = MEDIDO["3.0.0"]
    b3 = bases.by_name("3.0.0")
    b2 = bases.by_name("2.0.1a")
    assert bases.match(entradas, idx_size, bin_size, b3.idx_md5, b3.bin_md5).name == "3.0.0"
    assert bases.match(entradas, idx_size, bin_size, b2.idx_md5, b2.bin_md5) is None


def test_match_rechaza_tamanos_de_otra_base():
    entradas, idx_size, bin_size, *_ = MEDIDO["2.0.1a"]
    assert bases.match(entradas + 1, idx_size, bin_size) is None
    assert bases.match(entradas, idx_size, bin_size - 32) is None


@pytest.mark.parametrize("nombre", sorted(MEDIDO))
def test_detect_romfs_por_tamano(nombre, romfs_tamano):
    raiz = romfs_tamano(nombre)
    assert bases.detect_romfs(raiz).name == nombre
    assert bases.identify(os.path.join(raiz, "LI_C0_R.IDX"),
                          os.path.join(raiz, "LD_C0_R.BIN")).name == nombre


def test_detect_romfs_sin_contenedor_es_none(tmp_path):
    assert bases.detect_romfs(str(tmp_path)) is None
    assert bases.detect_romfs(None) is None


# ---------------------------------------------------------------------------
# Geometria y tables.get() por base
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("nombre", sorted(MEDIDO))
def test_get_sirve_la_geometria_de_la_base_activa(nombre, base_restaurada):
    entradas, idx_size, bin_size, item, stride, count, names, tcount, pool, pz = MEDIDO[nombre]
    tables.activate(nombre)
    assert bases.active_name() == nombre
    spec_item = tables.get(item)
    assert spec_item is not None
    spec_text = tables.get(names + 5)  # ES
    assert (spec_item.stride, spec_item.count) == (stride, count)
    assert spec_item.version == 3
    if nombre == "3.0.0":
        # docs/SPEC-ITEM-ROW.md: campos con nombre verificado
        # (t_59942542: variationIndex/familyHead/nameIndex/discOrdinal;
        #  t_02b42898: tradeValue/nameGroupHead/bagSortOrder/bagPocket)
        # t_66c1e946: 12 campos con semantica inducida (confidence="inference")
        assert [f.name for f in spec_item.fields] == [
            "tradeValue", "variationIndex", "designId", "nameGroupHead",
            "designGroupId", "templateId", "familyHead", "typeCode",
            "bagSortOrder", "nameIndex", "variantGroupId", "bagPocket",
            "discOrdinal", "colorVariantId", "dishKind", "classCode",
            "classSubCode", "materialClass", "useKind", "useSubKind",
            "foodFlavor"]
        assert [f.offset for f in spec_item.fields] == [
            8, 12, 16, 18, 20, 22, 26, 30, 32, 34, 36, 38, 39, 40, 41, 42, 43,
            44, 46, 47, 51]
        assert [f.confidence for f in spec_item.fields] == [
            "verified", "verified", "inference", "verified", "inference",
            "inference", "verified", "inference", "verified", "verified",
            "inference", "verified", "verified", "inference", "inference",
            "inference", "inference", "inference", "inference", "inference",
            "inference"]
        # 14 B verificados + 18 B inducidos = 32 B con nombre de los 56 B
        assert sum({"u8": 1, "u16": 2}[f.type] for f in spec_item.fields) == 32
    else:
        assert [f.name for f in spec_item.fields] == [
            "tradeValue", "nameGroupHead", "bagSortOrder", "nameIndex", "bagPocket"]
        assert [f.offset for f in spec_item.fields] == [8, 18, 32, 34, 38]
        assert all(f.confidence == "verified" for f in spec_item.fields)
    assert (spec_text.stride, spec_text.count, spec_text.pool_start) == (32, tcount, pool)
    assert tables.get(bases.by_name(nombre).pieces_table).stride == pz


def test_get_no_busca_en_otra_base(base_restaurada):
    tables.activate("3.0.0")
    assert tables.get(1097) is not None
    # #983 existe en 3.0.0 como otra tabla (31x48): no debe devolver la de items 2.0.1a
    otra = tables.get(983)
    assert otra is None or (otra.stride, otra.count) != (68, 4600)
    tables.activate("2.0.1a")
    assert tables.get(983).stride == 68
    assert tables.get(1097) is None


def test_activate_sincroniza_los_lectores(base_restaurada):
    for nombre in ("3.0.0", "2.0.1a"):
        b = bases.by_name(nombre)
        tables.activate(nombre)
        assert nombres.ITEM_TABLE == b.item_table
        assert nombres.TEXT_TABLES["es"] == b.text_names_start + 5
        assert estructuras.ITEM_TABLE == b.item_table
        assert estructuras.LOTE_TABLES == b.lote_tables


def test_las_tablas_nuevas_de_300_son_inferencia_y_los_items_verified(base_restaurada):
    tables.activate("3.0.0")
    for idx in (40, 41, 42, 43):
        spec = tables.get(idx)
        assert spec is not None and spec.confidence == "inference"
    item = tables.get(1097)
    assert item.confidence == "inference"
    assert item.fields[0].confidence == "verified"
    assert tables.get(44).confidence == "inference"
    # docs/SPEC-PIEZA-VARIACION.md: 7 campos con nombre en la pieza (14 B de 84)
    piezas = tables.get(44).fields
    assert [f.name for f in piezas] == [
        "basePieceId", "item", "sameNameItemRow", "placeClass", "categoryId",
        "surfaceId", "temperature", "new_38", "new_39", "new_40", "new_41",
        "new_42"]
    assert [f.offset for f in piezas] == [0, 6, 14, 20, 24, 28, 30, 38, 39, 40, 41, 42]
    assert [f.confidence for f in piezas] == [
        "inference", "verified", "inference", "inference", "inference",
        "inference", "inference",
        "inference", "inference", "inference", "inference", "inference"]
    # y 3 campos con nombre en la variacion (5 B de 16)
    vari = tables.get(45).fields
    assert [f.name for f in vari] == ["modelId", "reservado", "partId", "group"]
    assert [f.offset for f in vari] == [0, 2, 4, 10]
    assert [f.confidence for f in vari] == [
        "verified", "verified", "verified", "inference"]
