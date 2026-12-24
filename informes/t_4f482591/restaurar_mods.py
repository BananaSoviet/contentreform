#!/usr/bin/env python3
"""Restaura Recompia/mods al estado exacto de 11_mods_antes.json tras las demos.

- saca (a _retirados) los mods de demo que sigan en order/mods root y borra sus copias
- borra las caches .modtopia de los mods de demo
- devuelve paridad-lote-datos-3-0-0-0.1.0.pkmod de _retirados a mods
- reescribe modtopia.toml con el texto original
- verifica contra la instantanea original y el md5 del save real
"""
import hashlib
import json
import os
import shutil
import sys

WS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(WS))
import demo_convivencia as dc  # noqa: E402

mods = os.path.join(dc.RECOMPIA, "mods")
retirados = os.path.join(mods, "_retirados")
orig = json.load(open(os.path.join(dc.EV, "11_mods_antes.json"), encoding="utf-8"))
DEMO_IDS = ("gbsound-demo-pack-a", "gbsound-demo-pack-b", "gbsound-demo-biblioteca")

for mid in DEMO_IDS:
    r = dc.rec.desinstalar_en_recompia(mid, dc.RECOMPIA, procesos=[])
    print("desinstalar", mid, "->", r.get("retirados") or r.get("motivo"))

# mover paridad de _retirados a mods
par = "paridad-lote-datos-3-0-0-0.1.0.pkmod"
for cand in (os.path.join(retirados, par), os.path.join(retirados, par + "-2")):
    if os.path.isfile(cand) and not os.path.isfile(os.path.join(mods, par)):
        os.replace(cand, os.path.join(mods, par))
        print("paridad restaurado desde", cand)

# borrar copias de los pkmods de demo (mods root y _retirados)
for nombre in os.listdir(mods):
    if nombre.lower().endswith(".pkmod") and nombre not in [f["nombre"] for f in orig["ficheros"]]:
        os.remove(os.path.join(mods, nombre)); print("borrado", nombre)
for nombre in os.listdir(retirados):
    if any(nombre.startswith(m) for m in DEMO_IDS):
        os.remove(os.path.join(retirados, nombre)); print("borrado _retirados/", nombre)

# caches .modtopia de los mods de demo
cache = os.path.join(mods, ".modtopia")
for nombre in os.listdir(cache) if os.path.isdir(cache) else []:
    if any(nombre.startswith(m) for m in DEMO_IDS):
        shutil.rmtree(os.path.join(cache, nombre), ignore_errors=True); print("cache borrada", nombre)

# modtopia.toml original
open(os.path.join(mods, "modtopia.toml"), "w", encoding="utf-8", newline="\n").write(orig["modtopia_toml"])
print("modtopia.toml restaurado")

# verificar
ahora = dc.snapshot("13_mods_restaurado.json")
def firma(doc):
    return [(f["nombre"], f.get("bytes"), f.get("sha256")) for f in doc["ficheros"] if not f.get("dir")], doc["modtopia_toml"]
ok = firma(ahora) == firma(orig)
print("mods == antes:", ok)
if not ok:
    print("ANTES:", firma(orig)[0], "\nAHORA:", firma(ahora)[0])
cm = os.path.join(dc.RECOMPIA, "save", "account", "020000000000000070636552484e4341", "G00", "CMNDAT.BIN")
h = hashlib.md5(open(cm, "rb").read()).hexdigest()
print("md5 save real:", h, "intacto:", h == "90d86e8bfbeb4f0c8cc5d7069772cc1f")
with open(os.path.join(dc.EV, "13_restauracion.txt"), "w", encoding="utf-8", newline="\n") as fh:
    fh.write("mods == antes: %s\nmd5 save real: %s (intacto=%s)\n" % (ok, h, h == "90d86e8bfbeb4f0c8cc5d7069772cc1f"))
