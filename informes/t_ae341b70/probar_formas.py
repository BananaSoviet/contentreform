#!/usr/bin/env python3
"""t_ae341b70 — pruebas de forma sobre el residuo (solo lectura)."""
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

OUT = os.path.join(HERE, "out")


def load():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    rows = list(csv.DictReader(open(os.path.join(OUT, "residuo-entradas.csv"), encoding="utf-8")))
    return {int(r["id"]): r for r in rows}, entries, bin_data


def rule_kind_offsets(b):
    """u32 kind; u32 hdr_end; (hdr_end-8)/4 offsets; offsets[0]==hdr_end; crecientes."""
    n = len(b)
    if n < 12:
        return None
    kind, hdr_end = struct.unpack_from("<II", b, 0)
    if hdr_end < 8 or hdr_end > n or (hdr_end - 8) % 4:
        return None
    cnt = (hdr_end - 8) // 4
    if cnt < 1:
        return None
    offs = list(struct.unpack_from("<%dI" % cnt, b, 8))
    if offs[0] != hdr_end:
        return None
    if any(offs[i] >= offs[i + 1] for i in range(cnt - 1)):
        return None
    if offs[-1] >= n:
        return None
    return kind, cnt, offs


def rule_count_offsets(b):
    """u32 count; count offsets; offsets[0]==4+4*count; crecientes."""
    n = len(b)
    if n < 8:
        return None
    cnt = struct.unpack_from("<I", b, 0)[0]
    if cnt < 1 or 4 + 4 * cnt > n:
        return None
    offs = list(struct.unpack_from("<%dI" % cnt, b, 4))
    if offs[0] != 4 + 4 * cnt:
        return None
    if any(offs[i] >= offs[i + 1] for i in range(cnt - 1)):
        return None
    if offs[-1] >= n:
        return None
    return cnt, offs


def main():
    rows, entries, bin_data = load()
    A = defaultdict(list)
    B = defaultdict(list)
    neither = []
    for i, r in rows.items():
        b = ktgl.unpack_entry(bin_data, entries[i], i)
        a = rule_kind_offsets(b)
        c = rule_count_offsets(b)
        if a:
            A[r["familia"]].append((i, len(b), a[0], a[1]))
        if c:
            B[r["familia"]].append((i, len(b), c[0]))
        if not a and not c:
            neither.append((i, len(b), r["familia"]))
    print("== regla A (kind, hdr_end, offsets) ==")
    tot = 0
    totb = 0
    for f, xs in sorted(A.items(), key=lambda kv: -sum(x[1] for x in kv[1])):
        print("  %-16s n=%-3d bytes=%-8d kinds=%s" % (
            f, len(xs), sum(x[1] for x in xs),
            sorted(set(x[2] for x in xs))[:6]))
        tot += len(xs)
        totb += sum(x[1] for x in xs)
    print("  TOTAL %d entradas / %d B" % (tot, totb))
    print("== regla B (count, offsets) ==")
    tot = totb = 0
    for f, xs in sorted(B.items(), key=lambda kv: -sum(x[1] for x in kv[1])):
        print("  %-16s n=%-3d bytes=%-8d" % (f, len(xs), sum(x[1] for x in xs)))
        tot += len(xs)
        totb += sum(x[1] for x in xs)
    print("  TOTAL %d entradas / %d B" % (tot, totb))
    print("== ni A ni B: %d entradas / %d B ==" % (
        len(neither), sum(x[1] for x in neither)))
    for f, n_ in sorted(Counter(x[2] for x in neither).items(),
                        key=lambda kv: -kv[1])[:20]:
        print("  %-16s %d" % (f, n_))


if __name__ == "__main__":
    main()
