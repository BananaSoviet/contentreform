# t_ffcf9966 · Censo 3.0.0 `textpool`: referentes de los 185 bloques sin referente

**Fecha:** 24-dic-2026 · **Tarjeta:** `t_ffcf9966` (perfil `worker`) · **Kit:** `C:/Proyectos/dev/contentreform-kit`, rama `master`; pase 3 sobre `095cc1b`. Los cambios sin commitear de otras tarjetas no se tocan.
**Dump, solo lectura:** romfs 3.0.0; `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`. No se escribió en el dump ni en el vault. Sin texto del juego en el repo: solo ids, cifras y nombres de tabla.
**Marcas:** `[P]` = medido con la salida que se cita; `[I]` = inferencia; `[NP]` = no demostrado.

## Resultado (pase 3)

1. **¿La tabla de 16 B/fila es el mapa `id → fila`? No** [P: p21, `out/p21.txt`]. La serie es de 187 tablas `records` de 16 B/fila y `version=0` en `#1378`–`#1573` (huecos 1403, 1423, 1424, 1433, 1455, 1469, 1470, 1570, 1572; hay 4 tablas más de igual geometría en el rango que no siguen el ordinal), con u16 `+4` = tabla − 1378 en todas sus filas. Pruebas en contra de un mapa `id → fila` en los 47 pares: ningún campo u16/u32 tiene por valores el conjunto de filas con texto (0/47) y ningún campo contiene el id del bloque (0/47). La correspondencia es posicional (fila i ↔ fila i, mismo `count` en 47/47) y el byte `+0` no nulo coincide con las filas con texto ES (J 0,854–1,000). Control de permutación (200 máscaras barajadas por par): el J real supera el máximo barajado en 47/47 pares (mediana de los máximos 0,477). Quedan fuera 3456, 3519, 4959 (varias tablas empatadas) y 3528 (`#1487`, 14 filas con texto de 14: la máscara no discrimina).
2. **Serie de guion paralela declarada como inferencia** [I]: `registry.GUION_PARALELO_TEXTPOOL` (47 bloques → tabla de 16 B/fila, J, offset del byte). Es tabla paralela de guion; no hay consumidor leído en el binario que la una al bloque **[NP]**.
3. **`#1706` es referente literal de 3 bloques** [P: p19, p21]. Tabla de 4 filas × 20 B (`count=4`, `version=0`, 144 B): fila 0 a ceros; filas 1–3 = los 9 ids consecutivos de cada bloque + u16 0: 3105 (`Story_Event053`), 3114 (`Story_Event054`), 3123 (`Story_Event055`). Añadidos a `registry.BLOQUES_TEXTPOOL` (pasa de 10 a 13 entradas; es catálogo de grupo de idioma, no mismo `count`). 3105 y 3114 estaban en `sin_referente` (18 tablas, 156.464 B); 3123 era `candidato_mapa`.
4. **Candidatos revisados** (59 mapa + 29 columna = 88): 38 pasan a `paralela_guion` (33 mapa + 5 columna; 2 de ellos con empate), 3123 de mapa pasa a verificado; **quedan 49 con solo candidato** (25 mapa + 24 columna), cuyo criterio (mismo count/máscara o valores) se cumple sin estructura acompañante. `#1180` (1.000 filas × 8 B, `version=2`, 397 filas no nulas) empareja por máscara exacta con `#5166`/`#5193` y `#5184`/`#5202` (397 filas con texto) pero sin campo que apunte al texto: sigue candidato.
5. **Cifras** (283 bloques con idioma, 40.188.912 B) [P: p23, `censo-bloques-referentes.tsv`; **B raw** = suma del payload completo de las 9 tablas del bloque, columna `raw_bloque` arrastrada de `informes/t_6f7eefdb/censo-bloques-3.0.0.tsv`]: verificado 13 bloques / 117 tablas / 2.012.440 B (5,01 %); `paralela_guion` 47 / 423 / 8.233.888 (20,49 %); candidato_mapa 25 / 225 / 1.991.592 (4,96 %); candidato_columna 24 / 216 / 1.866.816 (4,64 %); `sin_referente` 174 / 1.566 / 26.084.176 (**64,90 %**). Salen de `sin_referente` 11 bloques / 99 tablas / 1.018.248 B = 3,76 % de los 27.102.424 B que tenía el estado (2 a verificado, 9 a paralela).
6. **Qué son los 174 `sin_referente` tras el pase** [P: p24, `out/p24.txt`; 26.084.176 B raw]: `dialogo` 90 bloques (22.890.152 B), `etiqueta_corta` 47 (1.386.384), `texto_con_marcas` 18 (1.287.640), `texto_largo` 17 (327.792), `dialogo_parcial` 2 (192.208); suma 174. Los 185 iniciales tenían 101 `dialogo`; los 11 que salieron son todos `dialogo`: 3105 y 3114 a `verificado` (fila de `#1706`, p21) y 2646, 2655, 2691, 2988, 3033, 3141, 3276, 3861, 3879 a `paralela_guion` (inferencia, p19/p21/p22). Sin tabla acompañante hallada entre las 2.464 tablas estructuradas del dump.
7. **No hecho / límites**: no se ha leído consumidor en el binario para la serie de guion ni para `#1706` **[NP]**; sin prueba en juego; los 174 `sin_referente` siguen sin tabla; no se ha tocado `docs/SPEC-*.md` (no cambia ninguna geometría de campo).

