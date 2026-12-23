# -*- coding: utf-8 -*-
"""Specs del censo 3.0.0 en `registry`: 2.684 textpool + 2.450 records64.

Cubre (t_75439fa6):
- las cifras y la geometria declarada de las 5.134 specs generadas, que van
  sin campos y con `confidence="inference"` (idioma y destino [NP]);
- lectura por id de un textpool del censo (check_header, parse_textpool,
  slot_ordinal, block_sha256, textpool.validar);
- `read_row` de un records64 con cola y sin cola, y rechazo de version;
- que los mecanismos de texto lo ven: un `[[text]]` sobre un textpool del
  censo valida y aplica sobre un contenedor sintetico sin declarar geometria
  temporal.

Nada de dump: los payloads son sinteticos con marcadores inventados.
"""
from __future__ import annotations

import contextlib
import hashlib
import shutil
import struct

import pytest

from pokopia import bases, cli, paths, tables
from pokopia.mod.toml_manifest import dumps
from pokopia.tables import censo300, registry, textpool
from tests import helpers

#: textpool del censo mas pequeno (5 filas) y un records64 con/sin cola.
TP_ID, TP_COUNT = min(censo300.TEXTPOOL, key=lambda ic: ic[1])
REC_COLA = next(tuple(r) for r in censo300.RECORDS64 if r[4] == 4 and r[1] >= 3)
REC_SIN = next(tuple(r) for r in censo300.RECORDS64 if r[4] == 0 and r[1] >= 3)


@pytest.fixture()
def base_300():
    previa = bases.active_name()
    tables.activate("3.0.0")
    yield
    tables.activate(previa)


def _textpool_payload(cadenas: list[bytes]) -> bytes:
    """Payload con el esquema textpool: 64 B, filas de 8 B, pool contiguo."""
    count = len(cadenas)
    buf = bytearray(64 + 8 * count)
    struct.pack_into("<II", buf, 0, count, 2)
    pool = bytearray()
    for r, s in enumerate(cadenas):
        struct.pack_into("<II", buf, 64 + 8 * r,
                         8 * (count - r) + len(pool), 1 if s else 0)
        pool += s + b"\x00"
    return bytes(buf) + bytes(pool)


def _records_payload(count: int, stride: int, version: int, tail: int) -> bytes:
    buf = bytearray(64 + count * stride + tail)
    struct.pack_into("<II", buf, 0, count, version)
    for k in range(count):
        struct.pack_into("<I", buf, 64 + k * stride, 0xA000 + k)
    return bytes(buf)


# --------------------------------------------------------------------------
# Cifras y geometria declarada
# --------------------------------------------------------------------------

def test_censo300_suma_cuadra_con_el_audit(base_300):
    specs = tables.known()
    censo = [s for s in specs if s.source.startswith(tables.CENSO300_SOURCE)]
    assert len(censo) == 5134
    kinds = {}
    for s in censo:
        kinds[s.kind] = kinds.get(s.kind, 0) + 1
    assert kinds == {"textpool": 2684, "records": 2450}
    # 2.684 + las 9 descripciones #4905-#4913 ya declaradas = 2.693 textpool
    # 2.450 + las 4 ya declaradas (#23,#537,#69,#1227) = 2.454 records64 (§6.3);
    # el numero exacto de escritas a mano depende de otras tarjetas sin
    # commitear (aqui 30 o 32), asi que se comprueba la suma, no el total.
    todas = tables.known("3.0.0")
    previas = [s for s in todas if not s.source.startswith(tables.CENSO300_SOURCE)]
    assert len(todas) == 5134 + len(previas) and len(previas) >= 30
    assert sum(1 for s in todas if s.kind == "textpool") == 2693
    assert sum(1 for s in todas if s.kind == "records") == 2450 + sum(
        1 for s in previas if s.kind == "records")
    assert sum(1 for s in previas if s.kind == "records") >= 4
    assert sum(1 for s in todas if s.kind == "text") == 9
    assert not [s for s in tables.known("2.0.1a")
                if s.source.startswith(tables.CENSO300_SOURCE)]


