import sys, struct, time
sys.path.insert(0,'informes/t_02b42898/sondas')
from base import *
from pokopia import tables
from pokopia.container import unpack_entry
from comun import E3, D3

TARGETS = {off: set(f3(r,off) for r in rows3) - {0,9999} for off in (8,16,20,22,24,28,30,32,36,40,44,46,52)}
t0=time.time()
specs=[s for s in tables.TABLES.values() if s.kind=='records' and s.stride>=2 and s.stride<=300 and s.count and 20<=s.count<=20000]
print("specs a barrer:", len(specs))
hits=[]
for n,s in enumerate(specs):
    if s.index==1097: continue
    try:
        raw=unpack_entry(D3,E3[s.index],index=s.index)
    except Exception as e:
        continue
    need=s.header+s.stride*s.count
    if len(raw)<need: continue
    for off in range(0, s.stride-1):
        # solo offsets pares
        if off%2: continue
        vals=[]
        for r in range(s.count):
            v=struct.unpack_from("<H", raw, s.header+r*s.stride+off)[0]
            if v: vals.append(v)
        if not vals: continue
        dv=set(vals)
        if len(dv)<5: continue
        for tname,ts in TARGETS.items():
            inter=len(dv & ts)
            if inter>=5:
                rate=inter/len(dv)
                if rate>=0.5:
                    hits.append((rate, inter, len(dv), s.index, s.count, s.stride, off, tname))
print("tiempo %.1fs"%(time.time()-t0))
hits.sort(reverse=True)
for h in hits[:60]:
    print("rate=%.3f inter=%d/%d tabla=#%d count=%d stride=%d col=+%d target=+%d"%h)
print("total hits:",len(hits))
