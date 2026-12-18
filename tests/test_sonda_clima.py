"""U3 · pruebas de la vara de medir del clima (sin juego, sin save real)."""
from __future__ import annotations

import importlib.util
import os

sonda_path = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "tools", "sonda_clima.py"))
_spec = importlib.util.spec_from_file_location("sonda_clima", sonda_path)
assert _spec is not None and _spec.loader is not None
sonda = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sonda)


def test_la_geometria_de_las_dos_fuentes_coincide():
    assert sonda.STAGE_BASE + sonda.STAGE_WEATHER_OFFSET == sonda.SAVE_WEATHER_OFFSET
    assert sonda.SAVE_WEATHER_OFFSET == 0x13D3A56


def test_los_ids_de_clima_son_los_del_mod_de_la_comunidad():
    assert sonda.decode_weather(0) == "ninguno"
    assert sonda.decode_weather(1) == "despejado"
    assert sonda.decode_weather(2) == "nublado"
    assert sonda.decode_weather(3) == "lluvia"
    assert sonda.decode_weather(99).startswith("id desconocido")


def test_lee_el_byte_del_volcado_sintetico():
    blob = bytearray(sonda.SAVE_WEATHER_OFFSET + 1)
    blob[sonda.SAVE_WEATHER_OFFSET] = 2
    assert sonda.read_weather(bytes(blob)) == (2, "nublado")
    try:
        sonda.read_weather(b"corto")
    except ValueError:
        pass
    else:
        raise AssertionError("un volcado corto debe fallar, no inventar un clima")


def test_valida_un_mapping_sintetico(tmp_path, capsys):
    p = tmp_path / "2.0.1.toml"
    p.write_text(
        'game = "2.0.1"\n'
        'build_id = "%s"\n'
        '[functions]\n"Weather::Set" = { at = "%s", word = %d }\n'
        '[globals]\nSaveRoot = "%s"\nEnvMgr = "%s"\n'
        '[fields]\n"Save.clock_flags" = { offset = %d, size = 4 }\n'
        '"Save.weather" = { offset = %d, size = 1 }\n'
        % (sonda.BUILD_ID, sonda.WEATHER_SET_AT, sonda.WEATHER_SET_WORD,
           sonda.SAVE_ROOT_AT, sonda.ENV_MGR_AT, sonda.CLOCK_FLAGS_OFFSET,
           sonda.SAVE_WEATHER_OFFSET),
        encoding="utf-8",
    )
    assert sonda.check_mapping(str(p)) == 0
    assert "DIFIERE" not in capsys.readouterr().out


def test_selftest_pasa():
    assert sonda.selftest() == 0
