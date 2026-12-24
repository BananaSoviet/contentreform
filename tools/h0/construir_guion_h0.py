#!/usr/bin/env python3
"""GUION H0 (Prueba D) en la base 3.0.0 — disco nuevo con la cancion real de Edu.

Tarjeta t_fb09fd5c (19-dic-2026). La receta anterior (misma ruta, mismo
mecanismo) metia una onda sintetica propia de 8,375 s. Edu pidio la cancion
real en sus DOS versiones: las mismas dos que se usaron en la Prueba C de
2.0.1a (t_2410ee02; firma de Edu, 16-nov-2026 16:56: "El disco se renombro
correctamente, se llama Pasa el canutito, con dos versiones correctas:
Version 1 Pasa el canutito original completa, loopea bien. Version 2
Turbocanuto correcta, loopea bien."):

  version 1  "Pasa el canutito" completa           WAV PCM16 48 kHz estereo
             212,892 s (10.218.824 muestras)  sha256 0d33dbba890cf646...
  version 2  "telemist - EL TURBOCANUTO" completo  MP3 48 kHz estereo ->
             WAV PCM16 2 canales 48 kHz, 217,600 s (10.444.800 muestras)
             sha256 eb23e3f6d7d27f85...  (decodificado con ffmpeg sin recorte
             ni remuestreo; el MP3 fuente, 6.855.789 B, sha256 612066d2b924...)

Genera, desde el dump del usuario (SOLO LECTURA) y sin meter nada del juego
en el repo, una carpeta de mod declarativo con su payload derivado:

    build/guion-h0-disco-3.0.0/
      mod.toml                    mod "guion-h0-disco" 0.1.0 (base 3.0.0)
      audio/0x272c6efb.file       .srst de 0x272c6efb + 2 pistas KA1A (v1 y v2)
      audio/0x05d525ae.fdata      .fdata de 0x05d525ae con el banco 0x3a160928
                                  reescrito en su ranura (route slot): sus 145
                                  streams + 2 streams externos nuevos (v1 y v2)
                                  con sus 2 chunks de configuracion
      audio/root.rdb              root.rdb del dump con 2 tamanos al dia (el
                                  banco y el srst); el resto, byte a byte igual
      entrada/*.wav               los dos WAV fuente (40,9 y 41,8 MB; gitignored)
      construccion.json           medidas y sha256 de lo generado

Lo que cambia en el contenedor (lo aplica `pkp mod apply` desde mod.toml):
  #1097 fila 54  (plantilla vacia)  -> fila de disco con la forma comun de las
                                       58 filas y campos PROPIOS: +16=2600 y
                                       +32=7779 (huecos libres), +26=11238+3684
                                       (cabeza cd_visual 3684: icono propio
                                       item_3684, sin discos), +34=158,
                                       +38=256*75+6, +39=75, grupo
                                       +42/+45/+48 = 1/1/0 (discos con B=0x100)
  #537  fila 75  (ceros)            -> A=(619,622) B=(620,623) C=(621,624) y
                                       cola (1,1,0,0,0,0) = k=1 por version
                                       (moda de los discos vanilla de 2 versiones)
  #23   filas 619..624 (0,0,0,256)  -> 3 filas por version (listas A/B/C) con el
                                       mismo cue_id (0xC0FFEE01 v1, 0xC0FFEE02 v2),
                                       duracion 213/218 s, bucle 0 y flags
                                       A=0xB00, B=0x100, C=0xB00
  #4914..#4922 id 161, slots por idioma -> nombre con las formas medidas en
                                       vanilla: slot 0/2 base; es/fr "CD <n>"; it
                                       "CD con <n>"; en "copy of <ininameicon>
                                       <n>"/"copies of ..."; de "CD mit ..."/"CDs
                                       mit ..." (slots 3..5); jp solo slot 0
  #4905..#4913 fila 158 slot 0      -> "H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS"

Audio: pistas KA1A en modo de bitrate +5 (el de las 145 pistas del srst
0x272c6efb y el de las 3 listas A/B/C de los discos vanilla; antes -5).

Por que el srst y el banco NO son los del H0 sintetico (medido, 19-dic):
  * banco 0xb02fe669 (el del H0 anterior, srst 0x9d464c3c) NO admite un stream
    nuevo con una pista real: el banco crece 7904 -> 8400 B y comprime a
    1.166 B (zlib nivel 9) contra una ranura de 1.163 B; faltan 3 B. Con las
    otras cuatro estrategias de zlib tampoco baja de 1.166 B (FILTERED 1.232,
    FIXED 1.182, HUFFMAN_ONLY 4.164, RLE 4.163). Con la onda sintetica daba
    1.159 B: por eso el H0 anterior cabia y este no.
  * de los 5 bancos de 0x05d525ae.fdata (0xb02fe669, 0x1e474a88, 0x3a160928,
    0x38602648, 0x0a00e0e7), solo 0x3a160928 tiene hueco (532 B a nivel 9;
    0x1e474a88 31 B, 0x38602648 5 B, 0x0a00e0e7 65 B, 0xb02fe669 75 B).
    0x3a160928 + 2 pares nuevos = 122.288 B -> 18.840 B comprimidos en 19.180
    (340 B libres).
  * 0x3a160928 es el srsa de 145 streams externos (config 240 B + sonido
    144 B, hoff_rel 56) cuyo .srst es 0x272c6efb (146 pistas: 140 ids en
    comun + 5 huérfanas); las dos pistas nuevas van al final de ese .srst.
  * las filas de #23 cuyo cue_id vive en 0x3a160928 llevan flags 0x100 (23 de
    26; las otras 3, 0x10100): es el valor que se escribe en las dos filas.

Confianza (misma vara que la receta anterior):
  * #1097 fila 54: forma comun de las 58 filas de disco + campos propios (medido:
    todas las filas de disco son iguales salvo +16, +26, +32, +34, +38 y el
    grupo +42/+45/+48). +16=2600 y +32=7779 son huecos (ninguna fila de #1097
    los usa); su semantica no esta medida [NP] (en vanilla +32 es correlativo
    del catalogo y +16 lo es en el grupo 1; el unico efecto comprobable de la
    colision anterior era compartir valor con otra fila, y ya no).
  * #537 lista B es la de filas de #23 (medido: el bloque de discos son las
    filas 300..397). Las listas A y C de vanilla apuntan a filas de #23 de
    cue_ids propios con flags 0xB00 y audio distinto por lista; aqui A, B y C
    llevan filas propias (619..624) y comparten el cue_id de la version (una
    sola pista en el srst; el hueco del banco son 25 streams) [NP en juego si
    el juego exige cue_id distinto por lista].
  * La cola de #537 k=1 por version es la moda de los discos vanilla de 2
    versiones (8/16); k no tiene semantica medida [NP].
  * Que el disco acepte 2 versiones y que el cobro del banco 0x3a160928 sea
    traducible a un disco son las dos incognitas que firma el arranque.

Uso:
    python tools/h0/construir_guion_h0.py --romfs <romfs 3.0.0> \
        --out build/guion-h0-disco-3.0.0

Los WAV fuente se preparan asi (en `entrada/`, fuera del repo):
    cp <.../pasa-canutito-completa.wav> entrada/pasa-canutito-completa.wav
    ffmpeg -i "<EL TURBOCANUTO.mp3>" -vn -ac 2 -ar 48000 -c:a pcm_s16le \
        entrada/turbocanuto-canal2.wav
(el script decodifica el MP3 solo si falta `entrada/turbocanuto-canal2.wav`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import struct
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, KIT)
sys.path.insert(0, os.path.dirname(AQUI))

from pokopia import audio, discos, fdata, rdb, snd, srst  # noqa: E402
import rdb_names  # noqa: E402  (lector de root.rdb/root.rdx, tools/rdb_names.py)
from pokopia.container import read_container, unpack_entry  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402

LANGS = ("jp", "en", "fr", "it", "de", "es", "zh-TW", "kr", "zh-CN")
SLOTS_POR_IDIOMA = {"jp": (0,), "de": (0, 1, 2, 3, 4, 5)}
SLOTS_RESTO = (0, 2, 3, 5)

ITEMS, ORDS, CUES = 1097, 537, 23
NOMBRES0, DESC0 = 4914, 4905
NOMBRE = "♪H0-NUEVO♪"
DESC = "H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS"
FILA = 54
NAME_INDEX = 158
TEXT_ID = NAME_INDEX + 3
ORD = 75
DONANTE_FILA = 2283  # disco con 1 pista por triplete (ord 59)

DATA_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/data/"
FDATA_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
RDB_REL = "motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"

SR, BITRATE = 48000, 5
VACIO_SHA = hashlib.sha256(b"").hexdigest()
PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
FILA_CUE_VACIA = struct.pack("<IHHI", 0, 0, 0, 256)

# --- atributos propios del disco nuevo (tarjeta t_f44e3fe5, medidos 20-dic) ---
# Forma comun de fila de disco: las 58 filas comparten todos los bytes salvo
# +16, +26, +32, +34, +38 y el triplete de grupo (+42, +45, +48). Se clona una
# del grupo (1,1,0) y se sobreescriben los campos propios.
PLANTILLA_DISCO = 3751        # fila de disco con grupo (1,1,0) (ord 1)
FAMILIA_BASE = 11238          # +26 = FAMILIA_BASE + fila de la cabeza (medido en las 23 cabezas)
GRUPO = (1, 1, 0)             # bytes 42/45/48: los 43 discos del grupo llevan B=0x100
ICONO_CABEZA = 3684           # cabeza cd_visual SIN ningun disco (sprite item_3684)
MAS16 = 2600                  # primer +16 libre >= 2600: ninguna fila de #1097 lo usa
MAS32 = 7779                  # primer +32 libre >= 7705 (7705..7778 los usan filas 3900..3930)
FLAGS_LISTA = {"A": 0xB00, "B": 0x100, "C": 0xB00}
# k de la cola de #537 (un byte por version, medido): moda de los discos
# vanilla con el mismo numero de versiones (nver 1->1 9/26, 2->1 8/16,
# 3->2 10/16). La semantica de k no esta medida [NP].
K_POR_NVER = {1: 1, 2: 1, 3: 2}

# Plantillas de texto de los slots de nombre: viven en pokopia/discos.py (medidas
# en los 58 discos vanilla y compartidas con el builder).
NOMBRES_POR_IDIOMA = discos.NOMBRES_POR_IDIOMA


def cola_ordinario(nver: int) -> bytes:
    """6 bytes de cola de #537: k repetido una vez por version, resto ceros."""
    return discos.cola_ordinario(nver)

