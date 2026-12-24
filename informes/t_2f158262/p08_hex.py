import os, struct, sys
sys.path.insert(0, "C:/Proyectos/dev/contentreform-kit")
from pokopia import fdata
ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
ruta = [r for r in fdata.find_fdata(ROMFS) if r.endswith("0x2943e4da.fdata")][0]
ents = {e.name_hash: e for e in fdata.iter_entries(ruta)}
b = fdata.read_entry_from(ruta, ents[0x6D011726])
for start in (34560, 36120):
    print("-- @%d len=%d" % (start, len(b)))
    for i in range(start, min(len(b), start + 160), 16):
        chunk = b[i:i+16]
        print("%6d  %-48s %s" % (i, chunk.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
# header/records crudos junto al inicio
print("-- cabecera")
for i in range(0, 256, 16):
    chunk = b[i:i+16]
    print("%6d  %-48s %s" % (i, chunk.hex(" "), "".join(chr(c) if 32 <= c < 127 else "." for c in chunk)))
