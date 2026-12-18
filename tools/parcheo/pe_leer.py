#!/usr/bin/env python3
"""pe_leer.py - lector de PE32+ sin dependencias, pensado para binarios enormes.

No carga el fichero entero en memoria: abre con `mmap` en solo lectura y lee
por offsets. Sirve para tres cosas:

  1. `cabecera`  - DOS/COFF/Opcional, caracteristicas, secciones y directorios.
  2. `directorios` - recorre los directorios que importan de verdad:
     importaciones, exportaciones, TLS, excepciones (.pdata = tabla de funciones),
     reubicaciones, load config (aqui vive el flag de Control Flow Guard).
  3. `entropia`  - entropia Shannon por seccion (detector de empacado).

Rutas: nunca dentro del codigo. La ruta del binario entra por `--dll` o por la
variable de entorno PKP_GAME_DLL.

Uso:
    python tools/parcheo/pe_leer.py --dll <ruta> --json build/probe/pe.json
    python tools/parcheo/pe_leer.py --dll <ruta>                # resumen legible
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import mmap
import os
import struct
import sys
from dataclasses import dataclass, field

MAGIC_PE32 = 0x10B
MAGIC_PE32_PLUS = 0x20B

# Indices de directorios de datos (PE/COFF spec, 3.4.1 "Data Directories").
DIR_EXPORT = 0
DIR_IMPORT = 1
DIR_RESOURCE = 2
DIR_EXCEPTION = 3
DIR_SECURITY = 4
DIR_BASERELOC = 5
DIR_DEBUG = 6
DIR_ARCH = 7
DIR_GLOBALPTR = 8
DIR_TLS = 9
DIR_LOADCFG = 10
DIR_BOUNDIMPORT = 11
DIR_IAT = 12
DIR_DELAYIMPORT = 13
DIR_CLR = 14
DIR_RESERVED = 15

DIR_NAMES = {
    DIR_EXPORT: "export",
    DIR_IMPORT: "import",
    DIR_RESOURCE: "resource",
    DIR_EXCEPTION: "exception(.pdata)",
    DIR_SECURITY: "security",
    DIR_BASERELOC: "basereloc",
    DIR_DEBUG: "debug",
    DIR_ARCH: "architecture",
    DIR_GLOBALPTR: "globalptr",
    DIR_TLS: "tls",
    DIR_LOADCFG: "loadconfig",
    DIR_BOUNDIMPORT: "boundimport",
    DIR_IAT: "iat",
    DIR_DELAYIMPORT: "delayimport",
    DIR_CLR: "clr",
}

# DllCharacteristics (PE/COFF spec 3.4.2) - solo los que cambian algo al parchear.
DLLCHARS = {
    0x0020: "HIGH_ENTROPY_VA",
    0x0040: "DYNAMIC_BASE",
    0x0080: "FORCE_INTEGRITY",
    0x0100: "NX_COMPAT",
    0x0200: "NO_ISOLATION",
    0x0400: "NO_SEH",
    0x0800: "NO_BIND",
    0x1000: "APPCONTAINER",
    0x2000: "WDM_DRIVER",
    0x4000: "GUARD_CF",
    0x8000: "TERMINAL_SERVER_AWARE",
}


@dataclass
class Seccion:
    nombre: str
    va: int
    vsize: int
    raw_ptr: int
    raw_size: int
    caracteristicas: int
    entropia: float = 0.0

    @property
    def fin_va(self) -> int:
        return self.va + max(self.vsize, self.raw_size)

    def contiene_va(self, va: int) -> bool:
        return self.va <= va < self.fin_va

    def va_a_offset(self, va: int) -> int | None:
        """VA -> offset de fichero. None si cae fuera del contenido inicializado."""
        if not self.contiene_va(va):
            return None
        delta = va - self.va
        if delta >= self.raw_size:
            return None  # cola virtual sin respaldo en fichero
        return self.raw_ptr + delta

    def offset_a_va(self, off: int) -> int | None:
        if self.raw_ptr <= off < self.raw_ptr + self.raw_size:
            return self.va + (off - self.raw_ptr)
        return None


@dataclass
class PE:
    ruta: str
    tamano: int
    sha256: str
    machine: int
    caracteristicas_coff: int
    subsystem: int
    image_base: int
    entry_point_rva: int
    section_align: int
    file_align: int
    dll_characteristics: int
    size_of_image: int
    size_of_headers: int
    number_of_rva_and_sizes: int
    directorios: list[tuple[int, int]] = field(default_factory=list)
    secciones: list[Seccion] = field(default_factory=list)
    # mmap del fichero, se asigna tras construir el objeto (no se serializa).
    _buf: "mmap.mmap" = field(default=None, repr=False)  # type: ignore[assignment]

    # ---------------------------------------------------------------- utilidades
    def leer(self, off: int, n: int) -> bytes:
        buf = self._buf
        if off < 0 or off + n > self.tamano or buf is None:
            raise ValueError(f"lectura fuera de fichero: off={off:#x} n={n}")
        return bytes(buf[off:off + n])

    def u32(self, off: int) -> int:
        return struct.unpack_from("<I", self._buf, off)[0]

    def u16(self, off: int) -> int:
        return struct.unpack_from("<H", self._buf, off)[0]

    def u64(self, off: int) -> int:
        return struct.unpack_from("<Q", self._buf, off)[0]

    def cadenas_c(self, off: int, maximo: int = 512) -> str:
        datos = bytearray()
        for i in range(maximo):
            b = self._buf[off + i]
            if b == 0:
                break
            datos.append(b)
        return datos.decode("latin-1")

    def seccion_de_rva(self, rva: int) -> Seccion | None:
        for s in self.secciones:
            if s.contiene_va(rva):
                return s
        return None

    # `Seccion.va` es, como en la cabecera PE, una RVA: el nombre viene del campo
    # `VirtualAddress`. Se conserva para no romper a quien ya lo use, pero el nombre
    # bueno es este.
    seccion_de_va = seccion_de_rva

    def rva_a_offset(self, rva: int) -> int | None:
        """RVA -> offset de fichero. None si cae fuera del contenido inicializado."""
        s = self.seccion_de_rva(rva)
        return None if s is None else s.va_a_offset(rva)

    def va_a_offset(self, va: int) -> int | None:
        """VA -> offset de fichero, aceptando VA absoluta o RVA.

        En una imagen cargada, VA = image_base + RVA. Como este lector trabaja con el
        fichero y no con el proceso, admite las dos formas: si el valor cae por encima
        de `image_base` se interpreta como VA absoluta y se le resta la base; si no,
        se toma como RVA. La forma inequivoca es `rva_a_offset`.
        """
        if va >= self.image_base:
            return self.rva_a_offset(va - self.image_base)
        return self.rva_a_offset(va)

    def va_de_rva(self, rva: int) -> int:
        """RVA -> VA absoluta en la imagen cargada (con la base preferida del PE)."""
        return self.image_base + rva

    def offset_a_va(self, off: int) -> int | None:
        for s in self.secciones:
            v = s.offset_a_va(off)
            if v is not None:
                return v
        return None

    def directorio(self, indice: int) -> tuple[int, int]:
        if indice < len(self.directorios):
            return self.directorios[indice]
        return (0, 0)


def _sha256_fichero(ruta: str, bloque: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        while True:
            trozo = fh.read(bloque)
            if not trozo:
                break
            h.update(trozo)
    return h.hexdigest()


def _entropia(datos: bytes) -> float:
    if not datos:
        return 0.0
    conteo = [0] * 256
    for b in datos:
        conteo[b] += 1
    n = len(datos)
    acc = 0.0
    for c in conteo:
        if c:
            p = c / n
            acc -= p * math.log2(p)
    return acc


def abrir(ruta: str, con_entropia: bool = True, muestra: int = 1 << 20) -> PE:
    """Abre y parsea el PE. `muestra` limita los bytes usados para la entropia."""
    tamano = os.path.getsize(ruta)
    fh = open(ruta, "rb")
    buf = mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ)

    if buf[0:2] != b"MZ":
        raise SystemExit(f"{ruta}: no es PE (falta firma MZ)")
    e_lfanew = struct.unpack_from("<I", buf, 0x3C)[0]
    if buf[e_lfanew:e_lfanew + 4] != b"PE\0\0":
        raise SystemExit(f"{ruta}: no es PE (falta firma PE en {e_lfanew:#x})")

    coff = e_lfanew + 4
    machine, nsec, _ts, _sym, _nsym, opt_size, chars = struct.unpack_from("<HHIIIHH", buf, coff)
    opt = coff + 20
    magic = struct.unpack_from("<H", buf, opt)[0]
    if magic not in (MAGIC_PE32, MAGIC_PE32_PLUS):
        raise SystemExit(f"{ruta}: magic desconocido {magic:#x}")

    es_plus = magic == MAGIC_PE32_PLUS
    entry = struct.unpack_from("<I", buf, opt + 16)[0]
    image_base = struct.unpack_from("<Q", buf, opt + 24)[0] if es_plus else \
        struct.unpack_from("<I", buf, opt + 28)[0]
    sec_align, file_align = struct.unpack_from("<II", buf, opt + 32)
    size_image = struct.unpack_from("<I", buf, opt + 56)[0]
    size_headers = struct.unpack_from("<I", buf, opt + 60)[0]
    subsystem = struct.unpack_from("<H", buf, opt + 68)[0]
    dllch = struct.unpack_from("<H", buf, opt + 70)[0]
    nrva = struct.unpack_from("<I", buf, opt + (108 if es_plus else 92))[0]
    dirs_off = opt + (112 if es_plus else 96)

    directorios = []
    for i in range(min(nrva, 16)):
        rva, tam = struct.unpack_from("<II", buf, dirs_off + i * 8)
        directorios.append((rva, tam))

    sec_off = opt + opt_size
    secciones = []
    for i in range(nsec):
        base = sec_off + i * 40
        nombre = bytes(buf[base:base + 8]).rstrip(b"\0").decode("latin-1")
        vsize, va, raw_size, raw_ptr = struct.unpack_from("<IIII", buf, base + 8)
        caracteristicas = struct.unpack_from("<I", buf, base + 36)[0]
        secciones.append(Seccion(nombre, va, vsize, raw_ptr, raw_size, caracteristicas))

    pe = PE(
        ruta=os.path.abspath(ruta),
        tamano=tamano,
        sha256=_sha256_fichero(ruta),
        machine=machine,
        caracteristicas_coff=chars,
        subsystem=subsystem,
        image_base=image_base,
        entry_point_rva=entry,
        section_align=sec_align,
        file_align=file_align,
        dll_characteristics=dllch,
        size_of_image=size_image,
        size_of_headers=size_headers,
        number_of_rva_and_sizes=nrva,
        directorios=directorios,
        secciones=secciones,
    )
    pe._buf = buf
    if con_entropia:
        for s in secciones:
            n = min(s.raw_size, muestra)
            s.entropia = _entropia(pe.leer(s.raw_ptr, n))
    return pe


# --------------------------------------------------------------------- lectores
def importaciones(pe: PE) -> list[dict]:
    """Tabla de importaciones: nombre de DLL, IAT RVA y cantidad de simbolos."""
    rva, _tam = pe.directorio(DIR_IMPORT)
    salida = []
    if not rva:
        return salida
    off = pe.va_a_offset(rva)
    while off is not None and off + 20 <= pe.tamano:
        oft, _ts, _chain, nombre_rva, first_thunk = struct.unpack_from("<IIIII", pe._buf, off)
        if nombre_rva == 0 and first_thunk == 0:
            break
        n_off = pe.va_a_offset(nombre_rva)
        nombre = pe.cadenas_c(n_off) if n_off is not None else "?"
        # Recuento de simbolos: recorre la ILT (OriginalFirstThunk) o la IAT.
        tabla = oft or first_thunk
        cuenta = 0
        detalle = []
        t_off = pe.va_a_offset(tabla) if tabla else None
        if t_off is not None:
            while cuenta < 100000:
                ent = struct.unpack_from("<Q", pe._buf, t_off + cuenta * 8)[0]
                if ent == 0:
                    break
                if not ent & (1 << 63):
                    h_off = pe.va_a_offset(ent & 0x7FFFFFFF)
                    if h_off is not None:
                        detalle.append(pe.cadenas_c(h_off + 2))
                else:
                    detalle.append(f"#{ent & 0xFFFF}")
                cuenta += 1
        salida.append({
            "dll": nombre,
            "iat_rva": first_thunk,
            "iat_va": pe.image_base + first_thunk,
            "simbolos": cuenta,
            "nombres": detalle,
            "fila_offset": off,
        })
        off += 20
    return salida


def exportaciones(pe: PE) -> dict:
    rva, tam = pe.directorio(DIR_EXPORT)
    if not rva or not tam:
        return {"rva": 0, "tamano": 0, "numero": 0, "nombres": []}
    off = pe.va_a_offset(rva)
    (_ch, _ts, _maj, _min, nombre_rva, base, n_func, n_nom,
     dir_func, dir_nom, dir_ord) = struct.unpack_from("<IIHHIIIIIII", pe._buf, off)
    nombres = []
    n_off = pe.va_a_offset(dir_nom)
    if n_off is not None:
        for i in range(n_nom):
            nn_rva = struct.unpack_from("<I", pe._buf, n_off + i * 4)[0]
            h = pe.va_a_offset(nn_rva)
            if h is not None:
                nombres.append(pe.cadenas_c(h))
    return {"rva": rva, "tamano": tam, "base": base, "numero": n_func,
            "nombres_exportados": n_nom, "nombres": nombres}


def tls(pe: PE) -> dict:
    rva, tam = pe.directorio(DIR_TLS)
    if not rva:
        return {"rva": 0, "tamano": 0, "presente": False}
    off = pe.va_a_offset(rva)
    if off is None:
        return {"rva": rva, "tamano": tam, "presente": False}
    (start, end, index_rva, callbacks_va, zero_fill, chars) = struct.unpack_from(
        "<QQQQII", pe._buf, off)
    n_callbacks = 0
    cb_off = pe.va_a_offset(callbacks_va) if callbacks_va else None
    if cb_off is not None:
        while True:
            v = struct.unpack_from("<Q", pe._buf, cb_off + n_callbacks * 8)[0]
            if v == 0:
                break
            n_callbacks += 1
    return {"rva": rva, "tamano": tam, "presente": True,
            "start_va": start, "end_va": end, "bytes": end - start if end > start else 0,
            "index_rva": index_rva, "callbacks_va": callbacks_va,
            "callbacks": n_callbacks, "zero_fill": zero_fill, "caracteristicas": chars}


def funciones_pdata(pe: PE, limite: int | None = None) -> list[tuple[int, int, int]]:
    """Tabla .pdata: RUNTIME_FUNCTION de 12 bytes (begin RVA, end RVA, unwind RVA).

    Es la lista de funciones que el propio compilador declaro para el desempaquetado
    de excepciones: la mejor medida del numero de funciones del binario.
    """
    rva, tam = pe.directorio(DIR_EXCEPTION)
    if not rva or not tam:
        return []
    off = pe.va_a_offset(rva)
    n = tam // 12
    if limite:
        n = min(n, limite)
    salida = []
    for i in range(n):
        b, e, u = struct.unpack_from("<III", pe._buf, off + i * 12)
        salida.append((b, e, u))
    return salida


def load_config(pe: PE) -> dict:
    """Load config: incluye los flags de Guard CF (presencia de CFG real)."""
    rva, tam = pe.directorio(DIR_LOADCFG)
    if not rva or not tam:
        return {"presente": False}
    off = pe.va_a_offset(rva)
    if off is None:
        return {"presente": False}
    # Campos de interes por offset dentro de IMAGE_LOAD_CONFIG_DIRECTORY64.
    tam_struct = struct.unpack_from("<I", pe._buf, off)[0]
    guard_flags = struct.unpack_from("<I", pe._buf, off + 0x90)[0] if tam_struct >= 0x94 else None
    security_cookie = (struct.unpack_from("<Q", pe._buf, off + 0x58)[0]
                       if tam_struct >= 0x60 else None)
    return {"presente": True, "rva": rva, "tamano": tam, "tamano_declarado": tam_struct,
            "guard_flags": guard_flags, "security_cookie": security_cookie}


def reubicaciones(pe: PE) -> dict:
    rva, tam = pe.directorio(DIR_BASERELOC)
    if not rva or not tam:
        return {"presente": False, "bloques": 0, "entradas": 0}
    off = pe.va_a_offset(rva)
    pos, bloques, entradas = 0, 0, 0
    tipos = {}
    while pos + 8 <= tam:
        pagina, bloque_tam = struct.unpack_from("<II", pe._buf, off + pos)
        if bloque_tam == 0:
            break
        bloques += 1
        n = (bloque_tam - 8) // 2
        for i in range(n):
            w = struct.unpack_from("<H", pe._buf, off + pos + 8 + i * 2)[0]
            tipo = w >> 12
            tipos[tipo] = tipos.get(tipo, 0) + 1
            entradas += 1
        pos += bloque_tam
    return {"presente": True, "bloques": bloques, "entradas": entradas, "tipos": tipos}


def debug_dir(pe: PE) -> list[dict]:
    rva, tam = pe.directorio(DIR_DEBUG)
    if not rva or not tam:
        return []
    off = pe.va_a_offset(rva)
    salida = []
    for i in range(tam // 28):
        base = off + i * 28
        (chars, _ts, maj, min_, tipo, tam_datos, _addr, ptr) = struct.unpack_from(
            "<IIHHIIII", pe._buf, base)
        d_off = pe.va_a_offset(ptr) if ptr else None
        datos = pe.leer(d_off, min(tam_datos, 256)) if d_off is not None and tam_datos else b""
        salida.append({"tipo": tipo, "caracteristicas": chars, "tamano_datos": tam_datos,
                       "major": maj, "minor": min_, "datos_offset": d_off,
                       "primeros_bytes": datos[:32].hex() if datos else ""})
    return salida


# ----------------------------------------------------------------------- CLI
def resumen(pe: PE) -> str:
    L = []
    L.append(f"fichero      : {pe.ruta}")
    L.append(f"tamano       : {pe.tamano:,} B ({pe.tamano / 2**20:.1f} MiB)")
    L.append(f"sha256       : {pe.sha256}")
    L.append(f"machine      : {pe.machine:#06x}   subsystem {pe.subsystem}   "
             f"imageBase {pe.image_base:#x}   entryRVA {pe.entry_point_rva:#x}")
    L.append(f"alineacion   : seccion {pe.section_align:#x}  fichero {pe.file_align:#x}  "
             f"sizeOfImage {pe.size_of_image:#x}")
    chars = [n for b, n in sorted(DLLCHARS.items()) if pe.dll_characteristics & b]
    L.append(f"dllchars     : {pe.dll_characteristics:#06x} -> {', '.join(chars) or '(ninguno)'}")
    L.append("")
    L.append("secciones")
    L.append(f"  {'nombre':10} {'RVA':>12} {'vsize':>12} {'raw_ptr':>12} "
             f"{'raw_size':>12} {'entropia':>9}")
    for s in pe.secciones:
        L.append(f"  {s.nombre:10} {s.va:#12x} {s.vsize:12,} {s.raw_ptr:#12x} {s.raw_size:12,} "
                 f"{s.entropia:9.4f}")
    L.append("")
    L.append("directorios")
    for i, (rva, tam) in enumerate(pe.directorios):
        if rva or tam:
            L.append(f"  {i:2} {DIR_NAMES.get(i, '?'):20} rva {rva:#10x}  tam {tam:>12,}")
    tel = tls(pe)
    L.append("")
    L.append(f"tls          : presente={tel['presente']} "
             f"bytes={tel.get('bytes', 0)} callbacks={tel.get('callbacks', 0)}")
    lc = load_config(pe)
    if lc.get("presente"):
        L.append(f"loadconfig   : tam declarado {lc['tamano_declarado']:#x}  "
                 f"guard_flags {lc['guard_flags']}  security_cookie {lc['security_cookie']:#x}")
        L.append(f"               (bit 0 de GuardFlags = CF_INSTRUMENTED; "
                 f"bit 8 = CF_FUNCTION_TABLE_PRESENT)")
    imp = importaciones(pe)
    total_simbolos = sum(d["simbolos"] for d in imp)
    L.append(f"imports      : {len(imp)} DLLs, {total_simbolos} simbolos")
    for d in imp:
        L.append(f"  {d['dll']:34} {d['simbolos']:5} simbolos  IAT VA {d['iat_va']:#x}")
    exp = exportaciones(pe)
    L.append(f"exports      : {exp['numero']} funciones, {exp['nombres_exportados']} nombres "
             f"(rva {exp['rva']:#x}, tam {exp['tamano']})")
    for n in exp["nombres"][:20]:
        L.append(f"  exportado: {n}")
    rel = reubicaciones(pe)
    L.append(f"reubicaciones: presente={rel['presente']} bloques={rel['bloques']} "
             f"entradas={rel['entradas']} tipos={rel.get('tipos')}")
    dbg = debug_dir(pe)
    L.append(f"debug        : {len(dbg)} entradas")
    for d in dbg:
        L.append(f"  tipo {d['tipo']} tam {d['tamano_datos']} off {d['datos_offset']} "
                 f"bytes {d['primeros_bytes'][:40]}")
    return "\n".join(L)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Lector de PE32+ sin dependencias.")
    ap.add_argument("--dll", default=os.environ.get("PKP_GAME_DLL"),
                    help="ruta del PE (o PKP_GAME_DLL)")
    ap.add_argument("--json", help="escribe el resumen estructurado en esta ruta")
    ap.add_argument("--sin-entropia", action="store_true")
    a = ap.parse_args(argv)
    if not a.dll:
        print("falta --dll (o PKP_GAME_DLL)", file=sys.stderr)
        return 2
    pe = abrir(a.dll, con_entropia=not a.sin_entropia)
    texto = resumen(pe)
    print(texto)
    if a.json:
        datos = {
            "ruta": pe.ruta, "tamano": pe.tamano, "sha256": pe.sha256,
            "machine": pe.machine, "subsystem": pe.subsystem,
            "image_base": pe.image_base, "entry_point_rva": pe.entry_point_rva,
            "dll_characteristics": pe.dll_characteristics,
            "dll_characteristics_nombres": [n for b, n in sorted(DLLCHARS.items())
                                            if pe.dll_characteristics & b],
            "secciones": [{"nombre": s.nombre, "va": s.va, "vsize": s.vsize,
                           "raw_ptr": s.raw_ptr, "raw_size": s.raw_size,
                           "caracteristicas": s.caracteristicas,
                           "entropia": round(s.entropia, 4)} for s in pe.secciones],
            "directorios": [{"i": i, "nombre": DIR_NAMES.get(i, "?"), "rva": r, "tam": t}
                            for i, (r, t) in enumerate(pe.directorios) if r or t],
            "tls": tls(pe),
            "load_config": load_config(pe),
            "imports": importaciones(pe),
            "exports": exportaciones(pe),
            "reubicaciones": reubicaciones(pe),
            "pdata_entradas": len(funciones_pdata(pe)),
            "debug": debug_dir(pe),
        }
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump(datos, fh, ensure_ascii=False, indent=1)
        print(f"\njson -> {a.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
