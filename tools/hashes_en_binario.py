#!/usr/bin/env python3
"""hashes_en_binario.py — ¿están los 87 hashes de material dentro del ejecutable?

**La pregunta.** El catálogo de entidades del juego tiene 2.043 nombres con hash KT
(`pokopia/catalog.py`), de los cuales **87** empiezan por `BI` (materiales). La tarjeta de
recetas dejó dos hipótesis vivas y este experimento las separa:

* si los hashes **aparecen** en `text`+`rodata` del ejecutable, la tabla de recetas está
  **compilada** como constantes y el trabajo pasa a leer/reemplazar constantes;
* si **no aparecen**, el juego **calcula los hashes en tiempo de ejecución** a partir de los
  nombres y cualquier tabla que exista usa ids o índices.

**Por qué el control es obligatorio.** Con 52 MB de segmentos, la probabilidad de que un u32
uniforme cualquiera aparezca por azar no es cero. Un «1 de 88» o un «3 de 88» no dice nada si
el azar también da eso. Por eso el informe lleva siempre al lado la **tasa base medida**: qué
fracción de u32 aleatorios aparece en cada segmento, y con ella la **esperanza** y el
**p-valor** de lo observado. La señal está en que aparezcan **los 87**, no en que aparezca uno.

**Cómo se busca.** Como u32 little-endian en **las cuatro rejillas de byte** (offsets 0, 1, 2 y
3): en un binario ARM64 una constante de 32 bits puede empezar en cualquier byte de la
instrucción. Buscar solo alineado a 4 se dejaría la mitad de las apariciones.

**Tres controles, no uno.** El valor del control depende de la distribución del valor:

1. **u32 uniformes en `[0, 2³²)`** — el nulo correcto para hashes, que están uniformemente
   repartidos. Es el que decide.
2. **u32 pequeños en `[0, 2¹⁶)`** — explica por qué los datos del juego (ids, contadores)
   dan tasas altísimas: un valor pequeño aparece en el código como inmediato constantemente.
3. **u32 reales del contenedor** (tabla de la ficha `#983`) — el puente con la medición previa
   del `objdb` (44,4 % de 2.000 u32 en `text`).

**Cierres de vía que se miden además, porque son baratos:**

* ¿están los hashes como **texto hex** (`9DA31EC6`)? Una tabla de hashes escrita como texto
  también sería una tabla compilada, y una búsqueda de u32 no la vería.
* ¿están los **nombres** de esas 87 entidades como ASCII en los segmentos? Si los nombres sí
  están y los hashes no, la conclusión «se calculan en ejecución» deja de ser una inferencia y
  pasa a ser una observación. Solo se cuenta, **nunca se imprime** el nombre (NORMA §1).

**Solo lectura.** El `.nso` y el romfs se abren en lectura; todo lo que se escribe va a
`build/binario-hashes/` y pasa por `paths.guard_writable()`.

**Formato del NSO0** (cabecera de 0x100 B, little endian):

    0x00 magic "NSO0" | 0x04 version | 0x08 reserved | 0x0C flags
    0x10 seg[0] text   : offset(u32) location(u32) size(u32) extra(u32)
    0x20 seg[1] rodata : idem
    0x30 seg[2] data   : idem
    0x40 build id (0x20 B)
    0x60 tamano comprimido en el fichero de cada segmento (3 x u32)
    0xA0 sha256 de cada segmento YA descomprimido (3 x 0x20 B)

Los bloques van en **LZ4 formato bloque** (sin cabecera de frame), que es lo que hace el
cargador: `src/core/loader/nso.cpp` de yuzu/Eden (GPL-2.0-or-later) llama a
`Common::Compression::DecompressDataLZ4`. El decodificador de aquí se reimplementa a partir de
la especificación del formato LZ4 bloque; no se copia código. Es la misma pieza que
`tools/nso_dump.py` de la rama `t/binario-ghidra` de este mismo repositorio.

Uso:

    export PKP_ROMFS=<carpeta del romfs del build 655360>
    export PKP_NSO=<...>/updates/655360/exefs/main
    python tools/hashes_en_binario.py

    ... --nso <ruta>        ejecutable (por defecto PKP_NSO, o el `exefs/main` hermano del romfs)
    ... --out <carpeta>     salida (por defecto build/binario-hashes)
    ... --force             rehace la descompresión aunque ya esté
    ... --json <ruta>       resultado en JSON (por defecto <out>/resultado.json)

Sale con 2 si el ejecutable no es el esperado (md5) o los segmentos no cuadran con su propia
cabecera (tamaño o sha256): en ese caso no se mide nada, porque medir sobre otro fichero no
significa nada.
"""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
import os
import random
import struct
import sys
import time
from typing import cast

AQUI = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(AQUI)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from pokopia import catalog, paths  # noqa: E402

#: md5 del `main` del build 655360 (juego 2.0.1a). Otro fichero se rechaza.
EXPECTED_MD5 = "216dd93e934fe47abaa44de4323788f0"

