# -*- coding: utf-8 -*-
"""t_07b3758b sonda 3 — cruce 3.0.0 <-> 2.0.1a de las 2.450 records64.

Para cada una de las 2.450: ?existe el mismo payload (sha256) en el contenedor
2.0.1a? ?en que indice? Y al reves: cuantas records64 de 2.0.1a hay.
"""
from __future__ import annotations

import collections
import hashlib
import json
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
R2 = "C:/games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs"

filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))

e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))
print("2.0.1a entradas %d  BIN %d B" % (len(e2), len(b2)))

sha2 = {}
for i, e in enumerate(e2):
    if e.raw_size == 0:
        continue
    blob = ktgl.unpack_entry(b2, e, i)
    h = hashlib.sha256(blob).hexdigest()
    sha2.setdefault(h, []).append(i)
print("2.0.1a payloads no vacios con sha: %d (unicos %d)" % (sum(len(v) for v in sha2.values()), len(sha2)))

hit = 0
hit_bytes = 0
por_indice = []
for f in filas:
    if f["sha"] in sha2:
        hit += 1
        hit_bytes += f["len"]
        por_indice.append((f["index"], sha2[f["sha"]][0], f["count"], f["stride"], f["version"], f["tail"]))
print("de las 2.450, mismo payload en 2.0.1a: %d tablas / %d B" % (hit, hit_bytes))

# ?son mismas posiciones (indice igual)?
mismo_idx = sum(1 for a, b, *_ in por_indice if a == b)
print("mismo indice en 2.0.1a: %d de %d" % (mismo_idx, len(por_indice)))
if por_indice:
    difs = collections.Counter(b - a for a, b, *_ in por_indice)
    print("desplazamiento 2.0.1a_idx - 3.0.0_idx (top 12):", difs.most_common(12))
    print("primeros 20 aciertos (3.0.0 id -> 2.0.1a id, c, s, v, t):")
    for row in por_indice[:20]:
        print("  ", row)

# que son en 2.0.1a (geometria de esos indices)
# y al reves: cuantas records64 exactas tiene 2.0.1a (mismo criterio del censo)
import struct
ids_hit = {b for _, b, *_ in por_indice}
rec2 = []
for i, e in enumerate(e2):
    if e.raw_size == 0:
        continue
    blob = ktgl.unpack_entry(b2, e, i)
    if len(blob) < 64:
        continue
    c0, c1 = struct.unpack_from("<II", blob, 0)
    if c0 == 1 and 8 + 8 * c1 == len(blob):
        continue
    if not (1 <= c0 <= 20000 and c1 in (0, 1, 2, 3) and not any(blob[8:64])):
        continue
    hits = []
    for s in range(1, 257):
        if 64 + c0 * s == len(blob):
            hits.append((s, 0))
        if 64 + c0 * s + 4 == len(blob):
            hits.append((s, 4))
    if not hits:
        continue
    rec2.append(i)
print("records64 exactas en 2.0.1a (mismo criterio): %d tablas" % len(rec2))
inter = len(ids_hit & set(rec2))
print("de los aciertos, que tambien son records64 en 2.0.1a: %d de %d" % (inter, len(ids_hit)))
