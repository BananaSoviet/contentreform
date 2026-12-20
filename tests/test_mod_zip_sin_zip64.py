"""`.pkmod` como ZIP clasico de 32 bits aunque pase de 2 GiB: Modtopia no lee ZIP64.

Medido en el banco unico r2 (2.864.251.815 B): `zipfile` emite el extra ZIP64 y
`0xFFFFFFFF` en el offset de 32 bits de `root.rdb` (la unica entrada con offset
>= 2 GiB) y Modtopia 0.12.3 falla en el arranque con
`cannot unpack: payload/.../root.rdb: a damaged entry`. Su lector declara
`a zip64 file (over 4 GB or 65,535 files): not supported` y admite ZIP clasico
hasta 4 GiB. Aqui se reproduce el cruce del tope bajando `ZIP64_LIMIT` a 64 B,
sin escribir 2 GiB.
"""
from __future__ import annotations

import struct
import zipfile

from pokopia.mod import overlay

FIRMAS_ZIP64 = (b"PK\x06\x06", b"PK\x06\x07")


def _ficheros(tmp_path, n=6, tam=900):
    rutas = []
    for i in range(n):
        ruta = tmp_path / ("f%d.bin" % i)
        ruta.write_bytes(bytes((i * 37 + j) % 251 for j in range(tam)))
        rutas.append(("payload/f%d.bin" % i, str(ruta)))
    return rutas


def _registro_central(crudo: bytes):
    """(nombre, version, offset32, extra) de cada entrada del directorio central."""
    i = crudo.rfind(b"PK\x05\x06")
    _, _, _, _, _, cd_size, cd_off, _ = struct.unpack_from("<IHHHHIIH", crudo, i)
    salida, pos = [], cd_off
    while pos < cd_off + cd_size:
        (sig, _, _, _, _, _, _, _, _, _, fl, el, cl, _, _, _, off) = \
            struct.unpack_from("<IHHHHHHIIIHHHHHII", crudo, pos)
        assert sig == 0x02014B50
        nombre = crudo[pos + 46:pos + 46 + fl].decode()
        extra = crudo[pos + 46 + fl:pos + 46 + fl + el]
        salida.append((nombre, off, extra))
        pos += 46 + fl + el + cl
    return salida


def test_zip_determinista_es_clasico_pasado_el_tope(monkeypatch, tmp_path):
    monkeypatch.setattr(overlay.zipfile, "ZIP64_LIMIT", 64)
    destino = tmp_path / "paquete.pkmod"
    overlay._zip_determinista(str(destino), _ficheros(tmp_path))
    crudo = destino.read_bytes()

    assert not any(firma in crudo for firma in FIRMAS_ZIP64)
    for _, offset, extra in _registro_central(crudo):
        assert offset != 0xFFFFFFFF
        assert b"\x01\x00" not in extra[:4]      # sin campo extra ZIP64 (id 0x0001)
    with zipfile.ZipFile(destino) as zf:
        assert zf.testzip() is None
        infos = zf.infolist()
        assert len(infos) == 6
        assert infos[-1].header_offset > 64      # el caso que antes disparaba ZIP64
        assert all(crudo[info.header_offset:info.header_offset + 4] == b"PK\x03\x04"
                   for info in infos)


def test_zipfile_a_secas_si_emitiria_zip64(monkeypatch, tmp_path):
    """Control: con el tope bajo y sin `_ZipClasico`, `zipfile` emite ZIP64."""
    monkeypatch.setattr(zipfile, "ZIP64_LIMIT", 64)
    crudo_zip = tmp_path / "control.zip"
    with zipfile.ZipFile(crudo_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel, origen in _ficheros(tmp_path):
            info = zipfile.ZipInfo(rel, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            with open(origen, "rb") as fh:
                zf.writestr(info, fh.read(), compresslevel=9)
    crudo = crudo_zip.read_bytes()
    assert any(firma in crudo for firma in FIRMAS_ZIP64)
    assert any(offset == 0xFFFFFFFF for _, offset, _ in _registro_central(crudo))


def test_limite_restaurado_tras_escribir(monkeypatch, tmp_path):
    monkeypatch.setattr(overlay.zipfile, "ZIP64_LIMIT", 12345)
    overlay._zip_determinista(str(tmp_path / "p.pkmod"), _ficheros(tmp_path, n=2))
    assert zipfile.ZIP64_LIMIT == 12345
