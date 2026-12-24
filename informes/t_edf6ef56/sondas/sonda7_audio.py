#!/usr/bin/env python3
"""t_edf6ef56 sonda 7 — audio: formato de las pistas de disco (srst/srsa) y hueco del banco 0x3a160928."""
from __future__ import annotations
import json, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases, fdata, srst

ROMFS = os.environ.get("ROMFS", "<romfs>")  # export ROMFS=<ruta al romfs de la base 3.0.0>
WS = os.path.dirname(os.path.abspath(__file__))


def main():
    bases.set_active("3.0.0")
    discos = json.load(open(os.path.join(WS, "discos.json"), encoding="utf-8"))["discos"]
    FDATA = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "0x05d525ae.fdata")
    # 1) banco 0x3a160928 en el dump y en el derivado de H0
    for nom, ruta in (("dump", FDATA),
                      ("H0  ", os.path.join(KIT, "build", "guion-h0-disco-3.0.0", "audio", "0x05d525ae.fdata"))):
        for en in fdata.iter_entries(ruta):
            if en.name_hash == 0x3A160928:
                d = {k: getattr(en, k) for k in dir(en) if not k.startswith("_") and not callable(getattr(en, k))}
                print(nom, {k: d[k] for k in sorted(d) if isinstance(d[k], (int, str))})
                break
    # 2) srst del dump: formato de las pistas de los discos
    SRST_FILE = os.path.join(ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "data", "0x272c6efb.file")
    if not os.path.exists(SRST_FILE):
        print("no existe", SRST_FILE, os.listdir(os.path.dirname(SRST_FILE))[:20] if os.path.isdir(os.path.dirname(SRST_FILE)) else "")
        return
    s, data = srst.read(SRST_FILE)
    print("srst 0x272c6efb: %d pistas, payload %d B, fichero %d B" % (len(s.tracks), s.payload_size, len(data)))
    print("  todo el srst: canales", Counter(t.channels for t in s.tracks),
          " hz", Counter(t.sample_rate for t in s.tracks),
          " modo", Counter(t.bitrate_mode for t in s.tracks),
          " codec", Counter(t.codec for t in s.tracks))
    cids_b100 = {c["cue_id"] for x in discos for c in x["cues"].values() if c["flags"] == 0x100}
    cids_all = {c["cue_id"] for x in discos for c in x["cues"].values()}
    by_id = {t.sound_id: t for t in s.tracks}
    hit = [by_id[c] for c in cids_b100 if c in by_id]
    print("  cue_id de discos con flags 0x100:", len(cids_b100), " presentes en este srst:", len(hit))
    if hit:
        print("   canales", Counter(t.channels for t in hit), " hz", Counter(t.sample_rate for t in hit),
              " modo", Counter(t.bitrate_mode for t in hit),
              " dur[%.1f..%.1f]" % (min(t.duration for t in hit), max(t.duration for t in hit)))
        print("   loop_start>0:", sum(1 for t in hit if t.loop_start > 0), "de", len(hit))
        print("   data_size max:", max(t.data_size for t in hit),
              " loop_region==samples-loop_start:",
              sum(1 for t in hit if t.loop_start >= 0 and t.loop_region == (t.num_samples - t.loop_start)))
    inall = [by_id[c] for c in cids_all if c in by_id]
    print("  cue_id de discos (las 3 listas) presentes en este srst:", len(inall), "de", len(cids_all))


if __name__ == "__main__":
    main()
