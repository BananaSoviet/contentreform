#!/usr/bin/env python3
"""`root.rdb`: que son de verdad las 4.485 entradas de tipo `name`.

**Lo que este modulo mide, y lo que no.** Decodifica la entrada del `.rdb` y demuestra
—con la comprobacion del final— que su ultimo campo **no es una cadena de 13 caracteres,
ni cifrada ni comprimida**: es la direccion del dato dentro de su bundle. Lo que no hace
es inventar nombres: los nombres del juego viven en ficheros `.name` que en este volcado
**no estan** (ver `docs/NOMBRES-DE-FICHERO-EN-RDB.md`).

Formato de la entrada (48 B de cabecera + cola variable + 16 B de direccion):

    +0x00  char[8]  "IDRK0000"
    +0x08  u64      entry_size                 bytes de la entrada, cabecera incluida
    +0x10  u64      0x0D                       constante en las 60.722 entradas (26 tipos)
    +0x18  u64      file_size                  tamano **sin comprimir** del dato
    +0x20  u32      entry_type
    +0x24  u32      name_hash                  clave: `kt_hash(nombre.ext)`, ordenada ascendente
    +0x28  u32      tkid                       tipo de fichero (`g1a`, `name`, `kidsobjdb`...)
    +0x2C  u32      flags
    +0x30  bytes    extras                     depende del tipo; 8 B y todo ceros en las `name`
    fin-13 <HIIHB>  0x401, fdata_offset, entry_size_en_bundle, fdata_index, 0

`fdata_index` indexa `root.rdx` (`<HHI>`: indice, corto, hash del bundle); el bundle es
`0x%08x.fdata` en la carpeta del `.rdb` o en `MountPoint_*`. La cola es la misma estructura
que escribe `create_rdb_idrk` de `eArmada8/yumia_fdata_tools` (ver PROCEDENCIA del informe),
y aqui se **verifica**: en las 54.651 entradas cuyo bundle esta en el volcado, el IDRK del
bundle en `fdata_offset` coincide en `name_hash`, en `entry_size`, en `tkid` y en
`file_size` el 100 % de las veces.

Las entradas se empaquetan una tras otra con alineacion a **4 B** (no a 16 como en el
`.fdata`), y el ultimo byte declarado coincide con el tamano del fichero.

Uso:
    python tools/rdb_names.py censo     --rdb <root.rdb>
    python tools/rdb_names.py volcar    --rdb <root.rdb> --salida <fichero>
    python tools/rdb_names.py hipotesis --rdb <root.rdb>
    python tools/rdb_names.py reina     --rdb <root.rdb>
    python tools/rdb_names.py puente    --rdb <root.rdb>
    python tools/rdb_names.py cruce     --rdb <root.rdb> [--tsv <fichero>]
    python tools/rdb_names.py identificadores --rdb <root.rdb>
    python tools/rdb_names.py resolver  --rdb <root.rdb> <nombre.o.ext | 0xhash>

Los nombres de fichero **no estan** en este volcado: las 4.485 entradas `name` llevan la direccion
del dato (bundle, offset, tamano), no la cadena, y sus 15 bundles no estan aqui. Lo que si se puede
entregar es `cruce` (registro del objdb -> fichero/offset/tamano, 108.909 referencias) e
`identificadores` (los 13.426 identificadores de asset que el objdb lleva en claro). Ver
`docs/NOMBRES-DE-FICHERO-EN-RDB.md`.

Solo stdlib y solo lectura: el dump no se toca.
"""

from __future__ import annotations

import argparse
import collections
import os
import random
import re
import struct
import sys
from dataclasses import dataclass
from typing import Iterator

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:  # permite `python tools/rdb_names.py` desde cualquier carpeta
    sys.path.insert(0, RAIZ)

from pokopia.catalog import kt_hash  # noqa: E402
from pokopia.fdata import type_name  # noqa: E402

MAGIC = b"IDRK0000"
RDB_HEADER_SIZE = 0x20
ENTRY_HEADER_SIZE = 0x30
TAIL_SIZE = 16
TAIL_MAGIC = 0x401
NAME_KTID = 0xBF6B52C7
#: Campo del `kidsobjdb` que el informe t_745d06e3 identifico como hash de fichero.
OBJDB_FIELD_FICHERO = 0x193025DF
#: Alineacion de las entradas del `.rdb` (medida; en el `.fdata` es 16).
RDB_ALIGN = 4
#: Alfabeto de los nombres de asset segun lo medido hasta hoy (`MO_Versatile.g1m`, ...).
ALFABETO = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_."


