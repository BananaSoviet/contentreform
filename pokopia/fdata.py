#!/usr/bin/env python3
"""Lector y escritor minimo de los contenedores `.fdata` del romfs (PDRK/IDRK).

Los `.fdata` son 24 ficheros del romfs (5,06 GB en el build 655360) que hasta
ahora eran caja negra: dentro van las escenas, las texturas, los sonidos y las
bases de objetos (`kidsobjdb`). Este modulo recorRe sus cabeceras, clasifica cada
entrada por `type_ktid` y descomprime su payload.

Formato (medido sobre el dump v2.0.1a; ver
`FDATA-PDRK-DESCIFRADO-2026-11-08.md` en el proyecto `dev/Switch2`):

    PDRK0000            (8 B)  magic
    u32 = 0x10          (4 B)  tamano de cabecera
    u32 = 0             (4 B)
    --- a partir de 0x10, entradas concatenadas, cada una alineada a 16 B ---
    IDRK0000            (8 B)  magic
    <3Q>                       entry_size, compressed_size, uncompressed_size
    <4I>                       entry_type, name_hash, type_ktid, flags
    metadata            (entry_size - compressed_size - 0x30) B
    datos:
      compressed_size == uncompressed_size -> crudo, tal cual
      si no, en trozos hasta llenar uncompressed_size:
         flags & 0x100000:  zsize = <I>            (4 B)   # modo FETH
         else:              zsize = <H> + 8 B      (10 B)  # lo normal aqui
         chunk = zlib.decompress(zsize bytes)

**Los tres tamanos son `u64`.** Leidos como `u32` el campo de 10 B del trozo
queda invisible y no descomprime nada: es la trampa que costo una hora y la
razon de que `tests/test_fdata.py` la fije con una entrada de mas de 4 GiB
declarada por campos.

Procedencia del formato (documentado por la comunidad, contrastado con el dump,
sin codigo copiado): `eArmada8/yumia_fdata_tools` -> `yumia_mod_lib.py`
(`read_fdata_file`, `read_fdata_for_idrk_information`), `bnnm/vgm-tools`
(`koei_rdb_fdata_file.bms`) y `DeathChaos25/fdata_dump`.

Solo stdlib. **Leer es lo de por defecto**: ninguna funcion de lectura escribe.
La escritura vive al final del modulo (`write_entry`, `repack`, `inject`) y solo
corre si se pide; `repack` pasa por `paths.guard_writable()`, asi que el dump del
juego sigue siendo de solo lectura por construccion. Forma de escritura, limites
y medidas en `docs/ESCRITURA-FDATA.md`.
"""

from __future__ import annotations

import hashlib
import os
import struct
import zlib
from dataclasses import dataclass
from typing import Iterable, Iterator

PDRK_MAGIC = b"PDRK0000"
IDRK_MAGIC = b"IDRK0000"

#: Cabecera del contenedor: magic + 2 x u32 (tamano de cabecera, ceros).
FDATA_HEADER_SIZE = 0x10

#: Cabecera de una entrada: magic + 3 x u64 + 4 x u32.
ENTRY_HEADER_SIZE = 0x30

#: Alineacion de cada entrada dentro del fichero.
ENTRY_ALIGN = 0x10

#: Flag que cambia el tamano del campo `zsize` de cada trozo (modo "FETH").
FETH_FLAG = 0x100000

#: Sufijo de los ficheros que trata este modulo.
FDATA_SUFFIX = ".fdata"

#: Cabecera de entrada ya decodificada: 8 + 3*8 + 4*4 = 48 B.
ENTRY_HEADER = struct.Struct("<8s3Q4I")

#: Tabla `type_ktid` -> nombre, tomada de `yumia_mod_lib.py` (eArmada8) y
#: contrastada con el dump: los 26 tipos que aparecen aqui salen nombrados.
KTID_TYPES: dict[int, str] = {
    0x0BD05B27: "mit",
    0x0D34474D: "srst",
    0x133D2C3B: "sid",
    0x17614AF5: "g1mx",
    0x1AB40AE8: "oid",
    0x1FDCAA40: "kidstask",
    0x20A6A0BB: "kidsobjdb",
    0x27BC54B7: "rigbin",
    0x2BCC0C02: "g1frani",
    0x4D0102AC: "g1em",
    0x4F16D0EF: "kts",
    0x5153729B: "mtl",
    0x54738C76: "g1co",
    0x5599AA51: "kscl",
    0x563BDEF1: "g1m",
    0x56D8DEDA: "sid",
    0x56EFE45C: "grp",
    0x5C3E543C: "swg",
    0x6DBD6EA6: "mit",
    0x6FA91671: "g1a",
    0x757347E0: "bpo",
    0x786DCD84: "g1n",
    0x79C724C2: "g1p",
    0x7BCD279F: "g1s",
    0x82945A44: "lsqtree",
    0x8E39AA37: "ktid",
    0x9CB3A4B6: "oidex",
    0xA027E46B: "mov",
    0xA8D88566: "g1cox",
    0xAD57EBBA: "g1t_new",
    0xAFBEC60C: "g1t",
    0xB097D41F: "g1e",
    0xB0A14534: "sgcbin",
    0xB1630F51: "kidsrender",
    0xB340861A: "mtl",
    0xBBD39F2D: "srsa",
    0xBBF9B49D: "grp",
    0xBE144B78: "ktid",
    0xBF6B52C7: "name",
    0xD7F47FB1: "efpl",
    0xDBCB74A9: "oid",
    0xE6A3C3BB: "oidex",
    0xED410290: "kts",
    0xF13845EF: "sclshape",
    0xF20DE437: "texinfo",
}


class FdataError(Exception):
    """El `.fdata` no se puede leer con este formato. `exit_code` lo fija la CLI."""

    exit_code = 1


class FdataFormatError(FdataError):
    """Los bytes no siguen el formato PDRK/IDRK (firma, alineacion, trozo)."""


class FdataTruncatedError(FdataFormatError):
    """El fichero acaba antes de donde dicen sus propios campos."""


def align_up(value: int, alignment: int = ENTRY_ALIGN) -> int:
    """Sube `value` al siguiente multiplo de `alignment`."""
    resto = value % alignment
    return value if resto == 0 else value + (alignment - resto)


def type_name(ktid: int) -> str:
    """Nombre corto del tipo, o su hex si es uno de los que aun no tiene nombre."""
    return KTID_TYPES.get(ktid, "0x%08x" % ktid)


def parse_type(text: str) -> int:
    """Acepta `kidsobjdb` o `0x20a6a0bb`; devuelve el `type_ktid`."""
    limpio = text.strip().lower()
    if limpio.startswith("0x"):
        try:
            return int(limpio, 16)
        except ValueError:
            raise FdataError("tipo no interpretable como hex: %r" % text) from None
    for ktid, nombre in KTID_TYPES.items():
        if nombre == limpio:
            return ktid
    raise FdataError(
        "tipo desconocido: %r\n"
        "  se acepta un nombre de %s o un hex tipo 0x20a6a0bb"
        % (text, ", ".join(sorted(set(KTID_TYPES.values())))))


