# -*- coding: utf-8 -*-
"""Extrae los segmentos (text/rodata/data) del main 3.0.0 a build/t_308c246b/nso300.

Reutiliza el descompresor LZ4 del kit (tools/nso_dump.py). Solo lectura del dump.
Idempotente: si los segmentos ya existen con el sha256 esperado, no reescribe.

uso: python informes/t_308c246b/herramientas/extraer_nso.py [ruta_main]
"""
import hashlib
import importlib.util
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
MAIN = sys.argv[1] if len(sys.argv) > 1 else r"C:/Games/switch2/Recompia-0.25.5/nup_dump/base/exefs/main"
DEST = os.path.join(KIT, "build", "t_308c246b", "nso300")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    os.makedirs(DEST, exist_ok=True)
    spec = importlib.util.spec_from_file_location("nso_dump_kit", os.path.join(KIT, "tools", "nso_dump.py"))
    nd = importlib.util.module_from_spec(spec)
    sys.modules["nso_dump_kit"] = nd
    spec.loader.exec_module(nd)
    with open(MAIN, "rb") as fh:
        hdr = nd.read_header(fh.read(0x100))
        print("main:", MAIN, "md5:", hashlib.md5(open(MAIN, "rb").read()).hexdigest())
        print("build_id:", hdr["build_id"])
        meta = {"source": MAIN, "build_id": hdr["build_id"], "segments": []}
        for seg in hdr["segments"]:
            dest = os.path.join(DEST, seg["name"] + ".bin")
            if os.path.isfile(dest) and sha(open(dest, "rb").read()) == seg["sha256_in_header"].lower():
                data = open(dest, "rb").read()
                estado = "ya estaba"
            else:
                fh.seek(seg["file_offset"])
                packed = fh.read(seg["packed_size"])
                data = nd.lz4_block_decompress(packed, seg["size"]) if seg["compressed"] else packed
                with open(dest, "wb") as o:
                    o.write(data)
                estado = "extraido"
            ok = sha(data) == seg["sha256_in_header"].lower()
            print("  %-6s base=%#x size=%d %s sha256_match=%s" % (seg["name"], seg["location"], len(data), estado, ok))
            meta["segments"].append({"name": seg["name"], "base": seg["location"], "size": len(data),
                                     "sha256": sha(data), "path": dest})
    with open(os.path.join(DEST, "segmentos.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("segmentos.json ->", os.path.join(DEST, "segmentos.json"))


if __name__ == "__main__":
    main()
