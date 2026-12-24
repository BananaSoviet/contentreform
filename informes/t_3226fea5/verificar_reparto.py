"""Verificación en frío H3: dump (solo lectura) vs copia con el pack aplicado.

Uso:
    python3.11 informes/t_3226fea5/verificar_reparto.py <dump_romfs> <copia_romfs> \
        <pack_dir> [<salida.json>]

Comprueba sobre el contenedor real (no sobre mod.toml):
  * #69: antes/después (celdas con item, casillas vacías), 8 filas por disco
    nuevo en los 8 grupos, 0 filas de los retirados, 60 celdas de los 10
    estáticos intactas.
  * #1227 byte a byte igual (el mecanismo no lo toca).
  * #1097 de los retirados y de los estáticos byte a byte igual.
  * layout: mismo nº de entradas de índice (12.298), mismo tamaño
    descomprimido por entrada; solo cambian las tablas editadas.
"""
from __future__ import annotations

import hashlib
import json
import os
import struct
import sys

KIT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if KIT not in sys.path:
    sys.path.insert(0, KIT)

from pokopia import reparto  # noqa: E402
from pokopia.container import ktgl  # noqa: E402


def md5(b: bytes) -> str:
    return hashlib.md5(b).hexdigest()


def leer_tablas(romfs):
    idx = ktgl.read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    with open(os.path.join(romfs, "LD_C0_R.BIN"), "rb") as fh:
        data = fh.read()
    return idx, data


def tabla(idx, data, i):
    return ktgl.unpack_entry(data, idx[i], index=i)


