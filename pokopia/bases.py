"""Registro de bases del juego que este kit sabe leer.

Cada base fija su huella del contenedor (tamaño, numero de entradas y md5 de
`LD_C0_R.BIN`/`LI_C0_R.IDX`), la geometria de sus tablas conocidas y las
cifras medidas de sus lectores. El modulo no importa `tables` ni abre el
contenedor: solo describe; la activacion vive en `pokopia.tables`.

Medido el 18-dic-2026:
  2.0.1a  dump `updates/655360/romfs`: 12.298 entradas, IDX 393.536 B,
          BIN 247.317.504 B.
  3.0.0   dump `nup_dump/base/romfs` (Recompia-0.25.5): 12.897 entradas,
          IDX 412.704 B, BIN 281.570.304 B.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class BaseSpec:
    name: str
    # Huella del contenedor
    entries: int
    idx_size: int
    idx_md5: str
    bin_size: int
    bin_md5: str
    # Tabla de items y textos
    item_table: int
    item_stride: int
    item_count: int
    text_desc_start: int
    text_names_start: int
    text_count: int
    text_pool_desc: int      # textpool de descripciones: 64 + 8*text_count
    text_pool_names: int     # pool de nombres (6 slots/bloque): 64 + 32*text_count + 6
    text_version: int
    # Tablas de estructuras (mapeo de ids propios de la base)
    pieces_table: int
    variations_table: int
    dimensions_table: int
    table43: int
    aspect_table: int
    lote_tables: tuple[int, ...]
    new_tables: tuple[int, ...] = ()
    # Cifras medidas de otros lectores
    anim_entries: int = 0
    fdata_entries: int = 0
    scripts_mud_files: int = 0
    scripts_mud_containers: int = 0
    rdb_entries: int = 0
    rdb_named_entries: int = 0
    catalog_names: int = 0
    g1s_entry: int = 0

    @property
    def header(self) -> int:
        return 64


BASES: dict[str, BaseSpec] = {
    "2.0.1a": BaseSpec(
        name="2.0.1a",
        entries=12298,
        idx_size=393536,
        idx_md5="7e056a097f28a62f002ad961a611edf8",
        bin_size=247317504,
        bin_md5="358a672d506ce2b0399149ede64a6760",
        item_table=983, item_stride=68, item_count=4600,
        text_desc_start=4636, text_names_start=4645, text_count=3001,
        text_pool_desc=24072, text_pool_names=96102, text_version=2,
        pieces_table=40, variations_table=41, dimensions_table=42,
        table43=43, aspect_table=44, lote_tables=(40, 41, 43, 44),
        new_tables=(),
        anim_entries=17457, fdata_entries=79710,
        scripts_mud_files=361, scripts_mud_containers=24,
        rdb_entries=60722, rdb_named_entries=4485, catalog_names=2043,
        g1s_entry=5947,
    ),
    "3.0.0": BaseSpec(
        name="3.0.0",
        entries=12897,
        idx_size=412704,
        idx_md5="4b20a3165d10e7eb672d527754a5e328",
        bin_size=281570304,
        bin_md5="13b92e73cb22de116762d9a838a7e4a3",
        item_table=1097, item_stride=56, item_count=6000,
        text_desc_start=4905, text_names_start=4914, text_count=4000,
        text_pool_desc=32064, text_pool_names=128070, text_version=2,
        pieces_table=44, variations_table=45, dimensions_table=46,
        table43=47, aspect_table=48, lote_tables=(44, 45, 47, 48),
        new_tables=(40, 41, 42, 43),
        anim_entries=18114, fdata_entries=85189,
        scripts_mud_files=374, scripts_mud_containers=31,
        rdb_entries=65017, rdb_named_entries=4864,
        # 3.0.0: el IDOK de 0x2943e4da.fdata trae 63 nombres PC sin hashes en el
        # registro; el diccionario de objetos (2.043) no esta identificado (0 = desconocido).
        catalog_names=0,
        g1s_entry=6292,
    ),
}

#: Base que se usa si no hay contenedor que la identifique.
DEFAULT = "3.0.0"

_ACTIVE = DEFAULT
_CACHE: dict[tuple[str, int, int], tuple[str, str] | None] = {}


def names() -> tuple[str, ...]:
    return tuple(BASES)


def by_name(name: str) -> BaseSpec:
    try:
        return BASES[name]
    except KeyError:
        raise ValueError("base desconocida %r (hay: %s)"
                         % (name, ", ".join(sorted(BASES)))) from None


def current() -> BaseSpec:
    return BASES[_ACTIVE]


def active_name() -> str:
    return _ACTIVE


def set_active(name: str) -> BaseSpec:
    global _ACTIVE
    spec = by_name(name)
    _ACTIVE = spec.name
    return spec


def _entries(idx: str) -> int | None:
    try:
        size = os.path.getsize(idx)
    except OSError:
        return None
    return size // 32 if size else None


def match(entries: int, idx_size: int, bin_size: int,
          idx_md5: str | None = None, bin_md5: str | None = None) -> BaseSpec | None:
    """Identifica una base por entradas/tamanos y, si hace falta, md5."""
    candidates = [b for b in BASES.values()
                  if b.entries == entries and b.idx_size == idx_size
                  and b.bin_size == bin_size]
    if idx_md5 is not None or bin_md5 is not None:
        candidates = [b for b in candidates
                      if (idx_md5 is None or b.idx_md5 == idx_md5.lower())
                      and (bin_md5 is None or b.bin_md5 == bin_md5.lower())]
    if len(candidates) == 1:
        return candidates[0]
    return None


def detect_romfs(romfs: str | None) -> BaseSpec | None:
    """Base de una carpeta romfs por el tamano de `LI_C0_R.IDX` (barato)."""
    if not romfs:
        return None
    idx = os.path.join(romfs, "LI_C0_R.IDX")
    bin_path = os.path.join(romfs, "LD_C0_R.BIN")
    try:
        idx_size = os.path.getsize(idx)
        bin_size = os.path.getsize(bin_path)
    except OSError:
        return None
    return match(idx_size // 32, idx_size, bin_size)


def detect_env() -> BaseSpec | None:
    return detect_romfs(os.environ.get("PKP_ROMFS"))


def _md5(path: str) -> str:
    import hashlib
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def identify(idx: str, bin_path: str, *, check_md5: bool = False) -> BaseSpec | None:
    """Identifica una base desde las dos rutas del contenedor.

    Primero compara numero de entradas y tamanos; si `check_md5=True` (o si
    solo los md5 desempatan) calcula y compara ambos md5, cacheados por
    ruta+tamano.
    """
    try:
        idx_size = os.path.getsize(idx)
        bin_size = os.path.getsize(bin_path)
    except OSError:
        return None
    entries = idx_size // 32
    found = match(entries, idx_size, bin_size)
    if found is not None and not check_md5:
        return found
    key = (os.path.abspath(bin_path), bin_size, idx_size)
    if key not in _CACHE:
        try:
            _CACHE[key] = (_md5(idx), _md5(bin_path))
        except OSError:
            _CACHE[key] = None
    md5s = _CACHE[key]
    if md5s is None:
        return None
    return match(entries, idx_size, bin_size, md5s[0], md5s[1])
