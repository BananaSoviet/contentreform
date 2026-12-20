#!/usr/bin/env python3
import csv, os
D = os.path.dirname(os.path.abspath(__file__))
src = os.path.join(D, "indice-tablas-3.0.0.csv")
dst = os.path.join(D, "indice-completo-tablas-3.0.0.csv")
rows = list(csv.DictReader(open(src, encoding="utf-8")))
cols = ["id","bytes","packed_size","flag","geometria","registry","kind","confidence","check","count_hdr","version_hdr","magic"]
with open(dst, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(cols)
    for r in rows:
        w.writerow([r["id"], r["raw_size"], r["packed_size"], r["flag"], r["geometry"],
                    r["registry"], r["kind"], r["confidence"], r["check"],
                    r["count_hdr"], r["version_hdr"], r["magic"]])
print("wrote", dst, len(rows))
