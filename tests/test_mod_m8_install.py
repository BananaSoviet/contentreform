"""M8 · `install` aplica el diagnóstico de celdas de `doctor` (F19 C1/C4).

Regresión de los cuatro casos del encargo `ENC-M8-INSTALACION.md`:

* A: dos mods en tablas distintas se instalan los dos;
* B: misma celda sin resolución → `exit≠0`, nombra a los dos mods y no escribe;
* C: misma celda con `override` → `exit=0` y gana el declarado (también se
  comprueba `priority`, el otro resolvedor firmado en D-026);
* P17: un paquete declarativo sin `romfs[]` es instalable y participa en el
  diagnóstico de celdas.

Todo se monta con manifiestos `mod.toml` y carpetas temporales: sin dump, sin
juego y sin ficheros del juego en el repo. La lectura de celdas es la misma
que usa `doctor` (`f21_validate._celdas_de`), así que no hay dos definiciones
de `#983 fila 63 +34`.
"""

from __future__ import annotations

import json
import os

import pytest

from pokopia.cli import main
from pokopia.mod import overlay as ov

BASE = """id = "{ident}"
version = "0.1.0"
name = "{nombre}"
authors = ["m8"]
game = ["2.0.1"]
title = "pokopia"
contract = "1"
mod_format = 1
container_md5 = {{ "LD_C0_R.BIN" = "{md5bin}", "LI_C0_R.IDX" = "{md5idx}" }}
"""

SET = """
[[set]]
table = {tabla}
row = {fila}
offset = {offset}
type = "u16"
value = {valor}
"""

ROMFS = """
[[romfs]]
path = "motor_asset_re/KIDS_PLATFORM_OUNCE/m8-{ident}.txt"
file = "payload/m8-{ident}.txt"
why = "prueba M8: fichero propio"
"""


@pytest.fixture(autouse=True)
def sin_procesos_del_juego(monkeypatch):
    """La guarda de `install` no debe depender de lo que corra en el PC."""
    monkeypatch.setattr(ov, "listar_procesos", lambda: [])


def mod(tmp_path, ident, *, tabla=983, fila=63, offset=34, valor=2998,
        extra="", con_romfs=True, md5bin="0" * 32, md5idx="1" * 32):
    """Carpeta de mod con una celda declarada y, si se pide, un fichero propio."""
    carpeta = tmp_path / ident
    carpeta.mkdir()
    texto = BASE.format(ident=ident, nombre=ident, md5bin=md5bin, md5idx=md5idx)
    # Las claves de resolución van en la raíz: si se escriben después de un
    # `[[set]]`/`[[romfs]]`, TOML las deja dentro de esa tabla y no cuentan.
    texto += extra
    texto += SET.format(tabla=tabla, fila=fila, offset=offset, valor=valor)
    if con_romfs:
        texto += ROMFS.format(ident=ident)
        archivo = carpeta / "payload" / ("m8-%s.txt" % ident)
        archivo.parent.mkdir(parents=True, exist_ok=True)
        archivo.write_bytes(ident.encode("utf-8"))
    (carpeta / "mod.toml").write_text(texto, encoding="utf-8", newline="\n")
    return carpeta


def instalar(capsys, ruta, store, *opciones):
    args = ["mod", "install", str(ruta), "--overlay", str(store), "--json", *opciones]
    codigo = main(args)
    captura = capsys.readouterr()
    return codigo, captura.out, captura.err


def registro(store):
    return ov.leer_registro(str(store))["mods"]


def nombres(store):
    return [entrada["name"] for entrada in registro(store)]


def test_a_tablas_distintas_se_instalan_las_dos(tmp_path, capsys):
    store = tmp_path / "store-a"
    a = mod(tmp_path, "m8-tabla-a", tabla=983)
    b = mod(tmp_path, "m8-tabla-b", tabla=41, fila=5, offset=0)

    codigo, salida, error = instalar(capsys, a, store, "--crear")
    assert (codigo, error) == (0, ""), salida + error
    codigo, salida, error = instalar(capsys, b, store)
    assert (codigo, error) == (0, ""), salida + error
    resultado = json.loads(salida)

    assert nombres(store) == ["m8-tabla-a", "m8-tabla-b"]
    assert (store / "mods" / "m8-tabla-a").is_dir()
    assert (store / "mods" / "m8-tabla-b").is_dir()
    assert resultado["celdas"] == {"declaradas": 1, "conflictos_resueltos": []}


