# t_20810de1 — Censo 3.0.0: las 17 tablas de pares `hex:01000000` (#12878–#12894)

## Veredicto
- **Estructura**: `u32 1` en +0, `u32 N` en +4, N pares `(u32 a, u32 b)`; tamaño `8 + 8·N` exacto y `a`
  estrictamente creciente. Ahora hay **lector en el kit** (`pokopia/tables/pares.py`) con validación
  todo-o-nada, `rebuild()` y test (`tests/test_pares.py`).
- **Semántica de `a` y `b`: [NP]** (sigue sin demostrar; ver descartes). No es tabla atacable campo a
  campo con `why`/`expect` sin semántica: **solo legible** por ahora (geometría y pares crudos).
- **Censo**: las 17 tablas (161.186.392 B) pasan de "sin lector" a leídas. Con lector: **2.780 entradas /
  520.535.400 B = 87,25 %** (antes 2.763 / 359.349.008 B = 60,23 %). Sin lector queda **5.245 entradas /
  70.047.174 B = 11,74 %**, todas del bucket `otro` de §6.6.

## Evidencia literal
`informes/t_20810de1/verificar_pares.txt` (barrido del contenedor con `pares.buscar_tablas`):
```
== 3.0.0: 17 tablas de pares  ids=12878..12894
  #12878 N=1810563 size=14484512 a=0..4125659 validar=0 rebuild_igual=True sha256=d5cc101ece0f94e5
  ...
  #12894 N=1573 size=12592 a=0..1949 validar=0 rebuild_igual=True sha256=a36d8f1d5f565166
  total: 17/17 validar=0 y rebuild identico
== 2.0.1a: 13 tablas de pares  ids=12283..12295
  total: 13/13 validar=0 y rebuild identico
== correspondencia 2.0.1a -> 3.0.0 (3.0.0[i] == 2.0.1a[i-595]):
  #12283 -> #12878 ... payload_identico=True   (13/13)
```
- Las 13 de 2.0.1a son **byte a byte idénticas** a `#12878`–`#12890` de 3.0.0; 3.0.0 añade 4 nuevas
  (`#12891` A, `#12892` B, `#12893` D, `#12894` C), una por forma. El barrido de las 12.897 entradas
  solo encuentra estas 17 (ninguna otra cumple `8+8·N` + `a` creciente).

`informes/t_20810de1/verificar_descartes.txt`:
```
b distintos en las 17 (3.0.0): 1408
catalogo kt_hash (2043) -> b: 0
fdata name_hash (79710) -> b: 0 ; type_ktid (25) -> b: 0
kidsobjdb type_hash (190) -> b: 0 ; pair hash (21) -> b: 0 ; id (294939) -> b: 0 ; valores (198966) -> b: 0
```
Descartes previos que siguen en pie: `b` ≠ `kt_hash`/crc32/fnv1a/djb2/sdbm de las 713.009 cadenas de
textpool (kt_hash 2 aciertos en dos cadenas largas de diálogo, sin corroboración) ni `kt_hash`/crc32 de
las 165.766 cadenas únicas de exefs; `b` ≠ u32 de las tablas #40/#41/#42/#44/#983/#4650/#4646/#4645/#4653/#4636.
`a` no es offset de ningún fichero conocido: deltas 1/2 dominantes, islas periódicas exactas (p. ej.
#12878 idx 0..22029 = 1.049 repeticiones de un motivo de 21 pares con salto 373) y bloques de 160 `a`
con ocupación exacta 80 (8.222 bloques) o 100 (7.455). Los 1.408 `b` parecen hashes (uniformes mod
2..255 y en nibbles) pero ninguna función probada sobre el dump los reproduce.

## Ficheros
- Nuevos: `pokopia/tables/pares.py`, `tests/test_pares.py`, `informes/t_20810de1/*` (sondas 1–15,
  `verificar_pares.py/.txt`, `verificar_descartes.py/.txt`, este informe).
- Editado: `docs/CENSO-3.0.0.md` (§5 totales, §6.3 fila `pares_01000000`, §6.5 lector + 2.0.1a +
  descartes, §reproducción).
- Nota de árbol: los 114 cambios sin commitear de otras tarjetas no se tocaron; el commit lleva solo
  las rutas de esta tarjeta, sobre `master`, sin push.
- Tests: `tests/test_pares.py` = **8/8** con `PKP_ROMFS` apuntando al contenedor 3.0.0 y **8/8** con el
  de 2.0.1a (7 pass + 1 skip sin dump). Suite completa:
  `uv run --offline --with pytest --with numpy --with pillow --with imagecodecs python run-tests.py -q`
  → **1.184 passed, 131 skipped, 3 failed**; los 3 fallos son de ficheros de otras tarjetas en el árbol
  (`tests/test_mixtapes_*.py`: rutas absolutas y `restos`), ninguno de `pares.py`/`test_pares.py`.
  Salida en `informes/t_20810de1/suite.txt`.

## Siguiente hueco
1. Semántica de `a`/`b`: hace falta un consumidor en el binario que lea estas 17 entradas o una traza
   de ejecución; el dato de que 3.0.0 añada una tabla de cada forma (A/B/C/D) sugiere versiones por
   clase, sin demostrar.
2. Queda por declarar en `registry` lo que ya tiene lector (70 `GT1G`, 2.684 textpool y las 17 de pares
   como geometría sin campos) — punto (b) de §5.
3. Sin lector: 5.245 entradas / 70.047.174 B (11,74 %) del bucket `otro` (§6.6), empezando por
   `hex:06000000` (479 / 23.436.588 B).
