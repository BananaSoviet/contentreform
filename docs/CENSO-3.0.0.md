# Censo de la base 3.0.0 — contenedor KTGL, 31 `.fdata`, formatos `.g1t` y textos

**Fecha de la medición:** 19-dic-2026 [P: date, 2026-12-19]  
**Tarjeta:** `t_377ee5d4` (perfil `worker`)  
**Kit:** `contentreform-kit`, rama `master`, HEAD `ae968ef134e032ae1ef0ecc53443b0119aea2764`; el árbol tenía `M ESTADO.md` y `M docs/PRUEBAS-DE-EDU.md` antes de empezar y no se tocaron.  
**Dump, solo lectura:** `<romfs>` (romfs del dump de la base 3.0.0; ruta local y salidas en `informes/t_377ee5d4/LEEME.md`). No se escribió nada en el dump.  
**Ficheros del contenedor:** `LD_C0_R.BIN` 281.570.304 B md5 `13b92e73cb22de116762d9a838a7e4a3`; `LI_C0_R.IDX` 412.704 B md5 `4b20a3165d10e7eb672d527754a5e328` [P: pkp info, 2026-12-19]  
**Referencia histórica:** `pokopia-tools/docs/CENSO-ENCHUFES.md` (censo de 2.0.1a, 22-nov-2026). Este documento lo sustituye como referencia del kit para 3.0.0 y cita aquel como histórico.  
**Sellos:** cada tabla lleva su orden en la columna `Sello` y cada cifra del texto lleva `[P: <orden>, fecha]`; las órdenes y las salidas literales completas están en `informes/t_377ee5d4/`.  
**Sin assets:** este censo solo contiene cifras, hashes, offsets y magics de 4–8 bytes; no se copia texto del juego. Las salidas literales se muestran con la ruta local del dump sustituida por `<romfs>`.  

## 0. Método, definiciones y cifras zanjadas (vigentes del §0 histórico)

La medición es de solo lectura: se lee el índice `LI_C0_R.IDX` con `pokopia.container.ktgl`, se descomprimen las entradas en memoria y se descartan; no se escribe en el dump ni se modifica el kit. Los scripts propios están en `informes/t_377ee5d4/` y las salidas literales completas se conservan allí.

Órdenes (el valor de `PKP_ROMFS` es el romfs del dump; aquí va como `<romfs>`):
```
export PKP_ROMFS=<romfs>
cd contentreform-kit
python pkp.py info
python pkp.py fdata stat <romfs>
python pkp.py tex stat <romfs>
python informes/t_377ee5d4/probe_container.py
python informes/t_377ee5d4/probe_fdata.py
python informes/t_377ee5d4/probe_g1t.py
python informes/t_377ee5d4/probe_text2.py
python informes/t_377ee5d4/probe_misc.py
python informes/t_377ee5d4/probe_container_g1t.py
```

Definiciones usadas en todo el documento:

- **Vacía**: se dan las dos definiciones, porque no coinciden: `raw_size=0` (payload lógico vacío) y `packed_size=0` (sin bytes en el contenedor). `pkp.py info` imprime la de `packed_size=0` [P: pkp info, 2026-12-19].
- **`raw_size` / `packed_size`**: bytes del payload sin comprimir / bytes ocupados por la entrada en el `BIN` comprimido; `BIN` incluye la alineación de bloques; `IDX` es el índice de 32 B por entrada.
- **Bytes de texto** de las tablas: `sin NUL` = suma de `len(s)` de las cadenas no vacías; `con NUL` = suma de `len(s)+1` de todos los slots (incluidos los vacíos). Para nombres, `con NUL` coincide exactamente con el pool; para descripciones el pool tiene 45 B de cola tras el último NUL.
- **Entrada `.fdata` sin comprimir**: `compressed_size == uncompressed_size` (columna `es_comprimido=0` del CSV). En el CSV `tamano` es `entry_size` (cabecera 0x30 + metadata + `comprimido`), `comprimido` es `compressed_size` y `sin_comprimir` es `uncompressed_size`; `bytes_comprimidos` del resumen suma `compressed_size` y no incluye cabeceras ni alineación (por eso 5.307.279.582 B frente a 5.314.164.133 B de ficheros).
- **Formatos `.g1t` escribibles**: se dan dos medidas: `textures.encodable(code)` (lo que enseña `pkp tex stat` como «escribible») y pertenencia a `textures.ENCODABLE_BC` (solo los BC que re-codifica `etcpak`); los formatos crudos se escriben por otras ramas de `textures.encode_rgba` y BC6H (`0x65`) por `textures_bc6h` (módulo opcional).
- **Marcas**: `MEDIDO` es lo que se ha leído con orden y salida literal; `NEGATIVA ACOTADA` es un recuento 0 comprobado; `SIN MEDIR` no se usa en este documento. Las filas `SIN MEDIR` de runtime/banco del censo histórico quedan excluidas por la tarjeta.

Cifras zanjadas en 3.0.0 (las comparables del §0; las de 2.0.1a viven en el histórico):

