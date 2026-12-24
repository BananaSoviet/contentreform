"""Lote I · tokens avanzados de Content Patcher 2.9.0 sobre el motor `when`.

Fuentes (guia oficial local, sin inventar):
* `CP-fuentes/tokens.md`: 14 categorias (118-1354), argumentos globales
  (1515-1642), randomization (1644-1813), query expressions (1815-1943) y
  aliases (1986-2015).
* `CP-fuentes/author-guide.md:456-492`: `Update` y sus tres velocidades.

Los tokens de contexto NO inventan datos del juego: el pack declara sus valores
y la fuente de cada uno (`why`). Los tokens derivados solo calculan sobre esos
valores declarados o sobre celdas measures del contenedor.
"""

from __future__ import annotations

import os

import pytest

from pokopia import paths
from pokopia.mod import apply_mod
from pokopia.mod import when as w
from pokopia.mod.manifest import ContainerView, parse_mod
from pokopia.mod.toml_manifest import dumps, loads

from tests import helpers

TABLE = 983
CATEGORIAS = ("date", "player", "relationships", "world", "number", "string",
              "metadata", "field", "specialized", "config", "dynamic", "local",
              "mod", "random")


@pytest.fixture()
def contenedor(tmp_path):
    with helpers.records_spec(index=TABLE, count=helpers.REC_COUNT,
                              stride=helpers.REC_STRIDE, version=3):
        payload = helpers.records_payload(
            {1: b"\x2a\x00" + b"\x00" * 66}, version=3)
        yield helpers.make_container(
            str(tmp_path / "copia"), {TABLE: payload}, entries=TABLE + 1)


def _doc(contenedor, nombre="paridad-i", **extra):
    doc = helpers.base_doc(contenedor, nombre)
    doc.update(extra)
    return doc


def _cell(name="version", offset=4, typ="u32"):
    return {"name": name, "table": TABLE, "row": 0, "offset": offset,
            "type": typ, "why": "campo medido de #983 +4"}


def _edit(when, row=1, *, update=None):
    out = {"table": TABLE, "row": row, "offset": 0, "type": "u16",
           "expect": "42", "value": "43", "why": "edicion de prueba",
           "when": when}
    if update is not None:
        out["update"] = update
    return out


def _ctx(name, category, values, why="CP-fuentes/tokens.md; fuente publica"):
    return {"name": name, "category": category, "values": values, "why": why}


def _view(contenedor):
    return ContainerView(contenedor)


def _guardar(tmp_path, doc, name="mod.json"):
    root = str(tmp_path / "mods" / doc["name"])
    os.makedirs(root, exist_ok=True)
    helpers.write_mod(root, doc, name)
    return root


