#!/usr/bin/env python3
"""q4 (solo lectura): resumen de los discos por grupo de contenido (+42 de items)
en 3.0.0 y 2.0.1a, con su rastro completo: #537 (ordinales/versiones), #23 (cues),
srst (pista), bancos de audio de 0x05d525ae.fdata, #69 (celdas) y #1227 (sets).
Compara la 'obtenibilidad' (celdas #69 + sets #1227 + srst) de los discos del
DLC contra los base: mismo esquema, no trato especial."""
from __future__ import annotations
import os, struct, sys
from collections import Counter
KIT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, KIT)
from pokopia import fdata, snd, srst
from pokopia.container import ktgl
from tools.mixtapes.inventario import cargar
ROM3 = "C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
ROM2 = "C:/Proyectos/dev/" + "Switch2/Pokopia_v2.0.1a/updates/655360/romfs"
BANCOS = (0xB02FE669, 0x1E474A88, 0x3A160928, 0x38602648, 0x0A00E0E7)

def srst_idx(romfs):
    d = os.path.join(romfs, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "data")
    idx = {}; per = []
    for fn in sorted(os.listdir(d)):
        try:
            s, _ = srst.read(os.path.join(d, fn))
        except Exception:
            continue
        per.append((fn, len(s.tracks)))
        for k, t in enumerate(s.tracks, 1):
            idx[t.sound_id] = (fn, k)
    return idx, per

def resumen(romfs, bn):
    inv = cargar(romfs)
    ents = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX")); blob = ktgl.read_file(os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: ktgl.unpack_entry(blob, ents[i], i)
    it = {d.row: bytes(inv.blobs[inv.items_id][64+inv.item_stride*d.row:64+inv.item_stride*(d.row+1)]) for d in inv.discos}
    idx, per = srst_idx(romfs)
    grups = {}
    for d in inv.discos:
        grups.setdefault(it[d.row][42], []).append(d)
    print("== base %s: %d discos; por grupo +42 %s" % (bn, len(inv.discos), {k: len(v) for k, v in sorted(grups.items())}))
    if bn == "3.0.0":
        fd = os.path.join(romfs, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x05d525ae.fdata")
        ids = {}
        for h in BANCOS:
            try:
                e = fdata.find_entry(fd, h); bank = snd.parse(fdata.read_entry_from(fd, e))
                ids[h] = {s.sound_id: (s.index, s.duration, s.external, s.codec) for s in bank.streams}
                print("   banco 0x%08X: %d streams (%d externos)" % (h, len(bank.streams), sum(1 for v in ids[h].values() if v[2])))
            except Exception as exc:
                print("   banco 0x%08X: NO (%s)" % (h, exc))
    for grp in sorted(grups):
        ds = grups[grp]
        cues = [c for d in ds for c in d.cue_rows]
        cids = [struct.unpack_from("<I", inv.blobs[inv.cues_id], 64 + inv.cues_stride*cr)[0] for cr in cues]
        flags = Counter("%#06x" % struct.unpack_from("<H", inv.blobs[inv.cues_id], 64 + inv.cues_stride*cr + 8)[0] for cr in cues)
        srst_hits = sum(1 for c in cids if c and c in idx)
        srst_files = Counter(idx[c][0] for c in cids if c in idx)
        print(" grupo %2d: %d discos | con fila #%s=%d | cues=%d (flags %s) | cues en srst=%d %s | ords=%s"
              % (grp, len(ds), inv.ords_id, sum(1 for d in ds if d.ordinal in inv.ord_rows), len(cues),
                 dict(sorted(flags.items())), srst_hits, dict(sorted(srst_files.items())),
                 sorted({d.ordinal for d in ds})[:3] + (["..."] if len(ds) > 3 else [])))
        if bn == "3.0.0":
            bancos = Counter()
            for c in cids:
                hit = [h for h, m in ids.items() if c in m]
                bancos[tuple(sorted("%08x" % h for h in hit))] += 1
            from pokopia import reparto
            sets = reparto.leer_sets(inv.blobs[1227])
            nset = sum(1 for d in ds if reparto.sets_de_disco(sets, d.row))
            print("           celdas #69=%d en %d discos | sets #1227=%d/%d discos | estaticos=%d | apariencia=%d/%d | bancos=%s"
                  % (sum(len(d.grupos_69) for d in ds), sum(1 for d in ds if d.grupos_69),
                     nset, len(ds), sum(1 for d in ds if d.estatico),
                     sum(1 for d in ds if d.apariencia), len(ds), dict(bancos)))
            for d in sorted(ds, key=lambda x: x.row):
                print("      fila %4d ord %2d ni %4d celdas#69 %s sets#1227 %s estatico %s cues %d ES=%r EN=%r"
                      % (d.row, d.ordinal, d.name_index, d.grupos_69,
                         reparto.sets_de_disco(sets, d.row)[:4], d.estatico, len(d.cue_rows), d.nombre_es, d.nombre_en))
        else:
            for d in sorted(ds, key=lambda x: x.row)[:3]:
                print("      fila %4d ord %2d ni %4d cues %d ES=%r" % (d.row, d.ordinal, d.name_index, len(d.cue_rows), d.nombre_es))
        if grp == 1 and bn == "3.0.0":
            pass
    print("   srst del dump:", per)

if __name__ == "__main__":
    resumen(ROM3, "3.0.0")
    resumen(ROM2, "2.0.1a")
