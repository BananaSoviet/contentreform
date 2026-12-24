"""Busca constantes u32 (FNV-1a de nombres de panes) en main 3.0.0: literales
en data/rodata y secuencias movz+movk en text."""
import os
import struct

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
BASE = 0x7100000000
t = open(os.path.join(NSO, "text.bin"), "rb").read()
rod = open(os.path.join(NSO, "rodata.bin"), "rb").read()
dat = open(os.path.join(NSO, "data.bin"), "rb").read()
RO_BASE = 0x2890000
DA_BASE = 0x3394000

CAND = {
    "0200_prt_itemcolor_base": 0x38E86E51,
    "Win_0200_prt_itemcolor_base": 0xC658DDF8,
    "0200_prt_editing_pattern": 0xB43BE9A0,
    "0300_base_skilllist": 0x45492ABE,
    "0300_base_title_skilllist": 0x89A27DEF,
    "CL_0400_parts_btn_dyeing_0000": 0x3B4DAE69,
    "CL_0000_parts_tab_caption": 0xE3D53353,
    "itemcolor_base": 0x49499BFF,
}

n = len(t) // 4
w = struct.unpack("<%dI" % n, t[: n * 4])

for name, c in CAND.items():
    lo = c & 0xFFFF
    hi = c >> 16
    raw = struct.pack("<I", c)
    print("== %s 0x%08x" % (name, c))
    print("   literal LE rodata=%s data=%s" % (
        [hex(RO_BASE + i) for i in [rod.find(raw)] if i >= 0],
        [hex(DA_BASE + i) for i in [dat.find(raw)] if i >= 0]))
    hits = []
    for i in range(n):
        ins = w[i]
        # movz 32/64: sf 10 100101 hw imm16 rd
        if (ins & 0x7F800000) == 0x52800000:
            hw = (ins >> 21) & 3
            if hw != 0 or (ins & 0xFFFF) != lo:
                continue
            sf = ins >> 31
            rd = ins & 0x1F
            ok = (hi == 0)
            for k in range(1, 8):
                if i + k >= n:
                    break
                w2 = w[i + k]
                if (w2 & 0x7F800000) == 0x72800000 and (w2 >> 31) == sf and ((w2 >> 21) & 3) == 1 and (w2 & 0x1F) == rd:
                    if (w2 & 0xFFFF) == hi:
                        ok = True
                    break
                # otro movz/mov al mismo registro rompe la construccion
                if (w2 & 0x1F) == rd and ((w2 & 0x7F800000) in (0x52800000, 0x72800000)):
                    break
            if ok:
                hits.append((i * 4, sf, rd))
    for off, sf, rd in hits:
        print("   text movz@0x%x sf=%d rd=w%d" % (off, sf, rd))
    print("   total text=%d" % len(hits))
