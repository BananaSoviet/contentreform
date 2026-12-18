#!/usr/bin/env python3
"""H0 · Medición 2 — construir una fila NUEVA de disco (no reutiliza 3787).

Escribe un contenedor derivado en build/ a partir de PKP_ROMFS. No toca el dump.

Decisiones (medidas en los probes de esta misma tarjeta):
  #983 fila 49 (libre, <4600 -> dentro del catalogo del save), clon de la fila
       3756 (disco de 1 version) con nameIndex 128 y ordinal 44.
  id de texto 131 (libre en las 9 lenguas) -> nombre ♪H0-NUEVO♪ y descripcion.
  #486[44] -> id de pista 998 (fila libre de #19).
  #19[998] -> cue_id de una fila NO perteneciente a ningun disco.

Correccion t_e39f4506: el artefacto anterior escribia el nombre solo en el slot +0
y sin la corchea de cierre, y la descripcion con el campo b del registro a 0.
Mediciones en build/t_e39f4506/: sonda-a6-salida.txt (mascaras y texto de A6) y
sonda-b-salida.txt (las 1639 filas con texto del dump tienen b != 0).

Uso: PY311 python construir_fila.py --romfs PKP_ROMFS --out DIR
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for _p in (HERE, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from censo_atributos import read_index, unpack, LANGS, pool_slots, dig  # noqa: E402

FILA_NUEVA = 49
DONANTE = 3756
ID_TEXTO = 131
NOMBRE = "♪H0-NUEVO♪".encode("utf-8")
DESC = b"H0 PRUEBA D - DISCO NUEVO CON ATRIBUTOS PROPIOS"

# Los seis textos del bloque, calcados de la firma de A6 en la prueba C:
# jp solo +0, de los seis, el resto +0/+2/+3/+5. Todas las cadenas escritas
# llevan corchea de apertura Y de cierre (♪...♪).
_N = NOMBRE.decode("utf-8")
NOMBRE_SLOTS = {
    "jp":    [_N, "", "", "", "", ""],
    "en":    [_N, "", _N, "copy of <ininameicon>\u201c%s\u201d" % _N,
              "", "copies of <ininameicon>\u201c%s\u201d" % _N],
    "fr":    [_N, "", _N, "CD " + _N, "", "CD " + _N],
    "it":    [_N, "", _N, "CD con " + _N, "", "CD con " + _N],
    "de":    [_N, _N, _N, "CD mit <ininameicon>" + _N,
              "CD mit <ininameicon>" + _N, "CDs mit <ininameicon>" + _N],
    "es":    [_N, "", _N, "CD " + _N, "", "CD " + _N],
    "zh-TW": [_N, "", _N, _N, "", _N],
    "kr":    [_N, "", _N, _N, "", _N],
    "zh-CN": [_N, "", _N, _N, "", _N],
}
MASCARAS = {"jp": 0x01, "de": 0x3F}
MASCARAS.update({lang: 0x2D for lang in LANGS if lang not in MASCARAS})
CORCHEA = b"\xe2\x99\xaa"
ORD = 44
PISTA19 = 998
CUE = 3805103852  # cue_id de #19[1], fuera del rango de discos 300..397
DUR, BUCLE, FLAGS = 8, 0, 256

# indices de tablas
I983, I486, I19 = 983, 486, 19
I_DESC0, I_NAME0 = 4636, 4645


def desc_rebuild(blob: bytes, at: int, text: bytes) -> bytes:
    """Inserta `text` en el registro `at` del pool contiguo de descripciones.

    Geometria medida: 64 + 8*count de registros (u32 a, u32 b) y pool continuo.
    inicio(f) = a - 8*(count-f) + pool  (delta = pool, valido en las 9 tablas).
    Al insertar L bytes en `at`, todas las filas posteriores suman L en `a`.
    """
    count, ver = struct.unpack_from("<II", blob, 0)
    pool = 64 + 8 * count
    assert ver == 2
    starts = []
    p = pool
    for _ in range(count):
        q = blob.find(b"\x00", p)
        assert q >= 0
        starts.append(p)
        p = q + 1
    for f in (0, 81, 82, 1000, 2000, count - 1):
        a, _ = struct.unpack_from("<II", blob, 64 + 8 * f)
        assert a - 8 * (count - f) + pool == starts[f], (f, "formula")
    assert blob[starts[at]:blob.find(b"\x00", starts[at])] == b"", "id no vacio"
    # b=0 en las filas sin texto; las 1639 filas con texto del dump tienen b != 0.
    assert struct.unpack_from("<I", blob, 64 + 8 * at + 4)[0] == 0, "fila ya con texto"

    out = bytearray(blob)
    # 1) insertar el texto delante del NUL que ya cerraba la celda vacia: no
    #    añadir otro NUL, o la fila siguiente se desplaza un slot de mas.
    out[starts[at]:starts[at]] = text
    # 2) recalcular el `a` de las filas posteriores
    L = len(text)
    for f in range(at + 1, count):
        a, b = struct.unpack_from("<II", out, 64 + 8 * f)
        struct.pack_into("<II", out, 64 + 8 * f, a + L, b)
    # 3) marcar la fila como "con texto": sin esto el juego muestra la descripcion
    # en blanco aunque la cadena este en el pool (t_e39f4506).
    struct.pack_into("<I", out, 64 + 8 * at + 4, 1)
    # La cola del pool es relleno a 0, NO un largo; sobrescribirla era un error.
    return bytes(out)


def pool_offsets(blob: bytes | bytearray, count: int, stride: int, sep: int):
    """Devuelve (cadenas, offset_de_cada_cadena, inicio_del_pool)."""
    pool = 64 + stride * count + sep
    p = pool
    vals, offs = [], []
    while p < len(blob) and len(vals) < 6 * count:
        q = blob.find(b"\x00", p)
        if q < 0:
            break
        offs.append(p)
        vals.append(blob[p:q])
        p = q + 1
    return vals, offs, pool


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--romfs", default=None)
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    rom = args.romfs or os.environ.get("PKP_ROMFS", "")
    if not rom:
        print("falta PKP_ROMFS")
        return 2
    out = os.path.abspath(args.out)
    os.makedirs(out, exist_ok=True)
    idx_path = os.path.join(rom, "LI_C0_R.IDX")
    bin_path = os.path.join(rom, "LD_C0_R.BIN")
    idx = read_index(idx_path)
    with open(bin_path, "rb") as fh:
        data = fh.read()
    blob = lambda e: unpack(data, idx[e], e)

    original = {e: blob(e) for e in ([I983, I486, I19, I_NAME0 + 5]
                                     + list(range(I_DESC0, I_DESC0 + 9))
                                     + list(range(I_NAME0, I_NAME0 + 9)))}
    items = bytearray(original[I983])
    link = bytearray(original[I486])
    cue = bytearray(original[I19])

    # --- 1. fila nueva de #983 -------------------------------------------
    donante = bytes(original[I983][64 + 68 * DONANTE:64 + 68 * (DONANTE + 1)])
    assert donante[42] != 0 and struct.unpack_from("<H", donante, 34)[0] + 3 != 2889
    fila = bytearray(donante)
    struct.pack_into("<H", fila, 34, ID_TEXTO - 3)   # nameIndex
    struct.pack_into("<H", fila, 38, 256 * ORD + 6)  # p38
    fila[39] = ORD                                    # ordinal
    assert fila[42] != 0
    items[64 + 68 * FILA_NUEVA:64 + 68 * (FILA_NUEVA + 1)] = fila
    diff983 = [(64 + 68 * FILA_NUEVA + i, donante[i], fila[i])
               for i in range(68) if donante[i] != fila[i]]
    print("#983 fila %d: clon de %d ; %d bytes cambiados (nameIndex, p38, ord)"
          % (FILA_NUEVA, DONANTE, len(diff983)))

    # --- 2. nombre en las 9 tablas ---------------------------------------
    k = 6 * (ID_TEXTO - 4)
    for lang in LANGS:
        e = I_NAME0 + LANGS.index(lang)
        b = bytearray(original[e])
        count = struct.unpack_from("<I", b, 0)[0]
        assert 4 <= ID_TEXTO <= count + 3
        vals, offs, pool = pool_offsets(b, count, 32, 6)
        assert len(offs) > k + 5, (lang, len(offs), k)
        # los 6 slots del id tienen que estar vacios en las 9 lenguas
        assert all(vals[k + j] == b"" for j in range(6)), lang
        textos = [t.encode("utf-8") for t in NOMBRE_SLOTS[lang]]
        assert sum(1 for t in textos if t) == MASCARAS[lang].bit_count(), lang
        for j, t in enumerate(textos):
            assert not t or (NOMBRE in t and t.count(CORCHEA) == 2), (lang, j, t)
        # El pool es una secuencia de cadenas terminadas en NUL: insertar en cada
        # slot desplaza el resto sin alterar ningun contenido ni los registros.
        for j, t in enumerate(textos):
            if not t:
                continue
            at = offs[k + j]                 # la celda vacia es un unico NUL
            b[at:at] = t                     # el NUL ya presente cierra el texto
            for m in range(k + j + 1, len(offs)):
                offs[m] += len(t)
        original[e] = bytes(b)
    print("nombres: id %d (slot %d del pool, 6 vacios) escrito en 9 tablas; "
          "marcador %d B" % (ID_TEXTO, k, len(NOMBRE)))

    # --- 3. descripcion en las 9 tablas ----------------------------------
    for lang in LANGS:
        e = I_DESC0 + LANGS.index(lang)
        original[e] = desc_rebuild(original[e], ID_TEXTO, DESC)
    print("descripciones: id %d escrito en 9 tablas; marcador %d B"
          % (ID_TEXTO, len(DESC)))

    # --- 4. #486[44] y #19[998] -----------------------------------------
    plantilla = bytearray(original[I486][64 + 12 * 6:64 + 12 * 7])  # donante ord 6
    assert original[I486][64 + 12 * ORD:64 + 12 * (ORD + 1)] == b"\x00" * 12
    struct.pack_into("<HHH", plantilla, 0, PISTA19, 0, 0)
    link[64 + 12 * ORD:64 + 12 * (ORD + 1)] = plantilla
    assert struct.unpack_from("<IHHI", cue, 64 + 12 * PISTA19) == (0, 0, 0, 256)
    struct.pack_into("<IHHI", cue, 64 + 12 * PISTA19, CUE, DUR, BUCLE, FLAGS)
    print("#486[%d] = %s ; #19[%d] = cue %d, %d s, bucle %d, flags %d"
          % (ORD, plantilla.hex(" "), PISTA19, CUE, DUR, BUCLE, FLAGS))

    replace = {I983: bytes(items), I486: bytes(link), I19: bytes(cue)}
    replace.update({e: original[e] for e in range(I_DESC0, I_DESC0 + 9)})
    replace.update({e: original[e] for e in range(I_NAME0, I_NAME0 + 9)})

    # --- 5. contenedor derivado ------------------------------------------
    from pokopia.container.ktgl import write_container, get_compressor, unpack_entry
    comp = get_compressor("auto")
    print("compressor:", comp.name if hasattr(comp, "name") else type(comp).__name__)
    out_idx = os.path.join(out, "LI_C0_R.IDX")
    out_bin = os.path.join(out, "LD_C0_R.BIN")
    write_container(idx_path, bin_path, out_idx, out_bin, replace=replace,
                    compressor=comp, copy_unchanged=True, verbose=True)

    # --- 6. verificacion en frio -----------------------------------------
    nuevos = read_index(out_idx)
    with open(out_bin, "rb") as fh:
        ndata = fh.read()
    changed = sorted(replace)
    same = True
    for i in range(len(idx)):
        old = unpack(data, idx[i], i)
        new = unpack(ndata, nuevos[i], i)
        if i not in replace and old != new:
            same = False
            print("ERROR: entrada %d cambio sin querer" % i)
    print("entradas no tocadas byte a byte: %s (%d/%d)"
          % ("SI" if same else "NO", len(idx) - len(changed), len(idx)))
    v983 = unpack(ndata, nuevos[I983], I983)
    print("verificacion #983: count=%d version=%d len=%d ; fila %d nameIndex=%d p38=%d ord=%d"
          % (struct.unpack_from("<II", v983, 0)[0],
             struct.unpack_from("<I", v983, 4)[0], len(v983), FILA_NUEVA,
             struct.unpack_from("<H", v983, 64 + 68 * FILA_NUEVA + 34)[0],
             struct.unpack_from("<H", v983, 64 + 68 * FILA_NUEVA + 38)[0],
             v983[64 + 68 * FILA_NUEVA + 39]))
    orig983 = original[I983]
    discos = [r for r in range(4600)
              if b"\xe2\x99\xaa" in orig983[64 + 68*r + 0:64 + 68*r + 68]
              and struct.unpack_from("<H", orig983, 64 + 68*r + 34)[0] + 3 >= 2850]
    # criterio estable: las 53 filas del censo
    import json as _json
    censo = _json.load(open(os.path.join(
        os.path.dirname(out), "censo.json"), encoding="utf-8"))
    filas_disco = [d["fila"] for d in censo["discos"]]
    okdisc = all(orig983[64 + 68*r:64 + 68*(r+1)] == v983[64 + 68*r:64 + 68*(r+1)]
                 for r in filas_disco)
    print("los %d discos existentes siguen byte a byte: %s"
          % (len(filas_disco), "SI" if okdisc else "NO"))
    print("fila 3787 byte a byte igual: %s"
          % ("SI" if orig983[64 + 68*3787:64 + 68*3788]
             == v983[64 + 68*3787:64 + 68*3788] else "NO"))
    vlink = unpack(ndata, nuevos[I486], I486)
    vcue = unpack(ndata, nuevos[I19], I19)
    print("verificacion #486[%d]: %s" %
          (ORD, vlink[64 + 12*ORD:64 + 12*(ORD+1)].hex(" ")))
    print("verificacion #19[%d]: %s" %
          (PISTA19, struct.unpack_from("<IHHI", vcue, 64 + 12*PISTA19)))
    # nombre y descripcion leidos del contenedor derivado, en las 9 lenguas
    for lang in LANGS:
        e_n, e_d = I_NAME0 + LANGS.index(lang), I_DESC0 + LANGS.index(lang)
        nb = unpack(ndata, nuevos[e_n], e_n)
        db = unpack(ndata, nuevos[e_d], e_d)
        nslots, _ = pool_slots(nb, 3001, 32, 6, True)
        dslots, _ = pool_slots(db, 3001, 8, 0, False)
        blk = nslots[6 * (ID_TEXTO - 4):6 * (ID_TEXTO - 3)]
        esperado = [t.encode("utf-8") for t in NOMBRE_SLOTS[lang]]
        assert blk == esperado, (lang, blk, esperado)
        mask = sum(1 << i for i, t in enumerate(blk) if t)
        assert mask == MASCARAS[lang], (lang, hex(mask), hex(MASCARAS[lang]))
        for t in blk:
            assert not t or (NOMBRE in t and t.count(CORCHEA) == 2), (lang, t)
        assert dslots[ID_TEXTO] == DESC, (lang, dslots[ID_TEXTO])
        bflag = struct.unpack_from("<I", db, 64 + 8 * ID_TEXTO + 4)[0]
        assert bflag == 1, (lang, bflag)
        print("verificado %-5s: nombre mascara 0x%02X, +0=%r ; desc len=%d b=%d"
              % (lang, mask, blk[0].decode("utf-8"), len(dslots[ID_TEXTO]), bflag))
    assert okdisc and same

    resumen = {
        "fila": FILA_NUEVA, "donante": DONANTE, "id_texto": ID_TEXTO,
        "name_index": ID_TEXTO - 3, "ordinal": ORD, "pista19": PISTA19,
        "cue_id": CUE, "dur_s": DUR, "bucle_s": BUCLE, "flags": FLAGS,
        "diff983": [[o, a, b] for o, a, b in diff983],
        "entradas_tocadas": changed, "discos_originales_iguales": okdisc,
        "entradas_no_tocadas_iguales": same,
        "nombre_sha256": hashlib.sha256(NOMBRE).hexdigest(),
        "descripcion_sha256": hashlib.sha256(DESC).hexdigest(),
        "nombre_slots": NOMBRE_SLOTS, "mascaras": MASCARAS,
        "descripcion_flag_b": 1,
    }
    with open(os.path.join(out, "construccion.json"), "w", encoding="utf-8") as fh:
        json.dump(resumen, fh, indent=2, ensure_ascii=False)
    print("JSON -> %s" % os.path.join(out, "construccion.json"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
