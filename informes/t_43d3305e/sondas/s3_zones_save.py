#!/usr/bin/env python3
"""Sonda 3 (solo lectura): censo de STGDATnn por save en Recompia 0.25.5 (3.0.0).

Por zona: tamano, magic/version de cabecera, longitud declarada, chunks, parts.
Solo cifras y digests (sin texto del juego).
"""
import glob
import hashlib
import os
import struct
import sys
import zlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.save import zones

RAIZ = r"C:/Games/switch2/Recompia-0.25.5/save"


def zona(path):
    raw = open(path, "rb").read()
    magic, ver, _, _, decl = struct.unpack_from("<IIIIi", raw, 0)
    cuerpo = raw[zones.ZONE_HEADER_SIZE:decl]
    payload = zlib.decompress(cuerpo)
    n = struct.unpack_from("<i", payload, 0x58771B)[0]
    parts = struct.unpack_from("<i", payload, 0x58771F)[0]
    cmap = struct.unpack_from("<4096H", payload, 0x58571B)
    usados = sum(1 for s in cmap if s != 0xFFFF)
    return dict(size=len(raw), magic="%08x" % magic, version="%08x" % ver,
                decl=decl, payload=len(payload), chunks_decl=n, chunks_map=usados,
                parts=parts,
                grid_md5=hashlib.md5(payload[0x23FFEDC:0x23FFEDC + usados * 0x60000]).hexdigest()[:12])


def main():
    pats = [os.path.join(RAIZ, "account", "*", "G00", "STGDAT*.BIN"),
            os.path.join(RAIZ, "account", "*", "B00", "STGDAT*.BIN"),
            os.path.join(RAIZ, "G00", "STGDAT*.BIN"),
            os.path.join(RAIZ, "B00", "STGDAT*.BIN")]
    for pat in pats:
        for p in sorted(glob.glob(pat)):
            rel = os.path.relpath(p, RAIZ).replace("\\", "/")
            try:
                print(rel, zona(p))
            except Exception as exc:  # noqa
                print(rel, "ERROR", exc)


if __name__ == "__main__":
    main()
