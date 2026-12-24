"""Localiza el dump de Pokopia a partir de lo que el usuario señala.

El usuario normal señala **la carpeta donde instaló Recompia** (p. ej.
`.../Recompia-0.25.5`), no la ruta interna del dump
(`nup_dump/base/romfs`). Este módulo acepta cualquiera de estas entradas:

  * la carpeta de instalación de Recompia (la que contiene `nup_dump/`);
  * `nup_dump`;
  * `nup_dump/base` (o cualquier `.../base`);
  * la carpeta `romfs` del dump (la que tiene `LD_C0_R.BIN` y `LI_C0_R.IDX`);
  * el propio fichero `LD_C0_R.BIN` / `LI_C0_R.IDX`;
  * una carpeta que contiene instalaciones (p. ej. `C:/Games/switch2`), o una
    subcarpeta de una instalación: se busca alrededor con profundidad acotada.

Se admiten las dos bases conocidas (2.0.1a y 3.0.0). Si lo señalado es un dump
de una de ellas se usa ese; si alrededor hay varias se listan todas en
`Resultado.notas` y se prefiere 3.0.0 (la base en la que está medido construir
mods). Si no hay ninguna de las dos, se lanza un error con un mensaje que dice
qué carpeta buscar.

Solo hace `stat`/`listdir`: no abre el contenedor ni escribe nada.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Callable

from pokopia import bases

FICHEROS = ("LD_C0_R.BIN", "LI_C0_R.IDX")
#: Bases reconocidas (claves de `tools.mixtapes.inventario.GEOMETRIA`).
BASES = ("2.0.1a", "3.0.0")
#: Base preferida cuando hay varias alrededor.
BASE_PREFERIDA = "3.0.0"

#: Nombres de carpeta dentro de una instalación que no se recorren al buscar
#: alrededor (no contienen dumps y sí muchos ficheros).
_DIRS_IGNORADOS = frozenset({
    ".git", ".svn", ".hg", "node_modules", "__pycache__", ".venv", "venv",
    "mods", "assets", "build", "fonts", "licenses", "modtopia", "shader_cache",
    "saves", "coop-saves", "coop-saves-backups", "movie_asset", "motor_asset_re",
    "entitlements", "save", "config", "cache", "informes", "tests", "emulador",
    "nativo", "coop-1pc",
})

MAX_PROFUNDIDAD = 6


class DumpError(LookupError):
    """No se puede usar lo señalado como dump de Pokopia 2.0.1 o 3.0.0."""


class DumpNoEncontrado(DumpError):
    """No hay ningún dump de Pokopia bajo la ruta señalada."""

    def __init__(self, ruta: str):
        self.ruta = ruta
        super().__init__(
            "En %s no hay dump de Pokopia; ¿es la carpeta de instalación de "
            "Recompia? Busca una que contenga nup_dump/base/romfs" % ruta)


class DumpBaseNoCompatible(DumpError):
    """Hay dump(s), pero de versiones que esta herramienta no reconoce."""


@dataclass
class Candidato:
    romfs: str
    base: str | None
    origen: str          # "elegida" (dentro de lo señalado) | "alrededor"
    profundidad: int = 0

    @property
    def soportada(self) -> bool:
        return self.base in BASES

    @property
    def activa(self) -> bool:
        """Compatibilidad: True si la base se puede usar."""
        return self.soportada

    @property
    def es_conocida(self) -> bool:
        return self.base is not None

    def etiqueta(self) -> str:
        nombre = self.base or "versión desconocida"
        mio = "" if self.soportada else " (versión no admitida)"
        return "Pokopia %s en %s%s" % (nombre, bonita(self.romfs), mio)


@dataclass
class Resultado:
    ruta_pedida: str
    romfs: str | None
    base: str | None
    candidatos: list[Candidato] = field(default_factory=list)
    notas: list[str] = field(default_factory=list)
    error: str = ""


def bonita(ruta: str) -> str:
    """Ruta absoluta con barras normales, para mostrar al usuario."""
    return os.path.abspath(ruta).replace("\\", "/")


def es_romfs(ruta: str) -> bool:
    """True si `ruta` es una carpeta con `LD_C0_R.BIN` y `LI_C0_R.IDX`."""
    if not ruta or not os.path.isdir(ruta):
        return False
    return all(os.path.isfile(os.path.join(ruta, f)) for f in FICHEROS)


def _base_de(romfs: str, detectar: Callable[[str], object]) -> str | None:
    spec = detectar(romfs)
    if spec is None:
        return None
    return getattr(spec, "name", None) or str(spec)


def _romfs_en(ruta: str, detectar) -> list[Candidato]:
    """Candidatos directos a partir de la carpeta señalada (sin recorrer)."""
    out: list[Candidato] = []
    vistos: set[str] = set()

    def anadir(romfs: str, origen: str = "elegida", prof: int = 0):
        clave = os.path.normcase(os.path.abspath(romfs))
        if clave in vistos or not es_romfs(romfs):
            return
        vistos.add(clave)
        out.append(Candidato(os.path.abspath(romfs), _base_de(romfs, detectar),
                             origen, prof))

    if es_romfs(ruta):
        anadir(ruta)
        return out

    # nup_dump/base (o cualquier .../base) -> ruta/romfs
    anadir(os.path.join(ruta, "romfs"))
    # instalación de Recompia -> ruta/nup_dump/base/romfs
    nd = os.path.join(ruta, "nup_dump")
    if os.path.isdir(nd):
        for c in _romfs_de_nup_dump(nd, detectar, origen="elegida", prof=1):
            anadir(c.romfs)
    # la propia ruta es un nup_dump
    if os.path.basename(os.path.normpath(ruta)).lower() == "nup_dump":
        for c in _romfs_de_nup_dump(ruta, detectar, origen="elegida", prof=0):
            anadir(c.romfs)
    return out


def _romfs_de_nup_dump(nup_dump: str, detectar, *, origen: str,
                       prof: int) -> list[Candidato]:
    """Todas las bases (romfs) que haya dentro de una carpeta nup_dump."""
    out: list[Candidato] = []
    vistos: set[str] = set()

    def anadir(romfs: str, prof2: int = 0):
        clave = os.path.normcase(os.path.abspath(romfs))
        if clave in vistos or not es_romfs(romfs):
            return
        vistos.add(clave)
        out.append(Candidato(os.path.abspath(romfs), _base_de(romfs, detectar),
                             origen, prof + prof2))

    try:
        hijos = sorted(os.listdir(nup_dump))
    except OSError:
        return out
    for nombre in hijos:
        p = os.path.join(nup_dump, nombre)
        if not os.path.isdir(p) or nombre.startswith("."):
            continue
        if nombre.lower() == "romfs":
            anadir(p, 0)
            continue
        cand = os.path.join(p, "romfs")
        if es_romfs(cand):
            anadir(cand, 1)
            continue
        # nup_dump/updates/<id>/romfs (dumps con actualización)
        try:
            nietos = sorted(os.listdir(p))
        except OSError:
            continue
        for g in nietos:
            cand2 = os.path.join(p, g, "romfs")
            if os.path.isdir(g) and es_romfs(cand2):
                anadir(cand2, 2)
    return out


def _alrededor(ruta: str, detectar) -> list[Candidato]:
    """Busca dumps en la misma carpeta, una subcarpeta de la instalación o
    recorriendo `ruta` con profundidad acotada."""
    out: list[Candidato] = []
    vistos: set[str] = set()

    def anadir(romfs: str, prof: int = 0, origen: str = "alrededor"):
        clave = os.path.normcase(os.path.abspath(romfs))
        if clave in vistos or not es_romfs(romfs):
            return
        vistos.add(clave)
        out.append(Candidato(os.path.abspath(romfs), _base_de(romfs, detectar),
                             origen, prof))

    # 1) Si señaló una subcarpeta de una instalación, mira sus ancestros
    #    cercanos (no sube más allá de 3 niveles).
    p = os.path.abspath(ruta)
    for salto in range(1, 4):
        padre = os.path.dirname(p)
        if not padre or padre == p:
            break
        p = padre
        for c in _romfs_de_nup_dump(os.path.join(p, "nup_dump"), detectar,
                                    origen="alrededor", prof=-salto):
            anadir(c.romfs, -salto)
        anadir(os.path.join(p, "romfs"), -salto)

    # 2) Recorrido acotado bajo `ruta` (misma carpeta y alrededor).
    raiz = os.path.abspath(ruta)
    base_depth = raiz.rstrip("\\/").count(os.sep)
    for dirpath, dirnames, _ in os.walk(raiz):
        depth = os.path.abspath(dirpath).rstrip("\\/").count(os.sep) - base_depth
        if depth >= MAX_PROFUNDIDAD:
            dirnames[:] = []
            continue
        dirnames[:] = [d for d in sorted(dirnames)
                       if not d.startswith(".")
                       and d.lower() not in _DIRS_IGNORADOS]
        nombre = os.path.basename(dirpath).lower()
        if nombre == "nup_dump":
            for c in _romfs_de_nup_dump(dirpath, detectar,
                                        origen="alrededor", prof=depth):
                anadir(c.romfs, depth)
            dirnames[:] = []
        elif nombre == "romfs":
            anadir(dirpath, depth)
            dirnames[:] = []
    return out


def _clave(c: Candidato) -> tuple:
    # 1. lo señalado directamente manda sobre lo encontrado alrededor;
    # 2. menor profundidad (más cerca de lo señalado);
    # 3. la base preferida (3.0.0) antes que la otra;
    # 4. ruta alfabética (determinista).
    return (0 if c.origen == "elegida" else 1, max(c.profundidad, 0),
            0 if c.base == BASE_PREFERIDA else 1, os.path.normcase(c.romfs))


def _notas(resultado: Resultado, elegido: Candidato) -> list[str]:
    v = "2.0.1" if elegido.base == "2.0.1a" else (elegido.base or "?")
    notas = ["Pokopia %s detectado en %s" % (v, bonita(elegido.romfs))]
    otros = [c for c in resultado.candidatos
             if os.path.normcase(c.romfs) != os.path.normcase(elegido.romfs)]
    if otros:
        notas.append("otras versiones encontradas:")
        for c in sorted(otros, key=lambda x: (x.base or "~", x.romfs)):
            notas.append("  · " + c.etiqueta())
        notas.append("se usa Pokopia %s" % v)
    return notas


def recompia_de(romfs: str) -> str | None:
    """Carpeta de instalación de Recompia a la que pertenece `romfs`, si está
    dentro de una (`<Recompia>/nup_dump/...`). Si no, None."""
    p = os.path.abspath(romfs)
    for _ in range(5):
        padre, nombre = os.path.split(p)
        if not nombre:
            return None
        if nombre.lower() == "nup_dump" and padre:
            return padre
        if padre == p:
            return None
        p = padre
    return None


def resolver(ruta: str,
             detectar: Callable[[str], object] | None = None) -> Resultado:
    """Localiza el dump de Pokopia (2.0.1a o 3.0.0) dentro de `ruta` (o alrededor).

    Devuelve `Resultado` con `romfs` elegido, la base y las notas para el
    usuario. Lanza `DumpNoEncontrado` si no hay ningún dump y
    `DumpBaseNoCompatible` si los que hay son de versiones no reconocidas.
    """
    detectar = detectar or bases.detect_romfs
    pedida_txt = (ruta or "").strip().strip('"')
    pedida = bonita(pedida_txt) if pedida_txt else ""
    res = Resultado(ruta_pedida=pedida, romfs=None, base=None)

    if not pedida_txt or not os.path.exists(pedida_txt):
        raise DumpNoEncontrado(pedida or pedida_txt)

    candidatos: list[Candidato] = []
    vistos: set[str] = set()

    def sumar(cs):
        for c in cs:
            clave = os.path.normcase(c.romfs)
            if clave in vistos:
                continue
            vistos.add(clave)
            candidatos.append(c)

    if os.path.isfile(pedida_txt):
        # Señaló un fichero del dump: usa su carpeta.
        cand = os.path.dirname(os.path.abspath(pedida_txt))
        sumar(_romfs_en(cand, detectar))
    else:
        sumar(_romfs_en(pedida_txt, detectar))
        directos = list(candidatos)
        # Si dentro de lo señalado ya hay dump, se busca igualmente alrededor
        # (barato y acotado) para poder listar otras bases (2.0.1a junto a
        # 3.0.0), salvo cuando lo señalado es el propio romfs: nunca se
        # recorre el interior de un romfs, que es enorme.
        es_romfs_pedido = (es_romfs(pedida_txt)
                           or os.path.basename(os.path.normpath(pedida_txt)).lower() == "romfs")
        if not directos or not es_romfs_pedido:
            sumar(_alrededor(pedida_txt, detectar))

    res.candidatos = candidatos
    if not candidatos:
        raise DumpNoEncontrado(pedida)

    activos = [c for c in candidatos if c.soportada]
    if not activos:
        res.notas = ["versiones encontradas (%d):" % len(candidatos)]
        for c in sorted(candidatos, key=lambda x: (x.base or "~", x.romfs)):
            res.notas.append("  · " + c.etiqueta())
        lista = ", ".join(sorted({c.base or "desconocida" for c in candidatos}))
        raise DumpBaseNoCompatible(
            "En %s hay un dump de Pokopia pero esta herramienta no reconoce su "
            "versión (encontrado: %s); se admiten 2.0.1 y 3.0.0. Elige la "
            "carpeta donde instalaste Recompia o la que contiene "
            "nup_dump/base/romfs" % (pedida, lista))

    elegido = sorted(activos, key=_clave)[0]
    res.romfs = elegido.romfs
    res.base = elegido.base
    res.notas = _notas(res, elegido)
    return res


def romfs_o_error(ruta: str,
                  detectar: Callable[[str], object] | None = None) -> str:
    """Azúcar para quien solo necesita la ruta del romfs."""
    res = resolver(ruta, detectar)
    if not res.romfs:
        raise DumpNoEncontrado(res.ruta_pedida)
    return res.romfs
