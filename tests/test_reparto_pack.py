"""H3 (`t_3226fea5`): geometría y reparto de discos en #69/#1227 + retirada.

Sin dump: geometría declarada en registry, validación de la retirada (estáticos,
tope por canciones, duplicados) y ediciones generadas. Con dump (PKP_ROMFS):
medidas de inventario (58 discos, 10 estáticos, 48 retirables, 223 casillas
libres en 8 grupos) y simulación en memoria de entrada + retirada sobre el blob
de #69 (sin escribir nada en el dump).
"""
from __future__ import annotations

import os
import struct
from types import SimpleNamespace

import pytest

from pokopia import reparto
from pokopia.tables import registry
from tools.mixtapes import inventario as inv_mod
from tools.mixtapes import reparto_pack as RP

DUMP = os.environ.get("PKP_ROMFS", "")


def _celda_vacia(row):
    return reparto.Celda(row, 0, 0, 0xFFFF, 0xFFFF, 0, 0, reparto.CELDA_VACIA_GRUPO)


def _celda_disco(row, item, grupo):
    return reparto.Celda(row, item, 1, 0xFFFF, 0xFFFF, 10, 0, grupo)


class FakeInv:
    def __init__(self, discos=None, celdas=None):
        self.discos = discos or []
        self.celdas_69 = celdas or []

    def grupos_69(self):
        return reparto.grupos_no_vacios(self.celdas_69)

    def celdas_vacias_69(self):
        return reparto.celdas_vacias(self.celdas_69)

    def retirables(self):
        return [d for d in self.discos if not d.estatico and d.grupos_69]

    def estaticos(self):
        return [d for d in self.discos if d.estatico]


def _disco(row, estatico=False, grupos=()):
    return SimpleNamespace(row=row, estatico=estatico, grupos_69=list(grupos))


def test_spec_69_y_1227_geometria_declarada():
    s69 = registry.get(69, "3.0.0")
    s1227 = registry.get(1227, "3.0.0")
    assert (s69.header, s69.stride, s69.count) == (64, 12, 512)
    assert s69.row_offset(280) == 64 + 12 * 280
    assert s69.records_end == 6208
    assert (s1227.header, s1227.stride, s1227.count) == (64, 28, 5500)
    assert s1227.row_offset(1) == 64 + 28
    assert [f.name for f in s69.fields] == ["item", "a", "b", "c", "d", "e", "grupo"]
    assert [f.name for f in s1227.fields][-2:] == ["flags", "reservado"]
    assert struct.calcsize(reparto.FORMA_CELDA) == 12
    assert struct.calcsize(reparto.FORMA_SET) == 28


def test_validar_retirada_estaticos_tope_duplicados_y_faltas():
    inv = FakeInv(discos=[_disco(3751, True, [256]), _disco(2279, False, [1280, 4352]),
                          _disco(2280, False, []), _disco(2281, False, [9])])
    assert RP.validar_retirada(inv, [2279, 2281], 2) == []
    e = RP.validar_retirada(inv, [3751], 10)
    assert any("estático" in x for x in e)
    e = RP.validar_retirada(inv, [2279, 2279], 10)
    assert any("repetidos" in x for x in e)
    e = RP.validar_retirada(inv, [2280], 10)
    assert any("no tiene filas" in x for x in e)
    e = RP.validar_retirada(inv, [2279, 2281], 1)
    assert any("tope" in x for x in e)
    e = RP.validar_retirada(inv, [9999], 10)
    assert any("no es una fila de disco vanilla" in x for x in e)


def test_planificar_entrada_y_ediciones_forma_medida():
    celdas = [_celda_vacia(r) for r in range(20, 60)]
    celdas += [_celda_disco(1, 2279, 9), _celda_disco(2, 2279, 256)]
    inv = FakeInv(discos=[_disco(2279, False, [9, 256]), _disco(3751, True, [256])],
                  celdas=celdas)
    assert inv.grupos_69() == [9, 256]
    grupos, por_disco = RP.planificar_entrada(inv, 2)
    assert grupos == [9, 256] and len(por_disco) == 2
    eds = RP.ediciones_entrada(inv, 54, por_disco[0], grupos)
    assert len(eds) == 2
    assert all(e["tabla"] == 69 and e["expect"] == reparto.CELDA_VACIA.hex() for e in eds)
    assert eds[0]["value"] == struct.pack("<HHHHBBH", 54, 1, 0xFFFF, 0xFFFF, 10, 0, 9).hex()
    assert eds[1]["value"] == struct.pack("<HHHHBBH", 54, 1, 0xFFFF, 0xFFFF, 10, 0, 256).hex()
    with pytest.raises(ValueError):
        RP.ediciones_entrada(inv, 0, por_disco[0], grupos)
    ret = RP.ediciones_retirada(inv, [2279])
    assert [e["row"] for e in ret] == [1, 2]
    assert all(e["value"] == reparto.CELDA_VACIA.hex() for e in ret)
    tabla = RP.tabla_antes_despues(inv, eds, ret)
    assert tabla == {"celdas_69_con_item_antes": 2, "celdas_69_vacias_antes": 40,
                     "entrada_celdas": 2, "retirada_celdas": 2,
                     "celdas_69_con_item_despues": 2, "celdas_69_vacias_despues": 40}


@pytest.mark.skipif(not DUMP or not os.path.isdir(DUMP),
                    reason="sin dump real (define PKP_ROMFS)")
def test_dump_medidas_y_simulacion_entrada_retirada_en_memoria():
    inv = inv_mod.cargar(DUMP)
    assert len(inv.discos) == 58
    assert len(inv.estaticos()) == 10
    assert [d.row for d in inv.estaticos()] == list(reparto.ESTATICOS_FILAS)
    assert len(inv.retirables()) == 48
    assert len(inv.grupos_69()) == 8
    assert len(inv.celdas_vacias_69()) == 223
    # ningún estático queda fuera de #69: 10 estáticos × 6 grupos = 60 celdas
    est = {d.row for d in inv.estaticos()}
    assert sum(1 for c in inv.celdas_69 if c.item in est) == 60
    blob = bytearray(inv.blobs[inv_mod.REPARTO_GRUPOS])
    grupos, por_disco = RP.planificar_entrada(inv, 12)
    eds = []
    for i, filas in enumerate(por_disco):
        eds += RP.ediciones_entrada(inv, 40 + i, filas, grupos)
    ret = RP.ediciones_retirada(inv, [2279, 2595])
    for e in eds + ret:
        o = 64 + 12 * e["row"]
        assert bytes(blob[o:o + 12]).hex() == e["expect"]
        blob[o:o + 12] = bytes.fromhex(e["value"])
    celdas = reparto.leer_celdas(bytes(blob))
    assert sum(1 for c in celdas if c.item) == 288 + len(eds) - len(ret)
    assert sum(1 for c in celdas if c.pack() == reparto.CELDA_VACIA) == 223 - len(eds) + len(ret)
    assert not [c for c in celdas if c.item in (2279, 2595)]
    for i in range(12):
        cs = [c for c in celdas if c.item == 40 + i]
        assert [c.grupo for c in cs] == sorted(grupos)
        assert all((c.a, c.b, c.c, c.d, c.e) == (1, 0xFFFF, 0xFFFF, 10, 0) for c in cs)
    # los estáticos conservan sus 60 celdas exactas
    for d in inv.estaticos():
        assert [c.pack() for c in celdas if c.item == d.row] == \
               [c.pack() for c in inv.celdas_69 if c.item == d.row]
    assert bytes(blob) != inv.blobs[inv_mod.REPARTO_GRUPOS]
