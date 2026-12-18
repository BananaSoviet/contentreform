#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scripts_mud.py — los scripts `LCSK` (tipo `kscl`) del dump y como los enlaza el juego.

Que hace, en el orden en que lo pide el encargo:

    count     recuento de entradas con firma `LCSK` en los 24 `.fdata`, por fichero y tipo
    contenedores  entradas y scripts de cada montaje (`MountPoint_N`) del dump
    magics    firmas de `+0x00` y de bloque de un tipo: separa familias que comparten magic
    list      las entradas `kscl` una a una: tamano, version y numero de cadenas
    anatomia  cabecera campo a campo del LCSK mas pequeno y del mas grande, mas invariantes
    dump      volcado integro de una entrada (hexdump + campos + cadenas), por `name_hash`
    kidstask  volcado integro de la unica entrada `kidstask` y su cadena de registros
    refs      que registros de que `kidsobjdb` citan que script (el enlace real)
    cadenas   que son las cadenas de los LCSK: recuento por forma, sin contenido
    selftest  comprueba las invariantes que sostienen los numeros de arriba

Aqui no se escribe nada: el dump se abre en `rb` y no se reempaqueta. Las unicas
salidas son por stdout (o `--json`).

Que es un LCSK, medido (ver `docs/VM-MUD-Y-SCRIPTS.md`): el tipo `kscl` del indice
`.fdata` (ktid `0x5599aa51`) guarda ficheros cuya firma es `LCSK2600`. El nombre es
el del tipo al reves — como `_DOK0000`/`IDOK0000` en `kidsobjdb` o `ASRS`/`srsa`
en el audio. Dentro no hay codigo legible ni nombres de binding: hay un grafo de
nodos con tamanos por delante y una piscina de cadenas con nombres de assets y de
animaciones de la escena.

Solo stdlib. Reutiliza `pokopia.fdata` y `pokopia.objdb` del kit, que ya estan
medidos y probados: no se reimplementa el lector de contenedores.

Uso:
    python tools/scripts_mud.py count    <romfs> [--json]
    python tools/scripts_mud.py list     <romfs> [--json]
    python tools/scripts_mud.py anatomia <romfs> [--json]
    python tools/scripts_mud.py dump     <romfs> 0x00011c54 [--strings] [--json]
    python tools/scripts_mud.py kidstask <romfs> [--json]
    python tools/scripts_mud.py refs     <romfs> [--json]
    python tools/scripts_mud.py selftest <romfs>

<romfs> es la carpeta del romfs del build (la que contiene `motor_asset_re/`).
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import re
import struct
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from pokopia import fdata, objdb  # noqa: E402

#: Tipo `kscl` en la tabla de tipos del `.fdata`.
KSCL_KTID = 0x5599AA51

#: Tipo `kidstask` en la tabla de tipos del `.fdata`.
KIDSTASK_KTID = 0x1FDCAA40

#: Tipo `kidsobjdb` en la tabla de tipos del `.fdata`.
KIDSOBJDB_KTID = 0x20A6A0BB

#: Firma de los scripts: 4 B de firma + 4 B de version en ASCII.
LCSK_FIRMA = b"LCSK"

#: Firma del fichero `kidstask`.
TGK_MAGIC = b"_TGK0000"

#: Firma de cada registro de `kidstask`.
INGK_MAGIC = b"INGK0000"

#: `type_hash` del registro de `kidsobjdb` que enlaza escena -> script (medido: 361 de 361).
REGISTRO_ESCENA = 0x63336873

#: `hash` del par de ese registro cuyo unico valor es el `name_hash` del `kscl`.
PAR_SCRIPT = 0x15BE61AD

#: Cabecera comun de un LCSK: firma 8 B, u32 tamano, u32 recuento.
LCSK_CABECERA = struct.Struct("<8sII")

#: Tamanos de la cabecera fija de un LCSK: hasta aqui llega lo que se ha medido.
LCSK_CABECERA_FIJA = 0x50

#: Firmas de 4 B que se buscan dentro de los ficheros, para descartar familias.
#: `LCSK` es la del propio fichero; `KSLT`/`TLSK` es el subchunk del layout publico
#: (PJ5-KSCL-Unpacker); `GSTK` es la firma de las entradas `kts` del dump.
FIRMAS_CONOCIDAS = (b"KSLT", b"TLSK", b"KTSR", b"KNDT", b"ktss", b"GSTK", b"KSCL")

#: Magic de la seccion de layout del KSCL publico (leido como int32 little endian).
KSLT_MAGIC = 0x4B534C54

_CADENA = re.compile(rb"[\x20-\x7e]{4,}")


# ---------------------------------------------------------------------------
# Lectura del dump
# ---------------------------------------------------------------------------

def ficheros_fdata(romfs: str) -> list[str]:
    """Los `.fdata` de `romfs`, ordenados. Falla con mensaje util si no hay."""
    return fdata.find_fdata(romfs)


def iterar_entradas(romfs: str):
    """Recorre los 24 `.fdata` y devuelve (fdata, entrada) sin descomprimir."""
    for ruta in ficheros_fdata(romfs):
        for entry in fdata.iter_entries(ruta):
            yield ruta, entry


def buscar_entrada(romfs: str, name_hash: int) -> tuple[str, fdata.Entry, bytes]:
    """Descomprime la entrada con ese `name_hash`. Falla si no esta o si se repite."""
    halladas = []
    for ruta, entry in iterar_entradas(romfs):
        if entry.name_hash == name_hash:
            halladas.append((ruta, entry))
    if not halladas:
        raise SystemExit("no hay ninguna entrada con name_hash 0x%08x bajo %s" % (name_hash, romfs))
    if len(halladas) > 1:
        raise SystemExit(
            "0x%08x aparece %d veces (%s); este comando necesita una sola"
            % (name_hash, len(halladas), ", ".join(os.path.basename(r) for r, _ in halladas)))
    ruta, entry = halladas[0]
    return ruta, entry, fdata.read_entry_from(ruta, entry)


