# Guion breve de banco — Fila 10 `MigrateIds` (tarjeta `t_f15c9f6a`)

**Objetivo:** ver en Recompia 0.25.5 (base 3.0.0) que la bolsa refleja una migración de id de
objeto hecha por `[[migrate_ids]]` sobre una **copia** del save, y poder deshacerla.

**Lo que NO hago yo:** instalar en el emulador, lanzar el juego, tocar el save configurado ni
`docs/PRUEBAS-DE-EDU.md`. El juego lo lanza el asistente con Edu.

**Lo que hace falta:**

- Kit: `C:/Proyectos/dev/contentreform-kit`
- Paquete demo: `C:/Proyectos/dev/contentreform-kit/build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod`
  (721 B, sha256 `7e9f2168920af08db4671aaf28cdf418632974f5c5867e920ddad8b1637e9c00`; se reconstruye
  desde `ejemplos/migrate-ids-3-0-0/mod.toml`, ver `evidencia/00_construccion_pkmod.txt`)
- Dump 3.0.0 (solo lectura): `C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs`
- Save de partida (solo lectura): `C:/games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN`
  — 80.894 B, md5 `90d86e8bfbeb4f0c8cc5d7069772cc1f`, versión 3.0.0

## Pasos

1. **Copia de trabajo** (nunca el save configurado). Por ejemplo
   `C:/games/switch2/pokopia/saves/20-bancos/u1-20261216/save` o una carpeta nueva de la sesión;
   dentro, copiar `G00/CMNDAT.BIN` (y `SCSHDAT.BIN`, `STGDAT*.BIN` si se va a cargar la partida
   entera) desde el save de partida. Comprobar que el `CMNDAT.BIN` de la copia sigue con md5
   `90d86e8bfbeb4f0c8cc5d7069772cc1f`.
2. **Aplicar la migración a la copia** (ensayo y luego de verdad):
   ```sh
   PY=C:/Users/eduar/AppData/Roaming/uv/python/cpython-3.11.15-windows-x86_64-none/python.exe
   PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
   PKP_BACKUP_DIR=<dir-de-backups> \
   "$PY" pkp.py --json save migrate-ids \
       --mod build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod \
       --save <copia>            # dry-run: dice wrote=false, changed_slots=1
   # cuando el asistente dé el paso:
   "$PY" pkp.py --json save migrate-ids \
       --mod build/t_f15c9f6a/migrate-ids-3-0-0-0.1.0.pkmod \
       --save <copia> --yes     # backup + escritura
   ```
   Alternativa sin ejecutar el comando: copiar el fichero ya migrado
   `C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-tools/workspaces/t_f15c9f6a/save-copia-después.bin`
   (md5 `01c46c94e61e3810d9268f1d1102c195`) encima del `G00/CMNDAT.BIN` de la copia.
   Antes de lanzar nada, `verificar.py --save <copia> --id 2036 --count 52` debe dar `ok: true`.
3. **Lanzar Recompia 0.25.5 apuntando a la copia** (lo hace el asistente/Edu) y abrir la partida.
4. **Mirar la bolsa**: el **hueco 13** debe mostrar el objeto cuyo id es **2036** — nombre/icono de
   la fila 2036 de `#1097` → `nameIndex 34 →` texto **606** de `#4919` — con cantidad **52**.
   Antes (copia original) ese hueco mostraba el objeto **2035** (texto **979**). El resto de huecos
   no cambia; sigue habiendo 112 huecos ocupados. Para comparar sin abrir el juego:
   ```sh
   PKP_ROMFS=C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs \
   "$PY" pkp.py --json save read --save <copia> --nombres
   ```
   (solo en tu terminal; no pegar nombres del juego en documentos ni en el repo).
5. **Firma** (la hace el asistente/Edu, no yo): captura de la bolsa con el hueco 13 y anotación en
   `docs/PRUEBAS-DE-EDU.md` / fila 10, con fecha y la frase de Edu (p. ej. «la bolsa muestra el
   objeto 2036 en el hueco 13, cantidad 52; el 2035 ya no está»). Hasta esa firma la fila sigue 🟡.
6. **Revertir**: `"$PY" pkp.py --json save undo <backup> --yes` (el backup lo imprime el `--yes`)
   o copiar de nuevo el `CMNDAT.BIN` original (md5 `90d86e8b…`). **Cerrar el juego antes de cambiar
   el fichero**: no hay autoguardado fiable (gate humano).

## Si algo no sale

- Si Recompia no carga la copia recompuesta (no esperado: mismo tamaño, `roundtrip_ok true`,
  mismo contenido decodificado salvo 1 byte), restaurar el `CMNDAT.BIN` original y avisar; el
  fallo sería del flujo zlib del escritor, no de la migración (que se comprueba en frío con
  `verificar.py`).
- No hay trigger runtime: el juego **no** aplica `[[migrate_ids]]` al arrancar; la migración se
  hace antes, sobre la copia, con el CLI. Un `.pkmod` con solo `mod.toml` no se instala en `mods/`
  para esta demo (no se ha medido qué hace Modtopia con él).

Evidencia de todas las cifras: `informes/t_f15c9f6a/INFORME.md` y `informes/t_f15c9f6a/evidencia/`.
