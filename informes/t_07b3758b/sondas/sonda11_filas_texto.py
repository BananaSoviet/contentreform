# -*- coding: utf-8 -*-
"""t_07b3758b sonda 11 — geografia de las tablas con texto (sin volcar prosa).

Para las tablas con texto: cabecera, donde empieza el texto en el cuerpo, cuantas
cadenas y prefijos; hexdump corto (32 B) de la fila 0 y 1. Los textos largos
(prosa del juego) no se imprimen: solo su longitud.
"""
from __future__ import annotations

import json
import os
import re
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
fams = json.load(open(os.path.join(AQUI, "sonda13_familias.json"), encoding="utf-8"))["tipos"]
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))
byid = {f["index"]: f for f in filas}

ID_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_\.\-]{3,}$")
for f in filas:
    i = f["index"]
    if fams[str(i)] not in ("cadena", "pool4"):
        continue
    blob = ktgl.unpack_entry(b3, e3[i], i)
    x = blob[64:]
    ms = [(m.start(), m.group().decode("utf-8", "replace"))
          for m in re.finditer(rb"[\x20-\x7e]{5,}", x)]
    ids = [(o, s) for o, s in ms if ID_RE.match(s) and len(s) <= 45]
    t = x.decode("utf-8", "ignore")
    cjk = sum(1 for ch in t if ord(ch) > 0x2e80)
    print("#%-5d c=%-5d s=%-3d v=%d t=%d len=%-6d texto@%-5s cadenas=%-4d ids=%-3d cjk=%d"
          % (i, f["count"], f["stride"], f["version"], f["tail"], f["len"],
             ms[0][0] if ms else "-", len(ms), len(ids), cjk))
    if ids:
        pref = sorted({s.split("_")[0] for _, s in ids})
        print("      prefijos de identificador: %s  ejemplos: %s"
              % (pref[:6], [s[:30] for _, s in ids[:3]]))
