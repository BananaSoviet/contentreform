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
  #1097 fila 54  (plantilla vacia)  -> clon de la fila 2283 (disco donante, ord 59)
                                       con nameIndex 158, +38 256*75+6, +39 75
  #537  fila 75  (ceros)            -> (619,620,0  619,620,0  619,620,0  2,0,0)
  #23   fila 619 (0,0,0,256)        -> (0xC0FFEE01, 213, 0, 0x100)   v1
  #23   fila 620 (0,0,0,256)        -> (0xC0FFEE02, 218, 0, 0x100)   v2
  #4914..#4922 id 161 slots 0/2/3/5 -> "♪H0-NUEVO♪" (jp: 0; de: 0..5)
  #4905..#4913 fila 158 slot 0      -> "H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS"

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
  * #1097 fila 54, #537 fila 75, #23 fila 619 y los textos: identicos al H0
    ya construido. #23 fila 620: misma plantilla vacia (0,0,0,256), mismo
    patron que la 619 y cue_id que no existe en #23.
  * #537 lista B (2o triplete) es la de filas de #23 (medido: el bloque de
    discos son las filas 300..397). Las listas A y C de #537 apuntan a otras
    tablas de tamano desconocido; el H0 usa el mismo numero de fila en las
    tres listas (inference, sin cambiar). Para la v2, A2=C2=620 por simetria.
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

from pokopia import audio, fdata, snd, srst  # noqa: E402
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

SR, BITRATE = 48000, -5
VACIO_SHA = hashlib.sha256(b"").hexdigest()
PLANTILLA = bytes(16) + b"\x0f\x27" + bytes(14) + b"\x0f\x27" + bytes(22)
FILA_CUE_VACIA = struct.pack("<IHHI", 0, 0, 0, 256)

# Cola (ultimos 3 u16) de la fila de #537: los discos de 1 version que usa el
# H0 llevan (2,0,0); se conserva tal cual. Ver "Confianza" en el docstring.
COLA_ORD = (2, 0, 0)

MP3_TURBO_DEFECTO = r"D:/Musica/Frutitas aerodinamicas 2000/52 - NA - telemist - EL TURBOCANUTO.mp3"
WAV_PASA_DEFECTO = os.path.join("entrada", "pasa-canutito-completa.wav")
WAV_TURBO_DEFECTO = os.path.join("entrada", "turbocanuto-canal2.wav")

BANCO_H0 = 0x3A160928   # unico banco de 0x05d525ae.fdata con ranura libre (medido)
SRST_H0 = 0x272C6EFB    # .srst de ese banco (145 pistas -> 147)
FLAGS_BANCO = 0x100     # flags de las filas de #23 que cobran de 0x3a160928
DONANTE_SID = 0x0EF35FB0  # BGM123_Event_Epilogue: externo, 2 ch, hoff_rel 56, cfg 240 B

