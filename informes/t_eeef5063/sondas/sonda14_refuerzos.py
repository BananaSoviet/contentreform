# -*- coding: utf-8 -*-
"""Refuerzos finales: +30 i16 (calor), +43 vs colorVariantId, ceros, patrones y recuento."""
import re, sys
from collections import Counter, defaultdict
sys.path.insert(0, "informes/t_eeef5063/sondas")
from comun_ee import p3, u16, rows3, N, viva, f3, nombre, desc

alive = [(r, u16(p3[r], 6)) for r in range(4096)
         if 0 < u16(p3[r], 6) < N and viva(u16(p3[r], 6))]
print("filas con item vivo:", len(alive), "de 4096")

print("\nA. columnas identicamente cero (u8, 4096 filas)")
for o in range(84):
    if all(p3[r][o] == 0 for r in range(4096)):
        print("  +%02d : 0/4096" % o)

print("\nB. +30 como i16 (temperatura)")
vals = [int.from_bytes(p3[r][30:32], "little", signed=True) for r in range(4096)]
print("  dominios:", Counter(vals).most_common())
kw_cal = re.compile(r"calor|calient|calefacci|temperatura|fuego|llama|hoguera|brasa|chimenea|fogata|fogón|fogon|estufa|termic|térmic|arde|encend|magma|lava|agua termal|ardiendo", re.I)
kw_fri = re.compile(r"fr[ií]o|fr[ií]a|fr[ií]as|fr[ií]os|refresc|enfr[ií]|helad|hielo|carámbano|nevera|ventilador|aire acondicionado|congel", re.I)
def txt(it):
    return ((nombre(it) or "") + " " + (desc(it) or ""))
nz_pos = nz_neg = 0
hit_pos = hit_neg = 0
falta = []
for r, it in alive:
    v = int.from_bytes(p3[r][30:32], "little", signed=True)
    if v > 0:
        nz_pos += 1
        if kw_cal.search(txt(it)): hit_pos += 1
        else: falta.append((v, nombre(it)))
    elif v < 0:
        nz_neg += 1
        if kw_fri.search(txt(it)): hit_neg += 1
        else: falta.append((v, nombre(it)))
print("  +30>0: %d filas, con léxico de calor en nombre/desc: %d" % (nz_pos, hit_pos))
print("  +30<0: %d filas, con léxico de frío en nombre/desc: %d" % (nz_neg, hit_neg))
print("  sin léxico esperado:", falta)
# control: filas con +30==0 y léxico térmico (cualquiera)
cero_cal = sum(1 for r, it in alive if int.from_bytes(p3[r][30:32], "little", signed=True) == 0 and kw_cal.search(txt(it)))
cero_fri = sum(1 for r, it in alive if int.from_bytes(p3[r][30:32], "little", signed=True) == 0 and kw_fri.search(txt(it)))
print("  control +30==0: calor %d/%d ; frío %d/%d" % (cero_cal, len(alive) - nz_pos - nz_neg, cero_fri, len(alive) - nz_pos - nz_neg))

print("\nC. +43 frente a #1097 colourVariantId(+40)")
m = defaultdict(Counter)
for r, it in alive:
    cv = rows3[it][40]
    if cv:
        m[cv][p3[r][43]] += 1
print("  colorVariantId != 0: %d valores distintos, %d filas" % (len(m), sum(sum(c.values()) for c in m.values())))
uno = sum(1 for c in m.values() if len(c) == 1)
print("  valores de colorVariantId que llevan a un único +43: %d/%d" % (uno, len(m)))
print("  muestra:", [(k, dict(v)) for k, v in list(sorted(m.items()))[:8]])

print("\nD. patrones +38..+42 (solo items vivos)")
pat = Counter(tuple(p3[r][38:43]) for r, _ in alive)
print("  distintos:", len(pat), " top:", pat.most_common(8))
por_use = defaultdict(Counter)
for r, it in alive:
    if any(p3[r][38:43]):
        por_use[rows3[it][46]][1] += 1
print("  filas con alguno !=0 por useKind:", {k: v for k, v in por_use.items()})
print("  total filas con alguno !=0:", sum(1 for r, _ in alive if any(p3[r][38:43])))

print("\nE. recuento de bytes con nombre (propuesta)")
named = {0: 2, 6: 2, 9: 1, 20: 2, 21: 1, 24: 2, 28: 2, 29: 1, 30: 2, 33: 1, 83: 1}
print("  rangos:", sum(named.values()), "de 84 = %.1f %%" % (100.0 * sum(named.values()) / 84))
