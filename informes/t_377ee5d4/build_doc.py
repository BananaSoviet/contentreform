#!/usr/bin/env python3
# Construye docs/CENSO-3.0.0.md a partir de los JSON/CSV y salidas literales del workspace.
import csv, json, os, re

D = os.path.dirname(os.path.abspath(__file__))
DATE = "2026-12-19"
ROMFS_LOCAL = r"C:\games\switch2\Recompia-0.25.5\nup_dump\base\romfs"
ROMFS_POSIX = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"

def S(order):
    return "[P: %s, %s]" % (order, DATE)

def nfmt(v):
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, int):
        return f"{v:,}".replace(",", ".")
    return str(v)

def pct(part, total):
    return ("%.2f" % (100.0 * part / total)).replace(".", ",") + " %"

def esc(v):
    return str(v).replace("|", "\\|")

def table(headers, rows, stamp=True):
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for r in rows:
        if len(r) != len(headers):
            raise ValueError("fila con %d celdas para %d cabeceras: %r" % (len(r), len(headers), r[:3]))
        lines.append("| " + " | ".join(esc(x) for x in r) + " |")
    return "\n".join(lines)

def sanitize(txt):
    txt = txt.replace(ROMFS_LOCAL, "<romfs>")
    txt = txt.replace(ROMFS_LOCAL.replace("\\", "\\\\"), "<romfs>")
    txt = txt.replace(ROMFS_POSIX, "<romfs>")
    txt = txt.replace(ROMFS_POSIX.replace("/", "\\"), "<romfs>")
    return txt

def lit_file(name, max_lines=None):
    txt = sanitize(open(os.path.join(D, name), encoding="utf-8", errors="replace").read().rstrip("\n"))
    if max_lines is not None:
        lines = txt.splitlines()
        txt = "\n".join(lines[:max_lines])
    return "```\n" + txt + "\n```"

def lit_lines(name, first=None, last=None, grep=None):
    lines = sanitize(open(os.path.join(D, name), encoding="utf-8", errors="replace").read()).splitlines()
    if grep is not None:
        lines = [l for l in lines if grep in l]
    else:
        lines = lines[(first - 1) if first else 0:last]
    return "```\n" + "\n".join(lines) + "\n```"

# carga de datos
container = json.load(open(os.path.join(D, "container-summary.json"), encoding="utf-8"))
fdata = json.load(open(os.path.join(D, "fdata-summary.json"), encoding="utf-8"))
g1t = json.load(open(os.path.join(D, "g1t-summary.json"), encoding="utf-8"))
cg1t = json.load(open(os.path.join(D, "container-g1t-summary.json"), encoding="utf-8"))
text = json.load(open(os.path.join(D, "text2-summary.json"), encoding="utf-8"))
misc = json.load(open(os.path.join(D, "misc-summary.json"), encoding="utf-8"))
rows = list(csv.DictReader(open(os.path.join(D, "indice-completo-tablas-3.0.0.csv"), encoding="utf-8")))
for r in rows:
    for k in ("id", "bytes", "packed_size", "flag"):
        r[k] = int(r[k])
frows = list(csv.DictReader(open(os.path.join(D, "fdata-entradas-3.0.0.csv"), encoding="utf-8")))
for r in frows:
    for k in ("indice", "tamano", "comprimido", "sin_comprimir", "flags", "type_ktid"):
        r[k] = int(r[k], 0) if k == "type_ktid" else int(r[k])
known = [r for r in rows if r["registry"] == "si"]
unk = [r for r in rows if r["registry"] != "si"]
unk_ne = [r for r in rows if r["registry"] != "si" and r["bytes"] > 0]
tot_raw = sum(r["bytes"] for r in rows)
tot_pack = sum(r["packed_size"] for r in rows)
known_raw = sum(r["bytes"] for r in known)
known_pack = sum(r["packed_size"] for r in known)
unk_raw = sum(r["bytes"] for r in unk)
unk_pack = sum(r["packed_size"] for r in unk)

# grupos de magic de no identificadas por primeros 4 bytes
from collections import Counter, defaultdict
gm = Counter(); gb = Counter()
for r in unk_ne:
    m = r["magic"]
    if m.startswith("hex:"):
        k = "hex:" + m[4:12]
    elif m.startswith("'") and len(m) >= 6:
        k = m[1:5]
    else:
        k = m
    gm[k] += 1; gb[k] += r["bytes"]

# dimensiones y formatos combinados
dim_f = {k: int(v) for k, v in g1t["dimensions"].items()}
dim_c = {k: int(v) for k, v in cg1t["dimensiones"].items()}
dims = sorted(set(dim_f) | set(dim_c), key=lambda k: -(dim_f.get(k, 0) + dim_c.get(k, 0)))
fmt_f = {f["code"]: f for f in g1t["formats"]}
fmt_c = {f["code"]: f for f in cg1t["formatos"]}
all_codes = sorted(set(fmt_f) | set(fmt_c), key=lambda c: -(fmt_f.get(c, {}).get("texturas", 0) + fmt_c.get(c, {}).get("texturas", 0)))
tex_total_f = g1t["textures"]; tex_total_c = cg1t["texturas"]; tex_total = tex_total_f + tex_total_c
enc_f = g1t["writable_encodable"]; enc_c = cg1t["writable_encodable"]
wbc_f = g1t["writable_bc"]; wbc_c = cg1t["writable_bc"]
g1t_entries_total = g1t["g1t_entries"] + cg1t["entradas"]

