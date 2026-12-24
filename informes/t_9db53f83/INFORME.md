# t_9db53f83 — Informe (borrador del alcance de la 1.0)

**Fecha:** 2026-12-24 · **Perfil:** `worker` · **Solo lectura y redacción.**

- **Piezas escritas:** `informes/t_9db53f83/BORRADOR-ALCANCE-1.0.md` (interno, con sellos y citas) y
  `docs/ALCANCE-1.0.md` (público, inglés, una página; sin ids, fechas, sellos ni proceso).
- **Estado medido hoy** (cifras de repo con cita; nada re-medido contra dump):
  - Firmado en 3.0.0: `EditData` 19-dic (nombre `#4919`, descripción `#4910`) y banco único r2
    20-dic (T1, T2, T3, D1, D2, G3, N1, R SÍ; G1/G2 NO) — `docs/PRUEBAS-DE-EDU.md:498-504,545-549`.
  - 14 filas: 2 firmadas en pantalla (2 y 9) + 2 por uso si Edu las declara (12, 13);
    banco de paridad Fase A (frío, sin firmar) da +7 filas y el `add`/`copy` de la 2; Fase C
    (solo save) da +2 → 13 de 14; la 11 (`aoc`) fuera por medida inútil en 3.0.0.
  - Cobertura: techo v2 98,51 % escritura de forma / 0,06 % campo (`informes/t_92a62ef6`).
    `registry` hoy: 5.166 specs, 80 campos con nombre en 9 tablas (44 `verified`, 29 `inference`,
    7 `unknown`) [P: `python`, 24-dic]; el % de campo no se re-mide aquí.
  - Demos: 1 EditData (firmada), 2 GBSound H0 (firmada), 3 G-DEMO3 abierta (Smeargle medido
    imposible con datos; híbrido Blocitto sabor A recomendado en `informes/t_73f23429`);
    anexo Gyarados color r4 (v7) hecho sin revisión declarada ni firma → G-FIRMA-G1G2.
- **Recomendación (§5):** 1.0 = kit 3.0.0 + lo firmado + lo que se firme el 26–27; orden:
  (a) banco de paridad Fase A, (b) Gyarados r4, (c) Fase C, (d) híbrido sólo si Edu decide y
  autoriza el arreglo BC7; si (d) no cuaja, 1.0 con dos demos firmadas y la 3ª a 1.1.
- **Suite** (`.venv/Scripts/python.exe run-tests.py -q`, 3.11.15): **7 failed, 1236 passed,
  136 skipped** — 4 fallos previos ajenos (2 `test_check_repo` por `tests/test_mixtapes_*` con
  rutas de unidad, 1 `test_check_contenido_juego`, 1 `test_bc6h_con_helper`) + 3 de
  `test_mod_try` por entorno: `Recompia.exe` **en marcha** (PID 17804) → «Recompia o el juego
  estan en marcha (recompia.exe)». No se ha cerrado el juego. Ninguno es de estos ficheros.
- **Guardianes sobre el doc público:** `tools/check_repo.py <copia>` → OK (0 hallazgos);
  `tools/check_contenido_juego.py <copia>` → 0 cadenas del juego.
- **Ronda 2 (revisión):** `docs/ALCANCE-1.0.md` sustituye el «0,06 % campo» del techo v2 por la medida de hoy del `registry` (80 campos en 9 tablas: 44 `verified`, 29 `inference`, 7 `unknown`);
- **Aviso para la release:** `docs/ALCANCE-1.0.md` no está en `WHITELIST` (`tools/build_release.py:57-83`); añadir la línea si debe viajar. **Sin push.**
