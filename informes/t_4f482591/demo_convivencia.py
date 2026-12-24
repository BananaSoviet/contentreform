#!/usr/bin/env python3
"""Demo en la instalacion viva (t_4f482591): biblioteca = Pack A + Pack B conviviendo.

Pasos (idempotentes, todo registrado en evidencia/):
  1. instantanea de Recompia/mods (ficheros + sha256 + modtopia.toml)
  2. retira paridad-lote-datos-3-0-0 (mueve a mods/_retirados y lo saca de order)
  3. instala gbsound-demo-biblioteca-0.1.0.pkmod (copia + order)
  4. arranca pkp.exe --headless con NXRT_FS_SAVE_DIR=<copia del save> (save real intacto)
  5. espera 'past the title' o 240 s, guarda el log y mata el pid lanzado
  6. resumen legible de las lineas de mods / RomFS / save / titulo / errores

Uso: py -3.12 demo_convivencia.py [--solo-resumen]
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import time

KIT = "C:/Proyectos/dev/contentreform-kit"
RECOMPIA = "C:/games/switch2/Recompia-0.25.5"
WS = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(WS, "evidencia")
PKMOD = KIT + "/build/t_4f482591-demo/out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod"
MOD_ID = "gbsound-demo-biblioteca"
SAVE_COPIA = KIT + "/build/t_4f482591-demo/save-copia"
LOG = EV + "/11_arranque_biblioteca.log"
PY = r"C:/Users/eduar/AppData/Local/Programs/Python/Python312/python.exe"

sys.path.insert(0, KIT)
from pokopia.mod import recompia as rec  # noqa: E402


def sha256(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(16 << 20), b""):
            h.update(b)
    return h.hexdigest()


def snapshot(etiqueta: str) -> dict:
    mods = os.path.join(RECOMPIA, "mods")
    doc = {"cuando": time.strftime("%Y-%m-%d %H:%M:%S"), "mods_dir": mods,
           "ficheros": [], "modtopia_toml": None, "order": None, "disabled": None}
    for nombre in sorted(os.listdir(mods)):
        ruta = os.path.join(mods, nombre)
        if not os.path.isfile(ruta):
            doc["ficheros"].append({"nombre": nombre, "dir": True})
            continue
        info = {"nombre": nombre, "bytes": os.path.getsize(ruta)}
        if nombre.endswith(".pkmod"):
            info["sha256"] = sha256(ruta)
            info["mod_id"] = rec.id_de_paquete(ruta)
        doc["ficheros"].append(info)
    ruta_toml = os.path.join(mods, "modtopia.toml")
    if os.path.isfile(ruta_toml):
        doc["modtopia_toml"] = open(ruta_toml, encoding="utf-8").read()
        t = rec.leer_modtopia(ruta_toml)
        doc["order"], doc["disabled"] = t["order"], t["disabled"]
    with open(os.path.join(EV, etiqueta), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return doc


def preparar():
    os.makedirs(EV, exist_ok=True)
    ruta_antes = os.path.join(EV, "11_mods_antes.json")
    if os.path.isfile(ruta_antes):
        antes = json.load(open(ruta_antes, encoding="utf-8"))
    else:
        antes = snapshot("11_mods_antes.json")
    print("mods antes:", [f["nombre"] for f in antes["ficheros"] if not f.get("dir")],
          "order:", antes["order"])
    # retirar paridad-lote-datos (comparte LD_C0_R.BIN/LI_C0_R.IDX con la biblioteca)
    if any(f.get("mod_id") == "paridad-lote-datos-3-0-0" for f in antes["ficheros"]):
        r = rec.desinstalar_en_recompia("paridad-lote-datos-3-0-0", RECOMPIA, procesos=[])
        print("paridad-lote-datos retirado:", r.get("retirados"))
    r = rec.instalar_en_recompia(PKMOD, RECOMPIA, mod_id=MOD_ID, procesos=[])
    print("biblioteca instalada:", r["accion"], r["destino"], r["bytes"], "order:", r["order"])
    despues = snapshot("11_mods_instalado.json")
    print("mods despues:", [f["nombre"] for f in despues["ficheros"] if not f.get("dir")],
          "order:", despues["order"])
    return despues


def lanzar():
    env = os.environ.copy()
    env["NXRT_FS_SAVE_DIR"] = SAVE_COPIA
    log = open(LOG, "wb")
    t0 = time.time()
    proc = subprocess.Popen([os.path.join(RECOMPIA, "pkp.exe"), "--headless", "--log", LOG], cwd=RECOMPIA, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    visto = None
    while time.time() - t0 < 240:
        time.sleep(2)
        if proc.poll() is not None:
            visto = "proceso_terminado_%s" % proc.returncode
            break
        try:
            txt = open(LOG, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if "past the title" in txt:
            visto = "past the title a %.1f s" % (time.time() - t0)
            time.sleep(4)
            break
    dur = time.time() - t0
    tl = subprocess.run(["tasklist"], capture_output=True).stdout.decode("cp1252", "replace")
    pids = [l.strip() for l in tl.splitlines() if l.lower().startswith("pkp.exe")]
    # cerrar SOLO el pkp.exe lanzado aqui
    subprocess.run(["taskkill", "/PID", str(proc.pid), "/F"], capture_output=True)
    try:
        proc.wait(timeout=15)
    except Exception:
        pass
    tl2 = subprocess.run(["tasklist"], capture_output=True).stdout.decode("cp1252", "replace")
    log.close()
    recompia_viva = any(l.lower().startswith("recompia.exe") for l in tl2.splitlines())
    return {"visto": visto, "seg": round(dur, 1), "pid": proc.pid, "tasklist_durante": pids,
            "recompia_exe_sigue": recompia_viva}


def resumen(info: dict):
    lineas = open(LOG, encoding="utf-8", errors="replace").read().splitlines()
    mods = [l for l in lineas if "mods:" in l]
    romfs = [l for l in lineas if "fs: RomFS" in l or "RomFS:" in l]
    save = [l for l in lineas if "a save loaded" in l]
    título = [l for l in lineas if "past the title" in l]
    errores = [l for l in lineas if ("mods: error" in l or " E " in l and "watchdog" not in l)]
    freeze = [l for l in lineas if "FREEZE" in l]
    out = []
    out.append("== Arranque Recompia 0.25.5 (pkp.exe --headless) con gbsound-demo-biblioteca 0.1.0")
    out.append("   lanzamiento: %s ; seg hasta 'past the title': %s ; pid %s" %
               (info["visto"], info["seg"], info["pid"]))
    out.append("   save: NXRT_FS_SAVE_DIR=%s (copia; el save real no se toca)" % SAVE_COPIA)
    out.append("   tasklist pkp.exe durante: %s" % (info["tasklist_durante"] or ["(ninguno)"]))
    out.append("   Recompia.exe (lanzador) sigue vivo tras el cierre: %s" % info["recompia_exe_sigue"])
    out.append("")
    out.append("-- lineas mods (%d):" % len(mods))
    out.extend("   " + l for l in mods)
    out.append("-- lineas RomFS (%d):" % len(romfs))
    out.extend("   " + l for l in romfs)
    out.append("-- save cargado (%d):" % len(save))
    out.extend("   " + l for l in save[:3])
    out.append("-- past the title (%d lineas; primera):" % len(título))
    if título:
        out.append("   " + título[0])
    out.append("-- errores de mods: %d ; lineas E (sin watchdog): %d ; FREEZE: %d" %
               (sum("mods: error" in l for l in lineas), len(errores), len(freeze)))
    out.append("-- log completo: %s (%d lineas)" % (LOG, len(lineas)))
    txt = "\n".join(out) + "\n"
    with open(os.path.join(EV, "11_arranque_resumen.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(txt)
    print(txt)


if __name__ == "__main__":
    if "--solo-resumen" in sys.argv:
        resumen({"visto": "?", "seg": "?", "pid": "?", "tasklist_durante": [], "recompia_exe_sigue": None})
    else:
        preparar()
        info = lanzar()
        resumen(info)
