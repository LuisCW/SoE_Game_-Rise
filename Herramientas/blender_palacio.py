# -*- coding: utf-8 -*-
"""
El Palacio Imperial (el «centro» del Imperio, el ayuntamiento de Clash) modelado por código en Blender, con una
versión para cada uno de sus 7 niveles: cada nivel añade algo que se ve (escalinata, alas, cúpula, columnata,
pabellones, fuentes, braseros, oro…), como el ayuntamiento de Clash.

    blender --background --python Herramientas/blender_palacio.py -- <salida.fbx> [<carpeta_renders>] [<archivo.blend>]

Escala del juego: 1 unidad = 1 casilla; el edificio ocupa 4×4 casillas (la huella útil es de 3,7).
Ejes: X a la derecha, Y hacia el fondo, Z arriba; la fachada mira a −Y (hacia la cámara del juego).
Por cada nivel n se exportan tres objetos: Palacio_n (el modelo), Huella_n (un cuadrado de 3,8 en el suelo, para que el
juego sepa dónde está el centro y a qué escala ponerlo) y Frente_n (un cubito delante, para saber hacia dónde mira).

Canon: Varenna es de mármol blanco con cúpulas y columnatas; el emblema de la Casa Valen (la casa reinante) es el sol
dorado; las legiones visten negro y oro. Cómo crece el palacio de un nivel a otro es propuesta.
"""
import bpy, math, os, sys, random
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_comun import Malla, material

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA_FBX = argv[0] if len(argv) > 0 else None
RENDERS = argv[1] if len(argv) > 1 else None
BLEND = argv[2] if len(argv) > 2 else None
random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene

P = "Palacio"
MAT = {
    "Marmol":  material(P, "Marmol", (0.86, 0.84, 0.80), 0.35),
    "Marmol2": material(P, "Marmol2", (0.70, 0.67, 0.61), 0.5),
    "Estuco":  material(P, "Estuco", (0.80, 0.72, 0.58), 0.8),
    "Teja":    material(P, "Teja", (0.55, 0.36, 0.10), 0.6),
    "Plomo":   material(P, "Plomo", (0.42, 0.45, 0.48), 0.45, 0.6),
    "Oro":     material(P, "Oro", (0.95, 0.70, 0.22), 0.25, 1.0),
    "Bronce":  material(P, "Bronce", (0.45, 0.30, 0.15), 0.35, 1.0),
    "Negro":   material(P, "Negro", (0.03, 0.03, 0.035), 0.55),
    "Madera":  material(P, "Madera", (0.33, 0.21, 0.12), 0.8),
    "Losas":   material(P, "Losas", (0.72, 0.68, 0.60), 0.8),
    "Hierba":  material(P, "Hierba", (0.24, 0.38, 0.12), 0.95),
    "Cipres":  material(P, "Cipres", (0.08, 0.18, 0.07), 0.9),
    "Agua":    material(P, "Agua", (0.10, 0.30, 0.42), 0.08),
    "Fuego":   material(P, "Fuego", (1.0, 0.45, 0.08), 0.5, 0.0, emision=(1.0, 0.42, 0.06)),
}


def M(nombre): return Malla(nombre, MAT)


# ───────────────────────── piezas ─────────────────────────

