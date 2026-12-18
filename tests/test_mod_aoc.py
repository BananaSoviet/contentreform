"""Lote Q · add-on de mapa nuevo vía `aoc` (capacidad de añadir, no editar).

Sin dump, sin juego, sin ini real: manifiestos sintéticos y copias temporales.
La evidencia de la fuente del runtime está en
`informes/paridad-q/INFORME.md`; aquí solo se mide el comportamiento del kit.
"""

from __future__ import annotations

import json
import os

import pytest

from pokopia.cli import main
from pokopia.mod import load_mod, overlay as ov
from pokopia.mod.aoc import (AOC_BASE_ID, PROGRAM_ID, aoc_id, escribir_ini_copia,
                             nombre_rejilla, ruta_romfs)
from pokopia.mod.errors import ModError

BASE = """id = "{ident}"
version = "0.1.0"
name = "{nombre}"
authors = ["q"]
game = ["2.0.1a"]
title = "pokopia"
contract = "1"
mod_format = 1
container_md5 = {{ "LD_C0_R.BIN" = "{md5bin}", "LI_C0_R.IDX" = "{md5idx}" }}
"""

AOC = """
[[aoc]]
index = {index}
name = "{nombre}"
grid = "mapas/STGDAT{rejilla}"
why = "mapa nuevo declarado por el autor"
"""


@pytest.fixture(autouse=True)
def sin_procesos_del_juego(monkeypatch):
    monkeypatch.setattr(ov, "listar_procesos", lambda: [])


def mod(tmp_path, ident, *, index=2, rejilla="02", extra="", md5bin="0" * 32,
        md5idx="1" * 32):
    carpeta = tmp_path / ident
    carpeta.mkdir()
    texto = BASE.format(ident=ident, nombre=ident, md5bin=md5bin, md5idx=md5idx)
    texto += extra
    texto += AOC.format(index=index, nombre=ident, rejilla=rejilla)
    (carpeta / "mod.toml").write_text(texto, encoding="utf-8", newline="\n")
    (carpeta / "mapas").mkdir()
    (carpeta / "mapas" / ("STGDAT%s" % rejilla)).write_bytes(
        b"Q-MAPA-" + ident.encode("ascii"))
    return carpeta


def cli(capsys, *args):
    codigo = main(["mod", *[str(a) for a in args], "--json"])
    captura = capsys.readouterr()
    return codigo, captura.out, captura.err


def test_el_id_nace_del_program_id_mas_0x1000_y_indice():
    assert PROGRAM_ID == 0x0400A3A01EE4C000
    assert AOC_BASE_ID == 0x0400A3A01EE4D000
    assert aoc_id(1) == "0400A3A01EE4D001"      # DLC real, reservado
    assert aoc_id(2) == "0400A3A01EE4D002"      # primer mapa nuevo
    assert ruta_romfs(2) == "aoc/0400A3A01EE4D002/romfs"
    assert nombre_rejilla("mapas/STGDAT02") == "STGDAT02"


def test_manifiesto_acepta_un_mapa_y_no_lo_llama_clave_desconocida(tmp_path):
    carpeta = mod(tmp_path, "q-mapa-a")
    cargado = load_mod(str(carpeta))
    assert not [i for i in cargado.report.issues if "desconocida" in i.message]
    assert cargado.report.ok, cargado.report.issues
    assert len(cargado.aoc) == 1
    assert cargado.aoc[0].index == 2
    assert cargado.aoc[0].grid == "mapas/STGDAT02"
    assert cargado.aoc[0].aoc_id == aoc_id(2)


@pytest.mark.parametrize("index", [0, 1, -1, 4096])
def test_indice_reservado_o_fuera_de_rango_se_rechaza(tmp_path, index):
    carpeta = mod(tmp_path, "q-indice-%s" % index, index=index)
    cargado = load_mod(str(carpeta))
    assert not cargado.report.ok
    assert any("aoc" in i.message.lower() for i in cargado.report.errors)


def test_no_se_repite_el_indice_entre_declaraciones(tmp_path):
    extra = AOC.format(index=2, nombre="otro-mapa", rejilla="03")
    carpeta = mod(tmp_path, "q-duplicado", extra=extra)
    cargado = load_mod(str(carpeta))
    assert not cargado.report.ok
    assert any("dos" in i.message.lower() or "repite" in i.message.lower()
               for i in cargado.report.errors)


def test_la_rejilla_debe_llamarse_stgdatt_nn_y_no_salir_de_la_carpeta(tmp_path):
    carpeta = mod(tmp_path, "q-grid-mala", rejilla="xx")
    assert not load_mod(str(carpeta)).report.ok
    otra = mod(tmp_path, "q-grid-traversal")
    texto = (otra / "mod.toml").read_text(encoding="utf-8")
    (otra / "mod.toml").write_text(
        texto.replace('grid = "mapas/STGDAT02"', 'grid = "../STGDAT02"'),
        encoding="utf-8", newline="\n")
    assert not load_mod(str(otra)).report.ok


