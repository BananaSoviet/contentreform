"""H0 · invariante de no-daño (regla 18) en las DOS tablas: id 131 y fila 128.

Fallo de la ronda 3 (firma de Edu): el id 131 se escribió bien, pero el resto
de nombres se rompieron. Fallo de las rondas 2-4: el Detalle se escribió en la
fila 131 (nameIndex+3) y el juego lo lee en la fila 128 (nameIndex).

`informes/baya-atania/INFORME.md` §3 midió la cadena completa de un objeto
real (nameIndex 2281, Detalle en #4641 fila 2281) y fijó el mapeo:
  nombre → id = nameIndex + 3 (131)
  Detalle → fila = nameIndex     (128)

Este test congela los 3.001 ids de las 9 tablas de nombres y las 3.001 filas
de las 9 de descripción, con ventana de vecinos y los ids de la bolsa de Edu,
sobre el artefacto regenerado en build/t_16d2a355/romfs.

Solo lectura; si no hay contenedor derivado, se salta.
"""
from __future__ import annotations
import os, struct, sys

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (os.path.join(RAIZ, "build", "t_16d2a355"),
           os.path.join(RAIZ, "informes", "t_H0-PRUEBA-D", "probes"), RAIZ):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from construir_fila import pool_offsets, DESC                 # noqa: E402
from censo_atributos import read_index, unpack, pool_slots     # noqa: E402

ID = 131                 # fila del NOMBRE = nameIndex + 3
NAME_INDEX = 128         # fila del DETALLE = nameIndex (leído de #983 fila 49)
FILA_983 = 49
COUNT = 3001
DUMP = os.environ.get("PKP_ROMFS", "")
DERIV = os.path.join(RAIZ, "build", "t_16d2a355", "romfs")
hay = bool(DUMP) and all(os.path.isfile(os.path.join(DERIV, f))
                         for f in ("LI_C0_R.IDX", "LD_C0_R.BIN"))
VECINOS = [r for r in range(111, 152) if r not in (ID, NAME_INDEX)]  # 39 vecinos
BOLSA = [2916, 2925, 1356, 1339, 1631, 1799, 1404, 1375, 1414, 1483]


def _cargar(rom):
    idx = read_index(os.path.join(rom, "LI_C0_R.IDX"))
    data = open(os.path.join(rom, "LD_C0_R.BIN"), "rb").read()
    return idx, data


def _nombres(b):
    v, _, _ = pool_offsets(b, COUNT, 32, 6)
    return v


def _descs(b):
    v, _ = pool_slots(b, COUNT, 8, 0, False)
    return v