def main(argv):
    dump, copia, pack_dir = argv[1], argv[2], argv[3]
    out_json = argv[4] if len(argv) > 4 else None
    res = json.load(open(os.path.join(pack_dir, "construccion.json"), encoding="utf-8"))
    rep = res["reparto"]
    discos = res["discos"]
    filas_nuevas = [d["fila"] for d in discos]
    retirados = rep["retirados_filas_1097"]
    estaticos = rep["estaticos_protegidos"]
    grupos = rep["grupos_69"]
    out = {"ok": False, "checks": {}, "fallos": []}

    def check(nombre, cond, detalle=None):
        out["checks"][nombre] = {"ok": bool(cond), "detalle": detalle}
        if not cond:
            out["fallos"].append(nombre)

    idx0, bin0 = leer_tablas(dump)
    idx1, bin1 = leer_tablas(copia)
    check("indice_mismo_numero_entradas", len(idx0) == len(idx1), [len(idx0), len(idx1)])

    # 1) layout: solo cambian #69/#537/#23/#1097 y los textpool (que crecen al
    #    añadir nombres/Detalles); el resto de las 12.298 entradas queda igual
    #    y con la misma longitud descomprimida.
    TEXTPOOL = set(range(4905, 4914)) | set(range(4914, 4923))
    cambiadas, long_distinta, txt_crecen = [], [], []
    for i in range(len(idx0)):
        b0 = tabla(idx0, bin0, i)
        b1 = tabla(idx1, bin1, i)
        if len(b0) != len(b1):
            if i in TEXTPOOL:
                txt_crecen.append((i, len(b0), len(b1)))
            else:
                long_distinta.append((i, len(b0), len(b1)))
        if b0 != b1:
            cambiadas.append(i)
    permitidas = {69, 537, 23, 1097} | TEXTPOOL
    check("misma_longitud_descomprimida_salvo_textpool", not long_distinta, long_distinta[:5])
    check("solo_cambian_tablas_esperadas", set(cambiadas) <= permitidas,
          sorted(set(cambiadas) - permitidas))
    check("textpool_solo_crece_en_las_18", len(txt_crecen) == 18
          and all(i in TEXTPOOL for i, _, _ in txt_crecen), txt_crecen[:5])
    out["tablas_cambiadas"] = cambiadas
    out["bytes_BIN"] = {"dump": len(bin0), "copia": len(bin1)}
    out["bytes_IDX"] = {"dump": os.path.getsize(os.path.join(dump, "LI_C0_R.IDX")),
                        "copia": os.path.getsize(os.path.join(copia, "LI_C0_R.IDX"))}
    out["bytes_BIN_delta"] = len(bin1) - len(bin0)

    # 2) #69 antes / después
    c0 = reparto.leer_celdas(tabla(idx0, bin0, 69))
    c1 = reparto.leer_celdas(tabla(idx1, bin1, 69))
    con0 = [c for c in c0 if c.item]
    con1 = [c for c in c1 if c.item]
    vac0 = [c for c in c0 if c.pack() == reparto.CELDA_VACIA]
    vac1 = [c for c in c1 if c.pack() == reparto.CELDA_VACIA]
    check("69_antes_288_con_item", len(con0) == 288, len(con0))
    check("69_antes_223_vacias", len(vac0) == 223, len(vac0))
    check("69_despues_con_item", len(con1) == rep["tabla"]["celdas_69_con_item_despues"],
          {"medido": len(con1), "esperado": rep["tabla"]["celdas_69_con_item_despues"]})
    check("69_despues_vacias", len(vac1) == rep["tabla"]["celdas_69_vacias_despues"],
          {"medido": len(vac1), "esperado": rep["tabla"]["celdas_69_vacias_despues"]})
    out["69"] = {
        "md5_antes": md5(tabla(idx0, bin0, 69)), "md5_despues": md5(tabla(idx1, bin1, 69)),
        "celdas_con_item_antes": len(con0), "celdas_con_item_despues": len(con1),
        "vacias_antes": len(vac0), "vacias_despues": len(vac1),
        "nuevas_filas": {}, "retirados": {}, "estaticos_celdas": {},
    }

    # 2a) entrada: cada disco nuevo, 8 filas, un grupo cada una, forma medida
    ok_entrada = True
    for fila in filas_nuevas:
        cs = sorted((c for c in c1 if c.item == fila), key=lambda c: c.grupo)
        good = (len(cs) == len(grupos) and [c.grupo for c in cs] == sorted(grupos)
                and all((c.a, c.b, c.c, c.d, c.e) == (1, 0xFFFF, 0xFFFF, 10, 0) for c in cs))
        ok_entrada &= good
        out["69"]["nuevas_filas"][str(fila)] = {
            "filas": [c.row for c in cs], "grupos": [c.grupo for c in cs],
            "forma_medida": good,
            "hex": [c.pack().hex() for c in cs],
        }
    check("69_entrada_cada_disco_8_grupos_forma_medida", ok_entrada)

    # 2b) retirada: 0 celdas en #69; #1097 intacto
    t1097_0 = tabla(idx0, bin0, 1097)
    t1097_1 = tabla(idx1, bin1, 1097)
    ok_ret = True
    for r in retirados:
        cs = [c for c in c1 if c.item == r]
        antes = sorted(c.row for c in c0 if c.item == r)
        fila_igual = (t1097_0[64 + 56 * r:64 + 56 * (r + 1)]
                      == t1097_1[64 + 56 * r:64 + 56 * (r + 1)])
        ok_ret &= (not cs) and bool(antes) and fila_igual
        out["69"]["retirados"][str(r)] = {
            "filas_antes": antes, "celdas_despues": len(cs),
            "todas_vacias": all(c.pack() == reparto.CELDA_VACIA for c in c1
                                if c.row in antes) if antes else False,
            "1097_intacta": fila_igual,
        }
    check("69_retirada_sin_celdas_y_1097_intacta", ok_ret)

    # 2c) estáticos: mismas celdas de #69 byte a byte, #1097 y #1227 intactos
    t1227_0, t1227_1 = tabla(idx0, bin0, 1227), tabla(idx1, bin1, 1227)
    by0 = {c.row: c for c in c0}
    by1 = {c.row: c for c in c1}
    ok_est = True
    for e in estaticos:
        filas = sorted(c.row for c in c0 if c.item == e)
        iguales69 = all(by0[r].pack() == by1[r].pack() for r in filas)
        igual1097 = (t1097_0[64 + 56 * e:64 + 56 * (e + 1)]
                     == t1097_1[64 + 56 * e:64 + 56 * (e + 1)])
        ok_est &= iguales69 and igual1097 and len(filas) > 0
        out["69"]["estaticos_celdas"][str(e)] = {
            "filas_69": filas, "mismas_celdas": iguales69, "1097_intacta": igual1097,
        }
    check("estaticos_10_celdas_69_y_1097_intactas", ok_est and len(estaticos) == 10,
          {"estaticos": len(estaticos)})
    check("1227_byte_a_byte_igual", t1227_0 == t1227_1, md5(t1227_0))
    out["1227_md5"] = md5(t1227_0)

    # 3) #1097 solo cambian las filas nuevas; resto de filas vanilla intactas
    plantilla = t1097_0[64:64 + 56]
    diff_1097 = []
    for r in range(6000):
        a = t1097_0[64 + 56 * r:64 + 56 * (r + 1)]
        b = t1097_1[64 + 56 * r:64 + 56 * (r + 1)]
        if a != b:
            diff_1097.append(r)
    check("1097_solo_cambian_filas_nuevas", sorted(diff_1097) == sorted(filas_nuevas),
          {"cambiadas": diff_1097, "nuevas": filas_nuevas})
    check("1097_vanilla_58_discos_intactos",
          all(t1097_0[64 + 56 * r:64 + 56 * (r + 1)] == t1097_1[64 + 56 * r:64 + 56 * (r + 1)]
              for r in range(6000) if r not in filas_nuevas), None)
    out["1097"] = {"filas_cambiadas": diff_1097, "nuevas": filas_nuevas}

    # 4) #537 y #23: solo filas nuevas asignadas
    t537_0, t537_1 = tabla(idx0, bin0, 537), tabla(idx1, bin1, 537)
    t23_0, t23_1 = tabla(idx0, bin0, 23), tabla(idx1, bin1, 23)
    d537 = [r for r in range(201) if t537_0[64 + 24 * r:64 + 24 * (r + 1)] != t537_1[64 + 24 * r:64 + 24 * (r + 1)]]
    d23 = [r for r in range(1001) if t23_0[64 + 12 * r:64 + 12 * (r + 1)] != t23_1[64 + 12 * r:64 + 12 * (r + 1)]]
    esperadas_537 = sorted(d["ordinal"] for d in discos)
    esperadas_23 = sorted(cr for d in discos for v in d["versiones"] for cr in v["cue_rows"].values())
    check("537_solo_ordinales_nuevos", d537 == esperadas_537, {"cambiadas": d537, "esperadas": esperadas_537})
    check("23_solo_filas_cue_nuevas", d23 == esperadas_23, {"cambiadas": d23, "esperadas": esperadas_23})
    out["537"] = {"filas_cambiadas": d537}
    out["23"] = {"filas_cambiadas": d23}

    # 5) textos: solo cambian las tablas 4905..4913 y 4914..4922 (salvo alguna ya editada)
    out["tablas_cambiadas"] = cambiadas
    esperadas_txt = list(range(4905, 4914)) + list(range(4914, 4923))
    check("textos_solo_tablas_4905_4913_y_4914_4922",
          set(cambiadas) - {69, 537, 23, 1097} <= set(esperadas_txt),
          sorted(set(cambiadas) - {69, 537, 23, 1097}))

    out["ok"] = not out["fallos"]
    txt = json.dumps(out, indent=2, ensure_ascii=False)
    if out_json:
        with open(out_json, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(txt + "\n")
    print(txt)
    return 0 if out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
