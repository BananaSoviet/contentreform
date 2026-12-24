# -*- coding: utf-8 -*-
"""Verifica contra el dump lo declarado en registry (GUION_PARALELO_TEXTPOOL y
#1706) y mide el control de permutacion. Solo lectura."""
import sys, struct, random
KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import censo300, registry, textpool
registry.activate("3.0.0")
ROM = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
def datos(tid):
    e = idx[tid]; return ktgl.unpack_entry(bd, e, tid)
def filas_guion(tab):
    b = datos(tab); return [b[64+i*16:64+(i+1)*16] for i in range((len(b)-64)//16)]
def mask_texto_es(st):
    x = datos(st+5); tp = textpool.parse(st+5, x); tx = tp.textos(x)
    return frozenset(i for i, s in enumerate(tx) if s)
# 1) #1706
b = datos(1706)
print("#1706 bytes", len(b), "cabecera count=%d version=%d" % struct.unpack_from("<II", b, 0))
ok1706 = []
for r in (1, 2, 3):
    ids = struct.unpack_from("<10H", b, 64 + r*20)
    st = ids[0]; ok1706.append((st, ids[:9] == tuple(range(st, st+9)), ids[9], registry.BLOQUES_TEXTPOOL.get(st, (None,))[1]))
print("filas 1..3 (inicio, 9 ids consecutivos, u16 10, ref en registry):", ok1706)
# 2) GUION_PARALELO_TEXTPOOL
gp = registry.GUION_PARALELO_TEXTPOOL
bad = []; nf4 = 0; nrows = 0
for st, (tab, j, off) in sorted(gp.items()):
    fs = filas_guion(tab)
    spec = None
    from pokopia.tables import censo300 as c300
    rec = next(r for r in c300.RECORDS64 if r[0] == tab)
    T = mask_texto_es(st)
    S = frozenset(i for i, row in enumerate(fs) if row[off])
    jj = len(S & T) / len(S | T)
    okf = all(struct.unpack_from("<H", row, 4)[0] == tab - 1378 for row in fs)
    nf4 += okf; nrows += len(fs)
    if rec[2] != 16 or rec[3] != 0 or rec[1] != len(fs) or len(fs) != len(T) and False:
        bad.append((st, tab, 'geom'))
    if abs(jj - j) > 0.0006 or jj < 0.85:
        bad.append((st, tab, 'J', jj, j))
print("GUION: pares=%d, con f4=tid-1378 en todas las filas=%d, filas=%d, desviaciones=%s"
      % (len(gp), nf4, nrows, bad))
# count del bloque == filas de la tabla
cnt_ok = 0
for st, (tab, j, off) in gp.items():
    tp = textpool.parse(st+5, datos(st+5))
    rec = next(r for r in censo300.RECORDS64 if r[0] == tab)
    if tp.count == rec[1]: cnt_ok += 1
print("count del bloque ES == count de la tabla de guion:", cnt_ok, "/", len(gp))
# 3) negativo: ningun campo es id->fila ni contiene el id del bloque
def campos(fs, w):
    for off in range(0, 16-w+1, 2):
        yield off, tuple(struct.unpack_from("<H" if w == 2 else "<I", row, off)[0] for row in fs)
ident = 0; bid = 0
for st, (tab, j, off) in sorted(gp.items()):
    fs = filas_guion(tab); T = sorted(mask_texto_es(st))
    lo, hi = (1<<16)-1, (1<<32)-1
    for w in (2, 4):
        for off, vals in campos(fs, w):
            if set(vals) == set(T):  # valores = filas con texto exactamente
                ident += 1; print("  campo con valores == filas con texto:", st, tab, off, w)
            if any(v == st for v in vals): bid += 1
print("campos u16/u32 cuyo conjunto de valores == filas con texto:", ident)
print("pares con algun campo igual al inicio del bloque:", bid)
# 4) control de permutacion (misma tabla, mascara de texto barajada)
random.seed(7)
supera = 0; maxs = []
for st, (tab, j, off) in sorted(gp.items()):
    fs = filas_guion(tab); N = len(fs)
    S = frozenset(i for i, row in enumerate(fs) if row[off])
    T = mask_texto_es(st); real = len(S & T) / len(S | T)
    best = 0
    for _ in range(200):
        Tp = frozenset(random.sample(range(N), len(T)))
        best = max(best, len(S & Tp) / len(S | Tp))
    maxs.append(best)
    if real > best: supera += 1
print("control permutacion (200 por par): J real > max barajado en %d/%d pares; max de maximos=%.3f, mediana de maximos=%.3f"
      % (supera, len(gp), max(maxs), sorted(maxs)[len(maxs)//2]))
