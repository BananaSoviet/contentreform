"""Regresion BC6H: conocido-vector del helper, compilacion y formatos vecinos.

El helper BC6H (`vendor/bc6h_enc`, MIT) no se fia por sha256 (cada compilacion
da otro binario): `textures_bc6h` le pasa un conocido-vector al primer uso.
Aqui se prueba que el `compile.bat` del repo produce un helper que lo supera,
que un ejecutable falso se rechaza, y que los bloques sinteticos siguen
decodificando igual (el plano a 127 exacto; el degradado 16x16 con MAE < 2).
"""
from __future__ import annotations

import os
import struct
import subprocess
import sys

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("imagecodecs")

from pokopia import g1t, textures
from pokopia import textures_bc6h as bc6h

FMT = g1t.format_of(0x65)
PLANO = bytes.fromhex("d039e79cf3c1731f403f942449922449")
DEGRADADO = bytes.fromhex("e039e79c03aa00008601805f6ac9cd4ea03ae79c03aa00008601805f6ac9cd4e603be79c03aa00008601805f6ac9cd4e00bce79c2b0618000aa0b53eeb4dc114c0b9ea9c2b0618000aa0211aa2dfe55da03aea9c03ad600086010052da48e94f40bbea9c2b0618000ca0b11eebdfe55d00bcea9c2b0618000aa0b53eeb4dc114c0b9ed9c2b0618000aa0211aa2dfe55da03aed9c03ac00008601807f6bdbed4f603bed9c03ac00008601807f6bdbed4f00bced9c2b0618000aa0b53eeb4dc114e039f09c03aa00008601147b235be907a03af09c03aa00008601147b235be907603bf09c03aa00008601147b235be90722f8e139570c302016a0a11eeadfe55d")


def _compila():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    bat = os.path.join(raiz, "tools", "bc6h_enc", "compile.bat")
    return subprocess.run(["cmd", "/c", bat], capture_output=True, text=True,
                          timeout=300, check=False)


def _helper_disponible():
    """Compila el helper con el compile.bat del repo si aun no existe."""
    ruta = bc6h.ruta_por_defecto()
    if not os.path.isfile(ruta):
        if sys.platform != "win32":
            pytest.skip("MSVC solo en Windows: compila el helper en una maquina Windows")
        proc = _compila()
        assert proc.returncode == 0, proc.stdout + proc.stderr
    bc6h._CACHE.clear()
    return ruta


def test_sin_helper_da_mensaje_claro(monkeypatch, tmp_path):
    monkeypatch.delenv(bc6h.ENV, raising=False)
    # Sin binario ni en la variable ni en la ruta del repo (build/bc6h_enc).
    monkeypatch.setattr(bc6h, "ruta_por_defecto",
                        lambda: str(tmp_path / "no-existe.exe"))
    with pytest.raises(bc6h.BC6HHelperMissing) as exc:
        bc6h.encode_blocks(b"\x00" * bc6h.FLOAT_BLOCK_BYTES)
    mensaje = str(exc.value)
    assert bc6h.ENV in mensaje
    assert "vendor/bc6h_enc/harness.cpp" in mensaje
    assert "wheel" in mensaje


def test_compile_bat_produce_helper_verificado():
    """Desde cero (sin build/bc6h_enc): compile.bat compila y pasa la KAT."""
    if sys.platform != "win32":
        pytest.skip("MSVC solo en Windows")
    ruta = bc6h.ruta_por_defecto()
    if os.path.isfile(ruta):
        os.remove(ruta)
    bc6h._CACHE.clear()
    proc = _compila()
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert os.path.isfile(ruta)
    assert bc6h.available() is True
    assert bc6h.status()["verificado"] == "kat"


def test_helper_por_defecto_del_repo():
    """build/bc6h_enc/harness.exe se usa sin variable de entorno y sin saltar."""
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.delenv(bc6h.ENV, raising=False)
    try:
        ruta = _helper_disponible()
        assert ruta.replace("\\", "/").endswith("build/bc6h_enc/harness.exe")
        assert bc6h.available() is True
    finally:
        monkeypatch.undo()


