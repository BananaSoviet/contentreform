# t_db6b111a — Builder GBSound, ronda 4: los dos iconos que NO son discos, fuera del catálogo

Fecha: 21-dic-2026. Dump de lectura usado: `C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
(3.0.0; también se miró `C:/Games/switch2/pokopia/dump/Pokopia_v2.0.1a/updates/655360/romfs`).
Dump y save solo lectura (md5 del dump igual antes y después). Sin commit ni push, sin
lanzar el juego, sin tocar `ESTADO.md`, `PRUEBAS-DE-EDU.md`, `LECCIONES.md` ni `CANON.md`.

## 1. Quiénes eran los dos iconos (mirando las miniaturas, no por ids)

Renderizados los 23 iconos del catálogo anterior con la decodificación real del builder
(`iconos.miniatura`, BC7 + GOB) y leídos con visión en la captura de la ventana
(`antes_catalogo_fuente.png`), en el montaje de comprobación y en los recortes ampliados:

| Célula del catálogo anterior | cabeza | sprite | Qué se ve (visión) |
|---|---|---|---|
| **Propio 11** | `3694` | `item_3694` | **No es un disco**: tienda/yurta cónica beige con banda roja y techo oscuro, una puerta/objeto azul abajo y un **rayo amarillo** pegado a la derecha (`no_disco_3694.png`) |
| **Propio 12** | `3700` | `item_3700` | **No es un disco**: **cloche** de servir plateada, cúpula metálica con pomo y bandeja circular debajo (`no_disco_3700.png`) |

Las otras 21 celdas sí son discos: 11 plateados iridiscentes («Apariencia 1..11») y 10
dorados con destello («Propio 1..10»). Lo dijo la visión sobre la captura `antes`:
«23 iconos (11 + 12). NO son discos únicamente: Propio 11 (tienda con rayo) y Propio 12
(cloche)». En la captura `después` (`.exe`, entorno limpio): «21 iconos (11 + 10).
Todos son discos/CD; ninguno no-disco; miniaturas reales, ningún `(sin imagen)`».

## 2. Rastro al dato `[P]`

- De dónde salían las apariencias: el catálogo pinta `inv.apariencias_usadas()` (las 11
  cabezas a las que apuntan los 58 discos en `#1097` +26 = 11238+cabeza) y
  `inv.apariencias_propias()` (cabezas «CD visual» sin discos).
- Filtro «CD visual» anterior (`inventario.py`): `u16@26==11238+r`, `u16@16==9900`,
  `u32@20==0`, `u16@12==0`, `u16@32==9900`, `f[42]∈{1,10}`, `f[45]==0` → **23 filas**:
  `3674..3695` y **`3700`**. No comprobaba `nameIndex@34`: **`3700` tiene `ni=2831`,
  nombre `(?)/???`** (los otros 22 tienen `ni=0`, anónimos).
- `apariencias_propias()` anterior: *toda* cabeza cd_visual sin discos **con sprite** →
  **12**: `3684..3694` y `3700`. `3695` no tiene sprite (`item_3695` no está en el
  texinfo `0xb4b1fe49`).
- Por qué entraron esas dos:
  - `3700`: la fila pasó el filtro porque no se exigía cabeza anónima; su sprite
    `item_3700` (atlas `0xb4b1fe49`, página 1, uv `0.8535,0.7051..0.8887,0.7402`) es la
    cloche.
  - `3694`: su fila de `#1097` es **idéntica byte a byte** a las de `3684..3693` salvo
    el campo cabeza (+26): es un filtro de campos, no de contenido; su sprite
    `item_3694` (mismo atlas, uv `0.7051,0.7051..0.7402,0.7402`) es la tienda con rayo.
  - Ninguna de las dos es de un disco: ni `3684..3694` ni `3700` son referenciadas como
    cabeza por ninguna de las 58 filas de disco (solo se referencian a sí mismas; 3694 y
    3700 no tienen ordinal en `#537` ni filas en `#23` ni nombre `♪`).