def test_pack_crea_la_estructura_aoc_y_es_reproducible(tmp_path, capsys):
    carpeta = mod(tmp_path, "q-pack")
    salida = tmp_path / "paquetes"
    codigo, texto, error = cli(capsys, "pack", str(carpeta), "-o", str(salida))
    assert (codigo, error) == (0, ""), texto + error
    resultado = json.loads(texto)
    paquete = resultado["package"]
    import zipfile
    with zipfile.ZipFile(paquete) as zf:
        nombres = zf.namelist()
        base = ruta_romfs(2)
        assert "%s/STGDAT02" % base in nombres
        assert "%s/placeholder.txt" % base in nombres
        assert zf.read("%s/STGDAT02" % base) == b"Q-MAPA-q-pack"
        assert zf.read("%s/placeholder.txt" % base) == b""
    assert resultado["aoc"][0]["id"] == aoc_id(2)
    assert resultado["aoc"][0]["files"]
    codigo, texto2, _ = cli(capsys, "pack", str(carpeta), "-o", str(salida))
    assert json.loads(texto2)["sha256"] == resultado["sha256"]


def test_install_y_uninstall_retiran_byte_a_byte(tmp_path, capsys):
    carpeta = mod(tmp_path, "q-instalar")
    store = tmp_path / "store"
    salida = tmp_path / "paquetes"
    assert cli(capsys, "pack", str(carpeta), "-o", str(salida))[0] == 0
    paquete = salida / "q-instalar-0.1.0.pkmod"
    codigo, texto, error = cli(capsys, "install", str(paquete), "--overlay", str(store),
                               "--crear")
    assert (codigo, error) == (0, ""), texto + error
    instalado = json.loads(texto)
    base = store / "aoc" / aoc_id(2) / "romfs"
    assert (base / "STGDAT02").read_bytes() == b"Q-MAPA-q-instalar"
    assert (base / "placeholder.txt").read_bytes() == b""
    assert instalado["aoc"][0]["id"] == aoc_id(2)
    assert ov.leer_registro(str(store))["mods"][0]["aoc"][0]["id"] == aoc_id(2)

    # Otro mod con otro índice no debe verse afectado por la retirada.
    otra = mod(tmp_path, "q-otro", index=3, rejilla="03")
    assert cli(capsys, "install", str(otra), "--overlay", str(store))[0] == 0
    otra_base = store / "aoc" / aoc_id(3) / "romfs"
    assert otra_base.is_dir()

    codigo, texto, error = cli(capsys, "uninstall", "q-instalar", "--overlay", str(store),
                               "--sin-verificar")
    assert (codigo, error) == (0, ""), texto + error
    retirado = json.loads(texto)
    assert retirado["aoc"]["retirados"] == 2
    assert retirado["aoc"]["verificados"] == 2
    assert not base.parent.exists()
    assert (otra_base / "STGDAT03").read_bytes() == b"Q-MAPA-q-otro"
    assert [e["name"] for e in ov.leer_registro(str(store))["mods"]] == ["q-otro"]


def test_dos_mods_no_pueden_usar_el_mismo_indice(tmp_path, capsys):
    a = mod(tmp_path, "q-colision-a")
    b = mod(tmp_path, "q-colision-b", rejilla="03")
    store = tmp_path / "store-colision"
    assert cli(capsys, "install", str(a), "--overlay", str(store), "--crear")[0] == 0
    codigo, texto, error = cli(capsys, "install", str(b), "--overlay", str(store))
    assert codigo != 0
    assert aoc_id(2) in error
    assert (store / "aoc" / aoc_id(2) / "romfs" / "STGDAT02").is_file()


def test_el_ini_solo_se_escribe_en_una_copia(tmp_path):
    original = tmp_path / "pkp.ini"
    original.write_bytes(b"[fs]\nromfs_dir = juego/romfs\n\n[debug]\nlogs = 1\n")
    copia = tmp_path / "pkp.ini.copia"
    resultado = escribir_ini_copia(str(original), str(copia), "build/store/aoc")
    assert original.read_bytes() == b"[fs]\nromfs_dir = juego/romfs\n\n[debug]\nlogs = 1\n"
    contenido = copia.read_bytes().decode("utf-8")
    assert "[fs]" in contenido and "aoc_dir = build/store/aoc" in contenido
    assert "romfs_dir = juego/romfs" in contenido and "[debug]" in contenido
    assert resultado["copia"] == str(copia)
    with pytest.raises(ModError) as exc:
        escribir_ini_copia(str(original), str(original), "build/store/aoc")
    assert exc.value.code == "aoc.ini"


def test_cli_aoc_ini_rechaza_escribir_el_original(tmp_path, capsys):
    original = tmp_path / "pkp.ini"
    original.write_bytes(b"[fs]\n")
    antes = original.read_bytes()
    codigo, _salida, error = cli(capsys, "aoc-ini", str(original), "--aoc-dir", "x/aoc")
    assert codigo != 0 and "copia" in error.lower()
    assert original.read_bytes() == antes
    copia = tmp_path / "copia.ini"
    codigo, salida, error = cli(capsys, "aoc-ini", str(original), "--copia", str(copia),
                                "--aoc-dir", "x/aoc")
    assert (codigo, error) == (0, ""), salida + error
    assert "aoc_dir = x/aoc" in copia.read_text(encoding="utf-8")
