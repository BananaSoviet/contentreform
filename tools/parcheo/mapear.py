#!/usr/bin/env python3
"""mapear.py - de una cadena del binario a la funcion que la usa, y de ahi a su origen.

El `game.dll` del port nativo no trae nombres de simbolo, pero trae tres cosas que se
combinan para reconstruir el mapa:

  1. la tabla `nxw_game_functions` (export #4): 200.414 registros de 16 B con
     `(guestVA - 0x7100000000, tipo, rva del codigo, reservado)`, ordenada por guestVA;
  2. `.pdata`, la tabla de funciones que declaro el compilador (RUNTIME_FUNCTION);
  3. las cadenas del propio binario, referenciadas por `lea/mov rXX, [rip+disp32]`.

Con (1) ordenada por RVA se obtienen los limites exactos de cada funcion traducida; con
(3) se sabe que funcion toca cada cadena; con el numero de funcion (indice dentro de su
modulo) se enlaza con el corpus de la tarjeta t_3ffe0696, que trabaja sobre direcciones
del modulo `main` del NSO original.

Todo es stdlib (sin dependencias): el binario se lee con `mmap` y el barrido del `.text` se
hace con expresiones regulares sobre bytes. Nada de rutas absolutas: la ruta
del binario entra por --dll o por PKP_GAME_DLL.

Uso:
    python tools/parcheo/mapear.py --dll <ruta> --tabla                 # resumen de la tabla
    python tools/parcheo/mapear.py --dll <ruta> --buscar rom --buscar Save
    python tools/parcheo/mapear.py --dll <ruta> --buscar-re 'regex'
    python tools/parcheo/mapear.py --dll <ruta> --cadenas-tsv build/cadenas.tsv
    python tools/parcheo/mapear.py --dll <ruta> --refs-tsv build/refs.tsv
"""

from __future__ import annotations

import argparse
import bisect
import os
import re
import struct
import sys
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pe_leer import PE, abrir  # noqa: E402

#: `mov r64, imm64`: donde el codigo traducido materializa una direccion de invitado.
_PATRON_INM = re.compile(rb"[\x48\x49][\xb8-\xbf]")

#: `op r64, [rip+disp32]` en las formas que usa este binario (opcode + ModRM con mod=00,
#: rm=101). Se usa solo como apoyo: las referencias a datos de invitado son `_PATRON_INM`.
_PATRON_RIP = re.compile(
    rb"[\x8d\x8b\x89\x3b\x39\x01\x03\x85\xc7\x0f\xff\xe8\xe9]"
    rb"[\x05\x0d\x15\x1d\x25\x2d\x35\x3d\x45\x4d\x55\x5d\x65\x6d\x75\x7d"
    rb"\x85\x8d\x95\x9d\xa5\xad\xb5\xbd\xc5\xcd\xd5\xdd\xe5\xed\xf5\xfd]")

BASE_GUEST = 0x7100000000  # base del modulo en el espacio del invitado
TAM_REGISTRO = 16
# Una cadena es una tirada de bytes imprimibles seguida de \0. Minimo 6: por debajo
# de eso el ruido de los datos binarios supera a la informacion.
MIN_CADENA = 6


@dataclass
class Funcion:
    guest_va: int
    tipo: int
    rva: int
    tamano: int = 0

    @property
    def va(self) -> int:
        return 0  # se rellena al vuelo con la image base; ver Mapa.va


