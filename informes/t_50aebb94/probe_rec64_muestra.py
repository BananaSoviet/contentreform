import struct, os, sys
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX")); b = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
n48 = []; n4 = []
for i in range(len(e)):
    if e[i].raw_size < 100 or e[i].raw_size > 50000:
        continue
    x = ktgl.unpack_entry(b, e[i], i)
    if len(x) < 64: continue
    c0, c1 = struct.unpack_from("<II", x, 0)
    if c1 == 0 and 1 <= c0 <= 20000 and not any(x[8:64]):
        if 64 + c0*48 == len(x): n48.append((i, c0, len(x)))
        if 64 + c0*4 + 4 == len(x): n4.append((i, c0, len(x)))
print("stride48:", len(n48), n48[:6])
print("stride4+4:", len(n4), n4[:6])
for i, c0, n in n48[:3]:
    x = ktgl.unpack_entry(b, e[i], i)
    print("#%d n=%d c0=%d hdr=%s" % (i, n, c0, x[:64].hex()))
    print("   fila0: %s" % x[64:64+48].hex())
    print("   fila1: %s" % x[64+48:64+96].hex())
    print("   fila2: %s" % x[64+96:64+144].hex())
for i, c0, n in n4[:3]:
    x = ktgl.unpack_entry(b, e[i], i)
    print("#%d n=%d c0=%d hdr=%s" % (i, n, c0, x[:64].hex()))
    print("   cola4: %s  filas: %s" % (x[-68:].hex(), x[64:64+24].hex()))