# texto
fam = text["familias"]
def agg(f):
    a = fam[f]
    allslots_nul = a["bytes_nonempty_with_nul"] + (a["slots"] - a["nonempty"])
    return dict(a, allslots_nul=allslots_nul)
fd = agg("desc"); fn = agg("names")

# marcadores de idioma observados
def marca_ids(fam_name, token):
    return [r["id"] for r in text[fam_name] if r["scripts"].get(token, 0) > 0]
es_desc = marca_ids("desc", "es_marca"); es_names = marca_ids("names", "es_marca")
fr_desc = marca_ids("desc", "fr_marca"); fr_names = marca_ids("names", "fr_marca")
de_desc = marca_ids("desc", "de_marca"); de_names = marca_ids("names", "de_marca")

out = []
A = out.append

A("# Censo de la base 3.0.0 — contenedor KTGL, 31 `.fdata`, formatos `.g1t` y textos")
A("")
A("**Fecha de la medición:** 19-dic-2026 %s  " % S("date"))
A("**Tarjeta:** `t_377ee5d4` (perfil `worker`)  ")
A("**Kit:** `contentreform-kit`, rama `master`, HEAD `ae968ef134e032ae1ef0ecc53443b0119aea2764`; el árbol tenía `M ESTADO.md` y `M docs/PRUEBAS-DE-EDU.md` antes de empezar y no se tocaron.  ")
A("**Dump, solo lectura:** `<romfs>` (romfs del dump de la base 3.0.0; ruta local y salidas en `informes/t_377ee5d4/LEEME.md`). No se escribió nada en el dump.  ")
A("**Ficheros del contenedor:** `LD_C0_R.BIN` 281.570.304 B md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` 412.704 B md5 `4b20a3165d10e7eb672d527754a5e328` %s  " % S("pkp info"))
A("**Referencia histórica:** `pokopia-tools/docs/CENSO-ENCHUFES.md` (censo de 2.0.1a, 22-nov-2026). Este documento lo sustituye como referencia del kit para 3.0.0 y cita aquel como histórico.  ")
A("**Sellos:** cada tabla lleva su orden en la columna `Sello` y cada cifra del texto lleva `[P: <orden>, fecha]`; las órdenes y las salidas literales completas están en `informes/t_377ee5d4/`.  ")
A("**Sin assets:** este censo solo contiene cifras, hashes, offsets y magics de 4–8 bytes; no se copia texto del juego. Las salidas literales se muestran con la ruta local del dump sustituida por `<romfs>`.  ")
A("")
A("## 0. Método, definiciones y cifras zanjadas (vigentes del §0 histórico)")
A("")
A("La medición es de solo lectura: se lee el índice `LI_C0_R.IDX` con `pokopia.container.ktgl`, se descomprimen las entradas en memoria y se descartan; no se escribe en el dump ni se modifica el kit. Los scripts propios están en `informes/t_377ee5d4/` y las salidas literales completas se conservan allí.")
A("")
A("Órdenes (el valor de `PKP_ROMFS` es el romfs del dump; aquí va como `<romfs>`):")
A("```")
A("export PKP_ROMFS=<romfs>")
A("cd contentreform-kit")
A("python pkp.py info")
A("python pkp.py fdata stat <romfs>")
A("python pkp.py tex stat <romfs>")
A("python informes/t_377ee5d4/probe_container.py")
A("python informes/t_377ee5d4/probe_fdata.py")
A("python informes/t_377ee5d4/probe_g1t.py")
A("python informes/t_377ee5d4/probe_text2.py")
A("python informes/t_377ee5d4/probe_misc.py")
A("python informes/t_377ee5d4/probe_container_g1t.py")
A("```")
A("")
A("Definiciones usadas en todo el documento:")
A("")
A("- **Vacía**: se dan las dos definiciones, porque no coinciden: `raw_size=0` (payload lógico vacío) y `packed_size=0` (sin bytes en el contenedor). `pkp.py info` imprime la de `packed_size=0` %s." % S("pkp info"))
A("- **`raw_size` / `packed_size`**: bytes del payload sin comprimir / bytes ocupados por la entrada en el `BIN` comprimido; `BIN` incluye la alineación de bloques; `IDX` es el índice de 32 B por entrada.")
A("- **Bytes de texto** de las tablas: `sin NUL` = suma de `len(s)` de las cadenas no vacías; `con NUL` = suma de `len(s)+1` de todos los slots (incluidos los vacíos). Para nombres, `con NUL` coincide exactamente con el pool; para descripciones el pool tiene 45 B de cola tras el último NUL.")
A("- **Entrada `.fdata` sin comprimir**: `compressed_size == uncompressed_size` (columna `es_comprimido=0` del CSV). En el CSV `tamano` es `entry_size` (cabecera 0x30 + metadata + `comprimido`), `comprimido` es `compressed_size` y `sin_comprimir` es `uncompressed_size`; `bytes_comprimidos` del resumen suma `compressed_size` y no incluye cabeceras ni alineación (por eso 5.307.279.582 B frente a 5.314.164.133 B de ficheros).")
A("- **Formatos `.g1t` escribibles**: se dan dos medidas: `textures.encodable(code)` (lo que enseña `pkp tex stat` como «escribible») y pertenencia a `textures.ENCODABLE_BC` (solo los BC que re-codifica `etcpak`); los formatos crudos se escriben por otras ramas de `textures.encode_rgba` y BC6H (`0x65`) por `textures_bc6h` (módulo opcional).")
A("- **Marcas**: `MEDIDO` es lo que se ha leído con orden y salida literal; `NEGATIVA ACOTADA` es un recuento 0 comprobado; `SIN MEDIR` no se usa en este documento. Las filas `SIN MEDIR` de runtime/banco del censo histórico quedan excluidas por la tarjeta.")
A("")
A("Cifras zanjadas en 3.0.0 (las comparables del §0; las de 2.0.1a viven en el histórico):")
A("")
zrows = [
    ["Entradas del índice KTGL", "12.897 = 4.430 flag 0 + 8.467 flag 1", "`pkp.py info`; `probe_container.py`", S("pkp info/container")],
    ["Vacías por `raw_size=0`", "2.390", "`probe_container.py`", S("probe_container.py")],
    ["Vacías por `packed_size=0`", "2.389 (la cifra que imprime `pkp info` como «vacias»)", "`pkp.py info`; `probe_container.py`", S("pkp info")],
    ["Vacías por ambas definiciones", "2.389; `raw_size=0` y `packed_size>0`: 1 entrada (#12188: packed 128 B, flag 1); `packed_size=0` con `raw_size>0`: 0", "`probe_container.py`", S("probe_container.py")],
    ["Payload del contenedor", "`raw_size` 602.619.398 B; `packed_size` 280.756.204 B; `BIN` 281.570.304 B; `IDX` 412.704 B; 9.351 bloques comprimidos + 20 crudos; 0 errores", "`pkp.py info`; `probe_container.py`", S("pkp info/container")],
    ["Tablas de texto con esquema de pool 8 B (todo el contenedor)", "2.693 tablas; 694.912 registros; 298.668 cadenas no vacías; 36.131.019 B sin NUL / 36.825.931 B con NUL", "`probe_misc.py`", S("probe_misc.py")],
    ["Inventario `.fdata`", "31 ficheros; 85.189 entradas; 5.314.164.133 B de ficheros; 17.278.584.661 B sin comprimir; 5.307.279.582 B comprimidos; 25 tipos; 143 entradas sin comprimir", "`pkp.py fdata stat`; `probe_fdata.py`", S("pkp fdata stat")],
    ["Blobs del contenedor ≥604 B", "6.836 entradas; 602.161.266 B (de 602.619.398 B de `raw_size` total)", "`probe_misc.py`", S("probe_misc.py")],
]
A(table(["Magnitud", "Valor medido en 3.0.0", "Orden", "Sello"], zrows))
A("")
A("Filas del §0 histórico que **no** se reproducen aquí: las que dependen de la semántica de tablas cuyo id o geometría cambió en 3.0.0 (colocación, caja comunal, discos), las del save congelado de 2.0.1a y las de inventario de piezas/verdad de especialidades sobre el corpus antiguo; quedan como histórico 2.0.1a en `CENSO-ENCHUFES.md`. Las filas `SIN MEDIR` de runtime/banco quedan excluidas por instrucción de la tarjeta. No se inventa su equivalente 3.0.0: haría falta una tarjeta de interpretación de esas tablas.")
A("")
A("## 1. Contenedor KTGL (12.897 entradas)")
A("")
A("Salida literal de `pkp.py info` (cabecera y resumen):")
A("")
A("```\n" + "\n".join(sanitize(open(os.path.join(D, "pkp-info-out.txt"), encoding="utf-8").read()).splitlines()[:8]) + "\n```")
A("")
A("Salida literal del resumen de `probe_container.py` (el volcado íntegro de las 12.869 no identificadas está en `informes/t_377ee5d4/container-out.txt` y en `no-identificadas-3.0.0.txt`):")
A("")
_cont = sanitize(open(os.path.join(D, "container-out.txt"), encoding="utf-8").read()).splitlines()
_i1 = next(i for i, l in enumerate(_cont) if l.startswith("== summary =="))
_i2 = next(i for i, l in enumerate(_cont) if l.startswith("unknown_magic_top"))
A("```\n" + "\n".join(_cont[:2] + _cont[_i1:_i2]) + "\n```")
A("")
A("```\n" + "\n".join([l for l in _cont if l.startswith("unpack errors") or l.startswith("stats")][:2]) + "\n```")
A("")
summ = container["summary"]
A("Resumen medido %s:" % S("probe_container.py"))
A("")
srows = [
    ["Entradas", nfmt(summ["entries"]), "`pkp.py info` / `probe_container.py`", S("pkp info")],
    ["Flags", "flag 0: %s; flag 1: %s" % (nfmt(container["empty"]["flags"]["0"]), nfmt(container["empty"]["flags"]["1"])), "`probe_container.py`", S("probe_container.py")],
    ["Vacías `raw_size=0`", nfmt(container["empty"]["raw_size_0"]), "`probe_container.py`", S("probe_container.py")],
    ["Vacías `packed_size=0`", nfmt(container["empty"]["packed_size_0"]), "`pkp.py info` / `probe_container.py`", S("pkp info")],
    ["Vacías ambas", nfmt(container["empty"]["both_0"]), "`probe_container.py`", S("probe_container.py")],
    ["`raw_size=0` y `packed_size>0`", "%s (id #12188: packed 128 B, flag 1)" % ", ".join("%s"%x for x in container["empty"]["raw0_packed_pos"]), "`probe_container.py`", S("probe_container.py")],
    ["`packed_size=0` y `raw_size>0`", nfmt(container["empty"]["packed0_raw_pos"]), "`probe_container.py`", S("probe_container.py")],
    ["Total `raw_size`", nfmt(container["empty"]["total_raw"]) + " B", "`probe_container.py`", S("probe_container.py")],
    ["Total `packed_size`", nfmt(container["empty"]["total_packed"]) + " B", "`probe_container.py`", S("probe_container.py")],
    ["`LD_C0_R.BIN` / `LI_C0_R.IDX`", "%s B / %s B" % (nfmt(container["empty"]["bin_size"]), nfmt(container["empty"]["idx_size"])), "`pkp.py info`", S("pkp info")],
    ["Bloques y errores de descompresión", "comprimidos %s (tamaños %s), crudos %s, errores %d" % (nfmt(container["stats"]["blocks_comp"]), container["stats"]["block_sizes"], nfmt(container["stats"]["blocks_raw"]), len(container["errors"])), "`probe_container.py`", S("probe_container.py")],
]
A(table(["Campo", "Valor", "Orden", "Sello"], srows))
A("")
A("### 1.1 Tablas identificadas por `registry.known('3.0.0')`")
A("")
A("Hay 28 especificaciones: 10 de registros (`inference`) y 18 de texto (`verified`: 9 de nombres y 9 de descripciones). **28/28 ids existen**; 27/28 pasan `check_header` estricto y #46 falla por el u32 de +0 (255 frente a 256 declarado; su payload mide 1.088 B = 64+256×4). Además, la geometría que `registry` declara para **las 9 descripciones es incorrecta** (ver §4): la medición da stride 8 y pool en 32.064 B, no stride 32 y pool en 128.064 B. %s" % S("probe_container.py"))
A("")
krows = []
for kc in summ["known_checks"]:
    idx, kind, conf, check, psize, target, count, stride, ver = kc
    rr = next(r for r in rows if r["id"] == idx)
    if 4905 <= idx <= 4913:
        geom = "medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064)"
    else:
        geom = rr["geometria"]
    krows.append([str(idx), kind, conf, geom, nfmt(rr["bytes"]), ("%s / %s" % (nfmt(count), nfmt(ver) if ver is not None else "?")), check, S("probe_container.py")])
