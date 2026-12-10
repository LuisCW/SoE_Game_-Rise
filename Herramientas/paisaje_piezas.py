# -*- coding: utf-8 -*-
"""
Las piezas del paisaje que rodea cada base (ciudad y puerto), una colección por civilización: árboles de sus especies,
matas y flores, rocas, montañas lejanas y los monumentos de su tierra. Las exporta blender_paisaje.py a
Resources/Modelos/Edificios/paisaje_<estilo>.fbx (mismo material y texturas que los edificios) y VistaCiudad.cs las
reparte alrededor de la parcela según las reglas de cada civilización.

Ejes y unidades como en los edificios: X a la derecha, −Y el frente, Z arriba, 1 unidad = 1 casilla. Cada pieza va
centrada en el origen con la base en z = 0; los árboles miden de 2 a 3,5 casillas (como los del juego), las montañas
decenas. El nombre de cada pieza dice qué es (Arbol_roble_2, Roca_1, Monte_2…): el juego elige por el prefijo.

Lo que sale de las ilustraciones del autor (Imagenes/Paisajes): Avalorn = robles, pinos, ríos con puente de piedra,
muros de piedra seca y los acantilados blancos de Blackcliff; Nordmark = abetos y abedules otoñales, colinas, ovejas
y vacas, cercas, montes nevados; Zahar (Shadraz) = jardines en terrazas con canales y cascadas, cipreses, rosales,
plátanos, montañas nevadas; Nekhar (Saphiris) = el Hapet con palmerales, papiros y falucas, desierto y pirámides;
Imperio (Varenna, Nerea) = cipreses, olivos, pinos piñoneros, viñas, acueducto, colinas y el cabo rocoso.
(Propuesta, no canon: qué especies y monumentos lleva cada tierra y cómo son.)
"""
import math
from mathutils import Vector
from blender_imperial import *
from civ_comun import palmera, papiro, oveja, vaca, menhir, oscuro, claro

TRONCO = ("Corteza", (0.50, 0.40, 0.31))
TRONCO_OSC = ("Corteza", (0.36, 0.29, 0.23))
NIEVE = ("Liso", (0.93, 0.95, 0.98))


def H(t): return ("Hoja", tuple(min(1.0, c) for c in t))


def corteza(mat):
    """Los troncos, con la corteza de foto aunque se pidan de «Madera» (la madera es de tablas)."""
    return ("Corteza", mat[1]) if isinstance(mat, tuple) and mat[0] == "Madera" else mat


# ───────────────────────── formas básicas ─────────────────────────

def bulto(m, x, y, z, rx, ry, rz, mat, seg=8, anillos=5, irr=0.16, sombra=0.72, luz=1.12, plano_abajo=False, suave=True):
    """Bulto irregular cerrado (copa, mata, duna). Las caras de abajo, más oscuras, y las de arriba más claras: se lee el
    volumen de lejos aunque la luz venga de lado. mat: («Material», tinte)."""
    m.nueva()
    nombre, tinte = mat
    filas = []
    for k in range(1, anillos):
        th = -math.pi / 2 + math.pi * k / anillos
        if plano_abajo and th < -0.35: th = -0.35
        fila = []
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / seg
            f = 1 + m.u(-irr, irr)
            fila.append((x + rx * math.cos(th) * math.cos(a) * f, y + ry * math.cos(th) * math.sin(a) * f,
                         z + rz * math.sin(th) * (1 + m.u(-irr, irr) * 0.5)))
        filas.append(fila)
    fondo = (x, y, z - rz * (0.35 if plano_abajo else 1.0))
    cima = (x + m.u(-0.08, 0.08) * rx, y + m.u(-0.08, 0.08) * ry, z + rz * (1 + m.u(0, irr * 0.6)))
    def tono(t): return (nombre, tuple(min(1.0, c * (sombra + (luz - sombra) * t)) for c in tinte))
    n = len(filas)
    for i in range(seg):
        j = (i + 1) % seg
        m.cara([filas[0][j], filas[0][i], fondo], tono(0.0), suave)
        m.cara([filas[-1][i], filas[-1][j], cima], tono(1.0), suave)
    for k in range(n - 1):
        t = (k + 1) / n
        for i in range(seg):
            j = (i + 1) % seg
            m.cara([filas[k][i], filas[k][j], filas[k + 1][j]], tono(t), suave)
            m.cara([filas[k][i], filas[k + 1][j], filas[k + 1][i]], tono(t), suave)


def tronco(m, x, y, z, h, r, mat=TRONCO, curva=0.0, rot=0.0, seg=9, tramos=4):
    """Tronco que se estrecha, algo torcido; devuelve la punta."""
    mat = corteza(mat)
    pts = []
    for k in range(tramos + 1):
        t = k / tramos
        dx = curva * t * t * math.cos(math.radians(rot)) + (m.u(-0.04, 0.04) if 0 < k < tramos else 0)
        dy = curva * t * t * math.sin(math.radians(rot)) + (m.u(-0.04, 0.04) if 0 < k < tramos else 0)
        pts.append((x + dx, y + dy, z + h * t))
    for k in range(tramos):
        m.barra(pts[k], pts[k + 1], r * (1 - 0.45 * k / tramos) * 2, mat, r * (1 - 0.45 * (k + 1) / tramos) * 2, seg=seg)
    # raíces
    for a in range(0, 360, 120):
        an = math.radians(a + m.u(0, 60))
        m.barra((x, y, z + r * 0.9), (x + math.cos(an) * r * 2.2, y + math.sin(an) * r * 2.2, z - r * 0.15), r * 1.1, mat, r * 0.4, seg=6)
    return pts[-1]


def rama(m, a, largo, an, alza, g, mat=TRONCO):
    b = (a[0] + math.cos(an) * largo, a[1] + math.sin(an) * largo, a[2] + alza)
    m.barra(a, b, g, corteza(mat), g * 0.45, seg=7)
    return b


# ───────────────────────── árboles ─────────────────────────

def frondoso(m, h=2.6, r=1.0, tinte=(0.24, 0.40, 0.17), mat_tronco=TRONCO, nubes=6, ancho=1.0, alto_copa=0.75):
    """Árbol de hoja ancha (roble, haya, plátano): tronco con ramas y una copa de varios bultos."""
    punta = tronco(m, 0, 0, 0, h * 0.55, 0.11 * r + 0.04, mat_tronco, curva=m.u(0, 0.15), rot=m.u(0, 360))
    zc = h * 0.55 + r * 0.55 * alto_copa
    for k in range(3):
        an = 2 * math.pi * k / 3 + m.u(0, 1)
        rama(m, (punta[0], punta[1], punta[2] - 0.15), r * 0.55 * ancho, an, r * 0.35, 0.07 * r + 0.02, mat_tronco)
    m.copa(punta[0], punta[1], zc, r * 0.78 * ancho, r * 0.78 * ancho, r * 0.62 * alto_copa, tinte)
    for k in range(nubes):
        an = 2 * math.pi * k / nubes + m.u(-0.3, 0.3)
        d = r * m.u(0.45, 0.7) * ancho
        rr = r * m.u(0.42, 0.58)
        t2 = tuple(c * m.u(0.9, 1.1) for c in tinte)
        m.copa(punta[0] + math.cos(an) * d, punta[1] + math.sin(an) * d, zc + m.u(-0.35, 0.25) * r * alto_copa,
               rr * ancho ** 0.5, rr * ancho ** 0.5, rr * 0.8 * alto_copa, t2, tam=r * 0.5, densidad=0.8)


def conifera(m, h=3.0, r=0.8, tinte=(0.13, 0.27, 0.17), capas=5, nieve=False, caida=0.3):
    """Abeto: pisos de ramas que cuelgan, cada uno algo torcido, y la guía arriba."""
    m.cil(0, 0, 0, 0.09, h * 0.25, TRONCO_OSC, 6)
    z = h * 0.14
    for k in range(capas):
        t = k / max(1, capas - 1)
        rr = r * (1 - 0.78 * t) * m.u(0.9, 1.08)
        lh = h * (0.34 - 0.12 * t)
        tt = tuple(c * (0.82 + 0.3 * t) for c in tinte)
        g = m.u(0, 40)
        # falda que cuelga: anillo de abajo, algo por debajo del arranque
        m.torno(m.u(-0.03, 0.03), m.u(-0.03, 0.03), [(rr * 0.5, z + lh * 0.18), (rr * 0.88, z - lh * caida * 0.3), (rr * 0.72, z + lh * 0.08),
                                                       (rr * 0.26, z + lh * 0.7), (0.0, z + lh)], H(tuple(c * 0.55 for c in tt)), 10, True, giro=g)
        # las ramas: tarjetas de agujas alrededor del piso, colgando hacia fuera y abajo
        nr = max(6, int(2 * math.pi * rr / (rr * 0.42 + 0.12)))
        for i in range(nr):
            for fila, (fr, fz, tam_k) in enumerate(((0.92, -0.05, 0.95), (0.6, 0.38, 0.75))):
                a = 2 * math.pi * (i + 0.5 * fila) / nr + m.u(-0.2, 0.2)
                d = Vector((math.cos(a), math.sin(a), 0))
                c = (d.x * rr * fr, d.y * rr * fr, z + lh * fz + m.u(-0.04, 0.04))
                mira = (d * 0.55 + Vector((0, 0, 0.8))).normalized()
                fuera = (d + Vector((0, 0, 0.45))).normalized()
                m.tarjeta(c, tuple(mira), (rr * 0.85 + 0.15) * tam_k * m.u(0.85, 1.1), ("Agujas", tuple(min(1.0, x_ * m.u(0.9, 1.08)) for x_ in tt)),
                          giro=math.atan2(d.y, d.x) + math.pi / 2 + m.u(-0.3, 0.3), normal=tuple(fuera))
        if nieve:
            m.torno(0, 0, [(rr * 0.78, z + lh * 0.14), (rr * 0.42, z + lh * 0.5), (0.0, z + lh * 0.78)], NIEVE, 9, False, giro=g, abajo=False)
        z += lh * 0.62
    m.cono(0, 0, z + h * 0.02, 0.05, h * 0.12, H(tuple(c * 1.15 for c in tinte)), 6)
    for i in range(3):
        a = 2 * math.pi * i / 3
        m.tarjeta((math.cos(a) * 0.05, math.sin(a) * 0.05, z + h * 0.06), (math.cos(a), math.sin(a), 0.4), h * 0.13, ("Agujas", tinte), giro=0.0)


