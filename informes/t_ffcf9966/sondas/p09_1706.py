# -*- coding: utf-8 -*-
import sys, json, struct
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
blob = ktgl.unpack_entry(bd, idx[1706], 1706)
print("#1706 len", len(blob))
for r in range(4):
    row = blob[64+r*20:64+(r+1)*20]
    print(r, row.hex(), struct.unpack("<10H", row))
cat = registry.CATALOGO_TEXTPOOL
for st in (3105, 3114, 3123, 3132):
    print("bloque", st, cat.get(st), "candidato?")
    # estado en TSV
import csv
rows = {int(r['inicio']): r for r in csv.DictReader(open(KIT+"/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv"), delimiter='\t')}
for st in (3105, 3114, 3123, 3132, 3141):
    r = rows.get(st); print(st, r['estado'], r['familia'], r['count'], r['referente'])
# clean32 blobs
d = json.load(open(KIT+"/informes/t_ffcf9966/out/p08.json"))
for k, v in d["clean32"].items():
    i = int(k)
    print("\nblob #%d raw=%d hits=%s reg=%s" % (i, idx[i].raw_size, v, registry.TABLES.get(i)))
    b = ktgl.unpack_entry(bd, idx[i], i)
    for st, p, _, _ in v:
        print("   seq %d @%d ctx=%s" % (st, p, b[max(0,p-16):p+44].hex()))
