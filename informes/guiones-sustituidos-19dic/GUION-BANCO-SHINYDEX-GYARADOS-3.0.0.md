# Guion de banco — Shinydex piloto 3.0.0: Gyarados repintado (g1t propios)

> **Sustituido (19-dic-2026, `t_a8976b70`):** el guion vigente es
> `docs/GUION-BANCO-UNICO-3.0.0.md` (un solo `.pkmod` con texto + H0 + Shinydex Gyarados). Este
> documento queda como referencia histórica de su capacidad.

Mod: **`shinydex-gyarados@0.1.0`** (carpeta `build/shinydex-gyarados`, paquete
`build/pkmod/shinydex-gyarados-0.1.0.pkmod`, base **3.0.0**, Recompia 0.25.7 en
`C:/games/switch2/Recompia-0.25.5`). El `.pkmod` **no se guarda en el repo** (`build/` está
ignorado) y **no es distribuible** (ver «Límites»).

Es un **piloto local de overlay**: el paquete declara un `[[romfs]]` que sustituye
`motor_asset_re/KIDS_PLATFORM_OUNCE/0x738d2a35.fdata` (el bundle de personajes 3.0.0) por una
copia generada desde el dump del usuario en la que solo cambian los bytes de **5 g1t DXT1
1024×1024** de Gyarados. Nada del juego viaja en el repo: el repo lleva la receta
(`tools/modelos/shinificar.py`) y este guion.

## 0. Causa raíz del cuelgue del primer paquete (medido el 19-dic-2026)

El primer paquete (`payload` 722.814.333 B, sha256 `44121b84…`) metió las 5 g1t como
**entradas crudas** (`fdata.write_entry` + `fdata.repack`): el `.fdata` creció +3.046.784 B y
**todas las entradas posteriores se desplazaron**. El juego lo rechaza por el layout, no por la
forma cruda:

- `root.rdb` (6.156.592 B, 65.017 registros `IDRK`) y `root.rdx` (360 B, 46 fdatas) viven en
  `motor_asset_re/KIDS_PLATFORM_OUNCE/`; cada registro de `root.rdb` guarda
  **(fdata_index, fdata_offset, entry_size)** del asset. `root.rdx` asigna índice **24** →
  `0x738d2a35`; son **7.711 registros**.
- En el dump los 7.711 registros coinciden 7.711/7.711 con `(offset, entry_size)` de las
  entradas de `0x738d2a35.fdata` (`scratch/16_salida.txt`, `scratch/22_salida.txt`).
- En el payload crudo coincidían 4.019, con **offset distinto 3.691 y tamaño distinto 1** →
  3.692 de 7.711 (47,9 %) apuntaban a bytes que no eran su entrada `IDRK`.
- Síntoma: con ese paquete el juego se queda en la pantalla de carga con Ditto (0 apariciones
  de `j.travel: solo past the title` en 189 s, `pkp-loop-shinydex-1935.log`); con solo el
  banco arreglado llega al título en 25,85 s.
- **No es la forma cruda:** los skins reales de la comunidad que cargan en Recompia también
  meten entradas crudas (Aller123 `mods/738353`: 11 crudas, flags `0x0`; WibiDev `mods/736659`:
  21 crudas) y **entregan `root.rdb` + `root.rdx`** junto a su `.fdata`; en su `.rdb`, 11/11
  registros coinciden con su `.fdata` (`scratch/15_salida.txt`, `scratch/05_salida.txt`).

**Formato comprimido (resuelto y medido):** cada trozo de `0x4000` B descomprimidos es
`<H zsize><Q zchunk_checksum(trozo comprimido)>` + zlib; al final terminador `<H 0>`.
`zchunk_checksum` es la función de `eArmada8/yumia_fdata_tools` (`yumia_mod_lib.py`, GPL-3.0,
misma licencia que el kit): semillas de 32 palabras de 64 bits + ventana de 0/8/16/24 B sobre el
trozo **comprimido**. Contrastado: acierta **178.795/178.795** trozos de las 7.678 entradas
comprimidas del dump (`scratch/16_salida.txt`); con zlib stock 1.3.2 nivel 6 se reproducen
**byte a byte** los 43 trozos de cada una de las 5 entradas (`scratch/13_salida.txt`). Los 4
primeros bytes de los metadatos son el crc32 de los bytes guardados en 7.678/7.678 comprimidas
+ 33/33 crudas.

