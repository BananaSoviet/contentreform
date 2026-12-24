#!/usr/bin/env python3
"""Codificador BC6H opcional: helper C++ externo, invocado por subprocess.

`etcpak` no compila BC6H. Este modulo no mete codigo nativo en el wheel: llama a
un ejecutable que el usuario compila (``tools/bc6h_enc/compile.bat``, salida
``build/bc6h_enc/harness.exe``) y senala con ``PKP_BC6H_HELPER``. El binario no
se identifica por un sha256 fijo (recompilar con otra version de MSVC da otro
hash): se verifica por **conocido-vector** (known-answer test). Al primer uso se
ejecuta el helper sobre un bloque 4x4 fijo y se exige que ``enc`` devuelva los
16 B esperados y que ``dec`` los devuelva cerca de los flotantes de entrada. Un
binario ausente, roto o que no es el BC6H autorizado se rechaza con un mensaje
explicito en vez de fallar de forma silenciosa. El resultado se cachea por
(ruta, mtime_ns, tamano) mientras viva el proceso.

La fuente congelada vive en ``vendor/bc6h_enc/`` (MIT, tres avisos conservados;
procedencia y licencia en ``vendor/bc6h_enc/PROCEDENCIA.md``). No hay dependencias Python nuevas mas alla
del backend opcional ya documentado en ``pokopia/textures.py``.
"""

from __future__ import annotations

import hashlib
import os
import struct
import subprocess
import tempfile
from typing import Any

from .textures import TextureBackendMissing, TextureFormatError

#: Nombre de la variable que senala el ejecutable. Nunca una ruta fija.
ENV = "PKP_BC6H_HELPER"

#: Un bloque BC6H son 16 bytes y 16 pixeles RGBA float32 (4 floats por pixel).
BLOCK_BYTES = 16
FLOAT_BLOCK_BYTES = 16 * 4 * 4

#: Conocido-vector (bloque 4x4 sintetico, sin bytes del juego): pixel (x, y) =
#: ((x+y)/8, (x+y)/8, 0.5, 1) (degradado diagonal simetrico). Generado con el
#: helper y verificado identico en dos compilaciones (/Brepro): 16 B BC6H.
KAT_IN = b"".join(
    struct.pack("<4f", (x + y) / 8.0, (x + y) / 8.0, 0.5, 1.0)
    for y in range(4) for x in range(4))
KAT_ENC = bytes.fromhex("1e488039c51a538e3b2d71f366cc8001")
#: Error maximo admitido al decodificar KAT_ENC (el BC6H es con perdida; medido
#: 0.1055 con el helper).
KAT_MAX_ERROR = 0.15
#: Una decodificacion del vector de plano 127/255 debe dar ~0.498.
KAT_PLANO = bytes.fromhex("d039e79cf3c1731f403f942449922449")

_CACHE: dict[tuple[str, int, int], str] = {}


class BC6HHelperMissing(TextureBackendMissing):
    """No hay helper utilizable. La CLI lo traduce a exit 2."""


class BC6HHelperError(TextureFormatError):
    """El helper existe pero no supera la verificacion o no hizo su trabajo."""


def ruta_por_defecto() -> str:
    """Ruta del harness compilado en el repo: build/bc6h_enc/harness.exe.

    build/ no viaja en el repo (gitignored) ni en el wheel: es la salida de
    tools/bc6h_enc/compile.bat. Se verifica igual que el de la variable, asi
    que un binario ajeno en esa ruta se rechaza al no pasar el conocido-vector.
    """
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(raiz, "build", "bc6h_enc", "harness.exe")


def _ruta_helper() -> str:
    ruta = os.environ.get(ENV, "").strip()
    if ruta:
        if not os.path.isfile(ruta):
            raise BC6HHelperMissing(
                "%s apunta a un fichero que no existe: define la variable con la "
                "ruta del harness compilado" % ENV)
        return ruta
    defecto = ruta_por_defecto()
    if os.path.isfile(defecto):
        return defecto
    raise BC6HHelperMissing(
        "falta el compilador BC6H (formato 0x65): compila "
        "vendor/bc6h_enc/harness.cpp con MSVC (tools/bc6h_enc/compile.bat, "
        "salida build/bc6h_enc/harness.exe) o define %s con la ruta del "
        "ejecutable; el binario no viaja en el wheel" % ENV)


