"""Prueba la conversión de audio del builder con el ffmpeg indicado (el del .exe).

Uso:  python prueba_ffmpeg_exe.py <cancion.ogg> <carpeta de trabajo>
Imprime la ruta de ffmpeg que resuelve el builder y el WAV resultante.
"""
import json
import os
import sys

aquí = os.path.dirname(os.path.abspath(__file__))
raiz = os.path.dirname(os.path.dirname(aquí))
if raiz not in sys.path:
    sys.path.insert(0, raiz)

from tools.mixtapes import construir as nucleo  # noqa: E402
from tools.mixtapes import dependencias as D  # noqa: E402

entrada, trabajo = sys.argv[1], sys.argv[2]
ff = D.ffmpeg_exe()
print("ffmpeg resuelto:", ff)
wav, sha, info = nucleo.preparar_wav(entrada, trabajo)
print(json.dumps({"entrada": entrada, "wav": wav, "sha256_fuente": sha,
                  "bytes_wav": os.path.getsize(wav), "sample_rate": info["sample_rate"],
                  "channels": info["channels"], "duration": info["duration"]},
                 ensure_ascii=False))