def abedul(m, h=2.8, r=0.6, tinte=(0.78, 0.58, 0.16)):
    """Abedul: tronco blanco con manchas negras y copa estrecha y alta (otoñal en Nordmark)."""
    blanco = ("Liso", (0.86, 0.84, 0.80))
    inclina = m.u(0, 0.18); an = m.u(0, 360)
    punta = tronco(m, 0, 0, 0, h * 0.75, 0.06, blanco, curva=inclina, rot=an, seg=6, tramos=3)
    for k in range(6):
        zz = h * (0.1 + 0.1 * k)
        a = m.u(0, 2 * math.pi)
        dx = inclina * (zz / (h * 0.75)) ** 2 * math.cos(math.radians(an))
        dy = inclina * (zz / (h * 0.75)) ** 2 * math.sin(math.radians(an))
        m.caja(dx + math.cos(a) * 0.055, dy + math.sin(a) * 0.055, zz, 0.05, 0.03, 0.035, ("Liso", (0.1, 0.1, 0.1)), rot=math.degrees(a) + 90, bis=False)
    for k in range(4):
        rama(m, (punta[0] * 0.8, punta[1] * 0.8, h * (0.45 + 0.08 * k)), r * 0.45, m.u(0, 6.28), r * 0.3, 0.04, blanco)
    zc = h * 0.68
    m.copa(punta[0], punta[1], zc, r * 0.62, r * 0.62, h * 0.3, tinte, tam=r * 0.6, cuelga=0.3)
    for k in range(4):
        a = m.u(0, 6.28)
        m.copa(punta[0] + math.cos(a) * r * 0.4, punta[1] + math.sin(a) * r * 0.4, zc + m.u(-0.4, 0.3), r * 0.38, r * 0.38, r * 0.45,
               tuple(c * m.u(0.85, 1.12) for c in tinte), tam=r * 0.5, densidad=0.8, cuelga=0.3)


def cipres(m, h=3.2, r=0.32, tinte=(0.15, 0.29, 0.14)):
    """Ciprés: huso alto y apretado, con la punta algo vencida."""
    m.cil(0, 0, 0, 0.06, 0.25, TRONCO_OSC, 5)
    perfil = [(r * 0.55, 0.12), (r * 0.95, h * 0.18), (r, h * 0.36), (r * 0.82, h * 0.6), (r * 0.5, h * 0.82), (r * 0.18, h * 0.95), (0.0, h)]
    m.torno(0, 0, [(a * m.u(0.92, 1.08) * 0.8, b) for a, b in perfil], [H(tuple(c * 0.5 * (0.85 + 0.35 * k / 6) for c in tinte)) for k in range(6)], 10, True, giro=m.u(0, 40))
    # el ramaje: tarjetas apretadas por todo el huso, más pequeñas arriba
    for k in range(5):
        z0, z1 = h * (0.1 + 0.17 * k), h * (0.1 + 0.17 * (k + 1))
        rz = (z1 - z0) * 0.75; rr = max(a for a, b in perfil if z0 - 0.3 <= b <= z1 + 0.3) * (1 - 0.1 * k)
        m.copa(0, 0, (z0 + z1) / 2, rr, rr, rz, tuple(c * (0.9 + 0.08 * k) for c in tinte), tam=max(0.2, rr * 1.1), densidad=1.4, mat="Agujas", interior=False)


def olivo(m, h=2.0, r=0.95, tinte=(0.45, 0.52, 0.34)):
    """Olivo: tronco retorcido y partido en dos, copa ancha, baja y plateada."""
    a = (0, 0, 0)
    b = (m.u(-0.15, 0.15), m.u(-0.15, 0.15), h * 0.3)
    m.barra(a, b, 0.32, TRONCO_OSC, 0.24, seg=9)
    for k in range(2):
        an = math.pi * k + m.u(-0.5, 0.5)
        c = rama(m, b, r * 0.45, an, h * 0.3, 0.17, TRONCO_OSC)
        m.copa(c[0], c[1], c[2] + r * 0.2, r * 0.7, r * 0.6, r * 0.38, tinte, tam=r * 0.42, densidad=1.2, plano_abajo=True)
    m.copa(b[0], b[1], h * 0.7, r * 0.6, r * 0.6, r * 0.35, claro(tinte, 1.08), tam=r * 0.42, densidad=1.2, plano_abajo=True)


def pinonero(m, h=3.4, r=1.3, tinte=(0.20, 0.34, 0.16)):
    """Pino piñonero: tronco alto y desnudo, algo inclinado, y una copa plana en forma de sombrilla."""
    punta = tronco(m, 0, 0, 0, h * 0.78, 0.1, ("Madera", (0.45, 0.30, 0.2)), curva=m.u(0.2, 0.45), rot=m.u(0, 360))
    for k in range(3):
        rama(m, (punta[0], punta[1], punta[2] - 0.2), r * 0.5, 2 * math.pi * k / 3 + m.u(0, 1), 0.25, 0.08, ("Madera", (0.45, 0.30, 0.2)))
    m.copa(punta[0], punta[1], punta[2] + 0.2, r, r * 0.92, 0.38, tinte, tam=0.5, mat="Agujas", plano_abajo=True)
    for k in range(4):
        an = math.pi / 2 * k + m.u(0, 1)
        m.copa(punta[0] + math.cos(an) * r * 0.55, punta[1] + math.sin(an) * r * 0.55, punta[2] + 0.15, r * 0.5, r * 0.5, 0.26,
               tuple(c * m.u(0.9, 1.1) for c in tinte), tam=0.42, mat="Agujas", densidad=0.8, plano_abajo=True)


def palmera_grande(m, h=3.0, hojas=9):
    with m.en(0, 0, 0, esc=h / 1.0):
        palmera(m, 0, 0, 0, 1.0, hojas, m.u(0.06, 0.22), hoja=1.25)
    # racimos de dátiles
    for k in range(3):
        a = k * 2.1
        m.esfera(math.cos(a) * 0.1 + 0.15 * h / 3, math.sin(a) * 0.1, h * 0.95, 0.07, ("Liso", (0.72, 0.45, 0.15)), 6, 4)


def acacia(m, h=2.3, r=1.2, tinte=(0.36, 0.45, 0.20)):
    """Acacia del desierto: tronco que se abre en horquilla y copa plana."""
    b = (0, 0, h * 0.35)
    m.barra((0, 0, 0), b, 0.16, TRONCO, 0.12, seg=8)
    for k in range(3):
        c = rama(m, b, r * 0.55, 2 * math.pi * k / 3 + m.u(0, 1), h * 0.45, 0.1, TRONCO)
        m.copa(c[0] * 0.8, c[1] * 0.8, c[2] + 0.05, r * 0.55, r * 0.55, 0.16, tuple(c_ * m.u(0.9, 1.1) for c_ in tinte), tam=0.34, densidad=1.3, plano_abajo=True)


def matorral(m, r=0.45, tinte=(0.25, 0.40, 0.17), flores=None, n=3, alto=0.7):
    """Mata de varios bultos, con flores si se piden (una lista de colores)."""
    for k in range(n):
        a = 2 * math.pi * k / n + m.u(0, 1)
        d = r * 0.45 if n > 1 else 0
        rr = r * m.u(0.6, 0.85)
        x, y = math.cos(a) * d, math.sin(a) * d
        m.copa(x, y, rr * alto * 0.55, rr, rr * 0.9, rr * alto, tuple(c * m.u(0.88, 1.1) for c in tinte), tam=max(0.2, rr * 0.7), densidad=1.1, plano_abajo=True)
        if flores:
            for j in range(9):
                b = m.u(0, 6.28); dd = rr * m.u(0.3, 0.9)
                zf = rr * alto * (0.85 + 0.45 * (1 - dd / rr))
                flor(m, x + math.cos(b) * dd, y + math.sin(b) * dd, zf, r * 0.09, flores[(k + j) % len(flores)])


def flores_prado(m, colores, r=0.6, n=14):
    """Macizo de flores bajas sobre su mata de hierba."""
    # la mata: hojas recortadas, bajas y abiertas (no un bulto liso)
    m.copa(0, 0, 0.07, r, r * 0.85, 0.13, (0.34, 0.47, 0.21), tam=0.17, densidad=0.65, plano_abajo=True)
    for k in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 0.8))
        x, y = math.cos(a) * d, math.sin(a) * d
        z = 0.2 + m.u(0, 0.1); inc = m.u(-0.03, 0.03)
        m.barra((x, y, 0.04), (x + inc, y, z), 0.008, H((0.3, 0.45, 0.2)), 0.005)
        flor(m, x + inc, y, z, 0.045 * m.u(0.8, 1.15), colores[k % len(colores)])


def flor(m, x, y, z, r, color, petalos=5):
    """Una flor: pétalos planos en corona alrededor de un botón (más claro u oscuro), algo abierta hacia arriba."""
    g = m.u(0, 6.28)
    for i in range(petalos):
        a = g + 2 * math.pi * i / petalos
        with m.en(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, z + r * 0.12, rot=math.degrees(a)):
            m.esfera(0, 0, 0, r * 0.5, ("Liso", tuple(min(1.0, c * m.u(0.92, 1.05)) for c in color)), 6, 3, sz=0.22)
    centro = (0.95, 0.78, 0.25) if sum(color) > 1.6 or color[2] > 0.5 else (0.35, 0.22, 0.1)
    m.esfera(x, y, z + r * 0.15, r * 0.3, ("Liso", centro), 6, 3, sz=0.6)


def juncos(m, n=14, h=0.8, r=0.45, tinte=(0.42, 0.52, 0.24), espiga=(0.45, 0.32, 0.2)):
    """Matojo de juncos o eneas, de la orilla."""
    for k in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 1))
        x, y = math.cos(a) * d, math.sin(a) * d
        hh = h * m.u(0.6, 1.1); inc = m.u(0.05, 0.18)
        m.barra((x, y, 0), (x + math.cos(a) * inc, y + math.sin(a) * inc, hh), 0.03, H(tinte), 0.008)
        if k % 3 == 0: m.cil(x + math.cos(a) * inc * 0.85, y + math.sin(a) * inc * 0.85, hh * 0.78, 0.025, 0.12, ("Liso", espiga), 5)


def papiral(m, n=4):
    for k in range(n):
        a = 2 * math.pi * k / n + m.u(0, 1); d = m.u(0.1, 0.45)
        with m.en(math.cos(a) * d, math.sin(a) * d, 0, esc=m.u(2.0, 2.8)): papiro(m, 0, 0, 0, 6, 0.42)


def roca_suelta(m, r=0.6, mat=("Roca", (0.55, 0.53, 0.50)), n=3, plano=False):
    """Grupo de peñas facetadas, una grande y otras menores al lado."""
    for k in range(n):
        rr = r * (1.0 if k == 0 else m.u(0.35, 0.6))
        a = m.u(0, 6.28); d = 0 if k == 0 else r * m.u(0.8, 1.2)
        f_ = m.u(0.88, 1.06); tt = (mat[0], tuple(c * f_ for c in mat[1]))      # el mismo factor en los tres canales (si no, rosas y verdes)
        m.roca(math.cos(a) * d, math.sin(a) * d, -rr * 0.08, rr, rr * m.u(0.7, 1.0), rr * m.u(0.55, 0.9), tt, 14, 6, 0.16, plano, suave=True)


def tocon(m, r=0.22):
    m.cil(0, 0, 0, r, 0.32, TRONCO, 8, r2=r * 0.9)
    m.cil(0, 0, 0.32, r * 0.85, 0.01, ("Madera", (0.72, 0.58, 0.40)), 8)
    a = m.u(0, 6.28)
    m.barra((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.1), (math.cos(a) * 1.9, math.sin(a) * 1.9, 0.12), r * 1.6, TRONCO, r * 1.2, seg=7)


