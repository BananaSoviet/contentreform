# -*- coding: utf-8 -*-
import sys, json, struct
from collections import Counter, defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = set(i for i, _ in censo300.TEXTPOOL)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = {b["start"]: b for b in bl["bloques"]}
data = json.load(open(KIT + "/informes/t_ffcf9966/out/p06.json"))
seq = defaultdict(list)
for st, i in data["seq9"]: seq[i].append(st)
c = Counter(i for st, i in data["seq9"])
print("blobs con secuencias de 9 ids:", len(c), c.most_common(15))
for i, n in c.most_common(8):
    e = idx[i]
    print("\n#%d raw=%d packed=%d flag=%d hits=%d" % (i, e.raw_size, e.packed_size, e.flag, n))
    blob = ktgl.unpack_entry(bd, e, i)
    print("   head:", blob[:64].hex())
    print("   bloques:", sorted(seq[i])[:30])
    # estructura: buscar offs de cada secuencia
    for st in sorted(seq[i])[:6]:
        p = blob.find(struct.pack("<9H", *range(st, st+9)))
        print("   seq %d @ %d (0x%x)" % (st, p, p))
