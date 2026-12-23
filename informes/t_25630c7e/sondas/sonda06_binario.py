# -*- coding: utf-8 -*-
"""t_25630c7e sonda06: relectura propia del consumidor de #1227 en `main` 3.0.0.

Solo lectura de `build/t_308c246b/nso300/{text,data}.bin` (segmentos ya
descomprimidos del main 3.0.0; build_id 24b7f279...). No descomprime ni escribe
en el dump.
"""
import json
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(AQUI)))
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")

from capstone import Cs, CS_ARCH_ARM64, CS_MODE_ARM  # noqa: E402

DROPS = 0x823b38
VTABLE = 0x340fd20
VTABLE_CLASE = "0x340fd20 (vtable de la clase de tabla 1227)"


def linea(ins):
    return "%08x: %-8s %s" % (ins.address, ins.mnemonic, ins.op_str)


def leer_segmento(nombre):
    info = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
    seg = [s for s in info["segments"] if s["name"] == nombre][0]
    return seg["base"], open(os.path.join(NSO, nombre + ".bin"), "rb").read()


def trozo_va(va, n):
    for nombre in ("text", "rodata", "data"):
        base, data = leer_segmento(nombre)
        if base <= va < base + len(data):
            off = va - base
            return data[off:off + n], nombre, base
    raise SystemExit("VA %#x fuera de los segmentos" % va)


def main():
    md = Cs(CS_ARCH_ARM64, CS_MODE_ARM)
    segs = json.load(open(os.path.join(NSO, "segmentos.json"), encoding="utf-8"))
    print("build_id %s" % segs["build_id"])
    for s in segs["segments"]:
        print("  %-6s base=%#x size=%d sha256=%s" %
              (s["name"], s["base"], s["size"], s["sha256"]))
    code, seg, base = trozo_va(DROPS, 240 * 4)
    insns = list(md.disasm(code, DROPS))[:240]
    print("\n=== Drops::Roll @ 0x%x (segmento %s, %d instrucciones) ===" %
          (DROPS, seg, len(insns)))
    for ins in insns:
        print(linea(ins))
    txt = [(ins.mnemonic + " " + ins.op_str) for ins in insns]
    print("\n=== comprobacion del encaje con la fila de 28 B ===")
    pruebas = [
        ("lee flags byte en +0x18", "ldrb" in " ".join(txt) and
         any("ldrb" in t and "#0x18]" in t for t in txt)),
        ("tbnz bit 0 de flags (dos caminos)", any(
            "tbnz" in t and "#0, #0x" in t for t in txt)),
        ("rand 1..10000 (0x2710)", any("#0x2710" in t for t in txt)),
        ("peso +8 (slot 0)", any("ldrh" in t and "#8]" in t for t in txt)),
        ("item +0x10 (slot 0)", any("ldrh" in t and "#0x10]" in t for t in txt)),
        ("item +0x12 (slot 1)", any("ldrh" in t and "#0x12]" in t for t in txt)),
        ("item +0x14 (slot 2)", any("ldrh" in t and "#0x14]" in t for t in txt)),
        ("item +0x16 (slot 3)", any("ldrh" in t and "#0x16]" in t for t in txt)),
        ("peso +0xa/0xc/0xe (slots 1..3)", all(
            any("ldrh" in t and k in t for t in txt)
            for k in ("#0xa]", "#0xc]", "#0xe]"))),
        ("count en +0..+6 (ldrh + strb)", any(
            "ldrh" in t and ("#0]" in t or "#2]" in t or "#4]" in t or "#6]" in t)
            for t in txt) and any("strb" in t for t in txt)),
        ("mascara de item 0x1fff", any("#0x1fff" in t for t in txt)),
        ("rechaza item fuera de 1..0x176f (cmp 0x176e)", any(
            "#0x176e" in t for t in txt)),
    ]
    for ape, ok in pruebas:
        print("  [%s] %s" % ("ok" if ok else "NO", ape))
    # vtable de la clase 1227 en el segmento data: +0x48 es puntero a la
    # funcion que devuelve el indice KTGL de la clase (mov w0, #0x4cb = 1227)
    try:
        vcode, vseg, vbase = trozo_va(VTABLE, 0x60)
        print("\n=== vtable de la clase 1227 @ %#x (segmento %s) ===" % (VTABLE, vseg))
        print("  +0x00: %#x (TableListLoader compartido)" %
              int.from_bytes(vcode[0:8], "little"))
        puntero = int.from_bytes(vcode[0x48:0x50], "little")
        print("  +0x48: %#x (funcion del indice de fichero)" % puntero)
        fcode, fseg, _ = trozo_va(puntero, 8)
        fins = list(md.disasm(fcode, puntero))[:2]
        for ins in fins:
            print("  " + linea(ins))
        print("  [%s] la funcion del +0x48 devuelve 1227 (0x4cb)" %
              ("ok" if any("mov" in i.mnemonic and "#0x4cb" in i.op_str for i in fins)
               else "NO"))
    except SystemExit as exc:
        print("vtable: %s" % exc)


if __name__ == "__main__":
    main()
