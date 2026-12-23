#!/usr/bin/env python3
"""Sonda J: cruzar b con kidstypeinfodb.yml (types y properties: nombre <-> hash)."""
import re, sys, collections

YML = r"C:/Proyectos/dev/pokopia-tools/build/t_2097af8d/kidstypeinfodb.yml"
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia import catalog

import os, struct
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])

bset = set()
for i in range(12878, 12895):
    A, B = load(i)
    bset.update(B)
print("b distintos:", len(bset))

texto = open(YML, encoding="utf-8", errors="replace").read()
print("yml lineas:", texto.count("\n"), "tamano:", len(texto))

# pares (nombre, hash) de Name: bloques, y de Properties
# ver estructura de una propiedad
m = re.search(r"Properties:\n(.*?)(?=\n  [A-Z]|\n- )", texto, re.S)
pat_hash = re.compile(r"Hash: 0x([0-9A-Fa-f]{8})")
hashes = [int(h, 16) for h in pat_hash.findall(texto)]
print("hashes en el yml:", len(hashes), "distintos:", len(set(hashes)))
print("interseccion con b:", len(set(hashes) & bset), [hex(v) for v in list(set(hashes) & bset)[:10]])

# nombres en LocalName / FullName
locales = re.findall(r"LocalName: (.+)", texto)
fulls = re.findall(r"FullName: (.+)", texto)
print("LocalName:", len(locales), "distintos:", len(set(locales)))
print("FullName:", len(fulls), "distintos:", len(set(fulls)))

# probar kt_hash sobre todos los nombres y variantes
cands = set()
for s in locales + fulls:
    s = s.strip()
    if not s:
        continue
    cands.add(s)
    cands.add(s.lower())
    for part in s.split("::"):
        if part:
            cands.add(part)
            cands.add(part.lower())
hits = []
for s in cands:
    if catalog.kt_hash(s) in bset:
        hits.append(s)
print("kt_hash(nombres yml) -> b:", len(hits), hits[:10])

# ver ejemplo de Properties para entender el YAML
i = texto.find("Properties:\n  -")
print("\n--- ejemplo Properties ---")
print(texto[i:i + 700] if i >= 0 else texto[:1500])
