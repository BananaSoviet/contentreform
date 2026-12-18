"""Resolución del `field` de un `[[set]]` contra `tables/<id>.toml` (F19 §3).

Un `set` por nombre no adivina su dirección: el esquema del paquete declara
`offset` y `type`. El mismo resolver lo usan el loader (para poder aplicar),
`validate` (para comprobar la geometría) y `unpack --diff` (para explicar la
celda). Formato aceptado, el mismo que ya aceptaba `unpack`: `[[fields]]` o
`[fields.<nombre>]`, con `name`, `offset` y `type`.

`field` nombra una **columna** de la ficha, nunca un objeto: la fila siempre se
declara con `row` (D-043, NO REPLICABLE el mapeo de nombres a ids).
"""

from __future__ import annotations

import os
import tomllib

from .errors import ModError


def desde_carpeta(raiz: str):
    """Lector de esquemas dentro de una carpeta de mod."""
    def leer(rel: str) -> bytes:
        with open(os.path.join(raiz, rel.replace("/", os.sep)), "rb") as fh:
            return fh.read()
    return leer


def desde_zip(zf):
    """Lector de esquemas dentro de un `.pkmod` abierto."""
    def leer(rel: str) -> bytes:
        return zf.read(rel)                  # KeyError si no está
    return leer


def resolver(leer, tabla: int, campo: str) -> dict:
    """Devuelve la declaración del campo o lanza `ModError` con código `field`."""
    rel = "tables/%d.toml" % tabla
    try:
        datos = leer(rel)
    except KeyError:
        raise ModError("el campo %r exige %s en el paquete" % (campo, rel),
                       code="field") from None
    except OSError as exc:
        raise ModError("no se pudo leer %s: %s" % (rel, exc), code="field") from None
    try:
        doc = tomllib.loads(datos.decode("utf-8"))
    except (UnicodeError, tomllib.TOMLDecodeError) as exc:
        raise ModError("no se pudo leer %s: %s" % (rel, exc), code="field") from None
    campos = doc.get("fields") or []
    if isinstance(campos, dict):
        encontrado = campos.get(campo)
    else:
        encontrado = next((c for c in campos
                           if isinstance(c, dict) and c.get("name") == campo), None)
    if not isinstance(encontrado, dict):
        raise ModError("tables/%d.toml no declara el campo %r" % (tabla, campo),
                       code="field")
    return encontrado
