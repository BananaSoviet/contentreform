"""Runtime de `Update`: las condiciones `when` reevaluadas en partida.

El kit ya valida `update` (`when.UPDATE_RATES`) y lo memoiza en
`when.evaluate(mod, view, state, cache)` (`when.update_key`: un parche conserva
su veredicto hasta que cambia en `state` la clave de su tasa: `day`, `location`
o `time`). Lo que no habia era quien reevalue en el juego:

* Recompia compone el RomFS **una sola vez al montar** (`runtime` de Recompia,
  `src/services/fs_romfs.cpp`: `make_layout` + `overlay`), asi que un `.pkmod`
  de datos no puede cambiar a mitad de partida;
* Modtopia 0.12.3 (el que trae la instalacion) da a un **mod de codigo** los
  eventos `SaveLoaded`/`SaveWritten`/`AreaEntered`/`FrameStart`, lectura y
  escritura de la memoria del juego (`mem_read`/`mem_write`), llamadas a
  funciones mapeadas (`call_guest`) y dibujo/aviso (`draw_text`/`notify`).

La via minima: el `.pkmod` lleva el componente `update_runtime` (compilado
desde `tools/update_runtime/update_runtime.c` hacia `bin/windows-x64/mod.dll`,
que es lo que Modtopia carga) y un `update_plan.txt` con las reglas. Cada
regla sale de un `[[text]]` del mod sobre la tabla de nombres `#4919` que
declara `when` + `update`:

* el id de texto es la fila de nombres + 3 (`tables.shift_text_records`, canon
  18 §2; fila `r = id - 3`), que es el `name_id` de `Item::GetItemNameText`
  (`mappings/3.0.0.toml`: `(name_id, form 0..5) -> UTF-8`);
* el slot (`0/2/3/5`) es el `form` de la misma funcion;
* la condicion solo usa tokens cuyo valor de partida declara `runtime.toml`
  (`[source] zona = "area"`, `hora = "clock"`, `dia = "day"`): son las tres
  fuentes **confirmadas** en los mappings 3.0.0 de la instalacion
  (`[core] area`, `Save.time_of_day` en `0x1400b04`, `Save.day` no confirmado
  -> contador de dias del runtime).

Si un `when` no se puede traducir a una clausula de token/fuente, el
compilado para con `update.runtime.condicion` en vez de dejar el parche sin
reevaluar en silencio. Lo que no es `#4919` con `when` sigue yendo solo al
payload (valor de partida del empaquetado).
"""

from __future__ import annotations

import os
import struct
import tomllib

from .errors import ModError

#: Fichero opcional en la carpeta del mod: fuentes de los tokens de partida.
RUNTIME_FILE = "runtime.toml"
#: Plan que el runtime de Recompia lee de su propia carpeta (`host->mod_dir`).
PLAN_NAME = "update_plan.txt"
PLAN_MAGIC = "# crf-update-plan 1"
#: Ruta del componente dentro del `.pkmod` (Modtopia 0.12.3 `docs/mod-toml.md`: `bin/<platform>/mod.dll`).
LIB_REL = "bin/windows-x64/mod.dll"
#: Compilado por `tools/update_runtime/build.py` (no se guarda en el repo).
DLL_DEFAULT = os.path.join("build", "runtime", "update_runtime.dll")
DLL_ENV = "PKP_UPDATE_RUNTIME_DLL"
#: Tabla de nombres en es de la base 3.0.0 (stride 32, 4000 filas).
NAMES_TABLE = 4919
#: Fila de nombres de un id de texto (`tables.shift_text_records`).
NAME_ROW_OFFSET = 3
#: Tasa de `Update` -> clave de `state` del kit (`when._STATE_KEY`).
RATE_STATE = {"OnDayStart": "day", "OnLocationChange": "location",
              "OnTimeChange": "time"}
#: Fuentes medidas en Recompia 0.25.5 + Modtopia 0.12.3 (mappings/3.0.0.toml).
FUENTES = {
    "area": "id de area del juego (evento AreaEntered; [core] area = GameMgr.stage)",
    "clock": "hora del juego HH:MM (Save.time_of_day = 0x1400b04, segundos desde medianoche)",
    "day": "contador de dias del runtime (1 al cargar; +1 cuando el reloj retrocede mas de 600 s: medianoche o dormir)",
}
#: Caracteres que el plan delimita: un valor con ellos no se puede codificar.
_PROHIBIDOS = ("\t", "\n", "\r")