#: Tamanos descomprimidos medidos, en orden text/rodata/data.
EXPECTED_SIZES = (41194624, 11402740, 2760384)

SEGMENTS = ("text", "rodata", "data")

#: Las cuatro rejillas de byte: la constante puede empezar en cualquier offset.
GRIDS = (0, 1, 2, 3)

HEADER_SIZE = 0x100

#: Prefijo de las entidades de material en el catálogo (87 medidas).
PREFIX_MATERIAL = "BI"

#: Producto de referencia del catálogo: el hash que la tarjeta pide explícitamente.
REF_HASH = 0x9DA31EC6

#: Semilla fija: el control de azar tiene que ser reproducible por el revisor.
SEED = 20261108
N_RANDOM = 10000          # u32 uniformes en [0, 2^32)
N_SMALL = 10000           # u32 uniformes en [0, 2^16)
N_REAL = 2000             # u32 alineados de la ficha #983 del contenedor
ITEM_TABLE_ENTRY = 983

#: Tope de apariciones que se listan por valor y rejilla (el recuento es exacto igualmente).
MAX_OCCURRENCES = 64

#: Umbrales del veredicto, escritos aquí y en el informe para que no se muevan después.
VERDICT_COMPILED_MIN = 80        # de 87: una tabla compilada no pierde 8 entradas
VERDICT_CHANCE_P = 0.001         # por encima de esto, lo observado es compatible con azar
VERDICT_CHANCE_MAX = 3           # y no más de tres aciertos en valor absoluto


class BinarioError(Exception):
    """El ejecutable no es el esperado o sus segmentos no cuadran. Exit 2."""

    exit_code = 2


# ---------------------------------------------------------------------------
# NSO0: cabecera y descompresión
# ---------------------------------------------------------------------------

def md5_of(path: str, chunk: int = 1 << 20) -> str:
    h = hashlib.md5()  # noqa: S324 - identificador de fichero, no criptografía
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def lz4_block_decompress(src: bytes, expected_size: int) -> bytes:
    """Decodifica un bloque LZ4 (formato bloque, sin cabecera de frame).

    Secuencia: token(u8) = [longitud de literales alta | longitud de match baja],
    literales, offset(u16 le), match. Las longitudes de 15 se extienden sumando bytes
    255 hasta que uno sea menor. El match puede solaparse consigo mismo (offset < longitud),
    de ahí la copia por tramos del tamaño del desplazamiento.
    """
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]
        i += 1

        lit = token >> 4
        if lit == 15:
            while True:
                b = src[i]
                i += 1
                lit += b
                if b != 255:
                    break
        if lit:
            out += src[i:i + lit]
            i += lit
            if i >= n:  # última secuencia: solo literales
                break

        if i + 1 >= n:
            raise BinarioError("bloque LZ4 truncado: falta el offset del match")
        off = src[i] | (src[i + 1] << 8)
        i += 2
        if off == 0 or off > len(out):
            raise BinarioError("bloque LZ4 corrupto: offset %d con %d B en la salida"
                               % (off, len(out)))

        mlen = token & 0x0F
        if mlen == 15:
            while True:
                b = src[i]
                i += 1
                mlen += b
                if b != 255:
                    break
        mlen += 4

        start = len(out) - off
        copiado = 0
        while copiado < mlen:
            trozo = off if mlen - copiado > off else mlen - copiado
            out += out[start + copiado:start + copiado + trozo]
            copiado += trozo

    if len(out) != expected_size:
        raise BinarioError("bloque LZ4 de %d B: la cabecera dice %d B"
                           % (len(out), expected_size))
    return bytes(out)


def read_header(raw: bytes) -> dict:
    """Cabecera NSO0 -> dict con los tres segmentos y el build id."""
    if raw[:4] != b"NSO0":
        raise BinarioError("no empieza por NSO0 (primeros 4 B: %s)" % raw[:4].hex())
    _magic, version, _reserved, flags = struct.unpack_from("<IIII", raw, 0)
    segs = []
    for i, name in enumerate(SEGMENTS):
        offset, location, size, extra = struct.unpack_from("<IIII", raw, 0x10 + i * 0x10)
        packed = struct.unpack_from("<I", raw, 0x60 + i * 4)[0]
        segs.append({
            "name": name,
            "file_offset": offset,
            "location": location,
            "size": size,
            "packed_size": packed,
            "extra": extra,
            "compressed": bool(flags & (1 << i)),
            "sha256_in_header": raw[0xA0 + i * 0x20:0xC0 + i * 0x20].hex(),
        })
    return {
        "version": version,
        "flags": flags,
        "build_id": raw[0x40:0x60].hex(),
        "segments": segs,
    }


