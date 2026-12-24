"""Prueba que hash usan los kLay*/kStem* del runtime y calcula el de los panes de itemcolor."""
import os, re, sys
sys.path.insert(0, "C:/Proyectos/dev/contentreform-kit")
from pokopia import fdata

ROMFS = os.environ.get("PKP_ROMFS", "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")

def fnv1a(s):
    h = 0x811c9dc5
    for c in s.encode():
        h = ((h ^ c) * 0x01000193) & 0xffffffff
    return h

def fnv1(s):
    h = 0x811c9dc5
    for c in s.encode():
        h = ((h * 0x01000193) & 0xffffffff) ^ c
    return h

LAY = {}
for line in open("C:/Proyectos/dev/blocitto/runtime/games/pkp/core/pkp_layout.h", encoding="utf-8", errors="ignore"):
    for m in re.finditer(r"\b(k(?:Lay|Stem|Name)[A-Za-z0-9_]*)\s*=\s*(\d{6,})u?", line):
        LAY[int(m.group(2))] = m.group(1)
print("constantes layout en pkp_layout.h: %d" % len(LAY))

# nombres de panes de los 3 kscl itemcolor
targets = [0x63FBDA46, 0xBAA3F21B, 0xD0DD82E1]
nombres = {}
for r in fdata.find_fdata(ROMFS):
    for e in fdata.iter_entries(r):
        if e.name_hash in targets:
            b = fdata.read_entry_from(r, e)
            ss = set(m.group().decode("ascii") for m in re.finditer(rb"[A-Za-z0-9_./-]{4,}", b))
            nombres[e.name_hash] = ss
todos = set().union(*nombres.values())
print("nombres unicos en los 3 kscl: %d" % len(todos))
for fn, nm in ((fnv1a, "fnv1a"), (fnv1, "fnv1")):
    hits = [(s, fn(s), LAY[fn(s)]) for s in todos if fn(s) in LAY]
    print("%s: coincidencias con constantes layout: %d" % (nm, len(hits)))
    for h in hits[:12]:
        print("   ", h)
    print("%s de panes itemcolor:" % nm)
    for s in ("0200_prt_itemcolor_base", "Win_0200_prt_itemcolor_base", "0200_prt_editing_pattern",
              "0300_base_skilllist", "0300_base_title_skilllist", "CL_0400_parts_btn_dyeing_0000",
              "CL_0000_parts_tab_caption", "itemcolor_base"):
        v = fn(s)
        print("    %-34s 0x%08x %s" % (s, v, LAY.get(v, "")))
