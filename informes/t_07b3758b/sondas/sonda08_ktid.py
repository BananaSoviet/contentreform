# -*- coding: utf-8 -*-
"""t_07b3758b sonda 8 — ?los hashes de las filas son ktid de kidstypeinfodb?

Carga los Name.Hash de kidstypeinfodb.yml (fdata_dump, lectura) y barre los u32
de las 2.450 tablas records64 3.0.0 por coincidencias. Tambien prueba u64
(hash doble) y valores de 4 bytes no alineados solo si hace falta.
"""
from __future__ import annotations

import collections
import json
import os
import re
import struct
import sys

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, RAIZ)
from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
YML = r"C:/Proyectos/dev/pokopia-tools/build/t_2097af8d/kidstypeinfodb.yml"
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"

txt = open(YML, encoding="utf-8").read()
pat = re.compile(r"LocalName: (.*)\n\s+FullName: (.*)\n\s+Hash: 0x([0-9A-Fa-f]+)")
h2n = {}
for ln, fn, h in pat.findall(txt):
    h2n.setdefault(int(h, 16), fn.strip() or ln.strip())
print("tipos en kidstypeinfodb.yml: %d (hashes unicos %d)" % (len(h2n), len(h2n)))
# hashes de propiedades tambien
props = set(int(h, 16) for h in re.findall(r"Hash: 0x([0-9A-Fa-f]+)", txt))
print("hashes totales (tipos+props) en el yml: %d" % len(props))

filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))

tot_u32 = 0
tot_hit = 0
tablas_con_hit = []
por_tabla = []
for f in filas:
    i = f["index"]
    blob = ktgl.unpack_entry(b3, e3[i], i)
    rows = blob[64:64 + f["count"] * f["stride"]]
    cnt = 0
    nh = 0
    vals = collections.Counter()
    s = f["stride"]
    # u32 alineados al inicio de cada fila y a +4 dentro si stride %4==0
    pasos = range(0, s - 3, 4) if s % 4 == 0 else range(0, s - 3)
    for r in range(f["count"]):
        base = r * s
        if base + s > len(rows):
            break
        for o in pasos:
            v = struct.unpack_from("<I", rows, base + o)[0]
            cnt += 1
            if v in h2n:
                nh += 1
                vals[h2n[v]] += 1
    tot_u32 += cnt
    tot_hit += nh
    if nh:
        tablas_con_hit.append((nh, cnt, i, f["count"], f["stride"], vals.most_common(5)))
    por_tabla.append((nh, i, cnt))

tablas_con_hit.sort(reverse=True)
print("u32 examinados: %d ; coinciden con nombre de tipo: %d (%.4f %%)"
      % (tot_u32, tot_hit, 100.0 * tot_hit / max(1, tot_u32)))
print("tablas con >=1 coincidencia: %d de %d" % (len(tablas_con_hit), len(filas)))
print("tablas con >=20%% de filas con coincidencia:")
for nh, cnt, i, c, s, top in tablas_con_hit[:30]:
    print("  #%-5d c=%-5d s=%-3d hits=%-6d / %-7d (%.1f%%)  %s"
          % (i, c, s, nh, cnt, 100.0 * nh / max(1, cnt), top[:3]))