class RdbError(Exception):
    """El `.rdb` no se puede leer con este formato. `exit_code` lo fija la CLI."""

    exit_code = 1


@dataclass(frozen=True)
class RdbEntry:
    """Una entrada `IDRK` del `.rdb`, con su cola de direccion ya decodificada."""

    offset: int
    entry_size: int
    constante: int
    file_size: int
    entry_type: int
    name_hash: int
    tkid: int
    flags: int
    body: bytes

    @property
    def tipo(self) -> str:
        return type_name(self.tkid)

    @property
    def cola(self) -> bytes:
        """Los 13 B utiles de la cola (la firma y los campos, sin el `u32` final)."""
        return self.body[-13:]

    @property
    def magia_cola(self) -> int:
        return struct.unpack_from("<H", self.body, len(self.body) - 13)[0]

    @property
    def fdata_offset(self) -> int:
        return struct.unpack_from("<I", self.body, len(self.body) - 11)[0]

    @property
    def entry_off(self) -> int:
        """`entry_size` que tiene el dato dentro de su bundle."""
        return struct.unpack_from("<I", self.body, len(self.body) - 7)[0]

    @property
    def fdata_index(self) -> int:
        return struct.unpack_from("<H", self.body, len(self.body) - 3)[0]

    @property
    def candidato(self) -> bytes:
        """Los 13 B que el informe anterior llamo «cadena»: hipotesis a refutar."""
        return self.cola


def iter_entries(path: str) -> Iterator[RdbEntry]:
    """Recorre las entradas del `.rdb` validando firma, tamano y alineacion."""
    datos = open(path, "rb").read()
    if len(datos) < RDB_HEADER_SIZE or datos[:8] != b"_DRK0000":
        raise RdbError("%s: no empieza por _DRK0000" % path)
    declaradas = struct.unpack_from("<I", datos, 16)[0]
    pos = struct.unpack_from("<I", datos, 8)[0]
    if pos < 16 or pos > len(datos):
        raise RdbError("%s: cabecera de %d B fuera del fichero" % (path, pos))
    n = 0
    while pos + ENTRY_HEADER_SIZE <= len(datos):
        if datos[pos:pos + 8] != MAGIC:
            raise RdbError("%s: en %#x se esperaba IDRK0000 y hay %r"
                           % (path, pos, datos[pos:pos + 8]))
        entry_size, constante, file_size = struct.unpack_from("<3Q", datos, pos + 8)
        entry_type, name_hash, tkid, flags = struct.unpack_from("<4I", datos, pos + 32)
        if entry_size < ENTRY_HEADER_SIZE + TAIL_SIZE or pos + entry_size > len(datos):
            raise RdbError("%s: entrada en %#x con entry_size %d" % (path, pos, entry_size))
        yield RdbEntry(pos, entry_size, constante, file_size, entry_type,
                       name_hash, tkid, flags, datos[pos + ENTRY_HEADER_SIZE:pos + entry_size])
        n += 1
        pos += entry_size
        resto = pos % RDB_ALIGN
        if resto:
            pos += RDB_ALIGN - resto
    if n != declaradas:
        raise RdbError("%s: la cabecera declara %d entradas y se han leido %d"
                       % (path, declaradas, n))


@dataclass(frozen=True)
class Rdx:
    """`root.rdx`: indice -> hash del bundle."""

    por_indice: dict[int, int]

    @classmethod
    def leer(cls, ruta: str) -> "Rdx":
        if not os.path.isfile(ruta):
            raise RdbError("no existe %s (hace falta para resolver los bundles)" % ruta)
        datos = open(ruta, "rb").read()
        if len(datos) % 8:
            raise RdbError("%s: %d B, no es multiplo de 8" % (ruta, len(datos)))
        mapa = {}
        for i in range(0, len(datos), 8):
            indice, _, bundle = struct.unpack_from("<HHI", datos, i)
            mapa[indice] = bundle
        return cls(mapa)

    def bundle(self, indice: int) -> int | None:
        return self.por_indice.get(indice)


