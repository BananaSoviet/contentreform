import sys, os, json, time, wave, struct
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
import tkinter as tk
from PIL import ImageGrab
from tools.mixtapes import app as A

WS = os.path.dirname(os.path.abspath(__file__))
# wav de prueba 3 s 48k estereo
wav = os.path.join(WS, "prueba.wav")
if not os.path.exists(wav):
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes(b"".join(struct.pack("<hh", int(3000*((i*440//48000)%2-0.5)), int(3000*((i*440//48000)%2-0.5))) for i in range(48000*3)))

proy = {"format": A.FORMAT_PROY, "romfs": r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs",
        "mod": {"id": "mixtape-prueba", "name": "Mis discos favoritos", "version": "0.1.0",
                "authors": ["Edu"], "descripcion": "Discos nuevos para mi partida."},
        "discos": [
            {"nombre": "♪Mi primer disco♪", "descripcion": "Un disco de prueba con dos canciones.",
             "apariencia": 3674,
             "versiones": [{"titulo": "Canción A", "ruta": wav, "wav": wav, "sha256": "0"*64,
                            "dur_s": 3, "bytes": os.path.getsize(wav), "sample_rate": 48000,
                            "channels": 2, "num_samples": 144000}]},
            {"nombre": "♪Otro disco♪", "descripcion": "Segundo disco.", "apariencia": 3748,
             "versiones": []}]}
pf = os.path.join(WS, "proy_prueba.json")
json.dump(proy, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

root = tk.Tk()
app = A.MixtapeApp(root)
app.var_romfs.set(r"C:/Games/switch2/Recompia-0.25.5")
app._cargar_dump()
salidas = []
paso = {"n": 0}

def capturar(nombre):
    root.update()
    x, y = root.winfo_rootx(), root.winfo_rooty()
    w, h = root.winfo_width(), root.winfo_height()
    p = os.path.join(WS, nombre)
    ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(p)
    salidas.append(p)

def tick():
    paso["n"] += 1
    if app.ocupado and paso["n"] < 100:
        root.after(300, tick); return
    if app.inv is None:
        print("dump no cargado:", app.lbl_error_dump.cget("text"), app.txt_log.get("1.0","end")); root.destroy(); return
    app._cargar_proyecto(pf, recordar=False)
    app._refrescar_todo()
    root.update()
    app.nb.select(app.tab_discos)
    app.tv_discos.selection_set("0")
    app._sel_disco()
    root.update()
    capturar("cap_discos.png")
    app._ir_catalogo()
    root.update()
    app._elegir_ap(3678)
    root.update()
    capturar("cap_catalogo.png")
    app.nb.select(app.tab_discos)
    app._cargar_editor()
    root.update()
    capturar("cap_discos2.png")
    app.nb.select(app.tab_ayuda)
    root.update()
    capturar("cap_ayuda.png")
    print("OK", salidas)
    print("log:", app.txt_log.get("1.0", "end"))
    root.destroy()

root.after(400, tick)
root.mainloop()