@dataclass(frozen=True)
class Entry:
    """Cabecera de una entrada IDRK, con su posicion dentro del fichero."""

    offset: int
    entry_size: int
    compressed_size: int
    uncompressed_size: int
    entry_type: int
    name_hash: int
    type_ktid: int
    flags: int

    @property
    def type_name(self) -> str:
        return type_name(self.type_ktid)

    @property
    def metadata_size(self) -> int:
        """Bytes entre la cabecera y los datos (lo que el juego no documenta)."""
        size = self.entry_size - self.compressed_size - ENTRY_HEADER_SIZE
        if size < 0:
            raise FdataFormatError(
                "entrada en 0x%x: entry_size %d < compressed_size %d + 0x30"
                % (self.offset, self.entry_size, self.compressed_size))
        return size

    @property
    def data_offset(self) -> int:
        return self.offset + ENTRY_HEADER_SIZE + self.metadata_size

    @property
    def end_offset(self) -> int:
        """Offset de la entrada siguiente: fin declarado, alineado a 16 B."""
        return align_up(self.offset + self.entry_size)

    @property
    def is_compressed(self) -> bool:
        return self.compressed_size != self.uncompressed_size

    @property
    def chunk_header_size(self) -> int:
        return 4 if self.flags & FETH_FLAG else 10

    def as_dict(self) -> dict:
        return {
            "offset": self.offset,
            "type": self.type_name,
            "type_ktid": "0x%08x" % self.type_ktid,
            "entry_size": self.entry_size,
            "compressed_size": self.compressed_size,
            "uncompressed_size": self.uncompressed_size,
            "name_hash": "0x%08x" % self.name_hash,
            "entry_type": self.entry_type,
            "flags": self.flags,
            "metadata_size": self.metadata_size,
        }


def iter_entries(path: str) -> Iterator[Entry]:
    """Recorre las cabeceras de un `.fdata` sin descomprimir nada (barato).

    Es lo que usa `pkp fdata stat`: 79.710 cabeceras en unos segundos.
    """
    total = os.path.getsize(path)
    with open(path, "rb", buffering=0) as fh:
        head = fh.read(FDATA_HEADER_SIZE)
        if len(head) < FDATA_HEADER_SIZE:
            raise FdataFormatError(
                "%s: %d B, no llega a la cabecera PDRK de %d B"
                % (path, total, FDATA_HEADER_SIZE))
        if head[:8] != PDRK_MAGIC:
            raise FdataFormatError(
                "%s: no empieza por PDRK0000 (empieza por %r)" % (path, head[:8]))
        header_size = struct.unpack_from("<I", head, 8)[0]
        if header_size < FDATA_HEADER_SIZE:
            raise FdataFormatError(
                "%s: cabecera de %d B, menor que la firma" % (path, header_size))
        pos = header_size
        while pos + ENTRY_HEADER_SIZE <= total:
            fh.seek(pos)
            raw = fh.read(ENTRY_HEADER_SIZE)
            if len(raw) < ENTRY_HEADER_SIZE:
                raise FdataTruncatedError(
                    "%s: entrada en 0x%x cortada (%d de %d B)"
                    % (path, pos, len(raw), ENTRY_HEADER_SIZE))
            (magic, entry_size, cmp_size, unc_size,
             entry_type, name_hash, type_ktid, flags) = ENTRY_HEADER.unpack(raw)
            if magic != IDRK_MAGIC:
                raise FdataFormatError(
                    "%s: en 0x%x se esperaba IDRK0000 y hay %r" % (path, pos, magic))
            if entry_size < ENTRY_HEADER_SIZE:
                raise FdataFormatError(
                    "%s: entrada en 0x%x con entry_size %d (minimo 0x30)"
                    % (path, pos, entry_size))
            entry = Entry(pos, entry_size, cmp_size, unc_size,
                          entry_type, name_hash, type_ktid, flags)
            yield entry
            siguiente = entry.end_offset
            if siguiente <= pos:  # pragma: no cover - cubierto por entry_size >= 0x30
                raise FdataFormatError(
                    "%s: la entrada en 0x%x no avanza (fin 0x%x)"
                    % (path, pos, siguiente))
            pos = siguiente


def read_entry(fh, entry: Entry, limit: int | None = None) -> bytes:
    """Descomprime el payload de `entry`. `fh` es el `.fdata` ya abierto en rb.

    `limit` corta en cuanto el payload descomprimido llega a esos bytes: sirve
    para leer solo la cabecera de miles de entradas (censo de animaciones) sin
    descomprimir los 697 MB enteros. No valida el tamano final en ese caso.
    """
    if not entry.is_compressed:
        fh.seek(entry.data_offset)
        data = fh.read(entry.uncompressed_size if limit is None
                       else min(limit, entry.uncompressed_size))
        if limit is None and len(data) != entry.uncompressed_size:
            raise FdataTruncatedError(
                "entrada 0x%08x en 0x%x: cruda, se esperaban %d B y hay %d"
                % (entry.name_hash, entry.offset, entry.uncompressed_size, len(data)))
        return data

    fh.seek(entry.data_offset)
    blob = fh.read(entry.compressed_size)
    if len(blob) != entry.compressed_size:
        raise FdataTruncatedError(
            "entrada 0x%08x en 0x%x: se esperaban %d B comprimidos y hay %d"
            % (entry.name_hash, entry.offset, entry.compressed_size, len(blob)))

    cabecera = entry.chunk_header_size
    salida = bytearray()
    pos = 0
    while len(salida) < entry.uncompressed_size:
        if pos + cabecera > len(blob):
            raise FdataTruncatedError(
                "entrada 0x%08x en 0x%x: sin cabecera de trozo en +0x%x (%d B fuera)"
                % (entry.name_hash, entry.offset, pos, len(salida)))
        if entry.flags & FETH_FLAG:
            zsize = struct.unpack_from("<I", blob, pos)[0]
        else:
            zsize = struct.unpack_from("<H", blob, pos)[0]
        pos += cabecera
        if pos + zsize > len(blob):
            raise FdataTruncatedError(
                "entrada 0x%08x en 0x%x: trozo de %d B en +0x%x se sale del payload"
                % (entry.name_hash, entry.offset, zsize, pos))
        try:
            trozo = zlib.decompress(blob[pos:pos + zsize])
        except zlib.error as exc:
            raise FdataFormatError(
                "entrada 0x%08x en 0x%x: el trozo en +0x%x no descomprime (%s)"
                % (entry.name_hash, entry.offset, pos, exc)) from None
        pos += zsize
        salida += trozo
        if limit is not None and len(salida) >= limit:
            return bytes(salida[:limit])
    if limit is None and len(salida) != entry.uncompressed_size:
        raise FdataFormatError(
            "entrada 0x%08x en 0x%x: los trozos dan %d B y se declaran %d"
            % (entry.name_hash, entry.offset, len(salida), entry.uncompressed_size))
    return bytes(salida)


def read_entry_from(path: str, entry: Entry) -> bytes:
    """Igual que `read_entry`, abriendo y cerrando el fichero."""
    with open(path, "rb", buffering=0) as fh:
        return read_entry(fh, entry)


