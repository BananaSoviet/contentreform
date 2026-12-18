#!/usr/bin/env python3
"""nso_pack.py - recompone un NSO0 con los segmentos reescritos y lo verifica.

`tools/nso_dump.py` descomprime (LZ4 formato bloque) y escribe los tres segmentos.
Este hace el camino de vuelta: aplica ediciones sobre los segmentos, **recomprime**
lo que toca con LZ4 formato bloque, reescribe la cabecera NSO0 (offsets en el
fichero, tamanos empaquetados y sha256 de los segmentos) y deja un `main`
ejecutable, no solo una imagen.

Uso:

    # escribir el ejecutable parcheado (y verificarlo de las tres formas)
    python tools/nso_pack.py escribir --nso <exefs/main> --espec <parche.json> \
        --out build/t_8b72c75c/exefs-parcheado

    # solo verificar un ejecutable ya escrito, contra su original (tres comprobaciones)
    python tools/nso_pack.py verificar --nso <exefs/main> --candidato <main nuevo> \
        --espec <parche.json>

    # ediciones a mano, sin fichero de parche (una por --edicion)
    python tools/nso_pack.py escribir --nso <main> --out <carpeta> \
        --edicion 0x017a2988:6b190054:1f2003d5 --edicion 0x017a2a58:eb120054:1f2003d5

Las tres comprobaciones, siempre las tres, antes de decir nada:

    (a) el `main` nuevo descomprime con el decodificador de `tools/nso_dump.py` y
        los tres segmentos casan con los `sha256` que declara su propia cabecera;
    (b) los bytes distintos contra el original estan **exactamente** en los offsets
        de las ediciones y en ningun otro sitio (segmento a segmento: lo comprimido
        cambia entero por definicion, la comparacion es de los bytes descomprimidos);
    (c) el desensamblado de la ventana tocada sigue dando `nop` donde toca.

La (c) no necesita dependencias: decodifica las dos instrucciones que el parche
toca (`nop` y `b.cond`) con el patron de bits de ARM64. Si capstone esta
instalado en el interprete, ademas imprime la ventana completa desensamblada.

El ejecutable de origen se abre **solo en lectura**. La salida no puede caer
dentro de su carpeta: el dump es de solo lectura (regla del proyecto).
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import struct
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)

#: cabecera NSO0: 0x100 B fijos; los segmentos empiezan detras (en este `main`, en 0x10A).
CABECERA = 0x100

#: `nop` de ARM64 (0xD503201F), como se lee en el fichero (little endian).
NOP = b"\x1f\x20\x03\xd5"

_COND = ("eq", "ne", "cs", "cc", "mi", "pl", "vs", "vc", "hi", "ls", "ge", "lt", "gt", "le", "al")


class NsoPackError(Exception):
    """No se puede escribir el ejecutable por lo que sea; el mensaje dice que."""

    def __init__(self, mensaje: str, code: int = 1):
        super().__init__(mensaje)
        self.exit_code = code


# --------------------------------------------------------------------------- LZ4 (bloque)


def _emitir_literales(out: bytearray, src: bytes, longitud: int, desde: int) -> None:
    """Copia `longitud` literales de `src` a `out`, con la extension de longitud del formato."""
    if longitud >= 15:
        resto = longitud - 15
        while resto >= 255:
            out.append(255)
            resto -= 255
        out.append(resto)
    out += src[desde:desde + longitud]


def lz4_block_compress(src: bytes) -> bytes:
    """Comprime un bloque LZ4 (formato bloque, sin cabecera de frame).

    Greedy con tabla de hash de 4 bytes. Respeta las dos reglas del formato
    (`lz4_Block_format.md`): un match no empieza en los ultimos 12 bytes y el
    bloque acaba con al menos 5 literales. El decodificador de `tools/nso_dump.py`
    y el del cargador (`windows/src/nxload/src/lz4.cpp` del port nativo) son el
    mismo algoritmo, asi que lo que sale de aqui entra alli.
    """
    n = len(src)
    if n == 0:
        return b""
    out = bytearray()
    ancla = 0

    if n < 13:  # demasiado corto para un match: todo literales
        out.append(min(n, 15) << 4)
        _emitir_literales(out, src, n, 0)
        return bytes(out)

    tabla: dict[bytes, int] = {}
    i = 0
    limite = n - 12  # ningun match empieza despues de aqui
    while i < limite:
        clave = src[i:i + 4]
        candidato = tabla.get(clave)
        tabla[clave] = i
        if candidato is None or i - candidato > 0xFFFF:
            i += 1
            continue
        # longitud del match, sin comerse los ultimos 5 bytes del bloque
        maximo = n - 5 - i
        largo = 4
        paso = 32
        a = candidato + 4
        b = i + 4
        while largo + paso <= maximo and src[a:a + paso] == src[b:b + paso]:
            a += paso
            b += paso
            largo += paso
        while largo < maximo and src[a] == src[b]:
            a += 1
            b += 1
            largo += 1
        literales = i - ancla
        codigo_match = largo - 4
        out.append((min(literales, 15) << 4) | min(codigo_match, 15))
        _emitir_literales(out, src, literales, ancla)
        out += struct.pack("<H", i - candidato)
        if codigo_match >= 15:
            resto = codigo_match - 15
            while resto >= 255:
                out.append(255)
                resto -= 255
            out.append(resto)
        i += largo
        ancla = i
        # el formato no exige insertar las posiciones del match; se inserta la ultima
        # util para no perder el siguiente solapamiento barato
        if i - 2 < limite:
            tabla[src[i - 2:i + 2]] = i - 2

    # ultimos literales (>= 5 B por la regla del formato)
    literales = n - ancla
    out.append(min(literales, 15) << 4)
    if literales >= 15:
        resto = literales - 15
        while resto >= 255:
            out.append(255)
            resto -= 255
        out.append(resto)
    out += src[ancla:]
    return bytes(out)


# --------------------------------------------------------------------------- ARM64 minimo


def describir_instruccion(palabra: int) -> str:
    """Texto de la instruccion para las dos familias que este parche toca.

    No pretende ser un desensamblador: `nop` y `b.cond` tienen patrones de bits
    fijos y se decodifican enteros, que es lo que la comprobacion (c) necesita.
    Cualquier otra palabra se devuelve como su hex, sin inventarse nada.
    """
    if palabra == 0xD503201F:
        return "nop"
    if (palabra & 0xFF000010) == 0x54000000 and (palabra & 0xF) < 0xE:
        cond = _COND[palabra & 0xF]
        imm = (palabra >> 5) & 0x7FFFF
        if imm & 0x40000:
            imm -= 0x80000
        return "b.%s #%+d" % (cond, imm << 2)
    return "%08x" % palabra


def ventana_desensamblada(texto: bytes, offset: int, antes: int = 2, despues: int = 2) -> list[str]:
    lineas = []
    for k in range(-antes, despues + 1):
        pos = offset + 4 * k
        if pos < 0 or pos + 4 > len(texto):
            continue
        palabra = struct.unpack_from("<I", texto, pos)[0]
        marca = ">>" if k == 0 else "  "
        lineas.append("%s %08x  %08x  %s" % (marca, pos, palabra, describir_instruccion(palabra)))
    return lineas


def capstone_disponible():
    try:
        import capstone  # noqa: F401
        return capstone
    except Exception:
        return None


# --------------------------------------------------------------------------- lectura del parche


def cargar_ediciones(espec: str | None, sueltas: list[str]) -> tuple[list[dict], dict | None]:
    """Devuelve las ediciones y (si hay fichero) el bloque `juego` de la espec."""
    ediciones: list[dict] = []
    juego = None
    if espec:
        with open(espec, "r", encoding="utf-8") as fh:
            datos = json.load(fh)
        juego = datos.get("juego")
        for e in datos.get("ediciones", []):
            ediciones.append({
                "segmento": e["segmento"],
                "offset": int(str(e["offset"]), 0),
                "esperado": bytes.fromhex(e["esperado"]),
                "nuevo": bytes.fromhex(e["nuevo"]),
                "motivo": e.get("motivo", ""),
            })
    for s in sueltas:
        partes = s.split(":")
        if len(partes) != 3:
            raise NsoPackError("--edicion quiere offset:esperado:nuevo (hex), no %r" % s, 2)
        ediciones.append({
            "segmento": "text",
            "offset": int(partes[0], 0),
            "esperado": bytes.fromhex(partes[1]),
            "nuevo": bytes.fromhex(partes[2]),
            "motivo": "a mano",
        })
    if not ediciones:
        raise NsoPackError("no hay ninguna edicion: pasa --espec o --edicion", 2)
    return ediciones, juego


def _nso_dump():
    """Carga `tools/nso_dump.py` por ruta: es la unica copia del decodificador."""
    ruta = os.path.join(AQUI, "nso_dump.py")
    if not os.path.isfile(ruta):
        raise NsoPackError("falta %s: sin decodificador no se puede recomponer nada" % ruta, 2)
    spec = importlib.util.spec_from_file_location("nso_dump", ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def sha256(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


# --------------------------------------------------------------------------- componer


def descomponer(nso, datos: bytes) -> tuple[dict, dict]:
    cabecera = nso.read_header(datos[:CABECERA])
    segmentos = {}
    for s in cabecera["segments"]:
        crudo = datos[s["file_offset"]:s["file_offset"] + s["packed_size"]]
        if len(crudo) != s["packed_size"]:
            raise NsoPackError("%s: el segmento se sale del fichero (%d B pedidos en %#x)"
                               % (s["name"], s["packed_size"], s["file_offset"]), 4)
        segmentos[s["name"]] = (nso.lz4_block_decompress(crudo, s["size"])
                                if s["compressed"] else crudo)
    return cabecera, segmentos


def aplicar_ediciones(segmentos: dict, ediciones: list[dict]) -> dict:
    """Aplica las ediciones sobre una copia de los segmentos y coteja los bytes esperados."""
    nuevos = {k: bytearray(v) for k, v in segmentos.items()}
    for e in ediciones:
        nombre, off, esperado, nuevo = e["segmento"], e["offset"], e["esperado"], e["nuevo"]
        if nombre not in nuevos:
            raise NsoPackError("edicion en un segmento que no existe: %s" % nombre, 2)
        if len(esperado) != len(nuevo):
            raise NsoPackError("%s %#x: `esperado` y `nuevo` miden distinto" % (nombre, off), 2)
        destino = nuevos[nombre]
        if off < 0 or off + len(esperado) > len(destino):
            raise NsoPackError("%s %#x: la edicion se sale del segmento (%d B)"
                               % (nombre, off, len(destino)), 4)
        hay = bytes(destino[off:off + len(esperado)])
        if hay != esperado:
            raise NsoPackError("%s %#x: hay %s y el parche espera %s"
                               % (nombre, off, hay.hex(), esperado.hex()), 4)
        destino[off:off + len(nuevo)] = nuevo
    return {k: bytes(v) for k, v in nuevos.items()}


def recomponer(nso, original: bytes, cabecera: dict, segmentos: dict) -> tuple[bytes, dict]:
    """Escribe el NSO0 nuevo: cabecera + segmentos, recompresando lo que va comprimido."""
    cab = bytearray(original[:CABECERA])
    primero = cabecera["segments"][0]
    relleno = original[CABECERA:primero["file_offset"]]  # los bytes entre cabecera y text (se conservan)
    partes = [bytes(cab) + relleno]
    posicion = len(partes[0])
    info_segmentos = []
    for i, s in enumerate(cabecera["segments"]):
        datos = segmentos[s["name"]]
        empaquetado = lz4_block_compress(datos) if s["compressed"] else datos
        struct.pack_into("<I", cab, s["header_offset"], posicion)
        struct.pack_into("<I", cab, 0x60 + 4 * i, len(empaquetado))
        cab[0xA0 + 0x20 * i:0xC0 + 0x20 * i] = bytes.fromhex(sha256(datos))
        partes.append(empaquetado)
        info_segmentos.append({
            "name": s["name"],
            "file_offset": posicion,
            "packed_size": len(empaquetado),
            "size": s["size"],
            "sha256": sha256(datos),
            "comprimido": s["compressed"],
        })
        posicion += len(empaquetado)
    partes[0] = bytes(cab) + relleno
    nuevo = b"".join(partes)
    return nuevo, {"segmentos": info_segmentos, "tamano": len(nuevo)}


# --------------------------------------------------------------------------- verificar


def comprobar_a(nso, ruta: str) -> dict:
    """(a) el fichero nuevo descomprime y los tres segmentos casan con su cabecera."""
    with open(ruta, "rb") as fh:
        datos = fh.read()
    cabecera, segmentos = descomponer(nso, datos)
    filas = []
    for s in cabecera["segments"]:
        real = sha256(segmentos[s["name"]])
        filas.append({
            "name": s["name"],
            "size": len(segmentos[s["name"]]),
            "size_cabecera": s["size"],
            "sha256": real,
            "sha256_cabecera": s["sha256_in_header"],
            "ok": real == s["sha256_in_header"] and len(segmentos[s["name"]]) == s["size"],
        })
    return {"ok": all(f["ok"] for f in filas), "segmentos": filas,
            "tamano_fichero": len(datos), "build_id": cabecera["build_id"],
            "flags": cabecera["flags"]}


def comprobar_b(original: dict, candidato: dict, ediciones: list[dict]) -> dict:
    """(b) los bytes distintos estan exactamente en los offsets del parche."""
    permitidos = set()
    saltadas = []
    for e in ediciones:
        if e["esperado"] == e["nuevo"]:      # edicion que no cambia nada: no es un byte distinto
            saltadas.append("%s%+#x" % (e["segmento"], e["offset"]))
            continue
        for k in range(len(e["nuevo"])):
            permitidos.add((e["segmento"], e["offset"] + k))
    distintos = []
    for nombre, datos in original.items():
        nuevo = candidato[nombre]
        if len(datos) != len(nuevo):
            return {"ok": False, "motivo": "%s cambia de tamano: %d -> %d"
                    % (nombre, len(datos), len(nuevo)), "bytes": []}
        if datos == nuevo:
            continue
        for pos in range(len(datos)):
            if datos[pos] != nuevo[pos]:
                distintos.append((nombre, pos))
    fuera = [d for d in distintos if d not in permitidos]
    faltan = sorted(permitidos - set(distintos))
    return {
        "ok": not fuera and not faltan,
        "bytes": ["%s%+#x" % (n, p) for n, p in distintos],
        "cuenta": len(distintos),
        "fuera_del_parche": ["%s%+#x" % (n, p) for n, p in fuera],
        "esperados_sin_cambio": ["%s%+#x" % (n, p) for n, p in faltan],
        "ediciones_que_no_cambian_nada": saltadas,
    }


def comprobar_c(segmentos: dict, ediciones: list[dict], imprimir=print) -> dict:
    """(c) el desensamblado de la ventana tocada sigue dando nop donde toca."""
    texto = segmentos["text"]
    ok = True
    lineas = []
    cs = capstone_disponible()
    for e in ediciones:
        off = e["offset"]
        palabra = struct.unpack_from("<I", texto, off)[0]
        bien = texto[off:off + 4] == NOP
        ok = ok and bien
        lineas.append("== %#x" % off)
        lineas.extend(ventana_desensamblada(texto, off, antes=2, despues=2))
        if cs is not None:
            md = cs.Cs(cs.CS_ARCH_ARM64, cs.CS_MODE_ARM)
            inicio = max(0, off - 8)
            for ins in md.disasm(texto[inicio:off + 12], inicio):
                lineas.append("cs %08x  %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
        lineas.append("")
    for linea in lineas:
        imprimir(linea)
    return {"ok": ok, "capstone": cs is not None}


# --------------------------------------------------------------------------- CLI


def _sha256_fichero(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _dentro_de(ruta: str, carpeta: str) -> bool:
    r = os.path.normcase(os.path.abspath(ruta))
    c = os.path.normcase(os.path.abspath(carpeta))
    return r == c or r.startswith(c + os.sep)


def _cargar_original(ruta: str) -> bytes:
    if not os.path.isfile(ruta):
        raise NsoPackError("no existe el ejecutable: %s" % ruta, 2)
    with open(ruta, "rb") as fh:
        return fh.read()


def cmd_escribir(args) -> int:
    nso = _nso_dump()
    ediciones, juego = cargar_ediciones(args.espec, args.edicion)
    original = _cargar_original(args.nso)
    if _dentro_de(args.out, os.path.dirname(os.path.abspath(args.nso))):
        raise NsoPackError("la salida cae dentro de la carpeta del ejecutable original "
                           "(%s): el dump es de solo lectura" % args.out, 2)
    identidad = _sha256_fichero(args.nso)
    if juego and juego.get("sha256") and juego["sha256"] != identidad:
        raise NsoPackError("el ejecutable no es el que declara el parche: sha256 %s != %s"
                           % (identidad, juego["sha256"]), 3)

    cabecera, segmentos = descomponer(nso, original)
    print("origen   : %s" % args.nso)
    print("tamano   : %d B" % len(original))
    print("sha256   : %s" % identidad)
    print("build id : %s" % cabecera["build_id"])
    print()
    parcheados = aplicar_ediciones(segmentos, ediciones)
    nuevo, info = recomponer(nso, original, cabecera, parcheados)

    os.makedirs(args.out, exist_ok=True)
    destino = os.path.join(args.out, "main")
    tmp = destino + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(nuevo)
    os.replace(tmp, destino)  # idempotente: misma entrada, mismo fichero, mismo sha256

    print("salida   : %s (%d B, sha256 %s)" % (destino, len(nuevo), sha256(nuevo)))
    print()
    print("%-6s %-12s %-12s %-10s %s" % ("seg", "offset", "empaq.", "tamano", "sha256"))
    for s in info["segmentos"]:
        print("%-6s %#-11x %-12d %-10d %s" % (s["name"], s["file_offset"], s["packed_size"],
                                              s["size"], s["sha256"]))
    print()

    a = comprobar_a(nso, destino)
    print("(a) descomprime y los tres sha256 casan con la cabecera : %s"
          % ("SI" if a["ok"] else "NO"))
    for f in a["segmentos"]:
        print("    %-6s %d B  sha256 %s  cabecera %s  %s"
              % (f["name"], f["size"], f["sha256"][:16], f["sha256_cabecera"][:16],
                 "ok" if f["ok"] else "DISTINTO"))
    b = comprobar_b(segmentos, parcheados, ediciones)
    print("(b) bytes distintos solo en los offsets del parche       : %s (%d B: %s)"
          % ("SI" if b["ok"] else "NO", b.get("cuenta", 0), ", ".join(b.get("bytes", []))))
    if not b["ok"]:
        print("    fuera del parche: %s" % (b.get("fuera_del_parche") or "-"))
        print("    esperados sin cambio: %s" % (b.get("esperados_sin_cambio") or "-"))
    print("(c) desensamblado de la ventana tocada")
    c = comprobar_c(parcheados, ediciones)
    print("(c) nop donde toca                                      : %s" % ("SI" if c["ok"] else "NO"))
    if not c["capstone"]:
        print("    aviso: capstone no esta en este interprete; la ventana se decodifica")
        print("           con el patron de bits de nop y b.cond (completo para estas dos).")

    informe = {
        "origen": {"ruta": args.nso, "tamano": len(original), "sha256": identidad,
                   "build_id": cabecera["build_id"], "flags": cabecera["flags"]},
        "salida": {"ruta": destino, "tamano": len(nuevo), "sha256": sha256(nuevo)},
        "segmentos": info["segmentos"],
        "ediciones": [{"segmento": e["segmento"], "offset": hex(e["offset"]),
                       "esperado": e["esperado"].hex(), "nuevo": e["nuevo"].hex(),
                       "motivo": e["motivo"]} for e in ediciones],
        "comprobaciones": {"a": a["ok"], "b": b, "c": {"ok": c["ok"], "capstone": c["capstone"]}},
        "veredicto": "APTO" if (a["ok"] and b["ok"] and c["ok"]) else "NO APTO",
    }
    ruta_json = os.path.join(args.out, "main.pack.json")
    with open(ruta_json, "w", encoding="utf-8") as fh:
        json.dump(informe, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print()
    print("veredicto: %s   (informe: %s)" % (informe["veredicto"], ruta_json))
    return 0 if informe["veredicto"] == "APTO" else 1


def cmd_verificar(args) -> int:
    nso = _nso_dump()
    ediciones, _juego = cargar_ediciones(args.espec, args.edicion)
    original = _cargar_original(args.nso)
    cabecera, segmentos = descomponer(nso, original)
    print("original : %s  sha256 %s" % (args.nso, _sha256_fichero(args.nso)))
    a = comprobar_a(nso, args.candidato)
    print("candidato: %s  tamano %d B  build id %s"
          % (args.candidato, a["tamano_fichero"], a["build_id"]))
    print("(a) descomprime y los tres sha256 casan con la cabecera : %s" % ("SI" if a["ok"] else "NO"))
    for f in a["segmentos"]:
        print("    %-6s %d B  sha256 %s  cabecera %s  %s"
              % (f["name"], f["size"], f["sha256"][:16], f["sha256_cabecera"][:16],
                 "ok" if f["ok"] else "DISTINTO"))
    _cab2, candidato = descomponer(nso, open(args.candidato, "rb").read())
    b = comprobar_b(segmentos, candidato, ediciones)
    print("(b) bytes distintos solo en los offsets del parche       : %s (%d B: %s)"
          % ("SI" if b["ok"] else "NO", b.get("cuenta", 0), ", ".join(b.get("bytes", []))))
    if not b["ok"]:
        print("    fuera del parche: %s" % (b.get("fuera_del_parche") or "-"))
        print("    esperados sin cambio: %s" % (b.get("esperados_sin_cambio") or "-"))
    c = comprobar_c(candidato, ediciones)
    print("(c) nop donde toca                                      : %s" % ("SI" if c["ok"] else "NO"))
    ok = a["ok"] and b["ok"] and c["ok"]
    print()
    print("veredicto: %s" % ("APTO" if ok else "NO APTO"))
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Recompone un NSO0 con ediciones aplicadas y lo verifica de tres formas.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    for nombre, ayuda in (("escribir", "aplica las ediciones y escribe un main nuevo"),
                          ("verificar", "verifica un main ya escrito contra su original")):
        p = sub.add_parser(nombre, help=ayuda)
        p.add_argument("--nso", default=os.environ.get("PKP_MAIN"),
                       help="ejecutable original (por defecto: PKP_MAIN)")
        p.add_argument("--espec", default=None, help="*.parche.json con las ediciones")
        p.add_argument("--edicion", action="append", default=[], metavar="OFF:ESPERADO:NUEVO",
                       help="edicion suelta en el segmento text (repetible)")
        if nombre == "escribir":
            p.add_argument("--out", required=True, help="carpeta donde dejar el `main`")
            p.set_defaults(func=cmd_escribir)
        else:
            p.add_argument("--candidato", required=True, help="el `main` a verificar")
            p.set_defaults(func=cmd_verificar)

    args = ap.parse_args(argv)
    if not args.nso:
        print("falta el ejecutable original: pasa --nso <main> o define PKP_MAIN", file=sys.stderr)
        return 2
    try:
        return args.func(args)
    except NsoPackError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return exc.exit_code
    except PermissionError as exc:
        print("ERROR: no se puede escribir (%s): la ruta de salida tiene que estar fuera del dump"
              % exc, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
