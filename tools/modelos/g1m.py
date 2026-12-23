#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""g1m.py - lector y escritor minimo e independiente de `G1M` (modelo) y `G1T` (textura) de KTGL.

**Que es.** La capa de *formato* de `tools/modelos/`: abre un `.g1m` o un `.g1t`
suelto y devuelve la estructura (cabecera, chunks, secciones) y las cifras de
malla (vertices, indices, triangulos). Para `G1M` incluye **escritor** desde el
modelo (`parse_g1m_modelo`/`reconstruir_g1m` y `parse_entrada_g1m`/
`reconstruir_entrada_g1m`): reconstruye byte a byte el fichero y el envoltorio
de 12 B del contenedor, con validacion previa (`validar_*`). El reempaquetado
completo de malla (edicion de buffers) sigue siendo el de la herramienta de la
comunidad (ver `pkp_modelo.py`).

**Por que existe si ya hay herramientas.** Dos razones:

1. *Verificar sin depender del que escribe.* Comparar el `.g1m` original con el
   reempaquetado usando el mismo programa que lo reempaqueto seria medir el
   programa contra si mismo. Este lector es propio y solo comparte con
   `gust_stuff` los nombres de los campos, no el codigo.
2. *Un solo barrido para todo el censo.* `censo_magics.py` clasifica las 12.298
   entradas con `clasificar()`, sin cargar nada mas.

**Procedencia del conocimiento del formato** (codigo escrito desde los bytes del
contenedor, no copiado):

* `eArmada8/gust_stuff` (GPL-3.0, `g1m_export_meshes.py:1305` `parseG1M` y
  `:603` `parseG1MG`) — recorrido de chunks y tabla de secciones del chunk G1MG.
* `Joschuka/fmt_g1m` (GPL-3.0) — el plugin de Noesis del que sale medio el
  ecosistema (el propio gust_stuff lo cita como origen).
* `VitaSmith/gust_tools` (GPL-3.0 en `gust_g1t.c`) — magic `GT1G`, cabecera de
  texturas.

Nada de codigo ajeno: este fichero es propio y se distribuye con la licencia del
repo. La dependencia de las herramientas se declara en `tools/modelos/README.md`.

**Estructura medida** (ver `docs/MODELOS-G1M-Y-TEXTURAS-G1T.md`):

    G1M: 4s magic "_M1G" | 4s version | u32 tamano | u32 offset primer chunk
         | u32 reservado | u32 n chunks
    chunk: 4s magic | 4s version | u32 tamano  (tamano INCLUYE la cabecera:
           el chunk siguiente empieza en pos+tamano)
    GM1G: 4s magic | u32 version | u32 tamano | 4s plataforma | u32 reservado
          | 6f caja envolvente | u32 n secciones, y despues las secciones:
          12 B de cabecera (u32 magic, u32 tamano, u32 count) + datos; el
          tamano tambien incluye la cabecera de 12 B.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

MAGIC_G1M = b"_M1G"          # constante 0x47314D5F escrita little-endian ("G1M_")
MAGIC_G1T = b"GT1G"          # constante 0x47315447 escrita little-endian ("G1TG")
MAGIC_G1A = b"_A1G"
MAGIC_G2A = b"_A2G"

CHUNKS_G1M = (b"FM1G", b"SM1G", b"MM1G", b"GM1G", b"EM1G", b"OM1G")

SEC_GEOMETRY_SOCKETS = 0x00010001
SEC_MATERIALS = 0x00010002
SEC_SHADER_PARAMS = 0x00010003
SEC_VERTEX_BUFFERS = 0x00010004
SEC_VERTEX_ATTRIBUTES = 0x00010005
SEC_JOINT_PALETTES = 0x00010006
SEC_INDEX_BUFFER = 0x00010007
SEC_SUBMESH = 0x00010008
SEC_MESH_LOD = 0x00010009

NOMBRES_SECCION = {
    SEC_GEOMETRY_SOCKETS: "GEOMETRY_SOCKETS",
    SEC_MATERIALS: "MATERIALS",
    SEC_SHADER_PARAMS: "SHADER_PARAMS",
    SEC_VERTEX_BUFFERS: "VERTEX_BUFFERS",
    SEC_VERTEX_ATTRIBUTES: "VERTEX_ATTRIBUTES",
    SEC_JOINT_PALETTES: "JOINT_PALETTES",
    SEC_INDEX_BUFFER: "INDEX_BUFFER",
    SEC_SUBMESH: "SUBMESH",
    SEC_MESH_LOD: "MESH_LOD",
}

