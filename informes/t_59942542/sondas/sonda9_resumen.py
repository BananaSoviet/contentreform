# -*- coding: utf-8 -*-
"""Resumen numerico para docs/SPEC-ITEM-ROW.md (t_59942542).

Emite todas las cifras que el doc cita, en texto plano, a partir del dump
3.0.0 en solo lectura.  No imprime texto del juego.
"""
import os
import struct
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import (LANGS, descs3, f3, g2, g3, nombres3, raw3, rows2, rows3)  # noqa: E402

PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
vivas = [r for r in range(6000) if rows3[r] != PLANTILLA]


def out(*a):
    print(*a)


out("== A. Geometria de #1097 (3.0.0)")
out("payload=%d ; 64 + 6000*56 = %d" % (len(raw3), 64 + 6000 * 56))
out("header[0:8]=%s  header[8:64] todo cero: %s"
    % (raw3[:8].hex(), all(b == 0 for b in raw3[8:64])))
out("count=%d version=%d" % struct.unpack_from("<II", raw3, 0))
out("fila 0 (hex): %s" % rows3[0].hex())

out("\n== B. Fila vacia")
out("filas == PLANTILLA (16*0 + 0x270F + 14*0 + 0x270F + 22*0): %d"
    % sum(1 for r in range(6000) if rows3[r] == PLANTILLA))
out("filas con +42==0: %d ; equivalencia PLANTILLA <=> +42==0: %s"
    % (sum(1 for r in range(6000) if rows3[r][42] == 0),
       {r for r in range(6000) if rows3[r] == PLANTILLA}
       == {r for r in range(6000) if rows3[r][42] == 0}))
out("bytes siempre 0 en las 6000 filas: %s"
    % [o for o in range(56) if all(rows3[r][o] == 0 for r in range(6000))])

out("\n== C. nameIndex (+34) y textos")
nok, slots, ncount = nombres3("es")
dok, drows = descs3("es")
nz = [r for r in range(6000) if f3(rows3[r], 34) != 0]
used = {f3(rows3[r], 34) for r in range(6000)} - {0}
out("tabla de nombres ES: count=%d, bloques con texto no vacio=%d" % (ncount, len(nok)))
out("desc ES: filas=%d, con texto no vacio=%d" % (len(drows), len(dok)))
out("nameIndex: distintos=%d ; filas con !=0: %d ; filas con ==0: %d (vacias %d, vivas %d)"
    % (len({f3(rows3[r], 34) for r in range(6000)}), len(nz),
       6000 - len(nz), len([r for r in range(6000) if rows3[r] == PLANTILLA and f3(rows3[r], 34) == 0]),
       len([r for r in vivas if f3(rows3[r], 34) == 0])))
out("vivas con nameIndex==0 por clase: %s"
    % str(Counter((rows3[r][42], rows3[r][43]) for r in vivas if f3(rows3[r], 34) == 0).most_common()))
out("nameIndex usados (distintos, !=0): %d ; de ellos con nombre con texto en ES: %d ; sin texto: %d"
    % (len(used), len(used & nok), len(used - nok)))
hit = sum(1 for r in nz if f3(rows3[r], 34) in dok)
out("filas con nameIndex!=0 cuyo nameIndex es fila de desc con texto: %d/%d = %.3f (base |dok|/4000 = %.3f)"
    % (hit, len(nz), hit / len(nz), len(dok) / 4000.0))
inter = len(dok & used)
out("filas de desc con texto usadas por algun nameIndex: %d de %d (esperado por azar %.1f)"
    % (inter, len(dok), len(dok) * len(used) / 4000.0))
out("nameIndex distintos usados: %d ; con desc: %d ; nombres con texto: %d" % (len(used), inter, len(nok)))
out("desc con texto y fila no usada: %d" % len([d for d in dok if d not in used]))

out("\n== D. familyHead (+26) -> base 11238")
col26 = [struct.unpack_from("<H", rows3[r], 26)[0] for r in range(6000)]
nz26 = [r for r in range(6000) if col26[r]]
heads = [r for r in range(6000) if col26[r] == 11238 + r]
scores = [(b, sum(1 for r in nz26 if b <= col26[r] < b + 6000 and col26[col26[r] - b] == col26[r]))
          for b in (11234, 11235, 11236, 11237, 11238, 11239, 11240, 11241, 11242)]
out("barrido de base (base: filas cuyo destino se apunta a si mismo): %s" % scores)
dest = Counter(col26[r] - 11238 for r in nz26)
out("filas con +26!=0: %d ; rango de +26: %d..%d (todo en 11238..17237: %s)"
    % (len(nz26), min(col26[r] for r in nz26), max(col26[r] for r in nz26),
       all(11238 <= col26[r] < 17238 for r in nz26)))
out("filas con +26 == 11238 + fila (cabezas): %d" % len(heads))
out("filas cuyo destino es una cabeza: %d de %d (%.1f %%)"
    % (sum(n for h, n in dest.items() if h in set(heads)), len(nz26),
       100.0 * sum(n for h, n in dest.items() if h in set(heads)) / len(nz26)))