def load_segments(nso_path: str, out_dir: str, force: bool = False,
                  expect_md5: str = EXPECTED_MD5,
                  expect_sizes: tuple[int, ...] = EXPECTED_SIZES) -> tuple[dict, list[dict]]:
    """Descomprime (o reutiliza) los tres segmentos y verifica tamaño y sha256.

    Devuelve `(cabecera, segmentos)` con `segmentos[i]["data"]` ya en memoria.
    Falla (BinarioError) si el md5 del origen no es el esperado o si un segmento no
    cuadra con su propia cabecera: medir sobre otro fichero no significaría nada.
    """
    if not os.path.isfile(nso_path):
        raise BinarioError("no existe el ejecutable: %s" % nso_path)

    digest = md5_of(nso_path)
    if expect_md5 and digest != expect_md5:
        raise BinarioError("md5 %s != esperado %s: no es el build medido, no se mide nada"
                           % (digest, expect_md5))

    with open(nso_path, "rb") as fh:
        header = read_header(fh.read(HEADER_SIZE))
        print("origen : %s" % nso_path)
        print("tamano : %d B" % os.path.getsize(nso_path))
        print("md5    : %s" % digest)
        print("flags  : %#06x  comprimido text/rodata/data = %s"
              % (header["flags"], [s["compressed"] for s in header["segments"]]))
        print("build  : %s" % header["build_id"])
        print()

        paths.guard_writable(os.path.join(out_dir, "text.bin"))
        os.makedirs(out_dir, exist_ok=True)

        segmentos = []
        for seg, esperado in zip(header["segments"], expect_sizes):
            if seg["size"] != esperado:
                raise BinarioError("%s: la cabecera declara %d B descomprimidos, se esperaban %d"
                                   % (seg["name"], seg["size"], esperado))
            destino = os.path.join(out_dir, seg["name"] + ".bin")
            reutilizado = (not force and os.path.isfile(destino)
                           and os.path.getsize(destino) == seg["size"])
            if reutilizado:
                with open(destino, "rb") as fh:
                    data = fh.read()
            else:
                fh.seek(seg["file_offset"])
                packed = fh.read(seg["packed_size"])
                data = lz4_block_decompress(packed, seg["size"]) if seg["compressed"] else packed
                paths.guard_writable(destino)
                with open(destino, "wb") as out:
                    out.write(data)
            sha = hashlib.sha256(data).hexdigest()
            cuadra = sha == seg["sha256_in_header"].lower()
            print("%-6s %11d B  sha256 %s  cabecera %s  (%s)"
                  % (seg["name"], len(data), sha[:16],
                     "OK" if cuadra else "DISTINTO",
                     "reutilizado" if reutilizado else "escrito"))
            if not cuadra:
                raise BinarioError("%s: sha256 %s no casa con la cabecera del NSO (%s)"
                                   % (seg["name"], sha, seg["sha256_in_header"]))
            segmentos.append({**seg, "sha256": sha, "path": destino, "data": data})

    print()
    return header, segmentos


# ---------------------------------------------------------------------------
# Búsqueda en las cuatro rejillas
# ---------------------------------------------------------------------------

def u32_set(data: bytes, offset: int) -> set[int]:
    """Todos los u32 little-endian de `data` que empiezan en `offset` (mod 4).

    `array.frombytes` es C y evita 10 millones de iteraciones en Python; el set
    resultante hace O(1) la comprobación de cada sonda.
    """
    n = (len(data) - offset) // 4
    if n <= 0:
        return set()
    arr = array.array("I")
    if arr.itemsize != 4:
        raise BinarioError("array('I') no es de 4 B en este intérprete")
    arr.frombytes(data[offset:offset + 4 * n])
    return set(arr)


def find_all(data: bytes, needle: bytes, limit: int = MAX_OCCURRENCES) -> tuple[list[int], int]:
    """Offsets de `needle` en `data` (hasta `limit`) y recuento exacto si se alcanza el tope."""
    out: list[int] = []
    i = 0
    while len(out) < limit:
        j = data.find(needle, i)
        if j < 0:
            return out, len(out)
        out.append(j)
        i = j + 1
    return out, -1  # -1 = "hay más de las listadas"


def binomial_tail(k: int, n: int, p: float) -> float:
    """P(X >= k) de una binomial(n, p).

    En espacio logarítmico y con la recurrencia de términos consecutivos: con n = 2.043,
    `math.comb(n, k)` desborda el float, así que no se puede multiplicar directamente.
    """
    if k <= 0:
        return 1.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    log_pk = (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
              + k * math.log(p) + (n - k) * math.log1p(-p))
    term = math.exp(log_pk)
    cola = term
    razon = p / (1.0 - p)
    for i in range(k, n):
        term *= (n - i) / (i + 1) * razon
        if term == 0.0:
            break
        cola += term
    return min(1.0, cola)


