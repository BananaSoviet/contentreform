"""Geometria declarada de las tablas conocidas del contenedor.

Solo metadatos de formato: cuanto mide el header, cual es el stride de fila,
cuantas filas hay y donde empieza la zona de texto. **Ninguna semantica de
contenido**: los campos se nombran por lo que la spec demuestra (`nameIndex` es
el u16 de +34 de `#983`, con `id = nameIndex + 3`), o no se nombran.

Cada tabla lleva `confidence`:
  verified   medido y contrastado con una spec del repo
  inference  geometria medida, semantica sin demostrar
"""

from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass, field, replace


@dataclass(frozen=True)
class FieldSpec:
    offset: int
    type: str
    name: str
    note: str = ""
    confidence: str = "verified"


@dataclass(frozen=True)
class TableSpec:
    index: int
    kind: str                     # "records" | "text"
    header: int
    stride: int
    count: int
    count_field: int = 0
    version_field: int = 4
    version: int | None = None
    pool_start: int | None = None
    language: str | None = None
    fields: tuple[FieldSpec, ...] = ()
    confidence: str = "verified"
    source: str = ""
    note: str = ""

    # -- geometria -------------------------------------------------------
    def row_offset(self, row: int) -> int:
        """Posicion absoluta del primer byte de la fila dentro del payload."""
        if not 0 <= row < self.count:
            raise IndexError("fila %d fuera de rango (0..%d) de la tabla #%d"
                             % (row, self.count - 1, self.index))
        return self.header + row * self.stride

    @property
    def records_end(self) -> int:
        return self.header + self.count * self.stride


def _records(index: int, stride: int, count: int, *, version=None,
             fields=(), confidence="inference", note="") -> TableSpec:
    return TableSpec(index=index, kind="records", header=64, stride=stride,
                     count=count, version=version, fields=fields,
                     confidence=confidence, source="docs/ARQUITECTURA-KIT.md §3",
                     note=note)


NAMES_LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")

#: Mapa activo de la base en curso. Se muta en sitio (no se reasigna) para que
#: los `from .registry import TABLES` y los tests sinteticos que lo tocan sigan
#: viendo el mismo objeto.
TABLES: dict[int, TableSpec] = {}
_BY_BASE: dict[str, dict[int, TableSpec]] = {}


