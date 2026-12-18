"""Lote G · `[[include]]`: parches declarados en otro fichero del pack.

Implementa los campos de `action-include.md` de Content Patcher 2.9.0
(`FromFile`, `When`, `LogName`, `Update`, `LocalTokens`) sobre el formato del
kit: el manifiesto `mod.toml` declara `[[include]]` y el fichero incluido es
JSON con **solo** `Changes`, como exige la guía oficial. Cada elemento de
`Changes` es un fragmento del manifiesto (`edits`, `set`, `text`, `tokens`,
`add`, `copy` o `include`) y se inserta en el mismo punto del documento, de
modo que los parches se comportan como si estuvieran escritos en el manifiesto.

Diferencias documentadas respecto a CP:

* las rutas son relativas a la carpeta que contiene el manifiesto (el
  equivalente a `content.json`), también en includes anidados;
* `When` del include se hereda como condición AND de todos los parches que
  cargue (los conflictos en el mismo token se rechazan, no se adivinan);
* `LocalTokens` sustituye `{{Nombre}}` en los valores de cadena de los
  fragmentos, y se hereda por los includes anidados;
* `Update` se valida contra los valores de `author-guide.md` (`OnDayStart`,
  `OnLocationChange`, `OnTimeChange`). La reevaluación en tiempo de juego no
  existe en el kit: queda para el lote I, y aquí solo se declara y se informa.

La guía oficial permite incluir el mismo fichero varias veces pero no ciclos;
los ciclos se cortan con `ModError(include.cycle)`. Ninguna ruta puede salir
del pack (`include.path`).
"""
from __future__ import annotations

import copy
import json
import re
from dataclasses import dataclass, field

from .errors import ModError
from .when import NAME_RE, parse_when, _values as _when_values

#: Secciones del manifiesto que un fragmento `Changes` puede aportar.
SECCIONES = ("edits", "set", "text", "tokens", "add", "copy", "include")
#: `author-guide.md:473-480`. `OnDayStart` es el valor por defecto de CP.
UPDATE_RATES = ("OnDayStart", "OnLocationChange", "OnTimeChange")
TOKEN_RE = re.compile(r"\{\{([A-Za-z_][A-Za-z0-9_.-]{0,63})\}\}")
RUTA_RE = re.compile(r"^[A-Za-z0-9._][A-Za-z0-9._/ -]*$")


@dataclass
class Include:
    """Un `[[include]]` ya resuelto, con la traza necesaria para el informe."""

    from_file: str
    index: int = 0
    files: list[str] = field(default_factory=list)
    log_name: str = ""
    update: list[str] = field(default_factory=list)
    local_tokens: dict[str, str] = field(default_factory=dict)
    when: dict = field(default_factory=dict)
    raw_when: dict = field(default_factory=dict)
    inherited_when: dict = field(default_factory=dict)
    patches: int = 0

    def where(self) -> str:
        return "include[%d] %s" % (self.index, self.log_name or self.from_file)

    def as_dict(self) -> dict:
        return {"from_file": self.from_file, "files": list(self.files),
                "log_name": self.log_name, "update": list(self.update),
                "local_tokens": dict(self.local_tokens), "when": dict(self.when),
                "patches": self.patches}


def ruta_problema(texto: object) -> str | None:
    """Motivo por el que `texto` no vale como ruta relativa del pack."""
    if not isinstance(texto, str) or not texto.strip():
        return "no puede estar vacia"
    if "\\" in texto:
        return "usa '/' como separador, no '\\': %r" % texto
    if texto.startswith("/"):
        return "no puede empezar por '/': %r" % texto
    if ":" in texto:
        return "no puede llevar unidad ni ':' (el runtime trocea por ':'): %r" % texto
    if ".." in texto.split("/"):
        return "no puede llevar '..': %r" % texto
    if any(part in ("", ".") for part in texto.split("/")):
        return "tiene un tramo vacio o '.': %r" % texto
    if not RUTA_RE.match(texto):
        return "solo admite letras, digitos, '.', '_', '-', ' ' y '/': %r" % texto
    return None


def _texto_token(valor: object, where: str) -> str:
    if isinstance(valor, bool):
        return "true" if valor else "false"
    if isinstance(valor, (str, int, float)):
        return str(valor)
    raise ModError("LocalTokens solo admite escalares (cadena, entero, real o "
                   "booleano), es %s" % type(valor).__name__,
                   code="include.local_token", where=where)


