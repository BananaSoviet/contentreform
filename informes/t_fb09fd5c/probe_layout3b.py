import struct, zlib
BAK = r"C:/Proyectos/dev/contentreform-kit/build/backups/20261219-183417-G00-CMNDAT.BIN"
REAL = r"C:/games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN"
def payload(p):
    d = open(p, "rb").read(); ln = struct.unpack_from("<I", d, 0x10)[0]
    return d, zlib.decompress(d[0x130:ln])
d_old, old = payload(BAK); d_new, new = payload(REAL)
INV_OLD, INV_NEW = 0x46ECEA, 4692642
print("old base %d  0x%X ; new base %d 0x%X" % (INV_OLD, INV_OLD, INV_NEW, INV_NEW))
print("delta", INV_NEW - INV_OLD, "len delta", len(new) - len(old))
print("bytes antes de la region nueva (16):", new[INV_NEW-16:INV_NEW].hex())
print("bytes despues de 130 records (32):", new[INV_NEW+650:INV_NEW+682].hex())
for i in range(95, 135):
    r = new[INV_NEW+5*i:INV_NEW+5*i+5]
    raw = struct.unpack_from("<I", r, 0)[0]
    ro = old[INV_OLD+5*i:INV_OLD+5*i+5] if i < 130 else b""
    print("slot %3d raw %s id %5d var %6d cnt %3d | old %s" % (i, r.hex(), raw & 0x1FFF, raw >> 13, r[4] if len(r)>4 else -1, ro.hex()))