def _base_tables(base) -> dict[int, TableSpec]:
    out: dict[int, TableSpec] = {}

    def add(spec: TableSpec) -> None:
        out[spec.index] = spec

    # Tablas nuevas de 3.0.0 (geometria medida; semantica NO demostrada).
    if base.new_tables:
        add(_records(40, 4, 256, confidence="inference",
                     note="3.0.0: 64 + 256*4 = 1.088 B (medido); tabla nueva, "
                          "semántica desconocida"))
        add(_records(41, 16, 32, confidence="inference",
                     note="3.0.0: 64 + 32*16 = 576 B (medido); tabla nueva, "
                          "semántica desconocida"))
        add(_records(42, 4, 256, confidence="inference",
                     note="3.0.0: 64 + 256*4 = 1.088 B; count en +0=256 (medido); "
                          "tabla nueva, semántica desconocida"))
        add(_records(43, 4, 64, confidence="inference",
                     note="3.0.0: 64 + 64*4 = 320 B; count en +0=64 (medido); "
                          "tabla nueva, semántica desconocida"))

    add(_records(base.pieces_table,
                 (84 if base.name == "3.0.0" else 80), 4096, confidence="inference",
                 fields=(
                     FieldSpec(38, "u8", "new_38", note="3.0.0: 5 bytes nuevos en "
                               "+38..+42 (valores 0/1/2; semántica desconocida)",
                               confidence="inference"),
                     FieldSpec(39, "u8", "new_39", confidence="inference"),
                     FieldSpec(40, "u8", "new_40", confidence="inference"),
                     FieldSpec(41, "u8", "new_41", confidence="inference"),
                     FieldSpec(42, "u8", "new_42", confidence="inference"),
                 ) if base.name == "3.0.0" else (),
                 note=("3.0.0: 64 + 4096*84 = 344.128 B; fila = 2.0.1a #40 [0:38] + "
                       "5 B nuevos (+38..+42) + [38:79] (el +79 de 2.0.1a, siempre 0, "
                       "no se copia); 2.978/4.096 filas exactas byte a byte y el resto "
                       "con datos actualizados (medido)"
                       if base.name == "3.0.0" else
                       "2.0.1a: 64 + 4096*80 = 327.744 B (medido)")))
    add(_records(base.variations_table, 16, 4096, version=3, confidence="inference",
                 fields=(FieldSpec(4, "u16", "partId",
                                   note="índice en la tabla de piezas; salto medido, "
                                        "interpretación como geometría inferida "
                                        "(docs/CAMPO-ASPECTO.md §5)",
                                   confidence="inference"),),
                 note="64 + 4096*16 = 65.600 B (medido)"))
    add(_records(base.dimensions_table, 4, 256, confidence="inference",
                 note="64 + 256*4 = 1.088 B; el u32 de +0 dice 255 y no 256 (medido)"))
    add(_records(base.table43, 8, 4096, confidence="inference",
                 note="64 + 4096*8 = 32.832 B (medido); semántica NO demostrada"))
    add(_records(base.aspect_table, 100, 4096, confidence="inference",
                 note="64 + 4096*100 = 409.664 B (medido)"))

    # Tabla de items: unico campo demostrado (`nameIndex`).
    add(_records(
        base.item_table, base.item_stride, base.item_count, version=3,
        fields=(FieldSpec(34, "u16", "nameIndex",
                          note="id de texto = nameIndex + 3 (docs/SPEC-NAMES.md §6.3)",
                          confidence="verified"),),
        confidence="inference",
        note=("3.0.0: 64 + 6000*56 = 336.064 B; count=6000 y version=3 en +0/+4; "
              "fila = 2.0.1a #983 sin los 12 B de +44..+55: [0:44] + [56:68]→[44:56]; "
              "el u16 de +16 pasa a 0x270F (9999) en las vacias; +32 y +34 cambian "
              "de valor en algunas filas (medido)"
              if base.name == "3.0.0" else
              "2.0.1a: 64 + 4600*68 = 312.864 B; count=4600 y version=3 en +0/+4 "
              "(medido). El resto de la ficha no esta demostrado: ver SPEC-ITEM-ROW.")))

    for i, lang in enumerate(NAMES_LANGS):
        add(TableSpec(index=base.text_desc_start + i, kind="text", header=64,
                      stride=32, count=base.text_count, version=base.text_version,
                      pool_start=base.text_pool_desc, language=lang,
                      confidence="verified", source="docs/SPEC-NAMES.md §3.2",
                      note=("3.0.0: 4000 filas; pool en 64+4000*32=128.064 (medido)"
                            if base.name == "3.0.0" else
                            "2.0.1a: 3001 filas; pool en 96.096 (medido)")))
    for i, lang in enumerate(NAMES_LANGS):
        add(TableSpec(index=base.text_names_start + i, kind="text", header=64,
                      stride=32, count=base.text_count, version=base.text_version,
                      pool_start=base.text_pool_names, language=lang,
                      confidence="verified", source="docs/SPEC-NAMES.md §3.1",
                      note=("3.0.0: 4000 filas; pool en 128.070 (=128.064+6, medido)"
                            if base.name == "3.0.0" else
                            "2.0.1a: 3001 filas; pool en 96.102 (6 ceros, medido)")))
    return out

#: primera/ultima id de texto valida (`r` en 4..count+3, docs/SPEC-NAMES.md §6)
TEXT_FIRST_ID = 4
SLOTS_PER_BLOCK = 6
SINGULAR_SLOT = 0
PLURAL_SLOT = 2


_identificado = False


