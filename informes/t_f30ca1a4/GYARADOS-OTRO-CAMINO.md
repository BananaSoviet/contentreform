# Gyarados rojo · otro camino (t_f30ca1a4)

## Qué está medido (evidencia en `informes/t_f30ca1a4/evidencia/`)
- Modelo: `0x738d2a35.fdata` off `0x12a7610`, g1m `0x709613eb` (352.200 B), caja ±110.8 × 13.5–307.9 × −379.1–183.3.
- 6 submallas, 4 materiales: sub0+sub2 → mat0 (corona/cresta, aletas, cola, cabeza), sub1+sub5 → mat1 (cuerpo y bigotes), sub3/sub4 → mat2/mat3 (ojos). (`componentes.out`)
- UV reales de cada componente muestreadas en el atlas v7: **todas** las comps de las 6 submallas caen en (239,53,58) (`uv_piezas.py`, `uv_piezas.json`).
- mat0 y mat1 **no son equivalentes**, aunque el albedo se vea igual:
  - mat0 SHADING = 1024² con mapa (dump: azul (8,81,255), cian (0,255,225), verde (0,255,155)); v7 lo puso blanco 100 %.
  - mat1 SHADING = 1×1 constante (0,0264; 0,0264; 0,0264; α 0,31). mat1 lleva además DIRT BC4 1024²; mat0 no.
  - shader por submalla: sub0 `@A5B51C04`, sub2 `@CA9A2A60`, sub1 `@7491F83F`, sub5 `@A5B51C04` (mismo shader que sub0 y distinto render: mat1 no es la causa por sí solo).
- Atributo COLOR de vértice (sem 10, dt 13) en los 6 buffers: bytes `ff 00 BB 00` (R=255, G=0, A=0; BB = 2, 10, 12, 33, 102 según pieza). No es de v7: 394 g1m del mismo paquete lo llevan (`ff001600` el más común) → atributo de motor.
- No hay variante de color propia para criaturas: `colorVariantId` (#1097 +40) es de ítems (flores/frutas); la comunidad confirma que Pokopia no tiene shiny; no hay .mtl/GSTK de material para Gyarados en el paquete (los tipos laterales `0xed410290` son 9 tablas pequeñas sin nombres).
- Escaneados los 57 packs (99k módulos SPIR-V) del `shader_cache` de Recompia buscando los nombres de SHADER_PARAMS (`rampRimColorScr`, `alePMPrms`, `txMat0`, `nMtrID`, `rmIndex`): **0 hits** (`scan_spv_params.out`): el bloque no conserva nombres; el shader se identifica por sampler (`sAleMask`, `sRamp`, `sStage0`), no por parámetro.

## Qué explica la captura (y qué queda sin cerrar)
El albedo no es la variable: es (239,53,58) en las 6 submallas. La captura tiene dos rojos, y el oscuro tiene **G y B = 0** (144,0,0 / 120,0,0), lo que ningún multiplicador plano produce: (239,53,58)×0,6 = (144,32,35). Hace falta un tinte/mezcla posterior al albedo que anule G y B, y que **no actúe en el cuerpo**.
La única diferencia medida entre piezas oscuras y cuerpo es el material: mat0 vs mat1 difieren en SHADING (1024² vs 1×1), DIRT (no/sí) y shader. No afirmo cuál de los tres produce el (144,0,0): el shader no es identificable por nombre en dump ni en cache (0 hits). Queda UNVERIFIED; lo que sí está medido es que el color no sale del atlas.

## Camino nuevo propuesto (no es v8): un solo material, un solo pipeline
Dejar de pintar y hacer que las piezas oscuras dejen de pasar por mat0:
1. En el g1m, copiar el bloque MATERIALS de mat1 en mat0 (mismos slots y texturas que el cuerpo) y reasignar sub0/sub2 → mat1; conservar sub3/sub4 (ojos).
2. Un solo atlas rojo (el del cuerpo, que en pantalla ya salió coral) para las 6 submallas; SHADING/DIRT/normal de mat1 tal cual.
3. Validar **solo** con captura del juego (G1 mundo y G2 Pokodex); el render offline no cuenta.

Predicción comprobable en un arranque: cuerpo, cabeza, cresta, aletas y cola con **un único rojo** ≈ (216–240, 48, 48), con G y B ≥ 48 en todas las piezas y sin (144,0,0)/(120,0,0).
Si con mat1 y las mismas texturas la aleta/cola sigue (144,0,0): la causa es el atributo COLOR (valor BB) o las normales, no el material.

Riesgo/reversión: todo se hace sobre copia en `build/t_f30ca1a4`; no se toca el dump, el save ni la receta v7; deshacer = no instalar el .pkmod nuevo.
