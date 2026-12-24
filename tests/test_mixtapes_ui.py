"""Pruebas de la ventana del builder (UX ronda 2, t_5e6ed9ad).

Cubren lo pedido por el feedback:
  * título sin la base del juego;
  * cero lenguaje de proceso/agente en todas las cadenas visibles;
  * el campo id rechaza al escribir con mensaje claro;
  * la versión se normaliza a semver ("0.1" -> "0.1.0");
  * nombre y descripción del disco no se pierden al añadir/quitar canciones;
  * progreso real por pasos (Avance);
  * detección de packs ya hechos en la carpeta mods;
  * descripción del pack más grande (multilínea) y contador real de la del disco;
  * sin panel de «Vista previa» (se pidió fuera en la ronda 3);
  * estado del dump en verde/rojo (etiqueta, registro y pie);
  * si faltan los gráficos de texturas, la ventana lo dice y ofrece arreglarlo.
"""
from __future__ import annotations

import ast
import json
import os
import re
import zipfile

import pytest

from tools.mixtapes import app as A
from tools.mixtapes import construir as nucleo

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATRON_PROCESO = re.compile(r"D-0\d\d|t_[0-9a-f]{8}|\[P\]|\[NP\]|no lanzar|no probado|tarjeta")


def _textos_visibles(widget):
    """Todos los textos que puede ver el usuario en una ventana Tk."""
    import tkinter as tk  # noqa: PLC0415
    out = []
    try:
        t = widget.cget("text")
        if t:
            out.append(str(t))
    except Exception:  # noqa: BLE001 — el widget no tiene 'text'
        pass
    if isinstance(widget, tk.Text):
        try:
            out.append(widget.get("1.0", "end"))
        except Exception:  # noqa: BLE001
            pass
    if isinstance(widget, tk.Misc):
        for c in widget.winfo_children():
            out.extend(_textos_visibles(c))
    return out


class InvFalso:
    base_name = "3.0.0"
    n_listas = 3
    md5 = {"LD_C0_R.BIN": "0" * 32, "LI_C0_R.IDX": "0" * 32}
    discos = []

    def capacidad(self):
        return {"filas_libres_cues": 30, "filas_libres_23": 30,
                "filas_libres_items": 10, "ordinales_libres": 10,
                "nameindex_libres": 10, "base": "3.0.0"}


class ApFalsa:
    def __init__(self, head_row, discos, sprite_info=None):
        self.head_row = head_row
        self.discos = discos
        self.sprite_info = sprite_info
        self.sprite = "item_%04d" % head_row


@pytest.fixture
def app(tmp_path, monkeypatch):
    tk = pytest.importorskip("tkinter")
    try:
        root = tk.Tk()
    except tk.TclError:
        pytest.skip("sin pantalla para Tk")
    root.withdraw()
    monkeypatch.setattr(A, "PROY_DIR", str(tmp_path / "proyectos"))
    monkeypatch.setattr(A, "BUILD_DIR", str(tmp_path / "build"))
    monkeypatch.setattr(A, "AUDIO_DIR_DEF", str(tmp_path / "audio"))
    monkeypatch.setattr(A.prefs_mod, "cargar", lambda: {})
    monkeypatch.setattr(A.prefs_mod, "guardar", lambda kw: True)
    a = A.MixtapeApp(root)
    a.inv = InvFalso()
    a.aps_vanilla = [ApFalsa(3674, [1, 2, 3]), ApFalsa(3748, [4])]
    a.aps_propias = [ApFalsa(3684, [])]
    a.aps = a.aps_vanilla + a.aps_propias
    a._numerar_aps()
    a.fotos = {}
    a.fotos_mini = {}
    a._refrescar_todo()
    yield a
    try:
        root.destroy()
    except Exception:  # noqa: BLE001
        pass


# --------------------------------------------------------------- textos
def test_titulo_sin_base():
    assert "3.0.0" not in A.APP_TITULO
    assert "2.0.1" not in A.APP_TITULO
    assert "base" not in A.APP_TITULO.lower()
    assert A.APP_TITULO == "GBSound Mixtapes 1.0 — Builder de discos"


def test_cadenas_del_codigo_sin_lenguaje_de_proceso():
    """Ninguna cadena del módulo (ni la ayuda) lleva D-0xx, t_xxx, [P], [NP]…"""
    src = open(os.path.join(RAIZ, "tools", "mixtapes", "app.py"), encoding="utf-8").read()
    for n in ast.walk(ast.parse(src)):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            assert not PATRON_PROCESO.search(n.value), n.value[:120]