**Arreglo:** las 5 g1t se reescriben **en su misma ranura** (`fdata.slot_entry`/
`inject(route="slot")`): mismo `offset`, mismo `entry_size`, mismos `entry_type`/`type_ktid`/
`flags`/`metadata_size`, datos comprimidos en el formato del juego, crc32 de metadatos al día y
el hueco restante a ceros. Nivel 6 para 3 de las 5 y nivel 9 para las otras 2; las 5 caben en su
`compressed_size` original, así que **no se mueve nada** (`scratch/20_salida.txt`).

| g1t | offset | entry_size | compressed_size | nivel | relleno | terminador |
|---|---|---|---|---|---|---|
| `0x68f55f96` | 302208240 | 47576 | 47488 | 6 | 1488 | +46000 de 47488 |
| `0x255da9c0` | 302255824 | 47761 | 47673 | 6 | 1538 | +46135 de 47673 |
| `0xb25fcecf` | 303307504 | 263119 | 263031 | 6 | 58267 | +204764 de 263031 |
| `0xfd33cf35` | 303570752 | 49035 | 48947 | 9 | 949 | +47998 de 48947 |
| `0xb99c195f` | 303619792 | 48490 | 48402 | 9 | 622 | +47780 de 48402 |

Resultado medido (`scratch/22_salida.txt`, workspace `t_f6fb45e7`): 7.711 entradas con el mismo
orden, mismo `(offset, entry_size, flags, entry_type, type_ktid, metadata_size)` que el dump;
**solo cambian bytes dentro de las 5 ranuras** (1.847 tramos, 453.631 bytes, 0 tramos fuera);
`root.rdb` coincide **7.711/7.711**; las 5 entradas son comprimidas válidas (43/43 checksums
por entrada, crc32 de metadatos OK, terminador + ceros, descomprimido == `read_entry` y g1t
DXT1 1024×1024 de 9 mips).

## 1. Receta (propia; parámetros en `tools/modelos/shinificar.py`)

Cadena medida en `informes/t_4f07ea2a/INFORME.md`: forma **121** → `DEF_MODEL_PKG` **126**
(`PM00130_GYARADOSU_00_00`) → modelo oid `0x96e42e0b` → g1m `0x709613eb` → ktid `0xefb6f7f0`
→ 23 filas `(slot, texobj)` → 15 g1t distintos.

- **Selección** (por geometría medida, no por nombre): los g1t **DXT1 1024×1024** del ktid,
  5 distintos — hashes `0x68f55f96`, `0x255da9c0`, `0xb25fcecf`, `0xfd33cf35`, `0xb99c195f`
  (slots 0, 1, 4, 5, 6; los slots 17/18 repiten 11/12). **No** se tocan: BC5 1024×1024
  (slots 3/8), BC4 (slot 9), DXT1 256×256 (slots 11/12/17/18), BC5 256×256 (14/20) ni las 1×1
  compartidas (`0xff13f726`, `0xfdee9ff5`, `0x3948b442`).
- **Regla de color (HSV, una variable: el tono):** se repintan los píxeles con saturación
  `S ≥ 0.20` y tono en `[170°, 230°)` (banda azul/cian); su tono gira **+160°** (mod 360)
  conservando S y V. Azul-cian ≈195° → rojo ≈355°; azul profundo ≈225° → naranja ≈25°.
  Blanco/gris, crema/amarillo (≈50-60°), rojo oscuro/boca y negro quedan fuera de la banda.
- **Todos los mips** de cada g1t; por bloque 4×4: solo los bloques que tocan la banda se
  sustituyen (codificados con etcpak BC1), los demás conservan sus 8 B originales.
