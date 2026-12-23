# t_6f7eefdb · Censo 3.0.0 `textpool`: qué es cada bloque y quién lo referencia
**Fecha:** 24-dic-2026 · **Tarjeta:** `t_6f7eefdb` (perfil `worker`) · **Kit:** `C:/Proyectos/dev/contentreform-kit`, rama `master`; sobre el commit `852b59a` de esta misma tarjeta se añade este pase (s16, s17, `CATALOGO_TEXTPOOL`, §4.6 y test). Los cambios sin commitear de otras tarjetas no se tocan.
**Dump, solo lectura:** romfs 3.0.0; `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`. No se escribió en el dump ni en el vault. Sin texto del juego en el repo: solo ids, cifras y nombres de tabla.
**Marcas:** `[P]` = medido con la salida que se cita; `[NP]` = no demostrado.

## Resultado (pase 2: búsqueda en la comunidad + catálogo por contenido)

1. **Búsqueda en fuentes de la comunidad** [P: s17, salida literal en `out/s17-busqueda-comunidad-out.txt`]. `build/refs` no existe (`build` → `D:/Proyectos-build/contentreform-kit-build`). Miradas: `pokopia-f2/taller/refs/{Kissaki,RDBExplorer}`, `pokopia-f3/taller/refs/vgmstream`, `pokopia-tools/build/pokohex` (clon de berichan/PokoHex, HEAD `cd285bf`), `pokopia-stgdat/taller/pokohex`; bajadas PokoHex `main` (`2de3651`) y, por API, `umin135/KashiraModManager`, `DeathChaos25/fdata_dump`, `eArmada8/yumia_fdata_tools`. `grep -rniE '\btextpool\b|\btext_pool\b'` → **0** en PokoHex, Kissaki y RDBExplorer; **0** en los tres repos; **0** en `Switch2/fork-src`, `pokopia-native` y `eden-trace`. **No existe tabla de catálogo de bloques ni lista de ids de las 298 `textpool` en la comunidad.**
2. **PokoHex no sirve de referente aquí** [P: s17 §3–4]. Lee tablas de texto con ids fijos (`GameAbilityDumper` 4942/61, 2332/128; `GameCatalogueDumper` 4933+shift/1024×8, 4537+shift/501×12; `GamePhotoDumper` 5059+shift/101, 4870, 4141; `GameItemDumper` nombres 4453–4461+192), pero en el dump esos ids no tienen esas geometrías (`#4942` 51 filas, `#2332` 64, `#4933` 11, `#4537` 201, `#5059` 64, `#4870` 11, `#4141` no es textpool, `#4646`/`#4650` 51): no son trasladables sin conciliar versión.
3. **Catálogo comunitario encontrado: `ChicoEevee/PokopiaTexts`** (github; commit `4941282`, 10-dic-2026, «3.0.0 Update»; tarball sha256 `65dbe035bff265781427cd5e8607c69d237afcf702c6c43eb9757bc1bb6dbbc8`; 291 JSON × 9 idiomas + `all/`; sin ids de entrada). Cruzando por igualdad de texto en la misma fila y en los 9 idiomas contra los 298 bloques [P: s16, `out/s16-comunidad-out.txt`]: **283/283 bloques con idioma casan exacto = 2.547 tablas / 40.188.912 B = 98,51 % de las 2.684 textpool (100 % de los bloques con idioma)**; un nombre distinto por bloque, 0 empates, 0 etiquetas repetidas. Es nombre de **contenido**, no referente de campo: `registry.CATALOGO_TEXTPOOL` (283 entradas) + `catalogo-comunidad-3.0.0.tsv`.
4. **Los 10 verificados casan con su nombre de catálogo**: 2412 `HabitatChallenge_Hint`, 2421 `HabitatChallenge_Title`, 4806 `Habitat_Description`, 5211 `Pokemon_Name`, 5220 `Move_Name`, 5229 `Move_Description`, 5355 `Specialty_Name`, 5409 `Specialty_Message`, 5454 `Tips_Text`, 5463 `Tips_Title` [P: s16].
5. **Familias**: diálogo 142/142 (`Story_Event*` 100, `PokemonTalk_Personality*` 18, `PokemonChat_Pair*` 15, `PokemonTalk_Special*` 2, `Habitat_FirstMeet*` 2, `Story_Gate`, `Story_Special`, `Professor_Talk`, `Professor_Research`, `Shop_Craft_Dialogue`), `texto_con_marcas` 41/41, `etiqueta_corta` 79/79, `texto_largo` 19/19, `dialogo_parcial` 2/2 [P: s16].
6. **Fuera de bloques**: `#4905`–`#4913` = `Item_Description` (1.746 filas con texto de 4.000; 1746/1746 en los 9 idiomas); bloque rechazado `#4932`–`#4940` = `Language_Name` (11 filas, 9 tablas exactas) (`registry.CATALOGO_FUERA_DE_BLOQUES`); los sueltos `#1625`, `#1722` no casan; 14 bloques sin idioma no casan [P: s16 §3–4].
7. **16 grupos del catálogo sin bloque**: `Building_Name#Name/AtLocation`, `Habitat_Name#Name/AtLocation`, `Item_Name#Singular/SingularCase/Plural/Unit/UnitCase/UnitPlural`, `Location_Facility#Name/AtLocation`, `Pokemon_SpeciesName`, `Story_Prologue`. Las variantes apuntan a las tablas de nombres `#4914`–`#4922` (contienen cadenas suyas), fuera de textpool [P: s16].
## Salida literal (extracto de `out/s16-comunidad-out.txt`; completa en el fichero)

