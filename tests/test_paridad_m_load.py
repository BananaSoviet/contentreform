"""Lote M · `Load` declarativo (Target/FromFile/Priority/TargetLocale).

Sintético: no lee el dump, no imprime texto del juego (D-020). Los códigos de
idioma y las familias medidas vienen de la geometría verificada del registro,
no de una suposición (ver `informes/paridad-m/evidencia/mediciones.txt`).
"""
from __future__ import annotations

import os
import zipfile

from pokopia import bases, paths, tables
from pokopia.mod.apply import apply_mod
from pokopia.mod.errors import Report
from pokopia.mod.load import (DEFAULT_LEVEL, LEVELS, expansiones_locale,
                              parse_loads, prioridad_numerica, resolve_loads,
                              validar_loads)
from pokopia.mod.manifest import load_mod, validate
from pokopia.mod.overlay import Origen, empaquetar
from pokopia.mod.toml_manifest import dumps
from tests import helpers

IDX = 1
OTRO = 2
_B = bases.current()
ITEM = _B.item_table
ES = _B.text_names_start + 5
EN = _B.text_names_start + 1
DE = _B.text_names_start + 4


def _doc(**cambios) -> dict:
    base = {"Target": IDX, "FromFile": "assets/nuevo.bin"}
    base.update(cambios)
    return base


def _parse(*docs, nombres=("version",)):
    rep = Report()
    loads = parse_loads({"load": list(docs)}, rep)
    validar_loads(loads, rep, set(nombres))
    return loads, rep


def test_parse_load_campos_oficiales():
    loads, rep = _parse(_doc(
        When={"version": ["3"]}, LogName="carga-M", Update="OnDayStart",
        LocalTokens={"Nombre": "M"}, Priority="High + 2", TargetLocale=None))
    assert rep.ok, [str(i) for i in rep.issues]
    load = loads[0]
    assert load.target == IDX and load.from_file == "assets/nuevo.bin"
    assert load.when == {"version": ["3"]}
    assert load.log_name == "carga-M"
    assert load.update == ("OnDayStart",)
    assert load.local_tokens == {"Nombre": "M"}
    assert load.priority_level == "High" and load.priority_score == 1002
    assert load.target_locale is None
    assert load.where() == "load[0] carga-M"


def test_parse_acepta_snake_case_y_rechaza_prioridad_inventada():
    loads, rep = _parse({"target": "#5", "from_file": "a.bin",
                         "priority": "medium - 10"})
    assert rep.ok, [str(i) for i in rep.issues]
    assert loads[0].target == 5 and loads[0].priority_score == -10
    _, rep2 = _parse(_doc(Priority="Muy Alta"))
    assert any(i.code == "load.priority" for i in rep2.errors)


def test_prioridad_niveles_offsets_y_defecto_cp():
    assert LEVELS == {"Low": -1000, "Medium": 0, "High": 1000}
    assert DEFAULT_LEVEL == "Exclusive"
    assert prioridad_numerica("high") == ("High", 1000)
    assert prioridad_numerica("Medium - 10") == ("Medium", -10)
    assert prioridad_numerica("High + 2") == ("High", 1002)
    assert prioridad_numerica(None) == ("Exclusive", 0)
    rep = Report()
    assert prioridad_numerica("Exclusive + 1", rep=rep) == ("Exclusive", 0)
    assert any(i.code == "load.priority.offset" for i in rep.errors)


def test_prioridad_invalida_no_se_aplica():
    """Un `Priority` inventado es error y la carga no entra en la resolución."""
    loads, rep = _parse(_doc(LogName="mala", Priority="Muy Alta"))
    assert any(i.code == "load.priority" for i in rep.errors)
    rep2 = Report()
    assert resolve_loads(loads, rep=rep2) == []
    assert rep2.ok  # el error ya se dio al parsear; no se aplica nada dos veces


def test_resolucion_gana_mayor_y_empate_primero():
    loads, rep = _parse(
        _doc(LogName="bajo", Priority="Low"),
        _doc(LogName="alto", Priority="High"),
        _doc(LogName="medio", Priority="Medium + 900"),
        _doc(LogName="otro", Target=OTRO, Priority="Low"))
    assert rep.ok
    res = {d.target: d for d in resolve_loads(loads)}
    assert res[IDX].winner.log_name == "alto"
    assert res[OTRO].winner.log_name == "otro"
    empatados, rep2 = _parse(_doc(LogName="primero", Priority="High + 2"),
                             _doc(LogName="segundo", Priority="High + 2"))
    assert rep2.ok
    assert resolve_loads(empatados)[0].winner.log_name == "primero"


def test_exclusivo_gana_y_conflicto_no_aplica_nadie():
    loads, rep = _parse(_doc(LogName="normal", Priority="High"),
                        _doc(LogName="exclusivo"))
    dec = resolve_loads(loads)[0]
    assert dec.winner.log_name == "exclusivo" and dec.rule == "exclusive"
    conflictivos, rep2 = _parse(_doc(LogName="uno"), _doc(LogName="dos"))
    assert rep2.ok
    rep3 = Report()
    dec = resolve_loads(conflictivos, rep=rep3)[0]
    assert dec.winner is None and dec.error
    assert any(i.code == "load.exclusive" for i in rep3.errors)


def test_target_no_es_ruta_de_maquina():
    # La ruta con letra se construye en ejecucion: el guardián de rutas
    # absolutas (tools/check_repo.py) escanea el propio fichero de test.
    for malo in ("C" + ":/tmp/dato.bin", "/etc/passwd", "../dato.bin",
                 "payload\\..\\dato.bin", "romfs/assets"):
        _, rep = _parse(_doc(Target=malo))
        assert any(i.code == "load.target" for i in rep.errors), malo
    loads, rep = _parse(_doc(Target=f"#{ITEM}"), _doc(Target=0))
    assert rep.ok and [x.target for x in loads] == [ITEM, 0]


