#!/usr/bin/env python3
"""t_ae341b70 — analisis de las tablas count+offsets (regla B)."""
import csv
import os
import struct
import sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
sys.path.insert(0, HERE)

from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of
from probar_formas import load, rule_count_offsets

OUT = os.path.join(HERE, "out")


def main():
    rows, entries, bin_data = load()
    ok = []
    bad = []
    lens = Counter()
    rec_lens = Counter()
    rec_mod4 = Counter()
    first_word = Counter()
    field_pos = defaultdict(Counter)
    for i in sorted(rows):
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        r = rule_count_offsets(b)
        fam = rows[i]["familia"]
        if not r:
            if fam in ("hex:01000000", "hex:02000000", "hex:03000000", "hex:04000000",
                       "hex:05000000", "hex:06000000", "hex:07000000", "hex:08000000",
                       "hex:09000000", "hex:0a000000", "hex:0b000000", "hex:0c000000",
                       "hex:0d000000", "hex:0e000000", "hex:0f000000", "hex:10000000",
                       "hex:11000000", "hex:12000000", "hex:13000000", "hex:14000000",
                       "hex:15000000", "hex:16000000", "hex:17000000", "hex:1a000000",
                       "hex:1b000000", "hex:1c000000", "hex:23000000", "hex:2a000000",
                       "hex:34010000", "hex:66000000", "hex:bb000000"):
                bad.append((i, fam, len(b), b[:32].hex()))
            continue
        cnt, offs = r
        bounds = offs + [len(b)]
        lens[len(b)] += 1
        for k in range(cnt):
            ln = bounds[k + 1] - bounds[k]
            rec_lens[ln] += 1
            rec_mod4[ln % 4] += 1
            rec = b[bounds[k]:bounds[k + 1]]
            w = struct.unpack("<%dI" % (ln // 4), rec[:ln // 4 * 4])
            first_word[w[0] if w else None] += 1
            for j, v in enumerate(w):
                field_pos[j][v] += 1
        ok.append((i, fam, len(b), cnt, [bounds[k + 1] - bounds[k] for k in range(cnt)]))
    print("ok:", len(ok), "bytes:", sum(x[2] for x in ok))
    print("bad in those families:", len(bad))
    for x in bad:
        print("  ", x)
    print("tamano de fichero (top):", lens.most_common(10))
    print("longitud de registro (top30):", rec_lens.most_common(30))
    print("record len mod 4:", dict(rec_mod4))
    print("longitudes de registro distintas:", len(rec_lens))
    print("primeras palabras top20:", first_word.most_common(20))
    for j in range(0, 16):
        print("  campo u32 +%d: %d distintos, top %s" % (
            4 * j, len(field_pos[j]), field_pos[j].most_common(5)))


if __name__ == "__main__":
    main()