- **Escritura:** cada g1t modificado se mete **en su misma ranura comprimida** (`fdata.slot_entry`,
  la forma de `inject --route slot`): trozos de `0x4000` B con zlib (nivel 6 o, si no cabe,
  nivel 9), cabecera `u16 zsize + u64 zchunk_checksum`, terminador `u16 0` y ceros hasta
  `compressed_size`; crc32 de los 4 primeros bytes de metadatos al día. Se reempaqueta la copia
  (`fdata.repack`) y las demás 7.706 entradas se copian byte a byte. Así el layout del `.fdata`
  no cambia y `root.rdb`/`root.rdx` siguen valiendo (§0).

Medidas (salida literal en el workspace de la tarjeta, `scratch/08_verifica_fdata.txt`):

| g1t | slots | píxeles repintados (mip0) | bloques 4×4 cambiados | azul-banda antes → después | meanRGB antes → después |
|---|---|---|---|---|---|
| `0x68f55f96` | 0 | 524.085 / 1.048.576 (49,98 %) | 33.119 / 65.536 | 49,98 % → 0,00 % | [125.8, 175.3, 200.1] → [214.1, 116.3, 116.8] |
| `0x255da9c0` | 1 | 524.643 (50,03 %) | 33.132 | 50,03 % → 0,00 % | [125.7, 175.3, 200.1] → [214.0, 116.2, 116.8] |
| `0xb25fcecf` | 4 | 978.897 (93,35 %) | 61.544 | 93,35 % → 0,00 % | [6.3, 103.3, 238.1] → [228.8, 96.0, 22.4] |
| `0xfd33cf35` | 5 | 637.966 (60,84 %) | 41.188 | 60,84 % → 0,00 % | [120.5, 194.5, 194.9] → [233.2, 116.8, 89.3] |
| `0xb99c195f` | 6 | 638.519 (60,89 %) | 41.177 | 60,89 % → 0,00 % | [120.4, 194.5, 194.8] → [233.0, 116.7, 89.1] |

Relectura contra el dump (`scratch/08_verifica_fdata.txt`, `verificar_shinydex.py`):
7.711 entradas origen / 7.711 destino, mismos `name_hash`; `entry_type`/`type_ktid`/
`metadata_size` intactos; **solo 5 payloads distintos**, todos `g1t` (los 5 de la tabla).
Tras el arreglo, la relectura de las 5 ranuras da la misma g1t repintada byte a byte
(`scratch/22_salida.txt`).

Hashes y tamaños:

- dump `0x738d2a35.fdata`: 719.767.549 B, sha256 `d7103a512d173309ffd9af157741398b3ecffb284c498f38caca851e9d452cba` (mtime 2026-12-15; intacto tras la sesión).
- `payload/…/0x738d2a35.fdata` (arreglado, ranura): **719.767.549 B** (igual que el dump), sha256 `652455cb6a2f1d54ec2ef8064b6921dd062af4a7eaa2b84994dec241c78e5fee`.
- `shinydex-gyarados-0.1.0.pkmod` (arreglado): **712.319.075 B**, sha256 `484ec6fb6a5b19c764dbf2b5cddd94d72a8d979a53ba227cf06073ace3320b71` (2 entradas: `mod.toml`, el `.fdata`; el sha256 del `.fdata` dentro del zip coincide con el de disco y con el del `mod.toml`).
- Paquete anterior (rechazado, causa de §0): `payload` 722.814.333 B, sha256 `44121b8476037c3153cca8955bf50e359aa8ba73acd0a03e5168dfc82e0f4012`; `.pkmod` 712.286.077 B, sha256 `eb8014ef0d12b347f649f1e6b5df5087e608e4fbc4363f8b566e4b6d16975874`.
- Contenedor base: `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`, `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`.

## 2. `[NP]`/`[P]` de la Pokodex (medido en el dump 3.0.0, solo lectura)

