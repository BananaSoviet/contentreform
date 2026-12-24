#!/usr/bin/env python3
"""t_15db2ada — demo en frio de pistas SIN TOPE: 10 discos x 3 pistas = 30 pistas.

Con el banco 0x3a160928 tal cual (ranura de 19.180 B comprimidos) cabian 25
streams como mucho; aqui se meten 30, asi que el builder tiene que ampliar la
ranura (`fdata.inject(route="grow")`) y apuntar en `root.rdb` la entrada
ampliada y las 29 entradas del .fdata que se desplazan.

Los tonos son WAV PCM16 48 kHz estereo de 2 s (sin ffmpeg ni assets del juego).
Salida: build/t_15db2ada-demo/ (ignorado por git).
"""
from __future__ import annotations

import json
import math
import os
import struct
import sys
import time
import wave

KIT = r"C:/Proyectos/dev/contentreform-kit"
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.join(KIT, "build", "t_15db2ada-demo")
sys.path.insert(0, KIT)

from tools.mixtapes import construir as nucleo  # noqa: E402

N_DISCOS = 10
N_VERS = 3
SEG = 2.0
APARIENCIAS = [3674, 3675, 3676, 3677, 3678, 3679, 3680, 3681, 3682, 3683]
HZ0 = 330


def tono(ruta, hz, seg=SEG, sr=48000):
    n = int(sr * seg)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        cuadro = bytearray()
        for i in range(n):
            v = int(9000 * math.sin(2 * math.pi * hz * i / sr))
            cuadro += struct.pack("<hh", v, v)
        w.writeframes(bytes(cuadro))


def main():
    os.makedirs(OUT, exist_ok=True)
    entrada = os.path.join(OUT, "entrada")
    os.makedirs(entrada, exist_ok=True)
    discos = []
    k = 0
    for di in range(N_DISCOS):
        vs = []
        for j in range(N_VERS):
            hz = HZ0 + 20 * k
            wav = os.path.join(entrada, "tono_%03d_%dHz.wav" % (k, hz))
            if not os.path.exists(wav):
                tono(wav, hz)
            vs.append({"titulo": "Tono %d Hz" % hz, "ruta": wav})
            k += 1
        discos.append({
            "nombre": "♪Disco %02d sin tope♪" % (di + 1),
            "descripcion": ("Disco %d de la demo sin tope de t_15db2ada: %d tonos de %d s; "
                            "banco 0x3a160928 ampliado con route=grow."
                            % (di + 1, N_VERS, int(SEG))),
            "apariencia": APARIENCIAS[di % len(APARIENCIAS)],
            "versiones": vs,
        })

    pack = os.path.join(OUT, "gbsound-grow-demo-0.1.0.pack")
    t0 = time.time()
    res = nucleo.construir(ROMFS, discos, pack, mod_id="gbsound-grow-demo",
                           mod_name="GBSound Mixtapes — demo sin tope (30 pistas)",
                           version="0.1.0", authors=["Edu"],
                           descripcion="Demo de 10 discos x 3 pistas (30): banco ampliado.",
                           work_dir=os.path.join(OUT, "work"),
                           log=lambda s: (print(s, flush=True), None)[1])
    print("pack listo en %.1f s: %s" % (time.time() - t0, pack), flush=True)
    with open(os.path.join(OUT, "construccion-demo.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False, default=str)
    print("fdata inyeccion:", json.dumps(res["fdata"]["inyeccion"], ensure_ascii=False))
    print("root_rdb cambios:", len(res["root_rdb"]["cambios"]))
    print("discos:", len(res["discos"]), "pistas:", sum(len(d["versiones"]) for d in res["discos"]))
    print("OK demo construir")


if __name__ == "__main__":
    main()
