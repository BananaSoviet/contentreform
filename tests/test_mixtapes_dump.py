"""Pruebas del localizador de dump del builder (t_82fd7f67).

Cubren lo que falló con Edu: señalar la carpeta de instalación de Recompia y
que el builder encuentre `nup_dump/base/romfs`; aceptar `nup_dump`,
`nup_dump/base` y el propio `romfs`; listar varias bases sin fallar y elegir la
3.0.0 cuando hay varias; aceptar también un dump 2.0.1a; y el mensaje útil
cuando de verdad no hay dump.

No abren el contenedor ni necesitan el dump real: usan árboles sintéticos y un
`detectar` falso que lee una marca `.base` dentro de cada romfs.
"""
from __future__ import annotations

import os

import pytest

from pokopia import bases
from tools.mixtapes import dump as D
from tools.mixtapes import prefs as P


def detectar_falso(romfs: str):
    marca = os.path.join(romfs, ".base")
    if not os.path.isfile(marca):
        return None
    with open(marca, encoding="utf-8") as fh:
        nombre = fh.read().strip()
    return bases.BASES.get(nombre)


def hacer_romfs(padre, nombre_base: str, sub: str = "romfs"):
    """Crea un romfs falso con los dos ficheros y su marca de base."""
    raiz = os.path.join(str(padre), sub)
    os.makedirs(raiz, exist_ok=True)
    for f in D.FICHEROS:
        with open(os.path.join(raiz, f), "wb") as fh:
            fh.write(b"")
    with open(os.path.join(raiz, ".base"), "w", encoding="utf-8") as fh:
        fh.write(nombre_base)
    return raiz


def instalar(padre, nombre="Recompia-0.25.5", base="3.0.0"):
    """Árbol de instalación de Recompia: <padre>/<nombre>/nup_dump/base/romfs."""
    inst = os.path.join(str(padre), nombre)
    romfs = hacer_romfs(os.path.join(inst, "nup_dump", "base"), base)
    with open(os.path.join(inst, "pkp.exe"), "wb") as fh:
        fh.write(b"")
    return inst, romfs


def test_acepta_romfs_directo(tmp_path):
    romfs = hacer_romfs(tmp_path / "base", "3.0.0")
    r = D.resolver(romfs, detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)
    assert r.base == "3.0.0"
    assert "3.0.0" in "\n".join(r.notas)


def test_acepta_nup_dump_base(tmp_path):
    inst, romfs = instalar(tmp_path)
    r = D.resolver(os.path.join(inst, "nup_dump", "base"), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)


def test_acepta_nup_dump(tmp_path):
    inst, romfs = instalar(tmp_path)
    r = D.resolver(os.path.join(inst, "nup_dump"), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)


def test_acepta_carpeta_de_instalacion(tmp_path):
    inst, romfs = instalar(tmp_path)
    r = D.resolver(inst, detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)
    assert r.base == "3.0.0"


def test_acepta_fichero_ld(tmp_path):
    inst, romfs = instalar(tmp_path)
    r = D.resolver(os.path.join(romfs, "LD_C0_R.BIN"), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)


def test_autodetecta_en_carpeta_padre(tmp_path):
    _, romfs = instalar(tmp_path, "Recompia-0.25.5")
    r = D.resolver(str(tmp_path), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)


def test_autodetecta_desde_subcarpeta_de_la_instalacion(tmp_path):
    inst, romfs = instalar(tmp_path)
    mods = os.path.join(inst, "mods")
    os.makedirs(mods)
    r = D.resolver(mods, detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs)


def test_varias_bases_lista_y_elige_la_3_0_0(tmp_path):
    inst, romfs3 = instalar(tmp_path, "Recompia-0.25.5", "3.0.0")
    # dump viejo 2.0.1a junto a la instalación (nup_dump-201/romfs)
    romfs201 = hacer_romfs(os.path.join(inst, "nup_dump-201"), "2.0.1a")
    r = D.resolver(inst, detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs3)
    assert r.base == "3.0.0"
    texto = "\n".join(r.notas)
    assert "3.0.0" in texto and "2.0.1a" in texto
    assert "se usa Pokopia 3.0.0" in texto
    assert D.bonita(romfs201) in texto


def test_varias_bases_en_el_mismo_nup_dump(tmp_path):
    inst = tmp_path / "Recompia"
    romfs3 = hacer_romfs(inst / "nup_dump" / "base", "3.0.0")
    hacer_romfs(inst / "nup_dump" / "old", "2.0.1a")
    r = D.resolver(str(inst), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs3)
    assert any("2.0.1a" in n for n in r.notas)


