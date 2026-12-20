#!/usr/bin/env python3
"""Personajes de Pokopia: tabla de definicion de forma y cadena de assets del modelo.

Herramienta de SOLO LECTURA sobre el dump (no escribe en el dump, ni en el save,
ni en el contenedor). Usa `pokopia.fdata` (contenedor PDRK/IDRK) y `pokopia.g1t`
(lector G1T) del kit; todo lo demas es stdlib.

Que resuelve (medido el 2026-12-19 sobre el dump 3.0.0 y contrastado con 2.0.1a):

1. La tabla de definiciones de personaje (la que *Play as Pokemon* llama
   `DEF_TABLE`): una entrada del contenedor `LD_C0_R.BIN` con cabecera
   `u32 count = 1001 | u32 version = 3 | 56 B a cero` y filas de `stride` B
   (296 en 3.0.0, 280 en 2.0.1a; las filas 1..1000 son las formas).
   Por fila (offset segun version, ver TABLAS):
     DEF_MODEL_PKG (u16)  paquete del modelo: la build del modelo no construye
                          nada mientras no este cargado
     DEF_RES       (u16)  recurso de animacion (motion set)
     DEF_RUN       (f32)  velocidad de carrera (m/s)
     DEF_WALK      (f32)  velocidad de andar (m/s)
   Los nombres y offsets de campo son los de `recompia/play-as-pokemon/src/layout.h`
   de cycalo/Pokopia-Editor (GPL-3.0; aqui solo se usan los hechos de layout).

2. La cadena de assets de un modelo dentro de los kidsobjdb (KOD, tipo
   0x20a6a0bb; lector propio, formato KOD publico de cycalo/Pokopia-Editor
   `pokopia_models.py`, GPL-3.0, y del informe t_2dd53849 del kit):
     objeto modelo (0xd40b3c8f)
       .KTGLModelDataResourceHash                 -> g1m (tipo 0x563bdef1)
       .TexturesRenderStateObjectHash             -> objeto 0x3059b9c3
     objeto 0x3059b9c3
       .TextureBindTableCSVFileResourceHash       -> ktid (tipo 0x8e39aa37)
     ktid = pares (u32 slot, u32 objeto de textura)
     objeto de textura (0xff7dbfd4)
       .KTGLTexContextResourceHash                -> g1t (tipo 0xafbec60c)
     g1t -> archivo .fdata, offset de la entrada, tamano, dimensiones, mips y
            formato de bloque (BC).

3. El puente forma -> objeto modelo (medido en 3.0.0, informe t_4f07ea2a):
     fila de definicion .DEF_MODEL_PKG (paquete 1..0x3fe)
       -> tabla de nombres de paquete (BD #0x55; entrada contenedor #521 en 3.0.0)
          = "PM00130_GYARADOSU_00_00" (610 nombres en 1024 filas)
       -> kth(nombre) = hash 31-base
       -> cargador de personajes (objeto KOD 0x61ad16cf, eid 0x6d011726):
          indice en CharacterSettingLoaderObjectNameHashArray (2267)
         .prop 0x8f9f2da6 -> objeto 0xd186ceeb
            .prop 0x68a6f779[0] -> objeto 0xc4b9b28d
               .prop 0x0b6e1578[0] -> objeto modelo 0xd40b3c8f -> cadena() arriba.
   El codigo 3.0.0 que usa la tabla #0x55 es `0x98d4a0` (FN_PKG_REQ: valida
   1<=pkg<=0x3fe, toma la fila pkg y hashea la cadena); `0xbbb02c` y `0xbd34bc`
   llevan las entradas de contenedor de las tablas #0x55 (0x209=521) y #0x111
   (0x47b=1147). `0x8af6c2ab` es la lista de nombres; `0x8f9f2da6` la de objetos.

Uso:
    python tools/modelos/personajes.py formas --romfs <romfs> --form 1 --form 2 --form 121
    python tools/modelos/personajes.py ruta   --romfs <romfs> --form 121 --form 2 --form 3
    python tools/modelos/personajes.py cadena --romfs <romfs> --model-oid 0x7df793a7
    python tools/modelos/personajes.py cuenta --romfs <romfs> [--catalogo ../../ref/pap_forms.h]
"""
from __future__ import annotations

