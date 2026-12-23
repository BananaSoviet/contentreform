# t_6f7eefdb · Censo 3.0.0 `textpool`: qué es cada bloque y quién lo referencia

**Fecha:** 23-dic-2026 · **Tarjeta:** `t_6f7eefdb` (perfil `worker`) · **Kit:** `C:/Proyectos/dev/contentreform-kit`, rama `master`, HEAD `c1d3470` con cambios sin commitear de otras tarjetas (no se tocaron); lo nuevo es este informe y su carpeta, `docs/CENSO-3.0.0.md` §4.6, `pokopia/tables/registry.py` (`BLOQUES_TEXTPOOL`) y un test en `tests/test_censo300_specs.py`.
**Dump, solo lectura:** romfs 3.0.0; `LD_C0_R.BIN` md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` md5 `4b20a3165d10e7eb672d527754a5e328`. No se escribió en el dump ni en el vault. Sin texto del juego en las salidas: solo ids, cifras y hashes.
**Marcas:** `[P]` = medido con la salida que se cita; `[NP]` = no demostrado (no se usa como prueba de inexistencia).

## Resultado

1. **Conjunto.** 298 bloques alineados de 9 = 2.682 tablas (40.785.904 B) + 2 sueltos (`#1625`, `#1722`, 9.288 B). 283 bloques con idioma declarado (`censo300.BLOQUES_IDIOMA`): **2.547 tablas, 40.188.912 B = 98,51 %** de los 40.795.192 B de las 2.684 textpool; los 15 bloques rechazados son 135 tablas / 596.992 B [P: s15].
2. **Firma de contenido** (tabla ES del bloque): `dialogo` 142 bloques / 1.278 tablas / 31.565.336 B (77,38 %) — ≥50 % de cadenas con marcas de escena `<$voicel|motion|emotion|facial|comeff>`; `texto_con_marcas` 41 / 369 / 4.845.424 B; `etiqueta_corta` 79 / 711 / 3.078.720 B; `texto_largo` 19 / 171 / 507.224 B; `dialogo_parcial` 2 / 18 / 192.208 B [P: s10].
3. **Referente** (283 bloques con idioma): **verificado** 10 bloques / 90 tablas / 1.763.528 B (4,32 %); **candidato por mapa de filas** 59 / 531 / 7.146.096 B (17,52 %); **candidato por columna de valores** 29 / 261 / 4.176.864 B (10,24 %); **sin referente** 185 / 1.665 / 27.102.424 B (66,44 %). Los candidatos **no son uso demostrado** [P: s11, s13, s15].
4. **Verificados** (ficha `registry.BLOQUES_TEXTPOOL`, cada uno con dos evidencias): `#2412`–`#2420` desc. de peticiones (`#70` fila; 614 = raíces, 609/614 J=0,984); `#2421`–`#2429` títulos (`#70` fila; 686 = filas con id propio, 681/686 J=0,986; fila 963 = la del vault); `#4806`–`#4814` desc. de hábitat (501, 277); `#5211`–`#5219` nombres de especie (`#1654` fila; fila 466); `#5220`–`#5228` nombres de movimiento (`#1187` fila 6; 11/61); `#5229`–`#5237` desc. de movimiento (`#1187` fila; 8/61); `#5355`–`#5363` nombres de especialidad (64, 34; fila 21 = pintar); `#5409`–`#5417` mensajes de pintura/Camuflaje (354, 290); `#5454`–`#5462` cuerpo de ayuda (501, 220); `#5463`–`#5471` títulos de ayuda (501, 245) [P: s14 + `t_43d3305e`, `t_e9df3c44`].
5. **Fuera de los 298 bloques**: `#4905`–`#4913` (desc., 1.771.880 B) y `#4914`–`#4922` (nombres, 3.058.616 B) se indexan con `#1097.+34 nameIndex` (de 2.554 `nameIndex` distintos, 1.733 caen en fila con texto de `#4910`).
6. **Candidato más repetido**: 34 bloques de diálogo emparejan con tablas de 16 B/fila y `version=0` (`#1374`, `#1380`, `#1381`, `#1393` … `#1553`) cuyo byte `+0` no nulo coincide con las filas con texto (J 0,90–1,00); 2 bloques de 1.000 filas (`#5166`, `#5193`) con `#1180`. **Hipótesis** de guion de diálogo: [NP].

## Salida literal (s15_maestro.py; completa en `out/s15-out.txt`)

```
tablas textpool censo: 2684 -> 40795192 B
298 bloques: 2682 tablas, 40785904 B (99.98%)
283 con idioma: 2547 tablas, 40188912 B (98.51%)
15 sin idioma: 135 tablas, 596992 B
sueltos: 2 tablas, 9288 B
== estado (283 con idioma) ==
verificado         bloques= 10 tablas=  90 raw=  1763528 (4.32% textpool)
candidato_mapa     bloques= 59 tablas= 531 raw=  7146096 (17.52% textpool)
candidato_columna  bloques= 29 tablas= 261 raw=  4176864 (10.24% textpool)
sin_referente      bloques=185 tablas=1665 raw= 27102424 (66.44% textpool)
== familia de firma (283 con idioma) ==
dialogo            bloques=142 tablas=1278 raw= 31565336 (77.38%)
etiqueta_corta     bloques= 79 tablas= 711 raw=  3078720 (7.55%)
texto_con_marcas   bloques= 41 tablas= 369 raw=  4845424 (11.88%)
texto_largo        bloques= 19 tablas= 171 raw=   507224 (1.24%)
dialogo_parcial    bloques=  2 tablas=  18 raw=   192208 (0.47%)
```

## Confianza, límites y qué falta

- `verificado` = contenido con dos evidencias (texto o fila comprobada en informes anteriores + cifra reproducida hoy en `s14_verifica.py`). Los 4 con referente [NP] (`4806`, `5409`, `5454`, `5463`) tienen contenido demostrado pero tabla lectora no encontrada.
- `candidato_mapa` / `candidato_columna` = coincidencia estadística por encima de umbral (J≥0,90 con ≥15 filas con texto; ≥10 valores distintos, hitd≥0,90, cobertura ≥0,50). No hay campo ni traza del binario que los lea; esta tarjeta no abre RE nueva ni prueba en juego.
- Barrido: 2.464 tablas `records` del registry 3.0.0, todas las columnas de byte; 1.738 pares (bloque, columna) con J≥0,85 en 117 bloques antes de filtrar; 64 bloques tenían candidato por valor (689 pares).
- Los 15 bloques sin idioma no entran en los porcentajes de §4.6 (sus filas están en `censo-bloques-3.0.0.tsv` con `idioma=no`).

## Ficheros y pruebas

- `informes/t_6f7eefdb/censo-bloques-3.0.0.tsv` (298 filas: id, count, ne, bytes, familia, estado, referente), `sondas/s07..s15` + `out/s10|s11|s13|s14|s15-out.txt`.
- `docs/CENSO-3.0.0.md` §4.6; `pokopia/tables/registry.py` `BLOQUES_TEXTPOOL` (10 entradas); `tests/test_censo300_specs.py::test_censo300_bloques_demostrados_en_registry`.
- Reproducir: `LEEME.md`. Target `pytest tests/test_censo300_specs.py -q` → 13 passed; suite completa en `out/suite.txt` (ver §Pruebas).
- Sin push, sin tocar ficheros ajenos, sin revertir nada. Cierra a revisión (`kanban_request_review(reviewer='revisor')`).
