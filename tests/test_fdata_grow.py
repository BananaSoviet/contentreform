"""`fdata.inject(route="grow")` y `blob_minimo`: la ranura que se queda corta crece.

Todo con ficheros sinteticos; ningun byte del juego. Lo que se fija:

* la entrada ampliada **no se mueve** (mismo offset), su `entry_size` crece lo
  justo y las entradas de detras se copian tal cual desplazadas el mismo delta;
* el delta es multiplo de la alineacion (16 B) y el fichero crece exactamente el
  delta;
* `GrowResult.desplazadas` trae (name_hash, offset_antes, offset_despues) de
  todas las de detras: es lo que hay que apuntar en `root.rdb`;
* los payloads de las de detras se leen igual que antes, y los metadatos con
  crc32 se ponen al dia;
* errores: entrada cruda, hash ausente, flags forzados, mismo fichero.
"""
from __future__ import annotations

import hashlib
import os
import struct
import zlib

import pytest

from pokopia import fdata

G1T = 0xAFBEC60C
KSCL = 0x5599AA51
HASH = 0xCA806E59


def _entrada(name_hash: int, tkid: int, payload: bytes, *, meta: bytes = b"",
             entry_type: int = 0, flags: int = 0) -> bytes:
    return fdata.write_entry(payload, metadata=meta, entry_type=entry_type,
                             name_hash=name_hash, type_ktid=tkid, flags=flags)


def _contenedor(ruta, entradas: list[bytes]) -> str:
    buf = bytearray(b"PDRK0000" + struct.pack("<2I", 0x10, 0))
    for i, e in enumerate(entradas):
        buf += e
        if i != len(entradas) - 1 and len(e) % 16:
            buf += b"\x00" * (16 - len(e) % 16)
    with open(ruta, "wb") as fh:
        fh.write(bytes(buf))
    return str(ruta)


def _ranura(tmp_path, payload_original: bytes, *, detras: list[bytes] | None = None,
            hueco: int = 0) -> str:
    """Fdata con la entrada HASH comprimida (ranura = blob + hueco) y N detras."""
    blob = fdata.chunked_compress(payload_original, level=9)
    meta = struct.pack("<I", zlib.crc32(blob)) + b"\xbb" * 4
    blob = blob + b"\x00" * hueco
    # write_entry con stored exige datos comprimidos != len(payload)
    objetivo = fdata.write_entry(payload_original, metadata=meta, name_hash=HASH,
                                 type_ktid=G1T, entry_type=8, flags=0x400000,
                                 stored=blob)
    otras = detras if detras is not None else [
        _entrada(0x00000002, KSCL, b"detras-uno"),
        _entrada(0x00000003, KSCL, b"detras-dos" * 7),
        _entrada(0x00000004, G1T, b"GT1G" + bytes(range(256)) * 3, flags=0x400000),
    ]
    return _contenedor(tmp_path / "origen.fdata", [objetivo, *otras])


def test_blob_minimo_es_el_mayor_de_los_niveles(tmp_path):
    payload = b"GT1G" + bytes((i * 13) % 251 for i in range(6000))
    nivel, blob, _ = fdata.blob_minimo(payload)
    assert nivel in (fdata.CHUNK_ZLIB_LEVEL, 9)
    assert len(blob) == min(fdata.chunked_size(payload, level=n)
                            for n in (fdata.CHUNK_ZLIB_LEVEL, 9))
    assert len(blob) == fdata.chunked_size(payload, level=nivel)
    with pytest.raises(fdata.FdataWriteError):
        fdata.blob_minimo(b"")