MP3_TURBO_DEFECTO = r"D:/Musica/Frutitas aerodinamicas 2000/52 - NA - telemist - EL TURBOCANUTO.mp3"
WAV_PASA_DEFECTO = os.path.join("entrada", "pasa-canutito-completa.wav")
WAV_TURBO_DEFECTO = os.path.join("entrada", "turbocanuto-canal2.wav")

BANCO_H0 = 0x3A160928   # unico banco de 0x05d525ae.fdata con ranura libre (medido)
SRST_H0 = 0x272C6EFB    # .srst de ese banco (145 pistas -> 147)
FLAGS_BANCO = 0x100     # flags de las filas de #23 que cobran de 0x3a160928
DONANTE_SID = 0x0EF35FB0  # BGM123_Event_Epilogue: externo, 2 ch, hoff_rel 56, cfg 240 B

# Las DOS versiones del disco, en el orden de la Prueba C (v1 = Pasa el
# canutito completa, v2 = Turbocanuto completo). Cada version lleva TRES
# filas de #23 (listas A, B y C de #537) con el mismo cue_id: una sola pista
# en el srst y un solo stream en el banco (vanilla usa 3 cue_ids y 3 audios
# distintos por version; el hueco del banco son 25 streams).
VERSIONES = (
    {
        "n": 1,
        "cue_rows": {"A": 619, "B": 620, "C": 621},
        "cue_id": 0xC0FFEE01,
        "dur_s": 213,
        "loop_s": 0,
        "banco": BANCO_H0,
        "srst_hash": SRST_H0,
        "banco_nombre": "BGM_H0_H0NUEVO_000_000",
        "donante_sid": DONANTE_SID,
        "titulo": "Pasa el canutito (completa)",
    },
    {
        "n": 2,
        "cue_rows": {"A": 622, "B": 623, "C": 624},
        "cue_id": 0xC0FFEE02,
        "dur_s": 218,
        "loop_s": 0,
        "banco": BANCO_H0,
        "srst_hash": SRST_H0,
        "banco_nombre": "BGM_H0_CANUTITO_000_00",
        "donante_sid": DONANTE_SID,
        "titulo": "telemist - EL TURBOCANUTO (completo)",
    },
)


def srst_rel(h: int) -> str:
    return DATA_REL + "0x%08x.file" % h


