import sys, struct, time, json
sys.path.insert(0,'informes/t_02b42898/sondas')
from base import *
from pokopia import tables
from pokopia.container import unpack_entry
from comun import E3, D3
from collections import Counter

OFFS=(8,16,20,22,24,28,30,36,40,44,46,52)
TARGETS = {off: set(f3(r,off) for r in rows3) - {0,9999} for off in OFFS}
# vector de cada campo para permitir comparar por fila
t0=time.time()
specs=[s for s in tables.TABLES.values() if s.kind=='records' and 2<=s.stride<=300 and s.count and 20<=s.count<=20000]
hits=[]
for s in specs:
    if s.index==1097: continue
    try:
        raw=unpack_entry(D3,E3[s.index],index=s.index)
    except Exception:
        continue
    if len(raw)<s.header+s.stride*s.count: continue
    for off in range(0, s.stride-1, 2):
        dv=set()
        for r in range(s.count):
            v=struct.unpack_from("<H", raw, s.header+r*s.stride+off)[0]
            if v: dv.add(v)
        if len(dv)<5: continue
        rng=len(dv)/max(1,(max(dv)-min(dv)+1))
        for tname,ts in TARGETS.items():
            inter=dv & ts
            if len(inter)>=5:
                hits.append(dict(rate=round(len(inter)/len(dv),3), inter=len(inter), ndv=len(dv), rng=round(rng,3), table=s.index, count=s.count, stride=s.stride, col=off, target=tname))
print("tiempo %.1f"%(time.time()-t0), "hits", len(hits))
json.dump(hits, open('informes/t_02b42898/evidencia/scan_hits.json','w'))
by=Counter(h['target'] for h in hits)
print("hits por target:", sorted(by.items()))
for t in OFFS:
    h=[x for x in hits if x['target']==t and x['ndv']>=10 and x['count']>=50 and x['rng']<0.85]
    h.sort(key=lambda x:(x['inter'], -x['ndv']), reverse=True)
    print("== target +%d : %d hits filtrados"%(t,len(h)))
    for x in h[:8]: print("   ",x)
