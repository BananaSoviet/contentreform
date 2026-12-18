"""Resolvedor item -> entidad -> G1M/MTL/KTID -> G1T contra el dump real.

Sin nombres del juego en el codigo (docs/NORMA-CONTENIDO-Y-PUBLICACION.md §1):
los casos se fijan por id de #983, hash y tamano de fichero. Se saltan si no hay
PKP_ROMFS. El indice de kidsobjdb se construye una sola vez por sesion.
"""
from __future__ import annotations

import json
import os
import struct

import pytest

from pokopia import catalog, fdata
from tools import resolver_item_asset as r_item

IDIOMAS_PRUEBA = (1002, 1510, 1586)
HASHES_ESPERADOS = {
    1002: (0xDD4D89E3, 0xA8C5734B, 5),
    1510: (0x566185C1, 0x87BDAD29, 7),
    1586: (0xA2EEC504, 0xDAB32D6C, 6),
}


@pytest.fixture(scope="module")
def resultados():
    romfs = os.environ.get("PKP_ROMFS")
    if not romfs:
        pytest.skip("sin PKP_ROMFS (dump no disponible)")
    if not os.path.isfile(os.path.join(romfs, "LI_C0_R.IDX")):
        pytest.skip("PKP_ROMFS no es un contenedor KTGL")
    from pokopia import bases

    base = bases.detect_env()
    if base is not None and not base.catalog_names:
        pytest.skip("sin catalogo de objetos identificado en la base %s" % base.name)
    r = r_item.Resolvedor(romfs)
    return romfs, {i: r.resolver(i) for i in IDIOMAS_PRUEBA}


def test_los_tres_items_resuelven_sin_fallos(resultados):
    _romfs, res = resultados
    for iid, dato in res.items():
        assert dato["fallos"] == [], (iid, dato["fallos"])
        assert dato["entidad_hash"]
        assert len(dato["slots_textura"]) == HASHES_ESPERADOS[iid][2]


def test_salto_por_indice_ref_a_partid(resultados):
    _romfs, res = resultados
    from pokopia import bases

    pieza_stride = 84 if bases.current().name == "3.0.0" else 80
    for dato in res.values():
        assert dato["ref_a"] > 0
        assert dato["part_id"] is not None and 0 <= dato["part_id"] < 4096
        assert len(bytes.fromhex(dato["fila_41_hex"])) == 16
        assert len(bytes.fromhex(dato["fila_40_hex"])) == pieza_stride
        assert struct.unpack_from("<H", bytes.fromhex(dato["fila_40_hex"]))[0] == dato["part_id"]


def test_hash_de_entidad_y_de_fichero(resultados):
    romfs, res = resultados
    cat = catalog.load(romfs)
    for iid, dato in res.items():
        ent_hash, g1m_hash, _n = HASHES_ESPERADOS[iid]
        assert int(dato["entidad_hash"], 16) == cat.hash_for(dato["entidad"]) == ent_hash
        assert int(dato["assets"]["g1m"]["hash"], 16) == g1m_hash
        for ext, info in dato["assets"].items():
            assert catalog.kt_hash(info["expresion"]) == int(info["hash"], 16)
            assert info["hash"].startswith("0x") and info["entradas"]
            assert info["entradas"][0]["type"] == ext


def test_cada_slot_da_una_entrada_g1t_real(resultados):
    romfs, res = resultados
    base = os.path.join(romfs, "motor_asset_re", "KIDS_PLATFORM_OUNCE")
    vistos = set()
    for dato in res.values():
        slots = dato["slots_textura"]
        assert len({s["slot"] for s in slots}) == len(slots)
        for s in slots:
            assert int(s["g1t"], 16) == int(s["g1t"], 16)  # formato hex valido
            assert s["entradas"], s
            assert s["entradas"][0]["type"] == "g1t"
            assert int(s["g1t"], 16) not in vistos or s["slot"] == 1
            vistos.add(int(s["g1t"], 16))
            ruta = os.path.join(base, s["entradas"][0]["fdata"])
            offset = int(s["entradas"][0]["offset"], 16)
            entrada = next(e for e in fdata.iter_entries(ruta) if e.offset == offset)
            assert entrada.name_hash == int(s["g1t"], 16)


def test_cadenas_literales_y_contador(resultados):
    _romfs, res = resultados
    for dato in res.values():
        texto = r_item.formato(dato)
        assert "#983[%d] +34 nameIndex=" % dato["item_id"] in texto
        assert "#983[%d] +12 ref_a=" % dato["item_id"] in texto
        assert "R_G1M［" in texto and "P_G1T" in texto
        assert "FALLOS: 0" in texto
        assert json.loads(json.dumps(dato))["fallos"] == []
