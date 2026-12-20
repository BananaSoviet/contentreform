#!/usr/bin/env python3
"""Censo de formatos y dimensiones de los g1t de todo el dump 3.0.0 (solo lectura)."""
import json, os, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata, g1t, textures

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))
G1T_KTID = 0xAFBEC60C

def main():
    t0 = time.time()
    paths = fdata.find_fdata(ROMFS)
    files = entries = unreadable = 0
    texs = 0
    formats = Counter()
    dims = Counter()
    dims_by_fmt = {}
    versions = Counter()
    platforms = Counter()
    errors = []
    file_rows = []
    for ruta in paths:
        name = os.path.basename(ruta)
        f_entry = 0
        f_tex = 0
        with open(ruta, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(ruta):
                if entry.type_ktid != G1T_KTID:
                    continue
                entries += 1
                try:
                    doc = g1t.parse(fdata.read_entry(fh, entry),
                                    source_name="0x%08x" % entry.name_hash)
                except Exception as exc:
                    unreadable += 1
                    errors.append((name, "0x%08x" % entry.name_hash, repr(exc)))
                    continue
                f_entry += 1
                versions[doc.version] += 1
                platforms[doc.platform] += 1
                for tex in doc.textures:
                    texs += 1
                    f_tex += 1
                    code = tex.format_code
                    formats[code] += 1
                    d = "%dx%d" % (tex.width, tex.height)
                    dims[d] += 1
                    dims_by_fmt.setdefault(code, Counter())[d] += 1
        file_rows.append({"fichero": name, "g1t_legibles": f_entry, "texturas": f_tex})

    total = texs
    fmt_rows = []
    for code, n in sorted(formats.items(), key=lambda kv: -kv[1]):
        fmt = g1t.format_of(code)
        fmt_rows.append({
            "code": "0x%02x" % code, "nombre": fmt.name, "texturas": n,
            "pct": round(100.0 * n / total, 2) if total else 0.0,
            "decodable": textures.decodable(code),
            "writable_encodable": textures.encodable(code),
            "writable_bc": code in textures.ENCODABLE_BC,
        })
    writable = sum(n for code, n in formats.items() if textures.encodable(code))
    writable_bc = sum(n for code, n in formats.items() if code in textures.ENCODABLE_BC)
    summary = {
        "romfs": ROMFS,
        "fdata_files": len(paths),
        "g1t_entries": entries,
        "unreadable": unreadable,
        "readable": entries - unreadable,
        "textures": total,
        "versions": {k.decode("ascii", "replace"): v for k, v in versions.items()},
        "platforms": {"0x%02x" % k: v for k, v in platforms.items()},
        "formats": fmt_rows,
        "dimensions": dict(dims.most_common()),
        "dimensions_by_format": {("0x%02x" % c): dict(v.most_common()) for c, v in sorted(dims_by_fmt.items())},
        "writable_encodable": writable,
        "writable_encodable_pct": round(100.0 * writable / total, 2) if total else 0.0,
        "writable_bc": writable_bc,
        "writable_bc_pct": round(100.0 * writable_bc / total, 2) if total else 0.0,
        "ENCODABLE_BC": sorted("0x%02x" % c for c in textures.ENCODABLE_BC),
        "errors": errors[:50],
        "file_rows": file_rows,
    }
    with open(os.path.join(OUT, "g1t-summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print("g1t entradas", entries, "ilegibles", unreadable, "texturas", total)
    print("versiones", summary["versions"], "plataformas", summary["platforms"])
    print("formatos:")
    for r in fmt_rows:
        print(" ", r)
    print("dimensiones:")
    for d, n in dims.most_common():
        print("  %-12s %8d %6.2f%%" % (d, n, 100.0 * n / total))
    print("escribible textures.encodable:", writable, "/", total, "=", summary["writable_encodable_pct"], "%")
    print("escribible ENCODABLE_BC:", writable_bc, "/", total, "=", summary["writable_bc_pct"], "%")
    print("ENCODABLE_BC:", summary["ENCODABLE_BC"])
    print("errores", len(errors), errors[:3])
    print("elapsed", round(time.time() - t0, 1))

if __name__ == "__main__":
    main()