```
catalogo: 291 ficheros por idioma, 299 grupos con variantes, 43894 claves ES no vacias
== bloques con idioma (283) ==
exactos contra catalogo: 283 bloques, 2547 tablas, 40188912 B = 98.51% de los 40795192 B textpool
sin exacto: 0 bloques, 0 B
exactos con empate ES a 1er voto: 0
etiquetas repetidas entre bloques exactos: []
== por familia (exactos / bloques con idioma) ==
  dialogo          142/142 bloques   31565336 B
  dialogo_parcial    2/  2 bloques     192208 B
  etiqueta_corta    79/ 79 bloques    3078720 B
  texto_con_marcas  41/ 41 bloques    4845424 B
  texto_largo       19/ 19 bloques     507224 B
== 15 bloques sin idioma ==
  4932-4940 N=11 -> Language_Name  votos=9 exacto=si hits=81/81/81
== Item_Description: #4905-#4913 frente al catalogo ==
  entrada #4905 (ja): catalogo=1746 filas=4000 match=1746 no_vacias=1746 -> exacto
  (las 9 entradas #4905-#4913, exacto 1746/1746)
== sueltos frente al catalogo (cualquier idioma y etiqueta) ==
  #1625 count=306 no_vacias=291 top=sin coincidencia >=3
  #1722 count=256 no_vacias=72 top=sin coincidencia >=3
```
## Confianza y límites

- El cruce s16 es igualdad literal de cadena en la misma fila y en los 9 idiomas, contando todas las filas no vacías (`hits == no_vacías del bloque == no vacías del catálogo`); no es coincidencia estadística. La fuente es un catálogo de nombres de la comunidad: no demuestra qué campo del binario lo consume (eso sigue siendo el `referente` de §4.6: 10 bloques / 90 tablas / 4,32 %).
- El catálogo no está en el repo: se descarga en `build/t_6f7eefdb/comunidad/` (ver `LEEME.md`); los tests no dependen de él (comprueban cobertura/coherencia de `CATALOGO_TEXTPOOL`).
- PokoHex, Kissaki, RDBExplorer, KashiraModManager, fdata_dump, yumia_fdata_tools, fork-src, pokopia-native y eden-trace: 0 rastro de `textpool`; la única fuente útil hallada es `ChicoEevee/PokopiaTexts`.
- Sin RE nueva, sin prueba en juego, sin `git push`. Suite completa: 4 fallos previos ajenos; ver §Pruebas.
## Ficheros

- Nuevos de este pase: `informes/t_6f7eefdb/sondas/s16_comunidad.py`, `s17_busqueda.sh`; `out/s16-comunidad-out.txt`, `out/s17-busqueda-comunidad-out.txt`; `catalogo-comunidad-3.0.0.tsv` (298 filas); `docs/CENSO-3.0.0.md` §4.6; `pokopia/tables/registry.py` `CATALOGO_TEXTPOOL`/`CATALOGO_FUERA_DE_BLOQUES`; `tests/test_censo300_specs.py::test_censo300_catalogo_comunitario_de_los_bloques_con_idioma`.
- Del pase 1 (commit `852b59a`): `out/s10..s15`, `censo-bloques-3.0.0.tsv`, `BLOQUES_TEXTPOOL` (10), 13 tests.
- Reproducir: `LEEME.md`. Target `pytest tests/test_censo300_specs.py -q` → 14 passed.