A(table(["id", "kind", "confianza", "geometría/rango", "bytes raw", "count/version +0/+4", "check_header", "Sello"], krows))
A("")
A("### 1.2 Entradas no identificadas por el registro")
A("")
A("`registry` solo conoce 28 tablas; las demás (12.869 entradas) no tienen spec en el kit. %s" % S("probe_container.py"))
A("")
urows = [
    ["Entradas sin spec", "%s de %s (%s de las entradas)" % (nfmt(len(unk)), nfmt(len(rows)), pct(len(unk), len(rows))), S("probe_container.py")],
    ["— no vacías", "%s entradas; %s B raw; %s B packed (%s de los bytes raw del contenedor)" % (nfmt(len(unk_ne)), nfmt(unk_raw), nfmt(unk_pack), pct(unk_raw, tot_raw)), S("probe_container.py")],
    ["— vacías", "%s entradas" % nfmt(len(unk) - len(unk_ne)), S("probe_container.py")],
    ["— identificadas (28 ids)", "%s entradas; %s B raw; %s B packed (%s de los bytes raw)" % (nfmt(len(known)), nfmt(known_raw), nfmt(known_pack), pct(known_raw, tot_raw)), S("probe_container.py")],
]
A(table(["Bloque", "Valor 3.0.0", "Sello"], [[a, b, c] for a, b, c in urows]))
A("")
A("Top 20 de las no identificadas por bytes `raw_size` (lista completa con las 12.869 en `informes/t_377ee5d4/no-identificadas-3.0.0.txt`; top 100 en `no-identificadas-top-bytes-3.0.0.txt`):")
A("")
trows = [[str(r["id"]), nfmt(r["bytes"]), nfmt(r["packed_size"]), str(r["flag"]), r["magic"], S("probe_container.py")] for r in sorted(unk, key=lambda r: -r["bytes"])[:20]]
A(table(["id", "bytes raw", "bytes packed", "flag", "primeros bytes / magic", "Sello"], trows))
A("")
A("Grupos de primeras 4 bytes (magics imprimibles o prefijo hex) por bytes entre las no identificadas no vacías; top 15 %s:" % S("probe_container.py"))
A("")
mgrows = []
for k, b in gb.most_common(15):
    mgrows.append([k, nfmt(gm[k]), nfmt(b), pct(b, unk_raw), S("probe_container.py")])