def scan(segmentos: list[dict], probes: dict[str, list[int]]) -> tuple[dict, dict]:
    """Presencia de cada sonda en cada segmento y rejilla.

    Devuelve `({segmento: {valor: [rejillas]}}, {segmento: {...}})` con, por segmento, los
    u32 distintos de cada rejilla, la unión de las cuatro (el espacio real de valores que
    el segmento contiene) y la tasa que esa unión predice para una sonda uniforme. Ese
    último número es la comprobación cruzada del control: la tasa medida sobre 10.000
    sondas tiene que quedar cerca de `unión / 2³²`.

    Recorre una rejilla a la vez y libera el conjunto antes de la siguiente: son ~10 M de
    u32 por rejilla en `text` y no hace falta tenerlos todos a la vez.
    """
    presentes: dict[str, dict[int, list[int]]] = {}
    distintos: dict[str, dict] = {}
    for seg in segmentos:
        data = seg["data"]
        hallados: dict[int, list[int]] = {}
        cuenta: dict[int, int] = {}
        union: set[int] = set()
        for g in GRIDS:
            conjunto = u32_set(data, g)
            cuenta[g] = len(conjunto)
            for valores in probes.values():
                for v in valores:
                    if v in conjunto:
                        hallados.setdefault(v, []).append(g)
            union.update(conjunto)
            del conjunto
        presentes[seg["name"]] = hallados
        distintos[seg["name"]] = {"por_rejilla": cuenta, "union": len(union),
                                 "tasa_predicha": len(union) / 2 ** 32}
        del union
    return presentes, distintos


# ---------------------------------------------------------------------------
# Sondas
# ---------------------------------------------------------------------------

def load_probes(romfs: str | None) -> tuple[dict[str, list[int]], dict]:
    """Las tres familias de sondas y los datos de procedencia.

    `material` = los 87 hashes `BI` del catálogo + el producto de referencia.
    `random`, `small` = controles de azar con semilla fija. `real` = u32 del contenedor.
    """
    cat = catalog.load(romfs)
    materiales = [cat.hash_for(n) for n in cat.names_with_prefix(PREFIX_MATERIAL)]
    if len(materiales) != 87:
        raise BinarioError("el catálogo da %d hashes %s, se esperaban 87"
                           % (len(materiales), PREFIX_MATERIAL))
    objetivo = list(dict.fromkeys(materiales + [REF_HASH]))

    rng = random.Random(SEED)
    azar = [rng.getrandbits(32) for _ in range(N_RANDOM)]
    pequenos = [rng.getrandbits(16) for _ in range(N_SMALL)]

    procedencia = {
        "catalogo": cat.source or "",
        "materiales_bi": len(materiales),
        "nombres_total": len(cat.names),
        "objetivo": len(objetivo),
        "semilla": SEED,
        "n_random": N_RANDOM,
        "n_small": N_SMALL,
        "n_real": 0,
        "nombres_bi": list(cat.names_with_prefix(PREFIX_MATERIAL)),
    }
    probes = {"material": objetivo, "catalogo": list(cat.by_hash.keys()), "random": azar,
              "small": pequenos, "real": []}
    return probes, procedencia


