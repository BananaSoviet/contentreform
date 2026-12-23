# -*- coding: utf-8 -*-
"""#1097 (3.0.0): nameIndex -> nombre y descripcion; ¿hay un segundo indice de texto?

Solo lectura. No imprime texto del juego: solo recuentos y tasas.
"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import (LANGS, descs3, f3, nombres3, rows3, u32)  # noqa: E402

print("== Textos 3.0.0: cuantas filas de nombres/desc tienen texto (por idioma)")
for lg in LANGS:
    nok, slots, count = nombres3(lg)
    dok, drows = descs3(lg)
    print("  %-5s nombres: ids con singular no vacio %d (count %d, slots %d) | desc: filas con texto %d (de %d)"
          % (lg, len(nok), count, len(slots), len(dok), len(drows)))

nok, slots, count = nombres3("es")
dok, drows = descs3("es")
print("\n== ES: text ids con nombre: min id %d max id %d (nameIndex min %d max %d)"
      % (min(nok) + 3, max(nok) + 3, min(nok), max(nok)))
print("   desc filas con texto: min %d max %d" % (min(dok), max(dok)))

nz = [r for r in range(6000) if f3(rows3[r], 34) != 0]
z = [r for r in range(6000) if f3(rows3[r], 34) == 0]
print("\n== filas con nameIndex != 0: %d ; con nameIndex == 0: %d" % (len(nz), len(z)))
ni = [(r, f3(rows3[r], 34)) for r in nz]
hit_nombre = sum(1 for r, v in ni if v in nok)
print("   nameIndex en tabla de nombres ES (singular no vacio): %d de %d" % (hit_nombre, len(ni)))
out = [(r, v) for r, v in ni if v not in nok]
print("   fuera de nok: %d ; muestra: %s" % (len(out), out[:10]))
# ¿desc fila == nameIndex?
hit_desc = sum(1 for r, v in ni if v in dok)
print("   desc[fila == nameIndex] con texto: %d de %d" % (hit_desc, len(ni)))
# ¿desc fila == nameIndex+? buscar desplazamiento
for d in range(-4, 5):
    hh = sum(1 for r, v in ni if 0 <= v + d < len(drows) and (v + d) in dok)
    print("   desc[fila == nameIndex%+d] con texto: %d de %d" % (d, hh, len(ni)))
# ¿la desc coincide con el conjunto de nameIndex? cardinalidades
print("   |nok|=%d |dok|=%d |nameIndex!=0 usados|=%d" % (len(nok), len(dok), len({v for _, v in ni})))

# filas con nameIndex == 0: que clase tienen, son vacias?
def plantilla(row):
    return row == bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)


vac = [r for r in range(6000) if plantilla(rows3[r])]
vacios_nz = [r for r in z if plantilla(rows3[r])]
vivos_z = [r for r in z if not plantilla(rows3[r])]
print("\n== nameIndex==0: vacias %d ; vivas %d ; en total vacias %d" % (len(vacios_nz), len(vivos_z), len(vac)))
print("   vivas con nameIndex 0: %d ; su +42: %s" % (len(vivos_z), Counter(rows3[r][42] for r in vivos_z).most_common()))

# ¿otro campo es indice a nombres? probar cada u16: take valor v; names requires v in nok? comprobar
print("\n== ¿algún otro u16 se comporta como indice a nombres (v in nok)? tasa de filas (no vacias)")
vivas = [r for r in range(6000) if not plantilla(rows3[r])]
for off in (8, 12, 16, 18, 20, 22, 24, 26, 28, 30, 32, 34, 36, 38, 40, 42, 44, 46, 48, 50, 52, 54):
    vals = [f3(rows3[r], off) for r in vivas] if off % 2 == 0 else [rows3[r][off] for r in vivas]
    h = sum(1 for v in vals if v in nok)
    base = len(nok) / 4000.0
    print("  +%-2d dentro de nok: %5d / %d = %.3f  (azar %.3f)" % (off, h, len(vivas), h / len(vivas), base))

# ¿desc ocupada es independiente? tasa de dok = |dok|/4000
print("\n== ¿algún campo predice desc ocupada? (fila = v in dok) azar = %.3f" % (len(dok) / 4000.0))
for off in (8, 12, 16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 38, 40):
    vals = [f3(rows3[r], off) for r in vivas]
    h = sum(1 for v in vals if v in dok)
    print("  +%-2d valor en dok: %5d / %d = %.3f" % (off, h, len(vivas), h / len(vivas)))