def _texto_plano(valor: str, where: str) -> str:
    for ch in _PROHIBIDOS:
        if ch in valor:
            raise ModError("%s: el valor lleva un %r que el plan no puede llevar"
                           % (where, ch), code="update.runtime.valor", where=where)
    return valor


def leer_runtime(mod_dir: str) -> dict:
    """`runtime.toml` de la carpeta del mod -> `{"source": {token: fuente}}`.

    Devuelve `{}` si no hay fichero (mod sin runtime en partida). Un fichero
    sin `[source]` o con una fuente desconocida para el plan para con
    `update.runtime`.
    """
    ruta = os.path.join(mod_dir, RUNTIME_FILE)
    if not os.path.isfile(ruta):
        return {}
    try:
        with open(ruta, "rb") as fh:
            doc = tomllib.load(fh)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ModError("runtime.toml ilegible en %s: %s" % (ruta, exc),
                       code="update.runtime", where=ruta) from None
    source = doc.get("source")
    if not isinstance(source, dict) or not source:
        raise ModError("runtime.toml sin tabla [source] (token = area|clock|day)",
                       code="update.runtime", where=ruta)
    out: dict[str, str] = {}
    for token, fuente in source.items():
        if not isinstance(token, str) or not token.strip():
            raise ModError("runtime.toml: token invalido %r" % (token,),
                           code="update.runtime", where=ruta)
        if fuente not in FUENTES:
            raise ModError("runtime.toml: %s = %r no es fuente conocida (hay: %s)"
                           % (token, fuente, ", ".join(sorted(FUENTES))),
                           code="update.runtime.fuente", where=ruta)
        out[token.strip().casefold()] = fuente
    return {"source": out, "path": ruta}


def reglas_de(mod, runtime: dict) -> list[dict]:
    """Reglas del plan a partir de los `[[text]]` con `when` + `update`.

    Solo entran textos de `#4919` (nombres) con condicion no vacia: lo demas
    es valor de partida que va en el payload, no una regla reevaluable a mano.
    """
    fuentes = runtime.get("source", {})
    reglas: list[dict] = []
    for texto in getattr(mod, "texts", []) or []:
        if texto.table != NAMES_TABLE:
            continue
        if not getattr(texto, "when", None):
            continue
        where = texto.where()
        clausulas: list[dict] = []
        for condicion, valores in texto.when.items():
            token = condicion.strip().casefold()
            if token not in fuentes:
                raise ModError(
                    "%s: `when.%s` no es un token de partida; declara su fuente en "
                    "runtime.toml ([source] %s = \"area\"|\"clock\"|\"day\") o quita el "
                    "`when` para dejarlo en el payload" % (where, condicion, condicion),
                    code="update.runtime.condicion", where=where)
            for valor in valores:
                _texto_plano(str(valor), where)
                if "|" in str(valor) or ";" in str(valor) or "=" in str(valor):
                    raise ModError(
                        "%s: valor %r con |, ; o =: el plan los usa de delimitadores"
                        % (where, valor), code="update.runtime.valor", where=where)
            clausulas.append({"token": token, "fuente": fuentes[token],
                              "values": [str(v) for v in valores]})
        _texto_plano(str(texto.value), where)
        if "\t" in where:
            raise ModError("%s: el id del parche no puede llevar tabulador" % where,
                           code="update.runtime.valor", where=where)
        rates = list(getattr(texto, "update", None) or ("OnDayStart",))
        for rate in rates:
            if rate not in RATE_STATE:
                raise ModError("%s: tasa de Update desconocida %r" % (where, rate),
                               code="update.runtime.tasa", where=where)
        reglas.append({
            "where": where, "rates": rates, "cond": clausulas,
            "text_id": texto.id,
            "name_index": texto.id - NAME_ROW_OFFSET, "form": texto.slot,
            "text": texto.value,
        })
    return reglas


def _cond_texto(regla: dict) -> str:
    return ";".join("%s=%s" % (c["token"], "|".join(c["values"]))
                    for c in regla["cond"])


