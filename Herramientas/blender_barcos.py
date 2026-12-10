# -*- coding: utf-8 -*-
"""
Los barcos de las civilizaciones, modelados por código en Blender (como los edificios: piezas con el material de los
edificios, tinte por vértice y oclusión), en metros, con la proa hacia −y y la quilla en z = 0.

    blender --background --factory-startup --python Herramientas/blender_barcos.py -- [opciones]
        --salida <carpeta>      exporta <id>.fbx: «Casco» (todo lo fijo), un objeto por remo («remo_I_3», con el origen en el
                                escálamo, para que el juego los mueva), «Vela», y las marcas «Arma» (donde dispara la
                                tripulación) y «Frente» (hacia dónde mira)
        --renders <carpeta>     <id>_a.png, <id>_b.png (de tres cuartos) y <id>_c.png (la proa de cerca)
        --solo trirreme,drakkar solo esos
        --muestras 24 --rapido

Cada barco: un casco de cuadernas (manga, puntal, arrufo, quilla que sube en los extremos), tracas de dos tonos, la obra
viva calafateada, cubierta, regala, remos, timones de espadilla, mástil, verga y vela con su jarcia, y lo propio de cada
pueblo: espolón y ojos (Imperio), cuero y mimbre (Avalorn), cabezas de dragón y escudos (Nordmark), cabeza de caballo y
ollas de fuego (Zahar), haces de papiro, flor de loto y el cable de tensión sobre horquillas (Nekhar). Su aspecto es
propuesta, no canon.
"""
import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector as V, Matrix, Euler
from blender_imperial import Pieza, MATERIALES
from anatomia import Escultor

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
SALIDA, RENDERS = opcion("--salida"), opcion("--renders")
SOLO = [x for x in (opcion("--solo") or "").split(",") if x]
MUESTRAS = int(opcion("--muestras", "20"))
RAPIDO = "--rapido" in argv
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
t0 = time.time()
def log(*a): print("[Barcos %4.0fs]" % (time.time() - t0), *a, flush=True)

