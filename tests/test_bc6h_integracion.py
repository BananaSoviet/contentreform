"""Regresion BC6H: escalado x255, helper opcional y formatos ya soportados.

Los dos bloques son sinteticos, generados con el helper sobre imagenes creadas
aqui (no hay bytes del juego en este fichero). El bloque plano decodifica a
127 exacto; el degradado tiene MAE 1,17708 frente al valor continuo x255.
"""
from __future__ import annotations

import os

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("imagecodecs")

from pokopia import g1t, textures
from pokopia import textures_bc6h as bc6h

FMT = g1t.format_of(0x65)
PLANO = bytes.fromhex("d039e79cf3c1731f403f942449922449")
DEGRADADO = bytes.fromhex("e039e79c03aa00008601805f6ac9cd4ec0b9ea9c2b0618000aa0211aa2dfe55da03ae79c03aa00008601805f6ac9cd4ea03aea9c03ad600086010052da48e94fc0b9ed9c2b0618000aa0211aa2dfe55de039f09c03aa00008601147b235be907a03aed9c03ac00008601807f6bdbed4fa03af09c03aa00008601147b235be907603be79c03aa00008601805f6ac9cd4e40bbea9c2b0618000ca0b11eebdfe55d00bce79c2b0618000aa0b53eeb4dc11400bcea9c2b0618000aa0b53eeb4dc114603bed9c03ac00008601807f6bdbed4f603bf09c03aa00008601147b235be90700bced9c2b0618000aa0b53eeb4dc11422f8e139570c302016a0a11eeadfe55d")


def test_sin_helper_da_mensaje_claro(monkeypatch):
    monkeypatch.delenv(bc6h.ENV, raising=False)
    with pytest.raises(bc6h.BC6HHelperMissing) as exc:
        bc6h.encode_blocks(b"\x00" * bc6h.FLOAT_BLOCK_BYTES)
    mensaje = str(exc.value)
    assert bc6h.ENV in mensaje
    assert "vendor/bc6h_enc/harness.cpp" in mensaje
    assert "wheel" in mensaje


def test_helper_con_sha_incorrecto_se_rechaza(tmp_path, monkeypatch):
    falso = tmp_path / "harness-falso.exe"
    falso.write_bytes(b"otro binario")
    monkeypatch.setenv(bc6h.ENV, str(falso))
    with pytest.raises(bc6h.BC6HHelperError) as exc:
        bc6h.encode_blocks(b"\x00" * bc6h.FLOAT_BLOCK_BYTES)
    assert bc6h.HELPER_SHA256 in str(exc.value)
    assert bc6h.status()["available"] is False


def test_helper_configurado_codifica_y_decodifica(monkeypatch):
    ruta = os.environ.get(bc6h.ENV, "")
    if not ruta:
        pytest.skip("sin helper BC6H: determina PKP_BC6H_HELPER para ejecutarlo")
    monkeypatch.setenv(bc6h.ENV, ruta)
    assert bc6h.available() is True

    imagen = np.zeros((4, 4, 4), np.uint8)
    imagen[..., :3] = 127
    imagen[..., 3] = 255
    bloques = textures.encode_rgba(imagen, 4, 4, FMT)
    assert len(bloques) == FMT.size(4, 4)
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
    ep = pytest.importorskip("etcpak")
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
