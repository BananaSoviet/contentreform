#!/usr/bin/env python3
"""GT1G del contenedor 3.0.0 (los 70: GT1G0600 x69 + GT1G4600 x1): cabecera y texturas."""
import hashlib, json, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import g1t

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8") if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    ids = []
    for i in unk:
        e = entries[i]
        off = e.offset
        # peek magic without unpacking: descomprimir solo si parece
        blob = ktgl.unpack_entry(bin_data, e, i)
        if blob[:4] == b"GT1G":
            ids.append(i)
    print("entradas GT1G en el contenedor:", len(ids))
    rows = []
    n_tex = 0
    dims_all, fmt_all, mips_all, frames_all, vers = Counter(), Counter(), Counter(), Counter(), Counter()
    ident = 0
    for i in ids:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        doc = g1t.parse(blob, source_name="#%d" % i)
        if doc.rebuild() == blob:
            ident += 1
        vers[doc.version.decode("ascii")] += 1
        tx = []
        for t in doc.textures:
            n_tex += 1
            d = "%dx%d" % (t.width, t.height)
            dims_all[d] += 1
            fmt_all["0x%02x %s" % (t.format_code, t.format.name)] += 1
            mips_all[t.mip_count] += 1
            frames_all[t.nb_frames] += 1
            tx.append({"fmt": "0x%02x" % t.format_code, "dim": d, "mips": t.mip_count,
                       "frames": t.nb_frames, "chain": t.chain_size, "data": t.data_size,
                       "padding": t.padding, "trunc": t.truncated})
        rows.append({"id": i, "version": doc.version.decode("ascii"), "size": len(blob),
                     "total_size": doc.total_size, "header_size": doc.header_size,
                     "platform": "0x%02x" % doc.platform, "extra_size": doc.extra_size,
                     "n_tex": len(doc.textures), "global_extra": len(doc.global_extra),
                     "trailing": len(doc.trailing),
                     "tex": tx,
                     "md5": hashlib.md5(blob).hexdigest()})
    rows.sort(key=lambda r: -r["size"])
    print("parse ok:", len(rows), "rebuild identico:", ident, "texturas:", n_tex)
    print("versiones:", dict(vers))
    print("header_size:", Counter(r["header_size"] for r in rows).most_common(5),
          "platform:", Counter(r["platform"] for r in rows).most_common(3),
          "extra_size:", Counter(r["extra_size"] for r in rows).most_common(3))
    print("n_tex por entrada:", Counter(r["n_tex"] for r in rows).most_common(8),
          "min", min(r["n_tex"] for r in rows), "max", max(r["n_tex"] for r in rows),
          "total", sum(r["n_tex"] for r in rows))
    print("formatos:", fmt_all.most_common())
    print("dimensiones:", dims_all.most_common(15), "distintas", len(dims_all))
    print("mips:", mips_all.most_common(), "frames:", frames_all.most_common())
    print("truncadas:", sum(1 for r in rows for t in r["tex"] if t["trunc"]))
    print("== top 10 por tamano ==")
    for r in rows[:10]:
        print("#%d %s %d B  hdr=0x%x plat=%s extra=%d  n_tex=%d  md5=%s" % (
            r["id"], r["version"], r["size"], r["header_size"], r["platform"],
            r["extra_size"], r["n_tex"], r["md5"]))
    print("== ejemplos de texturas de #6179 ==")
    for r in rows:
        if r["id"] in (6179, 6182, 6190, 6212):
            big = sorted(r["tex"], key=lambda t: -t["chain"])[:6]
            print("#%d %s %dB n_tex=%d dims=%s" % (
                r["id"], r["version"], r["size"], r["n_tex"],
                Counter(t["dim"] for t in r["tex"]).most_common(5)))
            for t in big:
                print("   ", t)
    print("== los menores de 10 KB ==")
    for r in rows:
        if r["size"] < 10000:
            print("#%d %dB n_tex=%d tex=%s" % (r["id"], r["size"], r["n_tex"], r["tex"][:2]))
    with open(os.path.join(OUT, "g1t-contenedor.json"), "w", encoding="utf-8") as fh:
        json.dump({"n": len(rows), "texturas": n_tex, "versiones": dict(vers),
                   "formatos": fmt_all.most_common(), "dimensiones": dims_all.most_common(),
                   "mips": mips_all.most_common(), "frames": frames_all.most_common(),
                   "rebuild_identico": ident, "rows": rows}, fh, ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