A(table(["prefijo/magic", "entradas", "bytes raw", "% de bytes no identificados", "Sello"], mgrows))
A("")
A("Nota medida: las 70 entradas no identificadas con magic `GT1G` (314.713.120 B) parsean **70/70** con `pokopia.g1t.parse` (0 fallos) y dan **1.245 texturas** %s; no están declaradas en `registry`, pero su formato `.g1t` sí se lee. Se cuentan aparte en §3 (columna «contenedor GT1G»)." % S("probe_unknown_g1t.py"))
A("")
A("## 2. Los 31 `.fdata`")
A("")
A("Salida literal de `pkp.py fdata stat` (romfs sustituido por `<romfs>`):")
A("")
A(lit_file("fdata-stat-out.txt"))
A("")
A("Salida literal del resumen de `probe_fdata.py` (`fdata-out.txt` completo en `informes/t_377ee5d4/`):")
A("")
A(lit_lines("fdata-out.txt", first=1, last=14))
A("")
A("Cabecera de los 31 ficheros: todos `PDRK0000`, `header_size=16`, u32 de +12 = 0 (una sola forma de cabecera: `cabeceras_distintas = [(\"b'PDRK0000'\", 16, 0)]`). Los 85.189 flags son `4194304` (0x400000). Entradas por `entry_type`: 0: 40.532; 1: 4.894; 4: 1.684; 8: 34.446; 20: 3.633 %s." % S("probe_fdata.py"))
A("")
A("### 2.1 Por fichero")
A("")
frs = []
for f in fdata["files"]:
    ts = ", ".join("%s:%d" % (k, v) for k, v in sorted(f["tipos"].items(), key=lambda kv: (-kv[1], kv[0])))
    frs.append([f["fichero"], nfmt(f["entradas"]), nfmt(f["bytes_fichero"]), nfmt(f["bytes_sin_comprimir"]), nfmt(f["comprimidas"]), nfmt(f["sin_comprimir"]), ts, S("probe_fdata.py")])
