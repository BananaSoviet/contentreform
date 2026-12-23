import re, json
from collections import Counter
p=r"C:\Users\eduar\AppData\Local\hermes\profiles\worker\cache\web\bulbapedia.bulbagarden.net-6f251189db.md"
c=open(p,encoding='utf-8').read()
i=c.find('| Item | Category'); j=c.find('### Notes')
sec=c[i:j]
lines=[l for l in sec.split('\n') if l.startswith('|')][2:]
def clean(s):
    # drop images
    s=re.sub(r'\[!\[.*?\]\(.*?\)\]\(.*?\)','',s)
    s=re.sub(r'\[([^\]]*)\]\([^)]*\)',r'\1',s)
    s=s.replace('\','')
    return s.strip(' *\xa0')
rows=[]
for l in lines:
    cells=[x.strip() for x in l.strip().strip('|').split(' | ')]
    if len(cells)<7: continue
    img_item, itemcell, catcell, desc, cls, recipe, paint = cells[:7]
    m=re.search(r'\[([^\]!]+)\]\(', itemcell)
    name=m.group(1) if m else itemcell
    rows.append(dict(order=len(rows), name=name, cat=clean(catcell), cls=cls, recipe=recipe, paint=paint, desc=desc))
print("rows",len(rows))
print("cat:",Counter(r['cat'] for r in rows).most_common(30))
print("cls raw sample:",[r['cls'][:120] for r in rows[:3]])
print("cls cleaned:",Counter(clean(r['cls']) for r in rows).most_common(20))
print("paint:",Counter(r['paint'] for r in rows))
print("recipe:",Counter(r['recipe'] for r in rows))
json.dump(rows, open('informes/t_02b42898/evidencia/bulba_items.json','w'))
