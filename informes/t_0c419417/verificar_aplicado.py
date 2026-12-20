#!/usr/bin/env python3
"""Comprueba el banco único APLICADO sobre copia (pristino vs copia_apply).

Mide lo que verá Edu en frío:
- #1097 filas 54 (disco), 61 (hueco 2), 63 (hueco 0), 64 (hueco 1): nameIndex.
- #4919: hueco 0 -> «Baya de prueba», hueco 1 -> «Baya de prueba 2»,
  hueco 2 -> su nombre pristino + « ♪» (4 B extra) en los slots 0/2/3/5; slots 1/4 intactos.
- invariante de punteros de #4919 contra el modelo del juego (PokoHex):
  cada int32 de la fila r apunta al inicio del chunk 6*(r-1)+j.
- #537 fila 75 y #23 filas 619/620 = las dos versiones del disco.
No imprime texto del juego ajeno: las cadenas que no son propias se resumen por longitud.
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys

KIT = "C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import read_container, unpack_entry  # noqa: E402

PRISTINO = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
APLICADO = "C:/Users/eduar/AppData/Local/hermes/kanban/boards/pokopia-mods/workspaces/t_0c419417/copia_apply"
PROPIOS = {b"Baya de prueba", b"Bayas de prueba", b"Baya de prueba 2",
           b"Bayas de prueba 2", b"Descripci\xc3\xb3n de prueba",
           b"Descripci\xc3\xb3n de prueba 2", b""}


def ver(b: bytes) -> str:
    if b in PROPIOS:
        return repr(b.decode("utf-8"))
    return "<ajeno %d B sha %s>" % (len(b), hashlib.sha256(b).hexdigest()[:12])


def leer(d, tabla):
    ents, datos = read_container(os.path.join(d, "LI_C0_R.IDX"),
                                 os.path.join(d, "LD_C0_R.BIN"))
    return unpack_entry(datos, ents[tabla], index=tabla)


def slots_por_puntero(blob, r):
    campo = 64 + 32 * r
    ints = struct.unpack_from("<6i", blob, campo)
    out = []
    for j in range(6):
        p = campo + 4 * j + ints[j]
        fin = blob.find(b"\x00", p)
        out.append(blob[p:fin])
    return out


def invariante_punteros(blob):
    # pool de chunks NUL-delimitados desde pool_start (medido: 128070)
    pool_start = 128070
    inicios = [pool_start]
    for i in range(pool_start, len(blob)):
        if blob[i] == 0 and i + 1 < len(blob):
            inicios.append(i + 1)
    ok = 0
    total = 0
    for r in range(1, 4000):
        campo = 64 + 32 * r
        ints = struct.unpack_from("<6i", blob, campo)
        for j in range(6):
            total += 1
            p = campo + 4 * j + ints[j]
            k = 6 * (r - 1) + j
            if k < len(inicios) and p == inicios[k]:
                ok += 1
    return ok, total


def main() -> int:
    fallos = 0
    b19_p, b19_a = leer(PRISTINO, 4919), leer(APLICADO, 4919)
    it_p, it_a = leer(PRISTINO, 1097), leer(APLICADO, 1097)
    ni_p = {f: struct.unpack_from("<H", it_p, 64 + f * 56 + 34)[0] for f in (54, 61, 63, 64)}
    ni_a = {f: struct.unpack_from("<H", it_a, 64 + f * 56 + 34)[0] for f in (54, 61, 63, 64)}
    print("nameIndex #1097 pristino:", ni_p)
    print("nameIndex #1097 aplicado:", ni_a)
    ok = ni_a[54] == 158 and ni_a[61] == ni_p[61] and ni_a[63] == 2963 and ni_a[64] == 2962
    print("nameIndex esperados (54=158, 63=2963, 64=2962, 61 sin tocar): %s"
          % ("OK" if ok else "FALLO"))
    fallos += 0 if ok else 1

    print("#4919 pristino %d B, aplicado %d B (delta %+d)"
          % (len(b19_p), len(b19_a), len(b19_a) - len(b19_p)))

    exp0 = [b"Baya de prueba", b"", b"Bayas de prueba", b"Baya de prueba", b"", b"Bayas de prueba"]
    exp1 = [b"Baya de prueba 2", b"", b"Bayas de prueba 2", b"Baya de prueba 2", b"",
            b"Bayas de prueba 2"]
    for etiqueta, fila, exp in (("hueco 0 (fila 63)", ni_a[63], exp0),
                                 ("hueco 1 (fila 64)", ni_a[64], exp1)):
        leidos = slots_por_puntero(b19_a, fila)
        print("%s -> registro %d -> %s" % (etiqueta, fila, [ver(x) for x in leidos]))
        ok = leidos == exp
        print("  predicción literal: %s" % ("OK" if ok else "FALLO"))
        fallos += 0 if ok else 1

    fila2 = ni_a[61]
    le_p = slots_por_puntero(b19_p, fila2)
    le_a = slots_por_puntero(b19_a, fila2)
    suf = b" \xe2\x99\xaa"  # espacio + U+266A en UTF-8
    res = []
    for j, (a, b) in enumerate(zip(le_p, le_a)):
        if j in (0, 2, 3, 5):
            res.append(b == a + suf)
        else:
            res.append(a == b and j in (1, 4))
    print("hueco 2 (fila 61) registro %d: slots 0/2/3/5 = pristino + ' ♪' (4 B), slots 1/4 iguales: %s"
          % (fila2, "OK" if all(res) else "FALLO"))
    print("  longitudes pristino/aplicado: %s -> %s"
          % ([len(x) for x in le_p], [len(x) for x in le_a]))
    print("  contenido por slot (solo propio o resumen): %s"
          % [(ver(x) if x in PROPIOS else "<ajeno> + %d B" % (len(x) - len(le_p[j])))
             for j, x in enumerate(le_a)])
    fallos += 0 if all(res) else 1

    okp, totp = invariante_punteros(b19_a)
    print("#4919 aplicado: punteros al inicio del chunk 6*(r-1)+j: %d/%d" % (okp, totp))
    fallos += 0 if okp == totp == 23994 else 1

    b537 = leer(APLICADO, 537)
    b23 = leer(APLICADO, 23)
    r537 = b537[64 + 75 * 24:64 + 76 * 24].hex()
    r619 = b23[64 + 619 * 12:64 + 620 * 12].hex()
    r620 = b23[64 + 620 * 12:64 + 621 * 12].hex()
    print("#537[75] = %s (esperado 6b026c0200006b026c0200006b026c020000020000000000)"
          % r537)
    print("#23[619] = %s (esperado 01eeffc0d500000000010000)" % r619)
    print("#23[620] = %s (esperado 02eeffc0da00000000010000)" % r620)
    ok = (r537 == "6b026c0200006b026c0200006b026c020000020000000000"
          and r619 == "01eeffc0d500000000010000" and r620 == "02eeffc0da00000000010000")
    print("celdas H0 (2 versiones): %s" % ("OK" if ok else "FALLO"))
    fallos += 0 if ok else 1

    # #1097 fila 54 = clon de la 2283: +34 nameIndex 158, +38 19206, +39 75
    fila54 = it_a[64 + 54 * 56:64 + 55 * 56]
    ni54 = struct.unpack_from("<H", fila54, 34)[0]
    ord54 = struct.unpack_from("<H", fila54, 38)[0]
    u8_54 = fila54[39]
    print("#1097 fila 54: nameIndex=%d +38=%d +39=%d" % (ni54, ord54, u8_54))
    fallos += 0 if (ni54, ord54, u8_54) == (158, 19206, 75) else 1

    print("RESULTADO: %s (%d fallo(s))" % ("OK" if fallos == 0 else "FALLO", fallos))
    return 0 if fallos == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
