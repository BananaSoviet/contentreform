# t_07b3758b — Semántica de `records64`: 2.450 tablas sin campos (censo 3.0.0)

[MEDIDO · dump 3.0.0 solo lectura (BIN md5 `13b92e73…`, IDX `4b20a316…`); rama `master`; `censo300.py` y `registry.py` sin tocar]
[MEDIDO · sondas 1–16 en `informes/t_07b3758b/sondas/`; salida literal en `evidencia/sonda01.txt`…`sonda16.txt`; spec nueva `docs/SPEC-RECORDS64.md`]

## Resultado en una línea [MEDIDO]
53 de las 2.450 tablas (335.576 B = 2,16 % de tablas, 5,75 % de bytes) quedan con nombre; 4 con campos con nombre y 1 con campo **verified** (`#574`). El resto, **desconocido**.

## Afirmaciones y refutación
| afirmación [MEDIDO] | dato | cómo se tumba |
|---|---|---|
| geometría `64+count·stride(+4)` | 2.450/2.450; 5.836.640 B | `sonda01.txt` |
| sin spec `records` con fields | 9 specs, 0 de las 2.450 | `sonda01.txt` |
| grupos | 459 `(count,stride,ver,tail)`; 194 counts; 38 strides; 68 tramos | `sonda01/02.txt` |
| forma del cuerpo | filas 1.636 (4.079.976 B); constante 643 (461.912 B); texto 171 (1.294.752 B) | `sonda13.txt` |
| gemelas 2.0.1a por sha256 | 2.125/2.450 (2.056.352 B); 2.640 `records64` en 2.0.1a | `sonda03.txt` |
| clase en `main` 3.0.0 | 1.156/2.450 con vtable de `#1227` (3.797.320 B, 65,1 %) | `sonda09.txt` |
| duplicados | 57 grupos, 1.325 tablas, 283.088 B; 22 bloques de ≥9 ids | `sonda13.txt` |
| no son ktid | 0 coincidencias en 1.461.225 u32 | `sonda08.txt` |
| identificadas | 53 (20 Modtopia + 33 texto); 335.576 B; 2,16 % / 5,75 % | `sonda15.txt` |

[INFERENCIA] Los bloques de 9 ids con payload único (p. ej. `#2250…`, `#5256…#5264`, `#3042…#3050`) son copias por los 9 idiomas del juego: una por idioma, mismo contenido. No hay etiqueta de idioma en la tabla.

## Qué son (detalle en `docs/SPEC-RECORDS64.md`) [INFERENCIA]
- **20 por comentarios de Modtopia** (`mappings/3.0.0.toml`, ids 2.0.1a) + ancla de payload o geometría única: `#55` edificios, `#75` condición de tienda, `#572` materiales de gimmick, `#574` umbrales de nivel, `#599` BGM por stage, `#1073` selector de charla, `#1174` grupos de hábitat, `#1213` etapa de charla, `#1225` bonus de instalación, `#1228` materiales de gimmick, `#1326` stages, `#1345` nivel de historia, `#1348…#1357` zona/quest/UI. 18/20 ≥92 % filas idénticas a 2.0.1a (12 al 100 %); `#1174` 93/101 vs 24/101 de su rival `#1111` (`sonda16.txt`).
- **33 por texto**: `#26` (`TrackGain_*`), `#1229` (`Scene_*`), `#1261`/`#1281` (`SE_EVT_*`/`SE_GMK_*`), `#1373` marcador `-2146826265`, textos localizados JP/KR/FR/DE/EN/IT, 9 plantillas `#5256…#5264`, 9 copias `#3042…#3050`. El array de `count` entradas (8 B) antes del pool no apunta a inicios de cadena (21/300 en `#1261`): **desconocido**.

## Campos con nombre (4 tablas) [MEDIDO]
- `#574` (13×40): `umbral_subida` u16[10] +0x00..+0x12 **verified** (no decreciente 13/13) y `umbral_bajada` u16[9] +0x14..+0x24 **inference** (`sonda12.txt`).
- `#599` `bgm_id` u16 +0 **inference** (169/251 ≠0, máx 176); `#1225` `bonus` u32 +0 **inference**; `#1326` `tipo_stage` u8 +2 **inference** (27/32 en 1..4, 5 en 0).
- Resto de campos y las 2.397 tablas restantes: **desconocido**.

## Descartes y siguiente pista [MEDIDO]
- Descartado: ktid (`sonda08.txt`); nombres de tabla en rodata (`sonda05.txt`: las cadenas «Table» son parámetros del motor); spec con fields en registry.
- Pista: el despachador de `main` itera clases por `vtable[+0x30]` y salta por `[clase+8] ≤ 0x5c7` con tabla de 16 B/entrada (`sonda05.txt`); su manejador daría los campos de las mayores sin identificar (`#1307`, `#1688`, `#538`, `#1186`, …).

## Salida literal (extracto)
```
identificadas: 53 tablas (mapeos Modtopia 20 + texto 33)
bytes: 335576 de 5836640  (2.16 % de tablas, 5.75 % de bytes)
  #574   <- 2.0.1a#516    c=13    s=40  filas iguales 13/13 (100.0%)
  #1174  <- 2.0.1a#1054   c=101   s=24  filas iguales 93/101 (92.1%)
  #1357  <- 2.0.1a#1210   c=161   s=184 filas iguales 161/161 (100.0%)
```
[MEDIDO] Tests: `run-tests.py` 1.238 pasan, 136 saltados, 4 fallos previos ajenos (`test_check_contenido_juego`, 2× `test_check_repo`, `test_paridad_k_editarea`). Commit `77d6db3` en `master`.
