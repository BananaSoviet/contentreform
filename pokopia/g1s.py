"""Lectura y escritura de paquetes `g1s` del contenedor principal.

**Que es un `g1s`:** un shader compilado del motor KTGL, no un mapa ni un tile.
En el contenedor 3.0.0 hay 6 paquetes con 132 shaders y 3.831.492 B (medido
2026-12-23, t_4f9ec572; cifras en docs/CENSO-3.0.0.md). Cabecera `_S2G` +
version `7000`, `totalSize` en `+0x08`, flags u32 en `+0x0c` (0x00100003 en
132/132), nombre de 32 B en `+0x10` relleno de NUL y bytecode opaco desde
`+0x30`. El paquete es `u32 count | (u32 offset, u32 size) x count | payloads
contiguos`.

**Lo que este modulo SI hace:** leer el paquete, reconstruirlo byte a byte,
validar el modelo antes de emitir y cambiar el nombre del shader (32 B en
`+0x10` rellenos de NUL).
**Lo que NO hace:** interpretar bytecode de GPU, editar tiles, ni afirmar que
el juego carga el resultado. La colocacion de objetos en el mundo no esta en
el contenedor principal; no se puede ofrecer `EditMap` desde aqui.

El cuerpo del shader se conserva como bytes opacos; no se interpreta su
bytecode. `flags` se guarda como campo (no se fija a un valor para no rechazar
shaders de otro build): el valor 0x00100003 es una medida de esta copia.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field

MAGIC = b"_S2G"
VERSION = b"7000"
FLAGS_OFFSET = 0x0C
NAME_OFFSET = 0x10
NAME_SIZE = 32
HEADER_SIZE = 0x30          # 0x10 + 32 B de nombre
MIN_SIZE = 0x40


class G1sError(ValueError):
    """El payload no cuadra con el formato medido."""


@dataclass
class Shader:
    """Un payload `_S2G7000` descompuesto en cabecera, nombre y cuerpo opaco."""

    flags: int
    name: bytes                 # exactamente NAME_SIZE bytes, relleno de NUL
    body: bytes                 # bytecode opaco desde +0x30

    @property
    def version(self) -> bytes:
        return VERSION

    @property
    def size(self) -> int:
        return HEADER_SIZE + len(self.body)

    @property
    def data(self) -> bytearray:
        """Bytes completos del shader (copia; mutarla no cambia el modelo)."""
        return bytearray(self.to_bytes())

    def to_bytes(self) -> bytes:
        return (MAGIC + VERSION + struct.pack("<II", self.size, self.flags)
                + self.name + self.body)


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
        raise G1sError("magic/version incorrectos: %r" % (bytes(data[0:8]),))
    total, flags = struct.unpack_from("<II", data, 8)
    if total != len(data):
        raise G1sError("totalSize %d != payload de %d B" % (total, len(data)))
    name = bytes(data[NAME_OFFSET:NAME_OFFSET + NAME_SIZE])
    body = bytes(data[HEADER_SIZE:])
    return Shader(flags=flags, name=name, body=body)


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


def validar_shader(shader: Shader) -> list[str]:
    """Problemas estructurales del modelo de un shader; lista vacia = valido."""
    problemas: list[str] = []
    if len(shader.name) != NAME_SIZE:
        problemas.append("nombre de %d B, esperaba %d" % (len(shader.name), NAME_SIZE))
        return problemas
    cuerpo_nombre = shader.name.split(b"\x00", 1)[0]
    if shader.name[len(cuerpo_nombre):].strip(b"\x00") != b"":
        problemas.append("el nombre tiene bytes tras el NUL")
    try:
        cuerpo_nombre.decode("ascii")
    except UnicodeDecodeError:
        problemas.append("el nombre no es ASCII")
    if not isinstance(shader.flags, int) or not 0 <= shader.flags <= 0xFFFFFFFF:
        problemas.append("flags fuera de u32: %r" % (shader.flags,))
    return problemas


def validar(package: Package) -> list[str]:
    """Problemas del paquete (modelo); lista vacia = se puede empaquetar."""
    if not package.shaders:
        return ["paquete vacio"]
    problemas: list[str] = []
    for i, shader in enumerate(package.shaders):
        for p in validar_shader(shader):
            problemas.append("shader %d: %s" % (i, p))
        if shader.size < MIN_SIZE:
            problemas.append("shader %d: size %d < %d" % (i, shader.size, MIN_SIZE))
    return problemas


def pack_package(package: Package) -> bytes:
    """Reconstruye el paquete desde el modelo; valida antes de emitir bytes."""
    problemas = validar(package)
    if problemas:
        raise G1sError("; ".join(problemas))
    count = len(package.shaders)
    pos = 4 + 8 * count
    out = bytearray(struct.pack("<I", count))
    for shader in package.shaders:
        data = shader.to_bytes()
        out += struct.pack("<II", pos, len(data))
        pos += len(data)
    for shader in package.shaders:
        out += shader.to_bytes()
    return bytes(out)


def rebuild(package: Package) -> bytes:
    """Alias del escritor con el nombre usado por los demas lectores del kit."""
    return pack_package(package)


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
    package.shaders[index].name = name.ljust(NAME_SIZE, b"\x00")
