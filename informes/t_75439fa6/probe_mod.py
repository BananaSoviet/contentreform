#!/usr/bin/env python3
"""Sonda: `pkp mod validate` y `pkp mod doctor` sobre las specs nuevas del censo.

Construye en $TMPDIR dos paquetes minimos contra el contenedor 3.0.0 (solo
lectura) y los pasa por la CLI real:

  a) textpool del censo (#5427, 5 filas): `[[text]]` con expect_sha256 y un
     `[[text_ops]]` Append sobre otra fila;
  b) records64 del censo (#0, 201 filas de 4 B con cola): `[[tokens]]` que lee
    un u32 de la fila 0 y un `[[edits]]` que cambia otro u32 de la fila 1.

No imprime ni el texto del juego ni los valores leidos: solo la salida de la
CLI (ids, cifras y resultado).
"""
import hashlib
import os
import struct
import sys
import tempfile

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"

from pokopia import bases, tables  # noqa: E402
from pokopia.container import ktgl  # noqa: E402
from pokopia.cli import main as pkp_main  # noqa: E402
from pokopia.mod.toml_manifest import dumps  # noqa: E402

TP = 5427      # textpool del censo: count 5
REC = 0        # records64 del censo: count 201, stride 4, version 0, cola 4


def main():
    idx = os.path.join(ROMFS, "LI_C0_R.IDX")
    binp = os.path.join(ROMFS, "LD_C0_R.BIN")
    base = bases.identify(idx, binp)
    assert base is not None and base.name == "3.0.0"
    tables.activate(base.name)
    entries = ktgl.read_index(idx)
    bin_data = ktgl.read_file(binp)
    md5 = {"LD_C0_R.BIN": hashlib.md5(bin_data).hexdigest()}
    with open(idx, "rb") as fh:
        md5["LI_C0_R.IDX"] = hashlib.md5(fh.read()).hexdigest()

    spec_tp = tables.get(TP)
    spec_rec = tables.get(REC)
    assert spec_tp.kind == "textpool" and spec_rec.kind == "records"
    slots, _ = tables.parse_textpool(spec_tp, ktgl.unpack_entry(bin_data, entries[TP], TP))
    h1 = tables.block_sha256(spec_tp, slots, 1)
    h2 = tables.block_sha256(spec_tp, slots, 2)

    blob = ktgl.unpack_entry(bin_data, entries[REC], REC)
    u32_fila0 = struct.unpack_from("<I", blob, tables.get(REC).row_offset(0))[0]
    u32_fila1 = struct.unpack_from("<I", blob, tables.get(REC).row_offset(1))[0]
    off_fila0 = tables.get(REC).row_offset(0)
    off_fila1 = tables.get(REC).row_offset(1)

    def doc(nombre):
        return {
            "mod_format": 1, "name": nombre, "version": "0.1.0",
            "authors": ["sonda"], "description": "",
            "game": {"title": "pokopia", "version": "3.0.0",
                     "container_md5": md5},
            "requires": [], "edits": [], "text": [], "text_ops": [],
            "tokens": [], "files": [],
        }

    raiz = tempfile.mkdtemp(prefix="censo300_mod_")
    a = doc("sonda-textpool-censo")
    a["text"] = [{"table": TP, "id": 1, "slot": 0, "expect_sha256": h1,
                  "value": "MARCA-INVENTADA-A",
                  "why": "edicion de texto sobre un textpool del censo"}]
    a["text_ops"] = [{"operation": "Append", "target": "%d.2.singular" % TP,
                      "value": "|MARCA-INVENTADA-B", "delimiter": "|",
                      "expect_sha256": h2,
                      "why": "Append sobre textpool del censo"}]
    pa = os.path.join(raiz, "textpool")
    os.makedirs(pa)
    with open(os.path.join(pa, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(a))

    b = doc("sonda-records64-censo")
    b["tokens"] = [{"name": "celda0", "table": REC, "row": 0,
                    "offset": off_fila0, "type": "u32",
                    "why": "u32 de la fila 0 del records64 del censo"}]
    b["edits"] = [{"table": REC, "row": 1, "offset": 0, "type": "u32",
                   "expect": str(u32_fila1), "value": str(u32_fila1 + 1),
                   "why": "cambia el u32 de la fila 1 del records64 del censo",
                   "confidence": "inference"}]
    pb = os.path.join(raiz, "records64")
    os.makedirs(pb)
    with open(os.path.join(pb, "mod.toml"), "w", encoding="utf-8") as fh:
        fh.write(dumps(b))
    print("tmp: %s" % raiz)
    print("valores leidos para el expect: fila0=%d fila1=%d (no se imprimen mas)"
          % (u32_fila0, u32_fila1))

    for etiqueta, carpeta in (("textpool", pa), ("records64", pb)):
        print("\n=== %s: pkp mod validate ===" % etiqueta)
        codigo = pkp_main(["mod", "validate", carpeta, "--container", ROMFS])
        print("exit=%d" % codigo)
        print("\n=== %s: pkp mod validate --json (resumen) ===" % etiqueta)
        codigo = pkp_main(["mod", "validate", carpeta, "--container", ROMFS, "--json"])
        print("exit=%d" % codigo)
        print("\n=== %s: pkp mod doctor ===" % etiqueta)
        codigo = pkp_main(["mod", "doctor", carpeta, "--dump", ROMFS])
        print("exit=%d" % codigo)
    return 0


if __name__ == "__main__":
    sys.exit(main())
