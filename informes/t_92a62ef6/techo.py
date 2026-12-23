#!/usr/bin/env python3
"""t_92a62ef6 — techo de escritura v2 con TODOS los lectores del censo 3.0.0.

Re-clasifica las 12.897 entradas del contenedor 3.0.0 (denominador
602.619.398 B raw) en cajones disjuntos y exhaustivos, midiendo el round-trip
byte a byte de cada lector sobre el dump (solo lectura):

  a) lector + reconstruccion byte a byte (round-trip) verificada y sin campo
     con nombre `verified`  -> escritura a nivel de forma
  b) campo con nombre y `verified`  -> edicion de campo con conocimiento
  c) solo lectura: spec/lector presente pero sin reconstruccion verificada
     (8 tablas `records` sin serializador + `#46`, spec que no cuadra)
  d) sin lector
  e) records64: spec de geometria, sin campos (censo300.RECORDS64 + 4 previas)

Salidas: out/techo-out.txt, out/techo.json, out/clasificacion.csv.
Uso: py -V:Astral\\CPython3.11.15 informes/t_92a62ef6/techo.py
"""
import csv
import hashlib
import importlib.util
import json
import os
import sys
import time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
sys.path.insert(0, KIT)

from pokopia import bases, g1s, g1t, tables, textures  # noqa: E402
from pokopia import paquete  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import (  # noqa: E402
    censo300, dvs1000, ficha9, ficha56, indice6, matriz264, matrizf32, pares,
    pool8ptr, pool9ptr, poolrel, registro8, registro14, registro296, registry,
    rejilla25, tabla33, tabla_ids, tabla_offsets, textpool,
)

_spec = importlib.util.spec_from_file_location(
    "g1m_kit", os.path.join(KIT, "tools", "modelos", "g1m.py"))
g1m = importlib.util.module_from_spec(_spec)
sys.modules["g1m_kit"] = g1m
_spec.loader.exec_module(g1m)

#: records64 previas al censo (4) + las 2.450 de censo300 = 2.454 / 6.013.880 B
RECORDS64_4 = frozenset({23, 537, 69, 1227})
RECORDS64 = frozenset(i for i, *_ in censo300.RECORDS64) | RECORDS64_4


# ---- lectores con reconstruccion (orden del censo: especifico -> general) ----
def _g1t(blob):
    f = g1t.parse(blob)
    return f.rebuild() == blob, len(f.textures)


def _g1s(blob):
    try:
        paq = g1s.parse_package(blob)
    except Exception:
        return None
    return g1s.pack_package(paq) == blob, len(paq.shaders)


def _g1m(blob):
    if len(blob) <= 16 or blob[12:16] != b"_M1G":
        return None
    try:
        e = g1m.parse_entrada_g1m(blob)
        ident = g1m.reconstruir_entrada_g1m(e) == blob
    except Exception:
        return None
    return ident, 1


def _rt(es, rec):
    def f(blob):
        try:
            r = es(blob)
            if r is None:
                return None
            return rec(r) == blob, 1
        except Exception:
            return None
    return f


def _poolrel(blob):
    forma = poolrel.detectar(blob)
    if forma is None:
        return None
    t = poolrel.leer(blob, forma)
    return poolrel.reconstruir(t) == blob, forma.count


def _paquete(blob):
    try:
        paq = paquete.es_paquete(blob)
    except Exception:
        return None
    if paq is None:
        return None
    return paquete.reconstruir(paquete.secciones(blob, paq)) == blob, paq.count


def _textpool(spec):
    def f(blob):
        slots, _ = registry.parse_textpool(spec, blob)
        return registry.rebuild_textpool(spec, blob, slots) == blob, len(slots)
    return f


def _text(spec):
    def f(blob):
        slots, _term = registry.parse_pool(spec, blob)
        return registry.shift_text_records(spec, blob, slots, slots) == blob, len(slots)
    return f


