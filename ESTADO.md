# ESTADO — ContentReForm

Se reescribe entero al cerrar cada sesión. Máximo 60 líneas. Un briefing es historia, no estado.
Cada cifra lleva su sello: [P: orden, fecha] medida · [NP: qué falta] no medida.

## Qué hay

- Repo nuevo `contentreform-kit`: port del kit de `pokopia-tools` `master` 47f4144 (código y tests
  copiados tal cual, sin reescribir). Commit: `v1` en `master` (hash con `git log -1 --format=%h`;
  el hash no cabe en su propio commit) [P: 18-dic].
- Base del juego: dump 3.0.0 en `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
  (LD 281.570.304 B, 12.897 entradas, `pkp info` 0 problemas) [P: 18-dic].
- Dump 2.0.1a anterior: `C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs` (12.298 entradas).

## Qué funciona hoy

- Contenedor y mods: 939 pasan / 40 saltan / 53 fallan + 5 errores contra 3.0.0 (152 s, `run-tests.py`
  con `PYTHONPATH=` y `PKP_ROMFS` al dump 3.0.0) [P: 18-dic].
  Los 53 fallos + 5 errores son de base 3.0.0, no del port: con 2.0.1a la misma suite da
  992 pasan / 40 saltan / 5 fallan / 0 errores [P: 18-dic]. Causas: recuento de entradas (12.897 vs
  12.298), `expect` md5 de los ejemplos (anclados a 2.0.1a), geometría de `#983` y de las tablas de
  texto (`#4645`/`#4649`/`#1910`), catálogo `IDOK` (63 nombres vs 2.043), `fdata` (85.189 vs 79.710),
  `anim` (18.114 vs 17.457), `scripts_mud` (374 vs 361 ficheros).
- Los 5 fallos que sí son del port: `docs/QUICKSTART.md` enlaza a `GLOSSARY.md` y a un ancla del README
  nuevo (2 de `test_check_repo`), `test_estado::test_tsv_real_del_repo` (lee `docs/ESTADO-VEHICULOS.tsv`)
  y `test_parche::test_los_parches_del_repo_cargan` (lee `parches/`), ambos fuera de la lista blanca, y
  `test_mod_doctor::test_cli_status_y_doctor_con_el_almacen_en_otra_unidad` (lanza `pkp.py`, excluido).
- Apartado a `tests/archivo/` (no se recolecta): `test_mod_ejemplo_regalo.py` — lee
  `mods/mod-ejemplo-regalo/`, que no viaja [P: 18-dic].
- Nada demostrado todavía de punta a punta en el juego con base 3.0.0. [NP: demo `EditData`].

## Siguiente paso único

1. Medir en 3.0.0 la geometría de `#983` (`count` 31 vs 4.600) y de las tablas de texto
   (`#4645`, `#4649`, `#1910`): es lo que bloquea `pkp mod try` / `EditData` (t_89109161) y los 53 fallos.

## Gates abiertos

- Publicar: repo público `contentreform-kit` en GitHub y primer push — espera firma del autor.
- Repo viejo `pokopia-tools`: se queda de archivo en solo lectura.