def sustituir(valor, tokens: dict[str, str], where: str):
    """Sustituye `{{Nombre}}` en cadenas; error si el token local no existe."""
    if isinstance(valor, str):
        def reemplazo(m):
            nombre = m.group(1)
            if nombre not in tokens:
                raise ModError("token local %r no declarado en LocalTokens (hay: %s)"
                               % (nombre, ", ".join(sorted(tokens)) or "ninguno"),
                               code="include.local_token", where=where)
            return tokens[nombre]
        return TOKEN_RE.sub(reemplazo, valor)
    if isinstance(valor, list):
        return [sustituir(item, tokens, where) for item in valor]
    if isinstance(valor, dict):
        return {key: sustituir(item, tokens, where) for key, item in valor.items()}
    return valor


def _local_tokens(raw: object, heredados: dict[str, str], where: str) -> dict[str, str]:
    if raw is None:
        return dict(heredados)
    if not isinstance(raw, dict):
        raise ModError("'LocalTokens' debe ser un objeto, es %s"
                       % type(raw).__name__, code="include.local_tokens", where=where)
    salida = dict(heredados)
    for nombre, valor in raw.items():
        if not isinstance(nombre, str) or not NAME_RE.match(nombre):
            raise ModError("nombre de token local invalido: %r" % nombre,
                           code="include.local_token", where=where)
        salida[nombre] = sustituir(_texto_token(valor, where), salida, where)
    return salida


def _when(raw: object, where: str) -> dict:
    if raw is None:
        return {}
    if not isinstance(raw, dict) or not raw:
        raise ModError("'When' debe ser un objeto con al menos un token",
                       code="include.when", where=where)
    salida: dict = {}
    for clave, valor in raw.items():
        if not isinstance(clave, str) or not NAME_RE.match(clave):
            raise ModError("nombre de token invalido en When: %r" % clave,
                           code="include.when", where=where)
        if isinstance(valor, bool) or not isinstance(
                valor, (str, list, tuple, int, float)):
            raise ModError("When.%s debe ser cadena o lista de valores" % clave,
                           code="include.when", where=where)
        if isinstance(valor, (str, list, tuple)):
            valores = _when_values(valor)
            if valores is None:
                raise ModError("When.%s tiene valores vacios o no escalares" % clave,
                               code="include.when", where=where)
            salida[clave.casefold()] = valores
        else:
            valores = _when_values(str(valor))
            salida[clave.casefold()] = valores or []
    return salida


def _update(raw: object, where: str) -> list[str]:
    if raw is None:
        return ["OnDayStart"]
    if not isinstance(raw, str):
        raise ModError("'Update' debe ser una cadena, es %s" % type(raw).__name__,
                       code="include.update", where=where)
    valores = [parte.strip() for parte in raw.split(",") if parte.strip()]
    if not valores:
        raise ModError("'Update' no puede estar vacio", code="include.update", where=where)
    for valor in valores:
        if valor not in UPDATE_RATES:
            raise ModError("'Update' %r no es un valor de CP (hay: %s)"
                           % (valor, ", ".join(UPDATE_RATES)),
                           code="include.update", where=where)
    return valores


def _combina_when(base: dict, nuevo: dict, rep, where: str) -> dict:
    """AND entre condiciones: llaves distintas se suman; la misma se rechaza."""
    salida = dict(base)
    for clave, valores in nuevo.items():
        if clave in salida and sorted(str(v) for v in salida[clave]) != sorted(
                str(v) for v in valores):
            rep.error("include.when.duplicate",
                      "%s condiciona dos veces %s con valores distintos: no se adivina "
                      "cual manda" % (where, clave), where)
        salida[clave] = valores
    return salida


