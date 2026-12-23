# LEEME · t_6f7eefdb

Sondas y salidas de la tarjeta. Solo lectura del dump 3.0.0.

## Pase 1 (firma de contenido y referente; commit 852b59a)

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

## Pase 2 (búsqueda en la comunidad y catálogo por contenido)

El catálogo comunitario no se guarda en el repo. Se baja antes de s16 en `build/t_6f7eefdb/comunidad/` (fuera del repo, `build` → `D:/Proyectos-build/contentreform-kit-build`):

```bash
B=/d/Proyectos-build/contentreform-kit-build/t_6f7eefdb/comunidad
mkdir -p "$B" && cd "$B"
gh api repos/ChicoEevee/PokopiaTexts/tarball/main > pokopia-texts.tar.gz   # commit 4941282, 2026-12-10
sha256sum pokopia-texts.tar.gz   # 65dbe035bff265781427cd5e8607c69d237afcf702c6c43eb9757bc1bb6dbbc8
tar xzf pokopia-texts.tar.gz     # -> ChicoEevee-PokopiaTexts-4941282/{all,de,en,es,fr,it,ja,ko,zh-Hans,zh-Hant}/
gh api repos/berichan/PokoHex/tarball/main > pokohex-main.tar.gz          # commit 2de3651
mkdir -p pokohex-main && tar xzf pokohex-main.tar.gz -C pokohex-main
```

Después, desde el kit:

```bash
cd /c/Proyectos/dev/contentreform-kit
PY=.venv/Scripts/python.exe
bash informes/t_6f7eefdb/sondas/s17_busqueda.sh > informes/t_6f7eefdb/out/s17-busqueda-comunidad-out.txt 2>&1
$PY informes/t_6f7eefdb/sondas/s16_comunidad.py > informes/t_6f7eefdb/out/s16-comunidad-out.txt 2>&1
$PY -m pytest tests/test_censo300_specs.py -q
```

- `s17_busqueda.sh` recorre las referencias locales (`pokopia-f2/taller/refs`, `pokohex`, etc.), PokoHex `main` y los repos de la comunidad, y deja la salida literal de comandos y rutas.
- `s16_comunidad.py` cruza los 298 bloques con el catálogo por igualdad de texto en la misma fila y en los 9 idiomas; escribe `catalogo-comunidad-3.0.0.tsv` y `out/s16-comunidad-out.txt`. La ruta del catálogo (`CAT`) está fijada en la sonda.
- La ruta del romfs está fijada en cada sonda (solo lectura): `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`.
