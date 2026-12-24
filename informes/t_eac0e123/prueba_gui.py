"""Prueba de la GUI del builder (t_eac0e123): sin diálogos manuales.

Crea 2 discos nuevos con 1-2 canciones (WAV 48k y MP3 44.1k mono para forzar
conversión), prueba dedupe, guardar/cargar proyecto, validaciones visibles y
construye de verdad un .pkmod llamando al mismo método que el botón
«5) Construir .pkmod». Salida en build/gui-e2e/.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
import tkinter as tk
import wave

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.join(KIT, "tools"))

from tools.mixtapes import app as A  # noqa: E402

ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
BASE = os.path.join(KIT, "build", "gui-e2e")
EVID = os.path.join(AQUI, "evidencia")


def wav_seno(ruta, seg=2.0, hz=440.0, sr=48000, canales=2):
    n = int(seg * sr)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(canales)
        w.setsampwidth(2)
        w.setframerate(sr)
        frames = bytearray()
        for i in range(n):
            v = int(12000 * math.sin(2 * math.pi * hz * i / sr))
            frames += struct.pack("<h", v) * canales
        w.writeframes(bytes(frames))


def main():
    if os.path.isdir(BASE):
        shutil.rmtree(BASE)
    os.makedirs(BASE)
    os.makedirs(EVID, exist_ok=True)
    src = os.path.join(BASE, "audio-entrada")
    os.makedirs(src)
    wav1 = os.path.join(src, "tono-440.wav")
    wav2 = os.path.join(src, "tono-660.wav")
    wav_seno(wav1, 2.0, 440.0)
    wav_seno(wav2, 2.0, 660.0)
    mp3 = os.path.join(src, "tono-550-44k-mono.mp3")
    wav_m = os.path.join(src, "_tmp440.wav")
    wav_seno(wav_m, 2.0, 550.0, 44100, 1)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", wav_m,
                    "-c:a", "libmp3lame", "-b:a", "128k", mp3], check=True)
    os.remove(wav_m)
    log = []

    def P(*a):
        s = " ".join(str(x) for x in a)
        print(s, flush=True)
        log.append(s)

    root = tk.Tk()
    app = A.MixtapeApp(root)
    app.audio_dir = os.path.join(BASE, "audio-cache")
    A.messagebox.showinfo = lambda *a, **k: P("MSGBOX-INFO:", a[1][:160].replace("\n", " | "))
    A.messagebox.showerror = lambda *a, **k: P("MSGBOX-ERROR:", a[1][:300].replace("\n", " | "))

    def pump(seg=0.2):
        root.update()
        app._bombear_cola()
        time.sleep(seg)

    app.var_romfs.set(ROMFS)
    app._cargar_dump()
    t0 = time.time()
    while (app.inv is None or not app.tv_cat.get_children()) and time.time() - t0 < 30:
        pump(0.1)
    assert app.inv is not None, "dump no cargado"
    P("P1 dump cargado en %.1f s; %d discos; %d apariencias; filas catálogo=%d"
      % (time.time() - t0, len(app.inv.discos), len(app.aps), len(app.tv_cat.get_children())))

    # --- disco 1: apariencia item_3680, WAV + duplicado + MP3 convertido ---
    app._nuevo_disco()
    app.var_dnombre.set("♪Prueba GUI 1 (tonos)♪")
    app.txt_ddesc.delete("1.0", "end")
    app.txt_ddesc.insert("1.0", "Disco de prueba e2e del builder: tono 440 y tono 550 convertido desde MP3.")
    idx = next(i for i, a in enumerate(app.aps) if a.head_row == 3680)
    app.cb_ap.current(idx)
    app._ap_de_combo()
    app._commit_editor()
    app._tarea_anadir([wav1, wav1, mp3])
    pump(0.3)
    d0 = app.proy["discos"][0]
    P("P2 disco1 apariencia=%s versiones=%d -> %s"
      % (d0["apariencia"], len(d0["versiones"]),
         [(v["titulo"], v["dur_s"], os.path.basename(v["wav"])) for v in d0["versiones"]]))
    assert d0["apariencia"] == 3680
    assert len(d0["versiones"]) == 2, "dedupe del WAV repetido debió dejar 2 versiones"
    v_mp3 = d0["versiones"][1]
    assert v_mp3["wav"].lower().endswith(".wav") and os.path.exists(v_mp3["wav"])
    with wave.open(v_mp3["wav"], "rb") as w:
        P("P2b mp3 convertido: %d Hz %d ch %d frames (%.2f s)" % (w.getframerate(), w.getnchannels(),
                                                                 w.getnframes(), w.getnframes() / w.getframerate()))
        assert (w.getframerate(), w.getnchannels()) == (48000, 2)

    # --- disco 2: apariencia item_3748 (otro atlas), dedupe entre discos ---
    app._nuevo_disco()
    app.var_dnombre.set("♪Prueba GUI 2 (tono 660)♪")
    app.txt_ddesc.delete("1.0", "end")
    app.txt_ddesc.insert("1.0", "Segundo disco de la prueba: apariencia item_3748 y tono 660.")
    idx = next(i for i, a in enumerate(app.aps) if a.head_row == 3748)
    app.cb_ap.current(idx)
    app._ap_de_combo()
    app._commit_editor()
    app._tarea_anadir([wav1, wav2])
    pump(0.3)
    d1 = app.proy["discos"][1]
    P("P3 disco2 apariencia=%s versiones=%d -> %s"
      % (d1["apariencia"], len(d1["versiones"]), [(v["titulo"], v["dur_s"]) for v in d1["versiones"]]))
    assert d1["apariencia"] == 3748
    assert len(d1["versiones"]) == 1, "el WAV repetido entre discos debió deduplicarse"

    # --- datos del pack ---
    app.var_id.set("gbsound-e2e-gui")
    app.var_mname.set("GBSound Mixtapes — prueba e2e GUI")
    app.var_ver.set("0.1.0")
    app.var_aut.set("Edu")
    app.var_mdesc.set("Prueba automática del builder (2 discos, 3 pistas de 2 s)")

    # --- validaciones visibles ---
    app._volcar_proy()
    app.var_id.set("ID Mal")
    app._volcar_proy()
    err = app._validar_para_construir()
    assert "id del mod" in err, err
    app.var_id.set("gbsound-e2e-gui")
    app._volcar_proy()
    desc0 = d0["descripcion"]
    app.proy["discos"][0]["descripcion"] = ""
    err = app._validar_para_construir()
    assert "falta la descripción" in err, err
    app.proy["discos"][0]["descripcion"] = desc0
    app._cargar_editor()
    app._volcar_proy()
    P("P4 validaciones visibles: OK (id inválido y descripción vacía detectados)")

    # --- guardar / cargar proyecto ---
    proy_json = os.path.join(BASE, "proyecto.json")
    app._guardar_proyecto(proy_json)
    assert os.path.exists(proy_json)
    # ensuciar memoria y recargar
    app.proy["discos"] = []
    app._cargar_proyecto(proy_json)
    pump(0.3)
    P("P5 proyecto guardado/cargado: %s (%d B, %d discos, %d pistas)"
      % (proy_json, os.path.getsize(proy_json), len(app.proy["discos"]),
         sum(len(x["versiones"]) for x in app.proy["discos"])))
    assert len(app.proy["discos"]) == 2
    assert [len(x["versiones"]) for x in app.proy["discos"]] == [2, 1]

    # --- construir .pkmod (método del botón) ---
    out_dir = os.path.join(BASE, "out")
    os.makedirs(out_dir)
    app._volcar_proy()
    t0 = time.time()
    app._tarea_construir(out_dir)
    dt = time.time() - t0
    for _ in range(20):
        pump(0.05)
    pk = app.ultimo_pkmod
    assert pk and os.path.exists(pk), "no se generó el .pkmod"
    P("P6 construir desde la GUI: %.1f s -> %s (%d B)" % (dt, pk, os.path.getsize(pk)))
    P("P7 log final:\n" + "\n".join(app.txt_log.get("1.0", "end").strip().splitlines()[-6:]))
    res = {"ok": True, "pkmod": pk, "bytes": os.path.getsize(pk), "segundos": round(dt, 1),
           "discos": 2, "pistas": 3, "proyecto": proy_json, "log": log}
    with open(os.path.join(EVID, "prueba_gui.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    root.destroy()
    print("PRUEBA GUI OK")


if __name__ == "__main__":
    main()
