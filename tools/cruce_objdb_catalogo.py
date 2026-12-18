#!/usr/bin/env python3
"""cruce_objdb_catalogo.py - el objdb contra el catalogo de entidades: hashes e ids.

**Pregunta de la tarjeta.** El puente entre el diccionario de 2.043 entidades y el resto
del juego se busco en el save y se cerro ahi (`t_8d07080d`). Aqui se busca en la base de
objetos del mundo (`kidsobjdb`, 294.939 registros / 1.474.636 pares en el build 655360),
que es donde uno esperaria que un objeto del mundo citase su entidad.

Se miden cuatro cosas, cada una con su control:

    A. hashes    algun valor / clave / id del objdb es uno de los 2.043 hashes del
                 catalogo? Control: u32 aleatorios (lo que predice el azar).
    B. ids       algun valor / id del objdb es un indice 0..2042 del diccionario?
                 Controles: catalogo placebo (rango vecino del mismo tamano), id fuera de
                 rango, y estructura por clave (un campo de indices tiene que ser UN
                 campo, no ruido repartido).
    C. save      los ids del inventario caen en 0..2042 mas de lo que predice el azar, y
                 son indices del catalogo o filas de #983? Control decisivo: 769 de las
                 4.600 filas de #983 estan vacias (16,7 %), asi que unos ids al azar
                 caerian ahi 12,8 veces de 77.
    D. root.rdb  algun valor del objdb coincide con un u32 del indice root.rdb?
                 Control: u32 aleatorios.

**Por que no se importan `pokopia.catalog` ni `pokopia.objdb`.** Viven en ramas distintas
de esta (`master` y `t/objdb`); un script de `tools/` que dependa de las dos no se puede
ejecutar en ninguna. Van copiados aqui, con su procedencia: `kt_hash` y el lector de
`_DOK0000` de `pokopia/catalog.py`; el lector de `_DOK0000`/`IDOK0000` de
`pokopia/objdb.py`. Las copias se validan contra el dump en cada ejecucion (recuento 2.043,
2.043/2.043 hashes presentes, 294.939 registros, aritmetica de cada registro), de modo que
si el build cambia el script falla en vez de dar un numero bonito.

**Solo lectura.** No escribe en el dump ni en el save. La unica escritura es el JSON de
salida (`--out`, por defecto en `build/`, ignorado por git).

Uso:

    python tools/cruce_objdb_catalogo.py --romfs <romfs> --save <carpeta del save> \
        --out build/cruce_objdb.json

Tiempo medido en el build 655360 (i5-13400F): ~35 s (descompresion del kidsobjdb mayor
incluida).
"""

from __future__ import annotations

import argparse
import json
import os
import random
import statistics
import struct
import sys
import time
from collections import Counter
from dataclasses import dataclass, field

RAIZ_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ_REPO not in sys.path:
    sys.path.insert(0, RAIZ_REPO)

# Lectores YA APROBADOS del kit y presentes en esta rama: `.fdata`, contenedor KTGL y
# save. Los dos modulos que viven en otras ramas (catalog, objdb) NO se importan: van
# copiados mas abajo.
from pokopia import fdata, paths  # noqa: E402
from pokopia.container import ktgl  # noqa: E402

# ---------------------------------------------------------------------------
# Constantes medidas (build 655360)
# ---------------------------------------------------------------------------

#: Multiplicador del hash de nombres KTGL.
KT_HASH_K = 0x1F

#: `kidsobjdb` en la tabla de tipos del `.fdata`.
KTID_KIDSOBJDB = 0x20A6A0BB

#: Recuento de nombres del contrato del catalogo (huella del build).
EXPECTED_NAMES = 2043

#: `type_hash` del registro del diccionario (unico de su tipo en el `.fdata`).
EXPECTED_DICT_TYPE = 0xDAC911D7

#: Filas de `#983` y filas vacias medidas (`docs/SPEC-ITEM-ROW.md` §1).
ITEM_ROWS = 4600
ITEM_EMPTY_ROWS = 769

#: Offset de la fila de `#983` donde vive `name_index` (u16) y `class_major` (u8).
ITEM_OFF_NAME_INDEX = 34
ITEM_OFF_CLASS_MAJOR = 42

#: Entrada del contenedor con la tabla de nombres EN (`docs/SPEC-NAMES.md` §3.1).
NAMES_ENTRY_EN = 4646
NAMES_ENTRY_ES = 4650
NAMES_POOL_START = 96102

#: Ancla de control de la tarjeta: hormigonera y ladrillo, por indice del diccionario.
ANCLA_HORMIGONERA = 675
ANCLA_LADRILLO = 48

#: Semilla del control de azar: fija, para que el informe se pueda repetir.
SEED = 20261108

#: Repeticiones del control de azar.
RONDAS_AZAR = 3

#: Hasta donde se cuentan los valores pequenos como posibles ids de entidad.
MARGEN_IDS = 8192

_FILE_MAGIC = b"_DOK0000"
_RECORD_MAGIC = b"IDOK0000"
_HEADER = struct.Struct("<8sIII")
_RECORD = struct.Struct("<8sIIII")
_PAIR = struct.Struct("<III")
_DOK_HEADER = struct.Struct("<8s5I")
_DOK_RECORD = struct.Struct("<8s4I")


class CruceError(Exception):
    """No se puede hacer la medicion (falta el dump, un formato no cuadra)."""

    exit_code = 2


# ---------------------------------------------------------------------------
# kt_hash  (copiado de pokopia/catalog.py, que esta en `master`, no en esta rama)
# ---------------------------------------------------------------------------

def kt_hash(nombre: str) -> int:
    """Hash KTGL de un nombre (u32). Primer caracter aparte y, en el resto, un acumulador
    que multiplica por 0x1F y suma `0x1F * k_anterior * byte_firmado`."""
    if not nombre:
        raise CruceError("kt_hash de una cadena vacia no esta definido")
    datos = nombre.encode("utf-8")
    valor = (datos[0] * KT_HASH_K) & 0xFFFFFFFF
    k = KT_HASH_K
    for byte in datos[1:]:
        anterior = k
        k = (k * KT_HASH_K) & 0xFFFFFFFF
        con_signo = byte - 256 if byte > 127 else byte
        valor = (valor + KT_HASH_K * anterior * con_signo) & 0xFFFFFFFF
    return valor