- `construir.py` también las aceptaba: validaba `ap in apariencias and (discos or sprite)`,
  así que un proyecto podía pedir 3694/3700 como icono.

## 3. Corrección

1. **Criterio medido de «icono de disco»** (`iconos.py`: `medida_icono`, `es_icono_de_disco`);
   umbrales sobre la silueta alfa del sprite (`medida_icono` recorta el uv real, máscara
   alfa>127, caja mínima):

   | | aspecto | relleno | simetría H | simetría V | en círculo |
   |---|---|---|---|---|---|
   | 21 discos (11 usadas + 10 propias, 3.0.0 y 2.0.1a) | 0,951..0,982 | 0,707..0,756 | 0,825..0,975 | 0,883..0,997 | 0,954..0,993 |
   | umbrales aplicados | 0,90..1,10 | ≥0,65 | ≥0,75 | ≥0,85 | ≥0,90 |
   | `3694` tienda con rayo | 0,841 | 0,642 | **0,574** | **0,574** | 0,803 |
   | `3700` cloche | **1,545** | 0,599 | 0,990 | **0,458** | 0,736 |

   Sin decodificador de texturas devuelve `False` (no se ofrece nada sin verlo).
2. **`inventario.py`**: el filtro cd_visual exige `u16@34==0` (cae `3700`);
   `apariencias_propias()` solo devuelve cabezas sin discos cuyo sprite pasa
   `es_icono_de_disco` (cae `3694`); resultado **10**: `3684..3693`, en 3.0.0 y 2.0.1a.
   Lista cacheada en `self._propias`.
3. **`construir.py`**: la apariencia debe estar en
   `apariencias_usadas() ∪ apariencias_propias()`; 3694/3700/3695 (o cualquier otro
   objeto) lanzan `BuilderError` «apariencia desconocida». El icono propio por defecto
   sale de la lista validada.
4. **`app.py`**: solo decodifica miniaturas de las apariencias ofrecidas (11 + 10).
5. **Guía y README**: 11 + 10 = 21, con el criterio y los dos objetos excluidos.

## 4. Capturas miradas (antes / después)

| Fichero | Qué se ve (visión) |
|---|---|
| `antes_catalogo_fuente.png` | Builder actual antes del arreglo: **23 iconos** = 11 Apariencias (discos) + **12 Propios**; **Propio 11** (tienda con rayo) y **Propio 12** (cloche) NO son discos. Estado verde `Pokopia 3.0.0 ✓ · 58 discos · 11 iconos` |
| `despues_catalogo_exe.png` | **`GBSoundMixtapes.exe` nuevo en entorno limpio** (sin PYTHONPATH/VIRTUAL_ENV, PATH solo Windows): **21 iconos** = 11 Apariencias + **10 Propios**; **todos discos** (11 plateados + 10 dorados), miniaturas reales, ningún `(sin imagen)` |
| `despues_catalogo_fuente.png` | Mismo resultado desde el fuente (mismo md5 que la captura del `.exe`: render determinista) |
| `no_disco_3694.png`, `no_disco_3700.png` | Recortes a 320 px de los dos sprites que se colaron, leídos con visión |

## 5. Validación

- **Tests** (`evidencia/pytest_mixtapes.txt`): `82 passed, 1188 deselected in 11.61s`
  (Python 3.11.15 + numpy 2.4.6 + Pillow 13.0.0 + imagecodecs 2026.3.6 del venv del
  build; `pytest tests/ -k mixtapes`). Incluye:
  - `test_inventario_de_las_dos_bases`: usadas exactas `{3674..3683, 3748}`, propias
    exactas `{3684..3693}`, 3700 fuera de `cd_visual`, 3694/3700/3695 fuera de
    usadas y propias, en 3.0.0 (58 discos) y 2.0.1a (53).
  - `test_icono_de_disco_medido`: los 21 discos pasan `es_icono_de_disco` y 3694/3700
    no (con las medidas de arriba).
  - `test_construir_rechaza_apariencia_que_no_es_disco[3694|3700|3695]`.
  - `evidencia/pytest_iconos_sin_backend.txt` (Python 3.11.15 sin imagecodecs):
    `6 passed, 3 skipped in 7.49s` (se saltan solo las 3 de miniaturas/medida).
