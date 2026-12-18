#!/usr/bin/env python3
"""barrido_catalogos.py - busca tablas nombre<->hash en los 4.144 `kidsobjdb`.

**Que hace.** Recorre los `.fdata` del romfs, descomprime **solo** las entradas de
tipo `kidsobjdb` (`0x20A6A0BB`) y busca dentro de cada blob tramos de cadenas
legibles que se comporten como un catalogo: que sus `kt_hash` esten escritos en
el propio blob. Esa es la firma que distingue una tabla nombre<->hash de una
lista de basura, y es el control que separa las tablas de verdad de los nombres
de variables de shader (que no llevan hash al lado).

**Criterio (el de la tarjeta, reproducible con `--min-longitud`, `--max-longitud`,
`--minimo` y `--umbral`):**

1. cadenas imprimibles ASCII (`0x20`..`0x7e`) de 6 a 48 caracteres, terminadas
   en NUL;
2. al menos 20 cadenas seguidas, separadas por exactamente un NUL;
3. al menos el 90 % de los `kt_hash` de esas cadenas aparecen como bytes
   little-endian dentro del mismo blob.

**Salida.** JSON (`--out`) con todas las tablas y todas sus cadenas, y un
resumen por pantalla. Las cadenas son contenido del juego: el JSON va a una
carpeta ignorada por git (`build/` por defecto), nunca al repo, y este script no
imprime cadenas enteras salvo con `--muestras`, que existe solo para depurar.

**Controles.** El script falla (exit 1) si:
  * el control positivo no aparece: la tabla conocida de 2.043 nombres de
    catalogo, `0x2943e4da.fdata` entrada `@0x11E38D0`;
  * algun `--negativo` (un `.fdata` sin tablas, p. ej. de geometria) reporta
    una tabla que pasa el umbral.

**El hash.** `kt_hash` es el hash de nombres del motor KTGL. Aqui va copiado, no
importado: el modulo que lo publica (`pokopia/catalog.py`) vive en otra rama y
este script es independiente a proposito. La formula esta verificada contra el
propio dump y contra el ejecutable (ver `HASH-NOMBRES-KOEI-TECMO-RESUELTO`):
`kt_hash("CharacterEditor.shader.kidssingletondb") == 0x718CCB8B`, y ese valor es
el `name_hash` de una entrada real del `.fdata`.

Solo stdlib, solo lectura, sin dependencias nuevas. Uso:

    python tools/barrido_catalogos.py --romfs <romfs> --out build/barrido.json \
        --negativo <romfs>/.../0x99d71093.fdata

Tiempo medido en el build 655360 (i5-13400F): ~15 s para los 24 `.fdata` y los
193,1 MiB de `kidsobjdb` descomprimidos.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
import time
from collections import Counter
from dataclasses import dataclass, field

# `python tools/barrido_catalogos.py` deja `tools/` en sys.path, no la raiz: se
# anade la raiz del repo (la del propio fichero) para importar el paquete sin
# depender del directorio desde el que se lanza.
RAIZ_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ_REPO not in sys.path:
    sys.path.insert(0, RAIZ_REPO)

# El lector de `.fdata` aprobado del kit; este script no lo modifica.
from pokopia import fdata, paths  # noqa: E402

#: Tipo de entrada que interesa: `kidsobjdb`.
KTID_KIDSOBJDB = 0x20A6A0BB

#: Multiplicador del hash de nombres KTGL (medido; ver docstring).
KT_HASH_K = 0x1F

#: Criterio por defecto (los numeros de la tarjeta).
MIN_LONGITUD = 6
MAX_LONGITUD = 48
MIN_CADENAS = 20
UMBRAL = 0.90

#: Formato del catalogo conocido de 2.043 nombres de objeto. Solo se usa para
#: contar cuantas cadenas de una tabla tienen ese formato; no filtra la busqueda.
CATALOGO_RE = re.compile(rb"[A-Z]{2}\d{5}_[A-Z0-9_]{3,40}")

#: Control positivo: la tabla que el barrido TIENE que encontrar.
CONTROL_POSITIVO_FICHERO = "0x2943e4da.fdata"
CONTROL_POSITIVO_ENTRADA = 0x11E38D0
CONTROL_POSITIVO_CATALOGO = 2043

#: Coste (bytes buscados) a partir del cual conviene un barrido secuencial en
#: vez de un `bytes.find` por hash. Medido: 500 busquedas sobre 50 MB tardan
#: 6,7 s; el barrido secuencial hace una pasada y termina antes.
PRESUPUESTO_FIND = 2 * 1024 ** 3


class BarridoError(Exception):
    """No se puede hacer el barrido (romfs ausente, fichero ilegible...)."""

    exit_code = 2


# ---------------------------------------------------------------------------
# El hash del motor
# ---------------------------------------------------------------------------

def kt_hash(nombre: str) -> int:
    """Hash KTGL de un nombre (u32). Funcion pura.

    Primer caracter por separado y, para el resto, un acumulador que multiplica
    por `0x1F` en cada paso y suma `0x1F * k_anterior * byte_firmado`. El byte
    se interpreta con signo porque el juego compila `char` como firmado; con
    ASCII el signo no cambia nada, pero se mantiene para no divergir.
    """
    if not nombre:
        raise ValueError("kt_hash de una cadena vacia no esta definido")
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
# Deteccion de tramos de cadenas
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Tramo:
    """Un tramo NUL-separado de cadenas imprimibles dentro de un blob."""

    offset: int
    cadenas: tuple[str, ...]

    @property
    def bytes(self) -> int:
        return sum(len(c) + 1 for c in self.cadenas)


def iter_tramos(blob: bytes, min_longitud: int = MIN_LONGITUD,
                max_longitud: int = MAX_LONGITUD,
                min_cadenas: int = MIN_CADENAS):
    """Genera los tramos de `blob` que cumplen los criterios 1 y 2.

    La expresion regular se ejecuta en C y exige NUL detras de cada candidata,
    de modo que una cadena larga se parte en trozos de `max_longitud` en vez de
    colarse. Dos candidatas pertenecen al mismo tramo si solo las separa un NUL.
    """
    patron = re.compile(
        rb"[\x20-\x7e]{%d,%d}(?=\x00)" % (min_longitud, max_longitud))
    tramo: list[re.Match] = []
    for coincidencia in patron.finditer(blob):
        if tramo and coincidencia.start() == tramo[-1].end() + 1:
            tramo.append(coincidencia)
        else:
            if len(tramo) >= min_cadenas:
                yield Tramo(tramo[0].start(),
                            tuple(m.group().decode("ascii") for m in tramo))
            tramo = [coincidencia]
    if len(tramo) >= min_cadenas:
        yield Tramo(tramo[0].start(),
                    tuple(m.group().decode("ascii") for m in tramo))


# ---------------------------------------------------------------------------
# La prueba de hashes
# ---------------------------------------------------------------------------

def hashes_presentes(blob: bytes, hashes: set[int],
                     backend: str = "auto") -> tuple[set[int], str]:
    """Subconjunto de `hashes` que aparece como u32 little-endian en `blob`.

    Dos caminos, misma respuesta (se comprueban uno contra otro en la suite):

    * `find`: un `bytes.find` por hash. Rapido cuando el blob es pequeno o hay
      pocos hashes.
    * `scan`: una pasada por cada una de las cuatro alineaciones posibles,
      mirando si el u32 esta en el conjunto pedido. Memoria acotada (solo
      guarda los que aparecen) y coste lineal en el blob, no en el producto.

    `auto` elige por coste estimado (`len(hashes) * len(blob)`).
    """
    if not hashes:
        return set(), "nada"
    if backend == "auto":
        coste = len(hashes) * (len(blob) + 1)
        backend = "find" if coste <= PRESUPUESTO_FIND else "scan"
    if backend == "find":
        return {h for h in hashes if blob.find(struct.pack("<I", h)) != -1}, "find"
    if backend != "scan":
        raise BarridoError("backend de hash desconocido: %r" % backend)

    encontrados: set[int] = set()
    vista = memoryview(blob)
    for inicio in range(4):
        fin = len(blob) - ((len(blob) - inicio) % 4)
        if fin <= inicio:
            continue
        for (valor,) in struct.iter_unpack("<I", vista[inicio:fin]):
            if valor in hashes:
                encontrados.add(valor)
                if len(encontrados) == len(hashes):
                    return encontrados, "scan"
    return encontrados, "scan"


# ---------------------------------------------------------------------------
# Analisis de prefijos
# ---------------------------------------------------------------------------

_LETRAS = re.compile(r"[A-Za-z]+")
_DIGITOS = re.compile(r"\d+")


def analiza_prefijos(cadenas: tuple[str, ...]) -> dict:
    """Reparto por forma del identificador, sin repetir ninguna cadena.

    Cuatro cortes, porque cada tabla usa el suyo:

    * `prefijos2`: dos primeros caracteres (el corte `BP`/`PM`/`BI`/`PC`/`AP`
      del catalogo conocido);
    * `letras`: bloque de letras inicial (`PC`, `g`, `PSIn`; `(digitos)` si la
      cadena empieza por numero y `(otro)` si empieza por simbolo);
    * `grupos`: bloque de digitos inicial si tiene 2 o mas (`0400`, `00`);
    * `segmentos`: segundo trozo al partir por `_` (`(uno)` si no hay guion).
    """
    prefijos2: Counter = Counter()
    letras: Counter = Counter()
    grupos: Counter = Counter()
    segmentos: Counter = Counter()
    for cadena in cadenas:
        prefijos2[cadena[:2]] += 1
        inicial = _LETRAS.match(cadena)
        if inicial:
            letras[inicial.group()] += 1
        elif cadena[:1].isdigit():
            letras["(digitos)"] += 1
        else:
            letras["(otro)"] += 1
        digitos = _DIGITOS.match(cadena)
        if digitos and len(digitos.group()) >= 2:
            grupos[digitos.group()] += 1
        trozos = cadena.split("_")
        segmentos[trozos[1] if len(trozos) > 1 else "(uno)"] += 1
    return {
        "prefijos2": dict(prefijos2.most_common()),
        "letras": dict(letras.most_common()),
        "grupos": dict(grupos.most_common()),
        "segmentos": dict(segmentos.most_common()),
        # Dos cuentas del formato del catalogo conocido, y la diferencia es una
        # medida, no un redondeo: en la tabla buena el primer nombre lleva dos
        # bytes imprimibles pegados delante (`xyAP00000_...`), asi que no es un
        # campo propio. `catalogo_formato` cuenta campos completos (2.042) y
        # `catalogo_subcadena` busca el patron dentro del campo (2.043), que es
        # como se midieron los 2.043 nombres originalmente. Se publican las dos.
        "catalogo_formato": sum(
            1 for c in cadenas if CATALOGO_RE.fullmatch(c.encode("ascii"))),
        "catalogo_subcadena": sum(
            1 for c in cadenas if CATALOGO_RE.search(c.encode("ascii"))),
    }


# ---------------------------------------------------------------------------
# Tablas y barrido
# ---------------------------------------------------------------------------

@dataclass
class Tabla:
    """Una tabla candidata: donde esta y como de bien pasa la prueba de hashes."""

    fichero: str
    entrada_offset: int
    entrada_hash: int
    entrada_bytes: int
    tabla_offset: int
    cadenas: tuple[str, ...]
    verificadas: int
    catalogo_formato: int
    catalogo_subcadena: int
    prefijos: dict = field(default_factory=dict)

    @property
    def pct(self) -> float:
        return 100.0 * self.verificadas / len(self.cadenas) if self.cadenas else 0.0

    def pasa(self, umbral: float) -> bool:
        return bool(self.cadenas) and (self.verificadas / len(self.cadenas)) >= umbral

    def as_dict(self, umbral: float, con_cadenas: bool = True) -> dict:
        datos = {
            "fichero": self.fichero,
            "entrada_offset": self.entrada_offset,
            "entrada_hash": "0x%08x" % self.entrada_hash,
            "entrada_bytes": self.entrada_bytes,
            "tabla_offset": self.tabla_offset,
            "cadenas": len(self.cadenas),
            "verificadas": self.verificadas,
            "pct": round(self.pct, 3),
            "pasa": self.pasa(umbral),
            "catalogo_formato": self.catalogo_formato,
            "catalogo_subcadena": self.catalogo_subcadena,
            "prefijos": self.prefijos,
        }
        if con_cadenas:
            datos["lista_cadenas"] = list(self.cadenas)
        return datos


@dataclass
class Resultado:
    """Lo que devuelve el barrido: tablas, recuentos y tiempos."""

    romfs: str
    ficheros: int
    entradas_kidsobjdb: int
    bytes_descomprimidos: int
    otros_tipos: int
    tablas: list[Tabla]
    segundos_lectura: float
    segundos_analisis: float
    backends: Counter
    sin_firma_dok: int

    def pasan(self, umbral: float) -> list[Tabla]:
        return [t for t in self.tablas if t.pasa(umbral)]


def barre(romfs: str, *, min_longitud: int = MIN_LONGITUD,
          max_longitud: int = MAX_LONGITUD, min_cadenas: int = MIN_CADENAS,
          umbral: float = UMBRAL, backend: str = "auto",
          solo_tipo: int = KTID_KIDSOBJDB,
          progreso=None) -> Resultado:
    """Barrido completo de los `.fdata` de `romfs`."""
    ficheros = fdata.find_fdata(romfs)
    tablas: list[Tabla] = []
    entradas = 0
    bytes_totales = 0
    otros = 0
    sin_dok = 0
    backends: Counter = Counter()
    t_lectura = 0.0
    t_analisis = 0.0

    for ruta in ficheros:
        nombre = os.path.relpath(ruta, romfs)
        with open(ruta, "rb", buffering=0) as fh:
            for entrada in fdata.iter_entries(ruta):
                if entrada.type_ktid != solo_tipo:
                    otros += 1
                    continue
                t0 = time.perf_counter()
                blob = fdata.read_entry(fh, entrada)
                t_lectura += time.perf_counter() - t0
                entradas += 1
                bytes_totales += len(blob)
                if not blob.startswith(b"_DOK0000"):
                    sin_dok += 1
                t0 = time.perf_counter()
                for tabla in _tablas_del_blob(nombre, entrada, blob,
                                              min_longitud, max_longitud,
                                              min_cadenas, umbral, backend,
                                              backends):
                    tablas.append(tabla)
                t_analisis += time.perf_counter() - t0
        if progreso:
            progreso(nombre, entradas, len(tablas))

    return Resultado(
        romfs=os.path.abspath(romfs), ficheros=len(ficheros),
        entradas_kidsobjdb=entradas, bytes_descomprimidos=bytes_totales,
        otros_tipos=otros, tablas=tablas, segundos_lectura=t_lectura,
        segundos_analisis=t_analisis, backends=backends, sin_firma_dok=sin_dok)


def _tablas_del_blob(fichero: str, entrada, blob: bytes, min_longitud: int,
                     max_longitud: int, min_cadenas: int, umbral: float,
                     backend: str, backends: Counter):
    """Las tablas de un blob: primero se recogen los tramos, luego se prueba."""
    tramos = list(iter_tramos(blob, min_longitud, max_longitud, min_cadenas))
    if not tramos:
        return
    pedidos = {kt_hash(c) for tramo in tramos for c in tramo.cadenas}
    presentes, usado = hashes_presentes(blob, pedidos, backend)
    backends[usado] += 1
    for tramo in tramos:
        hashes = [kt_hash(c) for c in tramo.cadenas]
        verificadas = sum(1 for h in hashes if h in presentes)
        prefijos = analiza_prefijos(tramo.cadenas)
        yield Tabla(
            fichero=fichero,
            entrada_offset=entrada.offset,
            entrada_hash=entrada.name_hash,
            entrada_bytes=len(blob),
            tabla_offset=tramo.offset,
            cadenas=tramo.cadenas,
            verificadas=verificadas,
            catalogo_formato=prefijos["catalogo_formato"],
            catalogo_subcadena=prefijos["catalogo_subcadena"],
            prefijos=prefijos)


# ---------------------------------------------------------------------------
# Controles
# ---------------------------------------------------------------------------

def control_positivo(resultado: Resultado) -> dict:
    """Comprueba que la tabla conocida (2.043 nombres) esta en el resultado."""
    candidatas = [t for t in resultado.tablas
                  if os.path.basename(t.fichero) == CONTROL_POSITIVO_FICHERO
                  and t.entrada_offset == CONTROL_POSITIVO_ENTRADA]
    if not candidatas:
        return {"ok": False, "motivo": "no hay ninguna tabla en %s @0x%x"
                % (CONTROL_POSITIVO_FICHERO, CONTROL_POSITIVO_ENTRADA)}
    tabla = max(candidatas, key=lambda t: t.catalogo_subcadena)
    ok = tabla.catalogo_subcadena == CONTROL_POSITIVO_CATALOGO
    return {
        "ok": ok,
        "fichero": tabla.fichero,
        "entrada_offset": tabla.entrada_offset,
        "tabla_offset": tabla.tabla_offset,
        "cadenas": len(tabla.cadenas),
        "verificadas": tabla.verificadas,
        "pct": round(tabla.pct, 3),
        "catalogo_formato": tabla.catalogo_formato,
        "catalogo_subcadena": tabla.catalogo_subcadena,
        "esperado_catalogo": CONTROL_POSITIVO_CATALOGO,
        "motivo": "" if ok else (
            "%d cadenas con el formato de catalogo dentro del campo, se esperaban %d"
            % (tabla.catalogo_subcadena, CONTROL_POSITIVO_CATALOGO)),
    }


def control_negativo(ruta: str, *, min_longitud: int = MIN_LONGITUD,
                     max_longitud: int = MAX_LONGITUD,
                     min_cadenas: int = MIN_CADENAS, umbral: float = UMBRAL,
                     backend: str = "auto") -> dict:
    """Barre TODAS las entradas de un `.fdata` (no solo `kidsobjdb`).

    Es el control que hace util el barrido: si este fichero, que no lleva
    tablas de nombres, devolviera una tabla, el criterio estaria tocando musica
    de mas y el resultado del barrido no valdria nada.
    """
    if not os.path.isfile(ruta):
        raise BarridoError("no existe el fichero del control negativo: %s" % ruta)
    tablas: list[Tabla] = []
    entradas = 0
    bytes_totales = 0
    backends: Counter = Counter()
    t0 = time.perf_counter()
    with open(ruta, "rb", buffering=0) as fh:
        for entrada in fdata.iter_entries(ruta):
            blob = fdata.read_entry(fh, entrada)
            entradas += 1
            bytes_totales += len(blob)
            tablas.extend(_tablas_del_blob(os.path.basename(ruta), entrada, blob,
                                           min_longitud, max_longitud, min_cadenas,
                                           umbral, backend, backends))
    segundos = time.perf_counter() - t0
    pasan = [t for t in tablas if t.pasa(umbral)]
    return {
        "fichero": ruta,
        "entradas": entradas,
        "bytes": bytes_totales,
        "segundos": round(segundos, 3),
        "tramos": len(tablas),
        "tramos_que_pasan": len(pasan),
        "detalle_pasan": [{"tabla_offset": t.tabla_offset,
                           "cadenas": len(t.cadenas),
                           "verificadas": t.verificadas,
                           "pct": round(t.pct, 3)} for t in pasan[:10]],
        "veredicto": "OK" if not pasan else "FALLA",
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _imprime_tabla(tablas: list[Tabla], umbral: float, muestras: bool) -> None:
    if not tablas:
        print("  (ninguna)")
        return
    print("  %-46s %10s %7s %8s %6s %6s %6s %6s %6s %s" % (
        "fichero", "entrada", "MB", "tabla", "cads", "verif", "%", "cat.fmt",
        "cat.sub", "veredicto"))
    for t in tablas:
        print("  %-46s 0x%08x %7.2f  +0x%-6x %6d %6d %6.1f %6d %6d %s" % (
            t.fichero[-46:], t.entrada_offset, t.entrada_bytes / 2 ** 20,
            t.tabla_offset, len(t.cadenas), t.verificadas, t.pct,
            t.catalogo_formato, t.catalogo_subcadena,
            "PASA" if t.pasa(umbral) else "no"))
        print("      prefijos2: %s" % _resumen(t.prefijos["prefijos2"]))
        print("      letras: %s" % _resumen(t.prefijos["letras"]))
        print("      grupos: %s   segmentos: %s" % (
            _resumen(t.prefijos["grupos"]), _resumen(t.prefijos["segmentos"])))
        if muestras:
            print("      muestra: %s ... %s" % (t.cadenas[:3], t.cadenas[-3:]))


def _resumen(contador: dict, tope: int = 6) -> str:
    trozos = list(contador.items())[:tope]
    texto = ", ".join("%s=%d" % (k, v) for k, v in trozos)
    if len(contador) > tope:
        texto += ", ... (%d claves)" % len(contador)
    return texto or "-"


def _parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="barrido_catalogos.py",
        description="Busca tablas nombre<->hash en los kidsobjdb de los .fdata.")
    p.add_argument("--romfs", default=None,
                   help="carpeta del romfs (por defecto PKP_ROMFS o ./romfs)")
    p.add_argument("--out", default=os.path.join("build", "barrido-catalogos.json"),
                   help="JSON de salida (por defecto build/barrido-catalogos.json)")
    p.add_argument("--negativo", action="append", default=[],
                   metavar="FDATA",
                   help="control negativo: .fdata sin tablas (repetible)")
    p.add_argument("--min-longitud", type=int, default=MIN_LONGITUD)
    p.add_argument("--max-longitud", type=int, default=MAX_LONGITUD)
    p.add_argument("--minimo", type=int, default=MIN_CADENAS,
                   help="cadenas seguidas minimas (por defecto 20)")
    p.add_argument("--umbral", type=float, default=UMBRAL,
                   help="fraccion de hashes que deben aparecer (por defecto 0.90)")
    p.add_argument("--hash-test", choices=("auto", "find", "scan"), default="auto")
    p.add_argument("--sin-control-positivo", action="store_true",
                   help="no falla si no aparece la tabla conocida")
    p.add_argument("--muestras", action="store_true",
                   help="imprime cadenas de ejemplo (son contenido: solo depurar)")
    p.add_argument("--quiet", action="store_true", help="solo el veredicto")
    return p


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    romfs = args.romfs or paths.configured_romfs()
    if not os.path.isdir(romfs):
        print("ERROR: no existe la carpeta romfs: %s" % romfs, file=sys.stderr)
        return BarridoError.exit_code
    # Fija el romfs resuelto para que `paths.guard_writable` proteja el dump
    # aunque se haya pasado por `--romfs` y no por `PKP_ROMFS`.
    os.environ.setdefault("PKP_ROMFS", os.path.abspath(romfs))
    if args.minimo < 2:
        print("ERROR: --minimo por debajo de 2 no es una tabla", file=sys.stderr)
        return 2
    if not 0.0 <= args.umbral <= 1.0:
        print("ERROR: --umbral fuera de [0, 1]", file=sys.stderr)
        return 2

    t0 = time.perf_counter()
    def progreso(nombre, entradas, tablas):
        if not args.quiet:
            print("  %-60s %5d entradas, %2d tramos" % (nombre[-60:], entradas, tablas),
                  file=sys.stderr)

    if not args.quiet:
        print("barriendo %s" % os.path.abspath(romfs), file=sys.stderr)
    resultado = barre(
        romfs, min_longitud=args.min_longitud, max_longitud=args.max_longitud,
        min_cadenas=args.minimo, umbral=args.umbral, backend=args.hash_test,
        progreso=progreso if not args.quiet else None)
    segundos_total = time.perf_counter() - t0

    pasan = resultado.pasan(args.umbral)
    positivo = control_positivo(resultado)
    negativos = [control_negativo(ruta, min_longitud=args.min_longitud,
                                  max_longitud=args.max_longitud,
                                  min_cadenas=args.minimo, umbral=args.umbral,
                                  backend=args.hash_test)
                 for ruta in args.negativo]

    if not args.quiet:
        print()
        print("ENTRADAS kidsobjdb: %d en %d ficheros (%.1f MiB descomprimidos); "
              "%d entradas de otros tipos" % (
                  resultado.entradas_kidsobjdb, resultado.ficheros,
                  resultado.bytes_descomprimidos / 2 ** 20, resultado.otros_tipos))
        print("tramos que pasan el %d %%: %d de %d encontrados (%d sin la firma "
              "_DOK0000)" % (round(args.umbral * 100), len(pasan),
                              len(resultado.tablas), resultado.sin_firma_dok))
        _imprime_tabla(pasan, args.umbral, args.muestras)
        otras = [t for t in resultado.tablas if not t.pasa(args.umbral)]
        if otras:
            print()
            print("tramos descartados por la prueba de hashes: %d (mayores: %s)" % (
                len(otras),
                ", ".join("%d cadenas al %0.1f%%" % (len(t.cadenas), t.pct)
                          for t in sorted(otras, key=lambda t: -len(t.cadenas))[:5])))
        print()
        print("CONTROL POSITIVO: %s  %s @0x%x -> %s" % (
            "OK" if positivo["ok"] else "FALLA",
            positivo.get("fichero", CONTROL_POSITIVO_FICHERO),
            positivo.get("entrada_offset", CONTROL_POSITIVO_ENTRADA),
            positivo.get("motivo") or
            "tramo en +0x%x, %d cadenas, %d verificadas (%.2f %%), %d campos y "
            "%d subcadenas con formato de catalogo" % (
                positivo["tabla_offset"], positivo["cadenas"],
                positivo["verificadas"], positivo["pct"],
                positivo["catalogo_formato"], positivo["catalogo_subcadena"])))
        for control in negativos:
            print("CONTROL NEGATIVO: %s  %s (%d entradas, %.1f MiB, %d tramos, "
                  "%d pasan)" % (
                      control["veredicto"], control["fichero"], control["entradas"],
                      control["bytes"] / 2 ** 20, control["tramos"],
                      control["tramos_que_pasan"]))
        print("TIEMPO: %.1f s total (lectura+descompresion %.1f s, analisis %.1f s); "
              "prueba de hash: %s" % (
                  segundos_total, resultado.segundos_lectura,
                  resultado.segundos_analisis, dict(resultado.backends)))

    salida = {
        "meta": {
            "romfs": resultado.romfs,
            "interprete": sys.version.split()[0],
            "criterio": {
                "min_longitud": args.min_longitud,
                "max_longitud": args.max_longitud,
                "min_cadenas": args.minimo,
                "umbral_hashes": args.umbral,
            },
            "ficheros_fdata": resultado.ficheros,
            "entradas_kidsobjdb": resultado.entradas_kidsobjdb,
            "entradas_otros_tipos": resultado.otros_tipos,
            "bytes_descomprimidos": resultado.bytes_descomprimidos,
            "sin_firma_dok": resultado.sin_firma_dok,
            "tramos": len(resultado.tablas),
            "tramos_que_pasan": len(pasan),
            "segundos": round(segundos_total, 3),
            "segundos_lectura": round(resultado.segundos_lectura, 3),
            "segundos_analisis": round(resultado.segundos_analisis, 3),
            "hash_test": dict(resultado.backends),
        },
        "tablas": [t.as_dict(args.umbral) for t in resultado.tablas],
        "controles": {"positivo": positivo, "negativos": negativos},
    }
    destino = os.path.abspath(args.out)
    paths.guard_writable(destino)
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    temporal = destino + ".tmp"
    with open(temporal, "w", encoding="utf-8") as fh:
        json.dump(salida, fh, ensure_ascii=True, indent=1)
        fh.write("\n")
    os.replace(temporal, destino)  # idempotente: nunca deja un JSON a medias
    if not args.quiet:
        print("JSON: %s (%.1f KB)" % (destino, os.path.getsize(destino) / 1024))

    fallos = []
    if not args.sin_control_positivo and not positivo["ok"]:
        fallos.append("control positivo")
    fallos.extend("negativo %s" % c["fichero"] for c in negativos
                  if c["tramos_que_pasan"])
    if fallos:
        print("FALLA: %s" % ", ".join(fallos), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
