#!/usr/bin/env python3
"""Auditoria de cobertura de mecanismos del kit contra el contenido real 3.0.0.

Solo lectura del dump. Mide, con los lectores del kit:
  1. contenedor: entradas, vacias, bytes; huella (md5/tamanos) contra bases.py;
  2. las 28 tablas del registry: check_header estricto, bytes, campos nombrados
     y su confianza;
  3. clasificacion por esquema de las entradas no identificadas y no vacias
     (mismos criterios que docs/CENSO-3.0.0.md §6.3) y, dentro de 'otro',
     g1s / g1m / resto, con round-trip byte a byte y validacion de los
     escritores g1s y g1m (t_4f9ec572);
  4. texturas .g1t del contenedor: formatos, decodificables y encodables.
Salidas: out/audit-out.txt, out/clasificacion.json.
Uso: python informes/t_4f9ec572/audit.py
"""
import hashlib
import importlib.util
import json
import os
import struct
import sys
import time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)

from pokopia import bases, g1t, g1s, tables, textures  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "g1m_kit", os.path.join(KIT, "tools", "modelos", "g1m.py"))
g1m = importlib.util.module_from_spec(_spec)
sys.modules["g1m_kit"] = g1m
_spec.loader.exec_module(g1m)

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
STRIDES = list(range(1, 257))


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def classify(i, blob):
    """Mismo criterio todo-o-nada que informes/t_50aebb94/probe_esquemas.py."""
    n = len(blob)
    if blob[:4] == b"GT1G":
        return "g1t", ""
    if n <= 4_000_000:
        try:
            tp = textpool.es_tabla(blob, i)
        except Exception:
            tp = None
        if tp is not None:
            return "textpool", "count=%d" % tp.count
    if n >= 8:
        c0, c1 = struct.unpack_from("<II", blob, 0)
        if c0 == 1 and 8 + 8 * c1 == n:
            return "pares_01000000", "n=%d" % c1
        if n >= 64 and 1 <= c0 <= 20000 and c1 in (0, 1, 2, 3):
            if not any(blob[8:64]):
                for s in STRIDES:
                    if 64 + c0 * s == n:
                        return "records64", "v=%d stride=%d count=%d" % (c1, s, c0)
                    if 64 + c0 * s + 4 == n:
                        return "records64", "v=%d stride=%d count=%d +4" % (c1, s, c0)
    return "otro", ""


