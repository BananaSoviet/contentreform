# -*- coding: utf-8 -*-
import sys, struct, random
KIT = r"C:/Proyectos/dev/contentreform-kit"; sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
def datos(t): return ktgl.unpack_entry(bd, idx[t], t)
def mask(st):
    x = datos(st+5); tx = textpool.parse(st+5, x).textos(x)
    return frozenset(i for i,s in enumerate(tx) if s)
random.seed(11)
rows=[]
for st,(tab,j,off) in sorted(registry.GUION_PARALELO_TEXTPOOL.items()):
    b=datos(tab); N=(len(b)-64)//16
    fs=[b[64+i*16:64+(i+1)*16] for i in range(N)]
    S=frozenset(i for i,r in enumerate(fs) if r[off]); T=mask(st)
    best=max(len(S & frozenset(random.sample(range(N),len(T))))/len(S | frozenset(random.sample(range(N),len(T)))) for _ in range(40))
    rows.append((st,tab,N,len(T),round(j,3),round(best,3)))
fr=[r for r in rows if r[5]>=0.85]
print("pares con J real >=0.85 y control barajado >=0.85:", fr)
print("pares con N<=len(T)+2 o ne/N>=0.95:", [r for r in rows if r[3]>=0.95*r[2]])
for r in fr:
    print("  %, ".replace(', ',': '))
import collections
print("distribucion de max barajado:", collections.Counter(round(r[5],2) for r in rows).most_common())
print("densidad ne/N: min=%.2f mediana=%.2f max=%.2f" % (min(r[3]/r[2] for r in rows), sorted(r[3]/r[2] for r in rows)[len(rows)//2], max(r[3]/r[2] for r in rows)))
# 3528 (excluido de GUION): su par #1487 tiene 14 filas y 14 con texto -> control trivial
st, tab = 3528, 1487
b = datos(tab); N = (len(b)-64)//16; fs = [b[64+i*16:64+(i+1)*16] for i in range(N)]
S = frozenset(i for i,r in enumerate(fs) if r[0]); T = mask(st)
best = max(len(S & frozenset(random.sample(range(N), len(T)))) / len(S | frozenset(random.sample(range(N), len(T)))) for _ in range(40))
print("excluido 3528: tabla #1487 N=%d |texto|=%d J=%.3f max barajado=%.3f -> no discrimina" % (N, len(T), len(S & T)/len(S | T), best))
