# -*- coding: utf-8 -*-
"""Una «parcela» de prueba con la vegetación y las rocas de los edificios, para mirarla de cerca:
    blender --background --factory-startup --python Herramientas/blender_edificios_imperio.py -- --estilo pruebaveg --renders <dir>
(con --vegetacion-vieja, las piezas de antes, para comparar). Arriba: árbol, ciprés, pino, roble, palmera, granado;
abajo: matas, mata con flores, maceta, papiro, rocas."""
import civ_comun as C
from blender_imperial import Pieza


def parcela(m, n):
    m.caja(0, 0, -0.04, 3.0, 3.0, 0.04, ("Hierba", (0.46, 0.56, 0.26)), bis=False)
    m.arbol(-1.1, 0.8, 0, 0.75, 0.26)
    m.cipres(-0.45, 0.8, 0, 0.9, 0.13)
    C.pino(m, 0.15, 0.8, 0, 0.95, 0.28)
    C.roble(m, 0.8, 0.8, 0, 0.85, 0.34)
    C.palmera(m, 1.2, 0.1, 0, 0.95, 7, 0.06)
    C.granado(m, -1.1, -0.1, 0, 0.55, 0.2)
    m.mata(-0.5, -0.1, 0, 0.12, (0.30, 0.45, 0.18))
    m.mata(-0.2, -0.1, 0, 0.12, (0.28, 0.46, 0.22), (0.95, 0.8, 0.25))
    m.maceta(0.15, -0.1, 0)
    C.papiro(m, 0.5, -0.1, 0, 5, 0.4)
    m.roca(-0.9, -0.9, 0, 0.36, 0.3, 0.4, ("Roca", (0.5, 0.52, 0.5)), irr=0.25)
    m.roca(-0.2, -0.95, 0, 0.5, 0.36, 0.7, ("Roca", (0.55, 0.53, 0.5)), irr=0.22)
    m.roca(0.6, -0.95, 0, 0.3, 0.26, 0.25, ("Roca", (0.32, 0.3, 0.3)), irr=0.25)


def _fn(m, n):
    import importlib, vegetacion_edificios as VE
    # las funciones sueltas se buscan en civ_comun en el momento (VE.aplicar ya las cambió si toca)
    parcela(m, n)


CIUDAD = {"vegetacion": (3, 1, _fn)}
PUERTO = {}
PIEZA = Pieza