out("familias (destinos distintos): %d ; tam: %s" % (len(dest), dict(Counter(dest.values()))))
out("destinos no-cabeza: %d filas en %d destinos"
    % (sum(n for h, n in dest.items() if h not in set(heads)),
       len([h for h in dest if h not in set(heads)])))

out("\n== E. variationIndex (+12) -> #45")
b45 = g3(45)
r45 = [b45[64 + 16 * i:64 + 16 * (i + 1)] for i in range(4096)]
pop45 = [any(x) for x in r45]
vals12 = [struct.unpack_from("<H", rows3[r], 12)[0] for r in range(6000)]
nv12 = [v for v in vals12 if v]
base = sum(pop45) / 4096.0
out("#45 3.0.0: 4096 filas de 16 B ; pobladas %d (%.3f)" % (sum(pop45), base))
out("#45 identica a #41 de 2.0.1a en filas: %d de 4096"
    % sum(1 for i in range(4096) if r45[i] == g2(41)[64 + 16 * i:64 + 16 * (i + 1)]))
out("+12: distintos=%d no nulos=%d max=%d" % (len(set(vals12)), len(nv12), max(vals12)))
out("+12!=0 que cae en #45 poblada: %d/%d = %.3f (base %.3f)"
    % (sum(1 for v in nv12 if pop45[v]), len(nv12),
       sum(1 for v in nv12 if pop45[v]) / len(nv12), base))
for sh in (-2, -1, 0, 1, 2):
    h = sum(1 for v in nv12 if 0 <= v + sh < 4096 and pop45[v + sh])
    out("  desplazamiento %+d: %.3f" % (sh, h / len(nv12)))
# grupos identicos salvo +12
key = lambda r: rows3[r][:12] + rows3[r][14:]
gr = defaultdict(list)
for r in range(6000):
    gr[key(r)].append(r)
multi = [rs for rs in gr.values() if len(rs) > 1]
tot = sum(1 for rs in multi for r in rs if f3(rows3[r], 12))
hh = sum(1 for rs in multi for r in rs if f3(rows3[r], 12) and pop45[f3(rows3[r], 12)])
out("grupos identicos salvo +12: %d ; filas con +12!=0 en esos grupos: %d ; en #45 poblada: %d (%.3f)"
    % (len(multi), tot, hh, hh / tot))
# familias con todos +12 distintos
fams = defaultdict(list)
for r in range(6000):
    if col26[r]:
        fams[col26[r]].append(r)
tot2 = ok2 = 0
for rs in fams.values():
    vs = [f3(rows3[r], 12) for r in rs]
    if len(rs) > 1 and all(vs):
        tot2 += 1
        ok2 += len(set(vs)) == len(vs)
out("familias >1 con todas las filas en +12!=0: %d ; con valor distinto por fila: %d" % (tot2, ok2))
out("#45 pobladas no referenciadas: %d" % sum(1 for i, p in enumerate(pop45) if p and i not in set(vals12)))

out("\n== F. discOrdinal (+39) -> #537")
b537 = g3(537)
n537 = (len(b537) - 64) // 24
ord_nn = [i for i in range(n537) if any(b537[64 + 24 * i:64 + 24 * (i + 1)])]
nz39 = [r for r in range(6000) if rows3[r][39]]
out("#537: filas=%d, no nulas=%d, ordinales=%d..%d" % (n537, len(ord_nn), min(ord_nn), max(ord_nn)))
out("filas con +39!=0: %d ; valores distintos=%d ; todos en ord_nn: %s"
    % (len(nz39), len({rows3[r][39] for r in nz39}), all(rows3[r][39] in ord_nn for r in nz39)))
out("ord_nn no usados por +39: %s" % sorted(set(ord_nn) - {rows3[r][39] for r in nz39}))
out("+39 valores: %s" % sorted({rows3[r][39] for r in nz39}))
out("filas con +39!=0 que son de +42=1: %d ; +42=0: %d"
    % (sum(1 for r in nz39 if rows3[r][42] == 1), sum(1 for r in nz39 if rows3[r][42] == 0)))
out("en esas filas, +38 baja=6: %s ; +20=%s ; +8=%s"
    % (all(rows3[r][38] == 6 for r in nz39),
       Counter(f3(rows3[r], 20) for r in nz39).most_common(3),
       Counter(f3(rows3[r], 8) for r in nz39).most_common(3)))

out("\n== G. clases (+42,+43)")
out(str(Counter((rows3[r][42], rows3[r][43]) for r in range(6000)).most_common()))

out("\n== H. censo de campos (6000 filas) u16 pares y u8")
for off in range(0, 56, 2):
    col = [struct.unpack_from("<H", rows3[r], off)[0] for r in range(6000)]
    c = Counter(col)
    out("+%-2d u16: distintos=%4d min=%5d max=%5d ceros=%4d top=%s"
        % (off, len(c), min(col), max(col), c.get(0, 0), c.most_common(3)))
for off in (42, 43, 48, 51, 54):
    c = Counter(rows3[r][off] for r in range(6000))
    out("+%-2d u8 : distintos=%4d top=%s" % (off, len(c), c.most_common(5)))
out("byte +39 != 0 en filas: %d ; byte +39 == 0 en filas: %d"
    % (sum(1 for r in range(6000) if rows3[r][39]), sum(1 for r in range(6000) if not rows3[r][39])))
