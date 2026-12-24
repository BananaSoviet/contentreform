"""Prueba real del arreglo automático de los iconos con el Python de Edu (3.11 sin imagecodecs).

Se ejecuta con:  <python 3.11 de Edu> prueba_autofix.py <carpeta LOCALAPPDATA de prueba>

Usa una carpeta LOCALAPPDATA falsa para no tocar la del usuario: el builder
instala imagecodecs en `<LOCALAPPDATA>/GBSoundMixtapes/libs` cuando falta.
"""
import json
import os
import sys

aquí = os.path.dirname(os.path.abspath(__file__))
raiz = os.path.dirname(os.path.dirname(aquí))
if raiz not in sys.path:
    sys.path.insert(0, raiz)
os.environ["LOCALAPPDATA"] = sys.argv[1]
os.environ.pop("GBSOUND_LIBS", None)
os.environ.pop("PYTHONPATH", None)

from tools.mixtapes import dependencias as D  # noqa: E402

antes = D.asegurar_backend()
print("antes:", json.dumps(antes, ensure_ascii=False))
tiempo_ini = __import__("time").time()
ok, salida = D.instalar_imagecodecs()
seg = __import__("time").time() - tiempo_ini
destino = os.path.join(D.ruta_local(), "libs")
tam = 0
for base, _d, fs in os.walk(destino):
    for f in fs:
        tam += os.path.getsize(os.path.join(base, f))
print("instalar: ok=%s seg=%.1f destino=%s bytes=%d" % (ok, seg, destino, tam))
print("salida:", salida[-300:].replace("\n", " | "))
despues = D.asegurar_backend()
print("despues:", json.dumps(despues, ensure_ascii=False))
print("backend_iconos_ok:", D.backend_iconos_ok(despues))
