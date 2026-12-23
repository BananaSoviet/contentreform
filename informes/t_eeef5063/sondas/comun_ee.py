# -*- coding: utf-8 -*-
"""Carga comun de t_eeef5063 (solo lectura) + lectores de segmentos NSO 3.0.0."""
import json, os, struct, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")
SA = os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas")
for p in (SA, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)
from comun_aa import (p3, p2, v3, v2, t47, t48, t46, t41, t43, t44,
                      rows3, rows2, N, u8, u16, u32, s16)  # noqa: F401
from comun_aa import viva, f3, g3, g2, nombre, desc, tabla  # noqa: F401


def seg(nombre):
    return open(os.path.join(NSO, nombre + ".bin"), "rb").read()


_SEG = {}


def va_leer(va, n):
    if not _SEG:
        info = seg_info()
        for s in ("text", "rodata", "data"):
            base = [x["base"] for x in info["segments"] if x["name"] == s][0]
            _SEG[s] = (base, seg(s))
    for s, (base, d) in _SEG.items():
        if base <= va < base + len(d):
            return d[va - base: va - base + n]
    raise ValueError("VA %#x fuera" % va)


def seg_info():
    return json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
