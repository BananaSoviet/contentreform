"""`pkp srst add`: pista nueva con cue_id propio en un `.srst`.

Cero bytes del juego: todo se construye aqui con la geometria medida. Ademas
del lector del kit, un recorrido independiente con `struct` comprueba los chunks
que se han escrito (los dos jueces no comparten codigo).
"""
from __future__ import annotations

import hashlib
import os
import struct

import pytest

from pokopia import audio, fdata, paths, srst
from pokopia.cli import main
from tests.test_fdata_write import contenedor
from tests.test_srst import CLAVE, AUDIO_ID, build_srst, pista, tono

NUEVO_ID = 0xDEADBEEF


def srst_base() -> bytes:
    return build_srst([
        pista(0x11110001, 1500, modo=-5),
        pista(0x11110002, 1000, modo=5),
        pista(0x11110003, 1320, modo=-5, canales=1, frecuencias=(500.0,)),
    ])


def plano_nuevo() -> bytes:
    return srst.new_track_plano([tono(2400, 660.0), tono(2400, 990.0)],
                                sample_rate=48000, bitrate_mode=-5, loop_start=0)


def recorrido_independiente(datos: bytes) -> list[dict]:
    """Lector ajeno a `srst.parse`: solo `struct`, sin importar el modulo."""
    prefijo = 56 if datos[:8] == srst.IDRK_MAGIC else 0
    assert datos[prefijo:prefijo + 4] == b"TSRS"
    assert struct.unpack_from("<Q", datos, prefijo + 8)[0] == len(datos) - prefijo
    ktsr = prefijo + 0x10
    assert datos[ktsr:ktsr + 4] == b"KTSR"
    assert struct.unpack_from("<II", datos, ktsr + 0x18) == (len(datos) - prefijo - 0x10,) * 2
    largo = datos[ktsr + 0x20]
    clave = datos[ktsr + 0x21:ktsr + 0x21 + largo]
    filas = []
    pos = prefijo + 0x50
    while pos < len(datos):
        tipo = struct.unpack_from(">I", datos, pos)[0]
        tam, sound_id, rel, size = struct.unpack_from("<4I", datos, pos + 4)
        assert tipo == 0x09D4F415
        assert rel == 0x20
        assert tam == (0x20 + size + 15) // 16 * 16
        cifrado = (size + 7) // 8 * 8
        assert pos + tam <= len(datos)
        filas.append({"offset": pos - prefijo, "id": sound_id, "size": size,
                      "cifrado": datos[pos + 0x20:pos + 0x20 + cifrado],
                      "clave": clave})
        pos += tam
    assert pos == len(datos)
    return filas


# ---------------------------------------------------------------------------
# Libreria
# ---------------------------------------------------------------------------

def test_add_appende_una_pista_y_no_toca_las_demas() -> None:
    original = srst_base()
    antes = srst.parse(original)
    plano = plano_nuevo()
    salida = srst.add_track(original, sound_id=NUEVO_ID, plano=plano)
    despues = srst.parse(salida)

    assert len(despues.tracks) == len(antes.tracks) + 1
    assert despues.tracks[-1].sound_id == NUEVO_ID
    assert tuple(t.sound_id for t in despues.tracks[:-1]) == \
        tuple(t.sound_id for t in antes.tracks)
    for i in range(1, len(antes.tracks) + 1):
        assert srst.track_plain(salida, i) == srst.track_plain(original, i)
    assert srst.track_plain(salida, len(despues.tracks)) == plano
    # los tres tamanos que lo declaran se han arreglado
    assert struct.unpack_from("<QQQ", salida, 8) == (
        len(salida), len(salida) - 56, len(salida) - 56)
    assert struct.unpack_from("<Q", salida, 56 + 8)[0] == len(salida) - 56
    assert struct.unpack_from("<II", salida, 56 + 0x10 + 0x18) == (
        len(salida) - 56 - 0x10,) * 2
    assert srst.entry_name_hash(salida) == 0x0B5DB05B


