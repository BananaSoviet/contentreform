"""Lote P — `[[edit_map]]` declarativo sobre la rejilla de un `STGDATnn`.

Content Patcher 2.9.0 define tres operaciones para `EditMap`: `MapProperties`,
`FromArea`/`ToArea` y `MapTiles`. Pokopia no tiene tilesheets: lo que hay es
una rejilla voxel en la COPIA del save. Este modulo baja esas tres ideas al
anclaje medido (citado en `informes/t_739db6cb/ESPEC-EDITMAP-P-3.0.0.md`):

* `Target = "STGDATnn"` —— fichero de zona de la copia. Un `Target` entero
  sigue siendo el `[[edit_map]]` del lote K (tablas de la base: 2.0.1a
  40/41/42/44) y no se toca; especificacion en
  `informes/t_739db6cb/ESPEC-EDITMAP-P-3.0.0.md`.
* `MapProperties` —— `PartCount` (0x58771F) y `ChunkCount` (0x58771B), con
  `Expect`/`Value` enteros. `ChunkCount` es de solo lectura: solo admite el
  valor que cuadra con el mapa de chunks.
* `MapTiles` —— tres formas: una celda (`X/Y/Z/Block`), una copia
  (`FromArea`/`ToArea` del mismo tamano, `PatchMode`) y una huella de pieza
  (`Variation/X/Y/Z/Direction/Block`) cuyas dimensiones salen de las tablas de
  piezas/variaciones/dimensiones/aspecto de la base (3.0.0: 44/45/46/48;
  2.0.1a: 40/41/42/44). Ninguna crea registros de objeto: el pool de objetos
  necesita `PartPool`/`Points` y no se toca a ciegas.

Catalogo de bloques: en 2.0.1a son los de la tabla 983 segun
`cycalo/Pokopia-Editor` (`tools/extract_block_table.py`, GPL-3.0). En 3.0.0 la
tabla de items es `#1097` (6000 x 56 B) y el byte `group` que usaba esa regla
(+58) ya no existe porque la fila encogio a 56 B: la regla medida es que todo
bloque declarado en el `u16 +12` de #1097 (1..2046) es destino valido (1454
ids; cubre 169 de los 180 bloques no centinela vistos en las cuatro zonas del
save 3.0.0) y `2047` es centinela de objeto y nunca es destino. Las areas no
redimensionan la rejilla (es fija).
"""
from __future__ import annotations

import hashlib
import re
import struct
from dataclasses import dataclass, field

from .. import bases
from ..container import read_container, unpack_entry
from ..save.mapgrid import (AIR, CHUNK_COUNT, CHUNK_MAP, GRID, ID_MASK,
                            OBJECT, PART_COUNT, ZoneGrid, GridError)
from .errors import Report

TARGET_RE = re.compile(r"^STGDAT(\d{2})$", re.IGNORECASE)
#: Zonas que el save puede traer: STGDAT01..STGDAT12 (medidas 01..05 y 12 en
#: 2.0.1a; 01..03 en la copia 3.0.0); el fichero manda al abrirlo.
ZONE_MAX = 12
PROPERTY_OFFSETS = {"partcount": PART_COUNT, "chunkcount": CHUNK_COUNT}
MAX_PARTS = 0xC8000
PATCH_MODES = ("Replace", "ReplaceByLayer")


class GridEditError(ValueError):
    """Edicion de rejilla rechazada antes de escribir nada."""


def _key(d: dict, *names: str):
    """Busca una clave sin distinguir mayusculas (CP usa PascalCase)."""
    if not isinstance(d, dict):
        return None
    wanted = {n.casefold() for n in names}
    for key, value in d.items():
        if isinstance(key, str) and key.casefold() in wanted:
            return value
    return None


