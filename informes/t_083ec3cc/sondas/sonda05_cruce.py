# -*- coding: utf-8 -*-
"""t_083ec3cc — #48 vs 2.0.1a #44; +74 como puntero a otro modelo; shape; bytes 86..99."""
import os
import sys
import struct
from collections import Counter, defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(RAIZ, "informes", "t_aa7e83c9", "sondas"))
from comun_aa import t48, t46, u16, u32, v3, p3, t44, t47, g2, v2, p2  # noqa: E402

SEP = "=" * 78
pob = [r for r in range(4096) if any(v3[r])]
pob2 = [r for r in range(4096) if any(v2[r])]
U = sorted(set(u16(v3[r], 0) for r in pob))
U2 = sorted(set(u16(v2[r], 0) for r in pob2))

print(SEP)
print("050 2.0.1a: #44 (aspecto, 4096x100) #42 (dims) y PokoHex")
t42 = [g2(42)[64 + 4 * r:64 + 4 * (r + 1)] for r in range(256)]
print("  #44 len=%d count=%d version=%d" % (len(g2(44)), u32(g2(44), 0), u32(g2(44), 4)))
print("  #42 len=%d count=%d version=%d" % (len(g2(42)), u32(g2(42), 0), u32(g2(42), 4)))
print("  #44[+0x5B] rangos: %d..%d ; byte95: %s" % (
    min(t44[m][91] for m in U2), max(t44[m][91] for m in U2),
    Counter(t44[m][95] for m in U2).most_common()))
# PokoHex tests: MapPartInfo.Get(1498).ItemId == 1357, Width == 2 ; Get(3197).ItemId == 1628
for var, it_esp, w_esp in ((1498, 1357, 2), (3197, 1628, None)):
    part = u16(v2[var], 4)
    model = u16(v2[var], 0)
    item = u16(p2[part], 6)
    sh = t44[model][91]
    dims = tuple(t42[sh][:3])
    print("  PokoHex var=%d: partId=%d item=%d (esp %s) modelId=%d shape=%d dims=%s (w esp %s) byte95=%d part[38]=%d"
          % (var, part, item, it_esp, model, sh, dims, w_esp, t44[model][95], p2[part][38]))

print(SEP)
print("051 3.0.0 #48 vs 2.0.1a #44: filas identicas")
eq_rows = [r for r in range(4096) if t48[r] == t44[r]]
print("  filas identicas byte a byte: %d / 4096" % len(eq_rows))
eq_U = [m for m in U if m < 4096 and t48[m] == t44[m]]
print("  en modelId usados por 3.0.0: %d / %d" % (len(eq_U), len(U)))
# comparar campo a campo en filas no identicas
for o in range(0, 100):
    dif = sum(1 for r in range(4096) if t48[r][o] != t44[r][o])
    if dif:
        print("  byte +%-2d difiere en %d/4096 (U: %d) 3.0.0=%s 2.0.1a=%s" % (
            o, dif, sum(1 for m in U if t48[m][o] != t44[m][o]),
            Counter(t48[r][o] for r in range(4096)).most_common(3),
            Counter(t44[r][o] for r in range(4096)).most_common(3)))

print(SEP)
print("052 +74 como referencia a otra fila de #48")
vals = [(m, u16(t48[m], 74)) for m in U]
nz = [(m, v) for m, v in vals if v]
selfeq = sum(1 for m, v in nz if v == m)
print("  U: nz=%d ; +74 == m: %d ; +74 != m: %d ; max=%d" % (
    len(nz), selfeq, len(nz) - selfeq, max(v for _, v in nz)))
# distribucion de +74 en todas las filas
all74 = [u16(t48[r], 74) for r in range(4096)]
c = Counter(all74)
print("  todas: dv=%d ; top=%s ; 0 en %d" % (len(c), c.most_common(8), c[0]))
# destinos: que aspecto tienen
tgt = Counter(v for m, v in nz if v != m)
print("  destinos de no-auto: %d valores ; top repetidos=%s" % (len(tgt), tgt.most_common(8)))
# predicciones sobre el destino
def cmp_field(m, v, off, bits=8):
    return t48[m][off] == t48[v][off]