def test_lector_independiente_confirma_los_chunks() -> None:
    from pokopia.blowfish import Blowfish

    original = srst_base()
    plano = plano_nuevo()
    salida = srst.add_track(original, sound_id=NUEVO_ID, plano=plano)
    filas = recorrido_independiente(salida)
    assert len(filas) == 4
    assert [f["id"] for f in filas] == [0x11110001, 0x11110002, 0x11110003, NUEVO_ID]
    assert [f["size"] for f in filas[:-1]] == [t.data_size for t in srst.parse(original).tracks]
    cifrador = Blowfish(bytes(filas[-1]["clave"]))
    claro = cifrador.descifra(filas[-1]["cifrado"])[:len(plano)]
    assert claro == plano
    # los chunks viejos son byte a byte los del original
    assert [f["cifrado"] for f in filas[:-1]] == [
        r["cifrado"] for r in recorrido_independiente(original)]


def test_id_nuevo_no_puede_robarle_audio_a_un_disco() -> None:
    original = srst_base()
    ids = [t.sound_id for t in srst.parse(original).tracks]
    tabla = bytearray(srst.CUE_TABLE_HEADER + srst.CUE_TABLE_STRIDE * 1001)
    struct.pack_into("<I", tabla, srst.CUE_TABLE_HEADER + 300 * 12, NUEVO_ID)
    protegidos = srst.disc_cue_ids(bytes(tabla))
    assert NUEVO_ID in protegidos

    for malo, cue_ids in [(ids[0], ()), (300, ()), (397, ()), (NUEVO_ID, protegidos)]:
        with pytest.raises(srst.SrstError):
            srst.add_track(original, sound_id=malo, plano=plano_nuevo(), cue_ids=cue_ids)


def test_el_audio_nuevo_se_decodifica_y_tiene_bucle() -> None:
    salida = srst.add_track(srst_base(), sound_id=NUEVO_ID, plano=plano_nuevo())
    muestras, campos = srst.decode_track(srst.track_plain(salida, 4))
    assert campos["muestras"] == 2400
    assert campos["bucle"] == 0 and campos["region"] == 2400
    assert audio.tone_amplitude(muestras[0], 48000, 660.0) > 10000
    assert audio.tone_amplitude(muestras[1], 48000, 990.0) > 10000


# ---------------------------------------------------------------------------
# CLI + .fdata derivado
# ---------------------------------------------------------------------------

def _fdata_sintetico(ruta, payload_srst: bytes) -> str:
    srst_entry = fdata.write_entry(payload_srst, name_hash=0x0B5DB05B,
                                   type_ktid=srst.TYPE_KTID_SRST, flags=0x400000)
    otra = fdata.write_entry(b"otra entrada, sin tocar", name_hash=0xCAFEBABE,
                             type_ktid=0x12345678, flags=0x400000)
    return contenedor(ruta, [srst_entry, otra])


