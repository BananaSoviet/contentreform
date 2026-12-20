"""Lote H · Text operations de Content Patcher sobre celdas de texto medidas.

Las cuatro operaciones (`Append`, `Prepend`, `RemoveDelimited`,
`ReplaceDelimited`) se aplican a slots de una tabla de texto con la geometria
declarada en `pokopia/tables/registry.py`. El contenedor es **sintetico** y los
textos son marcadores inventados: ningun byte del juego, ninguna ruta del dump
y ningun texto del juego en la evidencia (D-020).

Criterio de idempotencia: `op(op(x)) == op(x)` para cada operacion y, de punta
a punta, reaplicar el mismo mod sobre la copia ya parcheada no escribe nada.
"""

from __future__ import annotations

import contextlib
import copy
import shutil

import pytest

from pokopia import cli, paths, tables
from pokopia.mod import textops
from pokopia.mod.toml_manifest import dumps
from tests import helpers

TABLA = helpers.TEXT_TABLE                     # 6, tabla de texto sintetica
IDS = (4, 5, 6, 7)
SLOT = tables.SINGULAR_SLOT
ORDINALES = tuple(tables.slot_ordinal(tables.get(TABLA), i, SLOT)
                  for i in IDS) if tables.get(TABLA) else (0, 6, 12, 18)


def _op(operation: str, **kwargs) -> textops.TextOp:
    base = {"table": TABLA, "id": IDS[0], "slot": SLOT,
            "operation": operation, "why": "celda sintetica del lote H"}
    base.update(kwargs)
    return textops.TextOp(**base)


# --------------------------------------------------------------------------
# Operaciones puras (rojo/verde)
# --------------------------------------------------------------------------

def test_append_y_prepend_con_delimitador_y_idempotencia():
    append = _op("Append", value=" 127 128 ", delimiter=" ")
    assert textops.apply_operation("74 446", append) == "74 446 127 128"
    assert textops.apply_operation("74 446 127 128", append) == "74 446 127 128"

    prepend = _op("Prepend", value="A", delimiter="/")
    assert textops.apply_operation("B/C", prepend) == "A/B/C"
    assert textops.apply_operation("A/B/C", prepend) == "A/B/C"

    # El delimitador se ignora si la celda esta vacia (guia oficial).
    assert textops.apply_operation("", _op("Append", value="C", delimiter="/")) == "C"
    assert textops.apply_operation("", _op("Prepend", value="C", delimiter="/")) == "C"
    # Delimitador por omision "/" y delimitador explicito vacio.
    assert textops.apply_operation("A/B", _op("Append", value="C")) == "A/B/C"
    assert textops.apply_operation("A/B", _op("Append", value="C", delimiter="")) == "A/BC"


def test_append_prepend_sobre_celda_vacia_son_idempotentes():
    """La guía ignora el delimitador en celda vacía; la 2.ª pasada no duplica."""
    append = _op("Append", value="C", delimiter="/")
    assert textops.apply_operation("", append) == "C"
    assert textops.apply_operation("C", append) == "C"
    prepend = _op("Prepend", value="C", delimiter="/")
    assert textops.apply_operation("", prepend) == "C"
    assert textops.apply_operation("C", prepend) == "C"
    # El valor puede contener el delimitador y la celda seguir vacía al inicio.
    con_delimitador = _op("Append", value="C/D", delimiter="/")
    assert textops.apply_operation("", con_delimitador) == "C/D"
    assert textops.apply_operation("C/D", con_delimitador) == "C/D"
    # Delimitador explícitamente vacío: misma regla.
    sin_delimitador = _op("Append", value="C", delimiter="")
    assert textops.apply_operation("", sin_delimitador) == "C"
    assert textops.apply_operation("C", sin_delimitador) == "C"


def test_remove_delimited_coincidencia_exacta_y_modos():
    assert textops.apply_operation(
        "A/B/C", _op("RemoveDelimited", search="B", delimiter="/")) == "A/C"
    # No quita subcadenas dentro de un valor delimitado.
    assert textops.apply_operation(
        "A/BB/B/C", _op("RemoveDelimited", search="B", delimiter="/")) == "A/BB/C"
    assert textops.apply_operation(
        "B/A/B/B", _op("RemoveDelimited", search="B", delimiter="/",
                       replace_mode="First")) == "A/B/B"
    assert textops.apply_operation(
        "B/A/B/B", _op("RemoveDelimited", search="B", delimiter="/",
                       replace_mode="Last")) == "B/A/B"
    assert textops.apply_operation(
        "B/A/B/B", _op("RemoveDelimited", search="B", delimiter="/",
                       replace_mode="All")) == "A"
    sin_coincidencia = textops.apply_operation(
        "A/C", _op("RemoveDelimited", search="B", delimiter="/"))
    assert sin_coincidencia == "A/C"


