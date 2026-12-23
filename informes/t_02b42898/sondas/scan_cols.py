# -*- coding: utf-8 -*-
"""Barrido: ¿alguna columna u16 de cualquier tabla de 3.0.0 reproduce un valor de #1097?
Solo lectura. Compara por VALORES DISTINTOS (no masa) contra los conjuntos de cada campo."""
import os, sys, struct
from collections import defaultdict
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import *
from common_extra import *
