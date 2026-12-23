# -*- coding: utf-8 -*-
"""Busca si algun byte/u16 de #44 copia o deriva de un campo de #1097 (item)."""
from comun_ee import p3, u16, rows3, N, viva, f3, nombre
from collections import Counter

filas = []
for r in range(4096):
    it = u16(p3[r], 6)
    if 0 < it < N and viva(it):
        filas.append((r, it))
print("filas con item vivo:", len(filas))

# campos de #1097 (nombre -> funcion row->valor)
I = {
 "tradeValue+8": lambda x: f3(x, 8), "variationIndex+12": lambda x: f3(x, 12),
 "designId+16": lambda x: f3(x, 16), "nameGroupHead+18": lambda x: f3(x, 18),
 "designGroupId+20": lambda x: f3(x, 20), "templateId+22": lambda x: f3(x, 22),
 "familyHead+26": lambda x: f3(x, 26), "typeCode+30": lambda x: f3(x, 30),
 "bagSortOrder+32": lambda x: f3(x, 32), "nameIndex+34": lambda x: f3(x, 34),
 "variantGroupId+36": lambda x: f3(x, 36), "bagPocket+38": lambda x: x[38],
 "discOrdinal+39": lambda x: x[39], "colorVar+40": lambda x: x[40],
 "dishKind+41": lambda x: x[41], "classCode+42": lambda x: x[42],
 "classSubCode+43": lambda x: x[43], "materialClass+44": lambda x: x[44],
 "useKind+46": lambda x: x[46], "useSubKind+47": lambda x: x[47],
 "foodFlavor+51": lambda x: x[51],
}
print("\n=== igualdad byte #44 vs campo u8 de #1097 (>= 75 %) ===")
for o in range(84):
    col = [p3[r][o] for r, _ in filas]
    for name, fn in I.items():
        key = [fn(rows3[it]) for _, it in filas]
        if max(key) > 255: continue
        eq = sum(1 for a, b in zip(col, key) if a == b)
        if eq >= 0.75 * len(filas):
            print("  +%02d == %-18s : %d/%d (%.1f %%)" % (o, name, eq, len(filas), 100.0*eq/len(filas)))
print("\n=== igualdad u16 #44 (par) vs campo u16 de #1097 (>= 75 %) ===")
for o in range(0, 84, 2):
    col = [int.from_bytes(p3[r][o:o+2], "little") for r, _ in filas]
    for name, fn in I.items():
        key = [fn(rows3[it]) for _, it in filas]
        eq = sum(1 for a, b in zip(col, key) if a == b)
        if eq >= 0.75 * len(filas):
            print("  u16 +%02d == %-18s : %d/%d (%.1f %%)" % (o, name, eq, len(filas), 100.0*eq/len(filas)))

print("\n=== mejor coincidencia para cada byte #44 con los u8 de #1097 ===")
for o in range(84):
    col = [p3[r][o] for r, _ in filas]
    best = []
    for name, fn in I.items():
        key = [fn(rows3[it]) for _, it in filas]
        if max(key) > 255: continue
        eq = sum(1 for a, b in zip(col, key) if a == b)
        best.append((eq, name))
    best.sort(reverse=True)
    eq, name = best[0]
    if eq >= 0.35 * len(filas):
        print("  +%02d top %-18s %d/%d (%.1f %%)" % (o, name, eq, len(filas), 100.0*eq/len(filas)))