def _int(d: dict, rep: Report, where: str, name: str, *, low: int = 0,
         high: int = 0x7FFFFFFF, default=None):
    raw = _key(d, name)
    if raw is None:
        raw = default
    if isinstance(raw, bool) or not isinstance(raw, int):
        rep.error("edit_map.value", "%s: '%s' debe ser un entero" % (where, name))
        return None
    if not low <= raw <= high:
        rep.error("edit_map.range", "%s: '%s'=%d fuera de rango (%d..%d)"
                  % (where, name, raw, low, high))
        return None
    return raw


def _why(d: dict, rep: Report, where: str) -> str:
    raw = _key(d, "why")
    if raw is None:
        return ""
    if not isinstance(raw, str):
        rep.error("schema.why", "%s: 'why' debe ser una cadena" % where)
        return ""
    return raw


@dataclass(frozen=True)
class GridBox:
    x: int
    y: int
    z: int
    width: int
    height: int
    depth: int

    @classmethod
    def parse(cls, raw, rep: Report, where: str, name: str):
        if raw is None:
            return None
        if not isinstance(raw, dict):
            rep.error("edit_map.area", "%s: '%s' debe ser una tabla" % (where, name))
            return None
        vals = []
        for key, hi in (("x", 2047), ("y", 127), ("z", 2047),
                        ("Width", 32), ("Height", 32), ("Depth", 32)):
            v = _int(raw, rep, "%s.%s" % (where, name), key, low=0, high=hi)
            vals.append(v)
        if any(v is None for v in vals):
            return None
        return cls(vals[0], vals[1], vals[2], vals[3], vals[4], vals[5])

    def coords(self):
        for y in range(self.y, self.y + self.height):
            for z in range(self.z, self.z + self.depth):
                for x in range(self.x, self.x + self.width):
                    yield x, y, z


@dataclass(frozen=True)
class PropertyOp:
    name: str
    expect: int
    value: int
    why: str

    def where(self) -> str:
        return "MapProperties.%s" % self.name


@dataclass
class TileOp:
    kind: str                              # "set" | "copy" | "part"
    x: int = 0
    y: int = 0
    z: int = 0
    block: int | None = None
    flags: int = 0
    expect: int | None = None
    from_area: GridBox | None = None
    to_area: GridBox | None = None
    from_zone: int | None = None
    patch_mode: str = "Replace"
    variation: int | None = None
    direction: int = 0
    why: str = ""
    index: int = 0

    def where(self) -> str:
        return "MapTiles[%d]" % self.index


@dataclass
class GridPatch:
    target: int
    expect_grid_md5: str | None
    properties: list[PropertyOp] = field(default_factory=list)
    tiles: list[TileOp] = field(default_factory=list)
    why: str = ""
    index: int = 0

    def where(self) -> str:
        return "edit_map[%d]" % self.index


@dataclass
class GridResult:
    old_grid_md5: str
    new_grid_md5: str
    cells_changed: int
    properties_changed: int
    length_unchanged: bool
    payload: bytes
    changes: list[dict] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Parseo del manifiesto
# ---------------------------------------------------------------------------