import argparse
import os
import re
import struct
import sys

try:
    from pokopia import fdata, g1t as g1t_mod
except ImportError:  # ejecutado como script desde tools/modelos/
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from pokopia import fdata, g1t as g1t_mod

T_KOD = 0x20A6A0BB
T_KTID = 0x8E39AA37
T_G1T = 0xAFBEC60C
T_MODEL = 0xD40B3C8F
T_TEXSTATE = 0x3059B9C3
T_TEXOBJ = 0xFF7DBFD4

# Puente forma -> modelo (medido en 3.0.0, ver informe t_4f07ea2a):
#   fila de definicion: DEF_MODEL_PKG (u16) -> fila de la tabla de paquetes (BD #0x55,
#   entrada contenedor #521) -> nombre "PM00130_GYARADOSU_00_00" -> kth() -> indice en
#   el cargador de personajes (objeto 0x61ad16cf de la entrada KOD 0x6d011726):
#     prop 0x8f9f2da6[idx] -> objeto 0xd186ceeb
#       .0x68a6f779[0]    -> objeto 0xc4b9b28d (character setting)
#         .0x0b6e1578[0]  -> objeto 0xd40b3c8f (modelo) -> cadena()
T_D186CEEB = 0xD186CEEB
T_CHARSET = 0xC4B9B28D
LOADER_EID = 0x6D011726
LOADER_OID = 0x61AD16CF
P_LOADER_NAMES = 0x8AF6C2AB
P_LOADER_OBJS = 0x8F9F2DA6
P_CHARSET_OBJ = 0x68A6F779
P_CHARSET_MODEL = 0x0B6E1578

# offsets por version (layout.h de Play as Pokemon; se eligen por el stride de la tabla)
TABLAS = {
    296: dict(nombre="3.0.0", pkg=0xD4, res=0xE6, run=0x8C, walk=0xB8),
    280: dict(nombre="2.0.1a", pkg=0xC6, res=0xD8, run=0x80, walk=0xAC),
}


def kth(nombre: str) -> int:
    """Hash KT de un nombre: h = sum(byte_i * 31^(i+1)) mod 2^32."""
    h, f = 0, 31
    for c in nombre.encode("utf-8"):
        h = (h + c * f) & 0xFFFFFFFF
        f = (f * 31) & 0xFFFFFFFF
    return h


P_KTGLMODEL = kth("KTGLModelDataResourceHash")
P_TEXSTATE = kth("TexturesRenderStateObjectHash")
P_KTID = kth("TextureBindTableCSVFileResourceHash")
P_G1T = kth("KTGLTexContextResourceHash")

SIZES = {0: 1, 1: 1, 2: 1, 3: 2, 4: 4, 5: 4, 8: 4, 10: 16}


# ------------------------------------------------------------------ contenedor
def tabla_definiciones(romfs: str):
    """Busca en LD_C0_R.BIN la tabla de definiciones de personaje por su geometria."""
    from pokopia.container import read_index, unpack_entry
    idx = read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    with open(os.path.join(romfs, "LD_C0_R.BIN"), "rb") as fh:
        bd = fh.read()
    halladas = []
    for i, e in enumerate(idx):
        if e.raw_size < 64 + 1001 * 16 or e.raw_size > 64 + 1001 * 512:
            continue
        try:
            b = unpack_entry(bd, e, index=i)
        except Exception:
            continue
        if len(b) < 64 + 1001 * 16 or any(b[8:64]):
            continue
        cnt, ver = struct.unpack_from("<II", b, 0)
        if cnt == 1001 and ver == 3 and (len(b) - 64) % 1001 == 0:
            stride = (len(b) - 64) // 1001
            if stride in TABLAS:
                halladas.append((i, stride, b))
    return halladas