def _rid(regla: dict) -> str:
    """Id corto de la regla en el plan: `<id de texto>.<slot>@<condicion>`."""
    return "%d.%d@%s" % (regla.get("text_id", regla["name_index"] + NAME_ROW_OFFSET),
                         regla["form"], _cond_texto(regla))


def texto_plan(reglas: list[dict], fuentes: dict[str, str],
               largos: dict[tuple[int, int], int] | None = None) -> str:
    """Plan determinista que lee el componente de Recompia.

    Una linea por fuente (`source<TAB>token<TAB>fuente`) y una por regla
    (`rule<TAB>id<TAB>tasas<TAB>cond<TAB>name_index<TAB>form<TAB>largo<TAB>texto`).
    `largo` es la longitud en bytes del hueco en el contenedor compilado: el
    runtime solo escribe si lo que el juego da mide lo mismo (asi un id o un
    slot mal mapeados no tocan otra cadena: no escribe y avisa).
    """
    lineas = [PLAN_MAGIC,
              "# generado por `pkp mod compile`; fuentes medidas en Recompia 0.25.5 / Modtopia 0.12.3 (mappings 3.0.0)"]
    for token in sorted(fuentes):
        lineas.append("source\t%s\t%s" % (token, fuentes[token]))
    for regla in reglas:
        largo = -1
        if largos is not None:
            largo = largos.get((regla["name_index"], regla["form"]), -1)
        lineas.append("rule\t%s\t%s\t%s\t%d\t%d\t%d\t%s" % (
            _rid(regla), ",".join(regla["rates"]), _cond_texto(regla),
            regla["name_index"], regla["form"], largo, regla["text"]))
    return "\n".join(lineas) + "\n"


def ruta_dll(explicita: str | None = None) -> str:
    """`update_runtime.dll` compilado (`--runtime-dll`, `PKP_UPDATE_RUNTIME_DLL` o el de build)."""
    ruta = explicita or os.environ.get(DLL_ENV) or DLL_DEFAULT
    ruta = os.path.abspath(ruta)
    if not os.path.isfile(ruta):
        raise ModError(
            "falta el runtime compilado %s: compilalo con `python3.11 "
            "tools/update_runtime/build.py` (MSVC BuildTools: cl.exe)" % ruta,
            code="update.runtime.dll", where=ruta)
    return ruta


# --------------------------------------------------------------------------
# Prediccion en frio: el mismo algoritmo que el C (para tests y para el guion)
# --------------------------------------------------------------------------

_HORA = "HH:MM"


def _es_entero(valor: str) -> bool:
    return bool(valor) and (valor.isdigit() or
                            (valor[0] == "-" and valor[1:].isdigit()))


def _es_hora(valor: str) -> bool:
    if len(valor) != 5 or valor[2] != ":":
        return False
    return valor[:2].isdigit() and valor[3:].isdigit() and \
        valor[:2] <= "23" and valor[3:] <= "59"


def comparar(a: str, op: str, b: str) -> bool:
    """Comparacion de valores del plan, igual que en el C.

    Numeros enteros se comparan como enteros; `HH:MM` como minutos; el resto
    como cadenas. `op` es `=` (o `==`), `!=`, `>=`, `<=`, `>`, `<`.
    """
    ci: tuple[int, int] | None = None
    cs: tuple[str, str] = (a, b)
    if _es_entero(a) and _es_entero(b):
        ci = (int(a), int(b))
    elif _es_hora(a) and _es_hora(b):
        ci = (int(a[:2]) * 60 + int(a[3:]), int(b[:2]) * 60 + int(b[3:]))
    if op in ("=", "=="):
        return ci[0] == ci[1] if ci else cs[0] == cs[1]
    if op == "!=":
        return ci[0] != ci[1] if ci else cs[0] != cs[1]
    if op == ">=":
        return ci[0] >= ci[1] if ci else cs[0] >= cs[1]
    if op == "<=":
        return ci[0] <= ci[1] if ci else cs[0] <= cs[1]
    if op == ">":
        return ci[0] > ci[1] if ci else cs[0] > cs[1]
    if op == "<":
        return ci[0] < ci[1] if ci else cs[0] < cs[1]
    raise ValueError("operador desconocido %r" % (op,))


