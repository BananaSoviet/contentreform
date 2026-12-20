#!/usr/bin/env python3
"""Verifica, sin escribir, la copia del save con el disco H0 dentro (t_fb09fd5c).

Compara la escritura hecha por el kit (`pkp save write`) con el metodo del editor de
guardado PokoHex (C#, GPL-3.0, C:/Proyectos/dev/pokopia-stgdat/taller/pokohex/
PokoHex.Core): `Structures/Item.cs` define un registro de 5 bytes (u32 RawValue con el
id en los 13 bits bajos y los bits de variante por encima; u8 Count en +4) y su metodo
`Set` deja RawValue = id (limpia variante/colocacion) y Count = cantidad. Aqui se lee el
registro del hueco 117 de la COPIA tal cual y se compara con esos 5 bytes; ademas se
comprueba que el resto del payload crudo es identico al de la copia sin tocar (el backup
del escritor) salvo esos 2 bytes, y que el save real no se ha movido.
"""
from __future__ import annotations

import hashlib
import os
import struct
import sys
import zlib

KIT = r"C:/Proyectos/dev/contentreform-kit"
sys.path.insert(0, KIT)
from pokopia.save import layout as L  # noqa: E402

REAL = r"C:/games/switch2/Recompia-0.25.5/save/account/020000000000000070636552484e4341/G00/CMNDAT.BIN"
COPIA = KIT + r"/build/h0-banco-3.0.0/save-copia/account/020000000000000070636552484e4341/G00/CMNDAT.BIN"
BACKUP = KIT + r"/build/backups/20261219-233055-G00-CMNDAT.BIN"
SLOT, ID, CANT = 117, 54, 1
MD5_REAL_ESPERADO = "90d86e8bfbeb4f0c8cc5d7069772cc1f"
MD5_COPIA_ESPERADO = "6131104cf881174b323f2966f2d9ab9b"


def md5(p):
    return hashlib.md5(open(p, "rb").read()).hexdigest()


def crudo(p):
    d = open(p, "rb").read()
    magic, ver, _ = struct.unpack_from("<III", d, 0)
    decl = struct.unpack_from("<i", d, 0x10)[0]
    assert magic == L.SAVE_MAGIC, "magic inesperado en %s" % p
    return ver, decl, zlib.decompress(d[0x130:decl]), len(d)


def main() -> int:
    fallos = []

    def check(ok, texto):
        print(("OK   " if ok else "FALLO ") + texto)
        if not ok:
            fallos.append(texto)

    check(md5(REAL) == MD5_REAL_ESPERADO,
          "save real intacto: md5 %s (esperado %s)" % (md5(REAL), MD5_REAL_ESPERADO))
    check(md5(COPIA) == MD5_COPIA_ESPERADO,
          "copia con el disco: md5 %s (esperado %s)" % (md5(COPIA), MD5_COPIA_ESPERADO))
    check(md5(BACKUP) == MD5_REAL_ESPERADO,
          "backup del escritor = copia sin tocar (md5 %s)" % md5(BACKUP))

    ver, decl, pay, n = crudo(COPIA)
    vb, declb, payb, nb = crudo(BACKUP)
    check(ver == L.VERSION_3_0_0 and vb == L.VERSION_3_0_0,
          "version de save 0x%08X en copia y backup (3.0.0)" % ver)
    lay = L.get(ver)
    check(len(pay) == lay.payload_size,
          "cuerpo crudo de %d B = payload_size del layout 3.0.0" % len(pay))

    # 1) el registro del hueco 117, tal cual, contra lo que escribiria PokoHex Item.Set
    inv = lay.region_by_role("inventory")
    off = inv.offset + SLOT * inv.stride
    rec = pay[off:off + 5]
    esperado = struct.pack("<I", ID) + bytes([CANT])  # = PokoHex Item.Set(54, 1)
    raw = struct.unpack_from("<I", rec, 0)[0]
    check(rec == esperado,
          "hueco %d en 0x%X: bytes %s = Item.Set(%d, %d) (id=%d, variante=%d, cantidad=%d)"
          % (SLOT, off, rec.hex(), ID, CANT, raw & 0x1FFF, raw >> 13, rec[4]))
    check((payb[off:off + 5]) == bytes(5), "el hueco %d estaba vacio antes (5 bytes a cero)" % SLOT)

    # 2) solo cambian esos 2 bytes en todo el cuerpo crudo
    dif = [i for i in range(len(pay)) if pay[i] != payb[i]]
    check(dif == [off, off + 4],
          "diferencias del cuerpo crudo copia vs backup: %s (esperadas [%d, %d])" % (dif, off, off + 4))

    # 3) la cabecera conserva magia/version y declara la longitud nueva
    d = open(COPIA, "rb").read()
    check(struct.unpack_from("<I", d, 0)[0] == L.SAVE_MAGIC and struct.unpack_from("<I", d, 4)[0] == L.VERSION_3_0_0
          and struct.unpack_from("<I", d, 8)[0] == 0x40001,
          "cabecera: magic/version/+8 (0x40001) intactos")
    check(decl <= len(d) and decl > L.HEADER_SIZE,
          "longitud declarada +0x10 = %d (fichero %d B)" % (decl, len(d)))
    db = open(BACKUP, "rb").read()
    check(d[decl:] == db[declb:],
          "cola tras la longitud declarada identica a la del backup (%d B)" % (len(d) - decl))
    check(abs(len(d) - len(db)) <= 64,
          "tamano del fichero: backup %d B -> copia %d B (solo recompresion zlib)" % (len(db), len(d)))

    # 4) el resto de la copia es copia fiel del save real (la copia se hizo con cp -a)
    print("fallos:", len(fallos))
    return 1 if fallos else 0


if __name__ == "__main__":
    raise SystemExit(main())
