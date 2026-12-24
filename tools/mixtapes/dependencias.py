"""Piezas externas del builder (gráficos de texturas y ffmpeg) y cómo recuperarlas.

El builder usa dos cosas que no vienen en la librería estándar de Python:

  numpy + imagecodecs  -> decodifican las texturas BC1/BC3/BC4/BC5/BC6H/BC7 del
                          dump para pintar los iconos del catálogo
  ffmpeg               -> convierte canciones que no son WAV PCM16 48 kHz estéreo

El programa empaquetado (`.exe` de Windows) las lleva dentro; al ejecutarse en
modo congelado (`sys.frozen`) se buscan primero dentro del propio paquete. Al
ejecutar el fuente desde el repo (`python tools/mixtapes/app.py`) pueden vivir
en `<repo>/tools/mixtapes/_libs` o en `%LOCALAPPDATA%\\GBSoundMixtapes\\libs`,
y si faltan el builder ofrece instalarlas ahí (`instalar_imagecodecs`).
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

#: Variable de entorno para apuntar a una carpeta de librerías concreta.
VAR_LIBS = "GBSOUND_LIBS"


def congelado() -> bool:
    """True si corremos dentro del ejecutable empaquetado."""
    return bool(getattr(sys, "frozen", False))


def ruta_local() -> str:
    """Carpeta de trabajo del builder en este usuario."""
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    return os.path.join(base, "GBSoundMixtapes")


def dirs_libs() -> list[str]:
    """Carpetas donde puede vivir numpy/imagecodecs, en orden de preferencia."""
    dirs: list[str] = []
    env = os.environ.get(VAR_LIBS)
    if env:
        dirs.append(env)
    if congelado():
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        dirs.append(os.path.join(base, "libs"))
        dirs.append(os.path.join(os.path.dirname(sys.executable), "libs"))
    else:
        aqui = os.path.dirname(os.path.abspath(__file__))
        dirs.append(os.path.join(aqui, "_libs"))
        dirs.append(os.path.join(ruta_local(), "libs"))
    return dirs


def _importable(nombre: str) -> bool:
    try:
        __import__(nombre)
        return True
    except Exception:  # noqa: BLE001 — solo se informa
        return False


def asegurar_backend() -> dict:
    """Añade las carpetas de librerías conocidas a `sys.path` y dice qué hay.

    Devuelve `{"numpy", "imagecodecs", "PIL", "ffmpeg", "frozen"}`. No instala
    nada: eso lo decide la ventana (`instalar_imagecodecs`).
    """
    anadidas = []
    for d in dirs_libs():
        if os.path.isdir(d) and d not in sys.path:
            sys.path.insert(0, d)
            anadidas.append(d)
    if anadidas:
        import importlib  # noqa: PLC0415
        importlib.invalidate_caches()
    return estado()


def estado() -> dict:
    return {"numpy": _importable("numpy"),
            "imagecodecs": _importable("imagecodecs"),
            "PIL": _importable("PIL"),
            "ffmpeg": ffmpeg_exe(),
            "frozen": congelado()}


def backend_iconos_ok(est: dict | None = None) -> bool:
    """True si se pueden decodificar las texturas (numpy + imagecodecs)."""
    est = est or estado()
    return bool(est.get("numpy") and est.get("imagecodecs"))


def ffmpeg_exe() -> str | None:
    """Ruta de ffmpeg: el empaquetado con el programa, el del entorno o el de PATH."""
    env = os.environ.get("GBSOUND_FFMPEG")
    if env and os.path.isfile(env):
        return env
    candidatos: list[str] = []
    if congelado():
        base = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
        candidatos += [os.path.join(base, "ffmpeg.exe"),
                       os.path.join(os.path.dirname(sys.executable), "ffmpeg.exe")]
    else:
        aqui = os.path.dirname(os.path.abspath(__file__))
        candidatos.append(os.path.join(aqui, "ffmpeg.exe"))
    for c in candidatos:
        if os.path.isfile(c):
            return c
    return shutil.which("ffmpeg")


def instalar_imagecodecs() -> tuple[bool, str]:
    """Instala imagecodecs en la carpeta de librerías del usuario.

    Solo se usa cuando el builder corre desde el fuente y falta el paquete (el
    ejecutable empaquetado ya lo lleva dentro). Devuelve (ok, salida).
    """
    if congelado():
        return False, "El programa empaquetado ya lleva los gráficos de texturas."
    destino = os.path.join(ruta_local(), "libs")
    os.makedirs(destino, exist_ok=True)
    # si numpy ya está, solo hace falta imagecodecs (no se duplica numpy)
    extra = ["--no-deps"] if _importable("numpy") else []
    uv = shutil.which("uv")
    if uv:
        orden = [uv, "pip", "install", "--python", sys.executable,
                 "--target", destino] + extra + ["imagecodecs"]
    else:
        orden = ([sys.executable, "-m", "pip", "install", "--target", destino]
                 + extra + ["imagecodecs"])
    try:
        r = subprocess.run(orden, capture_output=True, text=True, timeout=600)
    except Exception as exc:  # noqa: BLE001 — se cuenta al usuario
        return False, "No se pudo lanzar la instalación: %s" % exc
    salida = ((r.stdout or "") + (r.stderr or "")).strip()
    if r.returncode != 0:
        return False, salida[-800:] or "La instalación falló."
    asegurar_backend()
    if backend_iconos_ok():
        return True, salida[-400:]
    return False, "La instalación terminó pero imagecodecs sigue sin cargar."