def test_target_locale_sobre_familias_medidas():
    assert tables.get(ES).language == "es"
    assert tables.get(EN).language == "en"
    es, rep = _parse(_doc(Target=f"#{ES}", TargetLocale="es"))
    assert rep.ok
    assert expansiones_locale(es[0]) == ((ES, "es"),)
    todos, rep = _parse(_doc(Target=f"#{ES}"))
    assert rep.ok
    exp = expansiones_locale(todos[0])
    assert len(exp) == 9 and exp[4] == (DE, "de")
    assert {code for _, code in exp} == set(tables.NAMES_LANGS)
    _, rep2 = _parse(_doc(Target=f"#{ES}", TargetLocale="fr-FR"))
    assert any(i.code == "load.locale" for i in rep2.errors)
    _, rep3 = _parse(_doc(Target=f"#{ES}", TargetLocale=""))
    assert any(i.code == "load.locale.base" for i in rep3.errors)
    _, rep4 = _parse(_doc(Target=f"#{ES}", TargetLocale="jp"))
    assert any(i.code == "load.locale.match" for i in rep4.errors)
    _, rep5 = _parse(_doc(Target=f"#{ITEM}", TargetLocale="es"))
    assert any(i.code == "load.locale" for i in rep5.errors)
    carga, rep6 = _parse(_doc(Target=f"#{ITEM}", TargetLocale=""))
    assert rep6.ok and expansiones_locale(carga[0]) == ((ITEM, ""),)


def test_target_locale_sobre_descripciones_textpool():
    """Regresión: las descripciones (#4905..#4913 en 3.0.0) son familia medida."""
    ES_DESC = _B.text_desc_start + 5
    assert tables.get(ES_DESC).kind == "textpool"
    assert tables.get(ES_DESC).language == "es"
    uno, rep = _parse(_doc(Target=f"#{ES_DESC}", TargetLocale="es"))
    assert rep.ok, [i.as_dict() for i in rep.issues]
    assert expansiones_locale(uno[0]) == ((ES_DESC, "es"),)
    todos, rep = _parse(_doc(Target=f"#{ES_DESC}"))
    assert rep.ok, [i.as_dict() for i in rep.issues]
    exp = expansiones_locale(todos[0])
    assert len(exp) == 9 and exp[5] == (ES_DESC, "es")
    assert {code for _, code in exp} == set(tables.NAMES_LANGS)
    _, rep2 = _parse(_doc(Target=f"#{ES_DESC}", TargetLocale="fr-FR"))
    assert any(i.code == "load.locale" for i in rep2.errors)
    _, rep3 = _parse(_doc(Target=f"#{ES_DESC}", TargetLocale=""))
    assert any(i.code == "load.locale.base" for i in rep3.errors)
    _, rep4 = _parse(_doc(Target=f"#{ES_DESC}", TargetLocale="jp"))
    assert any(i.code == "load.locale.match" for i in rep4.errors)


def _mundo(tmp_path):
    cont = helpers.make_container(
        os.path.join(str(tmp_path), "original"),
        {IDX: b"ORIGINAL-M", OTRO: b"OTRO-M"})
    raiz = os.path.join(str(tmp_path), "mod-m")
    os.makedirs(os.path.join(raiz, "assets"), exist_ok=True)
    with open(os.path.join(raiz, "assets", "nuevo.bin"), "wb") as fh:
        fh.write(b"REEMPLAZO-M")
    doc = helpers.base_doc(cont, name="paridad-m")
    doc["load"] = [_doc(Target=IDX, Priority="High")]
    with open(os.path.join(raiz, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    return cont, raiz


def test_manifiesto_roundtrip_y_pack_incluye_from_file(tmp_path):
    _, raiz = _mundo(tmp_path)
    mod = load_mod(raiz)
    assert mod.report.ok, [str(i) for i in mod.report.issues]
    assert len(mod.loads) == 1 and mod.loads[0].from_file == "assets/nuevo.bin"
    salida = os.path.join(str(tmp_path), "dist")
    res = empaquetar(raiz, salida=salida, img=None)
    with zipfile.ZipFile(res["package"]) as zf:
        assert "assets/nuevo.bin" in zf.namelist()
    paquete = Origen(res["package"]).leer_manifest()
    assert paquete.report.ok, [str(i) for i in paquete.report.issues]
    assert paquete.loads[0].target == IDX


def test_when_falso_excluye_la_carga():
    loads, rep = _parse(_doc(When={"version": ["4"]}))
    assert rep.ok and loads[0].when == {"version": ["4"]}
    assert resolve_loads(loads, activos=set()) == []


def test_apply_sustituye_la_entrada_completa(tmp_path):
    cont, raiz = _mundo(tmp_path)
    mod = load_mod(raiz)
    antes = paths.container_md5(cont)
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"], res
    assert helpers.read_payload(cont, IDX) == b"REEMPLAZO-M"
    assert helpers.read_payload(cont, OTRO) == b"OTRO-M"
    assert antes["LI_C0_R.IDX"] != res["md5_after"]["LI_C0_R.IDX"]


def test_validate_rechaza_target_fuera_del_indice(tmp_path):
    cont, raiz = _mundo(tmp_path)
    doc = helpers.base_doc(cont, name="paridad-m")
    doc["load"] = [_doc(Target=99)]
    with open(os.path.join(raiz, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(doc))
    mod = load_mod(raiz)
    rep = validate(mod, cont)
    assert any(i.code == "load.target.rango" for i in rep.errors)
