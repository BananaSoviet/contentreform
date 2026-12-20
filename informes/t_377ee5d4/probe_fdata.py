#!/usr/bin/env python3
"""Censo de los 31 .fdata de 3.0.0 (solo cabeceras, solo lectura)."""
import csv, json, os, struct, sys, time
from collections import Counter, defaultdict

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
OUT = os.path.dirname(os.path.abspath(__file__))

OLD_TYPES = {"g1s","g1a","g1t","ktid","texinfo","kidsobjdb","g1m","mtl","g1e","oid","srsa",
             "kscl","grp","g1n","kidsrender","sid","efpl","rigbin","g1em","g1co","swg",
             "mit","sgcbin","kts","kidstask"}
FIVE = ("g1m", "g1t", "mtl", "ktid", "texinfo")

def main():
    t0 = time.time()
    paths = fdata.find_fdata(ROMFS)
    files = []
    type_stats = defaultdict(lambda: {"entries": 0, "compressed": 0, "uncompressed_bytes": 0,
                                      "compressed_bytes": 0, "files": set()})
    entry_rows = []
    flags_all = Counter()
    entry_types = Counter()
    uncomp_entries = []  # (file, idx, type, hash)
    for path in paths:
        name = os.path.basename(path)
        size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(16)
        magic = head[:8]
        header_size = struct.unpack_from("<I", head, 8)[0]
        zero = struct.unpack_from("<I", head, 12)[0]
        n = 0
        csum = usum = 0
        ftypes = Counter()
        funcomp = 0
        fcomp = 0
        for i, e in enumerate(fdata.iter_entries(path)):
            n += 1
            csum += e.compressed_size
            usum += e.uncompressed_size
            flags_all[e.flags] += 1
            entry_types[e.entry_type] += 1
            tn = e.type_name
            ts = type_stats[e.type_ktid]
            ts["entries"] += 1
            ts["uncompressed_bytes"] += e.uncompressed_size
            ts["files"].add(name)
            if e.is_compressed:
                ts["compressed"] += 1
                ts["compressed_bytes"] += e.compressed_size
                fcomp += 1
            else:
                funcomp += 1
                uncomp_entries.append((name, i, tn, "0x%08x" % e.name_hash, e.uncompressed_size))
            ftypes[tn] += 1
            entry_rows.append({
                "fichero": name,
                "indice": i,
                "hash": "0x%08x" % e.name_hash,
                "type_ktid": "0x%08x" % e.type_ktid,
                "tipo": tn,
                "offset": e.offset,
                "tamano": e.entry_size,
                "comprimido": e.compressed_size,
                "sin_comprimir": e.uncompressed_size,
                "flags": e.flags,
                "es_comprimido": int(e.is_compressed),
            })
        files.append({
            "fichero": name, "bytes_fichero": size, "magic": repr(magic), "header_size": header_size,
            "header_u32_12": zero, "entradas": n, "bytes_comprimidos": csum,
            "bytes_sin_comprimir": usum, "comprimidas": fcomp, "sin_comprimir": funcomp,
            "tipos": dict(ftypes),
        })

    # CSV volcado completo
    csv_path = os.path.join(OUT, "fdata-entradas-3.0.0.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["fichero","indice","hash","type_ktid","tipo",
                                           "offset","tamano","comprimido","sin_comprimir",
                                           "flags","es_comprimido"])
        w.writeheader()
        w.writerows(entry_rows)

    types = []
    for ktid, ts in sorted(type_stats.items(), key=lambda kv: (-kv[1]["uncompressed_bytes"], kv[0])):
        types.append({
            "type_ktid": "0x%08x" % ktid, "nombre": fdata.type_name(ktid),
            "entradas": ts["entries"], "bytes_sin_comprimir": ts["uncompressed_bytes"],
            "comprimidas": ts["compressed"], "bytes_comprimidos": ts["compressed_bytes"],
            "sin_comprimir": ts["entries"] - ts["compressed"],
            "ficheros": len(ts["files"]), "lista_ficheros": sorted(ts["files"]),
        })
    names_seen = {t["nombre"] for t in types}
    new_types = sorted(names_seen - OLD_TYPES)
    missing_old = sorted(OLD_TYPES - names_seen)
    five = {}
    for nombre in FIVE:
        tt = [t for t in types if t["nombre"] == nombre]
        five[nombre] = tt[0] if tt else None

    summary = {
        "fdata_files": len(files),
        "total_entradas": sum(f["entradas"] for f in files),
        "total_bytes_ficheros": sum(f["bytes_fichero"] for f in files),
        "total_bytes_comprimidos": sum(f["bytes_comprimidos"] for f in files),
        "total_bytes_sin_comprimir": sum(f["bytes_sin_comprimir"] for f in files),
        "total_comprimidas": sum(f["comprimidas"] for f in files),
        "total_sin_comprimir": sum(f["sin_comprimir"] for f in files),
        "flags": dict(flags_all),
        "entry_types": dict(entry_types),
        "cabeceras_distintas": sorted(set((f["magic"], f["header_size"], f["header_u32_12"]) for f in files)),
        "tipos": len(types),
        "nombres": sorted(names_seen),
        "nuevos_respecto_2.0.1a": new_types,
        "faltan_vs_2.0.1a": missing_old,
        "cinco": five,
        "sin_comprimir_ejemplos": uncomp_entries[:50],
    }
    with open(os.path.join(OUT, "fdata-summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"summary": summary, "files": files, "types": types}, fh, ensure_ascii=False, indent=2)

    print("== resumen ==")
    for k in ("fdata_files","total_entradas","total_bytes_ficheros","total_bytes_comprimidos",
              "total_bytes_sin_comprimir","total_comprimidas","total_sin_comprimir","flags",
              "entry_types","cabeceras_distintas","tipos","nuevos_respecto_2.0.1a",
              "faltan_vs_2.0.1a"):
        print(k, "=", summary[k])
    print("== ficheros ==")
    for f in files:
        print(f)
    print("== tipos ==")
    for t in types:
        print("%-12s %10s entradas=%-6d bytes=%-12d comprimidas=%-6d sin_compr=%-5d ficheros=%d" % (
            t["nombre"], t["type_ktid"], t["entradas"], t["bytes_sin_comprimir"],
            t["comprimidas"], t["sin_comprimir"], t["ficheros"]))
    print("== cinco ==")
    for k, v in five.items():
        print(k, "->", None if v is None else {kk: v[kk] for kk in ("entradas","bytes_sin_comprimir","sin_comprimir","comprimidas","ficheros","lista_ficheros")})
    print("== sin comprimir ejemplos ==")
    for u in uncomp_entries[:30]:
        print(u)
    print("elapsed", round(time.time() - t0, 2))

if __name__ == "__main__":
    main()
