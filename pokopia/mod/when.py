"""Motor `When`: condiciones declarativas sobre tokens de Content Patcher 2.9.0.

Dos clases de token, con la misma semántica de `When` (`CP-fuentes/tokens.md:67-91`):

* celdas **medidas** del contenedor, declaradas en `[[tokens]]` como
  `(tabla, fila, offset, tipo)` — el origen sigue siendo el payload original,
  nunca un buffer ya editado;
* tokens de **contexto** declarados por el autor en `[[token_context]]`, con
  categoría CP y una cita (`why`) de la fuente pública o del dato medido.

El motor no inventa datos del juego: los tokens globales de CP (tiempo, jugador,
relaciones, mundo…) solo tienen valor cuando el pack lo declara o cuando el
llamador lo entrega en `state`. Sobre esos valores se aplican los operadores
derivados documentados (número, cadena, metadatos, especializados), `Query`,
`Random` con pinned keys, alias y la velocidad `Update`.

Fuentes: `CP-fuentes/tokens.md` (categorías 121-1353, argumentos globales
1515-1642, randomization 1644-1813, query 1815-1943, alias 1986-2015) y
`CP-fuentes/author-guide.md:456-492` (`Update`).
"""

from __future__ import annotations

import ast
import hashlib
import math
import os
import re
from dataclasses import dataclass, field, replace

from .. import tables
from . import types as mt
from .config_i18n import MISSING
from .errors import ModError

#: Nombre de token, insensible a mayúsculas (como los tokens de CP).
NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,63}$")
#: Referencia dentro de `{{...}}`: admite también la barra de los tokens de mods.
REF_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_./-]*$")
#: `text` es un tipo solo de token (no de escritura): lee un slot terminado
#: en NUL y compara su sha256, para no publicar nunca el texto del juego.
TOKEN_TYPES = mt.TYPES + ("text",)

#: Contrato del estado de runtime para tokens de save (sin rutas ni archivos).
STATE_ROOT_KEY = "save_root"
STATE_BASE_KEY = "save_root_base"

#: Las 14 categorías de `CP-fuentes/tokens.md`, con su cita. Sirven para que
#: cada token declarado diga de dónde viene; no implican que Pokopia exponga
#: esos valores por sí mismo.
CATEGORIES = {
    "date": "tokens.md:121-234 (date and weather)",
    "player": "tokens.md:235-584 (player)",
    "relationships": "tokens.md:585-676",
    "world": "tokens.md:677-797",
    "number": "tokens.md:798-900",
    "string": "tokens.md:901-1035",
    "metadata": "tokens.md:1036-1178",
    "field": "tokens.md:1179-1249 (field references)",
    "specialized": "tokens.md:1250-1353",
    "config": "tokens.md:1354-1383",
    "dynamic": "tokens.md:1384-1432",
    "local": "tokens.md:1433-1513",
    "mod": "tokens.md:1944-1985 (mod-provided tokens)",
    "random": "tokens.md:1644-1813 (randomization)",
}

#: Tokens globales documentados por CP. Un alias no puede shadow-earlos
#: (`tokens.md:2015`) y, si no hay valor declarado, su lectura es vacía.
GLOBAL_TOKENS = frozenset(x.casefold() for x in (
    "Season", "Year", "Day", "DayOfWeek", "DayOfMonth", "DaysPlayed", "Time",
    "Weather", "WeatherForTomorrow", "IsFestival", "FestivalName", "CurrentTime",
    "PlayerName", "Farmer", "FarmName", "Gender", "Spouse", "Roommate",
    "ChildNames", "ChildrenCount", "HasChild", "IsMarried", "Friendship",
    "HeartPoints", "Energy", "Health", "MaxEnergy", "MaxHealth", "Money",
    "SkillLevel", "Location", "MineLevel", "DailyLuck", "SeasonName",
    "Language", "Locale", "ModId", "HasMod", "HasFile", "HasValue", "HasConfig",
))

#: Operadores derivados que este motor resuelve sin consultar al juego.
BUILTIN_TOKENS = frozenset(x.casefold() for x in (
    "Count", "Query", "Range", "Round", "Lowercase", "Uppercase", "Merge",
    "PathPart", "Render", "HasValue", "HasFile", "HasMod", "ModId", "I18n",
    "FormatAssetName", "AbsoluteFilePath", "TargetPathOnly",
    "TargetWithoutPath", "Random",
))

#: `CP-fuentes/author-guide.md:475-480`. `OnDayStart` siempre está activo.
UPDATE_RATES = ("OnDayStart", "OnLocationChange", "OnTimeChange")
_STATE_KEY = {"OnDayStart": "day", "OnLocationChange": "location",
              "OnTimeChange": "time"}
DEFAULT_UPDATE = ("OnDayStart",)


@dataclass
class Token:
    """Celda declarada que un `when` puede consultar.

    `source="container"` (por defecto) lee del payload pristino de una entrada;
    `source="save"` lee del bloque `SaveRoot` entregado por el runtime en
    `state["save_root"]`. Nunca se abre el juego ni se lee un fichero de save.
    """

    name: str
    table: int
    row: int
    offset: int
    type: str
    why: str = ""
    index: int = 0
    source: str = "container"
    save_root: str = "SaveRoot"

    def where(self) -> str:
        return "tokens[%d] %s (%s)" % (self.index, self.name, self.field())

    def field(self) -> str:
        if self.source == "save":
            return "%s+%#x %s" % (self.save_root, self.offset, self.type)
        return "#%d fila %d +%d %s" % (self.table, self.row, self.offset,
                                       self.type)

    def as_dict(self) -> dict:
        out = {"name": self.name, "table": self.table, "row": self.row,
               "offset": self.offset, "type": self.type, "why": self.why,
               "source": self.source}
        if self.source == "save":
            out["save_root"] = self.save_root
        return out


