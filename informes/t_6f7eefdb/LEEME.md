# LEEME · t_6f7eefdb

Sondas y salidas de la tarjeta. Solo lectura del dump 3.0.0.

```bash
cd /c/Proyectos/dev/contentreform-kit
PY=.venv/Scripts/python.exe
$PY informes/t_6f7eefdb/sondas/s10_firma.py     > informes/t_6f7eefdb/out/s10-out.txt
$PY informes/t_6f7eefdb/sondas/s11_referentes.py > informes/t_6f7eefdb/out/s11-out.txt
$PY informes/t_6f7eefdb/sondas/s13_mapas.py     > informes/t_6f7eefdb/out/s13-out.txt
$PY informes/t_6f7eefdb/sondas/s14_verifica.py  > informes/t_6f7eefdb/out/s14-out.txt
$PY informes/t_6f7eefdb/sondas/s15_maestro.py   > informes/t_6f7eefdb/out/s15-out.txt
$PY -m pytest tests/test_censo300_specs.py -q
```

- `s10_firma.py` escribe `out/firma.json`; `s11_referentes.py` escribe `out/referentes_cand.json`; `s13_mapas.py` escribe `out/mapas.json`; `s15_maestro.py` genera `censo-bloques-3.0.0.tsv` y `out/s15-out.txt`.
- `s01`..`s07`, `s09` son exploratorias/descartadas (sus salidas grandes no se conservan; queda `blocks9.json`/`blocks9-out.txt` de `s02`/`s03`). `s08_muestras.py` escribe muestras con texto del juego en `build/t_6f7eefdb/` (fuera del repo).
- La ruta del romfs esta fijada en cada sonda (solo lectura).
