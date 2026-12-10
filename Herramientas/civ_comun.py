# -*- coding: utf-8 -*-
"""
Lo común a los edificios de Avalorn (celta), Nordmark (nordico), Zahar (persa) y Nekhar (nilotico).

Cada civilización define un «Kit» (su manera de hacer una casa, una torre, un estandarte, un guerrero, un barco, su
máquina de asedio…) y aquí están los edificios cuyo programa es el mismo en todas (la mina, el aserradero, la lonja…),
dibujados con el kit que les toque. Los emblemáticos (centro, tesoro, cuartel, torres, defensa propia, capitanía, faro…)
los dibuja cada civilización en su propio módulo (edificios_<estilo>.py).
Ejes y unidades como en blender_imperial.py: X a la derecha, −Y la fachada, Z arriba; 1 unidad = 1 casilla.
"""
import math
from mathutils import Vector
from blender_imperial import *

Z0 = 0.06
MAR = (0.33, 0.58, 0.70)
HIERRO = ("Metal", (0.36, 0.37, 0.40))
BLANCO = (0.92, 0.90, 0.84)


class PiezaCiv(Pieza):
    """Como Pieza, pero el caballete no lleva las acróteras romanas: cada civilización pone el suyo."""
    def cumbrera(self, a, b, mat="Teja"):
        self.barra(a, b, 0.085, mat, seg=6)

    def almenas_r(self, x, y, z, r, mat, n=10, alto=0.17, t=0.1, pretil=0.1, tapa=None):
        """Como la de Pieza, pero el anillo no lleva tapa (tapaba el adarve con una cara duplicada que salía negra)."""
        self.torno(x, y, [(r, z), (r, z + pretil), (r - t, z + pretil), (r - t, z), (r, z)], mat, 16, False, abajo=False)
        for k in range(n):
            a = 360 * k / n
            with self.en(x, y, z + pretil, a): self.caja(r - t / 2, 0, 0, t + 0.02, 2 * math.pi * r / n * 0.52, alto, mat, techo=tapa, bis=True)


def agua(m, x0, y0, x1, y1, z=0.045, paso=0.45, color=MAR): m.suelo(x0, y0, x1, y1, z, ("Agua", color), paso)


def oscuro(c, k=0.7): return tuple(x * k for x in c)
def claro(c, k=1.25): return tuple(min(1.0, x * k) for x in c)


# ───────────────────────── figuras y objetos ─────────────────────────

def escudo_redondo(m, x, y, z, r=0.13, rot=0.0, rx=-12, color=(0.6, 0.15, 0.12), color2=None, borde=HIERRO, umbo=HIERRO):
    """Escudo redondo apoyado, de cara a −Y. color2: si se da, va en cuartos."""
    with m.en(x, y, z + r, rot, rx=rx + 90):
        if color2 is None:
            m.cil(0, 0, -0.012, r, 0.024, ("Madera", color), 14, suave=False)
        else:
            for k in range(4):
                m.torno(0, 0, [(0.0, -0.012), (r, -0.012), (r, 0.012), (0.0, 0.012)], ("Madera", color if k % 2 == 0 else color2), 4, False, arco=(90 * k, 90 * k + 90), abajo=False)
        m.torno(0, 0, [(r * 0.94, 0.012), (r * 1.04, 0.012), (r * 1.04, -0.014), (r * 0.94, -0.014)], borde, 14, False, abajo=False)
        m.esfera(0, 0, 0.01, r * 0.26, umbo, 7, 3, media=True)


def figura(m, x, y, z, h=0.55, rot=0.0, ropa=(0.3, 0.3, 0.3), ropa2=None, piel=PIEL, casco=None, arma="lanza",
           escudo=None, capa=None, pelo=(0.30, 0.18, 0.10), falda=False, metal=HIERRO):
    """Guerrero pequeño (unos 0,55 de alto). casco: None, «conico», «punta», «tiara», «nemes», «capucha» o «gorro».
    arma: «arco», «lanza», «hacha», «jabalina», «baston» o None. escudo: (color, color2 o None) o «oblongo»."""
    ropa2 = ropa2 or oscuro(ropa)
    with m.en(x, y, z, rot, esc=h / 0.6):
        for s in (-1, 1):
            m.barra((s * 0.045, 0, 0), (s * 0.05, 0, 0.2), 0.07, ("Liso", piel if falda else oscuro(ropa2, 0.8)))
            m.caja(s * 0.045, -0.01, 0, 0.07, 0.1, 0.06, ("Liso", (0.25, 0.15, 0.08)), bis=False)
        m.torno(0, 0, [(0.12 if falda else 0.1, 0.13), (0.1, 0.27)], ("Tela", ropa2 if not falda else BLANCO), 8, False)
        m.torno(0, 0, [(0.09, 0.25), (0.12, 0.36), (0.11, 0.42), (0.04, 0.45)], ("Tela", ropa), 8, True)
        m.torno(0, 0, [(0.1, 0.25), (0.1, 0.28)], ("Lona", (0.35, 0.22, 0.12)), 8, True)
        m.esfera(0, 0, 0.5, 0.062, ("Liso", piel), 7, 5)
        if casco == "conico":
            m.cono(0, 0.004, 0.5, 0.072, 0.11, metal, 8); m.caja(0, -0.066, 0.46, 0.014, 0.012, 0.06, metal, bis=False)
        elif casco == "punta":
            m.esfera(0, 0.006, 0.51, 0.07, metal, 8, 4, media=True); m.cono(0, 0.006, 0.57, 0.03, 0.09, metal, 6)
            m.torno(0, 0.01, [(0.074, 0.44), (0.07, 0.52)], ("Tela", ropa2), 8, False, abajo=False)
        elif casco == "tiara":
            m.cil(0, 0.004, 0.53, 0.066, 0.1, ("Tela", ropa2), 8, r2=0.072); m.torno(0, 0.004, [(0.07, 0.53), (0.074, 0.55)], "Oro", 8, False, abajo=False)
        elif casco == "nemes":
            m.esfera(0, 0.008, 0.51, 0.072, ("Tela", (0.2, 0.32, 0.62)), 8, 4, media=True)
            for s in (-1, 1): m.caja(s * 0.06, 0.0, 0.38, 0.04, 0.05, 0.13, ("Tela", (0.2, 0.32, 0.62)), bis=False)
            m.torno(0, 0.008, [(0.074, 0.5), (0.074, 0.52)], "Oro", 8, False, abajo=False)
        elif casco == "capucha":
            m.esfera(0, 0.012, 0.51, 0.078, ("Tela", ropa2), 8, 4, sz=1.15, media=True)
        elif casco == "gorro":
            m.esfera(0, 0.006, 0.52, 0.068, ("Tela", ropa2), 8, 3, sz=1.2, media=True)
        else:
            m.esfera(0, 0.012, 0.515, 0.066, ("Liso", pelo), 7, 4, media=True)
        if capa: m.prisma([(-0.11, 0.1), (0.11, 0.1), (0.08, 0.43), (-0.08, 0.43)], 0.1, 0.125, ("Tela", capa))
        if arma == "arco":
            m.barra((0.12, 0, 0.4), (0.06, -0.2, 0.39), 0.05, ("Liso", piel)); m.barra((-0.12, 0, 0.4), (-0.02, -0.14, 0.38), 0.05, ("Liso", piel))
            pts = [(0.06, -0.13, 0.12), (0.06, -0.21, 0.26), (0.06, -0.23, 0.39), (0.06, -0.21, 0.52), (0.06, -0.13, 0.66)]
            for a, b in zip(pts, pts[1:]): m.barra(a, b, 0.022, "Madera")
            m.barra(pts[0], pts[-1], 0.006, ("Liso", CREMA))
        elif arma in ("lanza", "jabalina", "baston"):
            m.barra((0.12, 0, 0.4), (0.17, -0.08, 0.28), 0.05, ("Liso", piel))
            lg = 0.62 if arma == "jabalina" else 0.74
            m.barra((0.17, -0.08, 0.0), (0.17, -0.08, lg), 0.02, "Madera")
            if arma == "baston": m.esfera(0.17, -0.08, lg + 0.02, 0.035, ("Brillo", (0.55, 0.95, 0.6)), 6, 4)
            else: m.cono(0.17, -0.08, lg, 0.03, 0.1, metal, 4, False)
        elif arma == "hacha":
            m.barra((0.12, 0, 0.4), (0.17, -0.06, 0.28), 0.05, ("Liso", piel))
            m.barra((0.17, -0.06, 0.12), (0.17, -0.06, 0.52), 0.02, "Madera")
            m.prisma([(0.17, 0.42), (0.27, 0.36), (0.27, 0.56), (0.17, 0.5)], -0.07, -0.05, metal)
        if escudo == "oblongo":
            with m.en(-0.13, -0.07, 0.06): m.caja(0, 0, 0, 0.16, 0.025, 0.38, ("Paja", (0.62, 0.5, 0.3)), bis=False)
        elif escudo:
            escudo_redondo(m, -0.13, -0.08, 0.1, 0.12, 0, 0, escudo[0], escudo[1])


