"""Utilidades comunes de las sondas de t_e9df3c44 (solo lectura del dump).

Lee el contenedor KTGL (LI_C0_R.IDX + LD_C0_R.BIN) con el kit y descomprime
entradas en memoria. No escribe en el dump.
"""
import os
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import textpool  # noqa: E402


class Contenedor:
    def __init__(self, romfs):
        self.romfs = romfs
        self.entries, self.bin = ktgl.read_container(
            os.path.join(romfs, "LI_C0_R.IDX"), os.path.join(romfs, "LD_C0_R.BIN"))

    def blob(self, i):
        return ktgl.unpack_entry(self.bin, self.entries[i], i)

    def tb(self, i):
        blob = self.blob(i)
        return textpool.parse(i, blob), blob

    def row(self, i, r, stride):
        blob = self.blob(i)
        return blob[64 + r * stride: 64 + (r + 1) * stride]


def u16s(raw):
    return struct.unpack("<%dH" % (len(raw) // 2), raw)