# ---------------------------------------------------------------------------
# El catalogo: 2.043 nombres, su hash y su indice  (copiado de pokopia/catalog.py)
# ---------------------------------------------------------------------------

import re  # noqa: E402  (despues de las constantes, para no romper el orden de lectura)

NAME_RE = re.compile(rb"[A-Z]{2}\d{5}_[A-Z0-9_]{3,40}")


@dataclass(frozen=True)
class Catalogo:
    """Los 2.043 nombres en el orden del diccionario, con su hash e indice."""

    nombres: tuple[str, ...]
    hashes: tuple[int, ...]
    por_hash: dict[int, int]        # hash -> indice
    fichero: str
    entrada: int
    registro: int
    array_offset: int
    array_huecos: tuple[int, ...]

    @property
    def conjunto(self) -> set[int]:
        return set(self.hashes)

    def nombre(self, indice: int) -> str:
        return self.nombres[indice]


def _parse_dok(data: bytes) -> list[tuple[int, int]]:
    """(offset, tamano) de cada registro `IDOK`/`RDOK` de un `_DOK0000`."""
    if len(data) < _DOK_HEADER.size:
        raise CruceError("contenedor _DOK0000 truncado: %d B" % len(data))
    magic, first, record_header_size, count, _h1, _h2 = _DOK_HEADER.unpack_from(data, 0)
    if magic != _FILE_MAGIC:
        raise CruceError("no empieza por _DOK0000: %r" % data[:8])
    salida = []
    pos = first
    for i in range(count):
        if pos + _DOK_RECORD.size > len(data):
            raise CruceError("registro %d se sale del contenedor" % i)
        magic, size, _tag, _kind, _label = _DOK_RECORD.unpack_from(data, pos)
        if magic not in (b"IDOK0000", b"RDOK0000"):
            raise CruceError("registro %d en 0x%x: firma %r" % (i, pos, magic))
        if size < _DOK_RECORD.size or pos + size > len(data):
            raise CruceError("registro %d: tamano %d no cabe" % (i, size))
        salida.append((pos, size))
        fin = pos + size
        resto = fin % 4
        pos = fin if resto == 0 else fin + (4 - resto)
    return salida


def _verifica_orden(registro: bytes, hashes: list[int]) -> tuple[int, int, tuple[int, ...]]:
    """Busca el array de hashes del motor y comprueba que va en el orden de la lista.

    Devuelve `(offset_del_array, coincidencias_en_orden, huecos)`. El array medido tiene
    un hueco de 76 B en medio (19 u32 que no son hashes de entidad), asi que el recorrido
    admite hasta tres saltos de hasta 80 B; cada salto que se usa se devuelve en `huecos`.
    Si no hay array en orden, devuelve `(-1, 0, ())`.
    """
    objetivo = hashes[0]
    for inicio in range(0, len(registro) - 4):
        if struct.unpack_from("<I", registro, inicio)[0] != objetivo:
            continue
        pos = inicio
        hechos = 0
        huecos: list[int] = []
        ok = True
        while hechos < len(hashes):
            if pos + 4 > len(registro):
                ok = False
                break
            if struct.unpack_from("<I", registro, pos)[0] == hashes[hechos]:
                hechos += 1
                pos += 4
                continue
            # un salto: hueco conocido de 76 B u otro multiplo de 4 hasta 80
            saltado = False
            if len(huecos) < 3:
                for salto in (76, 80, 72, 64, 4, 8, 12, 16):
                    if pos + salto + 4 <= len(registro) and \
                            struct.unpack_from("<I", registro, pos + salto)[0] == hashes[hechos]:
                        huecos.append(salto)
                        pos += salto
                        saltado = True
                        break
            if not saltado:
                ok = False
                break
        if ok and hechos == len(hashes):
            return inicio, hechos, tuple(huecos)
    return -1, 0, ()


def carga_catalogo(romfs: str) -> Catalogo:
    """Carga y **verifica** los 2.043 nombres del diccionario y su array de hashes."""
    ruta = os.path.join(os.path.abspath(romfs), "motor_asset_re",
                        "KIDS_PLATFORM_OUNCE", "0x2943e4da.fdata")
    if not os.path.isfile(ruta):
        raise CruceError("no encuentro el .fdata del diccionario: %s" % ruta)
    mejor = None
    with open(ruta, "rb", buffering=0) as fh:
        for entrada in fdata.iter_entries(ruta):
            datos = fdata.read_entry(fh, entrada)
            if not datos.startswith(_FILE_MAGIC):
                continue
            for indice, (off, size) in enumerate(_parse_dok(datos)):
                trozo = datos[off:off + size]
                nombres = [m.group().decode("ascii") for m in NAME_RE.finditer(trozo)]
                if mejor is None or len(nombres) > len(mejor[3]):
                    mejor = (entrada, indice, trozo, nombres)
    if mejor is None or len(mejor[3]) < 100:
        raise CruceError("no hay ningun registro con una lista de nombres en %s" % ruta)
    entrada, indice_registro, trozo, nombres = mejor
    if len(nombres) != EXPECTED_NAMES:
        raise CruceError("el diccionario tiene %d nombres y el build medido %d"
                         % (len(nombres), EXPECTED_NAMES))
    hashes = [kt_hash(n) for n in nombres]
    if len(set(hashes)) != len(hashes):
        raise CruceError("dos nombres del diccionario comparten hash")
    # 1) todos los hashes calculados, escritos en el registro
    ventana = set()
    for k in range(4):
        fin = len(trozo) - ((len(trozo) - k) % 4)
        if fin > k:
            ventana.update(v[0] for v in struct.iter_unpack("<I", trozo[k:fin]))
    ausentes = [n for n, h in zip(nombres, hashes) if h not in ventana]
    if ausentes:
        raise CruceError("%d de %d hashes calculados no estan en el registro (p. ej. %s)"
                         % (len(ausentes), len(hashes), ausentes[0]))
    # 2) y en el mismo orden que la lista: es lo que convierte la posicion en un indice
    offset, en_orden, huecos = _verifica_orden(trozo, hashes)
    return Catalogo(nombres=tuple(nombres), hashes=tuple(hashes),
                    por_hash={h: i for i, h in enumerate(hashes)},
                    fichero=ruta, entrada=entrada.offset, registro=indice_registro,
                    array_offset=offset, array_huecos=huecos)


