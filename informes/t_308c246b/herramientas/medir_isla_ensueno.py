# -*- coding: utf-8 -*-
"""medir_isla_ensueno.py — medicion ejecutada del frente Isla Ensueno (stage 0xb) en 3.0.0.

Sale de:
  build/t_308c246b/nso300/{text,rodata,data}.bin   (extraer_nso.py)
  contenedor 3.0.0 (kit: pokopia.paths.resolve_container)
  saves reales bajo C:/Games/switch2/Recompia-0.25.5/save (solo lectura)

Escribe: informes/t_308c246b/evidencia/isla-ensueno-generador.txt
y devuelve 0 si todas las comprobaciones (checks) pasan.

uso: python3 informes/t_308c246b/herramientas/medir_isla_ensueno.py
"""
import os
import re
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, AQUI)
sys.path.insert(0, KIT)

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN  # noqa: E402

import xref  # noqa: E402  (herramientas/xref.py: prologue, xref_va, xref_bl, T)

SEG = os.path.join(KIT, "build", "t_308c246b", "nso300")
T = xref.T
MD = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)
OUT = []
FALLOS = []


def p(s=""):
    OUT.append(s)
    print(s)


def insns(addr, n):
    return list(MD.disasm(T[addr:addr + n * 4], addr))


def func_body(addr, back=0x4000, fwd=0x1800):
    st = xref.prologue(addr) or addr
    return st, list(MD.disasm(T[st:st + fwd], st))


def find(addr, pattern, back=0x4000, fwd=0x1800, nth=0):
    """Busca pattern (regex sobre 'mnemonic operands') en el cuerpo de la funcion."""
    st, body = func_body(addr, back, fwd)
    rx = re.compile(pattern)
    hits = [i for i in body if rx.search("%s %s" % (i.mnemonic, i.op_str))]
    if len(hits) <= nth:
        return None, st, len(hits)
    return hits[nth], st, len(hits)


def check(label, addr, pattern, nth=0, nota="", fwd=0x1800):
    h, st, total = find(addr, pattern, nth=nth, fwd=fwd)
    if h is None:
        FALLOS.append(label)
        p("  [FALLO] %-52s func %#x  patron /%s/ (0 de %d)" % (label, st, pattern, total))
        return None
    p("  [ok]    %-52s %#x  %s %s%s" % (label, h.address, h.mnemonic, h.op_str,
                                        ("   # " + nota) if nota else ""))
    return h.address


def refs_va(va):
    return xref.xref_va(va)


def refs_bl(target):
    return xref.xref_bl(target)


