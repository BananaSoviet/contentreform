#!/usr/bin/env python3
"""Cruce contenedor <-> .fdata (3.0.0, solo lectura): version corregida (cuenta entradas y sha unicos)."""
import hashlib, json, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia import fdata, g1t

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
UNK_LIST = os.path.join(KIT, "informes", "t_377ee5d4", "no-identificadas-3.0.0.txt")
G1T_KTID = 0xAFBEC60C


def main():
    t0 = time.time()
    unk = [int(l.split("\t")[0]) for l in open(UNK_LIST, encoding="utf-8") if l.strip() and not l.startswith("#")]
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    cont = []
    for i in unk:
        blob = ktgl.unpack_entry(bin_data, entries[i], i)
        if blob[:4] == b"GT1G":
            cont.append((i, blob))
    sha_cont = {}
    for i, blob in cont:
        sha_cont.setdefault(hashlib.sha256(blob).hexdigest(), []).append(i)
    cont_tex = []  # (id_entrada, dim, fmt, sha256 mip0)
    for i, blob in cont:
        doc = g1t.parse(blob)
        for t in doc.textures:
            m0 = blob[t.data_offset:t.data_offset + t.mip0_size]
            cont_tex.append((i, "%dx%d" % (t.width, t.height), "0x%02x" % t.format_code,
                             hashlib.sha256(m0).hexdigest()))
    print("contenedor: %d entradas GT1G, %d sha256 unicos, %d texturas"
          % (len(cont), len(sha_cont), len(cont_tex)))
    dups = {h: ids for h, ids in sha_cont.items() if len(ids) > 1}
    print("  duplicados exactos dentro del contenedor: %d grupos, %d entradas" % (
        len(dups), sum(len(v) for v in dups.values())))
    print("  ejemplo:", list(dups.values())[:1], "dims de esos:",
          Counter(t[1] for t in cont_tex if t[0] in list(dups.values())[0]).most_common(3))

    paths = fdata.find_fdata(ROMFS)
    f_g1t = {}
    f_tex = {}
    n_g1t = 0
    for ruta in paths:
        with open(ruta, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(ruta):
                if entry.type_ktid != G1T_KTID:
                    continue
                n_g1t += 1
                blob = fdata.read_entry(fh, entry)
                f_g1t.setdefault(hashlib.sha256(blob).hexdigest(), (os.path.basename(ruta), entry.name_hash))
                try:
                    doc = g1t.parse(blob)
                except Exception:
                    continue
                for t in doc.textures:
                    m0 = blob[t.data_offset:t.data_offset + t.mip0_size]
                    f_tex.setdefault(hashlib.sha256(m0).hexdigest(), "%dx%d" % (t.width, t.height))
    print("fdata: %d g1t, %d sha unicos, %d texturas (mip0 distintos %d) [%.1fs]"
          % (n_g1t, len(f_g1t), sum(1 for _ in ()), len(f_tex), time.time() - t0))
    hit_files = [i for i, blob in cont if hashlib.sha256(blob).hexdigest() in f_g1t]
    hits = [(i, dim, fmt) for i, dim, fmt, h in cont_tex if h in f_tex]
    print("cruce fichero g1t entero: %d de %d entradas (%d sha unicos) en .fdata"
          % (len(hit_files), len(cont), len(sha_cont)))
    print("cruce textura mip0 (sha256): %d de %d" % (len(hits), len(cont_tex)))
    print("  por dimension:", Counter(d for _, d, _ in hits).most_common())
    print("  por formato:", Counter(f for _, _, f in hits).most_common())
    non11 = [(i, d, f) for i, d, f in hits if d != "1x1"]
    print("  no-1x1 que coinciden:", len(non11), non11[:10])
    tot_non11 = sum(1 for t in cont_tex if t[1] != "1x1")
    print("  texturas no-1x1 del contenedor:", tot_non11)
    # huellas (n_tex>=1; se separa n_tex==1 porque es un relleno de una sola textura)
    fp_cont = Counter()
    fp_cont_n1 = Counter()
    for i, blob in cont:
        doc = g1t.parse(blob)
        fp = (doc.version, len(doc.textures),
              tuple(sorted((t.format_code, t.width, t.height, t.mip_count) for t in doc.textures)))
        if len(doc.textures) >= 2:
            fp_cont[fp] += 1
        else:
            fp_cont_n1[fp] += 1
    fp_fd = Counter()
    fp_fd_n1 = Counter()
    for ruta in paths:
        with open(ruta, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(ruta):
                if entry.type_ktid != G1T_KTID:
                    continue
                blob = fdata.read_entry(fh, entry)
                try:
                    doc = g1t.parse(blob)
                except Exception:
                    continue
                fp = (doc.version, len(doc.textures),
                      tuple(sorted((t.format_code, t.width, t.height, t.mip_count) for t in doc.textures)))
                if len(doc.textures) >= 2:
                    fp_fd[fp] += 1
                else:
                    fp_fd_n1[fp] += 1
    compartidas = [fp for fp in fp_cont if fp in fp_fd]
    comp_n1 = [(fp[0].decode(), fp[2], fp_cont_n1[fp], fp_fd_n1[fp]) for fp in fp_cont_n1 if fp in fp_fd_n1]
    print("huellas (n_tex>=2) del contenedor: %d distintas (%d entradas); compartidas con .fdata: %d"
          % (len(fp_cont), sum(fp_cont.values()), len(compartidas)))
    print("huellas (n_tex==1) del contenedor: %d distintas (%d entradas); compartidas: %d -> %s"
          % (len(fp_cont_n1), sum(fp_cont_n1.values()), len(comp_n1), comp_n1))
    json.dump({
        "contenedor_g1t_entradas": len(cont), "contenedor_g1t_sha_unicos": len(sha_cont),
        "contenedor_texturas": len(cont_tex),
        "duplicados_grupos": len(dups), "duplicados_entradas": sum(len(v) for v in dups.values()),
        "fdata_g1t_entradas": n_g1t, "fdata_g1t_sha_unicos": len(f_g1t), "fdata_tex_mip0_unicos": len(f_tex),
        "cruce_fichero_g1t": len(hit_files), "cruce_textura_mip0": len(hits),
        "cruce_textura_por_dim": Counter(d for _, d, _ in hits).most_common(),
        "cruce_textura_por_fmt": Counter(f for _, _, f in hits).most_common(),
        "cruce_no_1x1": len(non11), "no_1x1_total": tot_non11,
        "huellas_n_tex>=2_contenedor": len(fp_cont), "huellas_compartidas": len(compartidas),
        "huellas_n_tex1_contenedor": len(fp_cont_n1), "huellas_n_tex1_compartidas": len(comp_n1),
        "huellas_n_tex1_detalle": [[c[0], c[1], c[2], c[3]] for c in comp_n1],
    }, open(os.path.join(OUT, "cruce-fdata.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