def parse_grid_patches(doc: dict, rep: Report) -> list[GridPatch]:
    """Solo bloques con `Target = "STGDATnn"`. El Target entero es del lote K."""
    raw_list = doc.get("edit_map", [])
    if raw_list is None:
        return []
    if not isinstance(raw_list, list):
        rep.error("schema.edit_map", "'edit_map' debe ser una lista")
        return []
    salida: list[GridPatch] = []
    for i, raw in enumerate(raw_list):
        where = "edit_map[%d]" % i
        if not isinstance(raw, dict):
            continue                         # area_edit.py ya reporta el tipo
        target_raw = _key(raw, "target")
        if not isinstance(target_raw, str):
            continue                         # tabla numerica: lote K
        m = TARGET_RE.match(target_raw.strip().upper())
        if not m or not 1 <= int(m.group(1)) <= ZONE_MAX:
            rep.error("edit_map.target", "%s: Target %r debe ser STGDAT01..STGDAT%02d "
                      "(o un numero de tabla para el edit_map del lote K)"
                      % (where, target_raw, ZONE_MAX))
            continue
        esperado = _key(raw, "expectgridmd5")
        if esperado is not None and (not isinstance(esperado, str)
                                     or not re.fullmatch(r"[0-9a-f]{32}", esperado)):
            rep.error("edit_map.md5", "%s: ExpectGridMd5 debe ser md5 hexadecimal "
                      "de 32 caracteres" % where)
            esperado = None
        props: list[PropertyOp] = []
        crudos = _key(raw, "mapproperties", "properties") or []
        if not isinstance(crudos, list):
            rep.error("edit_map.properties", "%s: MapProperties debe ser una lista" % where)
            crudos = []
        for j, crudo in enumerate(crudos):
            pwhere = "%s.MapProperties[%d]" % (where, j)
            if not isinstance(crudo, dict):
                rep.error("edit_map.properties", "%s: debe ser una tabla" % pwhere)
                continue
            nombre = _key(crudo, "name")
            canon = (nombre.casefold() if isinstance(nombre, str) else "")
            if canon not in PROPERTY_OFFSETS:
                rep.error("edit_map.properties", "%s: propiedad %r desconocida; solo "
                          "PartCount y ChunkCount tienen offset medido" % (pwhere, nombre))
                continue
            expect = _int(crudo, rep, pwhere, "expect", low=0)
            value = _int(crudo, rep, pwhere, "value", low=0)
            if expect is None or value is None:
                continue
            if canon == "partcount" and not 1 <= value <= MAX_PARTS:
                rep.error("edit_map.range", "%s: PartCount %d fuera de 1..%d"
                          % (pwhere, value, MAX_PARTS))
                continue
            props.append(PropertyOp(canon, expect, value, _why(crudo, rep, pwhere)))
        tiles: list[TileOp] = []
        crudos = _key(raw, "maptiles", "tiles") or []
        if not isinstance(crudos, list):
            rep.error("edit_map.tiles", "%s: MapTiles debe ser una lista" % where)
            crudos = []
        for j, crudo in enumerate(crudos):
            twhere = "%s.MapTiles[%d]" % (where, j)
            if not isinstance(crudo, dict):
                rep.error("edit_map.tiles", "%s: debe ser una tabla" % twhere)
                continue
            tile = _parse_tile(crudo, rep, twhere, j)
            if tile is not None:
                tiles.append(tile)
        salida.append(GridPatch(int(m.group(1)), esperado, props, tiles,
                                _why(raw, rep, where), i))
    return salida


