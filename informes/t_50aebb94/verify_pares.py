import struct, os, sys, collections, hashlib
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia import g1t
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g=lambda i: ktgl.unpack_entry(b, e[i], i)
# (3) pares grandes
tot_b=set()
for i in range(12878, 12895):
    x=g(i); c0,n=struct.unpack_from("<II",x,0)
    if 8+8*n!=len(x):
        print("#%d no pares n=%d len=%d c0=%d"%(i,n,len(x),c0)); continue
    arr=struct.unpack_from("<%dI"%(2*n),x,8)
    A=arr[0::2]; B=arr[1::2]
    d=collections.Counter(A[k+1]-A[k] for k in range(n-1))
    cb=collections.Counter(B)
    tot_b.update(cb)
    print("#%d len=%d N=%d a0=%d amax=%d crescente=%s dist_b=%d top_b=%s"%(i,len(x),n,A[0],A[-1], all(A[k+1]>A[k] for k in range(n-1)), len(cb), cb.most_common(2)))
    if i in (12892,12889): print("   deltas:", d.most_common(8), " primeras:", A[:5], hex(B[0]), hex(B[1]))
    if i in (12878,12885,12888,12891,12879,12882,12883,12884,12886):
        print("   prefijo:", [(A[k], hex(B[k])) for k in range(4)])
print("b distintos union 11 grandes:", len(tot_b))
x=g(12893); c0,n=struct.unpack_from("<II",x,0); arr=struct.unpack_from("<%dI"%(2*n),x,8)
print("#12893 N=%d a=%s b=%s"%(n, arr[0:8:2], set(arr[1::2]) if n<10 else list(set(arr[1::2]))[:3]))
# (1) 1x1: 568 B ficheros
ids568=[i for i in range(len(e)) if e[i].raw_size==568]
print("ficheros de 568 B:", len(ids568), ids568[:4])
if ids568:
    x=g(ids568[0]); doc=g1t.parse(x); t=doc.textures[0]
    print("  #%d tex %dx%d fmt 0x%02x mips %d fields=%s"%(ids568[0], t.width, t.height, t.format_code, t.mip_count, {k:getattr(t,k) for k in dir(t) if not k.startswith('_') and isinstance(getattr(t,k),(int,bytes,str))}))