@dataclass
class ContextToken:
    """Token con categoría CP y valores declarados por el autor del pack."""

    name: str
    category: str
    values: list[str]
    why: str = ""
    index: int = 0

    def where(self) -> str:
        return "token_context[%d] %s" % (self.index, self.name)

    def field(self) -> str:
        return "context/%s" % self.category

    def as_dict(self) -> dict:
        return {"name": self.name, "category": self.category,
                "values": list(self.values), "why": self.why}


@dataclass
class WhenResult:
    """Veredicto de una evaluación, con la traza necesaria para el informe."""

    active: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    checks: list[dict] = field(default_factory=list)
    active_edits: list = field(default_factory=list)
    active_texts: list = field(default_factory=list)
    active_loads: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"active": list(self.active), "skipped": list(self.skipped),
                "checks": [dict(c) for c in self.checks]}


def _enter(value, key: str, rep, where: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        rep.error("schema.type", "%s: %r debe ser entero >= 0, es %r"
                  % (where, key, value), where)
        return 0
    return value


def token_region(spec, token: Token) -> tuple[int, int]:
    """Rango absoluto del payload donde debe caer el token.

    `token.offset` es **absoluto dentro de la entrada** (porque los campos
    medidos se citan así: `#983 +0`, `#983 +4`), a diferencia de
    `edits[].offset`, que es relativo a la fila. `row=0` cubre también la
    cabecera; `row>0` exige que el offset caiga en esa fila.
    """
    if token.row == 0:
        return 0, spec.header + spec.stride
    return (spec.header + token.row * spec.stride,
            spec.header + (token.row + 1) * spec.stride)


def parse_tokens(doc: dict, rep) -> list[Token]:
    """`[[tokens]]` -> `Token`, validando la dirección contra el registro."""
    raw = doc.get("tokens", [])
    if raw is None:
        return []
    if not isinstance(raw, list):
        rep.error("schema.tokens", "'tokens' debe ser una lista")
        return []
    out: list[Token] = []
    vistos: dict[str, int] = {}
    for i, item in enumerate(raw):
        where = "tokens[%d]" % i
        if not isinstance(item, dict):
            rep.error("schema.tokens", "debe ser un objeto", where)
            continue
        name = item.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name):
            rep.error("schema.tokens.name",
                      "'name' debe cumplir %s (letra o '_' inicial, letras, "
                      "digitos, '_', '.' y '-')" % NAME_RE.pattern, where)
            continue
        canon = name.casefold()
        if canon in vistos:
            rep.error("schema.tokens.duplicate",
                      "token %r repetido en tokens[%d] y tokens[%d]"
                      % (name, vistos[canon], i), where)
            continue
        vistos[canon] = i
        # `source = "save"` (o el atajo `save = "SaveRoot"`) lee del bloque de
        # memoria entregado por el runtime; no exige tabla ni fila.
        shorthand = "save" in item
        source = item.get("source", "save" if shorthand else "container")
        if not isinstance(source, str) or source not in ("container", "save"):
            rep.error("schema.source", "'source' debe ser 'container' o 'save', es %r"
                      % source, where)
            continue
        if shorthand and source != "save":
            rep.error("schema.source",
                      "'save' solo se admite con source='save'", where)
            continue
        save_root = item.get("save", "SaveRoot")
        if source == "save":
            if not isinstance(save_root, str) or save_root != "SaveRoot":
                rep.error("schema.source",
                          "origen de save %r desconocido: solo 'SaveRoot' está medido"
                          % save_root, where)
                continue
            if "table" in item or "row" in item:
                rep.error("schema.source",
                          "un token de save no declara 'table' ni 'row'", where)
                continue
        table = _enter(item.get("table", 0 if source == "save" else None),
                       "table", rep, where)
        row = _enter(item.get("row", 0 if source == "save" else None),
                     "row", rep, where)
        offset = _enter(item.get("offset"), "offset", rep, where)
        typ = item.get("type")
        if not isinstance(typ, str) or typ not in TOKEN_TYPES:
            rep.error("schema.type", "'type' debe ser uno de %s, es %r"
                      % (", ".join(TOKEN_TYPES), typ), where)
            continue
        if source == "save" and typ not in mt.SCALARS:
            rep.error("schema.type",
                      "token de save: 'type' debe ser escalar (%s), es %r"
                      % (", ".join(mt.SCALARS), typ), where)
            continue
        if typ != "text" and source != "save":
            spec = tables.get(table)
            if spec is None:
                rep.error("schema.range",
                          "la tabla #%d no tiene geometria declarada: no se "
                          "puede leer un token sin stride" % table, where)
                continue
            size = mt.type_size(typ) or 1
            lo, hi = token_region(spec, Token(name=name, table=table, row=row,
                                              offset=offset, type=typ))
            if not (lo <= offset and offset + size <= hi):
                rep.error("schema.range",
                          "offset absoluto %d + %d B no cae en la fila %d de "
                          "#%d (rango %d..%d); el offset del token es absoluto "
                          "en la entrada, no relativo a la fila"
                          % (offset, size, row, table, lo, hi), where)
                continue
            if row >= spec.count:
                rep.error("schema.range", "fila %d fuera de rango (0..%d) de #%d"
                          % (row, spec.count - 1, table), where)
                continue
        why = item.get("why", "")
        if not isinstance(why, str) or not why.strip():
            rep.error("schema.why", "'why' es obligatorio: que campo se lee",
                      where)
            continue
        out.append(Token(name=name, table=table, row=row, offset=offset,
                         type=typ, why=why, index=i, source=source,
                         save_root=save_root))
    return out


