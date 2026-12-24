#!/usr/bin/env python3
"""Banco de t_4f482591: varios packs GBSound a la vez (biblioteca + Modtopia).

Subcomandos:
  inputs     crea los WAV sinteticos y los proyectos de los packs A y B
  build Q    construye y empaqueta: Q = a | b (pack suelto) | bib (biblioteca A+B)
  mtcli      ensena a Modtopia 0.12.3 (CLI compilado) los .pkmod y sus mods
  verificar  comprobaciones en frio sobre los .pkmod construidos
  todo       inputs + builds que falten + verificar + mtcli

Todo se escribe bajo `build/t_4f482591-demo` del kit (copia de trabajo) y las
evidencias bajo `evidencia/` del workspace de la tarjeta. El dump se lee, no se toca.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import time
import tomllib
import wave
import zipfile

KIT = "C:/Proyectos/dev/contentreform-kit"
WS = os.path.dirname(os.path.abspath(__file__))
ROMFS = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
DEMO = KIT + "/build/t_4f482591-demo"
EV = WS + "/evidencia"
PY = sys.executable
MTCLI = os.environ.get("MTCLI") or (WS + "/build/mtcli/modtopia.exe")
if not os.path.exists(MTCLI):
    _alt = ("C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/"
            "workspaces/t_4f482591/build/mtcli/modtopia.exe")
    if os.path.exists(_alt):
        MTCLI = _alt
if KIT not in sys.path:
    sys.path.insert(0, KIT)

os.makedirs(EV, exist_ok=True)

A = "gbsound-demo-pack-a"
B = "gbsound-demo-pack-b"
BIB = "gbsound-demo-biblioteca"


def _json(ruta, obj):
    with open(ruta, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, indent=2, ensure_ascii=False, default=str)
        fh.write("\n")


def _sha256(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        for trozo in iter(lambda: fh.read(16 << 20), b""):
            h.update(trozo)
    return h.hexdigest()


def tono_wav(ruta, dur_s, freq, sr=48000, amp=7000):
    """WAV PCM16 estereo 48 kHz: tono con armonicos y envolvente suave."""
    n = int(dur_s * sr)
    with wave.open(ruta, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        cuadros = bytearray()
        for i in range(n):
            env = min(1.0, i / (sr * 0.02), (n - i) / (sr * 0.05))
            t = i / sr
            v = (math.sin(2 * math.pi * freq * t)
                 + 0.35 * math.sin(2 * math.pi * 2 * freq * t)
                 + 0.2 * math.sin(2 * math.pi * 3 * freq * t))
            s = int(max(-1.0, min(1.0, amp * env * v / 1.5)))
            cuadros += struct.pack("<hh", s, s)
        w.writeframes(bytes(cuadros))


def inputs():
    from tools.mixtapes import biblioteca as bib

    os.makedirs(DEMO + "/audio", exist_ok=True)
    os.makedirs(DEMO + "/packs", exist_ok=True)
    for nombre, dur, f in (("a1", 1.6, 261.63), ("a2", 2.0, 329.63), ("b1", 1.8, 392.0)):
        p = "%s/audio/%s.wav" % (DEMO, nombre)
        if not os.path.exists(p):
            tono_wav(p, dur, f)
            print("wav:", p, os.path.getsize(p), "B")
    pack_a = {
        "format": bib.FORMAT_PROY, "romfs": ROMFS,
        "mod": {"id": A, "name": "Pack A — Polvo de Luna", "version": "0.1.0",
                "authors": ["Edu"], "descripcion": "Pack demo A del banco de convivencia"},
        "discos": [{
            "nombre": "♪Disco Alfa de A♪",
            "descripcion": "Disco demo del pack A (dos canciones sinteticas)",
            "apariencia": None,
            "versiones": [
                {"titulo": "Alfa 1 (A4)", "ruta": DEMO + "/audio/a1.wav"},
                {"titulo": "Alfa 2 (E4)", "ruta": DEMO + "/audio/a2.wav"},
            ],
        }],
        "retirar": [],
    }
    pack_b = {
        "format": bib.FORMAT_PROY, "romfs": ROMFS,
        "mod": {"id": B, "name": "Pack B — Botas de Agua", "version": "0.1.0",
                "authors": ["Edu"], "descripcion": "Pack demo B del banco de convivencia"},
        "discos": [{
            "nombre": "♪Disco Beta de B♪",
            "descripcion": "Disco demo del pack B (una cancion sintetica)",
            "apariencia": None,
            "versiones": [{"titulo": "Beta 1 (G4)", "ruta": DEMO + "/audio/b1.wav"}],
        }],
        "retirar": [],
    }
    pa = DEMO + "/packs/pack-a.proyecto.json"
    pb = DEMO + "/packs/pack-b.proyecto.json"
    _json(pa, pack_a)
    _json(pb, pack_b)
    bib.guardar_biblioteca(
        DEMO + "/packs/biblioteca.json", [pa, pb],
        mod={"id": BIB, "name": "Biblioteca — Pack A + Pack B", "version": "0.1.0",
             "authors": ["Edu"],
             "descripcion": "Los packs A y B en un solo .pkmod que convive"})
    print("packs escritos en", DEMO + "/packs")


class _Log:
    def __init__(self, ruta):
        self.fh = open(ruta, "w", encoding="utf-8")

    def __call__(self, texto):
        print(texto)
        self.fh.write(str(texto) + "\n")
        self.fh.flush()

    def cerrar(self):
        self.fh.close()


def _resumen_build(que, out_dir, res, log_path, t_construir, t_compilar, pkmod):
    doc = {
        "que": que,
        "cuando": time.strftime("%Y-%m-%d %H:%M:%S"),
        "seg_construir": round(t_construir, 1),
        "seg_compilar": round(t_compilar, 1),
        "pkmod": pkmod,
        "pkmod_bytes": os.path.getsize(pkmod),
        "pkmod_sha256": _sha256(pkmod),
        "log": log_path,
        "mod": res.get("mod"),
        "entrada": res.get("entrada"),
        "banco": res.get("banco"),
        "srst": res.get("srst"),
        "iconos": res.get("iconos"),
        "pistas": res.get("pistas"),
        "retirados": res.get("retirados"),
        "biblioteca_json": (out_dir + "/pack/biblioteca.json"
                            if os.path.exists(out_dir + "/pack/biblioteca.json") else None),
    }
    _json("%s/build-%s.json" % (DEMO, que), doc)
    return doc


def build(que):
    from tools.mixtapes import biblioteca as bib
    from tools.mixtapes import construir as nucleo

    out = "%s/out-%s" % (DEMO, que)
    logp = "%s/build_%s.log" % (EV, que)
    log = _Log(logp)
    t0 = time.time()
    try:
        if que in ("a", "b"):
            proy = bib.leer_pack("%s/packs/pack-%s.proyecto.json" % (DEMO, que))
            m = proy["mod"]
            carpeta = out + "/pack"
            res = nucleo.construir(
                ROMFS, proy["discos"], carpeta, mod_id=m["id"], mod_name=m["name"],
                version=m["version"], authors=tuple(m["authors"]),
                descripcion=m["descripcion"], retirar=tuple(proy.get("retirar") or ()),
                log=log, work_dir=out + "/entrada")
            t1 = time.time()
            nucleo.compilar_pkmod(carpeta, ROMFS, out + "/dist",
                                  work=out + "/work-compila", log=log)
            t2 = time.time()
            pk = "%s/dist/%s-%s.pkmod" % (out, m["id"], m["version"])
        elif que == "bib":
            bb, proyectos = bib.cargar_biblioteca(DEMO + "/packs/biblioteca.json")
            m = bb["mod"]
            carpeta = out + "/pack"
            res = bib.construir_biblioteca(
                ROMFS, proyectos, carpeta, mod=m or None, log=log,
                work_dir=out + "/entrada")
            t1 = time.time()
            nucleo.compilar_pkmod(carpeta, ROMFS, out + "/dist",
                                  work=out + "/work-compila", log=log)
            t2 = time.time()
            pk = "%s/dist/%s-%s.pkmod" % (out, m["id"], m["version"])
        else:
            raise SystemExit("que desconocido: %r" % que)
        if not os.path.exists(pk):
            raise SystemExit("no existe el pkmod esperado: %s" % pk)
        doc = _resumen_build(que, out, res, logp, t1 - t0, t2 - t1, pk)
        log("BUILD %s OK: %s (%d B) construir %.1fs compilar %.1fs"
            % (que, pk, doc["pkmod_bytes"], t1 - t0, t2 - t1))
        return doc
    finally:
        log.cerrar()


# ---------------------------------------------------------------------------
# Verificacion en frio del pack de la biblioteca
# ---------------------------------------------------------------------------
STRIDES = {1097: 56, 537: 24, 23: 12, 69: 12}
FILAS_TABLA = {1097: 6000, 537: 201, 23: 1001, 69: 512}


def _tabla_raiz(root, num):
    """Tabla `num` del contenedor que hay en `root` (LD_C0_R.BIN/LI_C0_R.IDX)."""
    from pokopia.container import ktgl

    idx = open(root + "/LI_C0_R.IDX", "rb").read()
    off, raw, packed, flag = struct.unpack_from("<4q", idx, num * 32)
    with open(root + "/LD_C0_R.BIN", "rb") as fh:
        fh.seek(off)
        slot = fh.read(packed)
    return ktgl.unpack_entry(b"\0" * off + slot, ktgl.IndexEntry(off, raw, packed, flag), num)


def _tabla_de_bin(idx_bytes, bin_bytes, num):
    from pokopia.container import ktgl

    off, raw, packed, flag = struct.unpack_from("<4q", idx_bytes, num * 32)
    return ktgl.unpack_entry(bin_bytes, ktgl.IndexEntry(off, raw, packed, flag), num)


def recorrer_arbol(root):
    out = []
    for dp, _dn, fn in os.walk(root):
        for f in fn:
            out.append(os.path.relpath(os.path.join(dp, f), root).replace("\\", "/"))
    return sorted(out)


def _recursos(plan):
    return {
        "filas_1097": sorted(d["fila"] for d in plan),
        "ordinales_537": sorted(d["ordinal"] for d in plan),
        "name_index": sorted(d["name_index"] for d in plan),
        "apariencias": sorted(d["apariencia"] for d in plan),
        "cue_id": ["0x%08X" % v["cue_id"] for d in plan for v in d["versiones"]],
        "cue_rows": sorted(v["cue_rows"][k] for d in plan for v in d["versiones"] for k in ("A", "B", "C")),
        "srst_index": sorted(v["srst"]["index"] for d in plan for v in d["versiones"]),
        "banco_nombres": [v["banco_nombre"] for d in plan for v in d["versiones"]],
    }


def comparar_recursos():
    planes = {}
    for q in ("a", "b", "bib"):
        c = json.load(open("%s/out-%s/pack/construccion.json" % (DEMO, q), encoding="utf-8"))
        planes[q] = _recursos(c["discos"])
    lineas = ["recursos asignados por el builder a cada pack construido por separado vs en biblioteca", ""]
    for q, etiqueta in (("a", "Pack A suelto"), ("b", "Pack B suelto"), ("bib", "Biblioteca A+B (un .pkmod)")):
        r = planes[q]
        lineas.append("%s:" % etiqueta)
        for k, v in r.items():
            lineas.append("  %-14s %s" % (k, v))
    choques = {}
    for k in ("filas_1097", "ordinales_537", "name_index", "apariencias", "cue_id", "cue_rows", "srst_index"):
        a, b = set(planes["a"][k]), set(planes["b"][k])
        ch = sorted(str(x) for x in (a & b))
        if ch:
            choques[k] = ch
    lineas.append("")
    lineas.append("choques A(suelto) x B(suelto): " + json.dumps(choques, ensure_ascii=False))
    with open(EV + "/06_recursos.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lineas) + "\n")
    return planes, choques


def verificar():
    from pokopia import fdata, rdb, snd
    from pokopia import srst as sm
    from pokopia.container import ktgl
    from tools.mixtapes import biblioteca as bib

    lineas = []
    res = {"cuando": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": []}

    def ok(nombre, detalle=""):
        res["checks"].append({"check": nombre, "ok": True, "detalle": str(detalle)})
        linea = "OK  %-32s %s" % (nombre, detalle)
        lineas.append(linea)
        print(linea)

    # --- reparto de la biblioteca -------------------------------------------
    bibdoc = json.load(open(DEMO + "/out-bib/pack/biblioteca.json", encoding="utf-8"))
    cons = json.load(open(DEMO + "/out-bib/pack/construccion.json", encoding="utf-8"))
    plan = cons["discos"]
    reparto = {"discos_globales": len(plan), "packs": [
        {"n": p["n"], "etiqueta": p["etiqueta"], "mod_id": p["mod_id"], "version": p["version"],
         "discos": [d["indice_global"] for d in p["discos"]],
         "canciones": len(p["canciones"])} for p in bibdoc["packs"]]}
    asig = bib.asignacion(plan, reparto)
    conj = {}
    for p in asig["packs"]:
        conj[p["n"]] = {"filas": set(p["filas_1097"]), "ordinales": set(p["ordinales_537"]),
                        "name_index": set(p["name_index"]), "cue_id": set(p["cue_ids"]),
                        "cue_rows": set(p["cue_rows"])}
    n1, n2 = sorted(conj)
    for k in conj[n1]:
        inter = sorted(conj[n1][k] & conj[n2][k])
        if inter:
            raise AssertionError("reparto: choque de %s entre packs: %s" % (k, inter))
    ok("reparto.disjunto",
       "pack %s filas %s ords %s ni %s cues %s rows %s | pack %s filas %s ords %s ni %s cues %s rows %s"
       % (n1, sorted(conj[n1]["filas"]), sorted(conj[n1]["ordinales"]), sorted(conj[n1]["name_index"]),
          ["0x%08X" % c for c in sorted(conj[n1]["cue_id"])], sorted(conj[n1]["cue_rows"]),
          n2, sorted(conj[n2]["filas"]), sorted(conj[n2]["ordinales"]), sorted(conj[n2]["name_index"]),
          ["0x%08X" % c for c in sorted(conj[n2]["cue_id"])], sorted(conj[n2]["cue_rows"])))
    planes, choques = comparar_recursos()
    res["recursos"] = {"packs": planes, "choques_sueltos_a_b": choques}
    ok("comparativa.sueltos", "A y B construidos por separado chocan en %d campos: %s"
       % (len(choques), json.dumps(choques, ensure_ascii=False)))

    # --- paquete: zip, manifiesto, payload ----------------------------------
    pk = DEMO + "/out-bib/dist/%s-0.1.0.pkmod" % bibdoc["mod"]["id"]
    zf = zipfile.ZipFile(pk)
    nombres_zip = zf.namelist()
    assert nombres_zip[0] == "mod.toml" and all(n.startswith("payload/") for n in nombres_zip[1:]), nombres_zip
    man = tomllib.loads(zf.read("mod.toml").decode("utf-8"))
    assert man.get("data") == "payload", man.get("data")
    assert man.get("compiled_payload") is True, man.get("compiled_payload")
    assert man.get("game") == ["3.0.0"], man.get("game")
    ok("paquete.manifiesto", "data=%r compiled_payload=%r game=%r | %d entradas: %s"
       % (man["data"], man["compiled_payload"], man["game"], len(nombres_zip), ", ".join(nombres_zip)))
    for rm in man["romfs"]:
        h = hashlib.sha256()
        n = 0
        with zf.open(rm["file"]) as fh:
            for trozo in iter(lambda: fh.read(8 << 20), b""):
                h.update(trozo)
                n += len(trozo)
        if n != rm["size"] or h.hexdigest() != rm["sha256"]:
            raise AssertionError("payload %s no cuadra con el manifiesto" % rm["file"])
    ok("paquete.sha256", "%d ficheros de payload: size y sha256 = manifiesto" % len(man["romfs"]))
    sha_man = {r["path"]: r["sha256"] for r in man["romfs"]}
    assert cons["srst"]["sha256"] == sha_man["motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"]
    assert cons["fdata"]["sha256"] == sha_man["motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"]
    assert cons["root_rdb"]["sha256"] == sha_man["motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"]
    ok("paquete.construccion", "sha256 de srst/fdata/root.rdb en construccion.json = manifiesto")

    # --- contenedor: diff entrada a entrada ---------------------------------
    idx_b = open(ROMFS + "/LI_C0_R.IDX", "rb").read()
    idx_p = zf.read("payload/LI_C0_R.IDX")
    bin_b = open(ROMFS + "/LD_C0_R.BIN", "rb").read()
    bin_p = zf.read("payload/LD_C0_R.BIN")
    nb, np_ = len(idx_b) // 32, len(idx_p) // 32
    assert nb == np_ == 12897, (nb, np_)
    touched = {e["table"] for e in man["edits"]} | {t["table"] for t in man["text"]}
    cambiadas = []
    t0 = time.time()
    for num in range(nb):
        eb = ktgl.IndexEntry(*struct.unpack_from("<4q", idx_b, num * 32))
        ep = ktgl.IndexEntry(*struct.unpack_from("<4q", idx_p, num * 32))
        if ktgl.unpack_entry(bin_b, eb, num) != ktgl.unpack_entry(bin_p, ep, num):
            cambiadas.append(num)
    assert set(cambiadas) == touched, (sorted(set(cambiadas) - touched), sorted(touched - set(cambiadas)))
    ok("contenedor.tablas_cambiadas",
       "%d de %d entradas difieren, exactamente las %d tablas de edits/text: %s (%.1fs)"
       % (len(cambiadas), nb, len(touched), sorted(touched), time.time() - t0))

    def tabla(num):
        return _tabla_de_bin(idx_b, bin_b, num), _tabla_de_bin(idx_p, bin_p, num)

    def filas_cambiadas(b0, b1, stride, n):
        return [r for r in range(n)
                if b0[64 + stride * r:64 + stride * (r + 1)] != b1[64 + stride * r:64 + stride * (r + 1)]]

    b1097, p1097 = tabla(1097)
    c = filas_cambiadas(b1097, p1097, STRIDES[1097], FILAS_TABLA[1097])
    esperado = sorted(d["fila"] for d in plan)
    assert c == esperado, (c, esperado)
    for d in plan:
        row = p1097[64 + 56 * d["fila"]:64 + 56 * (d["fila"] + 1)]
        assert struct.unpack_from("<H", row, 34)[0] == d["name_index"], d
        assert struct.unpack_from("<H", row, 39)[0] == d["ordinal"], d
    ok("contenedor.#1097", "filas cambiadas %s | nameIndex %s | ordinal %s"
       % (c, [d["name_index"] for d in plan], [d["ordinal"] for d in plan]))

    b537, p537 = tabla(537)
    c = filas_cambiadas(b537, p537, STRIDES[537], FILAS_TABLA[537])
    assert c == sorted(d["ordinal"] for d in plan), c
    ok("contenedor.#537", "filas cambiadas = ordinales de los discos %s" % c)

    b23, p23 = tabla(23)
    c = filas_cambiadas(b23, p23, STRIDES[23], FILAS_TABLA[23])
    cue_por_row = {v["cue_rows"][k]: v["cue_id"] for d in plan for v in d["versiones"] for k in ("A", "B", "C")}
    assert c == sorted(cue_por_row), (c, sorted(cue_por_row))
    for r in c:
        assert struct.unpack_from("<I", p23, 64 + 12 * r)[0] == cue_por_row[r], r
    ok("contenedor.#23", "filas de cue %s con sound_id %s"
       % (c, sorted({"0x%08X" % cue_por_row[r] for r in c})))

    b69, p69 = tabla(69)
    c = filas_cambiadas(b69, p69, STRIDES[69], FILAS_TABLA[69])
    esperado = sorted(cons["reparto"]["entrada_filas_69"])
    assert c == esperado, (c, esperado)
    ok("contenedor.#69", "%d filas de entrada del reparto, ninguna de retirada (estaticos intactos)" % len(c))

    nombres_b = [d["nombre"].encode("utf-8") for d in plan]
    descs_b = [d["descripcion"].encode("utf-8") for d in plan]
    for t in range(4914, 4923):
        b0, p0 = tabla(t)
        for nb_ in nombres_b:
            assert nb_ in p0 and nb_ not in b0, (t, nb_)
    for t in range(4905, 4914):
        b0, p0 = tabla(t)
        for d_ in descs_b:
            assert d_ in p0 and d_ not in b0, (t, d_)
    ok("contenedor.textos", "9 tablas de nombres (#4914..#4922) con '%s' y '%s'; 9 de descripciones (#4905..#4913) con ambas"
       % (plan[0]["nombre"], plan[1]["nombre"]))

    # --- srst ---------------------------------------------------------------
    base_srst = ROMFS + "/motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"
    der_srst = DEMO + "/out-bib/pack/audio/0x272c6efb.file"
    s0, d0 = sm.read(base_srst)
    s1, d1 = sm.read(der_srst)
    assert len(s0.tracks) == 145 and len(s1.tracks) == 148
    assert all(s0.tracks[i].as_dict() == s1.tracks[i].as_dict() for i in range(145))
    cues_plan = sorted(v["cue_id"] for d in plan for v in d["versiones"])
    nuevas = s1.tracks[145:]
    assert sorted(t.sound_id for t in nuevas) == cues_plan
    for t in nuevas:
        v = [v for d in plan for v in d["versiones"] if v["cue_id"] == t.sound_id][0]
        assert t.index == v["srst"]["index"], (t.index, v["srst"]["index"])
        assert t.data_offset == v["srst"]["data_offset"], (t.data_offset, v["srst"]["data_offset"])
        assert abs(t.duration - v["cuando"]["duration"]) < 1e-6, (t.duration, v["cuando"]["duration"])
    ok("srst", "145 vanilla identicas; 148 pistas; nuevas %s con sound_id %s"
       % ([{"index": t.index, "dur": t.duration} for t in nuevas], ["0x%08X" % t.sound_id for t in nuevas]))
    del d0, d1

    # --- banco 0x3a160928 en el fdata ---------------------------------------
    base_fd = ROMFS + "/motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
    der_fd = DEMO + "/out-bib/pack/audio/0x05d525ae.fdata"
    bk0 = snd.parse(fdata.read_entry_from(base_fd, fdata.find_entry(base_fd, 0x3A160928)))
    bk1 = snd.parse(fdata.read_entry_from(der_fd, fdata.find_entry(der_fd, 0x3A160928)))
    assert len(bk0.streams) == 145 and len(bk1.streams) == 148
    campos = ("sound_id", "name", "data_offset", "data_size", "codec", "external")
    for x, y in zip(bk0.streams, bk1.streams):
        assert tuple(getattr(x, k) for k in campos) == tuple(getattr(y, k) for k in campos), x.index
    for s in bk1.streams[145:]:
        v = [v for d in plan for v in d["versiones"] if v["cue_id"] == s.sound_id][0]
        assert s.name == v["banco_nombre"] and s.data_offset == v["srst"]["data_offset"] and s.external
    ok("fdata.banco", "0x3A160928: 145 streams vanilla identicos; 148 tras el pack; nuevos externos %s"
       % [{"sound_id": "0x%08X" % s.sound_id, "name": s.name} for s in bk1.streams[145:]])

    # --- root.rdb -----------------------------------------------------------
    base_rdb = ROMFS + "/motor_asset_re/KIDS_PLATFORM_OUNCE/root.rdb"
    der_rdb = DEMO + "/out-bib/pack/audio/root.rdb"
    e0 = rdb.leer(base_rdb)
    e1 = rdb.leer(der_rdb)
    assert len(e0) == len(e1) == 65017
    ch = [i for i in range(len(e0)) if e0[i] != e1[i]]
    assert len(ch) == 2, ch
    por_hash = {e.name_hash: e for e in e1}
    banco_e = por_hash[0x3A160928]
    srst_e = por_hash[0x272C6EFB]
    assert banco_e.file_size == bk1.size == 122672, banco_e.file_size
    assert srst_e.file_size == os.path.getsize(der_srst) - 56, srst_e.file_size
    assert srst_e.entry_off == os.path.getsize(der_srst), srst_e.entry_off
    ok("root.rdb", "65017 entradas; exactamente 2 cambian: banco 0x3A160928 file_size=%d; srst 0x272C6EFB file_size=%d size_in_container=%d"
       % (banco_e.file_size, srst_e.file_size, srst_e.entry_off))

    res["sizes"] = {"pkmod": os.path.getsize(pk), "srst": os.path.getsize(der_srst),
                    "fdata": os.path.getsize(der_fd), "ld": len(bin_p), "li": len(idx_p)}
    lineas.append("")
    lineas.append("resumen: %d comprobaciones OK" % len(res["checks"]))
    with open(EV + "/06_contenido_biblioteca.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lineas) + "\n")
    with open(EV + "/06_contenido_biblioteca.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return res


# ---------------------------------------------------------------------------
# Medida con el CLI real de Modtopia 0.12.3 (compilado del clon)
# ---------------------------------------------------------------------------
def _srst_resumen(root):
    from pokopia import srst as sm

    p = root + "/motor_asset_re/KIDS_PLATFORM_OUNCE/data/0x272c6efb.file"
    s, datos = sm.read(p)
    d = {"pistas": len(s.tracks),
         "nuevas": [{"index": t.index, "sound_id": "0x%08X" % t.sound_id, "duration": round(t.duration, 3)}
                    for t in s.tracks[145:]]}
    del datos
    return d


def _banco_resumen(root):
    from pokopia import fdata, snd

    p = root + "/motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata"
    bk = snd.parse(fdata.read_entry_from(p, fdata.find_entry(p, 0x3A160928)))
    return {"streams": len(bk.streams),
            "nuevas": [{"index": s.index, "sound_id": "0x%08X" % s.sound_id, "name": s.name}
                       for s in bk.streams[145:]]}


def _contenedor_resumen(root):
    t1097 = _tabla_raiz(root, 1097)
    filas = {}
    for r in (1, 2):
        row = t1097[64 + 56 * r:64 + 56 * (r + 1)]
        filas[str(r)] = {"name_index": struct.unpack_from("<H", row, 34)[0],
                         "ordinal": struct.unpack_from("<H", row, 39)[0]}
    t23 = _tabla_raiz(root, 23)
    base23 = _tabla_raiz(ROMFS, 23)
    ids = set()
    for r in range(FILAS_TABLA[23]):
        a = base23[64 + 12 * r:64 + 12 * (r + 1)]
        b = t23[64 + 12 * r:64 + 12 * (r + 1)]
        if a != b:
            v = struct.unpack_from("<I", b, 0)[0]
            if v:
                ids.add(v)
    nombres_blob = _tabla_raiz(root, 4914)
    nombres = sorted(n for n in ("♪Disco Alfa de A♪", "♪Disco Beta de B♪") if n.encode("utf-8") in nombres_blob)
    return {"filas_1097": filas, "sound_ids": ["0x%08X" % i for i in sorted(ids)], "nombres": nombres}


def validar():
    """Las validaciones del kit (validate, apply --dry-run, try --seco, doctor)."""
    inst = "C:/games/switch2/Recompia-0.25.5"
    D = DEMO

    def run(args, archivo, modo):
        p = subprocess.run([PY, "pkp.py"] + args, cwd=KIT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        with open(archivo, modo, encoding="utf-8", newline="\n") as fh:
            fh.write("$ pkp.py " + " ".join(args) + "\n" + p.stdout + p.stderr + "\nEXIT=%d\n\n" % p.returncode)
        if p.returncode != 0:
            raise SystemExit("pkp.py %s devolvio %d (ver %s)" % (" ".join(args[:2]), p.returncode, archivo))
        return p.stdout

    run(["mod", "validate", D + "/out-bib/pack", "--container", ROMFS], EV + "/03_validate_pack_bib.txt", "w")
    run(["mod", "apply", D + "/out-bib/pack", "--container", ROMFS, "--dry-run"], EV + "/03_validate_pack_bib.txt", "a")
    run(["mod", "try", D + "/out-bib/pack", "--seco", "--container", ROMFS, "--recompia", inst],
        EV + "/03_validate_pack_bib.txt", "a")
    run(["mod", "validate", D + "/out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod", "--container", ROMFS],
        EV + "/04_validate_doctor_pkmod_bib.txt", "w")
    run(["mod", "doctor", D + "/out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod", "--dump", ROMFS],
        EV + "/04_validate_doctor_pkmod_bib.txt", "a")
    run(["mod", "validate", D + "/out-a/dist/gbsound-demo-pack-a-0.1.0.pkmod", "--container", ROMFS],
        EV + "/05_validate_pkmods_ab.txt", "w")
    run(["mod", "validate", D + "/out-b/dist/gbsound-demo-pack-b-0.1.0.pkmod", "--container", ROMFS],
        EV + "/05_validate_pkmods_ab.txt", "a")
    print("validaciones del kit escritas en evidencia/03,04,05")


def mtcli():
    lineas = []
    res = {"cuando": time.strftime("%Y-%m-%d %H:%M:%S")}

    def log(s):
        lineas.append(str(s))
        print(s)

    def prepara(nombre, rutas):
        mods = "%s/%s/mods" % (DEMO, nombre)
        os.makedirs(mods, exist_ok=True)
        for r in rutas:
            dst = os.path.join(mods, os.path.basename(r))
            if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(r):
                if os.path.exists(dst):
                    os.remove(dst)
                os.link(r, dst)
        return mods

    def corre(nombre, mods):
        t0 = time.time()
        p = subprocess.run([MTCLI, "list", mods, "--game", "3.0.0", "--json"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        dt = round(time.time() - t0, 1)
        if p.returncode != 0:
            raise SystemExit("modtopia list fallo %d: %s" % (p.returncode, p.stderr[-1500:]))
        with open("%s/07_mtcli_%s.json" % (EV, nombre), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(p.stdout)
        return json.loads(p.stdout), dt

    def raiz_de(j, mod_id):
        for r in j["overlay"]:
            if (mod_id + "-") in r:
                return r
        raise AssertionError("no hay raiz de %s en overlay %s" % (mod_id, j["overlay"]))

    pa = DEMO + "/out-a/dist/gbsound-demo-pack-a-0.1.0.pkmod"
    pb = DEMO + "/out-b/dist/gbsound-demo-pack-b-0.1.0.pkmod"
    pab = DEMO + "/out-bib/dist/gbsound-demo-biblioteca-0.1.0.pkmod"
    mods_ab = prepara("mt-ab", [pa, pb])
    mods_bib = prepara("mt-bib", [pab])
    jar, dt_ab = corre("ab", mods_ab)
    jbi, dt_bi = corre("bib", mods_bib)

    def listado(j, dt):
        return {"loader": j.get("loader"), "seg": dt,
                "mods": [{k: m[k] for k in ("id", "name", "version", "source", "state", "enabled",
                                            "order", "data", "gameplay", "conflicts")} for m in j["mods"]],
                "overlay": j["overlay"], "gameplay": j["gameplay"]}

    res["ab"] = listado(jar, dt_ab)
    res["bib"] = listado(jbi, dt_bi)
    log("== Modtopia %s (CLI) — packs A y B sueltos, instalados a la vez" % jar.get("loader"))
    log("  mods: " + "; ".join("%s state=%s enabled=%s data=%s conflicts=%s"
                               % (m["id"], m["state"], m["enabled"], m["data"], m["conflicts"]) for m in jar["mods"]))
    assert {m["id"] for m in jar["mods"]} == {A, B}
    assert all(m["state"] == "ok" and m["enabled"] and m["data"] and m["gameplay"] and not m["conflicts"]
               for m in jar["mods"])
    root_b, root_a = raiz_de(jar, B), raiz_de(jar, A)
    assert jar["overlay"] == [root_b, root_a], jar["overlay"]
    log("  overlay (gana el primero): %s" % " ; ".join(jar["overlay"]))
    comunes = sorted(set(recorrer_arbol(root_a)) & set(recorrer_arbol(root_b)))
    res["ab"]["payload_comun"] = comunes
    log("  mismo fichero en los dos (ruta identica): %d -> %s" % (len(comunes), ", ".join(comunes)))
    assert len(comunes) == 5, comunes
    for etiqueta, root in (("resuelto (raiz B, primera)", root_b), ("oculto (raiz A, segunda)", root_a)):
        r = {"srst": _srst_resumen(root), "banco": _banco_resumen(root),
             "contenedor": _contenedor_resumen(root)}
        res["ab"]["resuelto" if etiqueta.startswith("resuelto") else "oculto"] = r
        log("  %s: srst %d pistas %s; banco %d streams %s; #1097 %s; #23 sound_ids %s; nombres %s"
            % (etiqueta, r["srst"]["pistas"], [n["sound_id"] for n in r["srst"]["nuevas"]],
               r["banco"]["streams"], [n["sound_id"] for n in r["banco"]["nuevas"]],
               r["contenedor"]["filas_1097"], r["contenedor"]["sound_ids"], r["contenedor"]["nombres"]))
    rb_ab, ro_ab = res["ab"]["resuelto"], res["ab"]["oculto"]
    assert rb_ab["srst"]["pistas"] == 146 and ro_ab["srst"]["pistas"] == 147
    assert rb_ab["contenedor"]["nombres"] == ["♪Disco Beta de B♪"]
    assert ro_ab["contenedor"]["nombres"] == ["♪Disco Alfa de A♪"]
    assert rb_ab["contenedor"]["sound_ids"] == ["0xC0FFEE01"]
    res["ab"]["veredicto"] = (
        "Con A y B sueltos activos a la vez Modtopia da state=ok sin conflictos, pero el overlay resuelve "
        "un solo fichero por ruta: gana la raiz de B. El juego ve 146 pistas (solo la de B) y en #1097 la "
        "fila 1 de B (la de A esta pisada: las dos filas 1, ordinal 0, nameIndex 158 y cue 0xC0FFEE01); el "
        "disco y las dos pistas de A no se sirven.")
    log("  " + res["ab"]["veredicto"])

    log("")
    log("== Modtopia %s (CLI) — biblioteca A+B (un solo .pkmod)" % jbi.get("loader"))
    assert len(jbi["mods"]) == 1 and jbi["mods"][0]["id"] == BIB
    mb = jbi["mods"][0]
    log("  un mod: %s state=%s enabled=%s data=%s conflicts=%s" %
        (mb["id"], mb["state"], mb["enabled"], mb["data"], mb["conflicts"]))
    assert mb["state"] == "ok" and mb["enabled"] and mb["data"] and mb["gameplay"] and not mb["conflicts"]
    assert len(jbi["overlay"]) == 1
    root_bi = jbi["overlay"][0]
    rbi = {"srst": _srst_resumen(root_bi), "banco": _banco_resumen(root_bi),
           "contenedor": _contenedor_resumen(root_bi)}
    res["bib"]["resuelto"] = rbi
    log("  raiz: %s" % root_bi)
    log("  srst %d pistas %s; banco %d streams %s; #1097 %s; #23 sound_ids %s; nombres %s"
        % (rbi["srst"]["pistas"], [n["sound_id"] for n in rbi["srst"]["nuevas"]],
           rbi["banco"]["streams"], [n["sound_id"] for n in rbi["banco"]["nuevas"]],
           rbi["contenedor"]["filas_1097"], rbi["contenedor"]["sound_ids"], rbi["contenedor"]["nombres"]))
    assert rbi["srst"]["pistas"] == 148 and rbi["banco"]["streams"] == 148
    assert set(rbi["contenedor"]["nombres"]) == {"♪Disco Alfa de A♪", "♪Disco Beta de B♪"}
    assert rbi["contenedor"]["sound_ids"] == ["0xC0FFEE01", "0xC0FFEE02", "0xC0FFEE03"]
    res["bib"]["veredicto"] = (
        "La biblioteca es un solo .pkmod con una raiz: sirve a la vez las 3 pistas (0xC0FFEE01..03) y "
        "los 2 discos (filas 1 y 2 de #1097, nameIndex 158 y 252); el juego ve srst 148 pistas y banco "
        "148 streams.")
    log("  " + res["bib"]["veredicto"])

    with open(EV + "/07_mtcli_resumen.txt", "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lineas) + "\n")
    with open(EV + "/07_mtcli_resumen.json", "w", encoding="utf-8", newline="\n") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return res


def todo():
    inputs()
    for que in ("bib", "a", "b"):
        if not os.path.exists("%s/build-%s.json" % (DEMO, que)):
            build(que)
    validar()
    verificar()
    mtcli()


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("inputs")
    b = sub.add_parser("build")
    b.add_argument("que", choices=("a", "b", "bib"))
    sub.add_parser("validar")
    sub.add_parser("verificar")
    sub.add_parser("mtcli")
    sub.add_parser("todo")
    a = ap.parse_args(argv)
    if a.cmd == "inputs":
        inputs()
    elif a.cmd == "build":
        build(a.que)
    elif a.cmd in ("validar", "verificar", "mtcli", "todo"):
        globals()[a.cmd]()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
