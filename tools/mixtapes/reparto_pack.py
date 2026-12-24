"""Reparto de tesoros H3 para el builder: entrada (#69) y retirada de discos.

Lógica pura sobre el `Inventario` (mediciones de `pokopia/reparto.py`):

  * **Entrada**: cada disco nuevo se mete en TODOS los grupos medidos de #69
    (8 en 3.0.0: 0x0009, 0x0100..0x0500, 0x0C00, 0x1100) con una fila por
    grupo y la forma medida de las celdas vanilla (`a=1, b=0xFFFF, c=0xFFFF,
    d=10, e=0, item=fila de #1097`). Se usan casillas vacías de #69 (223 en
    3.0.0; 8 por disco → hasta 27 discos, más que el tope de 25 pistas).
    Por qué todos los grupos: el juego elige grupo/zona y la semántica de
    `grupo` es **[H]**; una fila por grupo cubre cualquier elección sin
    duplicar el disco en un mismo grupo. Coste: 8 filas por disco.
  * **Retirada (P2 criterio 1, >10 discos)**: cada disco retirado se vacía
    en #69 (sus filas pasan a la casilla vacía medida: `item=0, a=0,
    b=c=0xFFFF, d=0, e=0, grupo=0x0A00`). Nunca se tocan los 10 estáticos
    (se rechazan) ni sus filas de #1097. Tope: nº de canciones que se
    insertan (suma de versiones de los discos nuevos).
  * **#1227**: no se toca. `#1227` es donde se midieron los sets de los 10
    estáticos y los 70 sets de disco, pero la tarjeta H3 corrige que el
    reparto que se edita es `#69`; si en partida se comprueba que
    `Drops::Roll` sigue mirando `#1227`, la retirada de allí sería un paso
    posterior (§6 del informe H3).
"""
from __future__ import annotations

from pokopia import reparto

MAX_DISCOS = 25


def validar_retirada(inv, retirar, canciones):
    """Devuelve la lista de errores de `retirar` (filas de #1097 vanilla)."""
    errs = []
    try:
        filas = [int(r) for r in (retirar or ())]
    except (TypeError, ValueError):
        return ["retirar: se esperaban filas (números enteros) de discos vanilla"]
    if len(set(filas)) != len(filas):
        errs.append("retirar: hay discos repetidos (%s)" % filas)
    por_fila = {d.row: d for d in inv.discos}
    for r in filas:
        d = por_fila.get(r)
        if d is None:
            errs.append("retirar: %d no es una fila de disco vanilla de #1097" % r)
            continue
        if d.estatico:
            errs.append("retirar: %d es uno de los 10 discos estáticos de la balda y no se "
                        "puede quitar (P2 criterio 2)" % r)
            continue
        if not d.grupos_69:
            errs.append("retirar: %d no tiene filas en #69 que vaciar" % r)
    if len(filas) > canciones:
        errs.append("retirar: %d disco(s) > %d canción(es) insertada(s): el tope de P2 "
                    "es el nº de canciones que se insertan" % (len(filas), canciones))
    return errs


def planificar_entrada(inv, n_discos):
    """Devuelve `(grupos, filas_libres_por_disco)` para `n_discos` nuevos.

    `filas_libres_por_disco[i]` es la lista de filas de #69 (una por grupo)
    que ocupará el disco i. Lanza ValueError si no hay casillas suficientes.
    """
    grupos = inv.grupos_69()
    if not grupos:
        raise ValueError("el dump no tiene grupos medidos en #69")
    libres = inv.celdas_vacias_69()
    necesarias = len(grupos) * n_discos
    if necesarias > len(libres):
        raise ValueError("no hay casillas libres en #69: %d y hacen falta %d "
                         "(%d discos × %d grupos)" % (len(libres), necesarias,
                                                      n_discos, len(grupos)))
    return grupos, [libres[i * len(grupos):(i + 1) * len(grupos)]
                    for i in range(n_discos)]


def ediciones_entrada(inv, fila_disco, filas_grupos, grupos):
    """Ediciones para meter un disco nuevo: lista de dicts con row/expect/value/why."""
    if len(filas_grupos) != len(grupos):
        raise ValueError("filas de #69 (%d) != grupos (%d)"
                         % (len(filas_grupos), len(grupos)))
    if int(fila_disco) <= 0:
        raise ValueError("fila de disco %r inválida: #69 usa item=0 como casilla vacía"
                         % (fila_disco,))
    por_fila = {c.row: c for c in inv.celdas_69}
    out = []
    for row, g in zip(filas_grupos, grupos):
        c = por_fila.get(row)
        if c is None or c.pack() != reparto.CELDA_VACIA:
            raise ValueError("la fila %d de #69 no está vacía" % row)
        out.append({"tabla": reparto.GRUPOS, "row": row,
                    "expect": reparto.CELDA_VACIA.hex(),
                    "value": reparto.celda_disco(fila_disco, g).hex(),
                    "why": ("entrada del disco nuevo (fila %d de #1097) en el grupo 0x%04X "
                            "de #69 con la forma medida de las celdas vanilla: item=%d, "
                            "a=1, b=0xFFFF, c=0xFFFF, d=10, e=0, grupo=0x%04X"
                            % (fila_disco, g, fila_disco, g)),
                    "confidence": "inference",
                    "grupo": g})
    return out


def ediciones_retirada(inv, retirar):
    """Ediciones para vaciar en #69 cada disco retirado (fila de #1097)."""
    out = []
    for r in retirar:
        celdas = reparto.celdas_de_item(inv.celdas_69, int(r))
        if not celdas:
            raise ValueError("el disco %d no tiene celdas en #69 que vaciar" % r)
        for c in sorted(celdas, key=lambda x: x.row):
            out.append({"tabla": reparto.GRUPOS, "row": c.row,
                        "expect": c.pack().hex(),
                        "value": reparto.CELDA_VACIA.hex(),
                        "why": ("retirada P2 criterio 1: fila %d de #69 del disco %d "
                                "(grupo 0x%04X) pasa a la casilla vacía medida "
                                "(item=0, a=0, b=c=0xFFFF, d=0, e=0, grupo=0x0A00)"
                                % (c.row, r, c.grupo)),
                        "confidence": "inference",
                        "grupo": c.grupo})
    return out


def tabla_antes_despues(inv, entrada, retirada):
    """Resumen verificable: celdas con item antes y después (simulado)."""
    antes = sum(1 for c in inv.celdas_69 if c.item)
    vacias = sum(1 for c in inv.celdas_69 if c.pack() == reparto.CELDA_VACIA)
    retiradas = sum(1 for e in retirada if e["value"] == reparto.CELDA_VACIA.hex())
    return {"celdas_69_con_item_antes": antes,
            "celdas_69_vacias_antes": vacias,
            "entrada_celdas": len(entrada),
            "retirada_celdas": retiradas,
            "celdas_69_con_item_despues": antes + len(entrada) - retiradas,
            "celdas_69_vacias_despues": vacias - len(entrada) + retiradas}
