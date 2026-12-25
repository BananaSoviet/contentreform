# t_4c63985a — detalle de la ronda (Gyarados rojo, camino del material)

Informe corto: `INFORME.md` (≤ 20 líneas). Aquí va el método completo, los comandos
y las salidas. Todo se midió sobre copias; el dump y el save son de solo lectura.

## 1. Punto de partida

- `build/shinydex-gyarados/payload/.../0x738d2a35.fdata` (mod v7, sha256 `1ef6f12f…`):
  los cinco mapas de color ya repintados al rojo del cuerpo y el g1m sin tocar
  (`0x709613eb` = 352.200 B, sha256 `b070bd2e…`, idéntico al del dump `d7103a51…`).
- La ronda anterior (`t_f30ca1a4`) señaló que mat0 (sub0/sub2) y mat1 (sub1/sub5) no
  son equivalentes: mat0 tiene 5 texturas (sin DIRT) y SHADING 1024²; mat1 tiene 6
  (con DIRT) y SHADING 1×1. En pantalla el mismo albedo rendía distinto.
- Pregunta de esta ronda: ¿es el material lo que oscurece corona/aletas/cola?

## 2. Medida previa: qué muestran las UV en cada atlas (`uv_mat1.py`)

`uv_mat1.py` lee el g1m del fdata v7 y el atlas de cada material y muestrea en las
UV de las 6 submallas (vértices + centroide + 3 puntos medios por arista + 3 medios
de los sub-triángulos, peso por área 3D). Ver `uv_mat1.out` y `prediccion.out`.

- Rango de slots (ktid = pares `(slot, objeto)`; tabla plana por modelo, ver
  `tools/modelos/personajes.py:31`): mat0 → COLOR 0 (`0x68f55f96`), SHADING 4, NORMAL 3,
  type19 1 (`0x255da9c0`), type73 2; mat1 → COLOR 5 (`0xfd33cf35`), SHADING 10, NORMAL 8,
  DIRT 9, type19 6 (`0xb99c195f`), type73 7.
- Atlas de mat0 (`0x68f55f96`) en v7: media `[231,8; 57,2; 61,2]`; 911.248 texeles
  `(239,53,58)` + boca/lengua (`(230,121,115)`, `(132,49,49)`).
- Atlas de mat1 (`0xfd33cf35`) en v7: media `[236,4; 118,0; 88,5]`; 615.648 texeles
  `(239,53,58)`, **351.008 texeles crema `(230,215,123)`** y 37.120 blancos.

| pieza | sm | area (u²) | atlas actual (v7) | tras sub0/sub2 → mat1 |
|---|---|---|---|---|
| corona | 0 | 5.247 | rojo 100 % | rojo 50,1 / crema 49,9 |
| cabeza | 2 | 9.561 | rojo 100 % | rojo 88,4 / crema 6,5 / blanco 5,0 |
| frillo | 2 | 8.182 | rojo 100 % | rojo 46,1 / crema 39,0 / blanco 14,9 |
| mandíbulas | 2 | 4.945 | granate 100 % | crema 70,7 / rojo 27,9 / blanco 1,4 |
| boca_fondo | 2 | 4.981 | coral 74,5 / rojo 25,5 | rojo 74,9 / crema 14,8 / blanco 10,3 |
| espigas | 2 | 7.109 | rojo 100 % | rojo 52,1 / crema 45,7 / blanco 2,1 |
| aleta_mejilla | 2 | 7.123 | rojo 100 % | rojo 72,5 / crema 27,5 |
| aleta_dorsal | 2 | 16.943 | rojo 100 % | rojo 64,8 / crema 35,2 |
| aleta_cola | 2 | 14.191 | rojo 100 % | crema 60,6 / rojo 39,4 |
| cuerpo | 1 | 98.058 | rojo 58,5 / crema 41,5 | igual |
| boca_dientes | 1 | 3.527 | crema 79,6 / blanco 20,4 | igual |
| bigotes | 5 | 3.393 | rojo 100 % | igual |

(Piezas = `informes/t_38d2d865/evidencia/receta_v5.json`, solo para agrupar raíces.)
Conclusión de la medida: las UV de sub0/sub2 están hechas para el atlas de la cabeza;
si se les cambia el material a mat1 **también cambian de atlas**, y ~40–60 % de su
área cae en crema/blanco del cuerpo, y las mandíbulas pasan de granate a crema. No es
un render ni una prueba de pantalla: es aritmética textura + UV.