for off, nm in ((91, "shape"), (95, "byte95"), (94, "byte94"), (70, "u16+70"), (72, "u16+72"), (64, "u16+64"), (68, "u16+68")):
    if nm.startswith("u16"):
        ok = sum(1 for m, v in nz if u16(t48[m], off) == u16(t48[v], off))
    else:
        ok = sum(1 for m, v in nz if t48[m][off] == t48[v][off])
    print("  +%s: igual m vs +74 en %d / %d" % (nm, ok, len(nz)))
# el destino es auto-referente?
print("  destinos con +74 == destino: %d ; con +74 == 0: %d ; otros: %d" % (
    sum(1 for _, v in nz if u16(t48[v], 74) == v),
    sum(1 for _, v in nz if u16(t48[v], 74) == 0),
    sum(1 for _, v in nz if u16(t48[v], 74) not in (v, 0))))
# filas con +74 == m: tienen algo especial?
auto = [m for m, v in nz if v == m]
print("  auto (n=%d): shape top=%s ; byte95=%s ; +70 nz=%d ; +72 nz=%d ; +64 nz=%d" % (
    len(auto), Counter(t48[m][91] for m in auto).most_common(5),
    Counter(t48[m][95] for m in auto).most_common(),
    sum(1 for m in auto if u16(t48[m], 70)), sum(1 for m in auto if u16(t48[m], 72)),
    sum(1 for m in auto if u16(t48[m], 64))))
noauto = [m for m, v in nz if v != m]
print("  no-auto (n=%d): shape top=%s ; byte95=%s ; +70 nz=%d ; +72 nz=%d ; +64 nz=%d" % (
    len(noauto), Counter(t48[m][91] for m in noauto).most_common(5),
    Counter(t48[m][95] for m in noauto).most_common(),
    sum(1 for m in noauto if u16(t48[m], 70)), sum(1 for m in noauto if u16(t48[m], 72)),
    sum(1 for m in noauto if u16(t48[m], 64))))
# +74 en filas no usadas
print("  N: +74 nz=%d dv=%d ; +74==fila: %d" % (
    sum(1 for r in range(4096) if r not in U and u16(t48[r], 74)),
    len(set(u16(t48[r], 74) for r in range(4096) if r not in U)),
    sum(1 for r in range(4096) if r not in U and u16(t48[r], 74) == r)))

print(SEP)
print("053 forma (+91) y dims #46: uso y coherencia")
shU = [t48[m][91] for m in U]
print("  shapes usados: %d distintos ; rango %d..%d ; top %s" % (
    len(set(shU)), min(shU), max(shU), Counter(shU).most_common(10)))
bad = [m for m in U if t48[m][91] == 0]
print("  shape 0 en U: %d ; shape 255+: %d" % (len(bad), sum(1 for m in U if t48[m][91] >= 255)))
dims = Counter(tuple(t46[t48[m][91]][:3]) for m in U)
print("  dims distintas usadas por U: %d ; top %s" % (len(dims), dims.most_common(10)))
print("  alguna dim 0 en U: %d" % sum(1 for m in U if 0 in t46[t48[m][91]][:3]))
# shapes referenciados vs filas no usadas de #46
usadas46 = set(t48[m][91] for m in U)
print("  filas de #46 referenciadas por U: %d ; no referenciadas %d ; de esas con (1,1,1): %d"
      % (len(usadas46), 255 - len(usadas46),
         sum(1 for r in range(255) if r not in usadas46 and tuple(t46[r][:3]) == (1, 1, 1))))
print("  filas 188..254 referenciadas: %d" % sum(1 for r in range(188, 255) if r in usadas46))
print("  filas de #46 con (1,1,1) y su uso: %s" % sorted((r, r in usadas46) for r in range(255) if tuple(t46[r][:3]) == (1, 1, 1))[:12])

print(SEP)
print("054 bytes 86..99 en U: valores y relacion con shape/dims")
for o in range(86, 100):
    c = Counter(t48[m][o] for m in U)
    print("  +%-2d dv=%-4d top=%s" % (o, len(c), c.most_common(8)))
# 96..99 u32
c = Counter(u32(t48[m], 96) for m in U)
print("  u32 +96 en U: dv=%d top=%s" % (len(c), [(hex(k), v) for k, v in c.most_common(12)]))
