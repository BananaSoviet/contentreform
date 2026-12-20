#!/usr/bin/env python3
"""Comprueba que un `.pkmod` es un ZIP clasico (sin ZIP64) y que se lee entero.

Motivo: Modtopia 0.12.3 no lee ZIP64 (`a zip64 file (over 4 GB or 65,535 files):
not supported`) y, cuando `zipfile` marca una entrada con el extra ZIP64 y
`0xFFFFFFFF` en el offset de 32 bits, falla al desempaquetar con
`<ruta>: a damaged entry`. Este script lee la estructura a mano (EOCD, directorio
central, cabecera local), rechaza cualquier rastro de ZIP64, descomprime cada
entrada en flujo y comprueba CRC32, tamano y sha256.
"""
from __future__ import annotations

import hashlib
import struct
import sys
import zlib

ZIP64_IDS = {0x0001}
FIRMAS = {b"PK\x06\x06": "ZIP64 EOCD", b"PK\x06\x07": "ZIP64 locator"}


def _extra(blob: bytes):
    campos, pos = [], 0
    while pos + 4 <= len(blob):
        cid, tam = struct.unpack_from("<HH", blob, pos)
        campos.append((cid, blob[pos + 4:pos + 4 + tam]))
        pos += 4 + tam
    if pos != len(blob):
        raise SystemExit("extra con longitud rara: %d de %d" % (pos, len(blob)))
    return campos


def main(ruta: str) -> int:
    import os
    total = os.path.getsize(ruta)
    errores = []
    with open(ruta, "rb") as fh:
        # EOCD: la firma debe terminar el fichero (sin comentario)
        fh.seek(total - 22)
        cola = fh.read(22)
        if cola[:4] != b"PK\x05\x06":
            errores.append("el fichero no termina en un EOCD de 22 B")
            return _fin(errores)
        (_, disco, cd_disco, n_aqui, n_total, cd_size, cd_off, clen) = \
            struct.unpack("<IHHHHIIH", cola)
        print("fichero              : %d B (%.3f GiB)" % (total, total / 2 ** 30))
        print("EOCD                 : entradas=%d cd_off=%d cd_size=%d comentario=%d"
              % (n_total, cd_off, cd_size, clen))
        if cd_off + cd_size != total - 22:
            errores.append("cd_off + cd_size + 22 != tamano del fichero")
        if cd_off >= 0xFFFFFFFF or cd_size >= 0xFFFFFFFF:
            errores.append("EOCD con centinela ZIP64")
        # zona ZIP64 entre el directorio central y el EOCD
        if total - 22 - (cd_off + cd_size) > 0:
            fh.seek(cd_off + cd_size)
            hueco = fh.read(total - 22 - (cd_off + cd_size))
            for firma, nombre in FIRMAS.items():
                if firma in hueco:
                    errores.append("registro %s presente antes del EOCD" % nombre)
        fh.seek(cd_off)
        cd = fh.read(cd_size)
    pos, entradas = 0, []
    while pos < len(cd):
        (sig, vmade, vneed, flags, method, mt, md, crc, cs, us, fl, el, cl, disk,
         iattr, eattr, off) = struct.unpack_from("<IHHHHHHIIIHHHHHII", cd, pos)
        if sig != 0x02014B50:
            errores.append("firma de directorio central mala en %d" % pos)
            break
        nombre = cd[pos + 46:pos + 46 + fl].decode("utf-8")
        extra = cd[pos + 46 + fl:pos + 46 + fl + el]
        entradas.append((nombre, vneed, flags, method, crc, cs, us, off, extra))
        pos += 46 + fl + el + cl
    if pos != len(cd):
        errores.append("el directorio central no acaba en su tamano")
    if len(entradas) != n_total:
        errores.append("EOCD dice %d entradas y el directorio tiene %d"
                       % (n_total, len(entradas)))

    print("\nentradas             : %d" % len(entradas))
    with open(ruta, "rb") as fh:
        for nombre, vneed, flags, method, crc, cs, us, off, extra in entradas:
            campos = _extra(extra)
            problemas = []
            if off == 0xFFFFFFFF:
                problemas.append("offset 32 bits 0xFFFFFFFF")
            if cs == 0xFFFFFFFF or us == 0xFFFFFFFF:
                problemas.append("tamano 32 bits 0xFFFFFFFF")
            if vneed >= 45:
                problemas.append("version necesaria %d (>=45 = ZIP64)" % vneed)
            if any(cid in ZIP64_IDS for cid, _ in campos):
                problemas.append("extra ZIP64")
            if method != 8:
                problemas.append("metodo %d" % method)
            if off + 30 > total:
                problemas.append("offset %d fuera del fichero" % off)
            sha = hashlib.sha256()
            leidos = 0
            crc_calc = 0
            if not problemas:
                fh.seek(off)
                fh_local = fh.read(30)
                (lsig, lvneed, lflags, lmethod, _, _, lcrc, lcs, lus, lfl, lel) = \
                    struct.unpack("<IHHHHHIIIHH", fh_local)
                if lsig != 0x04034B50:
                    problemas.append("cabecera local no empieza por PK\\x03\\x04")
                else:
                    if h(fh.read(lfl)).decode("utf-8", "replace") != nombre:
                        problemas.append("nombre de cabecera local distinto")
                    lextra = fh.read(lel)
                    if any(cid in ZIP64_IDS for cid, _ in _extra(lextra)):
                        problemas.append("extra ZIP64 en cabecera local")
                    if (lcrc, lcs, lus) != (crc, cs, us):
                        problemas.append("CRC/tamanos de cabecera local != central")
                    if lextra != b"":
                        pass
                    restante = cs
                    dec = zlib.decompressobj(-15)
                    while restante:
                        trozo = fh.read(min(1 << 20, restante))
                        if not trozo:
                            problemas.append("fichero cortado a mitad de entrada")
                            break
                        restante -= len(trozo)
                        salida = dec.decompress(trozo)
                        leidos += len(salida)
                        crc_calc = zlib.crc32(salida, crc_calc)
                        sha.update(salida)
                    cola_dec = dec.flush()
                    leidos += len(cola_dec)
                    crc_calc = zlib.crc32(cola_dec, crc_calc)
                    sha.update(cola_dec)
                    if not dec.eof:
                        problemas.append("flujo deflate sin terminar")
                    if leidos != us:
                        problemas.append("descomprimido %d != declarado %d" % (leidos, us))
                    if crc_calc & 0xFFFFFFFF != crc:
                        problemas.append("CRC32 %08x != declarado %08x"
                                         % (crc_calc & 0xFFFFFFFF, crc))
            estado = "OK" if not problemas else "MAL: " + "; ".join(problemas)
            print("  %-58s off=%11d cs=%11d us=%11d vneed=%2d extra=%dB  %s"
                  % (nombre, off, cs, us, vneed, len(extra), estado))
            if not problemas:
                print("      sha256=%s" % sha.hexdigest())
            errores.extend("%s: %s" % (nombre, p) for p in problemas)
    return _fin(errores)


def h(b: bytes) -> bytes:
    return b


def _fin(errores) -> int:
    print()
    if errores:
        for e in errores:
            print("ERROR:", e)
        print("RESULTADO: MAL (%d problema(s))" % len(errores))
        return 1
    print("RESULTADO: OK (ZIP clasico sin ZIP64; todas las entradas leidas, CRC32 y")
    print("           tamanos correctos, offsets 32 bits y cabeceras locales coherentes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else
                          "build/pkmod/banco-unico-3-0-0-0.1.0.pkmod"))