# ───────────────────────── montañas, colinas, dunas, acantilados ─────────────────────────

def monte(m, R=30.0, Hm=24.0, roca=(0.46, 0.47, 0.50), nieve=0.62, hierba=(0.27, 0.36, 0.18), crestas=3, anillos=10, seg=26, suave=1.35):
    """Montaña facetada: crestas en estrella, nieve en lo alto, roca donde es empinada y hierba en la falda."""
    m.nueva()
    fase = [m.u(0, 6.28) for _ in range(4)]
    def alto(r, a):
        t = r / R
        cresta = sum(math.cos(a * (k + crestas) + fase[k]) * (0.5 / (k + 1)) for k in range(3))
        base = (1 - t) ** suave
        return max(0.0, Hm * base * (1 + 0.28 * cresta * t * (1 - t) * 4) + m.u(-0.03, 0.03) * Hm * t * (1 - t))
    cima = (m.u(-0.06, 0.06) * R, m.u(-0.06, 0.06) * R, Hm * m.u(1.0, 1.08))
    filas = []
    for k in range(1, anillos + 1):
        r = R * k / anillos
        fila = []
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / seg
            rr = r * (1 + m.u(-0.06, 0.06))
            fila.append((rr * math.cos(a), rr * math.sin(a), alto(r, a) if k < anillos else 0.0))
        filas.append(fila)
    def mat(tri):
        zs = sum(p[2] for p in tri) / 3
        a, b, c = Vector(tri[0]), Vector(tri[1]), Vector(tri[2])
        n = (b - a).cross(c - a)
        nz = abs(n.z) / max(1e-6, n.length)
        if nieve and zs > Hm * nieve * (1 + 0.12 * (1 - nz)) and nz > 0.45: return NIEVE
        # caras lisas con su tono: la textura de roca, a este tamaño, salía como un mosaico de manchas
        if zs < Hm * 0.14 and nz > 0.6: return ("Liso", tuple(c_ * m.u(0.92, 1.06) for c_ in hierba))
        return ("Liso", tuple(c_ * (0.8 + 0.3 * nz) * m.u(0.95, 1.05) for c_ in roca))
    def tri(p, q, s):
        m.cara([p, q, s], mat([p, q, s]))
    for i in range(seg):
        j = (i + 1) % seg
        tri(filas[0][i], filas[0][j], cima)
    for k in range(anillos - 1):
        A, B = filas[k], filas[k + 1]
        for i in range(seg):
            j = (i + 1) % seg
            tri(A[i], B[j], A[j]); tri(A[i], B[i], B[j])


