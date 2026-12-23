# t_40a5708d — Semántica de `#23` (audio, 1.001 × 12 B)

Dumps 3.0.0 y 2.0.1a leídos en solo lectura; no se ejecutó el juego ni se tocó dump ni save.
Sondas: `sondas/sonda01..04_semantica_final.py`. Evidencia literal: `evidencia/sonda01.txt` … `sonda04.txt`.
Método: `cue_id` de cada fila cruzado con los `sound_id` de los 6 `.srst` de `data/*.file` y sus `.srsa` gemelos de `0x05d525ae.fdata` (12 bancos), y con los nombres que `pokopia.snd` descifra.
## Campos (3.0.0; `#19` 2.0.1a repite las 205 filas con cue byte a byte)

| off | tipo | nombre | confianza | medición |
|---|---|---|---|---|
| +0 | `u32` | `cue_id` | **verified** | `sound_id` del stream: 349/428 filas con cue (349 ids distintos) casan con un `.srst` y su `.srsa`; 79 filas / 22 ids no están en los 6 pares barridos; 573 filas con 0 = sin cue |
| +4 | `u16` | `duracion_s` | **verified** | duración entera de la pista: `round(num_samples/hz)` 211/318 filas con `dur>0`, `floor` 70, `ceil` 5; 32 con otro valor (metadato viejo o cruzado); 0 = sin declarar (31 filas con stream) |
| +6 | `u16` | `bucle_s` | **verified** | segundo entero en que arranca el bucle: `round(loop_start/hz)` 293/318, `floor` 7, `ceil` 5, 13 otro (discos 71/72 cruzados y fila 540); 0 = bucle desde el principio (39 filas) o sin declarar (31 con `dur=0`) |
| +8 | `u8` | `flags_b0` | **unknown** | 0 en las 349 filas con stream y en las 320 referenciadas; 1..77 correlativo solo en las 79 filas sin stream |
| +9 | `u8` | `flags_b1` | **verified** | familia de banco: `0x01`→`0x0b5db05b`/`0x272c6efb`; `0x0A`→`0x9d464c3c`/`0xf71746ba`; `0x0B`→`0x25768c1b`/`0x20672b3b` (349/349; 126/126 en 2.0.1a) |
| +10 | `u8` | `flags_b2` | **unknown** | 0 en 344/349 filas con stream; 1 en 5 (113, 115, 135, 167, 168); 2/3 en las 79 sin stream |
| +11 | `u8` | `flags_b3` | **verified** (cero) | 0 en las 1.001 filas de 3.0.0 y de 2.0.1a |

`flags` **no es una máscara de bits**: son 3 bytes de longitud completa (`b0`, `b1`, `b2`) y un cuarto a cero. `b1` reparte las 349 filas con stream en 109 (`0x01`), 17 (`0x0A`) y 223 (`0x0B`), y por banco: `0x0b5db05b` 83, `0x25768c1b` 220, `0x20672b3b` 3, `0x272c6efb` 26, `0x9d464c3c` 16, `0xf71746ba` 1. Los tres valores de `#537` (`0x100`, `0xA00`, `0xB00`) son `b1` con `b0=b2=0`: A y C `0x0B` ×106; B = grupo del disco (`0x01` ×83, `0x0A` ×15, `0x0B` ×8).

Los nombres del stream etiquetan el contenido (3.0.0): filas 300..618 = `BGM_CD_*` con sufijo `_00.._02` igual a la versión `j` en 106/106 por lista; A = `BGM_CD_S004_Q2_*`, C = `BGM_CD_S004_Q3_*`, B = `BGM_CD_NNN_*` (grupo 1), `BGM_CD_S003_Q1_*` (grupo 10) o `BGM_CD_S004_Q1_*` (grupo 11). Filas 0..299 = `BGM*` de isla, título, eventos, facilidades.

Filas referenciadas por `#537`: 320 (318 de disco + 126 y 594 de los no-discos 50/51); sin referencia y con cue: 108; ceros: 573. En 2.0.1a `#486` referencia 100 filas de `#19`.

Anomalías de metadato (medidas, sin interpretar): ord 17 B con `duracion_s` cruzada entre versiones (fila 346=57 con 63,83 s; 347=64 con 56,80 s; ya visto en H0); ord 71 y 72 con `duracion_s` y `bucle_s` cruzados (fila 599=62/7 con 28,70 s/0,70 s; 597=29/1 con 61,64 s/7,23 s); fila 540 (C ord 15 v1) 59 s con stream de 61,69 s (A/B 59,55); ord 5 v2 60 s con 58,99; ord 3 v2 31 con 32,0-32,2; ord 24 100 con 79,0-79,5; ord 36 150 con 154,8; ord 64 83 con 85,8.

## Literal (sonda04.txt)

```
BASE 3.0.0  filas 1001  refs 320
 estatus: {'cue_id=0': 573, 'cue_id!=0 sin stream': 79, 'cue_id!=0 con stream': 349}
 dur (349 con stream): {'dur=0': 31, 'dur==round': 211, 'dur==floor': 70, 'dur otro': 32, 'dur==ceil': 5}
 bucle (318 con dur>0): {'bucle==round': 293, 'bucle==floor': 7, 'bucle otro': 13, 'bucle==ceil': 5}
BASE 2.0.1a  filas 1001  refs 100
 estatus: {'cue_id=0': 796, 'cue_id!=0 sin stream': 79, 'cue_id!=0 con stream': 126}
```

## Cambios y pruebas
`docs/SPEC-DISCOS.md` (§`#23` reescrito con tabla de campos, anomalías y límite 6), `pokopia/tables/registry.py` (`#23`: 7 `FieldSpec`, `flags` en 4 bytes) y `tests/test_discos_specs.py` (+1 test).

- `pytest tests/test_discos_specs.py -q` → `6 passed`
- `python run-tests.py -q` → `4 failed, 1238 passed, 136 skipped` (los 4 fallos previos: check_contenido_juego, 2× check_repo, paridad_k_editarea)

## Límites

[NP]: qué guardan `flags_b0` y `flags_b2`; en qué banco viven los 22 `cue_id` no hallados; si el juego usa `duracion_s`/`bucle_s` del campo o la cabecera al reproducir. No se ha leído el consumidor de `#23` en el NSO.