def test_ventana_visible_sin_lenguaje_de_proceso_ni_base_en_titulo(app):
    textos = _textos_visibles(app.root)
    assert textos
    for t in textos:
        assert not PATRON_PROCESO.search(t), t[:160]
    assert "3.0.0" not in app.root.title()
    # sin jerga técnica en la ventana
    junta = "\n".join(textos)
    for palabra in ("BC7", "texinfo", "g1t", "fdata", "u16", "#1097", "#23", "item_3674"):
        assert palabra not in junta, palabra


def test_ayuda_corta_y_de_usuario():
    assert len(A.AYUDA_TEXTO) < 2200
    for palabra in ("BC7", "texinfo", "g1t", "fdata", "offset", "u16", "sha256", "UV"):
        assert palabra not in A.AYUDA_TEXTO


# --------------------------------------------------------------- id/versión
def test_id_rechaza_al_escribir_con_mensaje(app):
    app.var_id.set("Mal_ID")
    assert app.var_id.get() == "gbsound-mixtapes-pack"
    assert "minúsculas" in app.lbl_id_aviso.cget("text")
    app.var_id.set("juego-de-prueba")
    assert app.var_id.get() == "juego-de-prueba"
    assert app.lbl_id_aviso.cget("text") == ""


def test_etiqueta_del_id_sin_reglas_en_el_rotulo(app):
    etiquetas = [t for t in _textos_visibles(app.root) if "a-z" in t or "0-9" in t]
    assert etiquetas == []


def test_version_se_normaliza_a_semver(app):
    app.var_ver.set("0.1")
    assert "0.1.0" in app.lbl_ver_aviso.cget("text")
    app._ver_afuera()
    assert app.var_ver.get() == "0.1.0"
    app.var_ver.set("x")
    assert app.lbl_ver_aviso.cget("text") == A.AVISO_VERSION
    app.var_ver.set("0.1")
    app._volcar_proy()
    assert app.proy["mod"]["version"] == "0.1.0"


@pytest.mark.parametrize("entrada,esperado", [
    ("0.1", "0.1.0"), ("1", "1.0.0"), ("1.2", "1.2.0"),
    ("0.1.0", "0.1.0"), ("v1.2.3", "1.2.3"), ("1.0.0-beta.1", "1.0.0-beta.1"),
])
def test_normalizar_version(entrada, esperado):
    assert nucleo.normalizar_version(entrada) == esperado


@pytest.mark.parametrize("mala", ["", "x", "1.2.3.4", "1.x", "a.b.c"])
def test_normalizar_version_rechaza(mala):
    with pytest.raises(nucleo.BuilderError):
        nucleo.normalizar_version(mala)


# ------------------------------------------------- campos del disco
def test_nombre_y_descripcion_no_se_pierden_al_quitar_cancion(app):
    app.proy["discos"] = [{
        "nombre": "Disco original", "descripcion": "Descripción original",
        "apariencia": 3674,
        "versiones": [
            {"titulo": "A", "ruta": "a.wav", "wav": "a.wav", "sha256": "a" * 64, "dur_s": 3},
            {"titulo": "B", "ruta": "b.wav", "wav": "b.wav", "sha256": "b" * 64, "dur_s": 3},
        ]}]
    app.sel = 0
    app._refrescar_todo()
    # el usuario escribe nombre y descripción nuevos
    app.var_dnombre.set("Disco renombrado")
    app.txt_ddesc.delete("1.0", "end")
    app.txt_ddesc.insert("1.0", "Descripción nueva")
    app._editor_cambiado()
    # quita la primera canción
    app.tv_canc.selection_set("0")
    app._quitar_cancion()
    assert app.proy["discos"][0]["nombre"] == "Disco renombrado"
    assert app.proy["discos"][0]["descripcion"] == "Descripción nueva"
    assert app.var_dnombre.get() == "Disco renombrado"
    assert app.txt_ddesc.get("1.0", "end-1c") == "Descripción nueva"
    assert len(app.proy["discos"][0]["versiones"]) == 1
    assert app.proy["discos"][0]["versiones"][0]["titulo"] == "B"
    assert app.tv_discos.item("0", "values")[0] == "Disco renombrado"


def test_refrescar_discos_conserva_lo_escrito(app):
    app.proy["discos"] = [{"nombre": "Uno", "descripcion": "", "apariencia": 3674,
                           "versiones": []}]
    app.sel = 0
    app._refrescar_todo()
    app.var_dnombre.set("Otro nombre")
    app.txt_ddesc.insert("1.0", "Algo")
    app._editor_cambiado()
    app._refrescar_discos()
    app._cargar_editor()
    assert app.proy["discos"][0]["nombre"] == "Otro nombre"
    assert app.proy["discos"][0]["descripcion"] == "Algo"
    assert app.var_dnombre.get() == "Otro nombre"


