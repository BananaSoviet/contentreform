"""`root.rdb`: lectura de entradas y parcheo de campos (para derivar el `root.rdb` de un pack).

Formato de una entrada (medido; el lector de referencia es `tools/rdb_names.py`):

    +0      char[8]  "IDRK0000"
    +8      u64      entry_size (bytes de la entrada en el .rdb, cabecera incluida)
    +16     u64      0x0D
    +24     u64      file_size    tamano **sin comprimir** del dato
    +32     u32      entry_type
    +36     u32      name_hash
    +40     u32      tkid
    +44     u32      flags
    +48     bytes    extras (variable)
    fin-13  <HIIHB>  0x401, fdata_offset, entry_off, fdata_index, 0

Las entradas se empaquetan con alineacion a 4 B y la cabecera del fichero
(`_DRK0000`, con el offset de la primera entrada y el numero de entradas) no se
toca aqui: este modulo **no cambia el tamano del .rdb**, solo valores de campos.

Lo que se parchea y por que (medido en `informes/t_15db2ada`):

* `file_size`: el dato crece (banco srsa o srst con pistas nuevas).
* `size_in_container` (en la cola de un `srst`): el fichero `.file` entero crece.
* `entry_off`: la entrada del `.fdata` crece de ranura (`fdata.inject(route="grow")`).
* `fdata_offset`: una entrada del `.fdata` se ha movido porque otra anterior
  crecio (`route="grow"` desplaza las de detras). El juego lee por este indice
  (medido: un repack que mueve entradas sin apuntarlas cuelga la carga).

Toda escritura va a `.tmp` y se renombra; antes de renombrar se comprueba que
solo han cambiado los bytes declarados y despues se relee el fichero.
"""
from __future__ import annotations

import dataclasses
import hashlib
import os
import struct

from .fdata import type_name

MAGIC = b"IDRK0000"
RDB_MAGIC = b"_DRK0000"
RDB_HEADER_SIZE = 0x20
ENTRY_HEADER_SIZE = 0x30
TAIL_SIZE = 13
TAIL_MAGIC = 0x401
#: Cola `External` de las entradas `srst`: en esos 13 B, `+2` es el offset de la
#: cola y `+6` el `size_in_container` (el tamano del `.file` entero).
TAIL_MAGIC_SRST = 0x0C01

#: campo -> (desplazamiento relativo a la entrada, formato struct).
#: Los desplazamientos negativos cuentan desde el final de la entrada.
CAMPOS: dict[str, tuple[int, str]] = {
    "file_size": (24, "<Q"),
    "fdata_offset": (-11, "<I"),
    "entry_off": (-7, "<I"),
    "fdata_index": (-3, "<H"),
    "magic_tail": (-13, "<H"),
}


class RdbError(Exception):
    """El `.rdb` no se puede leer o el parcheo no cuadra."""

    exit_code = 1


@dataclasses.dataclass(frozen=True)
class Entrada:
    """Una entrada `IDRK` de `root.rdb` con su cola de direccion ya decodificada."""

    offset: int
    entry_size: int
    file_size: int
    entry_type: int
    name_hash: int
    tkid: int
    flags: int
    fdata_offset: int
    entry_off: int
    fdata_index: int
    magia_cola: int

    @property
    def tipo(self) -> str:
        return type_name(self.tkid)


