#!/usr/bin/env python3
"""t_15db2ada — invariantes de la demo con `route="grow"` (30 pistas, 10 discos).

Comprueba, contra el dump (solo lectura) y los derivados del pack:
  1. `0x05d525ae.fdata` derivado: mismo numero de entradas; todo lo anterior al
     banco 0x3a160928 byte a byte igual; el banco NO se ha movido y su ranura
     crecio; las 29 entradas de detras son las mismas (hash de payload) a
     +desplazamiento; el fichero crece exactamente el desplazamiento.
  2. `root.rdb` derivado: TODAS las entradas del bundle 6 (21.930) tienen su
     `fdata_offset` y su `entry_off` (entry_size) iguales al fdata derivado y
     `file_size` = uncompressed_size; la entrada del banco tiene el file_size
     nuevo y el entry_off nuevo; la del srst el file_size+size_in_container
     nuevos; y solo cambian los bytes declarados (nada mas del rdb).
  3. `.srst 0x272c6efb` derivado: 145 + N pistas, las 145 vanilla intactas,
     payload_size u64 de cabecera = tamano - 56.
  4. Bytes de audio por segundo del builder (delta del srst / duracion nueva) y
     cupo que deja hasta el u32 de `size_in_container`.

Uso: python3.11 sondas/invariantes_grow.py [ruta_pack] > evidencia/05_invariantes.txt
"""
from __future__ import annotations

import hashlib
import json
import os
import struct
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
BASE = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
PACK_DEF = os.path.join(KIT, "build", "t_15db2ada-demo", "gbsound-grow-demo-0.1.0.pack")
sys.path.insert(0, KIT)
from pokopia import fdata, rdb, snd, srst  # noqa: E402

BANCO = 0x3A160928
SRST_H = 0x272C6EFB
FDATA_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
SRST_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"
RDB_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"

fallos = []
checks = 0


def ok(cond, msg):
    global checks
    checks += 1
    if cond:
        print("  PASS  %s" % msg)
    else:
        print("  FAIL  %s" % msg)
        fallos.append(msg)


def sha_tramo(path, ini, fin, bloque=1 << 22):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        fh.seek(ini)
        queda = fin - ini
        while queda > 0:
            b = fh.read(min(bloque, queda))
            if not b:
                break
            h.update(b)
            queda -= len(b)
    return h.hexdigest()


