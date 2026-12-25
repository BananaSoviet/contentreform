# t_94663c72 — infra de release 1.0 y versión 1.0.0

## Hecho
- `CHANGELOG.md` (inglés): entrada **1.0.0** con el alcance de `docs/ALCANCE-1.0.md` (14 filas de paridad, lo visto en juego, lo que queda fuera), kit `pkp`, `.pkmod` + `mod.toml` y bases 3.0.0 (principal) / 2.0.1a (compatibilidad); histórico 0.8.0/0.7.0/0.6.1/0.6.0 portado sin marcas de proceso (fuera D-022/T10/F19 y enlaces a docs aún ausentes).
- `PROCEDENCIA.md` (inglés, v2): porte del viejo con nombres caídos corregidos — sin `README.md#roadmap`, sin enlaces a `docs/GLOSSARY.md`/`SPEC-*.md` (no están en HEAD), §11 BC6H al estado real (KAT en vez de sha256 del ejecutable; `vendor/` no viaja), §3 "sin código de terceros" → vendor MIT, §4 fila MIT, §5 acota `patches/`, §9 comandos verificados en el CLI nuevo.
- `.github/workflows/tests.yml` (367 B LF = 385 B del viejo), `patches/README.md` y lanzadores `pkp`/`pkp.cmd`: copia literal (CR→LF). El `patches/` viejo solo tenía `README.md`: no había parches que traer.
- `pkp_pack.py`: envoltorio del viejo; único cambio, docstring (fuera la tarjeta y `docs/ARQUITECTURA-KIT.md`, inexistente). Código intacto.
- `pokopia/__init__.py`: `__version__ = "1.0.0"` (única cifra; ningún test fija la anterior: `test_cli` y `test_empaquetado` comparan contra `pokopia.__version__`).

## Medido (.venv Python 3.11.15, zlib 1.3.2)
- `pkp_pack.py --help` → verify/extract/unpack-all/pack/set/repack/roundtrip; con contenedor sintético de `ContainerWriter`: `verify` 0 problemas y `repack` + `cmp` BIN idéntico. Importa también con python 3.14.9.
- `bash ./pkp --version` → `1.0.0`. `check_contenido_juego`: 0 cadenas prohibidas en mis 8 ficheros.
- `run-tests.py`: antes 3 failed / 1256 passed / 129 skipped; después **3 failed / 1256 passed / 129 skipped** (los 3 ajenos: `test_check_repo` ×2, `test_check_contenido_juego` ×1).
- `check_repo.py`: 0 hallazgos en mis ficheros; siguen los 9 previos de `tests/test_mixtapes_*` y hay 11 enlaces rotos en `docs/COMMANDS.md` y `docs/MAKE-A-MOD.md` que otra tarjeta escribe sin versionar en este mismo árbol (no los toco).
- `build_release.py --list`: `version: 1.0.0`; mis 7 entradas pasan a versionadas con el commit.

## Límites
- Release no construida: faltan 8 docs de la WHITELIST en HEAD (otras tarjetas).
- Sin push. Commit local en `master` con mis 8 ficheros + este informe.