def parse_context(doc: dict, rep, nombres: set[str] | None = None
                  ) -> list[ContextToken]:
    """`[[token_context]]` -> tokens de categoría CP con valores declarados.

    `why` es obligatorio: es la cita que impide inventar un dato del juego.
    Los nombres no pueden colisionar con los tokens de celda ni entre sí.
    """
    raw = doc.get("token_context", [])
    if raw is None:
        return []
    if not isinstance(raw, list):
        rep.error("schema.token_context", "'token_context' debe ser una lista")
        return []
    out: list[ContextToken] = []
    vistos: dict[str, int] = {}
    ocupados = {x.casefold() for x in (nombres or set())}
    for i, item in enumerate(raw):
        where = "token_context[%d]" % i
        if not isinstance(item, dict):
            rep.error("schema.token_context", "debe ser un objeto", where)
            continue
        name = item.get("name")
        if not isinstance(name, str) or not NAME_RE.match(name):
            rep.error("schema.token_context.name",
                      "'name' debe cumplir %s" % NAME_RE.pattern, where)
            continue
        canon = name.casefold()
        if canon in vistos or canon in ocupados:
            rep.error("schema.token_context.duplicate",
                      "token de contexto %r repetido o colisionado" % name, where)
            continue
        category = item.get("category")
        if not isinstance(category, str) or category.casefold() not in CATEGORIES:
            rep.error("schema.category",
                      "'category' debe ser una de %s, es %r"
                      % (", ".join(CATEGORIES), category), where)
            continue
        values = _values(item.get("values"))
        if not values:
            rep.error("schema.token_context.values",
                      "'values' debe ser una lista no vacía de valores", where)
            continue
        why = item.get("why")
        if not isinstance(why, str) or not why.strip():
            rep.error("schema.why",
                      "'why' es obligatorio: cita la entrada/offset o la "
                      "fuente pública de los valores", where)
            continue
        vistos[canon] = i
        out.append(ContextToken(name=name, category=category.casefold(),
                                values=values, why=why, index=i))
    return out


def parse_aliases(doc: dict, rep, config_names=()) -> dict[str, str]:
    """`alias_token_names` de CP (`tokens.md:1986-2015`)."""
    raw = doc.get("alias_token_names", {})
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        rep.error("schema.alias_token_names",
                  "'alias_token_names' debe ser un objeto")
        return {}
    out: dict[str, str] = {}
    prohibidos = GLOBAL_TOKENS | {str(x).casefold() for x in config_names}
    for alias, target in raw.items():
        where = "alias_token_names.%s" % alias
        if not isinstance(alias, str) or not NAME_RE.match(alias):
            rep.error("when.alias", "alias %r no es un nombre válido" % alias,
                      where)
            continue
        canon = alias.casefold()
        if canon in prohibidos:
            rep.error("when.alias",
                      "el alias %r no puede shadowear un token global ni de "
                      "configuración" % alias, where)
            continue
        if canon in out:
            rep.error("when.alias", "alias %r repetido" % alias, where)
            continue
        if not isinstance(target, str) or not REF_RE.match(target):
            rep.error("when.alias",
                      "el alias %r debe apuntar a un nombre de token" % alias,
                      where)
            continue
        if canon == target.casefold():
            rep.error("when.alias", "el alias %r se apunta a sí mismo" % alias,
                      where)
            continue
        out[canon] = target
    return out


def parse_update(raw, rep, where: str) -> tuple[str, ...]:
    """`Update` de CP: una o varias velocidades separadas por comas."""
    if raw is None or raw == "":
        return DEFAULT_UPDATE
    parts = raw.split(",") if isinstance(raw, str) else raw
    if not isinstance(parts, (list, tuple)) or not parts:
        rep.error("schema.update", "'update' debe ser una cadena o lista", where)
        return DEFAULT_UPDATE
    out: list[str] = []
    for part in parts:
        val = part.strip() if isinstance(part, str) else ""
        if val not in UPDATE_RATES:
            rep.error("schema.update",
                      "velocidad %r desconocida; usa %s"
                      % (part, ", ".join(UPDATE_RATES)), where)
            continue
        if val not in out:
            out.append(val)
    return tuple(out) or DEFAULT_UPDATE


# ---------------------------------------------------------------------------
# Referencias y valores
# ---------------------------------------------------------------------------

def _split_top(text: str, sep: str = ",") -> list[str]:
    """Divide por `sep` (también multi-carácter) fuera de `{{...}}` y comillas."""
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    quote = False
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "'":
            quote = not quote
        if not quote and ch == "{":
            depth += 1
        elif not quote and ch == "}":
            depth = max(0, depth - 1)
        if depth == 0 and not quote and text.startswith(sep, i):
            out.append("".join(buf).strip())
            buf = []
            i += len(sep)
            continue
        buf.append(ch)
        i += 1
    out.append("".join(buf).strip())
    return out