def main():
    t0 = time.time()
    os.makedirs(OUT, exist_ok=True)
    lines = []

    def say(s=""):
        print(s)
        lines.append(s)

    idx_path = os.path.join(ROMFS, "LI_C0_R.IDX")
    bin_path = os.path.join(ROMFS, "LD_C0_R.BIN")
    base = bases.identify(idx_path, bin_path, check_md5=True)
    say("base %s  idx_md5 %s  bin_md5 %s  idx %d B  bin %d B" % (
        base.name if base else None, md5(idx_path), md5(bin_path),
        os.path.getsize(idx_path), os.path.getsize(bin_path)))
    assert base is not None and base.name == "3.0.0"
    tables.activate(base.name)

    entries = ktgl.read_index(idx_path)
    bin_data = ktgl.read_file(bin_path)
    raw = [e.raw_size for e in entries]
    empty = [i for i, n in enumerate(raw) if n == 0]
    nonempty = [i for i, n in enumerate(raw) if n > 0]
    total_raw = sum(raw)
    say("entradas %d  vacias(raw_size=0) %d  no_vacias %d  raw_total %d" % (
        len(entries), len(empty), len(nonempty), total_raw))

    # ---- 28 tablas del registry ------------------------------------------
    known = {s.index: s for s in registry.known("3.0.0")}
    known_rows = {}
    known_ok_bytes = 0
    known_fail_bytes = 0
    for idx, spec in sorted(known.items()):
        blob = ktgl.unpack_entry(bin_data, entries[idx], idx)
        try:
            cnt, ver = registry.check_header(spec, blob)
            ok = True
            err = ""
        except Exception as exc:
            cnt = ver = None
            ok = False
            err = str(exc)
        if ok:
            known_ok_bytes += len(blob)
        else:
            known_fail_bytes += len(blob)
        named = [f for f in spec.fields if f.name and not f.name.startswith(("count", "weight", "item"))]
        known_rows[idx] = {
            "kind": spec.kind, "confidence": spec.confidence,
            "stride": spec.stride, "count": spec.count, "version": spec.version,
            "bytes": len(blob), "check_header": ok, "error": err,
            "fields_total": len(spec.fields),
            "fields_named": len(named),
            "fields_verified": sum(1 for f in spec.fields if f.confidence == "verified"),
        }
    kinds = Counter(r["kind"] for r in known_rows.values())
    confs = Counter(r["confidence"] for r in known_rows.values())
    ok_ids = [i for i, r in known_rows.items() if r["check_header"]]
    fail_ids = [i for i, r in known_rows.items() if not r["check_header"]]
    say("registry 3.0.0: %d specs  kinds %s  confidence %s" % (
        len(known), dict(kinds), dict(confs)))
    say("known check_header ok %d/%d  bytes_ok %d  fallan %s (%d B)" % (
        len(ok_ids), len(known), known_ok_bytes, fail_ids, known_fail_bytes))
    named_ids = sorted(i for i, r in known_rows.items() if r["fields_named"])
    say("known con campo con nombre: %s" % ", ".join(
        "#%d(%d)" % (i, known_rows[i]["fields_named"]) for i in named_ids))
    text_ids = sorted(i for i, r in known_rows.items() if r["kind"] in ("text", "textpool"))
    text_bytes = sum(known_rows[i]["bytes"] for i in text_ids)
    rec_ids = sorted(i for i, r in known_rows.items() if r["kind"] == "records")
    rec_bytes = sum(known_rows[i]["bytes"] for i in rec_ids)
    say("text tables (kind text/textpool): %d ids %d..%d bytes %d" % (
        len(text_ids), text_ids[0], text_ids[-1], text_bytes))
    say("records specs: %d ids bytes %d" % (len(rec_ids), rec_bytes))

    # ---- clasificacion de las no identificadas y no vacias ---------------
    unk = [i for i in nonempty if i not in known]
    unk_bytes = sum(raw[i] for i in unk)
    say("no identificadas no vacias %d  bytes %d" % (len(unk), unk_bytes))
    buckets = defaultdict(lambda: [0, 0])
    b_ids = defaultdict(list)
    otro_ids = []
    g1t_detail = Counter()
    g1t_textures = 0
    g1t_tex_formats = Counter()
    g1t_tex_encodable = Counter()
    rec_detail = Counter()
    tp_total = 0
    g1s_ids, g1m_ids, otro_rest = [], [], []
    g1t_ids = []
    g1s_ok = g1s_val_ok = g1s_shaders = 0
    g1m_ok = g1m_val_ok = 0
    g1s_errs, g1m_errs = [], []

    for i in unk:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        assert len(blob) == raw[i], (i, len(blob), raw[i])
        sch, det = classify(i, blob)
        buckets[sch][0] += 1
        buckets[sch][1] += len(blob)
        b_ids[sch].append(i)
        if sch == "g1t":
            g1t_ids.append(i)
            f = g1t.parse(blob, source_name="#%d" % i)
            ntex = len(f.textures)
            g1t_textures += ntex
            g1t_detail["ficheros"] += 1
            g1t_detail["texturas"] += ntex
            for tx in f.textures:
                g1t_tex_formats["0x%02x" % tx.format_code] += 1
                g1t_tex_encodable["si" if textures.encodable(tx.format_code) else "no"] += 1
        elif sch == "textpool":
            tp_total += int(det.split("=")[1])
        elif sch == "records64":
            rec_detail[det.split(" count")[0]] += 1
        elif sch == "otro":
            otro_ids.append(i)
            try:
                paquete = g1s.parse_package(blob)
                probs = g1s.validar(paquete)
                ident = g1s.pack_package(paquete) == blob
                g1s_ids.append(i)
                g1s_ok += int(ident)
                g1s_val_ok += int(not probs)
                g1s_shaders += len(paquete.shaders)
                if not (ident and not probs):
                    g1s_errs.append({"id": i, "identico": ident, "problemas": probs})
                continue
            except Exception:
                pass
            if len(blob) > 16 and blob[12:16] == b"_M1G":
                g1m_ids.append(i)
                try:
                    entrada = g1m.parse_entrada_g1m(blob)
                    probs = g1m.validar_entrada_g1m(entrada)
                    ident = g1m.reconstruir_entrada_g1m(entrada) == blob
                    g1m_ok += int(ident)
                    g1m_val_ok += int(not probs)
                    if not (ident and not probs):
                        g1m_errs.append({"id": i, "identico": ident, "problemas": probs})
                except Exception as exc:
                    g1m_errs.append({"id": i, "error": str(exc)})
                continue
            otro_rest.append(i)

    say("== clasificacion de las %d no identificadas no vacias ==" % len(unk))
    for sch, (n, b) in sorted(buckets.items(), key=lambda kv: -kv[1][1]):
        say("  %-16s n=%-6d bytes=%-11d %6.2f%%" % (sch, n, b, 100.0 * b / unk_bytes))
    say("  otro subdividido: g1s %d (%d B)  g1m %d (%d B)  resto %d (%d B)" % (
        len(g1s_ids), sum(raw[i] for i in g1s_ids),
        len(g1m_ids), sum(raw[i] for i in g1m_ids),
        len(otro_rest), sum(raw[i] for i in otro_rest)))
    say("  g1s escritor: roundtrip identico %d/%d  validacion %d/%d  shaders %d  fallos %s" % (
        g1s_ok, len(g1s_ids), g1s_val_ok, len(g1s_ids), g1s_shaders, g1s_errs))
    say("  g1m escritor: roundtrip identico %d/%d  validacion %d/%d  fallos %s" % (
        g1m_ok, len(g1m_ids), g1m_val_ok, len(g1m_ids), g1m_errs))
    say("  g1t: %d ficheros  %d texturas  encodable %s" % (
        g1t_detail["ficheros"], g1t_textures, dict(g1t_tex_encodable)))
    say("  g1t formatos: %s" % dict(sorted(g1t_tex_formats.items())))
    say("  textpool: %d tablas  suma count %d" % (len(b_ids["textpool"]), tp_total))
    say("  records64 detalle: %s" % dict(sorted(rec_detail.items())))

    data = {
        "base": base.name,
        "container": {"entries": len(entries), "empty_raw0": len(empty),
                      "nonempty": len(nonempty), "total_raw": total_raw},
        "known": known_rows,
        "unknown": {"n": len(unk), "bytes": unk_bytes},
        "buckets": {k: {"n": v[0], "bytes": v[1]} for k, v in buckets.items()},
        "buckets_ids": {k: v for k, v in b_ids.items()},
        "otro_split": {
            "g1s": {"n": len(g1s_ids), "bytes": sum(raw[i] for i in g1s_ids), "ids": g1s_ids},
            "g1m": {"n": len(g1m_ids), "bytes": sum(raw[i] for i in g1m_ids), "ids": g1m_ids},
            "resto": {"n": len(otro_rest), "bytes": sum(raw[i] for i in otro_rest)},
        },
        "escritores": {
            "g1s": {"n": len(g1s_ids), "bytes": sum(raw[i] for i in g1s_ids),
                    "roundtrip_identicos": g1s_ok, "validacion_ok": g1s_val_ok,
                    "shaders": g1s_shaders, "fallos": g1s_errs},
            "g1m": {"n": len(g1m_ids), "bytes": sum(raw[i] for i in g1m_ids),
                    "roundtrip_identicos": g1m_ok, "validacion_ok": g1m_val_ok,
                    "fallos": g1m_errs},
        },
        "g1t": {"ficheros": g1t_detail["ficheros"], "texturas": g1t_textures,
                "formatos": dict(g1t_tex_formats), "encodable": dict(g1t_tex_encodable)},
        "textpool_count_sum": tp_total,
        "records64_detalle": dict(rec_detail),
    }
    with open(os.path.join(OUT, "clasificacion.json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    say("elapsed %.1f s" % (time.time() - t0))
    with open(os.path.join(OUT, "audit-out.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
