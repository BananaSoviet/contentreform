# texturas-3-0-0 — fila 3 del banco 3.0.0 (`[[edit_image]]`)

Cuatro parches de textura con PNG sinteticos propios (ningun pixel del juego en
el mod), en los destinos que soporta el kit:

| fila | destino | formato | parche |
|---|---|---|---|
| R1 | `0x00011c54.fdata` entrada `0x6a2b9701` tex 0 — icono de especie 0025 (Pikachu), UV 156x156 | BC7 `0x66` 512x256, 1 mip | `(0,0)-(156,156)` tablero cian/magenta con marco amarillo y disco rojo |
| R2a | contenedor `#6187` tex 43 — albedo de cesped (bloque del mundo) | DXT1 `0x60` 1024x512, 1 mip | textura entera a tablero cian/magenta 64 px con marco amarillo |
| R2b | contenedor `#6187` tex 44 — segundo albedo de cesped | DXT1 `0x60` 1024x512, 1 mip | el mismo tablero |
| R3 | `MountPoint_2/0xc884bce7.fdata` entrada `0x593712c0` tex 0 | BC6H `0x65` 512x512, 8 mips (solo mip 0) | `(0,0)-(32,32)` mitad blanca / mitad magenta |

El PNG de cada fila se aplica con `patch_mode = "Replace"`. La relectura se
comprueba con la cota medida por formato (`TOLERANCIA` en `pkp/mod/area_edit.py`)
y con igualdad exacta de los bloques tocados frente a la recodificacion de lo
compuesto; lo no tocado queda byte a byte como estaba.

## BC6H: compilar el helper antes

`R3` necesita el helper BC6H (`vendor/bc6h_enc`, MIT, procedencia en
`vendor/bc6h_enc/PROCEDENCIA.md`). Se compila una vez con MSVC:

```bat
tools\bc6h_enc\compile.bat
```

Deja `build\bc6h_enc\harness.exe` (o senala otro con `PKP_BC6H_HELPER`); la
primera vez que se usa se verifica por conocido-vector (KAT). Si no hay helper,
`validate` lo dice y R3 no se puede aplicar.

## Validar y ver (sin tocar el dump)

```bash
PY311=<python 3.11 con numpy y etcpak>
ROM=<romfs de Recompia 0.25.5>
RECOMPIA=<carpeta de Recompia 0.25.5>
$PY311 pkp.py mod validate ejemplos/texturas-3-0-0 --container $ROM
$PY311 pkp.py mod compile  ejemplos/texturas-3-0-0 --container $ROM --romfs $ROM -o build/out
$PY311 pkp.py mod try      build/out/texturas-3-0-0-0.1.0.pkmod --romfs $ROM --recompia "$RECOMPIA" --seco
```

Aplicar sobre una copia: hacer `copia/` con `LD_C0_R.BIN` + `LI_C0_R.IDX` y
`$PY311 pkp.py mod apply ejemplos/texturas-3-0-0 --container copia --romfs $ROM --yes`
(los `.fdata` parcheados se escriben dentro de `copia/`, no en el romfs original).

## Como se firma

- **R1**: el icono de Pikachu (bolsa/Pokodex, especie 0025) se ve como el tablero
  cian/magenta con marco amarillo y disco rojo.
- **R2**: salir al campo y mirar el suelo: los bloques de cesped salen a cuadros
  cian/magenta. `#6187` es material del mundo (en el mismo bloque `6179..6293`
  viven los shaders `GridBlock-*`/`Block-*`/`FOCEAN` de `#6207`, `#6209`,
  `#6291` y `#6292`, leidos con `pokopia/g1s.py`); tex 43 y 44 son los dos
  albedos verdes de hierba del contenedor.
- **R3**: la textura BC6H (iluminacion/mapa HDR) cambia su esquina 32x32.
