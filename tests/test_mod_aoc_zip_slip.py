"""Regresión de seguridad AOC: un `.pkmod` no puede escribir fuera de `aoc/<id>/romfs/`.

El ataque se construye sobre un paquete real generado por `pkp mod pack`: se
reescribe el `mod.toml` anotado para que `files[].path` (y `files[].file`)
contengan `../../`, y se añade la entrada ZIP con esos bytes. Sin la validación
el install copiaba el fichero por encima de la raíz del almacén.

Sin dump, sin juego, sin ini real. Todo sobre copias temporales.
"""

from __future__ import annotations

import hashlib
import json
import os
import stat
import zipfile

import pytest

from pokopia.cli import main
from pokopia.mod import overlay as ov
from pokopia.mod.aoc import (aoc_id, archivos_del_paquete, indice_de_ruta,
                             rel_addon, rel_store, ruta_romfs)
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
index = 2
name = "{nombre}"
grid = "mapas/STGDAT02"
why = "mapa nuevo declarado por el autor"
"""

SEGURO = "%s/STGDAT02" % ruta_romfs(2)
# Cuatro `..` desde `store/aoc/.pkp-tmp-2-<pid>/romfs` dejan el fichero en la
# raiz de tmp_path: si el install viejo copiaba, `ESCAPPED.txt` aparece ahi y
# la asercion falla. No es un `..` simbolico: el destino real es verificable.
ESCAPE = "aoc/%s/romfs/../../../../ESCAPPED.txt" % aoc_id(2)
VACIO_SHA = hashlib.sha256(b"").hexdigest()


@pytest.fixture(autouse=True)
def sin_procesos_del_juego(monkeypatch):
    monkeypatch.setattr(ov, "listar_procesos", lambda: [])


def _crear_mod(tmp_path, ident):
    carpeta = tmp_path / ident
    carpeta.mkdir()
    (carpeta / "mod.toml").write_text(
        (BASE + AOC).format(ident=ident, nombre=ident, md5bin="0" * 32,
                            md5idx="1" * 32), encoding="utf-8", newline="\n")
    (carpeta / "mapas").mkdir()
    (carpeta / "mapas" / "STGDAT02").write_bytes(b"Q-MAPA-" + ident.encode("ascii"))
    return carpeta


def _cli(capsys, *args):
    codigo = main(["mod", *[str(a) for a in args], "--json"])
    captura = capsys.readouterr()
    return codigo, captura.out, captura.err


def _paquete(tmp_path, capsys, ident):
    carpeta = _crear_mod(tmp_path, ident)
    salida = tmp_path / "paquetes"
    assert _cli(capsys, "pack", str(carpeta), "-o", str(salida))[0] == 0
    return salida / ("%s-0.1.0.pkmod" % ident)


def test_las_api_de_ruta_rechazan_traversal_absoluto_unidad_y_separadores_mixtos():
    malos = [
        ESCAPE,
        "aoc/%s/romfs/../ESCAPPED.txt" % aoc_id(2),
        "/aoc/%s/romfs/STGDAT02" % aoc_id(2),
        ("C" + ":") + "/aoc/%s/romfs/STGDAT02" % aoc_id(2),
        "aoc\\%s\\romfs\\STGDAT02" % aoc_id(2),
        "aoc/%s/romfs/./STGDAT02" % aoc_id(2),
        "aoc/%s/romfs//STGDAT02" % aoc_id(2),
        "aoc/%s/romfs/" % aoc_id(2),
        "%s/STGDAT02" % ruta_romfs(1),                 # indice reservado (DLC real)
        "aoc/0400A3A01EE4E002/romfs/STGDAT02",       # id incoherente con el indice
        "",
        None,
    ]
    for ruta in malos:
        for api in (indice_de_ruta, rel_store, rel_addon):
            with pytest.raises(ModError) as exc:
                api(ruta)
            assert exc.value.code == "aoc.path", (api.__name__, ruta)

    # El contrato válido no cambia: id 16 hex, indice 2, ruta relativa limpia.
    assert indice_de_ruta(SEGURO) == 2
    assert rel_store(SEGURO) == "%s/romfs/STGDAT02" % aoc_id(2)
    assert rel_addon(SEGURO) == "romfs/STGDAT02"


def test_archivos_del_paquete_rechaza_path_y_file_fuera_del_addon():
    medir = lambda rel: (0, VACIO_SHA)

    def doc(path, file):
        return {"aoc": [{"index": 2, "files": [
            {"path": path, "file": file, "size": 0, "sha256": VACIO_SHA}]}]}

    for path, file in ((ESCAPE, SEGURO), (SEGURO, ESCAPE)):
        with pytest.raises(ModError) as exc:
            archivos_del_paquete(doc(path, file), medir)
        assert exc.value.code == "aoc.path"
        assert "romfs" in str(exc.value)

    resultado = archivos_del_paquete(doc(SEGURO, SEGURO), medir)
    assert [f.path for f in resultado] == [SEGURO]


def test_install_de_un_pkmod_con_entrada_traversal_falla_y_no_escribe_fuera(tmp_path, capsys):
    paquete = _paquete(tmp_path, capsys, "q-slip")
    with zipfile.ZipFile(paquete) as zf:
        entradas = [(info.filename, zf.read(info.filename)) for info in zf.infolist()]
    contenido_grid = dict(entradas)[SEGURO]
    manifiesto = dict(entradas)["mod.toml"].decode("utf-8")
    assert SEGURO in manifiesto
    manifiesto = manifiesto.replace(SEGURO, ESCAPE)

    malicioso = tmp_path / "q-slip-malicioso.pkmod"
    with zipfile.ZipFile(malicioso, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre, datos in entradas:
            zf.writestr(nombre, manifiesto.encode("utf-8") if nombre == "mod.toml"
                        else datos)
        zf.writestr(ESCAPE, contenido_grid)

    store = tmp_path / "store"
    codigo, salida, error = _cli(capsys, "install", str(malicioso),
                                 "--overlay", str(store), "--crear")
    # Primero el efecto: con el codigo viejo el fichero llega a tmp_path raiz.
    escapados = list(tmp_path.rglob("ESCAPPED.txt"))
    assert not escapados, "el install escribio fuera del destino: %s" % escapados
    assert codigo != 0, salida + error
    # El guardián del ZIP lo rechaza antes de leer el manifiesto (code `io`);
    # si el ZIP pasara, `archivos_del_paquete` lo rechaza con code `aoc.path`.
    assert "aoc.path" in error or "no es una ruta segura" in error, error
    assert not (store / "aoc").exists() or not list((store / "aoc").rglob("*"))


@pytest.mark.parametrize("entrada", [
    "aoc/%s/romfs/../ESCAPE.txt" % aoc_id(2),     # traversal
    "/aoc/%s/romfs/ESCAPE.txt" % aoc_id(2),       # ruta absoluta
    ("C" + ":") + "/aoc/%s/romfs/ESCAPE.txt" % aoc_id(2),  # unidad Windows
    "aoc\\%s\\romfs\\ESCAPE.txt" % aoc_id(2),     # separadores mixtos
])
def test_el_zip_rechaza_entradas_fuera_del_destino(tmp_path, capsys, entrada):
    """La frontera del ZIP rechaza la entrada antes de tocar el almacen."""
    paquete = _paquete(tmp_path, capsys, "q-frontera")
    with zipfile.ZipFile(paquete) as zf:
        entradas = [(info.filename, zf.read(info.filename)) for info in zf.infolist()]

    malicioso = tmp_path / "q-frontera-malicioso.pkmod"
    with zipfile.ZipFile(malicioso, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre, datos in entradas:
            zf.writestr(nombre, datos)
        # Python normaliza '\' a '/' al escribir; se parchean los bytes del ZIP
        # para que la entrada conserve el separador mixto literal.
        nombre_escrito = entrada.replace("\\", "/")
        zf.writestr(nombre_escrito, b"ESCAPE")
    if entrada != nombre_escrito:
        crudo = malicioso.read_bytes()
        assert crudo.count(nombre_escrito.encode()) >= 2
        malicioso.write_bytes(crudo.replace(nombre_escrito.encode(), entrada.encode()))
    with zipfile.ZipFile(malicioso) as zf:
        crudos = [getattr(i, "orig_filename", i.filename) for i in zf.infolist()]
        assert entrada in crudos, crudos

    store = tmp_path / "store"
    codigo, salida, error = _cli(capsys, "install", str(malicioso),
                                 "--overlay", str(store), "--crear")
    assert codigo != 0, salida + error
    assert "no es una ruta segura" in error, error
    assert not (store / "aoc").exists() or not list((store / "aoc").rglob("*"))


def test_un_pkmod_con_entrada_enlace_simbolico_se_rechaza(tmp_path, capsys):
    paquete = _paquete(tmp_path, capsys, "q-link")
    with zipfile.ZipFile(paquete) as zf:
        entradas = [(info.filename, zf.read(info.filename)) for info in zf.infolist()]

    enlace = tmp_path / "q-link-enlace.pkmod"
    with zipfile.ZipFile(enlace, "w", zipfile.ZIP_DEFLATED) as zf:
        for nombre, datos in entradas:
            zf.writestr(nombre, datos)
        info = zipfile.ZipInfo(SEGURO.replace("STGDAT02", "ENLACE.txt"),
                               date_time=(1980, 1, 1, 0, 0, 0))
        info.create_system = 3                 # Unix: los bits de modo son reales
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        zf.writestr(info, b"../../ESCAPPED.txt")

    store = tmp_path / "store"
    codigo, salida, error = _cli(capsys, "install", str(enlace),
                                 "--overlay", str(store), "--crear")
    assert codigo != 0, salida + error
    assert "enlace" in error.lower(), error
    assert not list(tmp_path.rglob("ESCAPPED.txt"))
