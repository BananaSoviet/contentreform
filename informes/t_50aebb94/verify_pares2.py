import struct, os, sys, collections, hashlib
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia import g1t, fdata
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g=lambda i: ktgl.unpack_entry(b, e[i], i)
# grupos de b de las 17, y prefijos de las 6 pequenas
B17=set()
for i in range(12878, 12895):
    x=g(i); c0,n=struct.unpack_from("<II",x,0); arr=struct.unpack_from("<%dI"%(2*n),x,8)
    A=arr[0::2]; B=arr[1::2]; B17.update(B)
    if i in (12880,12881,12887,12890,12893,12894):
        print("small #%d N=%d dist_b=%d prefijo=%s pasos_a=%s"%(i,n,len(set(B)),[(A[k],hex(B[k])) for k in range(4)], collections.Counter(A[k+1]-A[k] for k in range(min(n-1,200000))).most_common(4)))
print("b distintos union 17:", len(B17))
nh=set(); kt=set()
for ruta in fdata.find_fdata(ROMFS):
    for en in fdata.iter_entries(ruta):
        nh.add(en.name_hash); kt.add(en.type_ktid)
print("fdata name_hash", len(nh), "type_ktid", len(kt), "cruce b:", len(B17 & nh), len(B17 & kt))
# 1x1 y duplicados GT1G
gt=[]
for i in range(12878):
    pass
unk=[int(l.split("\t")[0]) for l in open(os.path.join(r"C:/Proyectos/dev/contentreform-kit/informes/t_377ee5d4/no-identificadas-3.0.0.txt"),encoding='utf-8') if l.strip() and not l.startswith('#')]
by=collections.defaultdict(list); c568=0; c1tex=0
for i in unk:
    if e[i].raw_size in (0,): continue
    x=ktl if False else None
    if e[i].raw_size!=568 and e[i].raw_size<600: pass
for i in unk:
    if e[i].raw_size==568:
        x=g(i)
        if x[:4]==b"GT1G": c568+=1
    if e[i].raw_size>1000000:
        x=g(i)
        if x[:4]==b"GT1G": by[hashlib.sha256(x).hexdigest()].append(i)
print("GT1G de 568 B:", c568)
dups={h:v for h,v in by.items() if len(v)>1}
print("grupos duplicados entre los GT1G >1MB:", [(len(v), v[:4]) for v in dups.values()])
# 1x1 chain
for i in (6182,):
    x=g(i); doc=g1t.parse(x)
    t=[t for t in doc.textures if t.width==1][0]
    print("1x1 de #%d: fmt 0x%02x mips %d mip0=%d chain=%d pad=%d campos=%s"%(i,t.format_code,t.mip_count,getattr(t,'mip0_size',-1),getattr(t,'chain_size',-1),getattr(t,'padding',-1),[k for k in dir(t) if not k.startswith('_')]))