# Topologia tal y como la guarda el submesh. El 4 como "strip" y el 3 como "list"
# es la correspondencia que usa gust_stuff (`generate_fmts`, linea 900) y la que
# cuadra con los datos: con 4 los indices se leen como tira (76 indices -> 74
# triangulos) y con 3 como lista.
TOPOLOGIA = {1: "point", 3: "trianglelist", 4: "trianglestrip"}

# Version de G1MG a partir de la cual los buffers llevan un u32 extra. Es el
# mismo corte que usa gust_stuff; se comprueba contra el fichero al leer.
VERSION_BUFFER_CON_EXTRA = 0x30303430


class FormatoG1M(ValueError):
    """El fichero no tiene la estructura que el formato exige."""


# ---------------------------------------------------------------------------
# Modelo de datos y escritor de G1M (round-trip byte a byte)
# ---------------------------------------------------------------------------

G1M_HEADER = 24
CHUNK_HEADER = 12
GM1G_HEADER = 48
SECCION_HEADER = 12
#: El unico envoltorio medido en el contenedor 3.0.0 (`#6204`-`#6206`) es de
#: 12 B: `u32 version=1 | u32 offset=12 | u32 tamano`. Otros offsets que
#: `clasificar()` acepta (4, 16) no tienen aqui layout medido: se rechazan.
ENTRADA_OFFSET_MEDIDO = 12
ENTRADA_VERSION_MEDIDA = 1


@dataclass
class SeccionG1MG:
    """Seccion de un chunk GM1G: cabecera de 12 B y datos opacos."""

    magic: int
    count: int
    datos: bytes

    @property
    def tipo(self) -> str:
        return NOMBRES_SECCION.get(self.magic, "0x%08X" % self.magic)

    @property
    def tamano(self) -> int:
        return SECCION_HEADER + len(self.datos)

    def to_bytes(self) -> bytes:
        return struct.pack("<III", self.magic, self.tamano, self.count) + self.datos


@dataclass
class G1MG:
    """Chunk GM1G entero: cabecera de 48 B y sus secciones."""

    magic: bytes
    version: int
    plataforma: bytes
    reservado: int
    caja: tuple[float, float, float, float, float, float]
    secciones: list[SeccionG1MG]

    @property
    def tamano(self) -> int:
        return GM1G_HEADER + sum(s.tamano for s in self.secciones)

    def to_bytes(self) -> bytes:
        cuerpo = b"".join(s.to_bytes() for s in self.secciones)
        return (self.magic + struct.pack("<II", self.version, GM1G_HEADER + len(cuerpo))
                + self.plataforma + struct.pack("<I", self.reservado)
                + struct.pack("<6f", *self.caja)
                + struct.pack("<I", len(self.secciones)) + cuerpo)


@dataclass
class ChunkG1M:
    """Chunk de 12 B de cabecera; `g1mg` va poblado si el magic es GM1G/G1MG."""

    magic: bytes
    version: bytes
    datos: bytes = b""
    g1mg: G1MG | None = None

    @property
    def tamano(self) -> int:
        if self.g1mg is not None:
            return self.g1mg.tamano
        return CHUNK_HEADER + len(self.datos)

    def to_bytes(self) -> bytes:
        if self.g1mg is not None:
            return self.g1mg.to_bytes()
        return (self.magic + self.version
                + struct.pack("<I", CHUNK_HEADER + len(self.datos)) + self.datos)


@dataclass
class G1M:
    """Fichero G1M: cabecera de 24 B, relleno opcional hasta el primer chunk y chunks."""

    version: bytes
    reservado: int
    offset_primer_chunk: int
    chunks: list[ChunkG1M]
    relleno_cabecera: bytes = b""

    @property
    def tamano(self) -> int:
        return self.offset_primer_chunk + sum(c.tamano for c in self.chunks)

    def to_bytes(self) -> bytes:
        if len(self.version) != 4:
            raise FormatoG1M("version G1M de %d B, esperaba 4" % len(self.version))
        if self.offset_primer_chunk < G1M_HEADER:
            raise FormatoG1M("offset_primer_chunk %d < %d"
                             % (self.offset_primer_chunk, G1M_HEADER))
        if len(self.relleno_cabecera) != self.offset_primer_chunk - G1M_HEADER:
            raise FormatoG1M("relleno de cabecera de %d B, esperaba %d"
                             % (len(self.relleno_cabecera),
                                self.offset_primer_chunk - G1M_HEADER))
        cuerpo = b"".join(c.to_bytes() for c in self.chunks)
        cabecera = (MAGIC_G1M + self.version
                    + struct.pack("<IIII", self.offset_primer_chunk + len(cuerpo),
                                  self.offset_primer_chunk, self.reservado,
                                  len(self.chunks)))
        return cabecera + self.relleno_cabecera + cuerpo