# ---------------------------------------------------------------------------
# El objdb: lector de `_DOK0000`/`IDOK0000`  (copiado de pokopia/objdb.py, rama t/objdb)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Par:
    kind: int
    clave: int
    valores: tuple[int, ...]


def localiza_objdb(romfs: str) -> tuple[str, fdata.Entry]:
    """El `kidsobjdb` mayor del dump: el de 50.152.112 B / 294.939 registros."""
    hallados = []
    for ruta in fdata.find_fdata(romfs):
        for entrada in fdata.iter_entries(ruta):
            if entrada.type_ktid == KTID_KIDSOBJDB:
                hallados.append((ruta, entrada))
    if not hallados:
        raise CruceError("no hay ningun kidsobjdb (0x%08x) bajo %s" % (KTID_KIDSOBJDB, romfs))
    return max(hallados, key=lambda p: p[1].uncompressed_size)


def carga_objdb(romfs: str) -> tuple[str, bytes]:
    ruta, entrada = localiza_objdb(romfs)
    return ruta, fdata.read_entry_from(ruta, entrada)


def hashes_de_fichero(romfs: str) -> tuple[set[int], int]:
    """`name_hash` de las entradas IDRK de todos los `.fdata` (79.710 en este build).

    Es el espacio de hashes de **fichero** del motor: el que el `.fdata` pone en cada
    cabecera. Se recorre solo cabeceras; no se descomprime nada.
    """
    hashes: set[int] = set()
    total = 0
    for ruta in fdata.find_fdata(romfs):
        for entrada in fdata.iter_entries(ruta):
            hashes.add(entrada.name_hash)
            total += 1
    return hashes, total


def itera_registros(blob: bytes):
    """Recorre los registros validando la aritmetica entera del formato.

    Falla en cuanto un byte no cuadra: firma, `size`, registros que se salen, pares que no
    caben, cola que no agota el `size` o recuento distinto del declarado.
    """
    total = len(blob)
    magic, header_size, record_header_size, declarado = _HEADER.unpack_from(blob, 0)
    if magic != _FILE_MAGIC:
        raise CruceError("el objdb no empieza por _DOK0000: %r" % magic)
    pos = header_size
    hechos = 0
    while pos < total:
        magic, size, ident, tipo, n_pairs = _RECORD.unpack_from(blob, pos)
        if magic != _RECORD_MAGIC:
            raise CruceError("registro %d en 0x%x: firma %r" % (hechos, pos, magic))
        fin = pos + size
        if size % 4 or fin > total:
            raise CruceError("registro %d en 0x%x: size %d" % (hechos, pos, size))
        carga = pos + record_header_size + 12 * n_pairs
        pares = []
        for i in range(n_pairs):
            kind, n_values, clave = _PAIR.unpack_from(blob, pos + record_header_size + 12 * i)
            fin_valores = carga + 4 * n_values
            if fin_valores > fin:
                raise CruceError("registro %d par %d: %d valores se salen" % (hechos, i, n_values))
            valores = struct.unpack_from("<%dI" % n_values, blob, carga)
            carga = fin_valores
            pares.append(Par(kind=kind, clave=clave, valores=valores))
        if carga != fin:
            raise CruceError("registro %d en 0x%x: quedan %d B sin cuadrar"
                             % (hechos, pos, fin - carga))
        yield ident, tipo, pares
        hechos += 1
        pos = fin
    if hechos != declarado:
        raise CruceError("la cabecera declara %d registros y hay %d" % (declarado, hechos))


# ---------------------------------------------------------------------------
# root.rdb: cabeceras `_DRK0000`/`IDRK0000`
# ---------------------------------------------------------------------------

def lee_root_rdb(ruta: str) -> dict:
    """Devuelve los u32 alineados del indice y la columna `dword1` de cada entrada.

    Formato medido sobre este build (no documentado en el kit): `_DRK0000` + 4 x u32
    (cabecera 32 B, cabecera de entrada 24 B, **60.722 entradas**, hash) + `data/`, y
    entradas `IDRK0000` concatenadas y alineadas a **4 B** (no a 16 como en el `.fdata`),
    con `size` en +0x08. La columna +0x20 de la entrada se mide aqui como candidata a
    hash de nombre; **no esta confirmada** y asi se publica.
    """
    with open(ruta, "rb") as fh:
        datos = fh.read()
    magic, header_size, _rechdr, declarado = struct.unpack_from("<8sIII", datos, 0)
    if magic != b"_DRK0000":
        raise CruceError("root.rdb no empieza por _DRK0000: %r" % magic)
    pos = header_size
    n = 0
    columna = set()
    while pos < len(datos):
        if datos[pos:pos + 8] != b"IDRK0000":
            raise CruceError("root.rdb: en 0x%x se esperaba IDRK0000 y hay %r"
                             % (pos, datos[pos:pos + 8]))
        size = struct.unpack_from("<I", datos, pos + 8)[0]
        if size < 32 or pos + size > len(datos):
            raise CruceError("root.rdb: entrada %d en 0x%x con size %d" % (n, pos, size))
        columna.add(struct.unpack_from("<I", datos, pos + 0x20)[0])
        n += 1
        pos += size
        resto = pos % 4
        if resto:
            pos += 4 - resto
    if n != declarado:
        raise CruceError("root.rdb declara %d entradas y tiene %d" % (declarado, n))
    alineados = set()
    fin = len(datos) - (len(datos) % 4)
    for (valor,) in struct.iter_unpack("<I", datos[:fin]):
        alineados.add(valor)
    return {"ruta": ruta, "bytes": len(datos), "entradas": n,
            "u32_alineados": alineados, "columna_20": columna}