def sha12(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()[:12]


def sha256_archivo(ruta: str) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def md5_archivo(ruta: str) -> str:
    h = hashlib.md5()
    with open(ruta, "rb") as fh:
        for bloque in iter(lambda: fh.read(1 << 20), b""):
            h.update(bloque)
    return h.hexdigest()


def _u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def _u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def cifra_nombre(txt: str, seed: int) -> bytes:
    """Inverso de `snd.decrypt_name` (LCG de MSVC; el seed es el audio_id)."""
    mul = getattr(snd, "LCG_MUL", 0x343FD)
    add = getattr(snd, "LCG_ADD", 0x269EC3)
    out = bytearray()
    for ch in txt.encode("ascii"):
        seed = (mul * seed + add) & 0xFFFFFFFF
        byte = ch ^ ((seed >> 16) & 0xFF)
        if byte == 0:
            raise SystemExit("el nombre cifrado produce un 0 crudo: cambia el nombre del banco")
        out.append(byte)
    return bytes(out)


def leer_tablas(romfs: str) -> dict:
    e, d = read_container(os.path.join(romfs, "LI_C0_R.IDX"),
                          os.path.join(romfs, "LD_C0_R.BIN"))
    g = lambda i: unpack_entry(d, e[i], index=i)  # noqa: E731
    t = {"items": g(ITEMS), "ords": g(ORDS), "cues": g(CUES)}
    for i, _ in enumerate(LANGS):
        t["n%d" % (NOMBRES0 + i)] = g(NOMBRES0 + i)
        t["d%d" % (DESC0 + i)] = g(DESC0 + i)
    return t


# ---------------------------------------------------------------------------
# Audio de entrada: los dos WAV fuente (nada del juego)
# ---------------------------------------------------------------------------
def preparar_entrada(wav_pasa: str, wav_turbo: str, mp3_turbo: str) -> dict:
    """Comprueba (o decodifica) los dos WAV fuente y devuelve sus medidas."""
    if not os.path.exists(wav_pasa):
        raise SystemExit(
            "falta el WAV de la version 1: %s\n  copialo de tu copia de Pasa el canutito "
            "(pasa-canutito-completa.wav) a esa ruta, o pasa --wav-pasa" % wav_pasa)
    if not os.path.exists(wav_turbo):
        if not mp3_turbo or not os.path.exists(mp3_turbo):
            raise SystemExit(
                "falta el WAV de la version 2: %s y no encuentro el MP3 (%s); "
                "decodificalo con: ffmpeg -i <EL TURBOCANUTO.mp3> -vn -ac 2 -ar 48000 "
                "-c:a pcm_s16le %s" % (wav_turbo, mp3_turbo, wav_turbo))
        os.makedirs(os.path.dirname(os.path.abspath(wav_turbo)), exist_ok=True)
        orden = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", mp3_turbo,
                 "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le", "-map_metadata", "-1",
                 "-fflags", "+bitexact", wav_turbo]
        print("entrada: decodificando %s -> %s" % (mp3_turbo, wav_turbo))
        subprocess.run(orden, check=True)
    info = {}
    for clave, ruta in (("v1", wav_pasa), ("v2", wav_turbo)):
        canales, rate = audio.read_wav_channels(ruta)
        info[clave] = {"ruta": ruta, "bytes": os.path.getsize(ruta),
                       "sha256": sha256_archivo(ruta), "channels": len(canales),
                       "sample_rate": rate, "num_samples": len(canales[0]),
                       "duration": round(len(canales[0]) / float(rate), 6)}
        if rate != SR:
            raise SystemExit("%s: %d Hz; la receta trabaja a %d Hz" % (ruta, rate, SR))
        print("entrada %s: %s (%d B, sha256 %s) %d canal(es) %d Hz %d muestras %.6f s"
              % (clave, os.path.basename(ruta), info[clave]["bytes"], info[clave]["sha256"][:12],
                 info[clave]["channels"], rate, info[clave]["num_samples"], info[clave]["duration"]))
    return info


def srst_con_pistas(romfs: str, out: str, hash_srst: int, vs: list[dict], entrada: dict,
                    protegidos: frozenset, saltar: bool) -> tuple[list, dict]:
    """Anade al final del .srst de `hash_srst` una pista KA1A por version `v`."""
    rel = srst_rel(hash_srst)
    origen = os.path.join(romfs, rel)
    destino = os.path.join(out, "audio", os.path.basename(rel))
    if not saltar:
        s0, datos = srst.read(origen)
        ids_antes = [t.sound_id for t in s0.tracks]
        cur = datos
        for v in vs:
            if v["cue_id"] in ids_antes:
                raise SystemExit("cue_id 0x%08X ya esta en %s" % (v["cue_id"], rel))
            clave = "v%d" % v["n"]
            canales, rate = audio.read_wav_channels(entrada[clave]["ruta"])
            ts = time.time()
            plano = srst.new_track_plano(canales, sample_rate=SR, bitrate_mode=BITRATE, loop_start=0)
            cur = srst.add_track(cur, sound_id=v["cue_id"], plano=plano, cue_ids=protegidos)
            print("  pista v%d codificada en %.1f s" % (v["n"], time.time() - ts))
        s1 = srst.parse(cur)
        assert len(s1.tracks) == len(ids_antes) + len(vs)
        assert [t.sound_id for t in s1.tracks[:len(ids_antes)]] == ids_antes
        _h0 = s0.prefix + s0.tracks[0].chunk_offset
        assert cur[_h0:len(datos)] == datos[_h0:], \
            "las pistas previas del srst %s no quedan intactas" % rel
        tmp = destino + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(cur)
        os.replace(tmp, destino)
        del cur, s0, datos
    s1 = srst.parse(open(destino, "rb").read())
    print("srst %s: %d pistas (antes %d); %d B, sha256 %s"
          % (os.path.basename(destino), len(s1.tracks), len(s1.tracks) - len(vs),
             os.path.getsize(destino), sha256_archivo(destino)[:12]))
    salida = []
    for v in vs:
        track = next(t for t in s1.tracks if t.sound_id == v["cue_id"])
        dur = track.num_samples / float(track.sample_rate)
        if int(math.ceil(dur)) != v["dur_s"]:
            raise SystemExit("version %d: dur declarada %d s y la pista mide %.6f s"
                             % (v["n"], v["dur_s"], dur))
        print("  v%d: idx %d doff=0x%x dsize=%d cipher=%d canal=%d %d Hz %d muestras %.6f s (dur #23 %d s) bucle=%s"
              % (v["n"], track.index, track.data_offset, track.data_size, track.cipher_size,
                 track.channels, track.sample_rate, track.num_samples, dur, v["dur_s"], track.loop_start))
        salida.append(track)
    info = {"ruta": rel, "pistas_antes": len(s1.tracks) - len(vs), "pistas_despues": len(s1.tracks),
            "bytes": os.path.getsize(destino), "sha256": sha256_archivo(destino)}
    return salida, info