def _values(raw) -> list[str] | None:
    """Valores de una condición: cadena (con ',' opcional) o lista de escalares."""
    if isinstance(raw, str):
        parts = _split_top(raw)
    elif isinstance(raw, (list, tuple)):
        parts = list(raw)
    else:
        return None
    out: list[str] = []
    for part in parts:
        if isinstance(part, bool) or not isinstance(part, (str, int, float)):
            return None
        text = str(part).strip()
        if not text or ("," in text and "{{" not in text):
            return None
        out.append(text)
    return out or None


@dataclass
class _Ref:
    name: str
    args: list[str]
    named: dict[str, str]
    raw: str


def _parse_ref(text: str) -> _Ref:
    """`name: arg1, arg2 |key=valor` -> `_Ref`."""
    text = text.strip()
    while text.startswith("{{") and text.endswith("}}"):
        text = text[2:-2].strip()
    head, _, named_text = text.partition("|")
    named: dict[str, str] = {}
    if named_text:
        for part in _split_top(named_text, "|"):
            if "=" not in part:
                raise ModError("argumento con nombre mal formado: %r" % part,
                               code="when.argument")
            key, value = part.split("=", 1)
            named[key.strip().casefold()] = value.strip()
    name, _, arg_text = head.partition(":")
    name = name.strip().casefold()
    if not REF_RE.match(name):
        raise ModError("nombre de token invalido: %r" % name,
                       code="when.token")
    sep = named.get("inputseparator", ",")
    args = [x for x in _split_top(arg_text, sep) if x] if arg_text.strip() else []
    return _Ref(name=name, args=args, named=named, raw=arg_text.strip())


def _placeholders(text: str):
    """Parejas (inicio, fin, contenido) de `{{...}}` con anidación."""
    i = 0
    while True:
        start = text.find("{{", i)
        if start < 0:
            return
        depth = 0
        j = start
        while j < len(text) - 1:
            if text[j:j + 2] == "{{":
                depth += 1
                j += 2
            elif text[j:j + 2] == "}}":
                depth -= 1
                j += 2
                if depth == 0:
                    yield start, j, text[start + 2:j - 2]
                    break
            else:
                j += 1
        else:
            raise ModError("placeholder sin cerrar en %r" % text[start:],
                           code="when.expression")
        i = j


def expand(text: str, mod, view, state: dict | None = None,
           _depth: int = 0) -> str:
    """Sustituye `{{...}}` por los valores del token, unidos por comas (CP)."""
    if _depth > 12:
        raise ModError("tokens anidados demasiado profundo", code="when.token")
    out: list[str] = []
    pos = 0
    for start, end, inner in _placeholders(text):
        out.append(text[pos:start])
        try:
            valor = resolve(expand(inner, mod, view, state, _depth + 1),
                            mod, view, state, _depth + 1)
        except ModError as exc:
            # CP trata un token no disponible como valor vacío; las claves
            # simples de `when` ya se validan al cargar el manifiesto.
            if exc.code != "when.token":
                raise
            valor = []
        out.append(", ".join(valor))
        pos = end
    out.append(text[pos:])
    return "".join(out)


def read_save_cell(token: Token, state: dict | None) -> str:
    """Lee un token de save del bloque entregado por el runtime.

    `state["save_root"]` son los bytes a partir de `SaveRoot + base`, donde
    `base` es `state["save_root_base"]` (0 por defecto). El token declara el
    offset **absoluto** dentro de SaveRoot. No se abre fichero ni proceso: si el
    bloque no está, el token no se inventa, falla con `when.save`.
    """
    if not isinstance(state, dict) or STATE_ROOT_KEY not in state:
        raise ModError("token %s necesita state['%s'] con el bloque SaveRoot "
                       "entregado por el runtime"
                       % (token.field(), STATE_ROOT_KEY), code="when.save")
    blob = state[STATE_ROOT_KEY]
    if not isinstance(blob, (bytes, bytearray, memoryview)):
        raise ModError("state['%s'] debe ser bytes, es %s"
                       % (STATE_ROOT_KEY, type(blob).__name__), code="when.save")
    base = state.get(STATE_BASE_KEY, 0)
    if isinstance(base, bool) or not isinstance(base, int) or base < 0:
        raise ModError("state['%s'] debe ser entero >= 0, es %r"
                       % (STATE_BASE_KEY, base), code="when.save")
    size = mt.type_size(token.type)
    start = token.offset - base
    if size is None or start < 0 or start + size > len(blob):
        raise ModError("token %s fuera del bloque SaveRoot (%d B desde %#x)"
                       % (token.field(), len(blob), base),
                       code="when.save_range")
    return str(mt.decode(token.type, bytes(blob[start:start + size])))


def _read_cell(token: Token, view, state: dict | None = None) -> str:
    if token.source == "save":
        return read_save_cell(token, state)
    blob = view.payload(token.table)
    start = token.offset  # offset absoluto de la entrada (token_region lo valida)
    if token.type == "text":
        if start >= len(blob):
            raise ModError("token %s fuera del payload de #%d"
                           % (token.field(), token.table),
                           code="when.range")
        end = blob.find(b"\x00", start)
        if end < 0:
            raise ModError("slot de texto sin terminador en %s"
                           % token.field(), code="when.range")
        return hashlib.sha256(blob[start:end]).hexdigest()
    size = mt.type_size(token.type) or 1
    if start + size > len(blob):
        raise ModError("token %s fuera del payload de #%d"
                       % (token.field(), token.table), code="when.range")
    return str(mt.decode(token.type, blob[start:start + size]))