def tabla_paquetes(romfs: str):
    """Tabla de nombres de paquete (tabla de BD #0x55; entrada contenedor #521 en 3.0.0).

    Geometria: cabecera `u32 1024 | u32 3 | 56 B a cero`, despues 1024 filas de 8 B
    desde +0x40: `i32 offset` (relativo al inicio de la fila) a una cadena ASCII
    terminada en NUL y `u32 flags` (0x0101 cuando la fila tiene nombre; 0 si vacia).
    El codigo del juego (main 3.0.0, `0x98d4a0`, funcion FN_PKG_REQ) valida
    `1 <= pkg <= 0x3fe`, lee la fila `pkg` de la tabla #0x55 y hashea la cadena con
    el hash 31-base. El constructor de la tabla #0x55 (`0xbbaee0`) toma la entrada
    de contenedor del metodo de clase `0xbbb02c` (0x209 = 521). Devuelve (indice,
    [nombre|None] * 1024).
    """
    from pokopia.container import read_index, unpack_entry
    idx = read_index(os.path.join(romfs, "LI_C0_R.IDX"))
    with open(os.path.join(romfs, "LD_C0_R.BIN"), "rb") as fh:
        bd = fh.read()
    for i, e in enumerate(idx):
        if not (64 + 1024 * 8 + 1000 <= e.raw_size <= 64 + 1024 * 8 + 200000):
            continue
        try:
            b = unpack_entry(bd, e, index=i)
        except Exception:
            continue
        if len(b) < 64 + 1024 * 8:
            continue
        cnt, ver = struct.unpack_from("<II", b, 0)
        if cnt != 1024 or ver != 3:
            continue
        filas = []
        validos = 0
        for k in range(1024):
            o = 0x40 + 8 * k
            off, flags = struct.unpack_from("<iI", b, o)
            s = None
            if flags & 0xFFFF:
                p = o + off
                if 0 <= p < len(b):
                    q = b.find(b"\0", p)
                    if q > p and q - p < 64:
                        try:
                            s = b[p:q].decode("ascii")
                        except Exception:
                            s = None
                        if s is not None and not re.fullmatch(r"[A-Z0-9_]+", s):
                            s = None
            if s:
                validos += 1
            filas.append(s)
        if validos >= 500:
            return i, filas
    return None, []


def _primer_objeto(kod: "Kod", oid: int, tipo: int | None = None):
    for eid, ot, vals in kod.tipos().get(oid, []):
        if tipo is None or ot == tipo:
            return eid, ot, vals
    return None


def cargar_cargador_paquetes(kod: "Kod"):
    """Objeto 0x61ad16cf (eid 0x6d011726): tabla de 2267 paquetes de personaje.

    Devuelve (nombres, oids_d186): `nombres[i]` es el kth() del nombre del paquete y
    `oids_d186[i]` el oid del objeto 0xd186ceeb que cuelga del mismo.
    """
    obj = _primer_objeto(kod, LOADER_OID)
    if not obj or obj[0] != LOADER_EID:
        return None
    vals = obj[2]
    nombres = vals.get(P_LOADER_NAMES)
    objs = vals.get(P_LOADER_OBJS)
    if not nombres or not objs or len(nombres) != len(objs):
        return None
    return nombres, objs


def resolver_paquete(kod: "Kod", pkg: int, filas_pkg, cargador):
    """pkg (DEF_MODEL_PKG) -> nombre -> hash -> objeto 0xd186ceeb -> 0xc4b9b28d -> modelo.

    Devuelve dict con pkg, nombre, idx, oid_d186, oid_charset, model_oid; o dict con
    'err' si algun salto no existe.
    """
    r = dict(pkg=pkg)
    if pkg <= 0 or pkg >= len(filas_pkg):
        r["err"] = "pkg_fuera_de_rango"
        return r
    nombre = filas_pkg[pkg]
    if not nombre:
        r["err"] = "pkg_sin_nombre"
        return r
    r["nombre"] = nombre
    h = kth(nombre)
    r["hash"] = h
    if not cargador:
        r["err"] = "sin_cargador"
        return r
    nombres, oids_d186 = cargador
    try:
        idx = nombres.index(h)
    except ValueError:
        r["err"] = "nombre_no_en_cargador"
        return r
    r["idx"] = idx
    oid_d186 = oids_d186[idx]
    r["oid_d186"] = oid_d186
    o1 = _primer_objeto(kod, oid_d186, T_D186CEEB)
    if not o1:
        r["err"] = "sin_objeto_d186ceeb"
        return r
    ch = o1[2].get(P_CHARSET_OBJ, [])
    if not ch:
        r["err"] = "d186_sin_charset"
        return r
    oid_charset = ch[0]
    r["oid_charset"] = oid_charset
    o2 = _primer_objeto(kod, oid_charset, T_CHARSET)
    if not o2:
        r["err"] = "sin_objeto_c4b9b28d"
        return r
    mo = o2[2].get(P_CHARSET_MODEL, [])
    if not mo:
        r["err"] = "charset_sin_modelo"
        return r
    oid_modelo = mo[0]
    r["oid_modelo_ref"] = oid_modelo
    o3 = _primer_objeto(kod, oid_modelo, T_MODEL)
    if not o3:
        r["err"] = "sin_objeto_d40b3c8f"
        return r
    r["model_oid"] = oid_modelo
    return r


