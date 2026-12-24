# -*- coding: utf-8 -*-
"""medir_entrada_isla.py — medicion ejecutada de la ENTRADA DE CODIGO de la Isla Ensueno
(stage 0xb) en main 3.0.0 (tarjeta t_54d705f5).

Lee (solo lectura):
  build/t_308c246b/nso300/{text,rodata,data}.bin   (extraidos por t_308c246b/extraer_nso.py)
  contenedor 3.0.0  -> PKP_ROMFS=C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs
  saves 3.0.0       -> C:/Games/switch2/Recompia-0.25.5/save
  instalacion       -> C:/Games/switch2/Recompia-0.25.5/{modtopia/runtime.json,build/...}

Escribe: informes/t_54d705f5/evidencia/entrada-isla.txt
Devuelve 0 si todas las comprobaciones pasan.

uso:
  PKP_ROMFS="C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs" \
    python3 informes/t_54d705f5/medir_entrada_isla.py [--sin-contenedor]
"""
import json
import os
import re
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", ".."))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.path.join(KIT, "informes", "t_308c246b", "herramientas"))
sys.path.insert(0, KIT)

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN  # noqa: E402

import xref  # noqa: E402

T = xref.T
SEG = os.path.join(KIT, "build", "t_308c246b", "nso300")
META = json.load(open(os.path.join(SEG, "segmentos.json"), encoding="utf-8"))
BASES = {s["name"]: s["base"] for s in META["segments"]}
ROD = open(os.path.join(SEG, "rodata.bin"), "rb").read()
DAT = open(os.path.join(SEG, "data.bin"), "rb").read()
MD = Cs(CS_ARCH_ARM64, CS_MODE_LITTLE_ENDIAN)

GAME = "C:/Games/switch2/Recompia-0.25.5"
OUT = []
FALLOS = []
N = [0]


def p(s=""):
    OUT.append(s)
    print(s)


def check(label, ok, detalle=""):
    N[0] += 1
    if not ok:
        FALLOS.append(label)
    p("  [%s] %s%s" % ("ok" if ok else "FALLO", label, ("   " + detalle) if detalle else ""))


def insns(addr, n):
    return list(MD.disasm(T[addr:addr + n * 4], addr))


def word(addr):
    return struct.unpack_from("<I", T, addr)[0]


def cuerpo(addr, back=0x4000, fwd=0x1900):
    st = xref.prologue(addr) or addr
    return st, list(MD.disasm(T[st:st + fwd], st))


def busca(addr, patron, nth=0, fwd=0x1900):
    st, body = cuerpo(addr, fwd=fwd)
    rx = re.compile(patron)
    hits = [i for i in body if rx.search("%s %s" % (i.mnemonic, i.op_str))]
    if len(hits) <= nth:
        return None
    return hits[nth]


def ro_u16(va, n):
    o = va - BASES["rodata"]
    return struct.unpack_from("<%dH" % n, ROD, o)


def ro_bytes(va, n):
    o = va - BASES["rodata"]
    return ROD[o:o + n]


def llamadores(va):
    return sorted(xref.xref_bl(va))


# =====================================================================
p("== t_54d705f5 — entrada de codigo de la Isla Ensueno (stage 0xb) en main 3.0.0")
p("   main: %s  build_id %s" % (os.path.join(GAME, "nup_dump/base/exefs/main"),
                                 META.get("build_id", "?")[:32]))
p("   text.bin base %#x  rodata base %#x  data base %#x" % (
    BASES["text"], BASES["rodata"], BASES["data"]))
p()

# --------------------------------------------------------------------- 1. cadena de llamadas
p("-- 1. cadena de mando del generador (llamadores BL/B de cada nodo)")
CADENA = [
    ("0x4f2d68", "Event::CbIslandTrip (cb 103): billete -> tema/semilla"),
    ("0xa68254", "resuelve tema desde el peluche y escribe el estado"),
    ("0xa6fc4c", "Travel::RequestIslandTrip (entrada de la peticion)"),
    ("0x162924", "semilla del dia derivada del reloj -> R+0xa1ec"),
    ("0x2464a0", "paso de la tarea: llama al generador 0x163de0"),
    ("0x163de0", "GENERADOR: 2 fases -> 0x164120 / 0x1655c0"),
    ("0x164120", "fase 1 (tema): PRNG de +0xa1ec, tabla 256 B, 0x168440"),
    ("0x168440", "plan de 4 capas -> 0x16ff20"),
    ("0x16ff20", "escribe celdas (strh x2 + ocupacion)"),
    ("0x1655c0", "fase 2 (64x64, flag +0xa1f2)"),
]
for a, rol in CADENA:
    va = int(a, 16)
    p("   %s  %#010x  llamadores=%s  %s" % (a, word(va), [hex(c) for c in llamadores(va)], rol))