def _lee_json(lector, rel: str, where: str) -> dict:
    try:
        datos = lector(rel)
    except KeyError:
        raise ModError("falta el fichero incluido %r en el pack" % rel,
                       code="include.io", where=where) from None
    except OSError as exc:
        raise ModError("no se pudo leer %r: %s" % (rel, exc),
                       code="include.io", where=where) from None
    try:
        doc = json.loads(datos.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ModError("JSON invalido en %s: %s" % (rel, exc),
                       code="include.json", where=where) from None
    if not isinstance(doc, dict) or set(doc) != {"Changes"}:
        raise ModError("%s: el fichero incluido solo puede contener 'Changes'"
                       % rel, code="include.changes", where=where)
    if not isinstance(doc["Changes"], list):
        raise ModError("%s: 'Changes' debe ser una lista" % rel,
                       code="include.changes", where=where)
    return doc


def expand_includes(doc: dict, rep, lector, *, base: str = "") -> tuple[list[Include], dict]:
    """Devuelve `(includes, documento ampliado)` sin mutar `doc`.

    `lector(rel)` lee ficheros del pack por ruta relativa (carpeta o ZIP). El
    documento ampliado es una copia: el manifiesto original sigue declarando
    solo `[[include]]`, para que `pack` no duplique los parches al reescribirlo.
    """
    salida = copy.deepcopy(doc)
    crudos = salida.pop("include", []) or []
    if not isinstance(crudos, list):
        rep.error("schema.include", "'include' debe ser una lista")
        return [], salida
    includes: list[Include] = []
    contador = [0]

    def procesar(raw, pila: list[str], tokens: dict[str, str], cuando: dict) -> None:
        idx = contador[0]
        contador[0] += 1
        where = "include[%d]" % idx
        if not isinstance(raw, dict):
            rep.error("schema.include", "debe ser un objeto", where)
            return
        origen = raw.get("FromFile")
        if not isinstance(origen, str) or not origen.strip():
            rep.error("include.FromFile", "falta 'FromFile' (ruta del fichero)", where)
            return
        where = "%s %s" % (where, origen)
        try:
            origen = sustituir(origen, tokens, where)
            if not isinstance(origen, str):
                raise ModError("'FromFile' debe resolverse a una cadena",
                               code="include.path", where=where)
            rutas = [parte.strip() for parte in origen.split(",") if parte.strip()]
            if not rutas:
                raise ModError("'FromFile' no nombra ningun fichero",
                               code="include.path", where=where)
            for rel in rutas:
                malo = ruta_problema(rel)
                if malo is not None:
                    raise ModError("FromFile %s" % malo, code="include.path", where=where)
                if not rel.lower().endswith(".json"):
                    raise ModError("FromFile %r debe ser un .json (action-include.md)"
                                   % rel, code="include.ext", where=where)
            locales = _local_tokens(raw.get("LocalTokens"), tokens, where)
            propio = _when(raw.get("When"), where)
            actualizacion = _update(raw.get("Update"), where)
            nombre = raw.get("LogName", "")
            if not isinstance(nombre, str):
                raise ModError("'LogName' debe ser cadena", code="include.log_name",
                               where=where)
            heredado = _combina_when(cuando, propio, rep, where)
        except ModError:
            # Un include mal declarado (ruta que escapa, JSON roto, ciclo...)
            # es un error de carga, no un aviso: no se puede expandir nada.
            raise

        inc = Include(from_file=origen, index=idx, log_name=nombre,
                      update=actualizacion, local_tokens=locales,
                      raw_when=propio, inherited_when=dict(cuando), files=list(rutas))
        includes.append(inc)
        for rel in rutas:
            if rel in pila:
                raise ModError("ciclo de includes: %s" % " -> ".join(pila + [rel]),
                               code="include.cycle", where=where)
            fragmento = _lee_json(lector, rel, where)
            for trozo in fragmento["Changes"]:
                if not isinstance(trozo, dict):
                    rep.error("include.changes", "Changes solo admite fragmentos objeto",
                              where)
                    continue
                desconocidas = set(trozo) - set(SECCIONES)
                if desconocidas:
                    raise ModError("%s: Changes no puede declarar %s: solo parches"
                                   % (rel, ", ".join(sorted(desconocidas))),
                                   code="include.changes", where=where)
                for clave, valor in trozo.items():
                    items = sustituir(valor, locales, "%s!%s" % (rel, clave))
                    if not isinstance(items, list):
                        rep.error("include.changes", "%s.%s debe ser una lista"
                                  % (rel, clave), where)
                        continue
                    if clave == "include":
                        for hijo in items:
                            procesar(hijo, pila + [rel], locales, heredado)
                        continue
                    seccion = salida.setdefault(clave, [])
                    if not isinstance(seccion, list):
                        rep.error("include.changes", "'%s' del manifiesto no es una lista"
                                  % clave, where)
                        continue
                    for item in items:
                        if not isinstance(item, dict):
                            rep.error("include.changes", "%s.%s admite solo objetos"
                                      % (rel, clave), where)
                            continue
                        if heredado:
                            item = dict(item)
                            propio = {}
                            if item.get("when"):
                                propio = _when(item["when"], where)
                            item["when"] = _combina_when(propio, heredado, rep, where)
                        seccion.append(item)
                        inc.patches += 1

    for raw in crudos:
        procesar(raw, [], {}, {})
    return includes, salida


def validar_when(includes: list[Include], rep, nombres: set[str]) -> None:
    """Resuelve los `When` declarados contra los tokens ya ampliados."""
    for inc in includes:
        if inc.raw_when:
            inc.when = parse_when(inc.raw_when, rep, inc.where(), nombres)
        else:
            inc.when = {}
        inc.inherited_when = {k: list(v) for k, v in inc.inherited_when.items()}