def mesa(m, R=10.0, Hm=7.0, tinte=(0.78, 0.58, 0.38)):
    """Cerro testigo de arenisca: paredes en estratos y una talud de derrubios."""
    capas = 5
    z = 0
    perfil = [(R * 1.35, 0.0), (R * 1.05, Hm * 0.22)]
    for k in range(capas):
        zz = Hm * (0.22 + 0.78 * (k + 1) / capas)
        rr = R * (1.0 - 0.05 * k)
        perfil += [(rr, zz - Hm * 0.1), (rr * 0.97, zz)]
    perfil += [(R * 0.7, Hm * 1.01), (0.0, Hm * 1.02)]
    mats = [("Roca", tuple(c * (0.85 + 0.12 * ((k // 2) % 2)) for c in tinte)) for k in range(len(perfil) - 1)]
    mats[0] = ("Tierra", oscuro(tinte, 0.95))
    m.torno(0, 0, perfil, mats, 14, False, giro=m.u(0, 30))


def duna(m, L=14.0, W=6.0, Hd=2.2, tinte=(0.88, 0.72, 0.48)):
    bulto(m, 0, 0, 0, L / 2, W / 2, Hd, ("Tierra", tinte), 14, 5, 0.06, sombra=0.86, luz=1.06, plano_abajo=True)


def colina(m, R=9.0, Hc=2.6, tinte=(0.33, 0.45, 0.21)):
    """Loma baja de hierba con alguna peña: para romper el horizonte cerca de la parcela."""
    bulto(m, 0, 0, 0, R, R * m.u(0.6, 0.85), Hc, ("Hierba", tinte), 14, 5, 0.08, sombra=0.82, luz=1.08, plano_abajo=True)


def acantilado(m, L=12.0, Hc=3.2, tinte=(0.92, 0.91, 0.86), hierba=(0.34, 0.46, 0.22), fondo=7.0):
    """Lienzo de acantilado que mira a −Y (al mar): pared con estrías verticales, peñas al pie y una meseta de hierba que cae
    hacia atrás hasta el suelo. La altura baja a cero en los extremos: puestos seguidos y solapados se leen como cabos y
    calas, sin costados de caja a la vista."""
    n = 18
    xs = [-L / 2 + L * i / n for i in range(n + 1)]
    entrantes = [m.u(-0.45, 0.45) + 0.6 * (1 - math.sin(math.pi * i / n)) for i in range(n + 1)]
    alturas = [Hc * math.sin(math.pi * i / n) ** 0.55 * m.u(0.85, 1.1) for i in range(n + 1)]
    m.nueva()
    for i in range(n):
        for k in range(3):     # tres bandas en altura, para las estrías
            def P(ii, kk):
                return (xs[ii], entrantes[ii] + 0.12 * math.sin(kk * 1.7 + ii), alturas[ii] * kk / 3)
            tono = tuple(c * (0.82 + 0.08 * k + 0.06 * (i % 2)) for c in tinte)
            m.cara([P(i, k), P(i + 1, k), P(i + 1, k + 1), P(i, k + 1)], ("Roca", tono))
    # la meseta: del borde, a media altura un poco atrás, hasta el suelo al fondo
    m.nueva()
    filas = []
    for i in range(n + 1):
        h = alturas[i]
        filas.append([(xs[i], entrantes[i], h), (xs[i], entrantes[i] + fondo * 0.35, h * 0.92 + 0.1), (xs[i], fondo * m.u(0.9, 1.1), 0.0)])
    for i in range(n):
        for k in range(2):
            a, b, c, d = filas[i][k], filas[i + 1][k], filas[i + 1][k + 1], filas[i][k + 1]
            m.cara([a, b, c, d], ("Hierba", tuple(c_ * m.u(0.92, 1.06) * (1.0 - 0.06 * k) for c_ in hierba)))
    for k in range(11):
        x = m.u(-L * 0.42, L * 0.42)
        r = m.u(0.3, 0.8)
        m.roca(x, m.u(-1.2, -0.3), 0, r, r * m.u(0.7, 1.0), r * m.u(0.6, 1.1), ("Roca", oscuro(tinte, m.u(0.75, 0.9))), 7, 3, 0.25)


# ───────────────────────── monumentos y cosas del campo ─────────────────────────

def muro_seco(m, L=4.0, tinte=(0.58, 0.57, 0.53)):
    """Muro de piedra seca (Avalorn, el camino a Caerwyn): piedras apiladas y musgo."""
    n = int(L / 0.28)
    for fila in range(3):
        for k in range(n):
            x = -L / 2 + (k + 0.5 + 0.5 * (fila % 2)) * L / n
            if x > L / 2: continue
            m.roca(x, m.u(-0.04, 0.04), fila * 0.17, 0.17, 0.15, 0.17, ("Roca", tuple(c * m.u(0.85, 1.1) for c in tinte)), 6, 2, 0.2)
    for k in range(int(L)):
        bulto(m, m.u(-L / 2, L / 2), m.u(-0.1, 0.1), 0.5, 0.25, 0.14, 0.06, ("Hierba", (0.32, 0.44, 0.2)), 6, 3, 0.2)


def puente_piedra(m, L=5.6, W=1.4, Hp=1.1, tinte=(0.6, 0.58, 0.54)):
    """Puente de un arco sobre el arroyo (a lo largo de X)."""
    piedra = ("Mamposteria", tinte)
    seg = 10
    for i in range(seg):
        a0, a1 = math.pi * i / seg, math.pi * (i + 1) / seg
        r0, r1 = L * 0.32, L * 0.32 + 0.35
        def P(a, r, y): return (-math.cos(a) * r, y, math.sin(a) * r * (Hp / (L * 0.32)) - 0.2)
        for y0, y1 in ((-W / 2, W / 2),):
            m.cara([P(a0, r1, y0), P(a1, r1, y0), P(a1, r1, y1), P(a0, r1, y1)], piedra)
            m.cara([P(a0, r0, y1), P(a1, r0, y1), P(a1, r0, y0), P(a0, r0, y0)], piedra)
            m.cara([P(a0, r0, y0), P(a1, r0, y0), P(a1, r1, y0), P(a0, r1, y0)], piedra)
            m.cara([P(a1, r0, y1), P(a0, r0, y1), P(a0, r1, y1), P(a1, r1, y1)], piedra)
    # tablero en lomo de asno y pretiles
    pts = [(-L / 2, -0.05), (-L * 0.32, Hp * 0.75), (0, Hp + 0.25), (L * 0.32, Hp * 0.75), (L / 2, -0.05)]
    for a, b in zip(pts, pts[1:]):
        m.cara([(a[0], -W / 2, a[1] + 0.14), (b[0], -W / 2, b[1] + 0.14), (b[0], W / 2, b[1] + 0.14), (a[0], W / 2, a[1] + 0.14)], ("Losas", (0.6, 0.58, 0.53)))
        for s in (-1, 1):
            m.cara([(a[0], s * W / 2, -0.1), (b[0], s * W / 2, -0.1), (b[0], s * W / 2, b[1] + 0.4), (a[0], s * W / 2, a[1] + 0.4)][::(-1 if s < 0 else 1)], piedra)
            m.barra((a[0], s * (W / 2 - 0.06), a[1] + 0.42), (b[0], s * (W / 2 - 0.06), b[1] + 0.42), 0.14, piedra, seg=4)


def circulo_piedras(m, R=1.6, n=9):
    """Corro de piedras (los nueve de Avalorn), con la piedra del altar en medio."""
    for k in range(n):
        a = 2 * math.pi * k / n
        menhir(m, math.cos(a) * R, math.sin(a) * R, 0, m.u(0.9, 1.25), 0.32, math.degrees(a) + 90, ("Roca", (0.6, 0.61, 0.6)), ("Liso", (0.3, 0.3, 0.32)))
    m.roca(0, 0, 0, 0.45, 0.32, 0.25, ("Roca", (0.55, 0.56, 0.55)), 8, 3, 0.1, True)
    bulto(m, 0, 0, -0.08, R * 1.25, R * 1.25, 0.1, ("Hierba", (0.34, 0.46, 0.22)), 12, 3, 0.05, plano_abajo=True)


def piedra_runica(m, h=1.5):
    menhir(m, 0, 0, 0, h, 0.5, m.u(-20, 20), ("Roca", (0.5, 0.5, 0.49)), ("Liso", (0.55, 0.15, 0.12)))
    for k in range(3): m.roca(m.u(-0.6, 0.6), m.u(-0.5, 0.5), 0, 0.18, 0.15, 0.12, ("Roca", (0.48, 0.48, 0.46)), 6, 2, 0.2)


def pajar(m, r=0.6):
    """Almiar de heno sobre su palo."""
    m.torno(0, 0, [(r, 0.0), (r * 1.05, r * 0.6), (r * 0.8, r * 1.3), (r * 0.3, r * 1.75), (0.0, r * 1.9)], ("Paja", (0.82, 0.66, 0.34)), 10, True, giro=m.u(0, 30))
    m.cil(0, 0, r * 1.85, 0.03, 0.35, TRONCO, 5)


def cerca(m, L=4.0, h=0.55):
    """Cerca de varas en zigzag (Nordmark)."""
    n = int(L / 0.8)
    for k in range(n + 1):
        x = -L / 2 + L * k / n
        m.cil(x, 0, 0, 0.04, h, TRONCO, 5)
        if k < n:
            for zz in (h * 0.4, h * 0.85):
                m.barra((x, -0.05, zz), (x + L / n, 0.05, zz + m.u(-0.04, 0.04)), 0.05, ("Madera", (0.48, 0.36, 0.24)), seg=5)


def rebano(m, n=6, vacas=False, r=1.5):
    for k in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 1))
        with m.en(math.cos(a) * d, math.sin(a) * d, 0, m.u(0, 360), esc=1.8):
            (vaca(m, 0, 0, 0, 0) if vacas and k % 2 == 0 else oveja(m, 0, 0, 0, 0))


def piramide(m, L=10.0, Hp=6.6, tinte=(0.90, 0.82, 0.62)):
    """Pirámide de Nekhar con su revestimiento de caliza pulida, el piramidión de oro y el templo al pie (en −Y)."""
    s = L / 2
    pts = [(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)]
    cima = (0, 0, Hp)
    k = 0.86     # el revestimiento llega hasta el piramidión
    for i in range(4):
        a, b = pts[i], pts[(i + 1) % 4]
        a2 = (a[0] * (1 - k), a[1] * (1 - k), Hp * k); b2 = (b[0] * (1 - k), b[1] * (1 - k), Hp * k)
        bandas = 6
        for j in range(bandas):
            t0, t1 = j / bandas, (j + 1) / bandas
            def L_(p, q, t): return tuple(p[c] + (q[c] - p[c]) * t for c in range(3))
            q0, q1 = L_(a, a2, t0), L_(b, b2, t0)
            q2, q3 = L_(b, b2, t1), L_(a, a2, t1)
            m.cara([q0, q1, q2, q3], ("Sillar", tuple(c * (0.9 + 0.02 * j + 0.04 * (i % 2)) for c in tinte)))
        m.cara([a2, b2, cima], ("Oro", (1.0, 0.8, 0.35)))
    # base escalonada y templo del valle
    m.caja(0, 0, 0, L + 1.2, L + 1.2, 0.18, ("Losas", oscuro(tinte, 0.92)), bis=False)
    with m.en(0, -s - 1.6, 0):
        m.caja(0, 0, 0, 3.2, 1.6, 1.1, ("Jeroglifo", tinte))
        m.caja(0, 0, 1.1, 3.4, 1.8, 0.14, ("Sillar", claro(tinte, 1.05)))
        for x in (-0.9, 0.9): m.caja(x, -0.82, 0, 0.5, 0.2, 1.3, ("Sillar", tinte), r=0.85)
        m.caja(0, -0.81, 0, 0.5, 0.05, 0.8, ("Liso", (0.12, 0.1, 0.08)), bis=False)
    for x in (-1.8, 1.8): obelisco(m, x, -s - 2.9, 2.2)


def obelisco(m, x=0.0, y=0.0, h=3.0, tinte=(0.78, 0.48, 0.36)):
    m.caja(x, y, 0, h * 0.2, h * 0.2, h * 0.06, ("Sillar", (0.82, 0.74, 0.58)), bis=True)
    m.caja(x, y, h * 0.06, h * 0.1, h * 0.1, h * 0.84, ("Jeroglifo", tinte), r=0.72)
    m.caja(x, y, h * 0.9, h * 0.072, h * 0.072, h * 0.1, ("Oro", (1.0, 0.8, 0.35)), r=0.02)     # piramidión


def faluca(m, largo=2.6):
    """Faluca del Hapet: casco bajo y la gran vela latina."""
    m.casco(0, 0, 0, largo, largo * 0.3, largo * 0.14, 0, 1.0, False, True, (0.55, 0.38, 0.22), (0.2, 0.35, 0.6), 8)
    mx, my = 0, -largo * 0.12
    m.cil(mx, my, largo * 0.1, 0.03, largo * 0.55, TRONCO, 5)
    a = (mx, my - largo * 0.42, largo * 0.2); b = (mx, my + largo * 0.4, largo * 1.05)
    m.barra(a, b, 0.035, TRONCO, 0.02, seg=5)
    c = (mx, my + largo * 0.3, largo * 0.2)
    # una lámina con grosor: dos caras sueltas se soldaban en una isla cerrada y salían giradas al mismo lado (negras)
    m.prisma_x([(a[1], a[2]), (b[1], b[2]), (c[1], c[2])], 0.03, ("Lona", (0.93, 0.9, 0.82)))


def shaduf(m):
    """Cigoñal para sacar agua del río."""
    for s in (-1, 1): m.caja(s * 0.25, 0, 0, 0.16, 0.16, 1.1, ("Tierra", (0.62, 0.48, 0.32)), r=0.85)
    m.barra((-0.3, 0, 1.15), (0.3, 0, 1.15), 0.06, TRONCO)
    m.barra((0, -1.0, 0.55), (0, 0.9, 1.8), 0.05, TRONCO, 0.035)
    m.esfera(0, 0.9, 1.7, 0.16, ("Tierra", (0.5, 0.4, 0.3)), 6, 4)
    m.barra((0, -1.0, 0.55), (0, -1.0, 0.15), 0.01, ("Liso", (0.5, 0.42, 0.3)))
    m.torno(0, -1.0, [(0.07, 0.0), (0.1, 0.08), (0.07, 0.16)], ("Tierra", (0.66, 0.45, 0.3)), 7, True)


def acueducto(m, L=6.0, Hc=3.4, tinte=(0.86, 0.80, 0.68)):
    """Un tramo de acueducto (dos órdenes de arcos), a lo largo de X: se ponen seguidos."""
    sil = ("Sillar", tinte)
    n = 3
    paso = L / n
    for piso, (z0, h, ancho) in enumerate(((0.0, Hc * 0.58, 0.9), (Hc * 0.62, Hc * 0.3, 0.7))):
        for k in range(n + 1):
            x = -L / 2 + k * paso
            m.caja(x, 0, z0, paso * 0.26, ancho, h, sil)
        for k in range(n):
            xc = -L / 2 + (k + 0.5) * paso
            r = paso * 0.37
            seg = 8
            for i in range(seg):
                a0, a1 = math.pi * i / seg, math.pi * (i + 1) / seg
                def P(a, rr, y): return (xc - math.cos(a) * rr, y, z0 + h - r + math.sin(a) * rr)
                y0, y1 = -ancho / 2, ancho / 2
                m.cara([P(a1, r, y0), P(a0, r, y0), P(a0, r, y1), P(a1, r, y1)], sil)
                m.cara([P(a0, r, y0), P(a1, r, y0), (P(a1, r, y0)[0], y0, z0 + h), (P(a0, r, y0)[0], y0, z0 + h)], sil)
                m.cara([P(a1, r, y1), P(a0, r, y1), (P(a0, r, y1)[0], y1, z0 + h), (P(a1, r, y1)[0], y1, z0 + h)], sil)
        m.caja(0, 0, z0 + h, L, ancho + 0.08, 0.1, ("Sillar", claro(tinte, 1.04)), bis=False)
    m.caja(0, 0, Hc * 0.92 + 0.1, L, 0.7, 0.22, sil, bis=False)
    m.caja(0, 0, Hc * 0.92 + 0.32, L, 0.44, 0.03, ("Agua", (0.25, 0.5, 0.6)), bis=False)


def vina(m, filas=4, L=3.0):
    """Viñedo: hileras de cepas sobre estacas."""
    for f in range(filas):
        y = (f - (filas - 1) / 2) * 0.6
        for k in range(int(L / 0.5) + 1):
            x = -L / 2 + k * 0.5
            m.cil(x, y, 0, 0.025, 0.5, TRONCO, 4)
            m.copa(x, y, 0.4, 0.26, 0.16, 0.17, (0.32, 0.45, 0.18), tam=0.16, densidad=0.7)
            if k % 2:        # el racimo: uvas en cono, colgando
                for j in range(7):
                    lv = [0, 0, 0, 1, 1, 2, 3][j]; a = j * 2.4
                    m.esfera(x + 0.08 + math.cos(a) * 0.025 * (3 - lv) / 3, y - 0.14 + math.sin(a) * 0.02 * (3 - lv) / 3, 0.3 - lv * 0.03,
                             0.018, ("Liso", (0.3, 0.12, 0.26)), 6, 3)
        m.barra((-L / 2, y, 0.48), (L / 2, y, 0.48), 0.012, ("Liso", (0.3, 0.25, 0.2)))


def miliario(m):
    """Mojón de piedra del camino imperial."""
    m.caja(0, 0, 0, 0.42, 0.42, 0.16, ("Sillar", (0.78, 0.74, 0.66)))
    m.cil(0, 0, 0.16, 0.16, 0.9, ("Sillar", (0.8, 0.76, 0.68)), 10, r2=0.14)
    m.cil(0, 0, 1.06, 0.17, 0.06, ("Sillar", (0.84, 0.8, 0.72)), 10)


def terraza(m, L=7.0, F=3.2, Ht=0.8, tinte=(0.86, 0.66, 0.50)):
    """Bancal de jardín persa (Shadraz): muro de contención con su franja de azulejo, el canal de agua que cae en
    cascada a un estanque, cipreses en fila y rosales."""
    lad = ("Ladrillo", tinte)
    m.caja(0, 0, 0, L, F, Ht, lad, bis=False)
    m.caja(0, -F / 2 + 0.04, Ht * 0.55, L, 0.06, 0.12, ("Azulejo", (0.16, 0.58, 0.62)), bis=False)
    m.caja(0, 0, Ht, L, F, 0.06, ("Hierba", (0.33, 0.48, 0.2)), bis=False)
    # canal y cascada al centro
    m.caja(0, 0.2, Ht + 0.03, 0.5, F - 0.4, 0.06, ("Losas", (0.86, 0.8, 0.7)), bis=False)
    m.caja(0, 0.2, Ht + 0.08, 0.32, F - 0.4, 0.035, ("Agua", (0.25, 0.55, 0.62)), bis=False)     # por encima del borde de losas
    m.caja(0, -F / 2 - 0.02, 0.05, 0.32, 0.05, Ht + 0.02, ("Agua", (0.55, 0.78, 0.82)), bis=False)
    m.caja(0, -F / 2 - 0.55, 0, 1.3, 1.0, 0.16, ("Losas", (0.86, 0.8, 0.7)), bis=False)
    m.caja(0, -F / 2 - 0.55, 0.16, 1.1, 0.8, 0.02, ("Agua", (0.25, 0.55, 0.62)), bis=False)
    for s in (-1, 1):
        for k in range(3):
            with m.en(s * (0.9 + k * 1.0), 0.6, Ht + 0.06, esc=0.72): cipres(m, 3.0, 0.34)
        for k in range(3):
            with m.en(s * (0.9 + k * 1.0), -0.6, Ht + 0.06, esc=0.6): matorral(m, 0.45, (0.24, 0.40, 0.17), [(0.86, 0.2, 0.32), (0.95, 0.55, 0.6)], 2)


def chinar(m):
    """Plátano oriental (chinar): tronco grueso y claro, copa enorme."""
    frondoso(m, 3.4, 1.45, (0.30, 0.48, 0.18), ("Madera", (0.62, 0.55, 0.45)), 7, 1.12)


def granado_(m):
    frondoso(m, 1.8, 0.75, (0.26, 0.42, 0.16), TRONCO, 4)
    for k in range(9):
        a = m.u(0, 6.28)
        m.esfera(math.cos(a) * 0.7, math.sin(a) * 0.7, 1.4 + m.u(-0.3, 0.3), 0.07, ("Liso", (0.78, 0.12, 0.12)), 5, 3)


# ───────────────────────── colecciones por civilización ─────────────────────────


# ───────────────────────── v2 (2026-12-06): peñascos tallados, hierba de briznas, animales ─────────────────────────

MUSGO = ("Hierba", (0.30, 0.40, 0.17))
POLVO = ("Tierra", (0.80, 0.68, 0.50))


def penasco(m, x, y, z, r, mat=("Roca", (0.55, 0.55, 0.53)), alto=0.72, ancho=1.0, cortes=7, encima=None, seg=20, anillos=12,
            giro=None, hundir=0.42, oscurece=0.7):
    """Peñasco tallado: un elipsoide con bultos suaves, cortado por planos al azar (las caras de fractura: planas y de arista
    viva, como la roca partida de verdad), hundido en el suelo hasta «hundir» de su alto. Lo que mira hacia arriba lleva
    «encima» (musgo, nieve, polvo: («Material», tinte)); lo de abajo, más oscuro (la tierra húmeda y la sombra)."""
    m.nueva()
    rx, ry, rz = r * ancho, r * m.u(0.72, 0.95), r * alto
    ruido = [(Vector((m.u(-1, 1), m.u(-1, 1), m.u(-1, 1))).normalized(), m.u(2.0, 5.0), m.u(0, 6.28), m.u(0.025, 0.07)) for _ in range(6)]
    planos = []
    for k in range(cortes):
        a = m.u(0, 6.28); el = m.u(0.55, 1.2) if k == 0 else m.u(-0.35, 0.75)
        n = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        planos.append((n, m.u(0.6, 0.86)))
    g = m.u(0, 6.28) if giro is None else giro
    cg, sg = math.cos(g), math.sin(g)
    base = rz * hundir
    filas = []
    for k in range(anillos + 1):
        th = -math.pi / 2 + math.pi * k / anillos
        fila = []
        for i in range(seg):
            ph = 2 * math.pi * i / seg
            d = Vector((math.cos(th) * math.cos(ph), math.cos(th) * math.sin(ph), math.sin(th)))
            f = 1 + sum(amp * math.sin(fr * d.dot(dv) + fs) for dv, fr, fs, amp in ruido)
            q = Vector((d.x * rx * f, d.y * ry * f, d.z * rz * f))
            corte = 0
            for n, off in planos:
                lim = off * math.sqrt((n.x * rx) ** 2 + (n.y * ry) ** 2 + (n.z * rz) ** 2)
                s_ = q.dot(n)
                if s_ > lim: q -= n * (s_ - lim) * 0.97; corte += 1
            zz = max(q.z + rz - base, -0.04 * r)
            fila.append(((x + q.x * cg - q.y * sg, y + q.x * sg + q.y * cg, z + zz), corte))
        filas.append(fila)
    hmax = max(p[0][2] for f in filas for p in f) - z
    nombre, tinte = mat
    for k in range(anillos):
        for i in range(seg):
            j = (i + 1) % seg
            q4 = [filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]]
            P = [Vector(c[0]) for c in q4]
            if max(p.z for p in P) - z < -0.02 * r: continue           # bajo tierra: no se ve
            n = (P[2] - P[0]).cross(P[3] - P[1])
            if n.length < 1e-9: n = (P[1] - P[0]).cross(P[2] - P[0])
            n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
            hz = (sum(p.z for p in P) / 4 - z) / max(hmax, 1e-3)
            liso = all(c[1] > 0 for c in q4)
            cx_, cy_ = sum(p.x for p in P) / 4, sum(p.y for p in P) / 4
            mancha = 0.12 * math.sin(cx_ * 5.1 / r + g) * math.cos(cy_ * 4.3 / r - g) + 0.06 * math.sin((cx_ + cy_) * 11.0 / r)
            if encima and n.z > 0.74 - 0.18 * hz + mancha + m.u(-0.04, 0.04):
                mt = (encima[0], tuple(min(1.0, c * m.u(0.9, 1.08)) for c in encima[1]))
            else:
                t = oscurece + (1.08 - oscurece) * min(1.0, hz * 1.3)
                mt = (nombre, tuple(min(1.0, c * t) for c in tinte))
            m.cara([tuple(p) for p in P], mt, suave=not liso)


def peñas(m, r=0.7, mat=("Roca", (0.55, 0.55, 0.53)), n=3, encima=None, alto=0.72, cantos=5, plano=False):
    """Grupo de peñascos: uno grande, otros menores apoyados a su lado y unos cantos sueltos por el suelo."""
    f0 = m.u(0.9, 1.05)
    penasco(m, 0, 0, 0, r, (mat[0], tuple(c * f0 for c in mat[1])), alto * (0.6 if plano else 1.0), m.u(1.0, 1.3), 8, encima)
    for k in range(1, n):
        a = m.u(0, 6.28); d = r * m.u(0.85, 1.2)
        rr = r * m.u(0.35, 0.6); f_ = m.u(0.85, 1.05)
        penasco(m, math.cos(a) * d, math.sin(a) * d, 0, rr, (mat[0], tuple(c * f_ for c in mat[1])), alto * m.u(0.7, 1.1), m.u(0.9, 1.4),
                6, encima, 14, 8)
    for k in range(cantos):
        a = m.u(0, 6.28); d = r * m.u(1.1, 1.9)
        m.piedra(math.cos(a) * d, math.sin(a) * d, 0.01, r * m.u(0.06, 0.13), (mat[0], claro(mat[1], m.u(0.8, 1.0))), 0.55, 0.25, 7, 4)


def mata_hierba(m, r=0.3, n=26, h=0.32, tinte=(0.34, 0.46, 0.20), seco=0.0, x=0.0, y=0.0, abre=1.0):
    """Mata de hierba de briznas de verdad: cada una, una hoja estrecha y curvada que se abre hacia fuera, más oscura en
    la base y más clara en la punta (de dos caras). seco: la parte de briznas agostadas."""
    paja = (0.66, 0.58, 0.34)
    for k in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 1))
        bx, by = x + math.cos(a) * d, y + math.sin(a) * d
        hh = h * m.u(0.55, 1.15) * (1 - 0.35 * d / max(r, 1e-3))
        la = a + m.u(-0.7, 0.7)
        dirv = Vector((math.cos(la), math.sin(la), 0))
        lean = m.u(0.25, 0.75) * hh * abre
        side = Vector((-math.sin(la), math.cos(la), 0)) * hh * m.u(0.035, 0.05)
        b = Vector((bx, by, -0.01))
        m1 = b + Vector((0, 0, hh * 0.42)) + dirv * lean * 0.12
        m2 = b + Vector((0, 0, hh * 0.78)) + dirv * lean * 0.45
        tip = b + Vector((0, 0, hh * 0.92)) + dirv * lean
        f_ = m.u(0.85, 1.12)
        c = tuple(min(1.0, v_ * f_) for v_ in tinte)
        if seco and m.rng.random() < seco: c = tuple(min(1.0, v_ * f_) for v_ in paja)
        bajo = ("Liso", tuple(v_ * 0.72 for v_ in c)); medio = ("Liso", c); alto_ = ("Liso", tuple(min(1.0, v_ * 1.2) for v_ in c))
        nn = tuple((Vector((0, 0, 1)) + dirv * 0.35).normalized())
        P1 = [tuple(b - side), tuple(b + side), tuple(m1 + side * 0.85), tuple(m1 - side * 0.85)]
        P2 = [tuple(m1 - side * 0.85), tuple(m1 + side * 0.85), tuple(m2 + side * 0.55), tuple(m2 - side * 0.55)]
        P3 = [tuple(m2 - side * 0.55), tuple(m2 + side * 0.55), tuple(tip)]
        for P, mt in ((P1, bajo), (P2, medio), (P3, alto_)):
            m.nueva(); m.cara(P, mt, True, normal=nn)
            m.nueva(); m.cara(list(reversed(P)), mt, True, normal=nn)


def hierba(m, r=0.4, n=34, h=0.36, tinte=(0.34, 0.46, 0.20), seco=0.0, matas=1):
    """Una pieza de hierba: una o varias matas juntas."""
    for k in range(matas):
        a = m.u(0, 6.28); d = 0 if k == 0 else r * m.u(0.8, 1.4)
        mata_hierba(m, r * (1 if k == 0 else m.u(0.5, 0.8)), n if k == 0 else n // 2, h * (1 if k == 0 else m.u(0.6, 0.9)), tinte, seco,
                    math.cos(a) * d, math.sin(a) * d)


def flores_prado(m, colores, r=0.6, n=14, tinte=(0.34, 0.47, 0.21)):
    """Macizo de flores bajas entre briznas de hierba (sin bulto debajo)."""
    for k in range(3):
        a = 2 * math.pi * k / 3 + m.u(0, 1); d = r * 0.4
        mata_hierba(m, r * 0.55, 16, 0.24, tinte, 0.0, math.cos(a) * d, math.sin(a) * d)
    for k in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 0.8))
        x, y = math.cos(a) * d, math.sin(a) * d
        z = 0.2 + m.u(0, 0.12); inc = m.u(-0.04, 0.04)
        m.barra((x, y, 0.0), (x + inc, y, z), 0.009, ("Liso", (0.26, 0.40, 0.17)), 0.005)
        for j in range(2):
            ha = m.u(0, 6.28)
            m.tarjeta((x + math.cos(ha) * 0.03, y + math.sin(ha) * 0.03, z * 0.4), (math.cos(ha), math.sin(ha), 1.2), 0.07, ("Ramas", (0.32, 0.46, 0.2)))
        flor(m, x + inc, y, z, 0.05 * m.u(0.8, 1.15), colores[k % len(colores)])


