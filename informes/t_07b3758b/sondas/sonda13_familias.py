# -*- coding: utf-8 -*-
"""t_07b3758b sonda 13 — familias de las 2.450 records64 3.0.0.

Clasifica por forma del cuerpo:
  - pool: cuerpo = tabla de desplazamientos + cadenas (detecta offsets u32/u64
    validos al principio y texto NUL-separado).
  - constante: todas las filas iguales (o count=1).
  - filas: resto (registros de ancho fijo).
Ademas: duplicados exactos, bloques de 9 con payload identico, tramos de ids.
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
R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))


def getbody(i, f):
    blob = ktgl.unpack_entry(b3, e3[i], i)
    return blob[64:64 + f["count"] * f["stride"]]


def texto(body):
    asc = sum(1 for m in re.finditer(rb"[\x20-\x7e]{4,}", body))
    try:
        t = body.decode("utf-8", "ignore")
    except Exception:
        t = ""
    cjk = sum(1 for ch in t if ord(ch) > 0x2E80)
    return asc, cjk


def offsets_ok(body, n, w):
    if len(body) < n * w:
        return False
    vals = struct.unpack_from("<%d%s" % (n, "I" if w == 4 else "Q"), body, 0)
    # desplazamientos dentro del cuerpo, monotonicos no decrecientes y >= n*w o 0
    if not all(0 <= v <= len(body) for v in vals):
        return False
    nz = [v for v in vals if v]
    if len(nz) < 2:
        return False
    return all(nz[i] <= nz[i + 1] for i in range(len(nz) - 1)) and nz[-1] >= n * w


tipos = {}
stats = collections.Counter()
bytes_por = collections.Counter()
detalle_pool = []
for f in filas:
    i = f["index"]
    c, s = f["count"], f["stride"]
    body = getbody(i, f)
    asc, cjk = texto(body)
    n_str = len(re.findall(rb"[\x20-\x7e]{4,}", body)) + cjk // 4
    tipo = "filas"
    if c == 1:
        tipo = "constante"
    elif all(body[r * s:(r + 1) * s] == body[:s] for r in range(c)):
        tipo = "constante"
    if n_str:
        # ?pool de cadenas?
        pool = "cadena"
        for w in (4, 8, 12):
            if c * w < len(body) and offsets_ok(body, c, w if w != 12 else 4):
                pool = "pool%d" % w
                break
        tipo = pool
        detalle_pool.append((i, c, s, f["version"], f["tail"], pool, asc, cjk))
    tipos[i] = tipo
    stats[tipo] += 1
    bytes_por[tipo] += f["len"]

print("familias por forma del cuerpo:")
for k, v in stats.most_common():
    print("  %-10s %5d tablas  %10d B  (%.1f %% de bytes)" %
          (k, v, bytes_por[k], 100.0 * bytes_por[k] / sum(bytes_por.values())))
print("\ntablas con texto (ascii o CJK): %d" % len(detalle_pool))
by_pool = collections.Counter(x[5] for x in detalle_pool)
print("  por subforma:", dict(by_pool))

# duplicados exactos
sha_g = collections.defaultdict(list)
for f in filas:
    sha_g[f["sha"]].append(f["index"])
dups = {h: ids for h, ids in sha_g.items() if len(ids) > 1}
print("\npayloads repetidos: %d grupos, %d tablas, %d bytes en repetidas"
      % (len(dups), sum(len(v) for v in dups.values()),
         sum(f["len"] for f in filas if f["sha"] in dups)))
# grupos de 9 consecutivos
nueve = []
for h, ids in dups.items():
    if len(ids) >= 9 and len(set(ids)) == len(ids):
        run = []
        for x in sorted(ids):
            if run and x != run[-1] + 1:
                if len(run) >= 9:
                    nueve.append(run)
                run = []
            run.append(x)
        if len(run) >= 9:
            nueve.append(run)
print("bloques de >=9 ids consecutivos con el MISMO payload: %d" % len(nueve))
for r in nueve[:15]:
    print("   %d ids %d..%d" % (len(r), r[0], r[-1]))

# muestra del grupo (1000,9,2) 2250..2258
f = next(x for x in filas if x["index"] == 2250)
body = getbody(2250, f)
print("\n#2250 c=%d s=%d v=%d t=%d  primeros 36 B de cuerpo: %s"
      % (f["count"], f["stride"], f["version"], f["tail"], body[:36].hex()))
print("  filas 0..3:", [body[k * 9:(k + 1) * 9].hex() for k in range(4)])

json.dump({"tipos": tipos, "stats": dict(stats), "bytes": dict(bytes_por)},
          open(os.path.join(AQUI, "sonda13_familias.json"), "w"))