def partir_alternativa(valor: str) -> tuple[str, str]:
    """`">=18:00"` -> `(">=", "18:00")`; un valor normal -> `("=", valor)`."""
    for op in (">=", "<=", "!=", "==", ">", "<"):
        if valor.startswith(op):
            return (">=" if op == "==" else op), valor[len(op):]
    return "=", valor


def coincide(actual: str, alternativa: str) -> bool:
    op, valor = partir_alternativa(alternativa)
    return comparar(actual, op, valor)


def simular(reglas: list[dict], estados: list[dict]) -> list[dict]:
    """Paso a paso lo que hara el runtime: veredicto por regla con cache de `Update`.

    `estados` es una lista de `{fuente: valor}` (`{"area": "4", "clock": "18:30",
    "day": "1"}`). Cada regla se reevalua solo cuando cambia la clave de sus
    tasas (`when.update_key`), y los textos activos por hueco salen en el orden
    del plan (gana la primera regla activa).
    """
    cache: dict[str, dict] = {}
    huecos: dict[tuple[int, int], None] = {}
    for regla in reglas:
        huecos.setdefault((regla["name_index"], regla["form"]), None)
    pasos: list[dict] = []
    for estado in estados:
        for regla in reglas:
            clave = tuple((rate, estado.get(rate_fuente(rate)))
                          for rate in regla["rates"])
            rid = _rid(regla)
            prev = cache.get(rid)
            if prev is None or prev["key"] != clave:
                ok = all(any(coincide(estado.get(c["fuente"], ""), alt)
                             for alt in c["values"])
                         for c in regla["cond"])
                cache[rid] = {
                    "key": clave, "active": ok,
                    "evaluations": (prev["evaluations"] if prev else 0) + 1,
                }
        activas = [_rid(r) for r in reglas if cache[_rid(r)]["active"]]
        textos: dict[str, str | None] = {}
        for (name_index, form) in huecos:
            elegido = None
            for regla in reglas:
                if cache[_rid(regla)]["active"] and \
                        regla["name_index"] == name_index and regla["form"] == form:
                    elegido = regla["text"]
                    break
            textos["%d.%d" % (name_index, form)] = elegido
        pasos.append({
            "estado": dict(estado), "activas": activas, "textos": textos,
            "evaluaciones": {w: c["evaluations"] for w, c in cache.items()},
        })
    return pasos


def rate_fuente(rate: str) -> str:
    """Tasa de `Update` -> fuente del runtime (`OnDayStart` -> `day`, ...)."""
    return {"OnDayStart": "day", "OnLocationChange": "area",
            "OnTimeChange": "clock"}[rate]


# --------------------------------------------------------------------------
# Medir el hueco en un contenedor compilado (para `largo` del plan)
# --------------------------------------------------------------------------

def largos_en(carpeta: str, pares) -> dict[tuple[int, int], int]:
    """Longitud en bytes del texto de cada `(name_index, form)` en `#4919`.

    Lee la copia compilada del contenedor (`LD_C0_R.BIN`/`LI_C0_R.IDX`):
    fila = `name_index`, campo int32 relativo a si mismo en `64 + 32*fila +
    4*form`, cadena hasta el NUL. Devuelve `-1` para lo que no se pueda medir.
    """
    from .. import tables
    from ..container.ktgl import read_container, unpack_entry

    idx = os.path.join(carpeta, "LI_C0_R.IDX")
    binf = os.path.join(carpeta, "LD_C0_R.BIN")
    entradas, datos = read_container(idx, binf)
    blob = unpack_entry(datos, entradas[NAMES_TABLE], index=NAMES_TABLE)
    spec = tables.get(NAMES_TABLE)
    if spec is None:
        raise ModError("#%d no esta en las tablas conocidas de esta base" % NAMES_TABLE,
                       code="update.runtime.tabla")
    out: dict[tuple[int, int], int] = {}
    for name_index, form in pares:
        rec = spec.header + spec.stride * name_index
        campo = rec + 4 * form
        if name_index <= 0 or form < 0 or form >= 6 or campo + 4 > len(blob):
            out[(name_index, form)] = -1
            continue
        rel = struct.unpack_from("<i", blob, campo)[0]
        inicio = campo + rel
        if inicio < 0 or inicio >= len(blob):
            out[(name_index, form)] = -1
            continue
        fin = blob.find(b"\x00", inicio)
        out[(name_index, form)] = (-1 if fin < 0 else fin - inicio)
    return out
