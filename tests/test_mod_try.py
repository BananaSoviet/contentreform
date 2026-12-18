"""`pkp mod try` contra una instalacion de Recompia sintetica en tmp.

Contenedores sinteticos: ninguna ruta del dump, ningun contenido del juego.
Cubre: modo seco (no escribe nada fuera del tmp de la prueba), ruta real con
copia en tmp (paquete + mods/ + modtopia.toml), idempotencia y la vuelta con
`pkp mod uninstall <id> --recompia`.
"""
from __future__ import annotations

import contextlib
import hashlib
import io
import os
import struct
import tomllib
import zipfile
from contextlib import redirect_stdout

from pokopia import cli
from pokopia.mod import toml_manifest
from pokopia.mod.f21_validate import doctor_paquetes

from tests import helpers

TABLA_ITEMS = 1097
FILA = 3
OFFSET_NAMEINDEX = 34
NAMEINDEX = 2281
NAMEINDEX_NUEVO = 2963
TABLA_TEXTO = 4919
TEXTO_ID = 5
TEXTO_NUEVO = "prueba-try"
VACIO = hashlib.sha256(b"").hexdigest()


def _ficheros(raiz: str) -> set[str]:
    vistos = set()
    for base, _dirs, ficheros in os.walk(raiz):
        for nombre in ficheros:
            vistos.add(os.path.relpath(os.path.join(base, nombre), raiz))
    return vistos


@contextlib.contextmanager
def _montaje(tmp_path):
    """Tablas sinteticas + Recompia falsa + mod.toml con una celda y un texto."""
    with helpers.records_spec(TABLA_ITEMS, count=FILA + 1, stride=56, version=3), \
            helpers.text_spec(TABLA_TEXTO, count=8):
        raiz = tmp_path / "recompia-falsa"
        romfs = raiz / "romfs"
        datos_fila = struct.pack("<H", NAMEINDEX).rjust(OFFSET_NAMEINDEX + 2, b"\x00")
        cont = helpers.make_container(str(romfs), {
            TABLA_ITEMS: helpers.records_payload({FILA: datos_fila}, count=FILA + 1,
                                                 stride=56, version=3),
            TABLA_TEXTO: helpers.text_payload([b""] * (8 * 6), count=8),
        }, entries=TABLA_TEXTO + 1)
        (raiz / "pkp.ini").write_text("[fs]\nromfs = romfs\n", encoding="utf-8")

        doc = helpers.base_doc(cont, name="prueba-try")
        doc["description"] = "prueba sintetica de try"
        doc["edits"] = [{
            "table": TABLA_ITEMS, "row": FILA, "offset": OFFSET_NAMEINDEX, "type": "u16",
            "expect": str(NAMEINDEX), "value": str(NAMEINDEX_NUEVO),
            "why": "celda sintetica de prueba", "confidence": "verified",
        }]
        doc["text"] = [{
            "table": TABLA_TEXTO, "id": TEXTO_ID, "slot": 0,
            "expect_sha256": VACIO, "value": TEXTO_NUEVO,
            "why": "texto sintetico de prueba", "confidence": "verified",
        }]
        carpeta = tmp_path / "mod-prueba"
        carpeta.mkdir()
        (carpeta / "mod.toml").write_text(toml_manifest.dumps(doc), encoding="utf-8")
        yield str(raiz), str(carpeta)