- `[P]` **Dónde viven los nombres de texturas de UI**: 4.751 entradas `texinfo` (tipo `0xF20DE437`) en 5 `.fdata` (`0x00011c54`, `0x05d525ae`, `MountPoint_1/0x00176283`, `MountPoint_2/0x0017d6e2`, `MountPoint_3/0x00184b41`); en `0x00011c54.fdata` cada `texinfo` (índice i) va seguido de su `g1t` (índice i+1). Nombres propios de la Pokodex:
  - **Atlas de UI de la Pokodex**: `texinfo[358]` `0x92c1f2f7` (234 nombres) → `g1t[359]` `0x3428e102` (14 texturas BC7, 2048×2048/512×512/64×512…): `0300_base_pokedex_details_tab`, `0300_base_pokemondetail_report_00..03`, `0300_icon_pokemondetail_category_*`, `0300_prt_dex_open_*`.
  - **Iconos genéricos**: `texinfo[372]` `0xf552e8cf` (479 nombres) → `g1t[373]` `0xa0ce9914` (2× 2048×2048 BC7): `icon_dex_pokemon`, `icon_dex_habitat`, `icon_common_pokemon`, `icon_pokemon_type_00..18`, `icon_help_pokemon_base_*`.
  - **Signo de interrogación**: `texinfo[2492]` `0x83d0e543` → `g1t[2493]` `0x35c42179` (512×512 DXT5), nombre `icon_pokemon_hatena`.
  - `texinfo[356]` `0x93663af2` → `g1t[357]` `0xf08014c2` (37 texturas): `0200_win_talk_zukan_3_*`, `0213_base_pokemon_inventory`, `0220_base_yokoro_pokemon`; `texinfo[378]` `0x2e97575a` → `g1t[379]` `0x4dd5192b`: `FurniturePattern_Pokemonshirts*` (122 nombres). Nada de esto es un icono de especie.
- `[P]` **No hay tabla de iconos por especie en los `texinfo`**: en los 4.751 `texinfo` de todo el dump no aparece ningún `icon_pokemon_<especie>` ni lista >300 de iconos de Pokémon (solo los prefijos de arriba: tipos, genéricos, `hatena`, categorías de detalle y `help`). Tampoco en el ktid de Gyarados hay textura de icono (15 g1t, todos del modelo).
- `[P]` **Modelo 3D**: el modelo oid `0x96e42e0b` solo lo referencian 2 objetos `0xc4b9b28d` (prop `0x0b6e1578`): `0x58f6a03e` (eid `0x2082ad97`, 106 props; el de la cadena de la forma: loader `0x61ad16cf` → `0x294e5f8c` `0xd186ceeb` → `0x58f6a03e`) y `0x293f8bc7` (eid `0x97485e9b`, 81 props; **0 referenciadores** en propiedades KOD). Ambos `kidsobjdb` están en `0x2943e4da.fdata`; el g1m `0x709613eb`, el ktid y los g1t están en `0x738d2a35.fdata`.
- `[NP]` Qué es el segundo `0xc4b9b28d` (`0x293f8bc7`) y si la página de la Pokodex lo usa (y por tanto si el modelo de la Pokodex es el mismo): no hay referencia en el grafo KOD y no se ha ejecutado el juego. Si la Pokodex pinta el modelo en vivo, sale de `0x738d2a35.fdata` y **este mod ya lo repinta**; no hace falta tocar la UI.
- `[NP]` Si los iconos de especie existen como bitmap fuera de los `texinfo` (p. ej. generados en runtime desde el modelo, o en un bundle sin nombres) y qué atlas usa la lista de especies de la Pokodex. Este piloto **no toca** la UI: no se ha localizado ningún bitmap de icono de especie.
- `[NP]` El papel de cada slot (albedo/normal/máscara) no está etiquetado; la selección es por formato/tamaño y distribución de tono (los 4 `0x68f55f96/0x255da9c0/0xfd33cf35/0xb99c195f` son albedo por contenido visible: cuerpo/mandíbula/barriga; `0xb25fcecf` es azul saturado al 100 % y se repinta por la misma banda).