def test_conocido_vector_y_ronda(monkeypatch):
    """El helper del repo codifica KAT_IN a KAT_ENC exacto y lo decodifica cerca."""
    monkeypatch.delenv(bc6h.ENV, raising=False)
    _helper_disponible()
    assert bc6h.encode_blocks(bc6h.KAT_IN) == bc6h.KAT_ENC
    dec = struct.unpack("<64f", bc6h.decode_blocks(bc6h.KAT_ENC))
    ref = struct.unpack("<64f", bc6h.KAT_IN)
    assert max(abs(a - b) for a, b in zip(dec, ref)) <= bc6h.KAT_MAX_ERROR
    plano = struct.unpack("<64f", bc6h.decode_blocks(PLANO))
    assert all(abs(v - 127 / 255.0) < 1e-3 for v in plano[0::4])


def test_helper_falso_se_rechaza(tmp_path, monkeypatch):
    falso = tmp_path / "harness-falso.exe"
    falso.write_bytes(b"esto no es un ejecutable BC6H")
    monkeypatch.setenv(bc6h.ENV, str(falso))
    bc6h._CACHE.clear()
    with pytest.raises(bc6h.BC6HHelperError):
        bc6h.encode_blocks(b"\x00" * bc6h.FLOAT_BLOCK_BYTES)
    assert bc6h.available() is False
    assert bc6h.status()["available"] is False


def test_helper_configurado_codifica_y_decodifica(monkeypatch, tmp_path):
    """Un helper en PKP_BC6H_HELPER (copia del bueno) pasa la KAT y codifica."""
    ruta = _helper_disponible()
    import shutil
    copia = tmp_path / "harness-copia.exe"
    shutil.copyfile(ruta, copia)
    monkeypatch.setenv(bc6h.ENV, str(copia))
    bc6h._CACHE.clear()
    assert bc6h.available() is True
    imagen = np.zeros((4, 4, 4), np.uint8)
    imagen[..., :3] = 127
    imagen[..., 3] = 255
    bloques = textures.encode_rgba(imagen, 4, 4, FMT)
    # El fichero guarda el GOB completo (512 B) aunque 4x4 solo use 16 B.
    assert g1t.tiled_size(4, 4, FMT) == 512
    assert len(bloques) == g1t.store_size(4, 4, FMT) == 512
    assert len(bloques) >= FMT.size(4, 4)
    primero = bc6h.encode_blocks((imagen.astype(np.float32) / 255.0).tobytes())
    assert primero == bc6h.encode_blocks((imagen.astype(np.float32) / 255.0).tobytes())
    flotantes = np.frombuffer(bc6h.decode_blocks(primero), dtype="<f4")
    assert abs(float(flotantes[0]) - 127 / 255) < 0.01
    assert abs(float(textures.decode_rgba(bloques, 4, 4, FMT)[0, 0, 0]) - 127) <= 1


def test_bloque_plano_byte_a_byte():
    img = textures.decode_rgba(PLANO, 4, 4, FMT)
    assert img.shape == (4, 4, 4)
    assert img.dtype == np.uint8
    assert set(np.unique(img[..., :3]).tolist()) == {127}
    assert set(np.unique(img[..., 3]).tolist()) == {255}


def test_degradado_suave_mae_menor_2():
    alto = ancho = 16
    yy, xx = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    suave = np.dstack([
        0.5 + 0.35 * xx / (ancho - 1),
        0.5 + 0.35 * yy / (alto - 1),
        np.full((alto, ancho), 0.5, np.float32),
        np.ones((alto, ancho), np.float32)])
    esperado = np.clip(suave[..., :3] * 255.0, 0, 255).astype(np.uint8)
    img = textures.decode_rgba(DEGRADADO, ancho, alto, FMT)[..., :3]
    mae = float(np.abs(img.astype(np.int32) - esperado.astype(np.int32)).mean())
    assert mae < 2.0, "MAE real: %f" % mae


def test_formatos_soportados_no_cambian():
    """BC7 sigue saliendo uint8 y byte-identico a la decodificacion directa."""
    pytest.importorskip("etcpak")
    ic = pytest.importorskip("imagecodecs")
    fmt = g1t.format_of(0x66)
    imagen = np.zeros((4, 4, 4), np.uint8)
    imagen[..., :3] = 90
    imagen[..., 3] = 255
    crudo = textures.encode_rgba(imagen, 4, 4, fmt)
    lineal = g1t.untile(crudo, 4, 4, fmt) if fmt.swizzled else crudo
    directo = np.asarray(ic.bcn_decode(lineal, getattr(ic.BCN.FORMAT, "BC7"),
                                       shape=(4, 4, 4)))
    via_kit = textures.decode_rgba(crudo, 4, 4, fmt)
    assert via_kit.dtype == np.uint8
    assert np.array_equal(via_kit, directo)
    assert abs(int(via_kit[0, 0, 0]) - 90) < 6
