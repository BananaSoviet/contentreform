# -*- coding: utf-8 -*-
import sys, json, csv
KIT=r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0,KIT)
from pokopia.tables import registry
registry.activate("3.0.0")
rows=list(csv.DictReader(open(KIT+'/informes/t_6f7eefdb/censo-bloques-3.0.0.tsv'),delimiter='\t'))
R={int(r['inicio']):r for r in rows}
p12=json.load(open(KIT+'/informes/t_ffcf9966/out/p12b.json'))
cov={int(k):v for k,v in p12['covered'].items()}
amb=[st for st,vl in cov.items() if len([v for v in vl if v[1]==max(x[1] for x in vl)])>1]
gp=set(registry.GUION_PARALELO_TEXTPOOL)
ver_new={3105,3114,3123}
para=set()
for st in gp:
    if st not in ver_new: para.add(st)
for st in amb:
    if R[st]['idioma']=='si' and st not in ver_new: para.add(st)
print("paralela_guion (inferencia) bloques:", len(para), "tablas", 9*len(para), "B", sum(int(R[st]['raw_bloque']) for st in para))
from collections import Counter
print("origen de paralela:", Counter(R[st]['estado'] for st in para), Counter(R[st]['idioma'] for st in para))
# estados p3
est={}
for st,r in R.items():
    e=r['estado']; ref=r['referente']; via=r['via']
    if st in ver_new:
        e='verificado'; ref='#1706'
        via='fila de #1706' if r['idioma']=='si' else ''
    elif st in para:
        e='paralela_guion'; ref='#%d' % (registry.GUION_PARALELO_TEXTPOOL[st][0] if st in gp else max(cov[st], key=lambda x:x[1])[0])
        via='inferencia'
    est[st]=(e,ref,via)
c=Counter((R[st]['idioma'], est[st][0]) for st in R)
print("estado p3:", dict(c))
for k in sorted(set(e for _,e in c)):
    bl=[st for st in R if est[st][0]==k and R[st]['idioma']=='si']
    print("  %-16s si: %3d bloques %4d tablas %d B" % (k, len(bl), 9*len(bl), sum(int(R[st]['raw_bloque']) for st in bl)))
# escribe TSV
with open(KIT+'/informes/t_ffcf9966/censo-bloques-referentes.tsv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f,delimiter='\t',lineterminator='\n')
    w.writerow(['inicio','fin','count','ne_es','bytes_es','raw_bloque','familia','idioma','estado_23dic','referente_23dic','estado_p3','referente_p3','via_p3','evidencia'])
    for st in sorted(R):
        r=R[st]; e,ref,via=est[st]
        ev='informes/t_ffcf9966 (p19, p21, p22)' if e in ('paralela_guion',) or st in ver_new else ''
        w.writerow([r['inicio'],r['fin'],r['count'],r['ne_es'],r['bytes_es'],r['raw_bloque'],r['familia'],r['idioma'],r['estado'],r['referente'],e,ref,via,ev])
print("tsv escrito: 298 filas")