def leer_bytes(datos: bytes) -> list[Entrada]:
    """Recorre las entradas de un `root.rdb` en memoria (sin escribir nada)."""
    if len(datos) < RDB_HEADER_SIZE or datos[:8] != RDB_MAGIC:
        raise RdbError("no empieza por _DRK0000")
    declaradas = struct.unpack_from("<I", datos, 16)[0]
    pos = struct.unpack_from("<I", datos, 8)[0]
    if pos < 16 or pos > len(datos):
        raise RdbError("cabecera de %d B fuera del fichero" % pos)
    salida: list[Entrada] = []
    while pos + ENTRY_HEADER_SIZE <= len(datos):
        if datos[pos:pos + 8] != MAGIC:
            raise RdbError("en %#x se esperaba IDRK0000 y hay %r" % (pos, datos[pos:pos + 8]))
        entry_size, _const, file_size = struct.unpack_from("<3Q", datos, pos + 8)
        entry_type, name_hash, tkid, flags = struct.unpack_from("<4I", datos, pos + 32)
        if entry_size < ENTRY_HEADER_SIZE + 16 or pos + entry_size > len(datos):
            raise RdbError("entrada en %#x con entry_size %d" % (pos, entry_size))
        base = pos + entry_size - TAIL_SIZE
        magia, fdata_offset, entry_off, fdata_index, _cero = struct.unpack_from(
            "<HIIHB", datos, base)
        if magia not in (TAIL_MAGIC, TAIL_MAGIC_SRST):
            raise RdbError("entrada 0x%08x en %#x: cola 0x%04x (se esperaba 0x%03x o 0x%03x)"
                           % (name_hash, pos, magia, TAIL_MAGIC, TAIL_MAGIC_SRST))
        salida.append(Entrada(pos, entry_size, file_size, entry_type, name_hash, tkid,
                              flags, fdata_offset, entry_off, fdata_index, magia))
        pos += entry_size
        resto = pos % 4
        if resto:
            pos += 4 - resto
    if len(salida) != declaradas:
        raise RdbError("la cabecera declara %d entradas y se han leido %d"
                       % (declaradas, len(salida)))
    return salida


def leer(path: str) -> list[Entrada]:
    with open(path, "rb") as fh:
        return leer_bytes(fh.read())


def _pos_campo(e: Entrada, campo: str) -> tuple[int, str]:
    if campo not in CAMPOS:
        raise RdbError("campo desconocido: %r (se acepta %s)" % (campo, ", ".join(sorted(CAMPOS))))
    rel, fmt = CAMPOS[campo]
    pos = e.offset + (rel if rel >= 0 else e.entry_size + rel)
    return pos, fmt


