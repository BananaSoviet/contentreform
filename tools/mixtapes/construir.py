"""GBSound Mixtapes 1.0 — núcleo del builder: elegir, armar y medir el `.pkmod`.

Reutiliza el mecanismo medido del H0 3.0.0 (`tools/h0/construir_guion_h0.py`,
`informes/t_fb09fd5c`): disco nuevo = fila plantilla de `#1097` clonada de un
disco donante, ordinal libre en `#537`, filas de cue libres en `#23` (una por
versión), nombre y Detalle en los textpool de 9 idiomas, y pistas propias
añadidas al final del `.srst 0x272c6efb` + par config/sonido en el banco
`0x3a160928` (`fdata.inject(route="slot")`) + `root.rdb` con los dos tamaños
que crecen.

Generaliza el H0 de 1 disco × 2 versiones a N discos × 1..3 versiones cada
uno, con el mismo número total de streams nuevos; el límite real es el hueco
medido del banco (25 streams) y la duración u16 de `#23` (65535 s). No crea
modelos ni iconos: la apariencia se hereda del disco donante elegido
(`+26` = su fila cabeza de familia). No toca los 58 discos vanilla.

Todo escribe SOLO en `out_dir` (y en el directorio de trabajo de audio);
el dump se lee en solo lectura.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(os.path.dirname(AQUI))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from pokopia import audio, fdata, snd, srst  # noqa: E402
from pokopia.tables import registry, textpool  # noqa: E402
from tools import rdb_names  # noqa: E402

from . import inventario as inv  # noqa: E402

SR = 48000
BITRATE = -5
MOD_ID_RE = re.compile(r"^[a-z][a-z0-9_-]{1,63}$")
LANGS = inv.LANGS
SLOTS_POR_IDIOMA = {"jp": (0,), "de": (0, 1, 2, 3, 4, 5)}
SLOTS_RESTO = (0, 2, 3, 5)
VACIO_SHA = hashlib.sha256(b"").hexdigest()


class BuilderError(ValueError):
    """Error de entrada/validación que se enseña al usuario tal cual."""


def _u32(d, o):
    return struct.unpack_from("<I", d, o)[0]


def _u16(d, o):
    return struct.unpack_from("<H", d, o)[0]


def sha256_archivo(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def md5_archivo(ruta):
    h = hashlib.md5()
    with open(ruta, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def cifra_nombre(txt, seed):
    """Inverso de `snd.decrypt_name` (LCG de MSVC; el seed es el audio_id)."""
    mul = getattr(snd, "LCG_MUL", 0x343FD)
    add = getattr(snd, "LCG_ADD", 0x269EC3)
    out = bytearray()
    for ch in txt.encode("ascii"):
        seed = (mul * seed + add) & 0xFFFFFFFF
        b = ch ^ ((seed >> 16) & 0xFF)
        if b == 0:
            raise BuilderError("el nombre cifrado del banco produce un 0 crudo: cambia el nombre")
        out.append(b)
    return bytes(out)


# ---------------------------------------------------------------------------
# Audio de entrada: cualquier archivo -> WAV PCM16 48 kHz estéreo
# ---------------------------------------------------------------------------
def preparar_wav(ruta, workdir):
    """Devuelve (wav_ok, sha256_fuente, info). Convierte con ffmpeg si hace falta."""
    if not os.path.isfile(ruta):
        raise BuilderError("no existe el archivo de música: %s" % ruta)
    sha = sha256_archivo(ruta)
    ext = os.path.splitext(ruta)[1].lower()
    info = {"origen": ruta, "sha256": sha, "bytes": os.path.getsize(ruta)}
    if ext == ".wav":
        try:
            canales, rate = audio.read_wav_channels(ruta)
            if rate == SR and len(canales) == 2:
                info.update({"wav": ruta, "channels": 2, "sample_rate": rate,
                             "num_samples": len(canales[0]),
                             "duration": round(len(canales[0]) / float(rate), 6)})
                return ruta, sha, info
        except Exception:  # noqa: BLE001 — WAV no PCM16/48k/estéreo: se convierte
            pass
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise BuilderError(
            "el archivo %s no es WAV PCM16 48 kHz estéreo y no hay ffmpeg en PATH "
            "para convertirlo (formatos admitidos sin ffmpeg: solo WAV PCM16 48 kHz estéreo)"
            % os.path.basename(ruta))
    os.makedirs(workdir, exist_ok=True)
    base = re.sub(r"[^A-Za-z0-9_.-]+", "_", os.path.splitext(os.path.basename(ruta))[0])[:40]
    dst = os.path.join(workdir, "%s_%s.wav" % (base, sha[:10]))
    orden = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", ruta,
             "-vn", "-ac", "2", "-ar", str(SR), "-c:a", "pcm_s16le",
             "-map_metadata", "-1", "-fflags", "+bitexact", dst]
    subprocess.run(orden, check=True)
    canales, rate = audio.read_wav_channels(dst)
    if rate != SR or len(canales) != 2:
        raise BuilderError("ffmpeg no dejó %s en 48 kHz estéreo (quedó %d Hz, %d ch)"
                           % (os.path.basename(dst), rate, len(canales)))
    info.update({"wav": dst, "channels": 2, "sample_rate": rate,
                 "num_samples": len(canales[0]),
                 "duration": round(len(canales[0]) / float(rate), 6)})
    return dst, sha, info


# ---------------------------------------------------------------------------
# Edits: #1097, #537, #23, textos
# ---------------------------------------------------------------------------
def _toml_str(s):
    return json.dumps(s, ensure_ascii=False)


def _editar_texto(lineas, *, tabla, tid, slot, value, why):
    lineas += ["", "[[text]]", "table = %d" % tabla, "id = %d" % tid,
               "slot = %d" % slot, 'expect_sha256 = "%s"' % VACIO_SHA,
               "value = %s" % _toml_str(value),
               "why = %s" % _toml_str(why), 'confidence = "verified"']


def _editar_bytes(lineas, *, tabla, row, expect, value, why, confidence="verified"):
    lineas += ["", "[[edits]]", "table = %d" % tabla, "row = %d" % row,
               "offset = 0", 'type = "bytes"',
               'expect = "%s"' % expect, 'value = "%s"' % value,
               "why = %s" % _toml_str(why), 'confidence = "%s"' % confidence]


def _texto_mod(*, mod_id, mod_name, version, authors, descripcion, license,
               md5_bin, md5_idx, discos_res, bloques):
    L = []
    add = L.append
    add("# GBSound Mixtapes 1.0 — pack de discos nuevos generado por el builder")
    add("# (tools/mixtapes) desde el dump del usuario, base 3.0.0.")
    add("# ediciones declarativas sobre una copia del contenedor + overlays derivados")
    add("# del audio (srst, fdata, root.rdb). Ningún asset del juego va dentro del repo.")
    add('id = "%s"' % mod_id)
    add('version = "%s"' % version)
    add("name = %s" % _toml_str(mod_name))
    add("authors = [%s]" % ", ".join(_toml_str(a) for a in authors))
    add("description = %s" % _toml_str(descripcion))
    add('license = "%s"' % license)
    add('game = ["3.0.0"]')
    add("mod_format = 1")
    add('title = "pokopia"')
    add('container_md5 = { "LD_C0_R.BIN" = "%s", "LI_C0_R.IDX" = "%s" }'
        % (md5_bin, md5_idx))
    add('contract = "1"')
    L += bloques
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Construcción
# ---------------------------------------------------------------------------
def construir(romfs, discos, out_dir, *, mod_id="gbsound-mixtapes-pack",
              mod_name="GBSound Mixtapes 1.0 — pack propio", version="0.1.0",
              authors=("Edu",), descripcion="", license="GPL-3.0-or-later",
              log=print, work_dir=None, saltar_audio=False):
    """Construye la carpeta de mod (mod.toml + audio/ + construccion.json).

    `discos`: lista de {nombre, descripcion, apariencia (fila cabeza), versiones:
    [{titulo, ruta}]} — 1..3 versiones por disco, 1..N discos, total ≤ 25.
    Devuelve el resumen (dict) y deja la carpeta en `out_dir`.
    """
    t0 = time.time()
    if not MOD_ID_RE.match(mod_id or ""):
        raise BuilderError("id de mod inválido (%r): 2-64 caracteres, empieza por "
                           "letra minúscula, solo a-z 0-9 _ -" % (mod_id,))
    if not discos:
        raise BuilderError("hace falta al menos un disco nuevo")
    romfs = os.path.abspath(romfs)
    out_dir = os.path.abspath(out_dir)
    work = os.path.abspath(work_dir or os.path.join(out_dir, "entrada"))
    os.makedirs(os.path.join(out_dir, "audio"), exist_ok=True)
    os.makedirs(work, exist_ok=True)
    log("romfs: %s" % romfs)
    log("salida: %s" % out_dir)

    t = inv.cargar(romfs)
    md5_bin, md5_idx = t.md5["LD_C0_R.BIN"], t.md5["LI_C0_R.IDX"]
    log("contenedor: LD %s  LI %s  (%d discos vanilla)" % (md5_bin, md5_idx, len(t.discs)))

    items, ords, cues = t.blobs[inv.ITEMS], t.blobs[inv.ORDS], t.blobs[inv.CUES]
    cap = t.capacidad()

    # --- validación de la entrada ------------------------------------------
    total_versiones = 0
    nombres_vistos = set()
    for i, d in enumerate(discos):
        nom = (d.get("nombre") or "").strip()
        desc = (d.get("descripcion") or "").strip()
        if not nom:
            raise BuilderError("disco %d: falta el nombre" % (i + 1))
        if not desc:
            raise BuilderError("disco %d (%s): falta la descripción (Detalle)" % (i + 1, nom))
        if "\x00" in nom or "\x00" in desc:
            raise BuilderError("disco %d: el nombre o la descripción llevan un byte nulo" % (i + 1))
        if len(nom) > 120 or len(desc) > 600:
            raise BuilderError("disco %d: nombre ≤120 y descripción ≤600 caracteres" % (i + 1))
        if nom in nombres_vistos:
            raise BuilderError("nombre de disco repetido: %r" % nom)
        nombres_vistos.add(nom)
        ap = d.get("apariencia")
        if ap is None:
            raise BuilderError("disco %d (%s): falta la apariencia (fila de icono/modelo)" % (i + 1, nom))
        ap = int(ap)
        if ap not in t.apariencias or not t.apariencias[ap].discos:
            raise BuilderError("disco %d: apariencia %r no es una de las usadas por los "
                               "discos vanilla (disponibles: %s)"
                               % (i + 1, ap, sorted(a.head_row for a in t.apariencias_usadas())))
        vs = d.get("versiones") or []
        if not (1 <= len(vs) <= 3):
            raise BuilderError("disco %d (%s): 1..3 versiones/canciones por disco (diste %d). "
                               "El hueco de #537 tiene 3 listas de 3 cue rows." % (i + 1, nom, len(vs)))
        shas = set()
        for j, v in enumerate(vs):
            if not (v.get("ruta") or "").strip():
                raise BuilderError("disco %d (%s) versión %d: falta el archivo de música"
                                   % (i + 1, nom, j + 1))
        total_versiones += len(vs)
    if total_versiones > inv.MAX_VERSIONES:
        raise BuilderError(
            "demasiadas pistas nuevas: %d. El hueco medido del banco 0x%08X (ranura de "
            "%d B comprimidos en 0x05d525ae.fdata) solo admite %d streams nuevos; "
            "hacen falta %d. Sube menos canciones o reparte en otro pack (deuda del kit: "
            "ampliar el banco exigiría mover entradas del .fdata, que invalida root.rdb)."
            % (total_versiones, inv.BANCO, 19180, inv.MAX_VERSIONES,
               total_versiones - inv.MAX_VERSIONES))
    if len(discos) > 10:
        log("AVISO: %d discos nuevos (>10). El criterio 1 de P2 pide ofrecer la lista de "
            "discos del juego para quitar (sin los estáticos de la balda). Esa retirada es "
            "H3 y no está implementada en el builder 1.0: este paquete solo AÑADE discos."
            % len(discos))

    # --- asignación de recursos libres -------------------------------------
    filas = [r for r in range(6000)
             if items[64 + 56 * r:64 + 56 * (r + 1)] == inv.PLANTILLA]
    ords_libres = [r for r in range(201) if r not in t.ord_rows]
    cue_libres = [r for r in range(1001)
                  if cues[64 + 12 * r:64 + 12 * (r + 1)] == inv.FILA_CUE_VACIA]
    usados_ni = {_u16(items, 64 + 56 * r + 34) for r in range(6000)}
    slots_nombre = []
    desc_slots = []
    for i in range(9):
        sp = registry.get(inv.NOMBRES0 + i, "3.0.0")
        slots_nombre.append(t.blobs[inv.NOMBRES0 + i][sp.pool_start:].split(b"\0"))
        desc_slots.append(textpool.parse(inv.DESC0 + i, t.blobs[inv.DESC0 + i]).slots(
            t.blobs[inv.DESC0 + i]))
    ni_libres = []
    for ni in range(4000):
        if ni in usados_ni:
            continue
        k = 6 * ((ni + 3) - 4)
        if any(k + j >= len(s) or s[k + j] != b"" for s in slots_nombre for j in range(6)):
            continue
        if any(ni >= len(s) or s[ni] != b"" for s in desc_slots):
            continue
        ni_libres.append(ni)
    if len(filas) < len(discos) or len(ords_libres) < len(discos):
        raise BuilderError("no hay filas/ordinales libres suficientes para %d discos" % len(discos))
    if len(cue_libres) < total_versiones:
        raise BuilderError("no hay filas de #23 libres suficientes: %d para %d pistas"
                           % (len(cue_libres), total_versiones))
    if len(ni_libres) < len(discos):
        raise BuilderError("no hay nameIndex libres suficientes: %d para %d discos"
                           % (len(ni_libres), len(discos)))

    cids_usados = {_u32(cues, 64 + 12 * r) for r in range(1001)}
    cids_usados.discard(0)
    siguiente_cid = 0xC0FFEE00

    def nuevo_cue_id():
        nonlocal siguiente_cid
        for _ in range(1 << 20):
            siguiente_cid += 1
            cid = siguiente_cid & 0xFFFFFFFF
            if cid and cid not in cids_usados:
                cids_usados.add(cid)
                return cid
        raise BuilderError("sin cue_id libres")

    # --- audio: convertir todo primero --------------------------------------
    log("— preparando %d pista(s) de audio" % total_versiones)
    audios = []  # por disco: lista de dicts con wav/dur/sha
    shas_vistos = {}
    for i, d in enumerate(discos):
        lista = []
        for j, v in enumerate(d["versiones"]):
            if saltar_audio and not v.get("ruta"):
                raise BuilderError("saltar_audio exige que las pistas traigan 'prep'")
            prep = v.get("prep")
            if saltar_audio and prep:
                lista.append(prep)
                continue
            wav_ruta, sha, info = preparar_wav(v["ruta"], work)
            if sha in shas_vistos:
                raise BuilderError("canción repetida: %s ya está en %s"
                                   % (os.path.basename(v["ruta"]), shas_vistos[sha]))
            shas_vistos[sha] = "%s (%s)" % (d["nombre"], v.get("titulo") or os.path.basename(v["ruta"]))
            dur_s = int(math.ceil(info["num_samples"] / float(info["sample_rate"])))
            if dur_s > inv.DUR_MAX_S:
                raise BuilderError(
                    "la canción %s dura %d s (%s) y la columna dur de #23 es u16: "
                    "máximo %d s (~18 h 12 min)" % (os.path.basename(v["ruta"]), dur_s,
                                                    _fmt_dur(dur_s), inv.DUR_MAX_S))
            if dur_s <= 0:
                raise BuilderError("la canción %s dura 0 s" % v["ruta"])
            info = dict(info)
            info.update({"titulo": v.get("titulo") or os.path.splitext(os.path.basename(v["ruta"]))[0],
                         "dur_s": dur_s, "loop_s": 0})
            log("  disco %d (%s) v%d: %s -> %s  %.3f s (%d s en #23) %d B %d Hz %d ch"
                % (i + 1, d["nombre"], j + 1, os.path.basename(v["ruta"]),
                   _fmt_dur(dur_s), info["duration"], dur_s, info["bytes"],
                   info["sample_rate"], info["channels"]))
            lista.append(info)
        audios.append(lista)

    # --- planes por disco ----------------------------------------------------
    plan = []
    for i, d in enumerate(discos):
        ap = int(d["apariencia"])
        donor = next(x for x in t.discs if x.head_row == ap)
        fila = filas[i]
        ordinal = ords_libres[i]
        ni = ni_libres[i]
        plan.append({"i": i, "nombre": d["nombre"].strip(), "descripcion": d["descripcion"].strip(),
                     "apariencia": ap, "donante_fila": donor.row, "donante_ord": donor.ordinal,
                     "fila": fila, "ordinal": ordinal, "name_index": ni, "text_id": ni + 3,
                     "donor_tail": donor.tail, "versiones": []})

    # --- pistas: cue_id, cue_row, plano del srst ----------------------------
    protegidos = frozenset(c for c in
                           (_u32(cues, 64 + 12 * r) for r in range(1001)) if c)
    orden_pistas = []  # (plan, version_idx, audio, cue_row, cue_id)
    cue_iter = iter(cue_libres)
    for p in plan:
        for j, a in enumerate(audios[p["i"]]):
            cid = nuevo_cue_id()
            cr = next(cue_iter)
            p["versiones"].append({"n": j + 1, "titulo": a["titulo"], "cuando": a, "cue_id": cid,
                                   "cue_row": cr, "dur_s": a["dur_s"], "loop_s": 0,
                                   "flags": 0x100})
            orden_pistas.append((p, j, a, cr, cid))
    pos_pista = 0
    for p in plan:
        for v in p["versiones"]:
            v["banco_nombre"] = _nombre_banco(p["i"], v["n"], pos_pista)
            pos_pista += 1
    log("— plan: %d disco(s), %d pista(s)" % (len(plan), len(orden_pistas)))

    # --- 1. srst: añadir todas las pistas al final ---------------------------
    resumen = {"romfs": romfs, "container_md5": {"LD_C0_R.BIN": md5_bin, "LI_C0_R.IDX": md5_idx},
               "mod": {"id": mod_id, "name": mod_name, "version": version},
               "discos": plan, "entrada": [a for lista in audios for a in lista]}
    srst_rel = inv.DATA_REL + "0x%08x.file" % inv.SRST
    origen_srst = os.path.join(romfs, srst_rel)
    destino_srst = os.path.join(out_dir, "audio", os.path.basename(srst_rel))
    if not saltar_audio:
        s0, datos = srst.read(origen_srst)
        ids_antes = [tr.sound_id for tr in s0.tracks]
        cur = datos
        tracks = {}
        for (p, j, a, cr, cid) in orden_pistas:
            if cid in ids_antes:
                raise BuilderError("cue_id 0x%08X ya existe en el srst" % cid)
            canales, rate = audio.read_wav_channels(a["wav"])
            ts = time.time()
            plano = srst.new_track_plano(canales, sample_rate=SR, bitrate_mode=BITRATE, loop_start=0)
            cur = srst.add_track(cur, sound_id=cid, plano=plano, cue_ids=protegidos)
            log("  pista %d/%d (disco %d %s v%d) codificada en %.1f s"
                % (len(tracks) + 1, len(orden_pistas), p["i"] + 1, p["nombre"], j + 1,
                   time.time() - ts))
            tracks[cid] = (p, j, a, cr)
        s1 = srst.parse(cur)
        if len(s1.tracks) != len(ids_antes) + len(orden_pistas):
            raise BuilderError("srst: pistas %d y esperaba %d"
                               % (len(s1.tracks), len(ids_antes) + len(orden_pistas)))
        if [tr.sound_id for tr in s1.tracks[:len(ids_antes)]] != ids_antes:
            raise BuilderError("srst: las pistas previas cambiaron de orden")
        h0 = s0.prefix + s0.tracks[0].chunk_offset
        if cur[h0:len(datos)] != datos[h0:]:
            raise BuilderError("srst: las pistas previas no quedan intactas")
        tmp = destino_srst + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(cur)
        os.replace(tmp, destino_srst)
        del cur, s0, datos
        s1 = srst.parse(open(destino_srst, "rb").read())
        for cid, (p, j, a, cr) in tracks.items():
            tr = next(x for x in s1.tracks if x.sound_id == cid)
            dur = tr.num_samples / float(tr.sample_rate)
            if int(math.ceil(dur)) != a["dur_s"]:
                raise BuilderError("pista 0x%08X: dur %d s y mide %.6f s" % (cid, a["dur_s"], dur))
            # completar la versión con la pista real
            for v in p["versiones"]:
                if v["cue_id"] == cid:
                    v["srst"] = {"index": tr.index, "data_offset": tr.data_offset,
                                 "data_size": tr.data_size, "cipher_size": tr.cipher_size,
                                 "channels": tr.channels, "sample_rate": tr.sample_rate,
                                 "num_samples": tr.num_samples, "loop_start": tr.loop_start}
        resumen["srst"] = {"ruta": srst_rel, "bytes": os.path.getsize(destino_srst),
                           "sha256": sha256_archivo(destino_srst),
                           "pistas_antes": len(ids_antes), "pistas_despues": len(s1.tracks)}
        log("srst %s: %d -> %d pistas, %d B"
            % (os.path.basename(srst_rel), len(ids_antes), len(s1.tracks),
               os.path.getsize(destino_srst)))

    # --- 2. fdata: clonar cfg+sound por pista en el banco 0x3a160928 --------
    fd_path = os.path.join(romfs, inv.FDATA_REL)
    fd_out = os.path.join(out_dir, "audio", os.path.basename(inv.FDATA_REL))
    if not saltar_audio:
        banco_nuevo, info_b = _banco_con_streams(fd_path, inv.BANCO, plan, orden_pistas, log)
        res_inj = fdata.inject(fd_path, fd_out + ".tmp", inv.BANCO, banco_nuevo, route="slot")
        os.replace(fd_out + ".tmp", fd_out)
        leido = fdata.read_entry_from(fd_out, fdata.find_entry(fd_out, inv.BANCO))
        if leido != banco_nuevo:
            raise BuilderError("el banco 0x%08X leído del fdata derivado no coincide" % inv.BANCO)
        resumen["banco"] = info_b
        resumen["fdata"] = {"ruta": inv.FDATA_REL, "bytes": os.path.getsize(fd_out),
                            "sha256": sha256_archivo(fd_out),
                            "inyeccion": {"route": res_inj.route,
                                          "entry_size": res_inj.entry_size,
                                          "compressed_size": res_inj.compressed_size}}
        log("fdata %s: %d B, banco 0x%08X %d -> %d B (streams %d -> %d, chunks %d -> %d)"
            % (os.path.basename(inv.FDATA_REL), os.path.getsize(fd_out), inv.BANCO,
               info_b["bytes_antes"], info_b["bytes_despues"], info_b["streams_antes"],
               info_b["streams_despues"], info_b["chunks_antes"], info_b["chunks_despues"]))

    # --- 3. root.rdb ---------------------------------------------------------
    if not saltar_audio:
        tr_srst = os.path.getsize(destino_srst)
        cab = open(destino_srst, "rb").read(32)
        if cab[:8] != b"IDRK0000":
            raise BuilderError("el srst derivado no empieza por IDRK0000")
        tr_payload = struct.unpack_from("<Q", cab, 24)[0]
        if tr_payload != tr_srst - 56:
            raise BuilderError("tamaño del payload del srst: %d vs %d" % (tr_payload, tr_srst - 56))
        ori = os.path.getsize(origen_srst)
        res_rdb = root_rdb_derivado(
            romfs, os.path.join(out_dir, "audio", "root.rdb"),
            bancos={inv.BANCO: (resumen["banco"]["bytes_antes"], resumen["banco"]["bytes_despues"])},
            srsts={inv.SRST: (ori - 56, tr_payload, ori, tr_srst)})
        resumen["root_rdb"] = res_rdb
        log("root.rdb: %d B (%d entradas al día)"
            % (res_rdb["bytes"], len(res_rdb["cambios"])))

    # --- 4. ediciones del contenedor + textos --------------------------------
    bloques = []
    for p in plan:
        donor_fila = t.blobs[inv.ITEMS][64 + 56 * p["donante_fila"]:64 + 56 * (p["donante_fila"] + 1)]
        nueva = bytearray(donor_fila)
        struct.pack_into("<H", nueva, 34, p["name_index"])
        struct.pack_into("<H", nueva, 38, 256 * p["ordinal"] + 6)
        nueva[39] = p["ordinal"]
        _editar_bytes(
            bloques, tabla=inv.ITEMS, row=p["fila"], expect=inv.PLANTILLA.hex(),
            value=bytes(nueva).hex(),
            why=("fila %d de #1097 (plantilla vacía) = clon de la fila %d (donante de la "
                 "apariencia %d: mismo icono/modelo) con +34 nameIndex=%d, +38=%d (=256*%d+6), "
                 "+39=%d" % (p["fila"], p["donante_fila"], p["apariencia"], p["name_index"],
                             256 * p["ordinal"] + 6, p["ordinal"], p["ordinal"])))
        grupos = []
        for _ in range(3):
            crows = [v["cue_row"] for v in p["versiones"]] + [0] * (3 - len(p["versiones"]))
            grupos += crows
        fila_ord = struct.pack("<12H", *grupos, *p["donor_tail"])
        _editar_bytes(
            bloques, tabla=inv.ORDS, row=p["ordinal"], expect=bytes(24).hex(),
            value=fila_ord.hex(),
            why=("fila %d de #537 (ordinal): 3 listas de 3 u16 con las filas de #23 de las "
                 "versiones (huecos a 0) y cola %s copiada del donante (fila %d); las listas "
                 "1 y 3 repiten el mismo número de fila que la 2, como el H0"
                 % (p["ordinal"], list(p["donor_tail"]), p["donante_ord"])),
            confidence="inference")
        for v in p["versiones"]:
            fila_cue = struct.pack("<IHHI", v["cue_id"], v["dur_s"], v["loop_s"], v["flags"])
            _editar_bytes(
                bloques, tabla=inv.CUES, row=v["cue_row"], expect=inv.FILA_CUE_VACIA.hex(),
                value=fila_cue.hex(),
                why=("fila %d de #23 (plantilla vacía 0,0,0,256): cue_id 0x%08X (%d), duración "
                     "%d s (ceil de la pista), bucle 0, flags 0x%03X (%s)"
                     % (v["cue_row"], v["cue_id"], v["cue_id"], v["dur_s"], v["flags"],
                        v["titulo"])))
        # nombres: #4914..#4922 id nameIndex+3, slots del bloque de 6
        for li, lang in enumerate(LANGS):
            tabla = inv.NOMBRES0 + li
            for sl in SLOTS_POR_IDIOMA.get(lang, SLOTS_RESTO):
                _editar_texto(bloques, tabla=tabla, tid=p["text_id"], slot=sl, value=p["nombre"],
                              why=("nombre %s: #%d id %d (= nameIndex %d + 3), slot %d"
                                   % (lang, tabla, p["text_id"], p["name_index"], sl)))
        for li, lang in enumerate(LANGS):
            tabla = inv.DESC0 + li
            _editar_texto(bloques, tabla=tabla, tid=p["name_index"], slot=0, value=p["descripcion"],
                          why=("descripción %s: #%d fila %d (= nameIndex)"
                               % (lang, tabla, p["name_index"])))
    if not saltar_audio:
        bloques += ["", "# --- overlays de audio derivados (se generan desde el dump; no van al repo)",
                    "", "[[romfs]]", 'path = "%s"' % srst_rel,
                    'file = "audio/%s"' % os.path.basename(srst_rel),
                    "why = %s" % _toml_str("srst 0x%08x con las %d pistas nuevas al final; sus %d pistas vanilla intactas"
                                           % (inv.SRST, len(orden_pistas),
                                              resumen["srst"]["pistas_antes"])),
                    "", "[[romfs]]", 'path = "%s"' % inv.FDATA_REL,
                    'file = "audio/%s"' % os.path.basename(inv.FDATA_REL),
                    "why = %s" % _toml_str("fdata 0x05d525ae con el banco 0x%08x reescrito en su ranura (route slot): "
                                           "sus %d streams + %d nuevos" % (inv.BANCO,
                                                                           resumen["banco"]["streams_antes"],
                                                                           len(orden_pistas))),
                    "", "[[romfs]]", 'path = "%s"' % inv.RDB_REL,
                    'file = "audio/root.rdb"',
                    "why = %s" % _toml_str("root.rdb del dump con file_size del banco 0x%08x y "
                                           "file_size+size_in_container del srst 0x%08x" % (inv.BANCO, inv.SRST))]

    if not descripcion:
        descripcion = ("Pack de %d disco(s) nuevo(s) creado con GBSound Mixtapes 1.0: %s"
                       % (len(plan), ", ".join(p["nombre"] for p in plan)))
    toml_txt = _texto_mod(mod_id=mod_id, mod_name=mod_name, version=version, authors=authors,
                          descripcion=descripcion, license=license, md5_bin=md5_bin,
                          md5_idx=md5_idx, discos_res=plan, bloques=bloques)
    with open(os.path.join(out_dir, "mod.toml"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(toml_txt + "\n")
    resumen["mod_toml"] = {"bytes": len(toml_txt.encode("utf-8")),
                           "sha256": hashlib.sha256(toml_txt.encode("utf-8")).hexdigest()}
    resumen["total_s"] = round(time.time() - t0, 1)
    with open(os.path.join(out_dir, "construccion.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(resumen, fh, indent=2, ensure_ascii=False, default=str)
        fh.write("\n")
    log("mod.toml: %d B ; construccion.json escrito ; total %.1f s"
        % (len(toml_txt.encode("utf-8")), time.time() - t0))
    return resumen


def root_rdb_derivado(romfs, destino, *, bancos, srsts):
    """`root.rdb` del dump con los tamanos de los ficheros que crecen.

    Copia de la receta de `tools/h0/construir_guion_h0.py` (misma logica):
    `bancos`: {hash: (file_size_antes, file_size_despues)} (entradas srsa:
    solo cambia `file_size`; route slot no mueve el layout del .fdata).
    `srsts`: {hash: (payload_antes, payload_despues, full_antes, full_despues)}
    (entradas srst con cola External 0x0c01: `file_size` y `size_in_container`).
    """
    origen = os.path.join(romfs, inv.RDB_REL)
    datos = bytearray(open(origen, "rb").read())
    cambios = []
    vistos = set()
    for e in rdb_names.iter_entries(origen):
        h = e.name_hash
        if h in bancos:
            antes, despues = bancos[h]
            if e.file_size != antes:
                raise BuilderError("file_size del banco 0x%08X en rdb: %d (esperaba %d)"
                                   % (h, e.file_size, antes))
            struct.pack_into("<Q", datos, e.offset + 24, despues)
            cambios.append({"name_hash": "0x%08X" % h, "campo": "file_size",
                            "antes": antes, "despues": despues, "entry_offset": e.offset})
            vistos.add(h)
        elif h in srsts:
            payload_antes, payload_despues, full_antes, full_despues = srsts[h]
            base = e.offset + e.entry_size - 13
            magia = struct.unpack_from("<H", datos, base)[0]
            off_cola, size_cola = struct.unpack_from("<II", datos, base + 2)
            if magia != 0x0C01:
                raise BuilderError("cola del srst 0x%08X en rdb no es External: 0x%04x" % (h, magia))
            if (e.file_size, size_cola) != (payload_antes, full_antes):
                raise BuilderError("tamanos del srst 0x%08X en rdb inesperados: %d / %d"
                                   % (h, e.file_size, size_cola))
            struct.pack_into("<Q", datos, e.offset + 24, payload_despues)
            struct.pack_into("<I", datos, base + 6, full_despues)
            cambios.append({"name_hash": "0x%08X" % h, "campo": "file_size+size_in_container",
                            "antes": [payload_antes, full_antes],
                            "despues": [payload_despues, full_despues],
                            "entry_offset": e.offset, "cola_offset": off_cola,
                            "cola_magia": "0x%04X" % magia})
            vistos.add(h)
    esperados = set(bancos) | set(srsts)
    if vistos != esperados:
        raise BuilderError("entradas de root.rdb no encontradas: %s"
                           % ["0x%08X" % h for h in sorted(esperados - vistos)])
    tmp = destino + ".tmp"
    with open(tmp, "wb") as fh:
        fh.write(datos)
    os.replace(tmp, destino)
    return {"ruta": inv.RDB_REL, "bytes": len(datos), "sha256": hashlib.sha256(datos).hexdigest(),
            "cambios": cambios}


def _fmt_dur(seg):
    seg = int(seg)
    return "%d:%02d:%02d" % (seg // 3600, (seg % 3600) // 60, seg % 60)


def _nombre_banco(disc_i, ver_n, pos):
    """Nombre ASCII de 22 caracteres (el campo del stream deja 23 con el NUL; H0 usó 22)."""
    base = "GBS_MIX_D%02dV%d_%03d" % (disc_i + 1, ver_n, pos)
    base = base[:22]
    return base + "x" * (22 - len(base))


def _banco_con_streams(fdata_path, banco_hash, plan, orden_pistas, log):
    """Banco `banco_hash` + un par config+sonido por pista (clon del donante externo)."""
    ent = fdata.find_entry(fdata_path, banco_hash)
    banco = fdata.read_entry_from(fdata_path, ent)
    b = snd.parse(banco)
    antes_n = (len(b.streams), len(b.chunks))
    bodies = [banco[c.offset:c.end] for c in b.chunks]
    streams_nuevos = []
    for (p, j, a, cr, cid) in orden_pistas:
        v = p["versiones"][j]
        donor = next(s for s in b.streams if s.sound_id == inv.DONANTE_SID)
        if not (donor.external and donor.chunk_size == 0x90):
            raise BuilderError("donante del banco no es externo/0x90")
        hoff_rel = donor.header_offset - donor.chunk_offset
        if hoff_rel != 0x38 or len(donor.name) != 21:
            raise BuilderError("forma del donante inesperada (hoff_rel %d, name %r)"
                               % (hoff_rel, donor.name))
        sc = bytearray(banco[donor.chunk_offset:donor.chunk_offset + donor.chunk_size])
        if sc[:4] != bytes.fromhex("c5cccb70") or _u32(sc, 0x18) != 0x1C:
            raise BuilderError("cabecera del chunk de sonido del donante inesperada")
        struct.pack_into("<I", sc, 0x08, cid)
        nombre_cifrado = cifra_nombre(v["banco_nombre"], b.audio_id)
        if len(nombre_cifrado) != 22 or sc[0x1C + 22] != 0:
            raise BuilderError("nombre de banco cifrado de longitud inesperada (%d)"
                               % len(nombre_cifrado))
        if snd.decrypt_name(nombre_cifrado, b.audio_id) != v["banco_nombre"]:
            raise BuilderError("roundtrip del nombre de banco fallido")
        sc[0x1C:0x1C + 22] = nombre_cifrado
        tr = v.get("srst") or {}
        if not tr:
            raise BuilderError("falta la pista del srst para la versión (saltar_audio no soporta construir banco)")
        struct.pack_into("<I", sc, hoff_rel + 0x0C, tr["channels"])
        struct.pack_into("<I", sc, hoff_rel + 0x18, tr["sample_rate"])
        struct.pack_into("<I", sc, hoff_rel + 0x1C, tr["num_samples"])
        struct.pack_into("<i", sc, hoff_rel + 0x20, 0)
        struct.pack_into("<I", sc, hoff_rel + 0x24, tr["loop_start"])
        struct.pack_into("<I", sc, hoff_rel + 0x34, tr["data_offset"])
        struct.pack_into("<I", sc, hoff_rel + 0x38, tr["data_size"])
        struct.pack_into("<I", sc, hoff_rel + 0x48, tr["cipher_size"])
        cfg = next((c for c in b.chunks if c.type == 0xBD888C36
                    and _u32(banco, c.offset + 8) == inv.DONANTE_SID), None)
        if cfg is None:
            raise BuilderError("no encuentro el chunk de configuración del donante")
        cc = bytearray(banco[cfg.offset:cfg.end])
        pat = struct.pack("<I", inv.DONANTE_SID)
        pos = [k for k in range(len(cc) - 3) if cc[k:k + 4] == pat]
        if len(pos) != 2 or pos[0] != 8:
            raise BuilderError("ocurrencias del id del donante en el chunk config: %s" % pos)
        for k in pos:
            cc[k:k + 4] = struct.pack("<I", cid)
        bodies += [bytes(cc), bytes(sc)]
        streams_nuevos.append(cid)
    banco_nuevo = snd.assemble(banco, bodies)
    b2 = snd.parse(banco_nuevo)
    if (len(b2.streams), len(b2.chunks)) != (antes_n[0] + len(orden_pistas),
                                             antes_n[1] + 2 * len(orden_pistas)):
        raise BuilderError("el banco nuevo no tiene los streams/chunks esperados")
    for cid in streams_nuevos:
        s = next(x for x in b2.streams if x.sound_id == cid)
        if not s.external:
            raise BuilderError("stream 0x%08X nuevo no es externo" % cid)
    # la ranura: cuántos B comprimidos ocupa (nivel de zlib por defecto)
    log("banco 0x%08X: %d B -> %d B, streams %d -> %d, chunks %d -> %d"
        % (banco_hash, len(banco), len(banco_nuevo), antes_n[0], len(b2.streams),
           antes_n[1], len(b2.chunks)))
    info = {"name_hash": "0x%08X" % banco_hash, "bytes_antes": len(banco),
            "bytes_despues": len(banco_nuevo), "sha12_original": hashlib.sha256(banco).hexdigest()[:12],
            "streams_antes": antes_n[0], "streams_despues": len(b2.streams),
            "chunks_antes": antes_n[1], "chunks_despues": len(b2.chunks),
            "streams_nuevos": [{"sound_id": "0x%08X" % cid,
                                "name": v["banco_nombre"],
                                "data_offset": v["srst"]["data_offset"],
                                "data_size": v["srst"]["data_size"]}
                               for (p, j, a, cr, cid) in orden_pistas
                               for v in [p["versiones"][j]]]}
    return banco_nuevo, info


def compilar_pkmod(carpeta, romfs, out_dir, *, work=None, log=print):
    """Carpeta de mod -> `.pkmod` (ZIP clásico) con el compilador del kit."""
    from pokopia.mod.compile_payload import compilar  # noqa: PLC0415
    os.makedirs(out_dir, exist_ok=True)
    res = compilar(carpeta, salida=out_dir, container_dir=romfs, work=work, keep_work=False, img=None)
    pkg = res["package"] if isinstance(res, dict) else getattr(res, "package", None)
    log("pkmod: %s" % pkg)
    return res


if __name__ == "__main__":  # CLI mínima para pruebas
    import argparse

    ap = argparse.ArgumentParser(description="GBSound Mixtapes builder — núcleo")
    ap.add_argument("romfs")
    ap.add_argument("out")
    ap.add_argument("--proyecto", required=True, help="JSON de proyecto (o lo genera la GUI)")
    ap.add_argument("--saltar-audio", action="store_true")
    a = ap.parse_args()
    proy = json.load(open(a.proyecto, encoding="utf-8"))
    r = construir(a.romfs, proy["discos"], a.out,
                  mod_id=proy.get("mod_id", "gbsound-mixtapes-pack"),
                  mod_name=proy.get("mod_name", "GBSound Mixtapes 1.0 — pack propio"),
                  version=proy.get("version", "0.1.0"),
                  authors=proy.get("authors", ["Edu"]),
                  descripcion=proy.get("descripcion", ""),
                  saltar_audio=a.saltar_audio)
    print("OK:", r["mod_toml"]["bytes"], "B de mod.toml")
