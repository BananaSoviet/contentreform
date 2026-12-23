# -*- coding: utf-8 -*-
"""#45: +6/+8/+12/+14 frente a columnas de #48 (modelo), #47 y #46; y #48 crudo."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import v3, p3, t47, t48, t46, u16  # noqa: E402

pob = [r for r in range(4096) if any(v3[r])]
SEP = "=" * 78

print(SEP)
print("A. #45[c] == #48[modelId][d] (solo ambos != 0)")
for c in (6, 8, 12, 14):
    for d in range(0, 100):
        ok = n = 0
        for v in pob:
            m = u16(v3[v], 0)
            a = u16(v3[v], c)
            b = t48[m][d]
            if a and b:
                n += 1
                if a == b:
                    ok += 1
        if n >= 80 and ok >= 0.5 * n:
            print("  #45 +%-2d == #48 +%-2d (u8): %d / %d (%.1f %%)" % (c, d, ok, n, 100.0 * ok / n))
for c in (6, 8, 12, 14):
    for d in range(0, 98, 2):
        ok = n = 0
        for v in pob:
            m = u16(v3[v], 0)
            a = u16(v3[v], c)
            b = u16(t48[m], d)
            if a and b:
                n += 1
                if a == b:
                    ok += 1
        if n >= 80 and ok >= 0.5 * n:
            print("  #45 +%-2d == #48 +%-2d (u16): %d / %d (%.1f %%)" % (c, d, ok, n, 100.0 * ok / n))

print(SEP)
print("B. #48 (modelos, 4096x100): censo resumido de columnas no constantes")
for d in range(100):
    cc = Counter(t48[r][d] for r in range(4096))
    if len(cc) > 1:
        print("  +%-2d dv=%-4d %s" % (d, len(cc), cc.most_common(4)))
print(SEP)
print("C. #47 (4096x8): censo")
for d in range(8):
    cc = Counter(t47[r][d] for r in range(4096))
    print("  +%-2d dv=%-4d %s" % (d, len(cc), cc.most_common(5)))
print("  u16 +0: %s" % Counter(u16(t47[r], 0) for r in range(4096)).most_common(5))
print("  u16 +2: %s" % Counter(u16(t47[r], 2) for r in range(4096)).most_common(5))
print("  u16 +4: %s" % Counter(u16(t47[r], 4) for r in range(4096)).most_common(5))
print("  u16 +6: %s" % Counter(u16(t47[r], 6) for r in range(4096)).most_common(5))
print(SEP)
print("D. #46 (dimensiones, 256x4)")
print("  filas != 0: %d ; ej %s" % (sum(1 for r in t46 if any(r)),
                                   [(r, tuple(t46[r][:3])) for r in range(12)]))