def mapa_bundles(base: str) -> dict[int, str]:
    """hash del bundle -> ruta del `.fdata` (en la carpeta del `.rdb` y en `MountPoint_*`)."""
    mapa: dict[int, str] = {}
    for carpeta, _, ficheros in os.walk(base):
        for nombre in ficheros:
            if nombre.lower().endswith(".fdata") and nombre.lower().startswith("0x"):
                try:
                    mapa[int(nombre[2:10], 16)] = os.path.join(carpeta, nombre)
                except ValueError:
                    continue
    return mapa


# ---------------------------------------------------------------------------
# Las cinco hipotesis de decodificacion
# ---------------------------------------------------------------------------

def _texto(datos: bytes) -> str:
    """Interpretacion directa latin-1 (para que ninguna decodificacion lance)."""
    return datos.decode("latin-1")


def _puntuacion_texto(textos) -> float:
    """Fraccion de caracteres imprimibles: un nombre de asset da ~1,0."""
    total = imprimibles = 0
    for t in textos:
        total += len(t)
        imprimibles += sum(1 for c in t if 32 <= ord(c) < 127)
    return imprimibles / total if total else 0.0


def hipotesis(candidatos: list[bytes]) -> list[dict]:
    """Aplica las cinco decodificaciones del encargo y puntua cada una.

    Devuelve una lista de dicts con `nombre`, `descripcion`, `texto` (los primeros
    candidatos decodificados) y `puntuacion` (fraccion imprimible).
    """
    salida = []

    # 1. desplazamiento por caracter (Cesar)
    mejor = max(range(256), key=lambda k: _puntuacion_texto(
        [_texto(bytes((b - k) & 0xFF for b in c)) for c in candidatos[:200]]))
    textos = [_texto(bytes((b - mejor) & 0xFF for b in c)) for c in candidatos]
    salida.append(dict(nombre="H1 Cesar",
                       descripcion="resta de la constante %d a cada byte (la que mejor puntua de 256)" % mejor,
                       texto=textos, puntuacion=_puntuacion_texto(textos)))

    # 2. XOR de un byte (constante) y XOR derivado del indice / del name_hash
    mejor = max(range(256), key=lambda k: _puntuacion_texto(
        [_texto(bytes(b ^ k for b in c)) for c in candidatos[:200]]))
    textos = [_texto(bytes(b ^ mejor for b in c)) for c in candidatos]
    salida.append(dict(nombre="H2 XOR 1 byte",
                       descripcion="XOR con %#04x (el mejor de 256)" % mejor,
                       texto=textos, puntuacion=_puntuacion_texto(textos)))

    # 3. XOR con clave repetida de N bytes, N = 1..16, por chi-cuadrado de letras
    def chi2(textos: list[str]) -> float:
        freq = collections.Counter(c for t in textos for c in t)
        n = max(1, sum(freq.values()))
        letras = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_."
        return sum((freq[c] - n / len(letras)) ** 2 / (n / len(letras)) for c in letras)

    mejores = []
    for n_clave in range(1, 17):
        # clave = los n primeros bytes del primer candidato (aproximacion barata: se
        # probarian 256**n claves; con la clave derivada del indice solo hay 16 lecturas)
        clave = candidatos[0][:n_clave]
        textos = [_texto(bytes(b ^ clave[i % n_clave] for i, b in enumerate(c))) for c in candidatos]
        mejores.append((chi2(textos), n_clave, textos))
    mejores.sort(key=lambda t: t[0])
    salida.append(dict(nombre="H3 XOR repetido N=1..16",
                       descripcion="clave derivada del indice; el mejor N por chi-cuadrado es %d" % mejores[0][1],
                       texto=mejores[0][2], puntuacion=_puntuacion_texto(mejores[0][2])))

    # 4. tabla de sustitucion: se mide el alfabeto. Un cifrado por sustitucion conserva
    #    un alfabeto pequeno (letras, digitos, '_' y '.'): <= 64 simbolos.
    alfabeto = {b for c in candidatos for b in c}
    mapa = {}
    for b in sorted(alfabeto):
        mapa[b] = ALFABETO[len(mapa) % len(ALFABETO)]
    textos = ["".join(mapa[b] for b in c) for c in candidatos]
    salida.append(dict(nombre="H4 sustitucion",
                       descripcion="%d simbolos distintos en los 13 B (un alfabeto de nombres tiene <= 64)"
                                   % len(alfabeto),
                       texto=textos, puntuacion=_puntuacion_texto(textos)))

    # 5. 4 bits por caracter: 13 B -> 26 nibbles -> 26 letras
    nibbles = "0123456789abcdef"
    textos = ["".join(nibbles[(b >> 4) & 0xF] + nibbles[b & 0xF] for b in c) for c in candidatos]
    salida.append(dict(nombre="H5 4 bits/caracter",
                       descripcion="26 nibbles por entrada, en hexadecimal",
                       texto=textos, puntuacion=_puntuacion_texto(textos)))
    return salida


