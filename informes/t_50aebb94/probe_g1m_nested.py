import struct, os, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in (6204, 6205, 6206):
    x = ktgl.unpack_entry(b, e[i], i)
    v, off, size = struct.unpack_from("<III", x, 0)
    print("#%d len=%d  cab12=(%d, %d, %d)  head12=%s" % (i, len(x), v, off, size, x[:12].hex()))
    y = x[off:]
    print("   en +%d: %r ver=%r total=%d hdr=%d res=%d nchunks=%d  == len(y)? %s" % (
        off, y[:4], y[4:8], *struct.unpack_from("<4I", y, 8), struct.unpack_from("<I", y, 8)[0] == len(y)))
    # chunks
    nch = struct.unpack_from("<I", y, 20)[0]
    p = struct.unpack_from("<I", y, 12)[0]
    tot = 0
    tags = []
    for k in range(nch):
        if p + 12 > len(y): break
        tag = y[p:p+4]; sub = y[p+4:p+8]; sz = struct.unpack_from("<I", y, p+8)[0]
        tags.append((tag.decode('latin1'), sub.decode('latin1'), sz)); tot += sz; p += sz
    print("   n_chunks=%d suma=%d  == len(y) %s  tags=%s" % (nch, tot, tot == len(y), tags))
