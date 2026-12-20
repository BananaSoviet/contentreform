# t_130cbd5b — Gyarados ronda 3: receta v3 con cobertura total y mapa de sombreado neutro

Fecha: 2026-12-20. Worker. Dump y save en solo lectura. Sin commit/push. No se ha instalado ni lanzado nada.

## Causa raíz medida de los fallos de la r2

1. **Cabeza, corona y punta de cola «igual que r1»**: en la r2 el mapa de sombreado `0xb25fcecf` (MAT0, `type 2`/sub 59, 1024², **100 % opaco, alfa=1.0**) se giraba con `giro_tono` +135,74°: azul `(5,80,255)` pasaba a rojo casi puro `(255,4,9)` en los 1.048.576 texeles. Ese mapa se **multiplica** con el albedo (en MAT1–MAT3 el type 2 es un 1×1 con α=0,312 y factor ~0,7, por eso el cuerpo no se oscurece). La cabeza (MAT0) quedaba multiplicada por rojo: albedo `(238,53,58)` × sombra `(255,4,9)` ≈ carmesí oscuro ~(144,0,10), la corona blanca (`214,217,214`) × sombra roja = roja oscura, y la punta de cola/membrana (blancos en el albedo, `punta_cola` blanco 0,662) se teñía. La r2 no tocó la causa: el mapa es de MAT0 y comparte UV con cabeza, cresta, aletas, cola y boca.
2. **Píxeles sin colorear del cuerpo**: `color_a_tono` solo cubría la recta ancla↔vecino con `tol_mezcla=18` y la banda de tono saturada. Quedaban fuera de la máscara texeles **fuera de esa recta**: blancos (23.673, 2,3 %), lavanda (15.128, 1,4 %), grises (4.974, 0,6 %) y «otro» (3.957, 0,4 %) del cuerpo; en la r2 se quedaban en blanco/gris/azulado (p. ej. `(213,216,213)`, `(224,228,238)`, `(174,197,173)`), que es lo que Edu ve como píxeles sin colorear.
3. **Aletas/membrana grises**: la isla blanca de `0x68f55f96` (texeles 8037) que la cresta (componentes `rt=1693/1737`, y>240) comparte al **100 %** con las aletas laterales (`rt=1898/2452`) es 98 % blanco + 2 % gris; en la r2 no se repintaba (blanco `(214,217,214)` queda fuera de la máscara). La cresta y la aleta usan esa hoja; la caja `[673..801]×[125..247]` se ve **al 100 % en la cresta y al 0 % en la aleta visible** (prueba de render con la caja en magenta, `box_crest_xy.png` / `box_fin_xy.png` en el workspace).

## Arreglo aplicado

- `tools/modelos/shinificar.py`:
  - nueva regla `proyeccion` (cobertura total: todo texel opaco no reservado se proyecta sobre la recta RGB `extremos` y se pinta en `destino`; opcionales `reservar`/`radio_reserva`, `palidos` y `zonas` por caja de textura) y regla `solido` (color uniforme de opacos).
  - gates nuevos en la relectura del mip: `azules_restantes` (H 150..255, S≥0,12, V≥0,10) y `palidos_frios_restantes` (S<0,12, V>0,35, B>R+3) con `exige_color` en las regiones de albedo; umbrales por defecto 0 en `_VALIDACION_DEFECTO` y en la receta. Si un texel queda azul o pálido frío, el gate falla y el mod no se escribe.
- `tools/modelos/recetas/gyarados.json` (receta v3):
  - cabeza (`0x68f55f96`, `0x255da9c0`): proyección `azul(52,181,233)↔blanco(214,217,214)` → `rojo(233,52,58)↔blanco(252,252,252)`; reserva boca `(129,50,55)` y lengua `(225,123,118)` (radio 35); zona cresta `[673,801]×[125,247]` → rojo oscuro `(150,22,28)` escalado por V.
  - cuerpo (`0xfd33cf35`, `0xb99c195f`): proyección `azul↔crema(228,215,126)` → `rojo↔crema`; pálidos (S≤0,14) → rosa H=357,24 S=0,36 conservando V.
  - sombra (`0xb25fcecf`): `solido` blanco `(255,255,255)` → identidad; la cabeza iguala al cuerpo, la cresta se oscurece por su albedo.
  - `regresion` actualizada a los hashes/conteos v3.
- `tools/modelos/PROTOCOLO-REPINTADO.md`: tipos `proyeccion`/`solido`, nota de la lección del mapa de sombreado y filas nuevas de gates.
- `tests/test_shinificar_regresion.py`: tests de reglas actualizados a la receta v3 y regresión renombrada a v3.

