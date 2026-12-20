"""03 — La especialidad 'pintar' (id 21) en 3.0.0 y las macros de texto.

Uso: python probe_03_especialidad.py <romfs>
Mide:
  A) familia de nombres de especialidad #5355-#5363 (count=64): fila 21 por idioma, nonempty
  B) filas del textpool que contienen 'pintar' (count<=2000), solo id/fila, sin volcar el texto
  C) marcas $spwname(21)/$spwfull(21)/$spwicon(21)/$icon(...) y quien las usa
"""
import re
import sys

from probe_util import Contenedor
from pokopia.tables import textpool

c = Contenedor(sys.argv[1])

print("== A) especialidades #5355-#5363 (count=64, stride 8 B)")
for i in range(5355, 5364):
    tb, blob = c.tb(i)
    tx = tb.textos(blob)
    print("#%d count=%d version=%d nonempty=%d fila21=%r" % (
        i, tb.count, tb.version, sum(1 for s in tx if s), tx[21]))
tb, blob = c.tb(5360)
print("ES #5360 filas no vacias:", [r for r, s in enumerate(tb.textos(blob)) if s])

print()
print("== B) textpool con 'pintar'/'Pintar' (id, fila, count; sin texto)")
for i, e in enumerate(c.entries):
    if e.raw_size <= 0:
        continue
    b2 = c.blob(i)
    tb = textpool.es_tabla(b2, i)
    if tb is None or tb.count > 2000:
        continue
    for r, s in enumerate(tb.textos(b2)):
        if "pintar" in s or "Pintar" in s:
            print("  #%d[%d] count=%d len=%d" % (i, r, tb.count, len(s)))

print()
print("== C) macros $spw*/$skl* por argumento (tablas distintas que las usan)")
rx = re.compile(r"\$(spw|skl)([a-z0-9_]*)(?:;[0-9]+)?\(([0-9]+)\)")
for kind in ("spw", "skl"):
    seen = {}
    for i, e in enumerate(c.entries):
        if e.raw_size <= 0:
            continue
        b2 = c.blob(i)
        tb = textpool.es_tabla(b2, i)
        if tb is None:
            continue
        for r, s in enumerate(tb.textos(b2)):
            for m in rx.finditer(s):
                if m.group(1) != kind:
                    continue
                key = (m.group(2) or "", int(m.group(3)))
                seen.setdefault(key, set()).add(i)
    for (suf, n), tabs in sorted(seen.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        print("  $%s%s(%d): %d tablas" % (kind, suf, n, len(tabs)))
