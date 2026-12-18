# Informe — t_d263c153 · Base 3.0.0: registro multi-base y re-baseline

Fecha: 18-dic-2026. Repo: `C:/Proyectos/dev/contentreform-kit` (`BananaSoviet/contentreform`, `master`).
Dumps (solo lectura): 3.0.0 `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`;
2.0.1a `C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs`.
Commits: `5430791` núcleo multi-base · `99f9873` · `8a23246` (`tables.get()` solo base activa) ·
`bde2cf8` (`estructuras` import diferido, build 3.0.0 aceptado) · `15a7da7` re-baseline de ejemplos
y tests sintéticos · commit final de este informe.

## Cómo reconoce el código cada base
- `pokopia/bases.py`: `BaseSpec` por base con huella numérica (entradas, tamaño IDX/BIN y md5) y
  geometría (items, textos, pools, tablas de lote). `match()` casa por (entradas, idx_size, bin_size)
  y desempata por md5; `identify(idx, bin)` y `detect_romfs(dir)` / `detect_env()` leen solo los
  ficheros del dump; una carpeta desconocida devuelve `None`. Sin rutas de máquina en el código.
- `bases.DEFAULT = "3.0.0"` (Recompia); si el dump es 2.0.1a, `detect_env()` activa 2.0.1a.
- `pokopia/tables/registry.py::activate(nombre)` reconstruye `TABLES` por base, mutando en sitio, y
  sincroniza `nombres` (`ITEM_TABLE`, `TEXT_TABLES`) y `estructuras` (`ITEM_TABLE`, `LOTE_TABLES`).
- `tables.get()` devuelve solo la tabla de la base activa; no busca en la otra base (`8a23246`).
- `pkp info --json` imprime `base` y sus huellas; `area_edit` acepta solo `bases.current().lote_tables`.

## Mapeo 2.0.1a → 3.0.0 (medido)
| 2.0.1a | 3.0.0 | cambio |
|---|---|---|
| contenedor 12.298 entradas, IDX 393.536 B, BIN 247.317.504 B | 12.897, 412.704 B, 281.570.304 B | índice y binario nuevos |
| `#983` items 64+4.600×68 v3 | `#1097` 64+6.000×56 v3 | fila = 2.0.1a sin los 12 B de +44..+55 |
| `#4636–#4644` desc 3.001×32, pool 96.096 | `#4905–#4913` 4.000×32, pool 128.064 | 9 idiomas |
| `#4645–#4653` nombres 3.001×32, pool 96.102 | `#4914–#4922` 4.000×32, pool 128.070 | 9 idiomas, `text_version=2` |
| `#40` piezas 64+4.096×80 | `#44` 64+4.096×84 | +5 B nuevos en +38..+42 |
| `#41` variaciones 4.096×16 v3 | `#45` 4.096×16 v3 | mismo tamaño |
| `#42` dimensiones 64+256×4 (255 en +0) | `#46` 64+256×4 (255) | igual |
| `#43` 64+4.096×8 | `#47` 64+4.096×8 | igual |
| `#44` aspecto 64+4.096×100 | `#48` 64+4.096×100 | igual |
| — | `#40–#43` nuevas | 64+256×4 · 64+32×16 · 64+256×4 · 64+64×4 |
| catálogo IDOK 2.043 nombres | **no identificado** | el IDOK mayor trae 63 nombres PC sin hashes |
| `fdata` 79.710 · `g1a` 17.457 · `kscl` 361 · `rdb` 60.722 | 85.189 · 18.114 · 374 · 65.017 | medido con `pkp fdata stat`, `scripts_mud`, `rdb_names` |

## Campos nuevos, con evidencia
- `#1097` fila 56 B: `[0:44]+[56:68]` de `#983`. 2.269/4.600 filas idénticas byte a byte bajo ese
  recorte; recortes alternativos dan 2/4.600 (`build/probe_campos4.py`). 4.302/4.600 conservan el
  `nameIndex` de +34 (`build/probe_campos5.py`). Único campo verificado: `nameIndex` u16 en +34
  (id de texto = nameIndex + 3). El resto, desconocido; `+16..+17` pasa a 0x270F en filas vacías.
- `#44` fila 84 B: `[0:38]` + 5 B nuevos `+38..+42` (valores 0/1/2) + `[38:79]` de `#40`; `+79` de
  2.0.1a (siempre 0) no se copia; 2.978/4.096 filas exactas, 1.446 con los 5 B nuevos no nulos
  (`build/probe_campos.py`). Semántica de +38..+42: **desconocida** (se nombran `new_38`..`new_42`,
  `confidence=inference`).
- `#40–#43` (nuevas): geometría medida por tamaño y `count` en +0 (256/32/256/64); semántica
  **desconocida**, sin campos inventados. `_records(..., confidence="inference")` con nota.
- Catálogo 3.0.0: `catalog.load()` falla claro (`catalog_names=0` en la BaseSpec) en vez de devolver
  la tabla de 63 nombres PC; barrido de todas las `.fdata`/`.file` de 10 kB–3 MB: 0 tramos de ≥30
  nombres. Los 5 tests que dependen del catálogo real se saltan declarado en 3.0.0.
- Cómo se lee y escribe: `docs/SPEC-ITEM-ROW.md` (nuevo).

## Suite (medida 18-dic, `PYTHONPATH=`, `PKP_ROMFS=<dump>`)
- 3.0.0: **999 passed, 54 skipped, 0 failed** (`build/suite_300_final.txt`, 173 s).
- 2.0.1a: **995 passed, 58 skipped, 0 failed** (`build/suite_201a_final.txt`, 184 s).
  (La diferencia de 4 tests son los ejemplos re-baselinizados a 3.0.0 + el selector: `tests/test_bases.py`.)
- Fallos del port resueltos: enlaces de `docs/QUICKSTART.md`/`README.md` corregidos (`pkp.py` portado
  de `pokopia-tools` `master`), `test_estado::test_tsv_real_del_repo` y `test_parche::…` saltan
  declarado (sus ficheros no viajan en este repo), `test_mod_doctor` usa el `pkp.py` portado.
- `tests/test_bases.py` (16 tests, sintético): huellas, `match` con md5, `detect_romfs` por tamaño,
  `tables.get()` por base, sincronización de `nombres`/`estructuras`, geometría de `#1097/#4919/#44`.

## Estado de `EditData` / `pkp mod try`
- Re-baseline cerrado; el selector y la geometría 3.0.0 están listos. `EditData` no existe aún:
  siguiente paso único en `ESTADO.md`.
