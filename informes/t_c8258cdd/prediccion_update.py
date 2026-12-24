"""Prediccion paso a paso del runtime de Update para la demo `demo-update-zona`.

Usa el plan real que viaja en el `.pkmod` (`update_plan.txt`) y lo pasa por el
binario C de la logica pura (`build/runtime/update_runtime_sim.exe`), que es el
mismo codigo que el `mod.dll` del paquete sin el host de Modtopia. Compara
paso a paso con la prediccion en Python (`pokopia.mod.update_runtime.simular`)
y la imprime.

Uso (desde la raiz del kit, con el Python 3.11 de la suite):
    PY=<python 3.11>
    $PY informes/t_c8258cdd/prediccion_update.py \
        build/t_c8258cdd/demo-update-zona-0.1.0.pkmod
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if RAIZ not in sys.path:
    sys.path.insert(0, RAIZ)

from pokopia.mod import load_mod                      # noqa: E402
from pokopia.mod import update_runtime as ur         # noqa: E402

SIM = os.path.join(RAIZ, "build", "runtime", "update_runtime_sim.exe")
DEMO = os.path.join(RAIZ, "ejemplos", "update-zona-3-0-0")
#: estados que recorre la partida del banco: zona 4 -> zona 12 -> (misma) -> 4.
#: El reloj va fijo a las 09:00 y el dia en 1: las reglas son OnLocationChange,
#: asi que solo la zona mueve la clave de su tasa.
ESTADOS = [("4", "09:00", "1"), ("12", "09:00", "1"),
           ("12", "09:00", "1"), ("4", "09:00", "1")]


def _plan_de_pkmod(ruta: str) -> str:
    with zipfile.ZipFile(ruta) as zf:
        return zf.read(ur.PLAN_NAME).decode("utf-8")


def _sim_c(plan: str) -> list[dict]:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False,
                                     encoding="utf-8", newline="\n") as fh:
        fh.write(plan)
        tmp = fh.name
    try:
        entrada = "".join("%s\t%s\t%s\n" % e for e in ESTADOS)
        res = subprocess.run([SIM, tmp], input=entrada, capture_output=True,
                             text=True, encoding="utf-8", timeout=60)
    finally:
        os.remove(tmp)
    assert res.returncode == 0, res.stderr
    pasos = []
    for bloque in res.stdout.strip().split("STATE ")[1:]:
        lineas = bloque.strip().split("\n")
        paso = {"activas": [], "evaluaciones": {}, "textos": {}}
        for linea in lineas[1:]:
            clave, _, valor = linea.partition(" ")
            if clave == "ACTIVE":
                paso["activas"] = [] if valor == "-" else valor.split(",")
            elif clave == "EVALS":
                for item in valor.split(";"):
                    rid, _, n = item.rpartition("=")
                    paso["evaluaciones"][rid] = int(n)
            elif clave == "SLOT":
                hueco, _, texto = valor.partition("=")
                paso["textos"][hueco] = None if texto == "-" else texto
        pasos.append(paso)
    return pasos


def main() -> int:
    ruta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        RAIZ, "build", "demo-update-zona", "demo-update-zona-0.1.0.pkmod")
    if not os.path.isfile(SIM):
        print("falta %s: compilalo con tools/update_runtime/build.py" % SIM)
        return 2
    plan = _plan_de_pkmod(ruta)
    en_c = _sim_c(plan)

    mod = load_mod(DEMO)
    runtime = ur.leer_runtime(mod.path)
    reglas = ur.reglas_de(mod, runtime)
    en_py = ur.simular(reglas, [{"area": a, "clock": c, "day": d}
                                for a, c, d in ESTADOS])
    for c, p in zip(en_c, en_py):
        assert c["activas"] == p["activas"], (c, p)
        assert c["evaluaciones"] == p["evaluaciones"], (c, p)
        assert c["textos"] == p["textos"], (c, p)

    print("plan : %s (sha256 del plan en el paquete: %s)"
          % (ur.PLAN_NAME, __import__("hashlib").sha256(plan.encode("utf-8")).hexdigest()))
    print("reglas: %d  huecos: %d  fuentes: %s"
          % (len(reglas), len({(r["name_index"], r["form"]) for r in reglas}),
             ", ".join("%s=%s" % kv for kv in sorted(runtime["source"].items()))))
    print("coincide C (update_runtime_sim.exe) con Python (update_runtime.simular): OK")
    print()
    for i, ((area, hora, dia), paso) in enumerate(zip(ESTADOS, en_c), 1):
        print("paso %d  zona=%s hora=%s dia=%s" % (i, area, hora, dia))
        print("  reglas activas : %s" % (", ".join(paso["activas"]) or "(ninguna)"))
        print("  evaluaciones   : %s" % ", ".join(
            "%s=%d" % kv for kv in sorted(paso["evaluaciones"].items())))
        for hueco in ("2963.0", "2963.2", "2963.3", "2963.5"):
            visto = paso["textos"].get(hueco)
            print("  nombre %s : %s" % (hueco, ("«%s»" % visto) if visto else "(sin regla activa: queda el del paquete)"))
    print()
    print("PREDICCION:")
    print("  paso 1: al cargar, zona 4 -> la regla de zona=4 casa para los 4 slots;")
    print("          el hueco dice «Baya de prueba» / «Bayas de prueba» (el payload ya los trae).")
    print("  paso 2: al entrar en la zona 12 -> OnLocationChange cambia la clave: se reevalua")
    print("          (evaluaciones 1->2), la regla de zona=12 pasa a activa y el runtime")
    print("          reescribe los 4 huecos a «Baya de noche» / «Bayas de noche».")
    print("  paso 3: sin cambio de zona no hay reevaluacion (mismas evaluaciones).")
    print("  paso 4: al volver a la zona 4 -> reevalua (2->3) y vuelve a «Baya de prueba» / «Bayas de prueba».")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
