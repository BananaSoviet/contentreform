"""Lote H · operaciones de texto relativas, en el estilo de Content Patcher.

Cuatro operaciones sobre un slot de una tabla de texto medida:

* `Append`: `celda + delimitador + value` (sin duplicar si ya termina así);
* `Prepend`: `value + delimitador + celda` (sin duplicar si ya empieza así);
* `RemoveDelimited`: quita los valores delimitados iguales a `search`;
* `ReplaceDelimited`: sustituye esos valores por `value`.

`Target` es una ruta de migas de pan `tabla.id.campo` (o la lista
`[tabla, id, slot]`); `campo` admite `singular`, `plural` o `0..5`. La guía
oficial de CP es `CP-fuentes/text-operations.md` (2.9.0): `Operation`, `Target`,
`Value`, `Delimiter`, `Search` y `ReplaceMode` con valores `First`/`Last`/`All`.
El delimitador por omisión es `/` y los valores se recortan con `strip()`.

Dos reglas del kit, además de las de CP:

1. **Idempotencia**: `op(op(x)) == op(x)`. Una declaración cuyo resultado no
   cumple esto se rechaza con `mod.text_ops.idempotencia` en lugar de escribir
   un texto que cambiaría en cada pasada.
2. **Privacidad (D-020)**: los mensajes de error solo dan longitudes y hashes.
   Ningún mensaje de este módulo contiene el texto leído ni el esperado.

Los textos se comparan como UTF-8 estricto. Si el slot no es UTF-8 válido se
informa de la longitud y del sha256 del bytes, nunca del contenido.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import tables

OPERATIONS = ("Append", "Prepend", "RemoveDelimited", "ReplaceDelimited")
MODES = ("First", "Last", "All")
DEFAULT_DELIMITER = "/"
SLOT_NAMES = {"singular": tables.SINGULAR_SLOT, "plural": tables.PLURAL_SLOT}


@dataclass
class TextOp:
    """Una operación relativa declarada en `[[text_ops]]`."""

    table: int
    id: int
    slot: int
    operation: str
    value: str = ""
    search: str = ""
    delimiter: str = DEFAULT_DELIMITER
    replace_mode: str = "All"
    expect: str = ""
    expect_sha256: str = ""
    why: str = ""
    confidence: str = "verified"
    note: str = ""
    index: int = 0
    when: dict = field(default_factory=dict)

    @property
    def uses_hash(self) -> bool:
        return bool(self.expect_sha256)

    @property
    def canonical(self) -> str:
        return canonical_operation(self.operation)

    @property
    def key(self) -> tuple[int, int, int]:
        return (self.table, self.id, self.slot)

    def where(self) -> str:
        return "text_ops[%d] #%d id %d slot %d %s" % (
            self.index, self.table, self.id, self.slot, self.canonical)

    def as_dict(self) -> dict:
        """Representación canónica para el manifiesto (sin texto del juego)."""
        target = "%d.%d.%d" % self.key
        out = {"operation": self.canonical, "target": target, "why": self.why}
        if self.value:
            out["value"] = self.value
        if self.search:
            out["search"] = self.search
        if self.delimiter != DEFAULT_DELIMITER:
            out["delimiter"] = self.delimiter
        if self.replace_mode != "All":
            out["replace_mode"] = self.replace_mode
        if self.uses_hash:
            out["expect_sha256"] = self.expect_sha256
        else:
            out["expect"] = self.expect
        return out


def canonical_operation(value) -> str:
    """Nombre de operación canónico, insensible a mayúsculas (CP lo tolera)."""
    if not isinstance(value, str):
        raise ValueError("'operation' debe ser una cadena")
    for name in OPERATIONS:
        if value.strip().casefold() == name.casefold():
            return name
    raise ValueError("'operation' desconocida: %s (validas: %s)"
                     % (value, ", ".join(OPERATIONS)))


def canonical_mode(value) -> str:
    if value is None or value == "":
        return "All"
    if not isinstance(value, str):
        raise ValueError("'replace_mode' debe ser una cadena")
    for name in MODES:
        if value.strip().casefold() == name.casefold():
            return name
    raise ValueError("'replace_mode' desconocida: %s (validas: %s)"
                     % (value, ", ".join(MODES)))


def parse_target(target) -> tuple[int, int, int]:
    """`tabla.id.campo` -> `(tabla, id, slot)`; también acepta `[t, i, s]`.

    `campo` es `singular` (0), `plural` (2) o un entero 0..5. La tabla y el id
    deben ser enteros no negativos. No se consulta el dump: la geometría se
    comprueba después contra `pokopia.tables` y contra el payload.
    """
    if isinstance(target, (list, tuple)):
        if len(target) != 3:
            raise ValueError("'target' como lista debe tener 3 elementos")
        tabla, id_texto, campo = target
    elif isinstance(target, str):
        partes = target.strip().split(".")
        if len(partes) != 3:
            raise ValueError("'target' debe ser 'tabla.id.campo' (3 partes)")
        tabla, id_texto, campo = partes
    else:
        raise ValueError("'target' debe ser una cadena o una lista de 3 elementos")
    try:
        tabla, id_texto = int(tabla), int(id_texto)
    except (TypeError, ValueError):
        raise ValueError("'target' exige tabla e id enteros") from None
    if tabla < 0 or id_texto < 0:
        raise ValueError("'target' no admite tabla ni id negativos")
    if isinstance(campo, str) and campo.strip().casefold() in SLOT_NAMES:
        slot = SLOT_NAMES[campo.strip().casefold()]
    else:
        try:
            slot = int(campo)
        except (TypeError, ValueError):
            raise ValueError("'target.campo' debe ser singular, plural o 0..5") from None
    if not 0 <= slot < tables.SLOTS_PER_BLOCK:
        raise ValueError("'target.campo' fuera de 0..%d" % (tables.SLOTS_PER_BLOCK - 1))
    return tabla, id_texto, slot


def _partes(op: TextOp) -> tuple[str, str, str]:
    operation = op.canonical
    value = op.value.strip() if isinstance(op.value, str) else ""
    delimiter = op.delimiter if op.delimiter is not None else DEFAULT_DELIMITER
    if not isinstance(delimiter, str):
        raise ValueError("'delimiter' debe ser una cadena")
    if operation in ("RemoveDelimited", "ReplaceDelimited") and not delimiter:
        raise ValueError("'%s' exige un 'delimiter' no vacio" % operation)
    if operation in ("Append", "Prepend") and not value:
        raise ValueError("'%s' exige un 'value' no vacio" % operation)
    if operation in ("RemoveDelimited", "ReplaceDelimited") and not op.search:
        raise ValueError("'%s' exige un 'search' no vacio" % operation)
    return operation, value, delimiter


def _first_last_all(piezas: list[str], op: TextOp, operation: str, value: str) -> list[str]:
    indices = [i for i, pieza in enumerate(piezas) if pieza == op.search]
    if not indices:
        return piezas
    mode = canonical_mode(op.replace_mode)
    elegidos = set(indices if mode == "All" else
                   [indices[0] if mode == "First" else indices[-1]])
    if operation == "RemoveDelimited":
        # Quitar el valor delimitado elimina tambien su separador: no dejar
        # piezas vacias (`A/B/C` -> `A/C`, nunca `A//C`).
        return [pieza for i, pieza in enumerate(piezas) if i not in elegidos]
    for i in elegidos:
        piezas[i] = value
    return piezas


def check_schema(op: TextOp) -> None:
    """Valida la forma de la operación sin leer ningún contenedor."""
    _partes(op)
    canonical_mode(op.replace_mode)


def apply_operation(current: str, op: TextOp) -> str:
    """Aplica una operación a una celda ya leída. No toca disco ni contenedor."""
    operation, value, delimiter = _partes(op)
    if operation == "Append":
        sufijo = (delimiter if current else "") + value
        # En celda vacía el delimitador se omite: el resultado es `value`.
        # Sin esta guarda, la segunda pasada vería `current` no vacío y añadiría
        # `delimiter + value` otra vez (`C` -> `C/C`), rompiendo idempotencia.
        return current if (current == value or current.endswith(sufijo)) \
            else current + sufijo
    if operation == "Prepend":
        prefijo = value + (delimiter if current else "")
        return current if (current == value or current.startswith(prefijo)) \
            else prefijo + current
    piezas = current.split(delimiter)
    if not any(pieza == op.search for pieza in piezas):
        return current
    return delimiter.join(_first_last_all(piezas, op, operation, value))


def grupos(ops: list[TextOp]) -> list[tuple[tuple[int, int, int], list[TextOp]]]:
    """Agrupa por celda, conservando el orden de declaración dentro de cada una."""
    orden: list[tuple[int, int, int]] = []
    por_clave: dict[tuple[int, int, int], list[TextOp]] = {}
    for op in ops:
        if op.key not in por_clave:
            orden.append(op.key)
            por_clave[op.key] = []
        por_clave[op.key].append(op)
    return [(key, por_clave[key]) for key in orden]


@dataclass
class Resolucion:
    """Resultado de resolver un grupo de operaciones sobre una celda."""

    estado: str                       # "changed" | "already" | "error"
    final: str
    code: str = ""
    message: str = ""


def _guarda_ok(op: TextOp, current: str, spec, slots: list[bytes]) -> bool:
    if op.uses_hash:
        return tables.block_sha256(spec, slots, op.id) == op.expect_sha256
    ordinal = tables.slot_ordinal(spec, op.id, op.slot)
    return ordinal < len(slots) and slots[ordinal] == op.expect.encode("utf-8")


def resolver_grupo(ops: list[TextOp], current: str, spec,
                   slots: list[bytes]) -> Resolucion:
    """Resuelve las operaciones de una celda contra el estado pristino.

    Si todos los `expect` cuadran, aplica las operaciones en orden y exige que
    la composición sea idempotente. Si algún `expect` no cuadra, solo admite la
    repetición cuando **todas** las operaciones ya están satisfechas en la celda
    actual: es el camino que hace que reaplicar el mod no escriba nada sin
    relajar la guarda cuando el contenido es distinto.
    """
    if not ops:
        return Resolucion("already", current)
    try:
        guardas = [_guarda_ok(op, current, spec, slots) for op in ops]
        if all(guardas):
            final = current
            for op in ops:
                final = apply_operation(final, op)
            for op in ops:
                if apply_operation(final, op) != final:
                    return Resolucion(
                        "error", final, "mod.text_ops.idempotencia",
                        "%s no es idempotente sobre #%d id %d slot %d "
                        "(%d B -> %d B)"
                        % (op.canonical, op.table, op.id, op.slot,
                           len(current.encode("utf-8")),
                           len(final.encode("utf-8"))))
            estado = "changed" if final != current else "already"
            return Resolucion(estado, final)
        # Guarda rota: permite únicamente la repetición de una pasada ya hecha.
        if all(apply_operation(current, op) == current for op in ops):
            return Resolucion("already", current)
        primera = ops[guardas.index(False)] if False in guardas else ops[0]
        if primera.uses_hash:
            encontrado = tables.block_sha256(spec, slots, primera.id)
            mensaje = ("esperaba el bloque con sha256 %s y encontre %s "
                       "(%d slots en la celda)"
                       % (primera.expect_sha256, encontrado, len(slots)))
        else:
            ordinal = tables.slot_ordinal(spec, primera.id, primera.slot)
            encontrado = slots[ordinal] if ordinal < len(slots) else b""
            mensaje = ("esperaba un slot de %d B y encontre uno de %d B "
                       "(sha256 %s)"
                       % (len(primera.expect.encode("utf-8")), len(encontrado),
                          tables.block_sha256(spec, slots, primera.id)[:12]))
        return Resolucion("error", current, "mod.text_ops.expect", mensaje)
    except (ValueError, tables.TableError) as exc:
        return Resolucion("error", current, "mod.text_ops.schema", str(exc))


def validate_text_ops(mod, view, rep) -> None:
    """Comprueba cada celda declarada contra el contenedor, sin volcar texto."""
    for key, ops in grupos(getattr(mod, "text_ops", [])):
        tabla, id_texto, slot = key
        where = ops[0].where()
        spec = tables.get(tabla)
        if spec is None or spec.kind not in ("text", "textpool") or spec.pool_start is None:
            rep.error("mod.text_ops.table",
                      "la tabla #%d no tiene geometria de texto declarada" % tabla,
                      where)
            continue
        blob = view.payload(tabla)
        slots, _terminado = tables.parse_pool(spec, blob)
        try:
            ordinal = tables.slot_ordinal(spec, id_texto, slot)
        except tables.TableError as exc:
            rep.error("mod.text_ops.range", str(exc), where)
            continue
        if ordinal >= len(slots):
            rep.error("mod.text_ops.range",
                      "el slot %d no existe en el pool (%d slots)"
                      % (ordinal, len(slots)), where)
            continue
        try:
            current = slots[ordinal].decode("utf-8")
        except UnicodeDecodeError:
            rep.error("mod.text_ops.utf8",
                      "slot %d de #%d: %d B no son UTF-8 valido (sha256 %s)"
                      % (ordinal, tabla, len(slots[ordinal]),
                         tables.block_sha256(spec, slots, id_texto)[:12]), where)
            continue
        resultado = resolver_grupo(ops, current, spec, slots)
        if resultado.code:
            rep.error(resultado.code, resultado.message, where)
