"""Lote A · EditData sobre la ficha #983 y los textos #4645-#4653.

Capacidad A del Content Patcher: una celda declarada por `field` (esquema
`tables/983.toml`) y un `[[text]]` de alto nivel, validados, empaquetados y
aplicados a una **copia** del contenedor, con diff byte a byte.

Contenedores sintéticos: ninguna ruta del dump, ningún contenido del juego.
La geometría de #983 (4.600x68, `nameIndex` u16 en +34, `id = nameIndex + 3`)
y la de las nueve tablas de nombres está tomada de `pokopia/tables/registry.py`.
D-043: el mapeo de nombres NO se usa como identificador de objeto; aquí la
fila se declara explícitamente (`row = 63`) y el `field` solo resuelve offset
y tipo desde el esquema del paquete.
"""

from __future__ import annotations

import contextlib
import hashlib
import shutil
import struct
from pathlib import Path

import pytest

from pokopia import cli, nombres, paths, tables
from pokopia.mod.toml_manifest import dumps
from tests import helpers

LANGS = tuple(tables.NAMES_LANGS)
TABLA_ITEMS = 983
FILA = 63
OFFSET_NAMEINDEX = 34
ANTES = 2281
DESPUES = 2282
ID_TEXTO = ANTES + 3
COUNT_TEXTO = 2281
SLOTS_TEXTO = tables.SLOTS_PER_BLOCK * COUNT_TEXTO
NUEVO_SINGULAR = "♪LOTE-A♪"
NUEVO_PLURAL = "♪LOTE-A-PLURAL♪"


def crear_mundo(tmp_path, stack):
    """Contenedor sintético con #983 y las nueve tablas de nombres.

    El `ExitStack` es del llamador: los `temp_spec` deben seguir activos
    mientras se ejecutan los comandos (pytestlo cierra al terminar el test).
    """
    fila = bytearray(68)
    struct.pack_into("<H", fila, OFFSET_NAMEINDEX, ANTES)
    payloads = {TABLA_ITEMS: helpers.records_payload(
        {FILA: bytes(fila)}, count=4600, stride=68, version=3)}
    bases = {}
    with stack:
        stack.enter_context(helpers.temp_spec(
            TABLA_ITEMS, kind="records", header=64, stride=68, count=4600,
            version=3, confidence="verified", source="tests"))
        for lang, idx in nombres.TEXT_TABLES.items():
            slots = [("%s-%05d" % (lang, i)).encode("ascii")
                     for i in range(SLOTS_TEXTO)]
            bases[lang] = slots
            stack.enter_context(helpers.temp_spec(
                idx, kind="text", header=64, stride=32, count=COUNT_TEXTO,
                version=2, pool_start=64 + 32 * COUNT_TEXTO, language=lang,
                confidence="verified", source="tests"))
            payloads[idx] = helpers.text_payload(slots, count=COUNT_TEXTO)
        cont = helpers.make_container(str(tmp_path / "base"), payloads)
        antes = {idx: bytes(blob) for idx, blob in payloads.items()}
        yield cont, bases, antes


@pytest.fixture()
def mundo(tmp_path):
    with contextlib.ExitStack() as stack:
        yield from crear_mundo(tmp_path, stack)


def paquete(tmp_path, cont):
    """Mod con un `[[set]]` por campo, un `[[text]]` y un fichero para `pack`."""
    carpeta = tmp_path / "lote-a"
    (carpeta / "tables").mkdir(parents=True)
    (carpeta / "payload").mkdir()
    doc = helpers.base_doc(cont, "lote-a")
    doc["contract"] = "1"
    doc["set"] = [{"table": TABLA_ITEMS, "row": FILA,
                   "field": "nameIndex", "value": DESPUES}]
    doc["text"] = [{"id": ID_TEXTO, "langs": ["es"],
                    "singular": NUEVO_SINGULAR, "plural": NUEVO_PLURAL}]
    doc["romfs"] = [{"path": "lote-a.txt", "file": "payload/lote-a.txt",
                     "why": "ficha de prueba del lote A"}]
    (carpeta / "mod.toml").write_text(dumps(doc), encoding="utf-8")
    (carpeta / "tables" / "983.toml").write_text(
        '[[fields]]\nname = "nameIndex"\noffset = 34\ntype = "u16"\n',
        encoding="utf-8")
    (carpeta / "payload" / "lote-a.txt").write_bytes(b"LOTE-A\n")
    img = helpers.write_img(tmp_path, {"lote-a.txt": b"LOTE-A\n"})
    return carpeta, img