# Las DOS versiones del disco, en el orden de la Prueba C (v1 = Pasa el
# canutito completa, v2 = Turbocanuto completo).
VERSIONES = (
    {
        "n": 1,
        "cue_row": 619,
        "cue_id": 0xC0FFEE01,
        "dur_s": 213,
        "loop_s": 0,
        "banco": BANCO_H0,
        "srst_hash": SRST_H0,
        "flags": FLAGS_BANCO,
        "banco_nombre": "BGM_H0_H0NUEVO_000_000",
        "donante_sid": DONANTE_SID,
        "titulo": "Pasa el canutito (completa)",
    },
    {
        "n": 2,
        "cue_row": 620,
        "cue_id": 0xC0FFEE02,
        "dur_s": 218,
        "loop_s": 0,
        "banco": BANCO_H0,
        "srst_hash": SRST_H0,
        "flags": FLAGS_BANCO,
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
def root_rdb_derivado(romfs: str, destino: str, *, bancos: dict, srsts: dict) -> dict:
    """`root.rdb` del dump con los tamanos de los bancos y srst que crecen.

    `bancos`: {hash: (file_size_antes, file_size_despues)} — entradas srsa: solo
    cambia `file_size` (el layout del .fdata no se mueve: route="slot").
    `srsts`: {hash: (payload_antes, payload_despues, full_antes, full_despues)}
    — entradas srst con cola External 0x0c01: `file_size` (= payload) y
    `size_in_container` (la cola, +6).
    """
    origen = os.path.join(romfs, RDB_REL)
    datos = bytearray(open(origen, "rb").read())
    cambios: list[dict] = []
    vistos: set[int] = set()
    for e in rdb_names.iter_entries(origen):
        h = e.name_hash
        if h in bancos:
            antes, despues = bancos[h]
            assert e.file_size == antes, "file_size del banco 0x%08X en rdb: %d (esperaba %d)" % (h, e.file_size, antes)
            struct.pack_into("<Q", datos, e.offset + 24, despues)
            cambios.append({"name_hash": "0x%08X" % h, "campo": "file_size",
                            "antes": antes, "despues": despues, "entry_offset": e.offset})
            vistos.add(h)
        elif h in srsts:
            payload_antes, payload_despues, full_antes, full_despues = srsts[h]
            base = e.offset + e.entry_size - 13
            magia = struct.unpack_from("<H", datos, base)[0]
            off_cola, size_cola = struct.unpack_from("<II", datos, base + 2)
            assert magia == 0x0C01, "cola del srst 0x%08X en rdb no es External: 0x%04x" % (h, magia)
            assert (e.file_size, size_cola) == (payload_antes, full_antes), \
                "tamanos del srst 0x%08X en rdb inesperados: %d / %d" % (h, e.file_size, size_cola)
            struct.pack_into("<Q", datos, e.offset + 24, payload_despues)
            struct.pack_into("<I", datos, base + 6, full_despues)
            cambios.append({"name_hash": "0x%08X" % h, "campo": "file_size+size_in_container",
                            "antes": [payload_antes, full_antes],
                            "despues": [payload_despues, full_despues],
                            "entry_offset": e.offset, "cola_offset": off_cola,
                            "cola_magia": "0x%04X" % magia})
            vistos.add(h)
    esperados = set(bancos) | set(srsts)
    assert vistos == esperados, "entradas de root.rdb no encontradas: %s" % [
        "0x%08X" % h for h in sorted(esperados - vistos)]
    tmp = destino + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(datos)
    os.replace(tmp, destino)
    return {"ruta": RDB_REL, "bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(),
            "cambios": cambios}


# ---------------------------------------------------------------------------
# mod.toml declarativo
# ---------------------------------------------------------------------------
def texto_mod(t: dict, md5_bin: str, md5_idx: str) -> str:
    L: list[str] = []
    add = L.append
    v1, v2 = VERSIONES
    add("# guion-h0-disco — GUION H0 (Prueba D) en la base 3.0.0.")
    add("# Generado por tools/h0/construir_guion_h0.py desde el dump del usuario:")
    add("#   * el contenedor son ediciones declarativas sobre la copia pristina;")
    add('#   * el audio (srst + fdata) y root.rdb son derivados y viven en audio/ (gitignored).')
    add("# Ningún texto del juego va aquí (D-020): solo ids, hashes y textos propios.")
    add('id = "guion-h0-disco"')
    add('version = "0.1.0"')
    add('name = "Guion H0 3.0.0: disco nuevo completo (ficha propia y cancion real en 2 versiones)"')
    add('authors = ["ContentReForm"]')
    add('description = "Disco de prueba H0 en 3.0.0: fila 54 de #1097, nombre y descripcion propios, '
        '2 versiones con la cancion real de Edu (cue 0xC0FFEE01 en #23 fila 619 y cue 0xC0FFEE02 en #23 fila 620), '
        'ordinal 75 en #537, una pista KA1A de cada version al final del srst 0x272c6efb y '
        '2 streams externos nuevos en el banco 0x3a160928."')
    add('license = "GPL-3.0-or-later"')
    add('game = ["3.0.0"]')
    add("mod_format = 1")
    add('title = "pokopia"')
    add('container_md5 = { "LD_C0_R.BIN" = "%s", "LI_C0_R.IDX" = "%s" }' % (md5_bin, md5_idx))
    add('contract = "1"')
    add("")
    add("# --- #1097 fila %d (plantilla vacía): clon de la fila %d con nameIndex/ordinal nuevos"
        % (FILA, DONANTE_FILA))
    nueva = bytearray(t["fila_donante"])
    struct.pack_into("<H", nueva, 34, NAME_INDEX)
    struct.pack_into("<H", nueva, 38, 256 * ORD + 6)
    nueva[39] = ORD
    add("")
    add("[[edits]]")
    add("table = %d" % ITEMS)
    add("row = %d" % FILA)
    add("offset = 0")
    add('type = "bytes"')
    add('expect = "%s"' % PLANTILLA.hex())
    add('value = "%s"' % bytes(nueva).hex())
    add('why = "fila %d de #1097 (plantilla vacia, 0x270F en +16 y +32) pasa a ser copia de la fila %d (disco donante: mismo icono y modelo) con +34 u16 nameIndex=%d, +38 u16 %d (=256*%d+6) y +39 u8=%d"'
        % (FILA, DONANTE_FILA, NAME_INDEX, 256 * ORD + 6, ORD, ORD))
    add('confidence = "verified"')
    add("")
    add("# --- #537 fila %d: ordinal del disco nuevo -> DOS versiones (filas %d y %d de #23) en las 3 listas"
        % (ORD, v1["cue_row"], v2["cue_row"]))
    fila_ord = struct.pack("<12H", v1["cue_row"], v2["cue_row"], 0,
                           v1["cue_row"], v2["cue_row"], 0,
                           v1["cue_row"], v2["cue_row"], 0, *COLA_ORD)
    add("")
    add("[[edits]]")
    add("table = %d" % ORDS)
    add("row = %d" % ORD)
    add("offset = 0")
    add('type = "bytes"')
    add('expect = "%s"' % (bytes(24).hex()))
    add('value = "%s"' % fila_ord.hex())
    add('why = "fila %d de #537 (ordinal) vacia: 3 listas de 3 u16 que apuntan a las filas %d y %d de #23 (dos versiones; el hueco 3 se deja a 0) y la cola (2,0,0) de los discos de 1 version. La lista 2 es la de filas de #23 (medido); las listas 1 y 3, como en el H0 de 1 version, reutilizan el mismo numero de fila (inference)"'
        % (ORD, v1["cue_row"], v2["cue_row"]))
    add('confidence = "inference"')
    for v in VERSIONES:
        add("")
        add("# --- #23 fila %d: cue de la version %d (%s)"
            % (v["cue_row"], v["n"], v["titulo"]))
        fila_cue = struct.pack("<IHHI", v["cue_id"], v["dur_s"], v["loop_s"], v["flags"])
        add("")
        add("[[edits]]")
        add("table = %d" % CUES)
        add("row = %d" % v["cue_row"])
        add("offset = 0")
        add('type = "bytes"')
        add('expect = "%s"' % FILA_CUE_VACIA.hex())
        add('value = "%s"' % fila_cue.hex())
        add('why = "fila %d de #23 (plantilla vacia 0,0,0,256): cue_id 0x%08X (%d), duracion %d s (ceil de la pista real), bucle %d s, flags 0x%03X (las de las filas de #23 cuyo cue_id vive en el banco 0x%08X)"'
            % (v["cue_row"], v["cue_id"], v["cue_id"], v["dur_s"], v["loop_s"], v["flags"], v["banco"]))
        add('confidence = "verified"')
    add("")
    add("# --- nombres #4914..#4922: id %d (= nameIndex+%d), slots del bloque de 6"
        % (TEXT_ID, TEXT_ID - NAME_INDEX))
    for i, lang in enumerate(LANGS):
        tabla = NOMBRES0 + i
        slots = SLOTS_POR_IDIOMA.get(lang, SLOTS_RESTO)
        for sl in slots:
            add("")
            add("[[text]]")
            add("table = %d" % tabla)
            add("id = %d" % TEXT_ID)
            add("slot = %d" % sl)
            add('expect_sha256 = "%s"' % VACIO_SHA)
            add('value = "%s"' % NOMBRE)
            add("why = \"nombre %s: #%d id %d (= nameIndex %d + 3), slot %d del bloque vacio 6*(%d-4)=%d..%d\""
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
        add('value = "%s"' % DESC)
        add("why = \"descripcion %s: #%d fila %d (la fila del textpool es el nameIndex); fila vacia, al escribir se le pone b=1\""
            % (lang, tabla, NAME_INDEX))
        add('confidence = "verified"')
    add("")
    add("# --- overlay: los ficheros derivados (no van en el repo; se generan en build)")
    add("")
    add("[[romfs]]")
    add('path = "%s"' % srst_rel(SRST_H0))
    add('file = "audio/%s"' % os.path.basename(srst_rel(SRST_H0)))
    add('why = "srst 0x%08x con las 2 pistas KA1A de la cancion real anadidas al final (v1 %s %d s, cue_id 0x%08X; v2 %s %d s, cue_id 0x%08X); sus 145 pistas del juego intactas"'
        % (SRST_H0, v1["titulo"], v1["dur_s"], v1["cue_id"], v2["titulo"], v2["dur_s"], v2["cue_id"]))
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
    return "\n".join(L)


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
    t["fila_donante"] = items[64 + 56 * DONANTE_FILA:64 + 56 * (DONANTE_FILA + 1)]
    assert t["fila_donante"][39] == 59, "la fila donante no tiene ordinal 59"
    assert ords[64 + 24 * ORD:64 + 24 * (ORD + 1)] == bytes(24), "#537 fila %d no esta vacia" % ORD
    cids = {_u32(cues, 64 + 12 * r) for r in range(1001)}
    for v in VERSIONES:
        assert cues[64 + 12 * v["cue_row"]:64 + 12 * (v["cue_row"] + 1)] == FILA_CUE_VACIA, \
            "#23 fila %d no es la plantilla vacia" % v["cue_row"]
        assert v["cue_id"] not in cids, "cue_id 0x%08X ya presente en #23" % v["cue_id"]
    assert len({v["cue_id"] for v in VERSIONES}) == len(VERSIONES)
    assert len({v["cue_row"] for v in VERSIONES}) == len(VERSIONES)
    assert len({v["banco_nombre"] for v in VERSIONES}) == len(VERSIONES)
    assert all(_u16(items, 64 + 56 * r + 34) != NAME_INDEX for r in range(6000)), \
        "nameIndex %d referenciado por otra fila" % NAME_INDEX

    def slots_nombre(i):
        blob = t["n%d" % (NOMBRES0 + i)]
        sp = registry.get(NOMBRES0 + i, "3.0.0")
        return blob[sp.pool_start:].split(b"\0")[:-1]

    for i in range(9):
        k = 6 * (TEXT_ID - 4)
        sl = slots_nombre(i)
        assert all(sl[k + j] == b"" for j in range(6)), \
            "bloque de nombre %d no vacio en idioma %d" % (TEXT_ID, i)
        blob = t["d%d" % (DESC0 + i)]
        tp = textpool.parse(DESC0 + i, blob)
        assert tp.slots(blob)[NAME_INDEX] == b"", "fila desc %d no vacia" % NAME_INDEX
    print("precondiciones OK: fila %d plantilla, #537[%d] vacia, #23[%s] libres, nameIndex %d libre en 9 nombres y 9 desc"
          % (FILA, ORD, ",".join(str(v["cue_row"]) for v in VERSIONES), NAME_INDEX))

    resumen: dict = {"romfs": romfs, "container_md5": {"LD_C0_R.BIN": md5_bin, "LI_C0_R.IDX": md5_idx},
                     "fila": FILA, "nameIndex": NAME_INDEX, "text_id": TEXT_ID, "ordinal": ORD,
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
                "n": v["n"], "titulo": v["titulo"], "cue_row": v["cue_row"],
                "cue_id": "0x%08X" % v["cue_id"], "dur_s": v["dur_s"], "loop_s": v["loop_s"],
                "flags": "0x%03X" % v["flags"], "banco": "0x%08X" % v["banco"],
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
    for i, (banco_hash, banco_nuevo) in enumerate(bancos_nuevos):
        ultimo = i == len(bancos_nuevos) - 1
        dst = (fdata_out + ".tmp") if ultimo else (fdata_out + ".paso%d.tmp" % (i + 1))
        res_inj = fdata.inject(cur, dst, banco_hash, banco_nuevo, route="slot")
        if cur != fdata_path:
            os.remove(cur)
        cur = dst
        for v in VERSIONES:
            if v["banco"] == banco_hash:
                resumen["version"][v["n"] - 1]["banco_info"]["fdata_inyectado"] = getattr(
                    res_inj, "as_dict", lambda: str(res_inj))()
        print("fdata: inyectado 0x%08x (route slot); salida %d B (%.1f s acumulados)"
              % (banco_hash, os.path.getsize(dst), time.time() - tb))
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
    res_rdb = root_rdb_derivado(romfs, rdb_out, bancos=bancos_rdb, srsts=srsts_rdb)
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
