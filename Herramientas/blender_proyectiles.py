# -*- coding: utf-8 -*-
"""
Proyectiles, frascos de las pociones y cristales de escarcha, modelados por código con las piezas de los edificios
(blender_imperial.Pieza: una malla, un material, texturas en matriz), para que casen con todo lo demás del juego.

    blender --background --factory-startup --python Herramientas/blender_proyectiles.py -- [--salida <carpeta>] [--renders <carpeta>]

Escribe en <salida>:
  proyectiles.fbx  Flecha, FlechaLarga, FlechaRecurva, FlechaNilo, Virote, Jabalina, Piedra_1..3, PiedraNaval,
                   Olla (vasija de fuego), Cuervo + Cuervo_AlaI/Cuervo_AlaD (origen en el hombro), Hielo_1..3, Huella
  pociones.fbx     por poción <id>: Frasco_<id> (corcho, cuerdas, metal), Vidrio_<id> y Liquido_<id> (el juego les pone
                   su propio material: vidrio transparente y líquido que brilla), Huella
Unidades: 1 = una casilla. Los proyectiles miran hacia +Y (el juego: +Z, su «delante»), con el origen en su centro.
Los frascos, de pie, con el origen en la base.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
from blender_imperial import Pieza, MATERIALES

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
SALIDA, RENDERS = opcion("--salida"), opcion("--renders")
ALTO = 3.0      # se modela en el aire (la oclusión de terminar() pone un suelo en z = 0) y luego se baja

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

HIERRO = ("Metal", (0.42, 0.43, 0.46))
HIERRO_OSC = ("Metal", (0.26, 0.26, 0.28))
BRONCE = ("Bronce", (0.66, 0.44, 0.22))
CUERDA = ("Lona", (0.70, 0.58, 0.38))


def terminar(m, nombre, pivote=(0, 0, 0)):
    """La malla de la pieza con su origen en `pivote` (coordenadas de modelado, sin ALTO) y la posición del objeto ahí."""
    ob = m.terminar(nombre, ancho_bisel=0.004, rayos=24, radio=0.25)
    p = Vector(pivote) + Vector((0, 0, ALTO))
    ob.data.transform(Matrix.Translation(-p))
    ob.location = Vector(pivote)
    return ob


# ───────────────────────── flechas ─────────────────────────

def pluma(m, y0, y1, ang, r, alto, color, muesca=True):
    """Una barba de pluma: lámina fina en el plano radial, más alta detrás, con el borde trasero recortado."""
    m.nueva()
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    def P(rr, y): return (rr * c, y, ALTO + rr * s)
    t = 0.0025
    perf = [(r, y1), (r + alto * 0.35, y1 - (y1 - y0) * 0.15), (r + alto, y0 + (y1 - y0) * 0.25), (r + alto * 0.92, y0), (r, y0 + (y1 - y0) * 0.05)]
    if muesca: perf.insert(4, (r + alto * 0.55, y0 + (y1 - y0) * 0.12))
    # dos caras (para que se vea por los dos lados) separadas por el grosor
    n = Vector((-s, 0, c)) * t
    A = [Vector(P(a, b)) + n for a, b in perf]; B = [Vector(P(a, b)) - n for a, b in perf]
    m.cara([tuple(q) for q in A], ("Plumas", color))
    m.cara([tuple(q) for q in reversed(B)], ("Plumas", color))
    for i in range(len(perf)):
        j = (i + 1) % len(perf)
        m.cara([tuple(A[i]), tuple(B[i]), tuple(B[j]), tuple(A[j])], ("Plumas", color))


def flecha(nombre, largo=0.52, r=0.0105, punta="bodkin", plumas=((0.92, 0.90, 0.86), (0.62, 0.14, 0.12)), asta=("Madera", (0.62, 0.46, 0.28)),
           metal=HIERRO, banda=None, caña=False):
    m = Pieza(7)
    y0, y1 = -largo / 2, largo / 2
    with m.en(0, 0, ALTO, rx=-90):      # torno a lo largo de +Y (rx -90: el eje Z del torno pasa a +Y)
        m.torno(0, 0, [(r * 0.9, y0 + 0.012), (r, y0 + 0.04), (r, y1 - 0.06), (r * 0.95, y1 - 0.045)], asta, 8, True)
        if caña:     # nudos de la caña
            for k in range(3):
                z = y0 + 0.12 + k * (largo - 0.2) / 3
                m.torno(0, 0, [(r * 1.18, z), (r * 1.18, z + 0.008)], ("Madera", tuple(c * 0.7 for c in asta[1])), 8, True, abajo=False)
        # culatín con la muesca
        m.torno(0, 0, [(r * 0.95, y0), (r * 1.15, y0 + 0.003), (r * 1.15, y0 + 0.014)], ("Liso", (0.12, 0.1, 0.09)), 8, True)
        if banda:
            m.torno(0, 0, [(r * 1.08, y0 + 0.13), (r * 1.08, y0 + 0.155)], ("Tela", banda), 8, True, abajo=False)
        # punta
        b = y1 - 0.05
        if punta == "bodkin":        # punzón de cuatro caras
            m.torno(0, 0, [(r * 1.25, b - 0.012), (r * 1.4, b), (r * 1.55, b + 0.008), (0.0, y1 + 0.03)], metal, 4, False)
        elif punta == "hoja":        # punta de hoja ancha (de caza / arco largo)
            m.torno(0, 0, [(r * 1.2, b - 0.02), (r * 1.25, b)], metal, 8, True, abajo=False)
        elif punta == "bronce":
            m.torno(0, 0, [(r * 1.2, b - 0.02), (r * 1.6, b + 0.004), (r * 2.3, b + 0.022), (0.0, y1 + 0.04)], metal, 3, False)
        elif punta == "recurva":
            m.torno(0, 0, [(r * 1.15, b - 0.01), (r * 1.7, b + 0.012), (0.0, y1 + 0.028)], metal, 3, False)
    if punta == "hoja":
        # la hoja: dos facetas a cada lado de un nervio
        m.nueva()
        z = ALTO
        pts = [(0.0, y1 - 0.055), (0.03, y1 - 0.03), (0.022, y1 + 0.0), (0.0, y1 + 0.05), (-0.022, y1 + 0.0), (-0.03, y1 - 0.03)]
        nerv = 0.006
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            a, b_ = pts[i], pts[j]
            m.cara([(a[0], a[1], z), (b_[0], b_[1], z), (0.0, y1, z + nerv)], metal)
            m.cara([(b_[0], b_[1], z), (a[0], a[1], z), (0.0, y1 - 0.0, z - nerv)], metal)
    # plumas: tres barbas a 120°
    lp = 0.12 if largo < 0.58 else 0.15
    for k, ang in enumerate((90, 210, 330)):
        col = plumas[1] if (k == 0 and len(plumas) > 1) else plumas[0]
        pluma(m, y0 + 0.018, y0 + 0.018 + lp, ang, r * 0.8, 0.026 if largo < 0.58 else 0.03, col)
    # atadura de las plumas
    with m.en(0, 0, ALTO, rx=-90):
        for z in (y0 + 0.016, y0 + 0.02 + lp):
            m.torno(0, 0, [(r * 1.12, z), (r * 1.12, z + 0.006)], CUERDA, 8, True, abajo=False)
    return terminar(m, nombre)


def virote():
    """El virote de la balista y del escorpión: asta gruesa, punta piramidal de hierro, aletas de madera y zunchos."""
    m = Pieza(11)
    L = 0.95; r = 0.028; y0, y1 = -L / 2, L / 2
    with m.en(0, 0, ALTO, rx=-90):
        m.torno(0, 0, [(r * 0.8, y0), (r, y0 + 0.05), (r, y1 - 0.14), (r * 1.1, y1 - 0.12)], ("Madera", (0.48, 0.33, 0.19)), 8, True)
        m.torno(0, 0, [(r * 1.2, y1 - 0.15), (r * 1.25, y1 - 0.1), (r * 1.6, y1 - 0.08), (r * 1.7, y1 - 0.06), (0.0, y1 + 0.04)], HIERRO_OSC, 4, False)
        for z in (y0 + 0.2, y0 + 0.45, y1 - 0.2):
            m.torno(0, 0, [(r * 1.15, z), (r * 1.15, z + 0.022)], HIERRO, 8, True, abajo=False)
    for ang in (0, 120, 240):
        m.nueva()
        c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        perf = [(r * 0.8, y0 + 0.02), (r + 0.06, y0 + 0.0), (r + 0.065, y0 + 0.1), (r * 0.8, y0 + 0.2)]
        t = 0.006
        n = Vector((-s, 0, c)) * t
        A = [Vector((a * c, b, ALTO + a * s)) + n for a, b in perf]; B = [Vector((a * c, b, ALTO + a * s)) - n for a, b in perf]
        mt = ("Madera", (0.56, 0.40, 0.24))
        m.cara([tuple(q) for q in A], mt); m.cara([tuple(q) for q in reversed(B)], mt)
        for i in range(4):
            j = (i + 1) % 4
            m.cara([tuple(A[i]), tuple(B[i]), tuple(B[j]), tuple(A[j])], mt)
    return terminar(m, "Virote")


def jabalina():
    m = Pieza(13)
    L = 0.78; r = 0.013; y0, y1 = -L / 2, L / 2
    with m.en(0, 0, ALTO, rx=-90):
        m.torno(0, 0, [(r * 0.7, y0), (r, y0 + 0.04), (r, y1 - 0.2)], ("Madera", (0.60, 0.45, 0.27)), 8, True)
        # punta larga de hierro (pilum): cubo y vástago fino, punta piramidal
        m.torno(0, 0, [(r * 1.3, y1 - 0.22), (r * 1.2, y1 - 0.17), (r * 0.55, y1 - 0.15), (r * 0.5, y1 - 0.03), (r * 1.1, y1 - 0.02), (0.0, y1 + 0.03)], HIERRO, 6, False)
        # empuñadura de cuero y su lazo
        m.torno(0, 0, [(r * 1.25, -0.06), (r * 1.25, 0.07)], ("Cuero", (0.36, 0.22, 0.12)), 8, True, abajo=False)
        m.torno(0, 0, [(r * 1.4, -0.065), (r * 1.4, -0.05)], CUERDA, 8, True, abajo=False)
    return terminar(m, "Jabalina")


# ───────────────────────── piedras y vasijas ─────────────────────────

def piedra(nombre, r, semilla, mat=("Roca", (0.58, 0.55, 0.51)), labrada=False):
    m = Pieza(semilla)
    if labrada:
        m.esfera(0, 0, ALTO, r, ("Sillar", (0.80, 0.76, 0.68)), 12, 8)
        # dos zunchos de hierro cruzados (la piedra del almirante)
        for rot in (0, 90):
            with m.en(0, 0, ALTO, rot, rx=90):
                m.torno(0, 0, [(r * 1.03, -0.012), (r * 1.05, 0.0), (r * 1.03, 0.012)], HIERRO_OSC, 16, True, abajo=False)
    else:
        # canto partido: esfera irregular más unas lascas
        m.piedra(0, 0, ALTO, r, mat, aplasta=0.85, irr=0.28, seg=11, anillos=7)
        for k in range(3):
            a = k * 2.1 + semilla
            m.piedra(r * 0.55 * math.cos(a), r * 0.55 * math.sin(a), ALTO + r * 0.25 * (k - 1), r * 0.42, (mat[0], tuple(c * 0.92 for c in mat[1])), aplasta=0.6, irr=0.3, seg=7, anillos=4)
    return terminar(m, nombre)


def olla():
    """La vasija de fuego (faro, naves de fuego, torre de Azhar): barro cocido, red de cuerda, tapón de trapo con brea.
    El fuego vivo lo pone el juego alrededor."""
    m = Pieza(17)
    z = ALTO - 0.13
    barro = ("Ladrillo", (0.78, 0.48, 0.30))
    m.torno(0, 0, [(0.035, z), (0.09, z + 0.03), (0.125, z + 0.1), (0.118, z + 0.17), (0.07, z + 0.215), (0.045, z + 0.24), (0.055, z + 0.255), (0.04, z + 0.262)], barro, 14, True)
    # red de cuerda: meridianos y paralelos
    for k in range(8):
        a = 2 * math.pi * k / 8
        pts = [(0.0905, z + 0.03), (0.127, z + 0.1), (0.12, z + 0.17), (0.073, z + 0.215)]
        for (r1, z1), (r2, z2) in zip(pts, pts[1:]):
            m.barra((r1 * math.cos(a), r1 * math.sin(a), z1), (r2 * math.cos(a), r2 * math.sin(a), z2), 0.008, CUERDA, seg=4)
    for rr, zz in ((0.127, z + 0.09), (0.124, z + 0.14)):
        m.torno(0, 0, [(rr, zz), (rr, zz + 0.008)], CUERDA, 14, True, abajo=False)
    # el trapo en la boca, con brea
    m.esfera(0, 0, z + 0.27, 0.05, ("Tela", (0.30, 0.20, 0.12)), 8, 4, sz=0.8)
    m.esfera(0, 0, z + 0.3, 0.032, ("Liso", (0.08, 0.06, 0.05)), 6, 3, sz=0.7)
    ob = terminar(m, "Olla")
    return ob


# ───────────────────────── el cuervo ─────────────────────────

NEGRO_CUERVO = (0.09, 0.09, 0.11)

def cuervo():
    """Cuerpo y dos alas aparte (el juego las bate): cada ala con su origen en el hombro."""
    obs = []
    m = Pieza(19)
    pl = ("Plumas", NEGRO_CUERVO)
    # cuerpo: huso a lo largo de +Y (pico delante)
    with m.en(0, 0, ALTO, rx=-90):
        m.torno(0, 0, [(0.0, -0.16), (0.03, -0.13), (0.055, -0.06), (0.06, 0.0), (0.05, 0.06), (0.042, 0.09), (0.045, 0.12), (0.035, 0.15), (0.0, 0.17)], pl, 10, True)
        # pico
        m.torno(0, 0, [(0.016, 0.155), (0.012, 0.19), (0.0, 0.23)], ("Liso", (0.12, 0.12, 0.13)), 6, True)
    # ojos
    for s in (-1, 1):
        m.esfera(s * 0.028, 0.14, ALTO + 0.012, 0.007, ("Brillo", (0.75, 0.62, 0.25)), 6, 3)
    # cola en abanico
    for k in range(-3, 4):
        a = math.radians(k * 9)
        m.nueva()
        base = Vector((0, -0.14, ALTO + 0.005))
        d = Vector((math.sin(a), -math.cos(a), -0.08)).normalized()
        lado = Vector((math.cos(a), math.sin(a), 0)) * 0.017
        fin = base + d * 0.13
        q = [base - lado * 0.6, base + lado * 0.6, fin + lado, fin + d * 0.012, fin - lado]
        m.cara([tuple(p_) for p_ in q], pl); m.cara([tuple(p_ + Vector((0, 0, -0.004))) for p_ in reversed(q)], pl)
    # patas recogidas
    for s in (-1, 1):
        m.barra((s * 0.02, -0.04, ALTO - 0.045), (s * 0.022, -0.09, ALTO - 0.06), 0.008, ("Liso", (0.1, 0.1, 0.1)))
    obs.append(terminar(m, "Cuervo"))
    # alas: plumas primarias escalonadas sobre un brazo, hacia +X (la derecha); la izquierda es su espejo
    for lado, nom in ((1, "Cuervo_AlaD"), (-1, "Cuervo_AlaI")):
        m = Pieza(23)
        hombro = Vector((lado * 0.045, 0.02, ALTO + 0.02))
        # cobertoras: una lámina ancha cerca del cuerpo
        def P(x, y, dz=0.0): return (hombro.x + lado * x, hombro.y + y, hombro.z + dz + 0.012 * math.sin(x * 9))
        cob = [P(0, 0.04), P(0.12, 0.03), P(0.2, 0.0), P(0.2, -0.06), P(0.1, -0.09), P(0, -0.08)]
        if lado < 0: cob = list(reversed(cob))
        m.nueva(); m.cara(cob, pl); m.cara([(p_[0], p_[1], p_[2] - 0.006) for p_ in reversed(cob)], pl)
        # primarias: «dedos» separados al final del ala
        for k in range(7):
            x0 = 0.12 + k * 0.022; ang = math.radians(-12 - k * 9)
            base = Vector(P(x0, 0.0))
            d = Vector((lado * math.cos(ang) * 0.4 + lado * 0.6, math.sin(ang) * 0.9 - 0.25, 0)).normalized()
            l = 0.13 + 0.02 * min(k, 6 - k)
            fin = base + d * l
            ld = Vector((-d.y, d.x, 0)) * 0.012
            q = [base - ld, base + ld, fin + ld * 0.6, fin + d * 0.015, fin - ld * 0.6]
            if lado < 0: q = list(reversed(q))
            m.nueva(); m.cara([tuple(p_) for p_ in q], ("Plumas", tuple(c * (0.95 + 0.02 * k) for c in NEGRO_CUERVO)))
            m.cara([tuple(p_ + Vector((0, 0, -0.005))) for p_ in reversed(q)], pl)
        obs.append(terminar(m, nom, pivote=tuple(hombro - Vector((0, 0, ALTO)))))
    return obs


# ───────────────────────── hielo ─────────────────────────

def hielo(nombre, semilla, n=22, r=0.5, alto=1.4):
    """Corona de cristales de hielo (prismas hexagonales con punta) que encierra una defensa helada por la Escarcha: un
    corro por fuera, inclinado hacia fuera, más alto en el centro, y esquirlas al pie. El juego lo escala a la huella del
    edificio y lo pinta con su material de hielo, así que aquí solo importa la forma."""
    m = Pieza(semilla)
    rng = m.rng
    hielo_m = ("Liso", (0.8, 0.9, 1.0))
    base = ALTO - 1.2
    for k in range(n):
        corro = k < n * 0.7
        a = 2 * math.pi * k / (n * 0.7) + rng.uniform(-0.15, 0.15) if corro else rng.uniform(0, 6.283)
        d = r * rng.uniform(0.85, 1.05) if corro else r * rng.uniform(0.0, 0.5)
        # en una huella cuadrada: el corro se estira hacia las esquinas
        cx, cy = math.cos(a), math.sin(a)
        k_esq = 1 / max(abs(cx), abs(cy)) ** 0.6
        x, y = d * cx * k_esq, d * cy * k_esq
        h = alto * (rng.uniform(0.3, 0.6) if corro else rng.uniform(0.75, 1.05))
        g = rng.uniform(0.06, 0.12) * (h / alto + 0.5)
        inc = rng.uniform(18, 40) if corro else rng.uniform(0, 14)
        with m.en(x, y, base, rot=math.degrees(a) + 90, rx=-inc):
            m.torno(0, 0, [(g * 0.9, -0.08), (g, h * 0.1), (g * 0.95, h * 0.74), (0.0, h)], hielo_m, 6, False)
    for k in range(12):      # esquirlas al pie
        a = rng.uniform(0, 6.283); d = r * rng.uniform(0.9, 1.25)
        with m.en(d * math.cos(a), d * math.sin(a), base, rot=rng.uniform(0, 360), rx=rng.uniform(-60, 60)):
            g = rng.uniform(0.025, 0.05)
            m.torno(0, 0, [(g, -0.03), (g, g * 2), (0.0, g * 4)], hielo_m, 6, False)
    return terminar(m, nombre, pivote=(0, 0, -1.2))


# ───────────────────────── frascos de las pociones ─────────────────────────

def perfil_escala(perf, k):
    return [(r * k, z) for r, z in perf]


def frasco(pid, cuerpo, cuello, tapon, adornos, liquido_hasta=0.62, seg=16):
    """Un frasco: el vidrio (cuerpo + cuello, con grosor), el líquido (el mismo perfil, por dentro, hasta un nivel) y las
    piezas opacas (tapón, cuerdas, metal…). cuerpo/cuello: perfiles (radio, z) de abajo arriba."""
    obs = []
    perf = cuerpo + cuello
    # el vidrio: por fuera y por dentro (2 mm), con el borde de la boca
    m = Pieza(29)
    ext = [(r, ALTO + z) for r, z in perf]
    m.torno(0, 0, ext, ("Liso", (1, 1, 1)), seg, True)
    inte = [(max(0.0, r - 0.004), ALTO + z) for r, z in reversed(perf)]
    m.torno(0, 0, inte, ("Liso", (1, 1, 1)), seg, True, abajo=False)
    obs.append(terminar(m, "Vidrio_" + pid))
    # el líquido: hasta un nivel del cuerpo, con la superficie plana
    m = Pieza(31)
    ztop = cuerpo[-1][1] * liquido_hasta + cuerpo[0][1] * (1 - liquido_hasta)
    liq = []
    for (r1, z1), (r2, z2) in zip(cuerpo, cuerpo[1:]):
        if not liq: liq.append((max(0.0, r1 - 0.007), ALTO + z1 + 0.004))
        if z2 >= ztop:
            t = (ztop - z1) / max(1e-6, z2 - z1)
            liq.append((max(0.0, r1 + (r2 - r1) * t - 0.007), ALTO + ztop)); break
        liq.append((max(0.0, r2 - 0.007), ALTO + z2))
    liq.append((0.0, liq[-1][1]))
    m.torno(0, 0, liq, ("Liso", (1, 1, 1)), seg, True)
    obs.append(terminar(m, "Liquido_" + pid))
    # lo opaco
    m = Pieza(37)
    zb = cuello[-1][1]; rb = cuello[-1][0]
    tapon(m, rb, ALTO + zb)
    for f in adornos: f(m)
    obs.append(terminar(m, "Frasco_" + pid))
    return obs


def corcho(m, rb, z, alto=0.045, lacre=None):
    m.torno(0, 0, [(rb * 0.85, z - 0.02), (rb * 0.95, z), (rb * 1.08, z + alto)], ("Madera", (0.70, 0.52, 0.32)), 10, True)
    m.esfera(0, 0, z + alto, rb * 1.08, ("Madera", (0.66, 0.48, 0.30)), 10, 3, sz=0.25, media=True)
    if lacre:
        m.torno(0, 0, [(rb * 1.15, z - 0.012), (rb * 1.22, z + 0.004), (rb * 1.18, z + 0.018)], ("Liso", lacre), 10, True, abajo=False)
        # gotas de lacre
        for k in range(3):
            a = k * 2.3 + 0.4
            m.esfera(rb * 1.2 * math.cos(a), rb * 1.2 * math.sin(a), z - 0.018 - 0.008 * k, 0.007 + 0.002 * k, ("Liso", lacre), 6, 3, sz=1.6)


def atadura(m, r, z, color=(0.72, 0.60, 0.40), vueltas=2):
    for k in range(vueltas):
        m.torno(0, 0, [(r, z + k * 0.007), (r + 0.004, z + k * 0.007 + 0.0035), (r, z + k * 0.007 + 0.007)], ("Lona", color), 10, True, abajo=False)


def alambre(m, perf, n, mat, g=0.004):
    """Varillas que bajan por el cuerpo (la jaula de cobre, la filigrana)."""
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        for (r1, z1), (r2, z2) in zip(perf, perf[1:]):
            m.barra(((r1 + 0.003) * math.cos(a), (r1 + 0.003) * math.sin(a), ALTO + z1), ((r2 + 0.003) * math.cos(a), (r2 + 0.003) * math.sin(a), ALTO + z2), g, mat, seg=4)


def aro(m, r, z, mat, alto=0.008):
    m.torno(0, 0, [(r + 0.002, z), (r + 0.006, z + alto / 2), (r + 0.002, z + alto)], mat, 16, True, abajo=False)


def pociones():
    obs = []
    COBRE = ("Bronce", (0.78, 0.45, 0.25)); PLATA = ("Metal", (0.82, 0.84, 0.88)); ORO = ("Oro", (1.0, 0.8, 0.4))

    # 1) Fuego alquímico: redoma de vientre redondo y cuello largo, jaula de cobre, lacre rojo
    cu = [(0.03, 0.0), (0.07, 0.008), (0.1, 0.04), (0.112, 0.09), (0.1, 0.145), (0.062, 0.18), (0.032, 0.2)]
    ce = [(0.024, 0.22), (0.022, 0.29), (0.03, 0.3), (0.026, 0.31)]
    def jaula(m):
        alambre(m, cu[1:], 6, COBRE, 0.005)
        aro(m, 0.1, ALTO + 0.035, COBRE); aro(m, 0.112, ALTO + 0.085, COBRE); aro(m, 0.062, ALTO + 0.176, COBRE)
        atadura(m, 0.024, ALTO + 0.245, (0.6, 0.2, 0.1))
    obs += frasco("fuegoAlquimico", cu, ce, lambda m, rb, z: corcho(m, rb, z, 0.04, (0.62, 0.08, 0.06)), [jaula], 0.72)

    # 2) Elixir de sanación: gota (lágrima) con filigrana de plata en hojas
    cu = [(0.02, 0.0), (0.075, 0.012), (0.098, 0.05), (0.095, 0.1), (0.075, 0.15), (0.045, 0.19), (0.026, 0.215)]
    ce = [(0.02, 0.235), (0.02, 0.265), (0.027, 0.27)]
    def filigrana(m):
        for k in range(5):
            a = 2 * math.pi * k / 5
            # una hoja de plata sobre el vientre
            c = Vector((0.1 * math.cos(a), 0.1 * math.sin(a), ALTO + 0.075))
            t = Vector((-math.sin(a), math.cos(a), 0)); up = Vector((0, 0, 1)); n = Vector((math.cos(a), math.sin(a), 0))
            pts = [c - up * 0.045, c + t * 0.022, c + up * 0.04, c - t * 0.022]
            m.nueva(); m.cara([tuple(p + n * 0.002) for p in pts], PLATA); m.cara([tuple(p - n * 0.001) for p in reversed(pts)], PLATA)
            m.barra(tuple(c - up * 0.045 + n * 0.003), tuple(c + up * 0.035 + n * 0.004), 0.003, PLATA)
        aro(m, 0.075, ALTO + 0.008, PLATA, 0.01); aro(m, 0.045, ALTO + 0.188, PLATA)
        atadura(m, 0.02, ALTO + 0.24, (0.85, 0.82, 0.7), 3)
    obs += frasco("elixirSanacion", cu, ce, lambda m, rb, z: corcho(m, rb, z, 0.05), [filigrana], 0.8)

    # 3) Brebaje de furia: frasco facetado (hexagonal) y chato, tachones de hierro, tapón de cuerno
    cu = [(0.07, 0.0), (0.105, 0.015), (0.112, 0.06), (0.105, 0.13), (0.06, 0.16)]
    ce = [(0.03, 0.175), (0.03, 0.2), (0.038, 0.205)]
    def tachones(m):
        for k in range(6):
            a = 2 * math.pi * (k + 0.5) / 6
            for z in (0.035, 0.1):
                m.esfera(0.112 * math.cos(a) * 0.98, 0.112 * math.sin(a) * 0.98, ALTO + z, 0.011, HIERRO_OSC, 6, 3)
        aro(m, 0.105, ALTO + 0.005, HIERRO_OSC, 0.012); aro(m, 0.06, ALTO + 0.155, HIERRO_OSC, 0.012)
    def cuerno(m, rb, z):
        m.torno(0, 0, [(rb * 0.85, z - 0.02), (rb * 1.1, z + 0.01), (rb * 0.9, z + 0.05), (rb * 0.45, z + 0.085), (0.0, z + 0.1)], ("Liso", (0.86, 0.80, 0.66)), 8, True)
        m.torno(0, 0, [(rb * 1.16, z - 0.004), (rb * 1.16, z + 0.012)], ("Cuero", (0.30, 0.12, 0.10)), 8, True, abajo=False)
    obs += frasco("brebajeFuria", cu, ce, cuerno, [tachones], 0.75, seg=6)

    # 4) Escarcha de Aldrys: vial alto y fino con tapón de cristal facetado y anillas de plata
    cu = [(0.035, 0.0), (0.05, 0.012), (0.052, 0.05), (0.05, 0.2), (0.04, 0.24), (0.022, 0.255)]
    ce = [(0.018, 0.27), (0.018, 0.29), (0.024, 0.295)]
    def anillas(m):
        for z in (0.012, 0.1, 0.18, 0.235): aro(m, 0.05 if z < 0.2 else 0.04, ALTO + z, PLATA, 0.01)
        # pie de plata con garras
        m.torno(0, 0, [(0.06, ALTO - 0.004), (0.058, ALTO + 0.01), (0.05, ALTO + 0.014)], PLATA, 12, True)
    def cristal(m, rb, z):
        m.torno(0, 0, [(rb * 0.85, z - 0.018), (rb, z)], PLATA, 8, True, abajo=False)
        m.torno(0, 0, [(rb * 1.1, z), (rb * 1.9, z + 0.03), (rb * 1.4, z + 0.07), (0.0, z + 0.11)], ("Brillo", (0.65, 0.88, 1.0)), 6, False)
    obs += frasco("escarcha", cu, ce, cristal, [anillas], 0.85)

    # 5) Ácido corrosivo: jarra gruesa de vidrio verde con abrazaderas de hierro y tapón sujeto por una pinza
    cu = [(0.06, 0.0), (0.095, 0.01), (0.105, 0.05), (0.1, 0.13), (0.07, 0.16), (0.04, 0.175)]
    ce = [(0.034, 0.19), (0.034, 0.215), (0.042, 0.22)]
    def abrazaderas(m):
        for z in (0.03, 0.115): aro(m, 0.105 if z < 0.1 else 0.1, ALTO + z, HIERRO_OSC, 0.016)
        # la pinza: dos flejes del aro del cuello por encima del tapón
        aro(m, 0.034, ALTO + 0.19, HIERRO_OSC, 0.012)
        for s in (-1, 1):
            m.barra((s * 0.038, 0, ALTO + 0.2), (s * 0.03, 0, ALTO + 0.262), 0.007, HIERRO_OSC)
        m.barra((-0.03, 0, ALTO + 0.262), (0.03, 0, ALTO + 0.262), 0.009, HIERRO_OSC)
        # una calavera pintada no: una etiqueta de cuero con correa
        with m.en(0, -0.104, ALTO + 0.075):
            m.caja(0, 0, -0.025, 0.07, 0.006, 0.05, ("Cuero", (0.42, 0.30, 0.16)), bis=False)
    def tapon_cera(m, rb, z):
        m.torno(0, 0, [(rb * 0.85, z - 0.02), (rb * 1.05, z), (rb * 1.05, z + 0.03), (0.0, z + 0.034)], ("Liso", (0.75, 0.70, 0.35)), 10, True)
    obs += frasco("acidoCorrosivo", cu, ce, tapon_cera, [abrazaderas], 0.7)

    # 6) Niebla de los oráculos: orbe con un anillo de plata con ojos grabados y tapón en estrella
    cu = [(0.03, 0.0), (0.075, 0.015), (0.105, 0.06), (0.108, 0.1), (0.09, 0.15), (0.05, 0.185), (0.025, 0.198)]
    ce = [(0.02, 0.215), (0.02, 0.24), (0.026, 0.245)]
    def orbe(m):
        aro(m, 0.108, ALTO + 0.075, PLATA, 0.022)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.esfera(0.112 * math.cos(a), 0.112 * math.sin(a), ALTO + 0.086, 0.008, ("Brillo", (0.75, 0.65, 1.0)), 6, 3)
        # el pie: trípode de plata
        for k in range(3):
            a = 2 * math.pi * k / 3
            m.barra((0.06 * math.cos(a), 0.06 * math.sin(a), ALTO + 0.025), (0.09 * math.cos(a), 0.09 * math.sin(a), ALTO - 0.005), 0.008, PLATA)
        atadura(m, 0.02, ALTO + 0.22, (0.55, 0.45, 0.75))
    def estrella(m, rb, z):
        m.torno(0, 0, [(rb * 0.85, z - 0.02), (rb, z), (rb * 0.6, z + 0.02)], ORO, 8, True)
        for k in range(5):
            a = 2 * math.pi * k / 5
            m.barra((0, 0, z + 0.035), (0.032 * math.cos(a), 0.0, z + 0.035 + 0.032 * math.sin(a)), 0.008, ORO, g2=0.001)
    obs += frasco("nieblaOraculos", cu, ce, estrella, [orbe], 0.66)
    return obs


# ───────────────────────── exportar y ver ─────────────────────────

def huella():
    hm = bpy.data.meshes.new("Huella"); hm.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    ho = bpy.data.objects.new("Huella", hm); esc.collection.objects.link(ho); return ho


def exportar(obs, nombre):
    if not SALIDA: return
    os.makedirs(SALIDA, exist_ok=True)
    ho = huella()
    for o in obs:
        for p in o.data.polygons: p.material_index = 0
    for o in bpy.data.objects: o.select_set(o in obs or o == ho)
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, nombre + ".fbx"), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                             colors_type="LINEAR", path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
    bpy.data.objects.remove(ho)
    print("EXPORTADO", nombre, len(obs), "piezas,", sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs), "triángulos", flush=True)


proy = [flecha("Flecha"),
        flecha("FlechaLarga", 0.64, 0.011, "hoja", ((0.95, 0.94, 0.9), (0.95, 0.94, 0.9)), ("Madera", (0.70, 0.55, 0.34))),
        flecha("FlechaRecurva", 0.5, 0.0095, "recurva", ((0.12, 0.1, 0.1), (0.66, 0.12, 0.1)), ("Madera", (0.74, 0.62, 0.42)), banda=(0.66, 0.12, 0.1), caña=True),
        flecha("FlechaNilo", 0.5, 0.0095, "bronce", ((0.2, 0.36, 0.62), (0.92, 0.86, 0.66)), ("Madera", (0.78, 0.68, 0.46)), metal=BRONCE, caña=True),
        virote(), jabalina(),
        piedra("Piedra_1", 0.2, 3), piedra("Piedra_2", 0.22, 5), piedra("Piedra_3", 0.19, 8, ("Roca", (0.52, 0.48, 0.44))),
        piedra("PiedraNaval", 0.15, 9, labrada=True), olla()] + cuervo() + [hielo("Hielo_%d" % k, 40 + k) for k in (1, 2, 3)]
poc = pociones()
exportar(proy, "proyectiles")
exportar(poc, "pociones")

if RENDERS:
    import render_piezas as RP
    RP.hoja(proy, os.path.join(RENDERS, "proyectiles.png"), columnas=6, especial=RP.vidrio_y_liquido)
    RP.hoja(poc, os.path.join(RENDERS, "pociones.png"), columnas=6, agrupar=lambda o: o.name.split("_", 1)[1], especial=RP.vidrio_y_liquido,
            colores={"fuegoAlquimico": "ff7a1f", "elixirSanacion": "6ff08a", "brebajeFuria": "d93ad9", "escarcha": "8fe3ff", "acidoCorrosivo": "c9e640", "nieblaOraculos": "b9a6ff"})
