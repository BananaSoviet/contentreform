# -*- coding: utf-8 -*-
"""exploracion: datos alrededor de la vtable 0x340fd20 y nombres 'Table' en rodata."""
import json, os, struct, re

RAIZ = r"C:/Proyectos/dev/contentreform-kit"
NSO = os.path.join(RAIZ, "build", "t_308c246b", "nso300")
seg = json.load(open(os.path.join(NSO, "segmentos.json")))
D = {s["name"]: open(os.path.join(NSO, s["name"] + ".bin"), "rb").read() for s in seg["segments"]}
B = {s["name"]: s["base"] for s in seg["segments"]}
data = D["data"]
VT = 0x340fd20
o = VT - B["data"]
print("data around vtable 0x340fd20:")
for k in range(-0x40, 0xa0, 8):
    v = struct.unpack_from("<Q", data, o + k)[0]
    print("  %+06x %#018x" % (k, v))

s = re.findall(rb"[A-Za-z_][A-Za-z0-9_:<>]{5,80}", D["rodata"])
cand = [x.decode() for x in s if b"Table" in x]
print("\nstrings rodata con 'Table': %d" % len(cand))
for c in cand[:120]:
    print("  ", c)
# tambien data
s2 = re.findall(rb"[A-Za-z_][A-Za-z0-9_:<>]{5,80}", data)
cand2 = [x.decode() for x in s2 if b"Table" in x]
print("\nstrings data con 'Table': %d" % len(cand2))
for c in cand2[:60]:
    print("  ", c)
