# Censo 3.0.0 · escritores g1s (3.831.492 B) y g1m (9.204 B) — techo 60,99 % → 61,63 %

**Tarjeta:** `t_4f9ec572` (worker) · **Fecha:** 2026-12-23T15:43Z [P: `date -u`] · **Dump (solo lectura):** `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs` 3.0.0 (`bin_md5` 13b92e73…, `idx_md5` 4b20a316…).
**Árbol:** `C:/Proyectos/dev/contentreform-kit`, `master`. Nada de los 114 ficheros sucios previos se revirtió; se commitean solo los ficheros de esta tarjeta.

## 1. Escritores y modelo
- **g1s** (`pokopia/g1s.py`): el shader se modela como `Shader(flags, name, body)`; `parse_shader` lee el `u32` de `+0x0c` (0x00100003 en 132/132) y los 32 B de nombre; el cuerpo desde `+0x30` queda opaco. `validar_shader`/`validar` comprueban nombre de 32 B ASCII, relleno de NUL, `flags` u32 y tamaño; `pack_package` valida antes de emitir y `rebuild` es alias. `set_shader_name` sigue siendo la única edición de contenido que se ofrece.
- **g1m** (`tools/modelos/g1m.py`): modelo tipado `G1M` → `ChunkG1M` → `G1MG` → `SeccionG1MG`, y `EntradaG1M` para el envoltorio de 12 B (`version=1`, `offset=12`, `tamano`). `parse_g1m_modelo`/`reconstruir_g1m`, `parse_g1mg_modelo`/`reconstruir_g1mg`, `parse_entrada_g1m`/`reconstruir_entrada_g1m`; `validar_g1m`, `validar_g1mg` y `validar_entrada_g1m` rechazan estructura incoherente, magics/versiones no medidos y mallas con problemas (`problemas()`), sin tocar la API existente.
- **Tests** (5 nuevos, sin dump los sintéticos): round-trip y validación g1s (flags conservados, nombre inválido rechazado), round-trip y errores de envoltorio/modelo g1m, y comprobación real 6/6 g1s y 3/3 g1m contra el dump. `tests/test_lote_d_estructuras.py`, `tests/test_modelos_g1m.py`, `tests/test_paquete.py`: **37 passed**.

## 2. Nueva foto del techo
- Copias de `informes/t_3b6193d7/{audit.py,mecanismos.py}` en `informes/t_4f9ec572/`; `audit.py` añade la comprobación round-trip+validación de g1s y g1m (`escritores` en `clasificacion.json`); `mecanismos.py` suma esos bytes solo si todos los round-trips y validaciones pasan.
- Denominadores intactos: 12.897 entradas, 10.507 no vacías, **602.619.398 B** raw. `g1s`: 6 entradas, 132 shaders, 3.831.492 B; `g1m`: 3 entradas, 9.204 B. Ambos 6/6 y 3/3 idénticos byte a byte y con validación 0 problemas.
- **Techo: 371.384.744 B = 61,63 %** (antes 60,99 %); **sin escritura: 231.234.654 B = 38,37 %**. La suma ahora cierra exacta: se incluyen los 1.088 B de `#46` (spec que no cuadra con su header), que la foto anterior dejaba fuera entre las dos cifras.
- Actualizada la línea «Estado del techo de edición» de `docs/CENSO-3.0.0.md`; no se reescribió el resto del censo.

## 3. Límites y [NP]
- g1s: no se interpreta el bytecode del shader ni se edita el cuerpo; solo se conserva y se renombra. No se afirma que el juego cargue lo escrito (`confidence="inference"`).
- g1m: el escritor reconstruye el modelo tipado y el envoltorio medido (`version=1`, `offset=12`); layouts con otro offset/versión se rechazan con `FormatoG1M`, no se inventan. Semántica de destino de secciones/buffers y validez en runtime del juego: **[NP]** (no medida).
- Sin rutas del dump en el kit; pruebas reales solo lectura (md5 del dump sin cambios).

## Salida literal

```text
$ python informes/t_4f9ec572/verificar_escritores.py   # -> out/verificar-escritores.txt
dump: 12897 entradas; md5 bin 13b92e73cb22de116762d9a838a7e4a3
g1s #6207 blob=1869324 shaders=90 roundtrip=True problemas=0
g1s #6209 blob=1078244 shaders=23 roundtrip=True problemas=0
g1s #6291 blob=674704 shaders=13 roundtrip=True problemas=0
g1s #6292 blob=147020 shaders=3 roundtrip=True problemas=0
g1s #6294 blob=16100 shaders=2 roundtrip=True problemas=0
g1s #6295 blob=46100 shaders=1 roundtrip=True problemas=0
g1s: 6/6 identicos, 3831492 B
g1m #6204 blob=3120 chunks=4 geometria=(v=38 i=76 tris=32) roundtrip=True problemas=[]
g1m #6205 blob=2832 chunks=4 geometria=(v=33 i=62 tris=30) roundtrip=True problemas=[]
g1m #6206 blob=3252 chunks=4 geometria=(v=57 i=114 tris=56) roundtrip=True problemas=[]
g1m: 3/3 identicos, 9204 B

$ python informes/t_4f9ec572/audit.py                  # -> out/audit-out.txt
  otro subdividido: g1s 6 (3831492 B)  g1m 3 (9204 B)  resto 5245 (70047174 B)
  g1s escritor: roundtrip identico 6/6  validacion 6/6  shaders 132  fallos []
  g1m escritor: roundtrip identico 3/3  validacion 3/3  fallos []

$ python informes/t_4f9ec572/mecanismos.py              # -> out/mecanismos-out.txt
  + g1s 6/3831492 B roundtrip 6/6 shaders verificado=True + g1m 3/9204 B roundtrip 3/3 verificado=True
  union disjunta (g1t + 13 records + 18 texto + g1s + g1m) = 371384744 B = 61.63% del total
  resto sin lector de escritura: pares 161186392 B + otro resto 70047174 B + records64 0 B + textpool 0 B + g1s 0 B + g1m 0 B + spec que no cuadra 1088 B
  -> sin escritura 231234654 B / 602619398 B = 38.37%

$ python run-tests.py   (3.11.15, zlib 1.3.2, PKP_ROMFS=dump)   # -> out/pytest-full.txt
4 failed, 1285 passed, 62 skipped in 292.02s
  (los 4 fallos son previos y ajenos: check_repo/check_contenido_juego por tests/test_mixtapes_*.py
   sucios de otra tarjeta, y test_bc6h por falta de imagecodecs en este entorno)
```
