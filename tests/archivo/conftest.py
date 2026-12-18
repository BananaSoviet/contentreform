"""Tests apartados del port (día 1): no los recolecta pytest.

Mecanismo oficial de pytest: `collect_ignore_glob` en el conftest.py de la
carpeta (https://docs.pytest.org/en/stable/reference/reference.html#confval-collect_ignore_glob).

Aqui vive `test_mod_ejemplo_regalo.py`: su unico fallo al portar es que lee
`mods/mod-ejemplo-regalo/`, que no viaja en la lista blanca del repo nuevo
(es el «mod de regalo» del aparato, que el propio conftest de arriba ya
declaraba como «fichero que no viaja en la release»).
"""

collect_ignore_glob = ["*"]
