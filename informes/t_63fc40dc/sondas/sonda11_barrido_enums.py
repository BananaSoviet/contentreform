# -*- coding: utf-8 -*-
"""Sonda 11: barrido de tablas `records` de 3.0.0 con dominios pequenos.

Repite el negativo de `t_02b42898/sondas/scan_run2.py` sin sus filtros:
- todas las tablas `records` (cualquier count, 1..17239; cualquier stride 4..184)
- columnas u8 en cualquier offset y u16 en cualquier offset (sin exigir par)
- se busca que el dominio no-cero del campo este CONTENIDO en el de una
  columna, y se marca aparte la igualdad exacta del conjunto de valores.

Objetivo: ver si existe una tabla enum para +24, +28, +45, +48, +52, +54
(incluido +48 con dominio {1,2}, que el filtro anterior no podia ver).
"""
import sys, os, time, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun63 import *  # noqa
from comun import E3, D3
from pokopia import tables
from pokopia.container import unpack_entry

t0 = time.time()
NRAW = 6000
CAMPOS = {
    "+24": set(rows3[r][24] for r in range(NRAW)) - {0},
    "+28": set(rows3[r][28] for r in range(NRAW)) - {0},
    "+45": set(rows3[r][45] for r in range(NRAW)) - {0},
    "+48": set(rows3[r][48] for r in range(NRAW)) - {0},
    "+52": set(struct.unpack_from("<H", rows3[r], 52)[0] for r in range(NRAW)) - {0},
    "+54": set(rows3[r][54] for r in range(NRAW)) - {0},
}
print("dominios no-cero sobre 6000 filas:")
for k in sorted(CAMPOS):
    print("  %s (%d valores): %s" % (k, len(CAMPOS[k]), sorted(CAMPOS[k])[:24]))

# ordenar campos de dominio mas grande a mas pequeno para reusar el union
TARGETS = {k: CAMPOS[k] for k in ("+24", "+28", "+45", "+48", "+52", "+54")}

specs = [s for s in tables.TABLES.values() if s.kind == "records" and s.index != 1097]
print("tablas records barridas: %d (count %d..%d, stride %d..%d)"
      % (len(specs), min(s.count for s in specs), max(s.count for s in specs),
         min(s.stride for s in specs), max(s.stride for s in specs)))

cont = {k: [] for k in TARGETS}    # dominio contenido
exact = {k: [] for k in TARGETS}   # dominio identico
ncols_u8 = ncols_u16 = 0
for s in specs:
    try:
        raw = unpack_entry(D3, E3[s.index], index=s.index)
    except Exception:
        continue
    if len(raw) < s.header + s.stride * s.count:
        continue
    data = raw[s.header:s.header + s.stride * s.count]
    # u8 en cada offset
    for off in range(s.stride):
        col = data[off::s.stride]
        dv = set(col) - {0}
        if not dv:
            continue
        ncols_u8 += 1
        for k, T in TARGETS.items():
            if T <= dv:
                reg = (s.index, s.count, s.stride, off, "u8", len(dv))
                cont[k].append(reg)
                if dv == T:
                    exact[k].append(reg)
    # u16 en cada offset (sin exigir alineacion par)
    for off in range(s.stride - 1):
        lo = data[off::s.stride]
        hi = data[off + 1::s.stride]
        dv = set(a | (b << 8) for a, b in zip(lo, hi)) - {0}
        if not dv:
            continue
        ncols_u16 += 1
        for k, T in TARGETS.items():
            if T <= dv:
                reg = (s.index, s.count, s.stride, off, "u16", len(dv))
                cont[k].append(reg)
                if dv == T:
                    exact[k].append(reg)

print("columnas barridas: u8=%d u16=%d ; tiempo %.1f s" % (ncols_u8, ncols_u16, time.time() - t0))
print()
for k in sorted(TARGETS):
    print("== %s (dominio %d valores) ==" % (k, len(TARGETS[k])))
    print("  columnas cuyo dominio contiene el campo: %d (u8 %d / u16 %d)"
          % (len(cont[k]), sum(1 for x in cont[k] if x[4] == "u8"),
             sum(1 for x in cont[k] if x[4] == "u16")))
    if cont[k]:
        mn = min(x[5] for x in cont[k])
        print("  menor |dominio| de una columna que lo contiene: %d" % mn)
    print("  columnas con dominio IDENTICO al campo: %d" % len(exact[k]))
    for x in sorted(exact[k], key=lambda x: (x[3] != 0, x[1], x[0]))[:8]:
        print("    tabla=%d count=%d stride=%d col=%d %s |dv|=%d" % x)
print("\ntiempo total %.1f s" % (time.time() - t0))
