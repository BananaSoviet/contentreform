# -*- coding: utf-8 -*-
"""t_07b3758b sonda 10 — las 2.450 tablas con texto: que dicen sus cadenas."""
from __future__ import annotations

import collections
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
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))

for f in sorted(filas, key=lambda x: x["index"]):
    i = f["index"]
    blob = ktgl.unpack_entry(b3, e3[i], i)
    body = blob[64:]
    ss = re.findall(rb"[\x20-\x7e]{5,}", body)
    txt = [s.decode() for s in ss]
    # filtrar ruido: cadenas sin ninguna letra o con <4 alfanuméricos seguidos
    good = [t for t in txt if len(re.findall(r"[A-Za-z0-9_]{4,}", t))]
    if not good:
        continue
    d = collections.Counter(good)
    print("#%-5d c=%-5d s=%-3d v=%d t=%d len=%-6d cadenas=%d (buenas %d)"
          % (i, f["count"], f["stride"], f["version"], f["tail"], f["len"], len(txt), len(good)))
    for t, n in d.most_common(6):
        print("      %3dx %r" % (n, t[:110]))