def activate(name: str, identificado: bool = False) -> None:
    """Activa una base: sustituye las tablas conocidas y sincroniza lectores.

    `TABLES` se muta en sitio para que las referencias ya importadas sigan
    apuntando al mapa vivo. Los modulos que guardan ids de tabla en globals
    (`nombres`, `estructuras`) se re-sincronizan aqui (import diferido para
    evitar ciclos).
    """
    import sys
    from .. import bases

    global _identificado
    _identificado = _identificado or identificado
    spec = bases.by_name(name)
    if name not in _BY_BASE:
        _BY_BASE[name] = _base_tables(spec)
    bases.set_active(name)
    TABLES.clear()
    TABLES.update(_BY_BASE[name])

    nombres = sys.modules.get("pokopia.nombres")
    if nombres is not None and hasattr(nombres, "TEXT_TABLES"):
        nombres.ITEM_TABLE = spec.item_table
        nombres.TEXT_TABLES.clear()
        nombres.TEXT_TABLES.update({lang: spec.text_names_start + i
                                    for i, lang in enumerate(NAMES_LANGS)})
    estructuras = sys.modules.get("pokopia.estructuras")
    if estructuras is not None and hasattr(estructuras, "LOTE_TABLES"):
        estructuras.ITEM_TABLE = spec.item_table
        estructuras.LOTE_TABLES = spec.lote_tables


def current_base():
    from .. import bases
    return bases.current()


def get(index: int, base: str | None = None) -> TableSpec | None:
    if base is None:
        spec = TABLES.get(index)
        if spec is not None or _identificado:
            return spec
        # Sin contenedor identificado (p. ej. mods sinteticos de test) se
        # admite el id de cualquier base registrada si es unico.
        from .. import bases
        hallado = None
        for nombre in bases.names():
            if nombre not in _BY_BASE:
                _BY_BASE[nombre] = _base_tables(bases.by_name(nombre))
            otro = _BY_BASE[nombre].get(index)
            if otro is not None:
                if hallado is not None:
                    return None
                hallado = otro
        return hallado
    if base not in _BY_BASE:
        from .. import bases
        _BY_BASE[base] = _base_tables(bases.by_name(base))
    return _BY_BASE[base].get(index)


def known(base: str | None = None) -> list[TableSpec]:
    if base is None:
        table = TABLES
    else:
        if base not in _BY_BASE:
            from .. import bases
            _BY_BASE[base] = _base_tables(bases.by_name(base))
        table = _BY_BASE[base]
    return [table[k] for k in sorted(table)]


def table_name(index: int, base: str | None = None) -> str:
    spec = get(index, base)
    if spec is None:
        return "#%d (sin geometria declarada)" % index
    if spec.kind == "text":
        return "#%d textos %s" % (index, spec.language)
    return "#%d registros de %d B" % (index, spec.stride)


# --- lectura de payloads con geometria ------------------------------------

class TableError(ValueError):
    """El payload no cuadra con la geometria declarada."""


def check_header(spec: TableSpec, blob: bytes, *, modificado: bool = False) -> tuple[int, int]:
    """Comprueba count/version del header y devuelve (count, version).

    Por defecto el `count` tiene que ser exactamente el declarado: un dump de
    otra version o un payload corrupto falla aqui, y debe fallar. Con
    `modificado=True` (el flag `--modificado` de la CLI) se admite que un
    contenedor **derivado** del dump traiga mas filas que el declarado
    (docs/AÑADIR-FILAS.md); entonces la estructura se comprueba contra el
    `count` real, no contra el declarado, y el llamante recibe ese count real
    para derivar la geometria con `con_conteo`. El `version` no admite deriva
    en ninguno de los dos modos: es el marcador de formato.
    """
    if len(blob) < spec.header:
        raise TableError("#%d: payload de %d B, header de %d B"
                         % (spec.index, len(blob), spec.header))
    count = struct.unpack_from("<I", blob, spec.count_field)[0]
    version = struct.unpack_from("<I", blob, spec.version_field)[0]
    if count != spec.count and not modificado:
        raise TableError("#%d: count del header %d != %d declarado"
                         % (spec.index, count, spec.count))
    if spec.version is not None and version != spec.version:
        raise TableError("#%d: version del header %d != %d declarado"
                         % (spec.index, version, spec.version))
    records_end = spec.header + count * spec.stride
    if len(blob) < records_end:
        raise TableError("#%d: payload de %d B y el area de registros acaba en %d"
                         % (spec.index, len(blob), records_end))
    return count, version