def test_replace_delimited_coincidencia_exacta_modos_e_idempotencia():
    op = _op("ReplaceDelimited", search="446", value="128", delimiter=" ")
    assert textops.apply_operation("74 446 797", op) == "74 128 797"
    assert textops.apply_operation("74 128 797", op) == "74 128 797"
    assert textops.apply_operation(
        "446 446 446", _op("ReplaceDelimited", search="446", value="Z",
                           delimiter=" ", replace_mode="First")) == "Z 446 446"
    assert textops.apply_operation(
        "446 446 446", _op("ReplaceDelimited", search="446", value="Z",
                           delimiter=" ", replace_mode="Last")) == "446 446 Z"
    assert textops.apply_operation(
        "446 446 446", _op("ReplaceDelimited", search="446", value="Z",
                           delimiter=" ", replace_mode="All")) == "Z Z Z"
    assert textops.apply_operation(
        "A/4467/C", _op("ReplaceDelimited", search="446", value="Z",
                        delimiter="/")) == "A/4467/C"


def test_target_breadcrumb_acepta_texto_y_lista():
    assert textops.parse_target("6.5.singular") == (TABLA, 5, 0)
    assert textops.parse_target("6.5.plural") == (TABLA, 5, 2)
    assert textops.parse_target([6, 5, 3]) == (TABLA, 5, 3)
    with pytest.raises(ValueError):
        textops.parse_target("6.5.desconocido")


# --------------------------------------------------------------------------
# De punta a punta: validate + apply sobre una copia
# --------------------------------------------------------------------------

@pytest.fixture()
def mundo(tmp_path):
    """Contenedor sintetico con una tabla de texto de 10 filas / 60 slots."""
    with contextlib.ExitStack() as stack:
        spec = stack.enter_context(helpers.temp_spec(
            TABLA, kind="text", header=64, stride=32, count=10, version=2,
            pool_start=64 + 32 * 10, language="es", confidence="verified",
            source="tests"))
        slots = [b"MARK-%02d" % i for i in range(60)]
        slots[ORDINALES[0]] = b"BASE-A"
        slots[ORDINALES[1]] = b"BASE-C"
        slots[ORDINALES[2]] = b"DEL-E|BASE-F|DEL-E"
        slots[ORDINALES[3]] = b"BASE-G/OLD/BASE-I"
        payload = helpers.text_payload(slots, count=10)
        cont = helpers.make_container(str(tmp_path / "base"), {TABLA: payload})
        hashes = {i: tables.block_sha256(spec, slots, i) for i in IDS}
        yield cont, payload, slots, hashes


def _doc(cont, hashes):
    doc = helpers.base_doc(cont, "paridad-h")
    doc["text_ops"] = [
        {"operation": "append", "target": "6.4.singular", "value": "ADD-B",
         "delimiter": "|", "expect_sha256": hashes[4],
         "why": "Append sobre slot medido del lote H"},
        {"operation": "Prepend", "target": "6.5.singular", "value": "PRE-D",
         "delimiter": "|", "expect_sha256": hashes[5],
         "why": "Prepend sobre slot medido del lote H"},
        {"operation": "RemoveDelimited", "target": [6, 6, 0], "search": "DEL-E",
         "delimiter": "|", "replace_mode": "All", "expect_sha256": hashes[6],
         "why": "RemoveDelimited sobre slot medido del lote H"},
        {"operation": "ReplaceDelimited", "target": "6.7.0", "search": "OLD",
         "value": "NEW", "delimiter": "/", "expect_sha256": hashes[7],
         "why": "ReplaceDelimited sobre slot medido del lote H"},
    ]
    return doc


def _paquete(tmp_path, cont, hashes, nombre="lote-h", doc=None):
    carpeta = tmp_path / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "mod.toml").write_text(
        dumps(doc if doc is not None else _doc(cont, hashes)), encoding="utf-8")
    return carpeta


def _cli(capsys, *args):
    codigo = cli.main(list(map(str, args)))
    return codigo, capsys.readouterr().out


def test_text_ops_valida_y_aplica_cuatro_operaciones(tmp_path, mundo, capsys):
    cont, payload, slots, hashes = mundo
    carpeta = _paquete(tmp_path, cont, hashes)

    codigo, salida = _cli(capsys, "mod", "validate", carpeta,
                          "--container", cont.dir)
    assert codigo == 0, salida
    assert "resultado: OK" in salida

    copia = tmp_path / "copia"
    shutil.copytree(cont.dir, copia)
    codigo, salida = _cli(capsys, "mod", "apply", carpeta, "--container", copia,
                          "--yes", "--no-backup")
    assert codigo == 0, salida
    assert "resultado: OK" in salida

    copia_cont = paths.Container(str(copia), str(copia / paths.IDX_NAME),
                                 str(copia / paths.BIN_NAME))
    nuevo = helpers.read_payload(copia_cont, TABLA)
    finales, terminado = tables.parse_pool(tables.get(TABLA), nuevo)
    assert terminado
    assert finales[ORDINALES[0]] == b"BASE-A|ADD-B"
    assert finales[ORDINALES[1]] == b"PRE-D|BASE-C"
    assert finales[ORDINALES[2]] == b"BASE-F"
    assert finales[ORDINALES[3]] == b"BASE-G/NEW/BASE-I"
    for i, (antes, despues) in enumerate(zip(slots, finales)):
        if i not in ORDINALES:
            assert antes == despues, "slot %d no tocado cambio" % i
    # Los registros de nombres ya no quedan intactos: los seis int32 de cada
    # uno siguen el delta del pool hasta el fin de su slot (canon 18 §2).
    esperado_reg = tables.shift_text_records(tables.get(TABLA), payload, slots, finales)
    assert nuevo[:64 + 32 * 10] == esperado_reg[:64 + 32 * 10]


