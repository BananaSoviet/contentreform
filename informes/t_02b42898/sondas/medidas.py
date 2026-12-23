import sys, json, re
sys.path.insert(0,'informes/t_02b42898/sondas')
from base import *
from collections import Counter, defaultdict
OUT={}
bl=json.load(open('informes/t_02b42898/evidencia/bulba2.json'))
m=[b for b in bl if 'rows' in b]

# ---- +32: orden de la bolsa (Bulbapedia: "as they are ordered when the player holds to sort their bag")
seq=[]
for b in m:
    cands=[x for x in b['rows'] if rows3[x][38]!=18] or b['rows']
    seq.append((b['order'], b['name'], b['cat'], sorted(b['rows'])))
seq.sort()
# un representante por item Bulbapedia: la fila "primaria" (menor +32 != 9999)
one=[]
for o,n,cat,rs in seq:
    cand=[x for x in rs if f3(rows3[x],32)!=9999]
    if not cand: continue
    x=min(cand, key=lambda r: f3(rows3[r],32))
    one.append((o,n,x,f3(rows3[x],32)))
print("items con +32!=9999:",len(one))
vals=[v for _,_,_,v in one]
inv=sum(1 for i in range(len(vals)-1) if vals[i]>vals[i+1])
ties=sum(1 for i in range(len(vals)-1) if vals[i]==vals[i+1])
# pares discordantes (Kendall) muestreo completo O(n^2) 1500^2 ok
disc=tot=0
for i in range(len(vals)):
    for j in range(i+1,len(vals)):
        tot+=1
        if vals[i]>vals[j]: disc+=1
print("+32 vs orden bolsa: consecutivos invertidos %d/%d, empates %d, pares discordantes %d/%d (%.2f%% concordantes)"%(inv,len(vals)-1,ties,disc,tot,100*(1-disc/tot)))
OUT['plus32']=dict(n=len(vals),inv=inv,ties=ties,disc=disc,tot=tot)
# tambien +16 para contraste
vals16=[]
for o,n,cat,rs in seq:
    cand=[x for x in rs if f3(rows3[x],16)!=9999]
    if not cand: continue
    x=min(cand, key=lambda r: f3(rows3[r],16))
    vals16.append(f3(rows3[x],16))
disc16=sum(1 for i in range(len(vals16)) for j in range(i+1,len(vals16)) if vals16[i]>vals16[j])
print("+16 mismo test: pares discordantes %d/%d (%.2f%% concordantes)"%(disc16,tot,100*(1-disc16/tot)))
OUT['plus16']=dict(disc=disc16,tot=tot)

# ---- +38: bolsa (Bulbapedia Category)
def cat(b): return re.split(r'\(',b['catraw'])[0].replace('*','').replace('[[fn 2]]','').strip()
ct=defaultdict(Counter)
for b in m:
    for r in b['rows']:
        ct[rows3[r][38]][cat(b)]+=1
tot_all=0; ok_all=0; det={}
for v,c in sorted(ct.items()):
    n=sum(c.values()); top,nn=c.most_common(1)[0]
    det[v]=(top,nn,n)
    tot_all+=n; ok_all+=nn
print("+38 -> Category Bulbapedia: %d/%d filas en la categoria dominante (%.1f%%); valores:"%(ok_all,tot_all,100*ok_all/tot_all))
for v in sorted(det): print("   +38=%-2d -> %-10s %4d/%4d"%(v,det[v][0],det[v][1],det[v][2]))
OUT['plus38']=dict(ok=ok_all,tot=tot_all,det={str(k):v for k,v in det.items()})

# ---- +8: Trade Value (Serebii)
res=json.load(open('informes/t_02b42898/evidencia/sb_parsed.json'))
ok=0;n=0; bad=[]
for r in res:
    if r['tv'] is None: continue
    n+=1
    cands=[x for x in r['rows'] if rows3[x][38]!=18] or r['rows']
    if f3(rows3[cands[0]],8)==r['tv']: ok+=1
    else: bad.append((r['name'], f3(rows3[cands[0]],8), r['tv']))
print("+8 == Serebii Trade Value Standard: %d/%d (%.1f%%); fallos: %s"%(ok,n,100*ok/n,bad))
OUT['plus8']=dict(ok=ok,n=n,bad=bad)

# ---- +18
nz=[i for i,r in enumerate(rows3) if f3(r,18)!=0]
g=defaultdict(list)
for i in nz: g[f3(rows3[i],18)].append(i)
same_ni=sum(1 for k,v in g.items() if len(set(f3(rows3[x],34) for x in v))==1)
inr=sum(1 for i in nz if f3(rows3[i],18)<6000)
selfh=sum(1 for i in nz if f3(rows3[i],18)==i)
head44=sum(1 for k in g if f3(rows3[k],44)&0x100)
min16=sum(1 for k,v in g.items() if f3(rows3[k],16)==min(f3(rows3[x],16) for x in v))
print("+18: filas %d, grupos %d, destino en rango %d/%d, mismo nameIndex %d/%d grupos, autocabeza %d, cabeza con +44&0x100 %d/%d, cabeza con +16 minimo %d/%d"%(len(nz),len(g),inr,len(nz),same_ni,len(g),selfh,head44,len(g),min16,len(g)))
OUT['plus18']=dict(rows=len(nz),groups=len(g),inr=inr,same_ni=same_ni,selfh=selfh,head44=head44,min16=min16)
json.dump(OUT, open('informes/t_02b42898/evidencia/medidas.json','w'), indent=1)