def test_censo300_geometria_y_sin_campos(base_300):
    for s in tables.known():
        if not s.source.startswith(tables.CENSO300_SOURCE):
            continue
        assert s.fields == (), "#%d: campos inventados" % s.index
        assert s.confidence == "inference", "#%d: confianza falsa" % s.index
        assert s.header == 64
        if s.kind == "textpool":
            assert s.stride == 8 and s.version == 2
            assert s.pool_start == 64 + 8 * s.count
            assert s.language is None
        else:
            assert s.kind == "records"
            assert 1 <= s.stride <= 256 and 1 <= s.count <= 20000
            assert s.version in (0, 1, 2, 3)
    # las 659 ambiguas (count en {1,2,4}) quedan con la forma medida: la cola
    # solo se declara si los 4 B finales son cero -> nunca stride+1 > 256
    assert censo300.generado() == {"textpool": 2684, "records64": 2450,
                                   "records64_tail": 1059}


def test_censo300_no_pisa_las_specs_escritas_a_mano(base_300):
    escritas = {s.index: s for s in tables.known()
                if not s.source.startswith(tables.CENSO300_SOURCE)}
    assert len(escritas) >= 30
    censo = {s.index for s in tables.known()
             if s.source.startswith(tables.CENSO300_SOURCE)}
    assert not (censo & set(escritas))
    assert len(censo) == 5134 and len(censo) + len(escritas) == len(tables.known())
    # un id del censo se sirve tal cual y el de items sigue siendo el suyo
    assert tables.get(TP_ID).kind == "textpool"
    assert tables.get(bases.by_name("3.0.0").item_table).confidence == "inference"
    for index in (TP_ID, REC_COLA[0], REC_SIN[0]):
        assert tables.get(index) in tables.known()


# --------------------------------------------------------------------------
# Lectura por id: textpool del censo
# --------------------------------------------------------------------------

def test_censo300_textpool_lectura_por_id(base_300):
    spec = tables.get(TP_ID)
    assert (spec.kind, spec.count, spec.stride, spec.version) == (
        "textpool", TP_COUNT, 8, 2)
    cadenas = [b"MARCA-A", b"", b"MARCA-C", b"MARCA-D", b"MARCA-E"]
    assert len(cadenas) == TP_COUNT
    blob = _textpool_payload(cadenas)
    assert len(blob) == 64 + 8 * TP_COUNT + sum(len(s) + 1 for s in cadenas)

    assert tables.check_header(spec, blob) == (TP_COUNT, 2)
    slots, terminado = tables.parse_textpool(spec, blob)
    assert terminado and slots == cadenas
    assert tables.slot_ordinal(spec, 2) == 2
    with pytest.raises(tables.TableError):
        tables.slot_ordinal(spec, 2, slot=1)
    with pytest.raises(tables.TableError):
        tables.slot_ordinal(spec, TP_COUNT)
    assert tables.block_slots(spec, slots, 2) == [b"MARCA-C"]
    assert tables.block_sha256(spec, slots, 2) == hashlib.sha256(b"MARCA-C").hexdigest()
    assert textpool.validar(textpool.PoolTable(index=TP_ID, count=TP_COUNT), blob) == []
    # read_row del area de registros: 8 B por fila
    assert tables.read_row(spec, blob, 0) == blob[64:72]
    assert spec.row_offset(TP_COUNT - 1) == 64 + 8 * (TP_COUNT - 1)


def test_censo300_textpool_count_del_header_es_el_declarado(base_300):
    spec = tables.get(TP_ID)
    corto = _textpool_payload([b"MARCA-A", b"", b"MARCA-C", b"MARCA-D"])
    with pytest.raises(tables.TableError) as exc:
        tables.check_header(spec, corto)
    assert "count del header 4 != 5" in str(exc.value)


# --------------------------------------------------------------------------
# records64: read_row, cola y version
# --------------------------------------------------------------------------

