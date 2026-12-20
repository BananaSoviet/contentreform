"""Banco en lote 3.0.0 · invariante de no-dano en los nombres `#4919`.

El fallo que fija este test (Edu, Recompia, 19-dic, ronda 1): tras aplicar
`ejemplos/banco-lote-3.0.0`, el hueco 0 (fila 63, `nameIndex` 2963) salía con
el nombre «E prueba 2» —la cola de «Baya de prueba 2» del hueco 1— mientras el
hueco 1 salía bien. Causa: los seis `int32` de cada registro de 32 B de `#4919`
no son ordinales de bloque, son **punteros relativos a su propio campo**
(`offset = (64 + 32*r + 4*j) + int32_j`; medido con PokoHex
`GameItemDumper.cs` en 2.0.1a y comprobado en 3.0.0: los 3.996 registros
apuntan al inicio del chunk `6*(r-1)+j`). El escritor viejo sumaba el delta del
pool calculado en el ordinal equivocado (tres bloques por detrás) y el registro
2963 acababa apuntando 6 B dentro de «Baya de prueba 2».

El test exige, sobre una COPIA del contenedor 3.0.0:

* `#4919` se lee con `tables.parse_pool` antes y despues (pool parseable, mismo
  numero de slots, terminado en NUL);
* de los 4.000 bloques de 6 slots (ordinales `6*(id-4)`), SOLO cambian los ids
  declarados por el banco (2965, 2966 y 2282 por `text_ops`); el resto de
  bloques son identicos;
* los seis `int32` de cada registro `r` apuntan al inicio del mismo chunk
  `6*(r-1)+j` antes y despues (formula del juego `campo + int32`);
* traducidos con esa formula, los nombres de los 4.000 registros son los
  mismos salvo los tres declarados (registros 2279, 2962 y 2963); el hueco 0
  lee «Baya de prueba» y no la cola de «Baya de prueba 2»;
* una segunda pasada no cambia ni un byte: reaplicar sobre la copia ya parcheada
  lo rechaza la guarda `container_md5` sin escribir, y aplicar el banco sobre
  otra copia pristina da el mismo payload byte a byte.

Solo lee el dump; trabaja sobre copias en `tmp_path`. Ningun texto del juego se
imprime en la evidencia: solo ids, longitudes y offsets.
"""
from __future__ import annotations

import os
import shutil
import struct

import pytest

from pokopia import bases, paths, tables
from pokopia.container import read_container, unpack_entry
from pokopia.mod import apply_mod, load_mod

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EJEMPLO = os.path.join(RAIZ, "ejemplos", "banco-lote-3.0.0")
TABLA = 4919
DECLARADOS = (2282, 2965, 2966)

_B = bases.current()
HAY_DUMP = os.path.isfile(os.path.join(paths.configured_romfs(), paths.IDX_NAME))
pytestmark = pytest.mark.skipif(
    _B.name != "3.0.0" or not HAY_DUMP,
    reason="banco en lote re-baselinizado a 3.0.0 y necesita el dump de esa base")


def _copiar(romfs: str, destino: str) -> str:
    os.makedirs(destino, exist_ok=True)
    for nombre in (paths.BIN_NAME, paths.IDX_NAME):
        shutil.copy2(os.path.join(romfs, nombre), os.path.join(destino, nombre))
    return destino


def _payload(romfs: str, tabla: int = TABLA) -> bytes:
    entradas, datos = read_container(os.path.join(romfs, paths.IDX_NAME),
                                     os.path.join(romfs, paths.BIN_NAME))
    return unpack_entry(datos, entradas[tabla], index=tabla)


def _bloques(spec, slots: list[bytes]) -> dict[int, list[bytes]]:
    return {tid: tables.block_slots(spec, slots, tid)
            for tid in range(tables.TEXT_FIRST_ID, spec.count + 4)}