A(table(["fichero", "entradas", "bytes fichero", "bytes sin comprimir", "comprimidas", "sin comprimir", "tipos (entradas)", "Sello"], frs))
A("")
A("Totales por fichero: 31 ficheros, 85.189 entradas, 5.314.164.133 B de fichero, 17.278.584.661 B sin comprimir, 5.307.279.582 B comprimidos %s." % S("probe_fdata.py"))
A("")
A("### 2.2 Por tipo")
A("")
trs = []
for t in fdata["types"]:
    trs.append([t["nombre"], t["type_ktid"], nfmt(t["entradas"]), nfmt(t["bytes_sin_comprimir"]), nfmt(t["comprimidas"]), nfmt(t["sin_comprimir"]), nfmt(t["bytes_comprimidos"]), nfmt(t["ficheros"]), S("probe_fdata.py")])
A(table(["tipo", "type_ktid", "entradas", "bytes sin comprimir", "comprimidas", "sin comprimir", "bytes comprimidos", "ficheros", "Sello"], trs))
A("")
A("Tipos nuevos respecto a 2.0.1a: **ninguno** (`nuevos_respecto_2.0.1a = []`, `faltan_vs_2.0.1a = []`); los 25 nombres presentes son %s %s." % (", ".join(fdata["summary"]["nombres"]), S("probe_fdata.py")))
A("")
A("Entradas sin comprimir (143): ktid 40, grp 68, mtl 28, oid 7; el resto de tipos con 0. Están marcadas en `fdata-entradas-3.0.0.csv` con `es_comprimido=0` y `comprimido == sin_comprimir` %s." % S("probe_fdata.py"))
A("")
A("### 2.3 Los cinco tipos pedidos: qué `.fdata` los contienen")
A("")
five = ["g1m", "g1t", "mtl", "ktid", "texinfo"]
by_name = {t["nombre"]: t for t in fdata["types"]}
frs5 = []
for nm in five:
    t = by_name[nm]
    frs5.append([nm, t["type_ktid"], nfmt(t["entradas"]), nfmt(t["bytes_sin_comprimir"]), nfmt(t["comprimidas"]), nfmt(t["sin_comprimir"]), nfmt(t["ficheros"]), ", ".join(t["lista_ficheros"]), S("probe_fdata.py")])
A(table(["tipo", "type_ktid", "entradas", "bytes sin comprimir", "comprimidas", "sin comprimir", "nº ficheros", "ficheros", "Sello"], frs5))
A("")
A("Los 31 ficheros y sus tipos están en el CSV de entradas `informes/t_377ee5d4/fdata-entradas-3.0.0.csv` (85.189 filas: fichero, índice, hash, type_ktid, tipo, offset, tamaño, comprimido, sin_comprimir, flags, es_comprimido).")
A("")
A("## 3. Formatos `.g1t` del dump entero")
A("")
A("Salida literal de `pkp.py tex stat` (romfs sustituido):")
A("")
A(lit_file("tex-stat-out.txt"))
A("")
A("`pkp.py tex stat` recorre los 31 `.fdata`: **16.332 entradas g1t, 16.660 texturas, 0 ilegibles**; versiones `0600:15595, 0500:10, 1600:725, 2600:2`; plataformas `0x18:16332` %s." % S("tex stat"))
A("")
A("Además, en el contenedor KTGL hay **70 entradas GT1G** no declaradas en `registry` que parsean con el mismo `g1t.py` (70/70, 1.245 texturas; ver §1.2) y que `pkp tex stat` no ve porque no están en `.fdata`. Para dar el dump entero se miden las dos fuentes por separado y se suman: `.fdata`: 16.332 entradas / 16.660 texturas; contenedor: 70 entradas / 1.245 texturas; **total dump: 16.402 entradas / 17.905 texturas** %s." % S("probe_container_g1t.py"))
A("")
A("### 3.1 Formatos")
A("")
fmtrs = []
for code in all_codes:
    f = fmt_f.get(code, {}); c = fmt_c.get(code, {})
    nf = int(f.get("texturas", 0)); nc = int(c.get("texturas", 0)); nt = nf + nc
    nombre = f.get("nombre") or c.get("nombre")
    dec = f.get("decodable", c.get("writable_encodable", True))
    enc = (f.get("writable_encodable") if code in fmt_f else c.get("writable_encodable"))
    bc = (f.get("writable_bc") if code in fmt_f else c.get("writable_bc"))
    fmtrs.append([code, nombre, nfmt(nf), nfmt(nc), nfmt(nt), pct(nt, tex_total), "sí" if dec else "no", "sí" if enc else "no", "sí" if bc else "no", S("probe_g1t.py/tex stat")])
