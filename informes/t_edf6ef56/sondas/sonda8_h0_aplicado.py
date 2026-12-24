#!/usr/bin/env python3
"""t_edf6ef56 sonda 8 — el disco H0 tal como va en el paquete (se extrae del .pkmod a $TMPDIR).

Uso: python sonda8_h0_aplicado.py <ruta al .pkmod>   [ROMFS no se usa]
Solo lectura sobre el .pkmod; lo extraido va a $TMPDIR/h0_aplicado/.
"""
from __future__ import annotations
import hashlib, os, struct, sys, zipfile

KIT = os.environ.get("KIT", r"C:/Proyectos/dev/contentreform-kit")
sys.path.insert(0, KIT)
from pokopia import bases
from pokopia.container import read_container, unpack_entry
from pokopia.tables import registry, textpool


def main():
    pk = sys.argv[1]
    dst_dir = os.path.join(os.environ.get("TMPDIR", os.environ.get("TEMP", ".")), "h0_aplicado")
    os.makedirs(dst_dir, exist_ok=True)
    z = zipfile.ZipFile(pk)
    paths = {}
    for n in ("payload/LD_C0_R.BIN", "payload/LI_C0_R.IDX"):
        dst = os.path.join(dst_dir, os.path.basename(n))
        if not os.path.exists(dst) or os.path.getsize(dst) != z.getinfo(n).file_size:
            with z.open(n) as src, open(dst, "wb") as fh:
                while True:
                    b = src.read(1 << 24)
                    if not b:
                        break
                    fh.write(b)
        paths[n] = dst
    print("pkmod:", os.path.basename(pk), os.path.getsize(pk), "B")
    for p in paths.values():
        print(" ", os.path.basename(p), os.path.getsize(p), hashlib.md5(open(p, "rb").read()).hexdigest())
    bases.set_active("3.0.0")
    e, d = read_container(paths["payload/LI_C0_R.IDX"], paths["payload/LD_C0_R.BIN"])
    g = lambda i: unpack_entry(d, e[i], index=i)
    it, od, cu = g(1097), g(537), g(23)
    r54 = it[64 + 56 * 54:64 + 56 * 55]
    r2283 = it[64 + 56 * 2283:64 + 56 * 2284]
    print("fila54 :", r54.hex())
    print("fila2283:", r2283.hex())
    print("vals", [(o, struct.unpack_from("<H", r54, o)[0]) for o in (8, 16, 20, 26, 32, 34, 38)],
          "b42", r54[42], "b44", r54[44], "b45", r54[45], "b46", r54[46], "b48", r54[48], "b54", r54[54])
    print("diff vs 2283:", [i for i in range(56) if r54[i] != r2283[i]])
    print("#537[75]:", [struct.unpack_from("<H", od, 64 + 24 * 75 + 2 * i)[0] for i in range(12)])
    for r in (619, 620):
        print("#23[%d]:" % r, struct.unpack("<IHHI", cu[64 + 12 * r:64 + 12 * (r + 1)]))
    nb = g(4919)
    pool = nb[registry.get(4919, "3.0.0").pool_start:].split(b"\0")
    k = 6 * (161 - 4)
    print("nombre es id161 slots:", [pool[k + j].decode("utf-8", "replace") for j in range(6)])
    db = g(4910)
    tp = textpool.parse(4910, db)
    print("desc es[158]:", tp.slots(db)[158].decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
