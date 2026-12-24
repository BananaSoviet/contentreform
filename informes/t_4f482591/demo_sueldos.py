#!/usr/bin/env python3
"""Demo 2 (t_4f482591): los DOS packs sueltos instalados a la vez en Recompia 0.25.5.

Instala gbsound-demo-pack-a y gbsound-demo-pack-b (dos .pkmod de ~2 GB), arranca
pkp.exe --headless con la copia del save y guarda el log para ver que Modtopia
(PACKS SUELTOS: ambos mods 'on', pero el overlay resuelve una raiz por ruta).
"""
import json
import os
import sys

WS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, WS)
import demo_convivencia as dc  # noqa: E402

A = dc.KIT + "/build/t_4f482591-demo/out-a/dist/gbsound-demo-pack-a-0.1.0.pkmod"
B = dc.KIT + "/build/t_4f482591-demo/out-b/dist/gbsound-demo-pack-b-0.1.0.pkmod"

dc.rec.desinstalar_en_recompia("gbsound-demo-biblioteca", dc.RECOMPIA, procesos=[])
for pk, mid in ((A, "gbsound-demo-pack-a"), (B, "gbsound-demo-pack-b")):
    r = dc.rec.instalar_en_recompia(pk, dc.RECOMPIA, mod_id=mid, procesos=[])
    print(mid, r["accion"], r["bytes"], "order:", r["order"])
dc.snapshot("12_mods_sueldos.json")
dc.LOG = os.path.join(dc.EV, "12_arranque_sueldos.log")
info = dc.lanzar()
lineas = open(dc.LOG, encoding="utf-8", errors="replace").read().splitlines()
out = ["== Arranque Recompia 0.25.5 con los DOS packs sueltos (pack-a + pack-b) a la vez",
       "   lanzamiento: %s ; seg: %s ; pid %s" % (info["visto"], info["seg"], info["pid"]),
       "   tasklist pkp.exe durante: %s" % info["tasklist_durante"],
       "   Recompia.exe (lanzador) sigue vivo: %s" % info["recompia_exe_sigue"], ""]
for etq, clave in (("mods", "mods:"), ("RomFS", "RomFS:"), ("save", "a save loaded"),
                   ("titulo", "past the title")):
    sel = [l for l in lineas if clave in l]
    out.append("-- %s (%d):" % (etq, len(sel)))
    out.extend("   " + l for l in (sel[:6] if etq != "titulo" else sel[:1]))
out.append("-- errores de mods: %d ; FREEZE: %d" %
           (sum("mods: error" in l for l in lineas),
            sum("FREEZE" in l for l in lineas)))
txt = "\n".join(out) + "\n"
open(os.path.join(dc.EV, "12_arranque_sueldos_resumen.txt"), "w", encoding="utf-8", newline="\n").write(txt)
print(txt)
