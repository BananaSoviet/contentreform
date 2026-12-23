# t_66c1e946 · Semántica de la fila de objetos `#1097` (III): los offsets sin nombre

Dumps en **solo lectura**. Sondas `informes/t_66c1e946/sondas/sonda01..21` (carga común `comun66.py`); salidas `evidencia/sonda01.txt`..`sonda21_resumen.txt`, `pk_row_1097_22.txt` y `suite.txt`. Doc `docs/SPEC-ITEM-ROW.md`; spec `pokopia/tables/registry.py`; test `tests/test_bases.py`.

## Medido y nuevo (sin inferencia)

- **Fila gemela de objeto colocado (`+38 = 18`)**: 1.007 vivas y 914 `nameIndex` con exactamente dos filas vivas (bolsillo + gemela). Invariantes 1.007/1.007: `+8=1`, `+18=0`, `+20=0`, `+30=0`, `+43=0`, `+44=0`, `+45=0`, `+47=0`, `+48=0`, `+51=0`, `+52=0`, `+54=0`; `+46` = 15 (955) o 21 (52, los sets); `+32` = 9.600 (821) o 9.999 (186); `+42` ∈ {1 (751), 10 (175), 11 (78), 9 (3)}; `+16` = 8.400 (497), 8.000 (120), 8.800 (108), 9.999 (80), 8.900 (39) + 163 sueltos (`sonda21_resumen.txt`).
- **`+30` = 33 valores** (10 base + 846..863 + 922/932/939/950/984), los mismos en 2.0.1a y 3.0.0; reconcilia el «33» del informe II.
- **`+16` cross-base**: mismo valor en 2.254/2.256 `nameIndex` (99,9 %); 167 rachas consecutivas (116 de ≥3); 2.127/2.161 valores con vecino ±1 (`sonda21_resumen.txt`).

## Nombres inducidos (`confidence="inference"` en registry, 12 campos)

- `+16 designId`, `+20 designGroupId`, `+22 templateId`, `+30 typeCode`, `+36 variantGroupId`, `+41 dishKind`, `+42 classCode`, `+43 classSubCode`, `+44 materialClass`, `+46 useKind`, `+47 useSubKind`, `+51 foodFlavor` (tabla con cifras y nombres en `docs/SPEC-ITEM-ROW.md`).
- Claves: `+22` no es fila (0/462 nombres coinciden; 434 valores/462 filas: fósiles de una especie, lienzos, tierra labrada); `+41` 35 filas → 1 ensalada (7), 2 pan (8), 3 sopa (7), 4 hamburguesa (7), 5 batido (6); `+42` 1 general (3.107), 9 evento (119), 10 tesoros y playa (605), 11 vestibles (347); `+43` 1 materia (75), 8 plato cocinado (30); `+44` 185 filas (35 perlas+CDs 67, 31 pinturas 26, 29 fragmentos 11, 26 metales 10); `+46` 2 desplegable (1.551), 15 mobiliario (955), 7 comida (565), 1 terreno (242), 6 materiales (222), 13 diarios (190), 14 pistas (99), 8 discos (74), 5 vestibles (66), 18 guías (59), 21 sets (52); `+47` 6 kits (362), 2 paramentos (353), 4 lienzos (295); `+51` 64 filas, solo `+46=7`, valores 1..6 independientes de `+41`.
- Cruces externos: Tag de Bulbapedia → `+46=2` en Decoration/Toy/Relaxation (169/113/67), `+46` 1 o 6 en Road (40/33), `+46=7` en Food (46/48); `+52` no es pintable (bit 9 lift 3,8). Sección de la Collection y orden de bolsa dan grupo, no código (`sonda19.txt`, `sonda10.txt`).

## Sigue sin nombre (10 B)

`+24` y `+28` (función de `+30`, 5 y 6 valores), `+40` (53 valores, 54 filas), `+45` (6 valores, 1.686 filas), `+48` (0/1/2, subclase dentro de `+42`), `+52`/`+53` (máscara de bits 9..15: 0x2000 ×1.056, 0x3000/0x5000/0x1000 ×100), `+54` (0/1/4/8/10/12). `sonda20.txt`, `sonda02.txt`.

## Recuento de bytes de la fila (56 B)

**14 B verificados** (`+8 +12 +18 +26 +32 +34 +38 +39`) + **17 B con nombre inducido** = **31 B (55,4 %)**; **15 B ceros medidos** (`0..7, 10, 11, 14, 15, 49, 50, 55`; `+25` y `+29` son los altos de `+24`/`+28`); **10 B sin nombre** (17,9 %).

## Hueco de `add`/`copy` («objeto nuevo = objeto entero»)

Bloquean los 10 B sin nombre (comportamiento y banderas) y que `+16/+20/+22/+30/+36` son números de autor que no se derivan de la fila: copiar repite el número de diseño y el grupo de su familia y deja el objeto sin fila gemela de colocación.

## Verificación

- Suite: `4 failed, 1228 passed, 136 skipped in 126,03 s` (`evidencia/suite.txt`); los 4 fallos son ajenos: 3 de `tests/test_mixtapes_*` y 1 `test_bc6h_con_helper_se_edita_y_relee`, ficheros de otras tarjetas.
- `tests/test_bases.py`: 20 campos de 3.0.0 (8 `verified` + 12 `inference`) que suman 31 B de 56; `pkp row 1097 22` = ensalada básica (`+16=51 +20=70 +30=939 +41=1 +43=8 +46=7 +51=6`), `evidencia/pk_row_1097_22.txt`.
- Límite: lecturas inducidas sobre nombres ES (diagnosis interna, no se publica); sin tabla de catálogo ni fuente externa que defina los códigos.
