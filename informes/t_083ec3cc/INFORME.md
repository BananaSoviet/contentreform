# t_083ec3cc — `#48` (aspecto/modelo) y `#46` (dimensiones)

Medido en solo lectura sobre 3.0.0 y 2.0.1a. Spec: `docs/SPEC-ASPECTO-MODELO.md`.
Evidencia: `informes/t_083ec3cc/evidencia/sonda01.txt` … `sonda10.txt` (sondas en `informes/t_083ec3cc/sondas/`, carga común `comun_aa.py`). No se escribió en los dumps.

## Qué es cada cosa
- **`#48` = modelo/aspecto de un objeto colocado** (4.096 × 100 B = 409.664 B, count 4096, version 0). Lo referencian `#45.+0 modelId` y `#45.+4 partId`; el save guarda solo el índice de variación (12 bits de `Location`, PokoHex `MapPart.cs`), no campos de `#48`.
- **`#46` = tabla de dimensiones** (1.088 B = 64 + 256×4; count declarado 255, version 0; fila física 255 toda a cero). Fila = `width,height,depth,reserved` en bytes 0..3. La cadena `#45 → #48[+0x5B] → #46` es la de PokoHex `GameMapDumper.cs`.

## Verificado
- **Cadena PokoHex reproducida en 2.0.1a** (`#44`/`#42`): variación 1498 → partId 3947, item 1357, modelId 2005, shape 9, dims (2,1,1), `part[38]=1`, byte95=2 (Width 2 que espera `DumpTests`); variación 3197 → partId 1047, item 1628, modelId 690, shape 1, dims (1,1,1) (`sonda05.txt` §050).
- **`#48.+91` = `shape`** (1 B, verified): en 3.0.0 los 1.713 modelos usados dan 101 shapes distintos, 1..179, ninguno 0 ni ≥255, y 1.713/1.713 con dims > 0.
- **`#46`**: 255 filas declaradas, todas con `w,h,d` ≥ 1 (w 1..28, h 1..15, d 1..16; 184 tuplas distintas; `(1,1,1)` ×72; `+3` = 0 en 255/255). `width` verified (PokoHex + test), `reserved` verified, `height`/`depth` inference (`MapPartInfo.cs` + coherencia: árboles shape 3/4 → 3/4, camas shape 45 → depth 2).
- **`#44` 2.0.1a = mismo formato que `#48`**: 3.702/4.096 filas idénticas byte a byte; diffs máximos en +98 (278) y +99 (285).

## Con nombre y porcentaje
- **`#48`: 2 B de 100 (2 %)** — `shape` verified (1 B) y `modelClass` (+95, 1 B, inference; PokoHex lo usa con `#44.+43==1` para mobiliario blando: 58 variaciones — camas, sofás, cojines, peluches, cortinas). Valores en U: 2×951, 1×635, 4×563, 0×14.
- **`#46`: 4 B de 4 (100 %)** — width/reserved verified, height/depth inference.

## Desconocido (no se le da nombre)
- `#48.+0..+63`: 64 B; 387 filas con algún byte ≠ 0; legible como 16 float32 (`-0.15/0.5/-0.1`, `0.16/-0.35/-25.0`, `200.0`, `2.5`); sin consumidor.
- `+64..+67`: u16 duplicado en las dos mitades (+64==+66 en 4095/4096). `+68` (27 filas U ≠ 0), `+70` (107; agrupa por nombre: 58 arbustos, 63 «en flor»/brotes, 112 «madura»), `+72` (13), `+74` (1.686; **no es puntero de fila**: 565 destinos sin usar y destinos vacíos como 5→202), `+76..+85`, `+86..+90`, `+92..+94`, `+96..+99` (u32 de banderas, 125 valores).
- `#46`: si las 154 filas no referidas (188..254 y 4 sueltas) se usan en otro sitio.

## Cruces y binario
- `shape` es geometría, no categoría: 98/101 shapes tienen un solo `placeClass`, pero `shape=1` cubre 12 `categoryId` distintas (`sonda10.txt`).
- `+70/+72/+74` no coinciden con item, partId, shape ni columnas de `#1097` (0/1.829; `sonda04.txt` §043–044, `sonda09.txt` §073).
- Binario 3.0.0 (text): 135 `ldrb` con +0x5B y 92 con +0x5F; 3 pares cercanos; ninguno lee fila con paso 100. **Consumidor no localizado** (`sonda07.txt`, `sonda08.txt`).
- Pares `(modelId, partId)` de `#45`: 2.163 pares, 1.713 modelos, 1.726 piezas; 63 modelos con >1 pieza, 72 piezas con >1 modelo (`sonda03.txt` §035).

## Estado del árbol
- `docs/SPEC-ASPECTO-MODELO.md` (nuevo); enlace en `docs/SPEC-PIEZA-VARIACION.md`.
- `pokopia/tables/registry.py`: `FieldSpec` de `#46` y `#48` (ambas bases), `version=0` en ambas.
- `tests/test_aspecto_modelo.py` (nuevo). Suite completa: `informes/t_083ec3cc/evidencia/tests.txt`.
