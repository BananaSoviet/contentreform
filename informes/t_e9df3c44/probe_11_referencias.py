"""11 — Enlaces dato -> pantalla de pintar: contenedor, registro de escenas
(kidsobjdb) y binario `main`.

Solo lectura. Mide:
  A) los 12.897 payloads del contenedor KTGL: u32 name_hash de los 3 kscl
     itemcolor y cadena 'itemcolor' -> aciertos; tablas de registros con
     count=61 y count=64 (candidatas a tabla habilidad / especialidad)
  B) base kidsobjdb 0x208be13a (0x2943e4da.fdata): registros por type_hash;
     los 374 registros tipo 0x63336873 y su par 0x15be61ad (name_hash kscl);
     comprobacion de que los 374 kscl del dump estan; los 3 de itemcolor
  C) main 3.0.0 (segmentos ya descomprimidos en <nso>): los 3 name_hash y
     'itemcolor' en text/rodata/data; cadenas de campo speciality/skill

Uso: python probe_11_referencias.py <romfs> <dir_nso>
"""
import os
import struct
import sys

from probe_util import Contenedor, KIT
from pokopia import fdata, objdb
from pokopia.tables import textpool

HASHES = {0x63FBDA46: "kscl 0200_prt_itemcolor_base (0x184b41)",
          0xBAA3F21B: "kscl Win_0200_prt_itemcolor_base (0x184b41)",
          0xD0DD82E1: "kscl 0200_prt_itemcolor_base (0x176283)"}
KSCL = 0x5599AA51


def fase_contenedor(c):
    print("A) contenedor KTGL: %d entradas" % len(c.entries))
    hits = {k: [] for k in HASHES}
    item = []
    t61 = []
    t64 = []
    for i, e in enumerate(c.entries):
        if e.raw_size <= 0:
            continue
        b = c.blob(i)
        for k in HASHES:
            p = b.find(struct.pack("<I", k))
            if p >= 0:
                hits[k].append((i, p))
        if b"itemcolor" in b:
            item.append(i)
        if len(b) >= 128:
            cnt, ver = struct.unpack_from("<II", b, 0)
            if cnt in (61, 64) and ver in (0, 1, 2, 3) and (len(b) - 64) % cnt == 0:
                stride = (len(b) - 64) // cnt
                if 0 < stride <= 256 and textpool.es_tabla(b, i) is None:
                    (t61 if cnt == 61 else t64).append((i, stride, len(b)))
    for k, v in HASHES.items():
        print("   u32 0x%08x (%s): %d acierto(s) %s"
              % (k, v, len(hits[k]), hits[k][:5]))
    print("   cadena 'itemcolor': %d entrada(s) %s" % (len(item), item[:5]))
    print("   tablas de registros (no textpool) count=61: %s" % t61)
    print("   tablas de registros (no textpool) count=64: %d" % len(t64))
    print("     %s" % t64[:30])


def fase_registro(romfs):
    print()
    print("B) registro de escenas kidsobjdb 0x208be13a (0x2943e4da.fdata)")
    ruta = [r for r in fdata.find_fdata(romfs)
            if r.endswith("0x2943e4da.fdata")][0]
    ents = {e.name_hash: e for e in fdata.iter_entries(ruta)}
    blob = fdata.read_entry_from(ruta, ents[0x208BE13A])
    db = objdb.parse_blob(blob)
    print("   registros=%d pares=%d" % (db.count, db.pair_count))
    print("   tipos: %s" % [(hex(t.type_hash), t.records) for t in db.by_type])
    kscl_hashes = set()
    for ruta2 in fdata.find_fdata(romfs):
        for e2 in fdata.iter_entries(ruta2):
            if e2.type_ktid == KSCL:
                kscl_hashes.add(e2.name_hash)
    vistos = set()
    pares_iguales = set()
    for r in db.records_of(0x63336873):
        d = {p.hash: tuple(p.values) for p in r.pairs}
        vistos.add(d.get(0x15BE61AD, (None,))[0])
        pares_iguales.add((d.get(0xC6E534D4), d.get(0xF3D15462)))
    print("   kscl en el dump: %d ; name_hash en el registro (par 0x15be61ad): %d"
          % (len(kscl_hashes), len(vistos)))
    print("   todos los kscl tienen registro: %s"
          % (kscl_hashes <= vistos))
    print("   valores distintos de (par 0xc6e534d4, par 0xf3d15462) en los 374: %s"
          % sorted(pares_iguales, key=str))
    for r in db.records_of(0x63336873):
        d = {p.hash: tuple(p.values) for p in r.pairs}
        h = d.get(0x15BE61AD, (0,))[0]
        if h in HASHES:
            print("   itemcolor -> rec id=0x%08x type=0x%08x par0x15be61ad=0x%08x "
                  "par0xc6e534d4=0x%08x par0xf3d15462=%d n_pares=%d"
                  % (r.id, r.type_hash, h, d[0xC6E534D4][0],
                     d[0xF3D15462][0], r.n_pairs))


def fase_main(nso_dir):
    print()
    print("C) main 3.0.0 (%s)" % nso_dir)
    segs = {n: open(os.path.join(nso_dir, n + ".bin"), "rb").read()
            for n in ("text", "rodata", "data")}
    for k, v in HASHES.items():
        pat = struct.pack("<I", k)
        print("   u32 0x%08x: %s" % (k, {n: d.find(pat) for n, d in segs.items()}))
    print("   'itemcolor': %s"
          % {n: d.find(b"itemcolor") for n, d in segs.items()})
    for n in ("text", "rodata", "data"):
        for tok in (b"speciality", b"Specialty", b"skill"):
            pos = segs[n].find(tok)
            while pos >= 0:
                s = segs[n].rfind(b"\x00", 0, pos) + 1
                e = segs[n].find(b"\x00", pos)
                s2 = segs[n][s:e]
                if len(s2) < 60:
                    print("   %s %-10s %r" % (n, tok.decode(), s2.decode("latin1")))
                pos = segs[n].find(tok, pos + 1)


def main(romfs, nso_dir):
    fase_contenedor(Contenedor(romfs))
    fase_registro(romfs)
    fase_main(nso_dir)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