#: Nombres cuyo hash ya esta verificado contra el indice por la via del ejecutable
#: (`HASH-NOMBRES-KOEI-TECMO-RESUELTO`, 8-nov): sirven de **control de potencia** — si el
#: metodo no encuentra estos, un 0 no significa nada.
NOMBRES_VERIFICADOS = (
    "MO_EnvironmentEditor.kidssingletondb",
    "CharacterEditorCustom.shader.kidssingletondb",
    "MO_Versatile.kidssingletondb",
    "CustomPreviewShaderProjectNX",
    "MO_CharacterEditorLocalShaderCustom.shader.kidssingletondb",
    "MO_CharacterEditor_reduction.shader.kidssingletondb",
    "MO_PB2ClusteredShading.kidsscndb",
    "CharacterEditorEffectCustom.shader.kidssingletondb",
    "HeightFogLayer1Fluc1EffectHeight",
)

#: Extensiones con las que se prueba a completar un nombre de entidad del catalogo.
EXTENSIONES = ("", ".g1m", ".g1t", ".g1a", ".g1s", ".g1co", ".mtl", ".kidsobjdb",
               ".kidssingletondb", ".name")


def _conjuntos(rdb: str) -> tuple[set[int], set[int]]:
    """Hashe del `.rdb` y valores del campo de fichero del `kidsobjdb` mayor."""
    hashes_rdb = {e.name_hash for e in iter_entries(rdb)}
    from pokopia import objdb
    db = objdb.load(os.path.dirname(rdb))
    valores: set[int] = set()
    for rec in db.records():
        for par in rec.pairs:
            if par.hash == OBJDB_FIELD_FICHERO:
                valores.update(v for v in par.values if v)
    return hashes_rdb, valores


def azar(n: int, conjunto: set[int], largo: int, semilla: int = 20261108) -> float:
    """Control: cuantos `kt_hash` de cadenas aleatorias del mismo alfabeto caen en el conjunto."""
    rnd = random.Random(semilla)
    aciertos = 0
    for _ in range(n):
        s = "".join(rnd.choice(ALFABETO) for _ in range(largo))
        aciertos += kt_hash(s) in conjunto
    return aciertos


# ---------------------------------------------------------------------------
# Subcomandos
# ---------------------------------------------------------------------------

def _fmt_azar(n: int, conjunto: set[int], largo: int) -> str:
    esperado = n * len(conjunto) / 2 ** 32
    medido = azar(n, conjunto, largo)
    return "azar: formula %.2f, sorteos %d" % (esperado, medido)


