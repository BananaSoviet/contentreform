# Gyarados rojo · otro camino (t_f30ca1a4)

## Qué está medido (evidencia en `informes/t_f30ca1a4/evidencia/`)
- Modelo: `0x738d2a35.fdata` off `0x12a7610`, g1m `0x709613eb` (352.200 B); 6 submallas, 4 materiales: sub0+sub2 → mat0 (corona/cresta, aletas, cola, cabeza), sub1+sub5 → mat1 (cuerpo y bigotes), sub3/sub4 → mat2/mat3 (ojos). (`inventario.out`, `componentes.out`)
- UV reales por componente muestreadas en el atlas v7 (`uv_piezas.py/.out/.json`): sub0, sub2 (mat0) y sub5 (bigotes, mat1) caen en `(239,53,58)`; **sub1 (cuerpo, mat1) cae en `(235,121,85)`** (media `(236,118,88)`); sub3/sub4 (ojos) sin muestra. El albedo **no es uniforme** entre cuerpo y piezas oscuras.
- mat0 y mat1 no son equivalentes (`probe_texturas.out`, `texturas.json`):
  - SHADING: mat0 = 1024² (dump top `(8,81,255)`; en UV de piezas azul/cian/verde, p.ej. `(0,255,225)` y `(0,255,155)`; v7 lo puso blanco 100 %). mat1 = 1×1 constante **`(6,6,6,79)` ≈ `(0,0235, α 0,31)`**.
  - DIRT BC4 1024²: solo mat1. Normales: mat0 `0xa11f03a4` media `(127,127,0)` y mat1 `0x355d7343` media `(127,127,0)` → **el normal no discrimina**.
  - Shader: sub0/sub2 → 0, sub1/sub5 → 1 (`inventario.out`); mismos ids de shader para mat0 y mat1 por separado, no entre ambos.
- COLOR de vértice (sem 10, dt 13) en los 6 buffers: `ff 00 BB 00` (R=255, G=0; BB = 2/10/12/33/102 por pieza). No es de v7: 394 g1m del paquete lo llevan (`ff001600` el más común) → atributo de motor.
- Sin variante nativa para criaturas: `colorVariantId` (#1097 +40) es de ítems (flores/frutas); no hay .mtl/GSTK de material de Gyarados en el paquete.
- Escaneados 57 packs (99k módulos SPIR-V) del `shader_cache` de Recompia por nombres de SHADER_PARAMS (`rampRimColorScr`, `alePMPrms`, `txMat0`, `nMtrID`, `rmIndex`): **0 hits** (`scan_spv_params.out`); el shader no es identificable por nombre.

## Fuentes de la comunidad consultadas (literal en `evidencia/fuentes_comunidad.txt`)
- **Modtopia** (`https://github.com/Dittobyte/modtopia`): cargador de mods; un `.pkmod` con `assets/` añade o reemplaza ficheros del juego (obra propia del autor), y Recompia lo lleva embebido. Implica: el repintado va como fichero reemplazado (nuestro `.fdata`), no como código.
- **Pokopia Recomp wiki** (`https://pokopiarecomp.wiki/multiplayer-mods/`): `romfs_mod` reemplaza ficheros que casan con el romfs; «mods replacing shader archives are not supported». Implica: no tocar archivos que contengan shaders; el `.fdata` del modelo no los contiene.
- **pokopia-data-formats** (`https://github.com/BananaSoviet/pokopia-data-formats`, clon de `eduardosmulero-tech`): `SPEC-G1M.md` documenta cabecera/chunks/secciones, y declara «Not measured, and not claimed: G1M material, shader, palette and socket sections». Implica: los offsets de MATERIALS/SHADER_PARAMS salen de medirlos (`inventario.py`), no de la spec.
- **Estado shiny en Pokopia** (`https://www.videogameschronicle.com/guide/pokemon-pokopia-shiny`, `https://pokopia.center/posts/pokopia-shiny-pokemon-hunting-guide-2026`): no hay shiny; un ejemplar por especie; sin shiny flag. Implica: no hay mecanismo nativo al que engancharse; el color solo sale del modelo.
- **PokoHex** (`https://github.com/berichan/PokoHex`): editor de saves GPL-3.0; no repinta modelos → no aplica al color.

## Qué explica la captura (exclusiones medidas; causa raíz UNVERIFIED)
- Prueba natural dentro de la propia captura: sub5 (mat1) y sub0/sub2 (mat0) comparten albedo `(239,53,58)`; en pantalla sub5 sale `(216,120,72)` y sub0/sub2 `(144,0,0)/(120,0,0)`. **Mismo albedo, material distinto → el oscuro lo produce el material mat0**, no el atlas.
- Multiplicador plano: `(239,53,58)×0,6 = (143,32,35)`; ningún `k>0` da G=B=0. Descartado un tinte escalar uniforme.
- SHADING como multiplicador simple: mat1 es `(6,6,6,79)`≈0,0235 y el cuerpo es la pieza más clara (`216–240,48,48`); además v7 dejó el SHADING de mat0 blanco y mat0 siguió oscuro. Descartado.
- Normal: ambos 1024² con media `(127,127,0)`; no diferencia mat0 de mat1. COLOR de vértice: G=0 en sub1 (claro) y en sub0 (oscuro); no explica por sí solo.
- Diferenciador restante de mat0: shader 0 vs 1, el mapa SHADING 1024² usado de otra forma, o la ausencia de DIRT BC4. Cuál de los tres no se puede cerrar offline (shader sin nombres, 0 hits); lo decide la captura con mat1 en mat0.

## Camino nuevo propuesto (no es v8): un solo material, un solo pipeline
1. En el g1m, copiar el bloque MATERIALS de mat1 en mat0 y reasignar sub0/sub2 → mat1; conservar sub3/sub4 (ojos).
2. Un solo material/atlas base (mat1) para las 6 submallas; SHADING/DIRT/normal de mat1 tal cual.
3. Validar **solo** con captura del juego (G1 mundo y G2 Pokodex); el render offline no cuenta.

Predicción comprobable en un arranque: con el mismo albedo `(239,53,58)`, corona/aletas/cola pasan a la familia clara que ya rinde sub5 (mat1): un rojo con G y B > 0, ≈ `(216,120,72)` o coral `(216–240,48,48)`, sin `(144,0,0)/(120,0,0)`. Si persiste el oscuro, la causa no es el material y quedan COLOR (BB) o normales.
Riesgo/reversión: todo sobre copia en `build/t_f30ca1a4`; dump, save y receta v7 intactos; deshacer = no instalar el `.pkmod` nuevo.
