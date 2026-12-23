"""Capa de esquema: que es cada campo, por tabla (no contenido del juego)."""

from .registry import (  # noqa: F401
    CENSO300_SOURCE,
    NAMES_LANGS,
    PLURAL_SLOT,
    SINGULAR_SLOT,
    SLOTS_PER_BLOCK,
    TABLES,
    TEXT_FIRST_ID,
    FieldSpec,
    TableError,
    TableSpec,
    activate,
    block_sha256,
    block_slots,
    build_pool,
    check_header,
    con_conteo,
    current_base,
    get,
    known,
    parse_pool,
    parse_textpool,
    read_row,
    rebuild_textpool,
    shift_text_records,
    slot_ordinal,
    table_name,
)

__all__ = [
    "CENSO300_SOURCE", "NAMES_LANGS", "PLURAL_SLOT", "SINGULAR_SLOT", "SLOTS_PER_BLOCK", "TABLES",
    "TEXT_FIRST_ID", "FieldSpec", "TableError", "TableSpec", "activate",
    "block_sha256", "block_slots", "build_pool", "check_header", "con_conteo",
    "current_base", "get", "known", "parse_pool", "parse_textpool", "read_row",
    "rebuild_textpool", "shift_text_records", "slot_ordinal",
    "table_name",
]
