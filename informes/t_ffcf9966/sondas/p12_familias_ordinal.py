# -*- coding: utf-8 -*-
"""Familias de tablas que llevan en algun campo u16 constante = tid - C (ordinal de serie).
   Luego cruza con bloques textpool por count y mascara."""
import sys, json, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL); tpset=set(tp)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
blocks = []
for b in bl["bloques"]:
    g = list(range(b["start"], b["end"]+1)); es = g[5] if len(g)==9 else g[0]
    tb = ktgl.unpack_entry(bd, idx[es], es); t = textpool.parse(es, tb); tx = t.textos(tb)
    blocks.append((b["start"], b["count"], frozenset(r for r,s in enumerate(tx) if s)))
bycount = defaultdict(list)
for st, N, ne in blocks: bycount[N].append((st, ne))
fam = defaultdict(list)
for tid, cnt, stride, ver, tail in censo300.RECORDS64:
    if tid in tpset or cnt < 2: continue
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    need = 64 + cnt*stride
    if len(blob) < need: continue
    for off in range(0, stride-1):
        vs = [int.from_bytes(blob[64+r*stride+off:64+r*stride+off+2],'little') for r in range(cnt)]
        if len(set(vs)) == 1 and vs[0] < 60000:
            C = tid - vs[0]
            fam[(stride, ver, off, C)].append(tid)
print("familias (stride, ver, off, C) con >=3 tablas:")
for k, v in sorted(fam.items(), key=lambda kv: -len(kv[1])):
    if len(v) >= 3:
        print("  %s -> %d tablas ids %d..%d" % (k, len(v), min(v), max(v)))
# para las familias grandes: cruce con bloques
def J(a,b):
    a=set(a); b=set(b); return len(a&b)/max(1,len(a|b))
for k, v in sorted(fam.items(), key=lambda kv: -len(kv[1])):
    if len(v) < 5: continue
    stride, ver, off, C = k
    covered = defaultdict(list)
    for tid in v:
        cnt = next((t[1] for t in censo300.RECORDS64 if t[0]==tid), None)
        blob = ktgl.unpack_entry(bd, idx[tid], tid)
        for st, N, ne in bycount.get(cnt, []):
            best = (0, None, None)
            for o2 in range(stride):
                S = frozenset(r for r in range(cnt) if blob[64+r*stride+o2])
                j = J(S, ne)
                if j > best[0]: best = (j, o2, len(S))
            if best[0] >= 0.85:
                covered[st].append((tid, round(best[0],3), best[1], best[2], cnt))
    print("\nfamilia %s: %d tablas; bloques con pareja J>=0.85: %d" % (k, len(v), len(covered)))
    for st in sorted(covered)[:100]:
        print("   bloque %d <- %s" % (st, covered[st][:3]))