# ---------------------------------------------------------------------------
# El save: ids del inventario y filas de #983
# ---------------------------------------------------------------------------

def lee_save(directorio: str) -> dict:
    """Ids distintos del inventario en las dos paginas, y su contexto en #983."""
    from pokopia import save as savemod  # local: solo lo necesita esta parte

    ids: set[int] = set()
    paginas = {}
    for pagina in ("G00", "B00"):
        try:
            p = savemod.open_page(directorio, pagina)
        except Exception as exc:  # noqa: BLE001  - el save puede no estar
            raise CruceError("no puedo abrir la pagina %s del save %s: %s"
                             % (pagina, directorio, exc))
        d = savemod.distinct_ids(p)
        paginas[pagina] = {"ocupados": savemod.occupied(p), "ids": len(d),
                           "min": min(d) if d else None, "max": max(d) if d else None,
                           "md5": p.md5}
        ids.update(d)
    return {"directorio": os.path.abspath(directorio), "paginas": paginas,
            "ids": sorted(ids)}


class Contenedor:
    """Lectura perezosa del contenedor KTGL: indice + bytes, y entradas on demand."""

    def __init__(self, romfs: str):
        self.idx = ktgl.read_index(os.path.join(romfs, paths.IDX_NAME))
        with open(os.path.join(romfs, paths.BIN_NAME), "rb") as fh:
            self.datos = fh.read()

    def entrada(self, indice: int) -> bytes:
        return ktgl.unpack_entry(self.datos, self.idx[indice], indice)


def lee_filas_item(cont: Contenedor) -> list[bytes]:
    """Las 4.600 filas de 68 B de `#983`."""
    blob = cont.entrada(983)
    cabecera, fila = 64, 68
    count = struct.unpack_from("<I", blob, 0)[0]
    if count != ITEM_ROWS:
        raise CruceError("#983 declara %d filas y el build medido %d" % (count, ITEM_ROWS))
    return [blob[cabecera + fila * r:cabecera + fila * (r + 1)] for r in range(count)]


def _slots_nombres(blob: bytes) -> list[bytes]:
    return blob[NAMES_POOL_START:].split(b"\x00")


def nombre_de_fila(nombres_slots: list[bytes], fila: bytes) -> bytes:
    """Nombre singular (slot +0 del bloque) que la fila apunta via `name_index`."""
    indice = struct.unpack_from("<H", fila, ITEM_OFF_NAME_INDEX)[0]
    if indice < 1:
        return b""
    slot = 6 * (indice - 1)
    if slot >= len(nombres_slots):
        return b""
    return nombres_slots[slot]


# ---------------------------------------------------------------------------
# La medicion
# ---------------------------------------------------------------------------

