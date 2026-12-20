#!/usr/bin/env python3
"""Sonda de estructura de las familias mayores del bucket 'otro' (3.0.0, solo lectura)."""
import hashlib, os, struct, sys
from collections import Counter

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.container import ktgl

ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"


def main():
    entries = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
    bin_data = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

    def get(i):
        return ktgl.unpack_entry(bin_data, entries[i], i)

    print("== hex:06000000 : #6297 (4315804 B) y familia ==")
    fam = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size == 0 or e.raw_size < 100000:
            continue
        b = get(i)
        if b[:4] == b"\x06\x00\x00\x00":
            fam.append(i)
    print("entradas hex:06000000 >=100 KB:", [(i, entries[i].raw_size) for i in fam])
    for i in fam[:3]:
        b = get(i)
        c0, c1, o0, o1 = struct.unpack_from("<4I", b, 0)
        n = len(b)
        # offsets array: desde +8 hasta ???
        arr = struct.unpack_from("<%dI" % ((n - 8) // 4), b, 8)
        inc = sum(1 for k in range(len(arr) - 1) if arr[k + 1] - arr[k] == c1)
        print("#%d size=%d c0=%d c1=%d o0=%d o1=%d  u32s=%d  pasos==c1: %d" % (
            i, n, c0, c1, o0, o1, len(arr), inc))
        # cuantos offsets validos (< n) y si (n - o0) % c1 == 0
        validos = sum(1 for x in arr if x < n)
        print("   offsets < size: %d  (n-o0)%%c1=%d  n-8%%4=%d  primeros 6: %s" % (
            validos, (n - o0) % c1, (n - 8) % 4, arr[:6]))
        # que hay en o0
        print("   bytes en o0:", b[o0:o0 + 32].hex())

    print("== hex:80800100 (12 entradas) ==")
    ids = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size == 409602:
            b = get(i)
            if b[:4] == b"\x80\x80\x01\x00":
                ids.append((i, hashlib.md5(b).hexdigest()))
    print("ids:", ids)
    b = get(ids[0][0])
    print("body: primeros 64 tras header:", b[:64].hex())

    print("== hex:00000000 ==")
    z4 = zi = 0
    big = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size == 0:
            continue
        b = get(i)
        if b[:4] == b"\x00\x00\x00\x00":
            if len(b) == 4:
                z4 += 1
            else:
                zi += 1
                if len(b) == 4200:
                    big.append(i)
    print("4 B (cero):", z4, "otros:", zi, "de 4200 B:", len(big), "p.ej.", big[:5])
    b = get(big[0])
    print("#%d 4200 B: bytes no nulos=%d; primeros 80 B: %s" % (
        big[0], sum(1 for x in b if x), b[:80].hex()))
    u16 = struct.unpack_from("<%dH" % (min(len(b), 4000) // 2), b, 0)
    print("   como u16: min %d max %d distintos %d" % (min(u16), max(u16), len(set(u16))))

    print("== hex:e8030000 con c1=8004 (138 entradas, bucket otro) ==")
    ids = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size == 0:
            continue
        b = get(i)
        if b[:8] == b"\xe8\x03\x00\x00\x44\x1f\x00\x00":
            ids.append((i, len(b)))
    print("n=%d, ids %s, tamanos %s" % (len(ids), [x[0] for x in ids[:6]],
                                       Counter(x[1] for x in ids).most_common(5)))
    b = get(ids[0][0])
    print("#%d: %s" % (ids[0][0], b[:96].hex()))
    # buscar cadenas ASCII de >=4
    run = 0
    samples = 0
    for k in range(len(b) - 4):
        if 32 <= b[k] < 127:
            run += 1
        else:
            if run >= 6:
                samples += 1
            run = 0
    print("   tramos ASCII >=6 letras:", samples)

    print("== 3SPK1000 #6211 y vecinos 6207..6215 ==")
    for i in range(6207, 6216):
        b = get(i)
        print("#%d len=%d  %s" % (i, len(b), b[:32].hex()))
    b = get(6211)
    print("3SPK: magic=%r ver=%r u32@8=%d (== len? %s)  siguientes: %s" % (
        b[:4], b[4:8], struct.unpack_from("<I", b, 8)[0], struct.unpack_from("<I", b, 8)[0] == len(b),
        struct.unpack_from("<8I", b, 12)))

    print("== hex:21000000 con sig 210000000c000102 ==")
    ids = []
    for i in range(len(entries)):
        e = entries[i]
        if e.raw_size == 2032:
            b = get(i)
            if b[:8] == bytes.fromhex("210000000c000102"):
                ids.append(i)
    print("n=%d p.ej. %s" % (len(ids), ids[:5]))
    b = get(ids[0])
    print("#%d: %s" % (ids[0], b[:96].hex()))
    u32 = struct.unpack_from("<%dI" % (len(b) // 4), b, 0)
    print("   u32 distintos=%d min=%d max=%d" % (len(set(u32)), min(u32), max(u32)))


if __name__ == "__main__":
    main()
