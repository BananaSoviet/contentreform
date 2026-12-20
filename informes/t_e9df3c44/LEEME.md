# t_e9df3c44 — Cómo se reproduce (ronda 2: ruta dato↔código)

Solo lectura sobre el dump 3.0.0. No se escribe en el dump; los segmentos del
ejecutable se descomprimen en un directorio de trabajo (`<scratch>`).

```bash
export PKP_ROMFS=<romfs-3.0.0>
export PKP_NSO=<scratch>               # probe_06 descomprime en <scratch>/nso
export PKP_NSO_DIR="$PKP_NSO/nso"      # donde quedan text.bin/rodata.bin/data.bin
cd contentreform-kit/informes/t_e9df3c44

python probe_01_textpool.py        "$PKP_ROMFS" > salidas/01-textpool.txt
python probe_02_movimientos.py     "$PKP_ROMFS" > salidas/02-movimientos.txt
python probe_03_especialidad.py    "$PKP_ROMFS" > salidas/03-especialidad.txt
python probe_04_pintura_textos.py  "$PKP_ROMFS" > salidas/04-pintura-textos.txt
python probe_05_kscl.py            "$PKP_ROMFS" > salidas/05-kscl.txt
python probe_06_nso_strings.py     "$PKP_ROMFS" "$PKP_NSO" > salidas/06-nso-strings.txt
python probe_07_mensajes.py        "$PKP_ROMFS" > salidas/07-mensajes.txt

# ronda 2 — ruta dato<->codigo
python probe_08_scaneo_fdata.py    "$PKP_ROMFS" salidas/08-barrido.json > salidas/08-scaneo-fdata.txt  # ~4 min
python probe_09_kscl_tipo.py       "$PKP_ROMFS" > salidas/09-kscl-tipo.txt
python probe_10_bytecode.py        "$PKP_ROMFS" > salidas/10-bytecode.txt   # usa la lista de 08-barrido.json
python probe_11_referencias.py     "$PKP_ROMFS" "$PKP_NSO_DIR" > salidas/11-referencias.txt
python probe_12_ids_escena.py      "$PKP_ROMFS" > salidas/12-ids-escena.txt # ~4 min (31 .fdata)
python probe_13_movimientos_extra.py "$PKP_ROMFS" > salidas/13-movimientos-extra.txt
python probe_14_registro_ui.py     "$PKP_ROMFS" > salidas/14-registro-ui.txt
```

Notas:
- `probe_util.py` carga el contenedor con `pokopia.container.ktgl` y los textpool
  con `pokopia.tables.textpool`; nada propio de lectura de KTGL.
- `probe_06_nso_strings.py` llama a `tools/nso_dump.py` del kit y exige
  `--expect-md5 daa7f2edaf33ff5a064f20d9cf151dd4` y los tres tamaños medidos
  (text 42.530.304 / rodata 11.550.660 / data 2.852.128).
- `probe_08` recorre las 85.189 entradas de los 31 `.fdata`; si
  `salidas/08-barrido.json` existe, `probe_10` limita el trabajo a las 36
  entradas que anotó (si no, hace el barrido completo).
- `probe_09` replica la cabecera+secciones de `MrIkso/RDBExplorer` (MIT,
  `Core/Formats/KSCL/*.cs`); `probe_10` replica `ScriptParser`/`Disassemble`
  del mismo repo (`Core/Formats/Bytecode/ScriptParser.cs`, MIT).
- Los ids de tabla son la posición en `LI_C0_R.IDX`.

Ficheros:
- `salidas/01-textpool.txt` — recuentos y tablas de 61/64 filas.
- `salidas/02-movimientos.txt` — nombres de movimiento y registro `#1187`.
- `salidas/03-especialidad.txt` — especialidades, filas con «pintar», macros.
- `salidas/04-pintura-textos.txt` — textos con «pint» (solo id/fila/macros).
- `salidas/05-kscl.txt` — tokens en los 374 scripts LCSK (grep de cadenas).
- `salidas/06-nso-strings.txt` — cadenas del `main` 3.0.0.
- `salidas/07-mensajes.txt` — mensajes de sistema de pintar/Camuflaje.
- `salidas/08-scaneo-fdata.txt`, `salidas/08-barrido.json` — 85.189 entradas:
  36 bytecode, `itemcolor`, 3 hashes `kscl`, `kscl` por fichero.
- `salidas/09-kscl-tipo.txt` — 374 `kscl` con layout RDBExplorer: secciones,
  invariantes, marcas de código (0), los 3 `itemcolor`.
- `salidas/10-bytecode.txt` — 36 scripts `mud`: 85.898 instr., 359 nombres de
  host, búsqueda de paint/color/skill/UI/diálogo (0 de lógica de juego).
- `salidas/11-referencias.txt` — contenedor (12.897) y `main`: hashes/`itemcolor`
  (0); registro `0x208be13a` (374 escenas); tablas de 61/64 filas.
- `salidas/12-ids-escena.txt` — ids de las 3 escenas `itemcolor` en contenedor y
  `.fdata`.
- `salidas/13-movimientos-extra.txt` — descripciones `#5229–#5237`, `#1453`,
  perfil de columnas de `#1187`.
- `salidas/14-registro-ui.txt` — `0x6d011726` (374/374 ids de escena, nombres
  de UI) y el falso positivo g1t del contenedor.
- `resumen.json` — cifras de la tarjeta.
