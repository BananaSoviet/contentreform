import hashlib, os, sys, collections
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia import g1t
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in (6182, 6179, 6190, 6212):
    x = ktgl.unpack_entry(b, e[i], i)
    doc = g1t.parse(x)
    c = collections.Counter((t.width, t.height, "0x%02x"%t.format_code) for t in doc.textures)
    print("#%d len=%d ver=%s hdr=%d ntex=%d md5=%s" % (i, len(x), doc.version, doc.header_size, len(doc.textures), hashlib.md5(x).hexdigest()))
    print("   ", c.most_common())
    print("   mips:", collections.Counter((t.width,t.height,t.mip_count) for t in doc.textures).most_common(6))
    print("   campos:", [k for k in dir(doc) if not k.startswith('_')])