def banco_con_streams(fdata_path: str, banco_hash: int, items: list[tuple[dict, object]]) -> tuple[bytes, dict]:
    """Banco `banco_hash` + un par config+sonido (stream externo) por (v, track)."""
    ent = fdata.find_entry(fdata_path, banco_hash)
    bank = fdata.read_entry_from(fdata_path, ent)
    bank_sha = sha12(bank)
    b = snd.parse(bank)
    antes_n = (len(b.streams), len(b.chunks))
    bodies = [bank[c.offset:c.end] for c in b.chunks]
    streams_nuevos = []
    for v, track in items:
        donor = next(s for s in b.streams if s.sound_id == v["donante_sid"])
        assert donor.external and donor.chunk_size == 0x90, \
            "donante del banco 0x%08X no es externo/0x90" % banco_hash
        hoff_rel = donor.header_offset - donor.chunk_offset
        assert hoff_rel == 0x38 and len(donor.name) == 21, "forma del donante inesperada"
        # chunk de sonido clonado
        sc = bytearray(bank[donor.chunk_offset:donor.chunk_offset + donor.chunk_size])
        assert sc[:4] == bytes.fromhex("c5cccb70") and _u32(sc, 0x18) == 0x1C
        struct.pack_into("<I", sc, 0x08, v["cue_id"])
        nombre_cifrado = cifra_nombre(v["banco_nombre"], b.audio_id)
        assert len(nombre_cifrado) == 22 and sc[0x1C + 22] == 0
        assert snd.decrypt_name(nombre_cifrado, b.audio_id) == v["banco_nombre"]
        sc[0x1C:0x1C + 22] = nombre_cifrado
        struct.pack_into("<I", sc, hoff_rel + 0x0C, track.channels)
        struct.pack_into("<I", sc, hoff_rel + 0x18, track.sample_rate)
        struct.pack_into("<I", sc, hoff_rel + 0x1C, track.num_samples)
        struct.pack_into("<i", sc, hoff_rel + 0x20, 0)
        struct.pack_into("<I", sc, hoff_rel + 0x24, track.loop_start)
        struct.pack_into("<I", sc, hoff_rel + 0x34, track.data_offset)
        struct.pack_into("<I", sc, hoff_rel + 0x38, track.data_size)
        struct.pack_into("<I", sc, hoff_rel + 0x48, track.cipher_size)
        # chunk de configuracion del donante: su id aparece 2 veces (la 1a en +8)
        cfg = next(c for c in b.chunks if c.type == 0xBD888C36
                   and _u32(bank, c.offset + 8) == v["donante_sid"])
        cc = bytearray(bank[cfg.offset:cfg.end])
        pat = struct.pack("<I", v["donante_sid"])
        pos = [i for i in range(len(cc) - 3) if cc[i:i + 4] == pat]
        assert len(pos) == 2 and pos[0] == 8, \
            "ocurrencias del id del donante en el chunk config: %s" % pos
        for i in pos:
            cc[i:i + 4] = struct.pack("<I", v["cue_id"])
        bodies += [bytes(cc), bytes(sc)]
        streams_nuevos.append(v["cue_id"])
    banco_nuevo = snd.assemble(bank, bodies)
    b2 = snd.parse(banco_nuevo)
    assert (len(b2.streams), len(b2.chunks)) == (antes_n[0] + len(items), antes_n[1] + 2 * len(items))
    for (v, track) in items:
        s = next(x for x in b2.streams if x.sound_id == v["cue_id"])
        assert s.external and s.data_offset == track.data_offset and s.data_size == track.data_size
        assert s.channels == track.channels and s.name == v["banco_nombre"]
    assert [bank[c.offset:c.end] for c in b.chunks] == bodies[:len(b.chunks)]
    print("banco 0x%08x: %d B (sha12 %s) -> %d B, streams %d -> %d, chunks %d -> %d"
          % (banco_hash, len(bank), bank_sha, len(banco_nuevo), antes_n[0], len(b2.streams),
             antes_n[1], len(b2.chunks)))
    for (v, track) in items:
        s = next(x for x in b2.streams if x.sound_id == v["cue_id"])
        print("  stream v%d: sid=0x%08X doff=0x%x size=%d name=%s"
              % (v["n"], s.sound_id, s.data_offset, s.data_size, s.name))
    info = {"name_hash": "0x%08X" % banco_hash, "bytes_antes": len(bank),
            "bytes_despues": len(banco_nuevo), "sha12_original": bank_sha,
            "streams_antes": antes_n[0], "streams_despues": len(b2.streams),
            "chunks_antes": antes_n[1], "chunks_despues": len(b2.chunks),
            "streams_nuevos": [{"sound_id": "0x%08X" % v["cue_id"], "name": v["banco_nombre"],
                                "data_offset": track.data_offset, "data_size": track.data_size,
                                "channels": track.channels} for (v, track) in items]}
    return banco_nuevo, info


# ---------------------------------------------------------------------------
# root.rdb derivado: solo los tamanos de los ficheros que crecen
# ---------------------------------------------------------------------------
def root_rdb_derivado(romfs: str, destino: str, *, bancos: dict, srsts: dict,
                      entry_off: dict | None = None,
                      desplazamientos: dict | None = None) -> dict:
    """`root.rdb` del dump con los campos al dia; la logica vive en `pokopia.rdb`.

    Traduce la forma vieja de paso: `bancos`: {hash: (file_size_antes, despues)};
    `srsts`: {hash: (payload_antes, payload_despues, full_antes, full_despues)};
    `entry_off`: {hash: (entry_size_antes, despues)} (route grow);
    `desplazamientos`: {hash: (fdata_offset_antes, despues)} (entradas movidas).
    """
    bancos_n = {h: {"file_size": par,
                    **({"entry_off": entry_off[h]} if entry_off and h in entry_off else {})}
                for h, par in bancos.items()}
    srsts_n = {h: {"file_size": (p0, p1), "size_in_container": (f0, f1)}
               for h, (p0, p1, f0, f1) in srsts.items()}
    res = rdb.derivar_root_rdb(os.path.join(romfs, RDB_REL), destino,
                               bancos=bancos_n, srsts=srsts_n,
                               desplazamientos=desplazamientos or {})
    res["ruta"] = RDB_REL
    return res