def test_14_categorias_cp_se_declaran_con_cita(contenedor):
    """Cada categoria oficial existe, se conserva y exige una fuente escrita."""
    doc = _doc(contenedor, token_context=[
        _ctx("cat_%d" % i, cat, ["x"]) for i, cat in enumerate(CATEGORIAS)])
    mod = parse_mod(doc, "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert tuple(w.CATEGORIES) == CATEGORIAS
    assert [t.category for t in mod.token_context] == list(CATEGORIAS)
    assert all(t.why for t in mod.token_context)


def test_categoria_desconocida_se_rechaza(contenedor):
    doc = _doc(contenedor, token_context=[
        _ctx("raro", "inventada", ["x"])])
    mod = parse_mod(doc, "mod.json")
    assert not mod.report.ok
    assert any(i.code == "schema.category" for i in mod.report.issues), \
        [i.as_dict() for i in mod.report.issues]


def test_token_de_contexto_en_when_y_en_placeholder(contenedor):
    doc = _doc(contenedor,
               token_context=[_ctx("season", "date", ["spring"],
                                   "tokens.md:172-180")],
               tokens=[_cell()],
               edits=[_edit({"Season": ["spring", "summer"]})])
    mod = parse_mod(doc, "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    res = w.evaluate(mod, _view(contenedor))
    assert res.active and not res.skipped
    assert res.checks[0]["token"] == "season"   # clave canónica CP
    assert res.checks[0]["field"] == "context/date"
    assert res.checks[0]["value"] == "spring"
    assert w.expand("assets/{{season}}_house.png", mod,
                    _view(contenedor)) == "assets/spring_house.png"


def test_tokens_derivados_de_numero_cadena_metadatos_y_especializados(contenedor):
    ctx = [
        _ctx("season", "date", ["spring"]),
        _ctx("who", "relationships", ["Abigail", "Leah"]),
        _ctx("n", "number", ["7"]),
    ]
    mod = parse_mod(_doc(contenedor, token_context=ctx), "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    view = _view(contenedor)
    r = lambda expr: w.resolve(expr, mod, view)

    assert r("Count: {{who}}") == ["2"]                       # tokens.md:798-806
    assert r("Range: 2, 10 |step=2") == ["2", "4", "6", "8", "10"]
    assert r("Round: 2.5555, 2") == ["2.56"]
    assert r("Lowercase: SPRING") == ["spring"]
    assert r("Uppercase: hola") == ["HOLA"]
    assert r("Merge: a, b") == ["a, b"]
    assert r("Render: {{season}} {{n}}") == ["spring 7"]
    assert r("HasValue: {{season}}") == ["true"]
    assert r("HasValue: {{missing}}") == ["false"]
    assert r("PathPart: assets/x/Abigail.png, FileName") == ["Abigail.png"]
    assert r("FormatAssetName: Data/\\\\///Achievements/") == ["Data/Achievements"]
    assert r("ModId") == ["paridad-i"]
    assert r("Language |contains=es") == ["false"]
    abs_path = r("AbsoluteFilePath: assets/x.png")[0]
    assert os.path.isabs(abs_path) and abs_path.startswith(mod.path)


def test_argumentos_globales_contains_valueat_y_input_separator(contenedor):
    mod = parse_mod(_doc(contenedor, token_context=[
        _ctx("who", "relationships", ["Abigail", "Leah"]),
        _ctx("echo", "string", ["a@@b"]),
    ]), "mod.json")
    assert mod.report.ok
    view = _view(contenedor)
    assert w.resolve("who |contains=Abigail", mod, view) == ["true"]
    assert w.resolve("who |contains=Maru", mod, view) == ["false"]
    assert w.resolve("who |valueAt=1", mod, view) == ["Leah"]
    assert w.resolve("who |valueAt=9", mod, view) == []
    assert w.resolve("echo |inputSeparator=@@", mod, view) == ["a", "b"]


def test_query_operadores_aritmeticos_logicos_in_y_like(contenedor):
    mod = parse_mod(_doc(contenedor, token_context=[
        _ctx("days", "date", ["30"]),
        _ctx("spouse", "relationships", ["Abigail"]),
    ]), "mod.json")
    assert mod.report.ok
    view = _view(contenedor)
    q = lambda expr: w.query(expr, mod, view)
    assert q("{{days}} / 28 >= 1") is True
    assert q("({{days}} > 10 AND {{days}} < 40) OR {{days}} = 99") is True
    assert q("NOT {{days}} > 40") is True
    assert q("'{{spouse}}' IN ('Abigail', 'Leah')") is True
    assert q("'{{spouse}}' NOT IN ('Leah', 'Maru')") is True
    assert q("'{{spouse}}' LIKE 'Abi*'") is True
    assert q("'{{spouse}}' LIKE '*gail'") is True
    assert q("'{{spouse}}' = 'abigail'") is True       # insensible a mayusculas
    assert q("{{days}} = 30") is True
    assert q("{{days}} <> 30") is False
    assert q("{{days}} <> 28") is True
    assert q("{{days}} != 30") is False
    assert q("7 % 4 = 3") is True


def test_random_determinista_por_semilla_y_pinned_keys(contenedor):
    ctx = [_ctx("game_seed", "world", ["semilla-fija"])]
    mod = parse_mod(_doc(contenedor, token_context=ctx), "mod.json")
    assert mod.report.ok
    view = _view(contenedor)
    state = {"seed": "semilla-fija", "day": "7"}
    r = lambda expr: w.resolve(expr, mod, view, state=state)
    a = r("Random: hood, jacket, raincoat |key=outfit")
    assert a == r("Random: hood, jacket, raincoat |key=outfit")
    b = r("Random: jacket, raincoat, hood |key=outfit")
    assert a != b                      # mismo numero, lista desplazada (tokens.md:1798-1811)
    c = r("Random: hood, jacket, raincoat |key=otro")
    assert a != c or len(a) == 1
    assert a[0] in ("hood", "jacket", "raincoat")
    # sin semilla declarada, Random no inventa una: error explicito.
    mod2 = parse_mod(_doc(contenedor), "mod.json")
    with pytest.raises(Exception):
        w.resolve("Random: a, b", mod2, view, state={})


def test_aliases_y_colision_con_token_global(contenedor):
    doc = _doc(contenedor,
               token_context=[_ctx("season", "date", ["spring"])],
               alias_token_names={"estacion": "season"},
               tokens=[_cell()],
               edits=[_edit({"estacion": ["spring"]})])
    mod = parse_mod(doc, "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert mod.aliases["estacion"] == "season"
    assert w.evaluate(mod, _view(contenedor)).active

    malo = parse_mod(_doc(contenedor,
                          alias_token_names={"Season": "season"}), "mod.json")
    assert not malo.report.ok
    assert any(i.code == "when.alias" for i in malo.report.issues), \
        [i.as_dict() for i in malo.report.issues]


def test_update_rate_reevalua_solo_lo_que_toca(contenedor):
    when = {"time": ["600"]}
    mod = parse_mod(_doc(
        contenedor,
        token_context=[_ctx("time", "date", ["600"], "hora declarada")],
        edits=[_edit(when, row=1, update="OnTimeChange"),
               _edit(when, row=2, update="OnDayStart")]), "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    view = _view(contenedor)
    cache = {}
    s1 = {"day": "1", "location": "Farm", "time": "600"}
    s2 = {"day": "1", "location": "Farm", "time": "1200"}
    first = w.evaluate(mod, view, state=s1, cache=cache)
    assert len(first.active_edits) == 2
    second = w.evaluate(mod, view, state=s2, cache=cache)
    assert cache["edits[0] #983 fila 1 +0 u16"]["evaluations"] == 2
    assert cache["edits[1] #983 fila 2 +0 u16"]["evaluations"] == 1
    assert len(second.active_edits) == 1
    assert second.active_edits[0].row == 2   # OnDayStart conserva su veredicto


def test_integracion_apply_con_query_y_alias(contenedor, tmp_path):
    doc = _doc(contenedor,
               tokens=[_cell()],
               alias_token_names={"ver": "version"},
               edits=[_edit({"Query: {{ver}} >= 3": ["true"]})])
    root = _guardar(tmp_path, dict(doc, name="paridad-i-apply"))
    from pokopia.mod import load_mod
    mod = load_mod(root)
    assert mod.report.ok, [i.message for i in mod.report.issues]
    res = apply_mod(mod, contenedor.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    assert helpers.u32(helpers.read_payload(contenedor, TABLE),
                       64 + helpers.REC_STRIDE) == 43


def test_ida_y_vuelta_toml_con_contexto_alias_y_update(contenedor):
    doc = _doc(contenedor,
               token_context=[_ctx("season", "date", ["spring"])],
               alias_token_names={"estacion": "season"},
               tokens=[_cell()],
               edits=[_edit({"estacion": ["spring"]}, update="OnTimeChange")])
    texto = dumps(doc)
    mod = parse_mod(loads(texto), "mod.toml")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert mod.token_context[0].category == "date"
    assert mod.aliases["estacion"] == "season"
    assert mod.edits[0].update == ("OnTimeChange",)
    assert dumps(mod.doc) == texto


def test_round_con_modo_up_y_down(contenedor):
    """CP-fuentes/tokens.md:868-874: `Round(value, digits, up|down)`.

    El modo es una cadena, no un número: antes `_builtin` convertía los tres
    fragmentos con `_num` y `up`/`down` lanzaba ValueError.
    """
    mod = parse_mod(_doc(contenedor), "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    r = lambda expr: w.resolve(expr, mod, _view(contenedor))
    assert r("Round: 2.5555") == ["3"]                 # redondeo al entero
    assert r("Round: 2.5555, 2") == ["2.56"]           # half-to-even
    assert r("Round: 2.5555, 2, up") == ["2.56"]       # techo
    assert r("Round: 2.5555, 2, down") == ["2.55"]     # suelo
    assert r("Round: -2.5555, 2, down") == ["-2.56"]
    with pytest.raises(Exception):
        r("Round: 2.5555, 2, sideways")


def test_i18n_lee_traducciones_no_valores_de_config(contenedor):
    """CP-fuentes/tokens.md:1123-1128: `i18n` lee `i18n/*.json` del pack.

    `config` es otro token (`tokens.md:1354-1383`). Un valor con la misma
    clave en `config.json` no debe filtrarse aquí.
    """
    mod = parse_mod(_doc(contenedor), "mod.json")
    assert mod.report.ok, [i.message for i in mod.report.issues]
    mod.settings.values = {"hello": "DEL-CONFIG"}
    mod.settings.translations = {
        "default": {"hello": "hola"},
        "es": {"saludo": "BUENOS-DIAS"},
    }
    mod.settings.language = "es"
    view = _view(contenedor)
    assert w.resolve("I18n: hello", mod, view) == ["hola"]       # fallback default
    assert w.resolve("I18n: saludo", mod, view) == ["BUENOS-DIAS"]
    assert w.resolve("I18n: no-existe", mod, view) == []         # MISSING