## 3. Instalar y retirar (lo hace Edu; el worker no toca Recompia ni lanza el juego)

```sh
cd C:/Proyectos/dev/contentreform-kit
# instalar (copia el .pkmod a mods/ y lo añade a mods/modtopia.toml):
python pkp.py mod try build/pkmod/shinydex-gyarados-0.1.0.pkmod --recompia C:/games/switch2/Recompia-0.25.5
# alternativa manual si se prefiere: copiar el .pkmod a C:/games/switch2/Recompia-0.25.5/mods/
# y añadir "shinydex-gyarados" a `order` en mods/modtopia.toml
# retirar:
python pkp.py mod uninstall shinydex-gyarados --recompia C:/games/switch2/Recompia-0.25.5
```

Al terminar la prueba, retirar y reiniciar: el juego vuelve a servir su `0x738d2a35.fdata`
(sha256 `d7103a51…`, el dump no se ha tocado).

## 4. Pasos

1. Instalar el `.pkmod` (§3) y **abrir Recompia** (`C:/games/switch2/Recompia-0.25.5/Recompia.exe`);
   si pide **Set up**, pulsar y esperar; **Play** y entrar en la partida guardada.
   El juego lo enciende y lo apaga **Edu**.
2. Buscar un **Gyarados** en el mundo (o abrir su ficha en la **Pokodex**). Para el control
   negativo, mirar otro Pokémon cualquiera y cualquier pantalla de UI.
3. Mirar cada fila de la tabla y firmar sí/no. Al acabar: retirar (§3), reiniciar y confirmar
   que Gyarados vuelve a sus colores.

## 5. Qué mira Edu — una firma por fila

| Fila | Predicción LITERAL | Dónde se mira | Qué significa si falla |
|---|---|---|---|
| **R1** | En el mundo, Gyarados se ve con **el cuerpo antes azul/cian ahora rojo intenso**; el lomo/zonas de azul profundo quedan **naranja**; la barriga crema/amarilla, el blanco de las aletas/dientes, la boca roja oscura y los detalles negros **no cambian**. Silueta, tamaño y animaciones iguales. | Un Gyarados en el mundo (overworld). | Sigue azul: el juego no cargó el `.fdata` del payload (mira `mods/modtopia.toml`, que el paquete esté en `mods/` y que `pkp.log` lo liste como reemplazo de `0x738d2a35.fdata`); con rojo/naranja en el cuerpo y la barriga también teñida: revisar `MIN_SAT`/banda. |
| **R2** | En combate/otras vistas donde el mismo modelo use los slots 1/5/6 (mismas texturas duplicadas), el patrón de color es **el mismo** que R1 (cuerpo rojo, lomo naranja, barriga crema intacta). | Encuentro/combate con Gyarados. | Distinto de R1: alguna textura del ktid no era duplicado y quedaría sin repintar (`[NP]` papel de slots); anotar cuál. |
| **R3** | La ficha de la **Pokodex** de Gyarados, si muestra el modelo en vivo, sale con **los mismos colores que R1**; los textos, pestañas, iconos de tipo y de hábitat de la UI se ven **iguales** que antes. | Pokodex → ficha de Gyarados. | Modelo azul en la Pokodex: la página usa otro bundle/modelo (ver `[NP]`); UI dañada: no debería (el mod no toca `0x00011c54.fdata` ni el contenedor). |
| **R4** | **Control negativo**: cualquier otro Pokémon (el inicial o el primero que aparezca) conserva sus colores; la interfaz general, textos y demás pantallas quedan igual; no hay cuelgues ni errores de carga. | Otro Pokémon y UI general. | Otro Pokémon cambia de color o el juego falla: el loader no acepta el `.fdata` en ranura (ver §0 y §8). |
| **R5** | Tras **retirar** el mod y reiniciar, Gyarados vuelve a verse **azul/cian** como antes (no queda nada en el dump). | Mundo, tras `mod uninstall` + reinicio. | Sigue rojo: el `.pkmod` no se retiró de `mods/`/`modtopia.toml` o Recompia cacheó el payload en `mods/.modtopia/`. |

