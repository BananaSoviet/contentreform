# -*- coding: utf-8 -*-
import sys, json, struct
from collections import defaultdict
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
def J(a,b):
    a=set(a); b=set(b); return len(a&b)/max(1,len(a|b)) if (a or b) else 1.0
rec64 = {t[0]: t for t in censo300.RECORDS64}
series = [t for t in censo300.RECORDS64 if t[2]==16 and t[3]==0 and t[0] >= 1378]
print("serie 16/0 ids>=1378:", len(series), "rango", min(t[0] for t in series), max(t[0] for t in series))
# f4 == tid-1378 en todas las filas?
valid = []
for tid, cnt, stride, ver, tail in series:
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    ok = all(int.from_bytes(blob[64+r*16+4:64+r*16+6],'little') == tid-1378 for r in range(cnt))
    if ok: valid.append((tid, cnt, tail))
print("con f4=tid-1378 en todas las filas:", len(valid), "rango", min(v[0] for v in valid), max(v[0] for v in valid))
# serie continua?
ids = sorted(v[0] for v in valid); missing = [x for x in range(ids[0], ids[-1]+1) if x not in set(ids)]
print("huecos en la serie:", missing[:20], len(missing))
covered = defaultdict(list)
for tid, cnt, tail in valid:
    blob = ktgl.unpack_entry(bd, idx[tid], tid)
    for st, ne in bycount.get(cnt, []):
        best = (0, None, None)
        for o2 in range(16):
            S = frozenset(r for r in range(cnt) if blob[64+r*16+o2])
            j = J(S, ne)
            if j > best[0]: best = (j, o2, len(S))
        if best[0] >= 0.85:
            covered[st].append((tid, round(best[0],3), best[1], best[2], cnt))
print("bloques con pareja J>=0.85:", len(covered))
for st in sorted(covered):
    print("  %d <- %s" % (st, covered[st][:3]))
# tablas de la serie sin bloque
used = set(t for v in covered.values() for t,*_ in v)
print("tablas serie sin bloque asignado:", sorted(set(v[0] for v in valid) - used))
json.dump({"valid": valid, "covered": {str(k): v for k, v in covered.items()}}, open(KIT+"/informes/t_ffcf9966/out/p12b.json","w"))
