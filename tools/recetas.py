#!/usr/bin/env python3
"""¿Donde esta la lista de ingredientes de cada producto? Sondas de medicion.

Este script responde, con numeros y control de tasa base, a una sola pregunta:
**que materiales hacen falta para fabricar que**. No escribe nada en el dump:
todo lo que produce va a `build/recetas/` (salidas) y el codigo no contiene
ninguna ruta de esta maquina (la raiz sale de `PKP_ROMFS`).

Subcomandos:

    censo      cabeceras de los `.fdata` y del contenedor KTGL: que hay y cuanto
    entidades  localiza la tabla nombre->hash de entidades dentro de los objdb
    xref       hipotesis 1: que registro contiene los hashes de material
    listas     hipotesis 2: blobs con varios hashes de material seguidos
    guardado   hipotesis 3: que hay en el save alrededor del catalogo
    todo       las cuatro en orden, con tiempos

Metodo (lo que hace que un resultado se pueda firmar):

* toda busqueda de un `u32` va acompanada de la **tasa base** de ese mismo blob,
  `(L-3)/2**32` apariciones por patron, y del `p` de Poisson para lo observado;
* cuando un blob da un positivo se busca el **mismo patron en datos de control**
  (blobs del mismo tamano de otro tipo) para descartar que el metodo "encuentre
  siempre algo";
* las distancias a hashes de entidad se miden contra las 2.043 entidades
  conocidas, no contra una lista de ingredientes supuesta.

Procedencia del algoritmo de hash: `HASH-NOMBRES-KOEI-TECMO-RESUELTO` (del
proyecto de ingenieria inversa, no de este repo) y `eArmada8/yumia_fdata_tools`
para el formato `.fdata` (ver `pokopia/fdata.py`). Sin codigo copiado.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import struct
import sys
import time

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(TOOLS_DIR)
if REPO_DIR not in sys.path:
    sys.path.insert(0, REPO_DIR)

from pokopia import fdata, paths  # noqa: E402

OUT_DIR_DEFAULT = os.path.join("build", "recetas")

#: `_DOK0000` es la cabecera de un `kidsobjdb`; cada registro empieza por `IDOK0000`.
DOK_MAGIC = b"_DOK0000"
IDOK_MAGIC = b"IDOK0000"

#: Un nombre de entidad del catalogo: dos letras, cinco digitos, guion bajo y cola.
ENTITY_NAME_RE = re.compile(rb"[A-Z]{2}[0-9]{5}_[A-Z0-9_]+")


# ---------------------------------------------------------------------------
# Hash de nombres (Koei Tecmo)
# ---------------------------------------------------------------------------

def kt_hash(name: str) -> int:
    """Hash de nombre del motor: `iv += 0x1F * (0x1F**i) * int8(s[i])`, mod 2**32.

    Verificado contra el dump: `kt_hash("CharacterEditor.shader.kidssingletondb")`
    da el `name_hash` que el propio indice declara para esa entrada, y contra la
    tabla nombre->hash de entidades (2.043/2.043).
    """
    s = name.encode()
    if not s:
        raise ValueError("nombre vacio")
    iv = (s[0] * 0x1F) & 0xFFFFFFFF
    k = 0x1F
    for ch in s[1:]:
        st = k
        k = (k * 0x1F) & 0xFFFFFFFF
        sg = ch - 256 if ch > 127 else ch
        iv = (iv + 0x1F * st * sg) & 0xFFFFFFFF
    return iv


# ---------------------------------------------------------------------------
# Utilidades de medicion
# ---------------------------------------------------------------------------

def expected_hits(length: int, patterns: int) -> float:
    """Apariciones que el azar predice en un blob: `patterns * (L-3) / 2**32`."""
    if length < 4:
        return 0.0
    return patterns * (length - 3) / 4294967296.0


def poisson_sf(k: int, lam: float) -> float:
    """P(X >= k) con X ~ Poisson(lam): cuanto de improbable es ver `k` o mas."""
    if k <= 0:
        return 1.0
    if lam <= 0:
        return 0.0
    if lam > 500:  # normal aproximada, de sobra para decidir
        z = (k - 0.5 - lam) / math.sqrt(lam)
        return 0.5 * math.erfc(z / math.sqrt(2.0))
    term = math.exp(-lam)
    acc = term
    for i in range(1, k):
        term *= lam / i
        acc += term
    return max(0.0, min(1.0, 1.0 - acc))


def find_all(blob: bytes, needle: bytes, limit: int = 4096) -> list[int]:
    """Todas las posiciones de `needle` en `blob` (hasta `limit`)."""
    out: list[int] = []
    pos = blob.find(needle)
    while pos >= 0 and len(out) < limit:
        out.append(pos)
        pos = blob.find(needle, pos + 1)
    return out


def u32_at(blob: bytes, off: int) -> int | None:
    if off < 0 or off + 4 > len(blob):
        return None
    return struct.unpack_from("<I", blob, off)[0]


def iter_refs(payload: bytes, conocidos: set[int]):
    """(offset, valor) de cada palabra u32 de `payload` que este en `conocidos`.

    Recorre las **cuatro** rejillas de 4 bytes (offsets 0..3): en estos datos los
    arrays de hashes no respetan la alineacion a 4 (el del diccionario de
    entidades empieza en +619; el primer `BI`, en +663), asi que buscar solo en
    la rejilla 0 pierde referencias reales. Usa `array` para iterar en C, no en
    Python puro.

    Ojo al portar: `array("I")` lee en el orden nativo de la maquina. En el
    entorno firmado (Windows, little-endian) es correcto; en big-endian habria
    que declarar `"<I"` o hacer `byteswap()`.
    """
    from array import array
    n = len(payload)
    for k in range(4):
        # palabras completas que caben empezando en k: k + 4*i + 4 <= n
        palabras = (n - k) // 4
        if palabras <= 0:
            break
        trozo = payload[k:k + 4 * palabras]
        for i, valor in enumerate(array("I", trozo)):
            if valor in conocidos:
                yield k + 4 * i, valor


def posiciones_u32(n: int, rejillas: int = 4) -> int:
    """Palabras `u32` que barre de verdad `iter_refs` en un blob de `n` bytes.

    Es la base de la tasa base: las cuatro rejillas cubren ~`n` posiciones
    (todas menos las 3 ultimas), no `n/4`. Contarlas mal divide la esperanza
    por cuatro. Se calcula con la misma aritmetica que usa `iter_refs` para
    que las dos cifras no puedan separarse.
    """
    return sum(max(0, (n - k) // 4) for k in range(rejillas))


# ---------------------------------------------------------------------------
# Recorrido del dump
# ---------------------------------------------------------------------------

def romfs_root(explicit: str | None) -> str:
    root = explicit or paths.configured_romfs()
    root = os.path.abspath(os.path.expanduser(root))
    if not os.path.isdir(root):
        raise SystemExit(
            "no encuentro el romfs: %s\n  pasa --romfs <carpeta> o define PKP_ROMFS" % root)
    return root


def rel(root: str, path: str) -> str:
    """Ruta relativa al romfs, con `/`: es lo unico que puede salir en un informe."""
    return os.path.relpath(path, root).replace(os.sep, "/")


def census(root: str) -> dict:
    """Cabeceras de los `.fdata`: entradas por tipo y bytes declarados."""
    por_tipo: dict[str, dict] = {}
    ficheros = []
    t0 = time.time()
    for path in fdata.find_fdata(root):
        n = 0
        tipos: dict[str, int] = {}
        for entry in fdata.iter_entries(path):
            n += 1
            nombre = entry.type_name
            slot = por_tipo.setdefault(
                nombre, {"entradas": 0, "bytes": 0, "comprimidas": 0, "ficheros": 0})
            slot["entradas"] += 1
            slot["bytes"] += entry.uncompressed_size
            slot["comprimidas"] += 1 if entry.is_compressed else 0
            tipos[nombre] = tipos.get(nombre, 0) + 1
        for nombre in tipos:
            por_tipo[nombre]["ficheros"] += 1
        ficheros.append({
            "fichero": rel(root, path),
            "tamano": os.path.getsize(path),
            "entradas": n,
            "tipos": dict(sorted(tipos.items(), key=lambda kv: -kv[1])),
        })
    return {
        "romfs": os.path.basename(root),
        "ficheros": ficheros,
        "total_ficheros": len(ficheros),
        "total_entradas": sum(f["entradas"] for f in ficheros),
        "por_tipo": dict(sorted(por_tipo.items(), key=lambda kv: -kv[1]["bytes"])),
        "segundos": round(time.time() - t0, 2),
    }


def print_census(info: dict) -> None:
    print("censo de .fdata: %d ficheros, %d entradas, %.1f s"
          % (info["total_ficheros"], info["total_entradas"], info["segundos"]))
    print("%-12s %9s %9s %11s" % ("tipo", "entradas", "comprim.", "bytes decl."))
    for nombre, slot in info["por_tipo"].items():
        print("%-12s %9d %9d %11d" % (nombre, slot["entradas"], slot["comprimidas"], slot["bytes"]))


def write_json(out_dir: str, nombre: str, data) -> str:
    os.makedirs(out_dir, exist_ok=True)
    destino = os.path.join(out_dir, nombre)
    with open(destino, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    return destino


# ---------------------------------------------------------------------------
# La tabla nombre -> hash de entidades, leida del propio dump
# ---------------------------------------------------------------------------

KIDSOBJDB = 0x20A6A0BB


def iter_typed(root: str, ktid: int):
    """(ruta, entrada, payload) de cada entrada `.fdata` del tipo `ktid`."""
    for path in fdata.find_fdata(root):
        with open(path, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(path):
                if entry.type_ktid != ktid:
                    continue
                yield path, entry, fdata.read_entry(fh, entry)


def parse_dok(payload: bytes) -> list[tuple[int, int]]:
    """Registros `IDOK` de un payload `_DOK0000`, como (offset, tamano)."""
    if not payload.startswith(DOK_MAGIC):
        return []
    recs: list[tuple[int, int]] = []
    pos = payload.find(IDOK_MAGIC, 8)
    while 0 <= pos and pos + 12 <= len(payload):
        size = struct.unpack_from("<I", payload, pos + 8)[0]
        if size < 0x14 or pos + size > len(payload):
            break
        recs.append((pos, size))
        nxt = pos + size
        if payload[nxt:nxt + 8] != IDOK_MAGIC:
            nxt = payload.find(IDOK_MAGIC, nxt)
        pos = nxt
    return recs


def read_entities(root: str) -> dict:
    """Diccionario {hash: nombre} leido del registro que lleva la lista de nombres.

    Devuelve tambien la verificacion: cuantos de los hashes calculados con
    `kt_hash` aparecen como `u32` little-endian dentro de ese mismo registro.
    """
    t0 = time.time()
    mejor = None
    candidatos = 0
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        if ENTITY_NAME_RE.search(payload) is None:
            continue
        candidatos += 1
        for off, size in parse_dok(payload):
            rec = payload[off:off + size]
            nombres = ENTITY_NAME_RE.findall(rec)
            if mejor is None or len(nombres) > len(mejor["nombres"]):
                mejor = {
                    "fichero": rel(root, path),
                    "entrada": "0x%08x" % entry.name_hash,
                    "registro": off,
                    "tamano": size,
                    "nombres": nombres,
                    "payload": rec,
                }
    if mejor is None:
        raise SystemExit("no he encontrado la tabla de nombres en ningun kidsobjdb")

    rec = mejor.pop("payload")
    nombres = [n.decode() for n in mejor.pop("nombres")]
    hashes = {kt_hash(n): n for n in nombres}
    presentes = 0
    faltan = []
    for nombre in nombres:
        if struct.pack("<I", kt_hash(nombre)) in rec:
            presentes += 1
        else:
            faltan.append(nombre)
    prefijos: dict[str, int] = {}
    for nombre in nombres:
        prefijos[nombre[:2]] = prefijos.get(nombre[:2], 0) + 1
    mejor.update({
        "nombres_total": len(nombres),
        "nombres_sha256": hashlib.sha256("\n".join(nombres).encode()).hexdigest(),
        "hashes_presentes": presentes,
        "faltan": faltan[:20],
        "prefijos": dict(sorted(prefijos.items(), key=lambda kv: -kv[1])),
        "candidatos_con_nombres": candidatos,
        "segundos": round(time.time() - t0, 2),
    })
    return {"meta": mejor, "hashes": hashes, "registro": rec, "nombres": nombres}


def layout_entidades(root: str, out_dir: str) -> dict:
    """Mapa del registro que lleva el diccionario: donde estan los hashes y los
    nombres, y que hay entre medias. Sin imprimir ningun nombre."""
    tabla = read_entities(root)
    rec = tabla["registro"]
    nombres = tabla["nombres"]
    hashes = tabla["hashes"]

    # el bloque de hashes: la aparicion mas larga con paso 4 que cubre el diccionario
    ocurrencias: dict[int, int] = {}
    for valor in hashes:
        patron = struct.pack("<I", valor)
        p = rec.find(patron)
        while p >= 0:
            ocurrencias.setdefault(p, valor)
            p = rec.find(patron, p + 1)
    mejor_ini, mejor_largo = -1, 0
    for inicio in sorted(ocurrencias):
        largo = 0
        vistos: set[int] = set()
        while largo < len(hashes):
            valor = ocurrencias.get(inicio + 4 * largo)
            if valor is None or valor in vistos:
                break
            vistos.add(valor)
            largo += 1
        if largo > mejor_largo:
            mejor_ini, mejor_largo = inicio, largo
        if mejor_largo == len(hashes):
            break
    bloque_ini = mejor_ini
    bloque_fin = mejor_ini + 4 * mejor_largo
    valores = [ocurrencias[bloque_ini + 4 * i] for i in range(mejor_largo)]
    paso_ok = mejor_largo > 1
    ordenado = all(valores[i] < valores[i + 1] for i in range(len(valores) - 1))

    # los nombres: primera y ultima aparicion de un token
    pos = [rec.find(n.encode()) for n in nombres]
    pos = [p for p in pos if p >= 0]
    nombres_ini, nombres_fin = (min(pos), max(pos)) if pos else (-1, -1)

    # ¿los hashes van en el mismo orden que los nombres? Se comprueba con los 40
    # primeros: si el registro es una tabla de entidades, el indice sirve de id.
    alineados = 0
    base = rec.find(struct.pack("<I", kt_hash(nombres[0]))) if nombres else -1
    if base >= 0:
        for i, nombre in enumerate(nombres[:40]):
            if rec[base + 4 * i:base + 4 * i + 4] == struct.pack("<I", kt_hash(nombre)):
                alineados += 1

    # densidad de ceros por tramo de 1 KB
    tramos = []
    for base in range(0, len(rec), 1024):
        trozo = rec[base:base + 1024]
        tramos.append({"off": base, "ceros": trozo.count(0), "bytes": len(trozo)})

    info = {
        "fichero": tabla["meta"]["fichero"],
        "registro_off": tabla["meta"]["registro"],
        "tamano": len(rec),
        "bloque_hashes": {
            "off": mejor_ini,
            "fin": bloque_fin,
            "racha_maxima": mejor_largo,
            "total_hashes": len(hashes),
            "ordenado_por_hash": ordenado,
        },
        "hashes_en_el_orden_de_los_nombres": {"comprobados": min(40, len(nombres)),
                                              "alineados": alineados,
                                              "base": base},
        "primer_valor": "0x%08x" % valores[0] if valores else None,
        "ultimo_valor": "0x%08x" % valores[-1] if valores else None,
        "nombres": {"off_primero": nombres_ini, "off_ultimo": nombres_fin, "total": len(pos)},
        "hueco_antes_de_hashes": bloque_ini,
        "hueco_despues_de_hashes": nombres_ini - bloque_fin if nombres_ini >= 0 else -1,
        "tramos_1kb": tramos,
    }
    os.makedirs(out_dir, exist_ok=True)
    destino = os.path.join(out_dir, "diccionario-registro.bin")
    with open(destino, "wb") as fh:
        fh.write(rec)
    info["volcado"] = os.path.basename(destino)
    return info


# ---------------------------------------------------------------------------
# Hipotesis 1: referencias cruzadas dentro del objdb
# ---------------------------------------------------------------------------

def objdb_pass(root: str, hashes: dict[int, str]) -> dict:
    """Recorre los objdb y anota, por registro, que entidades referencia.

    **Sin suponer alineacion**: se leen las cuatro rejillas de 4 bytes (offset
    0..3) porque en estos registros los arrays de hashes empiezan en offsets
    impares (el del diccionario arranca en +619). Esa cobertura son
    ~`len(payload)` posiciones por blob, no `len(payload)/4`: la esperanza se
    calcula con `posiciones_u32`, la misma cuenta que hace `iter_refs`.
    """
    t0 = time.time()
    conocidos = set(hashes)
    filas = []
    por_tipo: dict[int, dict] = {}
    total_registros = 0
    palabras = 0
    posiciones = 0
    posiciones_blob: dict[tuple[str, str], int] = {}
    total_refs = 0
    payloads = 0
    sin_cabecera = 0
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        recs = parse_dok(payload)
        if not recs:
            sin_cabecera += 1
            continue
        payloads += 1
        inicios = [r[0] for r in recs]
        por_registro: dict[int, list] = {}
        for pos, valor in iter_refs(payload, conocidos):
            import bisect
            idx = bisect.bisect_right(inicios, pos) - 1
            if idx < 0:
                continue
            off, size = recs[idx]
            if pos >= off + size:
                continue
            por_registro.setdefault(idx, []).append((pos - off, valor))
        palabras += len(payload) // 4
        n_pos = posiciones_u32(len(payload))
        posiciones += n_pos
        clave_blob = (rel(root, path), "0x%08x" % entry.name_hash)
        posiciones_blob[clave_blob] = n_pos
        for idx, (off, size) in enumerate(recs):
            total_registros += 1
            rtype = u32_at(payload, off + 0x10) or 0
            slot = por_tipo.setdefault(rtype, {"registros": 0, "con_refs": 0, "refs": 0})
            slot["registros"] += 1
            refs = por_registro.get(idx)
            if not refs:
                continue
            refs.sort()
            slot["con_refs"] += 1
            slot["refs"] += len(refs)
            total_refs += len(refs)
            filas.append({
                "fichero": rel(root, path),
                "entrada": "0x%08x" % entry.name_hash,
                "registro_off": off,
                "registro_id": u32_at(payload, off + 0x0C),
                "tipo": "0x%08x" % rtype,
                "tamano": size,
                "esperadas_azar_blob": n_pos * len(hashes) / 4294967296.0,
                "refs": [{"off": p, "hash": "0x%08x" % v, "nombre": hashes[v]}
                         for p, v in refs],
            })
    return {
        "payloads_objdb": payloads,
        "payloads_sin_dok": sin_cabecera,
        "registros": total_registros,
        "bytes_objdb": palabras * 4,
        "palabras_u32": palabras,
        "posiciones_barridas": posiciones,
        "rejillas": 4,
        "refs_entidad": total_refs,
        "esperadas_por_azar": posiciones * len(hashes) / 4294967296.0,
        "posiciones_por_blob": posiciones_blob,
        "filas": filas,
        "por_tipo": {"0x%08x" % k: v for k, v in
                     sorted(por_tipo.items(), key=lambda kv: -kv[1]["refs"])},
        "segundos": round(time.time() - t0, 2),
    }


def resumen_xref(root: str, hashes: dict[int, str], out_dir: str) -> dict:
    info = objdb_pass(root, hashes)
    filas = info.pop("filas")
    posiciones_por_blob = info.pop("posiciones_por_blob")
    bi = {n for n in hashes.values() if n.startswith("BI")}
    solo_bi = []
    multi_bi = []
    for fila in filas:
        nombres_bi = [r["nombre"] for r in fila["refs"] if r["nombre"] in bi]
        if nombres_bi:
            solo_bi.append(fila)
            if len(set(nombres_bi)) >= 2:
                multi_bi.append(fila)
    info["registros_con_ref_bi"] = len(solo_bi)
    info["registros_con_2o_mas_bi"] = len(multi_bi)
    info["materiales_distintos_citados"] = len({r["nombre"] for f in filas
                                                for r in f["refs"] if r["nombre"] in bi})
    info["entidades_distintas_citadas"] = len({r["nombre"] for f in filas for r in f["refs"]})

    # El registro del diccionario cita las 2.043 entidades a proposito: no es
    # azar y no puede entrar en la tasa base de lo que queda. Se identifica por
    # estructura (es el unico registro que cita las 2.043 distintas), no por su
    # offset ni por su tipo.
    dic = [f for f in filas if len({r["hash"] for r in f["refs"]}) == len(hashes)]
    fuera = {id(f) for f in dic}
    restantes = [f for f in filas if id(f) not in fuera]
    blobs = sorted({(f["fichero"], f["entrada"]) for f in restantes})
    exp_fuera = sum(posiciones_por_blob[b] for b in blobs) * len(hashes) / 4294967296.0
    refs_fuera = sum(len(f["refs"]) for f in restantes)
    info["registros_diccionario"] = len(dic)
    info["refs_fuera_diccionario"] = refs_fuera
    info["blobs_fuera_diccionario"] = len(blobs)
    info["posiciones_fuera_diccionario"] = sum(posiciones_por_blob[b] for b in blobs)
    info["esperadas_fuera_diccionario"] = exp_fuera
    info["p_valor_fuera_diccionario"] = poisson_sf(refs_fuera, exp_fuera) if exp_fuera else 1.0
    escribe_jsonl(out_dir, "xref-refs.jsonl", filas)
    escribe_jsonl(out_dir, "xref-refs-bi.jsonl", solo_bi)
    escribe_jsonl(out_dir, "xref-multi-bi.jsonl", multi_bi)
    return info


def escribe_jsonl(out_dir: str, nombre: str, filas: list) -> str:
    os.makedirs(out_dir, exist_ok=True)
    destino = os.path.join(out_dir, nombre)
    with open(destino, "w", encoding="utf-8") as fh:
        for fila in filas:
            fh.write(json.dumps(fila, ensure_ascii=False) + "\n")
    return destino


# ---------------------------------------------------------------------------
# Hipotesis 2: barrido por bytes, sin suponer alineacion ni formato
# ---------------------------------------------------------------------------

#: Tipos cuyo contenido es carga compilada de GPU (shaders, texturas, mallas,
#: animaciones). Se miden aparte porque son el 96 % de los bytes del dump y no
#: tienen forma de tabla.
TIPOS_GRAFICOS = frozenset({"g1s", "g1t", "g1a", "g1m", "g1n"})


def barrido(root: str, hashes: dict[int, str], tipos: set[str] | None,
            excluir: set[str] | frozenset[str] = frozenset(),
            limite_bytes: int | None = None,
            diccionario: tuple[str, str, int] | None = None) -> dict:
    """Busca cada hash de material como `u32` LE en los blobs descomprimidos.

    No supone alineacion: `bytes.find` recorre el blob byte a byte. Cada blob
    lleva su propia tasa base, `87 * (L-3) / 2**32`, y se agrega al final.
    """
    patrones = {nombre: struct.pack("<I", h) for h, nombre in hashes.items()
                if nombre.startswith("BI")}
    t0 = time.time()
    hits = []
    por_tipo: dict[str, dict] = {}
    bytes_vistos = 0
    esperadas = 0.0
    blobs = 0
    saltados = 0
    for path in fdata.find_fdata(root):
        with open(path, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(path):
                if tipos is not None and entry.type_name not in tipos:
                    saltados += 1
                    continue
                if entry.type_name in excluir:
                    saltados += 1
                    continue
                if limite_bytes is not None and bytes_vistos >= limite_bytes:
                    break
                payload = fdata.read_entry(fh, entry)
                blobs += 1
                largo = len(payload)
                bytes_vistos += largo
                esperadas += expected_hits(largo, len(patrones))
                encontrados = []
                for nombre, patron in patrones.items():
                    pos = payload.find(patron)
                    while pos >= 0:
                        encontrados.append((pos, nombre))
                        pos = payload.find(patron, pos + 1)
                slot = por_tipo.setdefault(entry.type_name, {"blobs": 0, "bytes": 0, "hits": 0})
                slot["blobs"] += 1
                slot["bytes"] += largo
                slot["hits"] += len(encontrados)
                if encontrados:
                    es_dic = (diccionario is not None
                              and rel(root, path) == diccionario[0]
                              and "0x%08x" % entry.name_hash == diccionario[1])
                    hits.append({
                        "fichero": rel(root, path),
                        "entrada": "0x%08x" % entry.name_hash,
                        "tipo": entry.type_name,
                        "bytes": largo,
                        "diccionario": es_dic,
                        "hits": [{"off": p, "nombre": n} for p, n in encontrados],
                    })
    total = sum(len(h["hits"]) for h in hits)
    fuera = sum(len(h["hits"]) for h in hits if not h.get("diccionario"))
    return {
        "patrones": len(patrones),
        "blobs": blobs,
        "blobs_saltados": saltados,
        "bytes": bytes_vistos,
        "hits": total,
        "hits_fuera_del_diccionario": fuera,
        "esperadas_por_azar": esperadas,
        "p_valor": poisson_sf(total, esperadas),
        "p_valor_sin_diccionario": poisson_sf(fuera, esperadas),
        "blobs_con_hits": len(hits),
        "secciones": hits,
        "por_tipo": {k: v for k, v in sorted(por_tipo.items(), key=lambda kv: -kv[1]["bytes"])},
        "segundos": round(time.time() - t0, 2),
    }


def control_positivo(root: str, hashes: dict[int, str]) -> dict:
    """Mete una lista de ingredientes sintetica en un blob real y comprueba que
    el detector la ve. Sin este control, un 0 no vale nada.

    Los 5 patrones se inyectan **en las cuatro rejillas** (offset 0, 1, 2 y 3 de
    4 bytes): si `iter_refs` perdiera una rejilla, el control deja de dar 5/5.

    El blob de control se elige **sin ninguno de los 5 patrones** (el primero que
    cumpla, buscando por bytes). No vale cualquiera: el primer `kidsobjdb` del
    dump contiene el diccionario, que cita las 2.043 entidades por construccion,
    y ahi el control negativo no seria un control sino una tautologia. Si ningun
    blob estuviera limpio se usa el primero y se declara `blob_limpio: false`, y
    `comprobar_control` lo rechaza.

    Se miden ademas (a) los mismos patrones en el blob sin tocar —tienen que dar
    0— y (b) un control de falsos positivos con 5 valores que no existen en
    ningun sitio, que tambien tienen que dar 0.
    """
    bi = sorted(n for _, n in hashes.items() if n.startswith("BI"))
    bi = bi[:5]
    patrones = {kt_hash(n): n for n in bi}
    agujas = [struct.pack("<I", h) for h in patrones]
    elegido = None
    probados = 0
    limpio = False
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        probados += 1
        if elegido is None:
            elegido = (path, entry, payload)
        if not any(payload.find(aguja) >= 0 for aguja in agujas):
            elegido = (path, entry, payload)
            limpio = True
            break
    if elegido is None:
        return {"error": "no hay kidsobjdb para el control"}
    path, entry, payload = elegido
    sintetico = bytearray(payload[:65536])
    # separacion de 8 B y desfase de 0..3 B: lista pegada y en las 4 rejillas
    for i, aguja in enumerate(agujas):
        off = 1000 + i * 8 + (i % 4)
        sintetico[off:off + 4] = aguja
    vistos = {valor for _, valor in iter_refs(bytes(sintetico), set(patrones))}
    # control negativo 1: los mismos patrones en el blob sin tocar (debe ser 0)
    en_original = {valor for _, valor in iter_refs(payload, set(patrones))}
    # control negativo 2: valores inexistentes, no deben aparecer en ningun sitio
    ausentes = {kt_hash("ZZ%05d_NO_EXISTE00_00" % i) for i in range(5)}
    falsos = {valor for _, valor in iter_refs(payload, ausentes)}
    falsos |= {valor for _, valor in iter_refs(bytes(sintetico), ausentes)}
    return {
        "blob": rel(root, path),
        "entrada": "0x%08x" % entry.name_hash,
        "blob_limpio": limpio,
        "blobs_probados": probados,
        "patrones_inyectados": len(patrones),
        "detectados_en_el_sintetico": len(vistos),
        "detectados_en_el_original": len(en_original),
        "falsos_positivos": len(falsos),
        "rejillas_usadas": sorted({i % 4 for i in range(len(patrones))}),
    }


def comprobar_control(ctrl: dict) -> None:
    """Un control que puede fallar en silencio no es un control.

    `todo` llama aqui antes de firmar el resto: si el detector pierde una
    rejilla, si el blob elegido ya tenia los patrones o si aparecen valores
    inexistentes, la sonda entera se para en vez de dar un negativo falso.
    """
    problemas = []
    if "error" in ctrl:
        problemas.append(ctrl["error"])
    else:
        if ctrl["detectados_en_el_sintetico"] != ctrl["patrones_inyectados"]:
            problemas.append("detector: %d de %d patrones inyectados"
                             % (ctrl["detectados_en_el_sintetico"],
                                ctrl["patrones_inyectados"]))
        if not ctrl["blob_limpio"]:
            problemas.append("el blob de control ya contenia los patrones")
        if ctrl["detectados_en_el_original"]:
            problemas.append("%d patrones ya estaban en el blob sin tocar"
                             % ctrl["detectados_en_el_original"])
        if ctrl["falsos_positivos"]:
            problemas.append("%d valores inexistentes detectados"
                             % ctrl["falsos_positivos"])
    if problemas:
        raise RuntimeError("control positivo roto: " + "; ".join(problemas))


# ---------------------------------------------------------------------------
# Estructura del objdb: que tipos de registro hay y si se referencian por id
# ---------------------------------------------------------------------------

def tipos_registro(root: str, out_dir: str) -> dict:
    """Histograma de tipos de registro del objdb, con tamano medio y nº de palabras."""
    t0 = time.time()
    tipos: dict[int, dict] = {}
    total = 0
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        for off, size in parse_dok(payload):
            total += 1
            rtype = u32_at(payload, off + 0x10) or 0
            slot = tipos.setdefault(rtype, {"registros": 0, "bytes": 0, "tamanos": {}})
            slot["registros"] += 1
            slot["bytes"] += size
            slot["tamanos"][size] = slot["tamanos"].get(size, 0) + 1
    filas = []
    for rtype, slot in sorted(tipos.items(), key=lambda kv: -kv[1]["registros"]):
        tamanos = sorted(slot["tamanos"].items(), key=lambda kv: -kv[1])[:3]
        filas.append({
            "tipo": "0x%08x" % rtype,
            "registros": slot["registros"],
            "tamano_medio": round(slot["bytes"] / slot["registros"], 1),
            "tamanos_top": [{"bytes": t, "registros": n} for t, n in tamanos],
        })
    info = {"registros": total, "tipos": len(filas), "filas": filas,
            "segundos": round(time.time() - t0, 2)}
    escribe_jsonl(out_dir, "tipos-registro.jsonl", filas)
    return info


def grafo_ids(root: str, out_dir: str) -> dict:
    """¿Se referencian los registros del objdb entre si por su id (+0x0C)?

    Si el grafo existe, la tasa observada tiene que estar muy por encima de la
    base (nº de ids / 2**32 por palabra); si no, sale ruido.
    """
    t0 = time.time()
    # pasada 1: censo de ids
    ids: dict[int, tuple[int, str]] = {}
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        for off, size in parse_dok(payload):
            rid = u32_at(payload, off + 0x0C)
            if rid:
                ids.setdefault(rid, (u32_at(payload, off + 0x10) or 0, rel(root, path)))
    # pasada 2: aristas
    conocidos = set(ids)
    aristas = []
    por_tipo: dict[int, dict] = {}
    palabras = 0
    posiciones = 0
    registros = 0
    for path, entry, payload in iter_typed(root, KIDSOBJDB):
        recs = parse_dok(payload)
        if not recs:
            continue
        inicios = [r[0] for r in recs]
        palabras += len(payload) // 4
        posiciones += posiciones_u32(len(payload))
        import bisect
        por_registro: dict[int, list] = {}
        for pos, valor in iter_refs(payload, conocidos):
            idx = bisect.bisect_right(inicios, pos) - 1
            if idx < 0 or pos >= recs[idx][0] + recs[idx][1]:
                continue
            por_registro.setdefault(idx, []).append((pos - recs[idx][0], valor))
        for idx, (off, size) in enumerate(recs):
            registros += 1
            src = u32_at(payload, off + 0x0C)
            rtype = u32_at(payload, off + 0x10) or 0
            slot = por_tipo.setdefault(rtype, {"registros": 0, "con_aristas": 0, "aristas": 0})
            slot["registros"] += 1
            refs = por_registro.get(idx)
            if not refs:
                continue
            slot["con_aristas"] += 1
            slot["aristas"] += len(refs)
            if len(aristas) < 200000:
                aristas.append({
                    "origen_id": src, "origen_tipo": "0x%08x" % rtype,
                    "destinos": [{"off": p, "id": v, "tipo": "0x%08x" % ids[v][0]}
                                 for p, v in sorted(refs)],
                })
    total_aristas = sum(s["aristas"] for s in por_tipo.values())
    info = {
        "ids": len(ids),
        "registros": registros,
        "palabras_u32": palabras,
        "posiciones_barridas": posiciones,
        "aristas": total_aristas,
        "esperadas_por_azar": posiciones * len(ids) / 4294967296.0,
        "por_tipo": {"0x%08x" % k: v for k, v in
                     sorted(por_tipo.items(), key=lambda kv: -kv[1]["aristas"])
                     if v["aristas"]},
        "muestra": aristas[:2000],
        "segundos": round(time.time() - t0, 2),
    }
    escribe_jsonl(out_dir, "grafo-aristas.jsonl", aristas)
    return info


# ---------------------------------------------------------------------------
# El contenedor KTGL y el save
# ---------------------------------------------------------------------------

def contenedor(root: str, hashes: dict[int, str]) -> dict:
    """Busca los 87 hashes de material en los blobs del contenedor KTGL."""
    from pokopia import container

    idx = os.path.join(root, paths.IDX_NAME)
    binf = os.path.join(root, paths.BIN_NAME)
    if not (os.path.isfile(idx) and os.path.isfile(binf)):
        return {"error": "no hay contenedor KTGL en el romfs indicado"}
    entradas, datos = container.ktgl.read_container(idx, binf)
    patrones = {n: struct.pack("<I", h) for h, n in hashes.items() if n.startswith("BI")}
    t0 = time.time()
    bytes_vistos = 0
    blobs = 0
    esperadas = 0.0
    hits = []
    for i, entrada in enumerate(entradas):
        blob = container.ktgl.unpack_entry(datos, entrada, i)
        if not blob:
            continue
        blobs += 1
        bytes_vistos += len(blob)
        esperadas += expected_hits(len(blob), len(patrones))
        for nombre, patron in patrones.items():
            pos = blob.find(patron)
            while pos >= 0:
                hits.append({"entrada": i, "off": pos, "nombre": nombre})
                pos = blob.find(patron, pos + 1)
    return {
        "entradas": len(entradas),
        "blobs": blobs,
        "bytes": bytes_vistos,
        "hits": len(hits),
        "esperadas_por_azar": esperadas,
        "p_valor": poisson_sf(len(hits), esperadas),
        "detalle": hits[:200],
        "segundos": round(time.time() - t0, 2),
    }


def guardado(save_dir: str, hashes: dict[int, str]) -> dict:
    """Hipotesis 3: que hay en el save alrededor del catalogo.

    Lee `G00/CMNDAT.BIN` (solo lectura), descomprime el cuerpo y mide: (a) la
    region de catalogo, (b) si el cuerpo contiene hashes de material, con tasa
    base, (c) si hay listas de ingredientes pegadas.
    """
    import zlib

    ruta = os.path.join(save_dir, "G00", "CMNDAT.BIN")
    with open(ruta, "rb") as fh:
        bruto = fh.read()
    if bruto[:4] != b"\x87\x76\x22\x31":
        return {"error": "magic de save inesperado", "fichero": os.path.basename(ruta)}
    declarada = struct.unpack_from("<i", bruto, 0x10)[0]
    cuerpo = zlib.decompress(bruto[0x130:declarada])
    patrones = {n: struct.pack("<I", h) for h, n in hashes.items() if n.startswith("BI")}
    cat_off, cat_len = 0x402ED9, 4600
    catalogo = cuerpo[cat_off:cat_off + cat_len]
    valores: dict[int, int] = {}
    for b in catalogo:
        valores[b] = valores.get(b, 0) + 1
    hits = []
    for nombre, patron in patrones.items():
        pos = cuerpo.find(patron)
        while pos >= 0:
            hits.append({"off": pos, "nombre": nombre})
            pos = cuerpo.find(patron, pos + 1)
    # ventanas con 3 o mas hashes de material distintos en 64 B
    ventanas = 0
    posiciones = sorted(h["off"] for h in hits)
    for i, p in enumerate(posiciones):
        grupo = [q for q in posiciones[i:] if q - p < 64]
        if len(grupo) >= 3:
            ventanas += 1
            break
    return {
        "fichero": os.path.basename(ruta),
        "tamano_fichero": len(bruto),
        "longitud_declarada": declarada,
        "cuerpo": len(cuerpo),
        "catalogo_off": "0x%06x" % cat_off,
        "catalogo_bytes": cat_len,
        "catalogo_no_nulos": sum(1 for b in catalogo if b),
        "catalogo_valores": {"0x%02x" % k: v for k, v in sorted(valores.items())},
        "hits_material": len(hits),
        "esperadas_por_azar": expected_hits(len(cuerpo), len(patrones)),
        "ventanas_3_en_64B": ventanas,
        "detalle": hits[:50],
    }


def texto_tecnico(root: str, out_dir: str) -> dict:
    """Busca palabras de ingenieria (no contenido de juego) en los blobs no-GPU.

    Si la tabla de recetas fuese un script o un JSON, apareceria aqui por su
    nombre tecnico. Solo se informa de fichero, entrada y offset.
    """
    agujas = [b"recipe", b"craft", b"ingredient", b"zaisitu", b"requir"]
    t0 = time.time()
    hallazgos = []
    bytes_vistos = 0
    for path in fdata.find_fdata(root):
        with open(path, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(path):
                if entry.type_name in TIPOS_GRAFICOS:
                    continue
                payload = fdata.read_entry(fh, entry)
                bytes_vistos += len(payload)
                bajo = payload.lower()
                for aguja in agujas:
                    pos = bajo.find(aguja)
                    while pos >= 0:
                        hallazgos.append({
                            "fichero": rel(root, path),
                            "entrada": "0x%08x" % entry.name_hash,
                            "tipo": entry.type_name,
                            "off": pos,
                            "aguja": aguja.decode(),
                            "contexto": payload[max(0, pos - 24):pos + 48]
                                        .decode("latin-1").replace("\x00", "."),
                        })
                        pos = bajo.find(aguja, pos + 1)
    return {"agujas": [a.decode() for a in agujas], "bytes": bytes_vistos,
            "hallazgos": len(hallazgos), "detalle": hallazgos[:100],
            "segundos": round(time.time() - t0, 2)}


def buscar(root: str, patrones: dict[str, bytes], incluir_contenedor: bool = False) -> dict:
    """Busca hashes concretos (los que pida el operador) en los blobs no-GPU.

    Es la prueba literal de C1: «busca el hash X como u32 y dime que registro lo
    contiene». Devuelve, por aparicion, fichero, entrada, tipo, offset en el blob
    y —si el blob es un objdb— el registro que lo contiene con su id y tipo.
    """
    t0 = time.time()
    hits = []
    bytes_vistos = 0
    esperadas = 0.0
    blobs = 0
    for path in fdata.find_fdata(root):
        with open(path, "rb", buffering=0) as fh:
            for entry in fdata.iter_entries(path):
                if entry.type_name in TIPOS_GRAFICOS:
                    continue
                payload = fdata.read_entry(fh, entry)
                blobs += 1
                bytes_vistos += len(payload)
                esperadas += expected_hits(len(payload), len(patrones))
                recs = parse_dok(payload)
                inicios = [r[0] for r in recs] if recs else []
                for nombre, patron in patrones.items():
                    pos = payload.find(patron)
                    while pos >= 0:
                        fila = {
                            "fichero": rel(root, path),
                            "entrada": "0x%08x" % entry.name_hash,
                            "tipo": entry.type_name,
                            "off": pos,
                            "patron": nombre,
                        }
                        if inicios:
                            import bisect
                            idx = bisect.bisect_right(inicios, pos) - 1
                            if 0 <= idx < len(recs):
                                off, size = recs[idx]
                                if pos < off + size:
                                    fila.update({
                                        "registro_off": off,
                                        "registro_tamano": size,
                                        "registro_id": u32_at(payload, off + 0x0C),
                                        "registro_tipo": "0x%08x" % (u32_at(payload, off + 0x10) or 0),
                                        "off_en_registro": pos - off,
                                    })
                        hits.append(fila)
                        pos = payload.find(patron, pos + 1)
    info = {
        "patrones": {n: "0x%08x" % struct.unpack("<I", p)[0] for n, p in patrones.items()},
        "blobs": blobs,
        "bytes": bytes_vistos,
        "hits": len(hits),
        "esperadas_por_azar": esperadas,
        "p_valor": poisson_sf(len(hits), esperadas),
        "detalle": hits,
        "segundos": round(time.time() - t0, 2),
    }
    if incluir_contenedor:
        from pokopia import container
        idx = os.path.join(root, paths.IDX_NAME)
        binf = os.path.join(root, paths.BIN_NAME)
        if os.path.isfile(idx) and os.path.isfile(binf):
            entradas, datos = container.ktgl.read_container(idx, binf)
            cont_hits = []
            cont_bytes = 0
            cont_esp = 0.0
            for i, entrada in enumerate(entradas):
                blob = container.ktgl.unpack_entry(datos, entrada, i)
                if not blob:
                    continue
                cont_bytes += len(blob)
                cont_esp += expected_hits(len(blob), len(patrones))
                for nombre, patron in patrones.items():
                    pos = blob.find(patron)
                    while pos >= 0:
                        cont_hits.append({"entrada": i, "off": pos, "patron": nombre})
                        pos = blob.find(patron, pos + 1)
            info["contenedor"] = {
                "bytes": cont_bytes,
                "hits": len(cont_hits),
                "esperadas_por_azar": cont_esp,
                "p_valor": poisson_sf(len(cont_hits), cont_esp),
                "detalle": cont_hits[:50],
            }
    return info


def print_barrido(info: dict, titulo: str) -> None:
    print("--- %s" % titulo)
    print("patrones            %d hash(es) de material" % info["patrones"])
    print("blobs / bytes       %d / %d" % (info["blobs"], info["bytes"]))
    print("hits                %d (fuera del diccionario: %d)"
          % (info["hits"], info.get("hits_fuera_del_diccionario", 0)))
    print("esperadas por azar  %.3f" % info["esperadas_por_azar"])
    print("p-valor Poisson     %.4g (sin diccionario: %.4g)"
          % (info["p_valor"], info.get("p_valor_sin_diccionario", info["p_valor"])))
    print("blobs con hits      %d" % info["blobs_con_hits"])
    print("segundos            %s" % info["segundos"])


def todo(root: str, out_dir: str, save_dir: str | None) -> dict:
    """Las sondas en orden, con tiempos. Es lo que demuestra C5 (< 10 min)."""
    tiempos: dict[str, float] = {}
    t_global = time.time()

    def marca(nombre: str, t0: float) -> None:
        tiempos[nombre] = round(time.time() - t0, 2)
        print("[%6.1f s] %s" % (tiempos[nombre], nombre), flush=True)

    t0 = time.time()
    info_censo = census(root)
    marca("censo (%d entradas en %d ficheros)"
          % (info_censo["total_entradas"], info_censo["total_ficheros"]), t0)
    write_json(out_dir, "censo.json", info_censo)

    t0 = time.time()
    tabla = read_entities(root)
    meta, hashes = tabla["meta"], tabla["hashes"]
    marca("entidades (%d nombres, %d hashes presentes)"
          % (meta["nombres_total"], meta["hashes_presentes"]), t0)
    write_json(out_dir, "entidades-meta.json", meta)
    diccionario = (meta["fichero"], meta["entrada"], meta["registro"])

    t0 = time.time()
    ctrl = control_positivo(root, hashes)
    comprobar_control(ctrl)
    marca("control positivo (%d/%d detectados, blob %s)"
          % (ctrl.get("detectados_en_el_sintetico", 0), ctrl.get("patrones_inyectados", 0),
             "limpio" if ctrl.get("blob_limpio") else "SUCIO"), t0)
    write_json(out_dir, "control-positivo.json", ctrl)

    t0 = time.time()
    xref = resumen_xref(root, hashes, out_dir)
    marca("xref objdb (%d registros, %d refs a entidad)"
          % (xref["registros"], xref["refs_entidad"]), t0)
    write_json(out_dir, "xref.json", xref)

    t0 = time.time()
    bar = barrido(root, hashes, None, set(TIPOS_GRAFICOS), None, diccionario)
    marca("barrido sin GPU (%d blobs, %d hits fuera del diccionario)"
          % (bar["blobs"], bar["hits_fuera_del_diccionario"]), t0)
    secciones = bar.pop("secciones")
    escribe_jsonl(out_dir, "barrido-hits.jsonl", secciones)
    write_json(out_dir, "barrido.json", bar)

    t0 = time.time()
    cont = contenedor(root, hashes)
    marca("contenedor KTGL (%d hits / %.2f esperados)"
          % (cont.get("hits", -1), cont.get("esperadas_por_azar", 0)), t0)
    write_json(out_dir, "contenedor.json", cont)

    t0 = time.time()
    tip = tipos_registro(root, out_dir)
    marca("tipos de registro (%d tipos)" % tip["tipos"], t0)

    t0 = time.time()
    graf = grafo_ids(root, out_dir)
    marca("grafo por id (%d aristas / %.0f esperadas)"
          % (graf["aristas"], graf["esperadas_por_azar"]), t0)
    write_json(out_dir, "grafo.json",
               {k: v for k, v in graf.items() if k not in ("muestra", "por_tipo")})

    t0 = time.time()
    txt = texto_tecnico(root, out_dir)
    os.makedirs("local-no-abrir", exist_ok=True)
    escribe_jsonl("local-no-abrir/recetas", "texto.jsonl", txt.pop("detalle"))
    marca("texto tecnico (%d hallazgos)" % txt["hallazgos"], t0)
    write_json(out_dir, "texto.json", txt)

    if save_dir:
        t0 = time.time()
        guar = guardado(save_dir, hashes)
        marca("guardado (%d hits de material, %d no nulos en catalogo)"
              % (guar.get("hits_material", -1), guar.get("catalogo_no_nulos", -1)), t0)
        write_json(out_dir, "guardado.json", guar)
    else:
        print("[   --  ] guardado: sin PKP_SAVE, no se mide", flush=True)

    tiempos["total"] = round(time.time() - t_global, 2)
    print("[%6.1f s] TOTAL" % tiempos["total"])
    write_json(out_dir, "tiempos.json", tiempos)
    return tiempos


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Sondas de recetas de crafteo (solo lectura).")
    ap.add_argument("--romfs", default=None, help="raiz del romfs (por defecto PKP_ROMFS)")
    ap.add_argument("--out", default=OUT_DIR_DEFAULT, help="carpeta de salidas")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("censo", help="cabeceras de los .fdata")
    sub.add_parser("entidades", help="tabla nombre->hash de entidades")
    sub.add_parser("diccionario", help="mapa del registro del diccionario")
    sub.add_parser("xref", help="que registros citan hashes de material")
    barrido_ap = sub.add_parser("barrido", help="hash de material como u32 en todos los blobs")
    barrido_ap.add_argument("--solo-graficos", action="store_true",
                            help="solo los tipos de carga de GPU")
    barrido_ap.add_argument("--incluir-graficos", action="store_true",
                            help="todos los tipos (por defecto se omiten los de GPU)")
    barrido_ap.add_argument("--limite-mb", type=int, default=None,
                            help="corta el barrido tras N MB descomprimidos (muestreo)")
    sub.add_parser("tipos", help="histograma de tipos de registro del objdb")
    sub.add_parser("grafo", help="¿los registros del objdb se referencian por id?")
    sub.add_parser("contenedor", help="hash de material en los blobs del contenedor KTGL")
    sub.add_parser("texto", help="palabras tecnicas (recipe/craft) en los blobs no-GPU")
    buscar_ap = sub.add_parser("buscar", help="hash concreto en los blobs (prueba literal de C1)")
    buscar_ap.add_argument("--hash", action="append", default=[], metavar="0xXXXXXXXX",
                           help="hash u32 a buscar (repetible)")
    buscar_ap.add_argument("--nombre", action="append", default=[],
                           help="nombre de entidad: se calcula su hash con kt_hash (repetible)")
    buscar_ap.add_argument("--contenedor", action="store_true",
                           help="busca tambien en los blobs del contenedor KTGL")
    guardado_ap = sub.add_parser("guardado", help="hipotesis 3: el save")
    guardado_ap.add_argument("--save", default=os.environ.get("PKP_SAVE"),
                             help="carpeta del slot de guardado (o PKP_SAVE)")
    todo_ap = sub.add_parser("todo", help="todas las sondas en orden, con tiempos")
    todo_ap.add_argument("--save", default=os.environ.get("PKP_SAVE"),
                         help="carpeta del slot de guardado (o PKP_SAVE)")
    args = ap.parse_args(argv)

    root = romfs_root(args.romfs)
    paths.guard_writable(os.path.abspath(args.out))

    if args.cmd == "censo":
        info = census(root)
        print_census(info)
        print("json:", write_json(args.out, "censo.json", info))
        return 0

    if args.cmd == "entidades":
        tabla = read_entities(root)
        meta = tabla["meta"]
        print("tabla de entidades: %d nombres en %s entrada %s, registro +0x%x (%d B)"
              % (meta["nombres_total"], meta["fichero"], meta["entrada"],
                 meta["registro"], meta["tamano"]))
        print("hashes presentes como u32 LE en el mismo registro: %d/%d"
              % (meta["hashes_presentes"], meta["nombres_total"]))
        print("prefijos:", json.dumps(meta["prefijos"], ensure_ascii=False))
        print("segundos:", meta["segundos"])
        print("json:", write_json(args.out, "entidades-meta.json", meta))
        return 0
    if args.cmd == "diccionario":
        info = layout_entidades(root, args.out)
        tramos = info.pop("tramos_1kb")
        print(json.dumps(info, indent=2, ensure_ascii=False))
        print("densidad de ceros por tramo de 1 KB (off: ceros/bytes):")
        for t in tramos:
            print("  +0x%05x  %4d/%4d" % (t["off"], t["ceros"], t["bytes"]))
        return 0

    if args.cmd == "xref":
        tabla = read_entities(root)
        info = resumen_xref(root, tabla["hashes"], args.out)
        for clave in ("payloads_objdb", "registros", "palabras_u32", "posiciones_barridas",
                      "refs_entidad", "esperadas_por_azar", "registros_diccionario",
                      "refs_fuera_diccionario", "blobs_fuera_diccionario",
                      "posiciones_fuera_diccionario", "esperadas_fuera_diccionario",
                      "p_valor_fuera_diccionario", "registros_con_ref_bi",
                      "registros_con_2o_mas_bi",
                      "materiales_distintos_citados", "entidades_distintas_citadas",
                      "segundos"):
            print("%-30s %s" % (clave, info[clave]))
        print("tipos de registro (los 10 con mas refs):")
        for tipo, slot in list(info["por_tipo"].items())[:10]:
            print("  %s  registros=%-7d con_refs=%-6d refs=%d"
                  % (tipo, slot["registros"], slot["con_refs"], slot["refs"]))
        resto = {k: v for k, v in info.items() if k not in ("filas", "por_tipo")}
        print("json:", write_json(args.out, "xref.json", resto))
        return 0

    if args.cmd == "barrido":
        tabla = read_entities(root)
        hashes = tabla["hashes"]
        meta = tabla["meta"]
        diccionario = (meta["fichero"], meta["entrada"], meta["registro"])
        ctrl = control_positivo(root, hashes)
        print("control positivo:", json.dumps(ctrl, ensure_ascii=False))
        if args.solo_graficos:
            tipos = set(TIPOS_GRAFICOS)
            etiqueta = "solo carga de GPU"
        elif args.incluir_graficos:
            tipos = None
            etiqueta = "todos los tipos"
        else:
            tipos = None
            etiqueta = "todos menos carga de GPU"
        limite = args.limite_mb * (1 << 20) if args.limite_mb else None
        if args.solo_graficos:
            tipos = set(TIPOS_GRAFICOS)
            excluir: set[str] = set()
            etiqueta = "solo carga de GPU"
        elif args.incluir_graficos:
            tipos = None
            excluir = set()
            etiqueta = "todos los tipos"
        else:
            tipos = None
            excluir = set(TIPOS_GRAFICOS)
            etiqueta = "todos menos carga de GPU"
        info = barrido(root, hashes, tipos, excluir, limite, diccionario)
        print_barrido(info, "barrido (%s)" % etiqueta)
        secciones = info.pop("secciones")
        escribe_jsonl(args.out, "barrido-hits.jsonl", secciones)
        print("json:", write_json(args.out, "barrido.json", info))
        return 0

    if args.cmd == "tipos":
        info = tipos_registro(root, args.out)
        print("registros: %d, tipos: %d, %.1f s"
              % (info["registros"], info["tipos"], info["segundos"]))
        print("%-12s %9s %12s  tamanos mas frecuentes" % ("tipo", "registros", "bytes med."))
        for fila in info["filas"]:
            top = ", ".join("%d B x%d" % (t["bytes"], t["registros"]) for t in fila["tamanos_top"])
            print("%-12s %9d %12.1f  %s"
                  % (fila["tipo"], fila["registros"], fila["tamano_medio"], top))
        return 0

    if args.cmd == "grafo":
        info = grafo_ids(root, args.out)
        resumen = {k: v for k, v in info.items() if k not in ("muestra", "por_tipo")}
        print(json.dumps(resumen, indent=2, ensure_ascii=False))
        print("tipos con aristas:")
        for tipo, slot in info["por_tipo"].items():
            print("  %s  registros=%-7d con_aristas=%-6d aristas=%d"
                  % (tipo, slot["registros"], slot["con_aristas"], slot["aristas"]))
        print("json:", write_json(args.out, "grafo.json", resumen))
        return 0

    if args.cmd == "contenedor":
        tabla = read_entities(root)
        info = contenedor(root, tabla["hashes"])
        print(json.dumps(info, indent=2, ensure_ascii=False))
        print("json:", write_json(args.out, "contenedor.json", info))
        return 0

    if args.cmd == "texto":
        info = texto_tecnico(root, args.out)
        detalle = info.pop("detalle")
        # el contexto puede traer texto del juego: fuera del arbol versionado
        os.makedirs("local-no-abrir", exist_ok=True)
        escribe_jsonl("local-no-abrir/recetas", "texto.jsonl", detalle)
        print(json.dumps(info, indent=2, ensure_ascii=False))
        print("detalle -> local-no-abrir/recetas/texto.jsonl")
        print("json:", write_json(args.out, "texto.json", info))
        return 0

    if args.cmd == "guardado":
        if not args.save:
            print("falta --save <carpeta del slot> o PKP_SAVE", file=sys.stderr)
            return 2
        tabla = read_entities(root)
        info = guardado(args.save, tabla["hashes"])
        print(json.dumps(info, indent=2, ensure_ascii=False))
        print("json:", write_json(args.out, "guardado.json", info))
        return 0

    if args.cmd == "buscar":
        patrones: dict[str, bytes] = {}
        for texto in args.hash:
            try:
                valor = int(texto, 16)
            except ValueError:
                print("hash no interpretable: %r" % texto, file=sys.stderr)
                return 2
            patrones["0x%08x" % valor] = struct.pack("<I", valor)
        for nombre in args.nombre:
            valor = kt_hash(nombre)
            patrones[nombre] = struct.pack("<I", valor)
        if not patrones:
            print("da al menos un --hash o un --nombre", file=sys.stderr)
            return 2
        info = buscar(root, patrones, args.contenedor)
        print(json.dumps({k: v for k, v in info.items() if k != "detalle"},
                         indent=2, ensure_ascii=False))
        for fila in info["detalle"]:
            print("  ", json.dumps(fila, ensure_ascii=False))
        print("json:", write_json(args.out, "buscar.json", info))
        return 0

    if args.cmd == "todo":
        todo(root, args.out, args.save)
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
