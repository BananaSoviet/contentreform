#!/usr/bin/env python3
"""parche.py - aplica y revierte parches de bytes sobre una COPIA del binario.

Reglas que el script hace cumplir por si mismo (no dependen de que uno se acuerde):

  * el original no se toca: `aplicar` exige `--origen` y `--copia` distintos, y comprueba
    que el sha256 del origen es el mismo antes y despues de trabajar;
  * cada modificacion declara los bytes que espera encontrar (`esperado`). Si no coinciden,
    aborta sin escribir: asi un parche aplicado dos veces no corrompe nada y un binario
    distinto no se parchea por error;
  * reverte es quirurgica: reescribe solo los rangos tocados con los bytes del origen y
    despues exige que el sha256 de la copia sea exactamente el del origen;
  * queda un `*.parche.json` al lado de la copia con hashes y bytes de antes y despues.

Formato del fichero de parche (JSON) — cada modificacion se situa por `rva` (preferido,
independiente de la base de carga) o por `va` absoluta:

    {
      "nombre": "abi-2",
      "objetivo": "nxw_game_abi",
      "modificaciones": [
        {"rva": "0x179fc990",
         "esperado": "0100000000000000",
         "nuevo":    "0200000000000000",
         "motivo":   "prueba de concepto: la comprobacion de ABI debe rechazar el DLL"}
      ]
    }

Uso:
    python tools/parcheo/parche.py aplicar  --origen <orig> --copia <copia> --spec <json>
    python tools/parcheo/parche.py revertir --origen <orig> --copia <copia>
    python tools/parcheo/parche.py estado   --origen <orig> --copia <copia> --spec <json>
    ... --seco    (no escribe, solo dice que haria)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pe_leer import abrir  # noqa: E402


def sha256(ruta: str, bloque: int = 8 << 20) -> str:
    h = hashlib.sha256()
    with open(ruta, "rb") as fh:
        while True:
            trozo = fh.read(bloque)
            if not trozo:
                break
            h.update(trozo)
    return h.hexdigest()


def leer_spec(ruta: str) -> dict:
    with open(ruta, encoding="utf-8") as fh:
        spec = json.load(fh)
    if "modificaciones" not in spec or not spec["modificaciones"]:
        raise SystemExit(f"{ruta}: el parche no declara modificaciones")
    for i, m in enumerate(spec["modificaciones"]):
        if ("rva" in m) == ("va" in m):
            raise SystemExit(f"{ruta}: la modificacion {i} debe traer 'rva' o 'va', no ambos")
        for campo in ("esperado", "nuevo"):
            if campo not in m:
                raise SystemExit(f"{ruta}: la modificacion {i} no trae '{campo}'")
        if len(m["esperado"]) != len(m["nuevo"]):
            raise SystemExit(f"{ruta}: la modificacion {i} cambia de longitud")
        if len(m["esperado"]) % 2:
            raise SystemExit(f"{ruta}: la modificacion {i} no esta en bytes")
    return spec


def _entero(valor) -> int:
    return int(valor, 0) if isinstance(valor, str) else int(valor)


def resolver(spec: dict, dll: str) -> list[dict]:
    """RVA/VA -> offset de fichero, con la posicion ya resuelta."""
    pe = abrir(dll, con_entropia=False)
    salida = []
    for m in spec["modificaciones"]:
        if "rva" in m:
            rva, va = _entero(m["rva"]), None
            off = pe.rva_a_offset(rva)
        else:
            va = _entero(m["va"])
            off = pe.va_a_offset(va)
            rva = va - pe.image_base if va >= pe.image_base else va
        if off is None:
            situacion = f"RVA {rva:#x}" if "rva" in m else f"VA {va:#x}"
            raise SystemExit(f"{situacion} sin respaldo en el fichero de {dll}")
        nuevo = bytes.fromhex(m["nuevo"])
        salida.append({"rva": rva, "va": pe.va_de_rva(rva), "offset": off,
                       "esperado": bytes.fromhex(m["esperado"]),
                       "nuevo": nuevo, "motivo": m.get("motivo", "")})
    return salida


def _leer(ruta: str, off: int, n: int) -> bytes:
    with open(ruta, "rb") as fh:
        fh.seek(off)
        return fh.read(n)


def _escribir(ruta: str, off: int, datos: bytes) -> None:
    with open(ruta, "r+b") as fh:
        fh.seek(off)
        fh.write(datos)
        fh.flush()
        os.fsync(fh.fileno())


def aplicar(origen: str, copia: str, spec_ruta: str, seco: bool, forzar: bool) -> int:
    if os.path.abspath(origen) == os.path.abspath(copia):
        raise SystemExit("--origen y --copia son el mismo fichero: no se parchea el original")
    spec = leer_spec(spec_ruta)
    if not os.path.exists(copia):
        if seco:
            print(f"[seco] copiaria {origen} -> {copia}")
        else:
            shutil.copyfile(origen, copia)
            print(f"copia creada: {copia}")
    elif forzar:
        if not seco:
            shutil.copyfile(origen, copia)
            print(f"copia rehecha desde el origen: {copia}")
    hash_origen_antes = sha256(origen)
    hash_copia = sha256(copia)
    cambios = resolver(spec, copia)

    print(f"origen : {origen}")
    print(f"copia  : {copia}")
    print(f"sha256 origen: {hash_origen_antes}")
    print(f"sha256 copia : {hash_copia}")
    if hash_copia != hash_origen_antes:
        print("AVISO: la copia no coincide con el origen; se compara byte a byte antes de tocar")

    pendientes, ya = [], []
    for c in cambios:
        actual = _leer(copia, c["offset"], len(c["nuevo"]))
        estado = ("ya aplicado" if actual == c["nuevo"] else
                  "listo para aplicar" if actual == c["esperado"] else "NO COINCIDE")
        print(f"  VA {c['va']:#x} (RVA {c['rva']:#x}) offset {c['offset']:#x} "
              f"({len(c['nuevo'])} B): {estado}"
              f"{'' if estado == 'ya aplicado' else '  ' + actual.hex()}")
        if estado == "NO COINCIDE":
            print(f"    esperado {c['esperado'].hex()} / encontrado {actual.hex()}")
            return 3
        (ya if estado == "ya aplicado" else pendientes).append(c)

    if not pendientes:
        print("nada que hacer: el parche ya estaba aplicado")
        return 0
    if seco:
        print(f"[seco] aplicaria {len(pendientes)} modificacion(es)")
        return 0

    for c in pendientes:
        _escribir(copia, c["offset"], c["nuevo"])
    hash_copia_despues = sha256(copia)
    hash_origen_despues = sha256(origen)
    print(f"sha256 copia despues : {hash_copia_despues}")
    print(f"sha256 origen despues: {hash_origen_despues}")
    if hash_origen_despues != hash_origen_antes:
        raise SystemExit("EL ORIGINAL HA CAMBIADO: no deberia poder pasar, revisa el disco")

    registro = {
        "parche": spec.get("nombre", os.path.basename(spec_ruta)),
        "objetivo": spec.get("objetivo", ""),
        "origen": os.path.abspath(origen),
        "copia": os.path.abspath(copia),
        "sha256_origen": hash_origen_antes,
        "sha256_copia_antes": hash_copia,
        "sha256_copia_despues": hash_copia_despues,
        "modificaciones": [
            {"rva": c["rva"], "va": c["va"], "offset": c["offset"],
             "antes": c["esperado"].hex(),
             "despues": c["nuevo"].hex(), "motivo": c["motivo"]}
            for c in cambios
        ],
    }
    ruta_reg = copia + ".parche.json"
    anterior = []
    if os.path.exists(ruta_reg):
        with open(ruta_reg, encoding="utf-8") as fh:
            anterior = json.load(fh).get("historial", [])
    registro["historial"] = anterior + [{
        "sha256_copia": hash_copia, "sha256_copia_despues": hash_copia_despues,
        "modificaciones": len(cambios),
    }]
    with open(ruta_reg, "w", encoding="utf-8") as fh:
        json.dump(registro, fh, ensure_ascii=False, indent=1)
    print(f"registro: {ruta_reg}")
    return 0


def revertir(origen: str, copia: str, seco: bool) -> int:
    if os.path.abspath(origen) == os.path.abspath(copia):
        raise SystemExit("--origen y --copia son el mismo fichero")
    ruta_reg = copia + ".parche.json"
    if not os.path.exists(copia):
        raise SystemExit(f"no existe la copia {copia}")
    if not os.path.exists(ruta_reg):
        raise SystemExit(f"no hay registro de parche ({ruta_reg}): rehaz la copia desde el origen")
    with open(ruta_reg, encoding="utf-8") as fh:
        registro = json.load(fh)
    hash_origen = sha256(origen)
    hash_copia = sha256(copia)
    print(f"sha256 origen: {hash_origen}")
    print(f"sha256 copia : {hash_copia}")
    if hash_copia == hash_origen:
        print("la copia ya es identica al origen: nada que revertir")
        return 0
    for m in registro["modificaciones"]:
        original = _leer(origen, m["offset"], len(m["antes"]) // 2)
        print(f"  restaurando VA {m['va']:#x} offset {m['offset']:#x} "
              f"-> {original.hex()}")
        if not seco:
            _escribir(copia, m["offset"], original)
    if seco:
        print("[seco] revertiria los rangos de arriba")
        return 0
    hash_final = sha256(copia)
    print(f"sha256 copia tras revertir: {hash_final}")
    if hash_final != hash_origen:
        print("ERROR: la copia no ha vuelto a ser identica al origen")
        return 4
    print("revertido: copia identica al origen byte a byte")
    os.remove(ruta_reg)
    return 0


def estado(origen: str, copia: str, spec_ruta: str) -> int:
    spec = leer_spec(spec_ruta)
    cambios = resolver(spec, copia)
    print(f"origen: {sha256(origen)}")
    print(f"copia : {sha256(copia)}")
    for c in cambios:
        actual = _leer(copia, c["offset"], len(c["nuevo"]))
        estado_txt = ("aplicado" if actual == c["nuevo"] else
                      "sin aplicar" if actual == c["esperado"] else "desconocido")
        print(f"  VA {c['va']:#x} (RVA {c['rva']:#x}): {estado_txt} ({actual.hex()})")
    return 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Parcheo reversible sobre una copia.")
    ap.add_argument("accion", choices=("aplicar", "revertir", "estado"))
    ap.add_argument("--origen", required=True, help="el binario intacto (nunca se escribe)")
    ap.add_argument("--copia", required=True, help="la copia sobre la que se trabaja")
    ap.add_argument("--spec", help="fichero JSON del parche (aplicar/estado)")
    ap.add_argument("--seco", action="store_true", help="no escribe nada")
    ap.add_argument("--forzar", action="store_true", help="rehace la copia desde el origen")
    a = ap.parse_args(argv)
    if a.accion in ("aplicar", "estado") and not a.spec:
        print("--spec es obligatorio para aplicar/estado", file=sys.stderr)
        return 2
    if a.accion == "aplicar":
        return aplicar(a.origen, a.copia, a.spec, a.seco, a.forzar)
    if a.accion == "revertir":
        return revertir(a.origen, a.copia, a.seco)
    return estado(a.origen, a.copia, a.spec)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
