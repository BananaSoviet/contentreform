"""Fila 14 · `Update` en partida: reglas, plan, runtime C y prediccion.

El runtime de verdad (`tools/update_runtime/update_runtime.c`) es un mod de
codigo Modtopia que el `.pkmod` lleva en `bin/windows-x64/mod.dll`; aqui se
prueba su logica pura, compilada como `update_runtime_sim.exe`
(`tools/update_runtime/build.py`), contra la prediccion en Python
(`update_runtime.simular`), que es la que se escribe en el guion. Si el
compilado no esta (build no publicado), el test del binario se salta; la
prediccion y el plan se prueban siempre.

La condicion semantica: un `[[text]]` de #4919 con `when` + `update` se
convierte en una regla del plan (hueco = `Item::GetItemNameText(nameIndex,
form)`); el runtime reevalua solo cuando cambia la clave de su tasa
(`OnLocationChange` -> area, `OnTimeChange` -> hora, `OnDayStart` -> dia) y
escribe el texto de la primera regla activa de cada hueco, o restaura el del
paquete si ninguna lo esta.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import zipfile

import pytest

from pokopia.mod import load_mod
from pokopia.mod import update_runtime as ur
from pokopia.mod.errors import ModError

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEMO = os.path.join(RAIZ, "ejemplos", "update-zona-3-0-0")
SIM = os.path.join(RAIZ, "build", "runtime", "update_runtime_sim.exe")
VACIO = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
#: Base cuyas tablas usa la demo (#1097 items, #4919 nombres, #2966 libres).
BASE = "3.0.0"
RUNTIME_ZONA = """[source]
zona = "area"
"""


@pytest.fixture(autouse=True)
def _base_de_la_demo():
    """La demo es de 3.0.0: fija la base activa aunque otro modulo la cambie.

    `tables.activate` toca globals (base activa, TABLES, tablas de nombres):
    se guarda la base previa y se restaura al salir.
    """
    from pokopia import bases, tables

    previa = bases.active_name()
    if previa != BASE:
        tables.activate(BASE)
    try:
        yield
    finally:
        if bases.active_name() != previa:
            tables.activate(previa)

CABECERA = """id = "%s"
version = "0.1.0"
name = "Prueba Update"
authors = ["tests"]
description = "prueba"
game = ["3.0.0"]
title = "pokopia"
container_md5 = { "LD_C0_R.BIN" = "%s", "LI_C0_R.IDX" = "%s" }
contract = "1"
"""


def _texto(slot, value, when=None, update="OnLocationChange"):
    linea = ""
    if when is not None:
        cuando = ", ".join('"%s" = [%s]' % (k, ", ".join('"%s"' % v for v in vs))
                           for k, vs in when.items())
        linea = "when = { %s }\nupdate = \"%s\"\n" % (cuando, update)
    return ('[[text]]\ntable = 4919\nid = 2966\nslot = %d\nexpect_sha256 = "%s"\n'
            'value = "%s"\n%swhy = "prueba"\n'
            % (slot, VACIO, value, linea))


def _mod_dir(tmp_path, nombre, textos, runtime=None):
    carpeta = tmp_path / nombre
    carpeta.mkdir(parents=True, exist_ok=True)
    doc = CABECERA % (nombre, "0" * 32, "1" * 32)
    doc += ('\n[[token_context]]\nname = "zona"\ncategory = "world"\nvalues = ["4"]\n'
            'why = "zona de prueba"\n\n')
    (carpeta / "mod.toml").write_text(doc + "\n".join(textos), encoding="utf-8",
                                      newline="\n")
    if runtime is not None:
        (carpeta / "runtime.toml").write_text(runtime, encoding="utf-8", newline="\n")
    return str(carpeta)


# --------------------------------------------------------------- la demo real

def test_demo_declara_runtime_y_ocho_variantes():
    mod = load_mod(DEMO)
    assert mod.report.ok, [i.message for i in mod.report.issues]
    runtime = ur.leer_runtime(mod.path)
    assert runtime["source"] == {"zona": "area"}
    reglas = ur.reglas_de(mod, runtime)
    assert len(reglas) == 8
    primera = reglas[0]
    assert primera["rates"] == ["OnLocationChange"]
    assert primera["cond"] == [{"token": "zona", "fuente": "area", "values": ["4"]}]
    assert (primera["text_id"], primera["name_index"], primera["form"]) == (2966, 2963, 0)
    assert primera["text"] == "Baya de prueba"
    assert ur._rid(primera) == "2966.0@zona=4"
    assert [r["text"] for r in reglas[4:]] == ["Baya de noche", "Bayas de noche",
                                               "Baya de noche", "Bayas de noche"]


def test_plan_es_determinista_y_de_ocho_campos():
    mod = load_mod(DEMO)
    runtime = ur.leer_runtime(mod.path)
    reglas = ur.reglas_de(mod, runtime)
    largos = {(2963, 0): 14, (2963, 2): 15, (2963, 3): 14, (2963, 5): 15}
    a = ur.texto_plan(reglas, runtime["source"], largos)
    b = ur.texto_plan(reglas, runtime["source"], largos)
    assert a == b
    lineas = a.rstrip("\n").split("\n")
    assert lineas[0] == ur.PLAN_MAGIC
    assert "source\tzona\tarea" in lineas
    reglas_txt = [l for l in lineas if l.startswith("rule\t")]
    assert len(reglas_txt) == 8
    for linea in reglas_txt:
        campos = linea.split("\t")
        assert len(campos) == 8, campos
        assert campos[0] == "rule"
        assert campos[4] == "2963"
        assert campos[6] in ("14", "15")
        int(campos[5])
    assert reglas_txt[0] == "rule\t2966.0@zona=4\tOnLocationChange\tzona=4\t2963\t0\t14\tBaya de prueba"
    # sin largos medidos el plan lo deja en -1 (el runtime no escribe: no puede comprobar)
    assert ur.texto_plan(reglas, runtime["source"], None).split("\n")[3].split("\t")[6] == "-1"


def test_plan_prohibe_tabuladores_y_valores_con_delimitadores(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "tab", [
        _texto(0, "Baya\ttab", when={"zona": ["4"]})], runtime='[source]\nzona = "area"\n'))
    runtime = {"source": {"zona": "area"}}
    with pytest.raises(ModError) as exc:
        ur.reglas_de(mod, runtime)
    assert exc.value.code == "update.runtime.valor"

    mod = load_mod(_mod_dir(tmp_path, "barra", [
        _texto(0, "Baya", when={"zona": ["4|12"]})], runtime='[source]\nzona = "area"\n'))
    with pytest.raises(ModError) as exc:
        ur.reglas_de(mod, runtime)
    assert exc.value.code == "update.runtime.valor"


# ----------------------------------------------------------- errores de config

def test_fuente_desconocida_en_runtime_toml_para(tmp_path):
    carpeta = _mod_dir(tmp_path, "fuente-mala", [_texto(0, "Baya", when={"zona": ["4"]})],
                       runtime='[source]\nzona = "clima"\n')
    with pytest.raises(ModError) as exc:
        ur.leer_runtime(carpeta)
    assert exc.value.code == "update.runtime.fuente"


def test_runtime_toml_sin_source_para(tmp_path):
    carpeta = _mod_dir(tmp_path, "sin-source", [_texto(0, "Baya", when={"zona": ["4"]})],
                       runtime="otra = 1\n")
    with pytest.raises(ModError) as exc:
        ur.leer_runtime(carpeta)
    assert exc.value.code == "update.runtime"


def test_when_sobre_token_sin_fuente_para_en_vez_de_quedarse_sin_reevaluar(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "sin-fuente", [
        _texto(0, "Baya", when={"zona": ["4"]})], runtime='[source]\nzona = "area"\n'))
    with pytest.raises(ModError) as exc:
        ur.reglas_de(mod, {"source": {"otro": "area"}})
    assert exc.value.code == "update.runtime.condicion"
    assert "zona" in str(exc.value)


def test_sin_runtime_toml_no_se_compilan_reglas(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "sin-runtime", [_texto(0, "Baya", when={"zona": ["4"]})]))
    assert ur.leer_runtime(mod.path) == {}
    # sin runtime.toml no hay fuentes: el when se queda como valor de partida
    # (el empaquetado usa los `values` declarados) y no se inventa una regla
    with pytest.raises(ModError) as exc:
        ur.reglas_de(mod, {})
    assert exc.value.code == "update.runtime.condicion"


# ------------------------------------------- variantes por estado en el mismo slot

def test_dos_text_del_mismo_slot_sin_when_sigue_siendo_duplicado(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "dup", [_texto(0, "Baya A"), _texto(0, "Baya B")]))
    assert not mod.report.ok
    codigos = [i.code for i in mod.report.issues]
    assert "mod.text.duplicate" in codigos


def test_una_sola_con_when_y_otra_sin_when_es_duplicado(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "dup2", [
        _texto(0, "Baya A", when={"zona": ["4"]}), _texto(0, "Baya B")]))
    assert not mod.report.ok
    assert "mod.text.duplicate" in [i.code for i in mod.report.issues]


def test_dos_text_del_mismo_slot_con_when_se_admiten(tmp_path):
    mod = load_mod(_mod_dir(tmp_path, "variantes", [
        _texto(0, "Baya A", when={"zona": ["4"]}),
        _texto(0, "Baya B", when={"zona": ["12"]})]))
    assert mod.report.ok, [i.message for i in mod.report.issues]
    assert len(mod.texts) == 2
    assert mod.texts[0].slot == mod.texts[1].slot == 0


# ------------------------------------------------------- prediccion en Python

def test_comparar_enteros_horas_y_cadenas():
    assert ur.comparar("12", "=", "12") and ur.comparar("12", "==", "12")
    assert ur.comparar("12", ">=", "4") and not ur.comparar("4", ">=", "12")
    assert ur.comparar("18:30", ">=", "18:00") and ur.comparar("17:59", "<", "18:00")
    assert ur.comparar("08:05", "<=", "8:05".replace("8:", "08:"))
    assert ur.comparar("Palette Town", "!=", "Centro") and \
        ur.comparar("Palette Town", "=", "Palette Town")
    with pytest.raises(ValueError):
        ur.comparar("1", "~", "2")


def test_simular_reevalua_solo_cuando_cambia_la_clave_de_su_tasa():
    reglas = [
        {"where": "a", "text_id": 2966, "name_index": 2963, "form": 0, "rates": ["OnLocationChange"],
         "cond": [{"token": "zona", "fuente": "area", "values": ["12"]}], "text": "Baya de noche"},
        {"where": "b", "text_id": 2966, "name_index": 2963, "form": 2, "rates": ["OnDayStart"],
         "cond": [{"token": "zona", "fuente": "area", "values": ["4"]}], "text": "Bayas de prueba"},
    ]
    estados = [{"area": "4", "day": "1"}, {"area": "12", "day": "1"},
               {"area": "12", "day": "1"}, {"area": "12", "day": "2"}]
    pasos = ur.simular(reglas, estados)
    r0, r1 = "2966.0@zona=12", "2966.2@zona=4"
    # la de OnLocationChange se reevalua al cambiar de area (1 -> 2);
    # la de OnDayStart solo cuando cambia el dia (1 -> 2 en el ultimo paso)
    assert [p["evaluaciones"][r0] for p in pasos] == [1, 2, 2, 2]
    assert [p["evaluaciones"][r1] for p in pasos] == [1, 1, 1, 2]
    assert pasos[0]["textos"] == {"2963.0": None, "2963.2": "Bayas de prueba"}
    assert pasos[1]["textos"] == {"2963.0": "Baya de noche", "2963.2": "Bayas de prueba"}
    assert pasos[3]["textos"] == {"2963.0": "Baya de noche", "2963.2": None}
    assert pasos[0]["activas"] == [r1]
    assert pasos[3]["activas"] == [r0]


def test_simular_hora_y_primer_activo_gana():
    reglas = [
        {"where": "x", "text_id": 2966, "name_index": 2963, "form": 0, "rates": ["OnTimeChange"],
         "cond": [{"token": "hora", "fuente": "clock", "values": [">=18:00"]}], "text": "Baya de noche"},
        {"where": "y", "text_id": 2966, "name_index": 2963, "form": 0, "rates": ["OnTimeChange"],
         "cond": [{"token": "hora", "fuente": "clock", "values": [">=12:00"]}], "text": "Baya de tarde"},
    ]
    pasos = ur.simular(reglas, [{"clock": "13:00"}, {"clock": "18:30"}])
    assert pasos[0]["textos"]["2963.0"] == "Baya de tarde"
    assert pasos[1]["textos"]["2963.0"] == "Baya de noche"
    assert pasos[0]["evaluaciones"]["2966.0@hora=>=18:00"] == 1
    assert pasos[1]["evaluaciones"]["2966.0@hora=>=18:00"] == 2


# --------------------------------------- el binario C frente a la prediccion

def _reglas_con_hora():
    return [
        {"where": "z", "text_id": 2966, "name_index": 2963, "form": 0, "rates": ["OnLocationChange"],
         "cond": [{"token": "zona", "fuente": "area", "values": ["12"]}], "text": "Baya de noche"},
        {"where": "h", "text_id": 2966, "name_index": 2963, "form": 2, "rates": ["OnTimeChange"],
         "cond": [{"token": "hora", "fuente": "clock", "values": [">=18:00"]}], "text": "Bayas de noche"},
        {"where": "d", "text_id": 2966, "name_index": 2963, "form": 3, "rates": ["OnDayStart"],
         "cond": [{"token": "dia", "fuente": "day", "values": [">=2"]}], "text": "Baya de prueba"},
    ]


def _simular_c(plan: str, estados, tmp_path):
    ruta = tmp_path / "update_plan.txt"
    ruta.write_text(plan, encoding="utf-8", newline="\n")
    entrada = "".join("%s\t%s\t%s\n" % e for e in estados)
    res = subprocess.run([SIM, str(ruta)], input=entrada, capture_output=True,
                         text=True, encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    pasos = []
    for bloque in res.stdout.strip().split("STATE ")[1:]:
        lineas = bloque.strip().split("\n")
        assert lineas[0] == str(len(pasos) + 1)
        paso = {"activas": [], "evaluaciones": {}, "textos": {}}
        for linea in lineas[1:]:
            clave, _, valor = linea.partition(" ")
            if clave == "ACTIVE":
                paso["activas"] = [] if valor == "-" else valor.split(",")
            elif clave == "EVALS":
                for item in valor.split(";"):
                    rid, _, n = item.rpartition("=")
                    paso["evaluaciones"][rid] = int(n)
            elif clave == "SLOT":
                hueco, _, texto = valor.partition("=")
                paso["textos"][hueco] = None if texto == "-" else texto
        pasos.append(paso)
    return pasos


@pytest.mark.skipif(not os.path.isfile(SIM),
                    reason="build/runtime/update_runtime_sim.exe no compilado")
def test_el_binario_c_coincide_con_la_prediccion(tmp_path):
    reglas = _reglas_con_hora()
    fuentes = {"zona": "area", "hora": "clock", "dia": "day"}
    largos = {(2963, 0): 14, (2963, 2): 15, (2963, 3): 14}
    plan = ur.texto_plan(reglas, fuentes, largos)
    estados = [("4", "08:00", "1"), ("4", "08:00", "1"), ("12", "08:00", "1"),
               ("12", "18:30", "1"), ("4", "17:59", "1"), ("4", "17:59", "2")]
    en_c = _simular_c(plan, estados, tmp_path)
    en_py = ur.simular(reglas, [{"area": a, "clock": c, "day": d} for a, c, d in estados])
    assert len(en_c) == len(en_py) == len(estados)
    for c, p in zip(en_c, en_py):
        assert c["activas"] == p["activas"]
        assert c["evaluaciones"] == p["evaluaciones"]
        assert c["textos"] == p["textos"]


@pytest.mark.skipif(not os.path.isfile(SIM),
                    reason="build/runtime/update_runtime_sim.exe no compilado")
def test_el_binario_c_con_el_plan_de_la_demo(tmp_path):
    mod = load_mod(DEMO)
    runtime = ur.leer_runtime(mod.path)
    reglas = ur.reglas_de(mod, runtime)
    largos = {(2963, 0): 14, (2963, 2): 15, (2963, 3): 14, (2963, 5): 15}
    plan = ur.texto_plan(reglas, runtime["source"], largos)
    estados = [("4", "09:00", "1"), ("12", "09:00", "1"), ("12", "09:00", "1"),
               ("4", "09:00", "1")]
    en_c = _simular_c(plan, estados, tmp_path)
    en_py = [{k: v for k, v in p.items() if k != "estado"}
             for p in ur.simular(reglas, [{"area": a, "clock": c, "day": d}
                                          for a, c, d in estados])]
    assert en_c == en_py
    assert en_c[0]["textos"]["2963.0"] == "Baya de prueba"
    assert en_c[1]["textos"]["2963.0"] == "Baya de noche"
    assert en_c[1]["textos"]["2963.2"] == "Bayas de noche"
    assert en_c[2] == en_c[1]          # sin cambio de clave no se reevalua
    assert en_c[3]["textos"]["2963.0"] == "Baya de prueba"
    assert en_c[3]["evaluaciones"]["2966.0@zona=4"] == 3
    assert en_c[3]["evaluaciones"]["2966.0@zona=12"] == 3


def test_plan_ilegible_hace_fallar_al_simulador(tmp_path):
    if not os.path.isfile(SIM):
        pytest.skip("build/runtime/update_runtime_sim.exe no compilado")
    mala = tmp_path / "update_plan.txt"
    mala.write_text("no es un plan\n", encoding="utf-8")
    res = subprocess.run([SIM, str(mala)], input="", capture_output=True, text=True,
                         timeout=60)
    assert res.returncode == 1


# --------------------------------------------- el paquete compilado lleva el runtime

def test_compilar_lleva_plan_y_dll_en_el_pkmod(tmp_path, monkeypatch):
    from pokopia.mod import compile_payload as cp

    fuente = _mod_dir(tmp_path, "con-runtime", [
        _texto(0, "Baya A", when={"zona": ["4"]}),
        _texto(0, "Baya B", when={"zona": ["12"]})],
        runtime=RUNTIME_ZONA)
    contenedor = tmp_path / "contenedor"
    contenedor.mkdir()
    (contenedor / "LD_C0_R.BIN").write_bytes(b"bin-original")
    (contenedor / "LI_C0_R.IDX").write_bytes(b"idx-original")

    def falso_apply(mod, copia, *, write=True, keep_backup=False, romfs_dir=None):
        for nombre in ("LD_C0_R.BIN", "LI_C0_R.IDX"):
            with open(os.path.join(copia, nombre), "wb") as fh:
                fh.write(b"editado")
        return {"ok": True, "written": True, "tables": [{"table": 4919}],
                "issues": [], "cambios": []}

    monkeypatch.setattr(cp, "apply_mod", falso_apply)
    monkeypatch.setattr(ur, "largos_en", lambda carpeta, pares: {(2963, 0): 7})
    dll = tmp_path / "falsa.dll"
    dll.write_bytes(b"MZfalsa")
    monkeypatch.setattr(ur, "ruta_dll", lambda explicita=None: str(dll))

    res = cp.compilar(fuente, salida=str(tmp_path / "out"),
                      container_dir=str(contenedor), work=str(tmp_path / "work"))
    with zipfile.ZipFile(res["package"]) as zf:
        nombres = zf.namelist()
        assert "update_plan.txt" in nombres
        assert "bin/windows-x64/mod.dll" in nombres
        assert zf.read("bin/windows-x64/mod.dll") == b"MZfalsa"
        plan = zf.read("update_plan.txt").decode("utf-8")
    assert res["runtime"]["rules"] == 2
    assert res["runtime"]["largos"] == {"2963.0": 7}
    assert res["runtime"]["library"] == "bin/windows-x64/mod.dll"
    reglas = [l for l in plan.splitlines() if l.startswith("rule	")]
    assert len(reglas) == 2
    assert reglas[0].split("	")[6] == "7"
    assert len(res["sha256"]) == 64
    with open(res["package"], "rb") as fh:
        assert res["sha256"] == hashlib.sha256(fh.read()).hexdigest()
    assert res["runtime"]["dll_sha256"] == hashlib.sha256(b"MZfalsa").hexdigest()
    assert res["runtime"]["plan_sha256"] == hashlib.sha256(plan.encode("utf-8")).hexdigest()
