"""Consulta refs.tsv: refs a una direccion (offset de modulo) y funcion contenedora."""
import bisect
import os
import sys

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
FUNCS = os.environ.get("PKP_FUNCS", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/functions.tsv")
starts, ends = [], []
with open(FUNCS, encoding="utf-8") as f:
    f.readline()
    for line in f:
        a, b, *_ = line.split("\t")
        starts.append(int(a, 16))
        ends.append(int(b, 16))


def fn_of(off):
    i = bisect.bisect_right(starts, off) - 1
    return (starts[i], ends[i]) if i >= 0 and off < ends[i] else (None, None)


tgts = {int(x, 0) for x in sys.argv[1:]}
rows = []
with open(os.path.join(NSO, "refs.tsv"), encoding="utf-8") as f:
    for line in f:
        pc, tgt, mn, txt = line.rstrip("\n").split("\t", 3)
        if int(tgt, 16) in tgts:
            rows.append((int(pc, 16), int(tgt, 16), txt))
for pc, tgt, txt in sorted(rows):
    fs, fe = fn_of(pc)
    print("tgt=0x%x pc=0x%x fn=0x%x..0x%x  %s" % (tgt, pc, fs or 0, fe or 0, txt))
print("total %d" % len(rows))
