#!/usr/bin/env python3
"""Sonda 1 (solo lectura): identificar filas de zona y habitat.

Por defecto imprime solo longitudes y digests; con --mostrar imprime el texto (solo terminal,
nunca a un fichero del repo).
"""
import hashlib
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl
from pokopia.tables import textpool

ROMFS = os.environ.get("PKP_ROMFS", r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/romfs")
entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
MOSTRAR = "--mostrar" in sys.argv


def textos(i):
    blob = ktgl.unpack_entry(bin_data, entries[i], i)
    tp = textpool.es_tabla(blob, i)
    return tp, tp.textos(blob) if tp else None


def main():
    for i in (5360, 5091):
        tp, tx = textos(i)
        print("=== tabla", i, "count", tp.count if tp else None,
              "nonempty", sum(1 for s in (tx or []) if s))
        if tx:
            for r, s in enumerate(tx):
                if s:
                    print("  r%-3d len=%-3d sha=%s %s" % (
                        r, len(s), hashlib.sha256(s.encode()).hexdigest()[:12],
                        repr(s[:90]) if MOSTRAR else ""))
    for i in (4806, 4811, 5454, 5460):
        tp, tx = textos(i)
        print("=== tabla", i, "count", tp.count if tp else None,
              "nonempty", sum(1 for s in (tx or []) if s))
        if tx:
            for r in list(range(0, 8)) + [200, 300, 450, 500]:
                if r < len(tx):
                    s = tx[r]
                    print("  r%-3d len=%-3d sha=%s %s" % (
                        r, len(s), hashlib.sha256(s.encode()).hexdigest()[:12],
                        repr(s[:70]) if MOSTRAR else ""))


if __name__ == "__main__":
    main()