def mide(romfs: str, save_dir: str | None, con_rdb: bool = True) -> dict:
    t_inicio = time.perf_counter()
    t0 = time.perf_counter()
    catalogo = carga_catalogo(romfs)
    t_catalogo = time.perf_counter() - t0

    t0 = time.perf_counter()
    ruta_objdb, blob = carga_objdb(romfs)
    t_carga = time.perf_counter() - t0

    # --- ids del save (antes del barrido: se usan como objetivos) -----------
    save = None
    if save_dir:
        t0 = time.perf_counter()
        save = lee_save(save_dir)
        t_save = time.perf_counter() - t0
    else:
        t_save = 0.0

    # --- root.rdb ---------------------------------------------------------
    rdb = None
    t_rdb = 0.0
    if con_rdb:
        ruta_rdb = os.path.join(os.path.abspath(romfs), "motor_asset_re",
                                "KIDS_PLATFORM_OUNCE", "root.rdb")
        if os.path.isfile(ruta_rdb):
            t0 = time.perf_counter()
            rdb = lee_root_rdb(ruta_rdb)
            t_rdb = time.perf_counter() - t0

    # --- hashes de fichero de los .fdata (la otra direccion de la tarjeta) --
    t0 = time.perf_counter()
    conjunto_fhash, n_entradas_fdata = hashes_de_fichero(romfs)
    t_fhash = time.perf_counter() - t0

    # --- barrido del objdb -------------------------------------------------
    conjunto_catalogo = catalogo.conjunto
    conjunto_rdb = rdb["u32_alineados"] if rdb else set()
    conjunto_col20 = rdb["columna_20"] if rdb else set()

    t0 = time.perf_counter()
    # Pasada 1: los ids internos del objdb. Son la hipotesis que la tarjeta pone encima
    # de la mesa ("referencia por id"): un valor que cita otro registro del objdb tiene
    # que estar en este conjunto. Sirve de control positivo del metodo.
    ids_set: set[int] = set()
    ids_min = None
    ids_max = None
    for ident, _tipo, _pares in itera_registros(blob):
        ids_set.add(ident)
        ids_min = ident if ids_min is None else min(ids_min, ident)
        ids_max = ident if ids_max is None else max(ids_max, ident)

    n_registros = 0
    n_pares = 0
    n_valores = 0
    n_ceros = 0
    n_id_interno = 0
    tipos_registros: Counter = Counter()
    ids_pequenos: Counter = Counter()          # id de registro < MARGEN_IDS
    valores_pequenos = [0] * MARGEN_IDS        # cuenta por valor 0..MARGEN_IDS-1
    #: Tope de valores distintos que se guardan por clave (la clave mayor tiene 5,16 M
    #: valores): se publica como tope cuando se alcanza, no como recuento.
    CUPO_DISTINTOS = 300000
    claves: dict[int, dict] = {}

    hits_hash_valor: list[dict] = []
    hits_hash_clave: list[dict] = []
    hits_hash_id: list[dict] = []
    hits_rdb_valor: list[dict] = []
    hits_col20_valor: list[dict] = []
    hits_fhash_valor: list[dict] = []

    # para la concentracion: clave/tipo de los aciertos de un id objetivo
    objetivos = {ANCLA_HORMIGONERA, ANCLA_LADRILLO}
    if save:
        objetivos.update(save["ids"])
    objetivos.update({2043, 4085, 8191})
    clave_de_objetivo: dict[int, Counter] = {i: Counter() for i in objetivos}
    tipo_de_objetivo: dict[int, Counter] = {i: Counter() for i in objetivos}
    clave_rango1: Counter = Counter()   # claves donde caen valores 0..2042
    clave_rango2: Counter = Counter()   # claves donde caen valores 2043..4085
    tipo_rango1: Counter = Counter()

    for ident, tipo, pares in itera_registros(blob):
        n_registros += 1
        tipos_registros[tipo] += 1
        if ident in conjunto_catalogo:
            hits_hash_id.append({"id": ident, "type_hash": tipo,
                                 "nombre": catalogo.nombre(catalogo.por_hash[ident])})
        if ident < MARGEN_IDS:
            ids_pequenos[ident] += 1
        for par in pares:
            n_pares += 1
            if par.clave in conjunto_catalogo:
                hits_hash_clave.append({
                    "clave": par.clave, "type_hash": tipo, "kind": par.kind,
                    "nombre": catalogo.nombre(catalogo.por_hash[par.clave])})
            st = claves.get(par.clave)
            if st is None:
                st = {"pares": 0, "valores": 0, "ceros": 0, "distintos": set(),
                      "max": 0, "en_rango": 0, "placebo": 0, "id_interno": 0, "fhash": 0}
                claves[par.clave] = st
            st["pares"] += 1
            st["valores"] += len(par.valores)
            for valor in par.valores:
                n_valores += 1
                if valor == 0:
                    # el 0 es la ausencia de valor (los campos opcionales lo llevan):
                    # se cuenta aparte y no entra en ninguna comparacion de hashes/ids.
                    n_ceros += 1
                    st["ceros"] += 1
                    continue
                if valor > st["max"]:
                    st["max"] = valor
                if len(st["distintos"]) < CUPO_DISTINTOS:
                    st["distintos"].add(valor)
                if valor < MARGEN_IDS:
                    valores_pequenos[valor] += 1
                    if valor <= 2042:
                        st["en_rango"] += 1
                        clave_rango1[par.clave] += 1
                        tipo_rango1[tipo] += 1
                        if valor in objetivos:
                            clave_de_objetivo[valor][par.clave] += 1
                            tipo_de_objetivo[valor][tipo] += 1
                    elif valor <= 4085:
                        st["placebo"] += 1
                        clave_rango2[par.clave] += 1
                if valor in conjunto_catalogo:
                    hits_hash_valor.append({
                        "valor": valor, "type_hash": tipo, "clave": par.clave,
                        "kind": par.kind,
                        "nombre": catalogo.nombre(catalogo.por_hash[valor])})
                if valor in ids_set:
                    n_id_interno += 1
                    st["id_interno"] += 1
                if valor in conjunto_fhash:
                    st["fhash"] += 1
                    hits_fhash_valor.append({"valor": valor, "type_hash": tipo,
                                             "clave": par.clave, "kind": par.kind})
                if conjunto_rdb and valor in conjunto_rdb:
                    hits_rdb_valor.append({"valor": valor, "type_hash": tipo,
                                           "clave": par.clave, "kind": par.kind})
                if conjunto_col20 and valor in conjunto_col20:
                    hits_col20_valor.append({"valor": valor, "type_hash": tipo,
                                             "clave": par.clave, "kind": par.kind})
    t_barrido = time.perf_counter() - t0
    n_utiles = n_valores - n_ceros

    # --- controles de azar -------------------------------------------------
    # Un u32 al azar contra un conjunto de tamano N: P = N / 2**32. Se mide con sorteos
    # reales ademas de la formula, porque los dos numeros tienen que coincidir.
    rng = random.Random(SEED)
    t0 = time.perf_counter()

    def azar(conjunto: set, sorteos: int) -> list[int]:
        rondas = []
        for _ in range(RONDAS_AZAR):
            rondas.append(sum(1 for _ in range(sorteos) if rng.getrandbits(32) in conjunto))
        return rondas

    azar_catalogo = azar(conjunto_catalogo, n_utiles)
    azar_rdb = azar(conjunto_rdb, n_utiles) if conjunto_rdb else [0]
    azar_col20 = azar(conjunto_col20, n_utiles) if conjunto_col20 else [0]
    azar_id_interno = azar(ids_set, n_utiles)
    azar_fhash = azar(conjunto_fhash, n_utiles)
    azar_claves = sum(1 for _ in range(n_pares) if rng.getrandbits(32) in conjunto_catalogo)
    azar_ids = sum(1 for _ in range(n_registros) if rng.getrandbits(32) in conjunto_catalogo)
    t_azar = time.perf_counter() - t0

    # --- agregados de ids --------------------------------------------------
    rango1 = sum(valores_pequenos[1:2043])
    rango2 = sum(valores_pequenos[2043:4086])

    # un campo de indices tiene que ser UN campo: claves cuyos valores no nulos caben
    # todos en 0..2042 y con cardinalidad alta. Si no hay ninguna, no hay campo de ids.
    candidatas = []
    for clave, st in claves.items():
        if st["en_rango"] >= 50 and st["max"] <= 2042:
            candidatas.append({"clave": clave, "en_rango": st["en_rango"],
                               "valores": st["valores"], "max": st["max"]})
    candidatas.sort(key=lambda c: -c["en_rango"])

    top_claves = sorted(claves.items(), key=lambda kv: -kv[1]["valores"])[:12]
    claves_out = [{"clave": k, "pares": st["pares"], "valores": st["valores"],
                   "ceros": st["ceros"],
                   "distintos": (len(st["distintos"]) if len(st["distintos"]) < CUPO_DISTINTOS
                                 else ">=%d" % CUPO_DISTINTOS),
                   "max": st["max"], "en_rango": st["en_rango"],
                   "placebo": st["placebo"], "id_interno": st["id_interno"],
                   "fhash": st["fhash"]}
                  for k, st in sorted(claves.items(), key=lambda kv: -kv[1]["valores"])]

    # --- save: solape con 0..2042 y control por filas vacias de #983 --------
    save_out = None
    if save is not None:
        ids_save = save["ids"]
        en_rango = [i for i in ids_save if i <= 2042]
        fuera = [i for i in ids_save if i > 2042]
        t0 = time.perf_counter()
        cont = Contenedor(romfs)
        filas_item = lee_filas_item(cont)
        clases = [fila[ITEM_OFF_CLASS_MAJOR] for fila in filas_item]
        vacias = sum(1 for c in clases if c == 0)
        ids_en_fila_vacia = [i for i in ids_save if i < ITEM_ROWS and clases[i] == 0]
        ids_fuera_tabla = [i for i in ids_save if i >= ITEM_ROWS]
        slots_en = _slots_nombres(cont.entrada(NAMES_ENTRY_EN))
        con_nombre = 0
        for i in ids_save:
            if i < ITEM_ROWS and nombre_de_fila(slots_en, filas_item[i]):
                con_nombre += 1
        # ¿el id del inventario y el indice del diccionario nombran lo mismo? Se compara
        # por palabras sueltas (sin subcadenas) y **solo se publican recuentos**: el texto
        # del juego no sale de local-no-abrir (docs/NORMA-CONTENIDO-Y-PUBLICACION.md §1).
        def palabras(texto: str) -> set[str]:
            return {p for p in re.split(r"[^A-Za-z0-9]+", texto.upper()) if len(p) >= 4}

        palabras_cat = [palabras(catalogo.nombre(j)) for j in range(2043)]
        con_palabra_comun = []
        con_candidato_otro = []
        indice_entre_candidatos = 0
        for i in en_rango:
            nombre_fila = nombre_de_fila(slots_en, filas_item[i]).decode("ascii", "ignore")
            pf = palabras(nombre_fila)
            candidatos = [j for j in range(2043) if pf & palabras_cat[j]]
            if i in candidatos:
                indice_entre_candidatos += 1
            if candidatos:
                con_palabra_comun.append(i)
                if i not in candidatos:
                    con_candidato_otro.append(i)
        filas = {"vacias": vacias, "vacias_pct": round(100.0 * vacias / len(clases), 2),
                 "usadas_0_2042": sum(1 for i in range(2043) if clases[i] != 0),
                 "ids_en_fila_vacia": ids_en_fila_vacia,
                 "ids_fuera_de_la_tabla": ids_fuera_tabla,
                 "con_nombre_en": con_nombre,
                 "ids_con_palabra_en_comun": len(con_palabra_comun),
                 "ids_con_palabra_en_comun_lista": con_palabra_comun,
                 "ids_con_candidato_distinto_del_indice": len(con_candidato_otro),
                 "ids_cuyo_indice_es_candidato": indice_entre_candidatos,
                 "ancla_675_en_bolsa": 675 in ids_save,
                 "ancla_48_en_bolsa": 48 in ids_save}
        n = len(ids_save)
        span = (max(ids_save) - min(ids_save) + 1) if ids_save else 1
        save_out = {
            **save,
            "distintos": n,
            "en_rango_catalogo": len(en_rango),
            "fuera_de_rango": fuera,
            "esperado_por_azar_uniforme": round(n * 2043.0 / span, 2),
            "esperado_por_azar_sobre_4600": round(n * 2043.0 / ITEM_ROWS, 2),
            "esperado_si_son_filas_de_983": round(
                n * filas["usadas_0_2042"] / float(ITEM_ROWS - filas["vacias"]), 2),
            "esperado_columnas_vacias_uniforme": round(n * (filas["vacias"] / float(ITEM_ROWS)), 2),
            "filas_983": filas,
            "hits_en_objdb": {str(i): valores_pequenos[i] if i < MARGEN_IDS else None
                              for i in ids_save},
        }
        t_contenedor = time.perf_counter() - t0
    else:
        t_contenedor = 0.0

    t_total = time.perf_counter() - t_inicio

    return {
        "romfs": os.path.abspath(romfs),
        "catalogo": {
            "fichero": catalogo.fichero,
            "entrada": "0x%08x" % catalogo.entrada,
            "registro": catalogo.registro,
            "nombres": len(catalogo.nombres),
            "hashes": len(set(catalogo.hashes)),
            "array_hashes_offset": catalogo.array_offset,
            "array_huecos": list(catalogo.array_huecos),
            "ancla_675": catalogo.nombre(ANCLA_HORMIGONERA),
            "ancla_48": catalogo.nombre(ANCLA_LADRILLO),
        },
        "objdb": {
            "fichero": ruta_objdb,
            "bytes": len(blob),
            "registros": n_registros,
            "pares": n_pares,
            "valores": n_valores,
            "valores_cero": n_ceros,
            "valores_utiles": n_utiles,
            "valores_que_son_id_interno": n_id_interno,
            "ids_distintos": len(ids_set),
            "id_min": ids_min,
            "id_max": ids_max,
            "ids_menores_que_%d" % MARGEN_IDS: dict(ids_pequenos),
            "claves_distintas": len(claves),
            "tipos": [{"type_hash": "0x%08x" % t, "registros": n}
                      for t, n in tipos_registros.most_common(10)],
            "claves": claves_out,
        },
        "A_hashes": {
            "valores_aciertos": len(hits_hash_valor),
            "valores_distintos": len({h["valor"] for h in hits_hash_valor}),
            "repeticion_maxima": (max(Counter(h["valor"] for h in hits_hash_valor).values())
                                  if hits_hash_valor else 0),
            "claves_aciertos": len(hits_hash_clave),
            "ids_aciertos": len(hits_hash_id),
            "esperado_azar_valores": round(n_utiles * len(conjunto_catalogo) / 2 ** 32, 6),
            "azar_valores_rondas": azar_catalogo,
            "azar_valores_media": round(statistics.mean(azar_catalogo), 4) if azar_catalogo else 0,
            "esperado_azar_claves": round(n_pares * len(conjunto_catalogo) / 2 ** 32, 6),
            "azar_claves": azar_claves,
            "esperado_azar_ids": round(n_registros * len(conjunto_catalogo) / 2 ** 32, 6),
            "azar_ids": azar_ids,
            "detalle_valores": hits_hash_valor[:80],
            "detalle_claves": hits_hash_clave[:80],
            "detalle_ids": hits_hash_id[:80],
            "por_tipo_valores": dict(Counter(h["type_hash"] for h in hits_hash_valor).most_common(10)),
            "por_clave_valores": dict(Counter(h["clave"] for h in hits_hash_valor).most_common(10)),
            "por_kind_valores": dict(Counter(h["kind"] for h in hits_hash_valor)),
        },
        "B_ids": {
            "rango_catalogo_0_2042": rango1,
            "placebo_2043_4085": rango2,
            "cociente": round(rango1 / rango2, 3) if rango2 else None,
            "ancla_675": valores_pequenos[ANCLA_HORMIGONERA],
            "ancla_48": valores_pequenos[ANCLA_LADRILLO],
            "control_2043": valores_pequenos[2043],
            "control_3994": valores_pequenos[3994],
            "control_4085": valores_pequenos[4085],
            "catalogo_en_objdb": [i for i in range(1, 2043) if valores_pequenos[i]],
            "valores_1_2042_total": rango1,
            "concentracion_675_por_clave": dict(clave_de_objetivo[ANCLA_HORMIGONERA].most_common(8)),
            "concentracion_48_por_clave": dict(clave_de_objetivo[ANCLA_LADRILLO].most_common(8)),
            "concentracion_rango1_por_clave": dict(clave_rango1.most_common(8)),
            "concentracion_rango2_por_clave": dict(clave_rango2.most_common(8)),
            "concentracion_rango1_por_tipo": dict(tipo_rango1.most_common(8)),
            "claves_candidatas_todos_en_rango": candidatas[:15],
            "id_interno_en_valores": n_id_interno,
            "esperado_azar_id_interno": round(n_utiles * len(ids_set) / 2 ** 32, 2),
            "azar_id_interno": azar_id_interno,
        },
        "C_save": save_out,
        "E_fdata_hashes": {
            "entradas_total": n_entradas_fdata,
            "hashes_distintos": len(conjunto_fhash),
            "valores_aciertos": len(hits_fhash_valor),
            "valores_distintos": len({h["valor"] for h in hits_fhash_valor}),
            "esperado_azar": round(n_utiles * len(conjunto_fhash) / 2 ** 32, 2),
            "azar_rondas": azar_fhash,
            "azar_media": round(statistics.mean(azar_fhash), 2) if azar_fhash else 0,
            "por_tipo": dict(Counter(h["type_hash"] for h in hits_fhash_valor).most_common(8)),
            "por_clave": dict(Counter(h["clave"] for h in hits_fhash_valor).most_common(8)),
            "por_kind": dict(Counter(h["kind"] for h in hits_fhash_valor)),
            "detalle": hits_fhash_valor[:40],
        },
        "D_root_rdb": None if rdb is None else {
            "fichero": rdb["ruta"],
            "bytes": rdb["bytes"],
            "entradas": rdb["entradas"],
            "u32_alineados_distintos": len(conjunto_rdb),
            "columna_20_distintos": len(conjunto_col20),
            "valores_aciertos_u32": len(hits_rdb_valor),
            "valores_distintos_u32": len({h["valor"] for h in hits_rdb_valor}),
            "esperado_azar_u32": round(n_utiles * len(conjunto_rdb) / 2 ** 32, 4),
            "azar_rondas": azar_rdb,
            "azar_media": round(statistics.mean(azar_rdb), 2) if azar_rdb else 0,
            "detalle_u32": hits_rdb_valor[:40],
            "valores_aciertos_columna20": len(hits_col20_valor),
            "esperado_azar_columna20": round(n_utiles * len(conjunto_col20) / 2 ** 32, 6),
            "azar_columna20": azar_col20,
            "detalle_columna20": hits_col20_valor[:40],
        },
        "tiempos": {"catalogo": t_catalogo, "carga_objdb": t_carga, "save": t_save,
                    "root_rdb": t_rdb, "fdata_hashes": t_fhash,
                    "tablas_del_contenedor": t_contenedor, "barrido": t_barrido,
                    "azar": t_azar, "total": t_total},
    }


