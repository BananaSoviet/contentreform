"""04 — texto de ayuda que asocia pintar (21) con el NPC de nombre cname(206).

Uso: python probe_04_pintura_textos.py <romfs>
Imprime solo metadatos: tabla, fila, longitud y los ids de macro usados
($cname, $spwname, $spwfull, $icon, $iicon, $skl...); no imprime el texto.
"""
import re
import sys

from probe_util import Contenedor
from pokopia.tables import textpool

c = Contenedor(sys.argv[1])
rx = re.compile(r"\$[a-z0-9]+(?:;[0-9]+)?\([^)]*\)")

for i, e in enumerate(c.entries):
    if e.raw_size <= 0:
        continue
    b2 = c.blob(i)
    tb = textpool.es_tabla(b2, i)
    if tb is None or tb.count > 2000:
        continue
    for r, s in enumerate(tb.textos(b2)):
        if "pint" not in s.lower():
            continue
        ids = sorted(set(rx.findall(s)))
        print("#%d[%d] count=%d len=%d macros=%s" % (i, r, tb.count, len(s), ids[:8]))
