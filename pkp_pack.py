#!/usr/bin/env python3
"""pkp_pack.py - compatibility wrapper for the container CLI.

The implementation lives in `pokopia/container/ktgl.py` (the kit's format layer,
also re-exported by `pokopia.container`). This file keeps the historical
interface, with no new code:

    python pkp_pack.py verify    LI_C0_R.IDX LD_C0_R.BIN
    python pkp_pack.py extract   LI_C0_R.IDX 983 salida.bin
    python pkp_pack.py unpack-all / pack / set / repack / roundtrip

For the kit commands (table information, mods) use `pkp.py`.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pokopia.container.ktgl import *  # noqa: F401,F403
from pokopia.container.ktgl import main  # noqa: F401

if __name__ == "__main__":
    sys.exit(main())
