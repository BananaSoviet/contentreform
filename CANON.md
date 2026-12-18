# ContentReForm — canon

ContentReForm es el kit para hacer mods de **datos** de Pokémon Pokopia: lee el contenedor del juego
(`LD_C0_R.BIN` + `LI_C0_R.IDX`, formato KTGL), lo reempaqueta idéntico byte a byte y convierte tus
cambios en un mod declarativo (`mod.toml`) empaquetado como `.pkmod`.

## Norte

El norte no es ContentReForm: es un **ecosistema de mods maduro para Pokopia**, con todas las piezas
que tienen los ecosistemas populares —loader (Recompia), catálogo (Modtopia), herramientas, comunidad—
y sin reinventar ninguna. ContentReForm es **una pieza**: la de mods de datos, la que faltaba.

## 1.0 de ContentReForm (cuatro verbos)

1. Hacer un mod de datos.
2. Empaquetarlo.
3. Distribuirlo.
4. Que otro lo haga.

**Mapa de la 1.0:** paridad capacidad a capacidad con Content Patcher (Stardew Valley), en 14 filas.
Una fila es ✅ cuando un modder la usa y se ve en Recompia. La paridad es el mapa, no la meta.

## Reglas

- Ninguna idea de mod se ejecuta sin investigación y aprobación previas. Los ejemplos son tests de
  aceptación, nunca diseño.
- El dump es de solo lectura; el juego se enciende y apaga con permiso.
- Nada por fe: cada cifra va con la orden que la produce.
- No reinventar: si la comunidad ya lo tiene, se usa y se cita.
- Una sola forma por cosa. Sin dependencias nuevas sin justificar.
- Los datos del juego nunca entran en el repo.
- Base del juego: **3.0.0** (dump `nup_dump`; 2.0.1a es runtime de compatibilidad).

## Dónde mirar

- `ESTADO.md` — único estado del proyecto. Se reescribe entero al cerrar; nunca se añade al final.
- `LECCIONES.md` — lo que ya costó caro, una línea por lección. Se lee antes de trabajar.
- `docs/MOD-FORMAT.md` — formato de `mod.toml` y del paquete `.pkmod`.
- `docs/QUICKSTART.md` — el camino de 30 segundos.
- `docs/PRUEBAS-DE-EDU.md` — qué se ha visto funcionar en el juego y cuándo.
