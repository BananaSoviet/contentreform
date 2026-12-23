# Censo 3.0.0 · specs de `textpool` (2.684) y `records64` (2.450) — techo 53,25 % → 60,99 %

**Tarjeta:** `t_75439fa6` (worker) · **Fecha:** 2026-12-23T14:28Z [P: `date -u`] · **Dump (solo lectura):** `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` 3.0.0 (`bin_md5` 13b92e73…, `idx_md5` 4b20a316…)
**Árbol:** `C:/Proyectos/dev/contentreform-kit`, `master`. Nada de los 114 ficheros sucios previos se revirtió; solo se estacionan los hunks de esta tarjeta.

## 1. Alta en el registro (sin RE nueva)
- `pokopia/tables/censo300.py` (59.293 B, generado desde el dump por `tools/gen_censo300_specs.py`, `--check` idempotente): `TEXTPOOL` 2.684 pares `(id, count)` y `RECORDS64` 2.450 quíntuplas `(id, count, stride, version, tail)`.
- `pokopia/tables/registry.py` (`_base_tables`, solo `base.name == "3.0.0"`): 2.684 `TableSpec(kind="textpool", header=64, stride=8, version=2, pool_start=64+8*count, language=None)` + 2.450 `TableSpec(kind="records", header=64, stride, count, version)`. Todas `fields=()` y `confidence="inference"`, `source` = `censo 3.0.0: …`. 3.0.0 pasa de 32 a **5.166 specs**; 2.0.1a sigue en 24.
- Cuadre de cifras: 2.684 + 9 descripciones `#4905`–`#4913` = 2.693 textpool (§4.5); 2.450 + 4 ya declaradas (`#23`, `#537`, `#69`, `#1227` = 177.240 B) = 2.454 / 6.013.880 B (§6.3). Versiones de las 2.450: 2.261 v0, 125 v2, 64 v3; con las 4 previas (1 v2, 3 v0) = 2.264 / 126 / 64 del censo. El commit `d4502fe` estaciona solo los hunks de esta tarjeta: en HEAD puro el registro queda con 5.164 specs (30 previas; `#69`/`#1227` son de otra tarjeta sin commitear), en el árbol de trabajo con 5.166. El test comprueba la suma, no el total.
- **659 ambiguas** de las 2.450 (`count` ∈ {1,2,4}: el tamaño admite dos `(stride, cola)`). Medido: la cola de 4 B es cero en 486/487 no ambiguas con cola; en las 659, 572 tienen los 4 B finales a cero (se declara la forma con cola) y 87 no (stride mayor, sin cola). No se promete más de lo que el tamaño y la cola demuestran.
- `pkp info` (texto) resume las 5.134 en dos líneas; `--json` las lista enteras. `table_name`/`pkp row` dicen «idioma sin declarar» si `language is None`.

## 2. Mecanismos, doctor y tests
- Sonda con la CLI real y el dump (`probe_mod.py`, paquetes en `$TMPDIR`): `[[text]]`+`[[text_ops]]` sobre el textpool `#5427` → `mod validate` OK (0 errores, 0 avisos) y `mod doctor` sano; `[[tokens]]`+`[[edits]]` sobre el records64 `#0` → validate OK y doctor «tabla #0 count 201, version 0, stride 4 B, payload 872 B».
- `i18n` de alto nivel (`langs`) sigue sirviendo solo las 9 tablas de nombres `#4914`–`#4922` (`nombres.TEXT_TABLES`): los textpool del censo se editan por `(tabla, id, slot)` explícito, porque el idioma no está declarado.
- `tests/test_censo300_specs.py`: 10 casos sin dump (cifras y geometría, lectura por id de textpool, `read_row` de records64 con y sin cola, rechazo de `count`/`version`, `[[text]]` validate+apply sobre un textpool del censo sin `temp_spec`, 2.0.1a sin contaminar).