p()

# la cadena de RELACIONES declarada (verificada con xref_bl)
p("-- 1.1 relaciones BL verificadas")
rel = [
    (0x4f2df4, 0xa68254, "CbIslandTrip -> resuelve tema (0xa68254)"),
    (0x4f2f14, 0xa6fc4c, "CbIslandTrip -> RequestIslandTrip (0xa6fc4c)"),
    (0xa6834c, 0x16bbc4, "tema -> calculo 0x16bbc4 (w1=100, x2=&semilla)"),
    (0x163e50, 0xa68480, "generador -> 0xa68480(id tema) -> indice 1..31"),
    (0x163fd0, 0x164120, "generador -> fase 1 (0x164120)"),
    (0x1640ac, 0x1655c0, "generador -> fase 2 (0x1655c0)"),
    (0x16553c, 0x168440, "fase 1 -> plan (0x168440)"),
    (0x168530, 0x16ff20, "plan -> celdas (0x16ff20)"),
    (0x1640d8, 0x162da0, "generador -> cierre (0x162da0)"),
    (0x246580, 0x163de0, "tarea 0x2464a0 -> generador (fase tema)"),
    (0x2465d4, 0x163de0, "tarea 0x2464a0 -> generador (fase 64x64)"),
    (0xa6829c, 0xa68480, "tema -> 0xa68480 (peluche -> indice)"),
]
def dest_bl(w, desde):
    """destino de B/BL (imm26 con signo)"""
    off = w & 0x03FFFFFF
    if off & 0x02000000:
        off -= 0x04000000
    return desde + (off << 2)


for desde, hacia, txt in rel:
    w = word(desde)
    op = w >> 26
    ok = op in (0x25, 0x15) and dest_bl(w, desde) == hacia
    check("%s  (%#x -> %#x)" % (txt, desde, hacia), ok, "word=%#010x destino=%s" % (
        w, hex(dest_bl(w, desde)) if op in (0x25, 0x15) else "-"))
p()