# ---------------------------------------------------------------------------
# Formato LCSK
# ---------------------------------------------------------------------------

def cabecera_lcsk(datos: bytes) -> dict:
    """Los tres campos medidos de la cabecera. No inventa los que no se saben."""
    if len(datos) < LCSK_CABECERA.size:
        raise ValueError("payload de %d B: no llega a la cabecera de %d B"
                         % (len(datos), LCSK_CABECERA.size))
    firma, tamano, recuento = LCSK_CABECERA.unpack_from(datos, 0)
    return {
        "firma": firma.decode("ascii", "replace"),
        "version": firma[4:].decode("ascii", "replace") if firma.startswith(LCSK_FIRMA) else "",
        "tamano_declarado": tamano,
        "tamano_real": len(datos),
        "tamano_casa": tamano == len(datos),
        "recuento": recuento,
    }


def cadenas_lcsk(datos: bytes) -> list[tuple[int, bytes]]:
    """Cadenas ASCII de 4 B o mas, con su offset. No interpreta el significado."""
    return [(m.start(), m.group()) for m in _CADENA.finditer(datos)]


def piscina_cadenas(datos: bytes, desde: int = LCSK_CABECERA_FIJA, hasta: int | None = None):
    """Recorre una piscina `[u32 len][bytes]` y devuelve sus tramos.

    Un tramo es una lista de (offset_del_campo_len, longitud, offset_de_los_bytes).
    Se para en el primer campo que no encaja (longitud 0, > 512 o bytes no ASCII).
    No afirma que TODA la piscina siga esta forma: devuelve el tramo mas largo
    encontrado desde `desde`, que es lo que se puede comprobar.
    """
    limite = len(datos) if hasta is None else min(hasta, len(datos))
    mejor: list[tuple[int, int, int]] = []
    for inicio in range(desde, min(limite, desde + 0x2000)):
        tramo: list[tuple[int, int, int]] = []
        pos = inicio
        while pos + 4 <= limite:
            ln = struct.unpack_from("<I", datos, pos)[0]
            if ln == 0 or ln > 512 or pos + 4 + ln > limite:
                break
            trozo = datos[pos + 4:pos + 4 + ln]
            if not all(0x20 <= c < 0x7F for c in trozo):
                break
            tramo.append((pos, ln, pos + 4))
            pos += 4 + ln
        if len(tramo) > len(mejor):
            mejor = tramo
    return mejor


def bloques_superiores(datos: bytes, desde: int = LCSK_CABECERA_FIJA) -> list[int]:
    """Inicios de la cadena de bloques `[u32 total]` que empieza tras la cabecera.

    El primer u32 de cada bloque es su tamano total, incluidos esos 4 B. La cadena
    se corta cuando el tamano no encaja; se devuelven los inicios encontrados.
    """
    pos = desde
    inicios = [desde]
    while pos + 4 <= len(datos):
        tam = struct.unpack_from("<I", datos, pos)[0]
        if tam < 8 or pos + tam > len(datos):
            break
        pos += tam
        inicios.append(pos)
    return inicios


def anatomias(romfs: str) -> dict:
    """Cabecera y forma del LCSK mas pequeno y del mas grande, mas invariantes."""
    kscl = []
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_ktid != KSCL_KTID:
            continue
        datos = fdata.read_entry_from(ruta, entry)
        kscl.append((os.path.basename(ruta), entry, datos))
    if not kscl:
        raise SystemExit("no hay entradas kscl bajo %s" % romfs)
    kscl.sort(key=lambda t: len(t[2]))

    def ficha(nombre, ruta, entry, datos):
        cab = cabecera_lcsk(datos)
        cads = cadenas_lcsk(datos)
        tramo = piscina_cadenas(datos)
        inicios = bloques_superiores(datos)
        return {
            "etiqueta": nombre,
            "fdata": ruta,
            "name_hash": "0x%08x" % entry.name_hash,
            "bytes": len(datos),
            "cabecera": cab,
            "u32_cabecera": [
                struct.unpack_from("<I", datos, i)[0]
                for i in range(0, min(LCSK_CABECERA_FIJA, len(datos)), 4)],
            "cadenas": len(cads),
            "cadena_mas_larga": max((len(c) for _, c in cads), default=0),
            "piscina": {
                "n_cadenas": len(tramo),
                "primer_campo": "0x%x" % tramo[0][0] if tramo else None,
                "ultimo_byte": "0x%x" % (tramo[-1][2] + tramo[-1][1]) if tramo else None,
                "contiguas": all(
                    tramo[i][2] + tramo[i][1] == tramo[i + 1][0]
                    for i in range(len(tramo) - 1)) if len(tramo) > 1 else None,
            },
            "bloques_encadenados": len(inicios) - 1,
            "bloque_final_en": "0x%x" % inicios[-1],
            "ultimo_bloque_declara": struct.unpack_from("<I", datos, inicios[-1])[0]
            if inicios[-1] < len(datos) else None,
            "queda_tras_el_final": len(datos) - inicios[-1],
        }

    invariantes = {
        "entradas_kscl": len(kscl),
        "tamano_casa": sum(1 for _, _, d in kscl
                           if struct.unpack_from("<I", d, 8)[0] == len(d)),
        "firmas": dict(collections.Counter(d[:8].decode("ascii", "replace") for _, _, d in kscl)),
        "recuentos": dict(sorted(collections.Counter(
            struct.unpack_from("<I", d, 12)[0] for _, _, d in kscl).items())),
        "min_bytes": len(kscl[0][2]),
        "max_bytes": len(kscl[-1][2]),
        "suma_bytes": sum(len(d) for _, _, d in kscl),
    }
    # Regla medida en los 361: el recuento de +0x0C es bloques de nivel superior + 1,
    # y el ultimo bloque declara exactamente 4 B mas de los que quedan en el fichero.
    regla_bloques = 0
    ultimo_4 = 0
    for _, _, d in kscl:
        inicios = bloques_superiores(d)
        if struct.unpack_from("<I", d, 12)[0] == (len(inicios) - 1) + 1:
            regla_bloques += 1
        resto = len(d) - inicios[-1]
        if inicios[-1] < len(d) and struct.unpack_from("<I", d, inicios[-1])[0] - resto == 4:
            ultimo_4 += 1
    invariantes["recuento_igual_bloques_mas_uno"] = regla_bloques
    invariantes["ultimo_bloque_4_de_mas"] = ultimo_4
    return {
        "invariantes": invariantes,
        "min": ficha("min", *kscl[0]),
        "max": ficha("max", *kscl[-1]),
    }


