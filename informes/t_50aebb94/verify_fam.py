import os, sys, hashlib, struct
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g=lambda i: ktgl.unpack_entry(b, e[i], i)
ids=[]; mds=set(); zs=[]
for i in range(len(e)):
    if e[i].raw_size==409602:
        x=g(i)
        if x[:4]==b"\x80\x80\x01\x00":
            ids.append(i); mds.add(hashlib.md5(x).hexdigest()); zs.append(x.count(0)/len(x))
print("80800100 ids:", ids, "md5 unicos:", len(mds), "ceros %.1f%%" % (100*sum(zs)/len(zs)), "cabecera:", g(ids[0])[:16].hex())
ids=[]
for i in range(len(e)):
    if e[i].raw_size==0: continue
    if 12600 <= i < 12878 and e[i].raw_size>100:
        x=g(i)
        if x[:8]==b"\xe8\x03\x00\x00\x44\x1f\x00\x00": ids.append(i)
print("e8030000-otro ids n=%d rango %s..%s primeros %s" % (len(ids), ids[0], ids[-1], ids[:8]))
# hex:00000000 resto
sz={}
for i in range(len(e)):
    r=e[i].raw_size
    if r==0: continue
    if r not in (4,4200,888,18):
        pass
import collections
c=collections.Counter()
for i in range(len(e)):
    if e[i].raw_size==0: continue
    x=g(i)
    if x[:4]==b"\x00\x00\x00\x00": c[len(x)]+=1
print("hex:00000000 tamanos:", c.most_common(8), "min", min(k for k in c if k!=4), "max", max(c))
print("sin 4/4200:", sum(v for k,v in c.items() if k not in (4,4200)), "ejemplos", sorted([k for k in c if k not in (4,4200)])[:6], sorted([k for k in c if k not in (4,4200)])[-4:])
