# -*- coding: utf-8 -*-
"""#44: quien es quien en +20 (+20=10, 5), +32, +24, +28, +34: nombres del item."""
import sys
import os
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun_aa import p3, v3, rows3, N, u16, nombre  # noqa: E402


def muestra(cond, etiqueta, k=12):
    rs = [r for r in range(4096) if cond(r)]
    print("%s: %d filas" % (etiqueta, len(rs)))
    for r in rs[:k]:
        it = u16(p3[r], 6)
        print("   #44[%4d] item=%-5d %-30s +2=%-4d +4=%-4d +8=%-3d +24=%-4d +26=%-4d +28=%-2d +32=%d +34=%-3d +81=%d"
              % (r, it, nombre(it)[:30] if 0 < it < N else "", u16(p3[r], 2), u16(p3[r], 4),
                 u16(p3[r], 8), u16(p3[r], 24), u16(p3[r], 26), u16(p3[r], 28), p3[r][32],
                 u16(p3[r], 34), p3[r][81]))
    return rs


muestra(lambda r: u16(p3[r], 20) == 10, "A. +20 == 10")
muestra(lambda r: u16(p3[r], 20) == 5, "B. +20 == 5")
muestra(lambda r: p3[r][32] >= 3, "C. +32 >= 3", 10)
muestra(lambda r: u16(p3[r], 28) >= 6, "D. +28 >= 6", 8)
muestra(lambda r: u16(p3[r], 34) >= 5, "E. +34 >= 5", 8)