@dataclass
class EntradaG1M:
    """Modelo envuelto tal como vive en el contenedor (envoltorio medido de 12 B)."""

    version: int
    offset: int
    g1m: G1M

    def to_bytes(self) -> bytes:
        if self.offset != ENTRADA_OFFSET_MEDIDO:
            raise FormatoG1M("envoltorio con offset %d: solo se escribe el medido de %d B"
                             % (self.offset, ENTRADA_OFFSET_MEDIDO))
        cuerpo = self.g1m.to_bytes()
        return struct.pack("<III", self.version, self.offset, len(cuerpo)) + cuerpo


def parse_g1mg_modelo(datos: bytes) -> G1MG:
    """Lee un GM1G entero (cabecera de 48 B + secciones) a modelo tipado."""
    if len(datos) < GM1G_HEADER or datos[:4] not in (b"GM1G", b"G1MG"):
        raise FormatoG1M("no es un GM1G de al menos %d B" % GM1G_HEADER)
    version, tamano = struct.unpack_from("<II", datos, 4)
    if tamano != len(datos):
        raise FormatoG1M("GM1G declara tamano %d y mide %d B" % (tamano, len(datos)))
    plataforma = bytes(datos[12:16])
    reservado = struct.unpack_from("<I", datos, 16)[0]
    caja = struct.unpack_from("<6f", datos, 20)
    n = struct.unpack_from("<I", datos, 44)[0]
    pos = GM1G_HEADER
    secciones: list[SeccionG1MG] = []
    for i in range(n):
        if pos + SECCION_HEADER > len(datos):
            raise FormatoG1M("seccion %d se sale del GM1G" % i)
        magic, size, count = struct.unpack_from("<III", datos, pos)
        if size < SECCION_HEADER or pos + size > len(datos):
            raise FormatoG1M("seccion %d: tamano %d no cabe en %d B"
                             % (i, size, len(datos) - pos))
        secciones.append(SeccionG1MG(magic=magic, count=count,
                                     datos=bytes(datos[pos + SECCION_HEADER:pos + size])))
        pos += size
    if pos != len(datos):
        raise FormatoG1M("las secciones acaban en %d y el GM1G mide %d"
                         % (pos - GM1G_HEADER, tamano - GM1G_HEADER))
    return G1MG(magic=bytes(datos[:4]), version=version, plataforma=plataforma,
                reservado=reservado, caja=tuple(caja), secciones=secciones)


def reconstruir_g1mg(modelo: G1MG) -> bytes:
    return modelo.to_bytes()


def parse_g1m_modelo(buf: bytes, base: int = 0) -> G1M:
    """Lee un G1M completo a modelo tipado; exige que los chunks cubran el tamano."""
    if len(buf) < base + G1M_HEADER or bytes(buf[base:base + 4]) != MAGIC_G1M:
        raise FormatoG1M("no empieza por _M1G en %d" % base)
    version = bytes(buf[base + 4:base + 8])
    tamano, primer, reservado, n = struct.unpack_from("<IIII", buf, base + 8)
    if base + tamano != len(buf):
        raise FormatoG1M("G1M declara tamano %d y hay %d B" % (tamano, len(buf) - base))
    if primer < G1M_HEADER or primer > tamano:
        raise FormatoG1M("offset_primer_chunk %d fuera de [%d, %d]"
                         % (primer, G1M_HEADER, tamano))
    chunks: list[ChunkG1M] = []
    pos = base + primer
    for i in range(n):
        if pos + CHUNK_HEADER > base + tamano:
            raise FormatoG1M("chunk %d se sale del G1M" % i)
        magic = bytes(buf[pos:pos + 4])
        ver = bytes(buf[pos + 4:pos + 8])
        size = struct.unpack_from("<I", buf, pos + 8)[0]
        if size < CHUNK_HEADER or pos + size > base + tamano:
            raise FormatoG1M("chunk %d: tamano %d no cabe" % (i, size))
        if magic in (b"GM1G", b"G1MG"):
            gmg = parse_g1mg_modelo(bytes(buf[pos:pos + size]))
            chunks.append(ChunkG1M(magic=gmg.magic,
                                   version=struct.pack("<I", gmg.version),
                                   g1mg=gmg))
        else:
            chunks.append(ChunkG1M(magic=magic, version=ver,
                                   datos=bytes(buf[pos + CHUNK_HEADER:pos + size])))
        pos += size
    if pos != base + tamano:
        raise FormatoG1M("los chunks acaban en %d y el G1M declara %d"
                         % (pos - base, tamano))
    relleno = bytes(buf[base + G1M_HEADER:base + primer])
    return G1M(version=version, reservado=reservado, offset_primer_chunk=primer,
               chunks=chunks, relleno_cabecera=relleno)


