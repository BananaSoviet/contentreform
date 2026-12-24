"""E2E en frío de t_db6b111a: construir 1 disco con icono propio validado (3684)
y validar/apply sobre copia del contenedor; el dump real solo se lee."""
import hashlib
import json
import os
import struct
import sys
import time
import wave

sys.path.insert(0, r"C:\Proyectos\dev\contentreform-kit")
from tools.mixtapes import construir, inventario

ROMFS = r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
BASE = r"C:/Proyectos/dev/contentreform-kit/build/t_db6b111a/e2e-frio"
AQUI = os.path.dirname(os.path.abspath(__file__))


def md5(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


os.makedirs(BASE, exist_ok=True)
wav = os.path.join(BASE, "tono2s.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(b"".join(struct.pack("<hh", int(2500 * (((i // 110) % 2) * 2 - 1)),
                                       int(2500 * (((i // 110) % 2) * 2 - 1)))
                           for i in range(48000 * 2)))

inv = inventario.cargar(ROMFS)
propias = [a.head_row for a in inv.apariencias_propias()]
usadas = [a.head_row for a in inv.apariencias_usadas()]
print("catalogo: usadas=%s" % usadas)
print("catalogo: propias=%s" % propias)
assert 3684 in propias and 3694 not in propias and 3700 not in propias

md5_antes = {n: md5(os.path.join(ROMFS, n)) for n in ("LD_C0_R.BIN", "LI_C0_R.IDX")}
out = os.path.join(BASE, "pack")
os.makedirs(out, exist_ok=True)
t0 = time.time()
res = construir.construir(
    ROMFS,
    [{"nombre": "♪Disco frío t_db6b111a♪",
      "descripcion": "Prueba en frío del catálogo corregido (icono propio 3684).",
      "apariencia": 3684,
      "versiones": [{"titulo": "Tono de prueba", "ruta": wav}]}],
    out, mod_id="mixtape-frio-db6b111a", mod_name="Mixtape frío t_db6b111a",
    version="0.1.0", authors=("Edu",), descripcion="Prueba en frío t_db6b111a")
print("construir s=%.1f" % (time.time() - t0))
print("mod_toml=%s" % res["mod_toml"])
print("plan apariencia=%s icono_propio=%s" % (res["discos"][0]["apariencia"],
                                              res["discos"][0]["icono_propio"]))
md5_despues = {n: md5(os.path.join(ROMFS, n)) for n in ("LD_C0_R.BIN", "LI_C0_R.IDX")}
print("dump intacto:", md5_antes == md5_despues, md5_antes)
json.dump({"usadas": usadas, "propias": propias, "md5_romfs": md5_antes,
           "mod_toml": res["mod_toml"], "apariencia": res["discos"][0]["apariencia"],
           "icono_propio": res["discos"][0]["icono_propio"]},
          open(os.path.join(BASE, "resumen.json"), "w", encoding="utf-8"), indent=2)
print("E2E FRÍO CONSTRUIR OK")