def tunica(m, x, y, z, h=0.55, rot=0.0, ropa=(0.85, 0.85, 0.8), piel=PIEL, capucha=True, baston=False, barba=None):
    """Druida, sacerdote, mago o sabio: túnica larga."""
    with m.en(x, y, z, rot, esc=h / 0.6):
        m.torno(0, 0, [(0.13, 0.0), (0.11, 0.2), (0.085, 0.38), (0.11, 0.42), (0.05, 0.46)], ("Tela", ropa), 9, True)
        m.esfera(0, 0, 0.5, 0.06, ("Liso", piel), 7, 5)
        if barba: m.torno(0, -0.03, [(0.04, 0.38), (0.045, 0.46), (0.0, 0.49)], ("Liso", barba), 6, True)
        if capucha: m.esfera(0, 0.012, 0.51, 0.076, ("Tela", oscuro(ropa, 0.85)), 8, 4, sz=1.2, media=True)
        for s in (-1, 1): m.barra((s * 0.1, 0, 0.4), (s * 0.12, -0.08, 0.26), 0.055, ("Tela", ropa))
        if baston:
            m.barra((0.13, -0.09, 0.0), (0.13, -0.09, 0.72), 0.022, "Madera")
            m.esfera(0.13, -0.09, 0.74, 0.035, ("Brillo", (0.55, 0.95, 0.6)), 6, 4)


def oveja(m, x, y, z, rot=0.0, lana=(0.92, 0.9, 0.84)):
    with m.en(x, y, z, rot):
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * 0.045, sy * 0.06, 0, 0.025, 0.025, 0.08, ("Liso", (0.2, 0.18, 0.16)), bis=False)
        m.esfera(0, 0, 0.13, 0.1, ("Lona", lana), 8, 5, sz=0.7)
        m.esfera(0, -0.11, 0.15, 0.04, ("Liso", (0.2, 0.18, 0.16)), 6, 4, sz=1.2)


def vaca(m, x, y, z, rot=0.0, piel=(0.48, 0.30, 0.18), cuernos=True):
    with m.en(x, y, z, rot):
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * 0.06, sy * 0.1, 0, 0.035, 0.035, 0.12, ("Liso", oscuro(piel)), bis=False)
        m.caja(0, 0, 0.11, 0.16, 0.3, 0.12, ("Liso", piel), bis=False)
        m.caja(0, -0.19, 0.16, 0.09, 0.11, 0.09, ("Liso", piel), bis=False)
        if cuernos:
            for s in (-1, 1): m.barra((s * 0.04, -0.19, 0.24), (s * 0.1, -0.2, 0.29), 0.018, ("Liso", CREMA))


def gato(m, x, y, z, h=0.1, rot=0.0, color=(0.15, 0.13, 0.12)):
    """Gato sentado (de Nekhar: no se pisa a un gato)."""
    with m.en(x, y, z, rot, esc=h / 0.1):
        m.torno(0, 0, [(0.03, 0.0), (0.032, 0.03), (0.018, 0.07), (0.0, 0.075)], ("Liso", color), 7, True)
        m.esfera(0, -0.006, 0.085, 0.017, ("Liso", color), 6, 4)
        for s in (-1, 1): m.cono(s * 0.009, -0.004, 0.096, 0.007, 0.016, ("Liso", color), 4, False)
        m.barra((0.0, 0.03, 0.005), (0.035, 0.0, 0.002), 0.008, ("Liso", color))


def cuervo(m, x, y, z, rot=0.0, alas=False, esc=1.0):
    with m.en(x, y, z, rot, esc=esc):
        negro = ("Liso", (0.06, 0.06, 0.08))
        m.esfera(0, 0, 0.03, 0.03, negro, 6, 4, sz=0.8); m.esfera(0, -0.03, 0.05, 0.018, negro, 6, 4)
        m.cono(0, -0.045, 0.05, 0.007, 0.02, ("Liso", (0.2, 0.2, 0.2)), 4, False) if False else m.barra((0, -0.045, 0.05), (0, -0.065, 0.046), 0.008, ("Liso", (0.2, 0.2, 0.22)))
        m.barra((0, 0.02, 0.03), (0, 0.06, 0.02), 0.015, negro, 0.004)
        if alas:
            for s in (-1, 1): m.prisma([(0, 0.035), (s * 0.09, 0.08), (s * 0.07, 0.03)], -0.012, 0.012, negro)


def hoguera(m, x, y, z, r=0.14, piedras=True):
    m.hoguera(x, y, z, r, piedras); return
    if piedras:
        for k in range(8):
            a = k * math.pi / 4
            m.esfera(x + r * 1.15 * math.cos(a), y + r * 1.15 * math.sin(a), z, r * 0.25, ("Roca", (0.45, 0.43, 0.4)), 5, 3, sz=0.8)
    for k in range(4):
        a = k * math.pi / 4
        m.barra((x - r * math.cos(a), y - r * math.sin(a), z + 0.02), (x + r * math.cos(a), y + r * math.sin(a), z + 0.05), 0.045, ("Madera", (0.3, 0.2, 0.12)), seg=5)
    m.llama(x, y, z + 0.04, r * 0.9)


def lena(m, x, y, z, n=8, rot=0.0, largo=0.4):
    """Pila de leña cortada."""
    with m.en(x, y, z, rot):
        k = 0
        for fila in range(4):
            for i in range(4 - fila):
                if k >= n: return
                m.tronco((-0.15 * (4 - fila) / 2 + 0.15 * i + 0.075, -largo / 2, 0.06 + fila * 0.1), (-0.15 * (4 - fila) / 2 + 0.15 * i + 0.075, largo / 2, 0.06 + fila * 0.1), 0.055, 6)
                k += 1


def menhir(m, x, y, z, h=0.6, w=0.16, rot=0.0, mat=("Roca", (0.55, 0.56, 0.55)), marcas=None):
    """Piedra erguida. marcas: material de las muescas (ogam o runas)."""
    with m.en(x, y, z, rot):
        m.caja(0, 0, 0, w, w * 0.6, h, mat, r=0.72)
        m.torno(0, 0, [(w * 0.36, h), (w * 0.22, h + w * 0.25), (0, h + w * 0.32)], mat, 6, True, abajo=False)
        if marcas:
            for k in range(5): m.caja(w * 0.36 * (1 - 0.28 * k / h * h * 0.0) - w * 0.2, -w * 0.3 - 0.004, h * (0.18 + 0.13 * k), w * (0.2 + 0.12 * (k % 2)), 0.01, 0.018, marcas, bis=False)


def pino(m, x, y, z, h=1.0, r=0.28, tinte=(0.13, 0.27, 0.16)):
    m.cil(x, y, z, 0.035, h * 0.3, "Madera", 5)
    for k in range(3):
        zz = z + h * (0.18 + 0.24 * k); rr = r * (1 - 0.25 * k)
        m.cono(x, y, zz, rr, h * 0.42, ("Hoja", tuple(c * (0.9 + 0.08 * k) for c in tinte)), 8)


def roble(m, x, y, z, h=0.9, r=0.34, tinte=(0.24, 0.40, 0.17)):
    m.barra((x, y, z), (x + 0.02, y, z + h * 0.5), 0.1, ("Madera", (0.36, 0.26, 0.16)), 0.07, seg=6)
    for dx, dy, dz, k in ((0, 0, 0.72, 1.0), (-0.55, -0.2, 0.6, 0.68), (0.55, 0.15, 0.62, 0.7), (0.1, 0.5, 0.64, 0.62), (-0.1, -0.5, 0.66, 0.6)):
        m.esfera(x + dx * r, y + dy * r, z + h * dz, r * k, ("Hoja", tuple(c * (0.85 + 0.25 * k * (1 if dx >= 0 else 0.8)) for c in tinte)), 8, 5, sz=0.82)


def palmera(m, x, y, z, h=1.0, hojas=7, inclina=0.08, hoja=1.0):
    pts = [(x + inclina * (k / 5) ** 2, y, z + h * k / 5) for k in range(6)]
    for a, b in zip(pts, pts[1:]): m.barra(a, b, 0.06, ("Madera", (0.5, 0.38, 0.24)), 0.052, seg=6)
    cx, cy, cz = pts[-1]
    for k in range(hojas):
        an = 2 * math.pi * k / hojas
        d = (math.cos(an), math.sin(an))
        a = (cx, cy, cz); b = (cx + d[0] * 0.24 * hoja, cy + d[1] * 0.24 * hoja, cz + 0.06 * hoja); c = (cx + d[0] * 0.42 * hoja, cy + d[1] * 0.42 * hoja, cz - 0.12 * hoja)
        for p, q in ((a, b), (b, c)):
            m.barra(p, q, 0.075, ("Hoja", (0.30, 0.48, 0.18)), 0.03, seg=4)
    m.esfera(cx, cy, cz - 0.03, 0.05, ("Liso", (0.45, 0.28, 0.12)), 6, 4)


def granado(m, x, y, z, h=0.6, r=0.22):
    m.arbol(x, y, z, h, r, (0.30, 0.44, 0.18))
    for k in range(6):
        a = k * 1.05
        m.esfera(x + math.cos(a) * r * 0.85, y + math.sin(a) * r * 0.85, z + h * 0.7 + 0.05 * (k % 2), 0.03, ("Liso", (0.78, 0.12, 0.12)), 5, 3)


def papiro(m, x, y, z, n=5, h=0.4):
    for k in range(n):
        a = k * 2.4; rr = 0.05 + 0.03 * (k % 3)
        px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
        hh = h * (0.8 + 0.1 * (k % 3))
        m.barra((px, py, z), (px + math.cos(a) * 0.04, py + math.sin(a) * 0.04, z + hh), 0.012, ("Hoja", (0.36, 0.52, 0.2)))
        m.torno(px + math.cos(a) * 0.04, py + math.sin(a) * 0.04, [(0.0, z + hh), (0.06, z + hh + 0.05), (0.0, z + hh + 0.03)], ("Hoja", (0.45, 0.58, 0.22)), 6, True, abajo=False)