def reconstruir_g1m(modelo: G1M) -> bytes:
    return modelo.to_bytes()


def parse_entrada_g1m(blob: bytes) -> EntradaG1M:
    """Lee una entrada del contenedor con el envoltorio medido de 12 B."""
    if len(blob) < 12 + G1M_HEADER:
        raise FormatoG1M("entrada de %d B, demasiado corta" % len(blob))
    version, offset, tamano = struct.unpack_from("<III", blob, 0)
    if offset != ENTRADA_OFFSET_MEDIDO or version != ENTRADA_VERSION_MEDIDA:
        raise FormatoG1M("envoltorio version=%d offset=%d no medido (medido: %d/%d)"
                         % (version, offset, ENTRADA_VERSION_MEDIDA, ENTRADA_OFFSET_MEDIDO))
    if tamano != len(blob) - 12:
        raise FormatoG1M("envoltorio declara tamano %d y el cuerpo mide %d"
                         % (tamano, len(blob) - 12))
    return EntradaG1M(version=version, offset=offset,
                      g1m=parse_g1m_modelo(blob, base=12))


def reconstruir_entrada_g1m(entrada: EntradaG1M) -> bytes:
    return entrada.to_bytes()


def validar_g1mg(modelo: G1MG) -> list[str]:
    """Problemas estructurales del modelo GM1G; lista vacia = valido."""
    problemas: list[str] = []
    if modelo.magic not in (b"GM1G", b"G1MG"):
        problemas.append("magic GM1G desconocido: %r" % (modelo.magic,))
    if not 0 <= modelo.version <= 0xFFFFFFFF:
        problemas.append("version fuera de u32: %r" % (modelo.version,))
    if len(modelo.plataforma) != 4:
        problemas.append("plataforma de %d B, esperaba 4" % len(modelo.plataforma))
    if len(modelo.caja) != 6:
        problemas.append("caja de %d floats, esperaba 6" % len(modelo.caja))
    for i, sec in enumerate(modelo.secciones):
        if not 0 <= sec.magic <= 0xFFFFFFFF:
            problemas.append("seccion %d magic fuera de u32" % i)
        if not 0 <= sec.count <= 0xFFFFFFFF:
            problemas.append("seccion %d count fuera de u32" % i)
        if not isinstance(sec.datos, (bytes, bytearray)):
            problemas.append("seccion %d datos no son bytes" % i)
    try:
        reconstruido = modelo.to_bytes()
    except Exception as exc:  # StructError / FormatoG1M del propio to_bytes
        problemas.append("no se puede reconstruir: %r" % exc)
        return problemas
    try:
        leido = parse_g1mg(reconstruido)
    except FormatoG1M as exc:
        problemas.append("relectura: %s" % exc)
        return problemas
    for p in leido["problemas"]:
        if p not in problemas:
            problemas.append(p)
    for sec in leido["secciones"]:
        for campo in ("buffers", "submeshes"):
            if campo in sec and len(sec[campo]) != sec["count"]:
                problemas.append("seccion %s: %d %s para count=%d"
                                 % (sec["tipo"], len(sec[campo]), campo, sec["count"]))
    return problemas