## 3. Dos variantes construidas

`patch_g1m.py --variante a|b` (determinista, valida el resultado): recorre secciones
por tamaño (GM1G es el último chunk), sustituye la sección MATERIALS (352 → 364 B, +12),
desplaza el resto +12 B y actualiza `total G1M`, `GM1G size` y `MATERIALS size`.
Comprueba: chunks, tabla de secciones, fin de la última sección, geometría, atributos,
buffers (VB/IB) y SHADER_PARAMS idénticos, y mat1/mat2/mat3 intactos.

- **A** (`--variante a`, la pedida): mat0 := copia literal del bloque de mat1
  (`ids [5,10,8,9,6,7]`); sub0/sub2 `(shaderParamIndex, materialIndex)` 0,0 → 1,1.
  Bytes cambiados fuera de MATERIALS (`entrada_y_diff.out`): `0x8` (total),
  `0x3344` (GM1G size), `0x3480` (MATERIALS size), `0x55da8`, `0x55dac` (sub0),
  `0x55e18`, `0x55e1c` (sub2). Nada más.
- **B** (`--variante b`, alternativa medida): mat0 := bloque de mat1 con los ids de
  albedo de mat0 → `[0,10,8,9,1,2]` (COLOR 0 = `0x68f55f96`, type19 1 = `0x255da9c0`,
  type73 2; SHADING 10, NORMAL 8, DIRT 9 de mat1); SUBMESH sin cambios.

Por qué B: conserva el atlas de cabeza (v7: rojo 100 % en corona, espigas, aletas,
cabeza) y solo adopta los tres mapas de mat1 y la textura de albedo del cuerpo no se
toca. Es la variante que sí puede rendir «rojo claro en todas las piezas» si la causa
es el juego de mapas SHADING/DIRT/NORMAL; A es la prueba literal de la tarjeta y, si
sale en claro, confirma la causa.

## 4. Construcción y verificación en frío

```
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante a
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante b
.venv/Scripts/python.exe pkp.py mod pack build/t_4c63985a/shinydex-gyarados-mat1  -o build/pkmod
.venv/Scripts/python.exe pkp.py mod pack build/t_4c63985a/shinydex-gyarados-mat1b -o build/pkmod
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/verificar_frio.py --variante a
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/verificar_frio.py --variante b
```

`build_mod.py` parte del fdata v7 (comprueba sha `1ef6f12f…` y que su g1m es el del
dump), reemplaza solo la entrada `0x709613eb` con `fdata.slot_entry` + `fdata.repack`
(zlib con estrategia por defecto y reserva `Z_FILTERED`, misma ranura de 207.792 B;
`uncompressed_size` 352.200 → 352.212), y verifica entrada por entrada que las 7.711 entradas son iguales
al v7 salvo la del g1m, y que los bytes distintos caen dentro de su ranura
(`[19559952, 19767744)`, 918–920 tramos, todos dentro). El fdata resultante mide lo
mismo que el v7 (719.767.549 B).

`verificar_frio.py` (por variante, en `build/t_4c63985a/copia_<v>/`):
1. copia el `.fdata` del dump → md5 `8a939757cd43d32ed5c2713173b87e74`;
2. desempaqueta el `.pkmod` (`zipfile`) y comprueba `mod.toml` (id, size, sha256) contra
   el payload, y que payload = construido;
3. sobrescribe el fichero de la copia con el payload (lo que hace el cargador de mods);
   md5 tras aplicar: `32e449a2c5dbbde38f4d715bd3b7d779` (A), `8d257fb392168d0c3f39d0cf22c7d8e3` (B);
4. roundtrip: `fdata.repack(copia, tmp, None)` → byte a byte idéntico;
5. relee el g1m aplicado con `g1m.parse_g1m` (0 problemas; 4 chunks, GM1G 9 secciones),
   geometría idéntica al dump (v=4349, idx=19146, tris=6382), materiales y submallas
   esperados, g1t: los 5 repintados difieren del dump y los otros 9 son iguales;
6. contra el dump: 6 de 7.711 entradas distintas (`0x709613eb` + 5 g1t), 0 bytes
   distintos fuera de sus ranuras; el dump sigue `d7103a51…`.

