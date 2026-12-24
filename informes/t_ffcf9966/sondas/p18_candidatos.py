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
series = set(v[0] for v in p12["valid"])
rec64 = {t[0]: t for t in censo300.RECORDS64}
print("== 59 candidato_mapa (con idioma) ==")
m59 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_mapa']
grp = Counter()
for st in m59:
    r = R[st]; ref = r['referente'].lstrip('#')
    tids = [int(x) for x in ref.split('+')[0].split(',') if x.strip().isdigit()]
    tid = tids[0] if tids else None
    t = rec64.get(tid) or registry.TABLES.get(tid)
    is_ser = any(v[0] in series for v in covered.get(st, []) if v[1]>=0.90)
    print("%5d N=%-4s ne=%-4s cat=%-26s ref=#%s via=%s serie16=%s" % (st, r['count'], r['ne_es'], registry.CATALOGO_TEXTPOOL.get(st,'?')[:26], tid, r['via'], is_ser))
    grp[is_ser]+=1
print("resumen mapa: serie16", grp)
print("\n== 29 candidato_columna (con idioma) ==")
c29 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_columna']
for st in c29:
    r = R[st]; ref=r['referente']
    tid = int(ref.split('+')[0].lstrip('#'))
    s = registry.TABLES.get(tid) or rec64.get(tid)
    is_ser = any(v[0] in series for v in covered.get(st, []) if v[1]>=0.85)
    print("%5d N=%-4s ne=%-4s cat=%-26s ref=%-12s via=%-32s serie16=%s" % (st, r['count'], r['ne_es'], registry.CATALOGO_TEXTPOOL.get(st,'?')[:26], ref, r['via'], is_ser))
