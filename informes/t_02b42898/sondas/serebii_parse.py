import sys, json, re
sys.path.insert(0,'informes/t_02b42898/sondas')
from base import *
from collections import Counter, defaultdict
from comun import LANGS, g3, _slots_nombres, tables
p=r"C:\Users\eduar\AppData\Local\hermes\profiles\worker\cache\web\www.serebii.net-2608a43c62.md"
c=open(p,encoding='utf-8').read()
sec=None; rows=[]
for l in c.split('\n'):
    if l.startswith('## List of '):
        sec=l[len('## List of '):].strip(); continue
    if not l.startswith('|'): continue
    cells=[x.strip() for x in l.strip().strip('|').split(' | ')]
    if len(cells)<5 or not cells[0].startswith('[![') or 'items/' not in cells[0]: continue
    m=re.match(r'\[\[!\[.*?\]\(.*?\)\]\(.*?\)\]|(?:\[!\[.*?\]\(.*?\)\]\(.*?\))', cells[0])
    slug=re.search(r'/items/([^)]+)\.shtml', cells[0])
    slug=slug.group(1) if slug else ''
    nm=re.sub(r'\[([^\[\]]*)\]\([^)]*\)', r'\1', cells[1]).strip()
    tagl=re.findall(r'/items/(decoration|food|relaxation|road|toy)\.shtml', cells[3])
    tag=tagl[0] if tagl else ''
    rows.append(dict(sec=sec, name=nm, slug=slug, tag=tag))
print("serebii items:",len(rows), Counter(r['sec'] for r in rows).most_common())
print("tags:",Counter(r['tag'] for r in rows).most_common())
json.dump(rows, open('informes/t_02b42898/evidencia/serebii_items.json','w'))
# EN names of our table
i=LANGS.index('en'); blob=g3(4914+i); spec=tables.get(4914+i,"3.0.0")
slots,count=_slots_nombres(blob,spec)
def en_name(r):
    ni=f3(rows3[r],34)
    if not ni: return ""
    k=6*(ni+3-4)
    if 0<=k<len(slots): return re.sub(r'\s+',' ',slots[k].decode('utf-8','replace')).strip()
    return ""
byname=defaultdict(list)
for r in range(6000):
    n=en_name(r)
    if n: byname[n].append(r)
def norm(s): return re.sub(r'\s+',' ',s).strip().lower()
bn={norm(n):n for n in byname}
m=0
for b in rows:
    k=norm(b['name'])
    if k in bn: b['rows']=byname[bn[k]]; m+=1
print("matched to #1097:",m,"/",len(rows))
# crosstabs
ct=defaultdict(Counter); tg=defaultdict(Counter)
for b in rows:
    for r in b.get('rows',[]):
        ct[b['sec']][rows3[r][38]]+=1
        if b['tag']: tg[b['tag']][(rows3[r][42],rows3[r][43],f3(rows3[r],30),f3(rows3[r],46),f3(rows3[r],44),f3(rows3[r],52))]+=1
print("\n== +38 vs seccion Serebii")
for k in sorted(ct, key=lambda k:-sum(ct[k].values())):
    print("  %-18s n=%4d %s"%(k,sum(ct[k].values()),ct[k].most_common(4)))
print("\n== tag vs campos")
for k in tg:
    print("  tag",k,"n=",sum(tg[k].values()), tg[k].most_common(5))
json.dump(rows, open('informes/t_02b42898/evidencia/serebii_items_matched.json','w'))
