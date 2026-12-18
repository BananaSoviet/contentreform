#!/usr/bin/env python3
"""h4_game_dll.py - H4 en el `game.dll` del port nativo: los dos umbrales del panel.

Contexto medido (tarjeta t_843a5416): el port no ejecuta el `text` del `exefs`; ejecuta el
x86-64 lifted del `windows\\game.dll`. El parche H4 de AArch64 (`nop` en `main+0x17a2988`
y `main+0x17a2a58`, los dos `b.lt` de umbral del lector de fotogramas) no cambia nada
porque esas instrucciones **no se ejecutan**. Aqui se lleva el mismo parche al PE.

Tres cosas distintas, tres subcomandos:

  localizar   la correspondencia `main+offset -> funcion -> RVA/VA/offset` de los dos
              sitios, sacada de la propia tabla del runtime (`nxw_game_functions`). Sin
              capstone: solo la tabla y la cabecera PE.
  comprobar   la comprobacion estructural de los dos sitios: en la funcion solo hay dos
              cargas de `[reg+0xad8]`, cada una la cierra **un unico** salto condicional
              (`cmp <N>, <V>; jne`) sin ningun otro condicional en medio, el calculo de
              flags es el de `cmp w8, #1` / `cmp w8, #2` (N != V = `b.lt`), el camino de no
              tomarlo empieza por la instruccion siguiente del invitado, y los dos saltos
              convergen en el bloque destino de invitado. Exige capstone (opcional).
  aplicar     copia, parche sobre la copia y comprobacion de que **solo** cambian esos
              bytes, con los `sha256` de origen y copia. Solo stdlib, via `parche.py`.
  verificar   sobre un DLL ya parcheado: los seis `nop` en su sitio y la instruccion
              siguiente intacta (capstone).
  flags       las dos formulas de V del lifted contra el desbordamiento real de
              `w8 - 1` / `w8 - 2` (32 bits, frontera de `INT_MIN`). Sin capstone.

Nada de rutas de esta maquina: el DLL entra por `--dll` o por `PKP_GAME_DLL`.

Uso:
    python tools/parcheo/h4_game_dll.py localizar --dll <game.dll>
    python tools/parcheo/h4_game_dll.py comprobar --dll <game.dll> [--spec ...]
    python tools/parcheo/h4_game_dll.py aplicar   --origen <game.dll> --copia build/.../game-h4.dll
    python tools/parcheo/h4_game_dll.py verificar --dll build/.../game-h4.dll
    python tools/parcheo/h4_game_dll.py flags
"""

from __future__ import annotations

import argparse
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from pe_leer import abrir  # noqa: E402
from mapear import Mapa  # noqa: E402
import parche as parcheo  # noqa: E402

SPEC_POR_DEFECTO = os.path.join(AQUI, "parches", "h4-panel-game-dll.json")

#: desplazamiento del campo de nivel dentro de la estructura del invitado (`[x23, #0xad8]`).
DESPLAZAMIENTO_NIVEL = 0xAD8

#: primer acceso del bloque destino de los dos `b.lt` (`main+0x17a2cb4`): `ldr x0, [x19, #0x4dd8]`.
DESPLAZAMIENTO_DESTINO = 0x4DD8

CONDICIONALES = {"je", "jne", "jz", "jnz", "jl", "jle", "jg", "jge", "jb", "jbe", "ja", "jae",
                 "js", "jns", "jo", "jno", "jp", "jnp", "jcxz", "jecxz"}


class Fallo(Exception):
    """Una comprobacion estructural no cuadra."""


def _entero(valor) -> int:
    return int(valor, 0) if isinstance(valor, str) else int(valor)


def cargar_spec(ruta: str) -> dict:
    return parcheo.leer_spec(ruta)