def mul(c, k): return tuple(min(1.0, x * k) for x in c)
def mez(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def hx(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def S(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

ORO = ("Oro", (0.95, 0.76, 0.34)); BRONCE = ("Bronce", (0.78, 0.55, 0.28)); HIERRO = ("Metal", (0.42, 0.42, 0.44))
CUERDA = ("Paja", (0.7, 0.6, 0.42))
FLOTA = 0.28      # la línea de flotación, en fracción del puntal (la marca «Flota»: el juego hunde el casco hasta ahí)


# ───────────────────────── el casco ─────────────────────────

class Casco:
    """Las formas del casco. u: de 0 (proa, y = −L/2) a 1 (popa); v: de 0 (quilla) a 1 (regala)."""
    def __init__(self, L, B, D, proa=0.6, popa=0.8, quilla=0.25, lleno=0.55, fino_proa=1.7, fino_popa=2.3, plano=0.0):
        self.L, self.B, self.D = L, B, D
        self.proa, self.popa, self.quilla, self.lleno = proa, popa, quilla, lleno
        self.fp, self.fa, self.plano = fino_proa, fino_popa, plano

    def y(self, u): return -self.L / 2 + self.L * u
    def manga(self, u):
        e = abs(2 * u - 1); f = self.fp if u < 0.5 else self.fa
        return self.B / 2 * max(0.0, 1 - e ** f) ** self.lleno
    def regala(self, u):
        return self.D + self.proa * max(0.0, (0.5 - u) / 0.5) ** 2.2 + self.popa * max(0.0, (u - 0.5) / 0.5) ** 2.2
    def fondo(self, u): return self.quilla * self.D * abs(2 * u - 1) ** 3.5
    def punto(self, u, v, s=1, dentro=0.0):
        b = self.manga(u); zt = self.regala(u); zk = self.fondo(u)
        a = v * math.pi / 2
        x = b * (math.sin(a) ** (0.7 - 0.5 * self.plano)) - dentro
        z = zk + (zt - zk) * (1 - math.cos(a)) ** (0.9 + 0.6 * self.plano)
        return V((s * max(0.0, x), self.y(u), z))
    def cubierta(self, u): return self.fondo(u) + (self.regala(u) - self.fondo(u)) * 0.62


def cara_fuera(m, q, mat, centro, bis=False):
    n = (q[1] - q[0]).cross(q[2] - q[0])
    c = sum(q, V()) / len(q)
    if n.dot(c - centro) < 0: q = list(reversed(q))
    m.cara([tuple(p) for p in q], mat, bis=bis)


def casco(m, C, color, tracas=None, obra_viva=(0.12, 0.1, 0.09), linea=0.3, mat="Madera", nu=44, nv=9, cinta=None, borda=None,
          lineas=True, tingladillo=False):
    """El casco por fuera (tracas de dos tonos y la obra viva), por dentro hasta la cubierta, la regala y la cubierta."""
    tracas = tracas or mul(color, 0.86)
    us = [k / nu for k in range(nu + 1)]
    m.nueva()
    for s in (-1, 1):
        for i in range(nu):
            u0, u1 = us[i], us[i + 1]
            for j in range(nv):
                v0, v1 = j / nv, (j + 1) / nv
                q = [C.punto(u0, v0, s), C.punto(u1, v0, s), C.punto(u1, v1, s), C.punto(u0, v1, s)]
                zc = sum(p.z for p in q) / 4
                um = (u0 + u1) / 2
                if zc < C.fondo(um) + (C.regala(um) - C.fondo(um)) * linea: col = (mat, obra_viva)
                elif cinta and j >= nv - cinta[0]: col = (mat, cinta[1])
                else: col = (mat, color if j % 2 == 0 else tracas)
                centro = V((0, C.y(um), zc + 0.3))
                cara_fuera(m, q, col, centro)
    if lineas:      # las juntas de las tracas (y la cinta de arriba, más gruesa)
        listones(m, C, [j / nv for j in range(2, nv)], (mat, mul(color, 0.55)), 0.022 if not tingladillo else 0.03, tingladillo=tingladillo)
        listones(m, C, [0.985], (mat, mul(tracas, 0.7)), 0.06, u0=0.01, u1=0.99, fuera=0.03)
    # por dentro: la cara interior de la borda, de la cubierta a la regala
    g = borda or 0.09
    m.nueva()
    for s in (-1, 1):
        for i in range(nu):
            u0, u1 = us[i], us[i + 1]
            if C.manga((u0 + u1) / 2) < 0.12: continue
            P = []
            for u in (u0, u1):
                zt = C.regala(u); zd = C.cubierta(u)
                vd = 1 - 2 / math.pi * math.acos(min(1.0, max(0.0, 1 - (zd - C.fondo(u)) / max(1e-3, zt - C.fondo(u)))))
                P.append((C.punto(u, max(0.0, vd), s, g), C.punto(u, 1, s, g)))
            q = [P[0][0], P[1][0], P[1][1], P[0][1]]
            cara_fuera(m, q, (mat, mul(color, 0.72)), V((s * 5, C.y((u0 + u1) / 2), 0)))
            # la regala: la tapa de la borda
            q = [C.punto(u0, 1, s), C.punto(u1, 1, s), C.punto(u1, 1, s, g), C.punto(u0, 1, s, g)]
            cara_fuera(m, q, (mat, mul(color, 0.62)), V((0, C.y((u0 + u1) / 2), -5)))
    # la cubierta, de tablas a lo largo
    m.nueva()
    for i in range(nu):
        u0, u1 = us[i], us[i + 1]
        if C.manga(u0) < 0.1 or C.manga(u1) < 0.1: continue
        for k in range(6):
            a, b = -1 + 2 * k / 6, -1 + 2 * (k + 1) / 6
            q = [V((C.manga(u0) * a * 0.97, C.y(u0), C.cubierta(u0))), V((C.manga(u0) * b * 0.97, C.y(u0), C.cubierta(u0))),
                 V((C.manga(u1) * b * 0.97, C.y(u1), C.cubierta(u1))), V((C.manga(u1) * a * 0.97, C.y(u1), C.cubierta(u1)))]
            cara_fuera(m, q, ("Madera", mul((0.62, 0.48, 0.32), 0.9 + 0.12 * (k % 2))), V((0, C.y(u0), -5)))


def listones(m, C, vs, mat, g=0.05, u0=0.03, u1=0.97, n=40, fuera=0.012, tingladillo=False):
    """Las líneas de las tracas (o de los haces de papiro) a lo largo del casco, a las alturas v dadas. Con tingladillo,
    cada traca monta sobre la de abajo y el borde forma un escalón."""
    for s in (-1, 1):
        for k, v in enumerate(vs):
            col = mat(k) if callable(mat) else mat
            pts = []
            for i in range(n + 1):
                u = u0 + (u1 - u0) * i / n
                if C.manga(u) < 0.05: continue
                p = C.punto(u, v, s); q = C.punto(u, min(1.0, v + 0.02), s)
                nrm = V((s, 0, 0)) * 1.0 + (q - p).cross(V((0, 1, 0))).normalized() * 0.0
                pts.append(p + V((s * (fuera + (0.02 if tingladillo else 0.0)), 0, 0)))
            for a, b in zip(pts, pts[1:]): m.barra(a, b, g, col, seg=4)


def roda(m, C, pts_extra, g, mat, u_inicio=0.0):
    """El codaste o la roda: un madero que sigue el perfil del casco desde la quilla y sigue por los puntos dados."""
    pts = []
    for k in range(7):
        u = u_inicio + (0.06 if u_inicio < 0.5 else -0.06) * (1 - k / 6)
        pts.append(V((0, C.y(u), C.fondo(u) + (C.regala(u) - C.fondo(u)) * k / 6)))
    pts += [V(p) for p in pts_extra]
    for a, b in zip(pts, pts[1:]):
        m.barra(a, b, g, mat, seg=6)
    return pts


def tubo(m, pts, radios, mat, seg=10, cerrar=True):
    """Un tubo por los puntos (radio en cada uno)."""
    pts = [V(p) for p in pts]; aros = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        e1 = t.orthogonal().normalized(); e2 = t.cross(e1)
        r = radios[i]
        aros.append([p + (e1 * math.cos(2 * math.pi * j / seg) + e2 * math.sin(2 * math.pi * j / seg)) * r for j in range(seg)])
    m.nueva()
    c = sum(pts, V()) / len(pts)
    for A, B in zip(aros, aros[1:]):
        for j in range(seg):
            q = [A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j]]
            n = (q[1] - q[0]).cross(q[3] - q[0]); mid = sum(q, V()) / 4
            ce = pts[min(range(len(pts)), key=lambda i: (pts[i] - mid).length)]
            if n.dot(mid - ce) < 0: q = list(reversed(q))
            m.cara([tuple(x) for x in q], mat, suave=True)
    if cerrar:
        m.cara([tuple(x) for x in reversed(aros[0])], mat); m.cara([tuple(x) for x in aros[-1]], mat)


def escultura(m, A, color_de, voxel, tris, suave=4):
    verts, caras = A.fundir("esc", voxel=voxel, suave=suave, tris=tris, factor=0.45)
    m.nueva()
    for f in caras:
        P = [V(verts[i]) for i in f]
        m.cara([tuple(q) for q in P], color_de(sum(P, V()) / 3), suave=True)


def disco(m, c, normal, r, mat, grueso=0.03, seg=16, borde=None, umbo=None):
    """Un disco (escudo, ojo, emblema) de cara a «normal»."""
    n = V(normal).normalized()
    rot = n.to_track_quat("Z", "Y").to_matrix().to_4x4()
    M0 = m.M
    m.M = M0 @ Matrix.Translation(V(c)) @ rot
    try:
        m.cil(0, 0, -grueso / 2, r, grueso, mat, seg=seg)
        if borde: m.cil(0, 0, -grueso / 2 - 0.004, r * 1.04, grueso * 0.6, borde, seg=seg)
        if umbo: m.esfera(0, 0, grueso / 2, r * 0.25, umbo, seg=10, anillos=4, sz=0.6, media=True)
    finally:
        m.M = M0


def lamina_grid(m, filas, mat_de, dos=True):
    """Una lámina (vela, toldo) por una rejilla de puntos filas[i][j], por las dos caras."""
    for lado in ((1, -1) if dos else (1,)):
        m.nueva()
        for i in range(len(filas) - 1):
            for j in range(len(filas[0]) - 1):
                q = [filas[i][j], filas[i][j + 1], filas[i + 1][j + 1], filas[i + 1][j]]
                n = (q[1] - q[0]).cross(q[3] - q[0])
                off = n.normalized() * 0.008 * (0 if lado > 0 else 1) if n.length > 1e-9 else V()
                qq = [p - off for p in q]
                if lado < 0: qq = list(reversed(qq))
                m.cara([tuple(p) for p in qq], mat_de(i, j))


def vela_cuadra(m, y, z0, z1, ancho, color_de, bolsa=0.35, n=(44, 36), cuerda=CUERDA):
    """Vela cuadra colgada de la verga (en z1), hinchada hacia proa, con relingas."""
    nx, nz = n
    filas = []
    for i in range(nz + 1):
        t = i / nz; z = z1 - (z1 - z0) * t
        fila = []
        for j in range(nx + 1):
            s = -1 + 2 * j / nx
            w = ancho / 2 * (1 - 0.06 * t)
            hinch = bolsa * math.sin(math.pi * t ** 0.9) * (1 - 0.55 * s * s)
            fila.append(V((s * w, y - hinch, z)))
        filas.append(fila)
    lamina_grid(m, filas, lambda i, j: color_de(i, j, nx, nz))
    for fila in (filas[0], filas[-1]):
        for a, b in zip(fila, fila[1:]): m.barra(a, b, 0.035, cuerda, seg=4)
    return filas


def mastil(m, y, z0, alto, verga, g=0.14, mat=("Madera", (0.5, 0.36, 0.22)), cofa=False):
    m.barra((0, y, z0 - 0.2), (0, y, z0 + alto), g, mat, g * 0.7, seg=8)
    m.barra((-verga / 2, y - 0.08, z0 + alto * 0.93), (verga / 2, y - 0.08, z0 + alto * 0.93), g * 0.6, mat, seg=6)
    if cofa:
        m.cil(0, y, z0 + alto * 0.98, 0.32, 0.36, ("Madera", (0.5, 0.36, 0.22)), seg=12)


def jarcia(m, C, y, z_top, n=2):
    """Estay a proa y a popa, y obenques a las bordas."""
    m.barra((0, y, z_top), (0, C.y(0.04), C.regala(0.04)), 0.025, CUERDA, seg=4)
    m.barra((0, y, z_top), (0, C.y(0.95), C.regala(0.95)), 0.025, CUERDA, seg=4)
    for s in (-1, 1):
        for k in range(n):
            u = (y + C.L / 2) / C.L + 0.05 + 0.06 * k
            m.barra((0, y, z_top * 0.96), (s * C.manga(u) * 0.95, C.y(u), C.regala(u)), 0.02, CUERDA, seg=4)


def remos(n, C, u0, u1, largo, z_off=-0.12, bancos=1, abre=0.0, color=(0.52, 0.38, 0.22)):
    """Los remos: [(nombre, escálamo, dirección, largo, color)]: el juego los mueve alrededor del escálamo."""
    out = []
    for b in range(bancos):
        for k in range(n):
            u = u0 + (u1 - u0) * (k + 0.5 * (b % 2)) / max(1, n - 1 + 0.5 * (bancos > 1))
            for s, L in ((1, "I"), (-1, "D")):
                p = C.punto(u, 1, s) + V((0, 0, z_off - 0.32 * b))
                p.x = s * (C.manga(u) + 0.02 + 0.04 * b)
                d = V((s * math.cos(math.radians(32 + 6 * b)), abre, -math.sin(math.radians(32 + 6 * b)))).normalized()
                out.append(("remo_%s_%d" % (L, b * n + k + 1), p, d, largo * (1 + 0.12 * b), color))
    return out


def timones(C, largo=3.2, u=0.9):
    out = []
    for s, L in ((1, "I"), (-1, "D")):
        p = C.punto(u, 1, s) + V((s * 0.05, 0, -0.1))
        d = V((s * 0.35, 0.55, -0.76)).normalized()
        out.append(("timon_" + L, p, d, largo, (0.45, 0.32, 0.2)))
    return out


def pieza_remo(nombre, d, largo, color, pala=1.0, timon=False):
    """Un remo con el origen en el escálamo: caña, puño hacia dentro y la pala al final."""
    m = Pieza(len(nombre) * 7)
    dentro = 0.9 if not timon else 0.6
    m.barra(-d * dentro, d * largo, 0.07 if not timon else 0.11, ("Madera", color), 0.06, seg=6)
    lat = d.cross(V((0, 0, 1))).normalized()
    if lat.length < 1e-6: lat = V((0, 1, 0))
    pw = (0.24 if not timon else 0.42) * pala; pl = (0.9 if not timon else 1.3) * pala
    a = d * (largo - pl); b = d * (largo + 0.05)
    n = lat.cross(d).normalized()
    q = [a - lat * pw * 0.35, b - lat * pw / 2, b + lat * pw / 2, a + lat * pw * 0.35]
    for sg in (1, -1):
        m.nueva()
        qq = [p + n * 0.012 * sg for p in q]
        if (qq[1] - qq[0]).cross(qq[3] - qq[0]).dot(n * sg) < 0: qq = list(reversed(qq))
        m.cara([tuple(p) for p in qq], ("Madera", mul(color, 0.92)))
    return m


def escudos(m, C, u0, u1, n, colores, r=0.42, z_off=-0.18, umbo=BRONCE, borde=None):
    for k in range(n):
        u = u0 + (u1 - u0) * k / max(1, n - 1)
        for s in (-1, 1):
            p = C.punto(u, 1, s) + V((s * 0.06, 0, z_off))
            disco(m, p, V((s, 0, 0.15)), r, ("Madera", colores[(k + (s > 0)) % len(colores)]), 0.05, 16, borde, umbo)


def ojo_proa(m, C, u=0.07, k=0.62, r=0.32, blanco=(0.95, 0.93, 0.86), iris=(0.12, 0.16, 0.38)):
    """El ojo pintado a proa: almendrado, con el párpado negro, el iris y la pupila, pegado al casco."""
    for s in (-1, 1):
        p = C.punto(u, k, s); q = C.punto(u + 0.01, k, s)
        nrm = V((s, -(q - p).x * s * 0.0 - 0.35 * (1 if u < 0.5 else -1), 0.05)).normalized()
        fu = (q - p).normalized()
        lat = nrm.cross(V((0, 0, 1))).normalized()
        if lat.dot(fu) < 0: lat = -lat
        up = lat.cross(nrm).normalized()
        if up.z < 0: up = -up
        def anillo(rx, rz, off, mat, n=20):
            c = p + nrm * off
            pts = [c + lat * (math.cos(2 * math.pi * k_ / n) * rx) + up * (math.sin(2 * math.pi * k_ / n) * rz * (1 - 0.35 * math.cos(2 * math.pi * k_ / n) ** 2)) for k_ in range(n)]
            m.nueva()
            for a_, b_ in zip(pts, pts[1:] + pts[:1]): cara_fuera(m, [c, a_, b_], mat, c - nrm)
        anillo(r * 1.5, r * 0.78, 0.03, ("Liso", (0.05, 0.04, 0.04)))
        anillo(r * 1.32, r * 0.62, 0.04, ("Liso", blanco))
        anillo(r * 0.5, r * 0.5, 0.05, ("Liso", iris), 14)
        anillo(r * 0.24, r * 0.24, 0.06, ("Liso", (0.02, 0.02, 0.02)), 10)


def espolon(m, C, mat=BRONCE, largo=1.6):
    """El espolón de bronce en la línea de agua: una vaina que abraza la roda y se alarga en un pico con tres aletas
    horizontales (la del medio, la más larga), como los de Atlit."""
    z = C.fondo(0.0) + 0.42
    b = V((0, C.y(0.0) + 0.25, z)); t = V((0, C.y(0.0) - largo, z))
    A = Escultor()
    A.elipsoide(b + V((0, -0.2, 0.05)), (0.3, 0.55, 0.42))                       # la vaina sobre la roda
    A.tubo([b, b.lerp(t, 0.5), t + V((0, 0.12, 0))], [(0.24, 0.28), (0.16, 0.2), (0.07, 0.08)], seg=12)
    for dz, w, l in ((-0.2, 0.3, 0.85), (0.0, 0.36, 1.0), (0.2, 0.3, 0.85)):     # las aletas
        A.tubo([b + V((0, 0, dz)), b.lerp(t, 0.5 * l) + V((0, 0, dz * 0.8)), b.lerp(t, l) + V((0, 0, dz * 0.55))],
               [(w, 0.075), (w * 0.8, 0.06), (0.06, 0.04)], seg=10)
    A.elipsoide(b + V((0, 0.12, 0.5)), (0.2, 0.16, 0.12))                         # el proembolion (el espolón pequeño de arriba)
    escultura(m, A, lambda p: mat, 0.018, 4000, suave=2)


def mangonel(m, c, rot=0.0, madera=("Madera", (0.45, 0.32, 0.2))):
    """Un mangonel de cubierta: bastidor, eje con la madeja, el brazo echado atrás con su cuchara y el tope."""
    with m.en(*c, rot=rot):
        for s in (-1, 1):
            m.barra((s * 0.5, -0.9, 0.0), (s * 0.5, 0.9, 0.0), 0.16, madera, seg=4)
            m.barra((s * 0.5, -0.2, 0.0), (s * 0.5, 0.0, 1.0), 0.13, madera, seg=4)
            m.barra((s * 0.5, 0.4, 0.0), (s * 0.5, 0.0, 1.0), 0.13, madera, seg=4)
        m.barra((-0.6, 0.0, 1.0), (0.6, 0.0, 1.0), 0.14, madera, seg=4)
        m.barra((-0.6, 0.7, 0.25), (0.6, 0.7, 0.25), 0.18, CUERDA, seg=8)
        m.barra((0, 0.7, 0.25), (0, -0.55, 1.35), 0.12, madera, 0.09, seg=6)
        m.cil(0, -0.6, 1.3, 0.22, 0.12, ("Cuero", (0.36, 0.22, 0.12)), seg=10)
        m.esfera(0, -0.6, 1.48, 0.16, ("Roca", (0.6, 0.58, 0.55)), seg=8, anillos=5)


def balista(m, c, rot=0.0):
    with m.en(*c, rot=rot):
        m.barra((0, 0, 0), (0, 0, 0.8), 0.14, ("Madera", (0.45, 0.32, 0.2)), seg=6)
        m.barra((0, 0.6, 0.85), (0, -1.2, 0.95), 0.16, ("Madera", (0.5, 0.36, 0.22)), seg=4)
        for s in (-1, 1):
            m.barra((s * 0.12, -0.8, 0.92), (s * 0.85, -0.55, 0.95), 0.08, ("Madera", (0.5, 0.36, 0.22)), 0.06, seg=5)
            m.barra((s * 0.85, -0.55, 0.95), (0, 0.4, 0.94), 0.02, CUERDA, seg=3)
            m.cil(s * 0.16, -0.8, 0.8, 0.12, 0.3, ("Cuero", (0.3, 0.2, 0.1)), seg=8)
        m.barra((0, -0.4, 1.0), (0, -1.45, 1.0), 0.04, HIERRO, 0.01, seg=4)


def cabeza_dragon(m, base, alto, color, dientes=(0.9, 0.86, 0.74), ojos=(0.95, 0.65, 0.15), adelante=1):
    """La cabeza de dragón tallada de la roda: el cuello que sube y se curva, la cabeza con las fauces abiertas, cuernos y crin."""
    b = V(base); f = V((0, -adelante, 0))
    pts = [b, b + V((0, 0, alto * 0.35)) + f * 0.15, b + V((0, 0, alto * 0.7)) + f * 0.15, b + V((0, 0, alto * 0.95)) + f * 0.4]
    A = Escultor()
    A.tubo(pts, [(0.2, 0.22), (0.18, 0.2), (0.17, 0.19), (0.17, 0.19)], seg=12)
    h = pts[-1]
    A.elipsoide(h + f * 0.1 + V((0, 0, 0.05)), (0.2, 0.3, 0.2))
    A.tubo([h + f * 0.2 + V((0, 0, 0.08)), h + f * 0.55 + V((0, 0, 0.06)), h + f * 0.8 + V((0, 0, 0.04))], [(0.14, 0.1), (0.11, 0.08), (0.08, 0.07)], seg=10)
    A.tubo([h + f * 0.2 - V((0, 0, 0.08)), h + f * 0.5 - V((0, 0, 0.18)), h + f * 0.72 - V((0, 0, 0.26))], [(0.12, 0.06), (0.09, 0.05), (0.06, 0.04)], seg=10)
    for s in (-1, 1):
        A.elipsoide(h + f * 0.25 + V((s * 0.13, 0, 0.17)), (0.06, 0.1, 0.05))
    escultura(m, A, lambda p: ("Madera", color), 0.025, 2600)
    for s in (-1, 1):
        m.esfera(*(h + f * 0.28 + V((s * 0.17, 0, 0.16))), 0.05, ("Brillo", ojos), seg=8, anillos=5)
        m.barra(h + f * 0.05 + V((s * 0.12, 0, 0.18)), h - f * 0.45 + V((s * 0.2, 0, 0.5)), 0.08, ("Madera", mul(color, 0.8)), 0.01, seg=5)
        for k in range(4):
            p = h + f * (0.35 + 0.12 * k) + V((s * 0.08, 0, -0.03))
            m.barra(p, p - V((0, 0, 0.1)), 0.04, ("Liso", dientes), 0.004, seg=4)
    for k in range(6):          # la crin por la nuca y el cuello
        p = pts[1].lerp(h, k / 5) - f * 0.17
        m.barra(p, p - f * 0.35 + V((0, 0, 0.1)), 0.12, ("Madera", mul(color, 0.75)), 0.01, seg=4)


def cabeza_caballo(m, base, color, adelante=1):
    """El mascarón de cabeza de caballo de los barcos de Zahar (los «caballos» de los mercaderes de la costa)."""
    b = V(base); f = V((0, -adelante, 0))
    A = Escultor()
    A.tubo([b, b + V((0, 0, 0.45)) + f * 0.1, b + V((0, 0, 0.8)) + f * 0.3], [(0.17, 0.2), (0.15, 0.18), (0.13, 0.15)], seg=12)
    h = b + V((0, 0, 0.8)) + f * 0.3
    A.elipsoide(h + f * 0.08 + V((0, 0, 0.05)), (0.15, 0.2, 0.16))
    A.tubo([h + f * 0.15, h + f * 0.45 - V((0, 0, 0.12)), h + f * 0.6 - V((0, 0, 0.2))], [(0.12, 0.13), (0.09, 0.1), (0.08, 0.08)], seg=10)
    for s in (-1, 1):
        A.tubo([h + V((s * 0.08, 0, 0.18)), h + V((s * 0.1, 0.04, 0.32))], [(0.04, 0.03), (0.01, 0.01)], seg=6)
    escultura(m, A, lambda p: ("Madera", color), 0.022, 2200)
    for s in (-1, 1):
        m.esfera(*(h + f * 0.18 + V((s * 0.14, 0, 0.1))), 0.035, ("Liso", (0.05, 0.05, 0.05)), seg=8, anillos=4)
    for k in range(7):
        p = b.lerp(h, k / 6) - f * 0.15 + V((0, 0, 0.1))
        m.barra(p, p - f * 0.2 + V((0, 0, 0.06)), 0.1, ORO, 0.01, seg=4)


def loto(m, base, alto, color, curva=1.0, adelante=-1, oro=ORO):
    """La flor de loto del codaste egipcio: un haz que sube, se curva hacia dentro y se abre en una umbela."""
    b = V(base); f = V((0, adelante, 0))
    pts = [b + V((0, 0, alto * t)) + f * (-0.6 * curva * t * t) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    pts.append(pts[-1] + f * (-0.35 * curva) + V((0, 0, -0.2)))
    tubo(m, pts, [0.3, 0.27, 0.23, 0.2, 0.18, 0.16], ("Paja", color), seg=10)
    for k in range(5):
        m.torno(pts[k].x, pts[k].y, [(0.32 - 0.03 * k, pts[k].z - 0.04), (0.34 - 0.03 * k, pts[k].z), (0.32 - 0.03 * k, pts[k].z + 0.04)], oro, 12, abajo=False)
    t = pts[-1]
    for k in range(10):          # la umbela
        a = 2 * math.pi * k / 10
        d = V((math.cos(a) * 0.4, math.sin(a) * 0.4, -0.6)).normalized()
        m.barra(t, t + d * 0.35, 0.06, ("Paja", mul(color, 1.1)), 0.13, seg=4)


def amarres(m, C, us, color=CUERDA):
    """Las ligaduras de los haces de papiro: aros alrededor del casco."""
    for u in us:
        pts = [C.punto(u, k / 8, 1) for k in range(9)][::-1] + [C.punto(u, k / 8, -1) for k in range(1, 9)]
        for a, b in zip(pts, pts[1:]):
            m.barra(a + (a - V((0, a.y, C.regala(u) * 0.5))).normalized() * 0.13, b + (b - V((0, b.y, C.regala(u) * 0.5))).normalized() * 0.12, 0.03, ("Cuero", (0.3, 0.2, 0.12)), seg=4)


def toldo(m, y0, y1, ancho, z, colores, postes=("Madera", (0.5, 0.36, 0.22))):
    """Un toldo a rayas sobre cuatro postes."""
    for sx in (-1, 1):
        for yy in (y0, y1):
            m.barra((sx * ancho / 2, yy, z - 1.7), (sx * ancho / 2, yy, z), 0.08, postes, seg=4)
    filas = []
    for i in range(5):
        y = y0 + (y1 - y0) * i / 4
        filas.append([V((-ancho / 2 + ancho * j / 6, y, z + 0.18 * math.sin(math.pi * j / 6))) for j in range(7)])
    lamina_grid(m, filas, lambda i, j: ("Tela", colores[j % len(colores)]))


def ollas_fuego(m, C, n=2):
    """Las ollas de fuego colgadas de botalones a proa (la nave de fuego): hierro, cadena y la brasa encendida."""
    for s in (-1, 1):
        b = V((s * C.manga(0.18) * 0.8, C.y(0.18), C.regala(0.18)))
        t = b + V((s * 0.6, -2.2, 0.9))
        m.barra(b, t, 0.14, ("Madera", (0.3, 0.22, 0.15)), 0.1, seg=6)
        m.barra(t, t - V((0, 0, 0.8)), 0.03, HIERRO, seg=4)
        c = t - V((0, 0, 1.0))
        m.esfera(*c, 0.32, HIERRO, seg=10, anillos=6, sz=0.8)
        m.esfera(*(c + V((0, 0, 0.18))), 0.26, ("Fuego", (1.0, 0.5, 0.12)), seg=10, anillos=5, sz=0.7)
        m.barra(c + V((0, 0, 0.2)), c + V((0.05, 0, 0.75)), 0.32, ("Fuego", (1.0, 0.75, 0.2)), 0.02, seg=6)


def rayas(c1, c2, ancho=1):
    return lambda i, j, nx, nz: ("Lona", c1 if ((j * 8 // nx) // ancho) % 2 == 0 else c2)


def con_emblema(base, emblema, r=0.3):
    def f(i, j, nx, nz):
        x = (j + 0.5) / nx - 0.5; z = (i + 0.5) / nz - 0.45
        d = math.sqrt(x * x + z * z) / (r * 0.5)
        if d < 0.62 or 0.8 < d < 1.0: return ("Lona", emblema)          # el disco y el aro (el sol del Imperio)
        a = math.atan2(z, x)
        if 1.0 <= d < 1.5 and math.cos(a * 12) > 0.55: return ("Lona", emblema)   # los rayos
        return base(i, j, nx, nz)
    return f


# ───────────────────────── los barcos ─────────────────────────

def liburna(m):
    """Liburna del Imperio: birreme ligera y rápida de la classis: casco fino de tracas rojas y ocres, espolón de bronce,
    ojos pintados a proa, el codaste en voluta (aplustre) y vela con el emblema."""
    C = Casco(15, 3.0, 1.55, proa=0.5, popa=1.0, quilla=0.3)
    casco(m, C, (0.55, 0.22, 0.14), (0.72, 0.5, 0.26), cinta=(2, (0.18, 0.14, 0.12)))
    roda(m, C, [(0, C.y(0) - 0.3, C.regala(0) + 0.6)], 0.22, ("Madera", (0.4, 0.26, 0.16)))
    aplustre(m, C, (0.4, 0.26, 0.16))
    espolon(m, C, largo=1.4); ojo_proa(m, C)
    escudos(m, C, 0.3, 0.72, 6, [(0.62, 0.12, 0.1), (0.62, 0.12, 0.1)], r=0.4, borde=ORO, umbo=ORO)
    mastil(m, -0.6, C.cubierta(0.45), 7.5, 5.8)
    vela_cuadra(m, -0.75, C.cubierta(0.45) + 2.3, C.cubierta(0.45) + 7.0, 5.4, con_emblema(rayas((0.92, 0.88, 0.78), (0.92, 0.88, 0.78)), (0.62, 0.12, 0.1)))
    jarcia(m, C, -0.6, C.cubierta(0.45) + 7.4)
    return C, remos(9, C, 0.2, 0.78, 4.0, bancos=2) + timones(C), V((0, -2.5, C.cubierta(0.3) + 0.3))


def aplustre(m, C, color, alto=1.6):
    """La popa en voluta de las naves del Imperio: el codaste sube, se curva hacia proa y se abre en abanico."""
    u = 1.0
    b = V((0, C.y(u), C.regala(u)))
    pts = [b + V((0, 0.2 * t, alto * t - 0.4 * t ** 3)) + V((0, -0.9 * t ** 3, 0)) for t in (0, 0.3, 0.55, 0.8, 1.0)]
    tubo(m, pts, [0.22, 0.2, 0.17, 0.14, 0.1], ("Madera", color), seg=8)
    t = pts[-1]
    for k in range(5):
        a = math.radians(-40 + 20 * k)
        m.barra(t, t + V((math.sin(a) * 0.6, -0.2, 0.25 + 0.1 * math.cos(a))), 0.07, ("Madera", mul(color, 1.1)), 0.04, seg=4)
    m.esfera(*t, 0.14, ORO, seg=8, anillos=5)


def trirreme(m):
    """El trirreme, buque de guerra de la classis: tres órdenes de remos, gran espolón de bronce, ojos y franja roja,
    una torre de combate a proa con su balista, el aplustre dorado y vela grande con el emblema."""
    C = Casco(21, 3.8, 2.0, proa=0.6, popa=1.3, quilla=0.3)
    casco(m, C, (0.58, 0.2, 0.13), (0.42, 0.3, 0.22), cinta=(2, (0.82, 0.68, 0.3)))
    roda(m, C, [(0, C.y(0) - 0.35, C.regala(0) + 0.7)], 0.26, ("Madera", (0.4, 0.26, 0.16)))
    aplustre(m, C, (0.4, 0.26, 0.16), 2.2)
    espolon(m, C, largo=2.0); ojo_proa(m, C, r=0.4)
    escudos(m, C, 0.28, 0.76, 8, [(0.62, 0.12, 0.1)], r=0.45, borde=ORO, umbo=ORO)
    zt = C.cubierta(0.2)
    yt = C.y(0.2); h = 1.5
    for sx in (-1, 1):                  # la torre de combate: cuatro postes, la plataforma y la barandilla con escudos
        for sy in (-1, 1):
            m.barra((sx * 0.85, yt + sy * 0.85, zt), (sx * 0.8, yt + sy * 0.8, zt + h + 0.6), 0.1, ("Madera", (0.5, 0.36, 0.22)), seg=5)
    m.caja(0, yt, zt + h, 1.9, 1.9, 0.12, ("Madera", (0.58, 0.43, 0.27)))
    for sx, sy, rx in ((0, -1, 0), (0, 1, 0), (-1, 0, 90), (1, 0, 90)):
        m.caja(sx * 0.9, yt + sy * 0.9, zt + h + 0.12, 1.9 if rx == 0 else 0.08, 0.08 if rx == 0 else 1.9, 0.5, ("Tela", (0.62, 0.12, 0.1)))
        m.caja(sx * 0.93, yt + sy * 0.93, zt + h + 0.6, 1.95 if rx == 0 else 0.1, 0.1 if rx == 0 else 1.95, 0.08, ORO)
    for sx, sy in ((0, -1), (-1, 0), (1, 0)):
        for k in (-1, 1):
            c = V((sx * 0.98 + (k * 0.48 if sx == 0 else 0), yt + sy * 0.98 + (k * 0.48 if sy == 0 else 0), zt + h + 0.38))
            disco(m, c, V((sx, sy, 0)), 0.3, ("Madera", (0.62, 0.12, 0.1)), 0.05, 14, ORO, ORO)
    balista(m, (0, yt, zt + h + 0.06))
    mastil(m, 0.0, C.cubierta(0.5), 9.5, 7.6)
    vela_cuadra(m, -0.15, C.cubierta(0.5) + 2.8, C.cubierta(0.5) + 8.9, 7.2, con_emblema(rayas((0.9, 0.86, 0.76), (0.62, 0.12, 0.1), 3), (0.85, 0.66, 0.25), 0.32))
    jarcia(m, C, 0.0, C.cubierta(0.5) + 9.3)
    return C, remos(11, C, 0.22, 0.8, 4.4, bancos=3) + timones(C, 3.8), V((0, C.y(0.2), zt + 2.1))


def desembarco(m):
    """Transporte de desembarco del Imperio: casco ancho y alto de popa, una rampa a proa, los escudos rojos de la infantería
    de marina en la borda y un toldo a popa."""
    C = Casco(16, 4.4, 1.8, proa=0.4, popa=1.2, quilla=0.2, lleno=0.45)
    casco(m, C, (0.5, 0.34, 0.2), (0.44, 0.3, 0.18), cinta=(1, (0.62, 0.12, 0.1)))
    roda(m, C, [(0, C.y(0) - 0.2, C.regala(0) + 0.4)], 0.22, ("Madera", (0.4, 0.26, 0.16)))
    aplustre(m, C, (0.4, 0.26, 0.16), 1.4)
    escudos(m, C, 0.2, 0.75, 7, [(0.62, 0.12, 0.1)], r=0.5, borde=ORO, umbo=ORO)
    y = C.y(0.05)
    m.caja(0, y - 0.2, C.cubierta(0.1), 1.6, 0.18, 2.4, ("Madera", (0.55, 0.4, 0.26)), rot=0)
    toldo(m, C.y(0.72), C.y(0.9), 2.8, C.cubierta(0.8) + 2.0, [(0.62, 0.12, 0.1), (0.9, 0.86, 0.76)])
    mastil(m, -0.5, C.cubierta(0.45), 7.0, 5.4)
    vela_cuadra(m, -0.65, C.cubierta(0.45) + 2.2, C.cubierta(0.45) + 6.5, 5.0, rayas((0.9, 0.86, 0.76), (0.62, 0.12, 0.1), 2))
    jarcia(m, C, -0.5, C.cubierta(0.45) + 6.9)
    return C, remos(6, C, 0.25, 0.7, 3.8) + timones(C), V((0, 0, C.cubierta(0.5) + 0.3))


def currach(m):
    """Currach de Avalorn: barca de cueros cosidos sobre un armazón de mimbre, con las costillas marcándose, la borda de
    varas trenzadas, remos largos y una vela pequeña de cuero."""
    C = Casco(10, 2.4, 1.15, proa=0.45, popa=0.3, quilla=0.4, lleno=0.5, plano=0.3)
    cuero = (0.48, 0.34, 0.2)
    casco(m, C, cuero, mul(cuero, 0.94), obra_viva=(0.22, 0.16, 0.1), mat="Cuero", cinta=(1, (0.52, 0.44, 0.28)))
    for k in range(1, 12):          # las costillas que se marcan bajo el cuero
        u = k / 12
        pts = [C.punto(u, j / 6, 1) for j in range(7)][::-1] + [C.punto(u, j / 6, -1) for j in range(1, 7)]
        for a, b in zip(pts, pts[1:]):
            m.barra(a + V((math.copysign(0.03, a.x or 1), 0, -0.01)), b + V((math.copysign(0.03, b.x or 1), 0, -0.01)), 0.05, ("Cuero", mul(cuero, 0.8)), seg=4)
    for s in (-1, 1):                # la borda de mimbre
        pts = [C.punto(k / 20, 1, s) + V((0, 0, 0.04)) for k in range(21)]
        for a, b in zip(pts, pts[1:]): m.barra(a, b, 0.12, ("Paja", (0.58, 0.46, 0.28)), seg=6)
    mastil(m, -0.8, C.cubierta(0.4), 5.0, 3.6, g=0.11)
    vela_cuadra(m, -0.9, C.cubierta(0.4) + 1.6, C.cubierta(0.4) + 4.7, 3.4, lambda i, j, nx, nz: ("Cuero", (0.52, 0.36, 0.22) if ((i * 7 // nz) + (j * 8 // nx)) % 3 else (0.42, 0.28, 0.16)), bolsa=0.25)
    jarcia(m, C, -0.8, C.cubierta(0.4) + 4.9, 1)
    for k in range(3):               # los escudos de los arqueros, de colores de clan
        disco(m, C.punto(0.3 + 0.2 * k, 1, 1) + V((0.05, 0, -0.1)), V((1, 0, 0.15)), 0.32, ("Madera", [(0.2, 0.36, 0.2), (0.7, 0.55, 0.2), (0.45, 0.15, 0.12)][k]), 0.04, 14, None, BRONCE)
        disco(m, C.punto(0.4 + 0.2 * k, 1, -1) + V((-0.05, 0, -0.1)), V((-1, 0, 0.15)), 0.32, ("Madera", [(0.45, 0.15, 0.12), (0.2, 0.36, 0.2), (0.7, 0.55, 0.2)][k]), 0.04, 14, None, BRONCE)
    return C, remos(4, C, 0.25, 0.7, 3.2) + timones(C, 2.6, 0.92), V((0, -1.0, C.cubierta(0.35) + 0.3))


def galeraAvalorn(m):
    """La nave alta de Avalorn: casco de roble de bordas altas, clavado con hierro, una vela de cuero con el árbol del clan,
    castillos a proa y popa, y un mangonel en cubierta."""
    C = Casco(18, 5.0, 2.6, proa=0.9, popa=1.0, quilla=0.15, lleno=0.45, plano=0.4)
    roble = (0.42, 0.3, 0.18)
    casco(m, C, roble, mul(roble, 0.88), obra_viva=(0.14, 0.11, 0.09), cinta=(2, (0.2, 0.32, 0.2)))
    for k in range(9):               # los clavos de hierro en la cinta
        for s in (-1, 1):
            m.esfera(*(C.punto(0.12 + 0.09 * k, 0.86, s) + V((s * 0.03, 0, 0))), 0.06, HIERRO, seg=6, anillos=3)
    for u, h in ((0.12, 1.4), (0.86, 1.6)):
        zc = C.cubierta(u)
        m.caja(0, C.y(u), zc, C.manga(u) * 1.7, 2.4, h, ("Madera", mul(roble, 1.1)), bis=False)
        for k in range(5):
            m.caja(-C.manga(u) * 0.8 + C.manga(u) * 0.4 * k, C.y(u) - 1.15, zc + h, 0.3, 0.12, 0.4, ("Madera", mul(roble, 1.2)))
    mangonel(m, (0, C.y(0.45), C.cubierta(0.45)), rot=0)
    mastil(m, 0.6, C.cubierta(0.55), 10.0, 7.0, g=0.18)
    arbol = (0.2, 0.36, 0.2)
    def vela(i, j, nx, nz):
        x = (j + 0.5) / nx - 0.5; z = (i + 0.5) / nz
        if abs(x) < 0.06 and 0.35 < z < 0.85: return ("Cuero", (0.3, 0.2, 0.1))
        if (x * x + (z - 0.38) ** 2) < 0.04: return ("Cuero", arbol)
        return ("Cuero", (0.6, 0.44, 0.26) if ((i * 7 // nz) % 2) else (0.56, 0.4, 0.24))
    vela_cuadra(m, 0.45, C.cubierta(0.55) + 3.0, C.cubierta(0.55) + 9.4, 6.6, vela, bolsa=0.45)
    jarcia(m, C, 0.6, C.cubierta(0.55) + 9.8, 3)
    escudos(m, C, 0.28, 0.72, 5, [(0.2, 0.36, 0.2), (0.7, 0.55, 0.2)], r=0.45, umbo=BRONCE)
    return C, timones(C, 3.6, 0.93), V((0, C.y(0.45), C.cubierta(0.45) + 1.4))


def barcaza(m):
    """Barcaza de desembarco de Avalorn: chata y ancha, de tablas solapadas, con proa baja para varar en la playa, los
    escudos de los guerreros de clan y una vela de franjas verdes y ocres."""
    C = Casco(13, 4.4, 1.5, proa=0.2, popa=0.5, quilla=0.08, lleno=0.35, plano=0.6)
    casco(m, C, (0.46, 0.34, 0.2), (0.38, 0.27, 0.16), cinta=(1, (0.2, 0.36, 0.2)))
    escudos(m, C, 0.2, 0.8, 6, [(0.2, 0.36, 0.2), (0.7, 0.55, 0.2), (0.45, 0.15, 0.12)], r=0.48, umbo=BRONCE)
    mastil(m, -0.3, C.cubierta(0.5), 6.0, 4.6)
    vela_cuadra(m, -0.45, C.cubierta(0.5) + 2.0, C.cubierta(0.5) + 5.6, 4.4, rayas((0.2, 0.36, 0.2), (0.75, 0.6, 0.3), 2))
    jarcia(m, C, -0.3, C.cubierta(0.5) + 5.9)
    return C, remos(5, C, 0.2, 0.75, 3.4) + timones(C, 3.0), V((0, 0, C.cubierta(0.5) + 0.3))


def nordico(m, C, color, escudo_cols, cabeza=True, vela=((0.75, 0.12, 0.1), (0.92, 0.88, 0.78)), alto_roda=2.0, mastil_h=8.0, verga=6.0):
    """Lo común de los barcos de Nordmark: tingladillo, roda y codaste altos en espiral (la roda, con cabeza de dragón),
    escudos en la borda, vela de franjas."""
    casco(m, C, color, mul(color, 0.84), obra_viva=(0.1, 0.08, 0.07), linea=0.25, nv=11, tingladillo=True)
    pr = roda(m, C, [(0, C.y(0) - 0.4, C.regala(0) + alto_roda * 0.4), (0, C.y(0) - 0.55, C.regala(0) + alto_roda * 0.7)], 0.24, ("Madera", mul(color, 0.85)))
    if cabeza: cabeza_dragon(m, pr[-1], alto_roda * 0.55, mul(color, 0.8))
    pa = roda(m, C, [(0, C.y(1) + 0.4, C.regala(1) + alto_roda * 0.4), (0, C.y(1) + 0.5, C.regala(1) + alto_roda * 0.75),
                     (0, C.y(1) + 0.25, C.regala(1) + alto_roda * 0.95), (0, C.y(1) + 0.05, C.regala(1) + alto_roda * 0.85)], 0.22, ("Madera", mul(color, 0.85)), u_inicio=1.0)
    escudos(m, C, 0.22, 0.78, 8, escudo_cols, r=0.42, z_off=-0.12, umbo=HIERRO)
    mastil(m, 0.0, C.cubierta(0.5), mastil_h, verga)
    vela_cuadra(m, -0.15, C.cubierta(0.5) + 2.2, C.cubierta(0.5) + mastil_h * 0.92, verga * 0.95, rayas(vela[0], vela[1], 1), bolsa=0.5)
    jarcia(m, C, 0.0, C.cubierta(0.5) + mastil_h * 0.97)


def snekkja(m):
    """Snekkja: barco largo y estrecho de Nordmark, bajo de borda, veloz, con roda de dragón y vela de franjas rojas."""
    C = Casco(17, 2.8, 1.25, proa=1.5, popa=1.4, quilla=0.4)
    nordico(m, C, (0.5, 0.36, 0.22), [(0.75, 0.12, 0.1), (0.92, 0.82, 0.3), (0.15, 0.25, 0.45)], alto_roda=1.8, mastil_h=7.0, verga=5.2)
    return C, remos(10, C, 0.18, 0.82, 3.6, z_off=-0.25), V((0, -2.0, C.cubierta(0.35) + 0.3))


def skeid(m):
    """Skeid: el mayor barco de guerra del norte: largo, con dos lanzadores en cubierta, cabeza de dragón dorada y una
    gran vela de rombos."""
    C = Casco(24, 4.2, 1.65, proa=1.8, popa=1.7, quilla=0.35)
    nordico(m, C, (0.38, 0.28, 0.18), [(0.75, 0.12, 0.1), (0.92, 0.82, 0.3), (0.1, 0.1, 0.1)], alto_roda=2.6,
            vela=((0.75, 0.12, 0.1), (0.15, 0.25, 0.45)), mastil_h=10.0, verga=7.8)
    mangonel(m, (0, C.y(0.25), C.cubierta(0.25)), rot=0)
    mangonel(m, (0, C.y(0.72), C.cubierta(0.72)), rot=0)
    return C, remos(13, C, 0.16, 0.84, 4.2, z_off=-0.25), V((0, C.y(0.25), C.cubierta(0.25) + 1.4))


def drakkar(m):
    """Drakkar de Nordvyr: alto de roda y codaste, cabeza de dragón con las fauces abiertas, escudos negros y amarillos,
    vela blanca y roja."""
    C = Casco(19, 3.6, 1.55, proa=1.9, popa=1.8, quilla=0.38)
    nordico(m, C, (0.44, 0.32, 0.2), [(0.1, 0.1, 0.1), (0.92, 0.8, 0.28)], alto_roda=2.4, vela=((0.92, 0.88, 0.78), (0.75, 0.12, 0.1)))
    return C, remos(10, C, 0.18, 0.82, 3.8, z_off=-0.25), V((0, 0, C.cubierta(0.5) + 0.3))


def zahar_comun(m, C, color, banda, vela):
    casco(m, C, color, mul(color, 0.86), obra_viva=(0.14, 0.12, 0.12), cinta=(2, banda))
    pr = roda(m, C, [(0, C.y(0) - 0.25, C.regala(0) + 0.5)], 0.22, ("Madera", mul(color, 0.85)))
    cabeza_caballo(m, pr[-1], mul(color, 0.9))
    pa = roda(m, C, [(0, C.y(1) + 0.35, C.regala(1) + 0.7), (0, C.y(1) + 0.3, C.regala(1) + 1.3), (0, C.y(1) - 0.1, C.regala(1) + 1.7)], 0.2,
              ("Madera", mul(color, 0.85)), u_inicio=1.0)
    m.esfera(*pa[-1], 0.16, ORO, seg=8, anillos=5)
    for k in range(10):          # la cinta de rombos dorados
        u = 0.15 + 0.07 * k
        for s in (-1, 1):
            disco(m, C.punto(u, 0.88, s) + V((s * 0.03, 0, 0)), V((s, 0, 0)), 0.14, ORO, 0.02, 4)


def galeraLigera(m):
    """Galera ligera de Zahar: casco negro de pez con la cinta azul y rombos de oro, cabeza de caballo a proa, el codaste
    curvo, escudos de mimbre de los arqueros y vela de franjas azules y blancas."""
    C = Casco(16, 2.9, 1.5, proa=0.5, popa=1.0, quilla=0.3)
    zahar_comun(m, C, (0.18, 0.14, 0.12), (0.15, 0.3, 0.6), None)
    espolon(m, C, mat=BRONCE, largo=1.0)
    for k in range(6):
        for s in (-1, 1):
            disco(m, C.punto(0.28 + 0.09 * k, 1, s) + V((s * 0.05, 0, -0.12)), V((s, 0, 0.12)), 0.38, ("Paja", (0.72, 0.58, 0.34)), 0.05, 14, None, BRONCE)
    mastil(m, -0.6, C.cubierta(0.45), 7.4, 5.8)
    vela_cuadra(m, -0.75, C.cubierta(0.45) + 2.3, C.cubierta(0.45) + 6.9, 5.5, rayas((0.15, 0.3, 0.6), (0.92, 0.88, 0.8), 1))
    jarcia(m, C, -0.6, C.cubierta(0.45) + 7.3)
    return C, remos(9, C, 0.2, 0.78, 3.8) + timones(C), V((0, -2.0, C.cubierta(0.3) + 0.3))


def naveFuego(m):
    """Nave de fuego de Zahar: casco negro con la cinta roja, dos botalones a proa con ollas de fuego colgadas, braseros
    encendidos en cubierta y una vela roja con el sol."""
    C = Casco(18, 3.4, 1.7, proa=0.6, popa=1.1, quilla=0.3)
    zahar_comun(m, C, (0.13, 0.1, 0.09), (0.62, 0.12, 0.08), None)
    ollas_fuego(m, C)
    for u in (0.35, 0.6):
        z = C.cubierta(u)
        m.cil(0, C.y(u), z, 0.18, 0.8, HIERRO, seg=8)
        m.cil(0, C.y(u), z + 0.8, 0.45, 0.25, HIERRO, seg=12, r2=0.55)
        m.esfera(0, C.y(u), z + 1.05, 0.38, ("Fuego", (1.0, 0.55, 0.15)), seg=10, anillos=5, sz=0.6)
    mastil(m, 0.2, C.cubierta(0.5), 8.0, 6.2)
    vela_cuadra(m, 0.05, C.cubierta(0.5) + 2.4, C.cubierta(0.5) + 7.4, 5.9, con_emblema(rayas((0.6, 0.12, 0.08), (0.6, 0.12, 0.08)), (0.98, 0.7, 0.2), 0.36))
    jarcia(m, C, 0.2, C.cubierta(0.5) + 7.8)
    return C, remos(9, C, 0.22, 0.8, 4.0) + timones(C), V((0, C.y(0.18), C.cubierta(0.18) + 0.5))


def transporteZahar(m):
    """Transporte de Zahar: el casco redondo de los mercaderes, alto de popa, con cabeza de caballo, una caseta de
    toldo a rayas para los Inmortales y vela de franjas."""
    C = Casco(15, 5.0, 2.0, proa=0.6, popa=1.4, quilla=0.25, lleno=0.4, plano=0.2)
    zahar_comun(m, C, (0.5, 0.36, 0.22), (0.15, 0.3, 0.6), None)
    toldo(m, C.y(0.55), C.y(0.8), 3.4, C.cubierta(0.7) + 2.1, [(0.15, 0.3, 0.6), (0.92, 0.88, 0.8), (0.85, 0.66, 0.25)])
    mastil(m, -0.8, C.cubierta(0.4), 7.4, 6.0)
    vela_cuadra(m, -0.95, C.cubierta(0.4) + 2.4, C.cubierta(0.4) + 6.9, 5.7, rayas((0.85, 0.66, 0.25), (0.92, 0.88, 0.8), 2), bolsa=0.55)
    jarcia(m, C, -0.8, C.cubierta(0.4) + 7.3)
    return C, remos(5, C, 0.25, 0.65, 3.6) + timones(C, 3.4), V((0, 0, C.cubierta(0.5) + 0.3))


def egipcio(m, C, color, papiro=False, banda=(0.15, 0.3, 0.6)):
    if papiro:
        casco(m, C, color, mul(color, 0.92), obra_viva=mul(color, 0.78), mat="Paja", linea=0.15, lineas=False)
        listones(m, C, [k / 10 for k in range(1, 11)], lambda k: ("Paja", mul(color, 0.8 + 0.08 * (k % 3))), 0.09, u0=0.0, u1=1.0, fuera=0.02)
        amarres(m, C, [0.06, 0.12, 0.2, 0.3, 0.7, 0.8, 0.88, 0.94])
    else:
        casco(m, C, color, mul(color, 0.9), obra_viva=(0.2, 0.15, 0.1), cinta=(2, banda))
        for k in range(12):        # la cinta pintada: franjas azules y amarillas
            u = 0.12 + 0.065 * k
            for s in (-1, 1):
                p = C.punto(u, 0.9, s) + V((s * 0.02, 0, 0))
                disco(m, p, V((s, 0, 0)), 0.12, ("Liso", (0.92, 0.75, 0.25) if k % 2 else (0.85, 0.2, 0.12)), 0.02, 8)


def barcaPapiro(m):
    """Barca de papiro del Hapet: haces de juncos atados, proa y popa que suben y se rematan en flores de loto, una vela
    estrecha y alta, y el remo de gobierno."""
    C = Casco(11, 2.2, 0.9, proa=1.6, popa=2.0, quilla=0.6, lleno=0.5, fino_proa=1.4, fino_popa=1.4, plano=0.4)
    egipcio(m, C, (0.7, 0.62, 0.36), papiro=True)
    loto(m, (0, C.y(0) + 0.15, C.regala(0) - 0.1), 1.4, (0.7, 0.62, 0.36), curva=0.4, adelante=-1)
    loto(m, (0, C.y(1) - 0.15, C.regala(1) - 0.1), 1.6, (0.7, 0.62, 0.36), curva=1.0, adelante=1)
    mastil(m, -0.6, C.cubierta(0.45), 6.0, 2.6, g=0.12)
    vela_cuadra(m, -0.7, C.cubierta(0.45) + 1.6, C.cubierta(0.45) + 5.6, 2.5, rayas((0.92, 0.9, 0.8), (0.92, 0.9, 0.8)), bolsa=0.2)
    jarcia(m, C, -0.6, C.cubierta(0.45) + 5.9, 1)
    return C, remos(4, C, 0.28, 0.68, 2.8) + timones(C, 3.0, 0.88), V((0, -1.0, C.cubierta(0.4) + 0.3))


def naveHapet(m):
    """La nave de guerra de la guardia del río (Nekhar): casco largo con la cabeza de león a proa, el codaste en flor de
    loto, el cable de tensión de proa a popa sobre horquillas, una cofa para el vigía, un mangonel y vela ancha."""
    C = Casco(20, 3.6, 1.6, proa=0.8, popa=1.6, quilla=0.4)
    egipcio(m, C, (0.62, 0.46, 0.28))
    loto(m, (0, C.y(1) - 0.1, C.regala(1) - 0.1), 1.8, (0.85, 0.7, 0.32), curva=1.0, adelante=1)
    pr = roda(m, C, [(0, C.y(0) - 0.25, C.regala(0) + 0.35)], 0.22, ("Madera", (0.55, 0.4, 0.24)))
    A = Escultor()                      # la cabeza de león: cráneo, hocico, el belfo, las orejas y la melena en mechones
    h = pr[-1] + V((0, -0.15, 0.25))
    A.elipsoide(h, (0.26, 0.3, 0.27))
    A.elipsoide(h + V((0, -0.3, -0.07)), (0.16, 0.2, 0.14))
    A.elipsoide(h + V((0, -0.42, -0.04)), (0.09, 0.06, 0.07))                     # la nariz
    for s_ in (-1, 1):
        A.elipsoide(h + V((s_ * 0.08, -0.38, -0.16)), (0.08, 0.1, 0.06))           # los belfos
        A.elipsoide(h + V((s_ * 0.12, -0.2, 0.12)), (0.07, 0.05, 0.04))            # el arco de los ojos
        A.elipsoide(h + V((s_ * 0.2, 0.06, 0.24)), (0.07, 0.04, 0.07))             # orejas
    for k in range(16):                 # la melena: mechones en punta que salen hacia atrás y afuera
        a = 2 * math.pi * (k + 0.5) / 16
        d = V((math.cos(a), 0.6, math.sin(a))).normalized()
        r0 = h + V((math.cos(a) * 0.2, 0.08, math.sin(a) * 0.2))
        A.tubo([r0, r0 + d * 0.22, r0 + d * 0.42 + V((0, 0.1, -0.06))], [(0.11, 0.08), (0.08, 0.06), (0.02, 0.02)], seg=8)
    escultura(m, A, lambda p: ORO, 0.022, 3600)
    for s_ in (-1, 1):
        m.esfera(*(h + V((s_ * 0.11, -0.25, 0.07))), 0.035, ("Liso", (0.08, 0.2, 0.5)), seg=8, anillos=4)
    ys = [C.y(u) for u in (0.08, 0.3, 0.55, 0.8, 0.95)]
    for u in (0.3, 0.55, 0.8):          # las horquillas y el cable de tensión
        z = C.cubierta(u)
        m.barra((0, C.y(u), z), (0, C.y(u), z + 2.2), 0.12, ("Madera", (0.5, 0.36, 0.22)), seg=5)
        for s in (-1, 1): m.barra((0, C.y(u), z + 2.2), (s * 0.2, C.y(u), z + 2.45), 0.07, ("Madera", (0.5, 0.36, 0.22)), seg=4)
    pts = [V((0, C.y(0.08), C.regala(0.08) - 0.1))] + [V((0, C.y(u), C.cubierta(u) + 2.25)) for u in (0.3, 0.55, 0.8)] + [V((0, C.y(0.95), C.regala(0.95) - 0.1))]
    for a, b in zip(pts, pts[1:]): m.barra(a, b, 0.07, CUERDA, seg=4)
    mastil(m, -1.0, C.cubierta(0.42), 9.0, 8.0, cofa=True)
    vela_cuadra(m, -1.15, C.cubierta(0.42) + 3.0, C.cubierta(0.42) + 8.4, 7.6, rayas((0.92, 0.9, 0.8), (0.92, 0.9, 0.8)), bolsa=0.25)
    jarcia(m, C, -1.0, C.cubierta(0.42) + 8.8)
    mangonel(m, (0, C.y(0.2), C.cubierta(0.2)), rot=0)
    for k in range(5):
        for s in (-1, 1):
            p = C.punto(0.3 + 0.11 * k, 1, s) + V((s * 0.05, 0, 0.1))
            disco(m, p, V((s, 0, 0.1)), 0.42, ("Pelaje", (0.9, 0.86, 0.78) if k % 2 else (0.32, 0.22, 0.14)), 0.05, 4)
    return C, remos(11, C, 0.2, 0.8, 4.0) + timones(C, 3.8, 0.88), V((0, C.y(0.2), C.cubierta(0.2) + 1.4))


def barcazaRio(m):
    """Barcaza del río (Nekhar): ancha y chata, con una caseta de cañas y un toldo a rayas para los soldados del río,
    remos de gobierno a popa y el codaste en loto."""
    C = Casco(15, 4.6, 1.4, proa=0.6, popa=1.2, quilla=0.25, lleno=0.4, plano=0.5)
    egipcio(m, C, (0.6, 0.45, 0.28), banda=(0.85, 0.2, 0.12))
    loto(m, (0, C.y(1) - 0.1, C.regala(1) - 0.1), 1.3, (0.85, 0.7, 0.32), curva=0.8, adelante=1)
    m.caja(0, C.y(0.7), C.cubierta(0.7), 2.6, 2.6, 1.6, ("Paja", (0.72, 0.62, 0.38)))
    toldo(m, C.y(0.3), C.y(0.55), 3.6, C.cubierta(0.4) + 2.0, [(0.92, 0.9, 0.8), (0.15, 0.3, 0.6), (0.92, 0.9, 0.8), (0.85, 0.2, 0.12)])
    return C, remos(6, C, 0.15, 0.6, 3.4) + timones(C, 3.4, 0.9), V((0, 0, C.cubierta(0.5) + 0.3))


BARCOS = {f.__name__: f for f in (liburna, trirreme, desembarco, currach, galeraAvalorn, barcaza, snekkja, skeid, drakkar,
                                  galeraLigera, naveFuego, transporteZahar, barcaPapiro, naveHapet, barcazaRio)}


# ───────────────────────── las máquinas de asedio ─────────────────────────

def cabeza_carnero(m, base, f=1.0, mat=BRONCE):
    """La cabeza de bronce del ariete, en forma de carnero, de cara a −y: la funda sobre la punta del tronco, el cráneo, el
    hocico largo de nariz romana, los ojos bajo sus arcos, las orejas y los cuernos gruesos enroscados hacia atrás, abajo
    y adelante, despegados de la cabeza (en bronce más oscuro, para que se lean)."""
    b = V(base); A = Escultor()
    P = lambda x, y, z: b + V((x * f, y * f, z * f))
    A.tubo([P(0, 0.42, 0), P(0, 0.12, 0), P(0, -0.02, 0.02)], [(0.2 * f, 0.2 * f), (0.2 * f, 0.2 * f), (0.18 * f, 0.18 * f)], seg=16)  # la funda
    A.elipsoide(P(0, -0.08, 0.04), (0.17 * f, 0.2 * f, 0.16 * f))                              # el cráneo
    A.tubo([P(0, -0.12, 0.03), P(0, -0.3, -0.01), P(0, -0.44, -0.07)], [(0.13 * f, 0.13 * f), (0.1 * f, 0.11 * f), (0.075 * f, 0.08 * f)], seg=14)  # el hocico
    A.elipsoide(P(0, -0.27, 0.06), (0.06 * f, 0.16 * f, 0.05 * f), (-12, 0, 0))                # la nariz romana
    A.elipsoide(P(0, -0.44, -0.12), (0.06 * f, 0.05 * f, 0.03 * f))                            # la barbilla
    for s in (-1, 1):
        A.elipsoide(P(s * 0.12, -0.19, 0.1), (0.05 * f, 0.05 * f, 0.035 * f))                   # el arco del ojo
        A.elipsoide(P(s * 0.2, 0.04, -0.04), (0.08 * f, 0.03 * f, 0.035 * f), (0, 0, s * -20))   # la oreja
        ch = P(s * 0.25, 0.06, 0.0); pts, rs = [], []
        pts.append(P(s * 0.1, -0.06, 0.15))                                                      # la raíz, en el testuz
        for k in range(18):                    # la espiral: de arriba hacia atrás, abajo, adelante y otra vez arriba
            t = k / 17; a = 0.15 + 1.75 * math.pi * t
            Rr = (0.19 - 0.11 * t) * f
            pts.append(ch + V((s * 0.07 * t * f, math.sin(a) * Rr, math.cos(a) * Rr)))
        rs = [(0.075 * f, 0.075 * f)] + [((0.075 - 0.05 * k / 17) * f, (0.075 - 0.05 * k / 17) * f) for k in range(18)]
        A.tubo(pts, rs, seg=10)
    oscuro = (mat[0], mul(mat[1], 0.62)) if isinstance(mat, tuple) and isinstance(mat[1], tuple) else mat
    escultura(m, A, lambda p: oscuro if abs(p.x - b.x) > 0.19 * f else mat, 0.013 * f, 9000, suave=2)
    for s in (-1, 1):
        m.esfera(b.x + s * 0.128 * f, b.y - 0.205 * f, b.z + 0.07 * f, 0.026 * f, ("Liso", (0.1, 0.08, 0.06)), seg=8, anillos=4)
        m.esfera(b.x + s * 0.035 * f, b.y - 0.47 * f, b.z - 0.06 * f, 0.014 * f, ("Liso", (0.12, 0.09, 0.06)), seg=6, anillos=3)   # las narinas


def rueda_maciza(nombre, r, ancho, madera_, hierro):
    """Una rueda maciza de tablas con su llanta de hierro y el cubo, con el origen en el eje (gira en torno a x)."""
    m = Pieza(len(nombre) * 11)
    with m.en(0, 0, 0, ry=90):
        m.torno(0, 0, [(0.0, -ancho / 2), (r - 0.03, -ancho / 2), (r - 0.03, ancho / 2), (0.0, ancho / 2)], madera_, 24)
        m.torno(0, 0, [(r - 0.035, -ancho / 2 - 0.004), (r, -ancho / 2), (r, ancho / 2), (r - 0.035, ancho / 2 + 0.004)], hierro, 24, abajo=False)
        for k in (-1, 0, 1):                         # las juntas de las tablas y los travesaños
            for sg in (-1, 1):
                m.caja(k * r * 0.45, 0, sg * (ancho / 2 + 0.006), 0.02, r * 1.6 * (1 - 0.3 * abs(k)), 0.012, ("Madera", mul(madera_[1], 0.6)))
            m.caja(0, k * r * 0.5, ancho / 2 + 0.02, r * 1.5 * (1 - 0.25 * abs(k)), 0.07, 0.035, ("Madera", mul(madera_[1], 0.85)))
        m.cil(0, 0, -ancho / 2 - 0.08, 0.1, ancho + 0.16, hierro, seg=12)
    return m


def ariete(m):
    """El ariete de la legión (testudo arietaria): un cobertizo de vigas sobre cuatro ruedas macizas, con el tejado a dos
    aguas forrado de cueros crudos cosidos (contra el fuego), faldones de cuero y de mimbre en los costados, el vexilo
    rojo con el águila dorada en lo alto y, dentro, colgado de cuerdas de las vigas, el tronco zunchado de hierro con la
    cabeza de carnero de bronce."""
    L, A_, H, cum = 3.4, 1.9, 1.55, 2.35
    vig = ("Madera", (0.48, 0.34, 0.2)); viga2 = ("Madera", (0.42, 0.3, 0.18))
    y0, y1 = -L / 2, L / 2
    rr = 0.36
    # el bastidor y las vigas
    for s in (-1, 1):
        m.barra(V((s * A_ / 2, y0, rr + 0.1)), V((s * A_ / 2, y1, rr + 0.1)), 0.14, vig, seg=6)
        for k in range(4):
            y = y0 + 0.1 + (L - 0.2) * k / 3
            m.barra(V((s * A_ / 2, y, rr + 0.1)), V((s * A_ / 2, y, H)), 0.11, vig, seg=6)
            m.barra(V((s * A_ / 2, y, H)), V((0, y, cum)), 0.1, viga2, seg=6)
        m.barra(V((s * A_ / 2, y0, H)), V((s * A_ / 2, y1, H)), 0.12, vig, seg=6)
    m.barra(V((0, y0 - 0.1, cum)), V((0, y1 + 0.1, cum)), 0.12, vig, seg=6)
    for k in range(4):
        y = y0 + 0.1 + (L - 0.2) * k / 3
        m.barra(V((-A_ / 2, y, rr + 0.1)), V((A_ / 2, y, rr + 0.1)), 0.11, viga2, seg=6)
    for yv in (-0.75, 0.75):                         # las vigas de las que cuelga el tronco
        m.barra(V((-A_ / 2, yv, H + 0.05)), V((A_ / 2, yv, H + 0.05)), 0.12, vig, seg=6)
    # el tejado: cueros cosidos, de colores algo distintos, con las costuras
    rnd = m.rng if hasattr(m, "rng") else None
    for s in (-1, 1):
        filas = []
        for i in range(9):
            y = y0 - 0.15 + (L + 0.3) * i / 8
            filas.append([V((s * (A_ / 2 + 0.15) * (1 - t) , y, H - 0.1 + (cum + 0.08 - H + 0.1) * t)) + V((0, 0, 0.05)) for t in (0, 0.25, 0.5, 0.75, 1.0)])
        m.nueva()
        for i in range(8):
            for j in range(4):
                q = [filas[i][j], filas[i + 1][j], filas[i + 1][j + 1], filas[i][j + 1]]
                col = (0.5, 0.36, 0.22) if (i + j) % 3 == 0 else (0.58, 0.44, 0.28) if (i + j) % 3 == 1 else (0.44, 0.3, 0.18)
                cara_fuera(m, q, ("Cuero", col), V((0, q[0].y, 0)))
                cara_fuera(m, [v - V((0, 0, 0.015)) for v in q], ("Cuero", mul(col, 0.7)), V((s * 5, q[0].y, cum + 5)))
        for i in range(1, 8):
            for a_, b_ in zip(filas[i], filas[i][1:]): m.barra(a_ + V((0, 0, 0.012)), b_ + V((0, 0, 0.012)), 0.015, ("Cuero", (0.26, 0.16, 0.1)), seg=4)
        # los faldones de los costados: cueros colgados entre los postes, con mimbre debajo
        for k in range(3):
            ya = y0 + 0.1 + (L - 0.2) * k / 3; yb = y0 + 0.1 + (L - 0.2) * (k + 1) / 3
            x = s * (A_ / 2 + 0.07)
            q = [V((x, ya + 0.05, H - 0.05)), V((x, yb - 0.05, H - 0.05)), V((x, yb - 0.05, rr + 0.35)), V((x, ya + 0.05, rr + 0.42))]
            cara_fuera(m, q, ("Cuero", (0.52, 0.38, 0.24) if k % 2 else (0.46, 0.32, 0.2)), V((0, (ya + yb) / 2, 1)))
            cara_fuera(m, [v - V((s * 0.015, 0, 0)) for v in q], ("Cuero", (0.3, 0.2, 0.12)), V((s * 5, (ya + yb) / 2, 1)))   # el envés, un dedo adentro
            for t in range(1, 6):
                yy = ya + (yb - ya) * t / 6
                m.barra(V((x + s * 0.01, yy, H - 0.05)), V((x + s * 0.01, yy, rr + 0.38)), 0.008, ("Cuero", (0.26, 0.16, 0.1)), seg=4)
            # el escudo rojo de la legión colgado encima
            disco(m, V((x + s * 0.05, (ya + yb) / 2, (H + rr + 0.35) / 2 + 0.05)), V((s, 0, 0.05)), 0.32, ("Madera", (0.62, 0.12, 0.1)), 0.05, 14, ORO, ORO)
    # el vexilo en lo alto
    m.barra(V((0, y1 - 0.2, cum)), V((0, y1 - 0.2, cum + 1.6)), 0.04, viga2, seg=5)
    m.barra(V((-0.3, y1 - 0.2, cum + 1.45)), V((0.3, y1 - 0.2, cum + 1.45)), 0.03, viga2, seg=5)
    lamina_grid(m, [[V((-0.28 + 0.56 * j / 6, y1 - 0.2 + 0.03 * math.sin(j), cum + 1.44 - 0.6 * i / 5)) for j in range(7)] for i in range(6)],
                lambda i, j: ("Tela", (0.85, 0.66, 0.25)) if (i == 2 and 2 <= j <= 3) or (i == 1 and j in (1, 4)) else ("Tela", (0.62, 0.12, 0.1)))
    m.esfera(0, y1 - 0.2, cum + 1.66, 0.07, ORO, seg=8, anillos=5)
    # las piezas que se mueven: el tronco (colgado: el origen en la viga) y las ruedas
    partes = []
    t = Pieza(91)
    zc = 1.0 - H                                     # el tronco, 0,55 por debajo de las vigas
    t.barra(V((0, 1.25, zc)), V((0, -1.75, zc)), 0.34, ("Madera", (0.5, 0.36, 0.22)), 0.32, seg=12)   # (barra: el grueso es el diámetro)
    for k in range(4):                               # los zunchos de hierro, ceñidos al tronco
        y = 1.05 - 0.75 * k
        with t.en(0, y, zc, rx=90):
            t.cil(0, 0, -0.035, 0.178, 0.07, HIERRO, seg=14)
    cabeza_carnero(t, (0, -2.05, zc), 0.9)
    for yv in (-0.75, 0.75):                         # las cuerdas
        for sx in (-1, 1):
            t.barra(V((sx * 0.12, yv, 0.0)), V((sx * 0.05, yv, zc + 0.15)), 0.035, CUERDA, seg=5)
    partes.append(("Arma", t, V((0, 0, H + 0.05))))
    for k, (sx, sy) in enumerate(((1, -1), (-1, -1), (1, 1), (-1, 1))):
        partes.append(("rueda_%d" % (k + 1), rueda_maciza("rueda_%d" % k, rr, 0.16, ("Madera", (0.46, 0.32, 0.2)), HIERRO),
                       V((sx * (A_ / 2 + 0.12), sy * (L / 2 - 0.55), rr))))
    for sy in (-1, 1):                               # los ejes
        m.barra(V((-A_ / 2 - 0.12, sy * (L / 2 - 0.55), rr)), V((A_ / 2 + 0.12, sy * (L / 2 - 0.55), rr)), 0.07, HIERRO, seg=6)
    return {"L": L, "alto": cum + 1.7, "partes": partes}


VEHICULOS = {"ariete": ariete}


# ───────────────────────── render de comprobación y exportación ─────────────────────────

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
BR = {}
def mat_render(i):
    if i in BR: return BR[i]
    nombre = next(k for k, v in MATERIALES.items() if v[0] == i)
    mt = bpy.data.materials.new("R_" + nombre); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    arch = [f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png")]
    im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(TEX, next(f for f in arch if not f.endswith("_n.png"))))
    im.image.alpha_mode = "CHANNEL_PACKED"    # el alfa de las texturas es otro canal, no transparencia
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"; L(uv.outputs[0], im.inputs[0])
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.45 * 1.6; mr.inputs[4].default_value = 1.0 * 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    if nombre in ("Oro", "Metal", "Bronce"): b.inputs["Metallic"].default_value = 0.8
    if nombre in ("Fuego", "Brillo"): L(k.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.4 if nombre == "Fuego" else 0.8
    BR[i] = mt
    return mt


def vestir(ob):
    me = ob.data; usados = {}
    idx = me.uv_layers["Textura"].data
    for p in me.polygons:
        i = int(round(idx[p.loop_start].uv[0]))
        if i not in usados: usados[i] = len(usados); me.materials.append(mat_render(i))
        p.material_index = usados[i]


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    esc.render.engine = "CYCLES"; esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 3
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.6; sd.angle = math.radians(3); sd.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-20))
    esc.view_settings.view_transform = "Standard"
    gm = bpy.data.meshes.new("Agua"); gm.from_pydata([(-80, -80, 0), (80, -80, 0), (80, 80, 0), (-80, 80, 0)], [], [(0, 1, 2, 3)])
    mg = bpy.data.materials.new("Agua"); mg.use_nodes = True; pb = mg.node_tree.nodes["Principled BSDF"]
    pb.inputs["Base Color"].default_value = (0.05, 0.16, 0.22, 1); pb.inputs["Roughness"].default_value = 0.18; pb.inputs["Alpha"].default_value = 0.92
    gm.materials.append(mg); go = bpy.data.objects.new("Agua", gm); esc.collection.objects.link(go)
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam
    cd.clip_end = 300
    esc.render.resolution_x = 640; esc.render.resolution_y = 420


def foto(ruta, desde, centro, escala):
    d = V(desde).normalized()
    cam.location = V(centro) + d * 60
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.ortho_scale = escala
    esc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def marca(nombre, p):
    # el origen del objeto EN la marca (el juego lee la posición del objeto, no la de sus vértices)
    me = bpy.data.meshes.new(nombre); s = 0.05
    me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(nombre, me); o.location = p; esc.collection.objects.link(o); return o


hechos = 0
class _Caja:          # las medidas de un vehículo, para las fotos (como las de un casco)
    def __init__(self, L, D): self.L, self.D = L, D


for bid, fn in list(BARCOS.items()) + list(VEHICULOS.items()):
    if SOLO and bid not in SOLO: continue
    if not SOLO and bid in VEHICULOS and "--vehiculos" not in argv: continue
    m = Pieza(len(bid) * 31)
    res = fn(m)
    obs = [m.terminar("Casco", ao=not RAPIDO)]
    if isinstance(res, dict):                      # un vehículo: sus piezas móviles con el origen en su pivote
        C = _Caja(res["L"], 0.0); palas = res["partes"]
        for nombre, pz, loc in res["partes"]:
            o = pz.terminar(nombre, ao=False); o.location = loc; obs.append(o)
        mk = [marca("Frente", V((0, -C.L, 0)))]
    else:
        C, palas, arma = res
        for nombre, p, d, largo, col in palas:
            r = pieza_remo(nombre, d, largo, col, timon=nombre.startswith("timon"))
            o = r.terminar(nombre, ao=False)
            o.location = p
            obs.append(o)
        mk = [marca("Arma", arma), marca("Frente", V((0, -C.L, 0))), marca("Flota", V((0, 0, FLOTA * C.D)))]
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    alto = max(max((o.matrix_world @ v.co).z for v in o.data.vertices) for o in obs)
    log(bid, "triángulos", tris, "remos", len(palas), "largo %.1f" % C.L, "alto %.1f" % alto)
    if SALIDA:
        os.makedirs(SALIDA, exist_ok=True)
        for o in bpy.data.objects: o.select_set(o in obs or o in mk)
        for o in obs:
            for p in o.data.polygons: p.material_index = 0
        bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, bid + ".fbx"), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                                 apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                                 colors_type="LINEAR", path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
    if RENDERS:
        go.location.z = FLOTA * C.D if C.D > 0 else -0.01
        for o in obs: vestir(o)
        for o in mk: o.hide_render = True
        cen = V((0, 0, alto * 0.35))
        foto(os.path.join(RENDERS, bid + "_a.png"), (-1, -0.9, 0.7), cen, C.L * 1.25)
        foto(os.path.join(RENDERS, bid + "_b.png"), (1.1, 0.7, 0.55), cen, C.L * 1.25)
        foto(os.path.join(RENDERS, bid + "_c.png"), (-1, -1.2, 0.35), V((0, -C.L * 0.36, max(C.D, 1.0) * 1.3)), C.L * 0.45)
    for o in obs + mk:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    hechos += 1
log("fin:", hechos, "barcos")