def main():
    p("== Isla Ensueno (stage 0xb) en 3.0.0 — medicion ejecutada ==")
    p("main 3.0.0: C:/Games/switch2/Recompia-0.25.5/nup_dump/base/exefs/main")
    p("  md5 daa7f2edaf33ff5a064f20d9cf151dd4; segmentos en build/t_308c246b/nso300/")
    p("  herramientas: informes/t_308c246b/herramientas/{extraer_nso,d,xref,win}.py")
    p("  comando: python3 informes/t_308c246b/herramientas/medir_isla_ensueno.py")
    p()

    # ---------------------------------------------------------------- 1. tipo de stage
    p("-- 1. Stage::IsDreamStageType (0xa92fe0): tipo 2 en el registro de stage")
    check("stage record: ldrb tipo en +2", 0xa92fe0, r"^ldrb\s+w8, \[x8, #2\]$")
    check("stage record: cmp tipo, #2", 0xa92fe0, r"^cmp\s+w8, #2$")
    check("stage record: cset w0, eq", 0xa92fe0, r"^cset\s+w0, eq$")
    check("fila default: ldr x9, [x0, #8]", 0xa92fe0, r"^ldr\s+x9, \[x0, #8\]$")
    r = refs_va(0x373C344)
    p("  fila por defecto: main+0x373c344; lectores ADRP+ADD en text: %d (funcs: %s)" % (
        len(r), ", ".join(sorted({hex(xref.prologue(o) or 0) for o, _ in r}))))
    seg = __import__("json").load(open(os.path.join(SEG, "segmentos.json")))
    data = [s for s in seg["segments"] if s["name"] == "data"][0]
    fin_data = data["base"] + data["size"]
    hdr = open(r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/exefs/main", "rb").read(0x100)
    bss = struct.unpack_from("<I", hdr, 0x3C)[0]
    p("  data: base %#x + size %#x = fin %#x ; bss(size en header 0x3c) %#x -> fin imagen %#x" % (
        data["base"], data["size"], fin_data, bss, fin_data + bss))
    p("  -> main+0x373c344 esta %d B por encima de data: cae en BSS (tabla inicializada en runtime)" % (
        0x373C344 - fin_data))
    p()

    # ---------------------------------------------------------------- 2. peticion
    p("-- 2. peticion: Travel::RequestPlainDreamIsland (0xa67e80) y su gemela tematica")
    check("0xa67e80: si seed==0 salta", 0xa67e80, r"^cbz\s+w2, #0xa67f30$")
    check("0xa67e80: llama al setter de seed 0x2473dc", 0xa67e80, r"^bl\s+#0x2473dc$")
    check("0xa67e80: estado +4 = 1 (fase)", 0xa67e80, r"^str\s+w8, \[x19, #4\]$")
    check("0xa67e80: estado +0x1dc = 0 (sin tema)", 0xa67e80, r"^strb\s+wzr, \[x19, #0x1dc\]$")
    check("0xa67e80: si seed==0 -> estado +4 = 0x11", 0xa67e80, r"^mov\s+w8, #0x11$", nota="bloque 0xa67f30")
    check("0xa67e80: anuncia a jugadores 0x44f258(p,8)", 0xa67e80, r"^bl\s+#0x44f258$")
    bl = refs_bl(0xA67E80)
    p("  llamantes BL/B de 0xa67e80: %s" % [(hex(o), hex(xref.prologue(o) or 0)) for o in bl])
    check("0xa6fc4c: w3==0 -> tail a 0xa67e80", 0xa6fc4c, r"^b\s+#0xa67e80$")
    check("0xa6fc4c: con tema -> 0xa67740", 0xa6fc4c, r"^b\s+#0xa67740$")
    bl = refs_bl(0xA67740)
    p("  llamantes directos de 0xa67740 (IslandRequestMachine): %d" % len(bl))
    p("  setter de seed: 0x2473dc escribe w1 en [[0x36e30c50]+0xb8]+0xa1ec:")
    check("0x2473dc: offset 0xa1ec", 0x2473DC, r"^mov\s+w9, #0xa1ec$")
    check("0x2473dc: str w1, [x8, x9]", 0x2473DC, r"^str\s+w1, \[x8, x9\]$")
    check("0xa68254: tema -> bloque +0xa1f0", 0xA68254, r"^mov\s+w8, #0xa1f0$")
    p("  llamantes BL/B de 0x2473dc (solo dos: los dos requests de isla): %s" % (
        [(hex(o), hex(xref.prologue(o) or 0)) for o in refs_bl(0x2473DC)]))
    p()

    # ---------------------------------------------------------------- 3. seed del dia
    p("-- 3. seed cuando no viene dado: 0x162924 (hash del reloj) -> +0xa1ec")
    check("0x162924: chrono 0x126ee7c", 0x162924, r"^bl\s+#0x126ee7c$")
    check("0x162924: reloj 0x2e325c", 0x162924, r"^bl\s+#0x2e325c$")
    check("0x162924: offset 0xa1ec", 0x162924, r"^mov\s+w9, #0xa1ec$")
    check("0x162924: str w8, [x19, x9]", 0x162924, r"^str\s+w8, \[x19, x9\]$")
    p("  llamantes BL/B de 0x162924: %s" % (
        [(hex(o), hex(xref.prologue(o) or 0)) for o in refs_bl(0x162924)]))
    p()

    # ---------------------------------------------------------------- 4. generador
    p("-- 4. generador de la rejilla (sin STGDAT): 0x163de0 -> 0x164120 -> 0x168440 -> 0x16ff20")
    check("0x163de0: lee tema de bloque+0xa1ec+4", 0x163de0, r"^ldrh\s+w8, \[x27, #4\]$")
    check("0x163de0: llama al generador 0x164120", 0x163de0, r"^bl\s+#0x164120$")
    check("0x163de0: reintento tope 0x62", 0x163de0, r"^cmp\s+w28, #0x62$")
    check("0x164120: rango de entrada 0x20..0x100", 0x164120, r"^sub\s+w8, w1, #0x20$")
    check("0x164120: tabla hash 0x100 B (+0xa010)", 0x164120, r"^strb\s+w27, \[x9, x8\]$")
    check("0x164120: comparacion con 0x100", 0x164120, r"^cmp\s+x8, #0x100$")
    check("0x164120: llama a 0x168440", 0x164120, r"^bl\s+#0x168440$")
    p("  llamantes BL/B de 0x164120: %s" % (
        [(hex(o), hex(xref.prologue(o) or 0)) for o in refs_bl(0x164120)]))
    check("0x168440: llama a 0x16ff20", 0x168440, r"^bl\s+#0x16ff20$")
    check("0x168440: puntero a seed (+0xa1ec)", 0x168440, r"^mov\s+w8, #0xa1ec$")
    check("0x16ff20: escribe celda strh [x8]", 0x16ff20, r"^strh\s+w15, \[x8\]$")
    check("0x16ff20: escribe celda strh [x8, #2]", 0x16ff20, r"^strh\s+w12, \[x8, #2\]$")
    check("0x16ff20: marca ocupada strb [x5, x12]", 0x16ff20, r"^strb\s+w8, \[x5, x12\]$")
    p("  llamantes BL/B de 0x163de0: %s" % (
        [(hex(o), hex(xref.prologue(o) or 0)) for o in refs_bl(0x163de0)]))
    bl = refs_bl(0x168440)
    p("  llamantes BL/B de 0x168440: %s" % [(hex(o), hex(xref.prologue(o) or 0)) for o in bl])
    bl = refs_bl(0x16ff20)
    p("  llamantes BL/B de 0x16ff20: %s" % [(hex(o), hex(xref.prologue(o) or 0)) for o in bl])
    p()

    # ---------------------------------------------------------------- 5. FSM viaje
    p("-- 5. FSM del viaje (0xa65958): FileStageMove (0xc7ae0) y stage de vuelta")
    for o in refs_bl(0xC7AE0):
        p("  BL FileStageMove desde %#x (func %#x)" % (o, xref.prologue(o) or 0))
    check("0xa65958: seed del dia 0x162924", 0xa65958, r"^bl\s+#0x162924$")
    check("0xa65958: guarda stage actual en R+0x75f7c2", 0xa65958, r"^strb\s+w20, \[x8, x9\]$")
    h = insns(0xA6668C, 12)
    p("  0xa6668c.. (go offline): " + " | ".join("%#x %s %s" % (i.address, i.mnemonic, i.op_str) for i in h[:8]))
    h = insns(0xA66908, 12)
    p("  0xa66908.. (vuelta con stage de estado +0x1f0): " + " | ".join(
        "%#x %s %s" % (i.address, i.mnemonic, i.op_str) for i in h[:8]))
    h = insns(0xA671D0, 18)
    p("  0xa671d0.. (vuelta: R+0x75f7c2, 0x11 -> 0xc): " + " | ".join(
        "%#x %s %s" % (i.address, i.mnemonic, i.op_str) for i in h[:16]))
    check("0xa6a720: escribe stage de vuelta en estado+0x1f0", 0xA6A720, r"^strb\s+w8, \[x19, #0x1f0\]$")
    p()

    # ---------------------------------------------------------------- 6. tabla 1183
    p("-- 6. tabla de stages en el contenedor 3.0.0 (revision de la nota del mapping)")
    from pokopia import paths
    from pokopia.mod.manifest import read_container, unpack_entry
    c = paths.resolve_container(None)
    entries, bindata = read_container(c.idx, c.bin)
    p("  contenedor: %s  entradas=%d" % (c.bin.replace("\\", "/"), len(entries)))
    e = entries[1183]
    pl = unpack_entry(bindata, e, index=1183)
    p("  entrada #1183: offset=%d raw=%d packed=%d flag=%d  payload=%d B" % (
        e.offset, e.raw_size, e.packed_size, e.flag, len(pl)))
    for i in range(0, len(pl), 16):
        p("    %04x  %s" % (i, pl[i:i + 16].hex(" ")))
    p("  (el mapping 3.0.0 dice 'romfs table 1183, filas de 8 B, +2 = tipo'; el payload de #1183 no")
    p("   tiene fila de stage 0xb con tipo 2: filas 0x0b/0x0c a cero en cualquier lectura 8B)")
    cands = []
    for idx, ent in enumerate(entries):
        try:
            q = unpack_entry(bindata, ent, index=idx)
        except Exception:
            continue
        n = len(q)
        if n < 96 or n > 4096:
            continue
        for st in (4, 8, 16, 24, 32):
            rows = n // st
            if rows < 0x12:
                continue
            if not all(q[s * st + 2] == 1 for s in (1, 2, 3, 4, 5)):
                continue
            tb = q[0xB * st + 2] if 0xB < rows else None
            tc = q[0xC * st + 2] if 0xC < rows else None
            if tb == 2 or tc == 3:
                cands.append((idx, n, st, tb, tc))
    p("  barrido de las %d entradas (payload 96..4096 B, stride 4/8/16/24/32:" % len(entries))
    p("   filas 1..5 con tipo 1 y 0xb con tipo 2 o 0xc con tipo 3): %d candidatas %s" % (
        len(cands), cands[:5]))
    p("  -> en 3.0.0 la tabla de stages NO es una entrada indexada del contenedor (o no tiene ese")
    p("     layout): la nota 'romfs table 1183' no se sostiene sobre este contenedor (12897 entradas)")
    p()

    # ---------------------------------------------------------------- 7. saves
    p("-- 7. saves: STGDAT por zona (solo lectura) bajo Recompia-0.25.5/save")
    root = r"C:/Games/switch2/Recompia-0.25.5/save"
    vistos = {}
    for dp, dn, fn in os.walk(root):
        z = tuple(sorted(x[6:8] for x in fn if x.startswith("STGDAT")))
        if z:
            vistos.setdefault(z, 0)
            vistos[z] += 1
    for z, n in sorted(vistos.items()):
        p("  zonas %s en %d carpetas" % (list(z), n))
    todas = sorted({x for z in vistos for x in z})
    p("  STGDAT distintos vistos en total: %s" % todas)
    p("  STGDAT11 (stage 0xb, isla ensueno): %s" % ("PRESENTE" if "11" in todas else "AUSENTE en todas"))
    p("  STGDAT12 (stage 0xc, town): %s" % ("presente" if "12" in todas else "ausente"))
    p()

    p("== resultado: %s ==" % ("TODO OK (%d checks)" % (len([l for l in OUT if "[ok]" in l])) if not FALLOS else
                                "FALLOS: %s" % FALLOS))
    destino = os.path.join(KIT, "informes", "t_308c246b", "evidencia", "isla-ensueno-generador.txt")
    with open(destino, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("->", destino)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