def _values_from_state(value) -> list[str]:
    if isinstance(value, (list, tuple)):
        return [str(x) for x in value]
    if isinstance(value, (str, int, float)) and not isinstance(value, bool):
        return _split_top(str(value))
    if isinstance(value, bool):
        return ["true" if value else "false"]
    return []


def _seed(mod, state: dict | None) -> str:
    ctx = {t.name.casefold(): t for t in getattr(mod, "token_context", [])}
    state = state or {}
    semilla = state.get("seed")
    if semilla is None:
        for name in ("game_seed", "seed"):
            if name in ctx:
                semilla = ctx[name].values[0]
                break
    if semilla is None or str(semilla) == "":
        raise ModError("Random necesita una semilla declarada: ponla en "
                       "`state['seed']` o declara `game_seed` en "
                       "[[token_context]] con su fuente", code="when.random")
    dia = state.get("day")
    if dia is None and "day" in ctx:
        dia = ctx["day"].values[0]
    return "%s|%s" % (semilla, dia if dia is not None else "")


def random_choice(choices: list[str], seed: str, key: str = "") -> str:
    """Índice determinista documentado en CP (`tokens.md:1670-1813`).

    La semilla es `game seed + fecha + pinned key` (`tokens.md:1704-1709`):
    dos listas distintas con la misma key comparten índice, por lo que
    desplazar la lista cambia el valor sin cambiar el número interno.
    """
    if not choices:
        raise ModError("Random sin opciones", code="when.random")
    h = hashlib.sha256(("%s\x1f%s" % (seed, key)).encode("utf-8")).hexdigest()
    return choices[int(h[:16], 16) % len(choices)]


def _like(value: str, pattern: str) -> bool:
    """`LIKE` de CP: `*` comodín, insensible a mayúsculas (`tokens.md:1892-1943`)."""
    parts = [p.casefold() for p in pattern.split("*")]
    text = value.casefold()
    if parts[0] and not text.startswith(parts[0]):
        return False
    pos = len(parts[0])
    for part in parts[1:-1]:
        found = text.find(part, pos)
        if found < 0:
            return False
        pos = found + len(part)
    if len(parts) > 1:
        return text.endswith(parts[-1]) and len(text) >= pos + len(parts[-1])
    return True


_OPS = {ast.Eq: "eq", ast.NotEq: "neq", ast.Lt: "lt", ast.LtE: "le",
        ast.Gt: "gt", ast.GtE: "ge", ast.In: "in", ast.NotIn: "notin"}


def _query_source(text: str) -> str:
    """Normaliza operadores de query a Python, sin `eval` ni `exec`."""
    out = text.replace("<>", "!=")
    out = re.sub(r"(?<![<>=!])=(?!=)", "==", out)
    out = re.sub(r"\bNOT\s+LIKE\b", " not like ", out, flags=re.I)
    out = re.sub(r"\bNOT\s+IN\b", " not in ", out, flags=re.I)
    out = re.sub(r"\bLIKE\b", " like ", out, flags=re.I)
    out = re.sub(r"\bIN\b", " in ", out, flags=re.I)
    out = re.sub(r"\bAND\b", " and ", out, flags=re.I)
    out = re.sub(r"\bOR\b", " or ", out, flags=re.I)
    out = re.sub(r"\bNOT\b", " not ", out, flags=re.I)
    like_re = re.compile(r"('[^']*'|[A-Za-z_][\w.]*|\d+(?:\.\d+)?)\s+"
                         r"(not\s+)?like\s+('[^']*')", re.I)

    def _like_call(m):
        pre = "not " if m.group(2) else ""
        return "%slike(%s, %s)" % (pre, m.group(1), m.group(3))

    return like_re.sub(_like_call, out).strip()


def _num(value):
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return value
    return float(str(value))