A(table(["code", "nombre", "`.fdata`", "contenedor GT1G", "total dump", "% del dump", "decodificable", "encodable()", "ENCODABLE_BC", "Sello"], fmtrs))
A("")
A("Cálculo de escribibilidad (con los formatos de cada fuente): %s" % S("tex stat/probe_g1t.py"))
A("")
wrows = [
    ["`.fdata` (31 ficheros)", nfmt(tex_total_f), nfmt(enc_f) + " (" + pct(enc_f, tex_total_f) + ")", nfmt(wbc_f) + " (" + pct(wbc_f, tex_total_f) + ")", nfmt(tex_total_f - enc_f) + " BC6H 0x65 (" + pct(tex_total_f - enc_f, tex_total_f) + ")", S("tex stat/probe_g1t.py")],
    ["contenedor GT1G (70 entradas)", nfmt(tex_total_c), nfmt(enc_c) + " (" + pct(enc_c, tex_total_c) + ")", nfmt(wbc_c) + " (" + pct(wbc_c, tex_total_c) + ")", "0 no escribibles; 426 fuera de ENCODABLE_BC pero escribibles por ramas crudas (0x0b 283, 0x0d 123, 0x0a 20)", S("probe_container_g1t.py")],
    ["total dump", nfmt(tex_total), nfmt(enc_f + enc_c) + " (" + pct(enc_f + enc_c, tex_total) + ")", nfmt(wbc_f + wbc_c) + " (" + pct(wbc_f + wbc_c, tex_total) + ")", nfmt(tex_total - enc_f - enc_c) + " BC6H 0x65 (" + pct(tex_total - enc_f - enc_c, tex_total) + ")", S("probe_g1t.py/probe_container_g1t.py")],
]
A(table(["fuente", "texturas", "encodable() = sí", "ENCODABLE_BC = sí", "no escribibles por `encodable()`", "Sello"], wrows))
A("")
A("`textures.ENCODABLE_BC` en este kit es %s. En el dump aparecen 8 de esos códigos (0x10, 0x12, 0x60, 0x62, 0x63, 0x64, 0x66 y 0x5f solo en el contenedor); 0x59 y 0x5b no aparecen. `encodable()` da sí a todos los códigos del dump salvo 0x65 (BC6H): %.2f %% escribible en `.fdata` y %s en el total. La diferencia con `ENCODABLE_BC` son los formatos crudos (`0x01`, `0x0a`, `0x0b`, `0x0c`, `0x0d`: 512 texturas en `.fdata`), que no pasan por `etcpak` pero sí por las ramas crudas de `textures.encode_rgba`." % (g1t["ENCODABLE_BC"], 100.0 * enc_f / tex_total_f, pct(enc_f + enc_c, tex_total)))
A("")
A("### 3.2 Dimensiones")
A("")
drows = []
for d in dims:
    nf = dim_f.get(d, 0); nc = dim_c.get(d, 0); nt = nf + nc
    drows.append([d, nfmt(nf), nfmt(nc), nfmt(nt), pct(nt, tex_total), S("probe_g1t.py/probe_container_g1t.py")])
A(table(["dimensión", "`.fdata`", "contenedor GT1G", "total dump", "% del dump", "Sello"], drows))
A("")
A("Resumen de dimensiones dominantes: 256×256 6.214 (`.fdata`; %s de 16.660), 1024×1024 3.854, 512×512 3.253, 1024×512 817, 512×256 795, 64×64 428, 128×128 393, 1×1 348 %s. Las dimensiones del contenedor son sobre todo 1024×512 (670), 1×1 (426) y 512×256 (100) %s." % (pct(6214, tex_total_f), S("probe_g1t.py"), S("probe_container_g1t.py")))
A("")
A("## 4. Tablas de texto de 3.0.0")
A("")
A("Familias de `bases.py` 3.0.0: `text_desc_start=4905` (ids 4905–4913) y `text_names_start=4914` (ids 4914–4922), 9 idiomas cada una (%s); `count=4000`, `version=2`; el `bases.py` declara `text_pool_desc=128064` y `text_pool_names=128070` %s." % (text["base"], S("probe_text2.py")))
A("")
A("Salida literal de `probe_text2.py` (45 líneas; `text2-out.txt` en `informes/t_377ee5d4/`):")
A("")
A(lit_file("text2-out.txt"))
A("")
A("### 4.1 Resumen por familia (geometría medida)")
A("")
def famrow(name, title, stamp):
    a = fd if name == "desc" else fn
    return [title, "%d–%d" % (a["start"], a["ids"][-1]), nfmt(a["tables"]), nfmt(a["records"]), nfmt(a["slots"]), nfmt(a["nonempty"]), nfmt(a["bytes_nonempty_no_nul"]), nfmt(a["bytes_nonempty_with_nul"]), nfmt(a["allslots_nul"]) + ((" (+%d B de cola = pool %s)" % (a["pool_bytes"] - a["allslots_nul"], nfmt(a["pool_bytes"]))) if name == "names" else (" + %d B de cola = %s B de pool" % (a["pool_bytes"] - a["allslots_nul"], nfmt(a["pool_bytes"])))), nfmt(a["pool_starts"][0]), S(stamp)]