def validar_g1m(modelo: G1M) -> list[str]:
    """Problemas estructurales del modelo G1M (y de su GM1G si lo lleva)."""
    fallos: list[str] = []
    if len(modelo.version) != 4:
        fallos.append("version de %d B, esperaba 4" % len(modelo.version))
    if modelo.offset_primer_chunk < G1M_HEADER:
        fallos.append("offset_primer_chunk %d < %d"
                      % (modelo.offset_primer_chunk, G1M_HEADER))
    elif len(modelo.relleno_cabecera) != modelo.offset_primer_chunk - G1M_HEADER:
        fallos.append("relleno de cabecera de %d B, esperaba %d"
                      % (len(modelo.relleno_cabecera),
                         modelo.offset_primer_chunk - G1M_HEADER))
    if not modelo.chunks:
        fallos.append("G1M sin chunks")
    for i, chunk in enumerate(modelo.chunks):
        if chunk.magic not in CHUNKS_G1M:
            fallos.append("chunk %d con magic desconocido %r" % (i, chunk.magic))
        if len(chunk.version) != 4:
            fallos.append("chunk %d: version de %d B" % (i, len(chunk.version)))
        if chunk.g1mg is not None:
            if chunk.magic != chunk.g1mg.magic:
                fallos.append("chunk %d: magic %r != g1mg.magic %r"
                              % (i, chunk.magic, chunk.g1mg.magic))
            if chunk.version != struct.pack("<I", chunk.g1mg.version):
                fallos.append("chunk %d: version no coincide con g1mg.version" % i)
            for p in validar_g1mg(chunk.g1mg):
                fallos.append("g1mg: %s" % p)
    try:
        reconstruido = modelo.to_bytes()
    except Exception as exc:
        fallos.append("no se puede reconstruir: %r" % exc)
        return fallos
    try:
        leido = parse_g1m(reconstruido)
    except FormatoG1M as exc:
        fallos.append("relectura: %s" % exc)
        return fallos
    for p in leido["problemas"]:
        if p not in fallos:
            fallos.append(p)
    for p in problemas(reconstruido):
        if p not in fallos:
            fallos.append(p)
    return fallos


def validar_entrada_g1m(entrada: EntradaG1M) -> list[str]:
    """Problemas del modelo de entrada del contenedor; lista vacia = valido."""
    problemas: list[str] = []
    if entrada.version != ENTRADA_VERSION_MEDIDA:
        problemas.append("version del envoltorio %d, medida %d"
                         % (entrada.version, ENTRADA_VERSION_MEDIDA))
    if entrada.offset != ENTRADA_OFFSET_MEDIDO:
        problemas.append("offset del envoltorio %d, medido %d"
                         % (entrada.offset, ENTRADA_OFFSET_MEDIDO))
    problemas.extend(validar_g1m(entrada.g1m))
    return problemas


# ---------------------------------------------------------------------------
# G1M: cabecera y chunks
# ---------------------------------------------------------------------------

def parse_g1m(buf: bytes, base: int = 0) -> dict:
    """Cabecera y lista de chunks de un G1M que empieza en `base`."""
    if len(buf) < base + 24 or buf[base:base + 4] != MAGIC_G1M:
        raise FormatoG1M("no empieza por _M1G en %d" % base)
    version = buf[base + 4:base + 8].decode("ascii", "replace")
    tamano, primer, reservado, n = struct.unpack_from("<IIII", buf, base + 8)
    out = {"base": base, "version": version, "tamano": tamano,
           "offset_primer_chunk": primer, "reservado": reservado,
           "n_chunks": n, "chunks": [], "problemas": []}
    pos = base + primer
    for i in range(n):
        if pos + 12 > base + tamano:
            out["problemas"].append("chunk %d se sale del fichero" % i)
            break
        magic = buf[pos:pos + 4]
        ver = buf[pos + 4:pos + 8].decode("ascii", "replace")
        size = struct.unpack_from("<I", buf, pos + 8)[0]
        out["chunks"].append({"magic": magic.decode("latin-1"), "version": ver,
                              "tamano": size, "offset": pos - base,
                              "datos": buf[pos:pos + size]})
        if magic not in CHUNKS_G1M:
            out["problemas"].append("chunk %d con magic desconocido %r" % (i, magic))
        if size < 12:
            out["problemas"].append("chunk %d con tamano %d" % (i, size))
            break
        pos += size
    if pos != base + tamano:
        out["problemas"].append("los chunks acaban en %d y el G1M declara %d"
                                % (pos - base, tamano))
    return out