def _eval_node(node) -> object:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id.casefold() == "true":
            return True
        if node.id.casefold() == "false":
            return False
        raise ModError("nombre inesperado en query: %r" % node.id,
                       code="when.query")
    if isinstance(node, (ast.Tuple, ast.List)):
        return [_eval_node(x) for x in node.elts]
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id != "like" \
                or len(node.args) != 2:
            raise ModError("solo se permite like(...) en query",
                           code="when.query")
        return _like(str(_eval_node(node.args[0])),
                     str(_eval_node(node.args[1])))
    if isinstance(node, ast.BinOp):
        left, right = _eval_node(node.left), _eval_node(node.right)
        if isinstance(node.op, ast.Add) and isinstance(left, str) \
                and isinstance(right, str):
            return left + right
        a, b = _num(left), _num(right)
        if isinstance(node.op, ast.Add):
            return a + b
        if isinstance(node.op, ast.Sub):
            return a - b
        if isinstance(node.op, ast.Mult):
            return a * b
        if isinstance(node.op, ast.Div):
            return a / b
        if isinstance(node.op, ast.Mod):
            return a % b
        raise ModError("operador no soportado en query", code="when.query")
    if isinstance(node, ast.UnaryOp):
        value = _eval_node(node.operand)
        if isinstance(node.op, ast.Not):
            return not value
        if isinstance(node.op, ast.USub):
            return -_num(value)
        if isinstance(node.op, ast.UAdd):
            return +_num(value)
        raise ModError("operador unario no soportado en query",
                       code="when.query")
    if isinstance(node, ast.BoolOp):
        values = [_eval_node(x) for x in node.values]
        if isinstance(node.op, ast.And):
            return all(values)
        if isinstance(node.op, ast.Or):
            return any(values)
    if isinstance(node, ast.Compare):
        left = _eval_node(node.left)
        for op, right_node in zip(node.ops, node.comparators):
            right = _eval_node(right_node)
            kind = _OPS.get(type(op))
            if kind is None:
                raise ModError("comparación no soportada en query",
                               code="when.query")
            if kind in ("eq", "neq"):
                a, b = ((left.casefold(), right.casefold())
                        if isinstance(left, str) and isinstance(right, str)
                        else (left, right))
                ok = (a != b) if kind == "neq" else (a == b)
            elif kind in ("in", "notin"):
                items = right if isinstance(right, list) else [right]
                ok = any(str(x).casefold() == str(left).casefold()
                         for x in items)
                if kind == "notin":
                    ok = not ok
            else:
                a, b = left, right
                if isinstance(a, str) and isinstance(b, str):
                    a, b = a.casefold(), b.casefold()
                ok = {"lt": a < b, "le": a <= b, "gt": a > b,
                      "ge": a >= b}[kind]
            if not ok:
                return False
            left = right
        return True
    raise ModError("expresión no soportada en query: %s"
                   % type(node).__name__, code="when.query")


def _query_text(text: str):
    try:
        tree = ast.parse(_query_source(text), mode="eval")
        return _eval_node(tree)
    except ModError:
        raise
    except (SyntaxError, ValueError, TypeError, ZeroDivisionError) as exc:
        raise ModError("query no resoluble %r: %s" % (text, exc),
                       code="when.query") from exc


def query(expr: str, mod, view, state: dict | None = None):
    """Evalúa una query expression de CP sobre tokens ya resueltos."""
    return _query_text(expand(expr, mod, view, state))


def _builtin(ref: _Ref, mod, view, state: dict | None, env_seed) -> list[str]:
    name = ref.name
    args, raw, named = ref.args, ref.raw, ref.named
    if name == "count":
        return [str(len(args))]
    if name == "range":
        if len(args) not in (1, 2):
            raise ModError("Range necesita min, max", code="when.argument")
        nums = [_num(x) for x in (args[0].split(",") if len(args) == 1
                                  else args)]
        if len(nums) != 2:
            raise ModError("Range necesita min, max", code="when.argument")
        lo, hi = int(nums[0]), int(nums[1])
        step = int(named.get("step", "1"))
        if step <= 0 or (hi - lo) // step + 1 > 5000:
            raise ModError("Range: step inválido o >5000 valores",
                           code="when.argument")
        return [str(x) for x in range(lo, hi + 1, step)]
    if name == "round":
        # CP-fuentes/tokens.md:868-874: `Round(value, digits, up|down)`.
        # Solo los dos primeros fragmentos son numéricos; el modo es cadena.
        partes = [x.strip() for x in raw.split(",") if x.strip()]
        if not partes:
            raise ModError("Round sin número", code="when.argument")
        try:
            value = _num(partes[0])
            digits = int(_num(partes[1])) if len(partes) > 1 else 0
        except (ValueError, OverflowError) as exc:
            raise ModError("Round: argumentos numéricos inválidos",
                           code="when.argument") from exc
        if digits < 0 or digits > 12:
            raise ModError("Round: digits fuera de rango",
                           code="when.argument")
        mode = partes[2].casefold() if len(partes) > 2 else None
        if mode not in (None, "up", "down"):
            raise ModError("Round: modo desconocido %r" % mode,
                           code="when.argument")
        factor = 10 ** digits
        scaled = value * factor
        if mode == "up":
            value = math.ceil(scaled)
        elif mode == "down":
            value = math.floor(scaled)
        else:
            value = int(round(scaled))  # half-to-even, como CP
        return [("%.*f" % (digits, value / factor)) if digits else str(value)]
    if name in ("lowercase", "uppercase"):
        return [raw.lower() if name == "lowercase" else raw.upper()]
    if name == "merge":
        return [", ".join(args)]
    if name == "render":
        return [raw]
    if name == "hasvalue":
        return ["true" if any(x.strip() for x in args) else "false"]
    if name == "pathpart":
        if len(args) != 2:
            raise ModError("PathPart necesita path y parte", code="when.argument")
        path, part = args
        normalized = path.replace("\\", "/").strip("/")
        piezas = normalized.split("/") if normalized else []
        if part in ("DirectoryPath", "FileName", "FileNameWithoutExtension"):
            if part == "DirectoryPath":
                return ["/".join(piezas[:-1])]
            last = piezas[-1] if piezas else ""
            if part == "FileNameWithoutExtension" and "." in last:
                last = last.split(".")[0]
            return [last]
        try:
            idx = int(part)
        except ValueError as exc:
            raise ModError("PathPart: parte desconocida %r" % part,
                           code="when.argument") from exc
        if idx < 0:
            idx += len(piezas)
        return [piezas[idx] if 0 <= idx < len(piezas) else ""]
    if name == "formatassetname":
        sep = named.get("separator", "/")
        return [re.sub(r"[\\/]+", sep, raw.strip().strip("/\\"))]
    if name == "absolutefilepath":
        if not args:
            raise ModError("AbsoluteFilePath sin ruta", code="when.argument")
        rel = args[0].replace("\\", os.sep).replace("/", os.sep)
        if rel.startswith(os.sep) or ".." in rel.split(os.sep):
            raise ModError("AbsoluteFilePath rechaza rutas absolutas o '..'",
                           code="when.path")
        return [os.path.abspath(os.path.join(mod.path, rel))]
    if name == "hasfile":
        if not args:
            return ["false"]
        rel = args[0].replace("\\", os.sep).replace("/", os.sep)
        if rel.startswith(os.sep) or ".." in rel.split(os.sep):
            return ["false"]
        return ["true" if os.path.isfile(os.path.join(mod.path, rel))
                else "false"]
    if name == "hasmod":
        if not args:
            return ["false"]
        ids = {str(x).casefold() for x in getattr(mod, "requires", [])}
        ids |= {str(x).casefold() for x in getattr(mod, "merged_from", [])}
        return ["true" if args[0].casefold() in ids else "false"]
    if name == "modid":
        return [mod.name]
    if name == "i18n":
        # CP-fuentes/tokens.md:1123-1128: lee `i18n/*.json` del pack.
        # `config` es un token distinto (tokens.md:1354-1383).
        key = args[0] if args else raw
        settings = getattr(mod, "settings", None)
        if settings is None or not hasattr(settings, "translate"):
            return []
        valor = settings.translate(key)
        return [] if valor is MISSING else [str(valor)]
    if name == "targetpathonly":
        return [raw.rsplit("/", 1)[0] if "/" in raw else ""]
    if name == "targetwithoutpath":
        return [raw.rsplit("/", 1)[-1]]
    if name == "query":
        value = _query_text(raw)
        return [("true" if value else "false") if isinstance(value, bool)
                else str(value)]
    if name == "random":
        return [random_choice(args, env_seed(), named.get("key") or raw)]
    if name in GLOBAL_TOKENS:
        return []       # global sin valor declarado: condición falsa, no inventada
    raise ModError("token no declarado: %r" % ref.name, code="when.token")