- **E2E en frío** (`e2e_frio.py`, `evidencia/e2e_construir.txt`): 1 disco con icono
  propio validado 3684 → `construir` en 10,1 s, `plan apariencia=3684 icono_propio=True`,
  dump intacto (`md5` LD `13b92e73…`, LI `4b20a316…` antes y después).
- **`validate` / `apply` en frío**:
  - `pkp.py mod validate build/t_db6b111a/e2e-frio/pack --container <romfs 3.0.0>` →
    `resultado: OK (0 errores, 0 avisos)` (`evidencia/validate_apply_dryrun.txt`).
  - `pkp.py mod apply … --dry-run` → `dry-run: no se ha escrito nada` / `resultado: OK`.
  - `pkp.py mod apply … --yes` sobre **copia fría** del contenedor
    (`build/t_db6b111a/e2e-frio/cold-container`) → `resultado: OK`,
    md5 copia `13b92e73…`→`38edb84d…` (BIN) y `4b20a316…`→`b3e91269…` (IDX) con backup
    `.pkp-backup/20261221-015941`; el dump real sigue `13b92e73…` / `4b20a316…`
    (`evidencia/apply_frio.txt`).

## 6. Programa empaquetado `.exe`

Reempaquetado con `tools/mixtapes/empaquetar.py --sin-instalar --zip` (13,5 s) en
**`build/builder-exe-r4/`** (gitignored):
- `GBSoundMixtapes.exe`: 6.214.931 B, sha256 `10735069caf55f090843d3b8b1d0d80a6cbaa004d301908f4749e678d1f20aee`
- carpeta: 180.928.973 B; `.zip`: 70.460.604 B, sha256 `552bca1281d7b910d98d40973d035dd77b2de714057148b0eeddc1f41ad469aa`
- captura del `.exe` nuevo: `despues_catalogo_exe.png`; `evidencia/empaquetado_r4.json`.

**No se ha podido sobrescribir `build/builder-exe/`**: su `GBSoundMixtapes.exe` está
abierto por un proceso vivo (pid 17872, la ventana del builder abierta en el escritorio
de Edu), y no se cierra una aplicación del usuario sin su OK. El `.exe`/`.zip` corregido
está en `build/builder-exe-r4/` listo para copiar cuando se cierre esa ventana.

## 7. Ficheros cambiados (sin commit)

- `tools/mixtapes/iconos.py` (`medida_icono`, `es_icono_de_disco`, umbrales medidos)
- `tools/mixtapes/inventario.py` (filtro `ni@34==0`; `apariencias_propias()` con
  `es_icono_de_disco`)
- `tools/mixtapes/construir.py` (validación estricta de apariencia; docstring)
- `tools/mixtapes/app.py` (miniaturas solo de las 21 ofrecidas)
- `tests/test_mixtapes_iconos.py` (esperado exacto y tests nuevos)
- `tools/mixtapes/README.md`, `docs/GUION-BUILDER-MIXTAPES-1.0.md`
- Nuevos: `informes/t_db6b111a/` (informe, capturas, `e2e_frio.py`, `evidencia/`)

## 8. Límites

- No se ha lanzado el juego ni instalado el pack en la Recompia real.
- `build/builder-exe/` (el que Edu tiene abierto) conserva el binario anterior; el nuevo
  está en `build/builder-exe-r4/`.
- `LECCIONES.md` tenía mtime 01:33 (anterior a esta tarjeta); no se ha tocado.
- `tests/test_check_repo.py` tiene 2 fallos **previos** a esta tarjeta (6 rutas absolutas
  con letra de unidad en `tests/test_mixtapes_biblioteca.py`, `test_mixtapes_iconos.py:14-15`,
  `test_mixtapes_ui.py`; las de `iconos` ya estaban antes de este cambio). Este cambio no
  añade rutas absolutas nuevas a los tests y no toca esos ficheros ajenos.
