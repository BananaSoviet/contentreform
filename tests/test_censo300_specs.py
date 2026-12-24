# -*- coding: utf-8 -*-
"""Specs del censo 3.0.0 en `registry`: 2.684 textpool + 2.450 records64.

Cubre (t_75439fa6 y t_a7defe12):
- las cifras y la geometria declarada de las 5.134 specs generadas, que van
  sin campos y con `confidence="inference"` (destino [NP]);
- el idioma de los textpool del censo: declarado en los 283 bloques alineados
  de 9 con evidencia de guion (2.547 tablas) y None en los 15 bloques sin
  evidencia + los 2 sueltos (137 tablas);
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
#: Primer textpool del censo sin idioma declarado (bloque sin evidencia).
TP_SIN_IDIOMA = next(i for i, _ in censo300.TEXTPOOL
                     if censo300.idioma(i) is None)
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
            assert s.language is None or s.language in tables.NAMES_LANGS
        else:
            assert s.kind == "records"
            assert 1 <= s.stride <= 256 and 1 <= s.count <= 20000
            assert s.version in (0, 1, 2, 3)
    # las 659 ambiguas (count en {1,2,4}) quedan con la forma medida: la cola
    # solo se declara si los 4 B finales son cero -> nunca stride+1 > 256
    assert censo300.generado() == {"textpool": 2684, "records64": 2450,
                                   "records64_tail": 1059,
                                   "bloques_idioma": 283}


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
    assert tables.table_name(TP_ID) == "#%d textos %s" % (
        TP_ID, censo300.idioma(TP_ID))
    assert "idioma sin declarar" in tables.table_name(TP_SIN_IDIOMA)


# --------------------------------------------------------------------------
# Idioma de los textpool: bloque alineado de 9 (t_a7defe12)
# --------------------------------------------------------------------------

#: Bloques de 9 sin evidencia de guion (15): 8 con texto identico en las 9
#: posiciones, 5 solo ASCII sin marcas de idioma y 2 de texto minimo.
BLOQUES_SIN_IDIOMA = (
    2358, 2475, 2484, 3591, 4131, 4176, 4374, 4752, 4761, 4833, 4932, 4959,
    5094, 5184, 5202,
)
SUELTOS_SIN_IDIOMA = (1625, 1722)


def test_censo300_idioma_de_los_bloques_de_9(base_300):
    assert censo300.IDIOMAS == tables.NAMES_LANGS
    assert len(censo300.BLOQUES_IDIOMA) == 283
    assert all(inicio % 9 == 0 for inicio in censo300.BLOQUES_IDIOMA)
    # Bloque 2070-#2078 y 2079-#2087: mismos codigos en las 9 posiciones.
    for inicio in (2070, 2079, 5463):
        assert inicio in censo300.BLOQUES_IDIOMA
        for k, lang in enumerate(tables.NAMES_LANGS):
            spec = tables.get(inicio + k)
            assert (spec.kind, spec.language, spec.confidence) == (
                "textpool", lang, "inference")
            assert spec.note == registry._NOTA_TEXTPOOL_IDIOMA
    # Las 9 descripciones declaradas conservan su idioma.
    for k, lang in enumerate(tables.NAMES_LANGS):
        assert tables.get(4905 + k).language == lang
    # Cifras: 283 bloques x 9 = 2.547 con idioma; 15 x 9 + 2 = 137 sin el.
    tp = [s for s in tables.known()
          if s.source.startswith(tables.CENSO300_SOURCE) and s.kind == "textpool"]
    assert len(tp) == 2684
    con_idioma = [s for s in tp if s.language]
    sin_idioma = [s for s in tp if s.language is None]
    assert len(con_idioma) == 2547 and len(sin_idioma) == 137
    assert {s.index for s in sin_idioma} == {
        inicio + k for inicio in BLOQUES_SIN_IDIOMA for k in range(9)
    } | set(SUELTOS_SIN_IDIOMA)
    assert all(s.note == registry._NOTA_TEXTPOOL for s in sin_idioma)
    # Un rechazado concreto: bloque identico en las 9 posiciones.
    assert tables.get(2358).language is None
    assert censo300.idioma(2358) is None and censo300.idioma(2070) == "jp"
    assert tables.table_name(2075) == "#2075 textos es"


def test_censo300_bloques_demostrados_en_registry(base_300):
    """Los 13 bloques con contenido/referente demostrado de §4.6 del censo."""
    ver = registry.BLOQUES_TEXTPOOL
    assert len(ver) == 13
    assert set(ver) <= set(censo300.BLOQUES_IDIOMA)
    for inicio, (que, ref, ev) in ver.items():
        assert que and ev
        spec = tables.get(inicio)
        assert spec is not None and spec.kind == "textpool"
        assert spec.language == "jp"
        if ref is not None:
            ref_spec = tables.get(int(ref[1:]))
            assert ref_spec is not None
            if ref == "#1706":
                # catalogo de grupos de idioma: 4 filas x 20 B; cada fila
                # (1..3) lista los 9 ids de tabla de un bloque (no mismo count).
                assert ref_spec.kind == "records" and ref_spec.count == 4
                assert ref_spec.stride == 20
            else:
                # el referente es una tabla con el mismo `count` que el bloque
                assert ref_spec.count == spec.count
    assert {r[1] for r in ver.values() if r[1]} == {"#70", "#1654", "#1187",
                                                    "#1706"}


def test_censo300_guion_paralelo_de_los_bloques(base_300):
    """Serie de guion de 16 B/fila: 187 tablas #1378-#1573 y 48 bloques.

    Estructura, no dump: campo +4 = tabla - 1378, count igual al del bloque,
    J del emparejamiento en 0,85..1,00 y un solo maximo por bloque.
    """
    gp = registry.GUION_PARALELO_TEXTPOOL
    assert len(gp) == 47
    # la serie son las 187 tablas de #1378-#1573 con u16 +4 = tabla - 1378
    # (hay 4 tablas mas de 16 B/fila version 0 en ese rango que no la siguen)
    huecos = {1403, 1423, 1424, 1433, 1455, 1469, 1470, 1570, 1572}
    serie_ids = set(range(1378, 1574)) - huecos
    assert len(serie_ids) == 187
    geo = {r[0]: r for r in censo300.RECORDS64
           if r[2] == 16 and r[3] == 0 and r[0] in serie_ids}
    assert set(geo) == serie_ids
    usados = set()
    for inicio, (tab, j, off) in gp.items():
        assert inicio in registry.CATALOGO_TEXTPOOL
        assert tab in serie_ids
        assert 0.85 <= j <= 1.0 and off == 0
        assert tab not in usados
        usados.add(tab)
        spec = tables.get(inicio)
        assert spec is not None and spec.count == geo[tab][1]
    # los tres empates no se resuelven por ordinal; 3528 no se discrimina
    assert not ({3456, 3519, 4959, 3528} & set(gp))


def test_censo300_catalogo_comunitario_de_los_bloques_con_idioma(base_300):
    """Los 283 bloques con idioma tienen nombre del catalogo comunitario (contenido)."""
    cat = registry.CATALOGO_TEXTPOOL
    assert len(cat) == 283
    assert set(cat) == set(censo300.BLOQUES_IDIOMA)
    etiquetas = list(cat.values())
    assert len(set(etiquetas)) == 283
    assert all(e and e.replace("_", "").isalnum() for e in etiquetas)
    # los 10 bloques con ficha de referente casan con el nombre del catalogo
    esperado = {
        2412: "HabitatChallenge_Hint", 2421: "HabitatChallenge_Title",
        4806: "Habitat_Description", 5211: "Pokemon_Name", 5220: "Move_Name",
        5229: "Move_Description", 5355: "Specialty_Name", 5409: "Specialty_Message",
        5454: "Tips_Text", 5463: "Tips_Title",
    }
    for inicio, nombre in esperado.items():
        assert cat[inicio] == nombre
        assert inicio in registry.BLOQUES_TEXTPOOL
    # fuera de los bloques de 9: descripciones de objeto y Language_Name (rechazado)
    assert registry.CATALOGO_FUERA_DE_BLOQUES == {4905: "Item_Description",
                                                   4932: "Language_Name"}
    assert 4932 not in censo300.BLOQUES_IDIOMA


def test_censo300_target_locale_resuelve_bloque_de_textpool(base_300):
    """El idioma declarado desbloquea `TargetLocale` sobre un bloque del censo."""
    from pokopia.mod import load as loadmod

    def carga(target, locale=None):
        return loadmod.Load(index=0, target=target, from_file="dato.bin",
                            priority_level="Exclusive", priority_score=0,
                            priority_raw="Exclusive", target_locale=locale)

    inicio = 2079
    es = inicio + 5
    assert tables.get(es).language == "es"
    assert loadmod.expansiones_locale(carga(es, "es")) == ((es, "es"),)
    todos = loadmod.expansiones_locale(carga(es))
    assert len(todos) == 9
    assert [cod for _, cod in todos] == list(tables.NAMES_LANGS)
    assert [idx for idx, _ in todos] == list(range(inicio, inicio + 9))
    # La familia es el bloque de 9, no la corrida de 180 tablas con count 1000.
    assert loadmod.expansiones_locale(carga(inicio, "jp")) == ((inicio, "jp"),)
    # Un idioma que no es el de la tabla se rechaza (no se adivina).
    with pytest.raises(loadmod.ModError) as exc:
        loadmod.expansiones_locale(carga(es, "fr"))
    assert exc.value.code == "load.locale.match"
    # Un bloque sin evidencia no hereda el idioma del vecino.
    with pytest.raises(loadmod.ModError) as exc2:
        loadmod.expansiones_locale(carga(5184, "es"))
    assert exc2.value.code == "load.locale"
    # Sin TargetLocale, un bloque sin evidencia sigue siendo su propia familia
    # de 9, sin códigos (no hereda los del bloque vecino de mismo count).
    sin = loadmod.expansiones_locale(carga(5184))
    assert len(sin) == 9 and [i for i, _ in sin] == list(range(5184, 5193))
    assert all(cod == "" for _, cod in sin)
