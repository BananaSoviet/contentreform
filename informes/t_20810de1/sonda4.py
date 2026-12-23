#!/usr/bin/env python3
"""Sonda 4: cruzar los 1.408 b con hashes de cadenas del dump (textpool 3.0.0 + nombres + catalogo 2.0.1a)."""
import os, struct, sys, collections, zlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import catalog

ROMFS3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e3 = ktgl.read_index(os.path.join(ROMFS3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(ROMFS3, "LD_C0_R.BIN"))

bset = set()
for i in range(12878, 12895):
    x = ktgl.unpack_entry(b3, e3[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bset.update(arr[1::2])
print("b distintos:", len(bset))

# extraer cadenas de todas las tablas con version 2 (textpool) del contenedor 3.0.0
strings = set()
n_tablas = 0
for i in range(len(e3)):
    en = e3[i]
    if en.raw_size < 64 or en.raw_size > 8_000_000 or en.flag != 0:
        continue
    head = b3[en.offset:en.offset + 8]
    c, v = struct.unpack("<II", head)
    if v != 2 or not (1 <= c <= 20_000):
        continue
    blob = b3[en.offset:en.offset + en.raw_size]
    if any(blob[8:64]):
        continue
    pool_start = 64 + c * 8
    if pool_start >= len(blob):
        continue
    pool = blob[pool_start:]
    n_tablas += 1
    for s in pool.split(b"\x00"):
        if s:
            try:
                strings.add(s.decode("utf-8"))
            except UnicodeDecodeError:
                pass
print("tablas textpool flag0:", n_tablas, " cadenas unicas:", len(strings))

# tambien nombres de items de 2.0.1a? y nombres de ficheros del dump
cands = set(strings)
for s in list(strings):
    cands.add(s.lower()); cands.add(s.upper())
# nombres de ficheros del romfs
for root, dirs, files in os.walk(ROMFS3):
    for fn in files + dirs:
        cands.add(fn); cands.add(os.path.splitext(fn)[0])
        cands.add(fn.lower()); cands.add(os.path.splitext(fn)[0].lower())
print("candidatos totales:", len(cands))

def crc32(s):
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF

def fnv1a(s):
    h = 0x811c9dc5
    for c in s.encode("utf-8"):
        h = ((h ^ c) * 0x01000193) & 0xFFFFFFFF
    return h

def djb2(s):
    h = 5381
    for c in s.encode("utf-8"):
        h = ((h * 33) + c) & 0xFFFFFFFF
    return h

def sdbm(s):
    h = 0
    for c in s.encode("utf-8"):
        h = (c + (h << 6) + (h << 16) - h) & 0xFFFFFFFF
    return h

funcs = {"kt": lambda s: catalog.kt_hash(s) if s else 0,
         "crc32": crc32, "fnv1a": fnv1a, "djb2": djb2, "sdbm": sdbm}
for name, fn in funcs.items():
    hit = 0
    for s in cands:
        try:
            if fn(s) in bset:
                hit += 1
                if hit <= 10:
                    print("  %s HIT: %r" % (name, s))
        except Exception:
            pass
    print("funcion %s: %d aciertos" % (name, hit))
