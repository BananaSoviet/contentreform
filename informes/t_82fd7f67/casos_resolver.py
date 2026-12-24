import os, sys, time
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from tools.mixtapes import dump as D
casos = [
    r"C:/Games/switch2/Recompia-0.25.5",
    r"C:/Games/switch2/Recompia-0.25.5/nup_dump",
    r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base",
    r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs",
    r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs/LD_C0_R.BIN",
    r"C:/Games/switch2",
    r"C:/Games/switch2/pokopia",
    r"C:/Games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs",
    r"C:/Games/switch2/Recompia-0.25.5/mods",
    r"C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_82fd7f67",
]
for c in casos:
    t0 = time.time()
    print("=== ", c)
    try:
        r = D.resolver(c)
        print("  -> romfs:", r.romfs, "base:", r.base, "(%.2fs)" % (time.time()-t0))
        for n in r.notas: print("  nota:", n)
    except D.DumpError as e:
        print("  EXC", type(e).__name__, ":", str(e), "(%.2fs)" % (time.time()-t0))
