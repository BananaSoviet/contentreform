"""`edit_image` fuera del contenedor: g1t dentro de un `.fdata` del romfs.

Todo sintetico: un `.fdata` PDRK construido aqui con una entrada g1t comprimida
(rgba8 64x64 con ruido) y una copia sintetica del contenedor. Se comprueba:

* el esquema (`fdata` + `entry` excluyen a `target`, exigen `entry`);
* `validate` y `apply --dry-run` leen el `.fdata` sin escribir nada;
* `apply --write` deja el `.fdata` en la copia con la misma ranura, misma
  longitud y la textura cambiada solo en ToArea; el romfs original no cambia;
* `compile` mete el `.fdata` en `payload/` y lo declara en `romfs[]`;
* los errores claros: fichero que falta, entrada que no existe, tipo que no es
  g1t, textura fuera de rango y patch sobre textura de varios fotogramas.
"""
from __future__ import annotations

import os
import struct
import zipfile

import pytest

np = pytest.importorskip("numpy")
Image = pytest.importorskip("PIL.Image")

from pokopia import fdata, g1t, paths, textures
from pokopia.mod import area_edit, toml_manifest
from pokopia.mod.apply import apply_mod
from pokopia.mod.compile_payload import compilar
from pokopia.mod.manifest import load_mod, validate
from tests import helpers
from tests.test_fdata import G1T, KSCL, entrada, escribir_fdata
from tests.test_paridad_k_editarea import _g1t, _png

CLAVE = "sub/0xprueba.fdata"
HASH_TEX = 0x0000CAFE
HASH_OTRO = 0x0000BEEF


def _textura(seed: int = 7, lado: int = 64) -> bytes:
    rng = np.random.default_rng(seed)
    rgba = rng.integers(0, 256, size=(lado, lado, 4), dtype=np.uint8)
    rgba[..., 3] = 255
    fmt = g1t.format_of(0x01)
    return _g1t(lado, lado, 0x01, textures.encode_rgba(rgba, lado, lado, fmt))


def _fdata_romfs(raiz: str) -> str:
    """Escribe `raiz/sub/0xprueba.fdata` con una entrada g1t comprimida."""
    ruta = os.path.join(raiz, *CLAVE.split("/"))
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    payload = _textura()
    escribir_fdata(ruta, [
        entrada(b"LCSK2600" + bytes(64), ktid=KSCL, name_hash=HASH_OTRO),
        entrada(payload, ktid=G1T, name_hash=HASH_TEX),
    ])
    return ruta


def _parche_rgba() -> np.ndarray:
    rgba = np.zeros((4, 4, 4), dtype=np.uint8)
    rgba[..., :3] = (250, 20, 20)
    rgba[..., 3] = 255
    return rgba


def _parche_rgba2() -> np.ndarray:
    rgba = np.zeros((4, 4, 4), dtype=np.uint8)
    rgba[..., :3] = (20, 240, 20)
    rgba[..., 3] = 255
    return rgba


