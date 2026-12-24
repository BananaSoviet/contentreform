"""Pruebas de las piezas externas del builder (t_fbac2074, ronda 3).

El builder empaquetado lleva numpy + imagecodecs + ffmpeg dentro; al correr
desde el fuente las busca en las carpetas de librerías del usuario. Si faltan
los gráficos de texturas, `dependencias` dice qué hay y la ventana ofrece
arreglarlo. Estas pruebas no descargan nada: simulan las carpetas y miden las
rutas que se usan.
"""
from __future__ import annotations

import builtins
import os
import sys

import pytest

from tools.mixtapes import app as A
from tools.mixtapes import construir as nucleo
from tools.mixtapes import dependencias as D


def test_estado_informa_de_las_piezas(tmp_path, monkeypatch):
    est = D.asegurar_backend()
    assert set(est) >= {"numpy", "imagecodecs", "PIL", "ffmpeg", "frozen"}
    assert est["numpy"] is True
    assert est["PIL"] is True
    assert D.backend_iconos_ok(est) == bool(est["numpy"] and est["imagecodecs"])


def test_backend_iconos_ok_exige_numpy_e_imagecodecs():
    assert D.backend_iconos_ok({"numpy": True, "imagecodecs": True}) is True
    assert D.backend_iconos_ok({"numpy": True, "imagecodecs": False}) is False
    assert D.backend_iconos_ok({"numpy": False, "imagecodecs": True}) is False


def test_dirs_libs_fuente_incluye_local_y_repo(tmp_path, monkeypatch):
    monkeypatch.delenv(D.VAR_LIBS, raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr(D, "congelado", lambda: False)
    dirs = D.dirs_libs()
    local = os.path.join(str(tmp_path), "GBSoundMixtapes", "libs")
    assert local in dirs
    assert any(d.endswith(os.path.join("tools", "mixtapes", "_libs")) for d in dirs)


def test_dirs_libs_empaquetado_usa_meipass(tmp_path, monkeypatch):
    """Dentro del .exe las librerías viajan en la carpeta del programa."""
    monkeypatch.delenv(D.VAR_LIBS, raising=False)
    monkeypatch.setattr(D, "congelado", lambda: True)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    dirs = D.dirs_libs()
    assert os.path.join(str(tmp_path), "libs") in dirs


def test_asegurar_backend_añade_carpeta_y_no_repite(tmp_path, monkeypatch):
    libs = tmp_path / "libs"
    libs.mkdir()
    monkeypatch.setenv(D.VAR_LIBS, str(libs))
    monkeypatch.setattr(sys, "path", list(sys.path))
    D.asegurar_backend()
    assert str(libs) in sys.path
    D.asegurar_backend()
    assert sys.path.count(str(libs)) == 1


def test_ffmpeg_del_programa_tiene_prioridad(tmp_path, monkeypatch):
    exe = tmp_path / "ffmpeg.exe"
    exe.write_bytes(b"")
    monkeypatch.delenv("GBSOUND_FFMPEG", raising=False)
    monkeypatch.setattr(D, "congelado", lambda: True)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert D.ffmpeg_exe() == str(exe)


def test_ffmpeg_por_variable_de_entorno(tmp_path, monkeypatch):
    exe = tmp_path / "mi_ffmpeg.exe"
    exe.write_bytes(b"")
    monkeypatch.setenv("GBSOUND_FFMPEG", str(exe))
    assert D.ffmpeg_exe() == str(exe)


def test_preparar_wav_usa_el_ffmpeg_del_builder(tmp_path, monkeypatch):
    """La conversión de audio no depende del PATH: usa ffmpeg_exe()."""
    falso = tmp_path / "cancion.ogg"
    falso.write_bytes(b"OggS" + b"0" * 64)
    monkeypatch.setattr(D, "ffmpeg_exe", lambda: None)
    with pytest.raises(nucleo.BuilderError) as exc:
        nucleo.preparar_wav(str(falso), str(tmp_path / "work"))
    assert "ffmpeg" in str(exc.value)
    # con un ffmpeg que existe se llama a ese ejecutable, no a `ffmpeg` de PATH
    llamado = {}

    class _R:
        returncode = 1

    def falso_run(orden, **kw):
        llamado["orden"] = orden
        raise __import__("subprocess").CalledProcessError(1, orden)

    monkeypatch.setattr(D, "ffmpeg_exe", lambda: str(tmp_path / "ffmpeg_bundled.exe"))
    monkeypatch.setattr(nucleo.subprocess, "run", falso_run)
    with pytest.raises(Exception):
        nucleo.preparar_wav(str(falso), str(tmp_path / "work"))
    assert llamado["orden"][0].endswith("ffmpeg_bundled.exe")


def test_instalar_imagecodecs_no_toca_nada_si_esta_empaquetado(monkeypatch):
    monkeypatch.setattr(D, "congelado", lambda: True)
    ok, msg = D.instalar_imagecodecs()
    assert ok is False and "empaquetado" in msg


def test_diagnostico_entorno_del_programa(tmp_path):
    datos = A.diagnostico_entorno()
    assert isinstance(datos["python"], str)
    assert datos["numpy"]
    assert "frozen" in datos and "ffmpeg" in datos
    ruta = tmp_path / "diag.json"
    assert A.main(["--diagnostico", str(ruta)]) == 0
    import json
    leido = json.loads(ruta.read_text(encoding="utf-8"))
    assert leido["python"] == datos["python"]