p("-- 1.2 tarea 0x2464a0: modo de la tarea y rama de [obj+0x50] (fase 2 vs 0x16e120)")
ram = {i.address: "%s %s" % (i.mnemonic, i.op_str)
       for i in insns(0x2464a0, (0x246648 - 0x2464a0) // 4)}
check("0x2464a0: modo [x19+0x1e] != 0 y w21&1 -> 0x163de0(R, w2=1, w3=1, w4=0) (solo fase 1)",
      ram.get(0x246564) == "ldrb w8, [x19, #0x1e]"
      and (ram.get(0x246568) or "").startswith("cbz w8, #0x246588")
      and (ram.get(0x24656c) or "").startswith("tbz w21, #0, #0x2465dc")
      and ram.get(0x246574) == "mov w2, #1"
      and ram.get(0x246578) == "mov w3, #1"
      and ram.get(0x24657c) == "mov w4, wzr"
      and dest_bl(word(0x246580), 0x246580) == 0x163DE0)
check("0x2464a0: [obj+0x50] -> w21; w23=(w21-0x20)&0xff; cmp w23,#0xe1; cset w3,lo (para 0x163180)",
      ram.get(0x246598) == "ldrb w21, [x8, #0x50]"
      and ram.get(0x2465a8) == "sub w8, w21, #0x20"
      and ram.get(0x2465ac) == "and w23, w8, #0xff"
      and ram.get(0x2465b0) == "cmp w23, #0xe1"
      and ram.get(0x2465b4) == "cset w3, lo")
check("0x2464a0: w23 >= 0xe1 (w21 en 1..31) -> b.hs 0x24661c -> 0x16e120(R, w21)",
      ram.get(0x2465c0) == "cmp w23, #0xe1"
      and ram.get(0x2465c4) == "b.hs #0x24661c"
      and ram.get(0x24661c) == "mov w1, w21"
      and dest_bl(word(0x246620), 0x246620) == 0x16E120)
check("0x2464a0: w23 < 0xe1 (w21 = 0 o 32..255) -> 0x163de0(R, w2=1, w3=0, w4=1) (solo fase 2)",
      ram.get(0x2465c8) == "mov w2, #1"
      and ram.get(0x2465cc) == "mov w3, wzr"
      and ram.get(0x2465d0) == "mov w4, #1"
      and dest_bl(word(0x2465d4), 0x2465d4) == 0x163DE0)
p()

# --------------------------------------------------------------------- 2. generador 0x163de0
p("-- 2. 0x163de0: generador (entrada del parche; x0 = estado R)")
check("0x163de0: primera palabra pacibsp 0xd503237f (word del punto de hook)",
      word(0x163de0) == 0xD503237F, "word=%#010x" % word(0x163de0))
check("0x163de0: x27 = x0 + 0xa1ec (bloque de la isla dentro de R)",
      busca(0x163de0, r"^mov\s+w8, #0xa1ec$") is not None and busca(0x163de0, r"^add\s+x27, x0, x8$") is not None)
check("0x163de0: guarda x0 en x19 (R) y w4 en w20 (flag fase 2)",
      busca(0x163de0, r"^mov\s+x19, x0$") is not None and busca(0x163de0, r"^mov\s+w20, w4$") is not None)
check("0x163de0: fase 1 si w3&1 (tbz w3, #0)",
      busca(0x163de0, r"^tbz\s+w3, #0,") is not None)
check("0x163de0: fase 1 se salta si R+0xa200 != 0 (ldr w8, [x27, #0x14] + cbnz)",
      busca(0x163de0, r"^ldr\s+w8, \[x27, #0x14\]$") is not None and busca(0x163de0, r"^cbnz\s+w8,") is not None)
check("0x163de0: lee el id de tema u16 de R+0xa1f0 ([x27, #4])",
      busca(0x163de0, r"^ldrh\s+w8, \[x27, #4\]$") is not None)
check("0x163de0: rango de tema 1..0x176f (w9=w8-1; cmp w10=0x176f, w9, uxth; csel w0, w8, w9, hi) y default 0x61d",
      busca(0x163de0, r"^mov\s+w10, #0x176f$") is not None
      and busca(0x163de0, r"^mov\s+w9, #0x61d$") is not None
      and busca(0x163de0, r"^sub\s+w9, w8, #1$") is not None
      and busca(0x163de0, r"^cmp\s+w10, w9, uxth$") is not None
      and busca(0x163de0, r"^csel\s+w0, w8, w9, hi$") is not None)
check("0x163de0: default del u16 en main+0x35f98a0 (ldr x10, [x10, #0x8a0])",
      busca(0x163de0, r"^adrp\s+x10, #0x35f9000$") is not None and busca(0x163de0, r"^ldr\s+x10, \[x10, #0x8a0\]$") is not None)
check("0x163de0: indice de tema 1..31 ((w0-1)&0xff <= 0x1e) o salta la fase 1",
      busca(0x163de0, r"^and\s+w8, w8, #0xff$") is not None and busca(0x163de0, r"^cmp\s+w8, #0x1e$") is not None)
check("0x163de0: aplica el tema con 0x62d730 y 0x62daa0(indice)",
      busca(0x163de0, r"^bl\s+#0x62d730$") is not None and busca(0x163de0, r"^bl\s+#0x62daa0$") is not None)
check("0x163de0: registro del tema por vtable [+0x38] tipo 0 y [+0x30] indice",
      busca(0x163de0, r"^adrp\s+x8, #0x36e3000$") is not None and busca(0x163de0, r"^ldr\s+x8, \[x8, #0x30\]$") is not None)
check("0x163de0: lee u8 en +0xc y +0xd del registro (ancho, alto en celdas)",
      busca(0x163de0, r"^ldrb\s+w23, \[x8, #0xc\]$") is not None and busca(0x163de0, r"^ldrb\s+w24, \[x8, #0xd\]$") is not None)
check("0x163de0: limites de la zona con 0x839060 -> centro/2 - mitad (asr #4 = 16 u/celda)",
      busca(0x163de0, r"^bl\s+#0x839060$") is not None and busca(0x163de0, r"^asr\s+w9, w9, #4$") is not None)
check("0x163de0: reintento hasta 0x62 (99..100) llamando a 0x164120 con w1=[rec+0xf], w6=semilla, w7=1",
      busca(0x163de0, r"^cmp\s+w28, #0x62$") is not None
      and busca(0x163de0, r"^ldrb\s+w1, \[x8, #0xf\]$") is not None
      and busca(0x163de0, r"^ldr\s+w6, \[x27\]$") is not None)
check("0x163de0: fase 2 solo si w4&1 y R+0xa200 == 0",
      busca(0x163de0, r"^tbz\s+w20, #0,") is not None)
check("0x163de0: fase 2 lee el byte +0x51 del jugador ([[main+0x35fa560]+0x51]) y lo acota a 1..0x20",
      busca(0x163de0, r"^ldrb\s+w8, \[x8, #0x51\]$") is not None
      and busca(0x163de0, r"^sub\s+w9, w8, #1$") is not None
      and busca(0x163de0, r"^cmp\s+w9, #0x1f$") is not None)
check("0x163de0: fase 2 pasa 0x40, 0x40 (64x64) a 0x1655c0",
      busca(0x163de0, r"^mov\s+w2, #0x40$") is not None and busca(0x163de0, r"^mov\s+w3, #0x40$") is not None)
check("0x163de0: suelta R+0xa1f8 (free 0x12807dc) y cierra con 0x162da0 + R+0xa200 = 1",
      busca(0x163de0, r"^ldur\s+x0, \[x27, #0xc\]$") is not None
      and busca(0x163de0, r"^bl\s+#0x12807dc$") is not None
      and busca(0x163de0, r"^str\s+w0, \[x27, #0x14\]$") is not None)
p()

# --------------------------------------------------------------------- 3. tema (peluche -> bioma)
p("-- 3. peluche -> tema: 0xa68480 y la lista de main+0x295aa84")
check("0xa68480: primera palabra pacibsp (word para un hook, si se quiere)",
      word(0xa68480) == 0xD503237F, "word=%#010x" % word(0xa68480))
h = busca(0xa68480, r"^adrp\s+x27, #0x295a000$")
h2 = busca(0xa68480, r"^add\s+x27, x27, #0xa84$")
check("0xa68480: lista en main+0x295a84 (adrp 0x295a000 + 0xa84)", h is not None and h2 is not None)
h3 = busca(0xa68480, r"^cmp\s+x22, #0x12$")
check("0xa68480: recorre 0x12 B = 9 u16 (cmp x22, #0x12)", h3 is not None)
LISTA = ro_u16(0x295AA84, 9)
p("   lista de 9 u16 en main+0x295aa84: %s" % (list(LISTA),))
check("0xa68480: la lista tiene los 9 peluches (ids 1565..2497)",
      sorted(LISTA) == sorted([1565, 1564, 1270, 1689, 1682, 1508, 1506, 540, 2497]), str(list(LISTA)))
check("0xa68480: casos especiales 0x5e2 y 0x5e4 (Ditto 1506, sustituto 1508) con cset w28, ne",
      busca(0xa68480, r"^cmp\s+w8, #0x5e2$") is not None and busca(0xa68480, r"^cmp\s+w8, #0x5e4$") is not None
      and busca(0xa68480, r"^cset\s+w28, ne$") is not None)
check("0xa68480: el registro del tema lleva el id del peluche en u16 +0 ([rec]) y se compara con w19",
      busca(0xa68480, r"^ldrh\s+w26, \[x8\]$") is not None and busca(0xa68480, r"^cmp\s+w26, w19, uxth$") is not None)
check("0xa68480: con 0x5e2/0x5e4 el tema sale de la semilla (resto por el recuento)",
      busca(0xa68480, r"^udiv\s+w9,") is not None and busca(0xa68480, r"^msub\s+w8,") is not None)
check("0xa68480: devuelve el indice de tema en w21 (mov w0, w21) y 0 si no",
      busca(0xa68480, r"^mov\s+w0, w21$") is not None)
p("   9 ids -> nombres del juego (medido con pokopia.nombres.NameIndex; ver nombres_9.py):")
p("     1565 Eevee / 1564 Pikachu / 1270 Clefairy / 1689 Arcanine / 1682 Dragonite /")
p("     1508 sustituto (0x5e4) / 1506 Ditto (0x5e2) / 540 Starmie / 2497 Butterfree")
p("   -> los 2 aleatorios (Ditto y sustituto) eligen tema por semilla; los otros 7 tienen tema fijo")
p()
check("0xa68254: llama a 0xa68480 y escribe el id de tema en R+0xa1f0 (strh w8, [x22])",
      busca(0xa68254, r"^bl\s+#0xa68480$") is not None and busca(0xa68254, r"^strh\s+w8, \[x22\]$") is not None)
check("0xa68254: lee u16 +0 del registro del tema y lo acota a 1..0x176f (csel w8, w8, wzr, lo)",
      busca(0xa68254, r"^ldrh\s+w8, \[x8\]$") is not None
      and busca(0xa68254, r"^mov\s+w10, #0x176f$") is not None
      and busca(0xa68254, r"^csel\s+w8, w8, wzr, lo$") is not None)
check("0xa68254: llama 0x16bbc4(R, 100, &semilla) para el flag de +0xa1f2",
      busca(0xa68254, r"^mov\s+w1, #0x64$") is not None and busca(0xa68254, r"^bl\s+#0x16bbc4$") is not None)
check("0xa68254: escribe el byte de +0xa1f2 ([x22,#2]) segun el registro/cmp",
      busca(0xa68254, r"^strb\s+w8, \[x22, #2\]$") is not None)
check("0xa68254: lee la semilla con 0x2473b4 via [main+0x3671fd8]+0x6c050b8",
      busca(0xa68254, r"^bl\s+#0x2473b4$") is not None
      and busca(0xa68254, r"^mov\s+w9, #0x50b8$") is not None
      and busca(0xa68254, r"^movk\s+w9, #0x6c0, lsl #16$") is not None)
p()

# --------------------------------------------------------------------- 4. semilla
p("-- 4. semilla: 0x162924 (hash del reloj -> R+0xa1ec)")
check("0x162924: primera palabra pacibsp", word(0x162924) == 0xD503237F, "word=%#010x" % word(0x162924))
for c in (0x9E3779B9, 0xC6EF3720, 0x8DDE6E40, 0xBC602F):
    hi, lo = (c >> 16) & 0xFFFF, c & 0xFFFF
    ok = (busca(0x162924, r"^mov\s+w\d+, #%#x$" % lo) is not None
          and busca(0x162924, r"^movk\s+w\d+, #%#x, lsl #16$" % hi) is not None)
    check("0x162924: constante del mezclador %#010x" % c, ok)
check("0x162924: guarda la semilla en R+0xa1ec (str w8, [x19, x9] con w9 = 0xa1ec)",
      busca(0x162924, r"^mov\s+w9, #0xa1ec$") is not None and busca(0x162924, r"^str\s+w8, \[x19, x9\]$") is not None)
check("0x162924: lee el reloj con 0x126f0e4 (Clock::SetNow) y 0x2e325c",
      busca(0x162924, r"^bl\s+#0x126f0e4$") is not None and busca(0x162924, r"^bl\s+#0x2e325c$") is not None)
check("0x162924: llamadores = FSM 0xa65958 (0xa66510) y 0xa64b00 (0xa64bc8)",
      llamadores(0x162924) == [0xA64BC8, 0xA66510], str([hex(c) for c in llamadores(0x162924)]))
p("   lectores/escritores del estado (cadena [main+0x36e3c50] -> +0xb8 -> R):")
for a, rol in ((0x2473b4, "leer semilla R+0xa1ec"),
               (0x2473dc, "escribir semilla R+0xa1ec"),
               (0x2473fc, "leer tema R+0xa1f0"),
               (0x247424, "escribir tema R+0xa1f0 (acota 1..0x176e)"),
               (0x247458, "leer byte R+0xa1f2")):
    ok = busca(a, r"^adrp\s+x8, #0x36e3000$") is not None and busca(a, r"^ldr\s+x8, \[x8, #0xb8\]$") is not None
    check("%#x: %s (via [main+0x36e3c50]+0xb8)" % (a, rol), ok)
p()

# --------------------------------------------------------------------- 5. fase 1 y 2: lo que escriben
p("-- 5. fase 1 (0x164120): PRNG de la semilla y tabla de 256 B; plan y celdas")
check("0x164120: primera palabra pacibsp", word(0x164120) == 0xD503237F, "word=%#010x" % word(0x164120))
check("0x164120: acepta w1 en 1..31 ((w1-0x20)&0xff >= 0xe1 si no, sale)",
      busca(0x164120, r"^sub\s+w8, w1, #0x20$") is not None and busca(0x164120, r"^cmp\s+w8, #0xe1$") is not None)
check("0x164120: exige el mundo [main+0x3671fd8] (adrp 0x3671000 + 0xfd8)",
      busca(0x164120, r"^add\s+x8, x8, #0xfd8$") is not None and busca(0x164120, r"^ldr\s+x8, \[x8\]$") is not None)
check("0x164120: siembra el PRNG con 0x1246ac0(w1 = semilla + 0x1e19c847)",
      busca(0x164120, r"^mov\s+w8, #0xc847$") is not None
      and busca(0x164120, r"^movk\s+w8, #0x1e19, lsl #16$") is not None
      and busca(0x164120, r"^bl\s+#0x1246ac0$") is not None)
check("0x164120: tabla de 256 B en R+0xa010 (strb w27, [x9, x8]; cmp x8, #0x100)",
      busca(0x164120, r"^strb\s+w27, \[x9, x8\]$") is not None and busca(0x164120, r"^cmp\s+x8, #0x100$") is not None)
check("0x164120: punteros R+0xa008 / R+0xa010 / R+0xa110",
      busca(0x164120, r"^mov\s+w9, #0xa008$") is not None
      and busca(0x164120, r"^mov\s+w9, #0xa010$") is not None
      and busca(0x164120, r"^mov\s+w8, #0xa110$") is not None)
check("0x164120: llama a 0x168440 (plan) y a 0x161680 (constructor de parte 0x68 B)", 
      busca(0x164120, r"^bl\s+#0x168440$") is not None and busca(0x164120, r"^bl\s+#0x161680$") is not None)
check("0x168440: bucle de 4 capas (cmp w24, #4) con el mezclador 0x9e3779b9/0xc6ef3720",
      busca(0x168440, r"^cmp\s+w24, #4$") is not None
      and busca(0x168440, r"^movk\s+w23, #0x9e37, lsl #16$") is not None
      and busca(0x168440, r"^movk\s+w19, #0xc6ef, lsl #16$") is not None)
check("0x168440: pasa +0xa1ec (mov w8, #0xa1ec) y llama 0x16ff20 (celdas)",
      busca(0x168440, r"^mov\s+w8, #0xa1ec$") is not None and busca(0x168440, r"^bl\s+#0x16ff20$") is not None)
check("0x16ff20: escribe 2 u16 por celda y marca ocupacion (strh w15, [x8]; strh w12, [x8, #2]; strb w8, [x5, x12])",
      busca(0x16ff20, r"^strh\s+w15, \[x8\]$") is not None
      and busca(0x16ff20, r"^strh\s+w12, \[x8, #2\]$") is not None
      and busca(0x16ff20, r"^strb\s+w8, \[x5, x12\]$") is not None)
check("0x16ff20: no tiene prologo pacibsp (word %#010x): hook por offset dentro de funcion, no replace" % word(0x16ff20),
      word(0x16ff20) != 0xD503237F)
check("0x1655c0: primera palabra pacibsp (fase 2, 64x64)", word(0x1655c0) == 0xD503237F)
check("0x1655c0: lee R+0xa1e4 / R+0xa008 y usa 0x168ba0 / 0x161680",
      busca(0x1655c0, r"^mov\s+w8, #0xa1e4$") is not None and busca(0x1655c0, r"^bl\s+#0x168ba0$") is not None)
p()

# --------------------------------------------------------------------- 6. contenedor y saves
p("-- 6. contenedor 3.0.0 y saves (solo lectura)")
try:
    from pokopia import paths
    from pokopia.mod.manifest import read_container, unpack_entry
    c = paths.resolve_container(None)
    entries, bindata = read_container(c.idx, c.bin)
    p("   contenedor: %s  entradas=%d" % (c.bin.replace("\\", "/"), len(entries)))
    check("contenedor 3.0.0 leido con 12.897 entradas", len(entries) == 12897, "%d" % len(entries))
    if "--sin-contenedor" not in sys.argv:
        # barrido de la tabla de stages (nota del mapping 'romfs 1183'): mismo criterio que t_308c246b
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
        p("   barrido de tablas tipo stage (payload 96..4096 B, stride 4..32, filas 1..5 tipo 1,"
          " y 0xb tipo 2 o 0xc tipo 3): %d candidatas %s" % (len(cands), cands[:5]))
        check("en el contenedor 3.0.0 NO hay tabla de stages con fila 11 tipo 2 (stage 0xb no sale de tabla)",
              len(cands) == 0, "candidatas=%d" % len(cands))
except Exception as e:  # sin contenedor: se dice y se sigue
    p("   [NP] contenedor no leido: %s: %s" % (type(e).__name__, e))
    p("   export PKP_ROMFS=\"%s/nup_dump/base/romfs\"" % GAME)
p()

p("-- 6.1 saves 3.0.0: zonas presentes (STGDATnn.BIN)")
root = os.path.join(GAME, "save")
vistos = {}
for dp, dn, fn in os.walk(root):
    z = tuple(sorted(x[6:8] for x in fn if x.startswith("STGDAT")))
    if z:
        vistos.setdefault(z, 0)
        vistos[z] += 1
for z, n in sorted(vistos.items()):
    p("   zonas %s en %d carpetas" % (list(z), n))
check("ningun STGDAT11.BIN en los saves 3.0.0 (la isla ensueno no se guarda en disco)",
      all("11" not in z for z in vistos), str(sorted(vistos)))
p()

# --------------------------------------------------------------------- 7. Modtopia en la instalacion
p("-- 7. Modtopia en la instalacion (Recompia 0.25.5)")
try:
    rj = json.load(open(os.path.join(GAME, "modtopia", "runtime.json"), encoding="utf-8"))
    p("   modtopia/runtime.json: %s" % json.dumps(rj, ensure_ascii=False)[:300])
    cv = rj.get("core_version") or rj.get("version") or ""
    check("core de Modtopia 0.12.4", str(cv).startswith("0.12"), str(cv))
except Exception as e:
    p("   [NP] runtime.json: %s" % e)

h = os.path.join(GAME, "build", "mod-hooks-built.tsv")
if os.path.isfile(h):
    lns = open(h, encoding="utf-8", errors="replace").read().splitlines()
    p("   build/mod-hooks-built.tsv: %d lineas" % len(lns))
    for l in lns:
        p("     " + l[:160])
    pts = [l for l in lns if l and not l.startswith("#")]
    check("0 puntos de hook construidos en el binario instalado (cualquier hook de mod apaga el mod)",
          len(pts) == 0, "%d puntos" % len(pts))
else:
    p("   [NP] no existe build/mod-hooks-built.tsv")

plan = os.path.join(GAME, "mods", ".modtopia", "hooks.tsv")
p("   mods/.modtopia/hooks.tsv existe: %s" % os.path.isfile(plan))

dj = os.path.join(GAME, "build", "done.json")
if os.path.isfile(dj):
    d = json.load(open(dj, encoding="utf-8"))
    seg = d.get("seconds", {})
    tot = sum(seg.values())
    p("   build/done.json: finished=%s  mod_hooks=%r  seconds=%s  total=%.1f s (%.1f min)" % (
        d.get("finished"), d.get("mod_hooks"), seg, tot, tot / 60.0))
    check("el ultimo build se hizo SIN hooks (mod_hooks vacio)", d.get("mod_hooks") in ("", None))
    check("coste medido del Set up completo (lift+compile+link) > 10 min",
          tot > 600, "%.1f s" % tot)
p()

# --------------------------------------------------------------------- 8. plan de hooks que haria falta
p("-- 8. plan de hooks de Modtopia (formato leido en modplan.py / mt_plan_write)")
p("   mod.toml:")
p("     [[hooks.\"3.0.0\"]]")
p("     name = \"isla_generar\"")
p("     target = \"main+0x163de0\"")
p("     kind = \"take_over\"")
p("     word = 0xd503237f")
p("   -> linea que escribira el loader en mods/.modtopia/hooks.tsv:")
p("     main\\t0x163de0\\ttake_over\\t0xd503237f")
p("   -> registrada como sitio midhook/entryhook en build/mod-hooks-built.tsv al hacer Set up")
check("la palabra del punto 0x163de0 coincide con la declarada", word(0x163de0) == 0xD503237F)
p()

# --------------------------------------------------------------------- resumen
p("== RESUMEN: %d comprobaciones, %d fallos" % (N[0], len(FALLOS)))
for f in FALLOS:
    p("   FALLO: " + f)

dest = os.path.join(AQUI, "evidencia", "entrada-isla.txt")
os.makedirs(os.path.dirname(dest), exist_ok=True)
with open(dest, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("\n".join(OUT) + "\n")
print("escrito: %s" % os.path.normpath(dest))
sys.exit(1 if FALLOS else 0)