def abedul(m, h=2.8, r=0.6, tinte=(0.78, 0.58, 0.16)):
    """Abedul: tronco blanco con las manchas negras y una copa alta, ligera y colgante (otoñal en Nordmark)."""
    blanco = ("Liso", (0.88, 0.86, 0.82))
    inclina = m.u(0.05, 0.2); an = m.u(0, 360)
    punta = tronco(m, 0, 0, 0, h * 0.82, 0.075, blanco, curva=inclina, rot=an, seg=7, tramos=4)
    for k in range(9):
        zz = h * (0.05 + 0.08 * k)
        a = m.u(0, 2 * math.pi)
        dx = inclina * (zz / (h * 0.82)) ** 2 * math.cos(math.radians(an))
        dy = inclina * (zz / (h * 0.82)) ** 2 * math.sin(math.radians(an))
        rr = 0.075 * (1 - 0.5 * zz / h)
        m.caja(dx + math.cos(a) * rr * 0.92, dy + math.sin(a) * rr * 0.92, zz, rr * 0.9, 0.012, 0.02 + 0.03 * m.rng.random(),
               ("Liso", (0.08, 0.08, 0.08)), rot=math.degrees(a) + 90, bis=False)
    zc = h * 0.64
    for k in range(5):
        rama(m, (punta[0] * 0.75, punta[1] * 0.75, h * (0.38 + 0.09 * k)), r * 0.7, m.u(0, 6.28), r * 0.35, 0.035, blanco)
    m.copa(punta[0] * 0.8, punta[1] * 0.8, zc, r * 0.72, r * 0.72, h * 0.3, tinte, tam=r * 0.5, cuelga=0.5)
    for k in range(7):
        t = k / 6
        a = 2.4 * k + m.u(-0.3, 0.3)
        rr = r * (0.55 - 0.25 * abs(t - 0.4))
        m.copa(punta[0] * (0.5 + 0.5 * t) + math.cos(a) * r * 0.5, punta[1] * (0.5 + 0.5 * t) + math.sin(a) * r * 0.5, h * (0.42 + 0.48 * t),
               rr, rr, rr * 1.25, claro(tinte, m.u(0.82, 1.15)), tam=r * 0.42, densidad=0.9, cuelga=0.6)