@pytest.fixture(scope="module")
def pares():
    if not hay:
        pytest.skip("sin contenedor derivado H0 en build/t_16d2a355/romfs")
    di, dd = _cargar(DUMP)
    ni, nd = _cargar(DERIV)
    return di, dd, ni, nd


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
@pytest.mark.parametrize("entrada", list(range(4645, 4654)))
def test_nombres_vecinos_no_rompidos(pares, entrada):
    """Regla 18, tabla de nombres: de los 3.001 ids SOLO el 131 puede cambiar."""
    di, dd, ni, nd = pares
    a, b = _nombres(unpack(dd, di[entrada], entrada)), _nombres(unpack(nd, ni[entrada], entrada))
    tocados = [r for r in range(4, COUNT + 1)
               if a[6*(r-4):6*(r-3)] != b[6*(r-4):6*(r-3)]]
    assert tocados == [ID], "entrada #%d: ids con nombre distinto %s" % (entrada, tocados[:20])
    for r in VECINOS + BOLSA:
        k = 6 * (r - 4)
        assert a[k:k+6] == b[k:k+6], "entrada #%d, id %d: vecino roto" % (entrada, r)


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
@pytest.mark.parametrize("entrada", list(range(4636, 4645)))
def test_descripcion_solo_fila_nameindex(pares, entrada):
    """Regla 18, tabla de descripciones: SOLO la fila 128 (nameIndex) cambia."""
    di, dd, ni, nd = pares
    a, b = _descs(unpack(dd, di[entrada], entrada)), _descs(unpack(nd, ni[entrada], entrada))
    tocados = [f for f in range(COUNT) if a[f] != b[f]]
    assert tocados == [NAME_INDEX], "entrada #%d: filas tocadas %s" % (entrada, tocados[:20])
    assert b[NAME_INDEX] and len(b[NAME_INDEX]) > 0, "Detalle vacío en #%d" % entrada
    # La fila que usaron las rondas 2-4 (nameIndex+3) sigue vacía: el error se fue.
    assert b[ID] == b"", "la fila %d sigue con el Detalle del error anterior" % ID
    for r in VECINOS + BOLSA:
        assert a[r] == b[r], "entrada #%d, fila %d: vecino roto" % (entrada, r)


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
def test_offsets_recalculados(pares):
    """El escritor debe recalcular los seis offsets: r>131 suman el total insertado."""
    di, dd, ni, nd = pares
    a, b = unpack(dd, di[4650], 4650), unpack(nd, ni[4650], 4650)
    total = 62  # es: 14 + 14 + 17 + 17, medido en construccion.json
    for r in (132, 500, 1310, 2889, 3000):
        va = struct.unpack_from("<6i", a, 64 + 32 * r)
        vb = struct.unpack_from("<6i", b, 64 + 32 * r)
        assert vb == tuple(v + total for v in va), (r, va, vb)


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
def test_entradas_no_tocadas_byte_a_byte(pares):
    di, dd, ni, nd = pares
    cambiadas = [e for e in range(len(di))
                 if unpack(dd, di[e], e) != unpack(nd, ni[e], e)]
    assert len(cambiadas) == 21, cambiadas
    assert 983 in cambiadas and 486 in cambiadas and 19 in cambiadas
    a, b = unpack(dd, di[983], 983), unpack(nd, ni[983], 983)
    assert a[64+68*3787:64+68*3788] == b[64+68*3787:64+68*3788]


# --- tests NUEVOS del mapeo fila = nameIndex --------------------------------

@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
def test_nameindex_de_la_fila_983_es_128(pares):
    """El mapeo se lee del dato, no se supone: +34=128 y nombre=+3=131."""
    di, dd, ni, nd = pares
    fila = unpack(nd, ni[983], 983)[64+68*FILA_983:64+68*(FILA_983+1)]
    name_index = struct.unpack_from("<H", fila, 34)[0]
    assert name_index == NAME_INDEX, name_index
    assert name_index + 3 == ID


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
def test_formula_inicio_rel_valida_para_la_fila_escrita(pares):
    """inicio_rel(f) = a - 8*(count-f) apunta al Detalle insertado en la fila 128."""
    di, dd, ni, nd = pares
    for entrada in range(4636, 4645):
        b = unpack(nd, ni[entrada], entrada)
        count = struct.unpack_from("<I", b, 0)[0]
        a, flag = struct.unpack_from("<II", b, 64 + 8 * NAME_INDEX)
        inicio = (64 + 8 * count) + (a - 8 * (count - NAME_INDEX))
        assert 0 <= inicio < len(b), (entrada, inicio)
        assert b[inicio:inicio + len(DESC)] == DESC, entrada
        assert flag == 1, (entrada, flag)


@pytest.mark.skipif(not hay, reason="sin contenedor derivado H0")
def test_detalle_no_vacio_en_las_9_lenguas_y_corchea_cierre(pares):
    """Las nueve lenguas tienen Detalle en 128 y el nombre conserva ♪...♪."""
    di, dd, ni, nd = pares
    corchea = b"\xe2\x99\xaa"
    for lang_n, lang_d in zip(range(4645, 4654), range(4636, 4645)):
        nb = unpack(nd, ni[lang_n], lang_n)
        vals, _, _ = pool_offsets(nb, COUNT, 32, 6)
        bloque = vals[6*(ID-4):6*(ID-3)]
        assert any(t for t in bloque), lang_n
        for t in bloque:
            assert not t or (t.count(corchea) == 2), (lang_n, t)
        assert _descs(unpack(nd, ni[lang_d], lang_d))[NAME_INDEX] == DESC, lang_d
