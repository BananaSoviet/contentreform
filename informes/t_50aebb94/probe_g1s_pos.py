import struct, os, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
for i in (6295, 6294, 6292, 6291, 6209, 6207):
    x = ktgl.unpack_entry(b, e[i], i)
    cnt, off = struct.unpack_from("<II", x, 0)
    pos = []
    p = x.find(b"_S2G")
    while p >= 0:
        pos.append(p); p = x.find(b"_S2G", p + 1)
    tbl = struct.unpack_from("<%dI" % (2 * cnt - 1), x, 8)
    print("#%d size=%d cnt=%d off=%d pos=%s" % (i, len(x), cnt, off, pos[:8]))
    print("   tbl[:12]=%s" % (list(tbl[:12]),))
    print("   pos diffs=%s" % ([pos[k+1]-pos[k] for k in range(min(len(pos)-1,6))],))
