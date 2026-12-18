"""La denylist vacía o ausente ya no es «contenido no comprobado».

Lista con términos: comportamiento anterior intacto (ERROR por término).
El término de prueba es inventado: ningún contenido del juego en el repo.
"""

from __future__ import annotations

from pathlib import Path

from tools import verificar_informe as vi

PALABRA_INVENTADA = "palabrainventada574bf"
SELLO_ESPERADO = (
    "denylist vacía: sin restricciones declaradas; Edu terminó el juego el 20-nov-2026"
)


def _informe_y_lista(tmp_path: Path, monkeypatch, contenido_lista: str | None,
                     texto_informe: str) -> Path:
    informe = tmp_path / "informe.md"
    informe.write_text(texto_informe, encoding="utf-8")
    lista = tmp_path / "palabras-no-permitidas.txt"
    if contenido_lista is not None:
        lista.write_text(contenido_lista, encoding="utf-8")
    monkeypatch.setattr(
        vi, "ruta_lista", lambda _doc: lista if contenido_lista is not None else None)
    return informe


def test_lista_vacia_es_sin_restricciones_y_exit_cero(
        tmp_path: Path, monkeypatch, capsys):
    informe = _informe_y_lista(
        tmp_path, monkeypatch, "", "## Sección\n\nUna cifra: 78 tests.\n")

    codigo = vi.main([str(informe)])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert vi.SELLO_SIN_RESTRICCIONES == SELLO_ESPERADO
    assert SELLO_ESPERADO in salida
    assert "AVISO GLOBAL" not in salida
    assert "NO se ha comprobado" not in salida
    assert "no verificado" not in salida


def test_lista_ausente_tiene_el_mismo_criterio_que_vacia(
        tmp_path: Path, monkeypatch, capsys):
    informe = _informe_y_lista(
        tmp_path, monkeypatch, None, "## Sección\n\nUna cifra: 78 tests.\n")

    codigo = vi.main([str(informe)])
    salida = capsys.readouterr().out

    assert codigo == 0
    assert SELLO_ESPERADO in salida
    assert "AVISO GLOBAL" not in salida
    assert "NO se ha comprobado" not in salida


def test_lista_con_una_palabra_sigue_dando_error(
        tmp_path: Path, monkeypatch, capsys):
    informe = _informe_y_lista(
        tmp_path, monkeypatch, PALABRA_INVENTADA + "\n",
        "## Sección\n\nTexto limpio.\n\n" + PALABRA_INVENTADA + " aparece aquí.\n")

    codigo = vi.main([str(informe)])
    salida = capsys.readouterr().out

    assert codigo == 1
    assert "CONTENIDO PROHIBIDO" in salida
    assert "informe.md:5" in salida
    assert "AVISO GLOBAL" not in salida
    assert SELLO_ESPERADO not in salida