def chunk(g1m: dict, magic: str) -> dict | None:
    for c in g1m["chunks"]:
        if c["magic"] == magic:
            return c
    return None


# ---------------------------------------------------------------------------
# GM1G: secciones
# ---------------------------------------------------------------------------

def parse_g1mg(datos: bytes) -> dict:
    """Tabla de secciones de un chunk GM1G (o GM1G entero)."""
    if len(datos) < 48 or not datos.startswith((b"GM1G", b"G1MG")):
        raise FormatoG1M("no es un GM1G")
    version, tamano = struct.unpack_from("<II", datos, 4)
    plataforma = datos[12:16].decode("latin-1")
    caja = struct.unpack_from("<6f", datos, 20)
    n = struct.unpack_from("<I", datos, 44)[0]
    out = {"version": version, "tamano": tamano, "plataforma": plataforma,
           "caja": caja, "n_secciones": n, "secciones": [], "problemas": []}
    pos = 48
    for i in range(n):
        if pos + 12 > len(datos):
            out["problemas"].append("seccion %d fuera del chunk" % i)
            break
        magic, size, count = struct.unpack_from("<III", datos, pos)
        sec = {"magic": magic, "tipo": NOMBRES_SECCION.get(magic, "0x%08X" % magic),
               "tamano": size, "count": count, "offset": pos}
        if magic == SEC_VERTEX_BUFFERS and count:
            sec["buffers"] = _buffers_vb(datos, pos, count, version)
        elif magic == SEC_INDEX_BUFFER and count:
            sec["buffers"] = _buffers_ib(datos, pos, count, version)
        elif magic == SEC_SUBMESH and count:
            sec["submeshes"] = _submeshes(datos, pos, count)
        out["secciones"].append(sec)
        if size < 12:
            out["problemas"].append("seccion %s con tamano %d" % (sec["tipo"], size))
            break
        pos += size
    return out


def _buffers_vb(datos: bytes, pos: int, count: int, version: int) -> list[dict]:
    """Entradas de VERTEX_BUFFERS. Devuelve solo lo que hace falta: stride y count.

    Los `offset` que se devuelven son relativos al inicio del chunk GM1G, que es
    justo el buffer `datos` que se esta recorriendo.
    """
    extra = 4 if version > VERSION_BUFFER_CON_EXTRA else 0
    out = []
    p = pos + 12
    for i in range(count):
        if p + 12 > len(datos):
            break
        desconocido, stride, n = struct.unpack_from("<III", datos, p)
        p += 12 + extra
        out.append({"stride": stride, "count": n, "offset": p})
        p += stride * n
    return out