def _ref_values(ref: _Ref, mod, view, state: dict | None, seen: set[str],
                seed_fn) -> list[str]:
    aliases = getattr(mod, "aliases", {})
    name = ref.name
    if name in aliases:
        if name in seen:
            raise ModError("alias en bucle: %r" % name, code="when.alias")
        seen.add(name)
        target = _parse_ref(aliases[name] +
                            ((":" + ref.raw) if ref.raw else ""))
        return _ref_values(target, mod, view, state, seen, seed_fn)
    if name in BUILTIN_TOKENS:
        return _builtin(ref, mod, view, state, seed_fn)
    if state:
        for key in state:
            if str(key).casefold() == name:
                return _values_from_state(state[key])
    ctx = {t.name.casefold(): t for t in getattr(mod, "token_context", [])}
    if name in ctx:
        token = ctx[name]
        if state:
            for key in state:
                if str(key).casefold() == token.name.casefold():
                    return _values_from_state(state[key])
        return _values_from_state(token.values)
    tokens = {t.name.casefold(): t for t in getattr(mod, "tokens", [])}
    if name in tokens:
        return [_read_cell(tokens[name], view, state)]
    settings = getattr(getattr(mod, "settings", None), "values", {})
    for key in settings:
        if str(key).casefold() == name:
            return [str(settings[key])]
    return _builtin(ref, mod, view, state, seed_fn)


def _global_args(values: list[str], ref: _Ref) -> list[str]:
    if "contains" in ref.named:
        expected = _split_top(ref.named["contains"])
        return ["true" if any(_match(x, expected) for x in values)
                else "false"]
    if "inputseparator" in ref.named:
        sep = ref.named["inputseparator"]
        values = [parte for valor in values
                  for parte in _split_top(valor, sep) if parte]
    if "valueat" in ref.named:
        try:
            idx = int(ref.named["valueat"])
        except ValueError as exc:
            raise ModError("valueAt debe ser entero", code="when.argument") from exc
        return [values[idx]] if -len(values) <= idx < len(values) else []
    return values


def resolve(expr: str, mod, view, state: dict | None = None,
            _depth: int = 0) -> list[str]:
    """Resuelve una referencia de token (con o sin `{{...}}`) a una lista."""
    if _depth > 12:
        raise ModError("tokens anidados demasiado profundo", code="when.token")
    expr = expand(expr, mod, view, state, _depth)
    ref = _parse_ref(expr)

    def seed_fn():
        return _seed(mod, state)

    return _global_args(_ref_values(ref, mod, view, state, set(), seed_fn),
                        ref)


def _match(value: str, expected: list[str]) -> bool:
    """Comparación CP: insensible a mayúsculas; números también por valor.

    Para tokens `text`, el valor es un sha256: se admite la forma completa o
    un prefijo de al menos 8 hex, sin imprimir nunca el texto leído.
    """
    for item in expected:
        if value.casefold() == item.casefold():
            return True
        if (len(value) == 64 and 8 <= len(item) <= 64
                and all(c in "0123456789abcdefABCDEF" for c in item)
                and value.casefold().startswith(item.casefold())):
            return True
        try:
            if int(value, 0) == int(item, 0):
                return True
        except (ValueError, TypeError):
            pass
        try:
            if float(value) == float(item):
                return True
        except (ValueError, TypeError):
            pass
    return False