frows_sum = [famrow("desc", "descripciones", "probe_text2.py"), famrow("names", "nombres", "probe_text2.py")]
A(table(["familia", "ids", "tablas", "registros (count cab.)", "slots", "no vacías", "bytes sin NUL (no vacías)", "bytes con NUL (no vacías)", "bytes con NUL (todos los slots) y pool", "pool start", "Sello"], frows_sum))
A("")
A("Nota de definición: en **descripciones** `slots=36.000` = una cadena por registro de 4.000; `bytes con NUL (todos los slots)` = 1.483.259 B y el pool tiene 1.483.304 B (45 B de cola medidos). En **nombres** hay 6 slots por registro de 4.000 (24.000 huecos) repartidos en 215.979 slots reales (el pool truncado/sin relleno de algunos idiomas explica la diferencia); `bytes con NUL (todos los slots)` = 1.905.986 B = pool exactamente %s." % S("probe_text2.py"))
A("")
A("### 4.2 Por tabla")
A("")
trows2 = []
for r in text["desc"]:
    trows2.append(["desc", str(r["id"]), r["idioma"], nfmt(r["payload_bytes"]), nfmt(r["count_hdr"]), str(r["version_hdr"]), str(r["stride_medido"]), nfmt(r["pool_start_medido"]), nfmt(r["pool_bytes"]), nfmt(r["slots"]), nfmt(r["nonempty"]), nfmt(r["bytes_nonempty_no_nul"]), nfmt(r["bytes_nonempty_with_nul"]), S("probe_text2.py")])
for r in text["names"]:
    trows2.append(["names", str(r["id"]), r["idioma"], nfmt(r["payload_bytes"]), nfmt(r["count_hdr"]), str(r["version_hdr"]), str(r["stride_medido"]), nfmt(r["pool_start_medido"]), nfmt(r["pool_bytes"]), nfmt(r["slots"]), nfmt(r["nonempty"]), nfmt(r["bytes_nonempty_no_nul"]), nfmt(r["bytes_nonempty_with_nul"]), S("probe_text2.py")])
