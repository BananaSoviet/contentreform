# -*- coding: utf-8 -*-
import sys, json, csv
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.tables import censo300, registry
registry.activate("3.0.0")
p12 = json.load(open(KIT+"/informes/t_ffcf9966/out/p12b.json"))
covered = {int(k): v for k, v in p12["covered"].items()}
rows = list(csv.DictReader(open(KIT+'/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv'), delimiter='\t'))
R = {int(r['inicio']): r for r in rows}
def rawblk(st): return sum(1 for _ in [])
uni = {}; amb = []
for st in sorted(covered):
    vl = covered[st]
    tops = [v for v in vl if v[1] == max(x[1] for x in vl)]
    if len(tops) == 1:
        tid, j, off, nS, cnt = tops[0]
        uni[st] = (tid, j, off)
    else:
        amb.append((st, tops))
print("unicos:", len(uni), "ambiguos:", len(amb))
for st, t in amb: print("  amb", st, t, R[st]['idioma'], R[st]['estado'], registry.CATALOGO_TEXTPOOL.get(st))
for st in uni:
    r = R[st]
    if r['idioma'] == 'no': print("  no-idioma en unicos:", st, r['estado'], uni[st])
print("\nGUION_PARALELO_TEXTPOOL = {")
for st in sorted(uni):
    tid, j, off = uni[st]
    print("    %d: (%d, %.3f, %d)," % (st, tid, j, off))
print("}")
# distribucion 185 sin_referente
sin = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='sin_referente']
byfam = Counter(R[st]['familia'] for st in sin)
raw = {}
for r in rows:
    raw[int(r['inicio'])] = int(r['raw_bloque'])
print("\n185 sin_referente por familia:", byfam)
for f in byfam:
    g=[st for st in sin if R[st]['familia']==f]
    print("  %-18s bloques=%3d tablas=%4d B=%d" % (f, len(g), len(g)*9, sum(raw[st] for st in g)))
# bloques con nombre de catalogo en 185: top families de nombres
cats = Counter(registry.CATALOGO_TEXTPOOL.get(st,'?').split('_')[0] for st in sin)
print("por prefijo de catalogo:", cats.most_common(15))
json.dump(uni, open(KIT+"/informes/t_ffcf9966/out/unicos.json","w"))
