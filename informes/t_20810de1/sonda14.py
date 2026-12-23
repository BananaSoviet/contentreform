#!/usr/bin/env python3
"""Sonda 14: cruzar b (2.0.1a) con u32 de las tablas conocidas (items, piezas, nombres)."""
import os, struct, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl

R2 = r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
e2 = ktgl.read_index(os.path.join(R2, "LI_C0_R.IDX"))
b2 = ktgl.read_file(os.path.join(R2, "LD_C0_R.BIN"))
bs = set()
for i in range(12283, 12296):
    x = ktgl.unpack_entry(b2, e2[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    bs.update(arr[1::2])
print("b 2.0.1a:", len(bs))
for i in (40, 41, 42, 44, 983, 4650, 4646, 4645, 4653, 4636):
    x = ktgl.unpack_entry(b2, e2[i], i)
    u = struct.unpack_from("<%dI" % (len(x) // 4), x, 0)
    inter = len(set(u) & bs)
    print("#%d size=%d head=%s  u32dist=%d inter_b=%d" % (i, len(x), x[:24].hex(), len(set(u)), inter))
