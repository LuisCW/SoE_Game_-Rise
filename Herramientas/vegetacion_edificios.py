# -*- coding: utf-8 -*-
"""
La vegetación y las rocas de los edificios, con las piezas del paisaje nuevo (paisaje_piezas.py, v2): copas de tarjetas de
hojas recortadas sobre un volumen interior, abetos de pisos de agujas, cipreses, palmeras de hojas pinnadas, matas de
briznas con flores de pétalos y peñascos tallados con musgo. Antes los edificios llevaban bolas y conos lisos (Pieza.arbol,
Pieza.mata, civ_comun.pino…), que se veían de juguete junto al paisaje.

No cambia dónde ni de qué tamaño va cada cosa: cada función vieja se sustituye por la pieza nueva, escalada para ocupar lo
mismo (la pieza del paisaje se hace a su tamaño de siempre y se encoge en bloque, así guarda sus proporciones).

    import vegetacion_edificios as VE
    VE.aplicar(modulo_del_estilo)      # antes de construir los edificios
"""
import math
from blender_imperial import Pieza, MATERIALES
import paisaje_piezas as PP
import civ_comun

_orig = {}


def _tinte(t, k=0.78, base=(0.30, 0.46, 0.19)):
    """Los tintes de los edificios eran para el material «Hoja» liso (más claro): a la escala de las tarjetas de hojas."""
    if t is None: return base
    return tuple(min(1.0, c * k) for c in t)


def _giro(m, x, y):
    return (x * 37.0 + y * 91.0) % 360.0


def arbol(self, x, y, z, h=0.7, r=0.3, tinte=(0.45, 0.50, 0.30)):
    """Árbol de hoja ancha: el frondoso del paisaje (2,6 de alto), encogido a h."""
    H = 2.6; R = max(0.55, min(1.4, r / h * H * 1.25))
    with self.en(x, y, z, _giro(self, x, y), esc=h / H):
        PP.frondoso(self, H, R, _tinte(tinte), PP.TRONCO, 5)


def cipres(self, x, y, z, h=0.9, r=0.13):
    H = 3.2
    with self.en(x, y, z, _giro(self, x, y), esc=h / H):
        PP.cipres(self, H, max(0.24, min(0.42, r / h * H)))


def mata(self, x, y, z, r=0.12, tinte=(0.30, 0.45, 0.18), flores=None):
    """Mata: la del paisaje (0,45 de radio), con flores de pétalos si las llevaba."""
    R = 0.45
    fl = None
    if flores: fl = [flores] if isinstance(flores[0], (int, float)) else list(flores)
    with self.en(x, y, z, _giro(self, x, y), esc=r / R):
        PP.matorral(self, R, _tinte(tinte, 1.0), None, 3 if r > 0.1 else 2, 0.8)
        if fl:       # flores grandes, que se lean de lejos (las del paisaje, a este tamaño, no se veían)
            for j in range(11):
                b = self.u(0, 6.28); dd = R * self.u(0.15, 0.85)
                PP.flor(self, math.cos(b) * dd, math.sin(b) * dd, R * (0.62 + 0.25 * (1 - dd / R)), R * 0.2, fl[j % len(fl)])


def maceta(self, x, y, z, flores=(0.82, 0.22, 0.45)):
    self.torno(x, y, [(0.06, z), (0.09, z + 0.12), (0.1, z + 0.14), (0.08, z + 0.14)], ("Estuco", (0.75, 0.42, 0.28)), 9, True)
    self.cil(x, y, z + 0.115, 0.085, 0.02, ("Tierra", (0.38, 0.27, 0.18)), 9)
    mata(self, x, y, z + 0.12, 0.1, flores=flores)


def roca(self, x, y, z, rx, ry, h, mat="Roca", seg=9, anillos=4, irr=0.2, plano=False, suave=False):
    """Peñasco tallado (caras de fractura planas, aristas vivas, la base oscura) en vez de la bola facetada. Las losas planas
    (plano=True: suelos, plataformas) se quedan como estaban."""
    if plano:
        return _orig["roca"](self, x, y, z, rx, ry, h, mat, seg, anillos, irr, plano, suave)
    if isinstance(mat, str): mat = (mat, MATERIALES[mat][2])
    r = max(rx, ry)
    encima = None
    if mat[0] == "Roca" and sum(mat[1]) / 3 < 0.62 and sum(mat[1]) / 3 > 0.3:
        encima = ("Hierba", (0.33, 0.42, 0.19)) if (round(x * 13 + y * 7) % 3) else None
    # el peñasco mide de alto 2·r·alto·(1 − hundir) (es un elipsoide entero, hundido): que mida h, como la roca de antes
    PP.penasco(self, x, y, z, r, mat, alto=h / (2 * r * 0.88), ancho=rx / r, cortes=6, encima=encima, seg=16, anillos=9,
               giro=None, hundir=0.12)


# las funciones sueltas de civ_comun (los estilos las importan con «from civ_comun import *»)

def pino(m, x, y, z, h=1.0, r=0.28, tinte=(0.13, 0.27, 0.17)):
    H = 3.0
    with m.en(x, y, z, _giro(m, x, y), esc=h / H):
        PP.conifera(m, H, max(0.6, min(1.1, r / h * H * 1.1)), tinte, 5)


def roble(m, x, y, z, h=0.9, r=0.34, tinte=(0.24, 0.40, 0.17)):
    H = 2.7
    with m.en(x, y, z, _giro(m, x, y), esc=h / H):
        PP.frondoso(m, H, max(0.7, min(1.4, r / h * H * 1.15)), tinte, PP.TRONCO, 6)


def palmera(m, x, y, z, h=1.0, hojas=7, inclina=0.08, hoja=1.0):
    H = 3.0
    with m.en(x, y, z, _giro(m, x, y), esc=h / H * 1.05):
        PP.palmera_grande(m, H, hojas + 2)


def granado(m, x, y, z, h=0.6, r=0.22):
    H = 1.8
    with m.en(x, y, z, _giro(m, x, y), esc=h / H * 1.1):
        PP.granado_(m)


def papiro(m, x, y, z, n=5, h=0.4):
    PP.papiro(m, x, y, z, n, h)


def aplicar(modulo=None):
    """Pone las piezas nuevas: en la clase Pieza (y sus hijas, que no las redefinen), en civ_comun y en el módulo del estilo."""
    if not _orig:
        for n in ("arbol", "cipres", "mata", "maceta", "roca"): _orig[n] = getattr(Pieza, n)
        for n in ("pino", "roble", "palmera", "granado", "papiro"): _orig["c_" + n] = getattr(civ_comun, n)
    Pieza.arbol, Pieza.cipres, Pieza.mata, Pieza.maceta, Pieza.roca = arbol, cipres, mata, maceta, roca
    nuevas = {"pino": pino, "roble": roble, "palmera": palmera, "granado": granado, "papiro": papiro}
    for mod in (civ_comun, modulo):
        if mod is None: continue
        for n, f in nuevas.items():
            if getattr(mod, n, None) is _orig["c_" + n]: setattr(mod, n, f)
    # las palmeras del paisaje (paisaje_piezas importa la palmera vieja de civ_comun para otras piezas): no se tocan