class Mapa:
    """Tabla de funciones del juego + cadenas + referencias."""

    def __init__(self, pe: PE):
        self.pe = pe
        self.funciones: list[Funcion] = []
        self._rvas: list[int] = []
        self.cadenas: list[tuple[int, int, str]] = []  # (va, offset, texto)
        self._cadenas_va: list[int] = []

    # ------------------------------------------------------------------ tabla
    def leer_tabla(self) -> list[Funcion]:
        """Lee `nxw_game_functions`: la verdad sobre que funciones hay y donde."""
        exp = self._export_rva("nxw_game_functions")
        cuenta_rva = self._export_rva("nxw_game_function_count")
        if exp is None or cuenta_rva is None:
            raise SystemExit("el binario no trae las exportaciones nxw_game_*")
        cuenta = struct.unpack_from("<I", self.pe._buf, self.pe.va_a_offset(cuenta_rva))[0]
        off = self.pe.va_a_offset(exp)
        if off is None:
            raise SystemExit("la tabla de funciones no esta respaldada por el fichero")
        funciones = []
        for i in range(cuenta):
            guest, tipo, rva, _res = struct.unpack_from("<IIII", self.pe._buf,
                                                       off + i * TAM_REGISTRO)
            funciones.append(Funcion(guest, tipo, rva))
        # Los limites de cada funcion salen del orden de enlace: /OPT:NOICF y sin
        # reordenar, el codigo de las particiones se pega en el mismo orden en que
        # se tradujo, asi que la siguiente funcion marca el final de la anterior.
        orden = sorted(funciones, key=lambda f: f.rva)
        for a, b in zip(orden, orden[1:]):
            a.tamano = b.rva - a.rva
        if orden:
            orden[-1].tamano = self._fin_texto(orden[-1].rva) - orden[-1].rva
        self.funciones = funciones
        self._rvas = [f.rva for f in orden]
        self._guests = [f.guest_va for f in funciones]
        self._orden = orden
        return funciones

    def funcion_de_guest(self, guest_rel: int) -> Funcion | None:
        """Funcion cuyo cuerpo (segun la tabla) contiene ese desplazamiento de invitado."""
        i = bisect.bisect_right(self._guests, guest_rel) - 1
        if i < 0:
            return None
        f = self.funciones[i]
        siguiente = self.funciones[i + 1].guest_va if i + 1 < len(self.funciones) else None
        if f.guest_va == guest_rel:
            return f
        if siguiente is not None and f.guest_va < guest_rel < siguiente:
            return f
        return None

    def _fin_texto(self, rva: int) -> int:
        for s in self.pe.secciones:
            if s.nombre == ".text":
                return s.va + max(s.vsize, s.raw_size)
        return rva

    def _export_rva(self, nombre: str) -> int | None:
        exp_off = self.pe.va_a_offset(self.pe.directorio(0)[0])
        if exp_off is None:
            return None
        (_ch, _ts, _maj, _mn, _nom, _base, n_func, n_nom, dir_func, dir_nom,
         dir_ord) = struct.unpack_from("<IIHHIIIIIII", self.pe._buf, exp_off)
        f_off, n_off, o_off = (self.pe.va_a_offset(dir_func), self.pe.va_a_offset(dir_nom),
                               self.pe.va_a_offset(dir_ord))
        if f_off is None or n_off is None or o_off is None:
            return None
        for i in range(n_nom):
            nom_rva = struct.unpack_from("<I", self.pe._buf, n_off + i * 4)[0]
            if self.pe.cadenas_c(self.pe.va_a_offset(nom_rva)) != nombre:
                continue
            ordinal = struct.unpack_from("<H", self.pe._buf, o_off + i * 2)[0]
            return struct.unpack_from("<I", self.pe._buf, f_off + ordinal * 4)[0]
        return None

    def referencias_guest(self, trozo: int = 16 << 20) -> list[tuple[int, int]]:
        """Cargas de una direccion absoluta de invitado: `mov r64, imm64`.

        El codigo traducido no usa `lea [rip+...]` para llegar a los datos del invitado:
        materializa la direccion con un `mov r64, imm64` (48/49 B8..BF). Esa es la
        referencia buena: el inmediato es la direccion de invitado del dato.
        """
        pe = self.pe
        sec = next(s for s in pe.secciones if s.nombre == ".text")
        salida: list[tuple[int, int]] = []
        total = sec.raw_size
        base = 0
        lo, hi = 0x7000000000, 0x7400000000
        while base < total:
            n = min(trozo, total - base)
            crudo = pe.leer(sec.raw_ptr + base, min(n + 10, total - base))
            for m in _PATRON_INM.finditer(crudo):
                i = m.start()
                if i >= n:
                    break
                imm = int.from_bytes(crudo[i + 2:i + 10], "little")
                if lo <= imm < hi:
                    salida.append((sec.va + base + i, imm))
            if n >= total - base:
                break
            base += n
        return salida

    # ------------------------------------------------------- datos del invitado
    def cargar_rodata(self, ruta: str, va_base: int, minimo: int = 4) -> int:
        """Indexa las cadenas de un modulo del invitado (rodata descomprimida).

        `va_base` es el desplazamiento **dentro del modulo** (el `location` del NSO, p.ej.
        0x274a000 para `main`); aqui se le suma BASE_GUEST para que el indice hable la
        misma lengua que los inmediatos del codigo traducido.
        """
        datos = open(ruta, "rb").read()
        self._rodata_bytes = datos
        patron = re.compile(rb"[\x20-\x7e]{%d,}" % minimo)
        base = BASE_GUEST + va_base
        self.rodata_va = base
        self.rodata = [(base + m.start(), m.start(), m.group().decode("latin-1"))
                       for m in patron.finditer(datos)]
        self._rodata_va_idx = [c[0] for c in self.rodata]
        return len(self.rodata)

    def cadena_guest(self, va: int) -> tuple[int, int, str] | None:
        idx = getattr(self, "_rodata_va_idx", None)
        if not idx:
            return None
        i = bisect.bisect_right(idx, va) - 1
        if i < 0:
            return None
        cand = self.rodata[i]
        if cand[0] <= va <= cand[0] + len(cand[2]):
            return cand
        return None

    def funcion_de_rva(self, rva: int) -> Funcion | None:
        i = bisect.bisect_right(self._rvas, rva) - 1
        if i < 0:
            return None
        f = self._orden[i]
        if rva < f.rva + max(f.tamano, 1):
            return f
        return None

    # --------------------------------------------------------------- cadenas
    def extraer_cadenas(self, minimo: int = MIN_CADENA) -> list[tuple[int, int, str]]:
        """Cadenas ASCII de la imagen mapeada, sin la tabla de funciones ni la export."""
        pe = self.pe
        excluir = []
        exp = self._export_rva("nxw_game_functions")
        rva_cuenta = self._export_rva("nxw_game_function_count")
        off_cuenta = pe.va_a_offset(rva_cuenta) if rva_cuenta is not None else None
        if exp is not None and off_cuenta is not None:
            cuenta = struct.unpack_from("<I", pe._buf, off_cuenta)[0]
            excluir.append((exp, exp + cuenta * TAM_REGISTRO))
        d_rva, d_tam = pe.directorio(0)
        if d_rva:
            excluir.append((d_rva - 16, d_rva + d_tam + 16))

        salida = []
        patron = re.compile(rb"[\x20-\x7e]{%d,}" % minimo)
        for s in pe.secciones:
            if s.nombre not in (".text", ".rdata"):
                continue
            datos = pe.leer(s.raw_ptr, s.raw_size)
            for m in patron.finditer(datos):
                va = s.va + m.start()
                if any(a <= va < b for a, b in excluir):
                    continue
                salida.append((va, s.raw_ptr + m.start(), m.group().decode("latin-1")))
        self.cadenas = salida
        self._cadenas_va = [c[0] for c in salida]
        return salida

    def cadena_que_contiene(self, va: int) -> tuple[int, int, str] | None:
        """Cadena cuyo rango [va, va+len] incluye la direccion dada."""
        i = bisect.bisect_right(self._cadenas_va, va) - 1
        if i < 0:
            return None
        cand = self.cadenas[i]
        if cand[0] <= va <= cand[0] + len(cand[2]):
            return cand
        return None

    # ----------------------------------------------------------- referencias
    def referencias(self, trozo: int = 16 << 20) -> list[tuple[int, int]]:
        """Todas las referencias RIP-relativas del .text: (rva de la instruccion, destino).

        Reconoce las formas directas de x64: `lea/mov/cmp/add r64, [rip+disp32]` con o
        sin prefijo REX (el destino se calcula desde el final de la instruccion, por eso
        se prueban las dos longitudes, 6 y 7 bytes).
        """
        pe = self.pe
        sec = next(s for s in pe.secciones if s.nombre == ".text")
        salida: list[tuple[int, int]] = []
        total = sec.raw_size
        base = 0
        while base < total:
            n = min(trozo, total - base)
            crudo = pe.leer(sec.raw_ptr + base, min(n + 8, total - base))
            for m in _PATRON_RIP.finditer(crudo):
                pos = m.start()
                if pos >= n:
                    break
                disp = int.from_bytes(crudo[pos + 2:pos + 6], "little", signed=True)
                for adelanto, corrimiento in ((7, -1), (6, 0)):
                    destino = sec.va + base + pos + adelanto + disp
                    if pe.seccion_de_va(destino) is None:
                        continue
                    if corrimiento and not (0x40 <= crudo[pos - 1] <= 0x4F):
                        continue
                    salida.append((sec.va + base + pos + corrimiento, destino))
            if n >= total - base:
                break
            base += n
        return salida


