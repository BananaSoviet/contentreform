# -*- coding: utf-8 -*-
"""Para cada bloque de 9: tablas del contenedor con el mismo count; en particular
companeras de 16 B/fila version=0 y serie 1378+ordinal. Mide alineacion de mascara."""
import sys, json, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, textpool, registry
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
tp = sorted(i for i, _ in censo300.TEXTPOOL)
tpset = set(tp)
info = {}
for i in tp:
    blob = ktgl.unpack_entry(bd, idx[i], i); t = textpool.parse(i, blob); tx = t.textos(blob)
    info[i] = frozenset(r for r, s in enumerate(tx) if s)
bl = json.load(open(KIT + "/informes/t_6f7eefdb/out/blocks9.json"))
catalogo = registry.CATALOGO_TEXTPOOL
rec64 = {t[0]: t for t in censo300.RECORDS64}
tabs = {}
for tid, s in registry.TABLES.items():
    if s.kind == "records": tabs[tid] = (s.count, s.stride, s.version)
for tid, cnt, stride, ver, tail in censo300.RECORDS64:
    tabs.setdefault(tid, (cnt, stride, ver))
bycount = defaultdict(list)
for tid, (cnt, stride, ver) in tabs.items(): bycount[cnt].append(tid)
def jac(a,b):
    a=set(a); b=set(b); return len(a&b)/max(1,len(a|b))
res=[]
for b in bl["bloques"]:
    st=b["start"]; N=b["count"]; g=list(range(st, b["end"]+1)); es=g[5] if len(g)==9 else g[0]
    ne=info[es]
    comps=[]
    for tid in bycount.get(N, []):
        if tid in tpset: continue
        cnt, stride, ver = tabs[tid]
        blob=ktgl.unpack_entry(bd, idx[tid], tid)
        # mejor byte column y u16 col
        best=(0,None,None)
        for off in range(stride):
            vals=[blob[64+r*stride+off] if 64+r*stride+off < len(blob) else 0 for r in range(N)]
            S=frozenset(r for r,v in enumerate(vals) if v)
            j=jac(S,ne)
            if j>best[0]: best=(j,'b',off)
        comps.append((tid, stride, ver, round(best[0],3), best[1], best[2]))
    res.append((st, N, len(ne), catalogo.get(st,'?'), comps))
# resumen: bloques con companera 16B v0
c16=0; tot=0
for st,N,ne,cat,comps in res:
    c=[x for x in comps if x[1]==16 and x[2]==0]
    if c:
        c16+=1
        print("%d N=%d ne=%d %-28s comp16=%s" % (st,N,ne,cat,[(t,round(j,3),o) for t,s,v,j,w,o in c]))
print("bloques con tabla 16B v0 mismo count:", c16, "de", len(res))
json.dump([(st,N,ne,cat,comps) for st,N,ne,cat,comps in res], open(KIT+"/informes/t_ffcf9966/out/p05.json","w"))
