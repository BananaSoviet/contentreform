import json, os, re, sys
sys.path.insert(0,'informes/t_02b42898/sondas')
from base import rows3, f3
from collections import Counter, defaultdict
sel=json.load(open('informes/t_02b42898/evidencia/sb_muestra.json'))
WORDS={'one':1,'two':2,'three':3,'four':4,'five':5}
res=[]
for b in sel:
    fn=os.path.join('build/web/serebii', b['slug'].replace('/','_')+'.html')
    if not os.path.isfile(fn): continue
    h=open(fn,encoding='utf-8',errors='replace').read()
    txt=re.sub(r'<[^>]+>',' ',h)
    txt=re.sub(r'&nbsp;',' ',txt); txt=re.sub(r'\s+',' ',txt)
    tv=re.search(r'Trade Value.*?Standard\s+([\d,]+)\s+Favorite:?\s*([\d,]+)', txt)
    pc=re.search(r'(\d+)\s+Pokémetal', txt) or re.search(r'(\d+)\s+Pok.metal', txt)
    paint=re.search(r'You may paint (\w+) different parts', txt)
    tag=re.search(r'Tag\s+([A-Za-z]+)', txt)
    tagn=re.findall(r'/items/(decoration|food|relaxation|road|toy)\.shtml', h)
    res.append(dict(slug=b['slug'], name=b['name'], sec=b['sec'], rows=b['rows'],
        tv=int(tv.group(1).replace(',','')) if tv else None, tvf=int(tv.group(2).replace(',','')) if tv else None,
        print_cost=int(pc.group(1)) if pc else None,
        paint=WORDS.get(paint.group(1).lower()) if paint else 0,
        tag=(tagn[0] if tagn else '')))
ok=[r for r in res if r['tv'] is not None]
print("fichas parseadas:", len(res), "con Trade Value:", len(ok), "sin:", len(res)-len(ok))
# comparacion +8 vs Trade Value Standard (una fila por item: la de +38 != 18)
match=0; bad=[]; pairs=Counter()
for r in ok:
    cands=[x for x in r['rows'] if rows3[x][38]!=18] or r['rows']
    for x in cands[:1]:
        v=f3(rows3[x],8)
        pairs[(v, r['tv'])]+=1
        if v==r['tv']: match+=1
        else: bad.append((r['name'], r['sec'], 'row+8=%d'%v, 'serebii=%d'%r['tv']))
print("coincidencias +8 == Trade Value Standard: %d / %d"%(match,len(ok)))
print("fallos:", bad[:25])
print("\npaint (Serebii, partes pintables) vs campos de la fila primaria:")
ct=defaultdict(Counter)
for r in res:
    if not r['paint']: continue
    cands=[x for x in r['rows'] if rows3[x][38]!=18] or r['rows']
    x=cands[0]; rr=rows3[x]
    for off in (20,22,36,40,42,43,44,46,48,51,52,54):
        v=rr[off] if off in (42,43,48,51,54) else f3(rr,off)
        ct[off][(r['paint'],v)]+=1
for off in (22,36,40,44,46,48,52,54,42,43):
    print(" +%02d"%off, sorted(ct[off].items())[:12])
json.dump(res, open('informes/t_02b42898/evidencia/sb_parsed.json','w'))
