#!/usr/bin/env python3
"""Sonda C: vecinos de las 17 tablas, autocorrelacion del bitset de a, entorno de ids."""
import os, struct, sys, collections

sys.path.insert(0, r"C:/Proyectos/dev/contentreform-kit")
ROMFS = r"C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
from pokopia.container import ktgl

e = ktgl.read_index(os.path.join(ROMFS, "LI_C0_R.IDX"))
bd = ktgl.read_file(os.path.join(ROMFS, "LD_C0_R.BIN"))

print("== ids 12860..12915 (raw, flag, primeros 24 B)")
for i in range(12860, 12897):
    en = e[i]
    try:
        x = ktgl.unpack_entry(bd, en, i)
    except Exception as ex:
        print("#%d ERR %s" % (i, ex)); continue
    asc = "".join(chr(c) if 32 <= c < 127 else "." for c in x[:24])
    print("#%-5d raw=%-9d flag=%d len=%-9d %-48s %s" % (
        i, en.raw_size, en.flag, len(x), x[:24].hex(), asc))

def load(i):
    x = ktgl.unpack_entry(bd, e[i], i)
    c0, n = struct.unpack_from("<II", x, 0)
    arr = struct.unpack_from("<%dI" % (2 * n), x, 8)
    return list(arr[0::2]), list(arr[1::2])

try:
    import numpy as np
    print("\nnumpy", np.__version__)
except Exception as ex:
    np = None
    print("sin numpy:", ex)

if np is not None:
    for i in (12880, 12881, 12878, 12879):
        A, B = load(i)
        m = A[-1] + 1
        bits = np.zeros(m, dtype=np.int8)
        bits[np.array(A)] = 1
        f = np.fft.rfft(bits.astype(np.float64))
        ac = np.fft.irfft(f * np.conj(f), n=m)[:4000]
        ac = ac / ac[0]
        # picos de autocorrelacion no triviales (lag >= 2)
        idx = np.argsort(ac[2:])[::-1][:25] + 2
        top = sorted([(int(l), round(float(ac[l]), 4)) for l in idx])
        print("\n#%d a-bitset autocorr top lags: %s" % (i, top))