# ---------------------------------------------------------------------------
# mod.toml declarativo
# ---------------------------------------------------------------------------
def fila_disco_nueva(t: dict) -> bytes:
    """Fila de #1097 del disco nuevo: forma comun + campos propios."""
    nueva = bytearray(t["fila_plantilla_disco"])
    struct.pack_into("<H", nueva, 16, MAS16)
    struct.pack_into("<H", nueva, 26, FAMILIA_BASE + ICONO_CABEZA)
    struct.pack_into("<H", nueva, 32, MAS32)
    nueva[42], nueva[45], nueva[48] = GRUPO
    struct.pack_into("<H", nueva, 34, NAME_INDEX)
    struct.pack_into("<H", nueva, 38, 256 * ORD + 6)
    nueva[39] = ORD
    return bytes(nueva)


def fila_ord_nueva() -> bytes:
    n = len(VERSIONES)
    listas = {k: [v["cue_rows"][k] for v in VERSIONES] + [0] * (3 - n) for k in ("A", "B", "C")}
    return struct.pack("<9H", *(listas["A"] + listas["B"] + listas["C"])) + cola_ordinario(n)


def nombres_por_slot() -> list[tuple[str, int, str]]:
    """(idioma, slot, texto): plantillas de nombre medidas en los discos vanilla."""
    salida = []
    for lang in LANGS:
        for sl, tpl in NOMBRES_POR_IDIOMA[lang]:
            salida.append((lang, sl, tpl.replace("{n}", NOMBRE)))
    return salida


