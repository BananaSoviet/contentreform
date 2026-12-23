#!/usr/bin/env python3
"""Sonda 4b: cruzar los 1.408 b con hashes de cadenas del dump (textpool 3.0.0 + nombres)."""
import os, struct, sys, collections, zlib, time

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import catalog
from pokopia.tables import textpool

ROMFS3 = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e3 = ktgl.read_index(os.path.join(ROMFS3, "LI_C0_R.IDX"))
b3 = ktgl.read_file(os.path.join(ROMFS3, "LD_C0_R.BIN"))

bset = set()
for i in range(12878, 12895):
    x = ktgl.unpack_entry(b3, e3[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bset.update(arr[1::2])
print("b distintos:", len(bset), flush=True)

t0 = time.time()
strings = set()
n_tablas = 0
for i in range(len(e3)):
    en = e3[i]
    if en.raw_size < 72 or en.raw_size > 1_500_000:
        continue
    try:
        blob = ktgl.unpack_entry(b3, en, i)
    except Exception:
        continue
    if len(blob) < 72:
        continue
    c, v = struct.unpack_from("<II", blob, 0)
    if v != 2 or not (1 <= c <= 20_000) or any(blob[8:64]):
        continue
    pool_start = 64 + c * 8
    if pool_start >= len(blob):
        continue
    n_tablas += 1
    for s in blob[pool_start:].split(b"\x00"):
        if s:
            try:
                strings.add(s.decode("utf-8"))
            except UnicodeDecodeError:
                pass
print("tablas textpool:", n_tablas, " cadenas unicas:", len(strings), " t=%.1fs" % (time.time()-t0), flush=True)

# nombres de items: tabla de nombres ES/EN/JP (#4914..4916 en 3.0.0) -> ya estan en textpool seguramente
# nombres del catalogo de objetos 2.0.1a: leer el registro IDOK con catalog
try:
    cat = catalog.build_catalog(r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs")
    print("catalogo:", len(getattr(cat, "names", []) or []))
except Exception as ex:
    print("catalogo no leido:", ex)

cands = set(strings)
for s in list(strings):
    cands.add(s.lower()); cands.add(s.upper())
print("candidatos totales:", len(cands), flush=True)

def crc32(s):
    return zlib.crc32(s.encode("utf-8")) & 0xFFFFFFFF

def crc32c(s):
    # Castagnoli via zlib no; tabla polinomio invertido rapida
    crc = 0xFFFFFFFF
    for byte in s.encode("utf-8"):
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0x82F63B78 if crc & 1 else 0)
    return crc ^ 0xFFFFFFFF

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
                    print("  %s HIT: %r" % (name, s), flush=True)
        except Exception:
            pass
    print("funcion %s: %d aciertos" % (name, hit), flush=True)
