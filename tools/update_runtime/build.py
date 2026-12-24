"""Compila el componente de Update de ContentReForm (`update_runtime.c`).

Salidas (en `build/runtime/`, no se guardan en el repo):

* `update_runtime.dll` — el mod de codigo Modtopia (`bin/windows-x64/mod.dll`
  dentro del `.pkmod`; exporta `mod_init` y `modtopia_api_version`);
* `update_runtime_sim.exe` — la misma logica pura con un host de mentira para
  la prueba en frio (`sim.c`; no necesita la SDK).

La SDK de Modtopia (`modtopia/modtopia.h`, MIT) se baja del tag exacto que
trae la instalacion de Recompia (`modtopia/runtime.json` = v0.12.3) y se
comprueba su sha256; el `build/` no se publica.

Uso:  python3.11 tools/update_runtime/build.py [--bases <ruta a VC/Auxiliary/Build>]
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(RAIZ, "build", "runtime")
SDK_TAG = "v0.12.3"
SDK_URL = ("https://raw.githubusercontent.com/Dittobyte/modtopia/%s/sdk/include/"
           "modtopia/modtopia.h" % SDK_TAG)
#: sha256 de sdk/include/modtopia/modtopia.h en el tag v0.12.3.
SDK_SHA256 = "61302aaaef52fcb3773e83bdcd02de61976fe3bcc8c41741f763888fca629d0c"
VCVARS_CANDIDATOS = (
    r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build",
    r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build",
    r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build",
    r"C:\Program Files\Microsoft Visual Studio\2022\Enterprise\VC\Auxiliary\Build",
)
VSWHERE = r"C:\Program Files (x86)\Microsoft Visual Studio\Installer\vswhere.exe"


def _sha256(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def vcvars64(bases: str | None = None) -> str:
    """Ruta de `vcvars64.bat` (MSVC BuildTools u otra edicion de VS 2022)."""
    candidatos = []
    if bases:
        candidatos.append(bases)
    if os.path.isfile(VSWHERE):
        try:
            out = subprocess.run([VSWHERE, "-latest", "-products", "*", "-property",
                                  "installationPath"], capture_output=True, text=True,
                                 timeout=60)
            for linea in out.stdout.splitlines():
                linea = linea.strip()
                if linea:
                    candidatos.append(os.path.join(linea, "VC", "Auxiliary", "Build"))
        except (OSError, subprocess.SubprocessError):
            pass
    candidatos.extend(VCVARS_CANDIDATOS)
    for carpeta in candidatos:
        ruta = os.path.join(carpeta, "vcvars64.bat")
        if os.path.isfile(ruta):
            return ruta
    raise SystemExit("no encuentro vcvars64.bat: pasa --bases <VC/Auxiliary/Build>")


def sdk_header() -> str:
    """`modtopia.h` en `build/runtime/sdk/modtopia/modtopia.h` (descarga y verifica)."""
    destino = os.path.join(SALIDA, "sdk", "modtopia", "modtopia.h")
    if os.path.isfile(destino) and _sha256(destino) == SDK_SHA256:
        return destino
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    print("bajando la SDK de Modtopia %s: %s" % (SDK_TAG, SDK_URL))
    with urllib.request.urlopen(SDK_URL, timeout=120) as r:
        datos = r.read()
    if hashlib.sha256(datos).hexdigest() != SDK_SHA256:
        raise SystemExit("la SDK bajada no es la del tag %s (sha256 no cuadra)" % SDK_TAG)
    with open(destino, "wb") as fh:
        fh.write(datos)
    return destino


def _cl(vcvars: str, argumentos: str, cwd: str) -> None:
    """`call vcvars64.bat && cl <argumentos>` via un .bat temporal (comillas de cmd)."""
    orden = os.path.join(cwd, "_cl.bat")
    with open(orden, "w", encoding="ascii", newline="\r\n") as fh:
        fh.write("@echo off\r\ncall \"%s\" >nul\r\ncl %s\r\n" % (vcvars, argumentos))
    res = subprocess.run(["cmd", "/c", orden], cwd=cwd, capture_output=True, text=True)
    try:
        os.remove(orden)
    except OSError:
        pass
    if res.returncode != 0:
        sys.stderr.write(res.stdout + "\n" + res.stderr + "\n")
        raise SystemExit("cl fallo (%d)" % res.returncode)


def compilar(bases: str | None = None) -> dict:
    os.makedirs(SALIDA, exist_ok=True)
    vcvars = vcvars64(bases)
    header = sdk_header()
    incluir = os.path.dirname(os.path.dirname(header))
    fuente_dll = os.path.join(AQUI, "update_runtime.c")
    fuente_sim = os.path.join(AQUI, "sim.c")
    dll = os.path.join(SALIDA, "update_runtime.dll")
    sim = os.path.join(SALIDA, "update_runtime_sim.exe")
    temporal = os.path.join(SALIDA, "obj")
    os.makedirs(temporal, exist_ok=True)
    comun = "/nologo /O2 /W3 /D_CRT_SECURE_NO_WARNINGS"
    _cl(vcvars, "%s /I \"%s\" /LD \"%s\" /Fo\"%s\\\\\" /Fe:\"%s\""
        % (comun, incluir, fuente_dll, temporal, dll), temporal)
    _cl(vcvars, "%s \"%s\" /Fo\"%s\\\\\" /Fe:\"%s\""
        % (comun, fuente_sim, temporal, sim), temporal)
    shutil.rmtree(temporal, ignore_errors=True)
    return {"vcvars": vcvars, "sdk": header, "dll": dll, "dll_sha256": _sha256(dll),
            "dll_bytes": os.path.getsize(dll), "sim": sim,
            "sim_sha256": _sha256(sim), "sim_bytes": os.path.getsize(sim)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--bases", help="carpeta con vcvars64.bat (VC/Auxiliary/Build)")
    args = ap.parse_args()
    res = compilar(args.bases)
    for clave, valor in res.items():
        print("%s: %s" % (clave, valor))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
