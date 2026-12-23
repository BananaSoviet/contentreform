#!/usr/bin/env python3
"""Cobertura por mecanismo del kit contra el contenido real 3.0.0 (medido).

Lee out/clasificacion.json (salida de audit.py) y el registry/bases del kit, y
calcula para cada uno de los 14 mecanismos: entradas y bytes que puede tocar,
% del payload raw del contenedor (602.619.398 B) y % del corpus no identificado
(596.419.214 B; en docs/CENSO-3.0.0.md §6.3: 596.596.454 B), separando
verificado / inferido / no. Salida: out/mecanismos-out.txt y .json.
Uso: python informes/t_4f9ec572/mecanismos.py
"""
import json
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases, tables, textures  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
d = json.load(open(os.path.join(OUT, "clasificacion.json"), encoding="utf-8"))

C = d["container"]
TOTAL_B = C["total_raw"]                    # 602.619.398
TOTAL_N = C["nonempty"]                     # 10.507
UNK_B = d["unknown"]["bytes"]               # 596.419.214
UNK_N = d["unknown"]["n"]                   # 10.475
known = {int(k): v for k, v in d["known"].items()}
buck = d["buckets"]
otro = d["otro_split"]

ok = {i: r for i, r in known.items() if r["check_header"]}
ok_rec = {i: r for i, r in ok.items() if r["kind"] == "records"}
ok_txt = {i: r for i, r in ok.items() if r["kind"] in ("text", "textpool")}
fail = {i: r for i, r in known.items() if not r["check_header"]}
txt_ok_b = sum(r["bytes"] for r in ok_txt.values())
rec_ok_b = sum(r["bytes"] for r in ok_rec.values())
known_ok_b = sum(r["bytes"] for r in ok.values())
known_ok_n = len(ok)
known_fail_b = sum(r["bytes"] for r in fail.values())
textpool_unk = buck.get("textpool", {"n": 0, "bytes": 0})   # t_75439fa6: ya no queda bucket
records64_unk = buck.get("records64", {"n": 0, "bytes": 0})
g1t_n = buck["g1t"]["n"]
g1t_b = buck["g1t"]["bytes"]
pares_b = buck["pares_01000000"]["bytes"]
pares_n = buck["pares_01000000"]["n"]
resto_b = otro["resto"]["bytes"]
resto_n = otro["resto"]["n"]
g1s_b = otro["g1s"]["bytes"]
g1s_n = otro["g1s"]["n"]
g1m_b = otro["g1m"]["bytes"]
g1m_n = otro["g1m"]["n"]
esc = d.get("escritores", {})
esc_g1s = esc.get("g1s", {})
esc_g1m = esc.get("g1m", {})
g1s_ver_b = g1s_b if (esc_g1s.get("roundtrip_identicos") == g1s_n
                      and esc_g1s.get("validacion_ok") == g1s_n) else 0
g1m_ver_b = g1m_b if (esc_g1m.get("roundtrip_identicos") == g1m_n
                      and esc_g1m.get("validacion_ok") == g1m_n) else 0

# lote de EditMap (lote K) y campos del registry
b = bases.by_name("3.0.0")
lote = list(b.lote_tables)
lote_b = sum(known[i]["bytes"] for i in lote if i in known)
lote_ok = [i for i in lote if i in ok]
specs = tables.known("3.0.0")
fields_all = [(s.index, f) for s in specs for f in s.fields]
fields_ver = [(i, f.name) for i, f in fields_all if f.confidence == "verified"]
fields_nom = [i for i, s in ((s.index, s) for s in specs) if s.fields]
# formatos g1t: ENCODABLE_BC vs rama cruda
g1t_form = d["g1t"]["formatos"]
bc_fmt = {k: v for k, v in g1t_form.items() if int(k, 16) in textures.ENCODABLE_BC}
raw_fmt = {k: v for k, v in g1t_form.items() if int(k, 16) not in textures.ENCODABLE_BC}
bc_tex = sum(bc_fmt.values())
raw_tex = sum(raw_fmt.values())


def pct(x, base):
    return 100.0 * x / base


L = []


def say(s=""):
    print(s)
    L.append(s)


say("DENOMINADORES  total payload raw %d B / %d entradas no vacias / %d entradas totales" % (
    TOTAL_B, TOTAL_N, C["entries"]))
say("               corpus no identificado %d B / %d entradas (CENSO §6.3: 596.596.454 / 10.479;" % (
    UNK_B, UNK_N))
say("               la diferencia 177.240 B / 4 entradas = #23,#537,#69,#1227 ya en registry del arbol)")
say("registry 3.0.0: %d specs  check_header ok %d (%d B)  fallan %s" % (
    len(known), known_ok_n, known_ok_b, {i: r["bytes"] for i, r in fail.items()}))
say("  records ok %d (%d B)  texto ok %d (%d B)" % (
    len(ok_rec), rec_ok_b, len(ok_txt), txt_ok_b))
