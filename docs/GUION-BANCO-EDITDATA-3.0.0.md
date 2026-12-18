# Guion de banco — `EditData` en 3.0.0 (Recompia 0.25.5)

1. Comando: desde `C:/Proyectos/dev/contentreform-kit`, `python pkp.py mod try ejemplos/editdata-nombre-es` (ya ejecutado el 18-dic: el mod está en `C:/games/switch2/Recompia-0.25.5/mods/`). Para solo mirar: añade `--seco`.
2. Ventana: abre `C:/games/switch2/Recompia-0.25.5/Recompia.exe`; si pide **Set up**, pulsa y espera (el 15-dic el setup quedó en el preflight y no hay `pkp.exe`); luego **Play** y entra en tu partida de un jugador (`save/account/7e1dc468…/G00`, hueco 0 = id 63).
3. Mira: **Bolsa → hueco 0**; el nombre tiene que decir **«Baya de prueba»** (plural **«Bayas de prueba»**). Antes del mod decía el nombre original del objeto 63.
4. Revertir: `python pkp.py mod uninstall editdata-nombre-es --recompia C:/games/switch2/Recompia-0.25.5` (el `.pkmod` pasa a `mods/_retirados/` y sale de `mods/modtopia.toml`); reinicia y el nombre original vuelve.