# ---------------------------------------------------------------------------
# kidstask
# ---------------------------------------------------------------------------

def kidstask(romfs: str) -> dict:
    """La unica entrada `kidstask`: cabecera y cadena de registros `INGK0000`."""
    ruta, entry, datos = None, None, None
    for r, e in iterar_entradas(romfs):
        if e.type_ktid == KIDSTASK_KTID:
            if entry is not None:
                raise SystemExit("hay mas de una entrada kidstask; esta tarjeta midio una")
            ruta, entry = r, e
    if entry is not None:
        datos = fdata.read_entry_from(ruta, entry)
    if datos is None:
        raise SystemExit("no hay entrada kidstask bajo %s" % romfs)

    # La cabecera es la misma familia que `kidsobjdb` (`_DOK0000`/`IDOK0000`):
    # cabecera_tamano, cabecera_de_registro, recuento, y luego los registros.
    cab = {
        "firma": datos[:8].decode("ascii", "replace"),
        "cabecera_tamano": struct.unpack_from("<I", datos, 8)[0],
        "cabecera_de_registro": struct.unpack_from("<I", datos, 12)[0],
        "recuento": struct.unpack_from("<I", datos, 16)[0],
        "campo_0x14": "0x%08x" % struct.unpack_from("<I", datos, 20)[0],
        "campo_0x18": struct.unpack_from("<I", datos, 24)[0],
        "campo_0x1c": struct.unpack_from("<I", datos, 28)[0],
        "primer_registro": "0x%x" % struct.unpack_from("<I", datos, 8)[0],
    }
    registros = []
    pos = cab["cabecera_tamano"]
    while pos + 8 <= len(datos) and datos[pos:pos + 8] == INGK_MAGIC:
        tam = struct.unpack_from("<I", datos, pos + 8)[0]
        registros.append({
            "offset": "0x%x" % pos,
            "tamano": tam,
            "id": "0x%08x" % struct.unpack_from("<I", datos, pos + 12)[0],
            "campo_0x10": "0x%08x" % struct.unpack_from("<I", datos, pos + 16)[0],
            "campo_0x14": "0x%08x" % struct.unpack_from("<I", datos, pos + 20)[0],
            "campo_0x18": struct.unpack_from("<I", datos, pos + 24)[0],
        })
        siguiente = pos + tam
        if siguiente % 4:
            siguiente += 4 - siguiente % 4
        if siguiente <= pos:
            break
        pos = siguiente
    return {
        "fdata": os.path.basename(ruta or ""),
        "name_hash": "0x%08x" % entry.name_hash if entry else "",
        "bytes": len(datos),
        "cabecera": cab,
        "registros": registros,
        "fin_recorrido": "0x%x" % pos,
        "cubre_el_fichero": pos == len(datos),
        "recuento_casa": cab["recuento"] == len(registros),
        "u32_cabecera": [struct.unpack_from("<I", datos, i)[0]
                         for i in range(0, min(0x20, len(datos)), 4)],
    }


# ---------------------------------------------------------------------------
# Enlace script <-> juego
# ---------------------------------------------------------------------------

def refs(romfs: str) -> dict:
    """Que registros `kidsobjdb` citan cada `kscl`, por `name_hash`.

    Recorre todas las bases `kidsobjdb` del dump (202 MB descomprimidos, medido) y
    busca el `name_hash` de cada `kscl` como valor de un par. Es el enlace real:
    no hay nombre de fichero ni ruta en ninguna parte.
    """
    kscl = []
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_ktid == KSCL_KTID:
            kscl.append((entry.name_hash, entry.uncompressed_size))
    if not kscl:
        raise SystemExit("no hay entradas kscl bajo %s" % romfs)
    buscados = {h for h, _ in kscl}

    enlaces = []
    bases = 0
    bytes_objdb = 0
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_ktid != KIDSOBJDB_KTID:
            continue
        bases += 1
        datos = fdata.read_entry_from(ruta, entry)
        bytes_objdb += len(datos)
        if not any(struct.pack("<I", h) in datos for h in buscados):
            continue
        for reg in objdb.iter_records(datos):
            for par in reg.pairs:
                for i, valor in enumerate(par.values):
                    if valor in buscados:
                        enlaces.append({
                            "fdata": os.path.basename(ruta),
                            "objdb": "0x%08x" % entry.name_hash,
                            "registro_id": reg.id,
                            "registro_type_hash": "0x%08x" % reg.type_hash,
                            "par": "0x%08x" % par.hash,
                            "posicion": i,
                            "kscl": "0x%08x" % valor,
                        })
    tipos = collections.Counter(e["registro_type_hash"] for e in enlaces)
    pares = collections.Counter(e["par"] for e in enlaces)
    cubiertos = {int(e["kscl"], 16) for e in enlaces}
    return {
        "kscl": len(kscl),
        "bases_objdb": bases,
        "bytes_objdb": bytes_objdb,
        "enlaces": len(enlaces),
        "kscl_enlazados": len(cubiertos),
        "kscl_sin_enlace": sorted("0x%08x" % h for h in buscados - cubiertos),
        "type_hash_de_registro": dict(tipos),
        "par_del_script": dict(pares),
        "detalle": enlaces,
    }