def _ejecutar(exe: str, modo: str, datos: bytes, esperado: int) -> bytes:
    """Llama al helper sin verificar (lo usan la KAT y `_llamar`)."""
    if len(datos) % esperado:
        raise BC6HHelperError(
            "tamano de entrada invalido para BC6H: %d B no es multiplo de %d"
            % (len(datos), esperado))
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
        if not os.path.isfile(resultado):
            raise BC6HHelperError("el helper BC6H no escribio la salida")
        with open(resultado, "rb") as fh:
            salida = fh.read()
    ratio = BLOCK_BYTES if modo == "enc" else FLOAT_BLOCK_BYTES
    if len(salida) != len(datos) // esperado * ratio:
        raise BC6HHelperError(
            "el helper devolvio %d B y se esperaban %d"
            % (len(salida), len(datos) // esperado * ratio))
    return salida


def verificar_conocido_vector(exe: str) -> None:
    """Exige que `exe` sea un BC6H funcional (conocido-vector); si no, error."""
    obtenido = _ejecutar(exe, "enc", KAT_IN, FLOAT_BLOCK_BYTES)
    if obtenido != KAT_ENC:
        raise BC6HHelperError(
            "el helper BC6H no pasa el conocido-vector: enc devolvio %s y se "
            "esperaba %s" % (obtenido.hex(), KAT_ENC.hex()))
    flotantes = struct.unpack("<64f", _ejecutar(exe, "dec", KAT_ENC, BLOCK_BYTES))
    referencia = struct.unpack("<64f", KAT_IN)
    error = max(abs(a - b) for a, b in zip(flotantes, referencia))
    if error > KAT_MAX_ERROR:
        raise BC6HHelperError(
            "el helper BC6H no pasa el conocido-vector: dec se separa %.4f "
            "(max %.4f)" % (error, KAT_MAX_ERROR))
    plano = struct.unpack("<64f", _ejecutar(exe, "dec", KAT_PLANO, BLOCK_BYTES))
    if any(abs(v - 127.0 / 255.0) > KAT_MAX_ERROR
           for i, v in enumerate(plano) if i % 4 != 3):
        raise BC6HHelperError(
            "el helper BC6H no pasa el conocido-vector: el bloque plano no "
            "decodifica a 127/255")


def _verificado() -> str:
    ruta = _ruta_helper()
    st = os.stat(ruta)
    clave = (os.path.normcase(os.path.abspath(ruta)), st.st_mtime_ns, st.st_size)
    if clave in _CACHE:
        return ruta
    verificar_conocido_vector(ruta)
    _CACHE[clave] = ruta
    return ruta


def _sha256(ruta: str) -> str:
    with open(ruta, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def available() -> bool:
    """True solo si el binario configurado existe y pasa el conocido-vector."""
    try:
        _verificado()
    except (BC6HHelperMissing, BC6HHelperError):
        return False
    return True


def status() -> dict[str, Any]:
    """Estado para diagnosticos: nunca devuelve la ruta del usuario."""
    try:
        ruta = _verificado()
    except (BC6HHelperMissing, BC6HHelperError) as exc:
        return {"available": False, "verificado": "kat", "reason": str(exc)}
    return {"available": True, "verificado": "kat", "sha256": _sha256(ruta)}


def _llamar(modo: str, datos: bytes, esperado: int) -> bytes:
    return _ejecutar(_verificado(), modo, datos, esperado)


def encode_blocks(rgba_float32: bytes) -> bytes:
    """16 pixeles RGBA float32 little-endian por bloque -> 16 B BC6H."""
    return _llamar("enc", rgba_float32, FLOAT_BLOCK_BYTES)


def decode_blocks(blocks: bytes) -> bytes:
    """16 B BC6H -> 16 pixeles RGBA float32 little-endian por bloque."""
    return _llamar("dec", blocks, BLOCK_BYTES)


__all__ = [
    "BC6HHelperError", "BC6HHelperMissing", "BLOCK_BYTES", "ENV",
    "FLOAT_BLOCK_BYTES", "KAT_ENC", "KAT_IN", "available", "decode_blocks",
    "encode_blocks", "ruta_por_defecto", "status", "verificar_conocido_vector",
]
