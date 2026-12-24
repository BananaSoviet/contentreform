# LEEME · t_ffcf9966

Sondas y salidas de la tarjeta (referentes de los bloques `textpool` sin referente, censo 3.0.0). Solo lectura del dump.

```bash
cd /c/Proyectos/dev/contentreform-kit
PY=.venv/Scripts/python.exe
for p in p19_cifras p20_literal p21_verifica_guion p22_control p23_estado_p3 p24_composicion; do
  $PY informes/t_ffcf9966/sondas/$p.py
done
$PY -m pytest tests/test_censo300_specs.py -q
$PY run-tests.py
```

- Todas las sondas fijan el romfs de solo lectura en `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` y el TSV de partida en `informes/t_6f7eefdb/censo-bloques-3.0.0.tsv`.
- `p01`–`p18` son exploratorias (barrido de tablas de 16 B/fila, blobs con secuencias de ids, campos de tablas conocidas, `#1180`, candidatos). Sus salidas están en `out/`; `out/p06.json` (19 MB de hits de blobs) se borró por tamaño: se regenera con `p06_ids_en_blobs.py`.
- `p19_cifras.py` imprime el volcado de `#1706` y los pares de la serie de guion por estado original (`out/p19.txt`).
- `p20_literal.py` deja en `out/unicos.json` los 48 pares con un único máximo (antes de excluir 3528 por el control).
- `p21_verifica_guion.py` comprueba contra el dump: filas 1–3 de `#1706`, `+4 = tabla − 1378` en todas las filas, J guardado, count igual, y los negativos (0 campos con el conjunto de filas con texto, 0 con el id del bloque) (`out/p21.txt`).
- `p22_control.py` mide el control de permutación (40 máscaras barajadas por par); identifica 3528 (N=14, todas con texto) como no discriminable.
- `p23_estado_p3.py` calcula los estados tras el pase 3 y escribe `censo-bloques-referentes.tsv` (298 filas; columna `estado_p3` y columna `raw_bloque` con los B raw del bloque, tomados de `informes/t_6f7eefdb/censo-bloques-3.0.0.tsv`).
- `p24_composicion.py` imprime la composición de los 174 `sin_referente` por familia (bloques y B raw) tras el pase 3, la lista de los 11 bloques que salieron y comprueba la suma de los 283 bloques con idioma contra 40.188.912 B (`out/p24.txt`).
- No se escribe en el dump ni en el vault; no hay texto del juego en el repo.