def oveja2(m, x=0.0, y=0.0, rot=0.0, lana=(0.90, 0.88, 0.80), cara=(0.16, 0.14, 0.13)):
    """Oveja: patas finas, cuerpo de vellones de lana, cabeza oscura y alargada con las orejas de lado."""
    with m.en(x, y, 0, rot):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.barra((sx * 0.045, sy * 0.08, 0), (sx * 0.05, sy * 0.08, 0.15), 0.02, ("Liso", cara), 0.026, seg=6)
        m.volumen(0, 0, 0.19, 0.1, 0.15, 0.08, ("Pelaje", lana), 10, 6, 0.08)
        for k in range(12):
            a = m.u(0, 6.28); zz = m.u(0.17, 0.26)
            m.esfera(math.cos(a) * 0.075, math.sin(a) * 0.12, zz, m.u(0.04, 0.055), ("Pelaje", claro(lana, m.u(0.9, 1.04))), 6, 4)
        with m.en(0, -0.17, 0.235, rx=-30):
            m.volumen(0, -0.02, 0, 0.035, 0.065, 0.038, ("Liso", cara), 8, 5, 0.03)
            for s in (-1, 1): m.volumen(s * 0.045, 0.01, 0.012, 0.03, 0.012, 0.011, ("Liso", cara), 6, 3, 0.0)
            m.esfera(0, 0.03, 0.025, 0.04, ("Pelaje", lana), 6, 4)
        m.esfera(0, 0.15, 0.2, 0.03, ("Pelaje", lana), 6, 4)


def vaca2(m, x=0.0, y=0.0, rot=0.0, piel=(0.48, 0.30, 0.18), cuernos=True, pelo_largo=False):
    """Vaca: patas con pezuña, cuerpo de barril con la cruz marcada, cabeza con morro claro, cuernos, orejas y rabo."""
    pe = ("Pelaje", piel); os_ = ("Liso", oscuro(piel, 0.45))
    with m.en(x, y, 0, rot):
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.barra((sx * 0.065, sy * 0.13, 0.03), (sx * 0.07, sy * 0.13, 0.24), 0.034, pe, 0.05, seg=6)
                m.cil(sx * 0.065, sy * 0.13, 0, 0.022, 0.035, os_, 6)
        m.volumen(0, 0.01, 0.3, 0.11, 0.23, 0.11, pe, 12, 7, 0.04)
        m.volumen(0, -0.12, 0.33, 0.1, 0.11, 0.1, pe, 10, 6, 0.04)
        with m.en(0, -0.27, 0.33, rx=-35):
            m.volumen(0, -0.04, 0, 0.055, 0.1, 0.06, pe, 10, 6, 0.03)
            m.volumen(0, -0.13, -0.01, 0.045, 0.04, 0.042, ("Liso", (0.42, 0.34, 0.32)), 8, 5, 0.02)
            for s in (-1, 1):
                m.volumen(s * 0.07, 0.0, 0.02, 0.035, 0.012, 0.02, pe, 6, 3, 0.0)
                if cuernos: m.barra((s * 0.04, 0.0, 0.05), (s * 0.12, 0.0, 0.1), 0.02, ("Liso", CREMA), 0.007, seg=6)
            if pelo_largo:
                m.copa(0, -0.02, 0.05, 0.05, 0.05, 0.03, claro(piel, 1.1), tam=0.05, densidad=0.8, mat="Agujas", interior=False, cuelga=0.8)
        m.barra((0, 0.23, 0.36), (0, 0.27, 0.12), 0.012, pe, 0.01, seg=5)
        m.esfera(0, 0.27, 0.1, 0.022, ("Liso", oscuro(piel, 0.5)), 6, 4, sz=1.5)


def rebano(m, n=6, vacas=False, r=1.5, lana=(0.90, 0.88, 0.80), piel=(0.48, 0.30, 0.18), pelo_largo=False):
    """Rebaño suelto: los animales mirando cada uno a un lado, alguno con la cabeza baja paciendo."""
    puestos = []
    for k in range(n):
        for _ in range(20):
            a = m.u(0, 6.28); d = r * math.sqrt(m.u(0.05, 1))
            px, py = math.cos(a) * d, math.sin(a) * d
            if all((px - qx) ** 2 + (py - qy) ** 2 > 0.45 ** 2 for qx, qy in puestos): break
        puestos.append((px, py))
        with m.en(px, py, 0, m.u(0, 360), esc=1.6):
            if vacas and k % 2 == 0: vaca2(m, piel=claro(piel, m.u(0.8, 1.15)), pelo_largo=pelo_largo)
            else: oveja2(m, lana=claro(lana, m.u(0.88, 1.03)))


def pajar(m, r=0.6):
    """Almiar de heno en su palo: la masa de paja, las briznas sueltas que se escapan, la caída al pie y una cuerda."""
    paja = (0.82, 0.66, 0.34)
    perfil = [(r * 0.95, 0.0), (r * 1.05, r * 0.55), (r * 0.82, r * 1.25), (r * 0.35, r * 1.72), (0.0, r * 1.9)]
    m.torno(0, 0, perfil, ("Paja", paja), 12, True, giro=m.u(0, 30))
    m.copa(0, 0, r * 0.85, r * 1.0, r * 1.0, r * 0.97, claro(paja, 1.12), tam=r * 0.3, densidad=0.45, mat="Agujas", interior=False, cuelga=0.7)
    m.cil(0, 0, r * 1.8, 0.035, 0.45, TRONCO, 6)
    for zz, rr in ((r * 0.75, r * 1.0), (r * 1.3, r * 0.72)):
        m.torno(0, 0, [(rr * 1.02, zz - 0.02), (rr * 1.04, zz), (rr * 1.02, zz + 0.02)], ("Madera", (0.42, 0.32, 0.2)), 12, True, abajo=False)
    mata_hierba(m, r * 1.35, 30, r * 0.22, paja, 1.0)



def hojuela(m, base, dirv, largo, ancho, mat, normal=(0, 0, 1)):
    """Una hoja estrecha (folíolo, filamento): un triángulo de dos caras desde base, hacia dirv."""
    base = Vector(base); dirv = Vector(dirv).normalized()
    lado = dirv.cross(Vector(normal)); lado = lado.normalized() if lado.length > 1e-6 else dirv.orthogonal().normalized()
    P = [tuple(base - lado * ancho * 0.5), tuple(base + lado * ancho * 0.5), tuple(base + dirv * largo)]
    m.nueva(); m.cara(P, mat, True, normal=normal)
    m.nueva(); m.cara(list(reversed(P)), mat, True, normal=normal)


def palmera_grande(m, h=3.0, hojas=9):
    """Palmera datilera: tronco algo curvado, con las escamas de las bases de las hojas viejas; corona de hojas pinnadas
    (cada una, un raquis que se arquea con sus folíolos en V), las de abajo caídas y secas, y racimos de dátiles."""
    nh = max(12, hojas + 6)
    inclina = m.u(0.1, 0.35); az = m.u(0, 6.28)
    ht = h * 0.82
    def eje(t): return Vector((math.cos(az) * inclina * t * t * ht / 3, math.sin(az) * inclina * t * t * ht / 3, ht * t))
    corteza = ("Corteza", (0.55, 0.45, 0.33))
    n = 8
    for k in range(n):
        a, b = eje(k / n), eje((k + 1) / n)
        m.barra(tuple(a), tuple(b), 0.13 - 0.02 * k / n, corteza, 0.13 - 0.02 * (k + 1) / n, seg=10)
    # las escamas: anillos de muñones en diagonal
    for k in range(22):
        t = 0.04 + 0.92 * k / 22; c = eje(t)
        for i in range(7):
            a = 2 * math.pi * (i + 0.5 * (k % 2)) / 7
            d = Vector((math.cos(a), math.sin(a), 0))
            r0 = 0.065 - 0.012 * t
            m.barra(tuple(c + d * r0 * 0.9), tuple(c + d * (r0 + 0.035) + Vector((0, 0, 0.05))), 0.045, ("Corteza", claro((0.5, 0.4, 0.3), m.u(0.85, 1.1))), 0.012, seg=4)
    top = eje(1.0)
    m.esfera(top.x, top.y, top.z + 0.05, 0.12, ("Corteza", (0.45, 0.4, 0.26)), 8, 5)
    verde = (0.30, 0.43, 0.18)
    for k in range(nh):
        a = 2 * math.pi * k / nh + m.u(-0.15, 0.15)
        piso = k % 3
        elev = (0.95, 0.45, -0.05)[piso] + m.u(-0.15, 0.15)
        seca = piso == 2 and m.rng.random() < 0.45
        L = h * m.u(0.42, 0.55) * (0.8 if piso == 0 else 1.0)
        col = claro((0.58, 0.48, 0.26), m.u(0.85, 1.05)) if seca else claro(verde, m.u(0.85, 1.15) * (1.08 if piso == 0 else 1.0))
        d = Vector((math.cos(a), math.sin(a), 0))
        pts = []
        for i in range(9):
            t = i / 8
            ang = elev - (1.25 if not seca else 1.9) * t * t
            pts.append(top + Vector((0, 0, 0.08)) + d * (L * t * math.cos(ang * 0.5 + 0.2) * 0.95) + Vector((0, 0, L * t * math.sin(ang) * 0.75)))
        for i in range(8):
            m.barra(tuple(pts[i]), tuple(pts[i + 1]), 0.025 * (1 - 0.7 * i / 8), ("Liso", oscuro(col, 0.8)), 0.025 * (1 - 0.7 * (i + 1) / 8), seg=4)
        lado = Vector((-math.sin(a), math.cos(a), 0))
        for i in range(1, 22):
            t = i / 22
            j = min(7, int(t * 8)); f = t * 8 - j
            p = pts[j].lerp(pts[j + 1], f)
            tang = (pts[j + 1] - pts[j]).normalized()
            lf = L * 0.24 * (1 - 0.65 * abs(t - 0.35) / 0.65) * m.u(0.85, 1.1)
            for sg in (-1, 1):
                dv = (lado * sg * 0.85 + tang * 0.45 + Vector((0, 0, 0.3 if not seca else -0.5))).normalized()
                hojuela(m, p, dv, lf, 0.035, ("Liso", claro(col, m.u(0.9, 1.1))), normal=tuple((Vector((0, 0, 1)) + lado * sg * 0.3).normalized()))
    for k in range(3):     # racimos de dátiles, colgando bajo la corona
        a = az + 2.1 * k + m.u(-0.3, 0.3)
        c = top + Vector((math.cos(a) * 0.18, math.sin(a) * 0.18, -0.12))
        m.barra(tuple(top), tuple(c), 0.02, ("Liso", (0.75, 0.55, 0.2)), seg=4)
        for j in range(9):
            m.esfera(c.x + m.u(-0.06, 0.06), c.y + m.u(-0.06, 0.06), c.z - m.u(0, 0.16), 0.03, ("Liso", claro((0.72, 0.4, 0.12), m.u(0.8, 1.1))), 6, 4)


