# -*- coding: utf-8 -*-
"""Prueba en el save 3.0.0 (solo lectura): las variaciones guardadas caen en #45.

El save 3.0.0 declarara version 0x0300025d (mapgrid.open exige 0x0300018b),
asi que se abre a mano: cabecera 0x124 + cuerpo zlib (longitud en +0x10).
"""
import sys
import os
import struct
import zlib
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, rows3, N, u16, f3, viva, nombre  # noqa: E402

HEADER = 0x124
PART_COUNT = 0x58771F
PART_POOL = 0x587723
PART_SIZE = 16
CHUNK_MAP = 0x58571B
GRID = 0x23FFEDC
CHUNK_CELLS = 0x20000

RAIZ_SAVE = "C:/games/switch2/Recompia-0.25.5/save"
candidatos = [
    RAIZ_SAVE + "/G00/STGDAT02.BIN",
    RAIZ_SAVE + "/G00/STGDAT03.BIN",
    RAIZ_SAVE + "/B00/STGDAT01.BIN",
    RAIZ_SAVE + "/account/020000000000000070636552484e4341/G00/STGDAT01.BIN",
]


def abrir(path):
    raw = open(path, "rb").read()
    magic, version = struct.unpack_from("<II", raw, 0)
    declared = struct.unpack_from("<i", raw, 0x10)[0]
    payload = zlib.decompress(raw[HEADER:declared])
    return raw, payload, magic, version


pob = set(r for r in range(4096) if any(v3[r]))
tot_var = hit = 0
for path in candidatos:
    if not os.path.isfile(path):
        print("falta %s" % path)
        continue
    raw, payload, magic, version = abrir(path)
    count = struct.unpack_from("<i", payload, PART_COUNT)[0]
    locs = [struct.unpack_from("<I", payload, PART_POOL + i * PART_SIZE + 4)[0]
            for i in range(count)]
    var = [l & 0xFFF for l in locs]
    nz = [v for v in var if v]
    en = sum(1 for v in nz if v in pob)
    tot_var += len(nz)
    hit += en
    print("%s  ver %#x  payload %d B  md5(raw) %s" % (os.path.basename(path), version, len(payload),
          __import__("hashlib").md5(raw).hexdigest()[:8]))
    print("  partes en el pool: %d ; variacion != 0: %d ; en fila poblada de #45: %d (%.1f %%) ; distintas %d"
          % (count, len(nz), en, 100.0 * en / max(1, len(nz)), len(set(nz))))
    print("  direcciones: %s ; variacion == 0: %d"
          % (dict(sorted(Counter(l >> 30 for l in locs).items())), var.count(0)))
    items = []
    for v in set(nz):
        if v in pob:
            it = u16(p3[u16(v3[v], 4)], 6)
            if it:
                items.append(it)
    vivos = sum(1 for it in items if it < N and viva(it))
    print("  variacion -> #44.+6 -> item: %d de %d variaciones distintas ; item vivo en #1097: %d"
          % (len(items), len(set(nz)), vivos))
    fuera = [(v, var.count(v)) for v in set(nz) if v not in pob]
    print("  variaciones usadas que NO caen en fila poblada de #45: %d distintas ; ej %s"
          % (len(fuera), fuera[:10]))

    # rejilla: id de bloque bajo 11 bits -> #45?
    cmap = struct.unpack_from("<4096H", payload, CHUNK_MAP)
    slots = sorted(s for s in cmap if s != 0xFFFF)
    ids = Counter()
    for slot in slots:
        base = GRID + slot * CHUNK_CELLS * 3
        chunk = payload[base:base + CHUNK_CELLS * 3]
        for k in range(0, len(chunk), 3):
            v = chunk[k] | (chunk[k + 1] << 8) | (chunk[k + 2] << 16)
            if v & 0x7FF:
                ids[v & 0x7FF] += 1
    en45 = sum(c for k, c in ids.items() if k in pob)
    print("  rejilla: chunks %d ; ids bajo 11 bits != 0 distintos %d ; celdas %d ; id en #45 poblada %.1f %%"
          % (len(slots), len(ids), sum(ids.values()), 100.0 * en45 / max(1, sum(ids.values()))))
    print("  ids fuera de #45 poblada: %s" % [(k, c) for k, c in ids.most_common() if k not in pob][:12])


print("TOTAL: variaciones != 0 %d ; en fila poblada de #45 %d (%.1f %%)"
      % (tot_var, hit, 100.0 * hit / max(1, tot_var)))