def _parse_tile(raw: dict, rep: Report, where: str, index: int) -> TileOp | None:
    from_area = GridBox.parse(_key(raw, "fromarea"), rep, where, "FromArea")
    to_area = GridBox.parse(_key(raw, "toarea"), rep, where, "ToArea")
    variation = _key(raw, "variation")
    block = _key(raw, "block")
    if (from_area is None) != (to_area is None):
        rep.error("edit_map.area", "%s: FromArea y ToArea deben ir juntos" % where)
        return None
    if from_area is not None and (from_area.width, from_area.height, from_area.depth) != \
            (to_area.width, to_area.height, to_area.depth):
        rep.error("edit_map.area", "%s: FromArea y ToArea deben tener el mismo tamano "
                  "(la rejilla no se redimensiona)" % where)
        return None
    if from_area is not None:
        modo = _key(raw, "patchmode") or "Replace"
        canon = next((m for m in PATCH_MODES
                      if isinstance(modo, str) and m.casefold() == modo.casefold()), None)
        if canon is None:
            rep.error("edit_map.mode", "%s: PatchMode %r no es Replace/ReplaceByLayer"
                      % (where, modo))
            return None
        otro = _key(raw, "fromzone")
        zona = None
        if otro is not None:
            mm = re.fullmatch(r"STGDAT(\d{2})", str(otro).strip().upper()) if isinstance(otro, str) else None
            if mm is None or not 1 <= int(mm.group(1)) <= ZONE_MAX:
                rep.error("edit_map.zone", "%s: FromZone debe ser STGDAT01..STGDAT%02d"
                          % (where, ZONE_MAX))
                return None
            zona = int(mm.group(1))
        return TileOp("copy", from_area=from_area, to_area=to_area,
                      from_zone=zona, patch_mode=canon,
                      why=_why(raw, rep, where), index=index)
    if variation is not None:
        var = _int(raw, rep, where, "variation", low=1, high=4095)
        if var is None:
            return None
        x = _int(raw, rep, where, "x", high=2047)
        y = _int(raw, rep, where, "y", high=127)
        z = _int(raw, rep, where, "z", high=2047)
        direction = _int(raw, rep, where, "direction", high=3, default=0)
        if block is None or (isinstance(block, bool) or not isinstance(block, int)):
            rep.error("edit_map.value", "%s: una pieza necesita 'block' para marcar "
                      "su huella" % where)
            return None
        if None in (x, y, z, direction):
            return None
        return TileOp("part", x=x, y=y, z=z, block=block, variation=var,
                      direction=direction, expect=_expect(raw, rep, where),
                      why=_why(raw, rep, where), index=index)
    if block is None:
        rep.error("edit_map.tiles", "%s: la celda necesita 'block', FromArea/ToArea "
                  "o 'variation'" % where)
        return None
    if isinstance(block, bool) or not isinstance(block, int) or not 0 <= block <= ID_MASK:
        rep.error("edit_map.range", "%s: 'block' debe ser un id de 11 bits (0..2047)"
                  % where)
        return None
    if block == OBJECT:
        rep.error("edit_map.object", "%s: 2047 es el centinela de objeto: no se puede "
                  "usar como bloque de destino" % where)
        return None
    x = _int(raw, rep, where, "x", high=2047)
    y = _int(raw, rep, where, "y", high=127)
    z = _int(raw, rep, where, "z", high=2047)
    flags = _int(raw, rep, where, "flags", high=0x1FFF, default=0)
    if None in (x, y, z, flags):
        return None
    return TileOp("set", x=x, y=y, z=z, block=block, flags=flags,
                  expect=_expect(raw, rep, where),
                  why=_why(raw, rep, where), index=index)


def _expect(raw: dict, rep: Report, where: str) -> int | None:
    value = _key(raw, "expect")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 0xFFFFFF:
        rep.error("edit_map.expect", "%s: 'expect' debe ser una celda de 24 bits" % where)
        return None
    return value


# ---------------------------------------------------------------------------
# Catalogos de la base activa (base + tablas de piezas)
# ---------------------------------------------------------------------------