def test_cli_add_escribe_srst_y_fdata_derivable(tmp_path, capsys) -> None:
    original = srst_base()
    ruta_srst = tmp_path / "0x0b5db05b.file"
    ruta_srst.write_bytes(original)
    wav = tmp_path / "cancion.wav"
    audio.write_wav(str(wav), tono(2400, 660.0), 48000, channels=2)
    tabla = bytearray(srst.CUE_TABLE_HEADER + srst.CUE_TABLE_STRIDE * 1001)
    ruta_tabla = tmp_path / "tabla19.bin"
    ruta_tabla.write_bytes(bytes(tabla))

    entrada_srst = original[srst.payload_offset(original):]
    fdata_origen = _fdata_sintetico(tmp_path / "0xaaaaaaaa.fdata", entrada_srst)
    fdata_salida = tmp_path / "derivado.fdata"
    salida = tmp_path / "nuevo.file"

    codigo = main(["srst", "add", str(ruta_srst), "--sound-id", "0xDEADBEEF",
                   "--wav", str(wav), "-o", str(salida), "--cue-table", str(ruta_tabla),
                   "--fdata", fdata_origen, "--fdata-out", str(fdata_salida), "--json"])
    assert codigo == 0
    import json
    doc = json.loads(capsys.readouterr().out)
    assert doc["tracks_before"] == 3 and doc["tracks_after"] == 4
    assert doc["sound_id"] == NUEVO_ID
    assert doc["sha256"] == paths.sha256_file(str(salida))
    assert ruta_srst.read_bytes() == original          # partida sin tocar
    assert srst.parse(salida.read_bytes()).tracks[-1].sound_id == NUEVO_ID
    assert doc["fdata"]["sha256"] == paths.sha256_file(str(fdata_salida))

    # La entrada 0x0b5db05b del .fdata derivado es el payload del .srst nuevo
    with open(str(fdata_salida), "rb") as fh:
        entradas = {e.name_hash: fdata.read_entry(fh, e)
                    for e in fdata.iter_entries(str(fdata_salida))}
    assert entradas[0xCAFEBABE] == b"otra entrada, sin tocar"
    assert entradas[0x0B5DB05B] == salida.read_bytes()[srst.payload_offset(salida.read_bytes()):]

    # Reproducible: el mismo mando sobre los mismos originales da el mismo hash
    salida2 = tmp_path / "nuevo2.file"
    fdata2 = tmp_path / "derivado2.fdata"
    assert main(["srst", "add", str(ruta_srst), "--sound-id", "0xDEADBEEF",
                 "--wav", str(wav), "-o", str(salida2), "--cue-table", str(ruta_tabla),
                 "--fdata", fdata_origen, "--fdata-out", str(fdata2), "--json"]) == 0
    assert paths.sha256_file(str(salida)) == paths.sha256_file(str(salida2))
    assert paths.sha256_file(str(fdata_salida)) == paths.sha256_file(str(fdata2))


def test_cli_rechaza_un_cue_id_de_disco_sin_escribir(tmp_path) -> None:
    ruta_srst = tmp_path / "base.file"
    ruta_srst.write_bytes(srst_base())
    wav = tmp_path / "cancion.wav"
    audio.write_wav(str(wav), tono(1000, 440.0), 48000, channels=2)
    salida = tmp_path / "no-debe-existir.file"
    assert main(["srst", "add", str(ruta_srst), "--sound-id", "397",
                 "--wav", str(wav), "-o", str(salida)]) == 1
    assert not salida.exists()


def test_help_documenta_el_comando(capsys) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["srst", "add", "--help"])
    assert exc.value.code == 0
    texto = capsys.readouterr().out
    for palabra in ("cue_id", "--wav", "--sound-id", "--fdata"):
        assert palabra in texto


# ---------------------------------------------------------------------------
# Contra el dump real (solo lectura; se salta si no esta)
# ---------------------------------------------------------------------------

ROMFS = os.environ.get("PKP_ROMFS", "")
RUTA_REAL = os.path.join(
    ROMFS, "motor_asset_re", "KIDS_PLATFORM_OUNCE", "data", "0x0b5db05b.file")
necesita_dump = pytest.mark.skipif(
    not (ROMFS and os.path.isfile(RUTA_REAL)),
    reason="sin dump del juego (exporta PKP_ROMFS)")


@necesita_dump
def test_el_srst_real_acepta_una_pista_nueva_sin_tocar_las_83(tmp_path) -> None:
    with open(RUTA_REAL, "rb") as fh:
        original = fh.read()
    antes = srst.parse(original)
    assert len(antes.tracks) == 83
    sharp = hashlib.sha256(original).hexdigest()

    salida = srst.add_track(original, sound_id=NUEVO_ID, plano=plano_nuevo())
    despues = srst.parse(salida)
    assert len(despues.tracks) == 84
    assert despues.tracks[-1].sound_id == NUEVO_ID
    # los 83 chunks antiguos quedan byte a byte: solo se han sumado 0x50 B de
    # cabecera y un chunk al final, con los tres tamanos arreglados
    ini = antes.prefix + srst.CHUNK_TABLE_OFFSET
    fin = ini + sum(t.chunk_size for t in antes.tracks)
    assert salida[ini:fin] == original[ini:fin]
    with open(RUTA_REAL, "rb") as fh:
        assert hashlib.sha256(fh.read()).hexdigest() == sharp
    assert srst.track_plain(salida, 84) == plano_nuevo()