def test_contador_descripcion_es_el_limite_real(app):
    app.proy["discos"] = [{"nombre": "Uno", "descripcion": "", "apariencia": 3674,
                           "versiones": []}]
    app.sel = 0
    app._refrescar_todo()
    app.txt_ddesc.delete("1.0", "end")
    app.txt_ddesc.insert("1.0", "x" * (A.MAX_DESC + 5))
    app._editor_cambiado()
    assert app.lbl_desc_ct.cget("text") == "%d / %d" % (A.MAX_DESC + 5, A.MAX_DESC)
    app._volcar_proy()
    err = app._validar_para_construir()
    assert "descripción pasa de %d" % A.MAX_DESC in err


def test_descripcion_del_pack_multilinea(app):
    import tkinter as tk  # noqa: PLC0415
    assert isinstance(app.txt_mdesc, tk.Text)
    assert int(app.txt_mdesc.cget("height")) >= 3
    app.txt_mdesc.insert("1.0", "línea 1\nlínea 2")
    app._volcar_proy()
    assert app.proy["mod"]["descripcion"] == "línea 1\nlínea 2"


def test_sin_vista_previa_y_sigue_el_icono_elegido(app):
    """La vista previa se quitó (nadie la pidió); el icono elegido sí se ve."""
    app.proy["discos"] = [{"nombre": "♪Mi disco♪", "descripcion": "Hola<br>mundo",
                           "apariencia": 3674, "versiones": []}]
    app.sel = 0
    app._refrescar_todo()
    textos = _textos_visibles(app.root)
    assert not any("vista previa" in t.lower() for t in textos)
    assert "vista previa" not in A.AYUDA_TEXTO.lower()
    assert not hasattr(app, "lbl_prev_nombre")
    assert not hasattr(app, "_actualizar_preview")
    assert "Apariencia 1" in app.lbl_apinfo.cget("text")


def test_codigo_sin_restos_de_vista_previa():
    for nombre in ("app.py",):
        src = open(os.path.join(RAIZ, "tools", "mixtapes", nombre), encoding="utf-8").read()
        assert "vista previa" not in src.lower(), nombre
        assert "_actualizar_preview" not in src, nombre
        assert "lbl_prev" not in src, nombre


class _InvColor(InvFalso):
    def apariencias_usadas(self):
        return []

    def apariencias_propias(self):
        return []


class _ResFalso:
    romfs = "C:/x/romfs"
    notas = ["nota 1"]


def test_estado_del_dump_verde_al_cargar_y_rojo_al_fallar(app, monkeypatch):
    monkeypatch.setattr(A.iconos_mod, "backend_disponible", lambda: True)
    assert str(app.lbl_dump.cget("text")) == "sin cargar"
    app.ruta_proyecto = "p.json"
    app._dump_ok(_ResFalso(), _InvColor(), {}, {}, 0.1)
    assert str(app.lbl_dump.cget("foreground")) == A.COLOR_OK
    assert "✓" in str(app.lbl_dump.cget("text"))
    assert str(app.lbl_prog.cget("foreground")) == A.COLOR_OK
    assert str(app.txt_log.tag_cget("ok", "foreground")) == A.COLOR_OK
    assert str(app.txt_log.tag_cget("error", "foreground")) == A.COLOR_ERROR
    log = app.txt_log.get("1.0", "end")
    assert "Juego cargado" in log
    # el aviso de error del dump sale en rojo
    app._error_dump("En C:/x no hay dump de Pokopia")
    assert str(app.lbl_dump.cget("foreground")) == A.COLOR_ERROR
    assert str(app.lbl_dump.cget("text")) == "error"
    assert "no hay dump" in app.lbl_error_dump.cget("text")


def test_sin_graficos_de_texturas_ofrece_arreglarlo(app, monkeypatch):
    """Si falta el decodificador, la ventana lo dice y pregunta si lo arregla."""
    monkeypatch.setattr(A.iconos_mod, "backend_disponible", lambda: False)
    monkeypatch.setattr(A.deps_mod, "congelado", lambda: False)
    preguntas = []
    monkeypatch.setattr(A.messagebox, "askyesno",
                        lambda *a, **k: (preguntas.append(a), False)[1])
    arreglos = []
    monkeypatch.setattr(app, "_arreglar_iconos", lambda: arreglos.append(True))
    app._ofrecer_iconos()
    assert preguntas, "no preguntó al usuario"
    assert "gráficos de texturas" in preguntas[0][1]
    assert not arreglos
    monkeypatch.setattr(A.messagebox, "askyesno", lambda *a, **k: True)
    app._ofrecer_iconos()
    assert arreglos == [True]


def test_catalogo_es_visual_y_marca_seleccion(app):
    app.proy["discos"] = [{"nombre": "Uno", "descripcion": "", "apariencia": 3674,
                           "versiones": []}]
    app.sel = 0
    app._construir_catalogo()
    assert set(app.cat_frames) == {3674, 3748, 3684}
    app._elegir_ap(3748)
    assert app.proy["discos"][0]["apariencia"] == 3748
    app.nb.select(app.tab_cat)
    assert app.nb.index(app.nb.select()) == app.nb.index(str(app.tab_cat))