class BlockCatalog:
    """Bloque -> (item, kind) segun la tabla de items de la base.

    2.0.1a (#983, 4600 x 68 B): regla de `cycalo/Pokopia-Editor`
    (`tools/extract_block_table.py`, GPL-3.0): filtro por `kind`/`sort`/`group`
    (+58) y desempate por `(sort, item)`; 235 ids con la superficie del mar.
    3.0.0 (#1097, 6000 x 56 B): regla medida, sin el byte `group` (la fila
    encoge a 56 B): todo `u16 +12` en 1..2046 de cualquier fila de #1097 es
    destino valido; 1454 ids. Cubre 169 de los 180 bloques no centinela que
    aparecen en las cuatro zonas del save 3.0.0; los 11 restantes no tienen
    fila en #1097 y se rechazan como destino.
    """

    def __init__(self, payload: bytes) -> None:
        if len(payload) < 64 or struct.unpack_from("<i", payload, 4)[0] != 3:
            raise GridEditError("la tabla de items no es la version 3 medida")
        count = struct.unpack_from("<i", payload, 0)[0]
        if count == 4600 and len(payload) == 64 + count * 68:
            self.base, self.table_id = "2.0.1a", 983
            self.items = self._catalogo_201a(payload, count)
        elif count == 6000 and len(payload) == 64 + count * 56:
            self.base, self.table_id = "3.0.0", 1097
            self.items = self._catalogo_300(payload, count)
        else:
            raise GridEditError("la tabla de items mide %d B con count=%d; no es "
                                "983/2.0.1a (4600x68) ni 1097/3.0.0 (6000x56)"
                                % (len(payload), count))

    @staticmethod
    def _catalogo_201a(payload: bytes, count: int) -> dict[int, tuple[int, int]]:
        best: dict[int, tuple[tuple[int, int], int, int]] = {}
        for item in range(count):
            rec = payload[64 + item * 68:64 + (item + 1) * 68]
            kind_code = struct.unpack_from("<H", rec, 8)[0]
            block = struct.unpack_from("<H", rec, 12)[0]
            sort = struct.unpack_from("<H", rec, 16)[0]
            group = rec[58]
            if not block or block >= 2048 or block == OBJECT:
                continue
            if 3900 <= sort < 4000 and kind_code == 1:
                kind = 3                       # liquido
            elif 3000 <= sort < 3900:
                kind = 1 if kind_code == 10 else 2
            elif group == 1 and kind_code in (10, 20, 25, 30, 50, 500):
                kind = 2                       # construccion
            else:
                continue
            key = (sort if sort >= 1000 else 9999, item)
            if block not in best or key < best[block][0]:
                best[block] = (key, item, kind)
        if 389 in best and 349 not in best:     # superficie del mar comparte item
            best[349] = (best[389][0], best[389][1], 3)
        return {b: (v[1], v[2]) for b, v in best.items()}

    @staticmethod
    def _catalogo_300(payload: bytes, count: int) -> dict[int, tuple[int, int]]:
        best: dict[int, tuple[tuple[int, int], int, int]] = {}
        for item in range(count):
            rec = payload[64 + item * 56:64 + (item + 1) * 56]
            block = struct.unpack_from("<H", rec, 12)[0]
            if not block or block >= 2048 or block == OBJECT:
                continue
            kind_code = struct.unpack_from("<H", rec, 8)[0]
            sort = struct.unpack_from("<H", rec, 16)[0]
            # `kind` es informativo: se usan los mismos umbrales de `sort` que
            # en 2.0.1a, pero en 3.0.0 no se ha verificado su semantica.
            if 3900 <= sort < 4000 and kind_code == 1:
                kind = 3
            elif 3000 <= sort < 3900:
                kind = 1 if kind_code == 10 else 2
            else:
                kind = 2
            key = (sort if sort >= 1000 else 9999, item)
            if block not in best or key < best[block][0]:
                best[block] = (key, item, kind)
        return {b: (v[1], v[2]) for b, v in best.items()}

    @property
    def ids(self) -> frozenset[int]:
        return frozenset(self.items)

    def item(self, block: int) -> tuple[int, int]:
        try:
            return self.items[block]
        except KeyError:
            raise GridEditError("block %d no aparece en la tabla %d (no es un "
                                "bloque colocado)" % (block, self.table_id)) from None


