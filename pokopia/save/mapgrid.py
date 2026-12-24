"""Rejilla voxel de un `STGDATnn.BIN` (isla del save), solo sobre COPIAS.

Geometria medida y citada (GPL-3.0):

* `cycalo/Pokopia-Editor`, `pokopia_island.py`: `HEADER=0x124`,
  `DATA_SIZE=0x83FFDB8`, `CHUNK_MAP=0x58571B` (64x64 u16 -> slot de
  almacenamiento), `PART_COUNT=0x58771F`, `GRID=0x23FFEDC`,
  `CHUNK_BYTES=0x20000*3`, celda de 3 B con block id en 11 bits.
* `berichan/PokoHex`, `PokoHex.Core/Save/StageSave.cs`: `GetCellOffset` =
  `GRID + (slot*0x20000 + ((y<<10)|((z&31)<<5)|(x&31))) * 3`, con
  `x,z < 2048`, `y < 128` y `slot == 0xFFFF` para chunk no asignado.

Medido en 3.0.0 (dump `nup_dump/base/romfs` de Recompia 0.25.5 y su save):
la cabecera, el cuerpo zlib de 138.411.448 B y estas constantes son las
mismas que en 2.0.1a; las cuatro zonas del save 3.0.0 (G00/STGDAT01..03 y
B00/STGDAT01) se recorren con ellas sin salir del payload.

Este modulo **no conoce el save real**: `open()` valida el fichero que se le
pase y `write_zone()` se niega a escribir dentro del save configurado
(`PKP_SAVE`) salvo bandera explicita del guarda de `save/writer.py`.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import time
import zlib
from dataclasses import dataclass, field

from .. import paths
from ..save import zones
from . import writer

GRID = 0x23FFEDC
CHUNK_MAP = 0x58571B
CHUNK_COUNT = 0x58771B
PART_COUNT = 0x58771F
CHUNK_CELLS = 0x20000
CHUNK_BYTES = CHUNK_CELLS * 3
CELL_SIZE = 3
ID_MASK = 0x7FF
AIR = 0
BEDROCK = 1
OBJECT = 0x7FF
PLAYER_FLAG = 0x200 << 11
MAX_PARTS = 0xC8000
ZONE_RE = re.compile(r"^STGDAT(\d{2})\.BIN$", re.IGNORECASE)


class GridError(ValueError):
    """Geometria o contenido de rejilla fuera de lo medido."""


@dataclass
class ZoneGrid:
    """Un STGDATnn abierto (payload crudo descomprimido) con su tabla de chunks."""

    name: str
    page: str
    payload: bytes
    path: str = ""
    raw: bytes | None = None
    synthetic: bool = False
    index: int = 0
    md5: str = ""
    slots: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        m = ZONE_RE.match(self.name)
        self.index = int(m.group(1)) if m else self.index
        if not self.slots:
            cmap = struct.unpack_from("<4096H", self.payload, CHUNK_MAP)
            self.slots = tuple(i for i, s in enumerate(cmap) if s != 0xFFFF)
        if not self.md5:
            self.md5 = hashlib.md5(self.payload).hexdigest()

    @classmethod
    def open(cls, path: str, page: str = "") -> "ZoneGrid":
        """Lee y valida la cabecera y el cuerpo zlib de un STGDATnn."""
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isfile(path):
            raise GridError("no existe el fichero de zona %s" % path)
        raw = open(path, "rb").read()
        if len(raw) <= zones.ZONE_HEADER_SIZE:
            raise GridError("%s: %d B, menos que la cabecera de %d B"
                            % (path, len(raw), zones.ZONE_HEADER_SIZE))
        magic, version = struct.unpack_from("<II", raw, 0)
        if magic != 0x31227687 or version != 0x0300018B:
            raise GridError("%s: magic/version %#010x/%#010x no son de STGDAT 2.0.1"
                            % (path, magic, version))
        declared = struct.unpack_from("<i", raw, 0x10)[0]
        if not zones.ZONE_HEADER_SIZE < declared <= len(raw):
            raise GridError("%s: longitud declarada %d fuera de rango"
                            % (path, declared))
        try:
            payload = zlib.decompress(raw[zones.ZONE_HEADER_SIZE:declared])
        except zlib.error as exc:
            raise GridError("%s: cuerpo zlib invalido (%s)" % (path, exc)) from exc
        if len(payload) != zones.ZONE_PAYLOAD_SIZE:
            raise GridError("%s: cuerpo crudo de %d B, se esperaban %d"
                            % (path, len(payload), zones.ZONE_PAYLOAD_SIZE))
        count = struct.unpack_from("<i", payload, CHUNK_COUNT)[0]
        cmap = struct.unpack_from("<4096H", payload, CHUNK_MAP)
        used = [i for i, s in enumerate(cmap) if s != 0xFFFF]
        if not 1 <= count <= 256 or len(used) != count:
            raise GridError("%s: %d chunks declarados, %d en el mapa de chunks"
                            % (path, count, len(used)))
        name = os.path.basename(path)
        return cls(name=name, page=page or os.path.basename(os.path.dirname(path)),
                   payload=payload, path=path, raw=raw,
                   md5=hashlib.md5(raw).hexdigest(), slots=tuple(used))

    # -- geometria ---------------------------------------------------------
    def slot_of(self, x: int, y: int, z: int) -> int:
        if not (0 <= x < 2048 and 0 <= y < 128 and 0 <= z < 2048):
            raise GridError("celda (%d,%d,%d) fuera de la rejilla 2048x128x2048"
                            % (x, y, z))
        cmap = struct.unpack_from("<4096H", self.payload, CHUNK_MAP)
        slot = cmap[(z >> 5) * 64 + (x >> 5)]
        if slot == 0xFFFF:
            raise GridError("(%d,%d,%d): chunk no asignado en esta zona" % (x, y, z))
        return slot

    def cell_offset(self, x: int, y: int, z: int) -> int:
        slot = self.slot_of(x, y, z)
        local = (y << 10) | ((z & 31) << 5) | (x & 31)
        at = GRID + (slot * CHUNK_CELLS + local) * CELL_SIZE
        if at + CELL_SIZE > len(self.payload):
            raise GridError("celda (%d,%d,%d) acaba fuera del payload" % (x, y, z))
        return at

    def get_cell(self, x: int, y: int, z: int) -> int:
        at = self.cell_offset(x, y, z)
        return int.from_bytes(self.payload[at:at + CELL_SIZE], "little")

    def grid_slice(self) -> bytes:
        return self.payload[GRID:GRID + len(self.slots) * CHUNK_BYTES]

    def grid_md5(self) -> str:
        return hashlib.md5(self.grid_slice()).hexdigest()

    def part_count(self) -> int:
        return struct.unpack_from("<i", self.payload, PART_COUNT)[0]

    def evidence(self) -> dict:
        """Solo cifras y digests: ningun dato del juego (D-020)."""
        return {"zone": self.name, "page": self.page, "raw_md5": self.md5,
                "grid_md5": self.grid_md5(), "chunks": len(self.slots),
                "grid_cells": len(self.slots) * CHUNK_CELLS,
                "part_count": self.part_count()}


@dataclass
class ZoneWriteResult:
    target: str
    dry_run: bool
    md5_before: str
    md5_after: str = ""
    grid_md5_before: str = ""
    grid_md5_after: str = ""
    roundtrip_ok: bool = False
    payload_diff: int = 0
    wrote: bool = False
    unchanged: bool = False
    backup: str = ""
    manifest: str = ""
    notes: list[str] = field(default_factory=list)

    def undo_commands(self) -> list[str]:
        return (["pkp save undo %s --yes" % self.backup] if self.backup else [])

    def as_dict(self) -> dict:
        return {"target": self.target, "dry_run": self.dry_run,
                "md5_before": self.md5_before, "md5_after": self.md5_after,
                "grid_md5_before": self.grid_md5_before,
                "grid_md5_after": self.grid_md5_after,
                "roundtrip_ok": self.roundtrip_ok, "wrote": self.wrote,
                "unchanged": self.unchanged, "backup": self.backup,
                "manifest": self.manifest, "undo": self.undo_commands(),
                "notes": list(self.notes)}


def build_zone_raw(zone: ZoneGrid, new_payload: bytes, *, level: int = 1,
                   memlevel: int = 8) -> bytes:
    """Cabecera original + zlib + cola original; actualiza la longitud en +0x10."""
    if len(new_payload) != len(zone.payload):
        raise GridError("el payload nuevo mide %d B y el original %d B"
                        % (len(new_payload), len(zone.payload)))
    head = bytearray(zone.raw[:zones.ZONE_HEADER_SIZE]) if zone.raw else bytearray(zones.ZONE_HEADER_SIZE)
    if len(head) < zones.ZONE_HEADER_SIZE:
        head.extend(b"\x00" * (zones.ZONE_HEADER_SIZE - len(head)))
    if not zone.raw:
        struct.pack_into("<II", head, 0, 0x31227687)
        struct.pack_into("<I", head, 4, 0x0300018B)
    tail = zone.raw[struct.unpack_from("<i", zone.raw, 0x10)[0]:] if zone.raw else b""
    comp = zlib.compressobj(level, zlib.DEFLATED, 15, memlevel,
                            zlib.Z_DEFAULT_STRATEGY)
    stream = comp.compress(new_payload) + comp.flush()
    struct.pack_into("<i", head, 0x10, zones.ZONE_HEADER_SIZE + len(stream))
    return bytes(head) + stream + tail


def write_zone(zone: ZoneGrid, new_payload: bytes, target: str, *,
               dry_run: bool = True, level: int = 1, memlevel: int = 8) -> ZoneWriteResult:
    """Escribe una zona en una COPIA. Sin `dry_run=False` no toca el disco."""
    target = os.path.abspath(os.path.expanduser(target))
    paths.guard_writable(target)
    if writer.is_live_save(target):
        raise writer.SaveReadOnlyError(
            "destino dentro del save configurado (solo lectura): %s\n"
            "  copia la zona a una carpeta de trabajo y pasa --save <copia>"
            % target)
    result = ZoneWriteResult(target=target, dry_run=dry_run,
                             md5_before=zone.md5,
                             grid_md5_before=zone.grid_md5())
    if new_payload == zone.payload:
        result.unchanged = True
        result.md5_after = zone.md5
        result.grid_md5_after = zone.grid_md5()
        result.roundtrip_ok = True
        result.notes.append("sin cambios en la rejilla: el fichero no se toca")
        return result
    raw = build_zone_raw(zone, new_payload, level=level, memlevel=memlevel)
    streamed = zlib.decompress(
        raw[zones.ZONE_HEADER_SIZE:struct.unpack_from("<i", raw, 0x10)[0]])
    result.roundtrip_ok = streamed == new_payload
    if not result.roundtrip_ok:
        raise GridError("el fichero reconstruido no descomprime al payload pedido; "
                        "no se escribe nada")
    result.payload_diff = sum(a != b for a, b in zip(zone.payload, new_payload))
    result.grid_md5_after = hashlib.md5(
        new_payload[GRID:GRID + len(zone.slots) * CHUNK_BYTES]).hexdigest()
    result.md5_after = hashlib.md5(raw).hexdigest()
    if dry_run:
        result.notes.append("dry-run: no se ha escrito nada")
        return result
    outdir = writer.backup_dir()
    os.makedirs(outdir, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(outdir, "%s-%s" % (stamp, zone.name))
    n = 1
    while os.path.exists(backup):
        backup = os.path.join(outdir, "%s-%s-%d" % (stamp, zone.name, n))
        n += 1
    if os.path.exists(target):
        writer.shutil.copy2(target, backup)
    else:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(backup, "wb") as fh:
            fh.write(zone.raw or raw)
    result.backup = backup
    with open(target, "wb") as fh:
        fh.write(raw)
    result.wrote = True
    result.md5_after = writer.md5_file(target)
    manifest = backup + ".json"
    with open(manifest, "w", encoding="utf-8") as fh:
        json.dump({"zone": zone.name, "target": target, "backup": backup,
                   "md5_before": result.md5_before, "md5_after": result.md5_after,
                   "grid_md5_before": result.grid_md5_before,
                   "grid_md5_after": result.grid_md5_after,
                   "roundtrip_ok": result.roundtrip_ok,
                   "undo": result.undo_commands(), "when": stamp},
                  fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    result.manifest = manifest
    return result
