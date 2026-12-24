"""Preferencias del builder GBSound Mixtapes (última ruta, dump y proyecto).

Se guarda un JSON pequeño en `%LOCALAPPDATA%\\GBSoundMixtapes\\prefs.json`
(al lado de la caché de audio). `GBSOUND_MIXTAPES_PREFS` permite apuntar a
otro fichero (pruebas). Las escrituras son atómicas (temporal + replace): si
el proceso se corta a medias, el fichero anterior sigue siendo válido.
"""
from __future__ import annotations

import json
import os

NOMBRE = "prefs.json"
CLAVES = ("ultimo_romfs", "ultima_carpeta", "ultimo_proyecto", "ultima_salida")


def ruta_prefs() -> str:
    return os.environ.get("GBSOUND_MIXTAPES_PREFS") or os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "GBSoundMixtapes", NOMBRE)


def cargar(ruta: str | None = None) -> dict:
    """Lee las preferencias; un fichero ausente o corrupto da `{}`."""
    ruta = ruta or ruta_prefs()
    try:
        with open(ruta, encoding="utf-8") as fh:
            datos = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(datos, dict):
        return {}
    return {k: v for k, v in datos.items()
            if k in CLAVES and isinstance(v, str) and v}


def guardar(cambios: dict | None = None, *, ruta: str | None = None, **kw) -> bool:
    """Actualiza las claves dadas conservando las demás; True si se escribió."""
    ruta = ruta or ruta_prefs()
    datos = cargar(ruta)
    for k, v in dict(cambios or {}, **kw).items():
        if k in CLAVES and isinstance(v, str) and v:
            datos[k] = v
    tmp = ruta + ".tmp"
    try:
        os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(datos, fh, indent=2, ensure_ascii=False, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, ruta)
        return True
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False
