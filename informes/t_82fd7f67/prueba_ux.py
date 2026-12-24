"""Prueba de UX del builder (t_82fd7f67): señalar Recompia y listo.

Ejercita la ventana real (tkinter) sin diálogos manuales:

  A. botón y título del diálogo dicen qué carpeta se elige;
  B. carpeta de instalación de Recompia -> encuentra nup_dump/base/romfs;
  C. carpeta padre C:/Games/switch2 -> autodetecta y lista las bases
     (3.0.0 activa + 2.0.1a) sin fallar;
  D. nup_dump, nup_dump/base y romfs directo;
  E. carpeta sin dump -> mensaje útil exacto + botón Reintentar;
     al corregir la ruta, Reintentar carga el dump y oculta el aviso;
  F. recuerda última ruta y último proyecto entre ventanas;
  G. captura de la ventana.

No construye .pkmod (eso ya lo probó t_eac0e123) y no toca el dump.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import time
import tkinter as tk

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools"))

BASE = os.path.join(KIT, "build", "t82-ux")
EVID = os.path.join(AQUI, "evidencia")
PREFS = os.path.join(BASE, "prefs.json")
RECOMPIA = "C:/Games/switch2/Recompia-0.25.5"
PADRE = "C:/Games/switch2"
ROMFS = RECOMPIA + "/nup_dump/base/romfs"

os.makedirs(BASE, exist_ok=True)
os.makedirs(EVID, exist_ok=True)
os.environ["GBSOUND_MIXTAPES_PREFS"] = PREFS
for f in (PREFS, PREFS + ".tmp"):
    if os.path.exists(f):
        os.remove(f)

from tools.mixtapes import app as A  # noqa: E402

LOG = []


def P(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.append(s)


A.messagebox.showinfo = lambda *a, **k: P("MSGBOX-INFO:", a[1][:160].replace("\n", " | "))
A.messagebox.showerror = lambda *a, **k: P("MSGBOX-ERROR:", a[1][:300].replace("\n", " | "))

TITULOS = []


def _askdir(title="", mustexist=True, **kw):
    TITULOS.append({"title": title, "initialdir": kw.get("initialdir", "")})
    return ""


A.filedialog.askdirectory = _askdir


def nueva_app():
    root = tk.Tk()
    app = A.MixtapeApp(root)
    return root, app


def pump(root, app, seg=0.1):
    # deja correr el reloj de tkinter (after 120 ms de _bombear_cola) y procesa
    # los eventos; no llama a _bombear_cola a mano para no duplicar el 'after'.
    time.sleep(seg)
    try:
        root.update()
    except tk.TclError:
        pass


def cerrar(root):
    try:
        for aid in root.tk.splitlist(root.tk.call("after", "info")):
            root.after_cancel(aid)
    except tk.TclError:
        pass
    root.destroy()


def esperar(root, app, cond, seg=60):
    t0 = time.time()
    while time.time() - t0 < seg:
        pump(root, app, 0.08)
        if cond():
            return True
    return False


def logtxt(app):
    return app.txt_log.get("1.0", "end").strip()


def cargar(root, app, ruta):
    app.var_romfs.set(ruta)
    app._cargar_dump()
    ok = esperar(root, app, lambda: (not app.ocupado) and (
        app.lbl_error_dump.cget("text") or
        (app.inv is not None and app.lbl_dump.cget("text").startswith("3.0.0 OK"))))
    pump(root, app, 0.1)
    return ok


def main():
    # ---- A) textos de interfaz -------------------------------------------
    root, app = nueva_app()
    pump(root, app)
    txt_btn = app.btn_examinar.cget("text")
    assert txt_btn == "Elegir carpeta de Recompia…", txt_btn
    assert app.frm_error_dump.winfo_manager() == "", "el aviso de error debe empezar oculto"
    app._elegir_romfs()
    assert TITULOS and TITULOS[-1]["title"] == "Elige la carpeta donde instalaste Recompia"
    assert "romfs" not in TITULOS[-1]["title"].lower() and "ld_c0" not in TITULOS[-1]["title"].lower()
    P("A botón=%r · título diálogo=%r · aviso oculto al inicio" % (txt_btn, TITULOS[-1]["title"]))

    # ---- E) carpeta sin dump -> mensaje útil + Reintentar ----------------
    vacia = os.path.join(BASE, "carpeta-sin-dump")
    os.makedirs(vacia, exist_ok=True)
    assert cargar(root, app, vacia)
    msg = app.lbl_error_dump.cget("text")
    esperado = ("En %s no hay dump de Pokopia; ¿es la carpeta de instalación de "
                "Recompia? Busca una que contenga nup_dump/base/romfs"
                % vacia.replace("\\", "/"))
    assert msg == esperado, (msg, esperado)
    assert app.frm_error_dump.winfo_manager(), "el aviso debe verse"
    assert app.btn_reintentar.winfo_manager(), "el botón Reintentar debe verse"
    assert str(app.btn_reintentar.cget("state")) == "normal"
    assert "ERROR:" in logtxt(app)
    P("E1 sin dump -> aviso visible: %s" % msg)
    P("E2 botón Reintentar visible, estado=%s" % app.btn_reintentar.cget("state"))

    # ---- B) Reintentar con la carpeta de Recompia -------------------------
    app.var_romfs.set(RECOMPIA)
    app.btn_reintentar.invoke()
    assert esperar(root, app, lambda: (not app.ocupado) and app.inv is not None
                   and app.lbl_dump.cget("text").startswith("3.0.0 OK"))
    pump(root, app, 0.2)
    assert app.frm_error_dump.winfo_manager() == "", "tras acertar se oculta el aviso"
    assert os.path.normcase(app.romfs_resuelto) == os.path.normcase(ROMFS), app.romfs_resuelto
    assert os.path.normcase(app.var_romfs.get()) == os.path.normcase(ROMFS)
    assert app.proy["romfs"] == app.romfs_resuelto
    lt = logtxt(app)
    assert "dump 3.0.0" in lt and "nup_dump/base/romfs" in lt
    assert "dump 3.0.0 cargado en" in lt and "58 discos vanilla" in lt
    P("B Reintentar con %s -> romfs=%s" % (RECOMPIA, app.romfs_resuelto.replace("\\", "/")))
    P("B etiqueta=%r · %d apariencias · proyecto.romfs es el romfs resuelto"
      % (app.lbl_dump.cget("text"), len(app.aps)))
    P("B log: %s" % [l for l in lt.splitlines() if "dump" in l][:2])

    # preferencias guardadas con la carpeta elegida y el romfs resuelto
    with open(PREFS, encoding="utf-8") as fh:
        pr = json.load(fh)
    assert os.path.normcase(pr["ultimo_romfs"]) == os.path.normcase(ROMFS)
    assert os.path.normcase(pr["ultima_carpeta"]) == os.path.normcase(RECOMPIA)
    P("B prefs.json: ultimo_romfs=%s · ultima_carpeta=%s"
      % (pr["ultimo_romfs"], pr["ultima_carpeta"]))

    # captura de la ventana con el dump cargado
    try:
        from PIL import ImageGrab
        root.update()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        w, h = root.winfo_width(), root.winfo_height()
        img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
        cap = os.path.join(AQUI, "captura-recompia.png")
        img.save(cap)
        P("G captura %s %s" % (cap, img.size))
    except Exception as exc:  # noqa: BLE001
        P("G captura NO hecha: %s" % exc)

    # ---- C) carpeta padre C:/Games/switch2 -> varias bases ---------------
    assert cargar(root, app, PADRE)
    assert os.path.normcase(app.romfs_resuelto) == os.path.normcase(ROMFS), app.romfs_resuelto
    lt = logtxt(app)
    assert "otras bases encontradas" in lt and "2.0.1a" in lt
    assert "3.0.0 es la base activa del builder" in lt
    assert "se usa la 3.0.0 de" in lt
    P("C padre %s -> elige %s" % (PADRE, app.romfs_resuelto.replace("\\", "/")))
    for l in lt.splitlines():
        if ("3.0.0 es la base activa" in l or "·" in l
                or "otras bases" in l or "se usa la 3.0.0" in l):
            P("C log: %s" % l)

    # ---- D) nup_dump, nup_dump/base y romfs directo -----------------------
    for etiqueta, ruta in (("nup_dump", RECOMPIA + "/nup_dump"),
                           ("nup_dump/base", RECOMPIA + "/nup_dump/base"),
                           ("romfs", ROMFS)):
        app.inv = None
        app.lbl_dump.configure(text="sin cargar")
        assert cargar(root, app, ruta), etiqueta
        assert os.path.normcase(app.romfs_resuelto) == os.path.normcase(ROMFS)
        P("D %s -> %s" % (etiqueta, app.romfs_resuelto.replace("\\", "/")))

    # ---- F) recuerda ruta y proyecto entre ventanas -----------------------
    proy_path = os.path.join(BASE, "pack-recordado.json")
    app.var_id.set("gbsound-ux-demo")
    app.var_mname.set("GBSound UX demo")
    app.var_ver.set("0.1.0")
    app.var_aut.set("Edu")
    app._guardar_proyecto(proy_path)
    with open(PREFS, encoding="utf-8") as fh:
        pr = json.load(fh)
    assert os.path.normcase(pr["ultimo_proyecto"]) == os.path.normcase(proy_path)
    cerrar(root)

    root2, app2 = nueva_app()
    ok = esperar(root2, app2, lambda: app2.inv is not None
                 and app2.lbl_dump.cget("text").startswith("3.0.0 OK")
                 and app2.var_id.get() == "gbsound-ux-demo")
    pump(root2, app2, 0.2)
    assert ok, "la ventana nueva no restauró ruta/proyecto"
    assert "proyecto cargado" in logtxt(app2)
    P("F ventana nueva: entrada=%s · proyecto restaurado id=%r · dump=%s"
      % (app2.var_romfs.get().replace("\\", "/"), app2.var_id.get(),
         app2.lbl_dump.cget("text")))
    cerrar(root2)

    # ventana nueva solo con ruta recordada (sin proyecto)
    os.remove(proy_path)
    root3, app3 = nueva_app()
    ok = esperar(root3, app3, lambda: app3.inv is not None
                 and app3.lbl_dump.cget("text").startswith("3.0.0 OK"))
    pump(root3, app3, 0.2)
    assert ok, "la ventana nueva no restauró la última ruta"
    assert app3.ruta_proyecto is None
    P("F sin proyecto: restaura solo la ruta %s -> %s"
      % (app3.var_romfs.get().replace("\\", "/"), app3.lbl_dump.cget("text")))
    cerrar(root3)

    res = {"ok": True, "prefs": PREFS, "log": LOG}
    with open(os.path.join(EVID, "prueba_ux.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    print("PRUEBA UX OK")


if __name__ == "__main__":
    main()
