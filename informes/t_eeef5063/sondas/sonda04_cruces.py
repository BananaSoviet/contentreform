# -*- coding: utf-8 -*-
"""Cruces de #44 contra: save 3.0.0 (piezas colocadas), #1097 (item), #45 (variaciones) y #48 (modelo)."""
import os, struct, zlib, math
from collections import Counter, defaultdict
from comun_ee import p3, v3, u16, rows3, N, viva, f3, t46, t47, t48

# ---------- save ----------
HEADER = 0x124; PART_COUNT = 0x58771F; PART_POOL = 0x587723; PART_SIZE = 16
RAIZ = "C:/games/switch2/Recompia-0.25.5/save"
paths = [RAIZ + "/G00/STGDAT02.BIN", RAIZ + "/G00/STGDAT03.BIN", RAIZ + "/B00/STGDAT01.BIN",
         RAIZ + "/account/020000000000000070636552484e4341/G00/STGDAT01.BIN"]
part_use = Counter(); var_use = Counter(); zonas = 0
for path in paths:
    if not os.path.isfile(path):
        continue
    raw = open(path, "rb").read()
    declared = struct.unpack_from("<i", raw, 0x10)[0]
    payload = zlib.decompress(raw[HEADER:declared])
    count = struct.unpack_from("<i", payload, PART_COUNT)[0]
    for i in range(count):
        loc = struct.unpack_from("<I", payload, PART_POOL + i * PART_SIZE + 4)[0]
        v = loc & 0xFFF
        if not v:
            continue
        var_use[v] += 1
        pid = u16(v3[v], 4)
        part_use[pid] += 1
    zonas += 1
print("== save: %d zonas ; partes con var!=0 %d ; variaciones distintas %d ; partIds (via #45) distintos %d"
      % (zonas, sum(var_use.values()), len(var_use), len(part_use)))
print("   partIds colocados: %s" % sorted(part_use.items(), key=lambda kv: -kv[1])[:30])

def item_feats(r):
    it = u16(p3[r], 6)
    if 0 < it < N and viva(it):
        row = rows3[it]
        return {"bagPocket": row[38], "typeCode": f3(row, 30), "classCode": row[42],
                "classSubCode": row[43], "materialClass": row[44], "useKind": row[46],
                "useSubKind": row[47], "colorVar": row[40], "it": it}
    return None

# agregados #45 por partId
agg = defaultdict(lambda: {"n": 0, "mods": set(), "g6": set(), "g8": set(), "g10": set(),
                           "g11": set(), "g12": set(), "g14": set()})
for i in range(4096):
    row = v3[i]
    if not any(row):
        continue
    pid = u16(row, 4)
    a = agg[pid]
    a["n"] += 1; a["mods"].add(u16(row, 0))
    a["g6"].add(u16(row, 6)); a["g8"].add(u16(row, 8)); a["g10"].add(row[10])
    a["g11"].add(row[11]); a["g12"].add(u16(row, 12)); a["g14"].add(u16(row, 14))
print("   partIds con variaciones: %d" % len(agg))

def model_feats(r):
    a = agg.get(r)
    if not a:
        return None
    sh = set(); f5f = set()
    for m in a["mods"]:
        if 0 < m < 4096:
            sh.add(t48[m][0x5B]); f5f.add(t48[m][0x5F])
    return {"modelShape": tuple(sorted(sh)), "model5F": tuple(sorted(f5f))}

# ---------- A: usar vs no usar ----------
print("\n== A. #44 filas usadas en save (por partId de #45) ==")
used = set(part_use)
print("   filas usadas: %d de 4096" % len(used))
print("   off  nz_total  nz_usadas  p(uso|!=0)  p(uso|==0)  top valores usados")
for o in range(84):
    nzu = sum(1 for r in used if p3[r][o] != 0)
    nzt = sum(1 for r in range(4096) if p3[r][o] != 0)
    if nzt == 0:
        continue
    pu1 = nzu / max(1, nzt); pu0 = (len(used) - nzu) / max(1, 4096 - nzt)
    if abs(pu1 - pu0) > 0.08:
        c = Counter(p3[r][o] for r in used)
        print("   %2d   %5d      %4d      %.3f      %.3f     %s" % (
            o, nzt, nzu, pu1, pu0, c.most_common(4)))

# ---------- B: campo -> funcion de clave item / +44 ----------
def H(vals):
    c = Counter(vals); n = len(vals)
    return -sum(v / n * math.log2(v / n) for v in c.values())
def Hcond(col, key):
    d = defaultdict(list)
    for a, b in zip(col, key):
        d[b].append(a)
    n = len(col)
    return sum(len(v) / n * H(v) for v in d.values()), len(d)

print("\n== B. cada byte de #44 condicionado por campos del item (#1097) ==")
keys_ok = []; keys_name = ["bagPocket", "typeCode", "classCode", "classSubCode", "materialClass",
                           "useKind", "useSubKind", "colorVar"]
filas = [r for r in range(4096) if item_feats(r)]
feats = [item_feats(r) for r in filas]
for name in keys_name:
    key = [ft[name] for ft in feats]
    hk = H(key); nk = len(set(key))
    if hk == 0:
        print("  %-13s constante" % name); continue
    best = []
    for o in range(84):
        col = [p3[r][o] for r in filas]
        hc = H(col)
        if hc == 0:
            continue
        hcb, ng = Hcond(col, key)
        # H(col|key)/H(col): 0 = col funcion determinista de key
        best.append((hcb / hc, o, ng, len(set(col))))
    best.sort()
    print("  clave %-13s (dv=%d, H=%.2f): bytes mas determinados por la clave:" % (name, nk, hk))
    for ratio, o, ng, dv in best[:6]:
        print("      byte %2d: H(col|key)/H(col)=%.3f  (grupos=%d dv=%d)" % (o, ratio, ng, dv))

print("\n== C. item campo <= #44 byte (que byte determina el campo del item) ==")
for name in keys_name:
    key = [ft[name] for ft in feats]
    hk = H(key)
    if hk == 0: continue
    best = []
    for o in range(84):
        col = [p3[r][o] for r in filas]
        if len(set(col)) == 1: continue
        hkc, ng = Hcond(key, col)
        best.append((hkc / hk, o, len(set(col))))
    best.sort()
    r, o, dv = best[0]
    print("  %-13s : mejor byte %2d -> H(key|byte)/H(key)=%.3f (byte dv=%d)" % (name, o, r, dv))