def test_validar_construir_en_espanol_llano(app):
    app.proy["discos"] = []
    app._volcar_proy()
    err = app._validar_para_construir()
    assert "No hay ningún disco" in err
    assert "#" not in err and "u16" not in err


# --------------------------------------------------------------- progreso
def test_avance_real_por_pasos():
    a = A.Avance(2)
    assert a.unidades == 7
    assert a.pct == 0
    a.procesar("— preparando 2 pista(s) de audio")
    a.procesar("  disco 1 (Uno) v1: a.mp3 -> a.wav  3.0 s (3 s en #23) 10 B 48000 Hz 2 ch")
    a.procesar("  disco 2 (Dos) v1: b.mp3 -> b.wav  3.0 s (3 s en #23) 10 B 48000 Hz 2 ch")
    assert a.hechos == 2 and a.paso == 1 and "2 de 2" in a.texto()
    a.procesar("— plan: 2 disco(s), 2 pista(s) (filas de #23: 6 = 3 por pista)")
    assert a.paso == 2
    a.procesar("  pista 1/2 (disco 1 Uno v1) codificada en 1.0 s")
    assert a.hechos == 3
    a.procesar("srst 0x272C6EFB: 145 -> 147 pistas, 100 B")
    assert a.paso == 3
    a.procesar("mod.toml: 500 B ; construccion.json escrito ; total 4.0 s")
    a.marcar_empaquetando()
    assert a.paso == 4 and 0 < a.pct < 100
    a.procesar("pkmod: C:/x/mixtape-0.1.0.pkmod")
    assert a.pct == 100
    assert "Paso 4 de 4" in a.texto() or a.hechos == a.unidades


# ------------------------------------------------- packs en mods
def _pkmod_falso(ruta, mod_id, version, name, marca=True, payload_gbsound=False):
    toml = ['id = "%s"' % mod_id, 'version = "%s"' % version, 'name = "%s"' % name]
    if marca:
        toml.append("# GBSound Mixtapes 1.0 — pack de discos nuevos generado por el builder")
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("mod.toml", "\n".join(toml))
        if payload_gbsound:
            z.writestr("payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x05d525ae.fdata", b"")
    return ruta


def test_leer_manifest_pkmod(tmp_path):
    p = _pkmod_falso(str(tmp_path / "mixtape-0.1.0.pkmod"), "mixtape", "0.1.0", "Mi pack")
    d = A.leer_manifest_pkmod(p)
    assert d["id"] == "mixtape" and d["version"] == "0.1.0" and d["name"] == "Mi pack"
    assert d["gbsound"] is True


def test_leer_manifest_pkmod_ajeno(tmp_path):
    p = _pkmod_falso(str(tmp_path / "otro-0.1.0.pkmod"), "otro", "0.1.0", "Otro", marca=False)
    assert A.leer_manifest_pkmod(p).get("gbsound", False) is False


def test_leer_manifest_pkmod_por_payload(tmp_path):
    p = _pkmod_falso(str(tmp_path / "viejo-0.1.pkmod"), "viejo", "0.1", "Viejo", marca=False,
                     payload_gbsound=True)
    assert A.leer_manifest_pkmod(p)["gbsound"] is True


def test_packs_en_directorio(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    proys = tmp_path / "proyectos"
    proys.mkdir()
    _pkmod_falso(str(mods / "mixtape-0.1.0.pkmod"), "mixtape", "0.1.0", "Mi pack")
    _pkmod_falso(str(mods / "ajeno-0.4.3.pkmod"), "ajeno", "0.4.3", "Ajeno", marca=False)
    (proys / "mixtape.proyecto.json").write_text("{}", encoding="utf-8")
    packs = A.packs_en_directorio(str(mods), str(proys))
    assert [p["id"] for p in packs] == ["mixtape"]
    assert packs[0]["proyecto"] == str(proys / "mixtape.proyecto.json")


def test_pack_viejo_sin_proyecto_entra_por_gbsound(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    _pkmod_falso(str(mods / "sh2hits-0.1.pkmod"), "sh2hits", "0.1", "Silent hill 2 hits",
                 marca=False, payload_gbsound=True)
    packs = A.packs_en_directorio(str(mods), str(tmp_path / "vacio"))
    assert len(packs) == 1 and packs[0]["proyecto"] is None


def test_carpeta_de_trabajo_fuera_de_mods(tmp_path):
    """La carpeta .pack de trabajo vive en BUILD_DIR, no en la carpeta mods."""
    assert "mods" not in A.BUILD_DIR.lower()
    assert os.path.dirname(A.BUILD_DIR) == A.LOCAL