class PartCatalog:
    """Catalogo de 4096 variaciones (PokoHex `GameMapDumper`, GPL-3.0).

    Las tablas son las de la base: 3.0.0 lee #44 (piezas, stride 84), #45
    (variaciones), #46 (dimensiones) y #48 (aspecto/modelo, `shape` en +0x5B);
    2.0.1a lee #40 (80 B), #41, #42 y #44. El flag `soft` solo se calcula en
    2.0.1a (la fila de #44 gano 5 B en +38..+42 y la semantica del flag de
    mobiliario no esta verificada en 3.0.0: se deja en False).
    """

    STRIDES = {"2.0.1a": 80, "3.0.0": 84}

    def __init__(self, tables: dict[int, bytes], base: str | None = None) -> None:
        self.base = base or bases.current().name
        if self.base not in self.STRIDES:
            raise GridEditError("base %r sin catalogo de piezas medido" % self.base)
        spec = bases.by_name(self.base)
        stride = self.STRIDES[self.base]
        parts = tables.get(spec.pieces_table, b"")
        variations = tables.get(spec.variations_table, b"")
        sizes = tables.get(spec.dimensions_table, b"")
        models = tables.get(spec.aspect_table, b"")
        for idx, blob, st, version in ((spec.pieces_table, parts, stride, 0),
                                       (spec.variations_table, variations, 16, 3),
                                       (spec.aspect_table, models, 100, 0)):
            if (len(blob) != 64 + 4096 * st or struct.unpack_from("<i", blob, 0)[0] != 4096
                    or struct.unpack_from("<i", blob, 4)[0] != version):
                raise GridEditError("la tabla #%d no es el catalogo de piezas medido" % idx)
        if (len(sizes) != 1088 or struct.unpack_from("<i", sizes, 0)[0] != 255
                or struct.unpack_from("<i", sizes, 4)[0] != 0):
            raise GridEditError("la tabla #%d de dimensiones no es la medida"
                                % spec.dimensions_table)
        self._rows: dict[int, tuple[int, int, int, int, bool]] = {}
        self._part_ids: dict[int, int] = {}
        for i in range(1, 4096):
            part_id = struct.unpack_from("<H", variations, 64 + i * 16 + 4)[0]
            model_id = struct.unpack_from("<H", variations, 64 + i * 16)[0]
            if part_id == 0:
                continue
            if part_id >= 4096 or model_id >= 4096:
                raise GridEditError("definicion de pieza %d fuera de tabla" % i)
            item = struct.unpack_from("<H", parts, 64 + part_id * stride + 6)[0]
            shape = models[64 + model_id * 100 + 0x5B]
            if shape >= 255 or item >= spec.item_count:
                raise GridEditError("definicion de pieza %d invalida" % i)
            w, h, d = sizes[64 + shape * 4:64 + shape * 4 + 3]
            if self.base == "2.0.1a":
                soft = (parts[64 + part_id * stride + 0x26] == 1
                        and models[64 + model_id * 100 + 0x5F] == 2
                        and 0 not in (w, h, d))
            else:
                soft = False
            self._rows[i] = (item, max(1, w), max(1, h), max(1, d), soft)
            self._part_ids[i] = part_id

    def part_id(self, index: int) -> int:
        """Id de pieza de la tabla de piezas, para contrastar `map_parts.bin`."""
        try:
            return self._part_ids[index]
        except KeyError:
            raise GridEditError("la variacion %d no existe en el catalogo de piezas" % index) from None

    def variation(self, index: int) -> tuple[int, int, int, int, bool]:
        try:
            return self._rows[index]
        except KeyError:
            raise GridEditError("la variacion %d no existe en el catalogo de piezas" % index) from None

    def bounds(self, index: int, x: int, y: int, z: int, direction: int):
        """`MapPartInfo.GetBounds` de PokoHex (GPL-3.0), con dims 0 -> 1."""
        _item, w, h, d, _soft = self.variation(index)
        if direction == 0:
            return x, y, z + 1 - d, w, h, d
        if direction == 1:
            return x + 1 - d, y, z + 1 - w, d, h, w
        if direction == 2:
            return x + 1 - w, y, z, w, h, d
        if direction == 3:
            return x, y, z, d, h, w
        raise GridEditError("direccion %d fuera de 0..3" % direction)


def _base_de(container) -> bases.BaseSpec:
    encontrada = bases.identify(container.idx, container.bin)
    return encontrada or bases.current()


def catalogs_from_container(container, *, view=None) -> tuple[BlockCatalog, PartCatalog]:
    """Lee la tabla de items y las de piezas de la base del contenedor."""
    base = _base_de(container)
    ids = (base.pieces_table, base.variations_table, base.dimensions_table,
           base.aspect_table, base.item_table)
    if view is not None:
        if len(view.entries) <= max(ids):
            raise GridEditError("el contenedor no tiene la tabla #%d (base %s)"
                                % (max(ids), base.name))
        tablas = {i: view.payload(i) for i in ids}
    else:
        entries, data = read_container(container.idx, container.bin)
        if len(entries) <= max(ids):
            raise GridEditError("el contenedor no tiene la tabla #%d (base %s)"
                                % (max(ids), base.name))
        tablas = {i: unpack_entry(data, entries[i], index=i) for i in ids}
    return BlockCatalog(tablas[base.item_table]), PartCatalog(tablas, base=base.name)


