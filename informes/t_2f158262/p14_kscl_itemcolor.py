"""Contenido textual de los 3 kscl de itemcolor: nombres de panes y fichero que los contiene."""
import os, re, sys
sys.path.insert(0, "C:/Proyectos/dev/contentreform-kit")
from pokopia import fdata
ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
HASHS = [0x63FBDA46, 0xBAA3F21B, 0xD0DD82E1]
for r in fdata.find_fdata(ROMFS):
    for e in fdata.iter_entries(r):
        if e.name_hash in HASHS:
            b = fdata.read_entry_from(r, e)
            ss = [m.group().decode("ascii", "replace") for m in re.finditer(rb"[A-Za-z0-9_./-]{5,}", b)]
            print("== 0x%08x en %s len=%d" % (e.name_hash, os.path.basename(r), len(b)))
            print("   panes/nombres:", [s for s in ss if not s.startswith("LCSK")][:40])
