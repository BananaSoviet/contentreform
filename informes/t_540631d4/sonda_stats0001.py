#!/usr/bin/env python3
"""t_540631d4 — estadistica de la clase 0x0001xxxx: cabecera, cola, periodicidad."""
import csv, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import UNK_LIST, ROMFS

unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8")
       if l.strip() and not l.startswith("#")]
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
ids = [int(r["id"]) for r in filas if r["cat"] == "clase 0x0001xxxx"]
blobs = {i: ktgl.unpack_entry(bin_data, entries[i], i) for i in ids}
print("n =", len(ids))

print("\n== w0 completo (x8)")
c = Counter(struct.unpack_from("<I", blobs[i], 0)[0] for i in ids)
for v, k in sorted(c.items()):
    print("  0x%08x  n=%d" % (v, k))

print("\n== (n-4) mod 10")
print(Counter((len(b) - 4) % 10 for b in blobs.values()))
print("== (n-4) mod 2, mod 4, mod 8")
print(Counter((len(b) - 4) % 2 for b in blobs.values()),
      Counter((len(b) - 4) % 4 for b in blobs.values()),
      Counter((len(b) - 4) % 8 for b in blobs.values()))

print("\n== bytes finales (ultimos 4 B)")
print(Counter(b[-4:].hex() for b in blobs.values()).most_common(12))
print("\n== byte +8..+16 (tras la cabecera de 4): distribucion de bytes 8..9")
print("u16@8:", Counter(struct.unpack_from("<H", b, 8)[0] for b in blobs.values()).most_common(10))
print("\n== cuantos tienen ceros largos al final")
print("termina en >=8 ceros:", sum(1 for b in blobs.values() if b[-8:] == b"\0" * 8))

# corrida de registros de 10 B con e==0 (bytes 12..14) desde offset 4
def corrida(b):
    k = 0
    while 4 + (k + 1) * 10 <= len(b):
        e = struct.unpack_from("<H", b, 4 + k * 10 + 8)[0]
        if e != 0:
            break
        k += 1
    return k

cor = {i: corrida(b) for i, b in blobs.items()}
print("\n== corrida de registros 10B con u16@+8 == 0 | cuantos >= 20:",
      sum(1 for v in cor.values() if v >= 20), "| max:", max(cor.values()))
print("top corridas:", sorted(cor.items(), key=lambda kv: -kv[1])[:12])
print("los de 17 B:", [(i, cor[i]) for i in ids if len(blobs[i]) == 17])