@pytest.fixture(scope="module")
def par(tmp_path_factory):
    """Copia pristina, copia aplicada y sus payloads de `#4919`."""
    if _B.name != "3.0.0" or not HAY_DUMP:
        pytest.skip("banco en lote re-baselinizado a 3.0.0 y necesita el dump")
    base = str(tmp_path_factory.mktemp("banco3"))
    romfs = paths.configured_romfs()
    copia = _copiar(romfs, os.path.join(base, "aplicada"))
    mod = load_mod(EJEMPLO)
    res = apply_mod(mod, copia, write=True, keep_backup=False)
    assert res["ok"], res["issues"]
    return {"raiz": romfs, "copia": copia, "res": res,
            "original": _payload(romfs), "aplicado": _payload(copia)}


def test_el_pool_sigue_siendo_parseable_y_con_los_mismos_slots(par):
    spec = tables.get(TABLA)
    assert spec is not None and spec.kind == "text" and spec.pool_start is not None
    slots_antes, term_antes = tables.parse_pool(spec, par["original"])
    slots_despues, term_despues = tables.parse_pool(spec, par["aplicado"])
    assert term_antes is True and term_despues is True
    assert len(slots_despues) == len(slots_antes) == 23995
    assert spec.count == 4000 and spec.stride == 32
    assert spec.pool_start == 128070


def test_solo_los_ids_declarados_cambian_de_texto(par):
    spec = tables.get(TABLA)
    slots_antes, _ = tables.parse_pool(spec, par["original"])
    slots_despues, _ = tables.parse_pool(spec, par["aplicado"])
    antes = _bloques(spec, slots_antes)
    despues = _bloques(spec, slots_despues)
    tocados = [tid for tid in antes if antes[tid] != despues[tid]]
    assert tocados == sorted(DECLARADOS), (
        "ids con bloque de texto distinto: %d (esperados %s)"
        % (len(tocados), list(DECLARADOS)))
    for tid in DECLARADOS:
        assert any(despues[tid]), "el id declarado %d quedo vacio" % tid
    # El delta del pool es exactamente la suma de los cambios de largo.
    delta = sum(len(s) + 1 for s in slots_despues) \
        - sum(len(s) + 1 for s in slots_antes)
    assert len(par["aplicado"]) - len(par["original"]) == delta == 140


def _inicios(slots: list[bytes], spec) -> list[int]:
    """Direccion absoluta del inicio de cada chunk del pool."""
    out, pos = [], spec.pool_start
    for s in slots:
        out.append(pos)
        pos += len(s) + 1
    return out


def _nombres_por_puntero(blob: bytes, count: int) -> dict[int, list[bytes]]:
    """Lee `#4919` como el juego: `campo + int32_j` -> cadena hasta el NUL."""
    out: dict[int, list[bytes]] = {}
    for r in range(count):
        campo = 64 + 32 * r
        ints = struct.unpack_from("<6i", blob, campo)
        fila = []
        for j in range(6):
            p = campo + 4 * j + ints[j]
            assert 0 <= p < len(blob), (r, j, p)
            fin = blob.find(b"\x00", p)
            assert fin >= 0, (r, j, p)
            fila.append(blob[p:fin])
        out[r] = fila
    return out


