"""Contexto en rodata de los nombres de campo relacionados con habilidad/especialidad."""
import os

NSO = os.environ.get("PKP_NSO_OUT", "C:/Users/eduar/AppData/Local/hermes/profiles/worker/cache/scratch/nso300")
rod = open(os.path.join(NSO, "rodata.bin"), "rb").read()
dat = open(os.path.join(NSO, "data.bin"), "rb").read()
txt = open(os.path.join(NSO, "text.bin"), "rb").read()

TOKS = [b"m_PokemonSkill", b"speciality_id", b"speciality_stain_parts", b"speciality_stain_cube",
        b"m_sSpecialtyWorkFlag", b"m_sTownNpcForceSpecialtyWork", b"m_pokeSkillHistory",
        b"m_pokeSkillWheelHistory", b"is_hold_skill_wheel", b"m_StorySkitTalkMenu",
        b"PokemonSkill", b"pokeSkill", b"Specialty", b"speciality"]
for t in TOKS:
    for segname, seg in (("rodata", rod), ("data", dat), ("text", txt)):
        i = seg.find(t)
        hits = []
        p = 0
        while True:
            p = seg.find(t, p)
            if p < 0:
                break
            hits.append(p)
            p += 1
            if len(hits) > 12:
                break
        if hits:
            print("%-28s %-6s n=%d offs=%s" % (t.decode(), segname, len(hits), [hex(x) for x in hits[:8]]))
            if segname == "rodata":
                p = hits[0]
                a = max(0, p - 120)
                b = min(len(seg), p + 240)
                chunk = seg[a:b]
                print("   ctx @0x%x: %r" % (p, chunk))