def papiro(m, x, y, z, n=5, h=0.4):
    """Mata de papiro: tallos altos y finos, cada uno con su penacho de filamentos que se abre como un plumero."""
    for k in range(n):
        a = k * 2.4 + m.u(-0.3, 0.3); rr = m.u(0.02, 0.1)
        px, py = x + math.cos(a) * rr, y + math.sin(a) * rr
        hh = h * m.u(0.75, 1.1); inc = m.u(0.02, 0.08)
        tope = Vector((px + math.cos(a) * inc, py + math.sin(a) * inc, z + hh))
        m.barra((px, py, z), tuple(tope), 0.012, ("Liso", (0.36, 0.5, 0.2)), 0.007, seg=3)
        for j in range(26):
            b = m.u(0, 6.28); e = m.u(0.35, 1.9)
            dv = Vector((math.cos(b) * math.sin(e), math.sin(b) * math.sin(e), math.cos(e)))
            hojuela(m, tope, dv, h * m.u(0.18, 0.26), 0.012, ("Liso", claro((0.45, 0.58, 0.22), m.u(0.85, 1.15))))
    for k in range(5):   # vainas de la base
        a = m.u(0, 6.28)
        hojuela(m, (x, y, z), (math.cos(a) * 0.4, math.sin(a) * 0.4, 1), h * 0.25, 0.03, ("Liso", (0.48, 0.42, 0.24)))


def papiral(m, n=4):
    for k in range(n):
        a = 2 * math.pi * k / n + m.u(0, 1); d = m.u(0.1, 0.5)
        papiro(m, math.cos(a) * d, math.sin(a) * d, 0, 7, m.u(0.95, 1.3))


