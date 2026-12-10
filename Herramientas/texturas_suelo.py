# -*- coding: utf-8 -*-
"""
Texturas de detalle del suelo: 512×512, sin costuras, en Assets/Resources/Suelo/NN_nombre.png (color en torno a 1, que el
juego multiplica por el color de cada zona; en el alfa, la altura, para mezclar las capas por relieve: la hierba asoma
entre las piedras del camino) y NN_nombre_n.png (normales). El número es la capa del sombreador SoE/Suelo:

    0 hierba   1 tierra   2 arena   3 roca   4 camino   5 hojarasca   6 nieve   7 losas (calzada)

    python Herramientas/texturas_suelo.py
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw

T = 512
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Suelo")
os.makedirs(DEST, exist_ok=True)
v, u = np.meshgrid((np.arange(T) + 0.5) / T, (np.arange(T) + 0.5) / T, indexing="ij")


def valor(uu, vv, periodo, semilla):
    """Ruido de valor periódico (sin costuras)."""
    p = periodo
    r = np.random.default_rng(semilla).random((p, p))
    x, y = uu * p, vv * p
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda a, b: r[b % p, a % p]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


def fbm(periodo, semilla, octavas=4):
    t, a, s = 0.0, 0.5, 0.0
    for o in range(octavas):
        t = t + valor(u, v, periodo << o, semilla + 17 * o) * a
        s += a; a *= 0.5
    return t / s


def suave(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def difuminar(a, veces=1):
    for _ in range(veces):
        a = (a * 4 + np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 8
    return a


def voronoi(n, semilla, torcer=0.0):
    """Para cada píxel: la distancia (en lados de la textura) a la junta más cercana entre celdas, la distancia al centro de
    su celda y el índice de la celda; periódico. La distancia a la junta es la real (a la mediatriz entre los dos puntos más
    cercanos): con «segundo − primero» los rincones agudos salían como cuñas oscuras. «torcer» deforma las celdas con ruido."""
    pts = np.random.default_rng(semilla).random((n, 2))
    uu = u + torcer * (fbm(4, semilla + 1, 3) - 0.5)
    vv = v + torcer * (fbm(4, semilla + 2, 3) - 0.5)
    f1 = np.full((T, T), 9.0); f2 = np.full((T, T), 9.0); idx = np.zeros((T, T), int)
    p1 = np.zeros((T, T, 2)); p2 = np.zeros((T, T, 2))
    for k, (px, py) in enumerate(pts):
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                q = np.array([px + dx, py + dy])
                d = np.hypot(uu - q[0], vv - q[1])
                menor = d < f1
                segundo = ~menor & (d < f2)
                f2 = np.where(menor, f1, np.where(segundo, d, f2))
                p2 = np.where(menor[..., None], p1, np.where(segundo[..., None], q, p2))
                idx = np.where(menor, k, idx)
                p1 = np.where(menor[..., None], q, p1)
                f1 = np.where(menor, d, f1)
    sep = np.maximum(np.linalg.norm(p2 - p1, axis=2), 1e-6)
    junta = (f2 * f2 - f1 * f1) / (2 * sep)
    return junta, f1, idx


class Lienzo:
    """Dibujo con primitivas sobre color y altura a la vez; lo que se sale por un borde entra por el de enfrente."""

    def __init__(self, color, alto, semilla):
        self.c = Image.fromarray((np.clip(color, 0, 2) * 127.5).astype(np.uint8), "RGB")      # escala 0–2 en 0–255
        self.h = Image.fromarray((np.clip(alto, 0, 1) * 255).astype(np.uint8), "L")
        self.dc, self.dh = ImageDraw.Draw(self.c), ImageDraw.Draw(self.h)
        self.r = np.random.default_rng(semilla)

    def _copias(self, pts):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        for dx in (-T, 0, T):
            for dy in (-T, 0, T):
                if max(xs) + dx < -4 or min(xs) + dx > T + 4 or max(ys) + dy < -4 or min(ys) + dy > T + 4: continue
                yield [(x + dx, y + dy) for x, y in pts]

    @staticmethod
    def _rgb(c): return tuple(int(np.clip(x, 0, 2) * 127.5) for x in c)

    def linea(self, a, b, ancho, color, alto):
        for q in self._copias([a, b]):
            self.dc.line(q, fill=self._rgb(color), width=ancho)
            self.dh.line(q, fill=int(np.clip(alto, 0, 1) * 255), width=ancho)

    def poligono(self, pts, color, alto):
        for q in self._copias(pts):
            self.dc.polygon(q, fill=self._rgb(color))
            self.dh.polygon(q, fill=int(np.clip(alto, 0, 1) * 255))

    def elipse(self, cx, cy, rx, ry, ang, color, alto, lados=12):
        ca, sa = math.cos(ang), math.sin(ang)
        pts = [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa, cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
               for t in np.linspace(0, 2 * math.pi, lados, endpoint=False)]
        self.poligono(pts, color, alto)

    def piedra(self, cx, cy, r, tono, alto, matiz=(1, 1, 1)):
        """Un guijarro: sombra abajo a la derecha, cuerpo y un brillo arriba a la izquierda."""
        ang = self.r.uniform(0, math.pi); e = self.r.uniform(0.6, 1.0)
        self.elipse(cx + r * 0.25, cy + r * 0.3, r * 1.05, r * e * 1.05, ang, [0.55 * m for m in matiz], alto * 0.4)
        self.elipse(cx, cy, r, r * e, ang, [tono * m for m in matiz], alto)
        if r > 2.2: self.elipse(cx - r * 0.28, cy - r * 0.3, r * 0.45, r * e * 0.4, ang, [tono * 1.18 * m for m in matiz], min(1, alto + 0.08))

    def arrays(self):
        return np.asarray(self.c, float) / 127.5, np.asarray(self.h, float) / 255


def guardar(i, nombre, color, alto, fuerza):
    """El color, con su media llevada a 1 (el color lo pone la zona), a 0,8 (el sombreador multiplica por 1,25)."""
    lum = (color * np.array([0.3, 0.55, 0.15])).sum(2).mean()
    color = color / lum
    rgba = np.dstack([np.clip(color * 0.8, 0, 1), np.clip(alto, 0, 1)])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(DEST, "%02d_%s.png" % (i, nombre)))
    h = difuminar(alto)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    n = np.dstack([-dx, dy, np.ones_like(h)])          # la fila 0 de la imagen es la v alta
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(DEST, "%02d_%s_n.png" % (i, nombre)))
    print("  %02d_%s  media %.2f" % (i, nombre, lum))


def gris(t, matiz=(1, 1, 1)): return np.dstack([t * matiz[0], t * matiz[1], t * matiz[2]])


# ───────────────────────── 0 hierba: briznas sobre un fondo oscuro ─────────────────────────
def hierba():
    f = fbm(4, 1)
    fondo = gris(0.5 + 0.12 * f, (0.95, 1.0, 0.85))
    L = Lienzo(fondo, 0.15 + 0.1 * f, 2)
    r = L.r
    for _ in range(16000):
        x, y = r.uniform(0, T, 2)
        ang = r.uniform(0, 2 * math.pi)
        lg = r.uniform(5, 14)
        tono = r.uniform(0.78, 1.3) * (0.92 + 0.16 * f[int(y), int(x)])
        seca = r.random() < 0.12
        matiz = (1.12, 1.06, 0.72) if seca else (0.96, 1.02, 0.9)
        mx, my = x + math.cos(ang) * lg * 0.5, y + math.sin(ang) * lg * 0.5
        ex, ey = x + math.cos(ang) * lg, y + math.sin(ang) * lg
        w = 2 if r.random() < 0.35 else 1
        L.linea((x, y), (mx, my), w, [tono * 0.82 * m for m in matiz], 0.45)
        L.linea((mx, my), (ex, ey), 1, [tono * 1.08 * m for m in matiz], 0.6 + 0.3 * r.random())
    for _ in range(140):     # tréboles y florecillas sueltas, muy pocas
        x, y = r.uniform(0, T, 2)
        L.elipse(x, y, 2.2, 2.0, 0, (0.85, 1.08, 0.8), 0.7)
    c, h = L.arrays()
    c *= gris(0.9 + 0.2 * fbm(3, 5))
    guardar(0, "hierba", c, h, 2.4)


# ───────────────────────── 1 tierra: terrones, grietas, chinas ─────────────────────────
def tierra():
    f = fbm(6, 11, 5)
    grieta = 1 - np.abs(2 * fbm(5, 13) - 1)
    t = 0.85 + 0.3 * f
    t = t * (1 - 0.35 * suave(grieta, 0.9, 0.97))
    L = Lienzo(gris(t, (1.02, 1.0, 0.95)), 0.35 + 0.3 * f - 0.25 * suave(grieta, 0.9, 0.97), 12)
    r = L.r
    for _ in range(900):
        x, y = r.uniform(0, T, 2); rr = r.uniform(3, 9)
        L.piedra(x, y, rr, r.uniform(0.9, 1.12), r.uniform(0.55, 0.75), (1.02, 1.0, 0.95))
    for _ in range(280):
        x, y = r.uniform(0, T, 2)
        L.piedra(x, y, r.uniform(1.6, 3.6), r.uniform(1.1, 1.35), 0.9, (1.0, 1.0, 1.04))
    for _ in range(260):     # algún brote de hierba
        x, y = r.uniform(0, T, 2); a = r.uniform(0, 6.3); lg = r.uniform(4, 9)
        L.linea((x, y), (x + math.cos(a) * lg, y + math.sin(a) * lg), 1, (0.8, 1.0, 0.68), 0.8)
    c, h = L.arrays()
    guardar(1, "tierra", c, h, 3.0)


# ───────────────────────── 2 arena: ondas del viento y grano ─────────────────────────
def arena():
    onda = np.sin(2 * math.pi * (7 * v + 1.3 * fbm(2, 21) + 0.25 * u))
    grano = np.random.default_rng(22).random((T, T))
    t = 1 + 0.03 * onda * (0.4 + fbm(3, 26)) + 0.06 * (fbm(32, 23, 2) - 0.5) + 0.05 * (grano - 0.5) + 0.08 * (fbm(3, 24) - 0.5)
    L = Lienzo(gris(t, (1.02, 1.0, 0.96)), 0.45 + 0.09 * onda + 0.05 * grano, 25)
    r = L.r
    for _ in range(70):
        x, y = r.uniform(0, T, 2)
        L.piedra(x, y, r.uniform(1.2, 2.6), r.uniform(1.05, 1.25), 0.85, (1.0, 1.0, 1.02))
    c, h = L.arrays()
    guardar(2, "arena", c, h, 1.8)


# ───────────────────────── 3 roca: lajas con grietas y líquenes ─────────────────────────
def roca():
    borde, _, idx = voronoi(22, 31, 0.18)
    rnd = np.random.default_rng(32).random(22)
    tono_celda = 0.9 + 0.2 * rnd[idx]
    alto_celda = 0.5 + 0.3 * rnd[(idx + 7) % 22]
    det = fbm(16, 33, 3)
    junta = suave(borde, 0.001, 0.008)
    t = tono_celda * (0.84 + 0.32 * det) * (0.7 + 0.3 * junta)
    h = (alto_celda + 0.15 * det) * (0.2 + 0.8 * junta)
    c = gris(t, (1.0, 1.0, 1.02))
    liquen = suave(fbm(12, 34, 3), 0.62, 0.72) * junta
    c = c * (1 - liquen[..., None] * 0.35) + liquen[..., None] * 0.35 * np.array([1.15, 1.12, 0.8]) * t[..., None]
    musgo = suave(fbm(8, 35), 0.68, 0.78) * (1 - junta * 0.5)
    c = c * (1 - musgo[..., None] * 0.4) + musgo[..., None] * 0.4 * np.array([0.8, 1.0, 0.7]) * t[..., None]
    guardar(3, "roca", c, h, 4.0)


# ───────────────────────── 4 camino: tierra pisada con grava ─────────────────────────
def camino():
    f = fbm(5, 41, 4)
    t = 0.92 + 0.16 * f
    L = Lienzo(gris(t, (1.02, 1.0, 0.96)), 0.35 + 0.1 * f, 42)
    r = L.r
    for _ in range(2600):
        x, y = r.uniform(0, T, 2)
        g = r.uniform(0.85, 1.3)
        L.piedra(x, y, r.uniform(1.3, 3.2), g, r.uniform(0.6, 0.85), (1.0, 1.0, 1.03))
    for _ in range(110):
        x, y = r.uniform(0, T, 2)
        L.piedra(x, y, r.uniform(4, 8), r.uniform(0.95, 1.2), 0.95, (1.0, 0.99, 0.97))
    c, h = L.arrays()
    guardar(4, "camino", c, h, 3.0)


# ───────────────────────── 5 hojarasca: hojas, ramitas y musgo ─────────────────────────
def hojarasca():
    f = fbm(6, 51)
    musgo = suave(fbm(5, 52), 0.55, 0.7)
    fondo = gris(0.6 + 0.15 * f, (0.95, 0.92, 0.85)) * (1 - musgo[..., None] * 0.5) + musgo[..., None] * 0.5 * np.array([0.42, 0.56, 0.34])
    L = Lienzo(fondo, 0.2 + 0.1 * f, 53)
    r = L.r
    tonos = [(1.35, 1.0, 0.6), (1.2, 0.85, 0.55), (1.05, 0.98, 0.62), (0.9, 1.02, 0.7), (1.3, 1.15, 0.7), (0.85, 0.7, 0.55)]
    for k in range(5200):
        x, y = r.uniform(0, T, 2)
        if musgo[int(y), int(x)] > 0.6 and r.random() < 0.45: continue
        ang = r.uniform(0, math.pi)
        rx, ry = r.uniform(3, 7), r.uniform(1.5, 3.4)
        m = tonos[r.integers(len(tonos))]; tn = r.uniform(0.8, 1.15)
        alto = 0.45 + 0.45 * k / 5200
        L.elipse(x + 0.8, y + 1.0, rx, ry, ang, (0.4, 0.35, 0.3), alto * 0.5, 8)
        L.elipse(x, y, rx, ry, ang, [tn * c_ for c_ in m], alto, 8)
        L.linea((x - math.cos(ang) * rx * 0.8, y - math.sin(ang) * rx * 0.8), (x + math.cos(ang) * rx * 0.8, y + math.sin(ang) * rx * 0.8), 1,
                [tn * c_ * 0.78 for c_ in m], alto)
    for _ in range(130):
        x, y = r.uniform(0, T, 2); a = r.uniform(0, 6.3); lg = r.uniform(10, 30)
        L.linea((x, y), (x + math.cos(a) * lg, y + math.sin(a) * lg), int(r.integers(1, 3)), (0.62, 0.5, 0.38), 0.95)
    c, h = L.arrays()
    guardar(5, "hojarasca", c, h, 2.6)


# ───────────────────────── 6 nieve: blanda, con surcos del viento ─────────────────────────
def nieve():
    f = fbm(4, 61)
    surco = np.sin(2 * math.pi * (4 * u + 0.8 * fbm(2, 62) + 0.3 * v))
    h = 0.5 + 0.18 * f + 0.08 * surco
    hondo = 1 - suave(h, 0.35, 0.65)
    c = np.dstack([1.0 - 0.06 * hondo, 1.0 - 0.03 * hondo, 1.0 + 0.04 * hondo]) * (0.94 + 0.08 * f)[..., None]
    brillo = np.random.default_rng(63).random((T, T)) > 0.9985
    c[brillo] = 1.25
    guardar(6, "nieve", c, h, 1.6)


# ───────────────────────── 7 losas: calzada de piedras poligonales ─────────────────────────
def losas():
    borde, _, idx = voronoi(46, 71, 0.0)
    rnd = np.random.default_rng(72).random((46, 3))
    junta = suave(borde, 0.002, 0.007)
    desgaste = fbm(12, 73, 3)
    t = (0.9 + 0.16 * rnd[idx, 0]) * (0.9 + 0.2 * desgaste)
    matiz = np.dstack([1 + 0.05 * (rnd[idx, 1] - 0.5), np.ones((T, T)), 1 + 0.06 * (rnd[idx, 2] - 0.5)])
    c = gris(t) * matiz
    hierba_junta = (1 - junta)[..., None]
    tierra_junta = np.where((fbm(6, 74) > 0.55)[..., None], np.array([0.62, 0.72, 0.5]), np.array([0.7, 0.64, 0.55]))
    c = c * (1 - hierba_junta) + hierba_junta * tierra_junta
    h = (0.62 + 0.2 * rnd[idx, 1] + 0.08 * desgaste) * (0.15 + 0.85 * junta)
    guardar(7, "losas", c, h, 4.0)


if __name__ == "__main__":
    print("Texturas del suelo en", os.path.normpath(DEST))
    for fn in (hierba, tierra, arena, roca, camino, hojarasca, nieve, losas): fn()