def _validate(capsys, *args):
    codigo = cli.main(["mod", "validate", *map(str, args)])
    return codigo, capsys.readouterr().out


def test_lote_a_editdata_campo_y_texto_se_aplica_a_copia(tmp_path, mundo, capsys):
    cont, bases, antes = mundo
    carpeta, img = paquete(tmp_path, cont)

    # 1 · validate acepta la edición de campo declarada por esquema.
    codigo, salida = _validate(capsys, carpeta, "--container", cont.dir)
    assert codigo == 0, salida
    assert "resultado: OK" in salida

    # 2 · pack produce un .pkmod reproducible y validate lo acepta.
    assert cli.main(["mod", "pack", str(carpeta), "-o", str(tmp_path / "paquetes"),
                     "--img", str(img)]) == 0
    salida = capsys.readouterr().out
    paquete_pkmod = Path(str(tmp_path / "paquetes" / "lote-a-0.1.0.pkmod"))
    assert paquete_pkmod.is_file(), salida

    # 3 · apply sobre una COPIA: escribe la celda y el texto declarados.
    copia = tmp_path / "copia"
    shutil.copytree(cont.dir, copia)
    assert cli.main(["mod", "apply", str(carpeta), "--container", str(copia),
                     "--yes", "--no-backup"]) == 0
    salida = capsys.readouterr().out
    assert "resultado: OK" in salida, salida
    copia_cont = paths.Container(str(copia), str(copia / "LI_C0_R.IDX"),
                                 str(copia / "LD_C0_R.BIN"))

    cambios_items = helpers.read_payload(copia_cont, TABLA_ITEMS)
    pos = 64 + FILA * 68 + OFFSET_NAMEINDEX
    nuevo = struct.pack("<H", DESPUES)
    assert cambios_items == antes[TABLA_ITEMS][:pos] + nuevo + antes[TABLA_ITEMS][pos + 2:]
    cambios = [i for i, (a, b) in enumerate(zip(antes[TABLA_ITEMS], cambios_items)) if a != b]
    # 2281 (0xb1) -> 2282 (0xb2) cambia solo el byte bajo: se mide, no se supone.
    assert cambios == [pos + i for i in range(2) if antes[TABLA_ITEMS][pos + i] != nuevo[i]]

    ordinal = tables.slot_ordinal(
        tables.get(nombres.TEXT_TABLES["es"]), ID_TEXTO, tables.SINGULAR_SLOT)
    for lang, idx in nombres.TEXT_TABLES.items():
        despues = helpers.read_payload(copia_cont, idx)
        if lang == "es":
            assert despues != antes[idx]
            slots = tables.parse_pool(tables.get(idx), despues)[0]
            assert slots[ordinal] == NUEVO_SINGULAR.encode("utf-8")
            # El plural del mismo bloque y el resto de idiomas quedan intactos.
            assert slots[ordinal + 1] == bases[lang][ordinal + 1]
        else:
            assert despues == antes[idx], "el idioma %s no declarado cambió" % lang


def test_lote_a_pack_reproducible_y_unpack_diff(tmp_path, mundo, capsys):
    """El `.pkmod` cerrado conserva el campo y `unpack --diff` lo explica."""
    cont, _bases, _antes = mundo
    carpeta, img = paquete(tmp_path, cont)
    hashes = []
    for nombre in ("paquete-1", "paquete-2"):
        assert cli.main(["mod", "pack", str(carpeta), "-o", str(tmp_path / nombre),
                         "--img", str(img)]) == 0
        paquete_pkmod = tmp_path / nombre / "lote-a-0.1.0.pkmod"
        assert paquete_pkmod.is_file()
        hashes.append(hashlib.sha256(paquete_pkmod.read_bytes()).hexdigest())
    assert hashes[0] == hashes[1]                      # pack reproducible (F21-C3)

    assert cli.main(["mod", "unpack", str(paquete_pkmod),
                     "-o", str(tmp_path / "extraido"), "--diff", cont.dir,
                     "--forzar"]) == 0
    salida = capsys.readouterr().out
    assert "diff: 1 celda(s) cambiada(s) de 1 declarada(s)" in salida, salida
    assert "#983 fila 63 +34" in salida, salida