def test_text_ops_reaplicar_no_escribe_nada(tmp_path, mundo, capsys):
    """Idempotencia de punta a punta: la segunda pasada deja el contenedor igual."""
    cont, _payload, _slots, hashes = mundo
    carpeta = _paquete(tmp_path, cont, hashes, "primera")
    copia = tmp_path / "copia"
    shutil.copytree(cont.dir, copia)
    assert _cli(capsys, "mod", "apply", carpeta, "--container", copia,
                "--yes", "--no-backup")[0] == 0
    md5_primera = paths.container_md5(paths.Container(
        str(copia), str(copia / paths.IDX_NAME), str(copia / paths.BIN_NAME)))

    # El manifiesto se reancla al md5 de la copia (la regla de build no cambia),
    # pero los hashes de los bloques siguen siendo los del contenedor original.
    copia_cont = paths.Container(str(copia), str(copia / paths.IDX_NAME),
                                 str(copia / paths.BIN_NAME))
    doc = _doc(cont, hashes)
    doc["game"]["container_md5"] = paths.container_md5(copia_cont)
    segunda = _paquete(tmp_path, cont, hashes, "segunda", doc=doc)

    codigo, salida = _cli(capsys, "mod", "apply", segunda, "--container", copia,
                          "--yes", "--no-backup")
    assert codigo == 0, salida
    assert "ya aplicadas" in salida
    assert paths.container_md5(copia_cont) == md5_primera


def test_text_ops_reaplicar_sobre_celda_vacia_no_escribe_nada(tmp_path, mundo, capsys):
    """Append/Prepend sobre celdas vacías: la 2.ª pasada deja el contenedor igual."""
    _cont, _payload, slots_base, _hashes = mundo
    slots = list(slots_base)
    slots[ORDINALES[0]] = b""
    slots[ORDINALES[1]] = b""
    payload = helpers.text_payload(slots, count=10)
    cont = helpers.make_container(str(tmp_path / "vacio"), {TABLA: payload})
    doc = helpers.base_doc(cont, "paridad-h-vacio")
    doc["text_ops"] = [
        {"operation": "Append", "target": "6.4.singular", "value": "ADD-C",
         "delimiter": "/", "expect": "",
         "why": "Append sobre celda vacía del lote H"},
        {"operation": "Prepend", "target": "6.5.singular", "value": "PRE-D",
         "delimiter": "/", "expect": "",
         "why": "Prepend sobre celda vacía del lote H"},
    ]
    carpeta = _paquete(tmp_path, cont, {}, "vacio-primera", doc=doc)
    copia = tmp_path / "copia-vacia"
    shutil.copytree(cont.dir, copia)
    copia_cont = paths.Container(str(copia), str(copia / paths.IDX_NAME),
                                 str(copia / paths.BIN_NAME))
    codigo, salida = _cli(capsys, "mod", "validate", carpeta, "--container", cont.dir)
    assert codigo == 0, salida
    codigo, salida = _cli(capsys, "mod", "apply", carpeta, "--container", copia,
                          "--yes", "--no-backup")
    assert codigo == 0, salida
    spec = tables.get(TABLA)
    assert spec is not None
    finales, terminado = tables.parse_pool(
        spec, helpers.read_payload(copia_cont, TABLA))
    assert terminado
    assert finales[ORDINALES[0]] == b"ADD-C"
    assert finales[ORDINALES[1]] == b"PRE-D"
    md5_primera = paths.container_md5(copia_cont)

    doc2 = copy.deepcopy(doc)
    doc2["game"]["container_md5"] = paths.container_md5(copia_cont)
    segunda = _paquete(tmp_path, cont, {}, "vacio-segunda", doc=doc2)
    codigo, salida = _cli(capsys, "mod", "apply", segunda, "--container", copia,
                          "--yes", "--no-backup")
    assert codigo == 0, salida
    assert "ya aplicadas" in salida
    assert paths.container_md5(copia_cont) == md5_primera


def test_text_ops_hash_erroneo_no_imprime_texto(tmp_path, mundo, capsys):
    cont, _payload, _slots, hashes = mundo
    doc = _doc(cont, hashes)
    doc["text_ops"][0]["expect_sha256"] = "0" * 64
    carpeta = _paquete(tmp_path, cont, hashes, "roto", doc=doc)

    codigo, salida = _cli(capsys, "mod", "validate", carpeta,
                          "--container", cont.dir)
    assert codigo != 0
    assert "sha256" in salida
    assert "BASE-A" not in salida and "MARK-" not in salida
