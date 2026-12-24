# -*- coding: utf-8 -*-
"""t_07b3758b sonda 9 — cadenas dentro de las 2.450 y verificacion de vtables.

1) Cuantas de las 2.450 contienen texto ASCII (>=4) y cuantas cadenas.
2) De los stubs de indice (sonda04), cuantos referenciados desde una vtable
   con la misma forma que la de #1227 (vtable+0x48 = stub y vtable+0 = 0xb145c0).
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
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")

filas = json.load(open(os.path.join(AQUI, "sonda01_filas.json"), encoding="utf-8"))
e3 = ktgl.read_index(os.path.join(R3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(R3, "LD_C0_R.BIN"))

con_txt = []
for f in filas:
    i = f["index"]
    blob = ktgl.unpack_entry(b3, e3[i], i)
    body = blob[64:]
    ss = [m.group().decode() for m in re.finditer(rb"[ -~]{5,}", body)]
    if ss:
        con_txt.append((len(ss), i, f["count"], f["stride"], ss[:3]))
con_txt.sort(reverse=True)
print("tablas con cadenas ASCII >=5 bytes: %d de %d ; total cadenas: %d"
      % (len(con_txt), len(filas), sum(x[0] for x in con_txt)))
print("muestra (primeras 25 por numero de cadenas):")
for n, i, c, s, ss in con_txt[:25]:
    print("  #%-5d c=%-5d s=%-3d n=%-4d %s" % (i, c, s, n, [x[:40] for x in ss]))

# 2) vtables
stubs = json.load(open(os.path.join(AQUI, "sonda04_stubs.json"), encoding="utf-8"))
seg = json.load(open(os.path.join(NSO, "segmentos.json")))
D = {s["name"]: open(os.path.join(NSO, s["name"] + ".bin"), "rb").read() for s in seg["segments"]}
B = {s["name"]: s["base"] for s in seg["segments"]}


def u64(seg_n, va):
    b = B[seg_n]
    d = D[seg_n]
    if b <= va < b + len(d) - 7:
        return struct.unpack_from("<Q", d, va - b)[0]
    return None


ok_vt = 0
ok_ids = set()
tot_ids = 0
for k, v in stubs.items():
    tot_ids += 1
    for nom, ref in v[1]:
        base = ref - 0x48
        v0 = u64(nom, base)
        if v0 == 0xb145c0:
            ok_vt += 1
            ok_ids.add(int(k))
            break
print("\nstubs con ref en vtable forma #1227 (vtable[0]=0xb145c0 y +0x48=stub): %d de %d ids"
      % (len(ok_ids), tot_ids))
r64 = {f["index"] for f in filas}
inter = r64 & ok_ids
print("de las 2.450, con vtable forma #1227: %d (%.1f%%)" % (len(inter), 100.0 * len(inter) / len(r64)))
bytes_ok = sum(f["len"] for f in filas if f["index"] in ok_ids)
tot_b = sum(f["len"] for f in filas)
print("bytes de esas: %d de %d (%.1f%%)" % (bytes_ok, tot_b, 100.0 * bytes_ok / tot_b))