# ---------------------------------------------------------------------------
# Aplicacion en memoria (nunca escribe ficheros)
# ---------------------------------------------------------------------------

def _check_expect(actual: int, expect: int | None, where: str) -> None:
    if expect is not None and actual & ID_MASK != expect:
        raise GridEditError("%s: block %d no coincide con expect %d; no se escribe"
                            % (where, actual & ID_MASK, expect))


def _put_cell(buf: bytearray, at: int, value: int) -> bool:
    if buf[at:at + 3] == value.to_bytes(3, "little"):
        return False
    buf[at:at + 3] = value.to_bytes(3, "little")
    return True


def apply_grid_patches(zone: ZoneGrid, patches: list[GridPatch], *, blocks: BlockCatalog,
                       parts: PartCatalog, sources: dict[int, ZoneGrid] | None = None
                       ) -> GridResult:
    """Aplica los parches al payload en memoria; devuelve digests y recuentos."""
    sources = sources or {}
    old_md5 = zone.grid_md5()
    buf = bytearray(zone.payload)
    changes: list[dict] = []
    properties_changed = 0
    for patch in patches:
        if patch.target != zone.index:
            raise GridEditError("%s: Target STGDAT%02d no coincide con la zona %s"
                                % (patch.where(), patch.target, zone.name))
        if patch.expect_grid_md5 and patch.expect_grid_md5 != old_md5:
            raise GridEditError("%s: ExpectGridMd5 no coincide con la rejilla actual "
                                "(md5 %s); no se escribe" % (patch.where(), old_md5))
        cmap = struct.unpack_from("<4096H", buf, CHUNK_MAP)
        chunks = sum(1 for s in cmap if s != 0xFFFF)
        for prop in patch.properties:
            at = PROPERTY_OFFSETS[prop.name]
            actual = struct.unpack_from("<i", buf, at)[0]
            if actual != prop.expect:
                raise GridEditError("%s:%s: valor actual %d, expect %d"
                                    % (patch.where(), prop.where(), actual, prop.expect))
            if prop.name == "chunkcount":
                if prop.value != chunks:
                    raise GridEditError("%s: ChunkCount %d no cuadra con los %d chunks "
                                        "asignados" % (patch.where(), prop.value, chunks))
            elif not 1 <= prop.value <= MAX_PARTS:
                raise GridEditError("%s: PartCount %d fuera de 1..%d"
                                    % (patch.where(), prop.value, MAX_PARTS))
            if actual != prop.value:
                struct.pack_into("<i", buf, at, prop.value)
                properties_changed += 1
                changes.append({"kind": "property", "name": prop.name})
        for op in patch.tiles:
            if op.kind == "set":
                _valid_block(op.block, blocks, op.where())
                assert op.block is not None
                at = zone.cell_offset(op.x, op.y, op.z)
                actual = int.from_bytes(buf[at:at + 3], "little")
                _check_expect(actual, op.expect, op.where())
                value = op.block | (op.flags << 11)
                if _put_cell(buf, at, value):
                    changes.append({"kind": "cell", "x": op.x, "y": op.y, "z": op.z})
            elif op.kind == "part":
                _valid_block(op.block, blocks, op.where())
                assert op.block is not None and op.variation is not None
                parts.variation(op.variation)      # valida que existe
                bx, by, bz, w, h, d = parts.bounds(op.variation, op.x, op.y,
                                                    op.z, op.direction)
                box = GridBox(bx, by, bz, w, h, d)
                for x, y, z in box.coords():
                    at = zone.cell_offset(x, y, z)
                    actual = int.from_bytes(buf[at:at + 3], "little")
                    _check_expect(actual, op.expect, op.where())
                    if actual & ID_MASK not in (AIR, OBJECT):
                        raise GridEditError("%s: la huella de la pieza solapa un "
                                            "bloque existente en (%d,%d,%d)"
                                            % (op.where(), x, y, z))
                    if _put_cell(buf, at, op.block):
                        changes.append({"kind": "cell", "x": x, "y": y, "z": z})
            elif op.kind == "copy":
                assert op.from_area is not None and op.to_area is not None
                src = sources.get(op.from_zone or zone.index, zone)
                if src.index != (op.from_zone or zone.index):
                    raise GridEditError("%s: FromZone STGDAT%02d no esta cargada"
                                        % (op.where(), op.from_zone))
                if (op.from_area.width, op.from_area.height, op.from_area.depth) != \
                        (op.to_area.width, op.to_area.height, op.to_area.depth):
                    raise GridEditError("%s: las areas no tienen el mismo tamano"
                                        % op.where())
                for (sx, sy, sz), (tx, ty, tz) in zip(op.from_area.coords(),
                                                      op.to_area.coords()):
                    src_at = src.cell_offset(sx, sy, sz)
                    # Si la fuente es esta zona, se lee el buffer ya editado:
                    # las operaciones declaradas se encadenan en orden (CP).
                    origen = buf if (op.from_zone or zone.index) == zone.index else src.payload
                    value = int.from_bytes(origen[src_at:src_at + 3], "little")
                    if op.patch_mode == "ReplaceByLayer" and value & ID_MASK == AIR:
                        continue
                    at = zone.cell_offset(tx, ty, tz)
                    actual = int.from_bytes(buf[at:at + 3], "little")
                    _check_expect(actual, op.expect, op.where())
                    if _put_cell(buf, at, value):
                        changes.append({"kind": "cell", "x": tx, "y": ty, "z": tz})
            else:
                raise GridEditError("%s: operacion desconocida %r" % (op.where(), op.kind))
    new_bytes = bytes(buf)
    return GridResult(old_grid_md5=old_md5,
                      new_grid_md5=hashlib.md5(
                          new_bytes[GRID:GRID + len(zone.slots) * 0x60000]).hexdigest(),
                      cells_changed=sum(1 for c in changes if c["kind"] == "cell"),
                      properties_changed=properties_changed,
                      length_unchanged=len(new_bytes) == len(zone.payload),
                      payload=new_bytes, changes=changes)