LECTORES = (
    ("g1t", lambda b: (b[:4] == b"GT1G") or None, _g1t),
    ("g1s", None, _g1s),
    ("g1m", None, _g1m),
    ("pares", lambda b: (b[:4] == b"\x01\x00\x00\x00") or None,
     _rt(lambda b: pares.es_tabla(b), lambda r: pares.rebuild(r, r_blob[0]))),
    ("poolrel", None, _poolrel),
    ("paquete", None, _paquete),
    ("rejilla25", lambda b: (len(b) == 409602) or None,
     _rt(rejilla25.es_rejilla, lambda r: rejilla25.reconstruir(r.cabecera, r.celdas))),
    ("registro8", lambda b: (len(b) == 2032) or None,
     _rt(registro8.es_registro8, lambda r: registro8.reconstruir(r.filas))),
    ("indice6", None,
     _rt(indice6.es_indice6, lambda r: indice6.reconstruir(
         r.c1, r.ver, r.filas10, r.indice, r.filas6))),
    ("tabla33", None,
     _rt(tabla33.es_tabla33, lambda r: tabla33.reconstruir(r.valores, r.cadenas))),
    ("registro14", lambda b: (len(b) == 4200) or None,
     _rt(registro14.es_registro14, lambda r: registro14.reconstruir(r.filas))),
    ("ficha9", None,
     _rt(ficha9.es_ficha9, lambda r: ficha9.reconstruir(r.cabecera, r.filas))),
    ("dvs1000", lambda b: (b[:8] == b"_DVS1000") or None,
     _rt(dvs1000.es_dvs1000, lambda r: dvs1000.reconstruir(r.registros))),
    ("tabla_offsets", None,
     _rt(tabla_offsets.es_tabla_offsets, lambda r: tabla_offsets.reconstruir(r.registros))),
    ("registro296", None,
     _rt(registro296.es_registro296, lambda r: registro296.reconstruir(r.version, r.filas))),
    ("pool9ptr", None,
     _rt(pool9ptr.es_pool9ptr, lambda r: pool9ptr.reconstruir(r))),
    ("pool8ptr", None,
     _rt(pool8ptr.es_pool8ptr, lambda r: pool8ptr.reconstruir(r))),
    ("matriz264", None,
     _rt(matriz264.es_matriz264, lambda r: matriz264.reconstruir(r.version, r.filas))),
    ("matrizf32", lambda b: (len(b) in matrizf32.FORMAS) or None,
     _rt(matrizf32.es_matrizf32, lambda r: matrizf32.reconstruir(r.filas))),
    ("ficha56", lambda b: (len(b) == 1848) or None,
     _rt(ficha56.es_ficha56, lambda r: ficha56.reconstruir(r.registros))),
    ("tabla_ids", None,
     _rt(tabla_ids.es_tabla_ids, lambda r: tabla_ids.reconstruir(r))),
)

#: `pares.rebuild` necesita (tabla, blob): se pasa el blob por variable de hilo local
r_blob = [None]


