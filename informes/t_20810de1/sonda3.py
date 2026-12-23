#!/usr/bin/env python3
"""Sonda 3: cruces de b con hashes de cadenas conocidas, solapamiento entre tablas, y 2.0.1a."""
import os, struct, sys, collections, zlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import catalog

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

def load(idx, bin_d, i):
    x = ktgl.unpack_entry(bin_d, idx[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return c0, arr[0::2], arr[1::2]

tabs = {}
for i in range(12878, 12895):
    tabs[i] = load(e, bin_data, i)
alls = set()
for i, (_, A, B) in tabs.items():
    alls.update(B)
print("b distintos union 17:", len(alls))

# solapamiento de b entre tablas
ids = list(tabs)
print("matriz de intersecciones b (pares con >0):")
for ii in range(len(ids)):
    for jj in range(ii + 1, len(ids)):
        s1, s2 = set(tabs[ids[ii]][2]), set(tabs[ids[jj]][2])
        inter = len(s1 & s2)
        if inter:
            print("  #%d & #%d: %d (de %d,%d)" % (ids[ii], ids[jj], inter, len(s1), len(s2)))

# hipotesis: b = kt_hash(str(a)) o crc32 de representaciones de a
import itertools
def test_a_hash():
    for i in (12878, 12879, 12881, 12880):
        _, A, B = tabs[i]
        n = min(200, len(A))
        for mode in ("dec", "le4", "be4"):
            hits = 0
            for k in range(n):
                a = A[k]
                if mode == "dec":
                    s = str(a)
                    h = catalog.kt_hash(s) if s else 0
                elif mode == "le4":
                    h = struct.unpack("<I", struct.pack("<I", a))[0]; h = catalog.kt_hash(h.to_bytes(4, "little").decode("latin1"))
                else:
                    h = catalog.kt_hash(a.to_bytes(4, "big").decode("latin1"))
                if h == B[k]:
                    hits += 1
            print("  #%d kt_hash(%s(a)) hits %d/%d" % (i, mode, hits, n))
test_a_hash()

# corpus de cadenas: textpool de todas las tablas del contenedor (bases 2.0.1a y 3.0.0)
# primero: cadenas ASCII de los propios .fdata? Usemos textpool de 3.0.0 via textpool.es_tabla
from pokopia.tables import textpool
# buscar tablas con version 2 (cabecera 64 B: count, version...)
strs = set()
cnt_tp = 0
for i in range(len(e)):
    if e[i].raw_size < 64:
        continue
    # solo leer cabecera: descomprimir entero solo si flag0 o pequeno? hacemos unpack si size < 2MB
    if e[i].raw_size > 3_000_000:
        continue
    try:
        blob = ktgl.unpack_entry(bin_data, e[i], i)
    except Exception:
        continue
    if len(blob) >= 64 and blob[:4] != b"\x01\x00\x00\x00":
        pass
print("preparando corpus textpool...")
# Metodo rapido: textpool tables son las que tienen u32 count, u32 version=2 @4
# escaneamos entradas con raw_size < 5MB y descomprimimos solo las que parezcan
tp_ids = []
for i in range(len(e)):
    en = e[i]
    if en.raw_size < 64 or en.raw_size > 5_000_000:
        continue
    # leer primeros bytes del blob: si flag 0, directo del bin
    if en.flag == 0:
        head = bin_data[en.offset:en.offset+8]
    else:
        continue
    if len(head) == 8:
        c, v = struct.unpack("<II", head)
        if v == 2 and 1 <= c <= 2_000_000:
            tp_ids.append(i)
print("candidatos textpool flag0:", len(tp_ids))
print("listo")
