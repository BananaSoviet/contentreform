"""Empaqueta el builder GBSound Mixtapes como programa autocontenido de Windows.

Lo que sale es una carpeta `GBSoundMixtapes/` con `GBSoundMixtapes.exe` (sin
consola) y todo lo que necesita dentro: Python 3.11, tkinter, numpy, Pillow,
imagecodecs (decodificador de texturas BCn del dump) y ffmpeg (conversión de
audio). El usuario final no instala ni actualiza nada: tener Recompia y abrir
el programa.

Uso (desde la raíz del repo):

    python tools/mixtapes/empaquetar.py                 # deja build/builder-exe/GBSoundMixtapes/
    python tools/mixtapes/empaquetar.py --zip           # además el .zip para la release
    python tools/mixtapes/empaquetar.py --python C:/.../python.exe --salida D:/dist

Reproduce el entorno con `uv`: crea un venv 3.11 en `build/builder-venv` (si
no existe) e instala las versiones fijadas de ABAJO. No toca el Python del
usuario ni el repo (todo lo que escribe va a `build/`, que es gitignored).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NOMBRE = "GBSoundMixtapes"
#: Versiones medidas en la construcción APTO de la ronda 3 (Windows x64, 3.11).
REQUISITOS = [
    "numpy==2.4.6",
    "pillow==13.0.0",
    "imagecodecs==2026.3.6",
    "imageio-ffmpeg==0.8.2",
    "pyinstaller==6.22.3",
]
ENTRADA = os.path.join("tools", "mixtapes", "app.py")


def _sha256(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for trozo in iter(lambda: fh.read(1 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def _tam(ruta: str) -> int:
    if os.path.isfile(ruta):
        return os.path.getsize(ruta)
    total = 0
    for base, _dirs, ficheros in os.walk(ruta):
        for f in ficheros:
            total += os.path.getsize(os.path.join(base, f))
    return total


def _run(orden: list[str], **kw) -> None:
    print("$", " ".join(orden), flush=True)
    r = subprocess.run(orden, **kw)
    if r.returncode != 0:
        raise SystemExit("falló (%d): %s" % (r.returncode, " ".join(orden)))


def preparar_entorno(venv: str, python: str | None, sin_instalar: bool) -> str:
    """Crea el venv 3.11 del build (si falta) y devuelve su python.exe."""
    py_venv = os.path.join(venv, "Scripts", "python.exe")
    if not os.path.isfile(py_venv):
        uv = shutil.which("uv")
        if not uv:
            raise SystemExit("falta `uv` para crear el venv del build (o pasa --venv ya hecho)")
        orden = [uv, "venv", "--python", python or "3.11", venv.replace("\\", "/")]
        _run(orden)
    if not sin_instalar:
        uv = shutil.which("uv")
        if uv:
            _run([uv, "pip", "install", "--python", py_venv.replace("\\", "/")] + REQUISITOS)
        else:
            _run([py_venv, "-m", "pip", "install"] + REQUISITOS)
    return py_venv


def _ffmpeg_del_venv(py_venv: str) -> str:
    """Ruta del ffmpeg que trae la rueda de imageio-ffmpeg."""
    codigo = "import imageio_ffmpeg, sys; sys.stdout.write(imageio_ffmpeg.get_ffmpeg_exe())"
    r = subprocess.run([py_venv, "-c", codigo], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(r.stdout.strip()):
        raise SystemExit("no se encontró el ffmpeg de imageio-ffmpeg: %s" % r.stderr[-300:])
    return r.stdout.strip()


def empaquetar(py_venv: str, salida: str, trabajo: str) -> str:
    """Lanza PyInstaller y devuelve la ruta del .exe."""
    os.makedirs(salida, exist_ok=True)
    os.makedirs(trabajo, exist_ok=True)
    ffmpeg_src = _ffmpeg_del_venv(py_venv)
    ffmpeg_tmp = os.path.join(trabajo, "ffmpeg.exe")
    shutil.copyfile(ffmpeg_src, ffmpeg_tmp)
    orden = [
        py_venv, "-m", "PyInstaller",
        "--noconfirm", "--clean", "--windowed",
        "--name", NOMBRE,
        "--distpath", salida,
        "--workpath", trabajo,
        "--specpath", trabajo,
        "--paths", RAIZ,
        "--add-binary", "%s;." % ffmpeg_tmp,
        # imagecodecs carga cada códec (BCn, PNG…) como extensión aparte y bajo
        # demanda: si no se nombran, PyInstaller no las mete y el .exe falla
        # dentro con «could not import name 'BCN' from 'imagecodecs'».
        "--hidden-import", "imagecodecs",
        "--hidden-import", "imagecodecs._bcn",
        "--hidden-import", "imagecodecs._shared",
        "--hidden-import", "imagecodecs._shared_cython",
        "--hidden-import", "imagecodecs._png",
        "--hidden-import", "PIL.ImageTk",
        "--hidden-import", "PIL.ImageGrab",
        "--exclude-module", "pytest",
        "--exclude-module", "matplotlib",
        "--exclude-module", "scipy",
        os.path.join(RAIZ, ENTRADA).replace("\\", "/"),
    ]
    _run(orden)
    exe = os.path.join(salida, NOMBRE, NOMBRE + ".exe")
    if not os.path.isfile(exe):
        raise SystemExit("PyInstaller no dejó %s" % exe)
    # los avisos de ffmpeg: dejar constancia de su origen
    with open(os.path.join(trabajo, "ffmpeg_origen.txt"), "w", encoding="utf-8") as fh:
        fh.write("%s\nsha256 %s\nbytes %d\n" % (ffmpeg_src, _sha256(ffmpeg_tmp),
                                                os.path.getsize(ffmpeg_tmp)))
    return exe


def crear_zip(carpeta: str, zip_ruta: str) -> str:
    with zipfile.ZipFile(zip_ruta, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for base, dirs, ficheros in os.walk(carpeta):
            for f in ficheros:
                completa = os.path.join(base, f)
                rel = os.path.relpath(completa, os.path.dirname(carpeta))
                z.write(completa, rel.replace("\\", "/"))
    return zip_ruta


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Empaqueta GBSound Mixtapes como .exe de Windows")
    ap.add_argument("--python", default="", help="python 3.11 para el venv (uv venv --python)")
    ap.add_argument("--venv", default=os.path.join(RAIZ, "build", "builder-venv"))
    ap.add_argument("--salida", default=os.path.join(RAIZ, "build", "builder-exe"))
    ap.add_argument("--trabajo", default=os.path.join(RAIZ, "build", "builder-exe-trabajo"))
    ap.add_argument("--sin-instalar", action="store_true",
                    help="no reinstalar requisitos en el venv (reutiliza el que haya)")
    ap.add_argument("--zip", action="store_true", help="crear también el .zip para la release")
    a = ap.parse_args(argv)
    t0 = time.time()
    py_venv = preparar_entorno(a.venv, a.python or None, a.sin_instalar)
    exe = empaquetar(py_venv, a.salida, a.trabajo)
    carpeta = os.path.dirname(exe)
    resumen = {"exe": exe, "carpeta": carpeta, "bytes_carpeta": _tam(carpeta),
               "bytes_exe": os.path.getsize(exe), "sha256_exe": _sha256(exe),
               "segundos": round(time.time() - t0, 1)}
    if a.zip:
        zip_ruta = os.path.join(a.salida, "%s-1.0.0-win64.zip" % NOMBRE)
        if os.path.exists(zip_ruta):
            os.remove(zip_ruta)
        crear_zip(carpeta, zip_ruta)
        resumen.update({"zip": zip_ruta, "bytes_zip": os.path.getsize(zip_ruta),
                        "sha256_zip": _sha256(zip_ruta)})
    with open(os.path.join(a.salida, "empaquetado.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, ensure_ascii=False, indent=2)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
