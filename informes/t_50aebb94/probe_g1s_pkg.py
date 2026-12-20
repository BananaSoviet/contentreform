import struct, os, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia import g1s
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
ok = 0; tot = 0; ident = 0
for i in (6207, 6209, 6291, 6292, 6294, 6295):
    x = ktgl.unpack_entry(b, e[i], i)
    pkg = g1s.parse_package(x)
    ok += 1; tot += len(pkg.shaders)
    ident += int(g1s.pack_package(pkg) == x)
    print("#%d size=%d count=%d shaders=%d ident=%s" % (i, len(x), struct.unpack_from("<I", x, 0)[0], len(pkg.shaders), g1s.pack_package(pkg) == x))
print("paquetes ok", ok, "shaders", tot, "pack identico", ident)
