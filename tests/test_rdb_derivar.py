"""`pokopia.rdb.derivar_root_rdb`: parcheo de campos de `root.rdb` con comprobacion.

Todo sintetico. Fija: cada (antes, despues) se comprueba contra el valor que hay;
solo cambian los bytes declarados; el tamano y las demas entradas no se tocan;
una entrada movida en el `.fdata` (`desplazamientos`) apunta su `fdata_offset`;
errores por `fdata_index`, cola de srst que no es External y valor inesperado.
"""
from __future__ import annotations

import hashlib
import struct

import pytest

from pokopia import rdb

BANCO = 0x3A160928
SRST = 0x272C6EFB
A, B, C, S = 0x000000A1, 0x000000B2, 0x000000C3, SRST
TK_SRSA = 0xBBD39F2D
TK_SRST = 0x0D34474D


def _entrada(name_hash: int, tkid: int, file_size: int, *, fdata_offset: int,
             entry_off: int, fdata_index: int = 6, magia: int = 0x401,
             extras: bytes = b"\x00" * 8) -> bytes:
    cola = struct.pack("<HIIHB", magia, fdata_offset, entry_off, fdata_index, 0)
    cuerpo = extras + cola
    tam = 0x30 + len(cuerpo)
    buf = bytearray(tam)
    buf[:8] = b"IDRK0000"
    struct.pack_into("<3Q", buf, 8, tam, 0x0D, file_size)
    struct.pack_into("<4I", buf, 32, 1, name_hash, tkid, 0x400000)
    buf[0x30:0x30 + len(cuerpo)] = cuerpo
    return bytes(buf)


def _rdb(entradas: list[bytes], ruta) -> str:
    buf = bytearray(0x20)
    buf[:8] = b"_DRK0000"
    struct.pack_into("<I", buf, 8, 0x20)
    struct.pack_into("<I", buf, 16, len(entradas))
    partes = [bytes(buf)]
    for e in entradas:
        partes.append(e)
        resto = len(e) % 4
        if resto:
            partes.append(b"\x00" * (4 - resto))
    with open(ruta, "wb") as fh:
        fh.write(b"".join(partes))
    return str(ruta)


def _origen(tmp_path) -> str:
    """Cinco entradas: A, BANCO, B, S (srst) y C."""
    return _rdb([
        _entrada(A, TK_SRSA, 5000, fdata_offset=0x100, entry_off=1000),
        _entrada(BANCO, TK_SRSA, 121520, fdata_offset=0x200, entry_off=19236),
        _entrada(B, TK_SRSA, 4000, fdata_offset=0x300, entry_off=900),
        _entrada(S, TK_SRST, 946606880, fdata_offset=946606936, entry_off=946606936,
                 magia=0x0C01),
        _entrada(C, TK_SRSA, 3000, fdata_offset=0x400, entry_off=800),
    ], tmp_path / "root.rdb")


def _por_hash(ruta: str) -> dict[int, rdb.Entrada]:
    return {e.name_hash: e for e in rdb.leer(ruta)}


def test_leer_reconoce_las_dos_colas(tmp_path):
    ents = _por_hash(_origen(tmp_path))
    assert ents[BANCO].magia_cola == 0x401
    assert ents[BANCO].fdata_offset == 0x200 and ents[BANCO].entry_off == 19236
    assert ents[S].magia_cola == 0x0C01
    assert ents[S].entry_off == 946606936        # size_in_container en la cola External
    assert ents[S].fdata_index == 6