def _correr(argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        codigo = cli.main(argv)
    return codigo, buf.getvalue()


def test_try_seco_no_toca_nada(tmp_path):
    with _montaje(tmp_path) as (recompia, mod):
        antes = _ficheros(str(tmp_path))
        codigo, salida = _correr(["mod", "try", mod, "--recompia", recompia, "--seco"])
        assert codigo == 0, salida
        assert _ficheros(str(tmp_path)) == antes
        assert not os.path.exists(os.path.join(recompia, "mods"))
        lineas = salida.splitlines()
        assert len(lineas) == 6, salida
        assert all(linea.startswith("[seco] ") for linea in lineas), salida
        assert "mira en pantalla: prueba sintetica de try" in salida
        assert "order += \"prueba-try\"" in salida
        assert "no se escribe nada" in salida
        codigo, salida = _correr(["mod", "try", mod, "--recompia", recompia, "--dry-run"])
        assert codigo == 0 and _ficheros(str(tmp_path)) == antes


def test_try_instala_en_mods_y_es_idempotente(tmp_path):
    with _montaje(tmp_path) as (recompia, mod):
        paquetes = str(tmp_path / "pkgs")
        trabajo = str(tmp_path / "work")
        argv = ["mod", "try", mod, "--recompia", recompia, "-o", paquetes, "--work", trabajo]

        codigo, salida = _correr(argv)
        assert codigo == 0, salida
        assert "validado OK" in salida
        assert "mira en pantalla: prueba sintetica de try" in salida
        assert "revertir: pkp mod uninstall prueba-try --recompia" in salida
        mods = os.path.join(recompia, "mods")
        paquete = os.path.join(mods, "prueba-try-0.1.0.pkmod")
        assert sorted(os.listdir(mods)) == ["modtopia.toml", "prueba-try-0.1.0.pkmod"]
        with zipfile.ZipFile(paquete) as zf:
            assert sorted(zf.namelist()) == ["mod.toml", "payload/LD_C0_R.BIN",
                                             "payload/LI_C0_R.IDX"]
            doc = tomllib.loads(zf.read("mod.toml").decode("utf-8"))
        assert doc["compiled_payload"] is True and doc["game"] == ["2.0.1"]
        with open(os.path.join(mods, "modtopia.toml"), "rb") as fh:
            assert tomllib.load(fh) == {"order": ["prueba-try"], "disabled": []}
        assert doctor_paquetes([paquete], dump=os.path.join(recompia, "romfs"))["ok"]

        # Segunda pasada: mismo fichero, mismo sha256, sin duplicar order ni ficheros.
        codigo, salida = _correr(argv)
        assert codigo == 0, salida
        assert "(ya estaba)" in salida
        assert sorted(os.listdir(mods)) == ["modtopia.toml", "prueba-try-0.1.0.pkmod"]
        with open(os.path.join(mods, "modtopia.toml"), "rb") as fh:
            assert tomllib.load(fh) == {"order": ["prueba-try"], "disabled": []}

        # Vuelta: pkp mod uninstall <id> --recompia saca el .pkmod y limpia order.
        codigo, salida = _correr(["mod", "uninstall", "prueba-try", "--recompia", recompia])
        assert codigo == 0, salida
        assert "resultado: OK" in salida
        assert sorted(os.listdir(mods)) == ["_retirados", "modtopia.toml"]
        with open(os.path.join(mods, "modtopia.toml"), "rb") as fh:
            assert tomllib.load(fh) == {"order": [], "disabled": []}
        codigo, salida = _correr(["mod", "uninstall", "prueba-try", "--recompia", recompia])
        assert codigo == 1 and "FALLIDO" in salida


def test_uninstall_recompia_dry_run_no_toca(tmp_path):
    """--recompia con dry-run dice que moveria y no toca mods/."""
    with _montaje(tmp_path) as (recompia, mod):
        _correr(["mod", "try", mod, "--recompia", recompia,
                 "-o", str(tmp_path / "pkgs"), "--work", str(tmp_path / "work")])
        mods = os.path.join(recompia, "mods")
        antes = _ficheros(mods)
        codigo, salida = _correr(["mod", "uninstall", "prueba-try", "--recompia", recompia,
                                  "--dry-run"])
        assert codigo == 0 and "[dry-run]" in salida
        assert _ficheros(mods) == antes


def test_try_paquete_existente_se_instala(tmp_path):
    """Un .pkmod dado a `try` se valida contra Recompia y se instala tal cual."""
    with _montaje(tmp_path) as (recompia, mod):
        _correr(["mod", "try", mod, "--recompia", recompia,
                 "-o", str(tmp_path / "pkgs"), "--work", str(tmp_path / "work")])
        origen = os.path.join(recompia, "mods", "prueba-try-0.1.0.pkmod")
        copia = str(tmp_path / "prueba-try-0.1.0.pkmod")
        with open(origen, "rb") as src, open(copia, "wb") as dst:
            dst.write(src.read())
        otra = str(tmp_path / "recompia-falsa-2")
        os.makedirs(otra)
        with open(os.path.join(otra, "pkp.ini"), "w", encoding="utf-8") as fh:
            fh.write("[fs]\nromfs = %s\n" % os.path.join(recompia, "romfs").replace("\\", "/"))
        codigo, salida = _correr(["mod", "try", copia, "--recompia", otra])
        assert codigo == 0, salida
        assert os.path.isfile(os.path.join(otra, "mods", "prueba-try-0.1.0.pkmod"))
        with open(os.path.join(otra, "mods", "modtopia.toml"), "rb") as fh:
            assert tomllib.load(fh)["order"] == ["prueba-try"]
