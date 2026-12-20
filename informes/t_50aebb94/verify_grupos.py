import struct, os, sys, collections, hashlib
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia import g1t
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
g=lambda i: ktgl.unpack_entry(b, e[i], i)
for i in range(12878, 12895):
    x=g(i); c0,n=struct.unpack_from("<II",x,0); arr=struct.unpack_from("<%dI"%(2*n),x,8)
    A=arr[0::2]; B=arr[1::2]; cb=collections.Counter(B)
    print("#%d N=%7d a_max=%9d b_dist=%4d top_b=%s" % (i, n, A[-1], len(cb), [(hex(v),c) for v,c in cb.most_common(2)]))
# GT1G: duplicados y 1x1
unk=[int(l.split("\t")[0]) for l in open(os.path.join(r"C:/Proyectos/dev/contentreform-kit/informes/t_377ee5d4/no-identificadas-3.0.0.txt"),encoding='utf-8') if l.strip() and not l.startswith('#')]
by=collections.defaultdict(list); info={}
for i in unk:
    if e[i].raw_size==0: continue
    x=g(i)
    if x[:4]!=b"GT1G": continue
    by[hashlib.sha256(x).hexdigest()].append(i); info[i]=(len(x), g1t.parse(x).textures)
dups={h:v for h,v in by.items() if len(v)>1}
for h,v in dups.items():
    tx=[(t.width,t.height,"0x%02x"%t.format_code) for t in info[v[0]][1]]
    print("dup sha %s n=%d len=%d tex=%s ids=%s" % (h[:8], len(v), info[v[0]][0], tx, v))
for i in (6179, 6182):
    for t in info[i][1]:
        if t.width==1:
            print("1x1 #%d fmt=0x%02x mip0=%d chain=%d aligned=%d padding=%d" % (i, t.format_code, t.mip0_size, t.chain_size, t.chain_size_aligned, t.padding)); break
print("GT1G 568 B:", [i for i in info if info[i][0]==568][:40], "n=", sum(1 for i in info if info[i][0]==568))