def cultivo(m, x0, y0, x1, y1, color=(1.0, 0.82, 0.40), h=0.16, paso=0.115, mat="Paja", surcos=True):
    """Bancal con mies en hileras a lo largo de x."""
    filas = max(1, round((y1 - y0) / 0.29))
    for k in range(filas):
        y = y0 + (y1 - y0) * (k + 0.5) / filas
        if surcos: m.caja((x0 + x1) / 2, y, 0, x1 - x0, (y1 - y0) / filas - 0.04, 0.1, "Tierra", bis=False)
        num = max(1, round((x1 - x0) / paso))
        for i in range(num):
            xx = x0 + (i + 0.5) * (x1 - x0) / num
            for s in (-1, 0, 1):
                hh = h * m.u(0.82, 1.18)
                m.torno(xx + m.u(-0.03, 0.03), y + s * 0.07 + m.u(-0.015, 0.015), [(0.022, 0.1), (0.05, 0.1 + hh * 0.75), (0.0, 0.1 + hh * 1.25)],
                        (mat, (color[0] * m.u(.92, 1.04), color[1] * m.u(.9, 1.04), color[2])), 4, False, abajo=False, giro=m.u(0, 1))


def bandera(m, x, y, z, h, w, l, color, rot=0.0, asta="Madera", punta=HIERRO, forma="rect", color2=None, emblema=None):
    """Bandera que ondea de lado (hacia +X), en un asta. forma: rect, trian (triangular), cola (de golondrina)."""
    with m.en(x, y, z, rot):
        m.cil(0, 0, 0, 0.022, h, asta, 6)
        m.cono(0, 0, h, 0.03, 0.09, punta, 4, False)
        zt = h - 0.04
        if forma == "trian": pts = [(0, zt), (l, zt - w * 0.5), (0, zt - w)]
        elif forma == "cola": pts = [(0, zt), (l, zt), (l * 0.72, zt - w * 0.5), (l, zt - w), (0, zt - w)]
        else: pts = [(0, zt), (l, zt - w * 0.06), (l, zt - w * 1.0), (0, zt - w)]
        ond = [(px, pz) for px, pz in pts]
        m.prisma(ond, -0.008, 0.008, ("Tela", color))
        if color2: m.prisma([(0, zt - w * 0.42), (l * 0.98, zt - w * 0.47), (l * 0.98, zt - w * 0.58), (0, zt - w * 0.58)], -0.012, 0.012, ("Tela", color2))
        if emblema: emblema(m, l * 0.42, -0.012, zt - w * 0.5, w * 0.22)


# ───────────────────────── el kit de una civilización ─────────────────────────