def test_grow_amplia_la_ranura_y_desplaza_las_de_detras(tmp_path):
    payload_viejo = b"GT1G" + bytes(range(256)) * 20
    origen = _ranura(tmp_path, payload_viejo, hueco=0)
    antes = list(fdata.iter_entries(origen))
    payload_nuevo = b"GT1G" + bytes((i * 29) % 251 for i in range(7000))
    assert fdata.chunked_size(payload_nuevo, level=9) > antes[0].compressed_size

    salida = tmp_path / "crecido.fdata"
    res = fdata.inject(origen, str(salida), HASH, payload_nuevo, route="grow")

    despues = list(fdata.iter_entries(str(salida)))
    assert len(despues) == len(antes)
    assert isinstance(res, fdata.GrowResult) and res.route == "grow"
    # la entrada no se mueve; la ranura crece lo justo para el blob minimo
    assert despues[0].offset == antes[0].offset
    assert despues[0].entry_size == res.entry_size == len(fdata.write_entry(
        payload_nuevo, metadata=fdata.entry_metadata(str(salida), despues[0]),
        name_hash=HASH, type_ktid=G1T, entry_type=8, flags=0x400000,
        stored=b"\x00" * despues[0].compressed_size))
    assert despues[0].compressed_size == max(antes[0].compressed_size,
                                            len(fdata.blob_minimo(payload_nuevo)[1]))
    assert despues[0].uncompressed_size == len(payload_nuevo)
    assert (despues[0].entry_type, despues[0].flags, despues[0].type_ktid) == (8, 0x400000, G1T)
    assert fdata.read_entry_from(str(salida), despues[0]) == payload_nuevo

    delta = res.desplazamiento
    assert delta > 0 and delta % fdata.ENTRY_ALIGN == 0
    for vieja, nueva in zip(antes[1:], despues[1:]):
        assert nueva.offset == vieja.offset + delta
        assert nueva.entry_size == vieja.entry_size
        assert nueva.offset % fdata.ENTRY_ALIGN == 0
        assert fdata.read_entry_from(str(salida), nueva) == fdata.read_entry_from(origen, vieja)
    assert res.desplazadas == tuple((e.name_hash, e.offset, e.offset + delta) for e in antes[1:])
    assert os.path.getsize(str(salida)) == os.path.getsize(origen) + delta
    assert os.path.getsize(str(salida)) == despues[-1].offset + despues[-1].entry_size

    # metadatos: el crc32 se ha puesto al dia contra el blob guardado
    e = despues[0]
    with open(str(salida), "rb") as fh:
        fh.seek(e.data_offset)
        guardado = fh.read(e.compressed_size)
    meta = fdata.entry_metadata(str(salida), e)
    assert len(meta) == 8 and meta[4:] == b"\xbb" * 4
    assert struct.unpack_from("<I", meta, 0)[0] == zlib.crc32(guardado)
    assert set(guardado[len(fdata.blob_minimo(payload_nuevo)[1]):]) <= {0}


def test_grow_quita_el_relleno_viejo_y_no_toca_lo_de_antes(tmp_path):
    payload_viejo = b"GT1G" + bytes(range(256)) * 20
    detras = [_entrada(0x00000002, KSCL, b"detras")]
    origen = _ranura(tmp_path, payload_viejo, detras=detras, hueco=64)
    antes = list(fdata.iter_entries(origen))
    assert antes[0].offset % 16 == 0
    salida = tmp_path / "crecido.fdata"
    nuevo = b"GT1G" + bytes(range(256)) * 25          # comprime a 351 < ranura 403
    res = fdata.inject(origen, str(salida), HASH, nuevo, route="grow")
    despues = list(fdata.iter_entries(str(salida)))
    assert isinstance(res, fdata.GrowResult)
    # el payload nuevo cabe de sobra en la ranura vieja: no hay desplazamiento
    assert res.desplazamiento == 0
    assert res.compressed_size == antes[0].compressed_size
    assert [e.offset for e in despues] == [e.offset for e in antes]
    assert fdata.read_entry_from(str(salida), despues[1]) == b"detras"
    assert os.path.getsize(str(salida)) == os.path.getsize(origen)


def test_grow_errores(tmp_path):
    origen = _ranura(tmp_path, b"GT1G" + bytes(range(256)) * 20)
    salida = str(tmp_path / "salida.fdata")
    with pytest.raises(fdata.FdataWriteError, match="no esta en"):
        fdata.inject(origen, salida, 0x11223344, b"hola", route="grow")
    with pytest.raises(fdata.FdataWriteError, match="flags"):
        fdata.inject(origen, salida, HASH, b"hola", route="grow", flags=1)
    with pytest.raises(fdata.FdataWriteError, match="mismo fichero"):
        fdata.inject(origen, origen, HASH, b"hola", route="grow")
    crudo = _contenedor(tmp_path / "crudo.fdata", [_entrada(HASH, KSCL, b"crudo")])
    with pytest.raises(fdata.FdataWriteError, match="cruda"):
        fdata.inject(crudo, salida, HASH, b"hola", route="grow")
    with pytest.raises(fdata.FdataWriteError, match="desconocida"):
        fdata.inject(origen, salida, HASH, b"hola", route="otra")
    assert not os.path.exists(salida)
    assert hashlib.sha256(open(origen, "rb").read()).hexdigest()


def test_grow_blob_que_supera_al_payload_se_rechaza(tmp_path):
    """Un payload que no comprime (aleatorio) no cabe como entrada comprimida."""
    origen = _ranura(tmp_path, b"GT1G" + bytes(range(256)) * 20)
    aleatorio = os.urandom(20000)
    with pytest.raises(fdata.FdataWriteError, match="comprimido"):
        fdata.inject(origen, str(tmp_path / "s.fdata"), HASH, aleatorio, route="grow")