def find_fdata(root: str) -> list[str]:
    """Todos los `.fdata` bajo `root` (recursivo), ordenados y sin duplicados."""
    if os.path.isfile(root):
        if not root.lower().endswith(FDATA_SUFFIX):
            raise FdataError("no es un .fdata: %s" % root)
        return [root]
    if not os.path.isdir(root):
        raise FdataError("no existe la carpeta: %s" % root)
    hallados: list[str] = []
    for carpeta, _, ficheros in os.walk(root):
        for nombre in ficheros:
            if nombre.lower().endswith(FDATA_SUFFIX):
                hallados.append(os.path.join(carpeta, nombre))
    if not hallados:
        raise FdataError(
            "no hay ningun %s bajo %s\n"
            "  apunta a la carpeta romfs del juego (contiene motor_asset_re/...)"
            % (FDATA_SUFFIX, root))
    return sorted(hallados)


@dataclass(frozen=True)
class TypeCount:
    """Una fila de `pkp fdata stat`: cuantas entradas hay de un `type_ktid`."""

    ktid: int
    entries: int
    compressed: int
    uncompressed_bytes: int

    @property
    def name(self) -> str:
        return type_name(self.ktid)

    def as_dict(self) -> dict:
        return {
            "type": self.name,
            "type_ktid": "0x%08x" % self.ktid,
            "entries": self.entries,
            "compressed": self.compressed,
            "uncompressed_bytes": self.uncompressed_bytes,
        }


@dataclass(frozen=True)
class FileCount:
    """Una fila por fichero: es lo que permite detectar un `.fdata` raro."""

    path: str
    entries: int
    size: int

    def as_dict(self, root: str | None = None) -> dict:
        nombre = os.path.relpath(self.path, root) if root else self.path
        return {"file": nombre, "entries": self.entries, "size": self.size}


@dataclass(frozen=True)
class ScanResult:
    """Recuento por tipo de todos los `.fdata` de una carpeta."""

    root: str
    files: tuple[FileCount, ...]
    types: tuple[TypeCount, ...]

    @property
    def total_entries(self) -> int:
        return sum(f.entries for f in self.files)

    @property
    def total_size(self) -> int:
        return sum(f.size for f in self.files)

    def as_dict(self) -> dict:
        return {
            "root": self.root,
            "files": len(self.files),
            "entries": self.total_entries,
            "size": self.total_size,
            "types": [t.as_dict() for t in self.types],
            "per_file": [f.as_dict(self.root) for f in self.files],
        }


def scan(paths: Iterable[str], root: str | None = None) -> ScanResult:
    """Recorre solo cabeceras y agrega por `type_ktid` (sin descomprimir)."""
    ficheros: list[FileCount] = []
    entradas: dict[int, int] = {}
    comprimidas: dict[int, int] = {}
    crudo: dict[int, int] = {}
    rutas = list(paths)
    for path in rutas:
        n = 0
        for entry in iter_entries(path):
            n += 1
            entradas[entry.type_ktid] = entradas.get(entry.type_ktid, 0) + 1
            if entry.is_compressed:
                comprimidas[entry.type_ktid] = comprimidas.get(entry.type_ktid, 0) + 1
            crudo[entry.type_ktid] = crudo.get(entry.type_ktid, 0) + entry.uncompressed_size
        ficheros.append(FileCount(path, n, os.path.getsize(path)))
    tipos = tuple(
        TypeCount(ktid, n, comprimidas.get(ktid, 0), crudo.get(ktid, 0))
        for ktid, n in sorted(entradas.items(), key=lambda kv: (-kv[1], kv[0])))
    if root is None:
        root = os.path.commonpath(rutas) if rutas else ""
    return ScanResult(root, tuple(ficheros), tipos)


