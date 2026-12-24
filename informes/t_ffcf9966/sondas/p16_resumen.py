# -*- coding: utf-8 -*-
import sys, json, csv, struct
from collections import defaultdict, Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
rows = list(csv.DictReader(open(KIT+'/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv'), delimiter='\t'))
R = {int(r['inicio']): r for r in rows}
p12 = json.load(open(KIT+"/informes/t_ffcf9966/out/p12b.json"))
covered = {int(k): v for k, v in p12["covered"].items()}
def rawblk(st):
    return sum(idx[i].raw_size for i in range(st, st+9))
# cruce covered con estado
ct = Counter()
gain_bytes = 0
for st, vl in sorted(covered.items()):
    r = R.get(st)
    if not r: print("no tsv", st); continue
    best = max(vl, key=lambda x: x[1])
    if best[1] >= 0.90:
        ct[(r['idioma'], r['estado'])] += 1
    else:
        ct[(r['idioma'], r['estado'], '<0.90')] += 1
print("cruze serie 16B (pares J>=0.85) con estado TSV:", dict(ct))
# candidatos: 59 mapa + 29 columna (con idioma), cuantos tienen serie 16B
m59 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_mapa']
c29 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_columna']
print("candidato_mapa 59: con serie16:", sum(1 for st in m59 if st in covered and max(v[1] for v in covered[st])>=0.85))
print("candidato_columna 29: con serie16:", sum(1 for st in c29 if st in covered))
s185 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='sin_referente']
hits185 = [(st, covered[st]) for st in s185 if st in covered and max(v[1] for v in covered[st])>=0.90]
print("sin_referente 185 con serie16 J>=0.90:", len(hits185), "raw bytes:", sum(rawblk(st) for st,_ in hits185))
for st, vl in hits185:
    print("   %d N=%s ne=%s raw=%d cat=%s <- %s" % (st, R[st]['count'], R[st]['ne_es'], rawblk(st), registry.CATALOGO_TEXTPOOL.get(st,'?'), vl))
# multiplicidad de pares (ambiguedad)
amb = [(st, vl) for st, vl in hits185 if len([v for v in vl if v[1]>=0.90]) > 1]
print("ambiguos en sin_referente:", amb)
# #1706: bloques y bytes
for st in (3105, 3114, 3123):
    r = R[st]
    print("1706:", st, r['estado'], r['idioma'], r['familia'], r['count'], r['ne_es'], rawblk(st), registry.CATALOGO_TEXTPOOL.get(st))
# 2070..2249 personality: estado
print("\nPokemonTalk_Personality bloques 18:")
for k in range(18):
    st = 2070+9*k
    r = R.get(st); print("  %d %s %s ne=%s raw=%d" % (st, r['estado'], r['familia'], r['ne_es'], rawblk(st)))