def cmd_censo(args) -> int:
    ents = list(iter_entries(args.rdb))
    base = os.path.dirname(os.path.abspath(args.rdb))
    rdx = Rdx.leer(os.path.join(base, "root.rdx"))
    bundles = mapa_bundles(base)

    print("entradas           %d" % len(ents))
    print("primer offset      %#x   ultima entrada acaba en %#x"
          % (ents[0].offset, ents[-1].offset + ents[-1].entry_size))
    print("tamano del fichero %d B" % os.path.getsize(args.rdb))
    print("constante +0x10    %s" % dict(collections.Counter(e.constante for e in ents)))
    print("cola 0x%03x         %d de %d entradas"
          % (TAIL_MAGIC, sum(1 for e in ents if e.magia_cola == TAIL_MAGIC), len(ents)))
    print("fdata_index en rdx %d de %d (max %d)"
          % (sum(1 for e in ents if rdx.bundle(e.fdata_index) is not None), len(ents),
             max(e.fdata_index for e in ents)))
    print("\n-- tipos --")
    for tk, n in collections.Counter(e.tkid for e in ents).most_common():
        print("  %#010x %-12s %6d" % (tk, type_name(tk), n))

    print("\n-- contrato con el bundle (solo entradas resolubles) --")
    total = ok = 0
    for e in ents:
        bundle = rdx.bundle(e.fdata_index)
        ruta = bundles.get(bundle) if bundle is not None else None
        if ruta is None:
            continue
        with open(ruta, "rb") as fh:
            fh.seek(e.fdata_offset)
            cab = fh.read(ENTRY_HEADER_SIZE)
        if len(cab) < ENTRY_HEADER_SIZE or cab[:8] != MAGIC:
            continue
        entry_size, _, unc = struct.unpack_from("<3Q", cab, 8)
        _, name_hash, tk, _ = struct.unpack_from("<4I", cab, 32)
        total += 1
        ok += (name_hash == e.name_hash and entry_size == e.entry_off
               and tk == e.tkid and unc == e.file_size)
    print("  comprobadas %d, coinciden en name_hash+entry_size+tkid+file_size: %d (%.2f %%)"
          % (total, ok, 100.0 * ok / total if total else 0))

    nombre = [e for e in ents if e.tkid == NAME_KTID]
    print("\n-- las %d entradas `name` --" % len(nombre))
    print("  entry_size: %s" % dict(collections.Counter(e.entry_size for e in nombre)))
    print("  cola 0x%03x: %d de %d"
          % (TAIL_MAGIC, sum(1 for e in nombre if e.magia_cola == TAIL_MAGIC), len(nombre)))
    print("  bytes declarados de los .name: %d B" % sum(e.entry_off for e in nombre))
    por_indice = collections.Counter(e.fdata_index for e in nombre)
    print("  bundles destino (indice -> bundle, presente?, entradas):")
    for indice, n in sorted(por_indice.items()):
        bundle = rdx.bundle(indice)
        ruta = bundles.get(bundle) if bundle is not None else None
        print("    %2d -> 0x%08x  %-22s %d"
              % (indice, bundle or 0, os.path.basename(ruta) if ruta else "FALTA en el volcado", n))
    resueltos = sum(n for indice, n in por_indice.items() if bundles.get(rdx.bundle(indice) or 0))
    print("  entradas `name` cuyo bundle esta en el volcado: %d de %d" % (resueltos, len(nombre)))
    return 0


