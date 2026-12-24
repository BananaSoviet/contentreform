# Procedencia de `vendor/bc6h_enc/`

El codificador BC6H del kit es una biblioteca C++ de un solo fichero cabecera, de
terceros, congelada aquí para que `[[edit_image]]` pueda tocar texturas BC6H
(`0x65`) sin meter código nativo en el wheel de Python.

## Origen

| dato | valor |
|---|---|
| proyecto | `bc6h_enc` — https://github.com/0xc0de/bc6h_enc |
| autor | Alexander Samusev (0xc0de); el código parte de `BC6HBC7.cpp` de DirectXTex |
| confirmación | commit `59947031122606cc9926d598454e7e3e9c316e2b` (2024-08-30), rama `master`, consultado el 21-dic-2026 con la API de GitHub |
| licencia | MIT (texto íntegro en `vendor/bc6h_enc/LICENSE`, copyright 2022 Alexander Samusev) |
| `bc6h_enc.h` | 115.905 B en este árbol; sha256 `01b3f1467a06ad7caced9b398a1396b909d5fc07a623fdf31a69d88352470759` |
| `bc6h_enc.h` sin CR | sha256 `43fdc8b6b9e13d700298781e389665d62b9043c34d25df93ede82f8940f03c6d`, idéntico al `master` de `https://raw.githubusercontent.com/0xc0de/bc6h_enc/master/bc6h_enc.h` descargado hoy: la única diferencia es el fin de línea CRLF de Windows |
| `LICENSE` | 1.095 B, sha256 `a08a5d4aff2d85028813580d5b2079367fc69529fe2ebd90c99baf71d2656acd` |

No se ha modificado una línea de `bc6h_enc.h`. Si se actualiza, se sustituye el
fichero entero y se anota aquí el sha nuevo y el commit del que sale.

## Lo que sí es de este repositorio

`harness.cpp` (2.520 B, sha256
`c6843328b1a5c19eacc43b750c4afa2600f2219ead0d0b98d41bfb63e3dc6d67`) es el
programa de línea de órdenes que llama a la biblioteca:
`harness enc <rgba_float_in> <bc6h_out>` y `harness dec <bc6h_in> <rgba_float_out>`.
Lo compila `tools/bc6h_enc/compile.bat` con MSVC (`cl /nologo /O2 /std:c++17 /EHsc /Brepro`)
a `build/bc6h_enc/harness.exe`, fuera del control de versiones: **el binario no
viaja en el repositorio ni en el wheel**. `pkp` lo busca en esa ruta o en la
variable `PKP_BC6H_HELPER`.

## Cómo se comprueba que el helper es el bueno

No se fija un sha256 del ejecutable: dos compilaciones con versiones distintas
de MSVC dan binarios distintos aunque el código sea el mismo. En su lugar el
módulo `pokopia/textures_bc6h.py` ejecuta sobre él un **conocido-vector** (KAT)
de 16 B, sintético y sin bytes del juego, la primera vez que lo usa:

* entrada: bloque 4×4 con `rgba = ((x+y)/8, (x+y)/8, 0.5, 1.0)`;
* `enc` debe devolver exactamente `1e488039c51a538e3b2d71f366cc8001`;
* `dec` de ese bloque debe quedar a 0,15 o menos del de entrada (medido: 0,1055);
* un plano 127/255 debe decodificar a ~0,498.

Si el binario falta, falla o no supera el KAT, `textures_bc6h.available()` es
`False` y `edit_image` sobre BC6H se niega con el motivo. Evidencia de la
compilación reproducible (`/Brepro`: dos compilaciones seguidas -> mismo sha
`c72c9b41a5d7aafc6b82d1a184464c33f1914d20151d34601a7c38f2e83f7e72`),
del KAT y de `status()` en `informes/t_e2e9b03f/evidencia/bc6h-helper.txt`.

## Lo que no es

No es código de PokoHex (GPL-3.0) ni de Eden/yuzu: la licencia MIT de `bc6h_enc`
es compatible con el GPL-3.0-or-later del kit y se conserva junto al fichero.