A(table(["familia", "id", "idioma", "payload B", "count cab.", "version", "stride medido", "pool start", "pool B", "slots", "no vacías", "bytes sin NUL", "bytes con NUL (no vacías)", "Sello"], trows2))
A("")
A("### 4.3 Verificación de los ids de idioma (no se da por supuesto)")
A("")
A("- Las listas de ids son exactamente 4905–4913 y 4914–4922 (9 + 9, contiguos) y `registry.get(id, '3.0.0')` devuelve `language` `jp, en, fr, it, de, es, zh-TW, kr, zh-CN` en ese orden para ambas familias: índice 5 = `es` ⇒ desc `#4910` y nombres `#4919` %s." % S("probe_text2.py/registry"))
A("- Medido sobre el contenido (marcas Unicode de cada idioma, no el nombre): solo `#4910` (desc) y `#4919` (nombres) tienen `es_marca` (`¿¡ñ`): %s marcas en desc y %s en nombres. Solo `#4907`/`#4916` tienen `fr_marca` (%s/%s); `de_marca` se concentra en `#4909`/`#4918` (%s/%s) con 1 marca suelta en `#4907` y `#4910`; las tablas jp tienen hiragana+katakana; kr tiene hangul; zh-TW/zh-CN tienen CJK %s." % (text["desc"][5]["scripts"].get("es_marca", 0), text["names"][5]["scripts"].get("es_marca", 0), text["desc"][2]["scripts"].get("fr_marca", 0), text["names"][2]["scripts"].get("fr_marca", 0), text["desc"][4]["scripts"].get("de_marca", 0), text["names"][4]["scripts"].get("de_marca", 0), S("probe_text2.py")))
A("- Los ids son los de 2.0.1a desplazados +269 (4636→4905 y 4645→4914), como documenta el censo histórico. Listas medidas de ids con `es_marca`, `fr_marca` y `de_marca` (>0): es %s, fr %s, de %s %s." % (es_desc + es_names, fr_desc + fr_names, de_desc + de_names, S("probe_text2.py")))
A("")
A("### 4.4 Aviso de kit: la geometría de las 9 descripciones no es la declarada")
A("")
A("`registry` (y `pkp.py info`) declaran para `#4905`–`#4913` 4.000 registros de 32 B y pool en 64+4.000×32 = 128.064. La medición da **stride 8 B y pool en 32.064 = 64+4.000×8**: con esa geometría cuadran 4.000/4.000 slots contiguos y 4.000/4.000 terminados en NUL en cada una de las 9 tablas, y el pool resultante es exactamente el payload menos 32.064 (p. ej. #4905: 282.728−32.064=250.664; #4910: 193.248−32.064=161.184). Con la geometría declarada el parseo da otra cosa y basura (p. ej. `text-out.txt` daba #4905 «slots=2781, nonempty=1097, non_utf8=1»), por eso esas cifras se descartan y no se usan %s." % S("probe_text2.py"))
A("")
A("Evidencia literal del parseo con la geometría declarada (extracto de `text-out.txt`, solo para mostrar el error; no se usa):")
A("")
A("```\n" + "\n".join([l for l in open(os.path.join(D, "text-out.txt"), encoding="utf-8").read().splitlines() if l.startswith("desc #4905 ") or l.startswith("desc #4910 ")][:2]) + "\n```")
A("")
A("Evidencia literal del parseo con la geometría medida (`text2-out.txt`):")
A("")
A("```\n" + "\n".join([l for l in open(os.path.join(D, "text2-out.txt"), encoding="utf-8").read().splitlines() if l.startswith("#4905 ") or l.startswith("#4910 ")][:2]) + "\n```")
A("")
A("No se ha tocado `registry.py` ni `bases.py`: es una tarjeta de solo lectura; queda como defecto de medición del kit que `bases.text_pool_desc` sea 128.064 y que `TableSpec` de desc use stride 32 (el pool correcto medido es 32.064 y stride 8). `check_header` no lo detecta porque solo contrasta count/version y longitud ≥ fin de registros.")
A("")
A("### 4.5 Censo global de texto con el esquema 8 B")
A("")
A("Aplicando `textpool.es_tabla` (≥1 cadena no vacía, registros contiguos, NUL final, UTF-8 estricto) a todas las entradas del contenedor: **2.693 tablas, 694.912 registros, 298.668 cadenas no vacías, 36.131.019 B sin NUL, 36.825.931 B con NUL** %s. Incluye las 9 descripciones (ids en `includes_desc_ids` de `misc-summary.json`); las 9 de nombres tienen registros de 32 B y se cuentan en §4.1, no aquí." % S("probe_misc.py"))
A("")
A("Salida literal del resumen de `probe_misc.py`:")
A("")
A(lit_lines("misc-out.txt", first=1, last=44))
A("")
A("## 5. Qué queda sin identificar en 3.0.0")
A("")
A("- **Contenedor**: %s entradas sin spec en `registry` (%s no vacías), %s B raw = %s de los bytes raw; %s vacías. Cerrar: clasificar cada grupo de magic (top 15 en §1.2; lista completa en `no-identificadas-3.0.0.txt`) con un parser por firma y llevar las que sean tablas a `registry`. El grupo mayor es `GT1G`: 70 entradas / 314.713.120 B que ya parsean 70/70 con `g1t.py` (1.245 texturas); solo falta declararlas. El siguiente es `hex:01000000…`: 678 entradas / 161.325.742 B %s." % (nfmt(len(unk)), nfmt(len(unk_ne)), nfmt(unk_raw), pct(unk_raw, tot_raw), nfmt(len(unk) - len(unk_ne)), S("probe_container.py/probe_misc.py")))
A("- **Tipos `.fdata`**: 25/25 tienen nombre (`fdata.type_name`) y no hay tipos nuevos respecto a 2.0.1a; la semántica de contenido de los tipos opacos del censo histórico no se ha demostrado aquí (no se ha abierto su payload). Cerrar: un consumidor/parser por tipo o contraste con el código del juego; no es una medición de dump en una pasada.")
A("- **`.g1t`**: 16.332/16.332 entradas `.fdata` legibles y 16.660 texturas; 17.905 contando las 70 del contenedor; 0 ilegibles. Queda fuera de `textures.encodable()` solo `0x65` BC6H (23 texturas `.fdata`, 0,14 %%) %s; `textures_bc6h` existe como módulo opcional llamado por `encode_rgba`, pero no se ha probado un round-trip. Cerrar: probar encode/decode BC6H con el helper disponible. Los formatos crudos cuentan como escribibles por `encodable()` pero quedan fuera de `ENCODABLE_BC` (426 texturas del contenedor y 512 de `.fdata`): cerrar con una prueba de inject por formato si se quiere contrato de reescritura BC." % S("tex stat/probe_container_g1t.py"))
A("- **Kit**: las 9 descripciones #4905–#4913 tienen en `registry` stride 32/pool 128.064 en vez de 8/32.064 (y `bases.text_pool_desc=128064`); #46 tiene count 255 en cabecera frente a 256 declarado aunque su tamaño 1.088 B cuadra con 256 filas. Es deuda de medición del kit, no del dump; se cerraría corrigiendo la spec (fuera de esta tarjeta de solo lectura) y añadiendo a `check_header` la validación de geometría/pool que hoy no hace.")
A("")
A("## Reproducción y evidencias")
A("")
A("Todo en `informes/t_377ee5d4/`:")
A("")
A("- `fdata-entradas-3.0.0.csv` — 85.189 entradas de los 31 `.fdata` (fichero, índice, hash, type_ktid, tipo, offset, tamaño, comprimido, sin_comprimir, flags, es_comprimido).")
A("- `indice-completo-tablas-3.0.0.csv` — 12.897 entradas del contenedor (id, bytes, packed_size, flag, geometria, registry, kind, confidence, check, count_hdr, version_hdr, magic).")
A("- `no-identificadas-3.0.0.txt`, `no-identificadas-top-bytes-3.0.0.txt` — listado completo y top 100 por bytes.")
A("- `container-out.txt`, `fdata-out.txt`, `g1t-out.txt`, `tex-stat-out.txt`, `text-out.txt`, `text2-out.txt`, `misc-out.txt`, `pkp-info-out.txt`, `fdata-stat-out.txt` — salidas literales completas.")
A("- `*-summary.json` — los datos usados para las tablas; `probe_*.py` y `build_doc.py` — scripts propios; `LEEME.md` — columnas, órdenes y entorno.")
A("- No se ha ejecutado la suite de pruebas del kit ni se ha modificado código de producto; no se ha hecho commit, push ni release.")

doc = "\n".join(out) + "\n"
open(os.path.join(D, "CENSO-3.0.0.md"), "w", encoding="utf-8").write(doc)
print("wrote", len(doc), "chars", len(out), "lines")
# comprobación de seguridad: sin rutas con letra de unidad
bad = [l for l in doc.splitlines() if re.search(r"[A-Za-z]:[\\/]", l)]
print("lineas con letra de unidad:", len(bad))
for b in bad[:5]: print("BAD:", b[:160])
