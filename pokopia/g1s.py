"""Lectura y escritura de paquetes `g1s` del contenedor principal.

**Que es un `g1s`:** un shader compilado del motor KTGL, no un mapa ni un tile.
Cabecera medida `_S2G` + `7000` en 26.137/26.137 entradas de los `.fdata`,
nombre de 32 B en `+0x10` y `totalSize` en `+0x08` (docs/G1S-Y-G1N.md §3).
En `LD_C0_R.BIN` hay 129 mas, agrupadas en cuatro entradas con
`u32 count | (u32 offset, u32 size) × count | payloads contiguos`
(ibidem §7; re-medido en informes/lote-d/mediciones-pre.txt).

**Lo que este modulo SI hace:** leer el paquete, reconstruirlo byte a byte,
y cambiar el nombre del shader (32 B en `+0x10` rellenos de NUL).
**Lo que NO hace:** interpretar bytecode de GPU, editar tiles, ni afirmar que
el juego carga el resultado. `g1s` no contiene mapas ni hashes de modelos o
texturas (docs/G1S-Y-G1N.md §5). La colocacion de objetos en el mundo no esta
en el contenedor principal; no se puede ofrecer `EditMap` desde aqui.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

MAGIC = b"_S2G"
VERSION = b"7000"
NAME_OFFSET = 0x10
NAME_SIZE = 32
MIN_SIZE = 0x40


class G1sError(ValueError):
    """El payload no cuadra con el formato medido."""


@dataclass
class Shader:
    """Un payload `_S2G7000`; `data` se mantiene mutable para editar el nombre."""

    data: bytearray
    size: int

    @property
    def name(self) -> bytes:
        return bytes(self.data[NAME_OFFSET:NAME_OFFSET + NAME_SIZE])


@dataclass
class Package:
    """Los shaders de una entrada del contenedor, en el orden de la tabla."""

    shaders: list[Shader] = field(default_factory=list)

    def names(self) -> list[bytes]:
        return [s.name.split(b"\x00", 1)[0] for s in self.shaders]


def parse_shader(data: bytes) -> Shader:
    if len(data) < MIN_SIZE:
        raise G1sError("payload de %d B, minimo %d B" % (len(data), MIN_SIZE))
    if data[0:4] != MAGIC or data[4:8] != VERSION:
        raise G1sError("magic/version incorrectos: %r" % (data[0:8],))
    total = struct.unpack_from("<I", data, 8)[0]
    if total != len(data):
        raise G1sError("totalSize %d != payload de %d B" % (total, len(data)))
    return Shader(bytearray(data), len(data))


def parse_package(blob: bytes) -> Package:
    if len(blob) < 4 + 8:
        raise G1sError("paquete de %d B, demasiado corto" % len(blob))
    count = struct.unpack_from("<I", blob, 0)[0]
    if count == 0 or 4 + 8 * count > len(blob):
        raise G1sError("count=%d no cabe en %d B" % (count, len(blob)))
    pos = 4 + 8 * count
    shaders: list[Shader] = []
    for i in range(count):
        off, size = struct.unpack_from("<II", blob, 4 + 8 * i)
        if off != pos:
            raise G1sError("shader %d: offset %d, esperaba contiguo %d" % (i, off, pos))
        if size < MIN_SIZE or off + size > len(blob):
            raise G1sError("shader %d: size %d fuera de rango" % (i, size))
        shaders.append(parse_shader(blob[off:off + size]))
        pos += size
    if pos != len(blob):
        raise G1sError("el paquete acaba en %d B, la tabla dice %d" % (len(blob), pos))
    return Package(shaders)


def pack_package(package: Package) -> bytes:
    """Reconstruye el paquete con la misma tabla de offsets y sizes."""
    count = len(package.shaders)
    if count == 0:
        raise G1sError("paquete vacio")
    pos = 4 + 8 * count
    out = bytearray(struct.pack("<I", count))
    for shader in package.shaders:
        if len(shader.data) != shader.size:
            raise G1sError("el payload cambio de longitud: %d != %d"
                           % (len(shader.data), shader.size))
        # revalidar la cabecera por si el llamante manipulo `data` a mano
        parse_shader(bytes(shader.data))
        out += struct.pack("<II", pos, shader.size)
        pos += shader.size
    for shader in package.shaders:
        out += shader.data
    return bytes(out)


def set_shader_name(package: Package, index: int, name: bytes) -> None:
    """Sustituye el nombre de 32 B en `+0x10`; el resto del payload no cambia."""
    if not 0 <= index < len(package.shaders):
        raise G1sError("indice %d fuera de rango (%d shaders)"
                       % (index, len(package.shaders)))
    if isinstance(name, str):
        name = name.encode("ascii")
    if not isinstance(name, bytes):
        raise G1sError("el nombre debe ser bytes o str ASCII")
    if len(name) > NAME_SIZE or b"\x00" in name:
        raise G1sError("el nombre debe tener <= %d B y sin NUL internos" % NAME_SIZE)
    try:
        name.decode("ascii")
    except UnicodeDecodeError as exc:
        raise G1sError("el nombre debe ser ASCII") from exc
    packed = name.ljust(NAME_SIZE, b"\x00")
    shader = package.shaders[index]
    shader.data[NAME_OFFSET:NAME_OFFSET + NAME_SIZE] = packed
