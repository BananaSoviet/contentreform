"""docs/SPEC-DISCOS.md: geometria y campos de #537/#69/#1227 y analogos 2.0.1a."""
from __future__ import annotations

import pytest

from pokopia import bases, tables
from pokopia.tables import registry


@pytest.fixture(autouse=True)
def base_restaurada():
    previa = bases.active_name()
    yield
    tables.activate(previa)


def test_537_listas_abc_verificadas_y_cola_sin_nombre():
    s = registry.get(537, "3.0.0")
    assert s is not None
    assert (s.header, s.stride, s.count) == (64, 24, 201)
    assert [f.name for f in s.fields] == [
        "cueA0", "cueA1", "cueA2", "cueB0", "cueB1", "cueB2",
        "cueC0", "cueC1", "cueC2"]
    assert [f.offset for f in s.fields] == list(range(0, 18, 2))
    assert all(f.type == "u16" and f.confidence == "verified" for f in s.fields)
    # 18 de 24 B con nombre; la cola +18..+23 no se declara
    assert sum(2 for _ in s.fields) == 18
    assert s.source == "docs/SPEC-DISCOS.md §1"


def test_23_semantica_audio_verified_y_bytes_flags():
    s = registry.get(23, "3.0.0")
    assert s is not None
    assert (s.header, s.stride, s.count, s.version) == (64, 12, 1001, 2)
    assert [f.name for f in s.fields] == [
        "cue_id", "duracion_s", "bucle_s",
        "flags_b0", "flags_b1", "flags_b2", "flags_b3"]
    assert [f.offset for f in s.fields] == [0, 4, 6, 8, 9, 10, 11]
    assert [f.type for f in s.fields] == [
        "u32", "u16", "u16", "u8", "u8", "u8", "u8"]
    assert [f.confidence for f in s.fields] == [
        "verified", "verified", "verified",
        "unknown", "verified", "unknown", "verified"]
    assert s.source == "docs/SPEC-DISCOS.md §1"


def test_69_item_verified_a_e_unknown_y_grupo_inference():
    s = registry.get(69, "3.0.0")
    assert s is not None
    assert (s.header, s.stride, s.count) == (64, 12, 512)
    assert [f.name for f in s.fields] == [
        "item", "a", "b", "c", "d", "e", "grupo"]
    assert [f.offset for f in s.fields] == [0, 2, 4, 6, 8, 9, 10]
    assert [f.confidence for f in s.fields] == [
        "verified", "unknown", "unknown", "unknown", "unknown", "unknown",
        "inference"]
    assert s.source == "docs/SPEC-DISCOS.md §2"


def test_1227_campos_verified_y_geometria():
    s = registry.get(1227, "3.0.0")
    assert s is not None
    assert (s.header, s.stride, s.count) == (64, 28, 5500)
    assert [f.name for f in s.fields] == [
        "count0", "count1", "count2", "count3",
        "weight0", "weight1", "weight2", "weight3",
        "item0", "item1", "item2", "item3", "flags", "reservado"]
    assert [f.offset for f in s.fields] == [
        0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26]
    assert all(f.confidence == "verified" for f in s.fields)
    assert s.source == "docs/SPEC-DISCOS.md §3"
    # 24 B de arrays + 1 B de flags = 25 B con nombre semantico de 28
    assert 24 + 1 == 25


def test_analogos_201a_declarados_solo_geometria():
    esperado = {486: (12, 201, "docs/SPEC-DISCOS.md §1"),
                64: (12, 512, "docs/SPEC-DISCOS.md §2"),
                1107: (28, 5500, "docs/SPEC-DISCOS.md §3")}
    for idx, (stride, count, source) in esperado.items():
        s = registry.get(idx, "2.0.1a")
        assert s is not None, idx
        assert (s.header, s.stride, s.count) == (64, stride, count)
        assert s.confidence == "inference"
        assert s.source == source
        assert s.fields == ()
    # #486 no es tabla de 3.0.0; #64/#1107 existen en 3.0.0 como otras tablas
    assert registry.get(486, "3.0.0") is None
    for idx in (64, 1107):
        otra = registry.get(idx, "3.0.0")
        if otra is not None:
            assert otra.stride != esperado[idx][0]


def test_get_por_base_activa_respeta_los_analogos():
    tables.activate("2.0.1a")
    s486 = tables.get(486)
    s64 = tables.get(64)
    s1107 = tables.get(1107)
    assert s486 is not None and s486.stride == 12
    assert s64 is not None and s64.stride == 12
    assert s1107 is not None and s1107.stride == 28
    tables.activate("3.0.0")
    s537 = tables.get(537)
    s69 = tables.get(69)
    s1227 = tables.get(1227)
    assert s537 is not None and s537.stride == 24
    assert s69 is not None and s69.stride == 12
    assert s1227 is not None and s1227.stride == 28