## Tabla antes/después por región y clase de texel

Medida con `medir_regiones_r3.py` sobre el mip 0 de cada g1t (dump vs `build/shinydex-gyarados/payload/...`). Clases M = mip 0 decodificado y clasificado por vecino más cercano a la paleta (radio 40; `otro` si queda fuera).

| region | g1t | clase (texeles) | RGB antes | RGB después |
|---|---|---|---|---:|
| cabeza | 0x68f55f96 | azul_claro (443569) | [51,180,232] | [238,53,58] |
| cabeza | 0x68f55f96 | azul_oscuro (74075) | [25,97,148] | [238,53,58] |
| cabeza | 0x68f55f96 | blanco (364117) | [213,216,213] | [250,244,245] |
| cabeza | 0x68f55f96 | gris (26987) | [184,185,184] | [251,211,214] |
| cabeza | 0x68f55f96 | boca (64342) | [128,50,55] | [129,50,54] |
| cabeza | 0x68f55f96 | lengua (68170) | [225,122,118] | [225,123,118] |
| cabeza | 0x68f55f96 | lavanda (16) | [230,225,222] | [236,215,219] |
| cabeza | 0x68f55f96 | otro (7300) | [67,118,159] | [239,79,84] |
| cabeza | 0x68f55f96 | zona_cresta (15867) | [211,214,212] | [147,20,25] |
| cabeza | 0x255da9c0 | azul_claro (443550) | [51,180,232] | [238,53,58] |
| cabeza | 0x255da9c0 | azul_oscuro (74147) | [25,97,148] | [238,53,58] |
| cabeza | 0x255da9c0 | blanco (363664) | [213,216,213] | [250,244,245] |
| cabeza | 0x255da9c0 | gris (27318) | [184,185,184] | [251,211,214] |
| cabeza | 0x255da9c0 | boca (64363) | [128,50,54] | [129,50,54] |
| cabeza | 0x255da9c0 | lengua (68170) | [224,122,117] | [225,122,117] |
| cabeza | 0x255da9c0 | lavanda (8) | [230,227,222] | [255,243,247] |
| cabeza | 0x255da9c0 | otro (7356) | [64,120,156] | [239,76,81] |
| cuerpo | 0xfd33cf35 | azul_claro (634457) | [52,181,232] | [238,53,58] |
| cuerpo | 0xfd33cf35 | blanco (23673) | [213,216,213] | [222,138,139] |
| cuerpo | 0xfd33cf35 | gris (4974) | [174,197,173] | [224,148,107] |
| cuerpo | 0xfd33cf35 | crema (366387) | [227,214,126] | [230,214,122] |
| cuerpo | 0xfd33cf35 | lavanda (15128) | [224,228,238] | [238,153,154] |
| cuerpo | 0xfd33cf35 | otro (3957) | [129,193,203] | [229,110,88] |
| cuerpo | 0xb99c195f | azul_claro (634953) | [52,181,232] | [238,53,58] |
| cuerpo | 0xb99c195f | blanco (23579) | [213,216,213] | [222,138,139] |
| cuerpo | 0xb99c195f | gris (3861) | [172,196,169] | [221,146,107] |
| cuerpo | 0xb99c195f | crema (366184) | [227,214,126] | [230,214,122] |
| cuerpo | 0xb99c195f | lavanda (15099) | [224,228,238] | [238,153,154] |
| cuerpo | 0xb99c195f | otro (4900) | [126,194,195] | [230,116,90] |
| sombra | 0xb25fcecf | azul_claro (341976) | [6,80,255] | [255,255,255] |
| sombra | 0xb25fcecf | azul_oscuro (492589) | [7,80,243] | [255,255,255] |
| sombra | 0xb25fcecf | boca_menta (46941) | [0,254,174] | [255,255,255] |
| sombra | 0xb25fcecf | lengua_menta (67748) | [0,254,243] | [255,255,255] |
| sombra | 0xb25fcecf | otro (99322) | [6,117,181] | [255,255,255] |

Residuo medido en la salida (los 5 g1t): `azules_restantes = 0` y `palidos_frios_restantes = 0`; los gates no registran fallos. Repintados: cabeza 916.070 / 916.054 (87,36 %, el resto es boca/lengua reservadas); cuerpo y sombra 1.048.576 (100 %).

