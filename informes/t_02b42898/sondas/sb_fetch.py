# Descarga de muestra de fichas de item de Serebii (fuente externa, solo lectura)
import json, os, subprocess, sys, time, random
rows=json.load(open('informes/t_02b42898/evidencia/serebii_items_matched.json'))
have=[r for r in rows if r.get('rows')]
# muestra estratificada por +8 y seccion
import sys as _s
_s.path.insert(0,'informes/t_02b42898/sondas')
from base import rows3, f3
from collections import defaultdict
byp=defaultdict(list)
for b in have:
    r=b['rows'][0]
    byp[(f3(rows3[r],8), b['sec'])].append(b)
random.seed(7)
pick=[]
for k,v in sorted(byp.items()):
    pick += v[:2]
pick += [b for b in have if b['slug'] in ('wildflowerseeds','plainbed','mug','woodenplate','ironbed','luxurysofa')]
seen=set(); sel=[]
for b in pick:
    if b['slug'] in seen: continue
    seen.add(b['slug']); sel.append(b)
print("muestra", len(sel))
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
out='build/web/serebii'
json.dump(sel, open('informes/t_02b42898/evidencia/sb_muestra.json','w'))
n=0
for b in sel:
    fn=os.path.join(out, b['slug'].replace('/','_')+'.html')
    if os.path.isfile(fn) and os.path.getsize(fn)>1000: n+=1; continue
    rc=subprocess.run(['curl','-s','-A',UA,'-H','Accept: text/html,application/xhtml+xml','-H','Referer: https://www.serebii.net/pokemonpokopia/items.shtml','-o',fn,'-w','%{http_code}','https://www.serebii.net/pokemonpokopia/items/%s.shtml'%b['slug']],capture_output=True,text=True)
    if rc.stdout.strip()=='200': n+=1
    time.sleep(0.25)
print("descargadas ok:",n,"de",len(sel))