def juncos(m, n=14, h=0.8, r=0.45, tinte=(0.42, 0.52, 0.24), espiga=(0.45, 0.32, 0.2)):
    """Matojo de eneas de la orilla: hojas largas y planas, y los tallos con su espiga parda."""
    mata_hierba(m, r, n * 3, h * 1.05, tinte, 0.12, abre=0.35)
    for k in range(max(3, n // 3)):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 0.7))
        x, y = math.cos(a) * d, math.sin(a) * d
        hh = h * m.u(0.9, 1.25); inc = m.u(0.02, 0.1)
        m.barra((x, y, 0), (x + math.cos(a) * inc, y + math.sin(a) * inc, hh), 0.012, ("Liso", tinte), 0.008, seg=4)
        m.cil(x + math.cos(a) * inc * 0.88, y + math.sin(a) * inc * 0.88, hh * 0.8, 0.026, hh * 0.14, ("Liso", espiga), 7)


def capa_plana(m, x, y, z, r, tinte, tam=0.22, densidad=1.0, grueso=0.12):
    """Una capa de follaje plana y ancha (acacias, pinos piñoneros viejos): tarjetas casi horizontales y algo de volumen debajo."""
    m.volumen(x, y, z - grueso * 0.3, r * 0.85, r * 0.85, grueso * 0.6, ("Hoja", oscuro(tinte, 0.55)), 12, 4, 0.12, True)
    n = int(math.pi * r * r / (tam * tam) * 2.6 * densidad)
    for i in range(n):
        a = m.u(0, 6.28); d = r * math.sqrt(m.u(0, 1))
        zz = z + m.u(-0.3, 1.0) * grueso * (1 - 0.6 * d / r)
        fuera = Vector((math.cos(a) * d / r * 0.6, math.sin(a) * d / r * 0.6, 1)).normalized()
        mira = (fuera + Vector((m.u(-0.3, 0.3), m.u(-0.3, 0.3), 0))).normalized()
        m.tarjeta((x + math.cos(a) * d, y + math.sin(a) * d, zz), tuple(mira), tam * m.u(0.8, 1.2), ("Ramas", claro(tinte, m.u(0.88, 1.12))), normal=tuple(fuera))


def acacia(m, h=2.3, r=1.2, tinte=(0.36, 0.45, 0.20)):
    """Acacia de sombrilla: tronco corto que se abre en varias ramas largas e inclinadas, y una copa plana y ancha a capas."""
    b = (m.u(-0.05, 0.05), m.u(-0.05, 0.05), h * 0.3)
    m.barra((0, 0, 0), b, 0.17, TRONCO_OSC, 0.12, seg=8)
    tops = []
    for k in range(4):
        an = 2 * math.pi * k / 4 + m.u(-0.3, 0.3)
        c = rama(m, b, r * 0.62, an, h * 0.5, 0.08, TRONCO_OSC)
        tops.append(c)
    cx = sum(c[0] for c in tops) / 4; cy = sum(c[1] for c in tops) / 4; cz = max(c[2] for c in tops)
    capa_plana(m, cx, cy, cz + 0.08, r * 1.25, tinte, 0.2, 1.0, 0.1)
    for c in tops:
        capa_plana(m, c[0] * 1.25, c[1] * 1.25, cz - 0.04 + m.u(-0.03, 0.03), r * 0.5, claro(tinte, m.u(0.88, 1.08)), 0.18, 0.8, 0.07)


def muro_seco(m, L=4.0, tinte=(0.58, 0.57, 0.53)):
    """Muro de piedra seca (Avalorn, el camino a Caerwyn): piedras apiladas, a tizones, con musgo y hierba al pie."""
    n = int(L / 0.28)
    for fila in range(3):
        for k in range(n):
            x = -L / 2 + (k + 0.5 + 0.5 * (fila % 2)) * L / n
            if x > L / 2: continue
            penasco(m, x, m.u(-0.04, 0.04), fila * 0.16 - 0.02, 0.16, ("Roca", claro(tinte, m.u(0.82, 1.08))), 0.8, 1.0, 5,
                    MUSGO if fila == 2 else None, 10, 6, hundir=0.1)
    for k in range(int(L * 2)):
        mata_hierba(m, 0.2, 14, 0.28, (0.34, 0.46, 0.2), 0.15, m.u(-L / 2, L / 2), m.u(-0.25, 0.25) + (0.22 if k % 2 else -0.22))


def granado_(m):
    frondoso(m, 1.8, 0.75, (0.26, 0.42, 0.16), TRONCO, 4)
    for k in range(11):
        a = m.u(0, 6.28); d = m.u(0.55, 0.8)
        x, y, z = math.cos(a) * d, math.sin(a) * d, 1.35 + m.u(-0.35, 0.3)
        m.esfera(x, y, z, 0.065, ("Liso", claro((0.78, 0.14, 0.12), m.u(0.85, 1.1))), 9, 6)
        m.cono(x, y, z + 0.055, 0.025, 0.035, ("Liso", (0.55, 0.12, 0.1)), 6)


def v(fn, *a, **k): return lambda m: fn(m, *a, **k)

ROCA_GRIS = ("Roca", (0.55, 0.55, 0.53))
ROCA_GRANITO = ("Roca", (0.50, 0.49, 0.50))
ROCA_CALIZA = ("Roca", (0.76, 0.74, 0.68))
ROCA_ARENISCA = ("Roca", (0.80, 0.62, 0.42))
ROCA_OCRE = ("Roca", (0.74, 0.58, 0.44))

PIEZAS = {
    "celta": {
        "Arbol_roble_1": v(frondoso, 2.7, 1.05, (0.24, 0.40, 0.17)),
        "Arbol_roble_2": v(frondoso, 3.1, 1.2, (0.22, 0.38, 0.16)),
        "Arbol_haya_1": v(frondoso, 3.3, 0.95, (0.30, 0.44, 0.18), ("Madera", (0.5, 0.48, 0.44)), 5, 0.9, 1.1),
        "Arbol_pino_1": v(conifera, 3.4, 0.85, (0.14, 0.28, 0.18)),
        "Arbol_pino_2": v(conifera, 2.6, 0.75, (0.15, 0.30, 0.18), 4),
        "Arbol_abedul_1": v(abedul, 2.8, 0.6, (0.40, 0.55, 0.22)),
        "Mata_1": v(matorral, 0.55, (0.26, 0.40, 0.17)),
        "Mata_2": v(matorral, 0.4, (0.30, 0.44, 0.18), [(0.95, 0.85, 0.3)], 2),
        "Mata_brezo": v(matorral, 0.5, (0.32, 0.36, 0.2), [(0.62, 0.38, 0.62), (0.72, 0.48, 0.7)], 3, 0.5),
        "Flores_1": v(flores_prado, [(0.95, 0.9, 0.4), (0.95, 0.95, 0.95), (0.85, 0.35, 0.4)]),
        "Flores_2": v(flores_prado, [(0.55, 0.45, 0.85), (0.95, 0.95, 0.95)]),
        "Juncos_1": v(juncos),
        "Roca_1": v(peñas, 0.7, ROCA_GRIS, 2, MUSGO),
        "Roca_2": v(peñas, 1.2, ROCA_GRIS, 4, MUSGO),
        "Roca_3": v(peñas, 1.9, ROCA_GRIS, 3, MUSGO, 0.85, 8),
        "Hierba_1": v(hierba, 0.35, 54, 0.34, (0.32, 0.46, 0.19)),
        "Hierba_2": v(hierba, 0.45, 64, 0.48, (0.36, 0.48, 0.20), 0.15, 3),
        "Tocon_1": v(tocon),
        "Muro_1": v(muro_seco, 4.0),
        "Puente_1": v(puente_piedra, 5.6),
        "Monumento_circulo": v(circulo_piedras, 1.8),
        "Colina_1": v(colina, 9, 2.4, (0.32, 0.45, 0.21)),
        "Colina_2": v(colina, 12, 3.4, (0.30, 0.43, 0.20)),
        "Acantilado_1": v(acantilado, 12, 3.6, (0.93, 0.92, 0.87)),
        "Rebano_ovejas": v(rebano, 6, False),
        "Monte_1": v(monte, 30, 26, (0.48, 0.49, 0.52), 0.6),
        "Monte_2": v(monte, 38, 22, (0.46, 0.47, 0.50), 0.7, (0.27, 0.36, 0.18), 4),
        "Monte_3": v(monte, 26, 15, (0.44, 0.45, 0.46), None, (0.28, 0.38, 0.18), 2),
    },
    "nordico": {
        "Arbol_abeto_1": v(conifera, 3.6, 0.9, (0.11, 0.24, 0.17), 6),
        "Arbol_abeto_2": v(conifera, 2.8, 0.8, (0.12, 0.25, 0.17), 5),
        "Arbol_abeto_3": v(conifera, 4.2, 1.0, (0.10, 0.22, 0.16), 6),
        "Arbol_abetonieve_1": v(conifera, 3.2, 0.85, (0.12, 0.24, 0.18), 5, True),
        "Arbol_abedul_1": v(abedul, 3.0, 0.62, (0.82, 0.60, 0.16)),
        "Arbol_abedul_2": v(abedul, 2.6, 0.58, (0.86, 0.46, 0.14)),
        "Arbol_abedul_3": v(abedul, 3.2, 0.64, (0.58, 0.58, 0.2)),
        "Mata_1": v(matorral, 0.5, (0.28, 0.36, 0.18)),
        "Mata_otono": v(matorral, 0.5, (0.62, 0.30, 0.12), None, 3),
        "Mata_brezo": v(matorral, 0.5, (0.32, 0.34, 0.22), [(0.6, 0.4, 0.6)], 3, 0.5),
        "Flores_1": v(flores_prado, [(0.9, 0.9, 0.95), (0.6, 0.65, 0.9)], 0.5, 10),
        "Roca_1": v(peñas, 0.8, ROCA_GRANITO, 2, ("Hierba", (0.30, 0.37, 0.18))),
        "Roca_2": v(peñas, 1.4, ROCA_GRANITO, 4, ("Hierba", (0.30, 0.37, 0.18))),
        "Roca_3": v(peñas, 2.2, ROCA_GRANITO, 3, NIEVE, 0.9, 8),
        "Hierba_1": v(hierba, 0.35, 54, 0.34, (0.34, 0.42, 0.20), 0.25),
        "Hierba_2": v(hierba, 0.45, 64, 0.46, (0.40, 0.42, 0.20), 0.45, 3),
        "Tocon_1": v(tocon, 0.24),
        "Piedra_runica": v(piedra_runica, 1.5),
        "Pajar_1": v(pajar, 0.6),
        "Cerca_1": v(cerca, 4.0),
        "Rebano_ovejas": v(rebano, 6, False, 1.5, (0.86, 0.84, 0.76)),
        "Rebano_vacas": v(rebano, 4, True, 1.6, (0.86, 0.84, 0.76), (0.55, 0.30, 0.16), True),
        "Colina_1": v(colina, 10, 3.0, (0.30, 0.40, 0.21)),
        "Colina_2": v(colina, 14, 4.2, (0.28, 0.38, 0.20)),
        "Monte_1": v(monte, 34, 32, (0.45, 0.46, 0.50), 0.45),
        "Monte_2": v(monte, 40, 26, (0.44, 0.45, 0.48), 0.5, (0.26, 0.34, 0.2), 4),
        "Monte_3": v(monte, 28, 20, (0.43, 0.44, 0.46), 0.55, (0.26, 0.34, 0.2), 2),
    },
    "persa": {
        "Arbol_cipres_1": v(cipres, 3.4, 0.34),
        "Arbol_cipres_2": v(cipres, 2.7, 0.3),
        "Arbol_chinar_1": v(chinar),
        "Arbol_granado_1": v(granado_),
        "Arbol_almendro_1": v(frondoso, 2.0, 0.85, (0.92, 0.80, 0.84), TRONCO_OSC, 5, 1.0, 0.9),
        "Mata_1": v(matorral, 0.45, (0.42, 0.46, 0.26), None, 3, 0.55),
        "Mata_rosal": v(matorral, 0.45, (0.24, 0.40, 0.17), [(0.86, 0.2, 0.32), (0.95, 0.55, 0.6), (0.96, 0.9, 0.9)], 3),
        "Flores_1": v(flores_prado, [(0.92, 0.3, 0.3), (0.95, 0.75, 0.3)]),
        "Roca_1": v(peñas, 0.7, ROCA_OCRE, 2, POLVO),
        "Roca_2": v(peñas, 1.3, ROCA_OCRE, 4, POLVO, 0.6, 6, True),
        "Hierba_1": v(hierba, 0.32, 43, 0.3, (0.42, 0.48, 0.24), 0.35),
        "Hierba_2": v(hierba, 0.4, 54, 0.4, (0.46, 0.50, 0.26), 0.5, 2),
        "Terraza_1": v(terraza, 7.0),
        "Colina_1": v(colina, 10, 2.6, (0.66, 0.54, 0.38)),
        "Colina_2": v(colina, 13, 3.6, (0.62, 0.50, 0.36)),
        "Monte_1": v(monte, 34, 34, (0.62, 0.52, 0.44), 0.62, (0.52, 0.48, 0.30)),
        "Monte_2": v(monte, 42, 28, (0.60, 0.50, 0.42), 0.7, (0.52, 0.48, 0.30), 4),
        "Monte_3": v(monte, 28, 18, (0.64, 0.54, 0.44), None, (0.52, 0.48, 0.30), 2),
    },
    "nilotico": {
        "Arbol_palmera_1": v(palmera_grande, 3.2, 9),
        "Arbol_palmera_2": v(palmera_grande, 2.6, 8),
        "Arbol_palmera_3": v(palmera_grande, 3.8, 10),
        "Arbol_acacia_1": v(acacia),
        "Arbol_sicomoro_1": v(frondoso, 2.6, 1.1, (0.30, 0.44, 0.18), TRONCO, 5, 1.1, 0.8),
        "Mata_1": v(matorral, 0.45, (0.50, 0.52, 0.28), None, 3, 0.55),
        "Juncos_papiro": v(papiral, 5),
        "Juncos_1": v(juncos, 16, 0.9, 0.5, (0.45, 0.55, 0.24)),
        "Roca_1": v(peñas, 0.7, ROCA_ARENISCA, 2, POLVO),
        "Roca_2": v(peñas, 1.3, ROCA_ARENISCA, 4, POLVO, 0.55, 6, True),
        "Hierba_1": v(hierba, 0.3, 39, 0.32, (0.48, 0.50, 0.26), 0.55),
        "Hierba_2": v(hierba, 0.4, 50, 0.5, (0.44, 0.52, 0.24), 0.3, 2),
        "Monumento_piramide": v(piramide, 10, 6.6),
        "Monumento_obelisco": v(obelisco, 0, 0, 3.6),
        "Barca_faluca": v(faluca, 2.6),
        "Shaduf_1": v(shaduf),
        "Duna_1": v(duna, 16, 7, 2.2),
        "Duna_2": v(duna, 24, 9, 3.4),
        "Monte_mesa": v(mesa, 11, 8),
        "Monte_1": v(monte, 36, 14, (0.78, 0.60, 0.42), None, (0.86, 0.72, 0.5), 3, 10, 26, 1.8),
        "Monte_2": v(monte, 44, 18, (0.74, 0.56, 0.40), None, (0.86, 0.72, 0.5), 4, 10, 26, 1.8),
    },
    "imperial": {
        "Arbol_cipres_1": v(cipres, 3.4, 0.34),
        "Arbol_cipres_2": v(cipres, 2.6, 0.28),
        "Arbol_pinonero_1": v(pinonero, 3.4, 1.3),
        "Arbol_pinonero_2": v(pinonero, 2.9, 1.1),
        "Arbol_olivo_1": v(olivo, 2.0, 0.95),
        "Arbol_olivo_2": v(olivo, 1.7, 0.85),
        "Arbol_encina_1": v(frondoso, 2.6, 1.0, (0.22, 0.34, 0.16), TRONCO_OSC, 6, 1.0, 0.8),
        "Mata_1": v(matorral, 0.45, (0.30, 0.40, 0.20)),
        "Mata_lavanda": v(matorral, 0.4, (0.38, 0.44, 0.30), [(0.55, 0.45, 0.78), (0.62, 0.52, 0.82)], 3, 0.6),
        "Flores_1": v(flores_prado, [(0.95, 0.85, 0.3), (0.9, 0.3, 0.3), (0.95, 0.95, 0.95)]),
        "Roca_1": v(peñas, 0.7, ROCA_CALIZA, 2, ("Hierba", (0.40, 0.46, 0.22))),
        "Roca_2": v(peñas, 1.3, ("Roca", (0.64, 0.62, 0.57)), 4, ("Hierba", (0.40, 0.46, 0.22))),
        "Roca_3": v(peñas, 1.9, ROCA_CALIZA, 3, ("Hierba", (0.40, 0.46, 0.22)), 0.8, 8),
        "Hierba_1": v(hierba, 0.35, 50, 0.34, (0.38, 0.48, 0.21), 0.2),
        "Hierba_2": v(hierba, 0.45, 61, 0.46, (0.44, 0.50, 0.24), 0.4, 3),
        "Acueducto_1": v(acueducto, 6.0, 3.6),
        "Vina_1": v(vina, 4, 3.0),
        "Miliario_1": v(miliario),
        "Colina_1": v(colina, 10, 2.6, (0.40, 0.48, 0.24)),
        "Colina_2": v(colina, 13, 3.6, (0.38, 0.46, 0.23)),
        "Acantilado_1": v(acantilado, 12, 3.2, (0.66, 0.62, 0.56), (0.40, 0.48, 0.24)),
        "Monte_1": v(monte, 34, 24, (0.56, 0.54, 0.50), 0.8, (0.36, 0.44, 0.22)),
        "Monte_2": v(monte, 40, 18, (0.54, 0.52, 0.48), None, (0.36, 0.44, 0.22), 4),
        "Monte_3": v(monte, 26, 14, (0.58, 0.55, 0.50), None, (0.36, 0.44, 0.22), 2),
    },
}