# ------------------------------------------------------------------ localizar (sin capstone)
def localizar(dll: str) -> int:
    """De `main+offset` a la funcion traducida y a su RVA/VA/offset en el PE."""
    pe = abrir(dll, con_entropia=False)
    mapa = Mapa(pe)
    tabla = mapa.leer_tabla()
    print(f"dll        : {dll}")
    print(f"sha256     : {parcheo.sha256(dll)}")
    print(f"image_base : {pe.image_base:#x}")
    print(f"funciones  : {len(tabla):,} (tabla nxw_game_functions)")
    for spec in cargar_spec(SPEC_POR_DEFECTO)["modificaciones"]:
        guest = _entero(spec["guest"])
        f = mapa.funcion_de_guest(guest)
        if f is None:
            raise Fallo(f"main+{guest:#x} no cae en ninguna funcion de la tabla")
        dentro = guest - f.guest_va
        rva_instr = f.rva + dentro
        print(f"\nmain+{guest:#x}  ({spec.get('sitio', '')})")
        print(f"  funcion     main+{f.guest_va:#x}  indice {tabla.index(f):,} de la tabla")
        tamano_txt = f"  tamano      {f.tamano:,} B"
        if tabla.index(f) + 1 < len(tabla):
            tamano_txt += f"  (siguiente funcion main+{tabla[tabla.index(f) + 1].guest_va:#x})"
        print(tamano_txt)
        print(f"  rva         {f.rva:#x}   va {pe.va_de_rva(f.rva):#x}   "
              f"offset {pe.rva_a_offset(f.rva):#x}")
        print(f"  instr       desplazamiento {dentro:#x} dentro de la funcion")
        print(f"  -> el salto equivalente en el PE: rva {_entero(spec['rva']):#x}  "
              f"va {pe.va_de_rva(_entero(spec['rva'])):#x}  "
              f"offset {pe.rva_a_offset(_entero(spec['rva'])):#x}")
        if rva_instr >= f.rva + max(f.tamano, 1):
            raise Fallo(f"main+{guest:#x} se sale del cuerpo declarado de la funcion")
    return 0


# ------------------------------------------------------------------- comprobar (capstone)
def _capstone():
    try:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        from capstone.x86 import X86_OP_IMM, X86_OP_MEM
    except ImportError as exc:  # pragma: no cover - depende del entorno
        raise SystemExit(
            "comprobar necesita capstone (opcional; el resto del script no lo usa).\n"
            "Instalado en el python 3.12 de esta maquina: python -m pip install capstone"
        ) from exc
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    return md, X86_OP_IMM, X86_OP_MEM


def _disueltas(md, datos: bytes, base: int) -> list:
    return list(md.disasm(datos, base))


def _mem(ins, X86_OP_MEM):
    for op in ins.operands:
        if op.type == X86_OP_MEM:
            return op
    return None


def _imm(ins, X86_OP_IMM):
    for op in ins.operands:
        if op.type == X86_OP_IMM:
            return op.imm
    return None