def extract(reader_path: str, wanted: int, out_dir: str) -> list[tuple[Entry, str]]:
    """Escribe las entradas de tipo `wanted` como `<name_hash>.<tipo>`.

    Devuelve (entrada, ruta escrita) para que la CLI pueda informar. Volver a
    lanzarlo sobre la misma carpeta reescribe los mismos bytes (idempotente); lo
    que no hace es pisar dos entradas distintas con el mismo nombre: eso aborta.
    """
    from . import paths as pkp_paths  # local: evita ciclo al importar el paquete

    pkp_paths.guard_writable(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    escritos: list[tuple[Entry, str]] = []
    vistos: set[str] = set()
    with open(reader_path, "rb", buffering=0) as fh:
        for entry in iter_entries(reader_path):
            if entry.type_ktid != wanted:
                continue
            destino = os.path.join(
                out_dir, "0x%08x.%s" % (entry.name_hash, entry.type_name))
            if destino in vistos:
                raise FdataError(
                    "dos entradas %s con name_hash 0x%08x: %s se pisaria\n"
                    "  en el dump medido no pasa (79.710 entradas, 0 repetidas); "
                    "extrae fichero a fichero para quedarte con las dos"
                    % (entry.type_name, entry.name_hash, destino))
            vistos.add(destino)
            pkp_paths.guard_writable(destino)
            datos = read_entry(fh, entry)
            with open(destino, "wb") as salida:
                salida.write(datos)
            escritos.append((entry, destino))
    return escritos


# ---------------------------------------------------------------------------
# Escritura (contrato nuevo: se pide a mano, nunca por defecto)
# ---------------------------------------------------------------------------

#: Tamano descomprimido de cada trozo en la forma comprimida. Medido en la
#: entrada de 350.772 B del dump: 22 trozos, 21 de 16.384 B y el ultimo de 6.708.
CHUNK_SIZE = 0x4000

#: Nivel de zlib de los `.fdata` del juego. Medido: recomprimir el payload
#: original en trozos de 16.384 B a nivel 6 reproduce los 22 trozos byte a byte
#: (2.160 B frente a 2.162 del original, los 2 B de cola son relleno); nivel 9
#: acierta 0 de 22. Ojo: `LD_C0_R.BIN` usa nivel 9, no es la misma convencion.
CHUNK_ZLIB_LEVEL = 6


class FdataWriteError(FdataError):
    """No se puede escribir esa entrada, esa ruta o ese contenedor."""


@dataclass(frozen=True)
class RepackResult:
    """Lo que ha quedado en disco al reescribir un `.fdata`."""

    origen: str
    destino: str
    entries: int
    size: int
    sha256: str
    replaced: tuple[int, ...]

    def as_dict(self) -> dict:
        return {
            "source": os.path.abspath(self.origen),
            "out": os.path.abspath(self.destino),
            "entries": self.entries,
            "size": self.size,
            "sha256": self.sha256,
            "replaced": ["0x%08x" % h for h in self.replaced],
        }


@dataclass(frozen=True)
class InjectResult:
    """Resultado de `inject`: la entrada de antes, la de despues y el fichero."""

    origen: str
    destino: str
    route: str
    before: Entry
    entry_size: int
    compressed_size: int
    uncompressed_size: int
    metadata_size: int
    flags: int
    repack: RepackResult

    def as_dict(self) -> dict:
        return {
            "route": self.route,
            "source": os.path.abspath(self.origen),
            "out": os.path.abspath(self.destino),
            "name_hash": "0x%08x" % self.before.name_hash,
            "type": self.before.type_name,
            "entry_type": self.before.entry_type,
            "before": self.before.as_dict(),
            "after": {
                "offset": self.before.offset,
                "entry_size": self.entry_size,
                "compressed_size": self.compressed_size,
                "uncompressed_size": self.uncompressed_size,
                "metadata_size": self.metadata_size,
                "flags": self.flags,
            },
            "size_before": os.path.getsize(self.origen),
            "size_after": self.repack.size,
            "sha256": self.repack.sha256,
        }


def entry_metadata(path: str, entry: Entry) -> bytes:
    """Los bytes opacos entre la cabecera y los datos (`metadata_size`)."""
    if entry.metadata_size == 0:
        return b""
    with open(path, "rb", buffering=0) as fh:
        fh.seek(entry.offset + ENTRY_HEADER_SIZE)
        datos = fh.read(entry.metadata_size)
    if len(datos) != entry.metadata_size:
        raise FdataTruncatedError(
            "entrada 0x%08x en 0x%x: se esperaban %d B de metadatos y hay %d"
            % (entry.name_hash, entry.offset, entry.metadata_size, len(datos)))
    return datos


def write_entry(payload: bytes, *, metadata: bytes = b"", entry_type: int = 0,
                name_hash: int = 0, type_ktid: int = 0, flags: int = 0,
                stored: bytes | None = None) -> bytes:
    """Bytes de **una** entrada IDRK completa: cabecera + metadatos + datos.

    No escribe en disco: devuelve el bloque para que lo coloque `repack()`.

    Dos formas, las dos que el contenedor acepta (forma medida en
    `docs/ESCRITURA-FDATA.md`):

    * **cruda** (`stored=None`): los datos van tal cual y los dos tamanos
      declaran lo mismo (`compressed_size == uncompressed_size`). Es la forma
      que usan las 123 entradas crudas del dump y la que escribe la herramienta
      publica `eArmada8/yumia_fdata_tools` (GPL-3.0, citada, no copiada).
    * **comprimida-preservada** (`stored=<bytes ya comprimidos>`): se guardan
      esos bytes tal cual, sin re-trocear ni recomprimir, declarando
      `uncompressed_size = len(payload)`. Sirve para reescribir una entrada con
      su payload original comprimido.
    """
    payload = bytes(payload)
    metadata = bytes(metadata)
    if not payload:
        raise FdataWriteError("payload vacio: una entrada sin datos no es valida")
    if stored is None:
        datos = payload
        comprimido = len(payload)
    else:
        datos = bytes(stored)
        comprimido = len(datos)
        if not datos:
            raise FdataWriteError("payload comprimido vacio")
        if comprimido == len(payload):
            raise FdataWriteError(
                "los bytes comprimidos miden lo mismo que los crudos (%d B): el "
                "lector los tomaria por una entrada cruda y devolveria basura; "
                "usa la forma cruda sin `stored`" % comprimido)
    entry_size = ENTRY_HEADER_SIZE + len(metadata) + len(datos)
    for nombre, valor in (("entry_type", entry_type), ("name_hash", name_hash),
                          ("type_ktid", type_ktid), ("flags", flags)):
        if not 0 <= valor <= 0xFFFFFFFF:
            raise FdataWriteError("%s fuera de u32: %r" % (nombre, valor))
    return (IDRK_MAGIC
            + struct.pack("<3Q", entry_size, comprimido, len(payload))
            + struct.pack("<4I", entry_type, name_hash, type_ktid, flags)
            + metadata
            + datos)


#: Semillas del checksum de trozo (32 palabras de 64 bits). Publicadas por
#: `eArmada8/yumia_fdata_tools` -> `yumia_mod_lib.py::zchunk_checksum` (GPL-3.0,
#: la misma licencia que este repositorio) y contrastadas aqui contra el dump:
#: de los 178.795 trozos que hay en las 7.678 entradas comprimidas de
#: `0x738d2a35.fdata` (3.0.0), 178.795 dan el valor que lleva su cabecera.
ZCHUNK_SEEDS = struct.unpack("<32Q", bytes.fromhex(
    "d0976d0204710db3f564b89d4faf15d97786d3ff495737578ee2066fa7a26a5a"
    "40f55496ed8b85ef33571d405a987947faf12fa86af7682d0a96a7ff5666ff73"
    "4321221e77914caaf3c8bb18416f2111aad75d6c1cb92c555c09be2a6057c0bd"
    "a4c6a44026d4afa6850c498e70fa2475243f03ea4ee28750dbdffe2179647ecd"
    "9741fac8fa38997d0ddf42cf383bcba649c292e87ceac0f0a58c0bc297f25fa1"
    "151c5bab14000fa0305490a7d7d98ea68e06903172b6ccf4ec4df696897f8d9a"
    "836926573a207a855ca7ba81dbe1a87eee0fd5be99dbf9e0a7d905e50990cb96"
    "7d870d7e3ed1e7841fb57880caaab3b1acdfc5ebe8e864aae98391f1fa3986e7"))


def zchunk_checksum(datos: bytes) -> int:
    """Los 8 B que la cabecera de un trozo lleva detras del `u16 zsize`.

    No es un hash del trozo entero: las semillas eligen, con las dos primeras
    palabras del **trozo comprimido**, una ventana de 0, 8, 16 o 24 B alineada a
    8 dentro del propio trozo, y el valor es la semilla mas la suma de las
    palabras de 64 bits de esa ventana (mod 2**64). Reproduce los 178.795 trozos
    del dump (ver `ZCHUNK_SEEDS`). Se calcula sobre los bytes **comprimidos**.
    """
    n = len(datos)
    seed = ZCHUNK_SEEDS[n & 31]
    if n < 16:
        largo = n & ~7
        if n < 8:
            inicio = 0
        else:
            inicio = (seed ^ struct.unpack_from("<Q", datos, 0)[0]) % n
    else:
        v = (seed ^ struct.unpack_from("<Q", datos, 8)[0]) & 31
        largo = (v if v < n else n) & ~7
        inicio = (seed ^ struct.unpack_from("<Q", datos, 0)[0]) % n
    inicio &= ~7
    if inicio + largo > n:
        inicio = 0
    h = seed
    for i in range(inicio, inicio + largo, 8):
        h = (h + struct.unpack_from("<Q", datos, i)[0]) % (1 << 64)
    return h


def chunked_compress(payload: bytes, *, level: int = CHUNK_ZLIB_LEVEL,
                     chunk: int = CHUNK_SIZE,
                     strategy: int = zlib.Z_DEFAULT_STRATEGY) -> bytes:
    """El payload en la forma comprimida del juego (modo normal, `cmp_flag` 4).

    Por cada trozo de `chunk` B: `u16 len(zlib)`, `u64 zchunk_checksum(zlib)` y
    los bytes de zlib; al final el terminador `u16 0`. Medido: con zlib stock
    (1.3.2) y nivel 6 esto reproduce **byte a byte** los 43 trozos de las 5
    entradas g1t del dump en las que se apoya el piloto Shinydex; con zlib-ng
    los flujos son validos pero el tamano cambia (por eso `inject(route="slot")`
    prueba tambien nivel 9 antes de darse por vencido).
    """
    payload = bytes(payload)
    if chunk <= 0:
        raise FdataWriteError("trozo de %d B" % chunk)
    salida = bytearray()
    for inicio in range(0, len(payload), chunk):
        co = zlib.compressobj(level, zlib.DEFLATED, 15, 8, strategy)
        z = co.compress(payload[inicio:inicio + chunk]) + co.flush()
        salida += struct.pack("<HQ", len(z), zchunk_checksum(z)) + z
    salida += struct.pack("<H", 0)
    return bytes(salida)


def chunked_size(payload: bytes, *, level: int = CHUNK_ZLIB_LEVEL,
                 chunk: int = CHUNK_SIZE, header_size: int = 10,
                 strategy: int = zlib.Z_DEFAULT_STRATEGY) -> int:
    """Cuanto ocupa `payload` en la forma comprimida del juego (con terminador).

    Es `len(chunked_compress(payload))`; se deja aparte porque el censo suma sin
    construir el blob. `header_size` es 10 (modo normal) o 4 (modo FETH).
    """
    if chunk <= 0:
        raise FdataWriteError("trozo de %d B" % chunk)
    if header_size not in (4, 10):
        raise FdataWriteError("cabecera de trozo de %d B: no existe" % header_size)
    total = 2
    for inicio in range(0, len(payload), chunk):
        co = zlib.compressobj(level, zlib.DEFLATED, 15, 8, strategy)
        total += header_size + len(co.compress(payload[inicio:inicio + chunk]) + co.flush())
    return total


def blob_minimo(payload: bytes, *, levels: tuple[int, ...] = (CHUNK_ZLIB_LEVEL, 9),
                strategies: tuple[int, ...] = (zlib.Z_DEFAULT_STRATEGY,)
                ) -> tuple[int, bytes, int]:
    """El blob comprimido mas pequeno de `payload`: (nivel, blob, estrategia).

    Es lo que decide si `payload` cabe en la ranura de una entrada
    (`len(blob) <= entry.compressed_size`) o si hay que ampliarla con
    `inject(route="grow")`. Usa la misma rejilla que `slot_blob` y `grow_slot`:
    los niveles y estrategias en orden, y se queda el de menor tamano.
    """
    payload = bytes(payload)
    if not payload:
        raise FdataWriteError("payload vacio: una entrada sin datos no es valida")
    mejor: tuple[int, bytes, int] | None = None
    for strategy in strategies:
        for level in levels:
            blob = chunked_compress(payload, level=level, strategy=strategy)
            if mejor is None or len(blob) < len(mejor[1]):
                mejor = (level, blob, strategy)
    assert mejor is not None
    return mejor


@dataclass(frozen=True)
class SlotFit:
    """Como queda un payload comprimido dentro del hueco de una entrada."""

    blob: bytes
    level: int
    chunks: int
    relleno: int
    strategy: int = zlib.Z_DEFAULT_STRATEGY


def slot_blob(entry: Entry, payload: bytes, *,
              levels: tuple[int, ...] = (CHUNK_ZLIB_LEVEL, 9),
              strategies: tuple[int, ...] = (zlib.Z_DEFAULT_STRATEGY,)) -> SlotFit:
    """El blob comprimido de `payload` que cabe en `entry.compressed_size`.

    Prueba los niveles de zlib en `levels` de menor a mayor y devuelve el primero
    que cabe, relleno de ceros hasta el hueco exacto: asi la entrada conserva su
    `entry_size` (y con el el offset de todas las que van detras, que es lo que
    `root.rdb` y `root.rdx`). El terminador `u16 0` va antes del relleno:
    el lector del juego para al llenar `uncompressed_size` y el relleno sobra.
    `strategies` (constantes `zlib.Z_*`) se prueban en orden por cada nivel; por
    defecto solo la estandar, que es la que reproduce los flujos del juego.
    """
    if not entry.is_compressed:
        raise FdataWriteError(
            "la entrada 0x%08x es cruda: no tiene ranura comprimida donde meterse"
            % entry.name_hash)
    if entry.flags & FETH_FLAG:
        raise FdataWriteError(
            "0x%08x: `flags & 0x100000` (modo FETH, cabecera de trozo de 4 B) no "
            "esta implementado; solo el modo normal (10 B)" % entry.name_hash)
    minimo: tuple[int, int] | None = None
    for strategy in strategies:
        for level in levels:
            blob = chunked_compress(payload, level=level, strategy=strategy)
            if len(blob) <= entry.compressed_size:
                relleno = entry.compressed_size - len(blob)
                return SlotFit(blob + b"\x00" * relleno, level,
                               (len(payload) + CHUNK_SIZE - 1) // CHUNK_SIZE, relleno,
                               strategy)
            if minimo is None or len(blob) < minimo[1]:
                minimo = (level, len(blob))
    if minimo is None:
        raise FdataWriteError("sin niveles de zlib que probar")
    raise FdataWriteError(
        "no cabe en la ranura: el payload nuevo ocuparia %d B comprimido (nivel "
        "%d, trozos de %d B) y el hueco de 0x%08x son %d B; faltan %d B"
        % (minimo[1], minimo[0], CHUNK_SIZE, entry.name_hash,
           entry.compressed_size, minimo[1] - entry.compressed_size))


def slot_entry(origen: str, entry: Entry, payload: bytes, *,
               levels: tuple[int, ...] = (CHUNK_ZLIB_LEVEL, 9),
               strategies: tuple[int, ...] = (zlib.Z_DEFAULT_STRATEGY,)) -> bytes:
    """Bytes de la entrada `entry` reescrita **en su misma ranura**.

    Mismo `offset` y mismo `entry_size` que en `origen`: la cabecera, los
    metadatos y `flags` se conservan, los datos pasan a ser el blob comprimido
    de `payload` relleno hasta `entry.compressed_size`. Si los 4 primeros bytes
    de los metadatos son el crc32 de los datos viejos (es lo que llevan las
    7.711 entradas de `0x738d2a35.fdata` y las 33 crudas), se ponen al dia.
    """
    payload = bytes(payload)
    if not payload:
        raise FdataWriteError("payload vacio: una entrada sin datos no es valida")
    with open(origen, "rb", buffering=0) as fh:
        fh.seek(entry.data_offset)
        viejo = fh.read(entry.compressed_size)
    if len(viejo) != entry.compressed_size:
        raise FdataTruncatedError(
            "entrada 0x%08x en 0x%x: se esperaban %d B de datos y hay %d"
            % (entry.name_hash, entry.offset, entry.compressed_size, len(viejo)))
    fit = slot_blob(entry, payload, levels=levels, strategies=strategies)
    meta = entry_metadata(origen, entry)
    if len(meta) >= 4 and struct.unpack_from("<I", meta, 0)[0] == zlib.crc32(viejo):
        meta = struct.pack("<I", zlib.crc32(fit.blob)) + meta[4:]
    blob = write_entry(payload, metadata=meta, entry_type=entry.entry_type,
                       name_hash=entry.name_hash, type_ktid=entry.type_ktid,
                       flags=entry.flags, stored=fit.blob)
    if len(blob) != entry.entry_size:
        raise FdataWriteError(
            "0x%08x: la entrada reescrita mide %d B y la original %d B"
            % (entry.name_hash, len(blob), entry.entry_size))
    return blob


def find_entry(path: str, name_hash: int) -> Entry:
    """La entrada con ese `name_hash`, exigiendo que sea unica."""
    halladas = [e for e in iter_entries(path) if e.name_hash == name_hash]
    if not halladas:
        raise FdataWriteError(
            "0x%08x no esta en %s (%d entradas)"
            % (name_hash, path, sum(1 for _ in iter_entries(path))))
    if len(halladas) > 1:
        raise FdataWriteError(
            "0x%08x aparece %d veces en %s: no se puede elegir por hash"
            % (name_hash, len(halladas), path))
    return halladas[0]


def _validar_reemplazo(name_hash: int, blob: bytes, origen: str) -> None:
    """El bloque tiene que ser una entrada IDRK entera y con el mismo hash."""
    if len(blob) < ENTRY_HEADER_SIZE:
        raise FdataWriteError(
            "0x%08x: el bloque tiene %d B y la cabecera sola son 0x30"
            % (name_hash, len(blob)))
    (magic, entry_size, _cmp, _unc,
     _tipo, hash_bloque, _ktid, _flags) = ENTRY_HEADER.unpack_from(blob)
    if magic != IDRK_MAGIC:
        raise FdataWriteError("0x%08x: el bloque no empieza por IDRK0000" % name_hash)
    if entry_size != len(blob):
        raise FdataWriteError(
            "0x%08x: la cabecera declara entry_size %d y el bloque mide %d"
            % (name_hash, entry_size, len(blob)))
    if hash_bloque != name_hash:
        raise FdataWriteError(
            "0x%08x: el bloque trae name_hash 0x%08x" % (name_hash, hash_bloque))


def repack(origen: str, destino: str,
           reemplazos: dict[int, bytes] | None = None) -> RepackResult:
    """Reescribe `origen` en `destino` con las entradas de `reemplazos` cambiadas.

    Las entradas que no estan en `reemplazos` se copian **byte a byte** desde el
    origen, relleno de alineacion incluido; las cambiadas se escriben tal cual
    vienen y se rellena con ceros hasta el siguiente multiplo de 16. Cabecera
    `PDRK0000` + `<u32 header_size, u32 0>` (el tercer campo del dump es 0;
    `yumia_fdata_tools` escribe ahi el tamano del fichero — convencion suya, no
    se copia).

    Sin reemplazos, el destino sale identico al origen byte a byte (es el
    criterio de aceptacion C1 de la tarjeta que pidio este escritor).

    Escribe en `<destino>.tmp` y lo renombra al final: si el proceso se corta,
    no queda un `.fdata` a medias y el origen nunca se toca. Se niega a escribir
    dentro del romfs (`paths.guard_writable`) y a escribir sobre el origen.
    """
    from . import paths as pkp_paths  # local: evita ciclo al importar el paquete

    cambios = dict(reemplazos or {})
    if pkp_paths.norm(origen) == pkp_paths.norm(destino):
        raise FdataWriteError(
            "origen y destino son el mismo fichero: %s\n"
            "  escribe una copia nueva con --out" % origen)
    pkp_paths.guard_writable(destino)

    total = os.path.getsize(origen)
    entradas = list(iter_entries(origen))
    if not entradas:
        raise FdataWriteError("%s no tiene ninguna entrada" % origen)
    with open(origen, "rb") as fh:
        cabecera = fh.read(FDATA_HEADER_SIZE)
        header_size = struct.unpack_from("<I", cabecera, 8)[0]
        extra = b""
        if header_size > FDATA_HEADER_SIZE:
            fh.seek(FDATA_HEADER_SIZE)
            extra = fh.read(header_size - FDATA_HEADER_SIZE)
            if len(extra) != header_size - FDATA_HEADER_SIZE:
                raise FdataTruncatedError(
                    "%s: la cabecera declara %d B y no llega" % (origen, header_size))

    por_hash = {e.name_hash: e for e in entradas}
    for name_hash, blob in cambios.items():
        if name_hash not in por_hash:
            raise FdataWriteError(
                "0x%08x no esta en %s: no hay nada que reemplazar" % (name_hash, origen))
        _validar_reemplazo(name_hash, blob, origen)

    ultima = entradas[-1]
    fin_declarado = ultima.offset + ultima.entry_size
    if fin_declarado > total:
        raise FdataTruncatedError(
            "%s: la ultima entrada acaba en %d y el fichero mide %d"
            % (origen, fin_declarado, total))

    tmp = destino + ".tmp"
    escrito = 0
    digest = hashlib.sha256()
    try:
        with open(origen, "rb", buffering=0) as src, open(tmp, "wb") as dst:

            def emitir(blob: bytes) -> None:
                nonlocal escrito
                dst.write(blob)
                digest.update(blob)
                escrito += len(blob)

            emitir(PDRK_MAGIC + struct.pack("<2I", header_size, 0) + extra)
            for i, entry in enumerate(entradas):
                es_ultima = i == len(entradas) - 1
                reemplazo = cambios.get(entry.name_hash)
                if reemplazo is not None:
                    emitir(reemplazo)
                    if not es_ultima and len(reemplazo) % ENTRY_ALIGN:
                        emitir(b"\x00" * (ENTRY_ALIGN - len(reemplazo) % ENTRY_ALIGN))
                    continue
                # Tramo del origen tal cual: entrada + su relleno. La ultima no
                # lleva relleno porque el fichero acaba en su entry_size (medido:
                # 84.073.115 B, no 84.073.120).
                fin = fin_declarado if es_ultima else entry.end_offset
                src.seek(entry.offset)
                datos = src.read(fin - entry.offset)
                if len(datos) != fin - entry.offset:
                    raise FdataTruncatedError(
                        "%s: entrada 0x%08x en 0x%x cortada (%d de %d B)"
                        % (origen, entry.name_hash, entry.offset,
                           len(datos), fin - entry.offset))
                emitir(datos)
            cola = total - fin_declarado
            if cola > 0:
                src.seek(fin_declarado)
                emitir(src.read(cola))
        os.replace(tmp, destino)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise

    return RepackResult(origen, destino, len(entradas), escrito,
                        digest.hexdigest(), tuple(sorted(cambios)))


def inject(origen: str, destino: str, name_hash: int, payload: bytes, *,
           route: str = "raw", flags: int | None = None,
           strategies: tuple[int, ...] = (zlib.Z_DEFAULT_STRATEGY,)
           ) -> "InjectResult | GrowResult":
    """Mete `payload` en la entrada `name_hash` y escribe `destino`.

    `route="slot"` (la que conserva el layout): la entrada se reescribe **en su
    misma ranura**, comprimida en el formato del juego (trozos de `CHUNK_SIZE` B,
    zlib, cabecera `u16 zsize + u64 zchunk_checksum`, terminador `u16 0` y ceros
    hasta `compressed_size`), con el mismo `offset`, el mismo `entry_size` y el
    crc32 de los metadatos al dia. Es la forma que usan las 7.678 entradas
    comprimidas del dump y la que deja `root.rdb` valido: el `.rdb` guarda el
    `fdata_offset` y el `entry_size` de cada entrada, y un `repack` que mueva las
    entradas los invalida (medido: 3.692 de las 7.711 entradas de
    `0x738d2a35.fdata` dejan de coincidir y el juego se cuelga en la carga).

    `route="raw"`: entrada cruda, con `compressed_size == uncompressed_size ==
    len(payload)`, los metadatos y los campos `entry_type`/`name_hash`/
    `type_ktid` copiados del original y los `flags` tambien (en el dump las 123
    entradas crudas llevan 0x400000, los mismos que las comprimidas; se puede
    forzar otro valor con `flags=`). **Desplaza las entradas que van detras** si
    el tamano cambia: vale para un `.fdata` que no indexe `root.rdb`.

    `route="grow"` (ver `grow_slot`): como `slot` cuando no cabe; amplia la
    ranura de la entrada y **desplaza** las entradas que van detras (mismo
    `offset` para la entrada, `entry_size`/`compressed_size` mayores, alineacion
    a 16 B). Devuelve un `GrowResult` con la lista de entradas movidas: cada
    una hay que apuntarla en su `fdata_offset` de `root.rdb`
    (`pokopia.rdb.derivar_root_rdb(..., desplazamientos=...)`).
    """
    if route not in ("raw", "slot", "grow"):
        raise FdataWriteError("ruta desconocida: %r (raw|slot|grow)" % (route,))
    payload = bytes(payload)
    entry = find_entry(origen, name_hash)
    if route == "grow":
        if flags is not None and flags != entry.flags:
            raise FdataWriteError(
                "route grow conserva los flags de la entrada (0x%08x): no se "
                "pueden forzar a 0x%08x" % (entry.flags, flags))
        return grow_slot(origen, destino, name_hash, payload, strategies=strategies)
    if route == "slot":
        if flags is not None and flags != entry.flags:
            raise FdataWriteError(
                "route slot conserva los flags de la entrada (0x%08x): no se "
                "pueden forzar a 0x%08x" % (entry.flags, flags))
        blob = slot_entry(origen, entry, payload, strategies=strategies)
        resultado = repack(origen, destino, {name_hash: blob})
        return InjectResult(
            origen, destino, route, entry,
            entry_size=len(blob),
            compressed_size=entry.compressed_size,
            uncompressed_size=len(payload),
            metadata_size=entry.metadata_size,
            flags=entry.flags,
            repack=resultado)

    blob = write_entry(payload,
                       metadata=entry_metadata(origen, entry),
                       entry_type=entry.entry_type,
                       name_hash=entry.name_hash,
                       type_ktid=entry.type_ktid,
                       flags=entry.flags if flags is None else flags)
    resultado = repack(origen, destino, {name_hash: blob})
    return InjectResult(
        origen, destino, route, entry,
        entry_size=len(blob),
        compressed_size=len(blob) - ENTRY_HEADER_SIZE - entry.metadata_size,
        uncompressed_size=len(payload),
        metadata_size=entry.metadata_size,
        flags=entry.flags if flags is None else flags,
        repack=resultado)


@dataclass(frozen=True)
class GrowResult:
    """Resultado de `inject(route="grow")`: ranura ampliada y entradas movidas."""

    origen: str
    destino: str
    route: str
    before: Entry
    entry_size: int
    compressed_size: int
    uncompressed_size: int
    metadata_size: int
    flags: int
    level: int
    desplazamiento: int
    desplazadas: tuple[tuple[int, int, int], ...]
    repack: RepackResult

    def as_dict(self) -> dict:
        return {
            "route": self.route,
            "source": os.path.abspath(self.origen),
            "out": os.path.abspath(self.destino),
            "name_hash": "0x%08x" % self.before.name_hash,
            "type": self.before.type_name,
            "before": self.before.as_dict(),
            "after": {
                "offset": self.before.offset,
                "entry_size": self.entry_size,
                "compressed_size": self.compressed_size,
                "uncompressed_size": self.uncompressed_size,
                "metadata_size": self.metadata_size,
                "flags": self.flags,
                "level": self.level,
            },
            "grown": self.compressed_size - self.before.compressed_size,
            "desplazamiento": self.desplazamiento,
            "desplazadas": [
                {"name_hash": "0x%08x" % h, "offset_antes": a, "offset_despues": b}
                for h, a, b in self.desplazadas
            ],
            "size_before": os.path.getsize(self.origen),
            "size_after": self.repack.size,
            "sha256": self.repack.sha256,
        }


def grow_slot(origen: str, destino: str, name_hash: int, payload: bytes, *,
              levels: tuple[int, ...] = (CHUNK_ZLIB_LEVEL, 9),
              strategies: tuple[int, ...] = (zlib.Z_DEFAULT_STRATEGY,)) -> GrowResult:
    """Amplia la ranura de la entrada `name_hash` hasta que quepa `payload`.

    La entrada **no se mueve** (mismo `offset`); su `entry_size` crece lo justo
    (blob comprimido mas pequeno de `blob_minimo`, relleno a cero hasta
    `compressed_size`), y las entradas que van **detras** se copian tal cual
    desplazadas: `(offset_nuevo - offset_viejo)` es `desplazamiento`, multiplo
    de 16 (las dos posiciones lo son). El fichero crece lo mismo.

    Lo que NO puede quedar implicito: cada entrada desplazada tiene su
    `fdata_offset` en `root.rdb`; hay que parchearlos todos
    (`pokopia.rdb.derivar_root_rdb(desplazamientos=...)`) porque el juego lee
    por el indice. `desplazadas` los devuelve todos.

    Mismas precondiciones que `slot`: la entrada es comprimida, no FETH, y el
    primer u32 de sus metadatos (si es el crc32 de los datos viejos) se pone al
    dia. El origen nunca se toca; se escribe `.tmp` y se renombra al final.
    """
    from . import paths as pkp_paths  # local: evita ciclo al importar el paquete

    payload = bytes(payload)
    if not payload:
        raise FdataWriteError("payload vacio: una entrada sin datos no es valida")
    if pkp_paths.norm(origen) == pkp_paths.norm(destino):
        raise FdataWriteError(
            "origen y destino son el mismo fichero: %s\n"
            "  escribe una copia nueva con --out" % origen)
    pkp_paths.guard_writable(destino)

    total = os.path.getsize(origen)
    entradas = list(iter_entries(origen))
    if not entradas:
        raise FdataWriteError("%s no tiene ninguna entrada" % origen)
    idx = [i for i, e in enumerate(entradas) if e.name_hash == name_hash]
    if not idx:
        raise FdataWriteError(
            "0x%08x no esta en %s (%d entradas)" % (name_hash, origen, len(entradas)))
    if len(idx) > 1:
        raise FdataWriteError(
            "0x%08x aparece %d veces en %s: no se puede elegir por hash"
            % (name_hash, len(idx), origen))
    idx = idx[0]
    entry = entradas[idx]
    if not entry.is_compressed:
        raise FdataWriteError(
            "la entrada 0x%08x es cruda: no tiene ranura comprimida donde meterse"
            % entry.name_hash)
    if entry.flags & FETH_FLAG:
        raise FdataWriteError(
            "0x%08x: `flags & 0x100000` (modo FETH, cabecera de trozo de 4 B) no "
            "esta implementado; solo el modo normal (10 B)" % entry.name_hash)

    with open(origen, "rb") as fh:
        cabecera = fh.read(FDATA_HEADER_SIZE)
        header_size = struct.unpack_from("<I", cabecera, 8)[0]
        extra = b""
        if header_size > FDATA_HEADER_SIZE:
            fh.seek(FDATA_HEADER_SIZE)
            extra = fh.read(header_size - FDATA_HEADER_SIZE)
            if len(extra) != header_size - FDATA_HEADER_SIZE:
                raise FdataTruncatedError(
                    "%s: la cabecera declara %d B y no llega" % (origen, header_size))
        fh.seek(entry.data_offset)
        viejo = fh.read(entry.compressed_size)
    if len(viejo) != entry.compressed_size:
        raise FdataTruncatedError(
            "entrada 0x%08x en 0x%x: se esperaban %d B de datos y hay %d"
            % (entry.name_hash, entry.offset, entry.compressed_size, len(viejo)))

    level, blob, _strategy = blob_minimo(payload, levels=levels, strategies=strategies)
    nueva_csize = max(entry.compressed_size, len(blob))
    stored = blob + b"\x00" * (nueva_csize - len(blob))
    if len(stored) == len(payload):
        raise FdataWriteError(
            "el blob comprimido mide lo mismo que el payload (%d B): el lector lo "
            "tomaria por una entrada cruda; usa route=\"raw\"" % len(stored))
    if len(stored) > len(payload):
        # el formato declara comprimido < crudo: si el blob supera al payload no
        # es una entrada comprimida valida
        raise FdataWriteError(
            "el blob comprimido (%d B) supera al payload (%d B): no es una entrada "
            "comprimida valida" % (len(stored), len(payload)))
    meta = entry_metadata(origen, entry)
    if len(meta) >= 4 and struct.unpack_from("<I", meta, 0)[0] == zlib.crc32(viejo):
        meta = struct.pack("<I", zlib.crc32(stored)) + meta[4:]
    nuevo_blob = write_entry(payload, metadata=meta, entry_type=entry.entry_type,
                             name_hash=entry.name_hash, type_ktid=entry.type_ktid,
                             flags=entry.flags, stored=stored)

    fin_declarado = entradas[-1].offset + entradas[-1].entry_size
    if fin_declarado > total:
        raise FdataTruncatedError(
            "%s: la ultima entrada acaba en %d y el fichero mide %d"
            % (origen, fin_declarado, total))
    nuevo_fin = align_up(entry.offset + len(nuevo_blob))
    desplazamiento = nuevo_fin - entry.end_offset
    if desplazamiento < 0 or desplazamiento % ENTRY_ALIGN:
        raise FdataWriteError(
            "desplazamiento inesperado de %d B (la entrada nueva acaba en %d y la "
            "vieja en %d)" % (desplazamiento, nuevo_fin, entry.end_offset))
    desplazadas = tuple((e.name_hash, e.offset, e.offset + desplazamiento)
                        for e in entradas[idx + 1:])

    tmp = destino + ".tmp"
    escrito = 0
    digest = hashlib.sha256()
    try:
        with open(origen, "rb", buffering=0) as src, open(tmp, "wb") as dst:

            def emitir(bloque: bytes) -> None:
                nonlocal escrito
                dst.write(bloque)
                digest.update(bloque)
                escrito += len(bloque)

            emitir(PDRK_MAGIC + struct.pack("<2I", header_size, 0) + extra)
            for i, e in enumerate(entradas):
                es_ultima = i == len(entradas) - 1
                if i == idx:
                    emitir(nuevo_blob)
                    if not es_ultima and len(nuevo_blob) % ENTRY_ALIGN:
                        emitir(b"\x00" * (ENTRY_ALIGN - len(nuevo_blob) % ENTRY_ALIGN))
                    continue
                fin = fin_declarado if es_ultima else e.end_offset
                src.seek(e.offset)
                bloque = src.read(fin - e.offset)
                if len(bloque) != fin - e.offset:
                    raise FdataTruncatedError(
                        "%s: entrada 0x%08x en 0x%x cortada (%d de %d B)"
                        % (origen, e.name_hash, e.offset, len(bloque), fin - e.offset))
                emitir(bloque)
            cola = total - fin_declarado
            if cola > 0:
                src.seek(fin_declarado)
                emitir(src.read(cola))
        os.replace(tmp, destino)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise

    res = RepackResult(origen, destino, len(entradas), escrito,
                       digest.hexdigest(), (name_hash,))
    resultado = GrowResult(origen, destino, "grow", entry,
                           entry_size=len(nuevo_blob), compressed_size=nueva_csize,
                           uncompressed_size=len(payload), metadata_size=len(meta),
                           flags=entry.flags, level=level, desplazamiento=desplazamiento,
                           desplazadas=desplazadas, repack=res)

    # comprobacion de lo que ha quedado en disco: nada se da por bueno sin leerlo
    salida = list(iter_entries(destino))
    if len(salida) != len(entradas):
        raise FdataWriteError("el fdata derivado tiene %d entradas y el origen %d"
                              % (len(salida), len(entradas)))
    if [x.offset for x in salida[:idx]] != [x.offset for x in entradas[:idx]]:
        raise FdataWriteError("las entradas anteriores a 0x%08x se han movido" % name_hash)
    nueva = salida[idx]
    if (nueva.offset != entry.offset or nueva.entry_size != len(nuevo_blob)
            or nueva.compressed_size != nueva_csize
            or nueva.uncompressed_size != len(payload)):
        raise FdataWriteError(
            "la entrada 0x%08x del derivado no cuadra: %r" % (name_hash, nueva))
    if [x.offset for x in salida[idx + 1:]] != [b for _, _, b in desplazadas]:
        raise FdataWriteError("las entradas de detras no estan donde toca")
    if read_entry_from(destino, nueva) != payload:
        raise FdataWriteError("el payload leido del derivado no coincide con el metido")
    for a, b in zip(entradas[idx + 1:], salida[idx + 1:]):
        if a.name_hash != b.name_hash or a.entry_size != b.entry_size:
            raise FdataWriteError(
                "la entrada 0x%08x del derivado cambio de forma" % a.name_hash)
        if read_entry_from(destino, b) != read_entry_from(origen, a):
            raise FdataWriteError(
                "el payload de la entrada desplazada 0x%08x no es el mismo" % a.name_hash)
    return resultado


__all__ = [
    "CHUNK_SIZE",
    "CHUNK_ZLIB_LEVEL",
    "ENTRY_ALIGN",
    "ENTRY_HEADER",
    "ENTRY_HEADER_SIZE",
    "FDATA_HEADER_SIZE",
    "FDATA_SUFFIX",
    "FETH_FLAG",
    "IDRK_MAGIC",
    "KTID_TYPES",
    "PDRK_MAGIC",
    "Entry",
    "FdataError",
    "FdataFormatError",
    "FdataTruncatedError",
    "FdataWriteError",
    "FileCount",
    "GrowResult",
    "InjectResult",
    "RepackResult",
    "ScanResult",
    "TypeCount",
    "ZCHUNK_SEEDS",
    "SlotFit",
    "align_up",
    "blob_minimo",
    "chunked_compress",
    "chunked_size",
    "entry_metadata",
    "extract",
    "find_entry",
    "find_fdata",
    "grow_slot",
    "inject",
    "iter_entries",
    "parse_type",
    "read_entry",
    "read_entry_from",
    "repack",
    "scan",
    "slot_blob",
    "slot_entry",
    "type_name",
    "write_entry",
    "zchunk_checksum",
]
