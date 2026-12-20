#!/usr/bin/env python3
"""Censo de las tablas de texto (desc/nombres, 9 idiomas) en 3.0.0. Solo lectura."""
import json, os, sys, unicodedata, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import bases, tables
from pokopia.tables import registry

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))
LANGS = list(registry.NAMES_LANGS)

def script_stats(slots):
    """Estadisticas de clases de caracteres sin imprimir texto del juego."""
    c = Counter()
    nchars = 0
    for s in slots:
        try:
            t = s.decode("utf-8")
        except UnicodeDecodeError:
            c["non_utf8"] += 1
            continue
        for ch in t:
            nchars += 1
            o = ord(ch)
            if 0x3040 <= o <= 0x309F:
                c["hiragana"] += 1
            elif 0x30A0 <= o <= 0x30FF:
                c["katakana"] += 1
            elif 0xAC00 <= o <= 0xD7AF:
                c["hangul"] += 1
            elif 0x4E00 <= o <= 0x9FFF:
                c["cjk"] += 1
            elif o > 0x7F:
                c["latin_nonascii"] += 1
            else:
                c["ascii"] += 1
            if ch in "ñÑ¿¡":
                c["es_marca"] += 1
            if ch in "àèéìíòóùúÀÈÉÌÒÙ":
                c["it_marca"] += 1
            if ch in "çœÇŒ":
                c["fr_marca"] += 1
            if ch in "äöüßÄÖÜ":
                c["de_marca"] += 1
    return nchars, c

def main():
    t0 = time.time()
    idx = os.path.join(ROMFS, "LI_C0_R.IDX")
    binp = os.path.join(ROMFS, "LD_C0_R.BIN")
    entries = ktgl.read_index(idx)
    bindata = ktgl.read_file(binp)
    base = bases.identify(idx, binp, check_md5=True)
    tables.activate(base.name)
    spec = bases.by_name(base.name)
    print("base", base.name, "bases.py: desc", spec.text_desc_start, "names", spec.text_names_start,
          "count", spec.text_count, "pool_desc", spec.text_pool_desc, "pool_names", spec.text_pool_names,
          "version", spec.text_version)
    print("NAMES_LANGS", LANGS, "es index", LANGS.index("es"),
          "=> desc es", spec.text_desc_start + LANGS.index("es"),
          "names es", spec.text_names_start + LANGS.index("es"))

    fams = [("desc", spec.text_desc_start), ("names", spec.text_names_start)]
    result = {"families": {}, "tables": []}
    for fam, start in fams:
        ids = list(range(start, start + len(LANGS)))
        fam_pool_start = spec.text_pool_desc if fam == "desc" else spec.text_pool_names
        print("\n== familia", fam, "ids", ids, "== desc/names pool_start", fam_pool_start)
        fam_pool_bytes = 0
        fam_records = 0
        fam_slots = fam_nonempty = fam_bytes_nonempty = fam_bytes_nul = 0
        for i, tid in enumerate(ids):
            lang = LANGS[i]
            tspec = registry.get(tid, base.name)
            blob = ktgl.unpack_entry(bindata, entries[tid], tid)
            hdr_count, hdr_ver = __import__("struct").unpack_from("<II", blob, 0)
            zeros = all(b == 0 for b in blob[8:64])
            # slots del pool con registry.parse_pool
            slots, terminated = registry.parse_pool(tspec, blob)
            pool = blob[tspec.pool_start:]
            nonempty = [s for s in slots if s]
            nchars, stats = script_stats(nonempty)
            # registros: 32 B desde 64; count de header
            rec_area = 64 + hdr_count * 32
            row = {
                "familia": fam, "id": tid, "idioma": lang,
                "payload_bytes": len(blob),
                "count_hdr": hdr_count, "version_hdr": hdr_ver, "zeros_8_64": zeros,
                "spec_count": tspec.count, "spec_version": tspec.version,
                "spec_pool_start": tspec.pool_start,
                "records_area_end": rec_area,
                "pool_start": tspec.pool_start,
                "pool_bytes": len(pool),
                "slots": len(slots), "terminated": terminated,
                "nonempty": len(nonempty),
                "bytes_nonempty_no_nul": sum(len(s) for s in nonempty),
                "bytes_nonempty_with_nul": sum(len(s) + 1 for s in nonempty),
                "pool_total_with_nul_allslots": len(pool),
                "chars": nchars, "script_counts": dict(stats),
            }
            result["tables"].append(row)
            fam_pool_bytes += len(pool)
            fam_records += hdr_count
            fam_slots += len(slots)
            fam_nonempty += len(nonempty)
            fam_bytes_nonempty += sum(len(s) for s in nonempty)
            fam_bytes_nul += sum(len(s) + 1 for s in nonempty)
            print("%s #%d %-5s payload=%d count=%d ver=%d pool_start=%d pool=%d slots=%d nonempty=%d bytes=%d chars=%d" % (
                fam, tid, lang, len(blob), hdr_count, hdr_ver, tspec.pool_start, len(pool),
                len(slots), len(nonempty), sum(len(s) for s in nonempty), nchars))
            print("    scripts", dict(stats))
        result["families"][fam] = {
            "start": start, "ids": ids,
            "tables": len(ids),
            "records": fam_records,
            "pool_starts": sorted(set(registry.get(t, base.name).pool_start for t in ids)),
            "pool_bytes_total": fam_pool_bytes,
            "slots": fam_slots,
            "nonempty": fam_nonempty,
            "bytes_nonempty_no_nul": fam_bytes_nonempty,
            "bytes_nonempty_with_nul": fam_bytes_nul,
        }
        print("RESUMEN", fam, result["families"][fam])
    result["elapsed_s"] = round(time.time() - t0, 2)
    with open(os.path.join(OUT, "text-summary.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print("elapsed", result["elapsed_s"])

if __name__ == "__main__":
    main()