## 6. Validación hecha (19-dic-2026; salidas en los workspaces `t_06cae72a/scratch/` y `t_f6fb45e7/scratch/`)

- `python pkp.py mod validate build/shinydex-gyarados --container C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
  → `resultado: OK (0 errores, 0 avisos)` (`t_f6fb45e7/scratch/23_validate_try.txt`; el
  contenedor solo se lee: md5 iguales a los declarados).
- `python pkp.py mod validate build/pkmod/shinydex-gyarados-0.1.0.pkmod` →
  `OK (0 errores, 1 avisos)` (el aviso es «sin contenedor»).
- `python pkp.py mod apply build/shinydex-gyarados --dry-run --container <copia>` →
  `resultado: OK`, `ningun parche activo tras evaluar when: no se escribe nada`
  (`t_06cae72a/scratch/06_apply_dryrun.txt`): es un mod de overlay sin `edits`/`text`, el
  dry-run lo valida y no escribe.
- `python pkp.py mod try build/pkmod/shinydex-gyarados-0.1.0.pkmod --seco --recompia C:/games/switch2/Recompia-0.25.5`
  → validado contra el romfs 3.0.0, `instalaria: …/mods/shinydex-gyarados-0.1.0.pkmod`,
  `order += "shinydex-gyarados"`, sin escribir (`t_f6fb45e7/scratch/23_validate_try.txt`).
- Relectura del payload contra el dump (`t_f6fb45e7/scratch/22_salida.txt`): 7.711/7.711
  entradas con el mismo layout; solo 5 payloads distintos, los 5 g1t esperados; 1.847 tramos
  distintos (453.631 B) todos dentro de las 5 ranuras; 5/5 ranuras con 43/43 checksums de
  trozo, crc32 de metadatos OK, terminador + relleno a ceros, descomprimido == `read_entry`;
  `root.rdb` 7.711/7.711 (dump) y 7.711/7.711 (payload). Hoja visual antes/después
  (`t_06cae72a/scratch/verifica/comparativa_antes_izq_despues_der.png`): en las 5 texturas el
  azul/cian pasa a rojo/naranja y blanco/crema/rojo oscuro/negro quedan intactos.
- Suite del kit con el intérprete declarado (python 3.11.15, zlib 1.3.2):
  `956 passed, 116 skipped`; `tests/test_fdata_write.py`: `24 passed` (incluye
  `zchunk_checksum`, `chunked_compress`, `inject(route="slot")` y los casos de «no cabe» y
  «entrada cruda»).
- Dump intacto: sha256 del `0x738d2a35.fdata` `d7103a51…` igual al anotado como
  `original_sha256`. Recompia/mods sin tocar por el worker.

### 6.b Prueba de arranque (obligatoria antes de entregar) — **PASA**

Ejecutada por el asistente el 19-dic-2026 a las 20:29 con `Recompia-0.25.5/pkp.exe --log pkp.log`
base 3.0.0 (el worker no lanza el juego). Evidencia literal releída de
`C:/games/switch2/Recompia-0.25.5/pkp.log` (474.792 B, mtime 20:30:06; copia de las líneas en
`t_f6fb45e7/scratch/24_arranque_evidencia.txt`):

- Instalado con `pkp mod try`: `mods/shinydex-gyarados-0.1.0.pkmod` sha256
  `484ec6fb6a5b…320b71` (igual a la entrega) y payload
  `mods/.modtopia/shinydex-gyarados-0.1.0-484ec6fb6a5b/payload/…/0x738d2a35.fdata` sha256
  `652455cb6a2f…8e5fee`. `mods/modtopia.toml`:
  `order = ["community_achievements", "fs-retirados", "shinydex-gyarados"]`.
- `[ 12.887645] mods: on shinydex-gyarados 0.1.0 [data] [gameplay] [gameplay]`
- `[ 13.097556] fs: RomFS image from nup_dump/base/romfs: 48 files, … 10187802503 bytes`
- `[ 13.097712] fs: RomFS: 1 of the 48 files come from the mods' folder
  …\mods\.modtopia\shinydex-gyarados-0.1.0-484ec6fb6a5b\payload, 1 of them replace a game file`
  → Modtopia **sirve el `.fdata` del `payload` tal cual** (no lo recomprime ni lo recorta).
- `[ 15.996833] j.quest: solo quest-table | in: the quest table filled (a save loaded)` →
  **partida cargada a 15,99 s**.
- `[ 40.307170] j.travel: solo past the title 0xa88214` → **título a 40,31 s**; 1.167 repeticiones
  hasta el corte del log en 59,74 s.
- 23 líneas `E` en todo el log, todas del único `watchdog: FREEZE: no frame tick for 10.0 s` de la
  carga inicial del payload (a 10,06 s, antes de montar mods; se recupera, igual que con H0). Cero
  errores de assets, fs o mods.
- El arranque malo comparable (`pkp-loop-shinydex-1935.log`, paquete crudo +3 MB): 0 apariciones de
  `past the title` en 189 s. El control con solo banco: 25,85 s. Los 40,31 s de este arranque
  incluyen el `FREEZE` de 10 s de la primera carga del payload.
- `save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN` md5 `c746b80d4bbb45cffcb08c89beb2e611`
  (intacto). `pkp.exe` lo cerró el asistente tras leer el log.

Con esto **queda cerrado el `[NP]` del loader**: el juego acepta el `.fdata` sustituido con el
layout preservado (`root.rdb` 7.711/7.711) y Modtopia lo sirve desde `payload/`. La firma en juego
de Gyarados rojo (R1-R5) y la Pokodex (§2) siguen siendo las de Edu en el banco.

## 7. Reproducir el build

```sh
cd C:/Proyectos/dev/contentreform-kit
# backend de texturas (el del kit; no hay extra [textures] en pyproject):
#   uv venv --python 3.12 && uv pip install numpy imagecodecs etcpak   (o usar un Python que los tenga)
python tools/modelos/shinificar.py analizar --romfs C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs --form 121
python tools/modelos/shinificar.py construir --romfs C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
    --form 121 --salida build/shinydex-gyarados --paquete-dir build/pkmod