def parse_when(raw, rep, where: str, names: set[str]) -> dict[str, list[str]]:
    """`when` -> `{condición: [valores]}`; None si no hay condición."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or not raw:
        rep.error("schema.when", "'when' debe ser un objeto con al menos un "
                  "token", where)
        return {}
    out: dict[str, list[str]] = {}
    for key, value in raw.items():
        if not isinstance(key, str) or not key.strip():
            rep.error("schema.when", "nombre de token invalido en when: %r"
                      % key, where)
            continue
        canon = key.strip().casefold()
        simple = bool(NAME_RE.match(key))
        if not simple:
            try:
                if canon.startswith("query:"):
                    if not canon[6:].strip():
                        raise ModError("query vacía", code="when.expression")
                else:
                    ref = _parse_ref(key)
                    if ref.name not in names and ref.name not in BUILTIN_TOKENS \
                            and ref.name not in GLOBAL_TOKENS:
                        raise ModError("token no declarado: %s" % ref.name,
                                       code="when.token")
            except ModError as exc:
                rep.error(exc.code, str(exc), where)
                continue
        elif canon not in names:
            rep.error("when.token",
                      "when usa el token %r, que no esta declarado en "
                      "[[tokens]] (hay: %s)"
                      % (key, ", ".join(sorted(names)) or "ninguno"), where)
            continue
        values = _values(value)
        if values is None:
            rep.error("schema.when",
                      "when.%s debe ser una cadena o lista de valores no "
                      "vazios" % key, where)
            continue
        out[canon] = values
    return out


def _field_for(condition: str, mod) -> str:
    name = condition
    if not condition.startswith("query:"):
        try:
            name = _parse_ref(condition).name
        except ModError:
            name = condition
    ctx = {t.name.casefold(): t for t in getattr(mod, "token_context", [])}
    if name.casefold() in ctx:
        return ctx[name.casefold()].field()
    tokens = {t.name.casefold(): t for t in getattr(mod, "tokens", [])}
    if name.casefold() in tokens:
        return tokens[name.casefold()].field()
    if name.casefold() in BUILTIN_TOKENS:
        return "derived/%s" % name.casefold()
    return "expression"


def _eval_condition(key: str, expected: list[str], mod, view,
                    state: dict | None) -> tuple[str, bool, str]:
    if key.startswith("query:"):
        value = str(query(key[6:], mod, view, state))
        token = "Query: %s" % key[6:]
    else:
        values = resolve(key, mod, view, state)
        value = ", ".join(values)
        token = key
    return token, _match(value, expected) if value else False, value


def update_key(patch, state: dict | None) -> tuple:
    """Clave de caché según `Update`: solo cambia lo que CP actualizaría."""
    rates = getattr(patch, "update", None) or DEFAULT_UPDATE
    state = state or {}
    return tuple((rate, state.get(_STATE_KEY[rate])) for rate in rates)


def _check_patch(where, patch, kind, mod, view, state, result, cache):
    when = getattr(patch, "when", None)
    if not when:
        ok = True
    else:
        key = update_key(patch, state)
        if cache is not None and where in cache \
                and cache[where].get("key") == key:
            entry = cache[where]
            ok = entry["active"]
            result.checks.extend(dict(c) for c in entry["checks"])
        else:
            ok = True
            checks: list[dict] = []
            for condition, expected in when.items():
                token, matched, value = _eval_condition(condition, expected,
                                                        mod, view, state)
                ok = ok and matched
                checks.append({
                    "patch": where, "token": token,
                    "field": _field_for(condition, mod),
                    "value": value, "expected": list(expected),
                    "matched": matched,
                })
            result.checks.extend(checks)
            if cache is not None:
                prev = cache.get(where, {})
                cache[where] = {"key": key, "active": ok, "checks": checks,
                                "evaluations": prev.get("evaluations", 0) + 1}
    if ok:
        destino = {"edits": result.active_edits, "text": result.active_texts,
                   "load": result.active_loads}[kind]
        destino.append(patch)
        result.active.append(where)
    else:
        result.skipped.append(where)


def evaluate(mod, view, state: dict | None = None, cache: dict | None = None
             ) -> WhenResult:
    """Resuelve todos los `when` del mod contra el payload original.

    No muta el mod. `state` entrega valores de runtime (sin inventarlos) y
    `cache` guarda el veredicto por parche para respetar `Update`: un cambio
    en `time` no reevalúa un parche con `OnDayStart`, pero sí uno con
    `OnTimeChange`.
    """
    result = WhenResult()
    patches = [(e.where(), e, "edits") for e in mod.edits]
    patches += [(t.where(), t, "text") for t in getattr(mod, "texts", [])]
    patches += [(c.where(), c, "load") for c in getattr(mod, "loads", [])]
    for where, patch, kind in patches:
        _check_patch(where, patch, kind, mod, view, state, result, cache)
    return result


def effective(mod, result: WhenResult):
    """Copia del mod con solo los parches activos (para validar y aplicar)."""
    return replace(mod, edits=list(result.active_edits),
                   texts=list(result.active_texts),
                   loads=list(result.active_loads))