def derivar_root_rdb(origen: str, destino: str, *, bancos: dict | None = None,
                     srsts: dict | None = None,
                     desplazamientos: dict | None = None,
                     fdata_index: int | None = None) -> dict:
    """Escribe en `destino` el `root.rdb` de `origen` con los campos al dia.

    * ``bancos``: ``{name_hash: {"file_size": (antes, despues), "entry_off": (antes, despues)}}``
      (``entry_off`` solo cuando la ranura del banco en el `.fdata` crece: ``route="grow"``).
    * ``srsts``: ``{name_hash: {"file_size": (antes, despues),
      "size_in_container": (antes, despues)}}``.
    * ``desplazamientos``: ``{name_hash: (fdata_offset_antes, fdata_offset_despues)}``
      para las entradas del `.fdata` que se han movido.
    * ``fdata_index``: si se da, todas las entradas tocadas de bancos y
      desplazamientos tienen que ser de ese bundle (``root.rdx`` indice).

    Cada ``(antes, despues)`` se comprueba contra el valor que hay: si no
    coincide, se para sin escribir. Devuelve un resumen con los cambios.
    """
    with open(origen, "rb") as fh:
        original = fh.read()
    datos = bytearray(original)
    entradas = leer_bytes(original)
    por_hash: dict[int, list[Entrada]] = {}
    for e in entradas:
        por_hash.setdefault(e.name_hash, []).append(e)

    cambios: list[dict] = []
    tramos: list[tuple[int, int]] = []

    def unica(h: int) -> Entrada:
        lista = por_hash.get(h) or []
        if len(lista) != 1:
            raise RdbError("0x%08x: %d entradas en root.rdb (se esperaba 1)" % (h, len(lista)))
        return lista[0]

    def escribir(e: Entrada, campo: str, par: tuple[int, int], motivo: str) -> None:
        antes, despues = par
        if not 0 <= despues <= 0xFFFFFFFFFFFFFFFF:
            raise RdbError("0x%08x %s: %r fuera de rango" % (e.name_hash, campo, despues))
        pos, fmt = _pos_campo(e, campo)
        if struct.calcsize(fmt) < 8 and despues > (1 << (8 * struct.calcsize(fmt))) - 1:
            raise RdbError("0x%08x %s: %d no cabe en %s" % (e.name_hash, campo, despues, fmt))
        actual = struct.unpack_from(fmt, datos, pos)[0]
        if actual != antes:
            raise RdbError("0x%08x campo %s: hay %d y se esperaba %d (%s)"
                           % (e.name_hash, campo, actual, antes, motivo))
        struct.pack_into(fmt, datos, pos, despues)
        tramos.append((pos, struct.calcsize(fmt)))
        cambios.append({"name_hash": "0x%08X" % e.name_hash, "campo": campo,
                        "antes": antes, "despues": despues, "entry_offset": e.offset,
                        "rdb_file_offset": pos, "motivo": motivo})

    for h, d in (bancos or {}).items():
        e = unica(h)
        if fdata_index is not None and e.fdata_index != fdata_index:
            raise RdbError("banco 0x%08x: fdata_index %d y se esperaba %d"
                           % (h, e.fdata_index, fdata_index))
        escribir(e, "file_size", d["file_size"], "banco srsa: tamano crudo del payload")
        if d.get("entry_off") is not None:
            escribir(e, "entry_off", d["entry_off"], "banco srsa: entry_size en el .fdata")
    for h, d in (srsts or {}).items():
        e = unica(h)
        solo_cola = e.offset + e.entry_size - TAIL_SIZE
        magia = struct.unpack_from("<H", datos, solo_cola)[0]
        if magia != 0x0C01:
            raise RdbError("cola del srst 0x%08X en rdb no es External: 0x%04x" % (h, magia))
        pos_size = solo_cola + 6
        if "size_in_container" in d:
            actual = struct.unpack_from("<I", datos, pos_size)[0]
            antes, despues = d["size_in_container"]
            if actual != antes:
                raise RdbError("srst 0x%08X size_in_container: hay %d y se esperaba %d"
                               % (h, actual, antes))
            struct.pack_into("<I", datos, pos_size, despues)
            tramos.append((pos_size, 4))
            cambios.append({"name_hash": "0x%08X" % h, "campo": "size_in_container",
                            "antes": antes, "despues": despues, "entry_offset": e.offset,
                            "rdb_file_offset": pos_size,
                            "motivo": "srst: tamano del .file con la cola External"})
        escribir(e, "file_size", d["file_size"], "srst: tamano del payload")
    for h, par in (desplazamientos or {}).items():
        e = unica(h)
        if fdata_index is not None and e.fdata_index != fdata_index:
            raise RdbError("entrada 0x%08x: fdata_index %d y se esperaba %d"
                           % (h, e.fdata_index, fdata_index))
        escribir(e, "fdata_offset", par, "entrada movida por el crecimiento de otra")

    if len(datos) != len(original):
        raise RdbError("el .rdb derivado cambio de tamano (%d -> %d)"
                       % (len(original), len(datos)))
    intocables = bytearray(original)
    for pos, ancho in tramos:
        intocables[pos:pos + ancho] = datos[pos:pos + ancho]
    if intocables != datos:
        raise RdbError("hay bytes cambiados fuera de los campos declarados")
    distintos = sum(1 for a, b in zip(original, datos) if a != b)

    tmp = destino + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(datos)
    os.replace(tmp, destino)

    # releer y comprobar: la estructura sigue leyendose y los bytes son los escritos
    comprobadas = leer(destino)
    if len(comprobadas) != len(entradas):
        raise RdbError("el .rdb derivado tiene %d entradas y el origen %d"
                       % (len(comprobadas), len(entradas)))
    with open(destino, "rb") as fh:
        if fh.read() != bytes(datos):
            raise RdbError("lo leido del .rdb derivado no es lo escrito")
    for c in cambios:
        e = unica(int(c["name_hash"], 16))
        pos, fmt = _pos_campo(e, c["campo"]) if c["campo"] != "size_in_container" else (
            e.offset + e.entry_size - TAIL_SIZE + 6, "<I")
        valor = struct.unpack_from(fmt, datos, pos)[0]
        if valor != c["despues"]:
            raise RdbError("tras escribir, 0x%s %s = %d y se esperaba %d"
                           % (c["name_hash"][2:], c["campo"], valor, c["despues"]))
    return {"ruta": destino, "bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(),
            "cambios": cambios, "bytes_distintos": distintos}


__all__ = ["CAMPOS", "Entrada", "RdbError", "derivar_root_rdb", "leer", "leer_bytes"]