class Kit:
    """Lo que cada civilización sobreescribe. Valores por defecto neutros."""
    estilo = "neutro"
    piedra = ("Sillar", (0.7, 0.7, 0.7))
    roca = ("Roca", (0.55, 0.52, 0.48))
    bloque = "Marmol"
    madera = ("Madera", (0.5, 0.34, 0.2))
    paja = ("Paja", (0.8, 0.66, 0.36))
    pavimento = "Losas"
    tierra = "Tierra"
    color = (0.3, 0.3, 0.3)          # del estandarte
    acento = (0.8, 0.6, 0.2)
    vela = (0.9, 0.86, 0.75)
    casco_barco = (0.50, 0.34, 0.20)
    raya_barco = None
    agua = MAR

    def est(self, n): return dict(muro=self.piedra, zocalo=self.piedra, marco=self.madera, techo="Teja", acento=self.acento)
    def suelo(self, m, tam, n, mat=None): return m.base(tam, mat or (self.pavimento if n >= 3 else self.tierra), self.piedra if n >= 3 else None)
    def casa(self, m, x, y, w, d, h, n, rot=0.0, eje="x", puerta=True, ventanas=True, techo=None):
        with m.en(x, y, 0, rot):
            zc = m.cuerpo(0, 0, Z0, w, d, h, self.est(n)["muro"], None, None)
            m.tejado2(-w / 2, -d / 2, w / 2, d / 2, zc, min(w, d) * 0.4, eje=eje, muro=self.est(n)["muro"])
        return Z0 + h + min(w, d) * 0.4
    def cobertizo(self, m, x0, y0, x1, y1, h, n, eje="x"):
        for xx in (x0, x1):
            for yy in (y0, y1): m.caja(xx, yy, Z0, 0.09, 0.09, h, self.madera)
        if hasattr(self, "tejado"): self.tejado(m, x0, y0, x1, y1, Z0 + h, min(x1 - x0, y1 - y0) * 0.32, n, eje)
        else: m.tejado2(x0, y0, x1, y1, Z0 + h, min(x1 - x0, y1 - y0) * 0.32, "Teja", eje=eje, alero=0.08)
    def torre(self, m, x, y, w, h, n): m.caja(x, y, 0, w, w, h, self.piedra); return h
    def emblema(self, m, x, y, z, r, rot=0.0): m.esfera(x, y, z, r * 0.6, "Oro", 8, 4)
    def estandarte(self, m, x, y, z, h, rot=0.0): bandera(m, x, y, z, h, 0.3, 0.32, self.color, rot)
    def pendon(self, m, x, y, z, w, l, rot=0.0):
        with m.en(x, y, z, rot):
            m.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, self.madera, bis=False)
            m.prisma([(-w / 2, -l), (0, -l - w * 0.3), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", self.color))
            self.emblema(m, 0, -0.035, -l * 0.45, w * 0.24)
    def guerrero(self, m, x, y, z, h=0.55, rot=0.0, arma="lanza"):
        if m.guardia(x, y, z, h, rot, arma): return
        figura(m, x, y, z, h, rot, self.color, arma=arma)
    def sabio(self, m, x, y, z, h=0.55, rot=0.0): tunica(m, x, y, z, h, rot)
    def arbol(self, m, x, y, z, h=0.8): m.arbol(x, y, z, h, h * 0.32)
    def adorno(self, m, x, y, z, n, rot=0.0):
        """El remate que gana un edificio en los niveles altos (estatua, piedra erguida, esfinge…)."""
        m.estatua(x, y, z, 0.4, "Oro", 0.15, rot=rot)
    def farol(self, m, x, y, z, h=0.6): m.farol(x, y, z, h)
    def brasero(self, m, x, y, z, h=0.3, r=0.1): m.brasero(x, y, z, h, r)
    def tienda(self, m, x, y, z, w, d, h, rot=0.0, jefe=False):
        m.tienda(x, y, z, w, d, h, rot, tinte=self.color if jefe else None, ribete="Oro" if jefe else None)
    def cerca(self, m, a, b, n, h=0.3): m.empalizada(a, b, Z0, h, 0.12)
    def silo(self, m, x, y, r, h, n): m.cil(x, y, Z0, r, h, self.piedra, 12); m.cono(x, y, Z0 + h, r * 1.1, h * 0.5, self.paja, 12); return Z0 + h * 1.5
    def maquina(self, m, x, y, z, rot=0.0, esc=1.0, n=1): pass
    def cultivo(self, m, x0, y0, x1, y1, n): cultivo(m, x0, y0, x1, y1)
    def animales(self, m, x0, y0, x1, y1, n):
        for k in range(1 + n // 2): oveja(m, x0 + (x1 - x0) * ((k * 0.37) % 1), y0 + (y1 - y0) * ((k * 0.61) % 1), Z0, k * 70)
    def barco(self, m, x, y, z, largo, rot=0.0, n=3, forro=1.0, vela=True, cuadernas=False):
        m.casco(x, y, z, largo, largo * 0.36, largo * 0.2, rot=rot, forro=forro, cuadernas=cuadernas, cubierta=forro >= 1, tinte=self.casco_barco, raya=self.raya_barco, n=10)
    def portal_mina(self, m, x, y, n):
        mt = self.madera
        m.caja(x, y + 0.22, 0, 0.5, 0.4, 0.72, ("Liso", HUECO), bis=False)
        for s in (-1, 1): m.caja(x + s * 0.3, y, 0, 0.12, 0.14, 0.78, mt)
        m.caja(x, y, 0.78, 0.82, 0.17, 0.12, mt)
    def obrero(self, m, x, y, z, rot=0.0): figura(m, x, y, z, 0.5, rot, oscuro(self.color, 1.3), arma=None, casco="gorro")


# ───────────────────────── edificios comunes (se dibujan con el kit) ─────────────────────────

def mina(K, m, n):
    """La mina de oro: el cerro con las vetas, la boca de la galería, la vagoneta y el taller de fundir."""
    K.suelo(m, 3, n, K.tierra)
    roca = K.roca
    m.roca(0.55, 0.62, 0, 0.85, 0.72, 1.15 + 0.06 * n, roca, irr=0.22)
    for k in range(3 + 2 * n):
        a = math.radians(-115 - (k * 47) % 130); zz = 0.7 + 0.22 * (k % 6)
        q = m.en_superficie((0.55 + 3 * math.cos(a), 0.62 + 3 * math.sin(a), zz + 0.6), (0.55, 0.62, zz))
        if q is not None: m.veta(q.x, q.y, q.z, 0.065 + 0.011 * n)
    m.roca(1.05, 0.15, 0, 0.36, 0.5, 0.75, roca, irr=0.25); m.roca(-0.15, 0.95, 0, 0.5, 0.38, 0.7, roca, irr=0.25); m.roca(1.0, 0.95, 0, 0.4, 0.36, 0.9, roca, irr=0.25)
    K.portal_mina(m, 0.42, -0.28, n)
    if n >= 2:
        for s in (-1, 1): m.antorcha(0.42 + s * 0.3, -0.35, 0.5)
    for s in (-1, 1): m.caja(0.42 + s * 0.11, -0.8, Z0, 0.035, 1.1, 0.035, "Metal", bis=False)
    for k in range(6): m.caja(0.42, -0.33 - 0.19 * k, Z0, 0.36, 0.07, 0.02, "Madera", bis=False)
    with m.en(0.42, -0.85, Z0 + 0.04):
        m.caja(0, 0, 0.1, 0.3, 0.42, 0.2, "Madera" if n < 4 else "Metal", r=1.15)
        for sx in (-1, 1):
            for sy in (-1, 1): m.rueda(sx * 0.14, sy * 0.13, 0.08, 0.075, 0.035, radios=0, mat="Metal")
        m.esfera(0, 0, 0.27, 0.17, "Oro", 8, 4, sz=0.7, media=True)
        for k in range(4): m.veta(0.09 * math.cos(k * 1.6), 0.12 * math.sin(k * 1.6), 0.36, 0.06)
    zc = K.casa(m, -0.78, 0.5, 0.95, 0.95, 0.5 + 0.06 * n, n, eje="y")
    if n >= 2:
        m.caja(-0.42, 0.88, Z0, 0.24, 0.24, 0.9 + 0.08 * n, K.piedra); m.caja(-0.42, 0.88, Z0 + 0.9 + 0.08 * n, 0.3, 0.3, 0.06, K.piedra); m.llama(-0.42, 0.88, Z0 + 0.93 + 0.08 * n, 0.07)
    m.yunque(-0.95, -0.42, Z0, 20)
    m.monedas(-0.45, -0.85, Z0, 0.16 + 0.03 * n, 0.1 + 0.035 * n, 4 + 2 * n)
    if n >= 3: m.cofre(-1.0, -0.95, Z0, 0.36, 15)
    if n >= 3: K.obrero(m, 0.05, -0.55, Z0, 30)
    if n >= 4: K.estandarte(m, 1.2, -1.15, Z0, 1.2)
    if n >= 5: m.monedas(-1.05, -0.62, Z0, 0.16, 0.14, 6); K.emblema(m, 0.42, -0.37, 1.02, 0.08)
    if n >= 6: K.guerrero(m, 1.0, -0.6, Z0, 0.5, -20, "lanza"); K.estandarte(m, -1.2, -0.15, Z0, 1.3)
    if n >= 7: K.adorno(m, 0.95, -1.05, Z0, n, 20)


def granja(K, m, n):
    """La granja: los campos (cada civilización los suyos), la casa, el pajar, el pozo y los animales."""
    K.suelo(m, 3, n, K.tierra)
    m.suelo(-1.25, -1.25, 1.25, 1.25, Z0 + 0.005, "Hierba", 0.5)
    K.cultivo(m, -1.18, -1.18, 0.62 if n < 5 else 0.3, -0.15 + 0.03 * min(n, 4), n)
    zc = K.casa(m, 0.72, 0.72, 1.0, 0.85, 0.52 + 0.05 * n, n)
    K.animales(m, -1.15, 0.1, -0.2, 1.1, n)
    if n >= 2:      # pozo
        m.torno(1.0, -0.3, [(0.17, Z0), (0.17, Z0 + 0.2), (0.12, Z0 + 0.2), (0.12, Z0 + 0.1)], K.piedra, 10, False)
        m.cil(1.0, -0.3, Z0, 0.12, 0.14, ("Agua", K.agua), 10)
        for s in (-1, 1): m.caja(1.0 + s * 0.16, -0.3, Z0, 0.04, 0.04, 0.48, "Madera", bis=False)
        m.barra((0.84, -0.3, Z0 + 0.46), (1.16, -0.3, Z0 + 0.46), 0.035, "Madera")
    m.carro(0.95, -0.8, Z0, 0, "paja" if n < 4 else "sacos")
    if n >= 3:
        for k in range(3): m.saco(0.4 + 0.14 * k, 0.08, Z0, 0.09)
        K.obrero(m, -0.2, -0.05, Z0, 200)
    if n >= 4: K.arbol(m, 1.18, 0.0, Z0, 0.7)
    if n >= 5:
        K.casa(m, -0.62, 0.95 if n >= 6 else 1.0, 0.75, 0.5, 0.42, n)
    if n >= 6: K.estandarte(m, 1.22, -1.2, Z0, 1.15)
    if n >= 7: K.adorno(m, 0.5, -0.95, Z0, n)


def aserradero(K, m, n):
    """El aserradero: el cobertizo con la sierra, los troncos, las tablas y, más adelante, la rueda de agua y la grúa."""
    K.suelo(m, 3, n, K.tierra)
    h = 0.78 + 0.06 * n
    K.cobertizo(m, -0.55, -0.05, 1.15, 1.1, h, n)
    m.caja(0.3, 0.4, Z0 + 0.3, 1.35, 0.34, 0.07, "Madera")
    for x in (-0.25, 0.85): m.caja(x, 0.4, Z0, 0.1, 0.3, 0.3, "Madera", bis=False)
    m.tronco((-0.4, 0.4, Z0 + 0.46), (0.62, 0.4, Z0 + 0.46), 0.1)
    with m.en(0.3, 0.4, Z0 + 0.52, 0, rx=90): m.cil(0, 0, -0.012, 0.22, 0.024, "Metal", 16, suave=False)
    for y in (0.2, 0.6): m.caja(0.3, y, Z0 + 0.3, 0.05, 0.05, 0.5, "Madera", bis=False)
    m.caja(0.3, 0.4, Z0 + 0.78, 0.06, 0.5, 0.06, "Madera", bis=False)
    m.troncos(-0.85, -0.78, Z0, min(10, 3 + n), 0.95, 0.085, 0, 4)
    m.tablas(0.25, -0.85, Z0, 2 + n, 0.75, 0.42, 90)
    if n >= 2: m.tablas(0.98, -0.75, Z0, 1 + n, 0.85, 0.36, 0)
    if n >= 3:
        m.suelo(-1.28, 0.15, -0.78, 1.25, Z0 + 0.03, ("Agua", K.agua), 0.4)
        for xx in (-0.76, -1.3): m.caja(xx, 0.7, 0, 0.06, 1.1, 0.16, K.piedra, bis=False)
        m.rueda(-1.02, 0.7, 0.5, 0.46, 0.22, radios=8)
        for k in range(10):
            a = 2 * math.pi * k / 10
            with m.en(-1.02, 0.7 + 0.46 * math.cos(a), 0.5 + 0.46 * math.sin(a), 0, rx=math.degrees(a)): m.caja(0, 0, 0, 0.24, 0.12, 0.02, "Madera", bis=False)
        m.barra((-1.02, 0.7, 0.5), (-0.3, 0.7, 0.5), 0.07, "Madera")
    else:
        lena(m, -0.95, 0.62, Z0, 3 + 2 * n, 90)
    if n >= 2: K.obrero(m, -0.2, -0.35, Z0, 20)
    if n >= 4: m.grua(-0.35, -0.2, Z0, 1.15, 0.3, 25, "troncos", False)
    m.cil(-0.25, -0.75 if n < 4 else 0.1, Z0, 0.1, 0.16, ("Madera", (0.42, 0.28, 0.17)), 8)
    if n >= 5: K.estandarte(m, 1.22, -1.22, Z0, 1.25); K.pendon(m, 0.3, -0.14, Z0 + h, 0.24, 0.3)
    if n >= 6: K.casa(m, 1.0, 1.0, 0.5, 0.42, 0.42, n)
    if n >= 7: K.adorno(m, -0.4, -1.12, Z0, n)


def cantera(K, m, n):
    """La cantera: el frente de roca cortado en bancos, los bloques, la grúa y el carro."""
    K.suelo(m, 3, n, K.tierra)
    roca, b = K.roca, K.bloque
    m.roca(0.75, 0.95, 0, 0.68, 0.5, 1.45 + 0.05 * n, roca, irr=0.2); m.roca(-0.55, 1.05, 0, 0.6, 0.35, 0.95, roca, irr=0.22); m.roca(1.15, 0.2, 0, 0.3, 0.55, 0.8, roca, irr=0.22)
    m.caja(0.25, 0.55, 0, 1.7, 0.9, 0.42, b); m.caja(0.5, 0.72, 0.42, 1.2, 0.62, 0.36 + 0.02 * n, b); m.caja(0.72, 0.85, 0.78 + 0.02 * n, 0.72, 0.4, 0.28, b)
    m.caja(-0.32, 0.22, 0, 0.5, 0.42, 0.24, b); m.caja(0.62, 0.02, 0, 0.72, 0.3, 0.2, b)
    for k in range(6): m.caja(-0.45 + 0.28 * k, 0.095, 0.3, 0.04, 0.02, 0.1, "Madera", bis=False)
    pos = [(-0.15, -0.5, 8), (0.35, -0.62, -12), (-0.1, -0.95, 20), (0.5, -1.05, 5), (0.85, -0.72, 30), (0.95, -1.12, -8), (-0.55, -1.1, 14), (0.15, -0.28, -5)]
    for k in range(min(len(pos), 2 + n)):
        x, y, r = pos[k]; m.bloque(x, y, Z0, 0.38, 0.3, 0.24, r, b)
        if n >= 4 and k < n - 2: m.bloque(x + 0.02, y, Z0 + 0.24, 0.32, 0.26, 0.2, r + 12, b)
    m.grua(-0.85, -0.15, Z0, 1.2 + 0.05 * n, 0.5, 40, None, n >= 2)
    m.bloque(-0.85 + 0.5 * math.sin(math.radians(40)), -0.15 - 0.5 * math.cos(math.radians(40)), Z0 + 0.5, 0.32, 0.24, 0.2, 40, b)
    m.carro(-0.85, -1.05, Z0, 78, None); m.bloque(-0.85, -1.05, Z0 + 0.21, 0.32, 0.4, 0.22, 78, b)
    if n >= 2:
        K.cobertizo(m, -1.25, 0.55, -0.6, 1.1, 0.5, n)
        m.caja_madera(-0.9, 0.8, Z0, 0.24)
    if n >= 3:
        for x in (0.02, 0.5, 0.98):
            for y in (0.12, 0.34): m.caja(x, y, Z0 + 0.2, 0.05, 0.05, 1.05, "Madera", bis=False)
        for zz in (0.62, 1.02): m.caja(0.5, 0.23, zz, 1.08, 0.3, 0.035, ("Madera", (0.66, 0.48, 0.3)), bis=False)
        K.obrero(m, 0.3, 0.23, 0.655, 10)
    if n >= 4: K.estandarte(m, 1.2, -1.2, Z0, 1.2)
    if n >= 5: K.obrero(m, 0.05, -0.75, Z0, -30)
    if n >= 6: K.adorno(m, 0.72, 0.85, 1.06 + 0.12, n)


def almacenGrano(K, m, n):
    """El granero: los silos de cada civilización en un patio, con los sacos y el carro."""
    K.suelo(m, 3, n)
    silos = [(-0.84, 0.84, 0.3), (0.0, 0.9, 0.27), (0.84, 0.84, 0.28), (-0.86, -0.02, 0.27), (0.86, -0.06, 0.27), (0.0, 0.04, 0.26)]
    cuantos = {1: 2, 2: 3, 3: 3, 4: 4, 5: 5, 6: 5, 7: 6}[min(n, 7)]
    for k in range(cuantos):
        x, y, r = silos[k]
        K.silo(m, x, y, r * (0.95 + 0.015 * n), 0.55 + 0.05 * n + (0.15 if k == 0 else 0), n)
    for k in range(3 + n): m.saco(-1.05 + (k % 6) * 0.2, -0.95 - 0.2 * (k // 6), Z0, 0.1, rot=k * 50)
    m.carro(0.8, -0.85, Z0, -60, "sacos")
    if n >= 2: m.torno(0.1, -0.7, [(0.22, Z0), (0.12, Z0 + 0.13), (0, Z0 + 0.24)], "Paja", 8, True)
    if n >= 3: K.obrero(m, -0.3, -0.55, Z0, 160)
    if n >= 5: K.estandarte(m, 1.22, -0.55, Z0, 1.2)
    if n >= 6: K.guerrero(m, 0.45, -0.5, Z0, 0.5, 0, "lanza")
    if n >= 7: K.adorno(m, -1.05, -0.45, Z0, n)


def almacen(K, m, n):
    """El almacén de obras: la nave del fondo, la madera a cubierto y la piedra en bloques."""
    K.suelo(m, 3, n)
    zc = K.casa(m, 0.1, 0.9, 2.2, 0.62, 0.55 + 0.07 * n, n)
    K.cobertizo(m, -1.2, -0.6, -0.45, 0.42, 0.62, n, eje="y")
    m.troncos(-0.83, -0.08, Z0, min(10, 3 + n), 1.0, 0.085, 0, 4)
    for k in range(3 + 2 * n):
        fila, col = k // 6, k % 6
        m.bloque(0.12 + (col % 3) * 0.4, -0.1 - (col // 3) * 0.36, Z0 + fila * 0.22, 0.36, 0.3, 0.21, m.u(-4, 4), K.bloque)
    m.tablas(-0.75, -1.05, Z0, 2 + n, 0.8, 0.4, 90)
    if n >= 2: m.grua(0.95, 0.2, Z0, 1.15 + 0.04 * n, 0.55, -75, None, n >= 4)
    for k in range(min(4, n)): m.caja_madera(0.2 + 0.3 * k, -1.08, Z0, 0.24, 8 * k)
    if n >= 3: m.cuerda(0.95, -0.8, Z0); K.obrero(m, -0.25, -0.62, Z0, 20)
    if n >= 5: K.estandarte(m, 1.22, 0.5, Z0, 1.35)
    if n >= 6: K.emblema(m, 0.1, 0.57, Z0 + 0.4 + 0.07 * n, 0.09)
    if n >= 7: K.adorno(m, 1.12, -0.95, Z0, n)


def constructor(K, m, n):
    """La cabaña de los constructores: la casa, el banco, las herramientas y un andamio."""
    K.suelo(m, 2, 2)
    K.casa(m, 0.18, 0.28, 1.05, 0.9, 0.55, 2)
    m.caja(-0.42, -0.42, Z0 + 0.28, 0.5, 0.22, 0.05, "Madera")
    for x in (-0.62, -0.22): m.caja(x, -0.42, Z0, 0.05, 0.18, 0.28, "Madera", bis=False)
    m.barra((-0.6, -0.45, Z0 + 0.36), (-0.32, -0.4, Z0 + 0.34), 0.03, "Metal")
    m.tablas(0.5, -0.55, Z0, 3, 0.5, 0.3, 90)
    for x in (-0.75, -0.48):
        m.barra((x, 0.55, Z0), (x, 0.65, Z0 + 0.95), 0.035, "Madera")
    for k in range(5): m.barra((-0.75, 0.56 + 0.02 * k, Z0 + 0.15 + 0.17 * k), (-0.48, 0.56 + 0.02 * k, Z0 + 0.15 + 0.17 * k), 0.022, "Madera")
    K.obrero(m, 0.2, -0.3, Z0, -20)
    m.cuerda(-0.6, 0.0, Z0, 0.1)


def campamento(K, m, n):
    """Donde esperan las tropas. El centro queda libre: ahí forman (hoguera en (0, 1.0), como en Arquitecto)."""
    s = 1.86
    m.suelo(-s, -s, s, s, 0.05, K.tierra, 0.45, 0.004)
    hoguera(m, 0, 1.0, 0.05, 0.13)
    t = 2 + min(n - 1, 3)
    for k in range(t):
        x = -1.4 + 2.8 * k / (t - 1)
        jefe = n >= 3 and k == t // 2
        K.tienda(m, x, 1.5, 0.05, 0.56 if not jefe else 0.66, 0.6, 0.5 if not jefe else 0.66, 0, jefe)
    for x in (-s, s): K.cerca(m, (x, -1.7, 0), (x, 1.82, 0), n, 0.26 + 0.03 * n)
    K.cerca(m, (-s, s, 0), (s, s, 0), n, 0.26 + 0.03 * n)
    for sx in (-1, 1):
        m.caja(sx * 1.68, -0.5, 0.05 + 0.3, 0.06, 0.62, 0.04, "Madera", bis=False)
        for k in range(min(4, 1 + n // 2)): m.lanza(sx * 1.7, -0.75 + 0.15 * k, 0.05, 0.62, rx=4 * sx)
    K.estandarte(m, -1.72, -1.7, 0.05, 1.15 + 0.05 * n)
    if n >= 2: K.estandarte(m, 1.72, -1.7, 0.05, 1.15 + 0.05 * n)
    if n >= 4:      # torreta de vigía al fondo
        for dx in (-1, 1):
            for dy in (-1, 1): m.caja(1.62 + dx * 0.13, 1.1 + dy * 0.13, 0.05, 0.06, 0.06, 1.0, "Madera", bis=False)
        m.caja(1.62, 1.1, 0.85, 0.42, 0.42, 0.05, "Madera")
        for dx in (-1, 1):
            for dy in (-1, 1): m.caja(1.62 + dx * 0.17, 1.1 + dy * 0.17, 0.85, 0.04, 0.04, 0.36, "Madera", bis=False)
        m.tejado4(1.44, 0.92, 1.8, 1.28, 1.2, 0.22, "Paja" if K.estilo != "persa" else "Teja", alero=0.06, hileras=False)
    if n >= 6: K.brasero(m, -1.62, -1.35, 0.05, 0.26); K.brasero(m, 1.62, -1.35, 0.05, 0.26)
    if n >= 7: K.adorno(m, -1.55, 1.15, 0.05, n)


def laboratorio(K, m, n):
    """La academia de guerra (forja de las armas): la nave de la forja, los yunques, los armeros y la chimenea."""
    K.suelo(m, 4, n)
    h = 0.62 + 0.06 * n
    zc = K.casa(m, -0.35, 0.65, 2.4, 1.3, h, n)
    for k in range(min(3, 1 + n // 2)):      # fraguas
        x = -1.2 + 0.85 * k
        m.caja(x, -0.15, Z0, 0.5, 0.42, 0.35, K.piedra); m.caja(x, -0.15, Z0 + 0.35, 0.42, 0.34, 0.03, ("Liso", (0.12, 0.1, 0.1)), bis=False)
        m.llama(x, -0.15, Z0 + 0.36, 0.09)
        m.caja(x, 0.0, Z0 + 0.35, 0.24, 0.12, h + 0.45, K.piedra); m.llama(x, 0.0, Z0 + h + 0.82, 0.05) if n >= 3 else None
        m.yunque(x + 0.1, -0.6, Z0, 20 * k)
    m.barril(1.45, 0.0, Z0); m.cil(1.0, -0.2, Z0, 0.16, 0.18, ("Madera", (0.4, 0.28, 0.16)), 10); m.cil(1.0, -0.2, Z0 + 0.15, 0.14, 0.02, ("Agua", K.agua), 10)
    m.caja(1.2, -1.15, Z0 + 0.32, 0.9, 0.05, 0.05, "Madera", bis=False)
    for k in range(4 + n // 2): m.lanza(0.8 + 0.12 * k, -1.17, Z0, 0.65, rx=-8)
    for k in range(min(5, 1 + n)): escudo_redondo(m, -1.5 + 0.3 * k, -1.45, Z0, 0.12, 0, -14, K.color, K.acento if k % 2 else None)
    K.obrero(m, -0.2, -0.85, Z0, -10)
    if n >= 2: K.guerrero(m, 0.5, -0.75, Z0, 0.5, 20, "lanza")
    if n >= 3: m.cofre(1.5, 1.2, Z0, 0.34, -20, False); m.carro(1.3, 0.6, Z0, -80, "sacos")
    if n >= 4: K.estandarte(m, 1.7, -1.7, Z0, 1.4); K.estandarte(m, -1.7, 1.7, Z0, 1.4)
    if n >= 5: K.pendon(m, -0.35, -0.02, Z0 + h - 0.02, 0.26, 0.36)
    if n >= 6: K.adorno(m, 1.55, -0.55, Z0, n)


def catapulta(K, m, n):
    """La defensa de piedras: la máquina de la civilización sobre su plataforma, con la munición."""
    K.suelo(m, 3, n)
    zp = 0.1 + 0.025 * n
    m.caja(0, 0.05, 0, 2.2, 2.2, zp, K.piedra if n >= 3 else ("Madera", (0.55, 0.4, 0.25)))
    m.caja(0, 0.05, zp, 2.24, 2.24, 0.03, K.est(n)["zocalo"] if n >= 3 else ("Madera", (0.62, 0.46, 0.3)), bis=False)
    K.maquina(m, 0, 0.1, zp + 0.03, 0, 1.3 + 0.06 * n, n)
    for k in range(3 + n):
        a = k * 0.9
        m.esfera(-0.85 + 0.12 * math.cos(a) * (k // 3), 0.75 + 0.12 * math.sin(a) * (k // 3), zp + 0.1 + 0.06 * (k // 4), 0.09, K.roca, 6, 4)
    if n >= 2: K.guerrero(m, 0.85, -0.65, zp, 0.5, -30, None)
    if n >= 3: K.estandarte(m, 1.0, 0.95, zp, 1.25)
    if n >= 4: K.brasero(m, -0.95, -0.85, zp, 0.28)
    if n >= 5: K.guerrero(m, -0.7, 0.2, zp, 0.5, 40, None)
    if n >= 6: K.adorno(m, 0.95, -0.95, zp, n)


# ── puerto ──

def muelle_frente(K, m, s, n, y=None, bolardos=4):
    y = -s + 0.09 if y is None else y
    mt = K.madera if n < 3 else K.piedra
    m.caja(0, y, 0, 2 * s + 0.03, 0.22, 0.13, mt)
    for k in range(bolardos): m.bolardo(-s + 0.25 + (2 * s - 0.5) * k / (bolardos - 1), y + 0.01, 0.13, 0.16, K.piedra if n >= 3 else "Madera")


def lonja(K, m, n):
    """La lonja: el mercado cubierto del muelle, con sus puestos de pescado."""
    K.suelo(m, 3, n)
    agua(m, -1.27, -1.27, 1.27, -0.8, 0.1, color=K.agua)
    m.caja(0, -0.76, 0, 2.6, 0.12, 0.16, K.piedra if n >= 2 else K.madera)
    h = 0.62 + 0.06 * n
    K.cobertizo(m, -1.0, -0.4, 1.0, 0.7, h, n)
    for k in range(3):
        x = -0.62 + 0.62 * k
        m.caja(x, 0.15, Z0, 0.45, 0.3, 0.26, "Madera")
        for j in range(3): m.pez(x - 0.12 + 0.12 * j, 0.15, Z0 + 0.27, 0.16, 90 + 15 * j)
    for k in range(2 + n // 2): m.torno(-0.95 + 0.25 * k, -0.6, [(0.1, Z0), (0.12, Z0 + 0.12), (0.1, Z0 + 0.16)], ("Paja", (0.62, 0.45, 0.25)), 8, True)
    m.barril(0.9, -0.55, Z0); m.barril(1.1, -0.45, Z0, tumbado=40)
    K.casa(m, 0.7, 1.05, 1.0, 0.45, 0.42, n)
    K.obrero(m, 0.2, -0.3, Z0, 160)
    if n >= 2: K.barco(m, 0.3, -1.05, 0.08, 0.95, 90, n, vela=False)
    if n >= 3: K.obrero(m, -0.4, -0.3, Z0, 200); K.farol(m, -1.15, -0.6, Z0, 0.55)
    if n >= 4: K.estandarte(m, 1.2, 0.3, Z0, 1.2)
    if n >= 5: K.pendon(m, 0, -0.45, Z0 + h, 0.26, 0.3); K.adorno(m, -1.15, 1.05, Z0, n)


def pesqueria(K, m, n):
    """La pesquería: la casa del pescador, sus redes, el secadero y su barca."""
    K.suelo(m, 3, n)
    agua(m, -1.27, -1.27, 1.27, -0.75, 0.1, color=K.agua)
    m.caja(0, -0.72, 0, 2.6, 0.12, 0.16, K.piedra if n >= 2 else K.madera)
    zc = K.casa(m, 0.55, 0.75, 1.25, 0.9, 0.55 + 0.06 * n, n)
    if n >= 3: K.casa(m, -0.75, 0.85, 0.85, 0.7, 0.45, n, eje="y")
    else: m.red(-0.75, 0.75, Z0, 0.8, 0.6)
    for k in range(1 + min(2, n // 2)):
        y = 0.05 - 0.28 * k
        for s in (-1, 1):
            m.barra((-0.95 + s * 0.4, y - 0.1, Z0), (-0.95 + s * 0.4, y, Z0 + 0.5), 0.035, "Madera"); m.barra((-0.95 + s * 0.4, y + 0.1, Z0), (-0.95 + s * 0.4, y, Z0 + 0.5), 0.035, "Madera")
        m.barra((-1.38, y, Z0 + 0.48), (-0.52, y, Z0 + 0.48), 0.03, "Madera")
        for j in range(6):
            with m.en(-1.25 + 0.12 * j, y, Z0 + 0.42, 0, ry=90): m.pez(0.02, 0, -0.035, 0.16)
    K.barco(m, -0.35, -1.0, 0.08, 1.0, 90, n, vela=False)
    if n >= 4: K.barco(m, 0.82, -1.02, 0.08, 0.75, 90, n, vela=False)
    m.barril(0.15, -0.35, Z0); m.barril(0.95, -0.2, Z0, tumbado=20); m.cuerda(-0.2, -0.5, Z0, 0.13)
    for k in range(1 + n // 2):
        m.torno(0.5 + 0.28 * k, -0.45, [(0.11, Z0), (0.14, Z0 + 0.1), (0.1, Z0 + 0.2), (0.04, Z0 + 0.22)], ("Paja", (0.62, 0.45, 0.25)), 8, True)
    if n >= 2: m.red(1.05, 0.05, Z0, 0.5, 0.5); K.obrero(m, 0.0, -0.15, Z0, 160)
    if n >= 3: m.caja_madera(0.2, 0.05, Z0, 0.24); K.farol(m, 1.2, -0.55, Z0, 0.5)
    if n >= 5: K.estandarte(m, -0.15, 0.2, Z0, 1.1); K.adorno(m, 1.15, 0.05, Z0, n)


def maderero(K, m, n):
    """El muelle maderero: la nave de la sierra, los troncos en el agua y en tierra, y la grúa."""
    K.suelo(m, 3, n, K.tierra)
    agua(m, -1.27, -1.27, 1.27, -0.7, 0.1, color=K.agua)
    m.caja(0, -0.66, 0, 2.6, 0.14, 0.16, K.madera if n < 3 else K.piedra)
    for k in range(5): m.cil(-1.1 + 0.55 * k, -0.75, 0, 0.06, 0.26, "Madera", 7)
    for k in range(2 + min(n, 3)): m.tronco((-1.1 + 0.02 * k, -0.9 - 0.14 * (k % 3), 0.12), (-0.25 + 0.1 * (k % 2), -0.92 - 0.14 * (k % 3), 0.12), 0.07)
    h = 0.7 + 0.07 * n
    K.cobertizo(m, 0.0, 0.2, 1.15, 1.15, h, n)
    m.caja(0.575, 0.6, Z0 + 0.26, 0.95, 0.3, 0.06, "Madera"); m.tronco((0.1, 0.6, Z0 + 0.41), (0.95, 0.6, Z0 + 0.41), 0.09)
    with m.en(0.6, 0.6, Z0 + 0.44, 0, rx=90): m.cil(0, 0, -0.01, 0.2, 0.02, "Metal", 14, suave=False)
    for x in (0.2, 0.95): m.caja(x, 0.6, Z0, 0.07, 0.26, 0.26, "Madera", bis=False)
    m.troncos(-0.75, 0.85, Z0, min(10, 3 + n), 0.95, 0.085, 90, 4)
    m.tablas(-0.95, 0.05, Z0, 2 + n, 0.75, 0.36, 90)
    if n >= 2: m.tablas(0.1, -0.3, Z0, 1 + n, 0.7, 0.32, 90)
    m.grua(0.9, -0.12, Z0, 1.15 + 0.06 * n, 0.55, 12, "troncos" if n >= 2 else None, n >= 3)
    m.cuerda(-0.45, -0.42, Z0, 0.13)
    if n >= 2: K.obrero(m, -0.35, -0.2, Z0, 30)
    if n >= 3: K.barco(m, 0.45, -1.0, 0.08, 0.95, 90, n, vela=False); [m.tronco((0.15, -1.0 + 0.1 * j, 0.32), (0.75, -1.0 + 0.1 * j, 0.32), 0.05, 6) for j in (-1, 0, 1)]
    if n >= 4: K.estandarte(m, -1.2, -0.45, Z0, 1.1)
    if n >= 5: K.farol(m, 1.2, -0.5, Z0, 0.55); K.adorno(m, -1.15, 0.55, Z0, n)


def canteraCostera(K, m, n):
    """La cantera de la costa: el acantilado, los bloques y la barcaza que se los lleva."""
    K.suelo(m, 3, n, K.tierra)
    agua(m, -1.36, -1.36, 1.36, -0.72, 0.09, color=K.agua)
    roca, b = K.roca, K.bloque
    m.caja(0.1, -0.68, 0, 2.5, 0.16, 0.16, K.piedra if n >= 2 else roca)
    m.roca(0.75, 0.95, 0, 0.66, 0.46, 1.5 + 0.08 * n, roca, irr=0.22); m.roca(-0.5, 1.08, 0, 0.6, 0.32, 1.05, roca, irr=0.22); m.roca(1.15, 0.1, 0, 0.28, 0.5, 0.75, roca, irr=0.25); m.roca(-1.12, 0.75, 0, 0.28, 0.4, 0.6, roca, irr=0.25)
    m.caja(0.25, 0.6, 0, 1.6, 0.8, 0.42, b); m.caja(0.5, 0.75, 0.42, 1.1, 0.55, 0.36 + 0.03 * n, b); m.caja(0.75, 0.86, 0.78 + 0.03 * n, 0.65, 0.36, 0.3, b)
    pos = [(-0.1, -0.3, 6), (0.35, -0.22, -10), (0.75, -0.4, 14), (-0.5, -0.35, -5), (0.15, -0.02, 20), (0.62, -0.02, 2)]
    for k in range(2 + n):
        x, y, r = pos[k]; m.bloque(x, y, Z0, 0.36, 0.28, 0.23, r, b)
    m.grua(-0.95, -0.25, Z0, 1.2 + 0.07 * n, 0.5, 35, None, n >= 2)
    K.barco(m, 0.2, -1.04, 0.07, 1.3, 90, n, vela=False)
    for k in range(min(3, n)): m.bloque(-0.1 + 0.32 * k, -1.04, 0.2, 0.28, 0.26, 0.2, 4 * k, b)
    if n >= 2: m.cuerda(-0.75, -0.5, Z0, 0.12); K.obrero(m, -0.45, -0.1, Z0, 40)
    if n >= 3: K.estandarte(m, 1.2, -0.5, Z0, 1.1)
    if n >= 4: K.adorno(m, -0.4, 0.3, 0.0, n); m.carro(1.05, -0.1, Z0, -100, None)


def almacenPuerto(K, m, n):
    """Los almacenes del puerto: las naves sobre el muelle, la mercancía y la grúa."""
    K.suelo(m, 3, n)
    agua(m, -1.27, -1.27, 1.27, -0.85, 0.1, color=K.agua)
    muelle_frente(K, m, 1.3, n, -0.78)
    K.casa(m, -0.55, 0.62, 1.2, 1.1, 0.62 + 0.07 * n, n, eje="y")
    if n >= 2: K.casa(m, 0.72, 0.75, 0.95, 0.9, 0.55 + 0.06 * n, n, eje="y")
    for k in range(min(6, 2 + n)): m.caja_madera(-0.9 + 0.3 * (k % 3), -0.4 - 0.28 * (k // 3), Z0, 0.24, 9 * k)
    for k in range(1 + n): m.barril(0.35 + 0.22 * (k % 3), -0.3 - 0.24 * (k // 3), Z0)
    m.grua(1.0, -0.35, Z0, 1.1 + 0.06 * n, 0.45, -20, "caja", n >= 3)
    if n >= 2: K.obrero(m, 0.0, -0.45, Z0, 180)
    if n >= 3: K.estandarte(m, -1.2, -0.55, Z0, 1.2); m.saco(0.1, -0.1, Z0, 0.1); m.saco(-0.05, -0.15, Z0, 0.1, rot=40)
    if n >= 4: K.barco(m, 0.1, -1.08, 0.08, 1.05, 90, n, vela=False)
    if n >= 5: K.adorno(m, 1.15, 0.0, Z0, n)


def darsena(K, m, n):
    """La dársena: los muelles. Los huecos de agua respetan Arquitecto.AtraquesDarsena."""
    s = 1.93
    agua(m, -s, -s, s, s, 0.045, 0.5, K.agua)
    mt = K.madera if n == 1 else K.piedra
    zc = 0.15 + 0.012 * n
    def muelle(x0, y0, x1, y1):
        if n == 1:
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, zc - 0.05, x1 - x0, y1 - y0, 0.05, ("Madera", (0.62, 0.46, 0.3)), bis=False)
            nx, ny = max(2, round((x1 - x0) / 0.5) + 1), max(2, round((y1 - y0) / 0.5) + 1)
            for i in range(nx):
                for j in range(ny): m.cil(x0 + 0.06 + (x1 - x0 - 0.12) * i / (nx - 1), y0 + 0.06 + (y1 - y0 - 0.12) * j / (ny - 1), 0, 0.045, zc + 0.05, "Madera", 6)
        else:
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, zc - 0.03, mt, bis=True)
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, zc - 0.03, x1 - x0 + 0.03, y1 - y0 + 0.03, 0.03, K.est(n)["zocalo"], techo=K.pavimento, bis=False)
    muelle(-s, 1.42, s, s)
    muelle(-s, -1.35, -1.42, 1.42); muelle(1.42, -1.35, s, 1.42)
    muelle(-0.79, -0.95, -0.57, 1.42); muelle(0.57, -0.95, 0.79, 1.42)
    bol = "Madera" if n == 1 else K.piedra
    for sx in (-1, 1):
        for y in (-1.15, -0.3, 0.55): m.bolardo(sx * 1.52, y, zc, 0.14, bol)
        for y in (-0.8, 0.2, 1.1): m.bolardo(sx * 0.68, y, zc, 0.12, bol)
    for k in range(1 + n): m.caja_madera(-1.5 + 0.28 * (k % 3), 1.68 - 0.1 * (k // 3), zc, 0.24, 11 * k)
    m.barril(-0.9, 1.7, zc); m.cuerda(-0.5, 1.66, zc, 0.13)
    m.ancla(1.7, -0.9, zc, 0.42, 30, -15)
    K.estandarte(m, 1.72, 1.72, zc, 1.3 + 0.05 * n)
    if n >= 2: K.farol(m, -1.72, -1.15, zc, 0.6); K.farol(m, 1.72, -1.15, zc, 0.6); m.barril(1.72, 0.2, zc)
    if n >= 3:
        K.casa(m, 1.05, 1.7, 0.62, 0.4, 0.45, n)
        m.grua(-1.5, 0.55, zc, 1.1, 0.2, -90, "caja", False)
    if n >= 4: K.guerrero(m, -1.68, 0.0, zc, 0.5, -60, "lanza"); K.adorno(m, 1.67, -1.32, zc, n)
    if n >= 5: K.brasero(m, -0.68, -0.85, zc, 0.26, 0.09); K.brasero(m, 0.68, -0.85, zc, 0.26, 0.09); K.estandarte(m, -1.72, 1.72, zc, 1.5)


def tallerNaval(K, m, n):
    """El taller naval: el casco en obra, la vela en su bastidor, los remos y la máquina de cubierta."""
    K.suelo(m, 4, n)
    agua(m, -1.86, -1.86, 1.86, -1.2, 0.1, color=K.agua)
    muelle_frente(K, m, 1.88, n, -1.14, 5)
    K.casa(m, -0.7, 0.95, 1.9, 1.0, 0.7 + 0.07 * n, n)
    m.prisma_x([(-1.0, 0.02), (0.6, 0.02), (0.6, 0.14), (-1.0, 0.05)], 0.9, K.piedra)
    K.barco(m, 0.95, -0.2, 0.2, 1.6, 0, n, forro=min(1.0, 0.36 + 0.22 * n), vela=False, cuadernas=n < 3)
    for k in (-1, 1):
        for sx in (-1, 1): m.barra((0.95 + sx * 0.45, -0.2 + 0.5 * k, 0.1), (0.95 + sx * 0.24, -0.2 + 0.5 * k, 0.36), 0.05, "Madera")
    # bastidor con la vela
    for x in (-1.5, -0.3): m.caja(x, -0.15, Z0, 0.07, 0.07, 1.25, "Madera")
    m.barra((-1.55, -0.15, Z0 + 1.2), (-0.25, -0.15, Z0 + 1.2), 0.05, "Madera")
    m.prisma([(-1.42, Z0 + 0.4), (-0.38, Z0 + 0.4), (-0.4, Z0 + 1.15), (-1.4, Z0 + 1.15)], -0.16, -0.14, ("Tela", K.vela))
    K.emblema(m, -0.9, -0.17, Z0 + 0.78, 0.13)
    for k in range(3 + n): m.remo((-1.6 + 0.12 * k, -0.7, Z0 + 0.02), (-1.2 + 0.12 * k, -0.95, Z0 + 0.02))
    m.troncos(1.3, 1.1, Z0, 2 + n, 0.8, 0.08, 90, 3); m.tablas(-1.4, -0.75 + 0.3, Z0, 2 + n, 0.6, 0.3, 0)
    K.obrero(m, 0.3, 0.3, Z0, 200)
    if n >= 2: K.obrero(m, 0.5, -0.8, Z0, 160); m.cuerda(0.0, -0.75, Z0, 0.13)
    if n >= 3: K.estandarte(m, 1.7, 0.6, Z0, 1.4); K.maquina(m, -1.25, 0.15 + 0.35, Z0, 180, 0.6, n)
    if n >= 4: K.estandarte(m, -1.7, 0.4, Z0, 1.4); K.adorno(m, 1.55, 1.6, Z0, n)


def constructorPuerto(K, m, n):
    """La cabaña del carpintero de ribera, con una barca en caballetes."""
    K.suelo(m, 2, 2)
    K.casa(m, 0.25, 0.35, 0.95, 0.75, 0.52, 2)
    for x in (-0.5, 0.15):
        for s in (-1, 1): m.barra((x, -0.4 + s * 0.12, Z0), (x, -0.4, Z0 + 0.22), 0.03, "Madera")
    K.barco(m, -0.18, -0.4, Z0 + 0.12, 0.85, 90, 2, forro=0.71, vela=False, cuadernas=True)
    m.tablas(0.55, -0.6, Z0, 3, 0.4, 0.25, 90)
    K.obrero(m, -0.6, -0.05, Z0, -40)
    m.cuerda(-0.65, 0.5, Z0, 0.1)


def balista(K, m, n):
    """La batería de balistas del puerto: la balista grande, giratoria, sobre su plataforma."""
    K.suelo(m, 3, n)
    zp = 0.18 + 0.03 * n
    m.cil(0, 0.05, 0, 1.15, zp, K.piedra, 18)
    m.cil(0, 0.05, zp, 1.18, 0.03, K.est(n)["zocalo"], 18)
    with m.en(0, 0.05, zp + 0.03, 0, esc=1.05 + 0.06 * n):
        m.cil(0, 0, 0, 0.3, 0.08, "Madera", 10)
        m.caja(0, 0, 0.08, 0.32, 0.9, 0.1, "Madera")
        for s in (-1, 1):
            m.caja(s * 0.2, -0.3, 0.08, 0.1, 0.12, 0.32, "Madera")
            m.barra((s * 0.2, -0.33, 0.33), (s * 0.62, -0.08, 0.36), 0.06, "Madera", 0.04)
            m.barra((s * 0.62, -0.08, 0.36), (0, 0.32, 0.22), 0.012, ("Paja", CUERDA))
            m.cil(s * 0.2, -0.3, 0.14, 0.06, 0.2, ("Paja", CUERDA), 8)
        m.barra((0, 0.32, 0.22), (0, -0.62, 0.23), 0.04, "Madera"); m.cono_x(0, -0.62, 0.23, 0.04, 0.12) if False else m.cono(0, -0.66, 0.23, 0.035, 0.08, "Metal", 4)
        m.rueda(0.22, 0.34, 0.18, 0.1, 0.04, radios=4)
        m.caja(0, 0.0, 0.18, 0.12, 0.12, 0.12, ("Metal", K.acento) if n >= 3 else "Metal")
    for k in range(2 + n): m.barra((0.7 + 0.03 * k, -0.7 + 0.06 * k, Z0 + 0.03), (0.7 + 0.03 * k, -0.15 + 0.06 * k, Z0 + 0.03), 0.03, "Madera")
    if n >= 2: K.guerrero(m, -0.85, -0.6, Z0, 0.5, 20, "lanza")
    if n >= 3: K.estandarte(m, -1.1, 0.95, Z0, 1.3); K.brasero(m, 1.0, 0.85, Z0, 0.26)
    if n >= 4: K.adorno(m, 1.05, -1.0, Z0, n)


def astillero(K, m, n):
    """El astillero: la grada con la nave cada vez más acabada y los varaderos cubiertos al fondo."""
    K.suelo(m, 5, n)
    s = 2.36
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -1.6, 0.1, 0.7, K.agua)
    m.caja(0, -1.54, 0, 2 * s - 0.1, 0.14, 0.16, K.piedra if n >= 2 else K.madera)
    m.prisma_x([(-2.2, 0.02), (0.95, 0.02), (0.95, 0.2), (-2.2, 0.06)], 1.25, K.piedra if n >= 2 else K.madera)
    for k in range(9): m.barra((-0.6, -1.6 + 0.28 * k, 0.11 + 0.012 * k), (0.6, -1.6 + 0.28 * k, 0.11 + 0.012 * k), 0.09, "Madera", seg=6)
    forro = {1: 0.0, 2: 0.36, 3: 0.71, 4: 1.0, 5: 1.0}[n]
    K.barco(m, 0, -0.25, 0.26, 2.3, 0, n, forro=forro, vela=n >= 5, cuadernas=n < 4)
    for k in (-1, 0, 1):
        for sx in (-1, 1): m.barra((sx * 0.62, -0.25 + 0.7 * k, 0.12), (sx * 0.33, -0.25 + 0.7 * k, 0.5), 0.06, "Madera")
    for k, x in enumerate((-1.62, 1.62)):
        K.cobertizo(m, x - 0.62, 0.95, x + 0.62, 2.1, 0.95 + 0.08 * n, n, eje="y")
        if n >= 2: K.barco(m, x, 1.5, 0.12, 1.4, 0, n, vela=False)
    K.casa(m, 0, 1.75, 1.2, 0.8, 0.6 + 0.05 * n, n)
    m.troncos(-1.75, -0.55, Z0, 4 + n, 1.0, 0.09, 0, 4); m.tablas(-1.3, -1.25, Z0, 2 + n, 0.8, 0.4, 90)
    m.grua(1.55, 0.1, Z0, 1.6 + 0.08 * n, 0.65, -50, "troncos" if n >= 2 else None, n >= 2)
    m.tablas(1.75, -0.7, Z0, 1 + n, 0.7, 0.34); m.barril(1.2, -1.25, Z0); m.cuerda(1.55, -1.3, Z0, 0.16)
    with m.en(0.98, -0.95, Z0):
        m.llama(0, 0, 0.02, 0.1); m.torno(0, 0, [(0.1, 0.12), (0.17, 0.2), (0.17, 0.34), (0.13, 0.34)], ("Metal", (0.2, 0.2, 0.22)), 9, True); m.cil(0, 0, 0.3, 0.13, 0.02, ("Liso", (0.06, 0.05, 0.05)), 9)
    K.obrero(m, -0.85, -0.9, Z0, 30); K.obrero(m, 0.75, 0.2, Z0, -100)
    if n >= 2: K.barco(m, 1.4, -1.95, 0.06, 1.1, 90, n, vela=False)
    if n >= 3: K.estandarte(m, -2.15, -1.35, Z0, 1.5); m.ancla(2.1, -1.25, Z0, 0.6, -20, -15)
    if n >= 4: K.estandarte(m, 2.15, -0.1, Z0, 1.5); K.barco(m, -1.4, -1.95, 0.06, 1.2, 90, n, vela=False)
    if n >= 5: K.brasero(m, -0.85, -1.35, Z0, 0.36, 0.13); K.brasero(m, 0.85, -1.35, Z0, 0.36, 0.13); K.adorno(m, -2.05, 0.3, Z0, n)


def torrePuerto(K, m, n):
    """La torre del puerto: la torre de la civilización sobre las rocas de la orilla, con su almenara."""
    K.suelo(m, 3, n, K.tierra)
    for x, y, r, h in ((-1.0, -0.95, 0.3, 0.3), (1.0, -1.0, 0.26, 0.24), (-1.05, 0.9, 0.22, 0.2), (1.05, 0.95, 0.24, 0.26)):
        m.roca(x, y, 0, r, r * 0.9, h, ("Roca", ROCA_NEGRA), irr=0.25)
    zt = K.torre(m, 0, 0, 1.25 + 0.03 * n, 1.55 + 0.17 * n, n)
    K.brasero(m, 0.0, 0.1, zt, 0.32, 0.13)
    K.guerrero(m, -0.3, -0.32, zt, 0.6, 20, "arco")
    if n >= 2: K.guerrero(m, 0.32, -0.3, zt, 0.6, -20, "arco")
    if n >= 4: K.guerrero(m, -0.32, 0.3, zt, 0.6, -70, "arco")
    m.barril(1.05, -0.5, Z0); m.cuerda(-1.0, -0.4, Z0, 0.12)
    if n >= 2: K.estandarte(m, -1.15, 1.1 - 0.4, Z0, 1.3)
