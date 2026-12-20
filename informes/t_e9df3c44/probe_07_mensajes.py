"""07 — Mensajes de sistema de la familia #5409-#5417 (9 idiomas, count=354):
filas que hablan de Camuflaje o de pintar (especialidad 21).

Uso: python probe_07_mensajes.py <romfs>
"""
import sys

from probe_util import Contenedor
from pokopia.tables import textpool

c = Contenedor(sys.argv[1])
for i in range(5409, 5418):
    tb, blob = c.tb(i)
    tx = tb.textos(blob)
    hits = [(r, s) for r, s in enumerate(tx)
            if "amufl" in s.lower() or "pint" in s.lower() or "spwname(21)" in s]
    print("#%d count=%d version=%d nonempty=%d hits=%d filas=%s"
          % (i, tb.count, tb.version, sum(1 for s in tx if s), len(hits),
             [r for r, _ in hits]))
    if i == 5414:
        for r, s in hits:
            print("   [%d] %s" % (r, s))