say("  campos con nombre: %d en tablas %s ; verified: %s ; resto inference" % (
    len(fields_all), sorted(set(fields_nom)), fields_ver))
say("  lote_tables %s -> %d ids ok (%d B)" % (lote, len(lote_ok), lote_b))
say("  g1t contenedor: %d ficheros %d texturas; ENCODABLE_BC %d (%.2f%%), crudas %d (%.2f%%) %s" % (
    g1t_n, d["g1t"]["texturas"], bc_tex, pct(bc_tex, bc_tex + raw_tex),
    raw_tex, pct(raw_tex, bc_tex + raw_tex), raw_fmt))
say()

rows = []


def row(mec, base, n, b, ver, inf, no):
    rows.append({"mecanismo": mec, "base": base, "n": n, "bytes": b,
                 "pct_total": pct(b, TOTAL_B), "ver": ver, "inf": inf, "no": no})
    say("%-14s %d / %d B  %.2f%% del total" % (mec, n, b, pct(b, TOTAL_B)))


row("Load", "contenedor Ktgl", C["entries"], TOTAL_B,
    "100%: sustituye la entrada entera por indice (0..12896); sin leer el payload",
    "cualquiera; no usa registry",
    "nada, salvo: TargetLocale solo en las 18 tablas de texto; conflicto con otra edicion de la misma entrada")
row("EditData/edits", "registry spec", known_ok_n, known_ok_b,
    "%d ids (%d B): %d records %d B + %d texto %d B; edicion por (fila,offset,tipo)" % (
        known_ok_n, known_ok_b, len(ok_rec), rec_ok_b, len(ok_txt), txt_ok_b),
    "records64 %d / %d B + textpool %d / %d B si se declaran specs por id" % (
        records64_unk["n"], records64_unk["bytes"], textpool_unk["n"], textpool_unk["bytes"]),
    "pares_01000000 %d/%d B; otro resto %d/%d B; g1s %d/%d B; g1m %d/%d B; g1t %d/%d B (solo offset absoluto ciego, warning mod.unknown_table)" % (
        pares_n, pares_b, resto_n, resto_b, g1s_n, g1s_b, g1m_n, g1m_b, g1t_n, g1t_b))
row("EditImage", "g1t.parse + codec", g1t_n, g1t_b,
    "70 entradas GT1G del contenedor (%d tex, 1245/1245 decodificables); ENCODABLE_BC %d tex (%.2f%%), crudas %d tex (%.2f%%) por rama raw" % (
        d["g1t"]["texturas"], bc_tex, pct(bc_tex, bc_tex + raw_tex), raw_tex, pct(raw_tex, bc_tex + raw_tex)),
    ".fdata del romfs (fuera del contenedor): %s" % "16.332 g1t / 16.660 tex medidas con pkp tex stat; 16.637 escribibles (99,86%), 23 BC6H no (0,14%)",
    "0 en contenedor de BC6H; 5.245 otro resto; 17 pares; 2.450 records64 sin textura")
row("EditMap", "lote_tables + spec", len(lote_ok), lote_b,
    "solo properties[] por (fila, offset, tipo) en las 4 tablas del lote %s (%d B)" % (lote, lote_b),
    "records64 %d / %d B como mapas si se declaran" % (records64_unk["n"], records64_unk["bytes"]),
    "areas/patch_mode de mapa: no hay geometria de mapa en el contenedor; rejilla STGDATnn vive en el save (0 B de contenedor)")
row("Include", "manifiesto JSON", 0, 0,
    "portador: 0 B propios; puede llevar cualquier parche de los demas mecanismos",
    "hasta el techo del mecanismo que incluya",
    "nada propio; herencia de When; rutas fuera del pack rechazadas")
row("When/tokens", "spec + celda", known_ok_n, known_ok_b,
    "tokens de celda sobre 31 ids (%d B) con spec; 1 campo verified (#1097 nameIndex), 31 inference" % known_ok_b,
    "+ records64 %d / %d B si se declaran specs; token_context declarado por el autor (no es contenido)" % (
        records64_unk["n"], records64_unk["bytes"]),
    "celdas de entradas sin spec no se pueden declarar (%d entradas / %d B)" % (UNK_N, UNK_B))
row("ConfigSchema", "config.json + text", len(ok_txt), txt_ok_b,
    "valores -> parches; demo solo escribe texto: 18 tablas de texto (%d B)" % txt_ok_b,
    "+ textpool %d / %d B si se declaran specs; o cualquier parche via token" % (
        textpool_unk["n"], textpool_unk["bytes"]),
    "no toca contenido por si mismo (0 B propios)")