def resolver_forma(romfs: str, form: int, defs=None, pkgtab=None, kod: "Kod" | None = None,
                   cargador=None):
    """Fila `form` de la tabla de definiciones -> dict con la ruta hasta model_oid."""
    halladas = defs if defs is not None else tabla_definiciones(romfs)
    if not halladas:
        return dict(form=form, err="sin_tabla_definiciones")
    ti, stride, tb = halladas[0]
    off = TABLAS[stride]
    r = tb[64 + form * stride:64 + (form + 1) * stride]
    if len(r) < stride:
        return dict(form=form, err="forma_fuera_de_tabla")
    pkg = struct.unpack_from("<H", r, off["pkg"])[0]
    res = struct.unpack_from("<H", r, off["res"])[0]
    run = struct.unpack_from("<f", r, off["run"])[0]
    walk = struct.unpack_from("<f", r, off["walk"])[0]
    out = dict(form=form, pkg=pkg, res=res, run=run, walk=walk, tabla_entrada=ti, stride=stride)
    if pkgtab is None:
        pkgtab = tabla_paquetes(romfs)
    if kod is None:
        kod = Kod(romfs)
        kod.tipos()
    if cargador is None:
        cargador = cargar_cargador_paquetes(kod)
    out.update(resolver_paquete(kod, pkg, pkgtab[1], cargador))
    out.pop("pkg", None)
    out["pkg"] = pkg
    return out


