import sys, os, json, shutil, wave, struct, queue
sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
import tkinter as tk
from tools.mixtapes import app as A

WS = os.path.dirname(os.path.abspath(__file__))
base = os.path.join(WS, "e2e")
if os.path.isdir(base): shutil.rmtree(base)
for d in ("mods", "proyectos", "build", "audio"):
    os.makedirs(os.path.join(base, d))
A.PROY_DIR = os.path.join(base, "proyectos")
A.BUILD_DIR = os.path.join(base, "build")
A.AUDIO_DIR_DEF = os.path.join(base, "audio")
A.prefs_mod.cargar = lambda: {}
A.prefs_mod.guardar = lambda kw: True

from PIL import Image, ImageGrab
wav = os.path.join(base, "cancion.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<hh", int(2500*((i//110)%2*2-1)), int(2500*((i//110)%2*2-1))) for i in range(48000*2)))

root = tk.Tk(); root.withdraw()
app = A.MixtapeApp(root)
proy = A.proyecto_vacio()
proy["romfs"] = r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
proy["mod"].update({"id": "mixtape-e2e", "name": "Mixtape E2E", "version": "0.1",
                    "descripcion": "Disco de prueba de punta a punta."})
proy["discos"] = [{"nombre": "♪Disco E2E♪", "descripcion": "Una canción de prueba.", "apariencia": 3674,
                   "versiones": [{"titulo": "Canción de prueba", "ruta": wav, "wav": wav,
                                  "sha256": "0"*64, "dur_s": 2}]}]
proy["retirar"] = []
snap = json.loads(json.dumps(proy))
app._avance = A.Avance(1)
mods = os.path.join(base, "mods")
app._tarea_construir(snap, mods, True)
eventos = []
while True:
    try: eventos.append(app.cola.get_nowait())
    except queue.Empty: break
construidos = [d for t, d in eventos if t == "construido"]
print("eventos:", [t for t, _ in eventos])
c = construidos[0]
print("pkmod:", c["pkg"], os.path.getsize(c["pkg"]))
print("contenido de mods:", os.listdir(mods))
print("build:", sorted(os.listdir(A.BUILD_DIR)))
print("proyectos:", sorted(os.listdir(A.PROY_DIR)))
print("version en el proyecto:", json.load(open(os.path.join(A.PROY_DIR, "mixtape-e2e.proyecto.json"), encoding="utf-8"))["mod"]["version"])
man = A.leer_manifest_pkmod(c["pkg"])
print("manifest:", man)
av = app._avance
print("avance:", av.paso, av.pct, av.texto())
print("packs detectados en mods:", [(p["id"], p["version"], bool(p["proyecto"])) for p in A.packs_en_directorio(mods)])
assert os.listdir(mods) == ["mixtape-e2e-0.1.0.pkmod"], os.listdir(mods)
assert man["version"] == "0.1.0"
assert av.pct == 100
root.destroy()
print("E2E OK")