def _rango_funcion(pe, rva: int) -> tuple[int, int]:
    """(rva, tamano) del registro de `.pdata` que empieza justo en esa RVA."""
    ini, tam = pe.directorio(3)
    off = pe.rva_a_offset(ini)
    if off is None:
        raise Fallo("el PE no tiene .pdata")
    for i in range(tam // 12):
        inicio, fin, _unwind = struct.unpack_from("<III", pe._buf, off + i * 12)
        if inicio == rva:
            return inicio, fin - inicio
    raise Fallo(f".pdata no declara ninguna funcion en la rva {rva:#x}")


def _cadena_hasta_condicional(ins_todas, indice):
    """Instrucciones desde la carga (indice) hasta el primer condicional, inclusive."""
    cadena = []
    for ins in ins_todas[indice:]:
        if ins.mnemonic in CONDICIONALES:
            cadena.append(ins)
            return cadena, 0
        cadena.append(ins)
        if ins.mnemonic in ("jmp", "ret", "int3", "ud2"):
            raise Fallo(f"la carga de {ins.address:#x} llega a {ins.mnemonic} sin condicional")
    raise Fallo("no hay condicional despues de la carga")


def _constante_del_umbral(cadena) -> int | None:
    """El `k` de `cmp w8, #k`: sale como `add reg, -k` o `lea reg, [reg - k]` en el lifted."""
    for ins in cadena:
        if ins.mnemonic == "add" and ", -" in ins.op_str:
            return abs(int(ins.op_str.split(", -")[1].split(",")[0], 0))
        if ins.mnemonic == "lea" and " - " in ins.op_str:
            return int(ins.op_str.split(" - ")[1].split("]")[0], 0)
    return None


def comprobar(dll: str, spec_ruta: str = SPEC_POR_DEFECTO) -> int:
    md, X86_OP_IMM, X86_OP_MEM = _capstone()
    pe = abrir(dll, con_entropia=False)
    mapa = Mapa(pe)
    mapa.leer_tabla()
    spec = cargar_spec(spec_ruta)
    mods = spec["modificaciones"]

    print(f"dll    : {dll}")
    print(f"sha256 : {parcheo.sha256(dll)}")
    print(f"spec   : {spec_ruta}")

    # 1. la funcion, por .pdata y por la tabla del runtime
    guest = _entero(mods[0]["guest"])
    f = mapa.funcion_de_guest(guest)
    if f is None:
        raise Fallo("la tabla no tiene funcion para el primer sitio")
    rva_func, tam_pdata = _rango_funcion(pe, f.rva)
    print(f"\nfuncion        table rva {f.rva:#x} tamano {f.tamano:,}  |  .pdata "
          f"{rva_func:#x}..{rva_func + tam_pdata:#x} ({tam_pdata:,} B)")
    if abs(f.tamano - tam_pdata) > 64:
        raise Fallo("la tabla y .pdata no coinciden en el tamano de la funcion")
    print("[OK] la tabla del runtime y .pdata dan la misma funcion")

    # 2. desensamblar la funcion entera
    off_func = pe.rva_a_offset(f.rva)
    if off_func is None:
        raise Fallo("la funcion no esta respaldada por el fichero")
    tam_lectura = max(f.tamano, tam_pdata)
    ins_todas = _disueltas(md, pe.leer(off_func, tam_lectura), pe.va_de_rva(f.rva))
    print(f"[OK] funcion desensamblada: {len(ins_todas):,} instrucciones")

    # 3. en toda la funcion solo dos cargas del campo de nivel
    cargas = []
    for i, ins in enumerate(ins_todas):
        op = _mem(ins, X86_OP_MEM)
        if op is not None and op.mem.disp == DESPLAZAMIENTO_NIVEL and op.size == 4:
            cargas.append((i, ins))
    print(f"\ncargas de [reg+{DESPLAZAMIENTO_NIVEL:#x}] en la funcion: {len(cargas)}")
    for i, ins in cargas:
        print(f"  {ins.address:#x}  {ins.mnemonic} {ins.op_str}")
    if len(cargas) != len(mods):
        raise Fallo(f"se esperaban {len(mods)} cargas del campo de nivel y hay {len(cargas)}")
    print("[OK] son exactamente dos, una por umbral")

    # 4. cada carga la cierra un unico condicional, sin otros condicionales en medio
    sitios = []
    for (i, ins_carga) in cargas:
        cadena, _ = _cadena_hasta_condicional(ins_todas, i)
        cond = cadena[-1]
        intermedias = cadena[:-1]
        otros = [x for x in intermedias if x.mnemonic in CONDICIONALES]
        if otros:
            raise Fallo(f"hay condicionales entre la carga {ins_carga.address:#x} y {cond.address:#x}")
        sitios.append((ins_carga, cadena, cond))

    # 5. el calculo de flags es N != V del `cmp w8, #k`, y el no-tomado cae en la
    #    instruccion siguiente del invitado (firma declarada en el spec)
    for (ins_carga, cadena, cond), mod in zip(sitios, mods):
        rva = _entero(mod["rva"])
        if pe.va_de_rva(rva) != cond.address:
            raise Fallo(f"el spec dice rva {rva:#x} y el condicional esta en {cond.address:#x}")
        if cond.mnemonic not in ("jne", "jnz"):
            raise Fallo(f"el condicional no es un jne: {cond.mnemonic} {cond.op_str}")
        previas = [x for x in cadena[:-1] if x.mnemonic == "cmp"]
        if not previas:
            raise Fallo("el condicional no viene de un cmp")
        ultimo_cmp = previas[-1]
        if ultimo_cmp.address + ultimo_cmp.size != cond.address:
            raise Fallo("entre el cmp y el jne hay codigo: no es el par de flags")
        shrs = [x for x in cadena[:-2] if x.mnemonic == "shr" and x.op_str.endswith(", 0x1f")]
        if len(shrs) < 2:
            raise Fallo("no se ven las dos extracciones de signo (N y V)")
        k = _constante_del_umbral(cadena)
        if k is None or k != _entero(mod["umbral"]):
            raise Fallo(f"la constante del umbral no es {mod['umbral']}: {k}")
        print(f"\nsitio {mod['umbral']}: carga {ins_carga.address:#x} -> {cond.mnemonic} "
              f"{cond.op_str}  (rva {rva:#x})")
        print("  cadena del bloque (flags de `cmp w8, #%d`):" % k)
        for x in cadena:
            print(f"    {x.address:#x}  {x.bytes.hex():<24} {x.mnemonic} {x.op_str}")
        print(f"  [OK] un unico condicional (`{cond.mnemonic}`) cierra el bloque")
        print(f"  [OK] cmp de dos registros de signo (N != V) = `b.lt` de `cmp w8, #{k}`")
        # el no-tomado: los bytes siguientes son los de la instruccion siguiente del invitado
        siguiente = cond.address + cond.size
        esperado = bytes.fromhex(mod["siguiente_esperado"])
        off_siguiente = pe.va_a_offset(siguiente)
        if off_siguiente is None:
            raise Fallo(f"la direccion {siguiente:#x} no esta respaldada por el fichero")
        real = pe.leer(off_siguiente, len(esperado))
        print(f"  no tomado -> {siguiente:#x}: {real.hex()}  "
              f"({mod.get('siguiente_texto', '')})")
        if real != esperado:
            raise Fallo(f"el camino de no-tomado no empieza por {esperado.hex()}")
        print("  [OK] el camino de no-tomado es la instruccion siguiente del invitado")

    # 6. los dos saltos convergen en el bloque destino del invitado
    destinos = []
    for (_carga, _cadena, cond) in sitios:
        objetivo = _imm(cond, X86_OP_IMM)
        off_objetivo = pe.va_a_offset(objetivo)
        if off_objetivo is None:
            raise Fallo(f"el destino {objetivo:#x} no esta respaldado por el fichero")
        trozo = _disueltas(md, pe.leer(off_objetivo, 0x200), objetivo)
        salto = next((x for x in trozo if x.mnemonic == "jmp"), None)
        if salto is None:
            raise Fallo(f"el destino {objetivo:#x} no acaba en un jmp en 0x200 B")
        final = _imm(salto, X86_OP_IMM)
        destinos.append((objetivo, final))
        print(f"\n  {cond.address:#x} -> {objetivo:#x}  (bloque de derrame)  -> jmp {final:#x}")
    if len({d[1] for d in destinos}) != 1:
        raise Fallo(f"los dos saltos no convergen en el mismo bloque: {destinos}")
    final = destinos[0][1]
    off_final = pe.va_a_offset(final)
    if off_final is None:
        raise Fallo(f"el bloque comun {final:#x} no esta respaldado por el fichero")
    acceso = None
    for x in _disueltas(md, pe.leer(off_final, 0x60), final):
        op = _mem(x, X86_OP_MEM)
        if op is not None and op.mem.disp == DESPLAZAMIENTO_DESTINO:
            acceso = x
            break
    if acceso is None:
        raise Fallo(f"el bloque comun {final:#x} no toca [reg+{DESPLAZAMIENTO_DESTINO:#x}]")
    print(f"  [OK] convergen en {final:#x}")
    print(f"  [OK] alli esta {acceso.address:#x}: {acceso.mnemonic} {acceso.op_str}  "
          f"= `ldr x0, [x19, #{DESPLAZAMIENTO_DESTINO:#x}]` de main+0x17a2cb4")
    print("\nVEREDICTO: los dos sitios son los `b.lt` de umbral del lector de fotogramas.")
    return 0


def verificar(dll: str, spec_ruta: str = SPEC_POR_DEFECTO) -> int:
    """Sobre un DLL ya parcheado: bytes `nuevo` en su sitio y la instruccion siguiente intacta."""
    md, _X86_OP_IMM, _X86_OP_MEM = _capstone()
    pe = abrir(dll, con_entropia=False)
    spec = cargar_spec(spec_ruta)
    print(f"dll    : {dll}")
    print(f"sha256 : {parcheo.sha256(dll)}")
    for mod in spec["modificaciones"]:
        rva = _entero(mod["rva"])
        off = pe.rva_a_offset(rva)
        if off is None:
            raise Fallo(f"la rva {rva:#x} no esta respaldada por el fichero")
        esperado = bytes.fromhex(mod["nuevo"])
        real = pe.leer(off, len(esperado))
        print(f"\nsitio {mod['umbral']}: rva {rva:#x} offset {off:#x}")
        print(f"  esperado {esperado.hex()}  leido {real.hex()}  "
              f"{'[OK]' if real == esperado else '[FALLO]'}")
        if real != esperado:
            raise Fallo(f"el sitio {rva:#x} no tiene los bytes del parche")
        base = pe.va_de_rva(rva)
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        for ins in Cs(CS_ARCH_X86, CS_MODE_64).disasm(
                pe.leer(off, len(esperado) + 48), base):
            marca = "  <== parche" if ins.address < base + len(esperado) else ""
            print(f"    {ins.address:#x}  {ins.bytes.hex():<26} {ins.mnemonic} {ins.op_str}{marca}")
        siguiente = base + len(esperado)
        firma = bytes.fromhex(mod["siguiente_esperado"])
        off_sig = pe.va_a_offset(siguiente)
        real_sig = pe.leer(off_sig, len(firma)) if off_sig is not None else b""
        print(f"  siguiente {siguiente:#x}: {real_sig.hex()} "
              f"{'[OK] intacta' if real_sig == firma else '[FALLO]'}")
        if real_sig != firma:
            raise Fallo("la instruccion siguiente al parche no es la esperada")
    print("\nVEREDICTO: el DLL lleva los dos `jne` anulados y el resto del bloque intacto.")
    return 0


def comprobar_flags() -> int:
    """Las dos formulas de V del lifted, contra el desbordamiento de verdad (32 bits).

    `b.lt` es N != V. El lifted calcula N como el signo de `w8 - k` y V con dos trucos
    distintos; aqui se comprueba que los dos dan el V de `w8 - k` en la frontera que
    importa (`INT_MIN`), que es donde un `b.lt` puede separarse de un `jl`.
    """
    mascara = 0xFFFFFFFF
    valores = [0, 1, 2, 3, 100, 0x7FFFFFFF, 0x80000000, 0x80000001, 0x80000002, 0xFFFFFFFF]
    valores = sorted(set(valores + list(range(0x7FFFFFFC, 0x80000004))))

    def v_real(a: int, b: int) -> int:
        r = (a - b) & mascara
        return ((a ^ b) & (a ^ r)) >> 31

    def v_sitio1(a: int) -> int:
        return ((a & (-a & mascara)) >> 31) & 1      # blsi; shr 31

    def v_sitio2(a: int) -> int:
        return (((1 - a) & a & mascara) >> 31) & 1   # (1 - a) & a; shr 31

    print("sitio 1: V de (w8 - 1) = signo de (a & -a)")
    mal1 = [a for a in valores if v_sitio1(a) != v_real(a, 1)]
    print(f"  valores probados: {len(valores)}  discrepancias: {len(mal1)}")
    print("sitio 2: V de (w8 - 2) = signo de ((1 - a) & a)")
    mal2 = [a for a in valores if v_sitio2(a) != v_real(a, 2)]
    print(f"  valores probados: {len(valores)}  discrepancias: {len(mal2)}")
    for a in valores:
        if a in (0x7FFFFFFF, 0x80000000, 0x80000001, 0x80000002):
            print(f"  {a:#010x}  V(a-1) real {v_real(a, 1)} lifted {v_sitio1(a)}  |  "
                  f"V(a-2) real {v_real(a, 2)} lifted {v_sitio2(a)}")
    if mal1 or mal2:
        raise Fallo("las formulas de V del lifted no cuadran con el desbordamiento real")
    print("\nVEREDICTO: las dos formulas dan el V de `cmp w8, #1` / `#2`; con N != V, `b.lt`.")
    return 0


def _bytes_distintos(a: str, b: str, bloque: int = 8 << 20) -> list[tuple[int, int]]:
    """Rangos [inicio, fin) de bytes que difieren entre dos ficheros del mismo tamano."""
    rangos: list[tuple[int, int]] = []
    with open(a, "rb") as fa, open(b, "rb") as fb:
        pos = 0
        abierto = None
        while True:
            ta, tb = fa.read(bloque), fb.read(bloque)
            if not ta and not tb:
                break
            if len(ta) != len(tb):
                raise Fallo("los dos ficheros no tienen el mismo tamano")
            for i, (x, y) in enumerate(zip(ta, tb)):
                if x != y:
                    if abierto is None:
                        abierto = pos + i
                elif abierto is not None:
                    rangos.append((abierto, pos + i))
                    abierto = None
            pos += len(ta)
        if abierto is not None:
            rangos.append((abierto, pos))
    return rangos


def aplicar(origen: str, copia: str, spec_ruta: str) -> int:
    spec = cargar_spec(spec_ruta)
    print(f"origen: {origen}")
    print(f"copia : {copia}")
    codigo = parcheo.aplicar(origen, copia, spec_ruta, seco=False, forzar=True)
    if codigo != 0:
        return codigo

    rangos = _bytes_distintos(origen, copia)
    declarados = []
    pe = abrir(copia, con_entropia=False)
    for m in spec["modificaciones"]:
        off = pe.rva_a_offset(_entero(m["rva"]))
        declarados.append((off, off + len(m["nuevo"]) // 2))
    print(f"\nbytes distintos entre origen y copia: "
          f"{sum(b - a for a, b in rangos)} en {len(rangos)} rango(s)")
    for a, b in rangos:
        print(f"  offset {a:#x}..{b:#x} ({b - a} B)")
    for a, b in declarados:
        print(f"  declarado  {a:#x}..{b:#x} ({b - a} B)")
    if sorted(rangos) != sorted(declarados):
        raise Fallo("los bytes que cambian NO son exactamente los declarados")
    print("[OK] solo cambian los bytes del parche")
    print(f"\nsha256 origen : {parcheo.sha256(origen)}")
    print(f"sha256 copia  : {parcheo.sha256(copia)}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="H4 (dos umbrales del panel) en el game.dll nativo.")
    ap.add_argument("accion", choices=("localizar", "comprobar", "aplicar", "verificar", "flags"))
    ap.add_argument("--dll", default=os.environ.get("PKP_GAME_DLL"),
                    help="game.dll nativo (por defecto, PKP_GAME_DLL)")
    ap.add_argument("--origen", help="para aplicar: el DLL intacto (nunca se escribe)")
    ap.add_argument("--copia", help="para aplicar: la copia que se parchea")
    ap.add_argument("--spec", default=SPEC_POR_DEFECTO)
    a = ap.parse_args(argv)
    try:
        if a.accion == "localizar":
            if not a.dll:
                raise SystemExit("falta --dll o PKP_GAME_DLL")
            return localizar(a.dll)
        if a.accion == "comprobar":
            if not a.dll:
                raise SystemExit("falta --dll o PKP_GAME_DLL")
            return comprobar(a.dll, a.spec)
        if a.accion == "flags":
            return comprobar_flags()
        if a.accion == "verificar":
            if not a.dll:
                raise SystemExit("falta --dll o PKP_GAME_DLL")
            return verificar(a.dll, a.spec)
        if not (a.origen and a.copia):
            raise SystemExit("aplicar necesita --origen y --copia")
        return aplicar(a.origen, a.copia, a.spec)
    except Fallo as exc:
        print(f"FALLO: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