def _buffers_ib(datos: bytes, pos: int, count: int, version: int) -> list[dict]:
    """Entradas de INDEX_BUFFER: count, bits por indice y donde empiezan los datos."""
    extra = 4 if version > VERSION_BUFFER_CON_EXTRA else 0
    out = []
    p = pos + 12
    for i in range(count):
        if p + 8 > len(datos):
            break
        n, bits = struct.unpack_from("<II", datos, p)
        p += 8 + extra
        if bits not in (16, 32):
            raise FormatoG1M("indices de %d bits en el buffer %d" % (bits, i))
        out.append({"count": n, "bits": bits, "offset": p})
        p += (bits // 8) * n
        p = (p + 3) & ~3
    return out


def _submeshes(datos: bytes, pos: int, count: int) -> list[dict]:
    campos = ("flags", "vb_index", "paleta_index", "hueso_index", "desconocido",
              "shader_index", "material_index", "ib_index", "desconocido2",
              "primitiva", "vb_offset", "vertex_count", "ib_offset", "index_count")
    out = []
    p = pos + 12
    for i in range(count):
        if p + 56 > len(datos):
            break
        vals = struct.unpack_from("<14I", datos, p)
        out.append(dict(zip(campos, vals)))
        p += 56
    return out


# ---------------------------------------------------------------------------
# Cifras de malla
# ---------------------------------------------------------------------------

def indice_a_triangulos(indices: list[int], topologia: str) -> list[tuple[int, int, int]]:
    """Convierte indices a triangulos segun la topologia.

    La tira sigue la convencion de Direct3D (el vertice impar invierte el orden),
    que es la que usa `gust_stuff` (`trianglestrip_to_list`) y la que produce
    los mismos triangulos que su `.ib` exportado.
    """
    if topologia == "trianglelist":
        return [(indices[i], indices[i + 1], indices[i + 2])
                for i in range(0, len(indices) - 2, 3)]
    if topologia == "trianglestrip":
        tris: list[tuple[int, int, int]] = []
        for i in range(len(indices) - 2):
            if i % 2 == 0:
                tris.append((indices[i], indices[i + 1], indices[i + 2]))
            else:
                tris.append((indices[i], indices[i + 2], indices[i + 1]))
        return tris
    return []


def geometria(g1m: dict) -> dict:
    """Vertices, indices y triangulos de todas las mallas de un G1M ya parseado."""
    gm = chunk(g1m, "GM1G") or chunk(g1m, "G1MG")
    if gm is None:
        raise FormatoG1M("el G1M no lleva chunk GM1G")
    g = parse_g1mg(gm["datos"])
    secs = {s["tipo"]: s for s in g["secciones"]}
    vbs = secs.get("VERTEX_BUFFERS", {}).get("buffers", [])
    ibs = secs.get("INDEX_BUFFER", {}).get("buffers", [])
    subs = secs.get("SUBMESH", {}).get("submeshes", [])
    mallas = []
    for i, sub in enumerate(subs):
        topo = TOPOLOGIA.get(sub["primitiva"], "?%d" % sub["primitiva"])
        ib = ibs[sub["ib_index"]] if sub["ib_index"] < len(ibs) else None
        indices: list[int] = []
        if ib is not None:
            ancho = ib["bits"] // 8
            raw = gm["datos"][ib["offset"]:ib["offset"] + ancho * ib["count"]]
            fmt = "<%d%s" % (ib["count"], "H" if ancho == 2 else "I")
            indices = list(struct.unpack(fmt, raw[:ancho * ib["count"]]))
            indices = indices[sub["ib_offset"]:sub["ib_offset"] + sub["index_count"]]
        tris = indice_a_triangulos(indices, topo)
        reales = [t for t in tris if len(set(t)) == 3]
        vb = vbs[sub["vb_index"]] if sub["vb_index"] < len(vbs) else None
        mallas.append({
            "submesh": i,
            "topologia": topo,
            "vertices": sub["vertex_count"],
            "vb_stride": vb["stride"] if vb else None,
            "vb_count": vb["count"] if vb else None,
            "indices": len(indices),
            "triangulos": len(tris),
            "triangulos_degenerados": len(tris) - len(reales),
            "triangulos_reales": len(reales),
            "conjunto_triangulos": sorted(tuple(sorted(t)) for t in reales),
            "secuencia_triangulos": [tuple(sorted(t)) for t in reales],
            "max_indice": max(indices) if indices else None,
        })
    return {"gm1g_version": g["version"], "secciones": [s["tipo"] for s in g["secciones"]],
            "mallas": mallas,
            "vertices": sum(m["vertices"] for m in mallas),
            "indices": sum(m["indices"] for m in mallas),
            "triangulos": sum(m["triangulos_reales"] for m in mallas)}


# ---------------------------------------------------------------------------
# G1T: cabecera y tabla de texturas
# ---------------------------------------------------------------------------

def parse_g1t(buf: bytes) -> dict:
    """Cabecera y tabla de un `.g1t` (textura) de KTGL.

    Cabecera de 28 B: magic | version ASCII | u32 tamano | u32 offset de tabla
    | u32 n texturas | u32 constante (24) | u32 extra.

    Si `offset_tabla == 28 + 4*n` hay ademas un array de `n` u32 de flags entre
    la cabecera y la tabla. Los offsets de la tabla son **relativos al inicio de
    la tabla**, no al fichero (medido: `tabla + offset[0]` cae justo donde acaba
    la tabla). Cada registro son 20 B (`<BBBBII`): mips | formato | (log2 ancho |
    log2 alto << 4) | reservado | flags | cabecera extendida, y detras los
    pixeles, cuyo tamano no se deduce del registro sin un catalogo de formatos
    (fuera del alcance de este lector).
    """
    if len(buf) < 28 or buf[:4] != MAGIC_G1T:
        raise FormatoG1M("no empieza por GT1G")
    version = buf[4:8].decode("ascii", "replace")
    tamano, tabla, n, constante, extra = struct.unpack_from("<5I", buf, 8)
    out = {"version": version, "tamano": tamano, "offset_tabla": tabla,
           "n_texturas": n, "constante": constante, "extra": extra,
           "flags": [], "texturas": []}
    if tabla == 28 + 4 * n:
        out["flags"] = list(struct.unpack_from("<%dI" % n, buf, 28))
    if n == 0 or tabla + 4 * n > len(buf):
        out["problemas"] = ["tabla de texturas fuera del fichero"]
        return out
    offsets = struct.unpack_from("<%dI" % n, buf, tabla)
    for i, rel in enumerate(offsets):
        p = tabla + rel
        if p + 20 > len(buf):
            out["texturas"].append({"i": i, "offset": p, "problemas": ["registro fuera"]})
            continue
        mips, fmt, wh, res, flags, ext = struct.unpack_from("<BBBBII", buf, p)
        out["texturas"].append({
            "i": i, "offset": p, "mips": mips >> 4, "formato": fmt,
            "ancho": 1 << (wh & 0xF), "alto": 1 << (wh >> 4),
            "reservado": res, "flags": flags, "cabecera_extra": ext,
        })
    return out


# ---------------------------------------------------------------------------
# Clasificacion de un blob del contenedor
# ---------------------------------------------------------------------------

def clasificar(blob: bytes) -> dict:
    """Que es este blob: textura, modelo (suelto o con envoltorio) o nada.

    El modelo del contenedor va detras de un envoltorio de 12 B
    (`u32 version=1 | u32 offset=12 | u32 tamano`), asi que el magic no esta en
    el byte 0. Mirar solo el offset 0 los pierde: es el falso negativo que este
    fichero evita.
    """
    if not blob:
        return {"tipo": "vacio"}
    if blob[:4] == MAGIC_G1T:
        return {"tipo": "g1t", "offset": 0}
    if blob[:4] == MAGIC_G1M:
        return {"tipo": "g1m", "offset": 0, "envoltorio": 0}
    for off in (4, 12, 16):
        if blob[off:off + 4] == MAGIC_G1M:
            env = blob[:off]
            return {"tipo": "g1m", "offset": off, "envoltorio": off,
                    "envoltorio_hex": env.hex()}
    return {"tipo": "otro"}


def problemas(buf: bytes, base: int = 0) -> list[str]:
    """Problemas estructurales de un G1M. Lista vacia = estructura valida."""
    try:
        g = parse_g1m(buf, base)
    except FormatoG1M as exc:
        return [str(exc)]
    fallos = list(g["problemas"])
    gm = chunk(g, "GM1G")
    if gm is None:
        fallos.append("falta el chunk GM1G")
        return fallos
    try:
        gmg = parse_g1mg(gm["datos"])
    except FormatoG1M as exc:
        fallos.append(str(exc))
        return fallos
    fallos.extend(gmg["problemas"])
    try:
        geo = geometria(g)
    except FormatoG1M as exc:
        fallos.append(str(exc))
        return fallos
    for m in geo["mallas"]:
        # El limite es el `vertex_count` del submesh, no el `count` de su buffer.
        # `vb_index` apunta a un conjunto de atributos, que es una lista de
        # buffers, y en varios modelos reales uno de esos buffers es un bloque
        # constante de un solo vertice (`count = 1`, 48 B de FOG/PSIZE/DEPTH que
        # gust_stuff repite por vertice). Con `vb_count` salian 4 falsos
        # positivos de 26 modelos extraidos de `.fdata` («referencia el vertice
        # 916 de 1»); con `vertices` los 26 pasan.
        if m["max_indice"] is not None and m["vertices"] and m["max_indice"] >= m["vertices"]:
            fallos.append("submesh %d referencia el vertice %d de %d"
                          % (m["submesh"], m["max_indice"], m["vertices"]))
    return fallos


def diferencias(a: bytes, b: bytes) -> list[dict]:
    """Tramos de bytes que difieren entre dos buffers (con la longitud aparte)."""
    tramos = []
    n = min(len(a), len(b))
    i = 0
    while i < n:
        if a[i] != b[i]:
            j = i
            while j < n and a[j] != b[j]:
                j += 1
            tramos.append({"inicio": i, "fin": j, "bytes": j - i})
            i = j
        else:
            i += 1
    if len(a) != len(b):
        tramos.append({"inicio": n, "fin": max(len(a), len(b)),
                       "bytes": abs(len(a) - len(b)), "longitud": "a=%d b=%d" % (len(a), len(b))})
    return tramos
