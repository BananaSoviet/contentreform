"""`Load` declarativo: paridad con Content Patcher 2.9.0 (lote M).

Fuente oficial: ``CP-fuentes/action-load.md`` (copia en
``informes/paridad-m/fuentes/action-load.md``, sha256 7643630f…). Un `Load`
sustituye **toda** una entrada del contenedor. `Target` nombra la entrada por
índice medido (``#983``, ``983``), nunca por una ruta de máquina; `FromFile` es
siempre relativo al paquete.

La resolución de prioridades sigue literalmente la fuente: `Low`/`Medium`/`High`
con base −1000/0/1000 y offsets (`High + 2`, `Medium - 10`); gana la mayor;
empate = el primero por orden de carga y de parche; `Exclusive` es todo-o-nada y
por defecto. `TargetLocale` solo se resuelve sobre las familias de texto con
idioma medido en ``pokopia/tables/registry.py``; un código sin anclaje se
rechaza con error, no se inventa.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .. import tables
from . import include
from .errors import ModError
from .when import parse_when

#: Valores de la fuente oficial (`action-load.md`, "Advanced fields").
LEVELS = {"Low": -1000, "Medium": 0, "High": 1000}
DEFAULT_LEVEL = "Exclusive"
_PRIORITY_RE = re.compile(
    r"^(low|medium|high|exclusive)(?:\s*([+-])\s*(\d{1,6}))?$", re.IGNORECASE)
_TARGET_RE = re.compile(r"^\d+$")


@dataclass
class Load:
    """Un bloque ``[[load]]`` ya validado en forma, antes de resolverlo."""

    index: int
    target: int
    from_file: str
    priority_level: str
    priority_score: int
    priority_raw: str
    when: dict = field(default_factory=dict)
    log_name: str = ""
    update: tuple[str, ...] = ()
    local_tokens: dict[str, str] = field(default_factory=dict)
    target_locale: str | None = None
    invalida: bool = False

    def where(self) -> str:
        return "load[%d] %s" % (self.index, self.log_name or self.from_file)

    def as_dict(self) -> dict:
        return {
            "Target": "#%d" % self.target, "FromFile": self.from_file,
            "When": dict(self.when), "LogName": self.log_name,
            "Update": list(self.update), "LocalTokens": dict(self.local_tokens),
            "Priority": self.priority_raw,
            "TargetLocale": self.target_locale,
        }


@dataclass
class LoadResolution:
    """Ganador de una entrada, con la traza de la resolución."""

    target: int
    locale: str
    winner: Load | None
    candidates: tuple[Load, ...]
    rule: str                       # priority | exclusive | error
    error: str = ""


def prioridad_numerica(raw, *, rep=None, where="load") -> tuple[str, int]:
    """``(nivel, score)`` de un `Priority` de CP; error documentado si no vale."""
    if raw is None:
        return (DEFAULT_LEVEL, 0)
    if not isinstance(raw, str) or not raw.strip():
        if rep is not None:
            rep.error("load.priority", "Priority debe ser Low/Medium/High/Exclusive "
                      "con offset opcional", where)
        return (DEFAULT_LEVEL, 0)
    match = _PRIORITY_RE.match(raw.strip())
    if not match:
        if rep is not None:
            rep.error("load.priority", "Priority %r no es Low/Medium/High/Exclusive "
                      "con offset opcional" % raw, where)
        return (DEFAULT_LEVEL, 0)
    nombre, signo, offset = match.groups()
    nivel = next((n for n in (*LEVELS, DEFAULT_LEVEL)
                  if n.casefold() == nombre.casefold()), DEFAULT_LEVEL)
    if offset is not None and nivel == DEFAULT_LEVEL:
        if rep is not None:
            rep.error("load.priority.offset",
                      "Exclusive no admite offset en la fuente oficial: %r" % raw, where)
        return (nivel, 0)
    score = 0 if nivel == DEFAULT_LEVEL else LEVELS[nivel]
    if offset is not None:
        score += int(offset) if signo == "+" else -int(offset)
    return (nivel, score)


def _target(raw, rep, where: str) -> int | None:
    """Índice de entrada del contenedor, o `None` con error de esquema."""
    if isinstance(raw, bool):
        rep.error("load.target", "Target debe ser un índice de entrada (#983), no booleano",
                  where)
        return None
    if isinstance(raw, int):
        if raw < 0:
            rep.error("load.target", "Target=%d: el índice no puede ser negativo" % raw,
                      where)
            return None
        return raw
    if isinstance(raw, str):
        texto = raw.strip()
        if texto.startswith("#"):
            texto = texto[1:]
        if _TARGET_RE.match(texto):
            return int(texto)
        rep.error("load.target", "Target=%r no nombra un asset del contenedor: "
                  "useye el índice medido (p. ej. #983), nunca una ruta" % raw, where)
        return None
    rep.error("load.target", "Target debe ser un índice de entrada (#983), es %s"
              % type(raw).__name__, where)
    return None


def parse_loads(doc: dict, rep) -> list[Load]:
    """``[[load]]`` -> objetos `Load`; los errores de forma van a `rep`."""
    raw_list = doc.get("load", [])
    if raw_list is None:
        return []
    if not isinstance(raw_list, list):
        rep.error("schema.load", "'load' debe ser una lista de bloques")
        return []
    salida: list[Load] = []
    for i, raw in enumerate(raw_list):
        where = "load[%d]" % i
        errores_antes = len(rep.errors)
        if not isinstance(raw, dict):
            rep.error("schema.load", "debe ser un objeto", where)
            continue
        when = include._when(raw.get("When", raw.get("when")), where)
        tokens = include._local_tokens(
            raw.get("LocalTokens", raw.get("local_tokens")), {}, where)
        update = include._update(raw.get("Update", raw.get("update")), where)
        nombre = raw.get("LogName", raw.get("log_name"))
        if nombre is not None and not isinstance(nombre, str):
            rep.error("schema.log_name", "LogName debe ser una cadena", where)
            nombre = ""
        # CP admite tokens en Target y FromFile; aqui se resuelven los locales
        # del propio parche antes de comprobar que no son rutas de maquina.
        objetivo = raw.get("Target", raw.get("target"))
        fichero = raw.get("FromFile", raw.get("from_file"))
        if isinstance(objetivo, str):
            objetivo = include.sustituir(objetivo, tokens, where)
        if isinstance(fichero, str):
            fichero = include.sustituir(fichero, tokens, where)
        target = _target(objetivo, rep, where)
        problema = include.ruta_problema(fichero)
        if problema is not None:
            rep.error("load.from_file", problema, where)
        nivel, score = prioridad_numerica(raw.get("Priority", raw.get("priority")),
                                          rep=rep, where=where)
        locale = raw.get("TargetLocale", raw.get("target_locale"))
        if locale is not None and not isinstance(locale, str):
            rep.error("load.locale", "TargetLocale debe ser una cadena", where)
            locale = None
        if target is None or problema is not None:
            continue
        salida.append(Load(
            index=i, target=target, from_file=str(fichero),
            priority_level=nivel, priority_score=score,
            priority_raw=str(raw.get("Priority", raw.get("priority")) or nivel),
            when=when or {}, log_name=nombre or "", update=tuple(update),
            local_tokens=tokens, target_locale=locale,
            invalida=len(rep.errors) > errores_antes))
    return salida


def validar_loads(loads: list[Load], rep, nombres: set[str]) -> None:
    """Resuelve los `When` de los bloques `[[load]]` contra los tokens del mod."""
    for load in loads:
        if load.when:
            load.when = parse_when(load.when, rep, load.where(), nombres)
        # El anclaje de idioma se comprueba aqui, con la geometria verificada,
        # para que un `TargetLocale` sin medida sea error de manifiesto y no
        # una decision callada en tiempo de aplicacion.
        try:
            expansiones_locale(load)
        except ModError as exc:
            rep.error(exc.code, str(exc), load.where())
            load.invalida = True


def _familia(indice: int) -> tuple[tuple[int, object], ...]:
    """Corrida contigua de tablas de texto de la misma geometría verificada.

    Si la tabla declara idioma y las nueve tablas del bloque ordenado de
    NAMES_LANGS comparten geometría (nombres, descripciones y los bloques de
    9 del censo 3.0.0 con idioma declarado), la familia es ese bloque de 9 y
    no la corrida entera: dos bloques seguidos con el mismo `count` comparten
    `pool_start` y no son variantes del mismo texto.
    """
    spec = tables.get(indice)
    if spec is None or spec.kind not in ("text", "textpool"):
        return ()

    def mismo(other) -> bool:
        return (other is not None and other.kind == spec.kind
                and other.pool_start == spec.pool_start
                and other.count == spec.count and other.version == spec.version)

    idioma = _lenguaje(spec)
    if idioma in tables.NAMES_LANGS:
        inicio = indice - tables.NAMES_LANGS.index(idioma)
        bloque = []
        for k, codigo in enumerate(tables.NAMES_LANGS):
            otro = tables.get(inicio + k)
            if not mismo(otro) or _lenguaje(otro) != codigo:
                break
            bloque.append((inicio + k, otro))
        if len(bloque) == len(tables.NAMES_LANGS):
            return tuple(bloque)
    # Sin bloque ordenado demostrado: corrida contigua, sin mezclar tablas con
    # idioma declarado y tablas sin idioma (un bloque sin evidencia no hereda
    # los códigos del vecino).
    lo = indice
    while (tables.get(lo - 1) and mismo(tables.get(lo - 1))
           and _lenguaje(tables.get(lo - 1)) == idioma):
        lo -= 1
    hi = indice
    while (tables.get(hi + 1) and mismo(tables.get(hi + 1))
           and _lenguaje(tables.get(hi + 1)) == idioma):
        hi += 1
    return tuple((i, tables.get(i)) for i in range(lo, hi + 1)
                 if tables.get(i) is not None)


def _lenguaje(spec) -> str:
    return getattr(spec, "language", "") or ""


def expansiones_locale(load: Load) -> tuple[tuple[int, str], ...]:
    """Entradas finales `(índice, locale)` de una carga.

    Con `TargetLocale` ausente CP aplica a **todas** las variantes; con `""` solo
    a la variante base (que no existe en las familias medidas); con un código
    medido, a esa variante. Lo que no tiene anclaje medido se rechaza.
    """
    familia = _familia(load.target)
    locale = load.target_locale
    if locale is None:
        if len(familia) > 1:
            return tuple((i, _lenguaje(spec)) for i, spec in familia)
        return ((load.target, ""),)
    if not locale:
        if any(_lenguaje(spec) for _, spec in familia):
            raise ModError(
                "TargetLocale=\"\" pide la variante base de #%d, pero las %d "
                "tablas localizadas medidas (%s) no tienen una base sin idioma"
                % (load.target, len(familia),
                   ", ".join("#%d" % i for i, _ in familia)),
                code="load.locale.base", where=load.where())
        return ((load.target, ""),)
    codigos = {_lenguaje(spec): i for i, spec in familia if _lenguaje(spec)}
    if locale.casefold() not in {c.casefold() for c in codigos}:
        raise ModError("TargetLocale=%r no tiene anclaje medido: códigos medidos "
                      "en esta familia son %s (CP-fuentes/action-load.md)"
                      % (locale, sorted(codigos)), code="load.locale",
                      where=load.where())
    elegido = next(i for i, spec in familia
                   if _lenguaje(spec).casefold() == locale.casefold())
    propia = tables.get(load.target)
    if propia is not None and getattr(propia, "kind", "") in ("text", "textpool") \
            and _lenguaje(propia) \
            and _lenguaje(propia).casefold() != locale.casefold():
        raise ModError("Target=#%d está en %s, no en %r: TargetLocale no puede "
                      "contradecir la geometría medida"
                      % (load.target, _lenguaje(propia), locale),
                      code="load.locale.match", where=load.where())
    return ((elegido, _lenguaje(tables.get(elegido))),)


def resolve_loads(loads: list[Load], *, activos: set[str] | None = None,
                  rep=None) -> list[LoadResolution]:
    """Aplica la precedencia de CP por entrada, devolviendo la traza completa."""
    grupos: dict[int, list[tuple[int, Load, str]]] = {}
    for orden, load in enumerate(loads):
        if load.invalida or (activos is not None and load.where() not in activos):
            continue
        try:
            exp = expansiones_locale(load)
        except ModError as exc:
            if rep is not None:
                rep.error(exc.code, str(exc), load.where())
            continue
        for indice, locale in exp:
            grupos.setdefault(indice, []).append((orden, load, locale))
    salida: list[LoadResolution] = []
    for objetivo in sorted(grupos):
        candidatos = grupos[objetivo]
        carga = [(orden, load) for orden, load, _ in candidatos]
        exclusivas = [load for _, load in carga if load.priority_level == DEFAULT_LEVEL]
        locale = candidatos[0][2]
        if len(exclusivas) > 1:
            mensaje = ("#%d: %d cargas Exclusive (%s) sobre la misma entrada; "
                       "con Exclusive es todo-o-nada: no se aplica ninguna y "
                       "el error se documenta (CP-fuentes/action-load.md)"
                       % (objetivo, len(exclusivas),
                          ", ".join(x.where() for x in exclusivas)))
            if rep is None:
                raise ModError(mensaje, code="load.exclusive", where="#%d" % objetivo)
            rep.error("load.exclusive", mensaje, "#%d" % objetivo)
            salida.append(LoadResolution(objetivo, locale, None,
                                         tuple(x for _, x in carga), "error", mensaje))
            continue
        if exclusivas:
            ganador, rule = exclusivas[0], "exclusive"
        else:
            # Orden de carga y, dentro de un mod, orden del bloque en el manifiesto.
            # `max` con clave (score, -orden) elige la mayor y, en empate, la
            # primera de la lista (load order + patch order de la fuente).
            ganador = max(carga, key=lambda item: (item[1].priority_score, -item[0]))[1]
            rule = "priority"
        salida.append(LoadResolution(objetivo, locale, ganador,
                                     tuple(x for _, x in carga), rule))
    return salida
