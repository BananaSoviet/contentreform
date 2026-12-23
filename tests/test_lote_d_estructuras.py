"""Lote D — capacidad de estructuras (#40/#41/#43/#44) y paquetes g1s.

Las pruebas sinteticas no leen el dump. La ultima, si hay PKP_ROMFS, repite la
edicion sobre una copia y comprueba que el original queda intacto.
"""
from __future__ import annotations

import os
import shutil
import struct

import pytest

from pokopia import bases, paths, tables
from pokopia.container import compare_payloads, read_container, unpack_entry, verify, write_container
from pokopia.estructuras import read_property, variation_chain, write_property
from pokopia.g1s import (G1sError, Package, pack_package, parse_package,
                         set_shader_name, validar)

_B = bases.current()
ITEM = _B.item_table
COUNT = _B.item_count
STRIDE = _B.item_stride
VAR = _B.variations_table
PIEZAS = _B.pieces_table
PIEZA_STRIDE = 80 if _B.name == "2.0.1a" else 84
T43 = _B.table43
G1S = _B.g1s_entry


def _blob41() -> bytes:
    """Payload sintetico con la geometria medida de la tabla de variaciones."""
    buf = bytearray(64 + 4096 * 16)
    struct.pack_into("<II", buf, 0, 4096, 3)
    return bytes(buf)


def _shader(name: bytes, size: int = 0x80) -> bytearray:
    data = bytearray(size)
    data[0:8] = b"_S2G7000"
    struct.pack_into("<I", data, 8, size)
    data[16:16 + len(name)] = name
    return data


def _paquete(nombres: list[bytes]) -> bytes:
    shaders = [_shader(n) for n in nombres]
    sizes = [len(s) for s in shaders]
    offsets = []
    pos = 4 + 8 * len(shaders)
    for size in sizes:
        offsets.append(pos)
        pos += size
    buf = bytearray(struct.pack("<I", len(shaders)))
    for off, size in zip(offsets, sizes):
        buf += struct.pack("<II", off, size)
    for shader in shaders:
        buf += shader
    return bytes(buf)


def test_tabla_43_tiene_geometria_declarada():
    """Antes del lote D #43 no tenia spec: el mod avisaba de stride desconocido."""
    spec = tables.get(T43)
    assert spec is not None
    assert (spec.header, spec.stride, spec.count) == (64, 8, 4096)


def test_propiedad_se_escribe_solo_en_la_fila_destino():
    original = _blob41()
    cambiado = write_property(original, VAR, row=7, offset=4, value=1234, typ="u16")
    esperado = {64 + 7 * 16 + 4, 64 + 7 * 16 + 5}
    reales = {i for i, (a, b) in enumerate(zip(original, cambiado)) if a != b}
    assert reales == esperado
    assert read_property(cambiado, VAR, 7, 4, "u16") == 1234
    assert cambiado[:64] == original[:64]


def test_propiedad_rechaza_fuera_de_alcance_y_cruce_de_fila():
    blob = _blob41()
    with pytest.raises(ValueError, match="fuera del alcance"):
        write_property(blob, ITEM, 0, 12, 1, "u16")
    with pytest.raises(ValueError, match="stride"):
        write_property(blob, VAR, 0, 15, 1, "u16")
    with pytest.raises(ValueError, match="payload"):
        write_property(blob[:-1], VAR, 0, 4, 1, "u16")
    with pytest.raises(ValueError, match="fila"):
        read_property(blob, VAR, 4096, 4, "u16")


def test_cadena_ficha_variacion_pieza():
    item = bytearray(64 + COUNT * STRIDE)
    struct.pack_into("<II", item, 0, COUNT, 3)
    struct.pack_into("<H", item, 64 + 100 * STRIDE + 12, 7)
    var = bytearray(_blob41())
    struct.pack_into("<H", var, 64 + 7 * 16 + 4, 55)
    piezas = bytearray(64 + 4096 * PIEZA_STRIDE)
    struct.pack_into("<I", piezas, 0, 4096)
    assert variation_chain(bytes(item), 100, bytes(var), bytes(piezas)) == {
        "item_row": 100, "variation_row": 7, "part_id": 55, "piece_row": 55,
    }


def test_g1s_paquete_roundtrip_y_cambio_de_nombre():
    blob = _paquete([b"PB2-TEST-UNO", b"SKY2AEX"])
    paquete = parse_package(blob)
    assert isinstance(paquete, Package)
    assert [bytes(s.name).split(b"\x00", 1)[0] for s in paquete.shaders] == [
        b"PB2-TEST-UNO", b"SKY2AEX"]
    assert pack_package(paquete) == blob

    set_shader_name(paquete, 1, b"LOTE-D")
    cambiado = pack_package(paquete)
    diff = {i for i, (a, b) in enumerate(zip(blob, cambiado)) if a != b}
    segundo = parse_package(blob).shaders[1]
    inicio = 4 + 8 * 2 + segundo.size * 1 + 16
    assert diff <= set(range(inicio, inicio + 32))
    assert parse_package(cambiado).shaders[1].name == b"LOTE-D" + b"\x00" * 26


