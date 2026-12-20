#!/usr/bin/env python3
"""Los 11 grandes de hex:01000000 (ids 12878..12894) y el bloque 12870..12896 del contenedor 3.0.0."""
import hashlib, os, struct, sys, time
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"


def main():
    t0 = time.time()
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))
    print("== bloque 12870..12896 (todas las entradas, con y sin spec) ==")
    for i in range(12870, len(entries)):
        e = entries[i]
        blob = ktgl.unpack_entry(bin_data, e, i)
        print("#%-6d raw=%-9d packed=%-9d flag=%d len=%-9d head=%s md5=%s" % (
            i, e.raw_size, e.packed_size, e.flag, len(blob), blob[:12].hex(),
            hashlib.md5(blob).hexdigest()[:12]))
    print("== grandes >100 KB de hex:01000000 ==")
    big = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size <= 100000:
            continue
        blob = ktgl.unpack_entry(bin_data, e, i)
        if blob[:4] == b"\x01\x00\x00\x00":
            big.append((i, blob))
    print("n grandes:", len(big))
    for i, blob in sorted(big):
        n = struct.unpack_from("<I", blob, 4)[0]
        a = struct.unpack_from("<%dI" % n, blob, 8)  # pares: a,b,a,b...
        pares = list(zip(a[0::2], a[1::2]))
        av = [p[0] for p in pares]
        bv = [p[1] for p in pares]
        deltas = Counter(av[k + 1] - av[k] for k in range(len(av) - 1))
        print("#%d size=%d n=%d  a: min %d max %d creciente=%s  b distintos=%d  b_top=%s" % (
            i, len(blob), n, min(av), max(av), all(av[k] < av[k + 1] for k in range(len(av) - 1)),
            len(set(bv)), Counter(bv).most_common(4)))
        print("   deltas:", deltas.most_common(8), " ultimos:", [(hex(x), hex(y)) for x, y in pares[-3:]])
        print("   b dist top:", [hex(x) for x, _ in Counter(bv).most_common(6)])
        # prefijo comun?
        print("   prefix8:", [(hex(x), hex(y)) for x, y in pares[:4]])
    # cuantos comparten prefijo
    print("elapsed", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