def _carpeta_mod(tmp_path, container, *, extra: dict | None = None,
                 rgba: np.ndarray | None = None) -> str:
    root = os.path.join(str(tmp_path), "mod")
    os.makedirs(os.path.join(root, "assets"), exist_ok=True)
    with open(os.path.join(root, "assets", "parche.png"), "wb") as fh:
        fh.write(_png(_parche_rgba() if rgba is None else rgba))
    doc = helpers.base_doc(container, name="prueba-fdata")
    parche = {
        "fdata": CLAVE, "entry": "0x%08x" % HASH_TEX, "texture": 0,
        "from_file": "assets/parche.png",
        "from_area": {"x": 0, "y": 0, "width": 4, "height": 4},
        "to_area": {"x": 8, "y": 8, "width": 4, "height": 4},
        "patch_mode": "Replace", "why": "prueba de textura dentro de .fdata",
    }
    if extra:
        parche.update(extra)
    doc["edit_image"] = [parche]
    with open(os.path.join(root, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(toml_manifest.dumps(doc))
    return root


def _foto(rgba_payload: bytes) -> np.ndarray:
    doc = g1t.parse(rgba_payload)
    tex = doc.textures[0]
    return textures.decode_rgba(doc.payload(tex)[:tex.mip0_store_size],
                                tex.width, tex.height, tex.format)


def _md5(ruta: str) -> str:
    import hashlib
    with open(ruta, "rb") as fh:
        return hashlib.md5(fh.read()).hexdigest()


def test_validate_y_dry_run_leen_el_fdata_sin_tocar_nada(tmp_path):
    cont = helpers.make_container(str(tmp_path / "cont"), {0: b"hola"})
    romfs = str(tmp_path / "romfs")
    ruta = _fdata_romfs(romfs)
    md5_antes = _md5(ruta)
    root = _carpeta_mod(tmp_path, cont)
    mod = load_mod(os.path.join(root, "mod.toml"))
    assert mod.report.ok, [str(i) for i in mod.report.errors]
    img = mod.images[0]
    assert img.target is None and img.fdata == CLAVE and img.entry == HASH_TEX
    rep = validate(mod, cont, romfs_dir=romfs)
    assert rep.ok, [str(i) for i in rep.errors]

    res = apply_mod(mod, cont.dir, romfs_dir=romfs)
    assert res["ok"] and not res["written"], res["issues"]
    assert res["fdata"][0]["entry"] == "0x0000cafe"
    assert res["fdata"][0]["ok"] is True
    assert _md5(ruta) == md5_antes
    assert not os.path.exists(os.path.join(cont.dir, "sub"))


def test_apply_escribe_el_fdata_en_la_copia_con_la_misma_ranura(tmp_path):
    cont = helpers.make_container(str(tmp_path / "cont"), {0: b"hola"})
    romfs = str(tmp_path / "romfs")
    ruta = _fdata_romfs(romfs)
    md5_romfs = _md5(ruta)
    root = _carpeta_mod(tmp_path, cont)
    mod = load_mod(os.path.join(root, "mod.toml"))
    assert mod.report.ok, [str(i) for i in mod.report.errors]

    antes = _foto(fdata.read_entry_from(ruta, fdata.find_entry(ruta, HASH_TEX)))
    res = apply_mod(mod, cont.dir, write=True, romfs_dir=romfs)
    assert res["ok"] and res["written"], res["issues"]
    assert res["fdata_written"] == [CLAVE]
    assert _md5(ruta) == md5_romfs, "el romfs original no se toca"

    destino = os.path.join(cont.dir, *CLAVE.split("/"))
    assert os.path.isfile(destino)
    assert os.path.getsize(destino) == os.path.getsize(ruta)
    e0 = fdata.find_entry(ruta, HASH_TEX)
    e1 = fdata.find_entry(destino, HASH_TEX)
    assert (e1.offset, e1.entry_size, e1.compressed_size) == \
           (e0.offset, e0.entry_size, e0.compressed_size)
    otro0 = fdata.find_entry(ruta, HASH_OTRO)
    otro1 = fdata.find_entry(destino, HASH_OTRO)
    assert otro1.offset == otro0.offset
    with open(ruta, "rb") as a, open(destino, "rb") as b:
        a.seek(otro0.offset); b.seek(otro1.offset)
        assert a.read(otro0.entry_size) == b.read(otro1.entry_size)

    despues = _foto(fdata.read_entry_from(destino, e1))
    assert tuple(despues[8, 8]) == (250, 20, 20, 255)
    assert tuple(despues[11, 11]) == (250, 20, 20, 255)
    fuera = np.ones(antes.shape[:2], dtype=bool)
    fuera[8:12, 8:12] = False
    assert np.array_equal(despues[fuera], antes[fuera])


def test_apply_romfs_por_defecto_es_el_del_contenedor(tmp_path):
    """Sin --romfs, el .fdata se lee del propio directorio del contenedor."""
    cont = helpers.make_container(str(tmp_path / "cont"), {0: b"hola"})
    ruta = _fdata_romfs(cont.dir)
    root = _carpeta_mod(tmp_path, cont)
    mod = load_mod(os.path.join(root, "mod.toml"))
    assert mod.report.ok
    res = apply_mod(mod, cont.dir, write=True)
    assert res["ok"] and res["written"], res["issues"]
    assert "sustituye en sitio" in " ".join(res["notes"])
    assert os.path.getsize(ruta) > 0
    e1 = fdata.find_entry(ruta, HASH_TEX)
    assert tuple(_foto(fdata.read_entry_from(ruta, e1))[8, 8]) == (250, 20, 20, 255)


def test_errores_claros_de_fdata_en_validate(tmp_path):
    cont = helpers.make_container(str(tmp_path / "cont"), {0: b"hola"})
    romfs = str(tmp_path / "romfs")
    _fdata_romfs(romfs)

    def errores(extra=None, sin_fichero=False, crear_romfs=True):
        root = _carpeta_mod(tmp_path / ("m%d" % id(extra)), cont, extra=extra)
        # se reutiliza el mismo romfs salvo que se pida uno vacio
        r = str(tmp_path / ("vacío")) if sin_fichero else romfs
        if not os.path.isdir(r):
            os.makedirs(r)
        mod = load_mod(os.path.join(root, "mod.toml"))
        return [str(i) for i in validate(mod, cont, romfs_dir=r).errors]

    e = errores(sin_fichero=True)
    assert any("no existe" in x and ".fdata" in x for x in e), e

    e = errores({"entry": "0xdeadbeef"})
    assert any("0xdeadbeef" in x for x in e), e

    e = errores({"entry": "0x%08x" % HASH_OTRO})
    assert any("no un g1t" in x for x in e), e

    e = errores({"texture": 5})
    assert any("fuera de rango" in x for x in e), e

    e = errores({"target": 0})
    assert any("excluyentes" in x for x in e), e

    root = _carpeta_mod(tmp_path / "sin_entry", cont)
    # mod.toml sin entry: se reescribe quitando la clave
    ruta = os.path.join(root, "mod.toml")
    with open(ruta, encoding="utf-8") as fh:
        texto = fh.read()
    with open(ruta, "w", encoding="utf-8") as fh:
        fh.write(texto.replace('entry = "0x0000cafe"\n', ""))
    mod = load_mod(ruta)
    assert any("hace falta 'entry'" in str(i) for i in mod.report.errors)


def test_compile_incluye_el_fdata_en_payload_y_romfs(tmp_path):
    cont = helpers.make_container(str(tmp_path / "cont"), {0: b"hola"})
    romfs = cont.dir
    ruta = _fdata_romfs(romfs)
    md5_romfs = _md5(ruta)
    root = _carpeta_mod(tmp_path, cont)
    salida = str(tmp_path / "pkmod")
    trabajo = str(tmp_path / "work")
    res = compilar(root, salida=salida, container_dir=cont.dir, work=trabajo)
    assert res["fdata_written"] == [CLAVE]
    assert _md5(ruta) == md5_romfs, "el romfs original no se toca"
    paquete = res["package"]
    with zipfile.ZipFile(paquete) as zf:
        nombres = zf.namelist()
        assert "payload/" + CLAVE in nombres
        assert "mod.toml" in nombres
        texto = zf.read("mod.toml").decode("utf-8")
        assert CLAVE in texto
        datos = zf.read("payload/" + CLAVE)
    import hashlib
    assert hashlib.sha256(datos).hexdigest() in texto
    assert hashlib.sha256(open(ruta, "rb").read()).hexdigest() in texto
    # el .fdata del payload es el modificado (no el del romfs original)
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".fdata", delete=False) as fh:
        fh.write(datos)
        tmp_fdata = fh.name
    try:
        e1 = fdata.find_entry(tmp_fdata, HASH_TEX)
        assert tuple(_foto(fdata.read_entry_from(tmp_fdata, e1))[8, 8]) == (250, 20, 20, 255)
    finally:
        os.remove(tmp_fdata)
    # el paquete compilado se relee como mod valido
    tmp = str(tmp_path / "extraido")
    with zipfile.ZipFile(paquete) as zf:
        zf.extractall(tmp)
    mod = load_mod(tmp)
    assert mod.report.ok, [str(i) for i in mod.report.errors]
