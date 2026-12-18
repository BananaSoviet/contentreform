"""Lote Q · add-on de mapa nuevo declarado en `[[aoc]]`.

El runtime de Recompia sirve el RomFS de un add-on desde
`aoc/<program_id + 0x1000 + indice>/romfs/` cuando `[fs] aoc_dir` apunta a la
carpeta `aoc` (`runtime/src/services/misc_aoc.cpp`, GPL-3.0-or-later; issue
#236, cerrada/completada el 7-nov-2026). El indice 1 es el DLC real
(`...D001`), asi que un mapa nuevo empieza en el indice 2.

Este modulo solo calcula, valida y prepara rutas y bytes: no toca el ini real,
no abre el juego y no escribe fuera de la copia que le pase el llamador.
La evidencia y los limites estan en `informes/paridad-q/INFORME.md`.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass

from .errors import ModError, Report

#: Program id del juego, medido en el NSP y en `game.tsv` (informe del lote Q).
PROGRAM_ID = 0x0400A3A01EE4C000
#: `kAocBaseIdOffset` de `misc_aoc.cpp`.
AOC_BASE_OFFSET = 0x1000
AOC_BASE_ID = PROGRAM_ID + AOC_BASE_OFFSET
#: 1 = DLC real (`...D001`): no se puede declarar.
RESERVED_INDEX = 1
MIN_INDEX = 2
MAX_INDEX = 0xFFF
GRID_RE = re.compile(r"^STGDAT[0-9]{2,4}$")
PLACEHOLDER = "placeholder.txt"
PLACEHOLDER_BYTES = b""

#: Un add-on del kit solo puede vivir en `aoc/<id de 16 hex>/romfs/<nombre>`.
#: El id debe corresponder exactamente al indice declarado.
ID_AOC_RE = re.compile(r"^[0-9A-F]{16}$")


def ruta_aoc_segura(path: object) -> tuple[str, int, str]:
    """Frontera de confianza entre el `.pkmod` y el disco.

    Devuelve `(id, indice, relativo_a_romfs)` solo si la ruta es relativa,
    usa '/' y queda dentro de `aoc/<id>/romfs/` tras comprobar cada tramo.
    Rechaza `..`, raices absolutas, unidades, NUL, separadores mixtos e ids
    incoherentes o fuera de 2..4095. Los symlinks se rechazan al abrir el ZIP
    (`overlay.Origen`) y al escribir (`overlay.install`).
    """
    if not isinstance(path, str) or not path.strip():
        raise ModError("ruta de add-on vacia o no textual: %r" % (path,),
                       code="aoc.path")
    if "\\" in path:
        raise ModError("ruta de add-on con separadores mixtos ('\\'): use '/' en %r"
                       % path, code="aoc.path")
    if path.startswith("/") or ":" in path or "\x00" in path:
        raise ModError("ruta de add-on absoluta, con unidad o con NUL: %r"
                       % path, code="aoc.path")
    partes = path.split("/")
    if len(partes) < 4 or partes[0] != "aoc" or partes[2] != "romfs":
        raise ModError("ruta de add-on fuera de aoc/<id>/romfs/: %r" % path,
                       code="aoc.path")
    ident = partes[1]
    if not ID_AOC_RE.match(ident):
        raise ModError("el id del add-on debe ser 16 hex en mayusculas: %r"
                       % ident, code="aoc.path")
    indice = int(ident[-3:], 16)
    if indice < MIN_INDEX or indice > MAX_INDEX or ident != aoc_id(indice):
        raise ModError("indice de add-on %r fuera de rango o id incoherente en %r"
                       % (ident, path), code="aoc.path")
    relativa = "/".join(partes[3:])
    from .manifest import romfs_path_problem    # evita ciclo de importacion
    malo = romfs_path_problem(relativa)
    if malo is not None:
        raise ModError("ruta de add-on fuera de aoc/<id>/romfs/: %s" % malo,
                       code="aoc.path")
    return ident, indice, relativa


def aoc_id(index: int) -> str:
    """Id de 16 hex en mayusculas para un indice de add-on."""
    return "%016X" % (AOC_BASE_ID + index)


def ruta_romfs(index: int) -> str:
    """Ruta interna, con `/`, de la carpeta romfs de ese add-on."""
    return "aoc/%s/romfs" % aoc_id(index)


def indice_de_ruta(path: str) -> int:
    """Indice de add-on de una ruta validada `aoc/<id>/romfs/...`."""
    return ruta_aoc_segura(path)[1]


def rel_store(path: str) -> str:
    """Ruta del fichero dentro de `<store>/aoc`: quita el prefijo `aoc/`."""
    ident, _indice, relativa = ruta_aoc_segura(path)
    return "%s/romfs/%s" % (ident, relativa)


def rel_addon(path: str) -> str:
    """Ruta dentro de `<store>/aoc/<id>`: deja solo `romfs/<nombre>`."""
    return "romfs/%s" % ruta_aoc_segura(path)[2]


def nombre_rejilla(grid: str) -> str:
    """Nombre de fichero de la rejilla (`STGDATnn`), sin la carpeta del mod."""
    from .manifest import romfs_path_problem    # evita ciclo de importacion
    malo = romfs_path_problem(grid)
    if malo is not None:
        raise ModError("rejilla de add-on no valida: %s" % malo, code="aoc.path")
    return grid.rstrip("/").split("/")[-1]


@dataclass
class AocMap:
    """Un mapa nuevo servido por un add-on."""

    index: int
    name: str
    grid: str
    why: str
    position: int = 0

    @property
    def aoc_id(self) -> str:
        return aoc_id(self.index)

    @property
    def ruta(self) -> str:
        return ruta_romfs(self.index)

    @property
    def rejilla(self) -> str:
        return nombre_rejilla(self.grid)

    def where(self) -> str:
        return "aoc[%d] indice %d (%s)" % (self.position, self.index, self.aoc_id)

    def as_dict(self) -> dict:
        return {"index": self.index, "name": self.name, "grid": self.grid,
                "why": self.why}


@dataclass
class AocFile:
    """Un fichero de la estructura `aoc/<id>/romfs/` que empaqueta el kit."""

    path: str
    size: int
    sha256: str
    file: str = ""                 # ruta dentro del mod; vacia si es generado
    data: bytes | None = None      # bytes generados (el placeholder de 0 B)

    def as_dict(self) -> dict:
        out = {"path": self.path, "size": self.size, "sha256": self.sha256}
        if self.file:
            out["file"] = self.file
        if self.data is not None:
            out["generado"] = True
        return out


# --------------------------------------------------------------------------
# Parseo
# --------------------------------------------------------------------------

def parse_aoc(doc: dict, rep: Report) -> list[AocMap]:
    """Lee `[[aoc]]` del manifiesto, con los errores en el `Report`."""
    from .manifest import romfs_path_problem    # evita ciclo de importacion

    raws = doc.get("aoc", [])
    if not isinstance(raws, list):
        rep.error("schema.aoc", "'aoc' debe ser una lista")
        return []
    salida: list[AocMap] = []
    vistos: dict[int, int] = {}
    for i, raw in enumerate(raws):
        where = "aoc[%d]" % i
        if not isinstance(raw, dict):
            rep.error("schema.aoc", "debe ser un objeto", where)
            continue
        index = raw.get("index")
        if isinstance(index, bool) or not isinstance(index, int) or index < 0:
            rep.error("schema.aoc.index", "'index' de aoc debe ser entero >= 0, es %r"
                      % (index,), where)
            index = None
        elif index < MIN_INDEX:
            rep.error("schema.aoc.index",
                      "aoc: indice %d reservado: 1 es el DLC real (%s) y 0 la base; "
                      "un mapa nuevo empieza en %d"
                      % (index, aoc_id(RESERVED_INDEX), MIN_INDEX), where)
            index = None
        elif index > MAX_INDEX:
            rep.error("schema.aoc.index",
                      "aoc: indice %d fuera de rango (2..%d)" % (index, MAX_INDEX), where)
            index = None
        if index is not None:
            if index in vistos:
                rep.error("schema.aoc.index",
                          "indice %d repetido en aoc[%d] y aoc[%d]: dos mapas no pueden "
                          "servir el mismo add-on (%s)"
                          % (index, vistos[index], i, aoc_id(index)), where)
                index = None
            else:
                vistos[index] = i
        name = raw.get("name")
        if not isinstance(name, str) or not name.strip():
            rep.error("schema.aoc.name", "'name' debe ser una cadena no vacia", where)
            name = ""
        grid = raw.get("grid")
        malo = romfs_path_problem(grid)
        if malo is None and isinstance(grid, str) and not GRID_RE.match(nombre_rejilla(grid)):
            malo = ("la rejilla debe llamarse STGDATnn (mayusculas y 2-4 digitos), "
                    "es %r" % grid)
        if malo is not None:
            rep.error("schema.aoc.grid", "grid: %s" % malo, where)
            grid = ""
        why = raw.get("why", "")
        if not isinstance(why, str) or not why.strip():
            rep.error("schema.why", "'why' es obligatorio en `[[aoc]]`", where)
            why = ""
        if index is None or not name or not grid or not why:
            continue
        salida.append(AocMap(index=index, name=name, grid=grid, why=why,
                             position=i))
    return salida


# --------------------------------------------------------------------------
# Preparacion de ficheros (sin escribir disco)
# --------------------------------------------------------------------------

def preparar_archivos(maps: list[AocMap], medir) -> list[AocFile]:
    """Ficheros que deben viajar en el paquete y en el almacen.

    `medir(ruta_relativa_del_mod) -> (size, sha256)`. El placeholder se genera
    aqui, con 0 bytes, igual al de los cuatro bancos medidos.
    """
    salida: list[AocFile] = []
    for mapa in sorted(maps, key=lambda m: (m.index, m.grid)):
        size, sha = medir(mapa.grid)
        salida.append(AocFile(path="%s/%s" % (mapa.ruta, mapa.rejilla),
                              size=int(size), sha256=sha, file=mapa.grid))
        salida.append(AocFile(path="%s/%s" % (mapa.ruta, PLACEHOLDER),
                              size=0,
                              sha256=hashlib.sha256(PLACEHOLDER_BYTES).hexdigest(),
                              data=PLACEHOLDER_BYTES))
    return salida


def enriquecer(doc: dict, maps: list[AocMap], files: list[AocFile], *,
               para_paquete: bool = False) -> None:
    """Sustituye `doc['aoc']` por la declaracion + hashes calculados.

    El mismo documento va al `mod.toml` del paquete: `pack` anota los hashes y
    `install` los comprueba contra los bytes que realmente copia.
    """
    por_indice: dict[int, list[AocFile]] = {}
    for fichero in files:
        indice = indice_de_ruta(fichero.path)
        por_indice.setdefault(indice, []).append(fichero)
    enriquecidos = []
    for mapa in maps:
        item = mapa.as_dict()
        item["aoc_id"] = mapa.aoc_id
        ficheros = []
        for fichero in por_indice.get(mapa.index, []):
            dato = fichero.as_dict()
            if para_paquete and fichero.data is None:
                # Dentro del .pkmod la rejilla ya está en su ruta final: la
                # carpeta del autor (`grid`) no viaja.
                dato["file"] = fichero.path
            ficheros.append(dato)
        item["files"] = ficheros
        enriquecidos.append(item)
    doc["aoc"] = enriquecidos


def archivos_del_paquete(doc: dict, medir) -> list[AocFile] | None:
    """Reconstruye los ficheros aoc de un `.pkmod` desde su manifiesto anotado.

    `medir(rel) -> (size, sha)` solo lee del paquete. Devuelve `None` si el
    manifiesto no trae la anotación (mod en carpeta sin `pack`).
    """
    crudos = doc.get("aoc", [])
    if not isinstance(crudos, list) or not crudos:
        return None
    salida: list[AocFile] = []
    for raw in crudos:
        if not isinstance(raw, dict) or not isinstance(raw.get("files"), list) \
                or not raw["files"]:
            return None
        for item in raw["files"]:
            if not isinstance(item, dict) or not all(
                    clave in item for clave in ("path", "size", "sha256")):
                return None
            # Frontera de confianza: el manifiesto viene del .pkmod, no del autor.
            ident, indice, _relativa = ruta_aoc_segura(item["path"])
            declarado = raw.get("index", raw.get("aoc_id"))
            if isinstance(declarado, int) and not isinstance(declarado, bool):
                if declarado != indice:
                    raise ModError("el fichero %r dice ser del indice %d, pero el "
                                   "add-on declara %d" % (item["path"], indice,
                                                          declarado), code="aoc.path")
            elif isinstance(declarado, str) and declarado != ident:
                raise ModError("el fichero %r dice ser del add-on %s, pero el "
                               "add-on declara %s" % (item["path"], ident,
                                                      declarado), code="aoc.path")
            if item.get("generado"):
                salida.append(AocFile(path=item["path"], size=0,
                                      sha256=hashlib.sha256(PLACEHOLDER_BYTES).hexdigest(),
                                      data=PLACEHOLDER_BYTES))
                continue
            rel = item.get("file") or item["path"]
            from .manifest import romfs_path_problem    # evita ciclo de importacion
            malo = romfs_path_problem(rel)
            if malo is not None:
                raise ModError("origen del add-on fuera del paquete: %s" % malo,
                               code="aoc.path")
            try:
                size, sha = medir(rel)
            except (OSError, ModError):
                return None
            if size != item["size"] or sha != item["sha256"]:
                raise ModError("el fichero %r del paquete no coincide con lo anotado "
                               "en el manifiesto (sha256 %s… != %s…)"
                               % (rel, sha[:12], item["sha256"][:12]),
                               code="aoc.sha256")
            salida.append(AocFile(path=item["path"], size=size, sha256=sha, file=rel))
    return salida


def indices_declarados(doc: dict) -> set[int]:
    """Indices de add-on de un registro ya instalado (entrada de `installed.json`)."""
    salida: set[int] = set()
    raws = doc.get("aoc", []) or []
    if not isinstance(raws, list):
        return salida
    for raw in raws:
        if isinstance(raw, dict) and isinstance(raw.get("index"), int) \
                and not isinstance(raw.get("index"), bool):
            salida.add(raw["index"])
    return salida


# --------------------------------------------------------------------------
# Helper del ini: solo sobre copia
# --------------------------------------------------------------------------

def escribir_ini_copia(ini_origen: str, ini_copia: str | None, aoc_dir: str) -> dict:
    """Copia `ini_origen` a `ini_copia` con `[fs] aoc_dir=<aoc_dir>`.

    El original se abre solo para leer. La copia es obligatoria y se rechaza
    si apunta al mismo fichero (tambien por symlink o por `..`). Deja intactas
    las demas secciones y el estilo de salto de linea del original.
    """
    if not ini_copia:
        raise ModError("el ini real nunca se toca: para escribir aoc_dir hay que "
                       "pasar --copia <fichero>", code="aoc.ini")
    origen = os.path.abspath(os.path.expanduser(ini_origen))
    copia = os.path.abspath(os.path.expanduser(ini_copia))
    if os.path.realpath(origen) == os.path.realpath(copia):
        raise ModError("la copia del ini debe ser otro fichero: se ha dado %s"
                       % copia, code="aoc.ini", where=origen)
    if not isinstance(aoc_dir, str) or not aoc_dir.strip():
        raise ModError("'aoc_dir' no puede estar vacio", code="aoc.ini", where=origen)
    try:
        with open(origen, "rb") as fh:
            crudo = fh.read()
    except OSError as exc:
        raise ModError("no se pudo leer el ini %s: %s" % (origen, exc),
                       code="io", where=origen) from None
    texto = crudo.decode("utf-8")
    salto = "\r\n" if "\r\n" in texto else "\n"
    lineas = texto.splitlines()
    clave = re.compile(r"^\s*aoc_dir\s*(?:=|$)")
    dentro_fs = False
    puesto = False
    salida: list[str] = []
    for linea in lineas:
        desnuda = linea.strip()
        if desnuda.startswith("[") and desnuda.endswith("]"):
            if dentro_fs and not puesto:
                salida.append("aoc_dir = %s" % aoc_dir)
                puesto = True
            dentro_fs = desnuda.lower() == "[fs]"
        if dentro_fs and clave.match(linea):
            salida.append("aoc_dir = %s" % aoc_dir)
            puesto = True
            continue
        salida.append(linea)
    if dentro_fs and not puesto:
        salida.append("aoc_dir = %s" % aoc_dir)
        puesto = True
    if not puesto:
        salida.extend(["", "[fs]", "aoc_dir = %s" % aoc_dir])
    os.makedirs(os.path.dirname(copia) or ".", exist_ok=True)
    with open(copia, "wb") as fh:
        fh.write((salto.join(salida) + salto).encode("utf-8"))
    return {
        "origen": origen,
        "copia": copia,
        "aoc_dir": aoc_dir,
        "sha256_origen": hashlib.sha256(crudo).hexdigest(),
        "sha256_copia": hashlib.sha256(open(copia, "rb").read()).hexdigest(),
    }
