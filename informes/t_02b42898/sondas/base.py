# -*- coding: utf-8 -*-
"""Carga comun de t_02b42898 (reutiliza comun.py de t_59942542, solo lectura).

Resuelve las rutas de los dos dumps probando candidatos (build/romfs201a.txt
puede estar caducado si el dump se ha movido) e inyecta `rutas` antes de
importar comun, para no tocar los ficheros de la tarjeta anterior.
"""
import os, sys, struct, types

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
S594 = os.path.join(RAIZ, "informes", "t_59942542", "sondas")
for p in (AQUI, S594, RAIZ):
    if p not in sys.path:
        sys.path.insert(0, p)

def _hay_romfs(p):
    return os.path.isfile(os.path.join(p, "LI_C0_R.IDX")) and os.path.isfile(os.path.join(p, "LD_C0_R.BIN"))

def _romfs3():
    cands = ["C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"]
    for p in cands:
        if _hay_romfs(p):
            return p
    raise FileNotFoundError("romfs 3.0.0 no encontrado")

def _romfs2():
    cands = []
    f = os.path.join(RAIZ, "build", "romfs201a.txt")
    if os.path.isfile(f):
        cands.append(open(f).read().strip())
    cands += [
        "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs",
        "C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs",
        "C:/Proyectos/dev/Switch2/pokopia/Pokopia_v2.0.1a/updates/655360/romfs",
    ]
    for p in cands:
        if _hay_romfs(p):
            return p
    return None

_r = types.ModuleType("rutas")
setattr(_r, "R3", _romfs3())
setattr(_r, "R2", _romfs2() or "")
sys.modules["rutas"] = _r

import comun
from comun import rows3, f3, E3, D3, g3, texto_es, LANGS, nombres3, descs3, _slots_nombres

rows2 = comun.rows2 if getattr(_r, "R2") else None
f2 = comun.f2 if rows2 is not None else None

def u8(row, off):
    return row[off]

def tab(row, off):
    return f3(row, off)

def vals(off, rows=None, fn=None):
    from collections import Counter
    rows = rows3 if rows is None else rows
    fn = f3 if fn is None else fn
    return Counter(fn(r, off) for r in rows)