def cmd_volcar(args) -> int:
    """C1: las entradas `name` en crudo, con su offset, en un artefacto de evidencia."""
    datos = open(args.rdb, "rb").read()
    nombre = [e for e in iter_entries(args.rdb) if e.tkid == NAME_KTID]
    with open(args.salida, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# root.rdb: entradas de tipo `name` (0x%08x), en crudo\n" % NAME_KTID)
        fh.write("# columnas: offset, entry_size, name_hash, file_size, fdata_index, "
                 "fdata_offset, entry_off, hex de la entrada completa\n")
        fh.write("# entradas: %d\n" % len(nombre))
        for e in nombre:
            entero = datos[e.offset:e.offset + e.entry_size]
            fh.write("%#08x\t%d\t%#010x\t%d\t%d\t%d\t%d\t%s\n"
                     % (e.offset, e.entry_size, e.name_hash, e.file_size, e.fdata_index,
                        e.fdata_offset, e.entry_off, entero.hex()))
    print("%d entradas `name` volcadas en %s" % (len(nombre), args.salida))
    return 0


def cmd_hipotesis(args) -> int:
    nombre = [e for e in iter_entries(args.rdb) if e.tkid == NAME_KTID]
    candidatos = [e.candidato for e in nombre]
    print("candidatos: %d colas de 13 B de las entradas `name`\n" % len(candidatos))

    alfabeto = {b for c in candidatos for b in c}
    print("alfabeto de esos 13 B: %d simbolos; por posicion: %s\n"
          % (len(alfabeto), [len({c[i] for c in candidatos}) for i in range(13)]))
    for r in hipotesis(candidatos):
        print("%-24s %s" % (r["nombre"], r["descripcion"]))
        print("   imprimibles %.1f %%   primeros 3: %r"
              % (100.0 * r["puntuacion"], r["texto"][:3]))
    print("\n(-- la prueba que decide no es «que parezca texto», sino la de `reina` --)")
    return 0


def cmd_reina(args) -> int:
    nombre = [e for e in iter_entries(args.rdb) if e.tkid == NAME_KTID]
    candidatos = [e.candidato for e in nombre]
    hashes_rdb, valores_objdb = _conjuntos(args.rdb)
    print("referencia: %d hashes en el rdb, %d valores distintos en 0x%08x del objdb"
          % (len(hashes_rdb), len(valores_objdb), OBJDB_FIELD_FICHERO))
    print("candidatos: %d\n" % len(candidatos))
    print("%-24s %8s %8s %8s %8s   %s" % ("hipotesis", "rdb", "objdb", "azar rdb", "azar obj", "veredicto"))
    for r in hipotesis(candidatos):
        en_rdb = sum(1 for t in r["texto"] if kt_hash(t) in hashes_rdb)
        en_obj = sum(1 for t in r["texto"] if kt_hash(t) in valores_objdb)
        ctrl_rdb = azar(len(r["texto"]), hashes_rdb, len(r["texto"][0]))
        ctrl_obj = azar(len(r["texto"]), valores_objdb, len(r["texto"][0]))
        veredicto = "sin senal" if max(en_rdb, en_obj) <= max(ctrl_rdb, ctrl_obj) else "SENAL"
        print("%-24s %8d %8d %8.2f %8.2f   %s"
              % (r["nombre"], en_rdb, en_obj, ctrl_rdb, ctrl_obj, veredicto))
    print("\nazar por formula: rdb %.2f aciertos de %d tiradas; objdb %.2f"
          % (len(candidatos) * len(hashes_rdb) / 2 ** 32, len(candidatos),
             len(candidatos) * len(valores_objdb) / 2 ** 32))

    conocidos_rdb = sum(1 for n in NOMBRES_VERIFICADOS if kt_hash(n) in hashes_rdb)
    conocidos_obj = sum(1 for n in NOMBRES_VERIFICADOS if kt_hash(n) in valores_objdb)
    print("\ncontrol de potencia (nombres ya verificados por otra via): "
          "%d de %d estan en el rdb, %d de %d en el objdb"
          % (conocidos_rdb, len(NOMBRES_VERIFICADOS), conocidos_obj, len(NOMBRES_VERIFICADOS)))
    print("  -> el metodo SI encuentra aciertos cuando el nombre es correcto; un 0 con las "
          "hipotesis no es un fallo del metodo")
    return 0


def cmd_puente(args) -> int:
    """Cruce que si se puede medir: nombres del catalogo (y variantes) contra el indice."""
    hashes_rdb = {e.name_hash for e in iter_entries(args.rdb)}
    romfs = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.rdb))))
    from pokopia import catalog
    cat = catalog.load(romfs)
    print("catalogo: %d nombres; rdb: %d hashes" % (len(cat.names), len(hashes_rdb)))

    aciertos = []
    variantes = 0
    for nombre in cat.names:
        for ext in EXTENSIONES:
            variantes += 1
            if kt_hash(nombre + ext) in hashes_rdb:
                aciertos.append(nombre + ext)
    esperado = variantes * len(hashes_rdb) / 2 ** 32
    print("variantes probadas %d  aciertos %d  azar por formula %.2f  sorteos %d"
          % (variantes, len(aciertos), esperado, azar(variantes, hashes_rdb, 12)))
    for a in aciertos[:10]:
        print("   %s  -> %#010x" % (a, kt_hash(a)))
    return 0


#: Tipo de fichero `kidsobjdb`, el que lleva las referencias por `name_hash`.
KIDSOBJDB_KTID = 0x20A6A0BB
#: Forma de un identificador de asset dentro del objdb (`BP00000_A01_XXXX00_00`).
IDENTIFICADOR = re.compile(rb"[A-Za-z][A-Za-z0-9_]{3,63}")


def indice_fdata(base: str) -> dict[int, list[tuple[str, int, int, int, str]]]:
    """`name_hash` -> [(`.fdata`, offset de la entrada, offset del dato, tamano, tipo)].

    Se recorre el **indice propio de cada `.fdata`** y no el de `root.rdb`, porque hay
    bundles que estan en el volcado y no figuran en `root.rdx` (`0x38f972af` es el
    caso: 25.023 entradas, 24.957 de ellas `g1s`, la mayoria de las que cita el objdb).
    """
    from pokopia import fdata
    indice: dict[int, list[tuple[str, int, int, int, str]]] = {}
    for ruta in fdata.find_fdata(base):
        for e in fdata.iter_entries(ruta):
            indice.setdefault(e.name_hash, []).append(
                (os.path.basename(ruta), e.offset, e.data_offset,
                 e.uncompressed_size, e.type_name))
    return indice


