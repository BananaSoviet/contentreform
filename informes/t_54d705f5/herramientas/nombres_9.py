# -*- coding: utf-8 -*-
"""nombres_9.py — nombres de los 9 ids de peluche de la lista de main+0x295aa84 (3.0.0).

Solo lectura: contenedor de la instalacion (PKP_ROMFS) y las tablas de nombres
por idioma que declara `pokopia.nombres.TEXT_TABLES` (3.0.0: ES #4919, EN #4915,
JP #4914). Imprime las columnas ES y EN del §3 del informe.
"""
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, KIT)

from pokopia import paths, tables  # noqa: E402
from pokopia.mod.manifest import read_container  # noqa: E402
from pokopia.nombres import NameIndex, TEXT_TABLES  # noqa: E402

IDS = [1565, 1564, 1270, 1689, 1682, 1508, 1506, 540, 2497]
IDIOMAS = ("es", "en")

c = paths.resolve_container(None)
entries, _bindata = read_container(c.idx, c.bin)
base = tables.current_base()
print("base=%s containers=%s entradas=%d item_table=%d" % (
    base.name, c.bin.replace("\\", "/"), len(entries), base.item_table))
print("tablas de nombres: " + "  ".join("%s=#%d" % (l, TEXT_TABLES[l]) for l in IDIOMAS))
idx = {l: NameIndex.desde_contenedor(language=l) for l in IDIOMAS}
print("%5s | %-24s | %s" % ("id", "ES (#%d)" % TEXT_TABLES["es"], "EN (#%d)" % TEXT_TABLES["en"]))
for i in IDS:
    print("%5d | %-24s | %s" % (i, idx["es"].nombre(i), idx["en"].nombre(i)))