def test_derivar_cambia_solo_los_campos_pedidos(tmp_path):
    origen = _origen(tmp_path)
    antes = open(origen, "rb").read()
    destino = str(tmp_path / "root-derivado.rdb")
    res = rdb.derivar_root_rdb(
        origen, destino,
        bancos={BANCO: {"file_size": (121520, 260000), "entry_off": (19236, 60000)}},
        srsts={SRST: {"file_size": (946606880, 960000000),
                      "size_in_container": (946606936, 960000056)}},
        desplazamientos={B: (0x300, 0x400), C: (0x400, 0x500)},
        fdata_index=6)
    despues = _por_hash(destino)
    assert despues[BANCO].file_size == 260000
    assert despues[BANCO].entry_off == 60000
    assert despues[BANCO].fdata_offset == 0x200        # el banco no se mueve
    assert despues[S].file_size == 960000000
    assert despues[S].entry_off == 960000056
    assert despues[B].fdata_offset == 0x400
    assert despues[C].fdata_offset == 0x500
    assert despues[A].fdata_offset == 0x100            # las de delante, intactas
    assert despues[A].entry_off == 1000 and despues[A].file_size == 5000
    assert len(despues) == 5
    assert len(res["cambios"]) == 6
    # solo cambian bytes dentro de los campos declarados
    dif = [i for i, (x, y) in enumerate(zip(antes, open(destino, "rb").read())) if x != y]
    rangos = []
    for e in rdb.leer(origen):
        if e.name_hash == BANCO:
            rangos += [(e.offset + 24, e.offset + 32),
                       (e.offset + e.entry_size - 7, e.offset + e.entry_size - 3)]
        if e.name_hash == SRST:
            rangos += [(e.offset + 24, e.offset + 32),
                       (e.offset + e.entry_size - 13 + 6, e.offset + e.entry_size - 13 + 10)]
        if e.name_hash in (B, C):
            rangos += [(e.offset + e.entry_size - 11, e.offset + e.entry_size - 7)]
    assert dif and all(any(a <= i < b for a, b in rangos) for i in dif)
    assert res["bytes_distintos"] == len(dif)
    assert res["sha256"] == hashlib.sha256(open(destino, "rb").read()).hexdigest()
    assert len(open(destino, "rb").read()) == len(antes)


def test_derivar_sin_cambios_es_copia_identica(tmp_path):
    origen = _origen(tmp_path)
    destino = str(tmp_path / "copia.rdb")
    res = rdb.derivar_root_rdb(origen, destino)
    assert open(destino, "rb").read() == open(origen, "rb").read()
    assert res["cambios"] == [] and res["bytes_distintos"] == 0


def test_valor_inesperado_para_sin_escribir(tmp_path):
    origen = _origen(tmp_path)
    destino = tmp_path / "no.rdb"
    with pytest.raises(rdb.RdbError, match="se esperaba"):
        rdb.derivar_root_rdb(origen, str(destino),
                             bancos={BANCO: {"file_size": (999, 1000)}})
    assert not destino.exists()
    with pytest.raises(rdb.RdbError, match="se esperaba"):
        rdb.derivar_root_rdb(origen, str(destino),
                             desplazamientos={B: (0x999, 0xAAA)})
    assert not destino.exists()


def test_fdata_index_que_no_casa(tmp_path):
    origen = _origen(tmp_path)
    destino = tmp_path / "no.rdb"
    with pytest.raises(rdb.RdbError, match="fdata_index"):
        rdb.derivar_root_rdb(origen, str(destino),
                             desplazamientos={B: (0x300, 0x400)}, fdata_index=7)
    with pytest.raises(rdb.RdbError, match="fdata_index"):
        rdb.derivar_root_rdb(origen, str(destino),
                             bancos={BANCO: {"file_size": (121520, 130000)}},
                             fdata_index=7)
    assert not destino.exists()


def test_srst_sin_cola_external_se_rechaza(tmp_path):
    origen = _rdb([_entrada(S, TK_SRST, 100, fdata_offset=10, entry_off=100, magia=0x401)],
                  tmp_path / "raro.rdb")
    with pytest.raises(rdb.RdbError, match="External"):
        rdb.derivar_root_rdb(origen, str(tmp_path / "no.rdb"),
                             srsts={SRST: {"file_size": (100, 200),
                                           "size_in_container": (100, 100)}})


def test_hash_ausente_o_repetido(tmp_path):
    origen = _origen(tmp_path)
    with pytest.raises(rdb.RdbError, match="0 entradas"):
        rdb.derivar_root_rdb(origen, str(tmp_path / "no.rdb"),
                             bancos={0xDEADBEEF: {"file_size": (1, 2)}})
    doble = _rdb([_entrada(BANCO, TK_SRSA, 1, fdata_offset=0, entry_off=1),
                  _entrada(BANCO, TK_SRSA, 1, fdata_offset=0, entry_off=1)],
                 tmp_path / "doble.rdb")
    with pytest.raises(rdb.RdbError, match="2 entradas"):
        rdb.derivar_root_rdb(doble, str(tmp_path / "no.rdb"),
                             bancos={BANCO: {"file_size": (1, 2)}})
