#!/usr/bin/env python3
"""Codificador BC6H opcional: helper C++ externo, invocado por subprocess.

`etcpak` no compila BC6H. Este modulo no mete codigo nativo en el wheel: llama a
un ejecutable que el usuario compila y senala con ``PKP_BC6H_HELPER``. El
binario se identifica por SHA-256 contra la constante de este fichero; un
binario ausente, modificado o de otra compilacion se rechaza con un mensaje
explicito en vez de fallar de forma silenciosa.

La fuente congelada vive en ``vendor/bc6h_enc/`` (MIT, tres avisos conservados;
procedencia y hashes en ``PROCEDENCIA.md``). No hay dependencias Python nuevas
mas alla del backend opcional ya documentado en ``pokopia/textures.py``.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import tempfile
from typing import Any

from .textures import TextureBackendMissing, TextureFormatError

#: Nombre de la variable que senala el ejecutable. Nunca una ruta fija.
ENV = "PKP_BC6H_HELPER"

#: SHA-256 del ``harness.exe`` compilado para esta integracion. Recompilar
#: produce otro binario: hay que cambiar esta constante de forma explicita.
HELPER_SHA256 = "764cadba38017c1f59dbb0ae596d9f898d5734fac0c02c7c9a17055c40a80f0b"

#: Un bloque BC6H son 16 bytes y 16 pixeles RGBA float32 (4 floats por pixel).
BLOCK_BYTES = 16
FLOAT_BLOCK_BYTES = 16 * 4 * 4


class BC6HHelperMissing(TextureBackendMissing):
    """No hay helper utilizable. La CLI lo traduce a exit 2."""


class BC6HHelperError(TextureFormatError):
    """El helper existe pero no es el autorizado o no hizo su trabajo."""


def _ruta_helper() -> str:
    ruta = os.environ.get(ENV, "").strip()
    if not ruta:
        raise BC6HHelperMissing(
            "falta el compilador BC6H (formato 0x65): compila "
            "vendor/bc6h_enc/harness.cpp con MSVC y define %s con la ruta del "
            "ejecutable; el binario no viaja en el wheel" % ENV)
    if not os.path.isfile(ruta):
        raise BC6HHelperMissing(
            "%s apunta a un fichero que no existe: define la variable con la "
            "ruta del harness compilado" % ENV)
    return ruta


def _verificado() -> str:
    ruta = _ruta_helper()
    with open(ruta, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    if digest != HELPER_SHA256:
        raise BC6HHelperError(
            "sha256 del helper BC6H incorrecto: se esperaba %s y el fichero "
            "tiene %s; recompila o restaura el binario autorizado"
            % (HELPER_SHA256, digest))
    return ruta


def available() -> bool:
    """True solo si el binario configurado existe y pasa la verificacion."""
    try:
        _verificado()
    except (BC6HHelperMissing, BC6HHelperError):
        return False
    return True


def status() -> dict[str, Any]:
    """Estado para diagnosticos: nunca devuelve la ruta del usuario."""
    try:
        _verificado()
    except BC6HHelperMissing as exc:
        return {"available": False, "sha256": HELPER_SHA256, "reason": str(exc)}
    except BC6HHelperError as exc:
        return {"available": False, "sha256": HELPER_SHA256, "reason": str(exc)}
    return {"available": True, "sha256": HELPER_SHA256}


def _llamar(modo: str, datos: bytes, esperado: int) -> bytes:
    if len(datos) % esperado:
        raise BC6HHelperError(
            "tamano de entrada invalido para BC6H: %d B no es multiplo de %d"
            % (len(datos), esperado))
    exe = _verificado()
    salida: bytes
    with tempfile.TemporaryDirectory(prefix="pkp-bc6h-") as temporal:
        entrada = os.path.join(temporal, "in.bin")
        resultado = os.path.join(temporal, "out.bin")
        with open(entrada, "wb") as fh:
            fh.write(datos)
        try:
            proc = subprocess.run(
                [exe, modo, entrada, resultado], cwd=temporal,
                capture_output=True, text=True, timeout=300, check=False)
        except OSError as exc:
            raise BC6HHelperError("no se pudo ejecutar el helper BC6H: %s" % exc) from None
        except subprocess.TimeoutExpired:
            raise BC6HHelperError("el helper BC6H tardo demasiado (300 s)") from None
        if proc.returncode:
            raise BC6HHelperError(
                "helper BC6H devolvio %d: %s %s"
                % (proc.returncode, proc.stdout.strip(), proc.stderr.strip()))
        with open(resultado, "rb") as fh:
            salida = fh.read()
    ratio = BLOCK_BYTES if modo == "enc" else FLOAT_BLOCK_BYTES
    if len(salida) != len(datos) // esperado * ratio:
        raise BC6HHelperError(
            "el helper devolvio %d B y se esperaban %d"
            % (len(salida), len(datos) // esperado * ratio))
    return salida


def encode_blocks(rgba_float32: bytes) -> bytes:
    """16 pixeles RGBA float32 little-endian por bloque -> 16 B BC6H."""
    return _llamar("enc", rgba_float32, FLOAT_BLOCK_BYTES)


def decode_blocks(blocks: bytes) -> bytes:
    """16 B BC6H -> 16 pixeles RGBA float32 little-endian por bloque."""
    return _llamar("dec", blocks, BLOCK_BYTES)


__all__ = [
    "BC6HHelperError", "BC6HHelperMissing", "BLOCK_BYTES", "ENV",
    "FLOAT_BLOCK_BYTES", "HELPER_SHA256", "available", "decode_blocks",
    "encode_blocks", "status",
]
