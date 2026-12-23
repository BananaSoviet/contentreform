# -*- coding: utf-8 -*-
"""Busca vtables de las clases de tabla 40/44/45/46/48 y funciones que devuelven su indice."""
from comun_ee import seg, seg_info, va_leer
import struct
info = seg_info()
print("build_id", info["build_id"])
for s in info["segments"]:
    print(" ", s["name"], hex(s["base"]), s["size"])
text = seg("text"); data = seg("data"); ro = seg("rodata")
bases = {x["name"]: x["base"] for x in info["segments"]}
DA = bases["data"]; RA = bases["rodata"]
# movz w0,#imm ; ret (word1 = 0xd65f03c0)
g = {}
for a in range(0, len(text) - 8, 4):
    w = struct.unpack_from("<I", text, a)[0]
    if (w & 0xFF80001F) == 0x52800000:
        imm = (w >> 5) & 0xFFFF
        if imm in (40, 44, 45, 46, 48) and struct.unpack_from("<I", text, a + 4)[0] == 0xd65f03c0:
            g.setdefault(imm, []).append(a)
print("getters movz w0,#imm;ret:", {k: [hex(x) for x in v] for k, v in g.items()})
for imm, addrs in sorted(g.items()):
    for faddr in addrs:
        for nombre, base, d in (("rodata", RA, ro), ("data", DA, data)):
            pat = struct.pack("<Q", faddr)
            pos = 0
            while True:
                i = d.find(pat, pos)
                if i < 0:
                    break
                pos = i + 1
                va = base + i
                # vtable: +0x48 = puntero a la funcion del indice
                vt = va - 0x48
                if vt < base:
                    continue
                off = vt - base
                q = [struct.unpack_from("<Q", d, off + k * 8)[0] for k in range(12)] \
                    if off + 96 <= len(d) else []
                en_texto = sum(1 for x in q if 0 < x < len(text))
                print("  imm=%d func=%#x %s[%#x] vt=%#x q0..q11=%s (%d en text)" % (
                    imm, faddr, nombre, va, vt, [hex(x) for x in q], en_texto))
