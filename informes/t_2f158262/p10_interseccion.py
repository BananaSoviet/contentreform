import re
fn10 = set()
for line in open("salida_10f8.txt", encoding="utf-8", errors="ignore"):
    m = re.match(r"\s+fn 0x([0-9a-f]+)\.\.0x([0-9a-f]+)", line)
    if m:
        fn10.add(int(m.group(1), 16))
refs = {}
for line in open("C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300/refs.tsv", encoding="utf-8"):
    pc, tgt, mn, txt = line.rstrip("\n").split("\t", 3)
    if tgt == "36e3ca8":
        refs[int(pc, 16)] = txt
# funcion contenedora de cada ref
import bisect
starts, ends = [], []
for line in open("C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/functions.tsv", encoding="utf-8"):
    if line.startswith("start"):
        continue
    a, b, *_ = line.split("\t")
    starts.append(int(a, 16)); ends.append(int(b, 16))
hit = {}
for pc in refs:
    i = bisect.bisect_right(starts, pc) - 1
    if starts[i] in fn10:
        hit.setdefault(starts[i], (pc, refs[pc]))
print("funciones que tocan kUiOwner (0x36e3ca8) y tienen algo con 0x10f8:", len(hit))
for k in sorted(hit):
    print("fn 0x%x pc=0x%x %s" % (k, hit[k][0], hit[k][1]))