def test_b_misma_celda_sin_override_aborta_y_nombra_los_dos(tmp_path, capsys):
    store = tmp_path / "store-b"
    a = mod(tmp_path, "m8-conf-a", valor=1)
    b = mod(tmp_path, "m8-conf-b", valor=2)

    assert instalar(capsys, a, store, "--crear")[0] == 0
    codigo, salida, error = instalar(capsys, b, store)
    assert codigo == 1, salida + error
    assert "ERROR: " in error and "conflicto de celdas" in error
    assert "'m8-conf-a'" in error and "'m8-conf-b'" in error
    assert "#983 fila 63 +34" in error
    assert "sin override" in error

    # La instalación es atómica: ni registro ni carpeta del mod rechazado.
    assert nombres(store) == ["m8-conf-a"]
    assert not (store / "mods" / "m8-conf-b").exists()
    assert (store / "mods" / "m8-conf-a").is_dir()


def test_c_misma_celda_con_override_gana_el_declarado(tmp_path, capsys):
    store = tmp_path / "store-c"
    a = mod(tmp_path, "m8-override-a", valor=1)
    b = mod(tmp_path, "m8-override-b", valor=2,
            extra='\noverride = ["m8-override-a"]\n')

    assert instalar(capsys, a, store, "--crear")[0] == 0
    codigo, salida, error = instalar(capsys, b, store)
    assert (codigo, error) == (0, ""), salida + error
    resultado = json.loads(salida)
    resuelto = resultado["celdas"]["conflictos_resueltos"][0]

    assert resuelto["celda"] == "#983 fila 63 +34 u16"
    assert resuelto["gana"] == "m8-override-b"
    assert resuelto["perdedor"] == "m8-override-a"
    assert resuelto["por"] == "override"
    assert nombres(store) == ["m8-override-b", "m8-override-a"]
    assert resultado["overlay"].index("m8-override-b") < \
        resultado["overlay"].index("m8-override-a")


def test_override_dirigido_a_otro_mod_no_resuelve(tmp_path, capsys):
    store = tmp_path / "store-c2"
    a = mod(tmp_path, "m8-otro-a")
    b = mod(tmp_path, "m8-otro-b", extra='\noverride = ["mod-que-no-esta"]\n')

    assert instalar(capsys, a, store, "--crear")[0] == 0
    codigo, _, error = instalar(capsys, b, store)
    assert codigo == 1
    assert "'m8-otro-a'" in error and "'m8-otro-b'" in error
    assert nombres(store) == ["m8-otro-a"]


def test_priority_resuelve_y_gana_la_mayor(tmp_path, capsys):
    store = tmp_path / "store-p"
    a = mod(tmp_path, "m8-prio-alta", extra="\npriority = 5\n", valor=1)
    b = mod(tmp_path, "m8-prio-baja", extra="\npriority = 1\n", valor=2)

    assert instalar(capsys, a, store, "--crear")[0] == 0
    codigo, salida, error = instalar(capsys, b, store)
    assert (codigo, error) == (0, ""), salida + error
    resuelto = json.loads(salida)["celdas"]["conflictos_resueltos"][0]
    assert resuelto["por"] == "priority" and resuelto["gana"] == "m8-prio-alta"
    assert nombres(store) == ["m8-prio-alta", "m8-prio-baja"]


def test_p17_paquete_declarativo_sin_romfs_es_instalable(tmp_path, capsys):
    store = tmp_path / "store-p17"
    celdas = mod(tmp_path, "m8-solo-celdas", con_romfs=False)

    codigo, salida, error = instalar(capsys, celdas, store, "--crear")
    assert (codigo, error) == (0, ""), salida + error
    resultado = json.loads(salida)
    assert resultado["files"] == [] and resultado["celdas"]["declaradas"] == 1
    assert (store / "mods" / "m8-solo-celdas").is_dir()
    celda = registro(store)[0]["cells"]["cells"][0]
    assert (celda["table"], celda["row"], celda["offset"]) == (983, 63, 34)

    # El mod sin romfs[] entra en el diagnóstico del siguiente install.
    otro = mod(tmp_path, "m8-p17-conflicto", valor=9)
    codigo, salida, error = instalar(capsys, otro, store)
    assert codigo == 1
    assert "m8-solo-celdas" in error and "m8-p17-conflicto" in error
    assert nombres(store) == ["m8-solo-celdas"]


def test_reinstalar_el_mismo_mod_no_es_conflicto(tmp_path, capsys):
    store = tmp_path / "store-idem"
    a = mod(tmp_path, "m8-idem")
    assert instalar(capsys, a, store, "--crear")[0] == 0
    codigo, salida, error = instalar(capsys, a, store)
    assert (codigo, error) == (0, ""), salida + error
    assert json.loads(salida)["celdas"]["conflictos_resueltos"] == []
    assert nombres(store) == ["m8-idem"]
    assert len(os.listdir(str(store / "mods"))) == 1