def main():
    pack = sys.argv[1] if len(sys.argv) > 1 else PACK_DEF
    print("pack: %s" % pack)
    fd_orig = os.path.join(BASE, "0x05d525ae.fdata")
    fd_new = os.path.join(pack, "audio", "0x05d525ae.fdata")
    rdb_orig = os.path.join(BASE, "root.rdb")
    rdb_new = os.path.join(pack, "audio", "root.rdb")
    srst_orig = os.path.join(BASE, "data", "0x272c6efb.file")
    srst_new = os.path.join(pack, "audio", "0x272c6efb.file")
    cons = json.load(open(os.path.join(os.path.dirname(pack), "construccion-demo.json"),
                          encoding="utf-8"))

    # ---------------- 1. fdata ----------------
    print("\n== 1. 0x05d525ae.fdata derivado ==")
    e_o = list(fdata.iter_entries(fd_orig))
    e_n = list(fdata.iter_entries(fd_new))
    ok(len(e_o) == len(e_n) == 21930, "mismas entradas: %d / %d" % (len(e_o), len(e_n)))
    io = next(i for i, e in enumerate(e_o) if e.name_hash == BANCO)
    inn = next(i for i, e in enumerate(e_n) if e.name_hash == BANCO)
    ok(io == inn == 21900, "el banco sigue en el indice %d" % inn)
    bo, bn = e_o[io], e_n[inn]
    ok(bn.offset == bo.offset, "el banco no se ha movido: offset 0x%x" % bn.offset)
    delta = os.path.getsize(fd_new) - os.path.getsize(fd_orig)
    ok(delta > 0 and os.path.getsize(fd_new) == os.path.getsize(fd_orig) + delta,
        "el fdata crece %d B (%d -> %d)" % (delta, os.path.getsize(fd_orig),
                                            os.path.getsize(fd_new)))
    ok(bn.entry_size > bo.entry_size, "ranura ampliada: entry_size %d -> %d (+%d), "
       "comprimido %d -> %d" % (bo.entry_size, bn.entry_size, bn.entry_size - bo.entry_size,
                                bo.compressed_size, bn.compressed_size))
    sig = (bn.offset + bn.entry_size + 15) & ~15
    ok(e_n[inn + 1].offset == sig,
        "la siguiente entrada empieza en align16(banco=0x%x)=0x%x" % (bn.offset + bn.entry_size, sig))
    relleno = sig - (bn.offset + bn.entry_size)
    with open(fd_new, "rb") as fh:
        fh.seek(bn.offset + bn.entry_size)
        ok(set(fh.read(relleno)) <= {0},
           "relleno de alineacion tras el banco (%d B) a cero" % relleno)
    ok([x.offset for x in e_n[:inn]] == [x.offset for x in e_o[:io]],
        "las %d entradas anteriores al banco no se han movido" % inn)
    ok([(x.name_hash, x.entry_size, x.compressed_size) for x in e_n[:inn]]
       == [(x.name_hash, x.entry_size, x.compressed_size) for x in e_o[:io]],
       "ni han cambiado de forma")
    ok(sha_tramo(fd_orig, 0, bo.offset) == sha_tramo(fd_new, 0, bn.offset),
        "bytes [0, 0x%x) identicos al dump" % bo.offset)
    despues_o, despues_n = e_o[io + 1:], e_n[inn + 1:]
    ok(len(despues_o) == len(despues_n) == 29, "29 entradas de detras")
    ok(all(n.offset == o.offset + delta for o, n in zip(despues_o, despues_n)),
        "las 29 de detras desplazadas exactamente +%d B" % delta)
    ok(all(n.entry_size == o.entry_size and n.name_hash == o.name_hash
           for o, n in zip(despues_o, despues_n)),
       "las 29 conservan name_hash y entry_size")
    fin_o = e_o[-1].offset + e_o[-1].entry_size
    ok(fin_o == os.path.getsize(fd_orig), "el dump acaba en la ultima entrada (%d)" % fin_o)
    ok(sha_tramo(fd_orig, bo.end_offset, fin_o) == sha_tramo(fd_new, bn.end_offset, fin_o + delta),
        "bytes desde el fin del banco hasta EOF: identicos desplazados +%d" % delta)
    banco_n = fdata.read_entry_from(fd_new, bn)
    sb = snd.parse(banco_n)
    ok(len(sb.streams) == 145 + 30 and len(sb.chunks) == 312 + 60,
        "banco derivado: %d streams, %d chunks" % (len(sb.streams), len(sb.chunks)))
    ok(sb.audio_id == 0x3CDC3E84, "audio_id 0x%08X" % sb.audio_id)
    nuevos = [s for s in sb.streams if not (0 <= s.chunk_offset < len(banco_n))
              or s.external][-30:]
    ok(all(s.external for s in nuevos) and len(nuevos) == 30,
        "los 30 streams nuevos son externos (apuntan al srst)")
    # recompresion del banco derivado: cabe exacto en la ranura nueva
    repack = json.load(open(os.path.join(os.path.dirname(pack), "construccion-demo.json"),
                            encoding="utf-8"))
    ok(bn.compressed_size >= len(fdata.blob_minimo(banco_n)[1]),
        "el blob minimo del payload (%d B, nivel %d) cabe en la ranura nueva (%d B)"
        % (len(fdata.blob_minimo(banco_n)[1]), fdata.blob_minimo(banco_n)[0], bn.compressed_size))
    esperado_slot = 19180
    ok(bo.compressed_size == esperado_slot, "ranura de partida del dump: %d B" % bo.compressed_size)

    # ---------------- 2. root.rdb ----------------
    print("\n== 2. root.rdb derivado ==")
    r_o = rdb.leer(rdb_orig)
    r_n = rdb.leer(rdb_new)
    ok(len(r_o) == len(r_n) == 65017, "mismas entradas: %d / %d" % (len(r_o), len(r_n)))
    idx6 = [e for e in r_n if e.fdata_index == 6]
    ok(len(idx6) == 21936, "bundle 6: %d entradas en rdb (21.930 casan con el fdata)" % len(idx6))
    fdata_idx = {e.name_hash: e for e in e_n}
    mal_off = [e.name_hash for e in idx6
               if e.name_hash in fdata_idx and e.fdata_offset != fdata_idx[e.name_hash].offset]
    ok(not mal_off, "fdata_offset de las 21.930 entradas del bundle 6 = offset real en el fdata derivado"
       + ("" if not mal_off else " (mal: %d, p.ej. 0x%08x)" % (len(mal_off), mal_off[0])))
    mal_off2 = [e.name_hash for e in idx6
                if e.name_hash in fdata_idx and e.entry_off != fdata_idx[e.name_hash].entry_size]
    ok(not mal_off2, "entry_off de las 21.930 = entry_size del fdata derivado"
       + ("" if not mal_off2 else " (mal: %d, p.ej. 0x%08x)" % (len(mal_off2), mal_off2[0])))
    mal_fs = [e.name_hash for e in idx6
              if e.name_hash in fdata_idx
              and e.file_size != fdata_idx[e.name_hash].uncompressed_size]
    ok(not mal_fs, "file_size de las 21.930 = uncompressed_size del fdata derivado"
       + ("" if not mal_fs else " (mal: %d)" % len(mal_fs)))
    rb = next(e for e in r_n if e.name_hash == BANCO)
    ok(rb.fdata_offset == bn.offset and rb.entry_off == bn.entry_size
       and rb.file_size == bn.uncompressed_size,
       "entrada del banco en rdb: fdata_offset 0x%x, entry_off %d, file_size %d = derivado"
       % (rb.fdata_offset, rb.entry_off, rb.file_size))
    ro_b = next(e for e in r_o if e.name_hash == BANCO)
    ok(rb.file_size > ro_b.file_size and rb.entry_off > ro_b.entry_off,
        "banco en rdb: file_size %d -> %d, entry_off %d -> %d"
        % (ro_b.file_size, rb.file_size, ro_b.entry_off, rb.entry_off))
    # desplazadas: su fdata_offset en rdb cambio justo +delta
    mov_o = {e.name_hash: e.fdata_offset for e in r_o if e.fdata_index == 6}
    mov_n = {e.name_hash: e.fdata_offset for e in r_n if e.fdata_index == 6}
    movidas = [h for h in mov_n if mov_n[h] != mov_o.get(h)]
    ok(len(movidas) == 29 and all(mov_n[h] == mov_o[h] + delta for h in movidas),
        "en rdb cambian de fdata_offset exactamente las 29 desplazadas (+%d B)" % delta)
    ok(set(movidas) == {o.name_hash for o in despues_o},
        "y son las mismas 29 entradas")
    # srst en rdb
    rs_o = next(e for e in r_o if e.name_hash == SRST_H)
    rs_n = next(e for e in r_n if e.name_hash == SRST_H)
    tam_srst = os.path.getsize(srst_new)
    cab = open(srst_new, "rb").read(56)
    pay_srst = struct.unpack_from("<Q", cab, 24)[0]
    ok(tam_srst - 56 == pay_srst, "srst derivado: %d B, payload_size u64 %d = tamano-56"
       % (tam_srst, pay_srst))
    ok(rs_n.file_size == pay_srst and rs_n.entry_off == tam_srst and rs_n.magia_cola == 0x0C01,
        "srst en rdb: file_size=%d, size_in_container=%d (External)" % (rs_n.file_size, rs_n.entry_off))
    ok(rs_n.fdata_offset == rs_o.fdata_offset and rs_o.fdata_offset % 16 != 0,
        "el campo opaco de la cola External (0x%08x) queda igual que en el dump "
        "(no es offset de ninguna entrada del fdata: %d%%16=%d)"
        % (rs_o.fdata_offset, rs_o.fdata_offset, rs_o.fdata_offset % 16))
    ok(rs_o.file_size < rs_n.file_size and rs_o.entry_off < rs_n.entry_off,
        "srst en rdb crece: file_size %d -> %d, size_in_container %d -> %d"
        % (rs_o.file_size, rs_n.file_size, rs_o.entry_off, rs_n.entry_off))
    # solo cambian los bytes declarados del rdb
    b_o = open(rdb_orig, "rb").read()
    b_n = open(rdb_new, "rb").read()
    ok(len(b_o) == len(b_n), "rdb del mismo tamano (%d B)" % len(b_n))
    dif = [i for i, (x, y) in enumerate(zip(b_o, b_n)) if x != y]
    rangos = []
    for e in (rb, ro_b):
        rangos += [(e.offset + 24, e.offset + 32), (e.offset + e.entry_size - 7,
                                                    e.offset + e.entry_size - 3)]
    rangos += [(rs_n.offset + 24, rs_n.offset + 32),
               (rs_n.offset + rs_n.entry_size - 13 + 6, rs_n.offset + rs_n.entry_size - 13 + 10)]
    for h in movidas:
        e = next(x for x in r_n if x.name_hash == h)
        rangos.append((e.offset + e.entry_size - 11, e.offset + e.entry_size - 7))
    fuera = [i for i in dif if not any(a <= i < b for a, b in rangos)]
    ok(not fuera and len(dif) > 0,
        "solo cambian %d bytes, todos en los campos declarados (2 del banco + 2 del srst + 29 fdata_offset)"
        % len(dif))
    # el resto de entradas del rdb, identicas campo a campo
    iguales = sum(1 for a, b in zip(r_o, r_n) if a == b)
    ok(iguales == 65017 - 1 - 29 - 1,
        "entradas del rdb identicas campo a campo: %d (las demas: banco, srst y 29 desplazadas)"
        % iguales)

    # ---------------- 3. srst ----------------
    print("\n== 3. srst 0x272c6efb derivado ==")
    s_o, d_o = srst.read(srst_orig)
    s_n = srst.parse(open(srst_new, "rb").read())
    ok(len(s_n.tracks) == 145 + 30, "pistas: %d" % len(s_n.tracks))
    ok([t.sound_id for t in s_n.tracks[:145]] == [t.sound_id for t in s_o.tracks],
        "las 145 vanilla conservan sound_id y orden")
    h0 = s_o.prefix + s_o.tracks[0].chunk_offset
    ok(sha_tramo(srst_orig, h0, len(d_o)) == sha_tramo(srst_new, h0, len(d_o)),
        "sus datos (desde la primera pista hasta EOF del dump) identicos byte a byte")
    dur_nueva = sum(t.num_samples / float(t.sample_rate) for t in s_n.tracks[145:])
    b_s = (tam_srst - len(d_o)) / dur_nueva if dur_nueva else 0
    print("  info  %d pistas nuevas, %.1f s, srst %d -> %d B (+%d B) = %.0f B/s (%.1f kbps)"
          % (30, dur_nueva, len(d_o), tam_srst, tam_srst - len(d_o), b_s, b_s * 8 / 1000.0))
    libre = 0xFFFFFFFF - tam_srst
    print("  info  cupo u32 hasta 4 GiB: %d B libres = %.1f h de audio a ese ritmo"
          % (libre, libre / b_s / 3600.0 if b_s else 0))
    ok(all(t.sound_id == v["cue_id"] for t, v in zip(s_n.tracks[145:],
       [v for d in cons["discos"] for v in d["versiones"]])),
       "los sound_id de las 30 nuevas = sus cue_id de #23")

    print("\n== resumen ==")
    print("checks: %d ; fallos: %d" % (checks, len(fallos)))
    for f in fallos:
        print("  FALLO: %s" % f)
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
