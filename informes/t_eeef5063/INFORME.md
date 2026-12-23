# t_eeef5063 — Semántica de `#44` (II): los 74 B sin nombre de la pieza colocable
Fecha: 23-dic-2026. Dump y binario en solo lectura. Evidencia literal en
`informes/t_eeef5063/evidencia/`; sondas en `informes/t_eeef5063/sondas/`.
## Resultado

- `#44` (3.0.0, 4.096 × 84 B): de **10 B con nombre (11,9 %)** a **14 B (16,7 %)**
  = 7 campos de 16 bits; **70 B siguen desconocidos**.
- `+14 u16 sameNameItemRow` (**inference**): 59 filas != 0; 54 con destino vivo y
  **54/54** con el mismo nombre que su `+6`. La fila destino difiere de la del
  `+6` sólo en los bytes 16, 32 y 53 de `#1097` (53 pares; 1 además en 33 y 45).
  2.0.1a `#40`: 54 != 0, 54/54 mismo nombre; `+14` igual entre bases en 4.091/4.096.
- `+30 i16 temperature` (**inference**): `{0: 4.064, +12: 13, -12: 8, -2: 6,
  +2: 3, +6: 2}`. Predicción por léxico de nombre+descripción: `+30>0` → calor
  17/18; `+30<0` → frío 11/13; control `+30==0`: 59/1.828 y 11/1.828. Fallos:
  antorcha de pared, expositor de pasteles, copa de postre Buneary. Dominio
  idéntico en 2.0.1a (4.096/4.096 filas).
- `#40` 2.0.1a: mismos 7 campos = 14 B de 80 (17,5 %).

## Búsqueda del consumidor en `main` 3.0.0 (negativa)

- 13 vtables candidatas por getter `mov w0,#0x2c`; 4 con `+0x48` → 44
  (`0x33fe518`/`0x33fe4dc` → `0xbb5acc`; `0x33c3a9c` → `0x5b8208`; `0x33c002c`
  → `0x6d6fc8`).
- **0** referencias (qword/dword en text/rodata/data) a `0x33fe518` y **0**
  `adrp+add` en text; extendido a las 13 candidatas y a la vtable conocida
  `0x340fd20` de `#1227`, también 0 (no enlaza vtables por dirección explícita).
- `sonda05`: 10.632.576 instrucciones lineales de text, **0** pares `#0x2b` (43) /
  `#0x5f` (95) de la prueba de `sonda10`. `sonda13`: ventanas de ≥6 offsets 0..83
  sobre un registro dan copias y loops de 54 offsets, no un consumidor.

## Otras medidas nuevas

- `+43` (89 valores, sin nombre): los 51 valores != 0 de `#1097.colorVariantId`
  (+40) caen en un `+43` distinto (51/51); las 5 flores de cada familia ocupan
  valores contiguos 39..93.
- `+38..+42`: 1.446 filas con alguno != 0 (57 patrones con item vivo; top `00000`
  2.650, `01011` 210, `01101` 140, `22222` 110). De ellas 1.409 son `useKind==2`,
  14 `6`, 3 `7`, 1 `18`, 12 sin item vivo y 7 con `+6==0` (corrige la spec
  anterior, que decía «todas useKind == 2»).
- Columnas siempre cero (4.096/4.096): `9, 21, 29, 33, 83`; en 2.0.1a `78, 79`.
  No se nombran `reservado`: pueden ser byte alto de campos contiguos.

## Ficheros, tests y límites

- `docs/SPEC-PIEZA-VARIACION.md`, `pokopia/tables/registry.py`,
  `tests/test_bases.py` e `informes/t_eeef5063/` (sondas 10..15 y evidencias).
  Sondas capstone (`sonda05`, `sonda13`) con el `python3` del sistema (3.14.5,
  capstone 5.0.7); el `.venv` no tiene capstone. `insns.pkl` no se versiona.
- `python run-tests.py -q`: **1.233 passed, 136 skipped, 4 failed** (los 4
  previos ajenos: `test_check_contenido_juego`, 2 × `test_check_repo`,
  `test_paridad_k_editarea` por falta de `imagecodecs`); `tests/test_bases.py`
  16 passed. Salida literal: `evidencia/run-tests.txt`.
- Límites: no se localiza el consumidor de `#44`; los dos nombres nuevos son
  `inference` estadística, no prueba funcional. `+43`, `+38..+42`, `+71..+79` y
  el resto siguen sin nombre. No hay push ni cambios fuera de este árbol.