# ------------------------------------------------------------------------ CLI
def _fmt(direccion: int, ancho: int = 10) -> str:
    return f"{direccion:#0{ancho}x}"


def _candidatas(mapa: Mapa, pe: PE, a) -> int:
    """Resuelve desplazamientos del modulo `main` contra la tabla del DLL.

    Para cada uno: funcion traducida (RVA, VA, offset, tamano) y los datos de invitado
    que toca, contando cuantas de esas referencias caen en una cadena de la rodata.
    """
    filas = []
    with open(a.candidatas, encoding="utf-8") as fh:
        for linea in fh:
            linea = linea.strip()
            if not linea or linea.startswith("#"):
                continue
            partes = linea.split("\t")
            filas.append((partes[0], partes[1] if len(partes) > 1 else "",
                          partes[2] if len(partes) > 2 else ""))

    if a.rodata:
        n = mapa.cargar_rodata(a.rodata, int(a.rodata_va, 16))
        print(f"rodata del invitado: {n} cadenas indexadas desde {int(a.rodata_va, 16):#x}",
              file=sys.stderr)
    refs = mapa.referencias_guest() if a.cadenas_dentro else []
    if refs:
        en_cadena = sum(1 for _ins, dest in refs if mapa.cadena_guest(dest) is not None)
        print(f"referencias a datos de invitado (mov imm64): {len(refs)}, "
              f"a una cadena de rodata: {en_cadena}", file=sys.stderr)
    por_ins: dict[int, list[int]] = {}
    for ins, dest in refs:
        por_ins.setdefault(ins, []).append(dest)
    ins_ordenadas = sorted(por_ins)

    cabecera = ("guest_va\trva\tva\toffset\ttamano\tetiqueta\tdatos_guest\tcadenas"
                "\tejemplo\tmotivo")
    print(cabecera)
    salida = [cabecera]
    resueltas = 0
    for offset, etiqueta, motivo in filas:
        rel = int(offset, 16)
        f = mapa.funcion_de_guest(rel)
        if f is None:
            print(f"{BASE_GUEST + rel:#x}\t-\t-\t-\t-\t{etiqueta}\t0\t0\t\t{motivo}")
            continue
        resueltas += 1
        datos, cadenas, ejemplo = 0, 0, ""
        if ins_ordenadas:
            ini = bisect.bisect_left(ins_ordenadas, f.rva)
            fin = bisect.bisect_left(ins_ordenadas, f.rva + max(f.tamano, 1))
            for ins in ins_ordenadas[ini:fin]:
                datos += len(por_ins[ins])
                for dest in por_ins[ins]:
                    cand = mapa.cadena_guest(dest)
                    if cand is None:
                        continue
                    cadenas += 1
                    if not ejemplo and re.fullmatch(r"[A-Za-z_][\w:./<>~*&\[\]]{4,70}", cand[2]):
                        ejemplo = cand[2]
        fila = (f"{BASE_GUEST + f.guest_va:#x}\t{f.rva:#x}\t{pe.image_base + f.rva:#x}\t"
                f"{pe.va_a_offset(f.rva):#x}\t{f.tamano}\t{etiqueta}\t{datos}\t{cadenas}\t"
                f"{ejemplo}\t{motivo}")
        print(fila)
        salida.append(fila)
    print(f"\nresueltas {resueltas} de {len(filas)}", file=sys.stderr)
    if a.tsv_out:
        with open(a.tsv_out, "w", encoding="utf-8") as fh:
            fh.write("\n".join(salida) + "\n")
        print(f"tabla -> {a.tsv_out}", file=sys.stderr)
    return 0


