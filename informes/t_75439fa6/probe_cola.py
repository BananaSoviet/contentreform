#!/usr/bin/env python3
"""Desambiguacion de records64: que dicen los bytes de la cola y de la ultima fila."""
import json
import os
import struct
import sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
geom = json.load(open(os.path.join(HERE, "out", "geom.json"), encoding="utf-8"))

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))


def blob_of(i):
    return ktgl.unpack_entry(bin_data, entries[i], i)


# 1. En los no ambiguos con cola=4: que hay en los 4 B de cola y en la ultima fila
tail4_cero = Counter()
tail4_ultima_fila_cero = Counter()
for r in geom["records64"]:
    if r["tail"] == 4:
        b = blob_of(r["index"])
        cola = b[-4:]
        tail4_cero["cero" if cola == b"\x00\x00\x00\x00" else "no_cero"] += 1
        ult = b[-4 - r["stride"]:-4]
        tail4_ultima_fila_cero["cero" if ult == b"\x00" * r["stride"] else "no_cero"] += 1
print("no ambiguos tail=4 (n=%d) cola: %s" % (sum(tail4_cero.values()), dict(tail4_cero)))
print("  ultima fila: %s" % dict(tail4_ultima_fila_cero))

# 2. No ambiguos tail=0: los ultimos 4 B de la ultima fila
t0_ult4 = Counter()
for r in geom["records64"]:
    if r["tail"] == 0:
        b = blob_of(r["index"])
        t0_ult4["cero" if b[-4:] == b"\x00\x00\x00\x00" else "no_cero"] += 1
print("no ambiguos tail=0 (n=%d) ultimos 4 B: %s" % (sum(t0_ult4.values()), dict(t0_ult4)))

# 3. Ambiguos: que hay en los ultimos 4 B y en la cabecera
amb_cola = Counter()
amb_ult_fila_no_cero = Counter()
amb_mod = Counter()
for a in geom["ambiguos"]:
    b = blob_of(a["index"])
    amb_cola["cero" if b[-4:] == b"\x00\x00\x00\x00" else "no_cero"] += 1
    (s_small, _t), (s_big, _t2) = a["hits"][0], a["hits"][-1]
    ult = b[-s_big:]
    amb_ult_fila_no_cero["entera_cero" if ult == b"\x00" * s_big else "no"] += 1
    amb_mod[(a["count"], a["version"])] += 1
print("ambiguos (n=%d) ultimos 4 B: %s" % (len(geom["ambiguos"]), dict(amb_cola)))
print("  ultima fila completa (stride mayor) toda a cero: %s" % dict(amb_ult_fila_no_cero))
print("  (count, version): %s" % dict(sorted(amb_mod.items())))

# 4. Todas las filas a cero? y cuantos B no nulos por entrada
tot_ceros = Counter()
for a in geom["ambiguos"][:50]:
    b = blob_of(a["index"])
    nz = sum(1 for x in b[64:] if x)
    tot_ceros["todo_cero" if nz == 0 else "datos"] += 1
print("muestra 50 ambiguos: %s" % dict(tot_ceros))
print("near (no clasificados) n=%d" % len(geom["near"]))
print("  head[:40]: %s" % [x.get("head") for x in geom["near"][:10]])
