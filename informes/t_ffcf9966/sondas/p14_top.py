# -*- coding: utf-8 -*-
import sys, json, struct, csv
from collections import defaultdict
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rows = list(csv.DictReader(open(KIT+'/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv'), delimiter='\t'))
sin = [r for r in rows if r['idioma']=='si' and r['estado']=='sin_referente']
sin.sort(key=lambda r: -int(r['raw_bloque']))
print("== top 25 sin_referente (con idioma) por bytes ==")
for r in sin[:25]:
    st=int(r['inicio'])
    print(" %d N=%s ne=%s raw=%s fam=%s cat=%s" % (st, r['count'], r['ne_es'], r['raw_bloque'], r['familia'], registry.CATALOGO_TEXTPOOL.get(st,'?')))
# mascaras personality 2070..2260
def mask(es):
    b = ktgl.unpack_entry(bd, idx[es], es); t = textpool.parse(es, b); tx = t.textos(b)
    return frozenset(r for r,s in enumerate(tx) if s)
ms = {}
for st in range(2070, 2260, 9):
    ms[st] = mask(st+5)
print("\nmascaras personality 18 bloques identicas?", len(set(ms.values())), "distintas; tamanos:", sorted(set(len(v) for v in ms.values())))
# tablas con count 1000, 4000, 1701
for want in (1000, 4000, 1701, 114):
    tl = [(t[0], t[2], t[3]) for t in censo300.RECORDS64 if t[1]==want]
    tr = [(tid, s.stride) for tid, s in registry.TABLES.items() if s.kind=='records' and s.count==want]
    print("count=%d: rec64=%d %s  registry=%d %s" % (want, len(tl), tl[:20], len(tr), tr[:10]))
# #1180
t = next(x for x in censo300.RECORDS64 if x[0]==1180)
print("\n#1180 rec64:", t)
b = ktgl.unpack_entry(bd, idx[1180], 1180)
print("head", b[:64].hex())
cnt, stride = t[1], t[2]
for r in range(min(6, cnt)):
    print(r, b[64+r*stride:64+(r+1)*stride].hex())
# bloques 5166, 5193, 5184, 5202
for st in (5166, 5193, 5184, 5202):
    print("\nbloque", st, "cat", registry.CATALOGO_TEXTPOOL.get(st), "N", next((int(r['count']) for r in rows if int(r['inicio'])==st), None))
    for rr in rows:
        if int(rr['inicio'])==st: print("  ", {k:rr[k] for k in ('estado','referente','via','count','ne_es','familia','idioma')})
    b2 = ktgl.unpack_entry(bd, idx[st+5 if st+5 < len(idx) else st], st)
    tp = textpool.parse(st, b2)
    print("   count header", tp.count if hasattr(tp,'count') else '?')