@pytest.mark.parametrize("rec", [REC_COLA, REC_SIN])
def test_censo300_records64_read_row(base_300, rec):
    index, count, stride, version, tail = rec
    spec = tables.get(index)
    assert (spec.kind, spec.count, spec.stride, spec.version) == (
        "records", count, stride, version)
    blob = _records_payload(count, stride, version, tail)
    assert len(blob) == 64 + count * stride + tail
    assert tables.check_header(spec, blob) == (count, version)
    for fila in (0, count - 1):
        assert spec.row_offset(fila) == 64 + fila * stride
        assert tables.read_row(spec, blob, fila)[:4] == struct.pack("<I", 0xA000 + fila)
    if tail:
        assert blob[64 + count * stride:] == b"\x00" * 4
        assert spec.note.endswith("+ 4 B de cola a cero; sin campos nombrados")


def test_censo300_records64_rechaza_version(base_300):
    index, count, stride, version, tail = REC_SIN
    spec = tables.get(index)
    otro = bytearray(_records_payload(count, stride, version, tail))
    struct.pack_into("<I", otro, 4, 1 if version != 1 else 2)
    with pytest.raises(tables.TableError) as exc:
        tables.check_header(spec, bytes(otro))
    assert "version del header" in str(exc.value)


# --------------------------------------------------------------------------
# Los mecanismos lo ven: [[text]] sobre un textpool del censo, sin temp_spec
# --------------------------------------------------------------------------

def test_censo300_edit_text_valida_y_aplica(tmp_path, base_300, capsys):
    spec = tables.get(TP_ID)
    cadenas = [b"MARCA-A", b"", b"MARCA-C", b"MARCA-D", b"MARCA-E"]
    payload = _textpool_payload(cadenas)
    cont = helpers.make_container(str(tmp_path / "base"), {TP_ID: payload})
    doc = helpers.base_doc(cont, "censo-300-text")
    doc["text"] = [{
        "table": TP_ID, "id": 2, "slot": 0,
        "expect_sha256": tables.block_sha256(spec, cadenas, 2),
        "value": "MARCA-C-NUEVA",
        "why": "edicion de texto sobre un textpool del censo 3.0.0",
    }]
    carpeta = tmp_path / "mod-censo"
    carpeta.mkdir()
    (carpeta / "mod.toml").write_text(dumps(doc), encoding="utf-8")

    codigo = cli.main(["mod", "validate", str(carpeta), "--container", cont.dir])
    salida = capsys.readouterr().out
    assert codigo == 0, salida
    assert "resultado: OK" in salida
    assert "sin geometria" not in salida

    copia = tmp_path / "copia"
    shutil.copytree(cont.dir, copia)
    codigo = cli.main(["mod", "apply", str(carpeta), "--container", str(copia),
                       "--yes", "--no-backup"])
    salida = capsys.readouterr().out
    assert codigo == 0, salida
    assert "resultado: OK" in salida

    copia_cont = paths.Container(str(copia), str(copia / paths.IDX_NAME),
                                 str(copia / paths.BIN_NAME))
    nuevo = helpers.read_payload(copia_cont, TP_ID)
    finales, terminado = tables.parse_textpool(spec, nuevo)
    assert terminado and finales[2] == b"MARCA-C-NUEVA"
    assert [s for i, s in enumerate(finales) if i != 2] == \
        [s for i, s in enumerate(cadenas) if i != 2]
    assert textpool.validar(textpool.PoolTable(index=TP_ID, count=TP_COUNT),
                            nuevo) == []
    # la senal `b` de la fila editada pasa a 1 (medido en el dump) y el resto no
    flags = [struct.unpack_from("<I", nuevo, 64 + 8 * r + 4)[0] for r in range(TP_COUNT)]
    assert flags == [1, 0, 1, 1, 1]


def test_censo300_el_registro_la_declara_en_known(base_300):
    """Lo que consultan `doctor`/`validate`/`when`/`config_i18n`: el mapa."""
    assert tables.TABLES.get(TP_ID) is tables.get(TP_ID)
    assert registry.get(REC_COLA[0]).kind == "records"
    assert "idioma sin declarar" in tables.table_name(TP_ID)
