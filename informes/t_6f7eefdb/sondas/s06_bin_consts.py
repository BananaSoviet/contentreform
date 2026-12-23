import struct, json
base = r"C:/Proyectos/dev/contentreform-kit/build/t_308c246b/nso300"
segs = {}
for n in ("text","rodata","data"):
    segs[n] = open(f"{base}/{n}.bin","rb").read()
vals = [1097, 5235, 515, 537, 69, 1227, 48, 45, 44, 46, 40, 41, 42, 43, 23,
        4905, 4914, 5220, 5229, 5355, 5076, 3250+200, 3456, 5409, 5409-9, 2448, 2412]
for v in vals:
    hits = {}
    for n, b in segs.items():
        for size, fmt in ((2,"<H"),(4,"<I")):
            if v >= 1<<(8*size): continue
            pat = struct.pack(fmt, v)
            cnt = 0; pos = 0
            while True:
                p = b.find(pat, pos)
                if p < 0: break
                cnt += 1; pos = p + 1
                if cnt > 50: break
            hits[f"{n}.u{size*8}"] = cnt
    print(v, hex(v), hits)