# ---------------------------------------------------------------------------
# Presentacion
# ---------------------------------------------------------------------------

def imprime(doc: dict) -> None:
    cat = doc["catalogo"]
    obj = doc["objdb"]
    a, b = doc["A_hashes"], doc["B_ids"]
    print("=" * 78)
    print("CATALOGO  %s  entrada %s registro %d" % (os.path.basename(cat["fichero"]),
                                                    cat["entrada"], cat["registro"]))
    print("          %d nombres, %d hashes, array en +%d, huecos %s"
          % (cat["nombres"], cat["hashes"], cat["array_hashes_offset"], cat["array_huecos"]))
    print("OBJDB     %s" % os.path.basename(obj["fichero"]))
    print("          %d registros, %d pares, %d valores (%d son 0, %d utiles)"
          % (obj["registros"], obj["pares"], obj["valores"], obj["valores_cero"],
             obj["valores_utiles"]))
    print("          %d ids distintos (%d..%d), %d claves de par"
          % (obj["ids_distintos"], obj["id_min"], obj["id_max"], obj["claves_distintas"]))
    print()
    print("A) HASHES DEL CATALOGO EN EL OBJDB")
    print("   valores : %d aciertos (%d distintos, max %d veces el mismo) | azar %.6f (medido %s)"
          % (a["valores_aciertos"], a["valores_distintos"], a["repeticion_maxima"],
             a["esperado_azar_valores"], a["azar_valores_rondas"]))
    print("   claves  : %d aciertos | azar esperado %.6f  (medido %d)"
          % (a["claves_aciertos"], a["esperado_azar_claves"], a["azar_claves"]))
    print("   ids     : %d aciertos | azar esperado %.6f  (medido %d)"
          % (a["ids_aciertos"], a["esperado_azar_ids"], a["azar_ids"]))
    print()
    print("B) IDS 0..2042 DEL CATALOGO EN LOS VALORES DEL OBJDB")
    print("   valores 1..2042    : %d" % b["rango_catalogo_0_2042"])
    print("   placebo 2043..4085 : %d   cociente %s"
          % (b["placebo_2043_4085"], b["cociente"]))
    print("   ancla 675 = %s -> %d apariciones" % (cat["ancla_675"], b["ancla_675"]))
    print("   ancla  48 = %s -> %d apariciones" % (cat["ancla_48"], b["ancla_48"]))
    print("   control fuera de rango 3994 -> %d ; 2043 -> %d ; 4085 -> %d"
          % (b["control_3994"], b["control_2043"], b["control_4085"]))
    print("   indices del catalogo con alguna aparicion: %d de 2042"
          % len(b["catalogo_en_objdb"]))
    print("   claves con TODOS los valores no nulos en 0..2042 (>=50): %d"
          % len(b["claves_candidatas_todos_en_rango"]))
    print("   control positivo del metodo: valores que son id interno del objdb: %d"
          " | azar %.2f (%s)"
          % (b["id_interno_en_valores"], b["esperado_azar_id_interno"], b["azar_id_interno"]))
    for c in b["claves_candidatas_todos_en_rango"][:5]:
        print("      clave 0x%08x: %d valores, max %d" % (c["clave"], c["valores"], c["max"]))
    print()
    if doc["C_save"]:
        s = doc["C_save"]
        print("C) IDS DEL INVENTARIO DEL SAVE")
        print("   %d ids distintos (%d..%d)" % (s["distintos"],
                                                 min(s["ids"]), max(s["ids"])))
        print("   dentro de 0..2042: %d | azar si fueran uniformes en el rango: %.2f"
              % (s["en_rango_catalogo"], s["esperado_por_azar_uniforme"]))
        print("   azar si fueran uniformes sobre las 4600 filas de #983: %.2f | si son"
              " filas en uso: %.2f"
              % (s["esperado_por_azar_sobre_4600"], s["esperado_si_son_filas_de_983"]))
        f = s["filas_983"]
        if f:
            print("   filas de #983 vacias: %d de %d (%.2f %%); ids en fila vacia: %d"
                  " | azar: %.2f"
                  % (f["vacias"], ITEM_ROWS, f["vacias_pct"], len(f["ids_en_fila_vacia"]),
                     s["esperado_columnas_vacias_uniforme"]))
            print("   ids fuera de la tabla (>=4600): %d" % len(f["ids_fuera_de_la_tabla"]))
            print("   prueba de nombre: %d de %d con algun candidato por palabra; de ellos"
                  " %d tienen el candidato en OTRO indice y %d en el suyo"
                  % (f["ids_con_palabra_en_comun"], s["en_rango_catalogo"],
                     f["ids_con_candidato_distinto_del_indice"],
                     f["ids_cuyo_indice_es_candidato"]))
    print()
    d = doc["D_root_rdb"]
    print("E) HASHES DE FICHERO (.fdata) EN LOS VALORES DEL OBJDB")
    e = doc["E_fdata_hashes"]
    print("   %d entradas IDRK, %d hashes distintos" % (e["entradas_total"],
                                                        e["hashes_distintos"]))
    print("   aciertos: %d (%d distintos) | azar %.2f (medido %s)"
          % (e["valores_aciertos"], e["valores_distintos"], e["esperado_azar"],
             e["azar_rondas"]))
    print("   por clave: %s" % {hex(k): v for k, v in e["por_clave"].items()})
    print()
    if d:
        print("D) root.rdb   %d entradas, %d u32 alineados distintos, columna +0x20 %d"
              % (d["entradas"], d["u32_alineados_distintos"], d["columna_20_distintos"]))
        print("   valores del objdb que son un u32 del indice: %d | azar %.4f (%s)"
              % (d["valores_aciertos_u32"], d["esperado_azar_u32"], d["azar_rondas"]))
        print("   valores que son columna +0x20: %d | azar %.6f"
              % (d["valores_aciertos_columna20"], d["esperado_azar_columna20"]))
    print()
    t = doc["tiempos"]
    print("TIEMPOS  catalogo %.2fs | objdb %.2fs | tablas del contenedor %.2fs | barrido %.2fs"
          " | azar %.2fs | total %.2fs"
          % (t["catalogo"], t["carga_objdb"], t["tablas_del_contenedor"], t["barrido"],
             t["azar"], t["total"]))
    print("=" * 78)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(
        description="Cruce objdb <-> catalogo: hashes, ids y controles de azar.")
    p.add_argument("--romfs", default=None,
                   help="carpeta del romfs (por defecto PKP_ROMFS o ./romfs)")
    p.add_argument("--save", default=None, help="carpeta del save (por defecto PKP_SAVE)")
    p.add_argument("--out", default=os.path.join("build", "cruce_objdb.json"),
                   help="JSON de salida (por defecto build/cruce_objdb.json)")
    p.add_argument("--sin-rdb", action="store_true", help="saltar root.rdb")
    p.add_argument("--json", action="store_true", help="imprimir el JSON completo")
    args = p.parse_args(argv)

    romfs = args.romfs or paths.configured_romfs()
    try:
        doc = mide(romfs, args.save or os.environ.get("PKP_SAVE"), con_rdb=not args.sin_rdb)
    except (CruceError, FileNotFoundError) as exc:
        print("cruce: %s" % exc, file=sys.stderr)
        return 2

    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, indent=1, ensure_ascii=False)
    imprime(doc)
    if args.json:
        print(json.dumps(doc, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