```

## 8. Límites y avisos

- **No distribuible (D-020 / `docs/MOD-FORMAT.md` §11):** un `.pkmod` distribuible no lleva
  `.fdata`; `romfs[]` es para **overlay local** (aquí, la prueba de Edu en su Recompia). Este
  paquete no se publica, no se adjunta al tablero y no se envía a Modtopia/Recompia; queda en
  `build/` (ignorado). Si se quiere publicar, la vía es investigar la escritura en sitio dentro
  de `LD_C0_R.BIN`/`payload` o pedir excepción a D-020.
- **Loader con `.fdata` sustituido — `[P]`:** medido que el rechazo del primer paquete era el
  layout (`root.rdb` con offsets viejos, §0) y no la forma cruda; el paquete arreglado conserva el
  layout exacto del dump y comprime las 5 entradas en su ranura. Prueba de arranque pasada
  (§6.b): `past the title` a 40,31 s y partida cargada a 15,99 s con `shinydex-gyarados` en
  `mods: on`.
- **Recompia/Modtopia sirviendo un `romfs[]` `.fdata` — `[P]`:** `pkp.log` lo confirma:
  `RomFS: 1 of the 48 files come from …\mods\.modtopia\shinydex-gyarados-0.1.0-484ec6fb6a5b\payload,
  1 of them replace a game file`, y el juego llega al título. Modtopia copia el fichero tal cual
  (sha256 del `payload` en `.modtopia` = sha256 del entregado).
- Sin cambios en `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md`, `CANON.md`, `docs/MOD-FORMAT.md`;
  sin commit, push ni release; sin dependencias nuevas en `pyproject.toml`.
- El dump y el save no se han tocado. El worker no ha tocado Recompia ni su `mods/` ni ha lanzado
  el juego: la instalación y el arranque de §6.b los hizo el asistente.
