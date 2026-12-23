# t_a7defe12 · Censo 3.0.0 `textpool`: id→idioma de los bloques de 9

**Hecho**: los 298 bloques de 9 del censo se contrastaron con el bloque declarado `#4905`–`#4913` y con las 9 tablas de nombres `#4914`–`#4922` (`NAMES_LANGS = jp,en,fr,it,de,es,zh-TW,kr,zh-CN`). Se declara `language` en las `TableSpec` de `censo300` para los **283 bloques alineados (2.547 tablas)**; los 15 bloques sin evidencia y los 2 sueltos (`#1625`, `#1722`) quedan `None` (**137 tablas**). Dump solo lectura; sin push.

## Evidencia (solo números)
- Agregado censo por posición (298 tablas, 31.397 no vacías/pos): pos0 kana 688.865; pos1–5 latín; pos6 cjk + `tradicional` 49.269; pos7 hangul 523.488; pos8 cjk + `simplificado` 48.263. El `otro` de pos0 (125.515) y de 6/8 (~90.000) proviene de los bloques anómalos.
- Marcas por posición: pos2 `fr` 13.666, `ç` 4.788, `œ` 260; pos3 `it` 21.353, `ì` 2.482, `ò` 2.095; pos4 `de` 29.364, `ß` 3.406; pos5 `es` 26.570, `ñ` 2.108, `¿¡` 24.432; pos6 `tradicional` 49.269; pos8 `simplificado` 48.263. Las tablas de nombres confirman el orden: `#4916` fr→`m_fr` 724; `#4917` it→`m_it` 448; `#4918` de→`m_de` 4.259; `#4919` es→`m_es` 460; `#4920` zh-TW→`trad` 2.400; `#4921` kr→`hangul` 57.528; `#4922` zh-CN→`simp` 2.464; `#4914` jp→kana 21.136; `#4915` en→`latin_ext` 296 sin marca propia.
- Regla por bloque: guion dominante por posición kana(0), cjk(6), hangul(7), cjk(8) y latín > no-latín en 1–5 (la del bloque declarado). Resultado: 283 aceptados / 15 rechazados, 0 discrepancias entre firma medida y `censo300.idioma()`.
- Rechazados (15): 8 con texto idéntico en las 9 posiciones (`2358`, `2475`, `2484`, `3591`, `4131`, `4176`, `4932`, `4959`), 5 solo ASCII sin marcas (`4374`, `4833`, `5094`, `5184`, `5202`) y 2 mínimos (`4752`, `4761`). De los 283 declarados, 282 tienen alguna marca directa; solo `#2313` carece de ella (guion y texto idéntico en posiciones 6/8).

## Confianza y límites
- Orden posición→idioma: **verified** por firmas y marcas medidas, coincidentes con las 9 tablas de nombres y las descripciones declaradas.
- Idioma de cada bloque: **inference** por alineamiento de 9 y guion dominante (no hay etiqueta por cadena). Las specs siguen con `confidence="inference"`, `fields=()` y destino [NP].
- No se ha comparado contenido entre bloques ni con otra versión del dump; los 15 rechazados y los 2 sueltos quedan sin idioma antes que adivinar.

## Consumidores y qué desbloquea
- `registry`: `language` en las 2.547 specs (nota con la evidencia); `tables.table_name`, `pkp info` y el JSON de CLI muestran el idioma.
- `load._familia` corregido: un bloque declarado de 9 en orden `NAMES_LANGS` es su propia familia (antes dos bloques seguidos con igual `count` se unían en una corrida de 180 y `TargetLocale` resolvía a la última tabla). Los bloques sin idioma no heredan el código del vecino y sin `TargetLocale` siguen siendo familia de 9 sin códigos.
- **Límite**: el `[[text]]` de alto nivel (`id/langs/singular/plural`) es solo de tablas de nombres (slots +0/+2); no se extendió a textpool (una cadena por fila). Lo desbloqueado es `load.TargetLocale`/cualquier mapa idioma→tabla vía `spec.language`; `[[text]]` explícito (`table/id/slot`) ya editaba textpool y sigue igual, ahora con idioma declarado.

## Ficheros y pruebas
- `tools/gen_censo300_specs.py` (emite `IDIOMAS`, `BLOQUES_IDIOMA`, `idioma()`; `--check` idempotente), `pokopia/tables/censo300.py`, `pokopia/tables/registry.py`, `pokopia/mod/load.py`, `tests/test_censo300_specs.py`, `informes/t_a7defe12/*`.
- Target: `run-tests.py -q tests/test_censo300_specs.py tests/test_paridad_m_load.py tests/test_mod_m4_text.py tests/test_mod_lote_c_config_i18n.py` → **45 passed, 1 skipped in 6.36s**.
- Suite completa (dos pasadas con el árbol ajeno cambiando a la vez): **5 failed, 1210 passed, 136 skipped** y **6 failed, 1220 passed, 136 skipped**. Persisten los 4 fallos previos (`check_contenido_juego` semillas, 2 `check_repo` por rutas mixtapes ajenas, `paridad_k_editarea` BC6H sin imagecodecs); los extras fueron `test_modelos_g1m` (aislado: 22 passed, 1 skipped) y `test_pool8ptr`/`test_pool9ptr` (aislados: 4 passed), según la pasada. Ninguno toca las tablas del censo.
- Se estacionan solo los hunks de esta tarjeta; no se revierte nada ajeno.

## Salida literal
`out/probe_idiomas.txt` (cabecera):
```
textpool 2684 + desc 9 = 2693 ; tramos 29 ; bloques de 9 299 (censo 298 + desc 1) ; sueltos [1625, 1722]
mismo count: 299/299 ; mismo mapa no vacias: 299/299
bloques con texto identico en las 9 posiciones: 8/299
```
`out/verificar_idioma.txt`:
```
bloques de 9 censo: 298 ; declarados: 283 ; sin declarar: 15
tablas censo con idioma: 2547 ; sin idioma: 137 (de 2684)
discrepancias firma<->idioma: 0 []
bloques declarados sin marca directa (solo guion): 1 [2313]
```
`out/probe_anomalos.txt` (marcas de nombres, extracto):
```
#4916 declarado=fr ... classes={'latin_ext': 5356, 'm_it': 4632, 'm_fr': 724}
#4918 declarado=de ... classes={'latin_ext': 4679, 'm_de': 4259, 'm_it': 408, 'm_fr': 12}
#4919 declarado=es ... classes={'latin_ext': 2886, 'm_es': 460, 'm_it': 1752, 'm_fr': 4}
#4920 declarado=zh-TW ... classes={'cjk': 48899, 'trad': 2400}
#4921 declarado=kr ... classes={'hangul': 57528}
#4922 declarado=zh-CN ... classes={'cjk': 48388, 'simp': 2464, 'kana': 12}
```