Verificación visual con el render propio del kit (sin assets en el repo; PNG en el workspace):
`r3_cresta_xy.png` = rojo oscuro/borgoña; `r3_cara_xy.png` = rojo vivo dominante, marrón oscuro en boca/lengua, blancos, **sin azul ni gris**; `r3_aleta_xy.png` = blanca casi pura con borde rojo y un punto rojo en la punta, **sin parche rojo oscuro** (la caja de la cresta no se ve en la aleta) ni azul/gris.

## Construcción y validaciones

- `shinificar.py construir --romfs <dump 3.0.0> --receta tools/modelos/recetas/gyarados.json --salida build/shinydex-gyarados --paquete-dir build/pkmod --informe build/shinydex-gyarados.json` → `validacion en frio: OK (0 errores)`.
- `build/shinydex-gyarados/payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata`: 719.767.549 B → 719.767.549 B, sha256 `847a788cc09179842f1982f79ba34ee2da752e787f928552827c967d1f7a51d7`. Cabeceras idénticas 7.711/7.711, bytes distintos fuera de ranuras 0.
- `build/shinydex-gyarados/payload/motor_asset_re/KIDS_PLATFORM_OUNCE/0x00011c54.fdata`: 142.246.378 B → 142.246.378 B, sha256 `352787a43c34a6f0926b0af0215cd7ffb4aa163132d7fe0c4056f5c918652b3d` (iconos sin cambio en v3; regla de iconos intacta). Cabeceras idénticas 7.872/7.872, bytes fuera de ranuras 0.
- g1t v3 (sha256 después): `0x68f55f96` `9cc876ddb1a3609457a39b38368c91f3eff8caff8cf3f24bd9581698047f4f4d` (916.070); `0x255da9c0` `a74625e9fd7a22de74ad79c1fc16371448a780958b4611795c1491dd526b67d5` (916.054); `0xb25fcecf` `d590b4a73b18e3ba1df3743d22ac1bf291a5706bd0a93d52ef7b460d1048c16f` (1.048.576); `0xfd33cf35` `58094ffb81489cc43dc96310c9739ddf14431a3d67dbf3ca8bf35be7e3652b45` (1.048.576); `0xb99c195f` `a813245a4be75a92324c0ea16fbeadcce3a1b70a51d32e5c9c716c9cd74b8087` (1.048.576); iconos `0x1969d79c` `a7794a42…` (3.026) y `0x41a54d0b` `d3c5e233…` (520) sin cambio.
- `build/pkmod/shinydex-gyarados-0.1.0.pkmod`: 850.295.743 B, sha256 `03116b8e4b724d58dc1638c4f8793bc08fb2a4f015b90679d05d7ce55d97e89b`.
- `shinificar.py validar --romfs <dump> --moddir build/shinydex-gyarados --receta … --comprobar-regresion` → OK (0 errores), 2 bundles OK.
- `python -m pokopia.cli mod validate build/shinydex-gyarados --container build/banco-unico-3.0.0-copia-contenedor --no-expect` → `resultado: OK (0 errores, 0 avisos)`.
- `python -m pokopia.cli mod apply build/shinydex-gyarados --container build/banco-unico-3.0.0-copia-contenedor --dry-run` → `resultado: OK` (el mod es overlay `romfs`, «ningun parche activo tras evaluar when: no se escribe nada»; no toca el contenedor).
- `python -m pokopia.cli mod try build/pkmod/shinydex-gyarados-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5 --seco` → `[seco] validado: shinydex-gyarados@0.1.0 base 3.0.0`, instalaria en `mods/shinydex-gyarados-0.1.0.pkmod` (no escribe).
- `pytest tests/test_shinificar_regresion.py` con `PKP_ROMFS=<dump 3.0.0>`: **12 passed** (40,44 s).

## Límites

- No se ha instalado el mod ni lanzado el juego: el arranque/prueba en pantalla y la firma son de Edu/asistente.
- El render propio puede no reproducir el orden de tiles del juego (nota del `PROTOCOLO`); la comprobación de ingame es la definitiva. El gate de color y la tabla se miden sobre la textura decodificada real (invariante a la permutación de tiles).
- Solo se ha tocado `tools/modelos/shinificar.py`, `tools/modelos/recetas/gyarados.json`, `tools/modelos/PROTOCOLO-REPINTADO.md`, `tests/test_shinificar_regresion.py` y los artefactos de `build/`; sin commit/push. `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md` intactos.
- La tarea hija `t_a8f6fa17` (recomponer/validar el banco único 3.0.0) queda pendiente de este parent; se avisará al revisor.