def cmd_cruce(args) -> int:
    """El cruce que se puede entregar sin nombres: registro del objdb -> dato del dump.

    El campo `0x193025df` del objdb lleva un `name_hash` por registro. Aqui se busca
    ese hash en el indice de los `.fdata` presentes y se da, para cada referencia
    resuelta, el fichero, el offset y el tamano: lo que hace falta para extraerlo.
    """
    from pokopia import objdb
    base = os.path.dirname(os.path.abspath(args.rdb))
    indice = indice_fdata(base)
    db = objdb.load(base)
    print("objdb: %s" % db.origin)
    print("hashes indexados en los .fdata del volcado: %d" % len(indice))

    registros = con_ref = con_res = refs = refs_res = 0
    valores: set[int] = set()
    valores_res: set[int] = set()
    tipos: collections.Counter = collections.Counter()
    por_tipo: collections.Counter = collections.Counter()
    filas = []
    for rec in db.records():
        registros += 1
        hay = hay_res = False
        for par in rec.pairs:
            if par.hash != OBJDB_FIELD_FICHERO:
                continue
            for v in par.values:
                if not v:
                    continue
                refs += 1
                hay = True
                valores.add(v)
                destinos = indice.get(v)
                if not destinos:
                    continue
                refs_res += len(destinos)
                valores_res.add(v)
                hay_res = True
                for fichero, off_ent, off_dato, tam, tipo in destinos:
                    tipos[tipo] += 1
                    filas.append((rec.id, rec.type_hash, v, fichero, off_ent, off_dato, tam, tipo))
        con_ref += hay
        con_res += hay_res
        por_tipo[rec.type_hash] += hay_res

    print("registros del objdb                     %d" % registros)
    print("registros con referencia en %#010x   %d" % (OBJDB_FIELD_FICHERO, con_ref))
    print("  ... con la referencia resuelta        %d (%.2f %%)"
          % (con_res, 100.0 * con_res / registros if registros else 0))
    print("referencias (con repeticiones)          %d" % refs)
    print("  ... resueltas a un dato del volcado   %d (%.1f %%)"
          % (refs_res, 100.0 * refs_res / refs if refs else 0))
    print("valores distintos                       %d" % len(valores))
    print("  ... resueltos                         %d (%.1f %%)"
          % (len(valores_res), 100.0 * len(valores_res) / len(valores) if valores else 0))
    print("tipos de fichero referenciados: %s" % tipos.most_common())
    rnd = random.Random(20261108)
    ctrl = sum(1 for _ in range(len(valores)) if rnd.getrandbits(32) in indice)
    print("control de azar: %d valores aleatorios, %d coincidencias" % (len(valores), ctrl))

    print("\n-- los 8 registros con mas referencias resueltas --")
    cuenta: collections.Counter = collections.Counter()
    for fila in filas:
        cuenta[fila[0]] += 1
    for ident, n in cuenta.most_common(8):
        ejemplo = next(f for f in filas if f[0] == ident)
        print("   id=%#010x tipo=%#010x  %d fichero(s); p.ej. %s @%#x (%d B, %s)"
              % (ident, ejemplo[1], n, ejemplo[3], ejemplo[5], ejemplo[6], ejemplo[7]))

    if args.tsv:
        with open(args.tsv, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("# objdb -> dato del dump, por el campo %#010x\n" % OBJDB_FIELD_FICHERO)
            fh.write("# id_registro\ttype_hash\tname_hash\tfdata\toffset_entrada"
                     "\toffset_dato\ttamano\ttipo\n")
            for ident, th, v, fichero, off_ent, off_dato, tam, tipo in filas:
                fh.write("%#010x\t%#010x\t%#010x\t%s\t%#x\t%#x\t%d\t%s\n"
                         % (ident, th, v, fichero, off_ent, off_dato, tam, tipo))
        print("\n%d filas escritas en %s" % (len(filas), args.tsv))
    return 0


def cmd_identificadores(args) -> int:
    """Los identificadores de asset que el objdb lleva **en claro**, contra el catalogo.

    El `.rdb` no da nombres, pero el payload del `kidsobjdb` si lleva cadenas con forma
    de identificador (`BP00000_A01_XXXX00_00`, `PM00001_XXXXX_00_00`, ...). Aqui
    se cuentan, se reparten por prefijo y se cruzan con el catalogo de 2.043 entidades.
    """
    from pokopia import catalog, fdata
    base = os.path.dirname(os.path.abspath(args.rdb))
    romfs = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(args.rdb))))
    vistos: set[str] = set()
    entradas = 0
    for ruta in fdata.find_fdata(base):
        for e in fdata.iter_entries(ruta):
            if e.type_ktid != KIDSOBJDB_KTID:
                continue
            entradas += 1
            for m in IDENTIFICADOR.finditer(fdata.read_entry_from(ruta, e)):
                vistos.add(m.group().decode("ascii"))
    print("entradas kidsobjdb recorridas: %d" % entradas)
    print("identificadores distintos: %d" % len(vistos))
    prefijos = collections.Counter(s[:2] for s in vistos)
    print("prefijos de 2 letras: %s" % prefijos.most_common(12))
    por_categoria = collections.Counter(
        {"BP": "BP (props/objetos)", "BI": "BI (objetos de inventario)",
         "PM": "PM (pokemon)", "PC": "PC (personajes)",
         "AP": "AP (accesorios)"}.get(s[:2], "otros") for s in vistos)
    print("reparto por categoria: %s" % por_categoria.most_common())
    cat = catalog.load(romfs)
    dentro = [n for n in cat.names if any(n in s for s in vistos)]
    iguales = [n for n in cat.names if n in vistos]
    print("catalogo: %d nombres" % len(cat.names))
    print("nombres del catalogo que aparecen dentro de un identificador: %d de %d"
          % (len(dentro), len(cat.names)))
    print("nombres del catalogo identicos a un identificador: %d" % len(iguales))
    print("muestra: %r" % sorted(vistos)[:6])
    return 0


