# -*- coding: utf-8 -*-
import sys, json, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = set(i for i, _ in censo300.TEXTPOOL)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = [(b["start"], b["end"]) for b in bl["bloques"]]
h16 = defaultdict(list); h32 = defaultdict(list)
for i in range(len(idx)):
    if idx[i].raw_size == 0 or i in tp: continue
    blob = ktgl.unpack_entry(bd, idx[i], i)
    for st, en in blocks:
        ids = list(range(st, en+1))
        if len(ids) != 9: continue
        p16 = struct.pack("<9H", *ids); p32 = struct.pack("<9I", *ids)
        if p16 in blob:
            # es una racha mas larga? busca st-1 justo antes y en+1 justo despues
            p = blob.find(p16)
            before = blob[p-2:p] == struct.pack("<H", st-1) if p >= 2 else False
            after = blob[p+18:p+20] == struct.pack("<H", en+1) if p+20 <= len(blob) else False
            h16[i].append((st, p, before, after))
        if p32 in blob:
            p = blob.find(p32)
            before = blob[p-4:p] == struct.pack("<I", st-1) if p >= 4 else False
            after = blob[p+36:p+40] == struct.pack("<I", en+1) if p+40 <= len(blob) else False
            h32[i].append((st, p, before, after))
print("u16 seq blobs:", len(h16), "total:", sum(len(v) for v in h16.values()))
for i, v in sorted(h16.items(), key=lambda kv: -len(kv[1]))[:10]:
    print("  blob #%d (%d B) hits=%d ej=%s" % (i, idx[i].raw_size, len(v), [(s, p, b, a) for s, p, b, a in v[:4]]))
print("u32 seq blobs:", len(h32), "total:", sum(len(v) for v in h32.values()))
clean32 = {i: [(s,p,b,a) for s,p,b,a in v if not (b or a)] for i, v in h32.items()}
clean32 = {i: v for i, v in clean32.items() if v}
print("u32 seq SIN vecino consecutivo:", len(clean32), "bloques:", sum(len(v) for v in clean32.values()), {i: len(v) for i, v in list(clean32.items())[:10]})
# cuales son los blobs con u16 seq: que son?
for i in sorted(h16, key=lambda i: -len(h16[i]))[:5]:
    s = registry.TABLES.get(i)
    print("blob #%d: reg=%s" % (i, s))
json.dump({"h16": {str(k): v for k, v in h16.items()}, "clean32": {str(k): v for k, v in clean32.items()}}, open(KIT+"/informes/t_ffcf9966/out/p08.json", "w"))