def real_probes(romfs: str | None, n: int = N_REAL) -> tuple[list[int], str]:
    """u32 reales del contenedor: la tabla de la ficha `#983`, leída en solo lectura.

    Es el puente con la medición previa del `objdb` (44,4 % de 2.000 u32 en `text`).
    Si no hay romfs, se devuelve vacío y el informe lo dice: el control que decide
    (u32 uniformes) no depende de esto.
    """
    try:
        from pokopia import container
        cont = paths.resolve_container(romfs)
    except Exception as exc:  # noqa: BLE001 - el control es opcional por diseño
        return [], "no disponible: %s" % exc

    with open(cont.bin, "rb") as fh:
        import mmap
        with mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as mm:
            entradas = container.read_index(cont.idx)
            if ITEM_TABLE_ENTRY >= len(entradas):
                return [], ("no disponible: el contenedor no llega a la entrada #%d"
                            % ITEM_TABLE_ENTRY)
            # mmap se comporta como bytes para indexar, len() y struct.unpack_from();
            # así no hay que leer los 247 MB del BIN para sacar un blob de 312 KB.
            blob = container.unpack_entry(cast(bytes, mm), entradas[ITEM_TABLE_ENTRY],
                                          ITEM_TABLE_ENTRY)

    n = min(n, len(blob) // 4)
    if n <= 0:
        return [], "no disponible: la entrada #%d está vacía" % ITEM_TABLE_ENTRY
    paso = max(1, (len(blob) // 4) // n)
    valores = [struct.unpack_from("<I", blob, (i * paso) * 4)[0] for i in range(n)]
    return valores, "ficha #%d, %d B, %d u32 alineados de %d" % (
        ITEM_TABLE_ENTRY, len(blob), len(valores), len(blob) // 4)


# ---------------------------------------------------------------------------
# Análisis de las apariciones
# ---------------------------------------------------------------------------

def offsets_de(segmentos: list[dict], valor: int) -> dict[str, dict]:
    """Dónde aparece `valor` como u32 en cada segmento: offsets, rejillas y recuento."""
    aguja = struct.pack("<I", valor)
    salida = {}
    for seg in segmentos:
        data = seg["data"]
        lista, total = find_all(data, aguja)
        if not lista:
            continue
        salida[seg["name"]] = {
            "ocurrencias": total if total >= 0 else ">%d" % MAX_OCCURRENCES,
            "offset_min": lista[0],
            "offset_max": lista[-1],
            "rejillas": sorted({off % 4 for off in lista}),
            "offsets": lista,
        }
    return salida


def analizar_bloque(offsets: list[int], ventana: int = 1024) -> dict:
    """¿Están juntos o dispersos? Span, pasos de 4 B y densidad en ventana deslizante."""
    if not offsets:
        return {"n": 0}
    orden = sorted(offsets)
    span = orden[-1] - orden[0]
    pasos4 = sum(1 for a, b in zip(orden, orden[1:]) if b - a == 4)
    # máxima cantidad de apariciones dentro de una ventana de `ventana` bytes
    mejor = 0
    j = 0
    for i in range(len(orden)):
        while orden[i] - orden[j] > ventana:
            j += 1
        mejor = max(mejor, i - j + 1)
    mod4 = {k: 0 for k in GRIDS}
    for off in orden:
        mod4[off % 4] += 1
    return {"n": len(orden), "span": span, "pasos_de_4": pasos4,
            "max_en_%d_B" % ventana: mejor, "mod4": mod4,
            "alineadas": mod4[0]}


def hex_text_hits(segmentos: list[dict], valores: list[int]) -> dict[str, list[int]]:
    """¿Alguno de los hashes aparece escrito como texto hex? Cierra la vía de una tabla en texto."""
    salida: dict[str, list[int]] = {}
    for v in valores:
        variantes = {("%08X" % v).encode("ascii"), ("%08x" % v).encode("ascii")}
        for seg in segmentos:
            if any(seg["data"].find(n) >= 0 for n in variantes):
                salida.setdefault(seg["name"], []).append(v)
    return salida


def be_hits(segmentos: list[dict], valores: list[int]) -> dict[str, list[int]]:
    """¿Aparece alguno en orden big-endian?

    Un ARM64 guarda little-endian, pero comprobarlo es gratis y cierra la puerta.
    """
    salida: dict[str, list[int]] = {}
    for v in valores:
        aguja = struct.pack(">I", v)
        for seg in segmentos:
            if seg["data"].find(aguja) >= 0:
                salida.setdefault(seg["name"], []).append(v)
    return salida


def control_positivo_detector(segmentos: list[dict], n: int = 32) -> dict[str, dict]:
    """Valores que SÍ están en cada segmento, para demostrar que el detector los ve.

    Sin esto, un «0 de 88» no vale nada: podría ser que la maquinaria de búsqueda esté rota.
    Se toman `n` u32 en offsets fijos (rejilla 0, paso regular, determinista) de cada
    segmento y se comprueba que `u32_set` + la comprobación de presencia los encuentran.
    """
    salida = {}
    for seg in segmentos:
        data = seg["data"]
        paso = max(4, (len(data) // (n + 1)) // 4 * 4)
        tomados = [struct.unpack_from("<I", data, k * paso)[0] for k in range(1, n + 1)]
        conjunto = u32_set(data, 0)
        vistos = sum(1 for v in tomados if v in conjunto)
        del conjunto
        # y el camino de los offsets: cada valor tiene que estar al menos en su offset
        confirmados = 0
        for k, v in enumerate(tomados, start=1):
            aguja = struct.pack("<I", v)
            if data.find(aguja) >= 0:
                confirmados += 1
        salida[seg["name"]] = {"tomados": len(tomados), "vistos_en_el_conjunto": vistos,
                               "localizados_por_offset": confirmados, "paso": paso}
    return salida


def nombres_en_binario(segmentos: list[dict], nombres: list[str]) -> dict[str, int]:
    """Cuántos de esos nombres aparecen como ASCII en cada segmento. Nunca se imprime el nombre."""
    salida = {}
    for seg in segmentos:
        data = seg["data"]
        salida[seg["name"]] = sum(1 for n in nombres if data.find(n.encode("ascii")) >= 0)
    return salida


def referencia_al_catalogo(segmentos: list[dict]) -> dict[str, dict[str, bool]]:
    """¿Nombra el ejecutable el `.fdata` que lleva el diccionario de entidades?

    Si el binario nombra ese fichero, el juego lee los nombres del romfs en tiempo de
    ejecución; con los nombres en datos y los hashes fuera del binario, la conclusión
    «se calculan en ejecución» deja de ser una inferencia.
    """
    agujas = {
        "fdata": os.path.basename(catalog.CATALOG_FDATA).encode("ascii"),
        "carpeta": os.path.dirname(catalog.CATALOG_FDATA).replace("\\", "/").encode("ascii"),
    }
    salida = {}
    for seg in segmentos:
        salida[seg["name"]] = {clave: seg["data"].find(aguja) >= 0
                               for clave, aguja in agujas.items()}
    return salida


# ---------------------------------------------------------------------------
# Programa
# ---------------------------------------------------------------------------

def veredicto(aciertos: int, total: int, tasa_azar: float) -> dict:
    """Decide compilada / calculada en ejecución, con la esperanza y el p-valor al lado.

    Las reglas están escritas arriba (VERDICT_*) y en el informe: no se ajustan después
    de ver el resultado.
    """
    esperado = total * tasa_azar
    p = binomial_tail(aciertos, total, tasa_azar)
    if aciertos >= VERDICT_COMPILED_MIN:
        texto = "COMPILADA"
    elif aciertos <= VERDICT_CHANCE_MAX and p >= VERDICT_CHANCE_P:
        texto = "CALCULADA EN EJECUCIÓN"
    else:
        texto = "INDETERMINADO"
    return {"veredicto": texto, "aciertos": aciertos, "total": total,
            "tasa_azar": tasa_azar, "esperado_por_azar": esperado, "p_valor": p}


def fmt_p(p: float) -> str:
    if p == 0.0:
        return "0 (por debajo del mínimo representable)"
    if p < 1e-4:
        return "%.2e" % p
    return "%.4f" % p


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Busca los 87 hashes de material del catálogo en el ejecutable del juego.")
    ap.add_argument("--nso", default=os.environ.get("PKP_NSO"),
                    help="ejecutable NSO0 (por defecto PKP_NSO, o el exefs/main hermano del romfs)")
    ap.add_argument("--out", default=os.path.join("build", "binario-hashes"),
                    help="carpeta de salida (por defecto build/binario-hashes)")
    ap.add_argument("--json", default=None,
                    help="resultado en JSON (por defecto <out>/resultado.json)")
    ap.add_argument("--force", action="store_true", help="rehace la descompresión")
    ap.add_argument("--expect-md5", default=EXPECTED_MD5,
                    help="md5 esperado del ejecutable (vacío = no comprobar)")
    ap.add_argument("--romfs", default=None, help="carpeta del contenedor (por defecto PKP_ROMFS)")
    args = ap.parse_args(argv)

    t0 = time.time()
    romfs = args.romfs or paths.configured_romfs()
    nso = args.nso
    if not nso:
        # derivación relativa: <...>/updates/655360/romfs -> <...>/updates/655360/exefs/main
        candidato = os.path.join(os.path.dirname(os.path.abspath(romfs)), "exefs", "main")
        nso = candidato if os.path.isfile(candidato) else None
    if not nso:
        print("falta el ejecutable: pasa --nso <ruta> o define PKP_NSO", file=sys.stderr)
        return 2

    try:
        header, segmentos = load_segments(nso, args.out, force=args.force,
                                          expect_md5=args.expect_md5)
    except BinarioError as exc:
        print("FALLO: %s" % exc, file=sys.stderr)
        return 2

    try:
        probes, proc = load_probes(romfs)
    except Exception as exc:  # noqa: BLE001 - el catálogo puede faltar; se dice y se sale
        print("FALLO: no se pudo cargar el catálogo de entidades: %s" % exc, file=sys.stderr)
        return 2

    reales, proc_real = real_probes(romfs)
    probes["real"] = reales
    proc["n_real"] = len(reales)
    proc["real_origen"] = proc_real
    print("catálogo: %d nombres, %d hashes %s, %d sondas objetivo (%d materiales + referencia)"
          % (proc["nombres_total"], proc["materiales_bi"], PREFIX_MATERIAL,
             proc["objetivo"], proc["materiales_bi"]))
    print("control  : %d u32 aleatorios, %d u32 pequeños, %d u32 reales (%s)"
          % (proc["n_random"], proc["n_small"], proc["n_real"], proc_real))
    print()

    presentes, distintos = scan(segmentos, probes)

    # --- cuántos u32 distintos hay (explica la tasa base) -------------------
    print("== universo barrido (u32 distintos, de %d posibles) ==" % 2 ** 32)
    print("%-8s %-13s %-11s %-22s %s" % ("segmento", "u32/rejilla", "unión 4 rejillas",
                                         "tasa predicha (unión/2^32)", "rejillas"))
    for seg in segmentos:
        nombre = seg["name"]
        d = distintos[nombre]
        print("%-8s %-13d %-11d %-22s %s"
              % (nombre, len(seg["data"]) // 4, d["union"],
                 "%.4f %%" % (100.0 * d["tasa_predicha"]),
                 ",".join("%d:%d" % (g, d["por_rejilla"][g]) for g in GRIDS)))
    print()
    # --- tasas base -------------------------------------------------------
    tasas = {}
    print("== control de tasa base (fracción de u32 que aparece en cada segmento) ==")
    print("%-8s %-16s %-22s %s" % ("segmento", "control", "aparecen", "tasa"))
    for seg in segmentos:
        nombre = seg["name"]
        hallados = presentes[nombre]
        for clave, etiqueta in (("random", "u32 uniformes"), ("small", "u32 pequeños"),
                                ("real", "u32 del contenedor")):
            valores = probes[clave]
            if not valores:
                continue
            n = sum(1 for v in valores if v in hallados)
            tasa = n / len(valores)
            tasas.setdefault(nombre, {})[clave] = {"n": n, "total": len(valores), "tasa": tasa}
            print("%-8s %-16s %6d de %-6d      %8.4f %%" % (nombre, etiqueta, n, len(valores),
                                                            100.0 * tasa))
    print()

    # --- los 88 -----------------------------------------------------------
    objetivo = probes["material"]
    print("== los %d hashes objetivo (%d materiales + el producto de referencia) =="
          % (len(objetivo), proc["materiales_bi"]))
    print("%-12s %-7s %-7s %-7s %s" % ("hash", "text", "rodata", "data", "origen"))
    filas = []
    for i, v in enumerate(objetivo):
        origen = "referencia" if v == REF_HASH else "material"
        marcas = {}
        for seg in segmentos:
            marcas[seg["name"]] = v in presentes[seg["name"]]
        fila = {"hash": "0x%08X" % v, "valor": v, "origen": origen,
                "presente": marcas, "detalle": {}}
        if any(marcas.values()):
            fila["detalle"] = offsets_de(segmentos, v)
        filas.append(fila)
        if any(marcas.values()):
            print("%-12s %-7s %-7s %-7s %s" % (fila["hash"],
                                               *("SI" if marcas[s["name"]] else "no"
                                                 for s in segmentos), origen))
    aciertos = sum(1 for f in filas if any(f["presente"].values()))
    print()
    print("aciertos: %d de %d (%d materiales + %d referencia)"
          % (aciertos, len(objetivo),
             sum(1 for f in filas if f["origen"] == "material" and any(f["presente"].values())),
             sum(1 for f in filas if f["origen"] == "referencia" and any(f["presente"].values()))))

    # --- control de alcance: los 2.043 hashes del catálogo entero ---------
    todos = probes["catalogo"]
    tasa_cat = tasas.get("text", {}).get("random", {}).get("tasa", 0.0) + \
        tasas.get("rodata", {}).get("random", {}).get("tasa", 0.0)
    print()
    print("== control de alcance: los %d hashes del catálogo completo ==" % len(todos))
    print("(esperado por azar en text+rodata: %.1f)" % (len(todos) * tasa_cat))
    cat_filas = []
    for seg in segmentos:
        n = sum(1 for v in todos if v in presentes[seg["name"]])
        tasa_seg = tasas.get(seg["name"], {}).get("random", {}).get("tasa", 0.0)
        p_seg = binomial_tail(n, len(todos), tasa_seg)
        print("%-6s %d de %d  (P(X>=%d) = %s)"
              % (seg["name"], n, len(todos), n, fmt_p(p_seg)))
    for v in todos:
        if not any(v in presentes[s["name"]] for s in segmentos):
            continue
        det = offsets_de(segmentos, v)
        cat_filas.append({"hash": "0x%08X" % v, "detalle": det})
        print("  %s %s" % ("0x%08X" % v,
                          "  ".join("%s n=%s off=%s" % (k, d["ocurrencias"], d["offsets"][:6])
                                    for k, d in det.items())))
    if cat_filas:
        print()
        print("  ¿juntos o dispersos? (todas las apariciones de esos hashes por segmento)")
        for seg in segmentos:
            nombre = seg["name"]
            offs = [o for f in cat_filas for o in f["detalle"].get(nombre, {}).get("offsets", [])]
            if offs:
                a = analizar_bloque(offs)
                print("  %-6s apariciones=%-3d span=%-9d pasos_de_4=%-3d max_en_1KB=%-2d "
                      "alineadas_a_4=%d/%d (mod4=%s)"
                      % (nombre, a["n"], a["span"], a["pasos_de_4"], a["max_en_1024_B"],
                         a["alineadas"], a["n"], a["mod4"]))
                print("         una tabla de constantes de 32 bits estaría alineada a 4: una "
                      "aparición en offset no múltiplo de 4 es un byte suelto, no una constante")

    # --- bloque / dispersión ---------------------------------------------
    bloques = {}
    if aciertos:
        print()
        print("== dónde están (bloque contiguo o dispersos) ==")
        for seg in segmentos:
            nombre = seg["name"]
            offs = [o for f in filas for o in f["detalle"].get(nombre, {}).get("offsets", [])]
            if not offs:
                continue
            analisis = analizar_bloque(offs)
            bloques[nombre] = analisis
            print("%-6s apariciones=%-4d span=%-10d pasos_de_4=%-4d max_en_1KB=%-3d "
                  "alineadas_a_4=%d/%d (mod4=%s)"
                  % (nombre, analisis["n"], analisis["span"], analisis["pasos_de_4"],
                     analisis["max_en_1024_B"], analisis["alineadas"], analisis["n"],
                     analisis["mod4"]))
        print()
        for f in filas:
            for nombre, det in f["detalle"].items():
                recortado = (len(det["offsets"]) > 8
                             or det["ocurrencias"] == ">%d" % MAX_OCCURRENCES)
                print("  %s %-7s n=%-3s rejillas=%s offsets=%s%s"
                      % (f["hash"], nombre, det["ocurrencias"], det["rejillas"],
                         det["offsets"][:8], " ..." if recortado else ""))

    # --- cierres de vía ---------------------------------------------------
    print()
    hex_hits = hex_text_hits(segmentos, objetivo)
    print("== ¿como texto hex? (una tabla escrita como texto también sería compilada) ==")
    for seg in segmentos:
        lista = hex_hits.get(seg["name"], [])
        print("%-6s %d de %d hashes aparecen como texto hex%s"
              % (seg["name"], len(lista), len(objetivo),
                 "" if not lista else ": " + ", ".join("0x%08X" % v for v in lista[:10])))

    be = be_hits(segmentos, objetivo)
    print()
    print("== ¿en orden big-endian? (ARM64 guarda little-endian; se comprueba igual) ==")
    for seg in segmentos:
        print("%-6s %d de %d" % (seg["name"], len(be.get(seg["name"], [])), len(objetivo)))

    posit = control_positivo_detector(segmentos)
    print()
    print("== control positivo del detector (u32 que SÍ están: los tiene que ver) ==")
    for seg in segmentos:
        p = posit[seg["name"]]
        print("%-6s %d de %d vistos en el conjunto, %d de %d localizados por offset (paso %d B)"
              % (seg["name"], p["vistos_en_el_conjunto"], p["tomados"],
                 p["localizados_por_offset"], p["tomados"], p["paso"]))

    nombres = nombres_en_binario(segmentos, proc["nombres_bi"])
    print()
    print("== ¿están los nombres de esas %d entidades como ASCII? (solo se cuenta) =="
          % len(proc["nombres_bi"]))
    for seg in segmentos:
        print("%-6s %d de %d nombres"
              % (seg["name"], nombres[seg["name"]], len(proc["nombres_bi"])))

    refcat = referencia_al_catalogo(segmentos)
    print()
    print("== ¿nombra el ejecutable el .fdata del diccionario de entidades? ==")
    for seg in segmentos:
        r = refcat[seg["name"]]
        print("%-6s fichero=%-5s carpeta=%s"
              % (seg["name"], "SI" if r["fdata"] else "no", "SI" if r["carpeta"] else "no"))

    # --- veredicto --------------------------------------------------------
    tasa = tasas.get("text", {}).get("random", {}).get("tasa", 0.0)
    tasa_rodata = tasas.get("rodata", {}).get("random", {}).get("tasa", 0.0)
    tasa_conjunta = min(1.0, tasa + tasa_rodata)  # unión de dos segmentos, cota superior
    ver = veredicto(aciertos, len(objetivo), tasa_conjunta)

    print()
    print("== veredicto ==")
    print("aciertos            : %d de %d" % (ver["aciertos"], ver["total"]))
    print("tasa base (text+rodata, u32 uniformes): %.6f %%" % (100.0 * ver["tasa_azar"]))
    print("esperado por azar   : %.3f" % ver["esperado_por_azar"])
    print("p-valor (binomial)  : %s" % fmt_p(ver["p_valor"]))
    print("VEREDICTO           : %s" % ver["veredicto"])

    resultado = {
        "nso": {"path": os.path.abspath(nso), "md5": md5_of(nso), "flags": header["flags"],
                "build_id": header["build_id"],
                "segmentos": [{k: v for k, v in s.items() if k != "data"} for s in segmentos]},
        "procedencia": {k: v for k, v in proc.items() if k != "nombres_bi"},
        "rejillas": list(GRIDS),
        "u32_distintos": distintos,
        "tasas": tasas,
        "filas": filas,
        "catalogo_completo": {
            seg["name"]: sum(1 for v in probes["catalogo"] if v in presentes[seg["name"]])
            for seg in segmentos},
        "catalogo_total": len(probes["catalogo"]),
        "catalogo_filas": cat_filas,
        "bloques": bloques,
        "hex_texto": {k: ["0x%08X" % v for v in vals] for k, vals in hex_hits.items()},
        "big_endian": {k: ["0x%08X" % v for v in vals] for k, vals in be.items()},
        "control_positivo_detector": posit,
        "nombres_en_binario": nombres,
        "referencia_al_catalogo": refcat,
        "veredicto": ver,
        "elapsed_s": round(time.time() - t0, 2),
    }
    destino_json = args.json or os.path.join(args.out, "resultado.json")
    paths.guard_writable(destino_json)
    os.makedirs(os.path.dirname(os.path.abspath(destino_json)), exist_ok=True)
    with open(destino_json, "w", encoding="utf-8") as fh:
        json.dump(resultado, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print()
    print("json: %s" % destino_json)
    print("tiempo: %.2f s" % resultado["elapsed_s"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