Validaciones del kit (`validaciones.txt` A, `validaciones_b.txt` B): `mod validate`
carpeta y `.pkmod` → `OK (0 errores, 0 avisos)`; `mod apply --dry-run` → sin parches
activos, OK; `mod try --seco` → validado contra la romfs de Recompia, instalaría y
escribiría `modtopia.toml` (en seco). Empaquetado repetido dos veces → mismo sha256.

## 5. Artefactos y hashes

| artefacto | bytes | sha256 |
|---|---|---|
| `build/pkmod/shinydex-gyarados-mat1-0.1.0.pkmod` (A) | 711.982.788 | `e3a099319cf0388f23cd0af7f75b26e3144cbcf52e42d8b3d32f7c76b92b60ed` |
| payload A `0x738d2a35.fdata` | 719.767.549 | `959682633ee1adee11d4fd4cf198aee7f5b59c2f690c7cb6f6874a0cdfa2df70` |
| g1m A `build/t_4c63985a/g1m_709613eb.mat1.bin` | 352.212 | `bea89017d5bc1c9608e8133df39dca941f029ce44447e4da76dc52583e58a0a2` |
| `build/pkmod/shinydex-gyarados-mat1b-0.1.0.pkmod` (B) | 711.982.734 | `b02117a357f9ac7447af05d65fbf241fc6af11f3bb26a16b57eac6f0cc166c21` |
| payload B `0x738d2a35.fdata` | 719.767.549 | `5dae62867e6227f7fb1f0ba457f79192e41af4ea289c483d61ec6b7395692cbf` |
| g1m B `build/t_4c63985a/g1m_709613eb.mat0b.bin` | 352.212 | `d4869bd3f2b6364d224c050958805e19477803d5cac032bbf0ae5bc4b8123613` |
| g1m base (v7 = dump) | 352.200 | `b070bd2ede80008f5f87f5966ae120e22277bc07195e7236d97c1fbd93fdba42` |
| fdata v7 | 719.767.549 | `1ef6f12f0d4943536491541685e03958d1f78e64e62bb9aae81ded44aaf66234` |
| dump `0x738d2a35.fdata` | 719.767.549 | `d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba` |

`build/` no va a git (symlink a disco D:); los scripts, salidas y json de evidencia sí
(`informes/t_4c63985a/`).

## 6. Predicción y cómo leer la captura

- **A**: rojo con parches crema y blancos en corona (50 % crema), frillo, espigas,
  aletas dorsal/mejilla y sobre todo aleta_cola (61 % crema) y mandíbulas/boca (71 %
  crema). Si esos parches salen **claros** (≈ `(230,215,123)` crema y rojo ≈
  `(216–240,48,48)`, sin `(144,0,0)`/`(120,0,0)`): el oscuro venía del material de mat0
  y B es el candidato a arreglo limpio. Si salen **oscuros** (granate/crema apagada):
  el material no es la causa; quedaría COLOR de vértice o normales y se para.
- **B**: cabezas siguen rojo puro del v7 (sin parches crema), con SHADING 1×1, NORMAL y
  DIRT de mat1. Si sale rojo claro donde antes había `(144,0,0)` → causa = mapas de
  mat0; si sigue oscuro → el bloque MATERIALS no decide el color y la causa es otra
  (shader 0 seleccionado fuera del g1m, COLOR o normales).
- En ambos casos: **solo vale la captura de G1 (mundo) y G2 (Pokodex)**; el render
  offline no cuenta. La aritmética de UV/textura de este informe tampoco.

## 7. Deshacer

- No instalar el `.pkmod`: nada del dump/save cambia (dump verificado intacto tras las
  pruebas). Si se instaló: `pkp mod uninstall shinydex-gyarados-mat1` (o `-mat1b`).
- Los `.pkmod` están en `build/pkmod/`, fuera de git. Construcciones en
  `build/t_4c63985a/` (`shinydex-gyarados-mat1`, `...-mat1b`, `copia_a`, `copia_b`,
  `g1m_*.bin`). Nada de la receta v7 ni de los g1t se ha tocado.

## 8. Cómo se rehace

```
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/uv_mat1.py       # medida atlas/UV
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/prediccion.py    # predicción por pieza
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/patch_g1m.py --variante a
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante a
.venv/Scripts/python.exe informes/t_4c63985a/evidencia/build_mod.py --variante b
```
