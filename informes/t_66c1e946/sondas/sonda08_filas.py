# -*- coding: utf-8 -*-
"""Sonda 08: filas completas de ejemplos representativos."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun66 import *  # noqa

def show(r, label=""):
    s = rows3[r]
    f = {
        "8": f3(s, 8), "12": f3(s, 12), "16": f3(s, 16), "18": f3(s, 18),
        "20": f3(s, 20), "22": f3(s, 22), "24": f3(s, 24), "26": f3(s, 26),
        "28": f3(s, 28), "30": f3(s, 30), "32": f3(s, 32), "34": f3(s, 34),
        "36": f3(s, 36), "40": f3(s, 40), "44": f3(s, 44), "46": f3(s, 46),
        "52": f3(s, 52),
    }
    b = {"38": s[38], "39": s[39], "42": s[42], "43": s[43], "48": s[48],
         "51": s[51], "54": s[54]}
    print("%4d %-28s | %s" % (r, (label or nombre(r).split(" / ")[0])[:28],
                              " ".join("%s=%s" % (k, v) for k, v in f.items() if v or k in ("8","16","30","32","34"))))
    print("     u8: %s" % " ".join("%s=%d" % (k, v) for k, v in b.items() if v))

ej = [22, 27, 32, 37, 533, 826, 827, 828, 50, 149, 330, 6, 7, 8, 14, 49, 57, 58,
      538, 523, 724, 848, 2780, 2150, 2350, 131, 2279, 3751, 1442, 93, 1898, 189, 3100,
      90, 250, 1666, 422, 434, 435, 439, 300, 721, 2434, 1442, 1661, 796, 3999, 77, 91,
      1901, 1902, 286, 355, 495, 44, 535, 628, 2392, 2580, 82, 84]
seen = set()
for r in ej:
    if r in seen:
        continue
    seen.add(r)
    show(r)