def js(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def texto_mod(t: dict, md5_bin: str, md5_idx: str) -> str:
    L: list[str] = []
    add = L.append
    v1, v2 = VERSIONES
    add("# guion-h0-disco — GUION H0 (Prueba D) en la base 3.0.0 (ronda t_f44e3fe5).")
    add("# Generado por tools/h0/construir_guion_h0.py desde el dump del usuario:")
    add("#   * el contenedor son ediciones declarativas sobre la copia pristina;")
    add("#   * el audio (srst + fdata) y root.rdb son derivados y viven en audio/ (gitignored).")
    add("# Ningun texto del juego va aqui (D-020): solo ids, hashes y textos propios.")
    add('id = "guion-h0-disco"')
    add('version = "0.1.0"')
    add('name = "Guion H0 3.0.0: disco nuevo completo (ficha propia y cancion real en 2 versiones)"')
    add('authors = ["ContentReForm"]')
    add('description = "Disco de prueba H0 en 3.0.0: fila 54 de #1097 con +16/+32 propios e icono propio '
        '(cabeza 3684), 6 filas de #23 (A/B/C por version: flags 0xB00/0x100/0xB00), ordinal 75 en #537 '
        'con 3 listas distintas y cola (1,1,0), textos con prefijo CD, 2 pistas KA1A modo +5 al final '
        'del srst 0x272c6efb y 2 streams externos nuevos en el banco 0x3a160928."')
    add('license = "GPL-3.0-or-later"')
    add('game = ["3.0.0"]')
    add("mod_format = 1")
    add('title = "pokopia"')
    add('container_md5 = { "LD_C0_R.BIN" = "%s", "LI_C0_R.IDX" = "%s" }' % (md5_bin, md5_idx))
    add('contract = "1"')
    add("")
    add("# --- #1097 fila %d (plantilla vacia): forma comun de fila de disco + campos propios" % FILA)
    nueva = fila_disco_nueva(t)
    add("")
    add("[[edits]]")
    add("table = %d" % ITEMS)
    add("row = %d" % FILA)
    add("offset = 0")
    add('type = "bytes"')
    add('expect = "%s"' % PLANTILLA.hex())
    add('value = "%s"' % nueva.hex())
    add('why = "fila %d de #1097 (plantilla vacia) pasa a fila de disco: forma comun (clon de la fila %d, grupo (1,1,0)) con +16=%d y +32=%d propios (huecos libres; ninguna otra fila los usa), +26=%d (cabeza %d, cd_visual sin discos, icono propio item_%d), +34=%d (nameIndex), +38=%d (256*%d+6), +39=%d y grupo +42/+45/+48=%d/%d/%d (el de los discos con lista B 0x100)"'
        % (FILA, PLANTILLA_DISCO, MAS16, MAS32, FAMILIA_BASE + ICONO_CABEZA, ICONO_CABEZA, ICONO_CABEZA,
           NAME_INDEX, 256 * ORD + 6, ORD, ORD, GRUPO[0], GRUPO[1], GRUPO[2]))
    add('confidence = "verified"')
    add("")
    add("# --- #537 fila %d: ordinal nuevo; A, B y C con filas de #23 PROPIAS (sin duplicar) y cola %s"
        % (ORD, ",".join(str(x) for x in cola_ordinario(len(VERSIONES)))))
    fila_ord = fila_ord_nueva()
    add("")
    add("[[edits]]")
    add("table = %d" % ORDS)
    add("row = %d" % ORD)
    add("offset = 0")
    add('type = "bytes"')
    add('expect = "%s"' % (bytes(24).hex()))
    add('value = "%s"' % fila_ord.hex())
    add('why = "fila %d de #537 (ordinal 75) vacia: listas A=%s, B=%s, C=%s (filas de #23 distintas por lista; la B es la de filas de #23, medido) y cola %s = k por version (vanilla de 2 versiones: k=1 en 8/16 discos); la semantica de k no esta medida [NP]"'
        % (ORD, [v["cue_rows"]["A"] for v in VERSIONES], [v["cue_rows"]["B"] for v in VERSIONES],
           [v["cue_rows"]["C"] for v in VERSIONES], list(cola_ordinario(len(VERSIONES)))))
    add('confidence = "inference"')
    for v in VERSIONES:
        for lista in ("A", "B", "C"):
            fr = v["cue_rows"][lista]
            fl = FLAGS_LISTA[lista]
            add("")
            add("# --- #23 fila %d: version %d, lista %s (%s)" % (fr, v["n"], lista, v["titulo"]))
            fila_cue = struct.pack("<IHHI", v["cue_id"], v["dur_s"], v["loop_s"], fl)
            add("")
            add("[[edits]]")
            add("table = %d" % CUES)
            add("row = %d" % fr)
            add("offset = 0")
            add('type = "bytes"')
            add('expect = "%s"' % FILA_CUE_VACIA.hex())
            add('value = "%s"' % fila_cue.hex())
            add('why = "fila %d de #23 (plantilla vacia 0,0,0,256): cue_id 0x%08X, duracion %d s (ceil de la pista real), bucle %d s, flags 0x%03X (lista %s; vanilla: A y C 0xB00, B 0x100 en el grupo de 43 discos con srst externo). Las 3 listas comparten el cue_id de la version: una sola pista en el srst y un solo stream en el banco"'
                % (fr, v["cue_id"], v["dur_s"], v["loop_s"], fl, lista))
            add('confidence = "inference"')
    add("")
    add("# --- nombres #4914..#4922: id %d (= nameIndex+%d), slots por idioma con las formas medidas en vanilla"
        % (TEXT_ID, TEXT_ID - NAME_INDEX))
    for lang, sl, valor in nombres_por_slot():
        i = LANGS.index(lang)
        tabla = NOMBRES0 + i
        add("")
        add("[[text]]")
        add("table = %d" % tabla)
        add("id = %d" % TEXT_ID)
        add("slot = %d" % sl)
        add('expect_sha256 = "%s"' % VACIO_SHA)
        add("value = %s" % js(valor))
        add('why = "nombre %s: #%d id %d (= nameIndex %d + 3), slot %d del bloque vacio 6*(%d-4)=%d..%d; forma medida en los discos vanilla (slot 3/5 con prefijo CD/CD con/CD mit/copy of...)"'
            % (lang, tabla, TEXT_ID, NAME_INDEX, sl, TEXT_ID, 6 * (TEXT_ID - 4), 6 * (TEXT_ID - 4) + 5))
        add('confidence = "verified"')
    add("")
    add("# --- descripciones #4905..#4913: fila = nameIndex (%d), textpool de 8 B/fila" % NAME_INDEX)
    for i, lang in enumerate(LANGS):
        tabla = DESC0 + i
        add("")
        add("[[text]]")
        add("table = %d" % tabla)
        add("id = %d" % NAME_INDEX)
        add("slot = 0")
        add('expect_sha256 = "%s"' % VACIO_SHA)
        add("value = %s" % js(DESC))
        add('why = "descripcion %s: #%d fila %d (la fila del textpool es el nameIndex); fila vacia, al escribir se le pone b=1"'
            % (lang, tabla, NAME_INDEX))
        add('confidence = "verified"')
    add("")
    add("# --- overlay: los ficheros derivados (no van en el repo; se generan en build)")
    add("")
    add("[[romfs]]")
    add('path = "%s"' % srst_rel(SRST_H0))
    add('file = "audio/%s"' % os.path.basename(srst_rel(SRST_H0)))
    add('why = "srst 0x%08x con las 2 pistas KA1A (modo %d, bitrate de las 145 pistas del srst) anadidas al final (v1 %s %d s, cue_id 0x%08X; v2 %s %d s, cue_id 0x%08X); sus 145 pistas del juego intactas"'
        % (SRST_H0, BITRATE, v1["titulo"], v1["dur_s"], v1["cue_id"], v2["titulo"], v2["dur_s"], v2["cue_id"]))
    add("")
    add("[[romfs]]")
    add('path = "%s"' % FDATA_REL)
    add('file = "audio/0x05d525ae.fdata"')
    add('why = "fdata 0x05d525ae con el banco 0x%08x reescrito en su misma ranura (route slot: mismo offset, entry_size, flags y type_ktid): sus 145 streams + 2 streams externos nuevos (cue_id 0x%08X y 0x%08X) con sus 2 chunks de configuracion"'
        % (BANCO_H0, v1["cue_id"], v2["cue_id"]))
    add("")
    add("[[romfs]]")
    add('path = "%s"' % RDB_REL)
    add('file = "audio/root.rdb"')
    add('why = "root.rdb del dump con los 2 tamanos que crecen y el resto byte a byte: file_size del banco 0x%08x y file_size+size_in_container del srst 0x%08x; fuera de esas dos entradas no cambia nada"'
        % (BANCO_H0, SRST_H0))
    add("")
    return chr(10).join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=os.environ.get("PKP_ROMFS", ""))
    ap.add_argument("--out", default=os.path.join("build", "guion-h0-disco-3.0.0"))
    ap.add_argument("--wav-pasa", default="", help="WAV de la version 1 (defecto: <out>/entrada/pasa-canutito-completa.wav)")
    ap.add_argument("--wav-turbo", default="", help="WAV de la version 2 (defecto: <out>/entrada/turbocanuto-canal2.wav)")
    ap.add_argument("--mp3-turbo", default=MP3_TURBO_DEFECTO,
                    help="MP3 fuente del Turbocanuto (solo se usa si falta --wav-turbo)")
    ap.add_argument("--saltar-audio", action="store_true",
                    help="no regenerar srst/fdata (solo contenedor y mod.toml)")
    args = ap.parse_args()
    if not args.romfs:
        raise SystemExit("falta --romfs (o PKP_ROMFS)")
    t0 = time.time()
    romfs, out = os.path.abspath(args.romfs), os.path.abspath(args.out)
    os.makedirs(os.path.join(out, "audio"), exist_ok=True)
    print("romfs:", romfs)
    print("out  :", out)

    wav_pasa = os.path.abspath(args.wav_pasa) if args.wav_pasa else os.path.join(out, WAV_PASA_DEFECTO)
    wav_turbo = os.path.abspath(args.wav_turbo) if args.wav_turbo else os.path.join(out, WAV_TURBO_DEFECTO)

    # --- 0. contenedor: md5 y precondiciones ---------------------------------
    md5_bin = md5_archivo(os.path.join(romfs, "LD_C0_R.BIN"))
    md5_idx = md5_archivo(os.path.join(romfs, "LI_C0_R.IDX"))
    print("container md5: LD %s  LI %s" % (md5_bin, md5_idx))
    t = leer_tablas(romfs)
    items, ords, cues = t["items"], t["ords"], t["cues"]
    assert _u32(items, 0) == 6000 and len(items) == 336064, "geometria #1097 inesperada"
    assert _u32(ords, 0) == 201 and len(ords) == 64 + 24 * 201, "geometria #537 inesperada"
    assert _u32(cues, 0) == 1001 and len(cues) == 12080, "geometria #23 inesperada"

    fila = items[64 + 56 * FILA:64 + 56 * (FILA + 1)]
    assert fila == PLANTILLA, "la fila %d de #1097 no es la plantilla vacia" % FILA
    t["fila_plantilla_disco"] = items[64 + 56 * PLANTILLA_DISCO:64 + 56 * (PLANTILLA_DISCO + 1)]
    fp = t["fila_plantilla_disco"]
    assert (_u16(fp, 8) == 500 and _u16(fp, 12) == 0 and _u16(fp, 20) == 48 and _u16(fp, 24) == 0
            and fp[42] == GRUPO[0] and fp[45] == GRUPO[1] and fp[48] == GRUPO[2]
            and fp[44] == 35 and fp[46] == 8 and fp[54] == 4 and fp[39] == 1), \
        "la fila %d no tiene la forma comun de fila de disco del grupo (1,1,0)" % PLANTILLA_DISCO
    # cabeza del icono propio: forma de cabeza cd_visual (u16 +16 y +32 = 9900, u32 +20 = 0)
    fh = items[64 + 56 * ICONO_CABEZA:64 + 56 * (ICONO_CABEZA + 1)]
    assert (_u16(fh, 8) == 1 and _u16(fh, 12) == 0 and _u16(fh, 16) == 9900 and _u32(fh, 20) == 0
            and _u16(fh, 26) == FAMILIA_BASE + ICONO_CABEZA and _u16(fh, 32) == 9900
            and _u16(fh, 34) == 0 and fh[42] == 1 and fh[45] == 0), \
        "la cabeza %d no tiene la forma de cabeza cd_visual" % ICONO_CABEZA
    assert all(_u16(items, 64 + 56 * r + 26) != FAMILIA_BASE + ICONO_CABEZA
               for r in range(6000) if r != ICONO_CABEZA), \
        "la cabeza %d ya esta referenciada por otra fila" % ICONO_CABEZA
    usados16 = {_u16(items, 64 + 56 * r + 16) for r in range(6000)}
    usados32 = {_u16(items, 64 + 56 * r + 32) for r in range(6000)}
    assert MAS16 not in usados16 and MAS16 < 9999, "+16=%d no esta libre" % MAS16
    assert MAS32 not in usados32 and MAS32 < 9999, "+32=%d no esta libre" % MAS32
    assert ords[64 + 24 * ORD:64 + 24 * (ORD + 1)] == bytes(24), "#537 fila %d no esta vacia" % ORD
    cids = {_u32(cues, 64 + 12 * r) for r in range(1001)}
    filas_cue = [v["cue_rows"][k] for v in VERSIONES for k in ("A", "B", "C")]
    assert len(set(filas_cue)) == len(filas_cue) == 3 * len(VERSIONES)
    for r in filas_cue:
        assert cues[64 + 12 * r:64 + 12 * (r + 1)] == FILA_CUE_VACIA, \
            "#23 fila %d no es la plantilla vacia" % r
    for v in VERSIONES:
        assert v["cue_id"] not in cids, "cue_id 0x%08X ya presente en #23" % v["cue_id"]
    assert len({v["cue_id"] for v in VERSIONES}) == len(VERSIONES)
    assert len({v["banco_nombre"] for v in VERSIONES}) == len(VERSIONES)
    assert all(_u16(items, 64 + 56 * r + 34) != NAME_INDEX for r in range(6000)), \
        "nameIndex %d referenciado por otra fila" % NAME_INDEX

    def slots_nombre(i):
        blob = t["n%d" % (NOMBRES0 + i)]
        sp = registry.get(NOMBRES0 + i, "3.0.0")
        return blob[sp.pool_start:].split(b"\0")[:-1]

    for i, lang in enumerate(LANGS):
        k = 6 * (TEXT_ID - 4)
        sl = slots_nombre(i)
        libres = {j: sl[k + j] == b"" for j in range(6)}
        for sl_ok in (sl for sl, _ in NOMBRES_POR_IDIOMA[lang]):
            assert libres[sl_ok], \
                "slot %d del nombre %d (id %d, %s) no esta vacio" % (sl_ok, TEXT_ID, TEXT_ID, lang)
        blob = t["d%d" % (DESC0 + i)]
        tp = textpool.parse(DESC0 + i, blob)
        assert tp.slots(blob)[NAME_INDEX] == b"", "fila desc %d no vacia" % NAME_INDEX
    print("precondiciones OK: fila %d plantilla, #537[%d] vacia, #23[%s] libres, nameIndex %d libre en 9 nombres y 9 desc"
          % (FILA, ORD, ",".join(str(r) for r in filas_cue), NAME_INDEX))
    print("atributos propios: +16=%d (libre de %d usados), +32=%d (libre de %d usados), "
          "cabeza icono=%d (sin refs), grupo=%s, flags=%s, cola nver=%d=%s, bitrate=%+d"
          % (MAS16, len(usados16), MAS32, len(usados32), ICONO_CABEZA, GRUPO, FLAGS_LISTA,
             len(VERSIONES), list(cola_ordinario(len(VERSIONES))), BITRATE))

    resumen: dict = {"romfs": romfs, "container_md5": {"LD_C0_R.BIN": md5_bin, "LI_C0_R.IDX": md5_idx},
                     "fila": FILA, "nameIndex": NAME_INDEX, "text_id": TEXT_ID, "ordinal": ORD,
                     "disco": {"fila_plantilla": PLANTILLA_DISCO, "mas16": MAS16, "mas32": MAS32,
                               "icono_cabeza": ICONO_CABEZA, "familia_base": FAMILIA_BASE,
                               "grupo": list(GRUPO), "flags_lista": FLAGS_LISTA,
                               "cola": list(cola_ordinario(len(VERSIONES))),
                               "bitrate_mode": BITRATE},
                     "srst": [], "version": []}
    protegidos = frozenset(c for c in cids if c)

    # --- 1. audio: los dos WAV fuente -> un .srst con 2 pistas ----------------
    if args.saltar_audio:
        resumen["entrada"] = {"nota": "saltar-audio: no se comprueban los WAV fuente"}
        entrada = None
    else:
        entrada = preparar_entrada(wav_pasa, wav_turbo, args.mp3_turbo)
        resumen["entrada"] = entrada

    grupos: dict[int, list[dict]] = {}
    for v in VERSIONES:
        grupos.setdefault(v["srst_hash"], []).append(v)
    tracks: dict[int, object] = {}
    for h, vs in grupos.items():
        try:
            lista, info_srst = srst_con_pistas(romfs, out, h, vs, entrada, protegidos, args.saltar_audio)
        except Exception as exc:  # noqa: BLE001 — se informa el motivo y se sale
            if args.saltar_audio:
                raise SystemExit("saltar-audio: no se puede reutilizar el srst: %s" % exc) from exc
            raise
        for v, track in zip(vs, lista):
            tracks[v["n"]] = track
            resumen["version"].append({
                "n": v["n"], "titulo": v["titulo"], "cue_rows": v["cue_rows"],
                "cue_id": "0x%08X" % v["cue_id"], "dur_s": v["dur_s"], "loop_s": v["loop_s"],
                "flags_lista": {k: "0x%03X" % f for k, f in FLAGS_LISTA.items()},
                "banco": "0x%08X" % v["banco"],
                "srst": {"ruta": srst_rel(h), "pista_nueva": {
                    "index": track.index, "sound_id": "0x%08X" % track.sound_id,
                    "data_offset": track.data_offset, "data_size": track.data_size,
                    "cipher_size": track.cipher_size, "channels": track.channels,
                    "sample_rate": track.sample_rate, "num_samples": track.num_samples,
                    "duration": round(track.num_samples / float(track.sample_rate), 6),
                    "loop_start": track.loop_start, "bitrate_mode": track.bitrate_mode}}})
        resumen["srst"].append(info_srst)

    # --- 2. fdata: un par config+sonido nuevo por version, en la ranura -------
    tb = time.time()
    fdata_path = os.path.join(romfs, FDATA_REL)
    fdata_out = os.path.join(out, "audio", "0x05d525ae.fdata")
    bancos_nuevos: list[tuple[int, bytes]] = []
    bancos_rdb: dict[int, tuple[int, int]] = {}
    for banco_hash in {v["banco"] for v in VERSIONES}:
        items_b = [(v, tracks[v["n"]]) for v in VERSIONES if v["banco"] == banco_hash]
        banco_nuevo, info_b = banco_con_streams(fdata_path, banco_hash, items_b)
        bancos_nuevos.append((banco_hash, banco_nuevo))
        bancos_rdb[banco_hash] = (info_b["bytes_antes"], len(banco_nuevo))
        info_b["fdata_inyectado"] = None
        for v, _ in items_b:
            resumen["version"][v["n"] - 1]["banco_info"] = info_b
    cur = fdata_path
    entrada_off_rdb: dict[int, tuple[int, int]] = {}
    despl_rdb: dict[int, tuple[int, int]] = {}
    for i, (banco_hash, banco_nuevo) in enumerate(bancos_nuevos):
        ultimo = i == len(bancos_nuevos) - 1
        dst = (fdata_out + ".tmp") if ultimo else (fdata_out + ".paso%d.tmp" % (i + 1))
        ent_b = fdata.find_entry(cur, banco_hash)
        _, blob_min, _ = fdata.blob_minimo(banco_nuevo)
        cabe = (ent_b.is_compressed and not (ent_b.flags & fdata.FETH_FLAG)
                and len(blob_min) <= ent_b.compressed_size)
        ruta = "slot" if cabe else "grow"
        res_inj = fdata.inject(cur, dst, banco_hash, banco_nuevo, route=ruta)
        if isinstance(res_inj, fdata.GrowResult):
            entrada_off_rdb[banco_hash] = (ent_b.entry_size, res_inj.entry_size)
            assert not despl_rdb or len(bancos_nuevos) == 1, (
                "dos bancos ampliados en el mismo .fdata necesitan acumular desplazamientos")
            despl_rdb.update({h: (a, b) for h, a, b in res_inj.desplazadas})
        if cur != fdata_path:
            os.remove(cur)
        cur = dst
        for v in VERSIONES:
            if v["banco"] == banco_hash:
                resumen["version"][v["n"] - 1]["banco_info"]["fdata_inyectado"] = getattr(
                    res_inj, "as_dict", lambda: str(res_inj))()
        print("fdata: inyectado 0x%08x (route %s); salida %d B (%.1f s acumulados)"
              % (banco_hash, res_inj.route, os.path.getsize(dst), time.time() - tb))
    os.replace(cur, fdata_out)
    for banco_hash, banco_nuevo in bancos_nuevos:
        leido = fdata.read_entry_from(fdata_out, fdata.find_entry(fdata_out, banco_hash))
        assert leido == banco_nuevo, "el banco 0x%08X leido del fdata derivado no coincide" % banco_hash
    resumen["fdata"] = {"ruta": FDATA_REL, "bytes": os.path.getsize(fdata_out),
                        "sha256": sha256_archivo(fdata_out)}

    # --- 2b. root.rdb: los 2 tamanos que crecen ------------------------------
    tr = time.time()
    srsts_rdb: dict[int, tuple[int, int, int, int]] = {}
    for h in grupos:
        salida = os.path.join(out, "audio", os.path.basename(srst_rel(h)))
        with open(salida, "rb") as fh:
            cab = fh.read(32)
        assert cab[:8] == b"IDRK0000", "el srst derivado %s no empieza por IDRK0000" % salida
        tr_srst = os.path.getsize(salida)
        tr_payload = struct.unpack_from("<Q", cab, 24)[0]
        assert tr_payload == tr_srst - 56, "tamano del payload del srst: %d vs %d" % (tr_payload, tr_srst - 56)
        ori = os.path.getsize(os.path.join(romfs, srst_rel(h)))
        srsts_rdb[h] = (ori - 56, tr_payload, ori, tr_srst)
    rdb_out = os.path.join(out, "audio", "root.rdb")
    res_rdb = root_rdb_derivado(romfs, rdb_out, bancos=bancos_rdb, srsts=srsts_rdb,
                                entry_off=entrada_off_rdb, desplazamientos=despl_rdb)
    print("root.rdb: %d B (sha256 %s); %d entradas al dia (%.1f s)"
          % (res_rdb["bytes"], res_rdb["sha256"][:12], len(res_rdb["cambios"]), time.time() - tr))
    resumen["root_rdb"] = res_rdb

    # --- 3. mod.toml + construccion.json -------------------------------------
    toml_txt = texto_mod(t, md5_bin, md5_idx)
    with open(os.path.join(out, "mod.toml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(toml_txt)
    resumen["mod_toml"] = {"bytes": len(toml_txt.encode("utf-8")),
                           "sha256": hashlib.sha256(toml_txt.encode("utf-8")).hexdigest()}
    with open(os.path.join(out, "construccion.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(resumen, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print("mod.toml: %d B ; construccion.json escrito ; total %.1f s"
          % (len(toml_txt.encode("utf-8")), time.time() - t0))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