def _cadena_a_funcion(mapa: Mapa, pe: PE, a) -> int:
    """De una cadena de la rodata del invitado a las funciones nativas que la usan."""
    refs = mapa.referencias_guest()
    por_destino: dict[int, list[int]] = {}
    for ins, dest in refs:
        por_destino.setdefault(dest, []).append(ins)
    for texto in a.cadena_texto:
        pos = mapa._rodata_bytes.find(texto.encode("latin-1"))
        if pos < 0:
            print(f"{texto!r}: no esta en la rodata indexada")
            continue
        va = mapa.rodata_va + pos
        usos = por_destino.get(va, [])
        print(f"\n{texto!r} -> rodata va {va:#x} (modulo {va - BASE_GUEST:#x}), "
              f"{len(usos)} referencias directas")
        for ins in usos:
            f = mapa.funcion_de_rva(ins)
            if f is None:
                print(f"  ins {ins:#x}: fuera de la tabla de funciones")
                continue
            print(f"  ins rva={ins:#x} va={pe.image_base + ins:#x} -> funcion "
                  f"guest={BASE_GUEST + f.guest_va:#x} rva={f.rva:#x} "
                  f"va={pe.image_base + f.rva:#x} offset={pe.va_a_offset(f.rva):#x} "
                  f"tamano={f.tamano}")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Mapa de funciones, cadenas y referencias.")
    ap.add_argument("--dll", default=os.environ.get("PKP_GAME_DLL"))
    ap.add_argument("--tabla", action="store_true", help="resumen de la tabla de funciones")
    ap.add_argument("--buscar", action="append", default=[], help="subcadena (varias veces)")
    ap.add_argument("--buscar-re", action="append", default=[], help="regex (varias veces)")
    ap.add_argument("--minimo", type=int, default=MIN_CADENA)
    ap.add_argument("--refs", action="store_true", help="incluye referencias de codigo")
    ap.add_argument("--cadenas-tsv")
    ap.add_argument("--refs-tsv")
    ap.add_argument("--candidatas",
                    help="TSV (desplazamiento_en_main<TAB>etiqueta<TAB>motivo) a resolver")
    ap.add_argument("--cadenas-dentro", action="store_true",
                    help="con --candidatas: datos de invitado tocados y cadenas")
    ap.add_argument("--rodata", help="segmento rodata descomprimido del invitado (main)")
    ap.add_argument("--rodata-va", default="0x274a000",
                    help="direccion de invitado donde empieza ese rodata")
    ap.add_argument("--cadena-texto", action="append", default=[],
                    help="cadena del invitado: de su direccion a las funciones que la usan")
    ap.add_argument("--tsv-out", help="escribe la tabla de candidatas resuelta en esta ruta")
    ap.add_argument("--export-rvas", action="store_true",
                    help="imprime las RVAs de las exportaciones y sale")
    a = ap.parse_args(argv)
    if not a.dll:
        print("falta --dll (o PKP_GAME_DLL)", file=sys.stderr)
        return 2

    pe = abrir(a.dll, con_entropia=False)
    mapa = Mapa(pe)
    if a.export_rvas:
        for n in ("nxw_game_abi", "nxw_game_build_id", "nxw_game_function_count",
                  "nxw_game_functions"):
            print(f"{n}\t{mapa._export_rva(n):#x}")
        return 0

    funciones = mapa.leer_tabla()
    if a.rodata:
        n = mapa.cargar_rodata(a.rodata, int(a.rodata_va, 16))
        print(f"rodata del invitado: {n} cadenas indexadas desde "
              f"{BASE_GUEST + int(a.rodata_va, 16):#x}", file=sys.stderr)
    if a.cadena_texto:
        return _cadena_a_funcion(mapa, pe, a)
    if a.candidatas:
        return _candidatas(mapa, pe, a)
    if a.tabla:
        tipos = {}
        for f in funciones:
            tipos[f.tipo] = tipos.get(f.tipo, 0) + 1
        rvas = [f.rva for f in funciones]
        guests = [f.guest_va for f in funciones]
        print(f"funciones           : {len(funciones):,}")
        print(f"tipos               : { {hex(k): v for k, v in tipos.items()} }")
        print(f"guest VA            : {BASE_GUEST + min(guests):#x} .. "
              f"{BASE_GUEST + max(guests):#x}")
        print(f"rva de codigo       : {min(rvas):#x} .. {max(rvas):#x} "
              f"(dentro de .text: {sum(1 for r in rvas if 0x1000 <= r < 0x17984000)}/{len(rvas)})")
        tam = sorted(f.tamano for f in mapa._orden)
        print(f"tamano por funcion  : min {tam[0]} mediana {tam[len(tam) // 2]} max {tam[-1]}")
        print(f"monotonia del guest : "
              f"{all(b.guest_va > a_.guest_va for a_, b in zip(funciones, funciones[1:]))}")
        return 0

    cadenas = mapa.extraer_cadenas(a.minimo)
    if a.cadenas_tsv:
        with open(a.cadenas_tsv, "w", encoding="utf-8") as fh:
            fh.write("va\toffset\tlongitud\n")
            for va, off, txt in cadenas:
                fh.write(f"{va:#x}\t{off:#x}\t{len(txt)}\n")
        print(f"cadenas -> {a.cadenas_tsv} ({len(cadenas)} filas, sin texto)")

    patrones = [re.compile(re.escape(t), re.IGNORECASE) for t in a.buscar]
    patrones += [re.compile(r, re.IGNORECASE) for r in a.buscar_re]
    if not patrones:
        print(f"cadenas: {len(cadenas)} (usa --buscar/--buscar-re para filtrar)")
        return 0

    elegidas = [c for c in cadenas if any(p.search(c[2]) for p in patrones)]
    print(f"cadenas que casan: {len(elegidas)} de {len(cadenas)}")

    refs = mapa.referencias() if a.refs else []
    por_destino: dict[int, list[int]] = {}
    for rva, dest in refs:
        por_destino.setdefault(dest, []).append(rva)
    if a.refs_tsv and refs:
        with open(a.refs_tsv, "w", encoding="utf-8") as fh:
            fh.write("instruccion_rva\tdestino_va\n")
            for rva, dest in refs:
                fh.write(f"{rva:#x}\t{dest:#x}\n")
        print(f"referencias -> {a.refs_tsv} ({len(refs)} filas)")

    for va, off, txt in elegidas:
        print(f"\ncadena va={va:#x} offset={off:#x} len={len(txt)}")
        if not a.refs:
            continue
        tocada = set()
        for d in range(va, va + len(txt) + 1):
            for ins in por_destino.get(d, ()):
                ff = mapa.funcion_de_rva(ins)
                if ff is None:
                    print(f"  ref ins={ins:#x} -> fuera de la tabla de funciones")
                    continue
                clave = (ff.guest_va, ins)
                if clave in tocada:
                    continue
                tocada.add(clave)
                print(f"  ref ins_rva={ins:#x} ins_va={pe.image_base + ins:#x} "
                      f"fn_va={pe.image_base + ff.rva:#x} fn_off={pe.va_a_offset(ff.rva):#x} "
                      f"guest={BASE_GUEST + ff.guest_va:#x} tam={ff.tamano}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