def test_g1s_rechaza_payload_que_no_es_shader():
    with pytest.raises(ValueError, match="magic"):
        parse_package(_paquete([b"NO-SOY-SHADER"]).replace(b"_S2G", b"XXXX", 1))


def test_g1s_escritor_conserva_flags_y_valida_el_modelo():
    blob = _paquete([b"Uno", b"Dos"])
    paquete = parse_package(blob)
    assert pack_package(paquete) == blob
    assert validar(paquete) == []
    # flags (u32 en +0x0c) y relleno del nombre se conservan: no se fijan a un valor
    raw = bytearray(blob)
    struct.pack_into("<I", raw, 4 + 8 * 2 + 0x0C, 0x00100003)
    paquete = parse_package(bytes(raw))
    assert paquete.shaders[0].flags == 0x00100003
    assert pack_package(paquete) == bytes(raw)
    # el modelo invalido se detecta antes de emitir bytes
    paquete.shaders[0].name = b"corto"
    assert validar(paquete)
    with pytest.raises(G1sError, match="nombre"):
        pack_package(paquete)
    paquete = parse_package(blob)
    paquete.shaders[0].name = b"Uno" + b"\x00" * 28 + b"X"
    assert any("NUL" in p for p in validar(paquete))
    with pytest.raises(G1sError, match="NUL"):
        set_shader_name(paquete, 0, b"A\x00B")
    with pytest.raises(G1sError, match="32"):
        set_shader_name(paquete, 0, b"X" * 33)


_ROMFS = None
try:
    _ROMFS = paths.resolve_container(must_exist=False)
except Exception:
    pass
_LISTO = (_ROMFS is not None and os.path.isfile(_ROMFS.idx) and os.path.isfile(_ROMFS.bin))


@pytest.mark.skipif(not _LISTO, reason="sin PKP_ROMFS: no hay copia real que verificar")
def test_copia_real_edita_propiedad_y_nombre_g1s(tmp_path):
    """Sobre copia: dos entradas cambiadas, verify 0, dump intacto."""
    romfs = _ROMFS
    antes = {paths.IDX_NAME: paths.md5_file(romfs.idx),
             paths.BIN_NAME: paths.md5_file(romfs.bin)}
    destino = tmp_path / "copia"
    destino.mkdir()
    idx = os.path.join(destino, paths.IDX_NAME)
    binp = os.path.join(destino, paths.BIN_NAME)
    shutil.copy2(romfs.idx, idx)
    shutil.copy2(romfs.bin, binp)

    entries, data = read_container(romfs.idx, romfs.bin)
    old41 = unpack_entry(data, entries[VAR], index=VAR)
    old5947 = unpack_entry(data, entries[G1S], index=G1S)
    assert len(old41) == 65600
    paquete = parse_package(old5947)
    assert len(paquete.shaders) == 3

    nuevo41 = write_property(old41, VAR, row=2, offset=4, value=1768, typ="u16")
    set_shader_name(paquete, 0, b"LOTE-D-TEST")
    nuevo5947 = pack_package(paquete)

    write_container(romfs.idx, romfs.bin, idx, binp,
                    replace={VAR: nuevo41, G1S: nuevo5947}, verbose=False)
    assert verify(idx, binp, verbose=False)["problems"] == []
    cmp = compare_payloads(romfs.idx, romfs.bin, idx, binp)
    assert cmp["different_count"] == 2 and cmp["different"] == [VAR, G1S]

    entries2, data2 = read_container(idx, binp)
    leido41 = unpack_entry(data2, entries2[VAR], index=VAR)
    leido5947 = unpack_entry(data2, entries2[G1S], index=G1S)
    assert leido41 == nuevo41 and leido5947 == nuevo5947
    assert read_property(leido41, VAR, 2, 4, "u16") == 1768
    assert parse_package(leido5947).shaders[0].name.startswith(b"LOTE-D-TEST")
    assert {paths.IDX_NAME: paths.md5_file(romfs.idx),
            paths.BIN_NAME: paths.md5_file(romfs.bin)} == antes


@pytest.mark.skipif(not _LISTO, reason="sin PKP_ROMFS: no hay copia real que verificar")
def test_g1s_los_6_paquetes_reales_reconstruyen_identicos():
    """Escritor g1s contra el dump 3.0.0: 6/6 paquetes, 3.831.492 B, 132 shaders."""
    if _B.name != "3.0.0":
        pytest.skip("la medicion de 6 paquetes g1s es del contenedor 3.0.0")
    romfs = _ROMFS
    entries, data = read_container(romfs.idx, romfs.bin)
    total = 0
    shaders = 0
    for entry_id in (6207, 6209, 6291, 6292, 6294, 6295):
        blob = unpack_entry(data, entries[entry_id], index=entry_id)
        paquete = parse_package(blob)
        assert validar(paquete) == [], entry_id
        assert pack_package(paquete) == blob, entry_id
        total += len(blob)
        shaders += len(paquete.shaders)
    assert total == 3831492 and shaders == 132