def disco_v(m, c, r, grosor, mat, seg=20):
    """Disco vertical que mira a −Y (un medallón en una fachada o en un estandarte)."""
    x, y, z = c
    a = [m.punto((x + r * math.cos(2 * math.pi * i / seg), y - grosor / 2, z + r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    b = [m.punto((x + r * math.cos(2 * math.pi * i / seg), y + grosor / 2, z + r * math.sin(2 * math.pi * i / seg))) for i in range(seg)]
    m.cara(a, mat); m.cara(list(reversed(b)), mat)
    for i in range(seg):
        j = (i + 1) % seg
        m.cara([a[i], b[i], b[j], a[j]], mat, True)


def sol(m, c, r, mat="Oro", rayos=12):
    """El sol dorado de la Casa Valen: un disco con rayos, en un plano que mira a −Y."""
    x, y, z = c
    disco_v(m, (x, y, z), r, r * 0.25, mat)
    for k in range(rayos):
        a = 2 * math.pi * k / rayos
        largo = r * (0.75 if k % 2 else 0.5)
        ca, sa = math.cos(a), math.sin(a)
        ancho = r * 0.22
        pts = [(x + ca * r * 0.9 - sa * ancho, z + sa * r * 0.9 + ca * ancho), (x + ca * r * 0.9 + sa * ancho, z + sa * r * 0.9 - ca * ancho),
               (x + ca * (r + largo), z + sa * (r + largo))]
        f = [m.punto((px, y - r * 0.05, pz)) for px, pz in pts]
        b = [m.punto((px, y + r * 0.05, pz)) for px, pz in pts]
        m.cara(f, mat); m.cara(list(reversed(b)), mat)
        for i in range(3):
            j = (i + 1) % 3
            m.cara([f[i], b[i], b[j], f[j]], mat)


def fronton(m, x0, y0, x1, y1, z, h, techo, frente="Marmol"):
    """Tejado a dos aguas con la cumbrera de delante atrás y el frontón triangular mirando a −Y (cerrado por abajo)."""
    xm = (x0 + x1) / 2
    p = [m.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (xm, y0, z + h), (xm, y1, z + h)]]
    m.cara([p[3], p[0], p[4], p[5]], techo); m.cara([p[1], p[2], p[5], p[4]], techo)
    m.cara([p[0], p[1], p[4]], frente); m.cara([p[2], p[3], p[5]], frente)
    m.cara([p[3], p[2], p[1], p[0]], frente)


def cuatro_aguas(m, x0, y0, x1, y1, z, h, mat):
    m.tejado_cuatro_aguas(x0, y0, x1, y1, z, h, mat)
    p = [m.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]]
    m.cara([p[3], p[2], p[1], p[0]], mat)


def estandarte(m, x, y, z, alto, ancho=0.3, sol_oro=True):
    m.cilindro((x, y, z), 0.05, 0.08, "Marmol2", 8)
    m.cilindro((x, y, z + 0.08), 0.018, alto, "Bronce", 6)
    m.caja((x, y - 0.02, z + alto - 0.04), (ancho + 0.08, 0.018, 0.018), "Bronce")
    largo = alto * 0.42
    m.caja((x, y - 0.03, z + alto - 0.05 - largo), (ancho, 0.012, largo), "Negro")
    # la punta en cola de golondrina
    for sx in (-1, 1):
        m.caja((x + sx * ancho * 0.3, y - 0.03, z + alto - 0.05 - largo - 0.06), (ancho * 0.4, 0.012, 0.06), "Negro")
    if sol_oro: sol(m, (x, y - 0.045, z + alto - 0.05 - largo * 0.45), ancho * 0.2)
    m.esfera((x, y, z + alto + 0.1), 0.035, "Oro", 8, 6)
    m.cono((x, y, z + alto + 0.12), 0.02, 0.07, "Oro", 6)


def cipres(m, x, y, z, h=None):
    h = h or random.uniform(0.75, 1.0)
    m.cilindro((x, y, z), 0.025, 0.1, "Madera", 6)
    m.cilindro((x, y, z + 0.08), 0.09, h * 0.35, "Cipres", 8, r2=0.11, tapa=False)
    m.cono((x, y, z + 0.08 + h * 0.35), 0.11, h * 0.65, "Cipres", 8)


def estatua(m, x, y, z, alto=0.42, mat="Marmol", brazo=True):
    m.caja((x, y, z), (0.16, 0.16, 0.14), "Marmol2")
    m.caja((x, y, z + 0.14), (0.19, 0.19, 0.025), "Marmol")
    zb = z + 0.165
    m.cilindro((x, y, zb), 0.05, alto * 0.62, mat, 10, r2=0.035)
    m.esfera((x, y, zb + alto * 0.72), 0.03, mat, 10, 6)
    if brazo: m.cilindro((x + 0.04, y, zb + alto * 0.5), 0.011, alto * 0.42, mat, 6, r2=0.009)


def brasero(m, x, y, z):
    m.cilindro((x, y, z), 0.05, 0.04, "Bronce", 10)
    m.cilindro((x, y, z + 0.04), 0.015, 0.22, "Bronce", 6)
    m.cilindro((x, y, z + 0.26), 0.03, 0.06, "Bronce", 10, r2=0.08)
    m.cono((x, y, z + 0.31), 0.06, 0.14, "Fuego", 8)
    m.cono((x + 0.02, y - 0.01, z + 0.31), 0.035, 0.2, "Fuego", 6)


def fuente(m, x, y, z, r=0.28):
    m.cilindro((x, y, z), r, 0.07, "Marmol", 20)
    m.cilindro((x, y, z + 0.055), r * 0.86, 0.02, "Agua", 20, suave=False)
    m.cilindro((x, y, z + 0.07), 0.035, 0.14, "Marmol", 10)
    m.cilindro((x, y, z + 0.2), 0.04, 0.03, "Marmol", 12, r2=0.11)
    m.esfera((x, y, z + 0.24), 0.03, "Oro", 8, 6)


def columnas(m, xs, y, z, alto, r, capitel):
    for x in xs: m.columna((x, y, z), alto, r, "Marmol", capitel)


def repartir(x0, x1, n): return [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]


def cupula(m, x, y, z, r, mat, oro_linterna=False, columnas_tambor=False, nervios=False):
    """Tambor, cúpula semiesférica, linterna y remate."""
    m.cilindro((x, y, z), r * 1.1, r * 0.08, "Marmol2", 28)
    m.cilindro((x, y, z + r * 0.08), r * 1.02, r * 0.5, "Marmol", 28)
    if columnas_tambor:
        for k in range(16):
            a = 2 * math.pi * k / 16
            m.cilindro((x + math.cos(a) * r * 1.07, y + math.sin(a) * r * 1.07, z + r * 0.08), r * 0.045, r * 0.5, "Marmol", 8)
    m.cilindro((x, y, z + r * 0.58), r * 1.12, r * 0.06, "Marmol2", 28)
    m.esfera((x, y, z + r * 0.64), r, mat, 28, 14, media=True)
    if nervios:
        # nervios: tiras curvas que siguen la cúpula, un poco por fuera, del tambor a la linterna
        zc, an = z + r * 0.64, r * 0.035
        for k in range(12):
            a = 2 * math.pi * k / 12
            ca, sa = math.cos(a), math.sin(a)
            tx, ty = -sa, ca
            filas = []
            for t in range(9):
                th = (math.pi / 2) * 0.86 * t / 8
                fila = []
                for rr, lado in ((1.0, -1), (1.0, 1), (1.045, 1), (1.045, -1)):
                    rad = r * rr
                    px = x + ca * rad * math.cos(th) + tx * an * lado
                    py = y + sa * rad * math.cos(th) + ty * an * lado
                    fila.append(m.punto((px, py, zc + rad * math.sin(th))))
                filas.append(fila)
            for t in range(8):
                A, B = filas[t], filas[t + 1]
                for i in range(4):
                    j = (i + 1) % 4
                    m.cara([A[i], A[j], B[j], B[i]], "Oro")
    zl = z + r * 1.6
    lm = "Oro" if oro_linterna else "Marmol"
    m.cilindro((x, y, zl - 0.02), r * 0.24, r * 0.3, lm, 12)
    m.esfera((x, y, zl + r * 0.28), r * 0.24, lm, 12, 8, media=True)
    m.cilindro((x, y, zl + r * 0.5), r * 0.03, r * 0.22, "Oro", 6)
    m.esfera((x, y, zl + r * 0.76), r * 0.07, "Oro", 10, 6)


def templo(m, W, yf, D, z, H, ncol, r, muro, capitel, techo, hroof, sol_fronton=False, acroteras=False, friso_negro=False, rotonda=False):
    """El cuerpo principal: la nave (cella) con su pórtico de columnas y el frontón."""
    yb = yf + D
    pd = max(0.38, D * 0.26)
    m.caja((0, (yf + pd + yb) / 2, z), (W - 0.18, D - pd, H), muro)
    # puerta con su marco
    m.caja((0, yf + pd - 0.02, z), (W * 0.24, 0.05, H * 0.68), "Marmol2")
    m.caja((0, yf + pd - 0.035, z), (W * 0.17, 0.04, H * 0.6), "Madera" if not friso_negro else "Bronce")
    # ventanas altas en los lados
    for sx in (-1, 1):
        for k in range(3):
            yy = yf + pd + (D - pd) * (k + 1) / 4
            m.caja((sx * (W / 2 - 0.09), yy, z + H * 0.55), (0.03, 0.1, H * 0.25), "Negro")
    columnas(m, repartir(-W / 2 + 0.1, W / 2 - 0.1, ncol), yf + 0.1, z, H, r, capitel)
    # columnas de los lados del pórtico
    for sx in (-1, 1): m.columna((sx * (W / 2 - 0.1), yf + pd * 0.6, z), H, r, "Marmol", capitel)
    # entablamento y cornisa
    m.caja((0, (yf + yb) / 2, z + H), (W + 0.02, D + 0.02, 0.09), "Marmol")
    if friso_negro: m.caja((0, (yf + yb) / 2, z + H + 0.025), (W + 0.04, D + 0.04, 0.04), "Negro")
    m.caja((0, (yf + yb) / 2, z + H + 0.09), (W + 0.1, D + 0.1, 0.035), "Marmol2")
    zt = z + H + 0.125
    if rotonda:
        # el frontón cubre solo el pórtico; detrás, una azotea con pretil sobre la que se alza la cúpula
        yr = yf + pd + 0.3
        fronton(m, -W / 2 - 0.05, yf - 0.05, W / 2 + 0.05, yr, zt, hroof, techo)
        m.caja((0, (yr + yb) / 2, zt), (W - 0.02, yb - yr, 0.05), "Losas")
        for sx in (-1, 1): m.caja((sx * (W / 2 - 0.02), (yr + yb) / 2 + 0.02, zt), (0.06, yb - yr + 0.06, 0.13), "Marmol")
        m.caja((0, yb + 0.02, zt), (W + 0.02, 0.06, 0.13), "Marmol")
        for sx in (-1, 1):
            for k in range(4):
                yy = yr + (yb - yr) * (k + 0.5) / 4
                m.caja((sx * (W / 2 - 0.02), yy, zt + 0.13), (0.07, 0.07, 0.03), "Marmol2")
    else:
        fronton(m, -W / 2 - 0.05, yf - 0.05, W / 2 + 0.05, yb + 0.05, zt, hroof, techo)
    # el tímpano un poco hundido, con su marco
    if sol_fronton: sol(m, (0, yf - 0.07, zt + hroof * 0.36), hroof * 0.24)
    if acroteras:
        m.cono((0, yf - 0.03, zt + hroof), 0.05, 0.12, "Oro", 8)
        for sx in (-1, 1): m.cono((sx * (W / 2 + 0.02), yf - 0.03, zt), 0.04, 0.09, "Oro", 8)
    return yb, zt


def podio(m, ancho, fondo, alto, yc, escalones, mat="Marmol2", borde_oro=False):
    """Plataforma con escalinata delantera. Devuelve la y del borde delantero."""
    m.caja((0, yc, 0), (ancho, fondo, alto), mat)
    m.caja((0, yc, alto), (ancho + 0.04, fondo + 0.04, 0.025), "Marmol")
    if borde_oro: m.caja((0, yc, alto * 0.45), (ancho + 0.012, fondo + 0.012, 0.03), "Oro")
    yfrente = yc - fondo / 2
    if escalones:
        anch = min(ancho * 0.45, 1.5)
        m.escalera(-anch / 2, anch / 2, yfrente - escalones * 0.07, yfrente, 0, alto, "Marmol", escalones, hacia_y=True)
        for sx in (-1, 1): m.caja((sx * (anch / 2 + 0.06), yfrente - escalones * 0.035, 0), (0.1, escalones * 0.07, alto + 0.03), mat)
    return yfrente


def ala(m, x, y0, y1, z, ancho, alto, techo, columnas_frente=0, capitel="Marmol"):
    """Ala lateral: cuerpo con tejado a cuatro aguas y, si se pide, una galería de columnas delante."""
    m.caja((x, (y0 + y1) / 2, z), (ancho, y1 - y0, alto), "Marmol")
    m.caja((x, (y0 + y1) / 2, z + alto), (ancho + 0.06, y1 - y0 + 0.06, 0.04), "Marmol2")
    cuatro_aguas(m, x - ancho / 2 - 0.04, y0 - 0.04, x + ancho / 2 + 0.04, y1 + 0.04, z + alto + 0.04, 0.22, techo)
    for k in range(3):
        yy = y0 + (y1 - y0) * (k + 0.5) / 3
        sx = 1 if x > 0 else -1
        m.caja((x + sx * ancho / 2, yy, z + alto * 0.35), (0.02, 0.1, alto * 0.35), "Negro")
    if columnas_frente:
        columnas(m, repartir(x - ancho / 2 + 0.06, x + ancho / 2 - 0.06, columnas_frente), y0 - 0.1, z, alto, 0.035, capitel)
        m.caja((x, y0 - 0.06, z + alto), (ancho + 0.04, 0.16, 0.04), "Marmol")


def pabellon(m, x, y, z, lado, alto, cupula_mat):
    m.caja((x, y, z), (lado, lado, alto), "Marmol")
    m.caja((x, y, z + alto), (lado + 0.06, lado + 0.06, 0.04), "Marmol2")
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cilindro((x + sx * lado / 2, y + sy * lado / 2, z), 0.03, alto, "Marmol", 8)
    m.caja((x, y - lado / 2 - 0.005, z + alto * 0.45), (lado * 0.3, 0.02, alto * 0.35), "Negro")
    m.cilindro((x, y, z + alto + 0.04), lado * 0.36, 0.08, "Marmol", 16)
    m.esfera((x, y, z + alto + 0.12), lado * 0.34, cupula_mat, 16, 10, media=True)
    m.esfera((x, y, z + alto + 0.12 + lado * 0.36), 0.03, "Oro", 8, 6)


# ───────────────────────── los siete niveles ─────────────────────────

def nivel(n):
    m = M("Palacio_%d" % n)
    if n == 1:
        # la casa del pretor: un templete de estuco con cuatro columnas
        yf = podio(m, 2.7, 2.5, 0.12, 0.1, 2)
        m.caja((0, 0.1, 0.145), (2.6, 2.4, 0.005), "Losas")
        templo(m, 1.7, yf + 0.25, 1.9, 0.145, 0.72, 4, 0.05, "Estuco", "Marmol", "Teja", 0.34)
        estandarte(m, -1.2, yf + 0.2, 0.145, 1.15)
        for (x, y) in ((1.05, -0.95), (1.18, -0.75)): m.caja((x, y, 0.145), (0.16, 0.16, 0.14), "Madera")
        m.cilindro((1.2, -1.08, 0.145), 0.07, 0.16, "Madera", 10)
        cipres(m, 1.2, 1.0, 0.145); cipres(m, -1.2, 1.0, 0.145, 0.8)
    elif n == 2:
        yf = podio(m, 3.0, 2.8, 0.2, 0.15, 3)
        m.caja((0, 0.15, 0.225), (2.9, 2.7, 0.005), "Losas")
        templo(m, 2.0, yf + 0.25, 2.15, 0.225, 0.82, 6, 0.055, "Marmol", "Marmol", "Teja", 0.38, acroteras=True)
        for sx in (-1, 1): estandarte(m, sx * 1.3, yf + 0.18, 0.225, 1.3)
        for sx in (-1, 1): cipres(m, sx * 1.3, 1.25, 0.225)
    elif n == 3:
        yf = podio(m, 3.3, 3.1, 0.26, 0.15, 4)
        m.caja((0, 0.15, 0.285), (3.2, 3.0, 0.005), "Losas")
        yb, zt = templo(m, 1.9, yf + 0.3, 2.25, 0.285, 0.9, 6, 0.055, "Marmol", "Marmol", "Teja", 0.36, acroteras=True, rotonda=True)
        for sx in (-1, 1): ala(m, sx * 1.27, yf + 0.55, yb - 0.1, 0.285, 0.6, 0.6, "Teja")
        cupula(m, 0, (yf + 0.3 + max(0.38, 2.25 * 0.26) + 0.3 + yb) / 2, zt + 0.04, 0.46, "Plomo")
        for sx in (-1, 1): estandarte(m, sx * 1.45, yf + 0.2, 0.285, 1.4)
    elif n == 4:
        yf = podio(m, 3.5, 3.3, 0.3, 0.12, 4)
        m.caja((0, 0.12, 0.325), (3.4, 3.2, 0.005), "Losas")
        yb, zt = templo(m, 2.0, yf + 0.32, 2.35, 0.325, 0.98, 6, 0.058, "Marmol", "Marmol", "Teja", 0.38, acroteras=True, rotonda=True)
        for sx in (-1, 1):
            ala(m, sx * 1.36, yf + 0.5, yb - 0.1, 0.325, 0.62, 0.66, "Teja", columnas_frente=3)
            estatua(m, sx * 0.62, yf - 0.24, 0.0, 0.4)
        cupula(m, 0, (yf + 0.32 + max(0.38, 2.35 * 0.26) + 0.3 + yb) / 2, zt + 0.04, 0.54, "Plomo", columnas_tambor=True)
        for sx in (-1, 1):
            estandarte(m, sx * 1.55, yf + 0.15, 0.325, 1.45)
            estandarte(m, sx * 1.55, yb + 0.05, 0.325, 1.3)
    else:
        # 5, 6 y 7: el palacio en dos terrazas, con pabellones en las esquinas de atrás
        oro = n >= 6
        cap = "Oro" if oro else "Marmol"
        zb = 0.18
        m.caja((0, 0.12, 0), (3.72, 3.5, zb), "Marmol2")
        m.caja((0, 0.12, zb), (3.76, 3.54, 0.02), "Marmol")
        yf = podio_alto = None
        # escalinata baja ancha
        m.escalera(-0.8, 0.8, -1.63 - 0.2, -1.63, 0, zb, "Marmol", 3, hacia_y=True)
        m.caja((0, 0.12, zb + 0.02), (3.66, 3.44, 0.005), "Losas")
        # terraza alta
        z2 = zb + 0.02 + 0.2
        m.caja((0, 0.3, zb + 0.02), (3.0, 2.85, 0.2), "Marmol2")
        m.caja((0, 0.3, z2), (3.04, 2.89, 0.02), "Marmol")
        if n == 7: m.caja((0, 0.3, zb + 0.1), (3.012, 2.862, 0.03), "Oro")
        yf2 = 0.3 - 2.85 / 2
        m.escalera(-0.55, 0.55, yf2 - 0.28, yf2, zb + 0.02, z2, "Marmol", 4, hacia_y=True)
        z2 += 0.02
        H = 1.0 + 0.06 * (n - 5)
        W = 2.0 + 0.05 * (n - 5)
        yb, zt = templo(m, W, yf2 + 0.3, 2.3, z2, H, 6 if n < 7 else 8, 0.06, "Marmol", cap, "Teja", 0.4,
                        sol_fronton=n >= 6, acroteras=True, friso_negro=n == 7, rotonda=True)
        for sx in (-1, 1):
            ala(m, sx * 1.22, yf2 + 0.55, yb - 0.45, z2, 0.5, 0.75 + 0.05 * (n - 5), "Teja", columnas_frente=3, capitel=cap)
            pabellon(m, sx * 1.25, yb - 0.12, z2, 0.5, 0.95 + 0.06 * (n - 5), "Oro" if oro else "Plomo")
        rc = 0.6 + 0.06 * (n - 5)
        cupula(m, 0, (yf2 + 0.3 + max(0.38, 2.3 * 0.26) + 0.3 + yb) / 2, zt + 0.04, rc, "Oro" if oro else "Plomo", oro_linterna=n >= 5, columnas_tambor=True, nervios=n == 7)
        # la explanada de abajo: fuentes, estatuas, braseros y estandartes
        for sx in (-1, 1):
            fuente(m, sx * 1.35, -1.25, zb + 0.025, 0.24)
            estatua(m, sx * 0.72, yf2 - 0.2, zb + 0.025, 0.42, "Oro" if oro else "Marmol")
            estandarte(m, sx * 1.72, -1.6, zb + 0.025, 1.55 + 0.1 * (n - 5))
            estandarte(m, sx * 1.62, 1.6, z2 - 0.2, 1.4)
            if oro:
                brasero(m, sx * 0.95, -1.65, zb + 0.025)
            if n == 7:
                brasero(m, sx * 0.62, yf2 + 0.12, z2)
        if n == 7:
            # cuadriga dorada (una figura con el brazo en alto) sobre el vértice del frontón
            estatua(m, 0, yf2 + 0.3, zt + 0.4 - 0.165, 0.32, "Oro")
        if n >= 6:
            for sx in (-1, 1):
                m.caja((sx * 1.6, 0.4, zb + 0.025), (0.18, 1.5, 0.12), "Cipres")
                cipres(m, sx * 1.62, -0.7, zb + 0.025)
    return m


# ───────────────────────── construir, colocar y exportar ─────────────────────────
PASO = 5.0
objetos = []
for n in range(1, 8):
    ox = (n - 1) * PASO
    ob = nivel(n).objeto(biselar=0.008)
    h = M("Huella_%d" % n); h.caja((0, 0, 0), (3.8, 3.8, 0.004), "Losas"); hob = h.objeto()
    f = M("Frente_%d" % n); f.caja((0, -3.0, 0), (0.05, 0.05, 0.05), "Negro"); fob = f.objeto()
    for o in (ob, hob, fob): o.location.x = ox
    objetos += [ob, hob, fob]
    print("[Palacio] nivel", n, "caras", len(ob.data.polygons))

# ── escena para los renders: suelo, sol, cielo ──
suelo = M("Suelo"); suelo.caja((15, 0, -0.05), (60, 30, 0.05), "Hierba"); suelo_ob = suelo.objeto()
for n in range(1, 8):
    pl = M("Plaza_%d" % n); pl.caja(((n - 1) * PASO, 0, -0.01), (3.95, 3.95, 0.012), "Losas"); pl.objeto()
mundo = bpy.data.worlds.new("Cielo"); escena.world = mundo
mundo.use_nodes = True
mundo.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.68, 0.85, 1)
mundo.node_tree.nodes["Background"].inputs[1].default_value = 0.9
sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 4.5; sd.angle = math.radians(4); sd.color = (1.0, 0.94, 0.84)
so = bpy.data.objects.new("Sol", sd); escena.collection.objects.link(so)
so.rotation_euler = (math.radians(48), 0, math.radians(-35))