## Salida literal

```
# p21_verifica_guion.py (extracto; completo en out/p21.txt)
#1706 bytes 144 cabecera count=4 version=0
filas 1..3 (inicio, 9 ids consecutivos, u16 10, ref en registry):
 [(3105, True, 0, '#1706'), (3114, True, 0, '#1706'), (3123, True, 0, '#1706')]
GUION: pares=47, con f4=tid-1378 en todas las filas=47, filas=6776, desviaciones=[]
count del bloque ES == count de la tabla de guion: 47 / 47
campos u16/u32 cuyo conjunto de valores == filas con texto: 0
pares con algun campo igual al inicio del bloque: 0
control permutacion (200 por par): J real > max barajado en 47/47 pares; max de maximos=0.855, mediana de maximos=0.477
# p22_control.py
pares con J real >=0.85 y control barajado >=0.85: []
excluido 3528: tabla #1487 N=14 |texto|=14 J=1.000 max barajado=1.000 -> no discrimina
# p23_estado_p3.py (extracto; resumen por estado en la tabla de §4.6)
paralela_guion (inferencia) bloques: 47 tablas 423 B 8233888
tsv escrito: 298 filas
# p24_composicion.py (completo en out/p24.txt)
bloques con idioma: 283 tablas 2547 B raw 40188912
sin_referente p3: 174 bloques; 1566 tablas; 26084176 B raw
  dialogo             90 bloques    22890152 B
  etiqueta_corta      47 bloques     1386384 B
  texto_con_marcas    18 bloques     1287640 B
  texto_largo         17 bloques      327792 B
  dialogo_parcial      2 bloques      192208 B
salieron de sin_referente: 11 bloques; 99 tablas; 1018248 B raw
por origen: Counter({'dialogo': 11})
```

## Confianza y límites

- El emparejamiento de la serie descansa en igualdad de `count`, posición y máscara de filas no nulas con control de permutación; es [I], no uso demostrado.
- `#1706` es literal (se leen los 9 ids de cada fila) pero solo cubre 3 bloques; no se ha buscado consumidor en el binario.
- Pruebas: `pytest tests/test_censo300_specs.py -q` → **15 passed**; suite completa `run-tests.py` → 1239 passed, 4 fallos previos ajenos (`test_check_repo` ×2 por rutas de `tests/test_mixtapes_*`, `test_check_contenido_juego`, `test_paridad_k_editarea::test_bc6h_con_helper`).

## Ficheros

- Nuevos: `informes/t_ffcf9966/` (`sondas/p01`–`p24`, `out/`, `censo-bloques-referentes.tsv` con la columna `raw_bloque` y la traza de los 11 salidos en `out/p24.txt`, `LEEME.md`); `docs/CENSO-3.0.0.md` §4.6 (pase 3); `pokopia/tables/registry.py` (`BLOQUES_TEXTPOOL` +3, `GUION_PARALELO_TEXTPOOL`); `tests/test_censo300_specs.py` (test de la serie y recuentos).
- Reproducir: `informes/t_ffcf9966/LEEME.md`. Commit local en `master`, sin `git push`.