| Magnitud | Valor medido en 3.0.0 | Orden | Sello |
|---|---|---|---|
| Entradas del índice KTGL | 12.897 = 4.430 flag 0 + 8.467 flag 1 | `pkp.py info`; `probe_container.py` | [P: pkp info/container, 2026-12-19] |
| Vacías por `raw_size=0` | 2.390 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Vacías por `packed_size=0` | 2.389 (la cifra que imprime `pkp info` como «vacias») | `pkp.py info`; `probe_container.py` | [P: pkp info, 2026-12-19] |
| Vacías por ambas definiciones | 2.389; `raw_size=0` y `packed_size>0`: 1 entrada (#12188: packed 128 B, flag 1); `packed_size=0` con `raw_size>0`: 0 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Payload del contenedor | `raw_size` 602.619.398 B; `packed_size` 280.756.204 B; `BIN` 281.570.304 B; `IDX` 412.704 B; 9.351 bloques comprimidos + 20 crudos; 0 errores | `pkp.py info`; `probe_container.py` | [P: pkp info/container, 2026-12-19] |
| Tablas de texto con esquema de pool 8 B (todo el contenedor) | 2.693 tablas; 694.912 registros; 298.668 cadenas no vacías; 36.131.019 B sin NUL / 36.825.931 B con NUL | `probe_misc.py` | [P: probe_misc.py, 2026-12-19] |
| Inventario `.fdata` | 31 ficheros; 85.189 entradas; 5.314.164.133 B de ficheros; 17.278.584.661 B sin comprimir; 5.307.279.582 B comprimidos; 25 tipos; 143 entradas sin comprimir | `pkp.py fdata stat`; `probe_fdata.py` | [P: pkp fdata stat, 2026-12-19] |
| Blobs del contenedor ≥604 B | 6.836 entradas; 602.161.266 B (de 602.619.398 B de `raw_size` total) | `probe_misc.py` | [P: probe_misc.py, 2026-12-19] |

Filas del §0 histórico que **no** se reproducen aquí: las que dependen de la semántica de tablas cuyo id o geometría cambió en 3.0.0 (colocación, caja comunal, discos), las del save congelado de 2.0.1a y las de inventario de piezas/verdad de especialidades sobre el corpus antiguo; quedan como histórico 2.0.1a en `CENSO-ENCHUFES.md`. Las filas `SIN MEDIR` de runtime/banco quedan excluidas por instrucción de la tarjeta. No se inventa su equivalente 3.0.0: haría falta una tarjeta de interpretación de esas tablas.

## 1. Contenedor KTGL (12.897 entradas)

Salida literal de `pkp.py info` (cabecera y resumen):

```
contenedor : <romfs>
base       : 3.0.0
  LD_C0_R.BIN  281570304 B  md5 13b92e73cb22de116762d9a838a7e4a3
  LI_C0_R.IDX  412704 B  md5 4b20a3165d10e7eb672d527754a5e328
entradas   : 12897   flags {'0': 4430, '1': 8467}   vacias 2389
payload    : 602619398 B descomprimidos en 280756204 B empaquetados
bloques    : 9351 comprimidos, 20 crudos
problemas  : 0
```

Salida literal del resumen de `probe_container.py` (el volcado íntegro de las 12.869 no identificadas está en `informes/t_377ee5d4/container-out.txt` y en `no-identificadas-3.0.0.txt`):

```
entradas 12897 bin 281570304 md5idx pokopia.container.ktgl
base 3.0.0
== summary ==
entries = 12897
registry_specs = 28
known_ids_present = 28
known_ok = 27
known_fail = [(46, 'fail: #46: count del header 255 != 256 declarado', 255, 0, 1088)]
known_bytes = 6022944
unknown_entries = 12869
unknown_nonempty = 10479
unknown_empty = 2390
unknown_bytes = 596596454
unknown_nonempty_bytes = 596596454
```

```
unpack errors 0 elapsed 1.5
stats {"blocks_comp": 9351, "block_sizes": {"65536": 8680, "524288": 656, "131072": 35}, "raw_entries": 2441, "blocks_raw": 20}
```

Resumen medido [P: probe_container.py, 2026-12-19]:

| Campo | Valor | Orden | Sello |
|---|---|---|---|
| Entradas | 12.897 | `pkp.py info` / `probe_container.py` | [P: pkp info, 2026-12-19] |
| Flags | flag 0: 4.430; flag 1: 8.467 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Vacías `raw_size=0` | 2.390 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Vacías `packed_size=0` | 2.389 | `pkp.py info` / `probe_container.py` | [P: pkp info, 2026-12-19] |
| Vacías ambas | 2.389 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| `raw_size=0` y `packed_size>0` | [12188, 128, 1] (id #12188: packed 128 B, flag 1) | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| `packed_size=0` y `raw_size>0` | 0 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Total `raw_size` | 602.619.398 B | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| Total `packed_size` | 280.756.204 B | `probe_container.py` | [P: probe_container.py, 2026-12-19] |
| `LD_C0_R.BIN` / `LI_C0_R.IDX` | 281.570.304 B / 412.704 B | `pkp.py info` | [P: pkp info, 2026-12-19] |
| Bloques y errores de descompresión | comprimidos 9.351 (tamaños {'65536': 8680, '524288': 656, '131072': 35}), crudos 20, errores 0 | `probe_container.py` | [P: probe_container.py, 2026-12-19] |

### 1.1 Tablas identificadas por `registry.known('3.0.0')`

Hay 28 especificaciones: 10 de registros (`inference`) y 18 de texto (`verified`: 9 de nombres y 9 de descripciones). **28/28 ids existen**; 27/28 pasan `check_header` estricto y #46 falla por el u32 de +0 (255 frente a 256 declarado; su payload mide 1.088 B = 64+256×4). Además, la geometría que `registry` declara para **las 9 descripciones es incorrecta** (ver §4): la medición da stride 8 y pool en 32.064 B, no stride 32 y pool en 128.064 B. [P: probe_container.py, 2026-12-19]

| id | kind | confianza | geometría/rango | bytes raw | count/version +0/+4 | check_header | Sello |
|---|---|---|---|---|---|---|---|
| 40 | records | inference | 64+256*4 | 1.088 | 256 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 41 | records | inference | 64+32*16 | 576 | 32 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 42 | records | inference | 64+256*4 | 1.088 | 256 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 43 | records | inference | 64+64*4 | 320 | 64 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 44 | records | inference | 64+4096*84 | 344.128 | 4.096 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 45 | records | inference | 64+4096*16 | 65.600 | 4.096 / 3 | ok | [P: probe_container.py, 2026-12-19] |
| 46 | records | inference | 64+256*4 | 1.088 | 256 / ? | fail: #46: count del header 255 != 256 declarado | [P: probe_container.py, 2026-12-19] |
| 47 | records | inference | 64+4096*8 | 32.832 | 4.096 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 48 | records | inference | 64+4096*100 | 409.664 | 4.096 / ? | ok | [P: probe_container.py, 2026-12-19] |
| 1097 | records | inference | 64+6000*56 | 336.064 | 6.000 / 3 | ok | [P: probe_container.py, 2026-12-19] |
| 4905 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 282.728 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4906 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 184.880 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4907 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 200.392 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4908 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 190.920 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4909 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 198.128 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4910 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 193.248 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4911 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 168.960 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4912 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 189.088 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4913 | text | verified | medido: 64+4000*8+pool@32064 (registry declara 64+4000*32+pool@128064) | 163.536 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4914 | text | verified | 64+4000*32+pool@128070 | 219.848 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4915 | text | verified | 64+4000*32+pool@128070 | 354.104 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4916 | text | verified | 64+4000*32+pool@128070 | 358.336 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4917 | text | verified | 64+4000*32+pool@128070 | 359.920 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4918 | text | verified | 64+4000*32+pool@128070 | 456.136 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4919 | text | verified | 64+4000*32+pool@128070 | 356.232 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4920 | text | verified | 64+4000*32+pool@128070 | 308.160 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4921 | text | verified | 64+4000*32+pool@128070 | 339.296 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |
| 4922 | text | verified | 64+4000*32+pool@128070 | 306.584 | 4.000 / 2 | ok | [P: probe_container.py, 2026-12-19] |

### 1.2 Entradas no identificadas por el registro

`registry` solo conoce 28 tablas; las demás (12.869 entradas) no tienen spec en el kit. [P: probe_container.py, 2026-12-19]

| Bloque | Valor 3.0.0 | Sello |
|---|---|---|
| Entradas sin spec | 12.869 de 12.897 (99,78 % de las entradas) | [P: probe_container.py, 2026-12-19] |
| — no vacías | 10.479 entradas; 596.596.454 B raw; 279.463.532 B packed (99,00 % de los bytes raw del contenedor) | [P: probe_container.py, 2026-12-19] |
| — vacías | 2.390 entradas | [P: probe_container.py, 2026-12-19] |
| — identificadas (28 ids) | 28 entradas; 6.022.944 B raw; 1.292.672 B packed (1,00 % de los bytes raw) | [P: probe_container.py, 2026-12-19] |

Top 20 de las no identificadas por bytes `raw_size` (lista completa con las 12.869 en `informes/t_377ee5d4/no-identificadas-3.0.0.txt`; top 100 en `no-identificadas-top-bytes-3.0.0.txt`):

| id | bytes raw | bytes packed | flag | primeros bytes / magic | Sello |
|---|---|---|---|---|---|
| 6182 | 48.768.688 | 16.965.248 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6179 | 34.480.304 | 10.131.456 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6180 | 32.393.392 | 12.834.816 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6190 | 32.047.696 | 9.942.912 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6187 | 26.114.128 | 5.210.368 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6188 | 25.071.184 | 7.927.296 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 12892 | 15.134.496 | 15.134.496 | 0 | hex:01000000e3dd1c00 | [P: probe_container.py, 2026-12-19] |
| 12889 | 14.931.584 | 14.931.584 | 0 | hex:01000000cf7a1c00 | [P: probe_container.py, 2026-12-19] |
| 12886 | 14.800.736 | 14.800.736 | 0 | hex:01000000eb3a1c00 | [P: probe_container.py, 2026-12-19] |
| 12884 | 14.740.984 | 14.740.984 | 0 | hex:01000000be1d1c00 | [P: probe_container.py, 2026-12-19] |
| 12883 | 14.726.648 | 14.726.648 | 0 | hex:01000000be161c00 | [P: probe_container.py, 2026-12-19] |
| 12888 | 14.513.040 | 14.513.040 | 0 | hex:0100000071ae1b00 | [P: probe_container.py, 2026-12-19] |
| 12879 | 14.502.648 | 14.502.648 | 0 | hex:010000005ea91b00 | [P: probe_container.py, 2026-12-19] |
| 12882 | 14.502.648 | 14.502.648 | 0 | hex:010000005ea91b00 | [P: probe_container.py, 2026-12-19] |
| 12885 | 14.492.976 | 14.492.976 | 0 | hex:01000000a5a41b00 | [P: probe_container.py, 2026-12-19] |
| 12878 | 14.484.512 | 14.484.512 | 0 | hex:0100000083a01b00 | [P: probe_container.py, 2026-12-19] |
| 12891 | 14.268.664 | 14.268.664 | 0 | hex:010000001e371b00 | [P: probe_container.py, 2026-12-19] |
| 6186 | 12.535.344 | 3.330.688 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6225 | 11.844.424 | 2.226.688 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |
| 6222 | 10.097.480 | 1.759.488 | 1 | 'GT1G0600' | [P: probe_container.py, 2026-12-19] |

Grupos de primeras 4 bytes (magics imprimibles o prefijo hex) por bytes entre las no identificadas no vacías; top 15 [P: probe_container.py, 2026-12-19]:

| prefijo/magic | entradas | bytes raw | % de bytes no identificados | Sello |
|---|---|---|---|---|
| GT1G | 70 | 314.713.120 | 52,75 % | [P: probe_container.py, 2026-12-19] |
| hex:01000000 | 678 | 161.325.742 | 27,04 % | [P: probe_container.py, 2026-12-19] |
| hex:06000000 | 560 | 23.445.404 | 3,93 % | [P: probe_container.py, 2026-12-19] |
| hex:e8030000 | 375 | 18.434.064 | 3,09 % | [P: probe_container.py, 2026-12-19] |
| hex:80800100 | 12 | 4.915.224 | 0,82 % | [P: probe_container.py, 2026-12-19] |
| hex:00000000 | 1.132 | 3.044.326 | 0,51 % | [P: probe_container.py, 2026-12-19] |
| hex:87010000 | 32 | 2.552.464 | 0,43 % | [P: probe_container.py, 2026-12-19] |
| 3SPK | 1 | 2.050.432 | 0,34 % | [P: probe_container.py, 2026-12-19] |
| hex:5a000000 | 1 | 1.869.324 | 0,31 % | [P: probe_container.py, 2026-12-19] |
| hex:21000000 | 856 | 1.834.644 | 0,31 % | [P: probe_container.py, 2026-12-19] |
| hex:91010000 | 125 | 1.803.440 | 0,30 % | [P: probe_container.py, 2026-12-19] |
| hex:33000000 | 774 | 1.764.146 | 0,30 % | [P: probe_container.py, 2026-12-19] |
| hex:00040000 | 73 | 1.326.936 | 0,22 % | [P: probe_container.py, 2026-12-19] |
| hex:17000000 | 31 | 1.223.498 | 0,21 % | [P: probe_container.py, 2026-12-19] |
| hex:c9000000 | 212 | 1.105.160 | 0,19 % | [P: probe_container.py, 2026-12-19] |

Nota medida: las 70 entradas no identificadas con magic `GT1G` (314.713.120 B) parsean **70/70** con `pokopia.g1t.parse` (0 fallos) y dan **1.245 texturas** [P: probe_unknown_g1t.py, 2026-12-19]; no están declaradas en `registry`, pero su formato `.g1t` sí se lee. Se cuentan aparte en §3 (columna «contenedor GT1G»).

## 2. Los 31 `.fdata`

Salida literal de `pkp.py fdata stat` (romfs sustituido por `<romfs>`):

```
romfs     : <romfs>
ficheros  : 31 .fdata, 5314164133 B
entradas  : 85189
  tipo         type_ktid   entradas    comprim.  B sin comprimir
  g1s          0x7bcd279f     26161       26161       8486878136
  g1a          0x6fa91671     18114       18114        726269472
  g1t          0xafbec60c     16332       16332       7020638060
  ktid         0x8e39aa37      6297        6257           394400
  kidsobjdb    0x20a6a0bb      4894        4894        214592600
  texinfo      0xf20de437      4751        4751          1071692
  g1m          0x563bdef1      3633        3633        359024436
  mtl          0xb340861a      1777        1749            78176
  g1e          0xb097d41f      1294        1294         22859700
  oid          0x1ab40ae8       642         635           542508
  srsa         0xbbd39f2d       430         430        221387920
  grp          0x56efe45c       390         322            45248
  kscl         0x5599aa51       374         374          3909973
  kts          0xed410290        42          42             4056
  kidsrender   0xb1630f51        18          18           896140
  sid          0x133d2c3b        17          17          3559668
  g1n          0x786dcd84         6           6        211365748
  efpl         0xd7f47fb1         5           5           379688
  rigbin       0x27bc54b7         3           3               80
  g1em         0x4d0102ac         2           2          4584632
  g1co         0x54738c76         2           2            78672
  swg          0x5c3e543c         2           2             1624
  kidstask     0x1fdcaa40         1           1             3868
  mit          0x6dbd6ea6         1           1              916
  sgcbin       0xb0a14534         1           1            17248
```

Salida literal del resumen de `probe_fdata.py` (`fdata-out.txt` completo en `informes/t_377ee5d4/`):

```
== resumen ==
fdata_files = 31
total_entradas = 85189
total_bytes_ficheros = 5314164133
total_bytes_comprimidos = 5307279582
total_bytes_sin_comprimir = 17278584661
total_comprimidas = 85046
total_sin_comprimir = 143
flags = {4194304: 85189}
entry_types = {0: 40532, 8: 34446, 20: 3633, 4: 1684, 1: 4894}
cabeceras_distintas = [("b'PDRK0000'", 16, 0)]
tipos = 25
nuevos_respecto_2.0.1a = []
faltan_vs_2.0.1a = []
```

Cabecera de los 31 ficheros: todos `PDRK0000`, `header_size=16`, u32 de +12 = 0 (una sola forma de cabecera: `cabeceras_distintas = [("b'PDRK0000'", 16, 0)]`). Los 85.189 flags son `4194304` (0x400000). Entradas por `entry_type`: 0: 40.532; 1: 4.894; 4: 1.684; 8: 34.446; 20: 3.633 [P: probe_fdata.py, 2026-12-19].

### 2.1 Por fichero

| fichero | entradas | bytes fichero | bytes sin comprimir | comprimidas | sin comprimir | tipos (entradas) | Sello |
|---|---|---|---|---|---|---|---|
| 0x00011c54.fdata | 7.872 | 142.246.378 | 934.756.638 | 7.872 | 0 | g1t:3919, texinfo:3602, kscl:351 | [P: probe_fdata.py, 2026-12-19] |
| 0x05d525ae.fdata | 21.930 | 918.225.824 | 2.055.440.908 | 21.924 | 6 | g1a:18114, g1e:1294, g1s:1204, srsa:430, ktid:424, g1t:420, g1m:13, sid:11, g1n:6, kidsrender:5, efpl:4, g1em:2, mit:1, sgcbin:1, texinfo:1 | [P: probe_fdata.py, 2026-12-19] |
| 0x2943e4da.fdata | 86 | 21.073.638 | 104.866.624 | 86 | 0 | kidsobjdb:86 | [P: probe_fdata.py, 2026-12-19] |
| 0x38f972af.fdata | 25.023 | 2.560.389.883 | 8.249.345.880 | 25.023 | 0 | g1s:24957, g1m:38, kidsrender:13, sid:6, g1t:4, ktid:3, efpl:1, kidstask:1 | [P: probe_fdata.py, 2026-12-19] |
| 0x4b13d561.fdata | 520 | 264.309 | 564.620 | 520 | 0 | kidsobjdb:520 | [P: probe_fdata.py, 2026-12-19] |
| 0x514c644e.fdata | 1.939 | 871.981 | 1.596.652 | 1.939 | 0 | kidsobjdb:1939 | [P: probe_fdata.py, 2026-12-19] |
| 0x52482d03.fdata | 36 | 13.065.894 | 65.176.392 | 36 | 0 | kidsobjdb:36 | [P: probe_fdata.py, 2026-12-19] |
| 0x57e5b452.fdata | 1.322 | 94.821.447 | 405.632.276 | 1.322 | 0 | g1t:1028, ktid:291, kts:3 | [P: probe_fdata.py, 2026-12-19] |
| 0x738d2a35.fdata | 7.711 | 719.767.549 | 2.850.774.064 | 7.678 | 33 | g1t:4510, ktid:1955, g1m:394, mtl:384, oid:339, grp:115, kts:9, rigbin:3, swg:2 | [P: probe_fdata.py, 2026-12-19] |
| 0x79c5b922.fdata | 7.784 | 378.391.244 | 853.453.260 | 7.731 | 53 | g1t:2340, g1m:2222, ktid:2099, mtl:885, grp:125, oid:108, kts:3, g1co:2 | [P: probe_fdata.py, 2026-12-19] |
| 0xacd220a8.fdata | 713 | 3.143.826 | 23.997.860 | 713 | 0 | kidsobjdb:713 | [P: probe_fdata.py, 2026-12-19] |
| 0xe634eeb2.fdata | 3 | 1.863.307 | 14.798.696 | 3 | 0 | kidsobjdb:3 | [P: probe_fdata.py, 2026-12-19] |
| 0x00176283.fdata | 91 | 2.690.742 | 16.034.645 | 91 | 0 | g1t:51, texinfo:35, kscl:5 | [P: probe_fdata.py, 2026-12-19] |
| 0x939e81a6.fdata | 31 | 1.909.114 | 11.770.168 | 31 | 0 | g1t:19, ktid:7, g1m:1, grp:1, kts:1, mtl:1, oid:1 | [P: probe_fdata.py, 2026-12-19] |
| 0x99d71093.fdata | 146 | 6.055.460 | 17.181.604 | 142 | 4 | g1t:61, ktid:28, g1m:26, mtl:13, oid:8, grp:5, kts:5 | [P: probe_fdata.py, 2026-12-19] |
| 0xaced3bfa.fdata | 3 | 1.213 | 2.344 | 3 | 0 | kidsobjdb:3 | [P: probe_fdata.py, 2026-12-19] |
| 0xed66e8af.fdata | 21 | 67.517 | 540.016 | 21 | 0 | kidsobjdb:21 | [P: probe_fdata.py, 2026-12-19] |
| 0x0017d6e2.fdata | 1.434 | 21.929.104 | 132.562.234 | 1.434 | 0 | g1t:726, texinfo:703, kscl:5 | [P: probe_fdata.py, 2026-12-19] |
| 0xc884bce7.fdata | 1.515 | 146.708.582 | 620.450.392 | 1.504 | 11 | g1t:878, ktid:366, g1m:77, mtl:77, oid:68, grp:44, kts:5 | [P: probe_fdata.py, 2026-12-19] |
| 0xcebd4bd4.fdata | 1.575 | 65.861.627 | 150.737.980 | 1.559 | 16 | g1t:486, g1m:433, ktid:395, mtl:167, oid:56, grp:33, kts:5 | [P: probe_fdata.py, 2026-12-19] |
| 0xe1d3773b.fdata | 165 | 78.989 | 154.052 | 165 | 0 | kidsobjdb:165 | [P: probe_fdata.py, 2026-12-19] |
| 0xe80c0628.fdata | 639 | 288.524 | 528.064 | 639 | 0 | kidsobjdb:639 | [P: probe_fdata.py, 2026-12-19] |
| 0xe8fc91c2.fdata | 149 | 17.463.577 | 44.396.192 | 149 | 0 | g1t:116, ktid:33 | [P: probe_fdata.py, 2026-12-19] |
| 0xed675d0e.fdata | 21 | 64.576 | 417.520 | 21 | 0 | kidsobjdb:21 | [P: probe_fdata.py, 2026-12-19] |
| 0x00184b41.fdata | 913 | 24.950.895 | 163.049.864 | 913 | 0 | g1t:490, texinfo:410, kscl:13 | [P: probe_fdata.py, 2026-12-19] |
| 0x03a38715.fdata | 924 | 48.252.083 | 129.430.872 | 917 | 7 | g1t:307, ktid:237, g1m:235, mtl:84, oid:32, grp:24, kts:5 | [P: probe_fdata.py, 2026-12-19] |
| 0x16b9b27c.fdata | 318 | 150.637 | 304.936 | 318 | 0 | kidsobjdb:318 | [P: probe_fdata.py, 2026-12-19] |
| 0x1cf24169.fdata | 393 | 189.997 | 358.636 | 393 | 0 | kidsobjdb:393 | [P: probe_fdata.py, 2026-12-19] |
| 0xb6a6f383.fdata | 475 | 28.355.527 | 89.721.840 | 475 | 0 | g1t:387, ktid:85, kts:3 | [P: probe_fdata.py, 2026-12-19] |
| 0xed67d16d.fdata | 37 | 167.627 | 1.286.188 | 37 | 0 | kidsobjdb:37 | [P: probe_fdata.py, 2026-12-19] |
| 0xfd6af828.fdata | 1.400 | 94.853.062 | 339.253.244 | 1.387 | 13 | g1t:590, ktid:374, g1m:194, mtl:166, grp:43, oid:30, kts:3 | [P: probe_fdata.py, 2026-12-19] |

Totales por fichero: 31 ficheros, 85.189 entradas, 5.314.164.133 B de fichero, 17.278.584.661 B sin comprimir, 5.307.279.582 B comprimidos [P: probe_fdata.py, 2026-12-19].

### 2.2 Por tipo

| tipo | type_ktid | entradas | bytes sin comprimir | comprimidas | sin comprimir | bytes comprimidos | ficheros | Sello |
|---|---|---|---|---|---|---|---|---|
| g1s | 0x7bcd279f | 26.161 | 8.486.878.136 | 26.161 | 0 | 2.623.572.344 | 2 | [P: probe_fdata.py, 2026-12-19] |
| g1t | 0xafbec60c | 16.332 | 7.020.638.060 | 16.332 | 0 | 1.728.646.711 | 17 | [P: probe_fdata.py, 2026-12-19] |
| g1a | 0x6fa91671 | 18.114 | 726.269.472 | 18.114 | 0 | 467.052.785 | 1 | [P: probe_fdata.py, 2026-12-19] |
| g1m | 0x563bdef1 | 3.633 | 359.024.436 | 3.633 | 0 | 196.849.792 | 10 | [P: probe_fdata.py, 2026-12-19] |
| srsa | 0xbbd39f2d | 430 | 221.387.920 | 430 | 0 | 201.497.662 | 1 | [P: probe_fdata.py, 2026-12-19] |
| kidsobjdb | 0x20a6a0bb | 4.894 | 214.592.600 | 4.894 | 0 | 40.933.222 | 14 | [P: probe_fdata.py, 2026-12-19] |
| g1n | 0x786dcd84 | 6 | 211.365.748 | 6 | 0 | 39.031.595 | 1 | [P: probe_fdata.py, 2026-12-19] |
| g1e | 0xb097d41f | 1.294 | 22.859.700 | 1.294 | 0 | 2.901.374 | 1 | [P: probe_fdata.py, 2026-12-19] |
| g1em | 0x4d0102ac | 2 | 4.584.632 | 2 | 0 | 2.181.000 | 1 | [P: probe_fdata.py, 2026-12-19] |
| kscl | 0x5599aa51 | 374 | 3.909.973 | 374 | 0 | 804.236 | 4 | [P: probe_fdata.py, 2026-12-19] |
| sid | 0x133d2c3b | 17 | 3.559.668 | 17 | 0 | 2.063.079 | 2 | [P: probe_fdata.py, 2026-12-19] |
| texinfo | 0xf20de437 | 4.751 | 1.071.692 | 4.751 | 0 | 329.101 | 5 | [P: probe_fdata.py, 2026-12-19] |
| kidsrender | 0xb1630f51 | 18 | 896.140 | 18 | 0 | 145.290 | 2 | [P: probe_fdata.py, 2026-12-19] |
| oid | 0x1ab40ae8 | 642 | 542.508 | 635 | 7 | 354.412 | 8 | [P: probe_fdata.py, 2026-12-19] |
| ktid | 0x8e39aa37 | 6.297 | 394.400 | 6.257 | 40 | 462.765 | 13 | [P: probe_fdata.py, 2026-12-19] |
| efpl | 0xd7f47fb1 | 5 | 379.688 | 5 | 0 | 293.338 | 2 | [P: probe_fdata.py, 2026-12-19] |
| g1co | 0x54738c76 | 2 | 78.672 | 2 | 0 | 46.980 | 1 | [P: probe_fdata.py, 2026-12-19] |
| mtl | 0xb340861a | 1.777 | 78.176 | 1.749 | 28 | 77.024 | 8 | [P: probe_fdata.py, 2026-12-19] |
| grp | 0x56efe45c | 390 | 45.248 | 322 | 68 | 17.793 | 8 | [P: probe_fdata.py, 2026-12-19] |
| sgcbin | 0xb0a14534 | 1 | 17.248 | 1 | 0 | 4.461 | 1 | [P: probe_fdata.py, 2026-12-19] |
| kts | 0xed410290 | 42 | 4.056 | 42 | 0 | 3.033 | 10 | [P: probe_fdata.py, 2026-12-19] |
| kidstask | 0x1fdcaa40 | 1 | 3.868 | 1 | 0 | 1.280 | 1 | [P: probe_fdata.py, 2026-12-19] |
| swg | 0x5c3e543c | 2 | 1.624 | 2 | 0 | 193 | 1 | [P: probe_fdata.py, 2026-12-19] |
| mit | 0x6dbd6ea6 | 1 | 916 | 1 | 0 | 491 | 1 | [P: probe_fdata.py, 2026-12-19] |
| rigbin | 0x27bc54b7 | 3 | 80 | 3 | 0 | 129 | 1 | [P: probe_fdata.py, 2026-12-19] |

Tipos nuevos respecto a 2.0.1a: **ninguno** (`nuevos_respecto_2.0.1a = []`, `faltan_vs_2.0.1a = []`); los 25 nombres presentes son efpl, g1a, g1co, g1e, g1em, g1m, g1n, g1s, g1t, grp, kidsobjdb, kidsrender, kidstask, kscl, ktid, kts, mit, mtl, oid, rigbin, sgcbin, sid, srsa, swg, texinfo [P: probe_fdata.py, 2026-12-19].

Entradas sin comprimir (143): ktid 40, grp 68, mtl 28, oid 7; el resto de tipos con 0. Están marcadas en `fdata-entradas-3.0.0.csv` con `es_comprimido=0` y `comprimido == sin_comprimir` [P: probe_fdata.py, 2026-12-19].

### 2.3 Los cinco tipos pedidos: qué `.fdata` los contienen

| tipo | type_ktid | entradas | bytes sin comprimir | comprimidas | sin comprimir | nº ficheros | ficheros | Sello |
|---|---|---|---|---|---|---|---|---|
| g1m | 0x563bdef1 | 3.633 | 359.024.436 | 3.633 | 0 | 10 | 0x03a38715.fdata, 0x05d525ae.fdata, 0x38f972af.fdata, 0x738d2a35.fdata, 0x79c5b922.fdata, 0x939e81a6.fdata, 0x99d71093.fdata, 0xc884bce7.fdata, 0xcebd4bd4.fdata, 0xfd6af828.fdata | [P: probe_fdata.py, 2026-12-19] |
| g1t | 0xafbec60c | 16.332 | 7.020.638.060 | 16.332 | 0 | 17 | 0x00011c54.fdata, 0x00176283.fdata, 0x0017d6e2.fdata, 0x00184b41.fdata, 0x03a38715.fdata, 0x05d525ae.fdata, 0x38f972af.fdata, 0x57e5b452.fdata, 0x738d2a35.fdata, 0x79c5b922.fdata, 0x939e81a6.fdata, 0x99d71093.fdata, 0xb6a6f383.fdata, 0xc884bce7.fdata, 0xcebd4bd4.fdata, 0xe8fc91c2.fdata, 0xfd6af828.fdata | [P: probe_fdata.py, 2026-12-19] |
| mtl | 0xb340861a | 1.777 | 78.176 | 1.749 | 28 | 8 | 0x03a38715.fdata, 0x738d2a35.fdata, 0x79c5b922.fdata, 0x939e81a6.fdata, 0x99d71093.fdata, 0xc884bce7.fdata, 0xcebd4bd4.fdata, 0xfd6af828.fdata | [P: probe_fdata.py, 2026-12-19] |
| ktid | 0x8e39aa37 | 6.297 | 394.400 | 6.257 | 40 | 13 | 0x03a38715.fdata, 0x05d525ae.fdata, 0x38f972af.fdata, 0x57e5b452.fdata, 0x738d2a35.fdata, 0x79c5b922.fdata, 0x939e81a6.fdata, 0x99d71093.fdata, 0xb6a6f383.fdata, 0xc884bce7.fdata, 0xcebd4bd4.fdata, 0xe8fc91c2.fdata, 0xfd6af828.fdata | [P: probe_fdata.py, 2026-12-19] |
| texinfo | 0xf20de437 | 4.751 | 1.071.692 | 4.751 | 0 | 5 | 0x00011c54.fdata, 0x00176283.fdata, 0x0017d6e2.fdata, 0x00184b41.fdata, 0x05d525ae.fdata | [P: probe_fdata.py, 2026-12-19] |

Los 31 ficheros y sus tipos están en el CSV de entradas `informes/t_377ee5d4/fdata-entradas-3.0.0.csv` (85.189 filas: fichero, índice, hash, type_ktid, tipo, offset, tamaño, comprimido, sin_comprimir, flags, es_comprimido).

## 3. Formatos `.g1t` del dump entero

Salida literal de `pkp.py tex stat` (romfs sustituido):

```
romfs      : <romfs>
entradas   : 16332 g1t (de los .fdata del romfs)
texturas   : 16660 (ilegibles: 0)
versiones  : {'0600': 15595, '0500': 10, '1600': 725, '2600': 2}
plataformas: {'0x18': 16332}
  code   nombre     texturas        %   decodif. escribible
  0x60   dxt1           4808   28.86%         si         si
  0x62   dxt5           3928   23.58%         si         si
  0x66   bc7            3581   21.49%         si         si
  0x64   bc5            2704   16.23%         si         si
  0x63   bc4            1101    6.61%         si         si
  0x0d   rgba32f         277    1.66%         si         si
  0x0a   bgra8           188    1.13%         si         si
  0x0c   rg8              35    0.21%         si         si
  0x65   bc6h             23    0.14%         si         no
  0x0b   r32f             10    0.06%         si         si
  0x10   dxt1              2    0.01%         si         si
  0x01   rgba8             2    0.01%         si         si
  0x12   dxt5              1    0.01%         si         si
escribibles: 16637 de 16660 (99.86 %)
```

`pkp.py tex stat` recorre los 31 `.fdata`: **16.332 entradas g1t, 16.660 texturas, 0 ilegibles**; versiones `0600:15595, 0500:10, 1600:725, 2600:2`; plataformas `0x18:16332` [P: tex stat, 2026-12-19].

Además, en el contenedor KTGL hay **70 entradas GT1G** no declaradas en `registry` que parsean con el mismo `g1t.py` (70/70, 1.245 texturas; ver §1.2) y que `pkp tex stat` no ve porque no están en `.fdata`. Para dar el dump entero se miden las dos fuentes por separado y se suman: `.fdata`: 16.332 entradas / 16.660 texturas; contenedor: 70 entradas / 1.245 texturas; **total dump: 16.402 entradas / 17.905 texturas** [P: probe_container_g1t.py, 2026-12-19].

### 3.1 Formatos

| code | nombre | `.fdata` | contenedor GT1G | total dump | % del dump | decodificable | encodable() | ENCODABLE_BC | Sello |
|---|---|---|---|---|---|---|---|---|---|
| 0x60 | dxt1 | 4.808 | 477 | 5.285 | 29,52 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x62 | dxt5 | 3.928 | 0 | 3.928 | 21,94 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x66 | bc7 | 3.581 | 180 | 3.761 | 21,01 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x64 | bc5 | 2.704 | 0 | 2.704 | 15,10 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x63 | bc4 | 1.101 | 13 | 1.114 | 6,22 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x0d | rgba32f | 277 | 123 | 400 | 2,23 % | sí | sí | no | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x0b | r32f | 10 | 283 | 293 | 1,64 % | sí | sí | no | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x0a | bgra8 | 188 | 20 | 208 | 1,16 % | sí | sí | no | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x10 | dxt1 | 2 | 129 | 131 | 0,73 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x0c | rg8 | 35 | 0 | 35 | 0,20 % | sí | sí | no | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x65 | bc6h | 23 | 0 | 23 | 0,13 % | sí | no | no | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x12 | dxt5 | 1 | 15 | 16 | 0,09 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x5f | bc7 | 0 | 5 | 5 | 0,03 % | sí | sí | sí | [P: probe_g1t.py/tex stat, 2026-12-19] |
| 0x01 | rgba8 | 2 | 0 | 2 | 0,01 % | sí | sí | no | [P: probe_g1t.py/tex stat, 2026-12-19] |

Cálculo de escribibilidad (con los formatos de cada fuente): [P: tex stat/probe_g1t.py, 2026-12-19]

| fuente | texturas | encodable() = sí | ENCODABLE_BC = sí | no escribibles por `encodable()` | Sello |
|---|---|---|---|---|---|
| `.fdata` (31 ficheros) | 16.660 | 16.637 (99,86 %) | 16.125 (96,79 %) | 23 BC6H 0x65 (0,14 %) | [P: tex stat/probe_g1t.py, 2026-12-19] |
| contenedor GT1G (70 entradas) | 1.245 | 1.245 (100,00 %) | 819 (65,78 %) | 0 no escribibles; 426 fuera de ENCODABLE_BC pero escribibles por ramas crudas (0x0b 283, 0x0d 123, 0x0a 20) | [P: probe_container_g1t.py, 2026-12-19] |
| total dump | 17.905 | 17.882 (99,87 %) | 16.944 (94,63 %) | 23 BC6H 0x65 (0,13 %) | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |

`textures.ENCODABLE_BC` en este kit es ['0x10', '0x12', '0x59', '0x5b', '0x5f', '0x60', '0x62', '0x63', '0x64', '0x66']. En el dump aparecen 8 de esos códigos (0x10, 0x12, 0x60, 0x62, 0x63, 0x64, 0x66 y 0x5f solo en el contenedor); 0x59 y 0x5b no aparecen. `encodable()` da sí a todos los códigos del dump salvo 0x65 (BC6H): 99.86 % escribible en `.fdata` y 99,87 % en el total. La diferencia con `ENCODABLE_BC` son los formatos crudos (`0x01`, `0x0a`, `0x0b`, `0x0c`, `0x0d`: 512 texturas en `.fdata`), que no pasan por `etcpak` pero sí por las ramas crudas de `textures.encode_rgba`.

### 3.2 Dimensiones

| dimensión | `.fdata` | contenedor GT1G | total dump | % del dump | Sello |
|---|---|---|---|---|---|
| 256x256 | 6.214 | 13 | 6.227 | 34,78 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1024x1024 | 3.854 | 3 | 3.857 | 21,54 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 512x512 | 3.253 | 5 | 3.258 | 18,20 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1024x512 | 817 | 670 | 1.487 | 8,30 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 512x256 | 795 | 100 | 895 | 5,00 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1x1 | 348 | 426 | 774 | 4,32 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 64x64 | 428 | 1 | 429 | 2,40 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x128 | 393 | 7 | 400 | 2,23 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x512 | 140 | 1 | 141 | 0,79 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2048x2048 | 98 | 0 | 98 | 0,55 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 512x1024 | 42 | 0 | 42 | 0,23 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x256 | 36 | 0 | 36 | 0,20 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2048x1024 | 33 | 0 | 33 | 0,18 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 32x64 | 28 | 0 | 28 | 0,16 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x128 | 24 | 2 | 26 | 0,15 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x64 | 19 | 0 | 19 | 0,11 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4x4 | 8 | 9 | 17 | 0,09 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1024x128 | 16 | 0 | 16 | 0,09 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 512x128 | 14 | 0 | 14 | 0,08 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2048x256 | 13 | 0 | 13 | 0,07 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1024x256 | 12 | 0 | 12 | 0,07 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4096x2048 | 9 | 0 | 9 | 0,05 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 16x16 | 8 | 1 | 9 | 0,05 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 32x32 | 4 | 2 | 6 | 0,03 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x512 | 6 | 0 | 6 | 0,03 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x64 | 5 | 0 | 5 | 0,03 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1280x720 | 0 | 5 | 5 | 0,03 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x1 | 4 | 0 | 4 | 0,02 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4x128 | 4 | 0 | 4 | 0,02 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 64x512 | 4 | 0 | 4 | 0,02 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4096x1024 | 4 | 0 | 4 | 0,02 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2048x512 | 3 | 0 | 3 | 0,02 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 1024x2048 | 2 | 0 | 2 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 8x8 | 2 | 0 | 2 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4x16 | 2 | 0 | 2 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2x256 | 2 | 0 | 2 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4x64 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x1024 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 2048x4096 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4096x4096 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 16x64 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 8x128 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 512x4096 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x16 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x32 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 4x256 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x4 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 8x64 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 16x128 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 128x32 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 16x4096 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |
| 256x1024 | 1 | 0 | 1 | 0,01 % | [P: probe_g1t.py/probe_container_g1t.py, 2026-12-19] |

Resumen de dimensiones dominantes: 256×256 6.214 (`.fdata`; 37,30 % de 16.660), 1024×1024 3.854, 512×512 3.253, 1024×512 817, 512×256 795, 64×64 428, 128×128 393, 1×1 348 [P: probe_g1t.py, 2026-12-19]. Las dimensiones del contenedor son sobre todo 1024×512 (670), 1×1 (426) y 512×256 (100) [P: probe_container_g1t.py, 2026-12-19].

## 4. Tablas de texto de 3.0.0

Familias de `bases.py` 3.0.0: `text_desc_start=4905` (ids 4905–4913) y `text_names_start=4914` (ids 4914–4922), 9 idiomas cada una (3.0.0); `count=4000`, `version=2`; el `bases.py` declara `text_pool_desc=128064` y `text_pool_names=128070` [P: probe_text2.py, 2026-12-19].

Salida literal de `probe_text2.py` (45 líneas; `text2-out.txt` en `informes/t_377ee5d4/`):

```
base 3.0.0 bases.py desc_start 4905 names_start 4914 count 4000 pool_desc_declarado 128064 pool_names_declarado 128070
es index en NAMES_LANGS = 5

== desc [4905, 4906, 4907, 4908, 4909, 4910, 4911, 4912, 4913] ==
#4905 jp    payload=282728 count=4000 ver=2 stride=8 pool@32064 pool=250664 slots=4000 nonempty=1746 bytes_sin_nul=246658 bytes_con_nul=248404 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 29896, 'cjk': 10032, 'hiragana': 45366, 'latin_nonascii': 6787, 'katakana': 10069} chars 102150 bad_utf8 0
#4906 en    payload=184880 count=4000 ver=2 stride=8 pool@32064 pool=152816 slots=4000 nonempty=1746 bytes_sin_nul=148809 bytes_con_nul=150555 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 147147, 'latin_nonascii': 634} chars 147781 bad_utf8 0
#4907 fr    payload=200392 count=4000 ver=2 stride=8 pool@32064 pool=168328 slots=4000 nonempty=1746 bytes_sin_nul=164322 bytes_con_nul=166068 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 155518, 'latin_nonascii': 4402, 'de_marca': 1, 'fr_marca': 44} chars 159920 bad_utf8 0
#4908 it    payload=190920 count=4000 ver=2 stride=8 pool@32064 pool=158856 slots=4000 nonempty=1746 bytes_sin_nul=154850 bytes_con_nul=156596 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 152790, 'latin_nonascii': 1030} chars 153820 bad_utf8 0
#4909 de    payload=198128 count=4000 ver=2 stride=8 pool@32064 pool=166064 slots=4000 nonempty=1746 bytes_sin_nul=162062 bytes_con_nul=163808 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 156069, 'latin_nonascii': 2986, 'de_marca': 2731} chars 159055 bad_utf8 0
#4910 es    payload=193248 count=4000 ver=2 stride=8 pool@32064 pool=161184 slots=4000 nonempty=1746 bytes_sin_nul=157179 bytes_con_nul=158925 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'ascii': 151667, 'latin_nonascii': 2756, 'es_marca': 497, 'de_marca': 1} chars 154423 bad_utf8 0
#4911 zh-TW payload=168960 count=4000 ver=2 stride=8 pool@32064 pool=136896 slots=4000 nonempty=1746 bytes_sin_nul=132889 bytes_con_nul=134635 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'cjk': 37445, 'latin_nonascii': 4422, 'ascii': 7288} chars 49155 bad_utf8 0
#4912 kr    payload=189088 count=4000 ver=2 stride=8 pool@32064 pool=157024 slots=4000 nonempty=1746 bytes_sin_nul=153024 bytes_con_nul=154770 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'hangul': 43060, 'ascii': 23829, 'latin_nonascii': 5} chars 66894 bad_utf8 0
#4913 zh-CN payload=163536 count=4000 ver=2 stride=8 pool@32064 pool=131472 slots=4000 nonempty=1746 bytes_sin_nul=127466 bytes_con_nul=129212 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
    scripts {'cjk': 35615, 'latin_nonascii': 4445, 'ascii': 7286} chars 47346 bad_utf8 0
RESUMEN desc {'start': 4905, 'ids': [4905, 4906, 4907, 4908, 4909, 4910, 4911, 4912, 4913], 'tables': 9, 'records': 36000, 'slots': 36000, 'nonempty': 15714, 'bytes_nonempty_no_nul': 1447259, 'bytes_nonempty_with_nul': 1462973, 'pool_bytes': 1483304, 'pool_starts': [32064]}

== names [4914, 4915, 4916, 4917, 4918, 4919, 4920, 4921, 4922] ==
#4914 jp    payload=219848 count=4000 ver=2 stride=32 pool@128070 pool=91778 slots=23994 nonempty=2515 bytes_sin_nul=67784 bytes_con_nul=70299 okNUL=True contiguas=- b=-
    scripts {'katakana': 9703, 'hiragana': 11433, 'latin_nonascii': 294, 'ascii': 1490, 'cjk': 668} chars 23588 bad_utf8 0
#4915 en    payload=354104 count=4000 ver=2 stride=32 pool@128070 pool=226034 slots=24000 nonempty=10060 bytes_sin_nul=202034 bytes_con_nul=212094 okNUL=True contiguas=- b=-
    scripts {'ascii': 193090, 'latin_nonascii': 3080} chars 196170 bad_utf8 0
#4916 fr    payload=358336 count=4000 ver=2 stride=32 pool@128070 pool=230266 slots=23999 nonempty=10060 bytes_sin_nul=206267 bytes_con_nul=216327 okNUL=True contiguas=- b=-
    scripts {'ascii': 194627, 'latin_nonascii': 5704, 'fr_marca': 68} chars 200331 bad_utf8 0
#4917 it    payload=359920 count=4000 ver=2 stride=32 pool@128070 pool=231850 slots=23995 nonempty=10060 bytes_sin_nul=207855 bytes_con_nul=217915 okNUL=True contiguas=- b=-
    scripts {'ascii': 205223, 'latin_nonascii': 1076} chars 206299 bad_utf8 0
#4918 de    payload=456136 count=4000 ver=2 stride=32 pool@128070 pool=328066 slots=23999 nonempty=15090 bytes_sin_nul=304067 bytes_con_nul=319157 okNUL=True contiguas=- b=-
    scripts {'ascii': 292549, 'latin_nonascii': 5399, 'de_marca': 4259} chars 297948 bad_utf8 0
#4919 es    payload=356232 count=4000 ver=2 stride=32 pool@128070 pool=228162 slots=23995 nonempty=10060 bytes_sin_nul=204167 bytes_con_nul=214227 okNUL=True contiguas=- b=-
    scripts {'ascii': 196731, 'latin_nonascii': 3486, 'es_marca': 460} chars 200217 bad_utf8 0
#4920 zh-TW payload=308160 count=4000 ver=2 stride=32 pool@128070 pool=180090 slots=24001 nonempty=10060 bytes_sin_nul=156089 bytes_con_nul=166149 okNUL=True contiguas=- b=-
    scripts {'cjk': 48899, 'latin_nonascii': 2792, 'ascii': 1016} chars 52707 bad_utf8 0
#4921 kr    payload=339296 count=4000 ver=2 stride=32 pool@128070 pool=211226 slots=23998 nonempty=10060 bytes_sin_nul=187228 bytes_con_nul=197288 okNUL=True contiguas=- b=-
    scripts {'hangul': 57528, 'ascii': 13948, 'latin_nonascii': 232} chars 71708 bad_utf8 0
#4922 zh-CN payload=306584 count=4000 ver=2 stride=32 pool@128070 pool=178514 slots=23998 nonempty=10060 bytes_sin_nul=154516 bytes_con_nul=164576 okNUL=True contiguas=- b=-
    scripts {'cjk': 48388, 'latin_nonascii': 2768, 'ascii': 1012, 'katakana': 12} chars 52180 bad_utf8 0
RESUMEN names {'start': 4914, 'ids': [4914, 4915, 4916, 4917, 4918, 4919, 4920, 4921, 4922], 'tables': 9, 'records': 36000, 'slots': 215979, 'nonempty': 88025, 'bytes_nonempty_no_nul': 1690007, 'bytes_nonempty_with_nul': 1778032, 'pool_bytes': 1905986, 'pool_starts': [128070]}
elapsed 1.09
```

### 4.1 Resumen por familia (geometría medida)

| familia | ids | tablas | registros (count cab.) | slots | no vacías | bytes sin NUL (no vacías) | bytes con NUL (no vacías) | bytes con NUL (todos los slots) y pool | pool start | Sello |
|---|---|---|---|---|---|---|---|---|---|---|
| descripciones | 4905–4913 | 9 | 36.000 | 36.000 | 15.714 | 1.447.259 | 1.462.973 | 1.483.259 + 45 B de cola = 1.483.304 B de pool | 32.064 | [P: probe_text2.py, 2026-12-19] |
| nombres | 4914–4922 | 9 | 36.000 | 215.979 | 88.025 | 1.690.007 | 1.778.032 | 1.905.986 (+0 B de cola = pool 1.905.986) | 128.070 | [P: probe_text2.py, 2026-12-19] |

Nota de definición: en **descripciones** `slots=36.000` = una cadena por registro de 4.000; `bytes con NUL (todos los slots)` = 1.483.259 B y el pool tiene 1.483.304 B (45 B de cola medidos). En **nombres** hay 6 slots por registro de 4.000 (24.000 huecos) repartidos en 215.979 slots reales (el pool truncado/sin relleno de algunos idiomas explica la diferencia); `bytes con NUL (todos los slots)` = 1.905.986 B = pool exactamente [P: probe_text2.py, 2026-12-19].

### 4.2 Por tabla

| familia | id | idioma | payload B | count cab. | version | stride medido | pool start | pool B | slots | no vacías | bytes sin NUL | bytes con NUL (no vacías) | Sello |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| desc | 4905 | jp | 282.728 | 4.000 | 2 | 8 | 32.064 | 250.664 | 4.000 | 1.746 | 246.658 | 248.404 | [P: probe_text2.py, 2026-12-19] |
| desc | 4906 | en | 184.880 | 4.000 | 2 | 8 | 32.064 | 152.816 | 4.000 | 1.746 | 148.809 | 150.555 | [P: probe_text2.py, 2026-12-19] |
| desc | 4907 | fr | 200.392 | 4.000 | 2 | 8 | 32.064 | 168.328 | 4.000 | 1.746 | 164.322 | 166.068 | [P: probe_text2.py, 2026-12-19] |
| desc | 4908 | it | 190.920 | 4.000 | 2 | 8 | 32.064 | 158.856 | 4.000 | 1.746 | 154.850 | 156.596 | [P: probe_text2.py, 2026-12-19] |
| desc | 4909 | de | 198.128 | 4.000 | 2 | 8 | 32.064 | 166.064 | 4.000 | 1.746 | 162.062 | 163.808 | [P: probe_text2.py, 2026-12-19] |
| desc | 4910 | es | 193.248 | 4.000 | 2 | 8 | 32.064 | 161.184 | 4.000 | 1.746 | 157.179 | 158.925 | [P: probe_text2.py, 2026-12-19] |
| desc | 4911 | zh-TW | 168.960 | 4.000 | 2 | 8 | 32.064 | 136.896 | 4.000 | 1.746 | 132.889 | 134.635 | [P: probe_text2.py, 2026-12-19] |
| desc | 4912 | kr | 189.088 | 4.000 | 2 | 8 | 32.064 | 157.024 | 4.000 | 1.746 | 153.024 | 154.770 | [P: probe_text2.py, 2026-12-19] |
| desc | 4913 | zh-CN | 163.536 | 4.000 | 2 | 8 | 32.064 | 131.472 | 4.000 | 1.746 | 127.466 | 129.212 | [P: probe_text2.py, 2026-12-19] |
| names | 4914 | jp | 219.848 | 4.000 | 2 | 32 | 128.070 | 91.778 | 23.994 | 2.515 | 67.784 | 70.299 | [P: probe_text2.py, 2026-12-19] |
| names | 4915 | en | 354.104 | 4.000 | 2 | 32 | 128.070 | 226.034 | 24.000 | 10.060 | 202.034 | 212.094 | [P: probe_text2.py, 2026-12-19] |
| names | 4916 | fr | 358.336 | 4.000 | 2 | 32 | 128.070 | 230.266 | 23.999 | 10.060 | 206.267 | 216.327 | [P: probe_text2.py, 2026-12-19] |
| names | 4917 | it | 359.920 | 4.000 | 2 | 32 | 128.070 | 231.850 | 23.995 | 10.060 | 207.855 | 217.915 | [P: probe_text2.py, 2026-12-19] |
| names | 4918 | de | 456.136 | 4.000 | 2 | 32 | 128.070 | 328.066 | 23.999 | 15.090 | 304.067 | 319.157 | [P: probe_text2.py, 2026-12-19] |
| names | 4919 | es | 356.232 | 4.000 | 2 | 32 | 128.070 | 228.162 | 23.995 | 10.060 | 204.167 | 214.227 | [P: probe_text2.py, 2026-12-19] |
| names | 4920 | zh-TW | 308.160 | 4.000 | 2 | 32 | 128.070 | 180.090 | 24.001 | 10.060 | 156.089 | 166.149 | [P: probe_text2.py, 2026-12-19] |
| names | 4921 | kr | 339.296 | 4.000 | 2 | 32 | 128.070 | 211.226 | 23.998 | 10.060 | 187.228 | 197.288 | [P: probe_text2.py, 2026-12-19] |
| names | 4922 | zh-CN | 306.584 | 4.000 | 2 | 32 | 128.070 | 178.514 | 23.998 | 10.060 | 154.516 | 164.576 | [P: probe_text2.py, 2026-12-19] |

### 4.3 Verificación de los ids de idioma (no se da por supuesto)

- Las listas de ids son exactamente 4905–4913 y 4914–4922 (9 + 9, contiguos) y `registry.get(id, '3.0.0')` devuelve `language` `jp, en, fr, it, de, es, zh-TW, kr, zh-CN` en ese orden para ambas familias: índice 5 = `es` ⇒ desc `#4910` y nombres `#4919` [P: probe_text2.py/registry, 2026-12-19].
- Medido sobre el contenido (marcas Unicode de cada idioma, no el nombre): solo `#4910` (desc) y `#4919` (nombres) tienen `es_marca` (`¿¡ñ`): 497 marcas en desc y 460 en nombres. Solo `#4907`/`#4916` tienen `fr_marca` (44/68); `de_marca` se concentra en `#4909`/`#4918` (2731/4259) con 1 marca suelta en `#4907` y `#4910`; las tablas jp tienen hiragana+katakana; kr tiene hangul; zh-TW/zh-CN tienen CJK [P: probe_text2.py, 2026-12-19].
- Los ids son los de 2.0.1a desplazados +269 (4636→4905 y 4645→4914), como documenta el censo histórico. Listas medidas de ids con `es_marca`, `fr_marca` y `de_marca` (>0): es [4910, 4919], fr [4907, 4916], de [4907, 4909, 4910, 4918] [P: probe_text2.py, 2026-12-19].

### 4.4 Aviso de kit: la geometría de las 9 descripciones no es la declarada

`registry` (y `pkp.py info`) declaran para `#4905`–`#4913` 4.000 registros de 32 B y pool en 64+4.000×32 = 128.064. La medición da **stride 8 B y pool en 32.064 = 64+4.000×8**: con esa geometría cuadran 4.000/4.000 slots contiguos y 4.000/4.000 terminados en NUL en cada una de las 9 tablas, y el pool resultante es exactamente el payload menos 32.064 (p. ej. #4905: 282.728−32.064=250.664; #4910: 193.248−32.064=161.184). Con la geometría declarada el parseo da otra cosa y basura (p. ej. `text-out.txt` daba #4905 «slots=2781, nonempty=1097, non_utf8=1»), por eso esas cifras se descartan y no se usan [P: probe_text2.py, 2026-12-19].

Evidencia literal del parseo con la geometría declarada (extracto de `text-out.txt`, solo para mostrar el error; no se usa):

```
desc #4905 jp    payload=282728 count=4000 ver=2 pool_start=128064 pool=154664 slots=2781 nonempty=1097 bytes=151883 chars=62524
desc #4910 es    payload=193248 count=4000 ver=2 pool_start=128064 pool=65184 slots=2197 nonempty=720 bytes=62987 chars=61782
```

Evidencia literal del parseo con la geometría medida (`text2-out.txt`):

```
#4905 jp    payload=282728 count=4000 ver=2 stride=8 pool@32064 pool=250664 slots=4000 nonempty=1746 bytes_sin_nul=246658 bytes_con_nul=248404 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
#4910 es    payload=193248 count=4000 ver=2 stride=8 pool@32064 pool=161184 slots=4000 nonempty=1746 bytes_sin_nul=157179 bytes_con_nul=158925 okNUL=4000 contiguas=4000 b={0: 2249, 1: 1387, 10: 214, 11: 108, 8: 28, 9: 13, 18: 1}
```

No se ha tocado `registry.py` ni `bases.py`: es una tarjeta de solo lectura; queda como defecto de medición del kit que `bases.text_pool_desc` sea 128.064 y que `TableSpec` de desc use stride 32 (el pool correcto medido es 32.064 y stride 8). `check_header` no lo detecta porque solo contrasta count/version y longitud ≥ fin de registros.

### 4.5 Censo global de texto con el esquema 8 B

Aplicando `textpool.es_tabla` (≥1 cadena no vacía, registros contiguos, NUL final, UTF-8 estricto) a todas las entradas del contenedor: **2.693 tablas, 694.912 registros, 298.668 cadenas no vacías, 36.131.019 B sin NUL, 36.825.931 B con NUL** [P: probe_misc.py, 2026-12-19]. Incluye las 9 descripciones (ids en `includes_desc_ids` de `misc-summary.json`); las 9 de nombres tienen registros de 32 B y se cuentan en §4.1, no aquí.

Salida literal del resumen de `probe_misc.py`:

```
== texto pool 8B ==
{
  "tables": 2693,
  "records": 694912,
  "slots": 694912,
  "nonempty": 298668,
  "bytes_no_nul": 36131019,
  "bytes_with_nul": 36825931,
  "ids_first": [
    1625,
    1722,
    2070,
    2071,
    2072,
    2073,
    2074,
    2075,
    2076,
    2077,
    2078,
    2079,
    2080,
    2081,
    2082,
    2083,
    2084,
    2085,
    2086,
    2087
  ],
  "includes_desc_ids": [
    4905,
    4906,
    4907,
    4908,
    4909,
    4910,
    4911,
    4912,
    4913
  ]
}
== blobs >=604 B ==
{'count': 6836, 'bytes': 602161266, 'total_raw': 602619398}
```

### 4.6 Bloques de 9 tablas: firma de contenido y referente

**Medición:** 23-dic-2026, tarjeta `t_6f7eefdb`; sondas y salidas en `informes/t_6f7eefdb/` y tabla por bloque en `informes/t_6f7eefdb/censo-bloques-3.0.0.tsv` (solo ids, cifras y nombre de familia; ningún texto del juego). Ficha de lo demostrado: `registry.BLOQUES_TEXTPOOL`. Solo lectura.

**Conjunto.** Los 2.684 `textpool` de `TEXTPOOL` forman 298 bloques alineados de 9 (2.682 tablas, 40.785.904 B raw) más 2 sueltos (`#1625`, `#1722`; 9.288 B). De los 298, 283 tienen idioma declarado (`BLOQUES_IDIOMA`: 2.547 tablas, 40.188.912 B = **98,51 %** de los 40.795.192 B de las 2.684) y 15 no (135 tablas, 596.992 B). Fuera de `TEXTPOOL` están las 9 descripciones `#4905`–`#4913` (1.771.880 B) y los 9 nombres `#4914`–`#4922` (3.058.616 B, `kind="text"`): ambas se indexan con `#1097.+34 nameIndex` (§4.4, `docs/SPEC-ITEM-ROW.md`; de los 2.554 `nameIndex` distintos de `#1097`, 1.733 caen en fila con texto de `#4910`) y no entran en los 298 bloques.

**Firma de contenido** (tabla ES de cada bloque; `[P: s10_firma.py]`): `dialogo` = ≥50 % de las cadenas no vacías con marca de escena (`<$voicel`, `<$motion`, `<$emotion`, `<$facial`, `<$comeff`…); `texto_con_marcas` = sin escena y ≥30 % con macros/marcas; `etiqueta_corta` = sin escena, media ≤30 B y máxima ≤80 B; `texto_largo` = sin escena ni macros, media >30 B; `dialogo_parcial` = escena 20–50 %.

| familia de firma | bloques | tablas | B raw | % textpool |
|---|---:|---:|---:|---:|
| `dialogo` | 142 | 1.278 | 31.565.336 | 77,38 |
| `texto_con_marcas` | 41 | 369 | 4.845.424 | 11,88 |
| `etiqueta_corta` | 79 | 711 | 3.078.720 | 7,55 |
| `texto_largo` | 19 | 171 | 507.224 | 1,24 |
| `dialogo_parcial` | 2 | 18 | 192.208 | 0,47 |

**Referente** (283 bloques con idioma; `[P: s11_referentes.py, s13_mapas.py, s15_maestro.py]`):

| estado | bloques | tablas | B raw | % textpool | criterio |
|---|---:|---:|---:|---:|---|
| verificado | 10 | 90 | 1.763.528 | 4,32 | ficha `registry.BLOQUES_TEXTPOOL` (tabla de abajo) |
| candidato_mapa | 59 | 531 | 7.146.096 | 17,52 | tabla con el mismo `count` y una columna cuyo mapa de filas no nulas coincide con el texto no vacío (Jaccard ≥0,90; ≥15 filas con texto; `ne/count` ≤0,85) |
| candidato_columna | 29 | 261 | 4.176.864 | 10,24 | columna con ≥10 valores distintos en `[0,count)`, ≥90 % en filas con texto y ≥50 % de las filas con texto cubiertas |
| sin_referente | 185 | 1.665 | 27.102.424 | 66,44 | nada por encima de los umbrales en las 2.464 tablas estructuradas |

Verificados (contenido y referente demostrados; cada fila cita su fuente):

| bloque | qué es | referente | evidencia |
|---|---|---|---|
| `2412`–`2420` | descripciones de peticiones (1.201; ES `#2417`, 614 con texto) | `#70` fila | 614 = raíces de `#70` (609/614 coinciden, J=0,984); `t_43d3305e` |
| `2421`–`2429` | títulos de peticiones (1.201; ES `#2426`, 686) | `#70` fila | 686 = filas con id propio (681/686, J=0,986); fila 963 = la del título que cita la ficha del vault; `t_43d3305e` |
| `4806`–`4814` | descripciones de hábitat (501; ES `#4811`, 277) | [NP] | `t_43d3305e` §1.4; los nombres van en `#4797`–`#4805` (6 slots, fuera de textpool) |
| `5211`–`5219` | nombres de especie (1.024; ES `#5216`, 402) | `#1654` fila = id de especie | fila 466; `t_43d3305e` §1.3 |
| `5220`–`5228` | nombres de movimiento (61; ES `#5225`, 11) | `#1187` fila = id de movimiento | fila 6; `t_e9df3c44` |
| `5229`–`5237` | descripciones de movimiento (61; ES `#5234`, 8) | `#1187` fila | `t_e9df3c44` |
| `5355`–`5363` | nombres de especialidad (64; ES `#5360`, 34) | id de especialidad (fila 21 = pintar) | `t_e9df3c44` |
| `5409`–`5417` | mensajes de pintura y Camuflaje (354; ES `#5414`, 290) | [NP] | `t_e9df3c44` §1 |
| `5454`–`5462` | cuerpo de la ayuda (501; ES `#5459`, 220) | [NP] | `t_43d3305e` §1.4 |
| `5463`–`5471` | títulos de la ayuda (501; ES `#5468`, 245) | [NP] | `t_43d3305e` §1.4 |

Los dos estados `candidato_*` **no son uso demostrado**: no hay campo ni traza del binario que los lea; se anotan para la siguiente medición. De los 59 de mapa, 34 son bloques de diálogo emparejados con una tabla de 16 B/fila y `version=0` (`#1374`, `#1380`, `#1381`, `#1393`, …, `#1553`: su byte `+0` no nulo coincide con las filas con texto, J 0,90–1,00) y 2 bloques de 1.000 filas (`#5166`, `#5193`; los otros dos de esa serie, `#5184` y `#5202`, están entre los 15 sin idioma) con `#1180`. Entre los de columna destacan `#5346` (1.500 filas) ← `#538+28` (398 valores distintos) y `#5472`/`#5481`/`#5490` (251) ← `#1353+88`. El barrido usó las 2.464 tablas `records` del registry 3.0.0: 1.738 pares (bloque, columna) con J≥0,85 en 117 bloques antes de filtrar; 64 bloques tenían algún candidato por valor (689 pares) y quedan los 59 + 29 de la tabla al exigir ≥15 filas con texto.

**Búsqueda en fuentes de la comunidad** (24-dic-2026; comandos y salida literal en `informes/t_6f7eefdb/out/s17-busqueda-comunidad-out.txt`, `sondas/s17_busqueda.sh`). `build/refs` no existe en el kit (`build` apunta a `D:/Proyectos-build/contentreform-kit-build`); las referencias locales están en `pokopia-f2/taller/refs/{Kissaki,RDBExplorer}`, `pokopia-f3/taller/refs/vgmstream`, `pokopia-tools/build/pokohex` (clon de berichan/PokoHex, HEAD `cd285bf`) y `pokopia-stgdat/taller/pokohex`. Se bajó además PokoHex `main` (`2de3651`, 16-nov-2026) y se consultaron por API `umin135/KashiraModManager`, `DeathChaos25/fdata_dump` y `eArmada8/yumia_fdata_tools`; `grep -rniE '\btextpool\b|\btext_pool\b'` da **0 líneas** en PokoHex, Kissaki y RDBExplorer, **0** en esos tres repos y **0** en `Switch2/fork-src`, `pokopia-native` y `eden-trace`. **Ninguna de esas fuentes tiene tabla de catálogo de bloques ni lista de ids de las 298 `textpool`.** PokoHex sí lee tablas de texto con ids fijos (`PokoHex.Parsing/GameAbilityDumper.cs` 4942/61 y 2332/128; `GameCatalogueDumper.cs` 4933+shift/1024×8 y 4537+shift/501×12; `GamePhotoDumper.cs` 5059+shift/101, 4870 y 4141; `GameItemDumper.cs` nombres 4453–4461 + 192), pero en este dump esos ids no tienen esas geometrías (`#4942` 51 filas, `#2332` 64, `#4933` 11, `#4537` 201, `#5059` 64, `#4870` 11, `#4141` no es textpool, `#4646`/`#4650` 51): no son trasladables sin conciliar versión [P: s17].

**Catálogo comunitario por contenido** (`ChicoEevee/PokopiaTexts`, github; commit `4941282`, 10-dic-2026, «3.0.0 Update»; tarball sha256 `65dbe035bff265781427cd5e8607c69d237afcf702c6c43eb9757bc1bb6dbbc8`; 291 JSON por idioma + `all/`, sin ids de entrada). Cruzando cada bloque con los grupos del catálogo por igualdad de texto en la misma fila y en los 9 idiomas (`s16_comunidad.py`, `out/s16-comunidad-out.txt`, `catalogo-comunidad-3.0.0.tsv`): **283/283 bloques con idioma = 2.547 tablas / 40.188.912 B = 98,51 % de textpool**, un nombre por bloque, 0 empates y 0 etiquetas repetidas (`registry.CATALOGO_TEXTPOOL`, 283 entradas). Los 10 verificados de la tabla de arriba casan uno a uno: 2412 `HabitatChallenge_Hint` (lo que el censo llamaba descripciones de peticiones), 2421 `HabitatChallenge_Title`, 4806 `Habitat_Description`, 5211 `Pokemon_Name`, 5220 `Move_Name`, 5229 `Move_Description`, 5355 `Specialty_Name`, 5409 `Specialty_Message`, 5454 `Tips_Text`, 5463 `Tips_Title`. Por familia: diálogo 142/142 (`Story_Event*` 100, `PokemonTalk_Personality*` 18, `PokemonChat_Pair*` 15, `PokemonTalk_Special*` 2, `Habitat_FirstMeet*` 2, `Story_Gate`, `Story_Special`, `Professor_Talk`, `Professor_Research`, `Shop_Craft_Dialogue`), `texto_con_marcas` 41/41, `etiqueta_corta` 79/79, `texto_largo` 19/19, `dialogo_parcial` 2/2. Además las 9 descripciones `#4905`–`#4913` son **`Item_Description`** (1.746 filas con texto de 4.000, exactas en los 9 idiomas) y el rechazado `#4932`–`#4940` es **`Language_Name`** (11 filas, 9 tablas exactas), en `registry.CATALOGO_FUERA_DE_BLOQUES`; los 2 sueltos (`#1625`, `#1722`) no casan con ninguna etiqueta. Quedan 16 grupos del catálogo sin bloque (`Building_Name#Name/AtLocation`, `Habitat_Name#Name/AtLocation`, `Item_Name#Singular/SingularCase/Plural/Unit/UnitCase/UnitPlural`, `Location_Facility#Name/AtLocation`, `Pokemon_SpeciesName`, `Story_Prologue`); los de variantes apuntan a las tablas de nombres `#4914`–`#4922` (contienen cadenas de `Pokemon_SpeciesName`, `Building_Name`, `Item_Name`…), fuera de las `textpool`. Los otros 14 bloques sin idioma tampoco casan.

**Pase 3: serie de guion de 16 B/fila y `#1706`.** Sondas y salidas en `informes/t_ffcf9966/`; estado actualizado por bloque en `informes/t_ffcf9966/censo-bloques-referentes.tsv`. **B raw** = suma del payload completo (sin cabecera del contenedor) de las 9 tablas del bloque, medido en el dump: lo anota por bloque la columna `raw_bloque` del censo (`informes/t_6f7eefdb/censo-bloques-3.0.0.tsv`), reelaborada al estado de esta pasada por `p23_estado_p3.py`; los 283 bloques con idioma suman 40.188.912 B.

- **Serie de guion paralela.** 187 tablas `records` de 16 B/fila y `version=0` en `#1378`–`#1573` (huecos 1403, 1423, 1424, 1433, 1455, 1469, 1470, 1570, 1572; en ese rango hay 4 tablas más de igual geometría que no la siguen), con u16 `+4` = tabla − 1378 en el 100 % de sus filas. **No es un mapa id → fila**: en los 47 pares de `registry.GUION_PARALELO_TEXTPOOL` ningún campo u16/u32 toma por valores el conjunto de filas con texto (0/47), ningún campo contiene el id del bloque (0/47) y la correspondencia es posicional (fila i ↔ fila i; mismo `count` en 47/47). El byte `+0` no nulo coincide con las filas con texto ES con J 0,854–1,000 en 47 bloques; en el control de permutación (200 máscaras barajadas por par) el J real supera el máximo barajado en 47/47 pares (mediana de los máximos 0,477). Fuera de la serie: 3456, 3519, 4959 (varias tablas empatadas) y 3528 (`#1487`, 14 filas con texto de 14: la máscara no discrimina). El dict `registry.GUION_PARALELO_TEXTPOOL` guarda los 47 pares medidos (incluidos 3105 y 3123, que pasan a `verificado` por `#1706`); el estado `paralela_guion` de la tabla de abajo tiene 45 de esos pares más 2 empates (`3456`←`#1479`, `3519`←`#1432`). Es **inferencia** (tabla paralela de guion; no se ha leído consumidor en el binario), no `verificado`.
- **`#1706`** (4 filas × 20 B, `count=4`, `version=0`, 144 B): fila 0 a ceros; filas 1–3 = los 9 ids consecutivos de las tablas de cada bloque (u16 `+0`..`+16`, último u16 0): fila 1 = 3105..3113 (`Story_Event053`), fila 2 = 3114..3122 (`Story_Event054`), fila 3 = 3123..3131 (`Story_Event055`). Referente literal (catálogo de grupos de idioma, no mismo `count`) de esos 3 bloques, añadidos a `registry.BLOQUES_TEXTPOOL` (13 entradas; 3105 y 3114 venían de `sin_referente`, 3123 era `candidato_mapa`).
- **Candidatos revisados** (59 mapa + 29 columna = 88): 38 pasan a `paralela_guion` (33 mapa + 5 columna; 3 de columna con J<0,90 y 2 con empate) y 3123 de mapa pasa a verificado; quedan 49 con solo candidato (25 mapa + 24 columna: el criterio de mismo count/máscara o de valores se cumple sin estructura acompañante). `#1180` (1.000 filas × 8 B, `version=2`; u16 `+0` con 397 valores no nulos en 1..300) empareja por máscara exacta con `#5166`/`#5193` (idioma) y `#5184`/`#5202` (sin idioma), 397 filas con texto: fila paralela, sin campo que apunte al texto; sigue candidato. De los 185 `sin_referente` iniciales, 9 tienen serie paralela (81 tablas, 861.784 B).

| estado tras el pase 3 (283 bloques con idioma) | bloques | tablas | B raw | % de 40.188.912 B | evidencia |
|---|---:|---:|---:|---:|---|
| verificado | 13 | 117 | 2.012.440 | 5,01 | `BLOQUES_TEXTPOOL` (10 del pase 2 + 3 de `#1706`) |
| paralela_guion (inferencia) | 47 | 423 | 8.233.888 | 20,49 | `GUION_PARALELO_TEXTPOOL`: 45 de sus pares + 2 empates (`3456`←`#1479`, `3519`←`#1432`); sus otros 2 pares (3105, 3123) pasan a verificado |
| candidato_mapa | 25 | 225 | 1.991.592 | 4,96 | sin estructura acompañante |
| candidato_columna | 24 | 216 | 1.866.816 | 4,64 | sin estructura acompañante |
| sin_referente | 174 | 1.566 | 26.084.176 | 64,90 | nada por encima de los umbrales (las 2.464 tablas estructuradas) |

Salen de `sin_referente` 11 bloques (99 tablas, 1.018.248 B = 3,76 % de los 27.102.424 B que tenía el estado): 2 a verificado (`#1706`) y 9 a `paralela_guion`.

**Lo que queda**: 174 bloques (1.566 tablas, 26.084.176 B, 63,94 % de las 2.684 textpool) sin referente en el binario detectado y 49 bloques (441 tablas, 3.858.408 B, 9,46 %) con solo candidato, más los 15 bloques sin idioma (135 tablas, 596.992 B); pero **los 283 bloques con idioma tienen ya nombre de tabla por contenido** (98,51 % de los bytes textpool), 117 tablas (5,01 %) tienen referente demostrado y 423 (20,49 %) tabla paralela de guion por inferencia. Cerrar: el campo/fila del binario que consume cada clase (no hay tabla de catálogo de bloques en el contenedor ni en las fuentes de la comunidad, s17), la prueba de consumidor para la serie de 16 B/fila y para `#1706`, o probar en juego un candidato por familia, o explicar los 16 grupos del catálogo que caen fuera de las `textpool`.

## 5. Qué queda sin identificar en 3.0.0

- **Contenedor**: 12.869 entradas sin spec en `registry` (10.479 no vacías), 596.596.454 B raw = 99,00 % de los bytes raw; 2.390 vacías. **Clasificadas en §6** (19-dic-2026; lector de las tablas de pares añadido el 23-dic-2026): 2.780 entradas / 520.535.400 B (**87,25 %**) tienen lector de contenido en el kit y geometría medida — 70 `GT1G` = 314.713.120 B (`g1t.py`, 1.245 texturas), 2.684 tablas textpool = 40.795.192 B (`textpool.py`), 6 paquetes de shaders g1s = 3.831.492 B (`g1s.py`, 132 shaders), 3 modelos g1m anidados = 9.204 B (`tools/modelos/g1m.py`) y 17 tablas de pares = 161.186.392 B (`tables/pares.py`; estructura leída, semántica **[NP]**) — y 2.454 entradas / 6.013.880 B (1,01 %) son tablas de geometría consistente sin spec (`records64`). **Sin lector quedan 5.245 entradas / 70.047.174 B (11,74 %)**, todas del bucket `otro` de §6.6 (mayor: `hex:06000000`, 479 entradas / 23.436.588 B) [P: probe_esquemas.py/probe_crosstab.py, 2026-12-19; verificar_pares.py, 2026-12-23]. Cerrar: (a) la semántica de las 17 tablas de pares (estructura y lector medidos: `pares.py`, §6.5) y de las familias sin lector de §6.6; (b) declarar en `registry` lo que ya tiene lector (los 70 `GT1G`, los 2.684 textpool y, como geometría sin campos, las 17 de pares); (c) el uso en runtime de las texturas del contenedor (¿capa UI?) no está demostrado: **[NP]** [P: §6, 2026-12-19].
- **Tipos `.fdata`**: 25/25 tienen nombre (`fdata.type_name`) y no hay tipos nuevos respecto a 2.0.1a; la semántica de contenido de los tipos opacos del censo histórico no se ha demostrado aquí (no se ha abierto su payload). Cerrar: un consumidor/parser por tipo o contraste con el código del juego; no es una medición de dump en una pasada.
- **`.g1t`**: 16.332/16.332 entradas `.fdata` legibles y 16.660 texturas; 17.905 contando las 70 del contenedor; 0 ilegibles. Queda fuera de `textures.encodable()` solo `0x65` BC6H (23 texturas `.fdata`, 0,14 %) [P: tex stat/probe_container_g1t.py, 2026-12-19]; `textures_bc6h` existe como módulo opcional llamado por `encode_rgba`, pero no se ha probado un round-trip. Cerrar: probar encode/decode BC6H con el helper disponible. Los formatos crudos cuentan como escribibles por `encodable()` pero quedan fuera de `ENCODABLE_BC` (426 texturas del contenedor y 512 de `.fdata`): cerrar con una prueba de inject por formato si se quiere contrato de reescritura BC.
- **Kit**: las 9 descripciones #4905–#4913 tienen en `registry` stride 32/pool 128.064 en vez de 8/32.064 (y `bases.text_pool_desc=128064`); #46 tiene count 255 en cabecera frente a 256 declarado aunque su tamaño 1.088 B cuadra con 256 filas. Es deuda de medición del kit, no del dump; se cerraría corrigiendo la spec (fuera de esta tarjeta de solo lectura) y añadiendo a `check_header` la validación de geometría/pool que hoy no hace.

## 6. Familias de las no identificadas

**Fecha de la medición:** 19-dic-2026. **Tarjeta:** `t_50aebb94` (perfil `worker`). **Kit:** `contentreform-kit`, HEAD `ae968ef` con cambios sin commitear de otras tarjetas (no se tocaron; ver nota de árbol). **Dump, solo lectura.** **Sin assets:** solo magics, dimensiones, hashes y cifras.

**Conjunto medido:** los 12.869 ids de `informes/t_377ee5d4/no-identificadas-3.0.0.txt` (la foto de §1.2): 10.479 no vacías (596.596.454 B raw, 279.463.404 B packed) y 2.390 vacías [P: probe_familias.py, 2026-12-19]. Nota de árbol: el `registry` del árbol de trabajo (con cambios sin commitear de otra tarjeta) declara ya 30 specs y en él `#23` (12.080 B) y `#537` (4.888 B) dejan de ser «no identificadas» (596.596.454 − 596.579.486 = 16.968 B); este apartado usa la foto de 12.869 para no mezclar conjuntos [P: probe_familias.py, 2026-12-19].

### 6.1 Familias por primeros bytes (magic / prefijo de 4 B)

Criterio: firma = los 8 primeros bytes si los 8 son ASCII imprimible (`GT1G0600`); si no, los 4 primeros bytes en hexadecimal (`hex:01000000`). Salen **1.615 firmas de 8 B distintas** agrupadas en **1.017 familias**; 628 familias tienen **una sola entrada**; el top 5 acumula el **86,81 %** de los bytes de las no identificadas, el top 20 el **91,34 %**, el top 81 el **95,02 %** y 296 familias el **99,01 %** [P: probe_familias.py, 2026-12-19]. Los 10.479 registros con firma, esquema y primeros 64 B en hex están en `informes/t_50aebb94/out/familias-3.0.0.csv`.

| Familia (firma literal) | Entradas | Bytes raw | Bytes packed | % bytes no ident. | flags (1:0) | ids (tramos contiguos) | Sello |
|---|---|---|---|---|---|---|---|
| `GT1G0600` | 69 | 309.176.692 | 86.925.824 | 51,82 % | 69:0 | 6179–6293 (4) | [P: probe_familias.py, 2026-12-19] |
| `hex:01000000` | 678 | 161.325.742 | 161.373.416 | 27,04 % | 582:96 | 1433–12894 (105) | [P: probe_familias.py, 2026-12-19] |
| `hex:06000000` | 560 | 23.445.404 | 3.300.960 | 3,93 % | 535:25 | 542–12585 (90) | [P: probe_familias.py, 2026-12-19] |
| `hex:e8030000` | 375 | 18.434.064 | 7.028.296 | 3,09 % | 237:138 | 534–12854 (17) | [P: probe_familias.py, 2026-12-19] |
| `GT1G4600` | 1 | 5.536.428 | 1.875.840 | 0,93 % | 1:0 | 6212 (1) | [P: probe_familias.py, 2026-12-19] |
| `hex:80800100` | 12 | 4.915.224 | 31.616 | 0,82 % | 12:0 | 12603–12641 (4) | [P: probe_familias.py, 2026-12-19] |
| `hex:00000000` | 1.132 | 3.044.326 | 2.041.192 | 0,51 % | 120:1.012 | 6734–12872 (165) | [P: probe_familias.py, 2026-12-19] |
| `hex:87010000` | 32 | 2.552.464 | 734.592 | 0,43 % | 32:0 | 1479–4067 (7) | [P: probe_familias.py, 2026-12-19] |
| `3SPK1000` | 1 | 2.050.432 | 270.848 | 0,34 % | 1:0 | 6211 (1) | [P: probe_familias.py, 2026-12-19] |
| `hex:5a000000` | 1 | 1.869.324 | 303.616 | 0,31 % | 1:0 | 6207 (1) | [P: probe_familias.py, 2026-12-19] |
| `hex:21000000` | 856 | 1.834.644 | 670.336 | 0,31 % | 856:0 | 1452–11951 (55) | [P: probe_familias.py, 2026-12-19] |
| `hex:91010000` | 125 | 1.803.440 | 466.432 | 0,30 % | 125:0 | 1377–4931 (22) | [P: probe_familias.py, 2026-12-19] |
| `hex:33000000` | 774 | 1.764.146 | 642.304 | 0,30 % | 774:0 | 20–11434 (31) | [P: probe_familias.py, 2026-12-19] |
| `hex:00040000` | 73 | 1.326.936 | 281.088 | 0,22 % | 73:0 | 519–5219 (20) | [P: probe_familias.py, 2026-12-19] |
| `hex:17000000` | 31 | 1.223.498 | 237.580 | 0,21 % | 29:2 | 1522–12452 (14) | [P: probe_familias.py, 2026-12-19] |
| `hex:c9000000` | 212 | 1.105.160 | 405.248 | 0,19 % | 212:0 | 0–4580 (14) | [P: probe_familias.py, 2026-12-19] |
| `hex:b1040000` | 24 | 1.079.656 | 167.936 | 0,18 % | 24:0 | 70–2429 (6) | [P: probe_familias.py, 2026-12-19] |
| `hex:f5010000` | 48 | 916.776 | 313.088 | 0,15 % | 48:0 | 22–5471 (13) | [P: probe_familias.py, 2026-12-19] |
| `hex:1f000000` | 511 | 776.656 | 174.592 | 0,13 % | 511:0 | 12–11494 (21) | [P: probe_familias.py, 2026-12-19] |
| `hex:0d000000` | 63 | 776.166 | 169.940 | 0,13 % | 61:2 | 547–12538 (36) | [P: probe_familias.py, 2026-12-19] |
| `hex:a5060000` | 9 | 763.736 | 225.024 | 0,13 % | 9:0 | 5436–5444 (1) | [P: probe_familias.py, 2026-12-19] |
| `hex:90010000` | 21 | 732.224 | 225.280 | 0,12 % | 21:0 | 1101–4112 (5) | [P: probe_familias.py, 2026-12-19] |
| resto (995 familias) | 4.871 | 50.143.316 | — | 8,40 % | — | — | [P: probe_familias.py, 2026-12-19] |

Familias con magic ASCII que no son ruido: `GT1G0600` (69), `GT1G4600` (1, `#6212`), `3SPK1000` (1, `#6211`), `_DVS1000` (1, `#6213`), `ALGB` (2: `#12666` 30.672 B y `#12668` 4.216 B). Las otras 21 «familias» ASCII (de las 26 con firma ASCII de 8 B) son 4 bytes imprimibles al azar dentro de datos binarios (1–4 entradas, ≤ 330 B cada familia) [P: probe_familias.py, 2026-12-19].

### 6.2 El prefijo de 4 B no es el formato

El mismo prefijo se reparte entre esquemas distintos porque los 4 primeros bytes son un campo de cabecera (count, versión o «clase»), no un magic. Cruce medido familia × esquema (los 10.479, `probe_crosstab.py`; tabla completa en `out/crosstab.json`):

| Familia | n | Bytes | Esquemas medidos (entradas) | Sello |
|---|---|---|---|---|
| `GT1G0600` | 69 | 309.176.692 | g1t 69 | [P: probe_crosstab.py, 2026-12-19] |
| `GT1G4600` | 1 | 5.536.428 | g1t 1 | [P: probe_crosstab.py, 2026-12-19] |
| `hex:01000000` | 678 | 161.325.742 | pares_01000000 17 (161.186.392 B) · records64 576 (41,5 KB) · otro 85 (94,6 KB; dentro, los 3 g1m `#6204`–`#6206`) | [P: probe_crosstab.py/probe_g1m_kit.py, 2026-12-19] |
| `hex:06000000` | 560 | 23.445.404 | otro 479 (23.436.588 B) · records64 63 (5,7 KB) · textpool 18 (3,0 KB) | [P: probe_crosstab.py, 2026-12-19] |
| `hex:e8030000` | 375 | 18.434.064 | textpool 225 (14.917,1 KB) · otro 138 (2.891,8 KB) · records64 12 (193,1 KB) | [P: probe_crosstab.py, 2026-12-19] |
| `hex:80800100` | 12 | 4.915.224 | otro 12 | [P: probe_crosstab.py, 2026-12-19] |
| `hex:00000000` | 1.132 | 3.044.326 | otro 1.132 | [P: probe_crosstab.py, 2026-12-19] |
| `hex:87010000` | 32 | 2.552.464 | textpool 27 (2.461,8 KB) · records64 5 (30,9 KB) | [P: probe_crosstab.py, 2026-12-19] |
| `hex:21000000` | 856 | 1.834.644 | otro 841 (1.758,7 KB) · textpool 9 · records64 6 | [P: probe_crosstab.py, 2026-12-19] |
| `hex:91010000` | 125 | 1.803.440 | records64 53 (333,8 KB) · textpool 45 (1.330,3 KB) · otro 27 (97,0 KB) | [P: probe_crosstab.py, 2026-12-19] |
| `hex:33000000` | 774 | 1.764.146 | otro 457 (1.372,1 KB) · textpool 297 (332,9 KB) · records64 20 (17,8 KB) | [P: probe_crosstab.py, 2026-12-19] |
| `hex:c9000000` | 212 | 1.105.160 | textpool 189 (884,7 KB) · records64 13 (174,4 KB) · otro 10 (20,2 KB) | [P: probe_crosstab.py, 2026-12-19] |

### 6.3 Esquema real de las 10.479 y lector en el kit

Los cinco esquemas con los que se explican las 10.479 no vacías (criterio todo-o-nada por payload, `probe_esquemas.py`):

| Esquema | Definición medida | Entradas | Bytes | % bytes | Lector en el kit | Comprobación | Sello |
|---|---|---|---|---|---|---|---|
| **g1t** | payload = fichero `.g1t` entero (`GT1G` + versión) | 70 | 314.713.120 | 52,75 % | `pokopia/g1t.py::parse` (+`rebuild`) | 70/70 parsean; `rebuild()` idéntico 70/70 | [P: probe_esquemas.py/probe_gt1g.py, 2026-12-19] |
| **pares_01000000** | `u32 1`, `u32 N`, N pares `(u32 a, u32 b)`; `size = 8 + 8·N` | 17 | 161.186.392 | 27,02 % | `pokopia/tables/pares.py::parse`/`es_tabla` (+`rebuild`); semántica **[NP]** | 17/17 cuadran `8+8·N`; `parse` 17/17, `validar()`=0 y `rebuild()` idéntico 17/17; barrido del contenedor: solo estas 17 caen en el esquema | [P: probe_esquemas.py, 2026-12-19; verificar_pares.py, 2026-12-23] |
| **textpool** | §4: `count@+0`, `version 2@+4`, 64 B de cabecera, filas de 8 B, pool contiguo | 2.684 | 40.795.192 | 6,84 % | `pokopia/tables/textpool.py::es_tabla` (+`validar`) | 2.684 + las 9 descripciones `#4905`–`#4913` declaradas = las 2.693 del §4.5 | [P: probe_esquemas.py; §4.5, 2026-12-19] |
| **records64** | cabecera de 64 B (bytes 8..64 a cero), `count@+0`, `version@+4` ∈ {0,2,3}, tamaño exacto `64 + count·stride` (o `+4` de cola) | 2.454 | 6.013.880 | 1,01 % | genérico: `registry.read_row` con un `TableSpec(kind='records')`; **sin spec por id** | geometría exacta por tamaño; versión 0 en 2.264, 2 en 126, 3 en 64 | [P: probe_esquemas.py, 2026-12-19] |
| **otro** | sin esquema reconocido | 5.254 | 73.887.870 | 12,38 % | parcial: 6 paquetes g1s (`g1s.py::parse_package`, 3.831.492 B) y 3 modelos g1m (`tools/modelos/g1m.py::clasificar`, 9.204 B); **resto 5.245 entradas / 70.047.174 B sin lector** | g1s 6/6 y `pack_package` idéntico 6/6; g1m 3/3 con 0 problemas | [P: probe_esquemas.py/probe_g1s_pkg.py/probe_g1m_kit.py, 2026-12-19] |

Totales derivados: con lector de contenido y geometría medida **2.780 entradas / 520.535.400 B (87,25 %)** (g1t 70 + textpool 2.684 + g1s 6 + g1m 3 + pares 17); geometría genérica sin spec (records64) 2.454 / 6.013.880 B (1,01 %); **sin lector 5.245 entradas / 70.047.174 B (11,74 %)**, todas del bucket `otro` de §6.6 [P: probe_esquemas.py/probe_crosstab.py, 2026-12-19; verificar_pares.py, 2026-12-23]. Negativas acotadas sobre las 10.479: 0 entradas con magics de audio (`KTSR`, `ASRS`, `KA1A`, `TSRS`), 0 con `GT1S`, `BNTX`, `FTEX`, `MSBT`, `Yaz0`, 0 con `GT1M`; `_M1G` en 3 (`#6204`–`#6206`, modelos anidados) y `_S2G7` en 6 (paquetes g1s) [P: probe_negativas.py, 2026-12-19].

**Estado del techo de edición (medido 23-dic-2026):** las 2.684 `textpool` y las 2.450 `records64` de la tabla de arriba están ya declaradas en `registry` como `TableSpec` sin campos (`confidence="inference"`, geometría en `pokopia/tables/censo300.py`), con lo que el registro de 3.0.0 pasa de 32 a 5.166 specs y `check_header` casa en 5.165 (52.830.928 B; falla solo `#46`). Re-ejecutados `audit.py` y `mecanismos.py` de `informes/t_3b6193d7/` contra el registro nuevo (copias en `informes/t_75439fa6/`), el techo con lector+escritor verificados sube de 53,25 % a **60,99 %** (367.544.048 B de 602.619.398 B) [P: `informes/t_75439fa6/out/mecanismos-out.txt`, `verificar_specs.txt`, 2026-12-23]. Con los escritores de g1s (`pokopia/g1s.py`: 6/6 paquetes, 132 shaders, 3.831.492 B) y g1m (`tools/modelos/g1m.py`: 3/3 entradas, 9.204 B) verificados por round-trip byte a byte y validación previa, y re-medidos con las copias de `informes/t_4f9ec572/`, el techo queda en **61,63 %** (371.384.744 B) y **sin escritura 38,37 %** (231.234.654 B: pares 161.186.392 + resto 70.047.174 + `#46` 1.088, que antes quedaba fuera de la suma) [P: `informes/t_4f9ec572/out/mecanismos-out.txt`, `out/audit-out.txt`, 2026-12-23]. **Re-medición v2 con taxonomía forma vs campo (`t_92a62ef6`, 23-dic-2026):** re-clasificadas las 12.897 entradas (10.507 no vacías, 602.619.398 B raw) con los 21 lectores con round-trip byte a byte (g1t, g1s, g1m, pares, poolrel, paquete, rejilla25, registro8, indice6, tabla33, registro14, ficha9, dvs1000, tabla_offsets, registro296, pool9ptr, pool8ptr, matriz264, matrizf32, ficha56, tabla_ids) y las 2.693 `textpool` + 9 `text` del registry: **escritura de forma (a+b) 8.032 entradas / 593.645.698 B = 98,51 %** (a: 8.031 / 593.309.634 B = 98,46 %, round-trip verificado sin campo con nombre; b: 1 / 336.064 B = 0,06 %, `#1097` con `nameIndex` verified); **edición de campo con conocimiento (b) = 0,06 %**. Quedan fuera de forma: records64 2.454 / 6.013.880 B (1,00 %), sin lector 12 / 2.103.436 B (0,35 %) y solo lectura 9 / 856.384 B (0,14 %: 8 tablas `records` sin serializador + `#46`); la suma de los cinco cajones cierra 602.619.398 B [P: `informes/t_92a62ef6/out/techo-out.txt`, `techo.json`, 2026-12-23].

### 6.4 `GT1G0600` (y `GT1G4600`): qué es

- **Qué es:** cada entrada es **un fichero `.g1t` completo** (cabecera `GT1G` + versión ASCII) que empaqueta **N texturas independientes** en un mismo fichero; **no** es un contenedor KTGL anidado ni una única textura ni un atlas con rectángulos. `g1t.parse` lo lee entero (70/70) y `rebuild()` devuelve los bytes originales (70/70) [P: probe_gt1g.py, 2026-12-19].
- **Cabecera (24 B + tabla):** `4s` magic `GT1G` | `4s` versión (`0600` en 69 entradas; `4600` en `#6212`) | `u32` `total_size` (== `len(blob)` en 70/70) | `u32` `header_size` (== 28 + 4·n_tex en las 70: 32 con 1 textura, 104 con 19, 328 con 75, 488 con 115) | `u32` n_tex | `u32` plataforma `0x18` (70/70) | `u32` `extra_size` (0 en 69; 48 en `#6212`) | tabla de n offsets relativos | n registros de textura (cabecera de 8 B + sección extra + cadena de mips alineada a 512 B) [P: probe_gt1g.py, 2026-12-19].
- **Recuento:** 70 entradas (69 `GT1G0600` + 1 `GT1G4600`), 314.713.120 B raw, 88.801.664 B packed (todas flag 1, comprimidas), **1.245 texturas**; de 1 a 115 texturas por fichero (1 textura: 32 ficheros; 115: 4; 75: 4; 29: 4; 19: 4; 9: 5); 0 truncadas; todas de 1 frame [P: probe_gt1g.py, 2026-12-19].
- **Formatos de las 1.245 texturas:** `0x60` dxt1 477 · `0x0b` r32f 283 · `0x66` bc7 180 · `0x10` dxt1 129 · `0x0d` rgba32f 123 · `0x0a` bgra8 20 · `0x12` dxt5 15 · `0x63` bc4 13 · `0x5f` bc7 5. Todas decodificables y `textures.encodable()` = sí; fuera de `ENCODABLE_BC` las crudas (0x0b 283 + 0x0d 123 + 0x0a 20 = 426) [P: probe_gt1g.py; §3.1, 2026-12-19].
- **Dimensiones:** 1024×512 **670**, 1×1 **426**, 512×256 100, 256×256 13, 4×4 9, 128×128 7, 512×512 5, 1280×720 5, 1024×1024 3, 32×32 2, 256×128 2, 16×16 1, 64×64 1, 256×512 1 (14 distintas). Mips: 4 → 675, 1 → 455, 3 → 100, 7 → 7, 6 → 7, 8 → 1 [P: probe_gt1g.py, 2026-12-19].
- **Relleno y duplicados:** cada textura 1×1 ocupa 512 B alineados dentro del fichero (en `#6182`, `0x0d`: mip0 de 16 B + 496 B de relleno; en `#6179`, `0x0a`: 4 + 508). Dentro del contenedor hay **2 grupos de ficheros idénticos byte a byte, 25 entradas en total** (23 + 2), todas ficheros de 568 B con una única textura 1×1 `0x0b` (de los 27 `GT1G` de 568 B, los otros 2 son únicos): 70 entradas → 47 sha256 únicos [P: verify_grupos.py, 2026-12-19].
- **Ejemplos (id, cifras):** `#6182` 48.768.688 B, 115 texturas (70 de 1024×512 + 45 de 1×1), `header_size` 488, md5 `2175a853623e5845c61276d601c9ebb9`; `#6179` 34.480.304 B, 115 (97 + 18), md5 `370295ea854198bfd6a9cf8914379f4c`; `#6190` 32.047.696 B, 75 (46 + 29), `header_size` 328, md5 `90e373154aa6566da77157612c41813c`; `#6212` (`GT1G4600`) 5.536.428 B, `header_size` 116 (28 + 4·22), `extra_size` 48, 22 texturas: 5 de 1280×720 bc7 `0x5f` (1 mip), 5 de 128×128 (3 dxt5 `0x12`, 2 dxt1 `0x10`), 4 de 256×256 dxt1, 3 de 512×512 dxt1, 2 de 256×128 dxt1, 1 de 64×64 dxt5, 1 de 32×32 dxt1 y 1 de 256×512 dxt5, md5 `5ac9c8c261acbfc66e6a5575dc8759ef` [P: probe_gt1g.py/verify_ejemplos.py, 2026-12-19].
- **Dónde están:** los 70 `GT1G` ocupan los ids **6179–6293** en 4 tramos contiguos (6179–6203, 6216–6219, 6222–6260 y 6293). Ese bloque 6179–6293 es el bloque de assets del contenedor: además de los 70 g1t (con `#6212` `GT1G4600` dentro) viven ahí los 3 g1m (`#6204`–`#6206`), 4 paquetes g1s (`#6207`, `#6209`, `#6291`, `#6292`; 129 shaders), `#6208` (104.124 B) y `#6210` (65.028 B), `#6211` (`3SPK1000`), `#6213` (`_DVS1000`), `#6214`/`#6215` (arrays de float) y **32 vacías** (`#6220`–`#6221` y `#6261`–`#6290`); justo detrás, `#6294` y `#6295` son otros 2 paquetes g1s (2 y 1 shaders). Total g1s: 6 paquetes, 132 shaders [P: probe_familias.py/probe_negativas.py/probe_g1s_pkg.py, 2026-12-19].

### 6.5 `hex:01000000`: las 17 tablas de pares; `#12892` y `#12889`

La familia `hex:01000000` (678 entradas / 161.325.742 B) son cuatro cosas distintas: **17 tablas de pares** (161.186.392 B = 99,91 % de los bytes de la familia), 576 `records64` (41,5 KB), 85 `otro` (94,6 KB) y, dentro de esos 85, los 3 g1m anidados `#6204`–`#6206` [P: probe_crosstab.py/probe_g1m_kit.py, 2026-12-19].

- **Estructura de las 17:** `u32 = 1` en +0 (constante en las 17), `u32 = N` en +4, y a partir de +8 **N pares `(u32 a, u32 b)` de 8 B**; `size = 8 + 8·N` exacto en 17/17; `a` **estrictamente creciente** en las 17; todas con `flag 0` (sin comprimir) [P: probe_esquemas.py/verify_pares.py, 2026-12-19].
- **Dónde están:** las 17 ocupan exactamente los ids **12878–12894**, el último bloque con datos del contenedor (`#12895` y `#12896` están vacías): 11 grandes (> 100 KB) y 6 pequeñas (6.392–28.384 B, `#12880`, `#12881`, `#12887`, `#12890`, `#12893`, `#12894`) [P: verify_pares.py/verify_grupos.py, 2026-12-19].

| id | Bytes | N | `a` máx | `b` distintos | Forma | Sello |
|---|---|---|---|---|---|---|
| `#12878` | 14.484.512 | 1.810.563 | 4.125.659 | 409 | A | [P: verify_grupos.py, 2026-12-19] |
| `#12879` | 14.502.648 | 1.812.830 | 4.903.300 | 774 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12880` | 15.000 | 1.874 | 48.133.634 | 14 | D | [P: verify_grupos.py, 2026-12-19] |
| `#12881` | 6.392 | 798 | 1.171 | 33 | C | [P: verify_grupos.py, 2026-12-19] |
| `#12882` | 14.502.648 | 1.812.830 | 4.903.304 | 774 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12883` | 14.726.648 | 1.840.830 | 4.972.296 | 774 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12884` | 14.740.984 | 1.842.622 | 4.975.624 | 774 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12885` | 14.492.976 | 1.811.621 | 4.127.891 | 418 | A | [P: verify_grupos.py, 2026-12-19] |
| `#12886` | 14.800.736 | 1.850.091 | 4.989.836 | 787 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12887` | 12.536 | 1.566 | 1.939 | 33 | C | [P: verify_grupos.py, 2026-12-19] |
| `#12888` | 14.513.040 | 1.814.129 | 4.656.364 | 424 | A | [P: verify_grupos.py, 2026-12-19] |
| `#12889` | 14.931.584 | 1.866.447 | 5.797.663 | 800 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12890` | 12.552 | 1.568 | 1.944 | 35 | C | [P: verify_grupos.py, 2026-12-19] |
| `#12891` | 14.268.664 | 1.783.582 | 4.700.836 | 431 | A | [P: verify_grupos.py, 2026-12-19] |
| `#12892` | 15.134.496 | 1.891.811 | 5.842.934 | 822 | B | [P: verify_grupos.py, 2026-12-19] |
| `#12893` | 28.384 | 3.547 | 48.204.661 | 27 | D | [P: verify_grupos.py, 2026-12-19] |
| `#12894` | 12.592 | 1.573 | 1.949 | 40 | C | [P: verify_grupos.py, 2026-12-19] |

- **Cuatro formas** según cómo empieza la secuencia de pares: **A** `(0, 0x66761574)`, `(1, 0x9e9c850f)`, `(17, 0x89068f5c)`, `(19, 0x9cf37b34)` → `#12878`, `#12885`, `#12888`, `#12891` (409–431 `b` distintos; los más frecuentes `0xa6df200c` y `0x3ee9591a`, 327.680 veces cada uno); **B** `(0, 0xcd331589)`, `(8, 0x18c49a26)`, `(16, 0x7111a1a9)`, `(20, 0x36439308)` → `#12879`, `#12882`, `#12883`, `#12884`, `#12886`, `#12889`, `#12892` (774–822; `0x38ecebbe` y `0xc5faee4f`, 65.536 veces cada uno); **C** `(0, 0xffa6c8f4)`, `(33, 0xf7adf8ed)`, `(49, 0x76138099)`, `(51, 0x61c6bfb6)` → `#12881`, `#12887`, `#12890`, `#12894` (33–40; 256 o 512 veces); **D** `(0, 0x17d90577)`, `(4, 0x17d90577)`, `(8, 0x17d90577)` → `#12880` y `#12893` (14 y 27; 187 veces) [P: verify_pares.py/verify_grupos.py, 2026-12-19].
- **`#12892`** (forma B, 15.134.496 B): `N = 1.891.811`; `a` de 0 a 5.842.934 con saltos 1 (917.830), 2 (767.138), 4 (171.263), 14 (16.384), 16 (3.285), 100 (3.072), 12 (2.615), 10 (2.103); 822 `b` distintos. **`#12889`** (forma B, 14.931.584 B): `N = 1.866.447`; `a` de 0 a 5.797.663 con saltos 1 (902.949), 2 (757.490), 4 (170.430), 14 (16.384), 16 (3.285), 100 (3.072), 12 (2.615), 10 (2.103); 800 `b` distintos [P: verify_pares.py, 2026-12-19].
- **Lector en el kit (23-dic-2026):** `pokopia/tables/pares.py` (`parse`, `es_tabla`, `validar`, `rebuild`, `build`, `buscar_tablas`), con test en `tests/test_pares.py`. Barrido de **todo** el contenedor 3.0.0 con `es_tabla` (cabecera 1 + `8 + 8·N` exacto + `a` estrictamente creciente): solo caen **17** entradas (`#12878`–`#12894`), `parse` 17/17, `validar()` = 0 problemas y `rebuild()` idéntico byte a byte en 17/17 (sha256 por tabla en `informes/t_20810de1/verificar_pares.txt`) [P: verificar_pares.py, 2026-12-23]. Ninguna otra entrada del contenedor cumple el esquema.
- **2.0.1a (mismo barrido):** **13** tablas (`#12283`–`#12295`), `validar()` = 0 y `rebuild()` idéntico 13/13; las 13 tienen el **payload idéntico byte a byte** (sha256) a las trece `#12878`–`#12890` de 3.0.0. 3.0.0 añade 4 tablas nuevas, una por forma: `#12891` (A), `#12892` (B), `#12893` (D), `#12894` (C) [P: verificar_pares.py, 2026-12-23].
- **Semántica de `b`: [NP].** Descartado por intersección 0: `kt_hash` de los 2.043 nombres del catálogo; los 79.710 `name_hash` y 25 `type_ktid` de los `.fdata` de 2.0.1a; los 190 `type_hash`, 21 hashes de par, 294.939 `id` y 198.966 valores del mayor `kidsobjdb` [P: verificar_descartes.py, 2026-12-23]; `kt_hash`/crc32/fnv1a/djb2/sdbm de las 713.009 cadenas candidatas de textpool (kt_hash: 2 aciertos, en dos cadenas largas de diálogo, sin corroboración) y `kt_hash`/crc32 de las 165.766 cadenas únicas de los `exefs` [P: sonda4b.py/sonda9.py, 2026-12-23]; u32 alineados de las tablas `#40/#41/#42/#44/#983/#4650/#4646/#4645/#4653/#4636` (0) [P: sonda14.py, 2026-12-23]. Los 1.408 `b` distintos tienen aspecto de hash (uniforme mod 2..255 y en nibbles) pero ninguna función probada sobre las cadenas del dump los reproduce.
- **Semántica de `a`: [NP].** No es un offset de fichero identificado. `a` es creciente con deltas 1 o 2 dominantes (`#12878`: 2→1.266.449, 1→499.524, 4→34.883, …), con islas exactamente periódicas (p. ej. `#12878` idx 0..22029 = 1.049 repeticiones de un motivo de 21 pares con salto 373; 43 islas P=21 cubren el 6,0 %) y bloques alineados de 160 posiciones con ocupación exacta de 80 (8.222 bloques) o 100 (7.455). Nada medido lo liga a una tabla conocida del kit.
- **Lo que NO son (medido):** los **1.408** valores `b` distintos de las 17 tablas no coinciden con ninguno de los 85.189 `name_hash` ni de los 25 `type_ktid` de los 31 `.fdata` (0 y 0) [P: verify_pares2.py, 2026-12-19]. Tampoco son textpool (`es_tabla` falla por `version≠2`) ni records64 (sin cabecera de 64 B). Semántica de `a` y `b`: **[NP]**; queda por probar un consumidor en el binario que lea estas 17 entradas o una traza de ejecución.
- **Descartes de la segunda pasada (23-dic-2026, `informes/t_c2b8865b/`):** `b` no es constante en el binario nativo (`pkp.exe`: 53 posiciones, todas dentro de codificación x86-64 — `41 c1 ef 1f` = `shr r15d,31` para `0x85451fef`, `0f 85 …` = `jne` para `0x9e9c850f`; `exefs/main`: `0x3f4f9`×167 y `0x885401c0`×1) [P: sonda_s.txt]; `b` no es la columna de flags de las 2.693 textpool de 3.0.0 (87 valores en 0..2.964, intersección 0) [P: sonda_v.txt]; `b` ≠ `crc32`/`fnv1a`/`fmix32` de `a` ni `b = K·a+C` (0/N en #12881, #12880 y #12878) [P: sonda_v.txt]; `kt_hash` verificado contra los 8.308 pares nombre→hash de `kidstypeinfodb.yml` (LocalName 1.758/2.000, FullName 241/242) [P: sonda_v.txt]; ninguna entrada del contenedor referencia los ids 12878..12894 (los 173 cruces con u32 son valores sueltos; `#568` es una lista descendente de enteros) [P: sonda_v.txt]; el conjunto de `a` es periódico a escala 8 (#12878, autocorrelación 0,946 en p=8) y 52 (#12880, 0,985), con el patrón de `b` de #12880 a periodo 234 [P: sonda_x.txt/sonda_u.txt]. Sigue **[NP]**: el consumidor en el binario (traza `[diag] trace_sites`/`[hle] trace`) es lo que falta.

### 6.6 Las familias grandes del bucket «otro» (sin lector)

5.254 entradas / 73.887.870 B, de los que 6 entradas / 3.831.492 B son paquetes g1s y 3 entradas / 9.204 B modelos g1m (con lector, §6.3); quedan **5.245 entradas / 70.047.174 B** repartidas en 916 familias (809 de ellas solo con entradas de este bucket) [P: probe_esquemas.py/probe_crosstab.py, 2026-12-19]. Lo medido de las mayores:

> **Estado actualizado (23-dic-2026):** las tarjetas de lectores `t_f243f319` (1.721 entradas / 34.352.868 B nuevos), `t_540631d4` (2.483 / 31.837.822 B) y `t_ae341b70` (1.007 / 981.052 B) leen **5.211 entradas / 67.171.742 B** de esas 5.245 / 70.047.174 B; **sin lector quedan 34 entradas / 2.875.432 B**, en 18 familias. Tabla por lector, selectividad y suma en **§6.8** y **§6.9**. La tabla de abajo es la foto del 19-dic-2026 (antes de esos lectores).


| Familia | n | Bytes | Estructura medida (solo lo comprobado) | Sello |
|---|---|---|---|---|
| `hex:06000000` | 479 | 23.436.588 | cabecera `u32 6`, `u32 52` en 436 de las 560 entradas de la familia (firma `0600000034000000`), luego un array de u32; la mayor `#6297` 4.315.804 B con primer valor 288.040 y `(size−288.040) % 52 == 0`; las 10 mayores suman 6.777.712 B y las otras 469 entradas reparten 16.658.876 B | [P: probe_otro.py/probe_familias.py, 2026-12-19] |
| `hex:80800100` | 12 | 4.915.224 | 12 ficheros de exactamente 409.602 B con la misma cabecera `80800100 00040400 00000000 00000000` y **12 md5 distintos** (media 87,2 % de ceros; `#12603` 86,3 %); ids `#12603`–`#12607`, `#12614`, `#12619`, `#12637`–`#12641` | [P: probe_otro.py, 2026-12-19] |
| `hex:00000000` | 1.132 | 3.044.326 | 564 entradas de **4 bytes a cero**; 437 de 4.200 B (`#6734`–…, 183 bytes no nulos, como u16 50 valores distintos, máx. 65.534); el resto: 131 entradas de 16 a 125.450 B (18 de 888 B, 16 de 18 B, 11 de 728 B, 10 de 1.848 B, …) | [P: probe_otro.py, 2026-12-19] |
| `hex:e8030000` (no-textpool) | 138 | 2.961.224 | cabecera `u32 1000`, `u32 8004` y pares de u32 con el segundo creciente; ids **12670–12854**; 0 tramos ASCII ≥ 6 | [P: probe_otro.py, 2026-12-19] |
| `3SPK1000` | 1 | 2.050.432 | `#6211`: magic `3SPK` + versión `1000` + `u32` = tamaño (2.050.432, coincide) + (20, 10, 0, 1, 116, 24, 0, 0); 61,8 % ceros; 0 magics anidados de la lista probada en `probe_anidados.py` (solo `3SPK`/`SPK` en +0) | [P: probe_otro.py/probe_anidados.py, 2026-12-19] |
| `hex:21000000` | 841 | 1.800.940 | 839 entradas de 2.032 B con firma `210000000c000102` (campos pequeños 1, 15, 24…; 256 valores u32 distintos) | [P: probe_otro.py, 2026-12-19] |
| `_DVS1000` | 1 | 181.636 | `#6213`: magic `_DVS1000`, 0,2 % ceros (datos densos) | [P: probe_anidados.py, 2026-12-19] |
| `hex:0000803e` / `hex:ae47e13d` | 1 + 1 | 527.360 + 188.416 | `#6214` y `#6215`: arrays de float32 (primeros valores 0,25 / 0,11) | [P: probe_anidados.py, 2026-12-19] |

### 6.7 Relación con los `.fdata` (medido) y límites

Cruce por sha256 entre las 70 entradas `GT1G` del contenedor y los 31 `.fdata` del dump (`probe_cruce_fdata.py`, 2026-12-19):

| Medida | Resultado | Sello |
|---|---|---|
| `.fdata`: g1t entradas / sha256 únicos / hashes de mip0 únicos | 16.332 / 16.206 / 15.718 | [P: probe_cruce_fdata.py, 2026-12-19] |
| Ficheros `.g1t` del contenedor que coinciden byte a byte con alguno de `.fdata` | **0 de 70** (47 sha256 únicos) | [P: probe_cruce_fdata.py, 2026-12-19] |
| Texturas del contenedor con mip0 idéntico a una de `.fdata` | 396 de 1.245, **todas 1×1** (`0x0b` 283, `0x0d` 113); **0 de las 819 no-1×1** | [P: probe_cruce_fdata.py, 2026-12-19] |
| Huellas (versión, n_tex, multiconjunto formato/dim/mips) compartidas con `.fdata`, con más de una textura (`n_tex ≥ 2`) | **0 de 35** (38 entradas) | [P: probe_cruce_fdata.py, 2026-12-19] |
| Huellas compartidas con una sola textura (`n_tex = 1`) | 2 de 5: `0x0b` 1×1 → 25 entradas del contenedor y 10 de `.fdata`; `0x0d` 1×1 → 2 y 251. Son justo las 27 entradas de 568 B del contenedor (rellenos 1×1); ninguna otra | [P: probe_cruce_fdata.py, 2026-12-19] |

Conclusión medida: las 70 entradas `GT1G` del contenedor son una **capa de texturas aparte**, no copias de los g1t de los `.fdata` (no comparten ningún fichero ni ninguna textura de contenido; solo coinciden los rellenos 1×1). **No se ha demostrado** con qué los referencia el juego ni que sean «capa UI»: **[NP]** (haría falta ejecución o un consumidor en el binario; no se ha hecho aquí). Lo mismo para la semántica de las 17 tablas de pares y de las familias de §6.6: **[NP]**.

### 6.8 Resto sin lector tras los lectores del bucket «otro» (23-dic-2026)

Censo encadenado sobre las **596.596.454 B** no identificadas de §6.3 (10.479 entradas no vacías; records64 va aparte porque no tiene spec por id):

| Escalón | Entradas | Bytes | % de 596.596.454 B | Sello |
|---|---|---|---|---|
| con lector tras `t_f243f319` | 4.501 | 554.888.268 | 93,01 % | [P: informes/t_f243f319/INFORME.md, 2026-12-23] |
| **lectores nuevos de `t_540631d4`** | 2.483 | 31.837.822 | 5,34 % | [P: informes/t_540631d4/out/censo-final.json, 2026-12-23] |
| **con lector acumulado** | **6.984** | **586.726.090** | **98,35 %** | |
| **sin lector** | **1.041** | **3.856.484** | **0,65 %** | |
| records64 (geometría sin spec) | 2.454 | 6.013.880 | 1,01 % | |

Suma: 586.726.090 + 3.856.484 + 6.013.880 = **596.596.454** (cuadra). En la transcripción del audit (10.475 / 596.419.214, que resta los 4 ids con spec de §6.3): 6.984 + 1.041 + 2.450 = 10.475.

Lectores nuevos (stdlib, `parse` + `es_*` + `reconstruir`, round-trip idéntico al payload original en 2.483/2.483):

| Lector (`pokopia/tables/`) | Qué es (geometría medida) | Entradas | Bytes | Test |
|---|---|---|---|---|
| `indice6.py` | `u32` cabecera `(ver<<16)\|c1`; `c1` filas de 10 B `(u8,u8,u16,u32,u16)`; índice de `k` `u32` estrictamente crecientes que acaba en `M`; `M` filas de 6 B `(u16,u16,u16)`; `n = 4 + 10·c1 + 4·k + 6·M`; c1 0..2.611, k 2..10.001, M 1..75.212; 367 familias (292 de la clase `0x0001xxxx`) | 800 | 28.410.202 | `tests/test_indice6.py` |
| `tabla33.py` | 64 B (`u32 51` + 60 ceros) + 510 `u32` (1.072..2.080; `arr[0] = 2.040` en 437/437, `arr[-1]` = tamaño del pool en 329/437) + pool de cadenas UTF-8 tras NUL hasta el byte final exacto (510..517 cadenas por fichero; 223.865 en total, 38 distintas) | 437 | 1.392.024 | `tests/test_tabla33.py` |
| `registro14.py` | 4.200 B = 300 filas de 7 `i16` con signo; 96,3 % ceros; col0 0..569, cols 1-6 −259..460; criterio `max\|i16\| ≤ 600` | 437 | 1.835.400 | `tests/test_registro14.py` |
| `ficha9.py` | cabecera 9 B (`c = u16@+7`, bytes +4/+6/+8 a cero) + `c` filas de 8 B `(4 u8, u32)` con la `u32` creciente en 0..99; `n = 9 + 8·c`; c 0..45 (457 ficheros con c = 0) | 808 | 18.560 | `tests/test_ficha9.py` |
| `dvs1000.py` | `_DVS1000` + `u32 n` + `u32 0` + `n` registros de 20 B `(4 f32, u32)`; `#6213`, n = 9.081; f0..f2 ∈ [−1, 1], f3 ∈ [3,1; 10,8] | 1 | 181.636 | `tests/test_dvs1000.py` |

Semántica de todos los campos: **[NP]** (sin consumidor en el binario ni traza de ejecución). Selectividad (barrido de las 10.479 no vacías sin spec con los cinco lectores): `tabla33` 437, `registro14` 437, `ficha9` 808, `dvs1000` 1 — todas dentro del resto; `indice6` 855 = las 800 del resto + **55 `records64` de 88 B** (c1 = 6, k = 3, M = 2), ya contadas en la columna records64, sin doble cuenta [P: `informes/t_540631d4/out/probe_final-out.txt`, 2026-12-23]. El criterio candidato para los arrays de float32 («filas de 4 f32 con ≥ 50 % repetidas») da 623 entradas, 619 de ellas records64: descartado, sin lector.

Lo que sigue sin lector: **1.041 entradas / 3.856.484 B en 46 familias** (superado por §6.9: tras `t_ae341b70` quedan 34 / 2.875.432 B) (detalle en `informes/t_540631d4/out/residuo-familias.csv`): `3SPK1000` 1 / 2.050.432 B (`#6211`, magic + `u32` tamaño + `u32` (20, 10, 0, 1, 116, 24, 0, …), 61,8 % ceros, 3.716 cadenas ASCII ≥ 6 con nombres de constantes de cbuffer → paquete tipo efecto/shader del bloque de assets 6179–6293), `#6214` 1 / 527.360 B y `#6215` 1 / 188.416 B (arrays de f32 sin cabecera; filas de 4 dominantes), `hex:e9030000` 2 / 362.088 B, `hex:b1040000` 1 / 144.240 B, `hex:01010000` 2 / 135.824 B, `hex:34010000` 1 / 46.336 B, `ascii4:ALGB` 2 / 34.888 B (`ALGB` + `u32 44` + 51×10 `u32`), `hex:bb000000` 1 / 23.176 B, `hex:05000000` 37 / 22.440 B, `hex:0d000000` 4 / 22.420 B, `hex:00000000` 577 / 21.760 B (564 son el literal `00 00 00 00` de 4 B) y 35 familias más de ≤ 20.380 B (415 / 299.524 B) [P: `informes/t_540631d4/probe_final.py`, 2026-12-23].

### 6.9 Cierre del censo de lectura 3.0.0 (23-dic-2026, `t_ae341b70`)

Censo encadenado sobre las **596.596.454 B** no identificadas de §6.3 (10.479 entradas no vacías; records64 va aparte porque no tiene spec por id):

| Escalón | Entradas | Bytes | % de 596.596.454 B | Sello |
|---|---|---|---|---|
| con lector tras `t_540631d4` | 6.984 | 586.726.090 | 98,35 % | [P: §6.8, 2026-12-23] |
| **lectores nuevos de `t_ae341b70`** | 1.007 | 981.052 | 0,16 % | [P: `informes/t_ae341b70/out/censo-final.json`, 2026-12-23] |
| **con lector acumulado** | **7.991** | **587.707.142** | **98,51 %** | |
| **sin lector** | **34** | **2.875.432** | **0,48 %** | |
| records64 (geometría sin spec) | 2.454 | 6.013.880 | 1,01 % | |

Suma: 587.707.142 + 2.875.432 + 6.013.880 = **596.596.454** (cuadra; 7.991 + 34 + 2.454 = 10.479) [P: `out/censo-final.json`, `cuadra: true`].

Lectores nuevos (stdlib, `parse` + `es_*` + `reconstruir`, round-trip idéntico al payload original en 1.007/1.007) [P: `informes/t_ae341b70/out/lecturas-ae.csv`]:

| Lector (`pokopia/tables/`) | Qué es (geometría medida) | Entradas | Bytes | Test |
|---|---|---|---|---|
| `tabla_offsets.py` | `u32 n` + `n` offsets (`offsets[0] = 4+4n`, no decrecientes, múltiplos de 4) + `n` registros contiguos de 4 B × k (60..1.392 B; 90 longitudes; 2.698 registros); `n = 0` es el literal de 4 B `00 00 00 00` (564 entradas) | 1.002 | 338.900 | `tests/test_tabla_offsets.py` |
| `registro296.py` | 64 B de cabecera (`count@+0`, `version@+4` ∈ 0..3, ceros +8..+64) + `count` filas de 296 B = 74 `u32`; `n = 64 + count·296`; `#1147` count 1001, version 3; 60,9 % ceros, 2.824 valores distintos (167 celdas no finitas leídas como f32 → no se afirma que sean flotantes) | 1 | 296.360 | `tests/test_registro296.py` |
| `pool9ptr.py` | 64 B de cabecera (count `#1622` = 1201, version 0) + 1201 filas de 40 B: 9 punteros relativos al propio campo + 1 `u32` flag; pool UTF-8 NUL contiguo; cola 4 B a cero; 10.809 cadenas (1.566 vacías, 6.503 distintas, máx. 18 B; 4.312 con bytes multibyte), pool 96.132 B, flags {0: 174, 1: 1.027} | 1 | 144.240 | `tests/test_pool9ptr.py` |
| `pool8ptr.py` | 64 B de cabecera (count `#1323` = 1001, version 0) + 1001 filas de 44 B: `u32` + 8 punteros relativos (desde +4) + 2 `u32`; pool UTF-8 NUL contiguo; cola 6 B a cero; 8.008 cadenas (7.288 vacías, 650 distintas, máx. 57 B), pool 21.614 B | 1 | 65.728 | `tests/test_pool8ptr.py` |
| `matriz264.py` | 64 B de cabecera (`count` = 257, `version` = 0, ceros) + 257 filas de 264 B = 66 `f32` finitos; `n = 64 + 257·264`; `#1360` y `#1703`; 16.962 f32 cada uno (2.233 y 2.162 ceros; −0,01..400.000; 93 y 155 distintos; 0 NaN/inf) | 2 | 135.824 | `tests/test_matriz264.py` |

Semántica de todos los campos y cadenas: **[NP]** (sin consumidor en el binario ni traza de ejecución). Selectividad (barrido de las 10.479 no vacías sin spec con los cinco lectores): `registro296` 1, `pool9ptr` 1, `pool8ptr` 1, `matriz264` 2, `tabla_offsets` 1.004 = las 1.002 del residuo + **2 `indice6` de 436 B** (`#7847`, `#8012`, ya contadas en la columna con lector), sin doble cuenta; 0 falsos positivos fuera del bucket [P: `informes/t_ae341b70/out/probe-final-out.txt`]. El criterio candidato para los arrays de `f32` sin cabecera («filas de 4 f32 finitos con ≥ 50 % repetidas») da 265 entradas del contenedor (45 en el residuo, 220 ya clasificadas): **descartado**, sin lector.

Lo que sigue sin lector: **34 entradas / 2.875.432 B en 18 familias** (`informes/t_ae341b70/out/residuo-final.csv`; superado por §6.10: tras `t_3dbf0a2f` quedan 12 / 2.103.436 B):

| familia | n | bytes | qué se ha medido |
|---|---|---|---|
| `3SPK1000` (`#6211`) | 1 | 2.050.432 | §6.6: magic + `u32` = tamaño + cabecera (20, 10, 0, 1, 116, 24, 0, …); 61,8 % ceros; 3.577 cadenas ASCII ≥ 8 con nombres de constantes de cbuffer → paquete tipo efecto/shader del bloque 6179–6293; sin cierre de geometría |
| `hex:0000803e` (`#6214`) | 1 | 527.360 | array de `f32` sin cabecera: 131.840 f32, 983 distintos, 32.960 filas de 4 (1.659 distintas) |
| `hex:ae47e13d` (`#6215`) | 1 | 188.416 | array de `f32` sin cabecera: 47.104 f32, 345 distintos, 11.776 filas de 4 (871 distintas) |
| `ascii4:ALGB` (`#12666`, `#12668`) | 2 | 34.888 | `ALGB` + `u32 44` + 51 × 10 `u32`; forma no cerrada |
| `hex:00000000` (resto) | 13 | 19.504 | 10 de 1.848 B (= 33 filas × 56 B, 96 % ceros) + 3 sueltas (16, 16 y 1.888 B) |
| `hex:0d000000` | 2 | 19.264 | `#12314` 18.912 B + `#12529` 352 B; pares `(u32, u32)` con clave empaquetada; sin cierre |
| `hex:17000000` (`#12313`) | 1 | 9.220 | pares `(u32, u32)`; sin cierre |
| 11 familias más ≤ 3.932 B | 13 | 26.348 | `hex:00000100` 2, `hex:50000000`, `hex:05000000`, `hex:70170000`, `hex:10270000`, `hex:11000100`, `hex:01000000` 2, `hex:04000000`, `hex:46000000`, `hex:2d000000`, `hex:0a000000` |

### 6.10 Cierre final del censo de lectura 3.0.0 (23-dic-2026, `t_3dbf0a2f`)

Censo encadenado sobre las **596.596.454 B** no identificadas de §6.3 (10.479 entradas no vacías; records64 va aparte porque no tiene spec por id):

| Escalón | Entradas | Bytes | % de 596.596.454 B | Sello |
|---|---|---|---|---|
| con lector tras `t_ae341b70` | 7.991 | 587.707.142 | 98,51 % | [P: §6.9, 2026-12-23] |
| **lectores nuevos de `t_3dbf0a2f`** | 22 | 771.996 | 0,13 % | [P: `informes/t_3dbf0a2f/out/cierre.json`, 2026-12-23] |
| **con lector acumulado** | **8.013** | **588.479.138** | **98,64 %** | |
| **sin lector** | **12** | **2.103.436** | **0,35 %** | |
| records64 (geometría sin spec) | 2.454 | 6.013.880 | 1,01 % | |

Suma: 588.479.138 + 2.103.436 + 6.013.880 = **596.596.454** (cuadra; 8.013 + 12 + 2.454 = 10.479) [P: `out/cierre.json`, `cuadra: true`].

Lectores nuevos (stdlib, `parse` + `es_*` + `reconstruir`, round-trip idéntico al payload original en 22/22) [P: `informes/t_3dbf0a2f/out/lecturas-3dbf.csv`]:

| Lector (`pokopia/tables/`) | Qué es (geometría medida) | Entradas | Bytes | Test |
|---|---|---|---|---|
| `matrizf32.py` | dos formas exactas sin cabecera: 527.360 B = 320 filas × 412 `f32` (`#6214`, 983 valores distintos, −100.000..3.000.000) y 188.416 B = 512 × 92 `f32` (`#6215`, 345 distintos, −10.000..100.000); 0 NaN/inf; 68 y 3 columnas constantes en las filas (12 siempre cero en `#6214`: 198, 199, 202, 203, 206, 207, 210, 211, 214, 215, 236, 315); filas de 4 f32 que se repiten cada 103 y cada 23 filas de 4 (320 = 32.960/103, 512 = 11.776/23); 1.911 y 871 filas de 4 distintas | 2 | 715.776 | `tests/test_matrizf32.py` |
| `ficha56.py` | 1.848 B = 33 registros de 56 B = `u32 (id \| clase << 16)` + 13 `f32`; registro 0 todo a cero, los no nulos en prefijo contiguo desde k = 1 (36 en los 10 ficheros), clases {1: 2, 2: 31, 9: 3}, ids 1..78 sin repetir dentro de un fichero, `f32` finitos (−4,5..350; 404 ceros de 468 celdas); 10 entradas `#7235`-`#7244` | 10 | 18.480 | `tests/test_ficha56.py` |
| `tabla_ids.py` | `u16` recuento + `u16` bandera (0 o 1) + recuento × 8 B `(4 u8, u32)` + `u32 0` + L ids estrictamente crecientes + cola de exactamente `max(id)` `u32` (corte único que consume el payload); 6 familias (`hex:01000000`, `hex:00000100`, `hex:00000000`, `hex:0d000000`, `hex:11000100`, `hex:17000000`); recuento 0..23, ids 1..3.116, 3.196 ids y 6.083 `u32` de cola; `#11356` = `#12383` = `u32 0, 0, 1, 1` | 10 | 37.740 | `tests/test_tabla_ids.py` |

Semántica de todos los campos: **[NP]** (sin consumidor en el binario ni traza de ejecución). Selectividad (barrido de las 10.479 no vacías sin spec con los tres lectores): `matrizf32` 2 y `ficha56` 10, todas dentro del residuo; `tabla_ids` 854 = las 10 del residuo + **844 que ya tenían lector por otra forma** (839 `registro8` de 2.032 B, familia `hex:21000000`, y 5 `indice6`: `#11357`, `#11359`, `#11360`, `#11361` de 2.120 B y `#12532` de 1.284 B), sin doble cuenta; 0 coincidencias sin dueño [P: `informes/t_3dbf0a2f/out/cierre-out.txt`].

Lo que sigue sin lector: **12 entradas / 2.103.436 B en 11 familias** (`informes/t_3dbf0a2f/out/residuo12.csv`), con descartes medidos:

| familia | n | bytes | qué se ha medido | por qué no hay lector |
|---|---|---|---|---|
| `3SPK1000` (`#6211`) | 1 | 2.050.432 | magic + `u32` = tamaño (2.050.432 = n) + cabecera (20, 10, 0, 1, 116, 24, 0…, 3, 59, 5, 11, 134, 2552, 6, 144, 2, 23, 121, 121); en +0x80 `(41400, 35, 2, 1, 2140, 59, 0xffffffff, hash)`; desde +0xa0, 46 registros de 36 B (`u32`×8 + hash; plantilla `0xffff, 0, 0, 1, 0x7fffffff, 1, 0, 0xffffffff` y variantes con `0x50202, 0x40000000, …`); desde +0xa1b0, 21 registros de 64 B encadenados por `(offset, longitudes)` (cadena 1.648 → 1.952) y en +0xa6f0 otro diseño; 61,8 % ceros; 3.577 cadenas ASCII ≥ 8 en 673 regiones imprimible/NUL ≥ 200 B (máx. 1.039 B) sin tabla de descriptores | sin campo de longitud de sección que recorra los tramos: **geometría no cerrada** |
| `ascii4:ALGB` (`#12666`, `#12668`) | 2 | 34.888 | `ALGB` + `u32 44` / `u32 5` + `(0, 0, 0)` + `u32 5` / `4` + `1` + `0` + `0x014b0018` (`u16 24, u16 331`) / `63`; a +0xf8 bloques separados por ceros (135 y 20 arranques tras ≥ 24 ceros) de longitud variable (pasos 0x110 ×34, 0xe0 ×30, 0x118 ×25 en `#12666`); 98,0 % y 97,6 % ceros | longitud de bloque variable sin campo que la fije: **no cerrada** |
| 8 arrays de `i32` (`#12869`, `#12870`, `#12872`-`#12877`) | 8 | 15.140 | `n = len/4` enteros con signo sin cabecera: `#12869` 700 valores −4.000..300.000; `#12870` 755 −20.000..60.000; `#12873` 640 −100..86.400.000; `#12876` 15 valores 1..5.000; sin columnas constantes ni registro uniforme (755, 689 y 15 no son múltiplos de 4) | criterio «vector de `i32`, n = len/4, \|v\| ≤ 100.000, n ≥ 15» da **2.061** entradas de las 10.479 (5 del residuo): **descartado**, sin lector |
| `hex:05000000` (`#6296`) | 1 | 2.976 | cabecera `u32 (5, 44, 114, 160)` y `u32` sueltos con la cadena creciente 1.024 → 1.184 → 1.504 → 1.952 → 2.976 (= tamaño), pero sin troceo que consuma el payload; 95,1 % ceros | sin cierre |

**Techo de escritura con este censo (v2, `t_92a62ef6`, 23-dic-2026):** las 8.013 entradas con lector reconstruyen byte a byte (5.329 de lectores externos al registry + 2.684 `textpool`); sobre las 10.507 no vacías (602.619.398 B), la escritura de forma es **98,51 %** (8.032 / 593.645.698 B) y la edición de campo con conocimiento **0,06 %** (1 / 336.064 B, `#1097` `nameIndex`); el reparto en cajones, el contraste con §6.10 y lo que queda fuera están en «Estado del techo de edición» (§6.3) y en `informes/t_92a62ef6/INFORME.md` [P: `informes/t_92a62ef6/out/techo-out.txt`, 2026-12-23].

## Reproducción y evidencias

Todo en `informes/t_377ee5d4/`:

- `fdata-entradas-3.0.0.csv` — 85.189 entradas de los 31 `.fdata` (fichero, índice, hash, type_ktid, tipo, offset, tamaño, comprimido, sin_comprimir, flags, es_comprimido).
- `indice-completo-tablas-3.0.0.csv` — 12.897 entradas del contenedor (id, bytes, packed_size, flag, geometria, registry, kind, confidence, check, count_hdr, version_hdr, magic).
- `no-identificadas-3.0.0.txt`, `no-identificadas-top-bytes-3.0.0.txt` — listado completo y top 100 por bytes.
- `container-out.txt`, `fdata-out.txt`, `g1t-out.txt`, `tex-stat-out.txt`, `text-out.txt`, `text2-out.txt`, `misc-out.txt`, `pkp-info-out.txt`, `fdata-stat-out.txt` — salidas literales completas.
- `*-summary.json` — los datos usados para las tablas; `probe_*.py` y `build_doc.py` — scripts propios; `LEEME.md` — columnas, órdenes y entorno.
- No se ha ejecutado la suite de pruebas del kit ni se ha modificado código de producto; no se ha hecho commit, push ni release.

Y el censo de familias de §6 (tarjeta `t_50aebb94`, mismos órdenes: `python informes/t_50aebb94/<script>.py` desde la raíz del kit, dump 3.0.0 solo lectura):

- `probe_familias.py` → `out/familias-3.0.0.csv` (12.869 filas: id, raw, packed, flag, sig8, prefix4, fam, primeros 64 B, `fits`), `out/familias-summary.json`, `out/familias-out.txt`.
- `probe_detalle.py` → `out/detalle-familias.json`, `out/detalle-out.txt` (tamaños, pares, `strided_top`, `textpool_ok` por familia).
- `probe_gt1g.py` → `out/gt1g-out.txt`, `out/g1t-contenedor.json` (las 70 entradas `GT1G`: cabecera, texturas, `parse` y `rebuild`).
- `probe_01000000.py`, `probe_grandes01.py` → `out/01000000-out.txt`, `out/familia-01000000.json`, `out/grandes01-out.txt` (familia `hex:01000000`, las 17 tablas de pares y el bloque 12870–12896).
- `probe_esquemas.py`, `probe_crosstab.py` → `out/esquemas.json`, `out/esquemas-out.txt`, `out/crosstab.json`, `out/crosstab-out.txt` (los 5 esquemas y el cruce familia × esquema).
- `probe_cruce_fdata.py` → `out/cruce-fdata.json`, `out/cruce-fdata-out.txt` (70 `GT1G` contra los 31 `.fdata` por sha256: ficheros, mip0, huellas).
- `probe_g1s_pos.py`, `probe_g1s_pkg.py` → `out/g1s-pkg-out.txt` (6 paquetes g1s: cabecera `count` en +0 y `count` pares `(offset, tamaño)` desde +4, 132 shaders; `g1s.parse_package`/`pack_package` idénticos 6/6).
- `probe_g1m_nested.py`, `probe_g1m_kit.py` → `out/g1m-nested-out.txt`, `out/g1m-kit-out.txt` (3 g1m anidados tras 12 B, `tools/modelos/g1m.py::clasificar` 3/3).
- `probe_negativas.py` → `out/negativas-out.txt` (búsqueda de magics de audio, g1s, g1m, etc. en las 10.479).
- `probe_otro.py`, `probe_anidados.py`, `probe_rec64_muestra.py` → `out/otro-out.txt`, `out/anidados-out.txt`, `out/rec64-muestra-out.txt` (estructura de las familias del bucket `otro`).
- `verify_claims.py`, `verify_ejemplos.py`, `verify_pares.py`, `verify_pares2.py`, `verify_grupos.py`, `verify_fam.py` → `out/verify-*-out.txt` (recomprobación literal de las cifras citadas en §6: conteos, ejemplos, las 17 tablas de pares, duplicados y familias).

Y la lectura de las 17 tablas de pares (tarjeta `t_20810de1`, 23-dic-2026; `python informes/t_20810de1/<script>.py` desde la raíz del kit, dumps solo lectura):

- `verificar_pares.py` → `verificar_pares.txt` (barrido completo de los dos contenedores con `pokopia.tables.pares.buscar_tablas`: 17 tablas en 3.0.0, 13 en 2.0.1a, N/tamaño/rango de `a`, `validar()`=0, `rebuild()` idéntico, sha256 por tabla y correspondencia 2.0.1a→3.0.0).
- `verificar_descartes.py` → `verificar_descartes.txt` (intersección de los 1.408 `b` contra catálogo, `.fdata` y `kidsobjdb`).
- `sonda1.py`–`sonda15.py` y `sonda1.txt`, `sonda11.txt`, `sonda15.txt` (exploración de estructura: formas A–D, islas periódicas, bloques de 160, hashes descartados, mapas 2.0.1a→3.0.0).
- `INFORME.md` (resumen de la tarjeta).

Y los lectores del resto sin lector (tarjeta `t_540631d4`, 23-dic-2026; `py "-V:Astral\CPython3.11.15" informes/t_540631d4/<script>.py` desde la raíz del kit, dump 3.0.0 solo lectura):

- `probe_final.py` → `out/probe_final-out.txt`, `out/lecturas-nuevas.csv` (2.483 filas: id, lector, bytes, cat, fam, roundtrip), `out/residuo-familias.csv` (46 familias), `out/estadisticas.json` (magnitudes de campo por lector), `out/censo-final.json` (censo y suma, `cuadra: true`) — 31 s.
- `sonda_*.py` y `probe_resto.py` → exploración previa de las familias (`out/resto-entradas.csv`, `out/resto-familias.json`, `out/resto-categorias.json`, `out/lectores-resueltos.json`, `out/modelo0001-*.json`).
- `INFORME.md` (resumen de la tarjeta: tabla por lector, selectividad, lo que sigue sin lector).

Y el cierre del censo (tarjeta `t_ae341b70`, 23-dic-2026; `py "-V:Astral\CPython3.11.15" informes/t_ae341b70/<script>.py` desde la raíz del kit, dump 3.0.0 solo lectura):

- `probe_final.py` → `out/probe-final-out.txt`, `out/lecturas-ae.csv` (1.007 filas: id, lector, bytes, fam, roundtrip), `out/residuo-final.csv` (18 familias / 34 entradas), `out/censo-final.json` (censo y suma, `cuadra: true`) — 2 s.
- `probe_residuo.py`, `barrido.py` → `out/residuo-entradas.csv`, `out/residuo-familias.csv` (1.041 / 46 familias de partida), `out/barrido-criterios.json` (selectividad de los 5 lectores sobre las 10.479).
- `ver.py`, `explora.py`, `probar_formas.py`, `analiza_b.py` → exploración previa de familias (volcados u32/f32, reglas descartadas A/B, 8 excepciones de la regla B).
- `INFORME.md` (resumen de la tarjeta).

Y el cierre final del censo (tarjeta `t_3dbf0a2f`, 23-dic-2026; `py "C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe" informes/t_3dbf0a2f/<script>.py` desde la raíz del kit, dump 3.0.0 solo lectura):

- `extrae.py` → `out/residuo34.json`, `out/residuo34-out.txt`, `build/t_3dbf0a2f/blobs/*.bin` (los 34 payloads de partida con su md5).
- `ver.py` → `out/ver-small.txt` (vuelcos hex/`u32`/`f32` de las 34 entradas).
- `barrido.py` → `out/barrido-cierres.json`, `out/barrido-out.txt` (invariantes de las dos formas que cierran y primera pasada de selectividad).
- `cierre.py` → `out/cierre-out.txt`, `out/cierre.json` (censo y suma, `cuadra: true`), `out/lecturas-3dbf.csv` (22 filas: id, lector, bytes, fam, roundtrip), `out/residuo12.csv` (12 entradas / 11 familias) — 3 s.
- `out/descartes-out.txt` — medidas de `ascii4:ALGB`, de los 8 arrays de `i32` y del criterio descartado (2.061 entradas).
- `INFORME.md` (resumen de la tarjeta).