def camara(nombre, pos, mira, lente=35, orto=None):
    cd = bpy.data.cameras.new(nombre); cd.lens = lente; cd.clip_end = 500
    if orto: cd.type = "ORTHO"; cd.ortho_scale = orto
    ob = bpy.data.objects.new(nombre, cd); escena.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return ob


def renderizar():
    if not RENDERS: return
    os.makedirs(RENDERS, exist_ok=True)
    for mo in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: escena.render.engine = mo; break
        except Exception: pass
    try: escena.eevee.taa_render_samples = 32
    except Exception: pass
    try: escena.view_settings.view_transform = "AgX"; escena.view_settings.look = "AgX - Punchy"
    except Exception: pass
    escena.render.image_settings.file_format = "PNG"
    # los siete niveles en fila, vistos como en el juego (de frente y desde arriba)
    vistas = [("palacio_niveles", (15 - 7, -20, 13), (15, 0, 0.8), 34, (2400, 900), 50)]
    # cada nivel de cerca, con el ángulo de la cámara del juego (45° de lado, 50° de alto)
    for n in (1, 3, 5, 7):
        cx = (n - 1) * PASO
        vistas.append(("palacio_nivel%d" % n, (cx - 5.2, -5.2, 6.4), (cx, 0, 1.0), None, (1200, 1000), 50))
    for nombre, pos, mira, orto, (rx, ry), lente in vistas:
        escena.render.resolution_x, escena.render.resolution_y = rx, ry
        escena.camera = camara(nombre, pos, mira, lente, orto)
        escena.render.filepath = os.path.join(RENDERS, nombre + ".png")
        bpy.ops.render.render(write_still=True)
        print("[Palacio] render", nombre)


renderizar()

if BLEND:
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
if SALIDA_FBX:
    os.makedirs(os.path.dirname(SALIDA_FBX), exist_ok=True)
    for o in bpy.data.objects: o.select_set(o in objetos)
    bpy.ops.export_scene.fbx(filepath=SALIDA_FBX, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", path_mode="STRIP", embed_textures=False)
    print("[Palacio] FBX:", SALIDA_FBX)
