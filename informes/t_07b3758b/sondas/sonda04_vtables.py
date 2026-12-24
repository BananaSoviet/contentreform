# -*- coding: utf-8 -*-
"""t_07b3758b sonda 4 — vtables de clase de tabla en `main` 3.0.0.

Solo lectura de build/t_308c246b/nso300. Busca:
  1) alrededor de la vtable conocida de #1227 (0x340fd20) en data: punteros
     y cadenas (RTTI?) que delaten nombres de clase.
  2) funciones stub `mov w0,#imm; ret` en text.bin cuyos inmediatos caigan en
     0..12897: candidatas a "indice de tabla de esta clase".
  3) si hay punteros a esas funciones en data/rodata (vtables).
"""
from __future__ import annotations

import collections
import json
import os
import struct

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")

seg = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
print("build_id", seg.get("build_id"))
BASE = {}
DATA = {}
for s in seg["segments"]:
    print("  %-6s base=%#x size=%d" % (s["name"], s["base"], s["size"]))
    BASE[s["name"]] = s["base"]
    DATA[s["name"]] = open(os.path.join(NSO, s["name"] + ".bin"), "rb").read()


def va_de(nombre, off):
    return BASE[nombre] + off


def leer(va, n):
    for nombre in ("text", "rodata", "data"):
        b = BASE[nombre]
        d = DATA[nombre]
        if b <= va < b + len(d):
            o = va - b
            return d[o:o + n], nombre, o
    return b"", None, None


def cadena_en(va, maxn=80):
    b, nombre, off = leer(va, maxn)
    if not b:
        return None
    fin = b.find(b"\x00")
    if fin <= 0 or fin > 60:
        return None
    t = b[:fin]
    if all(32 <= c < 127 for c in t):
        return t.decode("ascii")
    return None


VT = 0x340fd20
print("\n== alrededor de la vtable #1227 @ %#x ==" % VT)
for delta in range(-0x20, 0x68, 8):
    b, nombre, off = leer(VT + delta, 8)
    v = int.from_bytes(b, "little")
    extra = ""
    if nombre in ("data", "rodata") and v > 0x100000:
        s = cadena_en(v)
        if s:
            extra = "  str=%r" % s
        else:
            # ?puntero a text?
            b2, n2, _ = leer(v, 8)
            if n2 == "text":
                extra = "  (puntero a text)"
    print("  %+#06x: %#018x%s" % (delta, v, extra))

# strings en data alrededor de la vtable
for nombre in ("data", "rodata"):
    d = DATA[nombre]
    b = BASE[nombre]
    lo = max(0, (VT - b) - 0x400) if b <= VT < b + len(d) else None
print("\n== vtables candidatas: punteros a text cuya funcion empieza con mov w0,#imm ==")

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM

md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
text = DATA["text"]
tbase = BASE["text"]
# indexar todos los punteros de 8 B de data y rodata que caen en text
punt_texto = collections.defaultdict(list)
for nombre in ("data", "rodata"):
    d = DATA[nombre]
    b = BASE[nombre]
    for off in range(0, len(d) - 7, 4):
        v = struct.unpack_from("<Q", d, off)[0]
        if tbase <= v < tbase + len(text):
            punt_texto[v].append((nombre, b + off))

print("punteros (u64 alineados a 4) a text desde data/rodata: %d valores unicos"
      % len(punt_texto))


def stub_id(va):
    """Si en va hay `mov w0,#imm; ret` (o similar de 1-3 instrucciones), devuelve imm."""
    off = va - tbase
    if off < 0 or off + 12 > len(text):
        return None
    ins = list(md.disasm(text[off:off + 16], va))[:4]
    if not ins:
        return None
    # aceptar movz/mov w0,#imm seguido de ret (o con instrucciones neutras)
    for k, i in enumerate(ins):
        if i.mnemonic == "mov" and i.op_str.startswith("w0, #"):
            try:
                imm = int(i.op_str.split("#")[1], 0)
            except ValueError:
                return None
            # debe acabar en ret en <=2 instrucciones
            rest = [x.mnemonic for x in ins[k + 1:k + 3]]
            if "ret" in rest:
                return imm
            return None
        if k > 1:
            break
    return None


tabla_ids = {}
ejemplos = []
for va, donde in punt_texto.items():
    imm = stub_id(va)
    if imm is not None and 0 <= imm <= 13000:
        tabla_ids.setdefault(imm, []).append((va, donde))
print("valores imm 0..13000 en stubs mov w0,#imm;ret referenciados: %d" % len(tabla_ids))

# ?estan los ids conocidos?
conocidos = [0, 23, 40, 41, 42, 43, 44, 45, 46, 47, 48, 69, 537, 1097, 1227]
print("de los ids conocidos, con stub:", [k for k in conocidos if k in tabla_ids])

# interseccion con records64
import sys
sys.path.insert(0, RAIZ)
from pokopia.tables import censo300  # noqa: E402
r64 = {r[0] for r in censo300.RECORDS64}
inter = sorted(r64 & set(tabla_ids))
print("records64 con stub de indice: %d de %d" % (len(inter), len(r64)))
print("primeros 40:", inter[:40])
print("ids con stub totales: min %d max %d" % (min(tabla_ids), max(tabla_ids)))

# muestra de stubs con sus referencias
for k in list(sorted(tabla_ids))[:10]:
    print("  id=%-5d stub=%#x refs=%s" % (k, tabla_ids[k][0][0],
          [(n, hex(a)) for n, a in tabla_ids[k][0][1]][:3]))
with open(os.path.join(AQUI, "sonda04_stubs.json"), "w", encoding="utf-8") as fh:
    json.dump({str(k): [v[0][0], [[n, a] for n, a in v[0][1]]] for k, v in tabla_ids.items()}, fh)
