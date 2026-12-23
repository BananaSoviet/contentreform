"""Operaciones declarativas sobre las tablas de estructuras del contenedor.

Alcance deliberado: #40 (piezas), #41 (variaciones), #43 (tabla paralela),
#44 (aspecto). Solo se escriben campos dentro de la fila y se conservan todos
los demas bytes. La clave es `(entrada, fila)`, no un nombre: los nombres del
juego son NO REPLICABLE (D-043).

Medido (docs/CATALOGO-SISTEMAS.md §2.1, docs/SPEC-PIEZA-VARIACION.md, re-medido en
informes/lote-d/mediciones-pre.txt):

    #983 fila r -- +12 (u16) --> #41 fila -- +4 (u16) --> #40 fila

`#41 +4` como indice de `#40` esta medido por bloque (1.963 valores en rango,
familia de 100 valores consecutivos, acuerdo 0,988); que `#40` sea la geometria
que el motor dibuja sigue siendo inferencia. `#43` y `#44` tienen geometria
medida, pero su semantica NO esta demostrada: aqui solo se permite escribir un
campo por offset, sin inventarle nombre.

No se afirma capacidad de editar mapas o tiles: `g1s` es shader (ver
pokopia/g1s.py), y la colocacion de objetos en el mundo no esta en el
contenedor principal (docs/G1S-Y-G1N.md §5.1).
"""
from __future__ import annotations

from typing import cast

from pokopia import bases, tables


def _mt():
    """`pokopia.mod.types` diferido: `pokopia.mod` importa este modulo."""
    from pokopia.mod import types
    return types

#: Conjunto de tablas de la base activa (2.0.1a: #40/#41/#43/#44; 3.0.0:
#: #44/#45/#47/#48). `tables.activate` re-sincroniza estos globals.
LOTE_TABLES = bases.current().lote_tables
ITEM_TABLE: int = bases.current().item_table

#: Offset medido del campo de variacion en la ficha de item (#983).
ITEM_VARIATION_OFFSET = 12
#: Offset medido del campo de pieza en la fila de variacion (#41).
VARIATION_PART_OFFSET = 4


class StructureError(ValueError):
    """La peticion no cuadra con la geometria declarada o con el alcance."""


def _spec(table: int) -> tables.TableSpec:
    lote = bases.current().lote_tables
    if table not in lote:
        raise StructureError("tabla #%d fuera del alcance del lote D (%s)"
                             % (table, ", ".join("#%d" % i for i in lote)))
    spec = tables.get(table)
    if spec is None or spec.kind != "records":
        raise StructureError("tabla #%d sin geometria de registros declarada" % table)
    return spec


def _checked(spec: tables.TableSpec, blob: bytes) -> None:
    if len(blob) != spec.records_end:
        raise StructureError("#%d: payload de %d B, esperaba %d B (cabecera + %d×%d)"
                             % (spec.index, len(blob), spec.records_end,
                                spec.count, spec.stride))
    try:
        tables.check_header(spec, blob)
    except tables.TableError as exc:
        raise StructureError(str(exc)) from exc


def _position(spec: tables.TableSpec, row: int, offset: int, size: int) -> int:
    try:
        start = spec.row_offset(row)
    except IndexError as exc:
        raise StructureError(str(exc)) from exc
    if offset < 0 or offset + size > spec.stride:
        raise StructureError("#%d: +%d (%d B) cruza el stride de %d B"
                             % (spec.index, offset, size, spec.stride))
    return start + offset


def _size(typ: str) -> int:
    size = _mt().type_size(typ)
    if size is None:
        raise StructureError("el tipo %r no tiene tamaño fijo" % typ)
    return size


def read_property(blob: bytes, table: int, row: int, offset: int,
                  typ: str = "u16") -> int:
    """Lee un campo por `(tabla, fila, offset)` con la geometria verificada."""
    spec = _spec(table)
    _checked(spec, blob)
    size = _size(typ)
    start = _position(spec, row, offset, size)
    return cast(int, _mt().decode(typ, blob[start:start + size]))


def write_property(blob: bytes, table: int, row: int, offset: int, value,
                   typ: str = "u16") -> bytes:
    """Devuelve una copia con un solo campo cambiado; el original no se toca.

    La cabecera, las demas filas y los demas bytes de la fila quedan byte a byte
    iguales. Es idempotente: escribir el mismo valor dos veces da el mismo
    resultado.
    """
    spec = _spec(table)
    _checked(spec, blob)
    data = _mt().encode(typ, value)
    start = _position(spec, row, offset, len(data))
    out = bytearray(blob)
    out[start:start + len(data)] = data
    return bytes(out)


def variation_chain(item_blob: bytes, item_row: int, variations_blob: bytes,
                    pieces_blob: bytes) -> dict[str, int]:
    """Resuelve `#983[fila].+12` -> `#41[variacion].+4` -> `#40[pieza]`.

    Los offsets son los medidos en docs/SPEC-PIEZA-VARIACION.md. El resultado
    describe la cadena de datos; NO afirma que el motor haya leido esa cadena
    en pantalla (eso exigiria banco con Edu).
    """
    base = bases.current()
    item_spec = tables.get(base.item_table)
    var_spec = _spec(base.variations_table)
    piece_spec = _spec(base.pieces_table)
    if item_spec is None:
        raise StructureError("tabla #%d sin geometria declarada" % base.item_table)
    _checked(item_spec, item_blob)
    _checked(var_spec, variations_blob)
    _checked(piece_spec, pieces_blob)

    start = _position(item_spec, item_row, ITEM_VARIATION_OFFSET, 2)
    variation = cast(int, _mt().decode("u16", item_blob[start:start + 2]))
    vstart = _position(var_spec, variation, VARIATION_PART_OFFSET, 2)
    part = cast(int, _mt().decode("u16", variations_blob[vstart:vstart + 2]))
    if part >= piece_spec.count:
        raise StructureError("partId %d fuera de las %d filas de #40"
                             % (part, piece_spec.count))
    return {"item_row": item_row, "variation_row": variation,
            "part_id": part, "piece_row": part}