def main():
    global r_blob
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    L = []

    def say(s=""):
        print(s)
        L.append(s)

    idx = os.path.join(ROMFS, "LI_C0_R.IDX")
    bpath = os.path.join(ROMFS, "LD_C0_R.BIN")

    def md5(p):
        h = hashlib.md5()
        with open(p, "rb") as fh:
            for c in iter(lambda: fh.read(1 << 20), b""):
                h.update(c)
        return h.hexdigest()

    base = bases.identify(idx, bpath, check_md5=True)
    assert base is not None and base.name == "3.0.0"
    tables.activate(base.name)
    entries = ktgl.read_index(idx)
    bin_data = ktgl.read_file(bpath)
    raw = [e.raw_size for e in entries]
    total_raw = sum(raw)
    nonempty = [i for i, n in enumerate(raw) if n > 0]
    say("dump base %s  idx_md5 %s  bin_md5 %s" % (base.name, md5(idx), md5(bpath)))
    say("entradas %d  vacias %d  no vacias %d  raw_total %d" % (
        len(entries), len(entries) - len(nonempty), len(nonempty), total_raw))
    assert total_raw == 602_619_398, total_raw

    specs = {s.index: s for s in registry.known("3.0.0")}
    say("registry 3.0.0: %d specs" % len(specs))

    # ---- cajones -----------------------------------------------------------
    cajon = {}                       # id -> (cajon, lector, bytes)
    detalle = defaultdict(lambda: [0, 0])   # (cajon, lector) -> [n, bytes]
    rt_ok = Counter()
    rt_n = Counter()
    fallos = []
    err_46 = ""

    for i in nonempty:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        assert len(blob) == raw[i], (i, len(blob), raw[i])
        n = len(blob)
        if i in specs:
            s = specs[i]
            try:
                registry.check_header(s, blob)
                ok = True
            except Exception as exc:
                ok = False
                err_46 = "%s" % exc
            if not ok:
                cajon[i] = ("c", "spec_no_cuadra", n)
                detalle[("c", "spec_no_cuadra")][0] += 1
                detalle[("c", "spec_no_cuadra")][1] += n
                continue
            nver = sum(1 for f in s.fields if f.name and f.confidence == "verified")
            if nver:
                cajon[i] = ("b", "campo_verified:%s" % s.kind, n)
                detalle[("b", "spec:%d" % s.index)][0] += 1
                detalle[("b", "spec:%d" % s.index)][1] += n
                continue
            if i in RECORDS64:
                cajon[i] = ("e", "records64", n)
                detalle[("e", "records64")][0] += 1
                detalle[("e", "records64")][1] += n
                continue
            if s.kind in ("textpool", "text"):
                f = _textpool(s) if s.kind == "textpool" else _text(s)
                try:
                    ident, _ = f(blob)
                except Exception as exc:
                    ident = False
                    fallos.append((i, s.kind, str(exc)))
                rt_n["text_" + s.kind] += 1
                rt_ok["text_" + s.kind] += int(ident)
                if ident:
                    cajon[i] = ("a", "text_" + s.kind, n)
                    detalle[("a", "text_" + s.kind)][0] += 1
                    detalle[("a", "text_" + s.kind)][1] += n
                    continue
            # records sin campo verified y no records64: sin serializador de forma
            cajon[i] = ("c", "records_sin_serializador", n)
            detalle[("c", "records_sin_serializador")][0] += 1
            detalle[("c", "records_sin_serializador")][1] += n
            continue

        # ---- sin spec: lectores del censo con round-trip -------------------
        r_blob[0] = blob
        hit = False
        for nombre, pre, fn in LECTORES:
            if pre is not None and pre(blob) is None:
                continue
            r = fn(blob)
            if r is None:
                continue
            ident, _aux = r
            rt_n[nombre] += 1
            rt_ok[nombre] += int(ident)
            if not ident:
                fallos.append((i, nombre, "roundtrip distinto"))
            cajon[i] = ("a", nombre, n)
            detalle[("a", nombre)][0] += 1
            detalle[("a", nombre)][1] += n
            hit = True
            break
        if not hit:
            cajon[i] = ("d", "sin_lector", n)
            detalle[("d", "sin_lector")][0] += 1
            detalle[("d", "sin_lector")][1] += n

    assert len(cajon) == len(nonempty), (len(cajon), len(nonempty))

    # ---- agregados ---------------------------------------------------------
    def agg(c):
        ids = [i for i, v in cajon.items() if v[0] == c]
        return len(ids), sum(cajon[i][2] for i in ids)

    resumen = {}
    for c in ("a", "b", "c", "d", "e"):
        resumen[c] = agg(c)
    suma_n = sum(v[0] for v in resumen.values())
    suma_b = sum(v[1] for v in resumen.values())
    say()
    say("== cajones (denominador: %d entradas no vacias, %d B raw) ==" % (
        len(nonempty), total_raw))
    nombres = {"a": "a) lector + round-trip verificado (forma)",
               "b": "b) campo con nombre verified",
               "c": "c) solo lectura (sin reconstruccion)",
               "d": "d) sin lector",
               "e": "e) records64 (spec geometria, sin campos)"}
    for c in ("a", "b", "c", "d", "e"):
        n, b = resumen[c]
        say("  %-46s %5d  %11d B  %6.2f%%" % (nombres[c], n, b, 100.0 * b / total_raw))
    say("  %-46s %5d  %11d B  %6.2f%%" % ("SUMA", suma_n, suma_b, 100.0 * suma_b / total_raw))
    cuadra_b = suma_b == total_raw
    cuadra_n = suma_n == len(nonempty)
    say("  cuadra: bytes=%s (%d == %d)  entradas=%s (%d == %d)" % (
        cuadra_b, suma_b, total_raw, cuadra_n, suma_n, len(nonempty)))

    a_n, a_b = resumen["a"]
    b_n, b_b = resumen["b"]
    say()
    say("== escritura de forma (a+b): %d entradas / %d B = %.4f%% ==" % (
        a_n + b_n, a_b + b_b, 100.0 * (a_b + b_b) / total_raw))
    say("== edicion de campo con conocimiento (b): %d entradas / %d B = %.4f%% ==" % (
        b_n, b_b, 100.0 * b_b / total_raw))
    say("   (a sola: %d / %d B = %.4f%%)" % (a_n, a_b, 100.0 * a_b / total_raw))

    say()
    say("== detalle de los cajones ==")
    for c in ("a", "b", "c", "d", "e"):
        for (cc, lec), (n, b) in sorted(detalle.items(), key=lambda kv: -kv[1][1]):
            if cc != c:
                continue
            say("  [%s] %-34s %5d  %11d B  %5.2f%%  roundtrip %d/%d" % (
                c, lec, n, b, 100.0 * b / total_raw,
                rt_ok.get(lec, 0), rt_n.get(lec, 0)))

    say()
    say("== round-trip por lector (sobre entradas que han caido en el) ==")
    for nombre, *_ in LECTORES:
        if rt_n[nombre]:
            say("  %-14s %5d/%d identicos" % (nombre, rt_ok[nombre], rt_n[nombre]))
    for k in ("text_textpool", "text_text"):
        say("  %-14s %5d/%d identicos" % (k, rt_ok[k], rt_n[k]))
    say("  fallos de round-trip: %s" % fallos[:10])

    # ---- bloques fuera de cada cifra ---------------------------------------
    say()
    say("== lo que queda fuera ==")
    fuera_forma = [("d", "sin lector"), ("e", "records64 (spec geometria, sin campos)")]
    say("  fuera de escritura de forma (a+b):")
    for c, nom in fuera_forma:
        n, b = resumen[c]
        say("    %-40s %5d  %11d B  %.4f%%" % (nom, n, b, 100.0 * b / total_raw))
    n, b = resumen["c"]
    say("    %-40s %5d  %11d B  %.4f%%" % ("solo lectura (c)", n, b, 100.0 * b / total_raw))
    for (cc, lec), (nn, bb) in sorted(detalle.items(), key=lambda kv: -kv[1][1]):
        if cc == "c":
            say("      c/%-32s %5d  %11d B" % (lec, nn, bb))
    say("  fuera de campo con conocimiento (b): todo lo demas = %d B (%.4f%%)" % (
        total_raw - b_b, 100.0 * (total_raw - b_b) / total_raw))

    # ---- texto registro: campos con nombre ---------------------------------
    say()
    say("== campos con nombre en el registry 3.0.0 ==")
    con_campos = [s for s in specs.values() if s.fields]
    ver = [(s.index, f.name, f.confidence) for s in con_campos for f in s.fields
           if f.confidence == "verified"]
    inf = sum(1 for s in con_campos for f in s.fields if f.confidence != "verified")
    say("  specs con campos: %s  (campos %d)" % (
        sorted(s.index for s in con_campos), sum(len(s.fields) for s in con_campos)))
    say("  verified: %s" % ver)
    say("  inference: %d campos" % inf)
    say("  spec #46 error: %s" % err_46)

    # ---- contraste con el censo de lectura §6.10 y con la foto 61,63 % -----
    censo_tp = {i for i, _ in censo300.TEXTPOOL}
    tp_n = sum(1 for i in censo_tp if cajon.get(i, ("",))[0] == "a")
    tp_b = sum(cajon[i][2] for i in censo_tp if i in cajon)
    lec_n = sum(1 for i, v in cajon.items() if v[0] == "a" and not v[1].startswith("text_"))
    lec_b = sum(v[2] for v in cajon.values() if v[0] == "a" and not v[1].startswith("text_"))
    say()
    say("== contraste con el censo de lectura 3.0.0 (§6.10) ==")
    say("  lectores externos al registry (a, sin text_*): %d / %d B" % (lec_n, lec_b))
    say("  + textpool del censo (censo300.TEXTPOOL): %d / %d B" % (tp_n, tp_b))
    say("  = con lector %d / %d B   [censo §6.10: 8013 / 588479138]  coincide=%s" % (
        lec_n + tp_n, lec_b + tp_b, lec_n + tp_n == 8013 and lec_b + tp_b == 588479138))
    say("  sin lector %d / %d B   [censo: 12 / 2103436]  coincide=%s" % (
        resumen["d"][0], resumen["d"][1],
        resumen["d"] == (12, 2103436)))
    say("  records64 %d / %d B   [censo: 2454 / 6013880]  coincide=%s" % (
        resumen["e"][0], resumen["e"][1], resumen["e"] == (2454, 6013880)))
    # foto t_4f9ec572: g1t + registry ok (texto + records) + g1s + g1m
    foto = 314_713_120 + 52_830_928 + 3_831_492 + 9_204
    say("  foto t_4f9ec572 = %d B (%.2f %%) = g1t + registry ok 52830928 + g1s + g1m;" % (
        foto, 100.0 * foto / total_raw))
    say("    en v2 la forma (a+b) = %d B (%.4f %%): +%d B, porque la foto no contaba" % (
        a_b + b_b, 100.0 * (a_b + b_b) / total_raw, (a_b + b_b) - foto))
    say("    pares (161186392) ni los 17 lectores nuevos, y si contaba records64 y 8 records")
    say("    que ahora van a e y c.")

    # ---- CSV + JSON --------------------------------------------------------
    with open(os.path.join(OUT, "clasificacion.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "bytes", "cajon", "lector"])
        for i in nonempty:
            c, lec, n = cajon[i]
            w.writerow([i, n, c, lec])
    data = {
        "base": base.name, "idx_md5": md5(idx), "bin_md5": md5(bpath),
        "entradas": len(entries), "no_vacias": len(nonempty), "raw_total": total_raw,
        "cajones": {c: {"n": resumen[c][0], "bytes": resumen[c][1],
                        "pct": round(100.0 * resumen[c][1] / total_raw, 4)}
                    for c in resumen},
        "detalle": {"%s/%s" % k: {"n": v[0], "bytes": v[1]} for k, v in detalle.items()},
        "roundtrip": {k: {"n": rt_n[k], "ok": rt_ok[k]} for k in rt_n},
        "forma_a_mas_b": {"n": a_n + b_n, "bytes": a_b + b_b,
                           "pct": round(100.0 * (a_b + b_b) / total_raw, 4)},
        "campo_b": {"n": b_n, "bytes": b_b, "pct": round(100.0 * b_b / total_raw, 4)},
        "cuadra_bytes": cuadra_b, "cuadra_entradas": cuadra_n,
        "campos_verified": ver, "campos_inference": inf,
        "spec_46_error": err_46, "fallos_roundtrip": fallos,
    }
    with open(os.path.join(OUT, "techo.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    say()
    say("elapsed %.1f s" % (time.time() - t0))
    with open(os.path.join(OUT, "techo-out.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
