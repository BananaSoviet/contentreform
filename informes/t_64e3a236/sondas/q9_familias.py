#!/usr/bin/env python3
"""q9 (solo lectura 3.0.0): familias por nombre y categoria +38 de los grupos 10/11."""
import csv, sys
from collections import Counter, defaultdict
p = sys.argv[1] if len(sys.argv) > 1 else "informes/t_64e3a236/evidencia/items-3.0.0-completo.csv"
rows = list(csv.DictReader(open(p, encoding="utf-8")))
DOCS = ("Diario", "Boletín", "Aviso", "Notita", "Programación", "Publicación", "Pokénoticias",
        "Vida y confort", "Movimiento", "Pokémoda", "Curiosidades", "Técnicas", "Lectura",
        "Superentrenamiento", "Caminata", "Todo Chismes", "Kanto Style", "Moda", "Furor",
        "Madera", "Adiós", "Banda", "Poképreguntas", "Avistamientos", "Test", "Esencia",
        "Letra", "Dando", "Ideas", "Suministro", "Catálogo", "Joyería", "Revista", "Ruta",
        "Salón", "Querido", "Hallazgo", "Colección", "Disfruta", "Parte", "Lista", "Avance",
        "Nuevo plan", "Planes", "Programa", "Informe", "Ottah", "Ponga", "Cómo", "Concienciación",
        "Archivo", "¡")
for g in ("10", "11"):
    sel = [r for r in rows if r["grupo"] == g]
    nom = [r for r in sel if r["nombre_es"]]
    print("=== grupo %s: filas=%d con_nombre=%d nombres_distintos=%d con_desc=%d" % (
        g, len(sel), len(nom), len({r["nombre_es"] for r in nom}), sum(1 for r in sel if int(r["len_desc"]) > 0)))
    fams = [
        ("regalo de ...", lambda n: n.startswith("regalo de")),
        ("papel ...", lambda n: n.startswith("papel ")),
        ("kit ...", lambda n: n.startswith("kit ")),
        ("set ...", lambda n: n.startswith("set ")),
        ("poster ...", lambda n: n.startswith("póster")),
        ("vinilo ...", lambda n: n.startswith("vinilo")),
        ("batido ...", lambda n: n.startswith("batido")),
        ("semillas ...", lambda n: n.startswith("semillas")),
        ("cancion (♪)", lambda n: n.startswith("♪")),
        ("documento (periodicos/diarios/...) ", lambda n: n.startswith(DOCS)),
    ]
    for name, fn in fams:
        x = [r for r in nom if fn(r["nombre_es"])]
        print("   %-38s filas=%-4d nombres=%-3d" % (name, len(x), len({r["nombre_es"] for r in x})))
    x = [r for r in nom if r["off38"] == "7"]
    print("   %-38s filas=%-4d nombres=%-3d" % ("ropa/accesorio (+38=7)", len(x), len({r["nombre_es"] for r in x})))
    print("   -- +38 (categoria, [H]) reparto de filas / nombres:")
    d = defaultdict(list)
    for r in nom:
        d[r["off38"]].append(r["nombre_es"])
    for k in sorted(d, key=int):
        print("      +38=%-2s filas=%-3d nombres=%-3d" % (k, len(d[k]), len(set(d[k]))))
    print("   -- +8 (u16, [H] precio) reparto:", sorted(Counter(r["off08"] for r in sel).items(), key=lambda kv: int(kv[0])))
    print("   -- +45/+46/+47:",
          sorted(Counter(r["off45"] for r in sel).items()),
          sorted(Counter(r["off46"] for r in sel).items()),
          sorted(Counter(r["off47"] for r in sel).items()))
