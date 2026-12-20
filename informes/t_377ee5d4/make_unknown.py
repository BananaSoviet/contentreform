#!/usr/bin/env python3
import csv, os
D = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(D, "indice-tablas-3.0.0.csv"), encoding="utf-8")))
for r in rows:
    r["raw_size"] = int(r["raw_size"]); r["packed_size"] = int(r["packed_size"]); r["id"] = int(r["id"])
unk = [r for r in rows if r["registry"] != "si"]
with open(os.path.join(D, "no-identificadas-3.0.0.txt"), "w", encoding="utf-8") as fh:
    fh.write("# id\tbytes_raw\tbytes_packed\tflag\tmagic_vacio/texto\n")
    for r in sorted(unk, key=lambda x: x["id"]):
        fh.write("%d\t%d\t%d\t%s\t%s\n" % (r["id"], r["raw_size"], r["packed_size"], r["flag"], r["magic"]))
with open(os.path.join(D, "no-identificadas-top-bytes-3.0.0.txt"), "w", encoding="utf-8") as fh:
    fh.write("# top 100 no identificadas por bytes raw\n")
    for r in sorted(unk, key=lambda x: -x["raw_size"])[:100]:
        fh.write("%d\t%d\t%d\t%s\t%s\n" % (r["id"], r["raw_size"], r["packed_size"], r["flag"], r["magic"]))
print("unknown lines", len(unk))
