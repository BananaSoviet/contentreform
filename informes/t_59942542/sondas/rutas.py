"""Rutas locales de solo lectura del dump para las sondas de t_59942542.

El dump 2.0.1a se toma de build/romfs201a.txt; el 3.0.0 es el romfs del dump
nup_dump/base de Recompia-0.25.5 (md5 de contenedor 13b92e73.../4b20a316...).
Nada de esto escribe en el dump.
"""
import os

R3 = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
_kit = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
R2 = open(os.path.join(_kit, "build", "romfs201a.txt")).read().strip()
