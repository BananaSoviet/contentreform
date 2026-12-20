import struct, os, sys, csv, collections
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g=lambda i: ktgl.unpack_entry(b, e[i], i)
x=g(6734); nz=[k for k,v in enumerate(x) if v]
u16=struct.unpack_from("<%dH"%(len(x)//2), x, 0)
print("#6734 len",len(x),"no nulos",len(nz),"u16 distintos",len(set(u16)),"max",max(u16))
for i in (6211,6213):
    y=g(i); print("#%d len %d ceros %.1f%%"%(i,len(y),100*y.count(0)/len(y)))
for i in (6214,6215):
    y=g(i); print("#%d len %d float0 %.4f"%(i,len(y),struct.unpack_from("<f",y,0)[0]))
x=g(6297); c0,c1,o0,o1=struct.unpack_from("<4I",x,0)
print("#6297 len",len(x),"c0",c0,"c1",c1,"primer u32 tras cab",o0,"(len-o0)%%c1",(len(x)-o0)%c1)
rows=list(csv.DictReader(open(r"C:/Proyectos/dev/contentreform-kit/informes/t_50aebb94/out/familias-3.0.0.csv",encoding='utf-8')))
print("csv cols:", list(rows[0].keys()))
f6=[r for r in rows if r['fam']=='hex:06000000']; f6.sort(key=lambda r:-int(r['raw']))
print("hex:06000000 top10 suma", sum(int(r['raw']) for r in f6[:10]), "total", sum(int(r['raw']) for r in f6))
sig=sum(1 for r in f6 if r.get('first8','').startswith('0600000034000000'))
print("f6 con sig8 0600000034000000:", sig, "de", len(f6))
# hex:21000000 2032 con firma
c=0; tot=0
for i in range(len(e)):
    if e[i].raw_size==2032:
        y=g(i)
        if y[:8]==bytes.fromhex('210000000c000102'):
            c+=1; u=struct.unpack_from("<%dI"%(len(y)//4), y, 0); tot=len(set(u))
print("210000000c000102 de 2032 B:", c, "u32 distintos:", tot)
