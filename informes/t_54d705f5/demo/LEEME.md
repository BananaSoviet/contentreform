# Isla Ensueño con semilla y tema propios

Este mod hace que la Isla Ensueño se genere con la semilla y el tema (el peluche) que tú elijas.
El resto de la isla lo sigue construyendo el juego con su propio generador: el mod sólo cambia los dos
valores antes de que empiece.

## Ajustes

- **Semilla de la isla** (0 a 4294967295): la semilla del generador. Dos valores distintos dan dos
  islas distintas. Con 0, el mod no toca la semilla y el juego usa la que le toca a ese momento.
- **Peluche del tema**: el peluche cuyo tema se usa.
  1565 Eevee · 1564 Pikachu · 1270 Clefairy · 1689 Arcanine · 1682 Dragonite · 1508 sustituto ·
  1506 Ditto · 540 Starmie · 2497 Butterfree.
  Los peluches de Ditto y de sustituto eligen tema al azar con la semilla; los demás tienen su tema fijo.

## Instalación

1. Copia el archivo `.pkmod` en la carpeta `mods` del juego y actívalo en el menú Mods del lanzador.
   La primera vez el lanzador pedirá permiso para ejecutar el código del mod.
2. En el lanzador, pulsa **Set up** una vez (tarda unos minutos: recompila el juego con el punto de
   enganche del mod). Si cambias o añades mods con código, repite Set up.
3. Arranca el juego y pide el viaje a la Isla Ensueño con el peluche que hayas elegido.

## Cómo saber que funciona

En el registro del lanzador aparece al pedir la isla una línea del mod:

    isla_generar: R=… semilla=1 (ok) tema=1565 (ok)

y la isla que sale es la del generador con esa semilla (si cambias la semilla y vuelves a pedirla ese
mismo día, sale otra distinta).

## Notas

- El contenido propio del mod (objetos, textos) va en la carpeta `payload` y se aplica como cualquier
  otro mod de datos: no necesita el Set up.
- No modifica tu partida ni los archivos del juego.
