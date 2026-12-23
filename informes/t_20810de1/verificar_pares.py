#!/usr/bin/env python3
"""Verificacion del lector `pokopia.tables.pares` sobre los dos dumps (solo lectura)."""
import hashlib
import os
import sys

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia.tables import pares

VERSIONES = {
    "3.0.0": r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs",
    "2.0.1a": r"C:/Proyectos/dev/Switch2/Pokopia_v2.0.1a/updates/655360/romfs",
}

salida = {}
for nombre, romfs in VERSIONES.items():
    idx = os.path.join(romfs, "LI_C0_R.IDX")
    bnd = os.path.join(romfs, "LD_C0_R.BIN")
    hall = pares.buscar_tablas(idx, bnd)
    datos = ktgl.read_file(bnd)
    indice = ktgl.read_index(idx)
    print("== %s: %d tablas de pares  ids=%d..%d" % (nombre, len(hall), hall[0][0], hall[-1][0]))
    filas = []
    for i, t in hall:
        blob = ktgl.unpack_entry(datos, indice[i], i)
        probs = pares.validar(t, blob)
        rec = pares.rebuild(t, blob)
        ok = (rec == blob)
        sha = hashlib.sha256(blob).hexdigest()[:16]
        print("  #%d N=%d size=%d a=%d..%d validar=%d rebuild_igual=%s sha256=%s"
              % (i, t.count, len(blob), blob[8:12] and int.from_bytes(blob[8:12], "little"),
                 int.from_bytes(blob[-8:-4], "little"), len(probs), ok, sha))
        filas.append((i, t.count, len(blob), ok))
        salida[i] = (t.count, len(blob), sha)
    assert all(f[3] for f in filas)
    print("  total: %d/%d validar=0 y rebuild identico" % (sum(1 for f in filas if f[3]), len(filas)))

# correspondencia 2.0.1a -> 3.0.0 (N, tamano, sha256 del payload)
print("== correspondencia 2.0.1a -> 3.0.0 (3.0.0[i] == 2.0.1a[i-595]):")
for i3 in range(12878, 12891):
    i2 = i3 - 595
    if i2 in salida and i3 in salida:
        a, b = salida[i2], salida[i3]
        print("  #%d -> #%d  N=%d/%d size=%d/%d  payload_identico=%s"
              % (i2, i3, a[0], b[0], a[1], b[1], a[2] == b[2]))