# ---------------------------------------------------------------------------
# Comandos
# ---------------------------------------------------------------------------

def cmd_count(args) -> int:
    """C1: entradas con firma `LCSK` en los 24 `.fdata`, por fichero y por tipo."""
    por_fichero = collections.Counter()
    por_tipo = collections.Counter()
    dentro_del_payload = []
    entradas = 0
    bytes_leidos = 0
    for ruta in ficheros_fdata(args.romfs):
        nombre = os.path.basename(ruta)
        with open(ruta, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(ruta):
                entradas += 1
                datos = fdata.read_entry(fh, entry)
                bytes_leidos += len(datos)
                n = datos.count(LCSK_FIRMA)
                if not n:
                    continue
                por_fichero[nombre] += 1
                por_tipo[entry.type_name] += 1
                if not datos.startswith(LCSK_FIRMA):
                    dentro_del_payload.append({
                        "fdata": nombre,
                        "name_hash": "0x%08x" % entry.name_hash,
                        "tipo": entry.type_name,
                        "bytes": len(datos),
                        "ocurrencias": n,
                        "primera": "0x%x" % datos.find(LCSK_FIRMA),
                    })
    doc = {
        "romfs": os.path.abspath(args.romfs),
        "ficheros": len(ficheros_fdata(args.romfs)),
        "entradas": entradas,
        "bytes_descomprimidos": bytes_leidos,
        "con_firma": sum(por_fichero.values()),
        "por_fichero": dict(sorted(por_fichero.items())),
        "por_tipo": dict(por_tipo),
        "firma_fuera_del_offset_0": dentro_del_payload,
    }
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("romfs    : %s" % doc["romfs"])
    print("ficheros : %d .fdata, %d entradas, %.3f GB descomprimidos"
          % (doc["ficheros"], doc["entradas"], bytes_leidos / 1e9))
    print("con LCSK : %d  (%s)" % (doc["con_firma"], doc["por_tipo"]))
    print("\nfichero              entradas con LCSK")
    for nombre, n in doc["por_fichero"].items():
        print("%-20s %6d" % (nombre, n))
    if dentro_del_payload:
        print("\nfirma LCSK FUERA del offset 0 (no son scripts):")
        for f in dentro_del_payload:
            print("  %s 0x%08x %-8s %d B  x%d  primera @%s"
                  % (f["fdata"], int(f["name_hash"], 16), f["tipo"], f["bytes"],
                     f["ocurrencias"], f["primera"]))
    return 0


def cmd_list(args) -> int:
    """Las entradas `kscl` una a una."""
    filas = []
    for ruta, entry in iterar_entradas(args.romfs):
        if entry.type_ktid != KSCL_KTID:
            continue
        datos = fdata.read_entry_from(ruta, entry)
        cab = cabecera_lcsk(datos)
        filas.append({
            "fdata": os.path.basename(ruta),
            "name_hash": "0x%08x" % entry.name_hash,
            "bytes": len(datos),
            "firma": cab["firma"],
            "recuento": cab["recuento"],
            "tamano_casa": cab["tamano_casa"],
            "cadenas": len(cadenas_lcsk(datos)),
        })
    filas.sort(key=lambda f: f["bytes"])
    if args.json:
        json.dump(filas, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("%d entradas kscl\n" % len(filas))
    print("%-20s %-10s %8s %-10s %5s %5s %8s" % (
        "fdata", "name_hash", "bytes", "firma", "rec", "casa", "cadenas"))
    for f in filas:
        print("%-20s %-10s %8d %-10s %5d %5s %8d" % (
            f["fdata"], f["name_hash"], f["bytes"], f["firma"], f["recuento"],
            "si" if f["tamano_casa"] else "NO", f["cadenas"]))
    return 0


def cmd_anatomia(args) -> int:
    """C2: cabecera y forma del LCSK mas pequeno y del mas grande."""
    doc = anatomias(args.romfs)
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    inv = doc["invariantes"]
    print("entradas kscl           : %d" % inv["entradas_kscl"])
    print("+0x08 == tamano real    : %d de %d" % (inv["tamano_casa"], inv["entradas_kscl"]))
    print("firmas                  : %s" % inv["firmas"])
    print("recuento (+0x0C)        : %s" % inv["recuentos"])
    print("+0x0C == bloques+1      : %d de %d" % (
        inv["recuento_igual_bloques_mas_uno"], inv["entradas_kscl"]))
    print("ultimo bloque declara 4 B de mas: %d de %d" % (
        inv["ultimo_bloque_4_de_mas"], inv["entradas_kscl"]))
    print("bytes                   : min %d, max %d, suma %d"
          % (inv["min_bytes"], inv["max_bytes"], inv["suma_bytes"]))
    for etiqueta in ("min", "max"):
        f = doc[etiqueta]
        print("\n== %s: %s 0x%s, %d B ==" % (etiqueta.upper(), f["fdata"], f["name_hash"][2:], f["bytes"]))
        c = f["cabecera"]
        print("  +0x00  8 B  firma %r  (version %s)" % (c["firma"], c["version"]))
        print("  +0x08  u32  tamano declarado %d  -> %s"
              % (c["tamano_declarado"], "casa con el fichero" if c["tamano_casa"] else "NO CASA"))
        print("  +0x0C  u32  recuento %d" % c["recuento"])
        print("  +0x10..0x4F  64 B: %s" % " ".join("%08x" % v for v in f["u32_cabecera"][4:20]))
        print("  +0x50  cadena de bloques [u32 total]: %d bloques encadenados; el ultimo empieza en %s,"
              " declara %s y quedan %d B"
              % (f["bloques_encadenados"], f["bloque_final_en"],
                 f["ultimo_bloque_declara"], f["queda_tras_el_final"]))
        print("  piscina de cadenas [u32 len][bytes]: %d cadenas, campos %s..%s, contiguas=%s"
              % (f["piscina"]["n_cadenas"], f["piscina"]["primer_campo"],
                 f["piscina"]["ultimo_byte"], f["piscina"]["contiguas"]))
        print("  cadenas ASCII >= 4 B en total: %d (la mas larga %d B)"
              % (f["cadenas"], f["cadena_mas_larga"]))
    return 0


def cmd_dump(args) -> int:
    """Volcado integro de una entrada, por `name_hash`."""
    ruta, entry, datos = buscar_entrada(args.romfs, args.name_hash)
    doc = {
        "fdata": os.path.basename(ruta),
        "offset_en_fdata": entry.offset,
        "name_hash": "0x%08x" % entry.name_hash,
        "tipo": entry.type_name,
        "bytes": len(datos),
        "hexdump": [],
    }
    if datos[:4] == LCSK_FIRMA:
        doc["cabecera"] = cabecera_lcsk(datos)
        doc["bloques_superiores"] = len(bloques_superiores(datos)) - 1
    for i in range(0, len(datos), 16):
        trozo = datos[i:i + 16]
        doc["hexdump"].append({
            "offset": "0x%06x" % i,
            "bytes": trozo.hex(),
            "ascii": "".join(chr(b) if 32 <= b < 127 else "." for b in trozo),
        })
    if args.strings:
        doc["cadenas"] = [{"offset": "0x%06x" % o, "longitud": len(c),
                           "texto": c.decode("ascii", "replace")}
                          for o, c in cadenas_lcsk(datos)]
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("%s 0x%08x  %s  %d B" % (doc["fdata"], args.name_hash, doc["tipo"], len(datos)))
    if "cabecera" in doc:
        c = doc["cabecera"]
        print("cabecera: firma=%r tamano=%d recuento=%d tamano_casa=%s"
              % (c["firma"], c["tamano_declarado"], c["recuento"], c["tamano_casa"]))
        print("bloques de nivel superior: %d" % doc["bloques_superiores"])
    for fila in doc["hexdump"]:
        print("%s  %-47s  %s" % (fila["offset"],
                                 " ".join(fila["bytes"][i:i + 2] for i in range(0, len(fila["bytes"]), 2)),
                                 fila["ascii"]))
    if args.strings:
        print("\ncadenas: %d" % len(doc["cadenas"]))
        for c in doc["cadenas"]:
            print("  %s  (%2d)  %s" % (c["offset"], c["longitud"], c["texto"]))
    return 0


def cmd_kidstask(args) -> int:
    """C5: volcado integro de la entrada `kidstask`."""
    doc = kidstask(args.romfs)
    ruta, entry, datos = buscar_entrada(args.romfs, int(doc["name_hash"], 16))
    doc["hexdump"] = []
    for i in range(0, len(datos), 16):
        trozo = datos[i:i + 16]
        doc["hexdump"].append({
            "offset": "0x%06x" % i,
            "bytes": trozo.hex(),
            "ascii": "".join(chr(b) if 32 <= b < 127 else "." for b in trozo),
        })
    doc["cadenas"] = [{"offset": "0x%06x" % o, "longitud": len(c),
                       "texto": c.decode("ascii", "replace")}
                      for o, c in cadenas_lcsk(datos)]
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("%s %s  %d B" % (doc["fdata"], doc["name_hash"], doc["bytes"]))
    print("cabecera: %r  u32 0x08..0x1f: %s" % (
        doc["cabecera"]["firma"], " ".join("%d" % v for v in doc["u32_cabecera"][2:])))
    print("registros INGK0000: %d, recorrido hasta %s, cubre el fichero: %s, recuento casa: %s"
          % (len(doc["registros"]), doc["fin_recorrido"], doc["cubre_el_fichero"],
             doc["recuento_casa"]))
    for r in doc["registros"]:
        print("  %-8s tam=%-5d id=%s +0x10=%s +0x18=%d" % (
            r["offset"], r["tamano"], r["id"], r["campo_0x10"], r["campo_0x18"]))
    print("\n-- hexdump integro --")
    for fila in doc["hexdump"]:
        print("%s  %-47s  %s" % (fila["offset"],
                                 " ".join(fila["bytes"][i:i + 2] for i in range(0, len(fila["bytes"]), 2)),
                                 fila["ascii"]))
    print("\ncadenas ASCII >= 4 B: %d" % len(doc["cadenas"]))
    for c in doc["cadenas"]:
        print("  %s  (%2d)  %s" % (c["offset"], c["longitud"], c["texto"]))
    return 0


def cmd_refs(args) -> int:
    """C3/C4: el enlace objdb -> script, medido."""
    doc = refs(args.romfs)
    if args.json:
        slim = dict(doc)
        json.dump(slim, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("kscl                    : %d" % doc["kscl"])
    print("bases kidsobjdb leidas  : %d (%.3f GB descomprimidos)"
          % (doc["bases_objdb"], doc["bytes_objdb"] / 1e9))
    print("enlaces encontrados     : %d" % doc["enlaces"])
    print("kscl enlazados          : %d de %d" % (doc["kscl_enlazados"], doc["kscl"]))
    print("type_hash del registro  : %s" % doc["type_hash_de_registro"])
    print("par que lleva el script : %s" % doc["par_del_script"])
    if doc["kscl_sin_enlace"]:
        print("kscl sin enlace         : %d %s" % (
            len(doc["kscl_sin_enlace"]), doc["kscl_sin_enlace"][:10]))
    print("\nprimeros 5 enlaces:")
    for e in doc["detalle"][:5]:
        print("  objdb %s reg %d (0x%08x) par %s pos %d -> kscl %s" % (
            e["objdb"], e["registro_id"], int(e["registro_type_hash"], 16),
            e["par"], e["posicion"], e["kscl"]))
    return 0


def cadenas_por_forma(romfs: str) -> dict:
    """Clasifica por forma las cadenas de los `kscl`, sin reproducir su contenido.

    Categorias excluyentes, en este orden: ruido (tiene caracteres fuera de
    `[A-Za-z0-9_.-]`, o sea, bytes de numeros que caen en rango imprimible),
    identificador de asset `NNNN_...`, clip/estado (minusculas y <= 24 B) y
    resto. Sirve para sostener una afirmacion que se hace de pasada —«son
    nombres de assets»— con numeros que se pueden volver a medir.
    """
    ident = re.compile(rb"^[A-Za-z0-9_.\-]+$")
    id_asset = re.compile(rb"^\d{3,4}_[a-z]")
    clip = re.compile(rb"^[a-z][a-z0-9_]*$")
    cuenta = collections.Counter()
    ficheros = collections.defaultdict(set)
    con_dos_puntos = []
    total = 0
    n_kscl = 0
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_ktid != KSCL_KTID:
            continue
        n_kscl += 1
        datos = fdata.read_entry_from(ruta, entry)
        for m in _CADENA.finditer(datos):
            if m.start() < 8:      # la firma del header no es una cadena del script
                continue
            s = m.group()
            total += 1
            if not ident.match(s):
                cat = "ruido"
            elif id_asset.match(s):
                cat = "id_asset"
            elif clip.match(s) and len(s) <= 24:
                cat = "clip"
            else:
                cat = "otro"
            cuenta[cat] += 1
            ficheros[cat].add(entry.name_hash)
            if b"::" in s:
                con_dos_puntos.append({
                    "name_hash": "0x%08x" % entry.name_hash,
                    "offset": "0x%06x" % m.start(),
                    "longitud": len(s),
                    "imprimible": all(0x20 <= c < 0x7F for c in s),
                })
    return {
        "kscl": n_kscl,
        "cadenas": total,
        "por_forma": {c: {"cadenas": n, "ficheros": len(ficheros[c])}
                      for c, n in cuenta.most_common()},
        "con_dos_puntos": con_dos_puntos,
    }


def cmd_cadenas(args) -> int:
    """Que son las cadenas de los LCSK: recuento por forma, sin contenido."""
    doc = cadenas_por_forma(args.romfs)
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("kscl    : %d" % doc["kscl"])
    print("cadenas : %d (>= 4 B, sin contar la firma del header)" % doc["cadenas"])
    print("\nforma                        cadenas      %%   ficheros")
    for cat, d in doc["por_forma"].items():
        print("%-26s %8d  %5.1f%%  %8d"
              % (cat, d["cadenas"], 100.0 * d["cadenas"] / doc["cadenas"], d["ficheros"]))
    print("\ncadenas con '::' (ninguna deberia ser un nombre cualificado): %d"
          % len(doc["con_dos_puntos"]))
    for c in doc["con_dos_puntos"]:
        print("  %s @%s  %d B" % (c["name_hash"], c["offset"], c["longitud"]))
    return 0


def contenedores(romfs: str) -> dict:
    """Reparto por contenedor: entradas y scripts de cada montaje del dump.

    Los `.fdata` no estan todos en la misma carpeta: hay `MountPoint_1` y
    `MountPoint_2` bajo `KIDS_PLATFORM_OUNCE`. El contenedor de un fichero es su
    carpeta relativa a la del indice; la raiz se marca `.`.
    """
    por_contenedor = collections.OrderedDict()
    for ruta in ficheros_fdata(romfs):
        rel = os.path.relpath(ruta, romfs).replace("\\", "/")
        partes = rel.split("/")
        contenedor = "/".join(partes[2:-1]) or "."
        fila = por_contenedor.setdefault(
            contenedor, {"ficheros": 0, "entradas": 0, "scripts": 0, "bytes": 0, "detalle": []})
        fila["ficheros"] += 1
        n_entradas = 0
        n_scripts = 0
        for entry in fdata.iter_entries(ruta):
            n_entradas += 1
            if entry.type_ktid == KSCL_KTID:
                n_scripts += 1
        fila["entradas"] += n_entradas
        fila["scripts"] += n_scripts
        fila["bytes"] += os.path.getsize(ruta)
        if n_scripts:
            fila["detalle"].append({"fichero": rel, "scripts": n_scripts})
    return {
        "romfs": os.path.abspath(romfs),
        "ficheros": sum(f["ficheros"] for f in por_contenedor.values()),
        "entradas": sum(f["entradas"] for f in por_contenedor.values()),
        "scripts": sum(f["scripts"] for f in por_contenedor.values()),
        "por_contenedor": por_contenedor,
    }


def cmd_contenedores(args) -> int:
    """C1, por contenedor: donde estan los 361 dentro de los montajes."""
    doc = contenedores(args.romfs)
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("%d .fdata, %d entradas, %d scripts" % (doc["ficheros"], doc["entradas"], doc["scripts"]))
    print("\ncontenedor         ficheros  entradas  scripts")
    for nombre, f in doc["por_contenedor"].items():
        print("%-18s %8d %9d %8d" % (nombre, f["ficheros"], f["entradas"], f["scripts"]))
    for nombre, f in doc["por_contenedor"].items():
        for d in f["detalle"]:
            print("  %-70s %3d scripts" % (d["fichero"], d["scripts"]))
    return 0


def magics(romfs: str, tipo: str = "kscl") -> dict:
    """Firmas de los ficheros de un tipo: la de +0x00 y las de sus bloques.

    Sirve para separar familias que comparten magic (el `KSCL` de layout publico
    lleva un subchunk `KSLT`; estos ficheros, medido, no).
    """
    firmas_cero = collections.Counter()
    por_bloque = collections.Counter()
    ficheros_bloque = collections.defaultdict(set)
    conocidas = {a.decode("ascii"): 0 for a in FIRMAS_CONOCIDAS}
    n = 0
    bloques = 0
    tamanos = []
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_name != tipo:
            continue
        datos = fdata.read_entry_from(ruta, entry)
        n += 1
        tamanos.append(len(datos))
        firmas_cero[datos[:8].decode("ascii", "replace")] += 1
        for aguja in FIRMAS_CONOCIDAS:
            if aguja in datos:
                conocidas[aguja.decode("ascii")] += 1
        if datos.startswith(LCSK_FIRMA):
            for ini in bloques_superiores(datos)[:-1]:
                bloques += 1
                cab = datos[ini + 4:ini + 20]
                texto = b""
                for b in cab:
                    if 0x30 <= b < 0x7A and chr(b).isalnum():
                        texto += bytes([b])
                    else:
                        break
                clave = texto.decode("ascii") if len(texto) >= 4 else "(sin firma ascii)"
                por_bloque[clave] += 1
                ficheros_bloque[clave].add(entry.name_hash)
    return {
        "tipo": tipo,
        "ficheros": n,
        "bytes_min": min(tamanos) if tamanos else 0,
        "bytes_max": max(tamanos) if tamanos else 0,
        "bytes_suma": sum(tamanos),
        "firma_en_0x00": dict(firmas_cero),
        "firmas_conocidas_dentro": conocidas,
        "bloques_de_nivel_superior": bloques,
        "firma_de_bloque": {k: {"bloques": v, "ficheros": len(ficheros_bloque[k])}
                           for k, v in por_bloque.most_common()},
    }


def cmd_magics(args) -> int:
    """C4/§7.3: que firmas lleva cada tipo, para no confundir familias."""
    doc = magics(args.romfs, args.tipo)
    if not doc["ficheros"]:
        raise SystemExit("no hay entradas de tipo %r bajo %s" % (args.tipo, args.romfs))
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("tipo %s: %d ficheros, %d..%d B, suma %d"
          % (doc["tipo"], doc["ficheros"], doc["bytes_min"], doc["bytes_max"], doc["bytes_suma"]))
    print("firma en +0x00: %s" % doc["firma_en_0x00"])
    print("\nfirmas conocidas dentro (ficheros que la contienen):")
    for firma, n in doc["firmas_conocidas_dentro"].items():
        print("  %-6s %4d de %d" % (firma, n, doc["ficheros"]))
    if doc["bloques_de_nivel_superior"]:
        print("\nbloques de nivel superior: %d" % doc["bloques_de_nivel_superior"])
        print("firma tras su u32 de tamano      bloques  ficheros")
        for firma, d in doc["firma_de_bloque"].items():
            print("  %-30s %7d %9d" % (firma, d["bloques"], d["ficheros"]))
    return 0


def cmd_selftest(args) -> int:
    """Comprueba las invariantes que sostienen los numeros del informe."""
    fallos = []
    doc = anatomias(args.romfs)
    inv = doc["invariantes"]
    print("kscl: %d, +0x08 == tamano: %d" % (inv["entradas_kscl"], inv["tamano_casa"]))
    if inv["tamano_casa"] != inv["entradas_kscl"]:
        fallos.append("hay kscl cuyo +0x08 no es su tamano (%d de %d)"
                      % (inv["tamano_casa"], inv["entradas_kscl"]))
    for etiqueta in ("min", "max"):
        f = doc[etiqueta]
        print("%s: %d B, %d bloques, piscina contigua=%s"
              % (etiqueta, f["bytes"], f["bloques_encadenados"], f["piscina"]["contiguas"]))
        if not f["cabecera"]["tamano_casa"]:
            fallos.append("%s no casa el tamano" % etiqueta)
    if inv["recuento_igual_bloques_mas_uno"] != inv["entradas_kscl"]:
        fallos.append("+0x0C no es bloques+1 en %d ficheros"
                      % (inv["entradas_kscl"] - inv["recuento_igual_bloques_mas_uno"]))
    if inv["ultimo_bloque_4_de_mas"] != inv["entradas_kscl"]:
        fallos.append("el ultimo bloque no declara 4 B de mas en %d ficheros"
                      % (inv["entradas_kscl"] - inv["ultimo_bloque_4_de_mas"]))

    kt = kidstask(args.romfs)
    print("kidstask: %d B, %d registros, cubre=%s"
          % (kt["bytes"], len(kt["registros"]), kt["cubre_el_fichero"]))
    if not kt["cubre_el_fichero"]:
        fallos.append("la cadena de registros de kidstask no cubre el fichero")

    # Ningun kscl lleva nombres de binding (la prueba reina, comprobada aqui)
    con_agujas = []
    for ruta, entry in iterar_entradas(args.romfs):
        if entry.type_ktid != KSCL_KTID:
            continue
        datos = fdata.read_entry_from(ruta, entry)
        for aguja in (b"kids::", b"mud::", b"Execute"):
            if aguja in datos:
                con_agujas.append(("0x%08x" % entry.name_hash, aguja.decode()))
                break
    print("kscl con cadenas de binding: %d" % len(con_agujas))
    if con_agujas:
        fallos.append("hay kscl con nombres de binding: %s" % con_agujas[:5])

    if fallos:
        print("\nFALLOS:")
        for f in fallos:
            print("  - " + f)
        return 1
    print("\ntodo cuadra")
    return 0


def rey(romfs: str, rodata: str | None = None) -> dict:
    """La prueba reina: ¿hay nombres de binding dentro de algun LCSK?

    Se busca en los 361 scripts y, como control positivo, en el `.rodata` del
    ejecutable si se pasa: el mismo needle TIENE que encontrar alli los nombres
    (`kids::`, `mud::`) o la busqueda no vale como prueba.
    """
    agujas = [b"kids::", b"mud::", b"Execute"]
    con = []
    total = 0
    bytes_kscl = 0
    for ruta, entry in iterar_entradas(romfs):
        if entry.type_ktid != KSCL_KTID:
            continue
        datos = fdata.read_entry_from(ruta, entry)
        total += 1
        bytes_kscl += len(datos)
        hallado = {a.decode(): datos.count(a) for a in agujas if a in datos}
        if hallado:
            con.append({"name_hash": "0x%08x" % entry.name_hash, "agujas": hallado})
    doc = {
        "kscl": total,
        "bytes_kscl": bytes_kscl,
        "agujas": [a.decode() for a in agujas],
        "kscl_con_agujas": len(con),
        "detalle": con,
        "control_positivo": None,
    }
    if rodata:
        binario = open(rodata, "rb").read()
        doc["control_positivo"] = {
            "fichero": os.path.basename(rodata),
            "bytes": len(binario),
            "ocurrencias": {a.decode(): binario.count(a) for a in agujas},
        }
    return doc


def cmd_rey(args) -> int:
    doc = rey(args.romfs, args.rodata)
    if args.json:
        json.dump(doc, sys.stdout, indent=1)
        sys.stdout.write("\n")
        return 0
    print("LCSK examinados : %d  (%d B)" % (doc["kscl"], doc["bytes_kscl"]))
    print("agujas          : %s" % ", ".join(doc["agujas"]))
    print("con alguna aguja: %d" % doc["kscl_con_agujas"])
    for d in doc["detalle"][:10]:
        print("  %s -> %s" % (d["name_hash"], d["agujas"]))
    if doc["control_positivo"]:
        c = doc["control_positivo"]
        print("\ncontrol positivo sobre %s (%d B): %s"
              % (c["fichero"], c["bytes"], c["ocurrencias"]))
        print("  -> el needle encuentra los nombres donde tienen que estar;")
        print("     el 0 de arriba es un negativo medido, no una busqueda rota.")
    return 0


def _hash(texto: str) -> int:
    t = texto.strip()
    try:
        return int(t, 0)
    except ValueError:
        raise argparse.ArgumentTypeError("no es un numero: %r (usa 0x...)" % texto) from None


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="scripts_mud.py",
        description="Los scripts LCSK (tipo kscl) del dump: recuento, anatomia y enlace.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    def comun(nombre, ayuda, funcion):
        q = sub.add_parser(nombre, help=ayuda)
        q.add_argument("romfs", help="carpeta del romfs (contiene motor_asset_re/)")
        q.add_argument("--json", action="store_true", help="salida JSON")
        q.set_defaults(func=funcion)
        return q

    comun("count", "entradas con firma LCSK en los 24 .fdata (C1)", cmd_count)
    comun("contenedores", "reparto de entradas y scripts por montaje (C1)", cmd_contenedores)
    q = comun("magics", "firmas de +0x00 y de bloque de un tipo (C4/§7.3)", cmd_magics)
    q.add_argument("--tipo", default="kscl", help="tipo del indice a inspeccionar (por defecto kscl)")
    comun("list", "las entradas kscl una a una", cmd_list)
    comun("anatomia", "cabecera del LCSK mas pequeno y del mas grande (C2)", cmd_anatomia)
    comun("kidstask", "volcado integro de la entrada kidstask (C5)", cmd_kidstask)
    comun("refs", "que registros kidsobjdb citan que script (C3/C4)", cmd_refs)
    comun("cadenas", "que son las cadenas de los LCSK, por forma (§4.4)", cmd_cadenas)
    comun("selftest", "comprueba las invariantes del informe", cmd_selftest)
    q = comun("rey", "la prueba reina: nombres de binding dentro de un LCSK (C3)", cmd_rey)
    q.add_argument("--rodata", help="rodata.bin del ejecutable, como control positivo")
    q = comun("dump", "volcado integro de una entrada por name_hash", cmd_dump)
    q.add_argument("name_hash", type=_hash, help="name_hash de la entrada, p. ej. 0x00011c54")
    q.add_argument("--strings", action="store_true", help="anade las cadenas ASCII")

    args = p.parse_args(argv)
    try:
        return args.func(args)
    except (fdata.FdataError, objdb.ObjDbError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return getattr(exc, "exit_code", 1)


if __name__ == "__main__":
    sys.exit(main())
