# -*- coding: utf-8 -*-
"""compilar.py — compila demo/isla_entrada.c a build/t_54d705f5/isla_entrada.dll.

Reutiliza el mismo camino que tools/update_runtime/build.py (MSVC BuildTools +
vcvars64.bat + la SDK 0.12.3 cacheada en build/runtime/sdk). No instala nada.
"""
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, os.path.join(KIT, "tools", "update_runtime"))
import build as ub  # noqa: E402  (tools/update_runtime/build.py)

SALIDA = os.path.join(KIT, "build", "t_54d705f5")
FUENTE = os.path.join(AQUI, "isla_entrada.c")

vcvars = ub.vcvars64(None)
sdk = os.path.join(KIT, "build", "runtime", "sdk")   # contiene modtopia/modtopia.h
os.makedirs(SALIDA, exist_ok=True)
dll = os.path.join(SALIDA, "isla_entrada.dll")
t0 = time.time()
ub._cl(vcvars, '/nologo /O2 /W3 /I "%s" /LD "%s" /Fo"%s\\\\" /Fe"%s"' % (
    sdk.replace("\\", "/"), FUENTE.replace("\\", "/"),
    os.path.join(SALIDA, "obj").replace("\\", "/"), dll.replace("\\", "/")), SALIDA)
dt = time.time() - t0
print("ok  dll=%s  bytes=%d  segundos=%.1f" % (dll, os.path.getsize(dll), dt))
print("sha256=%s" % ub._sha256(dll))