## 3. Lo que falta detrás: [NP]
- **id→idioma**: los 2.693 textpool forman 29 tramos y **298 bloques alineados de 9** (2.682 ids; sueltos `#1625`, `#1722`): 298/298 mismo `count` y mismo mapa de filas no vacías, 265/298 mismo histograma de `b`. Firma de guion por posición: 276 bloques iguales a la del bloque declarado `#4905`–`#4913` (kana, latín×5, cjk, hangul, cjk); 5 todo latín, 7 todo kana, 10 mixtos. jp/zh-TW/kr/zh-CN encajan por guion; en/fr/it/de/es no se separan por guion y 22 bloques no siguen el patrón → **idioma sin declarar** (`language=None`).
- **Semántica de destino** de textpool y de los campos de records64: [NP] (sin consumidor ni traza). Ninguna de las 5.134 specs lleva campos con nombre.

## 4. Techo medido con los scripts del audit
Copias idénticas de `informes/t_3b6193d7/{audit.py,mecanismos.py}` en `informes/t_75439fa6/` (en `mecanismos.py` solo `buck.get(...)` para los buckets que ya quedan vacíos). Salida literal en `out/`: **60,99 %** exacto.

```text
$ python tools/gen_censo300_specs.py --check
textpool 2684  records64 2450 (ambiguas 659)  -> 59293 B de modulo
censo300.py al dia

$ python informes/t_75439fa6/verificar_specs.py     # -> out/verificar_specs.txt
specs known 3.0.0: 5166
check_header ok 5165 (52830928 B)  fallan 1 (1088 B) [(46, '#46: count del header 255 != 256 declarado')]
censo 3.0.0: ok 5134 (46631832 B)  fallan 0 []
textpool parse_textpool+slot_ordinal+block_sha256: 2684 tablas
records64 read_row primera y ultima fila: 2450 tablas
techo = EditImage 314713120 + specs ok 52830928 = 367544048 B = 60.99 % de 602619398 B

$ python informes/t_75439fa6/audit.py               # -> out/audit-out.txt
registry 3.0.0: 5166 specs  kinds {'records': 2464, 'textpool': 2693, 'text': 9}  confidence {'inference': 5148, 'verified': 18}
known check_header ok 5165/5166  bytes_ok 52830928  fallan [46] (1088 B)
no identificadas no vacias 5341  bytes 549787382

$ python informes/t_75439fa6/mecanismos.py          # -> out/mecanismos-out.txt
EditData/edits 5165 / 52830928 B  8.77% del total
When/tokens    5165 / 52830928 B  8.77% del total
ConfigSchema   2702 / 45625688 B  7.57% del total
i18n           2702 / 45625688 B  7.57% del total
text_ops       2702 / 45625688 B  7.57% del total
doctor/validate 5165 / 52830928 B  8.77% del total
Update         2702 / 45625688 B  7.57% del total
  union disjunta (g1t + 13 records + 18 texto) = 367544048 B = 60.99% del total

$ python informes/t_75439fa6/probe_mod.py           # -> out/probe_mod.txt
textpool: validate «resultado: OK (0 errores, 0 avisos)»; doctor «resultado: sano (0 fallo(s), 0 aviso(s))»
records64: validate «resultado: OK (0 errores, 0 avisos)»; doctor «ok tabla.#0 … count 201, version 0, stride 4 B, payload 872 B»

$ python run-tests.py -q    (3.11.15, zlib 1.3.2)     # -> out/suite-final.txt
FAILED tests/test_check_contenido_juego.py::test_los_tests_que_viajan_no_contienen_las_semillas
FAILED tests/test_check_repo.py::test_arbol_por_defecto_solo_audita_lo_publicable
FAILED tests/test_check_repo.py::test_el_arbol_publicable_no_tiene_avisos
FAILED tests/test_paridad_k_editarea.py::test_bc6h_con_helper_se_edita_y_relee
4 failed, 1189 passed, 134 skipped in 198.96s (0:03:18)
  (los 4 fallos son previos y ajenos a esta tarjeta: los 3 primeros los dispara `tests/test_mixtapes_*.py`,
   sin versionar, de otra tarjeta —ruta absoluta y semilla de contenido en check_repo/check_contenido_juego—;
   el cuarto es falta de `imagecodecs` en el entorno. `tests/test_censo300_specs.py`: 10 passed.)
```
