# ESTADO — ContentReForm

Se reescribe entero al cerrar cada sesión. Máximo 60 líneas. Un briefing es historia, no estado.
Cada cifra lleva su sello: [P: orden, fecha] medida · [NP: qué falta] no medida.

## Qué hay

- Repo `contentreform` (GitHub `BananaSoviet/contentreform`): port del kit de `pokopia-tools` `master`
  47f4144 —código y tests copiados tal cual, sin reescribir— más la medición de la base 3.0.0
  [P: `git log --oneline`, 18-dic]. Una rama `master`.
- Base del juego: **3.0.0** — dump `nup_dump/base/romfs` de la instalación de Recompia
  (`LD_C0_R.BIN` 281.570.304 B, 12.897 entradas, `pkp info` 0 problemas) [P: 18-dic].
- Dump 2.0.1a anterior: `updates/655360/romfs` (12.298 entradas); 3.0.0 mueve 599 entradas y
  cambia los índices de las tablas.

## Qué funciona hoy

- Contenedor y mods: 939 pasan / 40 saltan / 53 fallan + 5 errores contra 3.0.0 (152 s, `run-tests.py`
  con `PYTHONPATH=` y `PKP_ROMFS` al dump 3.0.0) [P: 18-dic]. Los 53+5 son de base 3.0.0: con 2.0.1a
  la misma suite da 992 / 40 / 5 / 0 [P: 18-dic].
  Causas: recuento de entradas (12.897 vs 12.298); `expect` md5 de los ejemplos (2.0.1a); geometría de
  tablas —ítems `#983` (4600×68) → `#1097` (6000×56), textos `#4636–#4653` (3001×32) → `#4905–#4922`
  (4000×32), `#40–#44` → `#44–#48` y tablas nuevas `#40–#43`—; catálogo `IDOK` (63 vs 2.043 nombres);
  `fdata` (85.189 vs 79.710); `anim` (18.114 vs 17.457); `scripts_mud` (374 vs 361 ficheros).
- Los 5 fallos propios del port: dos enlaces rotos de `docs/QUICKSTART.md` (`test_check_repo`),
  `test_estado::test_tsv_real_del_repo` (lee un TSV fuera de lista blanca),
  `test_parche::test_los_parches_del_repo_cargan` (lee `parches/`), y `test_mod_doctor` (lanza `pkp.py`,
  no portado).
- Apartado a `tests/archivo/` (no se recolecta): `test_mod_ejemplo_regalo.py`.
- Nada demostrado aún de punta a punta en el juego con base 3.0.0. [NP: demo `EditData`]

## Siguiente paso único

1. Registro multi-base 3.0.0: selector de base (nº de entradas/md5/versión), `tables.get()` consciente
   de base, campos de la fila de 56 B (`#1097`) y de la de 84 B (`#44`), tablas nuevas `#40–#43`, y
   re-baseline de tests y ejemplos a 3.0.0. Después: ejemplo `EditData` y `pkp mod try`.

## Gates abiertos

- Publicar release: la primera release de la base 3.0.0 espera firma del autor.
- Repo viejo `pokopia-tools` (local): archivo en solo lectura.
