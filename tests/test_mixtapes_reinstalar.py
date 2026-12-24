"""Pruebas de reinstalación del mismo pack: la versión anterior se retira.

Al construir una versión nueva del mismo id y elegir «Instalarlo en mi
Recompia», la versión anterior sale de `mods/` y se guarda en
`mods/_retirados/`; el id se lee del mod.toml del paquete, no del nombre.
"""
from __future__ import annotations

import os
import queue
import zipfile

import pytest

from tools.mixtapes import app as A
from tools.mixtapes import construir as nucleo


def _pkmod(ruta, mod_id, version, name="Pack"):
    toml = ['id = "%s"' % mod_id, 'version = "%s"' % version,
            'name = "%s"' % name, 'authors = ["Edu"]',
            "# GBSound Mixtapes 1.0 — pack de discos nuevos generado por el builder"]
    with zipfile.ZipFile(ruta, "w") as z:
        z.writestr("mod.toml", "\n".join(toml))
    return str(ruta)


def test_v1_a_retirados_al_construir_v2_mismo_id(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    v1 = _pkmod(mods / "sh2hits-0.1.0.pkmod", "sh2hits", "0.1.0")
    v2 = _pkmod(mods / "sh2hits-0.2.0.pkmod", "sh2hits", "0.2.0")
    retirados = A.retirar_pkmods_del_mismo_id(str(mods), "sh2hits", conservar=v2)
    assert [r["version"] for r in retirados] == ["0.1.0"]
    assert retirados[0]["archivo"] == "sh2hits-0.1.0.pkmod"
    assert sorted(p.name for p in mods.glob("*.pkmod")) == ["sh2hits-0.2.0.pkmod"]
    assert os.path.isfile(os.path.join(str(mods), "_retirados", "sh2hits-0.1.0.pkmod"))
    assert not os.path.exists(v1)


def test_id_se_lee_del_mod_toml_no_del_nombre(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    _pkmod(mods / "nombre-cualquiera.pkmod", "sh2hits", "0.1.0")
    _pkmod(mods / "sh2hits-truco.pkmod", "otro", "0.9.0")
    nuevo = _pkmod(mods / "sh2hits-0.2.0.pkmod", "sh2hits", "0.2.0")
    retirados = A.retirar_pkmods_del_mismo_id(str(mods), "sh2hits", conservar=nuevo)
    assert [r["archivo"] for r in retirados] == ["nombre-cualquiera.pkmod"]
    quedan = sorted(p.name for p in mods.glob("*.pkmod"))
    assert quedan == ["sh2hits-0.2.0.pkmod", "sh2hits-truco.pkmod"]


def test_id_distinto_no_toca_paquetes_ajenos(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    _pkmod(mods / "ajeno-0.4.3.pkmod", "ajeno", "0.4.3")
    nuevo = _pkmod(mods / "sh2hits-0.2.0.pkmod", "sh2hits", "0.2.0")
    retirados = A.retirar_pkmods_del_mismo_id(str(mods), "sh2hits", conservar=nuevo)
    assert retirados == []
    assert sorted(p.name for p in mods.glob("*.pkmod")) == [
        "ajeno-0.4.3.pkmod", "sh2hits-0.2.0.pkmod"]
    assert not (mods / "_retirados").exists()


def test_retirados_no_pisa_uno_que_ya_estaba(tmp_path):
    mods = tmp_path / "mods"
    mods.mkdir()
    (mods / "_retirados").mkdir()
    _pkmod(mods / "_retirados" / "sh2hits-0.1.0.pkmod", "sh2hits", "0.1.0")
    _pkmod(mods / "sh2hits-0.1.0.pkmod", "sh2hits", "0.1.0")
    nuevo = _pkmod(mods / "sh2hits-0.2.0.pkmod", "sh2hits", "0.2.0")
    retirados = A.retirar_pkmods_del_mismo_id(str(mods), "sh2hits", conservar=nuevo)
    assert retirados[0]["destino"].endswith("sh2hits-0.1.0-2.pkmod")
    assert sorted(p.name for p in (mods / "_retirados").glob("*.pkmod")) == [
        "sh2hits-0.1.0-2.pkmod", "sh2hits-0.1.0.pkmod"]


class _ColaFalsa:
    def __init__(self):
        self.q = queue.Queue()

    def put(self, item):
        self.q.put(item)

    def get_nowait(self):
        return self.q.get_nowait()


def _app_construir():
    """Objeto mínimo para llamar al método real _tarea_construir sin Tk."""
    app = object.__new__(A.MixtapeApp)
    app.cola = _ColaFalsa()
    app._avance = A.Avance(0)
    return app


def _snap(mod_id, version):
    return {"romfs": "C:/no/usado", "discos": [], "retirar": [],
            "mod": {"id": mod_id, "name": "Pack", "version": version,
                    "authors": ["Edu"], "descripcion": ""}}


def _construir(app, snap, out_dir, directo, monkeypatch, tmp_path):
    """Ejecuta _tarea_construir con un compilador falso que escribe el zip."""
    monkeypatch.setattr(A, "PROY_DIR", str(tmp_path / "proyectos"))
    monkeypatch.setattr(A, "BUILD_DIR", str(tmp_path / "build"))

    def compilar_falso(carpeta, romfs, out_d, **kw):
        os.makedirs(carpeta, exist_ok=True)
        with open(os.path.join(carpeta, "mod.toml"), "w", encoding="utf-8") as fh:
            fh.write('id = "%s"\nversion = "%s"\nname = "Pack"\n'
                     % (snap["mod"]["id"], snap["mod"]["version"]))
        os.makedirs(out_d, exist_ok=True)
        pkg = os.path.join(out_d, A.nombre_pkmod(snap["mod"]["id"],
                                                  snap["mod"]["version"]))
        _pkmod(pkg, snap["mod"]["id"], snap["mod"]["version"])
        return {"package": pkg}

    monkeypatch.setattr(nucleo, "compilar_pkmod", compilar_falso)
    monkeypatch.setattr(nucleo, "construir",
                        lambda romfs, discos, carpeta, **kw: os.makedirs(carpeta, exist_ok=True))
    app._tarea_construir(snap, str(out_dir), directo)
    while True:
        try:
            tipo, dato = app.cola.get_nowait()
        except queue.Empty:
            break
        if tipo == "construido":
            return dato
    raise AssertionError("no llegó el evento construido")


def test_construir_v1_y_luego_v2_deja_solo_v2_en_mods(tmp_path, monkeypatch):
    mods = tmp_path / "mods"
    mods.mkdir()
    app = _app_construir()
    d1 = _construir(app, _snap("sh2hits", "0.1.0"), mods, True, monkeypatch, tmp_path)
    assert d1["retirados"] == []
    assert (mods / "sh2hits-0.1.0.pkmod").is_file()
    d2 = _construir(app, _snap("sh2hits", "0.2.0"), mods, True, monkeypatch, tmp_path)
    assert [r["version"] for r in d2["retirados"]] == ["0.1.0"]
    assert sorted(p.name for p in mods.glob("*.pkmod")) == ["sh2hits-0.2.0.pkmod"]
    assert (mods / "_retirados" / "sh2hits-0.1.0.pkmod").is_file()


def test_destino_otra_carpeta_no_toca_mods(tmp_path, monkeypatch):
    mods = tmp_path / "mods"
    mods.mkdir()
    viejo = _pkmod(mods / "sh2hits-0.1.0.pkmod", "sh2hits", "0.1.0")
    app = _app_construir()
    otro = tmp_path / "otro"
    d = _construir(app, _snap("sh2hits", "0.2.0"), otro, False, monkeypatch, tmp_path)
    assert d["retirados"] == []
    assert d["directo"] is False
    assert os.path.isfile(viejo)
    assert not (mods / "_retirados").exists()
    assert sorted(p.name for p in mods.glob("*.pkmod")) == ["sh2hits-0.1.0.pkmod"]
    assert (otro / "sh2hits-0.2.0.pkmod").is_file()


def test_construir_en_mods_no_toca_otros_ids(tmp_path, monkeypatch):
    mods = tmp_path / "mods"
    mods.mkdir()
    _pkmod(mods / "ajeno-0.4.3.pkmod", "ajeno", "0.4.3")
    _pkmod(mods / "sh2hits-0.1.0.pkmod", "sh2hits", "0.1.0")
    app = _app_construir()
    _construir(app, _snap("sh2hits", "0.2.0"), mods, True, monkeypatch, tmp_path)
    assert sorted(p.name for p in mods.glob("*.pkmod")) == [
        "ajeno-0.4.3.pkmod", "sh2hits-0.2.0.pkmod"]
    assert (mods / "_retirados" / "sh2hits-0.1.0.pkmod").is_file()


def test_mensaje_pack_listo_dice_la_version_sustituida(monkeypatch):
    visto = {}
    monkeypatch.setattr(A.messagebox, "showinfo",
                        lambda titulo, cuerpo, **kw: visto.update(titulo=titulo, cuerpo=cuerpo))
    app = object.__new__(A.MixtapeApp)
    app.root = None
    app.pbar = type("W", (), {"configure": lambda self, **kw: None})()
    app.lbl_prog = type("W", (), {"configure": lambda self, **kw: None})()
    app.lbl_pct = type("W", (), {"configure": lambda self, **kw: None})()
    app._fin_ocupado = lambda *a, **kw: None
    app._recordar = lambda **kw: None
    app._refrescar_packs = lambda: None
    app.registros = []
    app._log = lambda msg, **kw: app.registros.append(msg)
    app._hecho_construir({
        "pkg": "C:/mods/sh2hits-0.2.0.pkmod", "bytes": 1234, "seg": 5.0,
        "directo": True, "id": "sh2hits", "version": "0.2.0",
        "retirados": [{"archivo": "sh2hits-0.1.0.pkmod", "id": "sh2hits",
                       "version": "0.1.0",
                       "destino": "C:/mods/_retirados/sh2hits-0.1.0.pkmod"}],
    })
    assert "sh2hits 0.1.0" in visto["cuerpo"]
    assert "sustituyó" in visto["cuerpo"]
    assert any("Pack listo" in r and "sh2hits 0.1.0" in r for r in app.registros)
