#!/usr/bin/env python3
"""pkp - CLI del kit de datos de Pokemon Pokopia.

    python pkp.py info
    python pkp.py table 1097 --rows 1320:1330
    python pkp.py row 1097 1324
    python pkp.py mod validate ejemplos/editar-fila
    python pkp.py mod apply ejemplos/editar-fila --container build/copia

Portado de `pokopia-tools` master:pkp.py (GPL-3.0-or-later) como entrypoint
del repo nuevo; llama a `pokopia.cli.main`.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pokopia.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