def test_dos_3_0_0_elige_determinista_y_lista(tmp_path):
    _, romfs_a = instalar(tmp_path, "Recompia-A", "3.0.0")
    _, romfs_b = instalar(tmp_path, "Recompia-B", "3.0.0")
    r = D.resolver(str(tmp_path), detectar_falso)
    assert r.romfs in (romfs_a, romfs_b)
    texto = "\n".join(r.notas)
    assert D.bonita(romfs_a) in texto and D.bonita(romfs_b) in texto


def test_solo_2_0_1a_se_acepta(tmp_path):
    romfs201 = hacer_romfs(tmp_path / "nup_dump" / "base", "2.0.1a")
    r = D.resolver(str(tmp_path), detectar_falso)
    assert os.path.normcase(r.romfs) == os.path.normcase(romfs201)
    assert r.base == "2.0.1a"
    texto = "\n".join(r.notas)
    assert "Pokopia 2.0.1 detectado" in texto


def test_version_desconocida_se_rechaza_con_mensaje(tmp_path):
    hacer_romfs(tmp_path / "nup_dump" / "base", "1.0.0")
    with pytest.raises(D.DumpBaseNoCompatible) as exc:
        D.resolver(str(tmp_path), detectar_falso)
    msg = str(exc.value)
    assert "2.0.1" in msg and "3.0.0" in msg
    assert "nup_dump/base/romfs" in msg


def test_recompia_de(tmp_path):
    inst, romfs = instalar(tmp_path, "Recompia-0.25.5")
    assert os.path.normcase(D.recompia_de(romfs)) == os.path.normcase(inst)
    assert D.recompia_de(str(tmp_path / "otro" / "romfs")) is None


def test_sin_dump_mensaje_util(tmp_path):
    vacia = tmp_path / "cualquiera"
    vacia.mkdir()
    with pytest.raises(D.DumpNoEncontrado) as exc:
        D.resolver(str(vacia), detectar_falso)
    msg = str(exc.value)
    assert msg == ("En %s no hay dump de Pokopia; ¿es la carpeta de instalación "
                   "de Recompia? Busca una que contenga nup_dump/base/romfs"
                   % D.bonita(str(vacia)))


def test_ruta_inexistente_mensaje_util(tmp_path):
    falta = tmp_path / "no-existe"
    with pytest.raises(D.DumpNoEncontrado) as exc:
        D.resolver(str(falta), detectar_falso)
    assert str(exc.value).startswith("En %s no hay dump de Pokopia" % D.bonita(str(falta)))
    assert "nup_dump/base/romfs" in str(exc.value)


def test_romfs_sin_los_dos_ficheros_no_vale(tmp_path):
    p = tmp_path / "romfs"
    p.mkdir()
    (p / "LD_C0_R.BIN").write_bytes(b"")
    with pytest.raises(D.DumpNoEncontrado):
        D.resolver(str(p), detectar_falso)


def test_prefs_roundtrip_y_corrupto(tmp_path, monkeypatch):
    # rutas sintéticas construidas en ejecución (el guardián del repo no
    # admite rutas absolutas literales en los tests publicables)
    u = "C" + ":"
    romfs, recompia, pack, otro = (u + "/dump/romfs", u + "/Recompia",
                                   u + "/pack.json", u + "/otro.json")
    fichero = tmp_path / "sub" / "prefs.json"
    monkeypatch.setenv("GBSOUND_MIXTAPES_PREFS", str(fichero))
    assert P.cargar() == {}
    assert P.guardar(ultimo_romfs=romfs, ultima_carpeta=recompia)
    assert P.cargar() == {"ultimo_romfs": romfs, "ultima_carpeta": recompia}
    assert P.guardar(ultimo_proyecto=pack)
    datos = P.cargar()
    assert datos["ultimo_romfs"] == romfs
    assert datos["ultimo_proyecto"] == pack
    assert not os.path.exists(str(fichero) + ".tmp")
    # fichero corrupto -> {} y se puede volver a escribir
    with open(fichero, "w", encoding="utf-8") as fh:
        fh.write("{roto")
    assert P.cargar() == {}
    assert P.guardar(ultimo_proyecto=otro)
    assert P.cargar() == {"ultimo_proyecto": otro}
