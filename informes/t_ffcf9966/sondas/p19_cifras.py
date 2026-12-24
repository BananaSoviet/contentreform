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
def rawblk(st): return sum(idx[i].raw_size for i in range(st, st+9))
print("== #1706 filas ==")
b = ktgl.unpack_entry(bd, idx[1706], 1706)
for r in range(4):
    row = b[64+r*20:64+(r+1)*20]
    ids = struct.unpack("<10H", row)
    print(" fila", r, ids)
    if r > 0:
        st = ids[0]
        print("   == bloque", st, "ids tabla bloque:", struct.unpack("<9H", row[:18]) == tuple(range(st, st+9)), "ultimo u16:", ids[9])
print("\n== serie 16B: pares por estado ==")
groups = defaultdict(list)
for st, vl in sorted(covered.items()):
    r = R.get(st)
    if not r: continue
    best = max(vl, key=lambda x: x[1])
    groups[(r['idioma'], r['estado'], host := ('ge90' if best[1] >= 0.90 else 'lt90'))].append((st, best))
for k, v in sorted(groups.items()):
    tb = sum(rawblk(st) for st,_ in v)
    print(k, len(v), "tablas", len(v)*9, "B", tb)
    if k[0]=='si' and k[1]=='sin_referente':
        for st, best in v: print("    ", st, R[st]['count'], R[st]['ne_es'], R[st]['familia'], registry.CATALOGO_TEXTPOOL.get(st), best)
print("\n== candidato_columna: reuso de (tab,off,w) ==")
c29 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_columna']
reuse = Counter()
for st in c29:
    ref = R[st]['referente']; reuse[ref] += 1
print("columnas reutilizadas por >1 bloque:", [(k,v) for k,v in reuse.items() if v>1])
print("\n== candidato_mapa no-serie: tabla y #bloques que comparten ref ==")
m59 = [int(r['inicio']) for r in rows if r['idioma']=='si' and r['estado']=='candidato_mapa']
series = set(v[0] for v in p12["valid"])
non = []
for st in m59:
    if not any(v[0] in series for v in covered.get(st, []) if v[1]>=0.85):
        non.append(st)
cr = Counter(R[st]['referente'] for st in non)
print("no-serie:", len(non), "refs repetidas:", [(k,v) for k,v in cr.items() if v>1])
print("totales sin_referente originales 185:", sum(rawblk(int(r['inicio'])) for r in rows if r['idioma']=='si' and r['estado']=='sin_referente'))
# bytes de los 185 que pasan a algo
for st in (3105, 3114, 3528):
    print("bloque", st, rawblk(st), R[st]['estado'])