def con_conteo(spec: TableSpec, count: int) -> TableSpec:
    """Geometria derivada del `count` real de un contenedor derivado.

    La spec formula la geometria en terminos del `count` del header, no como
    constantes: el area de registros es `header + stride*count` y, en las
    tablas de texto, el pool arranca justo despues (SPEC-NAMES §11.2). Aqui se
    aplica ese mismo desplazamiento al `pool_start` declarado, lo que conserva
    su anomalia conocida (`#4638` arranca 1 B despues de lo esperado).
    Sin cambio de `count` devuelve el propio spec: para el dump canonico no hay
    geometria nueva.
    """
    if count == spec.count:
        return spec
    pool = spec.pool_start
    if pool is not None:
        pool = pool + spec.stride * (count - spec.count)
    return replace(spec, count=count, pool_start=pool)


def read_row(spec: TableSpec, blob: bytes, row: int) -> bytes:
    start = spec.row_offset(row)
    return blob[start:start + spec.stride]


def parse_pool(spec: TableSpec, blob: bytes) -> tuple[list[bytes], bool]:
    """Trocea la zona de texto en slots NUL-delimitados.

    Devuelve (slots, terminado). `terminado` dice si el ultimo slot acaba en NUL
    (si no, hay una cola sin terminador que se conserva al reserializar).
    """
    if spec.pool_start is None:
        raise TableError("#%d: no es una tabla de texto" % spec.index)
    if len(blob) < spec.pool_start:
        raise TableError("#%d: payload de %d B y el pool empieza en %d"
                         % (spec.index, len(blob), spec.pool_start))
    pool = blob[spec.pool_start:]
    slots: list[bytes] = []
    pos = 0
    while True:
        end = pool.find(b"\x00", pos)
        if end < 0:
            slots.append(pool[pos:])
            return slots, False
        slots.append(pool[pos:end])
        pos = end + 1
        if pos >= len(pool):
            return slots, True


def build_pool(slots: list[bytes], terminated: bool = True) -> bytes:
    out = b"".join(slot + b"\x00" for slot in slots[:-1])
    out += slots[-1] + (b"\x00" if terminated else b"")
    return out


def slot_ordinal(spec: TableSpec, text_id: int, slot: int = SINGULAR_SLOT) -> int:
    """Ordinal del slot de `(id, slot)` segun docs/SPEC-NAMES.md §6."""
    if not TEXT_FIRST_ID <= text_id <= spec.count + 3:
        raise TableError("id de texto %d fuera de rango (%d..%d) de #%d"
                         % (text_id, TEXT_FIRST_ID, spec.count + 3, spec.index))
    if not 0 <= slot < SLOTS_PER_BLOCK:
        raise TableError("slot %d fuera de 0..%d" % (slot, SLOTS_PER_BLOCK - 1))
    return SLOTS_PER_BLOCK * (text_id - TEXT_FIRST_ID) + slot


def block_slots(spec: TableSpec, slots: list[bytes], text_id: int) -> list[bytes]:
    """Los slots del bloque de 6 de `text_id`, en orden `+0` -> `+5`.

    Devuelve los que existan: el ultimo bloque del pool puede estar truncado (en
    `#4650` hay 18.003 slots para 18.006 huecos, docs/SPEC-NAMES.md §6), y el
    criterio de `expect_sha256` hashea lo que hay, no huecos vacios inventados.
    """
    if not TEXT_FIRST_ID <= text_id <= spec.count + 3:
        raise TableError("id de texto %d fuera de rango (%d..%d) de #%d"
                         % (text_id, TEXT_FIRST_ID, spec.count + 3, spec.index))
    base = SLOTS_PER_BLOCK * (text_id - TEXT_FIRST_ID)
    return slots[base:base + SLOTS_PER_BLOCK]


def block_sha256(spec: TableSpec, slots: list[bytes], text_id: int) -> str:
    """sha256 del bloque de `text_id` — criterio de `expect_sha256`.

    Contrato (docs/MOD-FORMAT.md §3.1): se hashea la **concatenacion de los bytes
    de los slots del bloque, en orden `+0` -> `+5`, tal cual estan en el pool**.
    Sin terminador NUL, sin separador, sin normalizacion Unicode y sin
    recodificar. Hexadecimal en minusculas, 64 caracteres.
    """
    return hashlib.sha256(b"".join(block_slots(spec, slots, text_id))).hexdigest()


def _initial_base() -> str:
    from .. import bases

    detected = bases.detect_env()
    return detected.name if detected is not None else bases.DEFAULT


activate(_initial_base())
