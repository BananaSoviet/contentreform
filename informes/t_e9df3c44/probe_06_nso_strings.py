"""06 — Cadenas del ejecutable (exefs/main 3.0.0) que nombran estructuras de
skills/especialidades del juego. Solo lectura del dump; descomprime en scratch.

Uso: python probe_06_nso_strings.py <romfs> <scratch_dir>
"""
import os
import subprocess
import sys

romfs = sys.argv[1]
scratch = sys.argv[2]
os.makedirs(scratch, exist_ok=True)
main = os.path.normpath(os.path.join(romfs, "..", "exefs", "main"))
out = os.path.join(scratch, "nso")
subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))), "tools", "nso_dump.py"),
    "--nso", main, "--out", out,
    "--expect-md5", "daa7f2edaf33ff5a064f20d9cf151dd4",
    "--expect-sizes", "42530304,11550660,2852128", "--force"], check=True)

TOKS = ["is_hold_skill_wheel", "m_PokemonSkill", "m_pokeSkillHistory",
        "m_pokeSkillWheelHistory", "speciality_id", "speciality_stain_parts",
        "speciality_stain_cube", "m_sSpecialtyWorkFlag",
        "m_sTownNpcForceSpecialtyWork", "m_StorySkitTalkMenu"]
segs = {n: open(os.path.join(out, n + ".bin"), "rb").read()
        for n in ("text", "rodata", "data")}
for t in TOKS:
    hits = {n: d.find(t.encode()) for n, d in segs.items()}
    print("%-30s %s" % (t, " ".join("%s=%s" % (n, hits[n]) for n in hits)))