def test_los_punteros_de_cada_registro_caen_en_el_mismo_texto(par):
    """Invariante de canon 18 §2 con la formula del juego (PokoHex):
    `(64 + 32*r + 4*j) + int32_j` = inicio del chunk `6*(r-1)+j`."""
    spec = tables.get(TABLA)
    slots_antes, _ = tables.parse_pool(spec, par["original"])
    slots_despues, _ = tables.parse_pool(spec, par["aplicado"])
    ini_antes = _inicios(slots_antes, spec)
    ini_despues = _inicios(slots_despues, spec)
    assert len(ini_antes) == len(ini_despues) == 23995
    for r in range(spec.count):
        campo = 64 + 32 * r
        v0 = struct.unpack_from("<6i", par["original"], campo)
        v1 = struct.unpack_from("<6i", par["aplicado"], campo)
        # los 8 B tras los seis int32 no son offsets y no deben cambiar
        assert par["original"][campo + 24:campo + 32] == \
            par["aplicado"][campo + 24:campo + 32]
        if r == 0:
            # la fila 0 apunta a los 6 B de separacion antes del pool
            assert v1 == v0
            continue
        for j in range(6):
            o = 6 * (r - 1) + j
            assert campo + 4 * j + v0[j] == ini_antes[o], (r, j, "antes")
            assert campo + 4 * j + v1[j] == ini_despues[o], (r, j, "despues")
    antes = _nombres_por_puntero(par["original"], spec.count)
    despues = _nombres_por_puntero(par["aplicado"], spec.count)
    distintos = [r for r in range(spec.count) if antes[r] != despues[r]]
    assert distintos == [2279, 2962, 2963], distintos
    # Del hueco 2 (`text_ops` Append) solo cambia el sufijo; los nombres del
    # juego no se imprimen, se mide la longitud y el sufijo.
    sufijo = " \u266a".encode("utf-8")
    for k in (0, 2, 3, 5):
        assert antes[2279][k] and despues[2279][k] == antes[2279][k] + sufijo
        assert len(despues[2279][k]) - len(antes[2279][k]) == len(sufijo)
    for k in (1, 4):
        assert antes[2279][k] == despues[2279][k]


def test_hueco_0_y_1_no_leen_la_cola_de_otro_nombre(par):
    """El sintoma de la ronda 1: hueco 0 (fila 63 -> nameIndex 2963) leia
    «E prueba 2», cola de «Baya de prueba 2» del hueco 1 (fila 64 -> 2962)."""
    spec = tables.get(TABLA)
    items = _payload(par["copia"], _B.item_table)
    despues = _nombres_por_puntero(par["aplicado"], spec.count)
    name_index = {}
    for fila in (61, 63, 64):
        at = 64 + fila * _B.item_stride + 34
        name_index[fila] = struct.unpack_from("<H", items, at)[0]
    assert name_index[63] == 2963, name_index
    assert name_index[64] == 2962, name_index
    assert name_index[61] == 2279, name_index
    # El juego lee el registro nameIndex directamente (`field = 64 + 32*ni`).
    assert despues[2963][0] == b"Baya de prueba"
    assert despues[2962][0] == b"Baya de prueba 2"
    assert despues[2963][0] != despues[2962][0]
    assert not despues[2963][0].startswith(b"e prueba")
    assert despues[2963][2] == b"Bayas de prueba"
    assert despues[2962][2] == b"Bayas de prueba 2"


def test_segunda_pasada_no_cambia_ni_un_byte(par, tmp_path):
    """Reaplicar sobre la copia parcheada se rechaza sin escribir, y aplicar
    sobre otra copia pristina da el mismo `#4919` byte a byte."""
    antes = paths.container_md5(paths.Container(par["copia"],
                                                os.path.join(par["copia"], paths.IDX_NAME),
                                                os.path.join(par["copia"], paths.BIN_NAME)))
    mod = load_mod(EJEMPLO)
    res2 = apply_mod(mod, par["copia"], write=True, keep_backup=False)
    assert not res2["ok"] and not res2["written"]
    despues = paths.container_md5(paths.Container(par["copia"],
                                                  os.path.join(par["copia"], paths.IDX_NAME),
                                                  os.path.join(par["copia"], paths.BIN_NAME)))
    assert despues == antes

    otra = _copiar(par["raiz"], str(tmp_path / "otra"))
    mod3 = load_mod(EJEMPLO)
    res3 = apply_mod(mod3, otra, write=True, keep_backup=False)
    assert res3["ok"], res3["issues"]
    assert _payload(otra) == par["aplicado"]
    assert res3["md5_after"] == par["res"]["md5_after"]