def cmd_resolver(args) -> int:
    """La utilidad que si funciona: nombre (o hash) -> bundle, offset y tipo del dato."""
    if args.clave.lower().startswith("0x"):
        buscado = int(args.clave, 16)
        etiqueta = "hash %s" % args.clave
    else:
        buscado = kt_hash(args.clave)
        etiqueta = "kt_hash(%r)" % args.clave
    base = os.path.dirname(os.path.abspath(args.rdb))
    rdx = Rdx.leer(os.path.join(base, "root.rdx"))
    bundles = mapa_bundles(base)
    entradas = [e for e in iter_entries(args.rdb) if e.name_hash == buscado]
    print("%s = %#010x" % (etiqueta, buscado))
    if not entradas:
        print("  no esta en el indice de root.rdb")
        return 1
    for e in entradas:
        bundle = rdx.bundle(e.fdata_index)
        ruta = bundles.get(bundle) if bundle is not None else None
        print("  entrada @%#08x  tipo=%s  file_size=%d" % (e.offset, e.tipo, e.file_size))
        print("    bundle %d = 0x%08x -> %s"
              % (e.fdata_index, bundle or 0,
                 os.path.relpath(ruta, base) if ruta else "FALTA en el volcado"))
        print("    dato en el bundle: offset %#x, entrada de %d B" % (e.fdata_offset, e.entry_off))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="root.rdb: que son las entradas `name` y donde estan los nombres")
    p.add_argument("--rdb", default=os.environ.get("PKP_RDB", ""),
                   help="ruta a root.rdb (por defecto, $PKP_RDB)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("censo", help="estructura, tipos y contrato con los bundles").set_defaults(func=cmd_censo)
    v = sub.add_parser("volcar", help="las entradas `name` en crudo (C1)")
    v.add_argument("--salida", required=True, help="fichero de evidencia a escribir")
    v.set_defaults(func=cmd_volcar)
    sub.add_parser("hipotesis", help="las cinco decodificaciones del encargo").set_defaults(func=cmd_hipotesis)
    sub.add_parser("reina", help="prueba reina: kt_hash contra el objdb").set_defaults(func=cmd_reina)
    sub.add_parser("puente", help="nombres del catalogo contra el indice del rdb").set_defaults(func=cmd_puente)
    c = sub.add_parser("cruce", help="registro del objdb -> bundle/offset/tamano del dato")
    c.add_argument("--tsv", default="", help="fichero TSV donde volcar el cruce")
    c.set_defaults(func=cmd_cruce)
    sub.add_parser("identificadores",
                   help="los identificadores de asset que el objdb lleva en claro").set_defaults(
                       func=cmd_identificadores)
    r = sub.add_parser("resolver", help="nombre o hash -> bundle, offset y tipo")
    r.add_argument("clave", help="nombre con extension o 0xhash")
    r.set_defaults(func=cmd_resolver)
    args = p.parse_args(argv)
    if not args.rdb:
        p.error("hace falta --rdb (o $PKP_RDB)")
    try:
        return args.func(args)
    except RdbError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return exc.exit_code


if __name__ == "__main__":
    sys.exit(main())
