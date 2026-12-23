# -*- coding: utf-8 -*-
"""Campos con nombre de la tabla de aspecto/modelo y de dimensiones (docs/SPEC-ASPECTO-MODELO.md)."""

import pytest

from pokopia import bases, tables


@pytest.fixture()
def base_restaurada():
    previa = bases.active_name()
    yield
    tables.activate(previa)


@pytest.mark.parametrize("nombre", ["3.0.0", "2.0.1a"])
def test_aspecto_y_dimensiones(nombre, base_restaurada):
    tables.activate(nombre)
    b = bases.by_name(nombre)
    aspecto = tables.get(b.aspect_table)
    dims = tables.get(b.dimensions_table)
    assert aspecto is not None and dims is not None
    assert (aspecto.stride, aspecto.count, aspecto.version) == (100, 4096, 0)
    assert (dims.stride, dims.count, dims.version) == (4, 256, 0)
    assert [f.name for f in aspecto.fields] == ["shape", "modelClass"]
    assert [f.offset for f in aspecto.fields] == [91, 95]
    assert [f.confidence for f in aspecto.fields] == ["verified", "inference"]
    assert [f.name for f in dims.fields] == ["width", "height", "depth", "reserved"]
    assert [f.offset for f in dims.fields] == [0, 1, 2, 3]
    assert [f.confidence for f in dims.fields] == [
        "verified", "inference", "inference", "verified"]
    tam = {"u8": 1, "u16": 2}
    # 2 B de 100 con nombre en la tabla de aspecto; 4 de 4 en la de dimensiones
    assert sum(tam[f.type] for f in aspecto.fields) == 2
    assert sum(tam[f.type] for f in dims.fields) == 4