def _valid_block(block: int | None, catalog: BlockCatalog, where: str) -> None:
    if block is None:
        raise GridEditError("%s: falta block" % where)
    if block == OBJECT:
        raise GridEditError("%s: 2047 es centinela de objeto, no bloque de destino" % where)
    if block not in catalog.ids:
        raise GridEditError("%s: block %d no aparece en la tabla %d"
                            % (where, block, catalog.table_id))


def validate_grid_patches(patches: list[GridPatch], *, container=None, view=None,
                          blocks: BlockCatalog | None = None,
                          parts: PartCatalog | None = None,
                          rep: Report) -> None:
    """Comprobacion en frio contra los catalogos de la base (sin abrir el save).

    Un bloque o una variacion que no existe se caza antes de `apply`; lo que
    depende del contenido del save (`ExpectGridMd5`, `Expect` por celda,
    chunks asignados) solo se puede comprobar al abrir la zona.
    """
    if not patches:
        return
    if blocks is None or parts is None:
        try:
            blocks, parts = catalogs_from_container(container, view=view)
        except GridEditError as exc:
            rep.error("mod.grid.catalog", str(exc))
            return
    for patch in patches:
        for op in patch.tiles:
            if op.kind in ("set", "part"):
                try:
                    _valid_block(op.block, blocks, op.where())
                except GridEditError as exc:
                    rep.error("mod.grid.block", str(exc), op.where())
            if op.kind == "part" and op.variation is not None:
                try:
                    parts.variation(op.variation)
                except GridEditError as exc:
                    rep.error("mod.grid.variation", str(exc), op.where())
