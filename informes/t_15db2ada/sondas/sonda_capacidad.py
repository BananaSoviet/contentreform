#!/usr/bin/env python3
"""t_15db2ada sonda 0 — estructura de 0x05d525ae.fdata, banco 0x3a160928 y root.rdb.

Mide: entradas del fdata, posicion del banco, hueco real de su ranura, cola del
fichero, y que entradas de root.rdb apuntan a este bundle (fdata_index de root.rdx).
Solo lectura.
"""
from __future__ import annotations

import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import fdata  # noqa: E402
from tools import rdb_names  # noqa: E402

ROMFS = os.environ.get("ROMFS", r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
BASE = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
FDATA = os.path.join(BASE, "0x05d525ae.fdata")
RDB = os.path.join(BASE, "root.rdb")
RDX = os.path.join(BASE, "root.rdx")

BANCO = 0x3A160928


def main():
    print("fdata:", FDATA, os.path.getsize(FDATA), "B")
    ents = list(fdata.iter_entries(FDATA))
    print("entradas:", len(ents))
    import collections
    tipos = collections.Counter(e.type_name for e in ents)
    print("tipos:", dict(tipos))
    pad_total = 0
    for i, e in enumerate(ents):
        fin = e.offset + e.entry_size
        sig = e.end_offset
        pad = sig - fin
        if i == len(ents) - 1:
            pad = os.path.getsize(FDATA) - fin
        pad_total += pad
    print("relleno de alineacion declarado (suma):", pad_total)
    ultima = ents[-1]
    print("ultima entrada: offset 0x%x  entry_size %d  fin %d  fichero %d  cola %d"
          % (ultima.offset, ultima.entry_size, ultima.offset + ultima.entry_size,
             os.path.getsize(FDATA), os.path.getsize(FDATA) - (ultima.offset + ultima.entry_size)))

    banco = next(e for e in ents if e.name_hash == BANCO)
    idx = ents.index(banco)
    print("\nbanco 0x%08x: indice %d de %d" % (BANCO, idx, len(ents)))
    print(banco.as_dict())
    despues = ents[idx + 1:]
    print("entradas detras del banco: %d, bytes totales %d" % (len(despues), sum(
        (e.end_offset - e.offset) for e in despues)))
    for e in ents[max(0, idx - 3):idx + 4]:
        print("   idx %4d off 0x%08x end 0x%08x esize %9d csize %9d usz %9d %-8s 0x%08x"
              % (ents.index(e), e.offset, e.end_offset, e.entry_size, e.compressed_size,
                 e.uncompressed_size, e.type_name, e.name_hash))

    # srsa (bancos) en este fdata: hueco de cada uno
    print("\n-- entradas srsa de este fdata: resumen de hueco --")
    huecos = []
    for e in ents:
        if e.type_name == "srsa":
            payload = fdata.read_entry_from(FDATA, e)
            comp = fdata.chunked_size(payload)
            huecos.append((e.compressed_size - comp, e.name_hash, e, comp))
    huecos.sort(reverse=True, key=lambda t: t[0])
    con_hueco = [h for h in huecos if h[0] > 0]
    print("  srsa: %d; con hueco > 0: %d; suma de huecos: %d B"
          % (len(huecos), len(con_hueco), sum(h[0] for h in con_hueco)))
    for h0, nh, e, comp in huecos[:12]:
        print("  0x%08x off 0x%08x esize %8d csize %8d usz %8d  comp_real %8d  hueco %+6d"
              % (nh, e.offset, e.entry_size, e.compressed_size, e.uncompressed_size,
                 comp, h0))
    print("  (las %d srsa sin hueco tienen csize == comp_real)" % (len(huecos) - len(con_hueco)))

    # root.rdx -> bundle
    rdx = rdb_names.Rdx.leer(RDX)
    indices = [i for i, b in rdx.por_indice.items() if b == 0x05D525AE]
    print("\nroot.rdx: indices con bundle 0x05d525ae:", indices)
    rdb_ents = list(rdb_names.iter_entries(RDB))
    print("root.rdb: %d entradas" % len(rdb_ents))
    del_bundle = [e for e in rdb_ents if rdx.bundle(e.fdata_index) == 0x05D525AE]
    print("entradas de root.rdb con ese bundle: %d" % len(del_bundle))
    por_hash = {e.name_hash: e for e in ents}
    ok = 0
    no_casa = []
    for e in del_bundle:
        ent = por_hash.get(e.name_hash)
        casa = (ent is not None and ent.offset == e.fdata_offset
                and ent.entry_size == e.entry_off and ent.uncompressed_size == e.file_size)
        ok += casa
        if not casa:
            no_casa.append((hex(e.name_hash), e.tipo, e.fdata_offset, e.entry_off, e.file_size,
                            ent.offset if ent else None))
    print("  coinciden con la entrada del fdata (offset+entry_size+file_size): %d de %d"
          % (ok, len(del_bundle)))
    if no_casa:
        print("  primeras que no casan:", no_casa[:10])
    rb = next((e for e in rdb_ents if e.name_hash == BANCO), None)
    print("\nentrada root.rdb del banco 0x%08x:" % BANCO)
    if rb:
        print("  offset_rdb 0x%x entry_size %d file_size %d tkid 0x%08x tipo %s fdata_index %d"
              % (rb.offset, rb.entry_size, rb.file_size, rb.tkid, rb.tipo, rb.fdata_index))
        print("  fdata_offset 0x%x entry_off %d magia_cola 0x%x" % (rb.fdata_offset, rb.entry_off, rb.magia_cola))
        print("  bytes de la entrada rdb:", RDB, "->", open(RDB, "rb").read()[rb.offset:rb.offset + rb.entry_size].hex())
    # entradas srsa en rdb: cuantas y en que bundle
    srsa_rdb = [e for e in rdb_ents if e.tipo == "srsa"]
    print("\nentradas rdb tipo srsa: %d" % len(srsa_rdb))
    for e in srsa_rdb:
        print("  0x%08x bundle 0x%08x idx %d fdata_off 0x%x entry_off %d file_size %d"
              % (e.name_hash, rdx.bundle(e.fdata_index) or 0, e.fdata_index,
                 e.fdata_offset, e.entry_off, e.file_size))


if __name__ == "__main__":
    main()