def _cuenta_g1t_modelo(kod: "Kod", fmap, model_oid: int):
    """Cuenta g1t presentes en .fdata colgando de un objeto modelo (sin abrir cada g1t)."""
    mo = _primer_objeto(kod, model_oid, T_MODEL)
    if not mo:
        return None
    ts = mo[2].get(P_TEXSTATE, [None])[0]
    ots = _primer_objeto(kod, ts) if ts else None
    if not ots:
        return 0
    kh = ots[2].get(P_KTID, [None])[0]
    fe = fmap.get((T_KTID, kh)) if kh else None
    if not fe:
        return 0
    kb = fdata.read_entry_from(fe[0], fe[1])
    n = 0
    for j in range(len(kb) // 8):
        _slot, tobj = struct.unpack_from("<II", kb, 8 * j)
        to = _primer_objeto(kod, tobj)
        if not to:
            continue
        gh = to[2].get(P_G1T, [None])[0]
        if gh and (T_G1T, gh) in fmap:
            n += 1
    return n


# ------------------------------------------------------------------ KOD (kidsobjdb)
def _iter_kod_entries(romfs: str):
    for p in fdata.find_fdata(romfs):
        for e in fdata.iter_entries(p):
            if e.type_ktid == T_KOD:
                yield p, e


def parse_objects(d: bytes):
    """{oid: (type, {prop_hash: [u32] | ('bytes', n)})} de un kidsobjdb."""
    out = {}
    for m in re.finditer(b"IDOK0000", d):
        o = m.start()
        if o + 0x18 > len(d):
            break
        size, oid, otype, n = struct.unpack_from("<IIII", d, o + 8)
        if o + 0x18 + 12 * n > len(d):
            continue
        props = [struct.unpack_from("<III", d, o + 0x18 + 12 * j) for j in range(n)]
        pos = o + 0x18 + 12 * n
        vals = {}
        ok = True
        for t, cnt, name in props:
            s = SIZES.get(t)
            if s is None or pos + s * cnt > len(d):
                ok = False
                break
            if t in (4, 5, 8):
                vals[name] = list(struct.unpack_from("<%dI" % cnt, d, pos))
            elif t == 3:
                vals[name] = list(struct.unpack_from("<%dH" % cnt, d, pos))
            else:
                vals[name] = ("bytes", cnt)
            pos += s * cnt
        if ok:
            out[oid] = (otype, vals)
    return out


class Kod:
    """Indice perezoso de los kidsobjdb del dump: oid -> [(eid, type, props)]."""

    def __init__(self, romfs: str):
        self.romfs = romfs
        self.por_oid: dict[int, list[tuple[int, int, dict]]] = {}
        self.por_eid: dict[int, tuple[str, object, dict]] = {}
        self.cuenta = 0
        self.leidos = 0
        self._todo_cargado = False
        for p, e in _iter_kod_entries(romfs):
            self.cuenta += 1

    def _cargar(self, p, e):
        if e.name_hash in self.por_eid:
            return self.por_eid[e.name_hash][2]
        d = fdata.read_entry_from(p, e)
        objs = parse_objects(d)
        self.por_eid[e.name_hash] = (p, e, objs)
        self.leidos += 1
        for oid, (ot, vals) in objs.items():
            self.por_oid.setdefault(oid, []).append((e.name_hash, ot, vals))
        return objs

    def buscar(self, oid: int):
        if oid in self.por_oid:
            return self.por_oid[oid]
        if self._todo_cargado:
            return []
        for p, e in _iter_kod_entries(self.romfs):
            if e.name_hash in self.por_eid:
                continue
            objs = self._cargar(p, e)
            if oid in objs:
                return self.por_oid[oid]
        return []

    def tipos(self):
        """Escanea todo (para recuentos); cachea el resultado."""
        if self._todo_cargado:
            return self.por_oid
        for p, e in _iter_kod_entries(self.romfs):
            if e.name_hash not in self.por_eid:
                self._cargar(p, e)
        self._todo_cargado = True
        return self.por_oid


def indice_fdata(romfs: str):
    m = {}
    for p in fdata.find_fdata(romfs):
        for e in fdata.iter_entries(p):
            m[(e.type_ktid, e.name_hash)] = (p, e)
    return m


def _g1t_fila(ge, gen, romfs):
    gp, _ = ge
    gb = fdata.read_entry_from(gp, gen)
    gf = g1t_mod.parse(gb)
    t = gf.textures[0]
    return dict(archivo=os.path.basename(gp), offset=gen.offset, entry_size=gen.entry_size,
                usize=gen.uncompressed_size, ancho=t.width, alto=t.height,
                mips=t.mip_count, formato=t.format.name, code=t.format.code, ntex=len(gf.textures))


def cadena(romfs: str, model_oid: int, kod: Kod | None = None, fmap=None, verbose=True):
    """Sigue modelo -> texstate -> ktid -> texturas -> g1t -> entrada .fdata."""
    kod = kod or Kod(romfs)
    fmap = fmap or indice_fdata(romfs)

    def show(msg):
        if verbose:
            print(msg)

    cand = kod.buscar(model_oid)
    if not cand:
        show("objeto 0x%08x no encontrado en ningun kidsobjdb" % model_oid)
        return None
    eid, otype, vals = cand[0]
    g1m = vals.get(P_KTGLMODEL, [None])[0]
    texstate = vals.get(P_TEXSTATE, [None])[0]
    show("modelo   oid 0x%08x eid 0x%08x type 0x%08x  g1m=0x%08x texstate=0x%08x"
         % (model_oid, eid, otype, g1m or 0, texstate or 0))
    res = dict(model_oid=model_oid, eid=eid, otype=otype, g1m=g1m, g1t=[])
    if g1m and (0x563BDEF1, g1m) in fmap:
        p, e = fmap[(0x563BDEF1, g1m)]
        show("  g1m    entrada %s off 0x%06x usize %d" % (os.path.basename(p), e.offset, e.uncompressed_size))
    ts = kod.buscar(texstate) if texstate else []
    if not ts:
        show("  texstate no encontrado")
        return res
    _, tst, tvals = ts[0]
    kh = tvals.get(P_KTID, [None])[0]
    show("  texstate oid 0x%08x type 0x%08x  ktid=0x%08x" % (texstate, tst, kh or 0))
    res["ktid"] = kh
    fe = fmap.get((T_KTID, kh))
    if not fe:
        show("  ktid sin entrada .fdata")
        return res
    p, e = fe
    kb = fdata.read_entry_from(p, e)
    if len(kb) % 8:
        show("  ktid con longitud no multiple de 8: %d" % len(kb))
    pares = [struct.unpack_from("<II", kb, 8 * i) for i in range(len(kb) // 8)]
    show("  ktid   entrada %s off 0x%06x usize %d  pares=%d" % (os.path.basename(p), e.offset, e.uncompressed_size, len(pares)))
    res["pares"] = len(pares)
    for slot, tobj in pares:
        cands = kod.buscar(tobj)
        if not cands:
            show("    slot %3d texobj 0x%08x sin objeto" % (slot, tobj))
            continue
        _, tot, tvals2 = cands[0]
        gh = tvals2.get(P_G1T, [None])[0]
        ge = fmap.get((T_G1T, gh)) if gh else None
        if not ge:
            show("    slot %3d texobj 0x%08x g1t 0x%08x sin .fdata" % (slot, tobj, gh or 0))
            continue
        fila = _g1t_fila(ge, ge[1], romfs)
        fila.update(slot=slot, texobj=tobj, g1t=gh)
        res["g1t"].append(fila)
        show("    slot %3d texobj 0x%08x g1t 0x%08x  %s off 0x%08x usize %8d  %-5s %4dx%-4d mips=%d (0x%02x)"
             % (slot, tobj, gh, fila["archivo"], fila["offset"], fila["usize"], fila["formato"], fila["ancho"], fila["alto"], fila["mips"], fila["code"]))
    return res


def _formas(romfs: str, forms, verbose=True):
    halladas = tabla_definiciones(romfs)
    if not halladas:
        print("tabla de definiciones de personaje NO encontrada")
        return 1
    for i, stride, b in halladas:
        off = TABLAS[stride]
        print("tabla de definiciones: entrada contenedor #%d, count 1001, version 3, stride %d (%s)"
              % (i, stride, off["nombre"]))
        for f in forms:
            r = b[64 + f * stride:64 + (f + 1) * stride]
            pkg, res, run, walk = struct.unpack_from("<H", r, off["pkg"])[0], struct.unpack_from("<H", r, off["res"])[0], \
                struct.unpack_from("<f", r, off["run"])[0], struct.unpack_from("<f", r, off["walk"])[0]
            print("  forma %4d: DEF_MODEL_PKG=%-5d DEF_RES=%-5d run=%.2f walk=%.2f" % (f, pkg, res, run, walk))
    return 0


def _ruta(romfs: str, forms, verbose=True):
    defs = tabla_definiciones(romfs)
    if not defs:
        print("tabla de definiciones de personaje NO encontrada")
        return 1
    pkg_i, filas_pkg = tabla_paquetes(romfs)
    if pkg_i is None:
        print("tabla de nombres de paquete NO encontrada")
        return 1
    kod = Kod(romfs)
    kod.tipos()
    cargador = cargar_cargador_paquetes(kod)
    fmap = indice_fdata(romfs)
    for f in forms:
        r = resolver_forma(romfs, f, defs, (pkg_i, filas_pkg), kod, cargador)
        print("forma %d: DEF_MODEL_PKG=%s DEF_RES=%s run=%.2f walk=%.2f"
              % (f, r.get("pkg"), r.get("res", 0), r.get("run", 0.0), r.get("walk", 0.0)))
        if "err" in r:
            print("  [NP] %s" % r["err"])
            continue
        print("  pkg %d -> nombre %s (hash 0x%08x, indice %d en el cargador de personajes)"
              % (r["pkg"], r["nombre"], r["hash"], r["idx"]))
        print("  0xd186ceeb 0x%08x -> 0xc4b9b28d 0x%08x -> modelo 0xd40b3c8f 0x%08x"
              % (r["oid_d186"], r["oid_charset"], r["model_oid"]))
        if r.get("tabla_entrada") is not None:
            print("  (tabla de definiciones: entrada contenedor #%d, stride %d; paquetes: #%d)"
                  % (r["tabla_entrada"], r["stride"], pkg_i))
        cadena(romfs, r["model_oid"], kod, fmap, verbose=verbose)
        print()
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("orden", choices=["formas", "cadena", "ruta", "cuenta"])
    ap.add_argument("--romfs", default=os.environ.get("PKP_ROMFS", ""))
    ap.add_argument("--form", type=int, action="append", default=[])
    ap.add_argument("--model-oid", type=lambda s: int(s, 0), action="append", default=[])
    ap.add_argument("--catalogo", default="",
                    help="pap_forms.h del mod para contar formas con >=1 g1t en 'cuenta'")
    ap.add_argument("--sin-detalle", action="store_true",
                    help="en 'ruta' no listar los g1t de cada modelo")
    a = ap.parse_args(argv)
    if not a.romfs:
        ap.error("falta --romfs (o PKP_ROMFS)")
    if a.orden == "formas":
        return _formas(a.romfs, a.form or [1, 2, 121])
    if a.orden == "ruta":
        return _ruta(a.romfs, a.form or [121], verbose=not a.sin_detalle)
    if a.orden == "cadena":
        kod = Kod(a.romfs)
        fmap = indice_fdata(a.romfs)
        for oid in a.model_oid:
            cadena(a.romfs, oid, kod, fmap)
            print()
        return 0
    # cuenta
    from collections import Counter
    c = Counter()
    total = 0
    for p in fdata.find_fdata(a.romfs):
        for e in fdata.iter_entries(p):
            c[e.type_ktid] += 1
            total += 1
    print("entradas .fdata: %d" % total)
    for kt, nombre in ((0x563BDEF1, "g1m"), (0xAFBEC60C, "g1t"), (0x8E39AA37, "ktid"),
                       (T_KOD, "kidsobjdb"), (0x6FA91671, "g1a"), (0x5153729B, "mtl")):
        print("  %-10s %6d" % (nombre, c.get(kt, 0)))
    kod = Kod(a.romfs)
    por_oid = kod.tipos()
    objs = sum(len(v) for v in por_oid.values())
    tc = Counter()
    modelos = 0
    charmodel = 0
    p_mod = kth("CharacterModelNameHash")
    charmodel = 0
    for oid, lst in por_oid.items():
        for eid, ot, vals in lst:
            tc[ot] += 1
            if P_KTGLMODEL in vals:
                modelos += 1
            if p_mod in vals:
                charmodel += 1
    print("kidsobjdb: %d entradas, %d objetos, %d tipos distintos" % (kod.cuenta, objs, len(tc)))
    print("  objetos con KTGLModelDataResourceHash (modelos): %d" % modelos)
    print("  objetos 0xff7dbfd4 (textura): %d ; 0x3059b9c3 (texstate): %d" % (tc.get(T_TEXOBJ, 0), tc.get(T_TEXSTATE, 0)))
    if a.catalogo:
        txt = open(a.catalogo, encoding="utf-8", errors="ignore").read()
        ids = [int(m.group(1)) for m in re.finditer(r'(?:FORM|NEW_300)\((\d+),\s*"', txt)]
        defs = tabla_definiciones(a.romfs)
        pkgtab = tabla_paquetes(a.romfs)
        cargador = cargar_cargador_paquetes(kod)
        fmap = indice_fdata(a.romfs)
        con_modelo = 0
        con_g1t = 0
        errores = Counter()
        modelos_vistos = {}
        for f in ids:
            r = resolver_forma(a.romfs, f, defs, pkgtab, kod, cargador)
            if "err" in r or "model_oid" not in r:
                errores[r.get("err", "?")] += 1
                continue
            con_modelo += 1
            mo = r["model_oid"]
            if mo not in modelos_vistos:
                modelos_vistos[mo] = _cuenta_g1t_modelo(kod, fmap, mo) or 0
            if modelos_vistos[mo] > 0:
                con_g1t += 1
        print("catalogo %s: %d formas" % (os.path.basename(a.catalogo), len(ids)))
        print("  con objeto modelo 0xd40b3c8f: %d" % con_modelo)
        print("  con >=1 g1t en .fdata: %d" % con_g1t)
        print("  modelos distintos: %d ; errores: %s" % (len(modelos_vistos), dict(errores)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
