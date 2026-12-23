#!/usr/bin/env python3
"""Verifica las 5.134 specs nuevas del censo 3.0.0 contra el contenedor (solo lectura).

Para cada spec de registry.known('3.0.0'): descomprime su payload y pasa
`check_header`. Para las textpool del censo, ademas `parse_textpool` y
`slot_ordinal`. Para las records64, `read_row` de la primera y la ultima fila.
Imprime cifras y el techo de bytes con lector+escritor verificados. Sin texto
del juego por pantalla.
"""
import os
import sys

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia import bases, tables  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.tables import registry  # noqa: E402

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
TOTAL = 602619398


def main():
    idx = os.path.join(ROMFS, "LI_C0_R.IDX")
    binp = os.path.join(ROMFS, "LD_C0_R.BIN")
    base = bases.identify(idx, binp)
    assert base is not None and base.name == "3.0.0"
    tables.activate(base.name)
    entries = ktgl.read_index(idx)
    bin_data = ktgl.read_file(binp)
    specs = tables.known()

    ok = fail = 0
    ok_bytes = fail_bytes = 0
    fails = []
    censo_ok = 0
    censo_bytes = 0
    censo_fail = []
    tp_parsed = 0
    rec_rows = 0
    for spec in specs:
        blob = ktgl.unpack_entry(bin_data, entries[spec.index], spec.index)
        try:
            registry.check_header(spec, blob)
        except Exception as exc:
            fail += 1
            fail_bytes += len(blob)
            fails.append((spec.index, str(exc)))
            if spec.source.startswith(registry.CENSO300_SOURCE):
                censo_fail.append((spec.index, str(exc)))
            continue
        ok += 1
        ok_bytes += len(blob)
        if spec.source.startswith(registry.CENSO300_SOURCE):
            censo_ok += 1
            censo_bytes += len(blob)
            if spec.kind == "textpool":
                slots, terminado = registry.parse_textpool(spec, blob)
                assert terminado and len(slots) == spec.count, spec.index
                assert registry.slot_ordinal(spec, spec.count - 1) == spec.count - 1
                registry.block_sha256(spec, slots, 0)
                tp_parsed += 1
            else:
                r0 = tables.read_row(spec, blob, 0)
                r1 = tables.read_row(spec, blob, spec.count - 1)
                assert len(r0) == spec.stride and len(r1) == spec.stride
                assert 64 + spec.count * spec.stride <= len(blob)
                rec_rows += 1
    print("specs known 3.0.0: %d" % len(specs))
    print("check_header ok %d (%d B)  fallan %d (%d B) %s"
          % (ok, ok_bytes, fail, fail_bytes, fails[:6]))
    print("censo 3.0.0: ok %d (%d B)  fallan %d %s"
          % (censo_ok, censo_bytes, len(censo_fail), censo_fail[:6]))
    print("textpool parse_textpool+slot_ordinal+block_sha256: %d tablas" % tp_parsed)
    print("records64 read_row primera y ultima fila: %d tablas" % rec_rows)
    # techo del audit: EditImage 314.713.120 B + specs que pasan check_header
    g1t = 314713120
    techo = g1t + ok_bytes
    print("techo = EditImage %d + specs ok %d = %d B = %.2f %% de %d B"
          % (g1t, ok_bytes, techo, 100.0 * techo / TOTAL, TOTAL))
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