row("i18n", "9 idiomas + 18 tablas", len(ok_txt), txt_ok_b,
    "18 tablas de texto en 9 idiomas verificados (%d B): nombre por bloque de 6 slots, descripcion por fila textpool" % txt_ok_b,
    "+ textpool %d / %d B si se declaran specs por id" % (textpool_unk["n"], textpool_unk["bytes"]),
    "tablas de texto sin spec (%d / %d B); resto de familias" % (UNK_N, UNK_B))
row("text_ops", "18 tablas de texto", len(ok_txt), txt_ok_b,
    "4 operaciones sobre slots de las 18 tablas (%d B)" % txt_ok_b,
    "+ textpool %d / %d B si se declaran specs" % (textpool_unk["n"], textpool_unk["bytes"]),
    "slots de las demas entradas (%d / %d B)" % (UNK_N, UNK_B))
row("MigrateIds", "save inventory", 0, 0,
    "0 B del contenedor; region inventory del save 3.0.0 (0x479AA2, 130 records x 5 B = 650 B)",
    "nada mas: solo tipo Items (sin recetas/eventos/correo)",
    "100% del contenedor: no opera sobre el contenedor")
row("aoc", "runtime aoc_dir", 0, 0,
    "0 B del contenedor; add-on aoc/<id>/romfs con STGDATnn propios del save",
    "cualquier fichero que se sirva por add-on (opaco para el kit)",
    "100% del contenedor: no toca LD_C0_R.BIN/LI_C0_R.IDX")
row("doctor/validate", "registry + md5", known_ok_n, known_ok_b,
    "31/32 specs cuadran y sus expect; #46 falla count; identidad del contenedor por md5 (2 ficheros)",
    "records64/textpool si se declaran specs",
    "%d entradas / %d B (%.2f%%) no tienen spec con la que comprobar nada" % (
        UNK_N, UNK_B, pct(UNK_B, TOTAL_B)))
row("mod_format/huella", "bases.py + manifiesto", C["entries"], TOTAL_B,
    "huella 3.0.0 (12987/412704/281570304 + md5 IDX/BIN) identifica el contenedor entero; empaqueta cualquier fichero",
    "nada semantico: el payload viaja opaco",
    "no interpreta contenido: 100% opaco")
row("Update", "when.Update + runtime", len(ok_txt), txt_ok_b,
    "celdas de texto con when+update en las 18 tablas (%d B); runtime.toml [source]" % txt_ok_b,
    "+ textpool %d / %d B si se declaran specs" % (textpool_unk["n"], textpool_unk["bytes"]),
    "requiere [new code] de Modtopia y runtime compilado (build/runtime/update_runtime.dll); sin el, el kit estatico no reevalua nada")

say()
say("VEREDICTO: 100%% solo como bytes opacos (Load/mod_format). Con lector y escritor verificados sobre el")
say("contenido: EditImage %d/%d B (%.2f%% del total; %.2f%% del corpus) + celdas de registry %d/%d B (%.2f%%)" % (
    g1t_n, g1t_b, pct(g1t_b, TOTAL_B), pct(g1t_b, UNK_B), known_ok_n, known_ok_b, pct(known_ok_b, TOTAL_B)))
say("  + g1s %d/%d B roundtrip %d/%d shaders verificado=%s + g1m %d/%d B roundtrip %d/%d verificado=%s" % (
    g1s_n, g1s_b, esc_g1s.get("roundtrip_identicos", 0), g1s_n, bool(g1s_ver_b),
    g1m_n, g1m_b, esc_g1m.get("roundtrip_identicos", 0), g1m_n, bool(g1m_ver_b)))
union_b = g1t_b + known_ok_b + g1s_ver_b + g1m_ver_b
say("  union disjunta (g1t + 13 records + 18 texto + g1s + g1m) = %d B = %.2f%% del total" % (
    union_b, pct(union_b, TOTAL_B)))
say("  resto sin lector de escritura: pares %d B + otro resto %d B + records64 %d B + textpool %d B + g1s %d B + g1m %d B + spec que no cuadra %d B" % (
    pares_b, resto_b, records64_unk["bytes"], textpool_unk["bytes"],
    g1s_b - g1s_ver_b, g1m_b - g1m_ver_b, known_fail_b))
no_edit = (pares_b + resto_b + records64_unk["bytes"] + textpool_unk["bytes"]
           + (g1s_b - g1s_ver_b) + (g1m_b - g1m_ver_b) + known_fail_b)
say("  -> sin escritura %d B / %d B = %.2f%%" % (no_edit, TOTAL_B, pct(no_edit, TOTAL_B)))

with open(os.path.join(OUT, "mecanismos.json"), "w", encoding="utf-8") as fh:
    json.dump({"denominadores": {"total_bytes": TOTAL_B, "total_nonempty": TOTAL_N,
                                 "corpus_bytes": UNK_B, "corpus_n": UNK_N},
               "filas": rows}, fh, ensure_ascii=False, indent=1)
with open(os.path.join(OUT, "mecanismos-out.txt"), "w", encoding="utf-8") as fh:
    fh.write("\n".join(L) + "\n")
