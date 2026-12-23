#!/usr/bin/env python3
"""t_540631d4 — aplica los 5 lectores en orden y saca el residuo real con familias."""
import csv, json, os, struct, sys
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KIT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(KIT, "informes", "t_f243f319"))
OUT = os.path.join(HERE, "out")
from pokopia.container import ktgl
from probe_texto import ROMFS, fam_of

entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
filas = list(csv.DictReader(open(os.path.join(OUT, "resto-entradas.csv"), encoding="utf-8")))
B = {int(r["id"]): ktgl.unpack_entry(bin_data, entries[int(r["id"])], int(r["id"])) for r in filas}
CAT = {int(r["id"]): r["cat"] for r in filas}

sys.path.insert(0, HERE)
from sonda_formas import forma_modelo1, forma_tabla33, forma_reg14, forma_cero4, forma_ficha9

REG = [("modelo0001", forma_modelo1), ("tabla33", forma_tabla33), ("reg14", forma_reg14),
       ("cero4", forma_cero4), ("ficha9", forma_ficha9)]
asignado = {}
for i, b in B.items():
    for nombre, f in REG:
        if f(b):
            asignado[i] = nombre
            break
resto = [i for i in B if i not in asignado]
print("asignados: %d / %d B" % (len(asignado),
      sum(len(B[i]) for i in asignado)))
print("resto: %d / %d B" % (len(resto), sum(len(B[i]) for i in resto)))
print("por lector:", Counter(asignado.values()).most_common())
print("por categoria en el resto:", Counter(CAT[i] for i in resto).most_common())

fam = defaultdict(list)
for i in resto:
    fam[fam_of(B[i])].append(i)
print("familias del resto:", len(fam))
for f, xs in sorted(fam.items(), key=lambda kv: -sum(len(B[i]) for i in kv[1]))[:40]:
    tam = Counter(len(B[i]) for i in xs)
    print("  %-14s n=%-3d %8d B tam=%s" % (f, len(xs), sum(len(B[i]) for i in xs), tam.most_common(3)))
json.dump({str(i): asignado[i] for i in asignado}, open(os.path.join(OUT, "lectores-resueltos.json"), "w"))
