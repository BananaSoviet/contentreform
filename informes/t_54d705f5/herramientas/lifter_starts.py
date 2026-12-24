# -*- coding: utf-8 -*-
"""lifter_starts.py — ¿esta main+0x163de0 en el compute_starts() del lifter?

Solo lectura. Importa nxrecomp de la instalacion de Recompia (tools/build/recomp),
abre `main` del dump (nup_dump/base/exefs/main) con la configuracion del juego
`pkp` y pregunta al mismo descubridor de funciones que usa el lift
(`nxrecomp.env.Env.compute_starts`, `nxrecomp/funcs.analyse`).

uso:
  PKP_GAME="C:/Games/switch2/Recompia-0.25.5" python3 informes/t_54d705f5/herramientas/lifter_starts.py
"""
import os
import sys
import time

GAME = os.environ.get("PKP_GAME", "C:/Games/switch2/Recompia-0.25.5")
RECOMP = os.path.join(GAME, "tools", "build", "recomp")
sys.path.insert(0, RECOMP)

from nxrecomp.config import load_game  # noqa: E402
from nxrecomp.env import Env  # noqa: E402
from nxrecomp import driver  # noqa: E402

cfg = load_game("pkp")
m = next(m for m in cfg.modules if m.name == "main")
exefs = os.path.join(GAME, "nup_dump", "base", "exefs")
img = driver.open_image({"kind": m.kind, "path": os.path.join(exefs, m.source or m.name),
                         "base": m.base, "name": m.name})
bid = driver.image_build_id(img)
print("game=%s  exefs=%s" % (GAME, exefs.replace("\\", "/")))
print("build_id %s  base %#x" % (bid, m.base))
cfg2 = cfg.for_build(bid)
extra = list(cfg2.extra_entries.get("main", ()))
print("extra_entries main: n=%d  0x163de0 en extra=%s" % (len(extra), 0x163DE0 in extra))
env = Env(img, cfg2)
t0 = time.time()
starts = env.compute_starts()
st = set(starts)
addr = m.base + 0x163DE0
print("starts: %d  tiempo %.1fs" % (len(starts), time.time() - t0))
print("main+0x163de0 in compute_starts():", addr in st)
end = env.ends.get(addr)
print("extent: %s..%s (longitud %#x B)" % (
    hex(0x163DE0), hex(end - m.base) if end else "?", (end - addr) if end else 0))
vec = sorted(a for a in st if abs(a - addr) <= 0x200)
print("vecinos:", [hex(a - m.base) for a in vec])
