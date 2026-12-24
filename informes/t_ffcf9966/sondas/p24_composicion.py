# -*- coding: utf-8 -*-
"""Composicion de los sin_referente tras el pase 3 y de los bloques que salieron.
Lee el TSV reelaborado (p23) y contrasta la suma de B raw contra el volcado."""
import csv
from collections import Counter
KIT = r"C:/Proyectos/dev/contentreform-kit"
rows = list(csv.DictReader(open(KIT + '/informes/t_ffcf9966/censo-bloques-referentes.tsv'), delimiter='\t'))
R = {int(r['inicio']): r for r in rows}
idi = [r for r in rows if r['idioma'] == 'si']
print("bloques con idioma:", len(idi), "tablas", 9 * len(idi),
      "B raw", sum(int(r['raw_bloque']) for r in idi))
fin = [r for r in idi if r['estado_p3'] == 'sin_referente']
c = Counter(r['familia'] for r in fin)
b = Counter()
for r in fin:
    b[r['familia']] += int(r['raw_bloque'])
print("sin_referente p3:", len(fin), "bloques;", 9 * len(fin), "tablas;",
      sum(int(r['raw_bloque']) for r in fin), "B raw")
for k, n in c.most_common():
    print("  %-18s %3d bloques %11d B" % (k, n, b[k]))
sal = [r for r in idi if r['estado_23dic'] == 'sin_referente' and r['estado_p3'] != 'sin_referente']
print("salieron de sin_referente:", len(sal), "bloques;", 9 * len(sal), "tablas;",
      sum(int(r['raw_bloque']) for r in sal), "B raw")
for r in sorted(sal, key=lambda x: int(x['inicio'])):
    print("  %s %-9s -> %-14s %s %s" % (r['inicio'], r['familia'], r['estado_p3'], r['referente_p3'], r['raw_bloque']))
print("por origen:", Counter(r['familia'] for r in sal))
