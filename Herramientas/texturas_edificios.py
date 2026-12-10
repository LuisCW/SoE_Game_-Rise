# -*- coding: utf-8 -*-
"""
Texturas de los edificios modelados en Blender (Varenna y su puerto): 512×512, sin costuras, en
Assets/Resources/Modelos/Edificios/Texturas/NN_nombre.png (color, con la lisura en el canal alfa) y NN_nombre_n.png (normales).
El número es el índice de material que lleva cada cara del modelo (ver MATERIALES en blender_imperial.py).

    python Herramientas/texturas_edificios.py
"""
import os
import numpy as np
from PIL import Image

T = 512
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
os.makedirs(DEST, exist_ok=True)
v, u = np.meshgrid((np.arange(T) + 0.5) / T, (np.arange(T) + 0.5) / T, indexing="ij")


def valor(uu, vv, periodo, semilla):
    """Ruido de valor periódico. «periodo»: celdas por lado (entero, o (px, py))."""
    px, py = periodo if isinstance(periodo, tuple) else (periodo, periodo)
    r = np.random.default_rng(semilla).random((py, px))
    x, y = uu * px, vv * py
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda a, b: r[b % py, a % px]
    return (g(x0, y0) * (1 - fx) + g(x0 + 1, y0) * fx) * (1 - fy) + (g(x0, y0 + 1) * (1 - fx) + g(x0 + 1, y0 + 1) * fx) * fy


def fbm(uu, vv, periodo, semilla, octavas=4):
    px, py = periodo if isinstance(periodo, tuple) else (periodo, periodo)
    t, a, s = 0.0, 0.5, 0.0
    for o in range(octavas):
        t = t + valor(uu, vv, (px << o, py << o), semilla + 17 * o) * a
        s += a; a *= 0.5
    return t / s


def mezcla(a, b, t): return a + (b - a) * t
def suave(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def guardar(i, nombre, color, alto, lisura, fuerza=3.0):
    """color: (T,T,3) o (T,T) en torno a 1 (se multiplica por el tinte); alto: relieve 0–1; lisura: 0–1."""
    c = np.repeat(color[..., None], 3, 2) if color.ndim == 2 else color
    # el tinte multiplica: la textura se guarda a 0,8 para que pueda aclarar (el sombreador multiplica por 1,25)
    rgba = np.dstack([np.clip(c * 0.8, 0, 1), np.broadcast_to(np.clip(lisura, 0, 1), (T, T))])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(os.path.join(DEST, "%02d_%s.png" % (i, nombre)))
    h = np.broadcast_to(alto, (T, T))
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * fuerza
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * fuerza
    n = np.dstack([-dx, -dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8), "RGB").transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(os.path.join(DEST, "%02d_%s_n.png" % (i, nombre)))


def celdas(filas, cols, desfase=0.5, semilla=1, jitter=0.0):
    """Aparejo: distancia a la junta (0 en la junta), y un número al azar por pieza."""
    y = v * filas
    f = np.floor(y).astype(int)
    r = np.random.default_rng(semilla)
    desf = (np.arange(filas) % 2) * desfase + (r.random(filas) * jitter)
    x = u * cols + desf[f % filas]
    c = np.floor(x).astype(int)
    dx = np.minimum(x - c, 1 - (x - c)) / cols
    dy = np.minimum(y - f, 1 - (y - f)) / filas
    tono = r.random((filas, cols))[f % filas, c % cols]
    tono2 = r.random((filas, cols))[f % filas, c % cols]
    return np.minimum(dx, dy), tono, tono2, x - c, y - f


g1 = fbm(u, v, 4, 1, 6); g2 = fbm(u, v, 8, 2, 5); g3 = fbm(u, v, 32, 3, 3)
sucio = suave(fbm(u, v, 5, 41, 5), 0.5, 0.8)

# 0 mármol: placas grandes con vetas
d, t, t2, _, _ = celdas(3, 3, 0.5, 4)
veta = 1 - np.abs(np.sin((u * 2 + v + g1 * 2.2 + t * 3) * np.pi * 2)); veta = veta ** 14
junta = suave(d, 0.0, 0.006)
m = (0.96 + t * 0.07 - veta * 0.2 - (g2 - 0.5) * 0.08 - sucio * 0.05) * mezcla(0.72, 1, junta)
guardar(0, "marmol", np.dstack([m, m * 0.99, m * 0.97]), junta * 0.5 + g3 * 0.05, 0.75 * junta + 0.1, 2.0)

# 1 sillar: bloques de piedra caliza almohadillados
d, t, t2, _, _ = celdas(5, 3, 0.5, 6, 0.25)
junta = suave(d, 0.004, 0.018)
m = (0.86 + t * 0.24 + (g2 - 0.5) * 0.28 - suave(g3, 0.62, 0.8) * 0.12 - sucio * 0.1) * mezcla(0.5, 1, junta)
cal = np.dstack([m, m * (0.985 - t2 * 0.03), m * (0.95 - t2 * 0.07)])
guardar(1, "sillar", cal, suave(d, 0.0, 0.03) * 0.9 + g2 * 0.35 + g3 * 0.15, 0.25 * junta, 4.0)

# 2 estuco: liso con manchas y desconchones pequeños
m = 1.0 + (g1 - 0.5) * 0.18 + (g3 - 0.5) * 0.08 - sucio * 0.1
desc = suave(fbm(u, v, 7, 60, 5), 0.69, 0.73)
col = np.dstack([m, m, m]) * (1 - desc[..., None]) + np.array([0.72, 0.66, 0.6]) * (0.9 + g3[..., None] * 0.3) * desc[..., None]
guardar(2, "estuco", col, g2 * 0.25 + g3 * 0.2 - desc * 0.3, np.full((T, T), 0.1), 3.0)

# 3 teja: hileras de tejas curvas (u a lo ancho del alero, v hacia la cumbrera)
filas, cols = 5, 8
y = v * filas; f = np.floor(y).astype(int); fy = y - f
x = u * cols; c = np.floor(x).astype(int); fx = x - c
r = np.random.default_rng(8)
tono = r.random((filas, cols))[f % filas, c % cols]; tono2 = r.random((filas, cols))[f % filas, c % cols]
curva = np.sin(fx * np.pi)
sombra = suave(fy, 0.0, 0.16) * mezcla(0.62, 1, suave(curva, 0.0, 0.55))
m = (0.82 + tono * 0.34 + (g2 - 0.5) * 0.25) * mezcla(0.55, 1.05, sombra)
col = np.dstack([m, m * (0.96 - tono2 * 0.1), m * (0.92 - tono2 * 0.16)])
liquen = suave(fbm(u, v, 9, 70, 4), 0.62, 0.74)[..., None] * 0.35
col = col * (1 - liquen) + np.array([0.95, 1.0, 0.8]) * 0.75 * liquen
guardar(3, "teja", col, curva * 0.8 + (1 - fy) * 0.7 + g3 * 0.1, np.full((T, T), 0.22), 5.0)

# 4 madera: tablas a lo largo de u
filas = 6
y = v * filas; f = np.floor(y).astype(int); fy = y - f
r = np.random.default_rng(9)
tono = r.random(filas)[f % filas]
veta = fbm(u + tono * 0.37, v, (3, 48), 10, 4)
cab = np.abs(((u + tono) % 1.0) - 0.5) < 0.004
dj = np.minimum(fy, 1 - fy)
junta = suave(dj, 0.02, 0.09)
m = (0.8 + tono * 0.3 + (veta - 0.5) * 0.75) * mezcla(0.4, 1, junta) * np.where(cab, 0.55, 1)
guardar(4, "madera", np.dstack([m, m * 0.97, m * 0.93]), junta * 0.8 + veta * 0.5, np.full((T, T), 0.18), 4.0)

# 5 losas: pavimento
d, t, t2, _, _ = celdas(4, 4, 0.5, 12, 0.3)
junta = suave(d, 0.003, 0.014)
m = (0.84 + t * 0.26 + (g2 - 0.5) * 0.2 - sucio * 0.08) * mezcla(0.55, 1, junta)
guardar(5, "losas", np.dstack([m, m * (0.99 - t2 * 0.03), m * (0.96 - t2 * 0.06)]), junta * 0.7 + g3 * 0.12 + t2 * 0.1, 0.4 * junta, 3.0)

# 6 tierra batida con piedrecillas
pied = suave(fbm(u, v, 26, 80, 2), 0.68, 0.74)
m = 0.92 + (g1 - 0.5) * 0.35 + (g3 - 0.5) * 0.3 + pied * 0.22
guardar(6, "tierra", np.dstack([m, m * 0.98, m * 0.95]), g2 * 0.5 + g3 * 0.3 + pied * 0.6, np.full((T, T), 0.05), 4.0)

# 7 roca: estratos y grietas
w = fbm(u, v, 3, 90, 5)
est = fbm(u, v + w * 0.12, (3, 14), 91, 4)
gri = 1 - np.abs(fbm(u, v, 5, 92, 5) - 0.5) * 2; gri = suave(gri, 0.93, 1.0) * 0.45
m = (0.74 + est * 0.55 + (g3 - 0.5) * 0.2) * (1 - gri * 0.45)
guardar(7, "roca", np.dstack([m, m * 0.985, m * 0.96]), est * 1.2 + w * 0.6 - gri * 0.8, np.full((T, T), 0.15), 5.0)

# 8 oro y 9 metal: martillado
d8 = fbm(u, v, 14, 100, 3)
m = 0.95 + (d8 - 0.5) * 0.18 + (g1 - 0.5) * 0.12
guardar(8, "oro", m, d8 * 0.5, 0.82 + (g1 - 0.5) * 0.2, 2.5)
m = 0.95 + (d8 - 0.5) * 0.3 - suave(g2, 0.6, 0.8) * 0.2
guardar(9, "metal", m, d8 * 0.4 + g3 * 0.15, 0.62 - suave(g2, 0.55, 0.8) * 0.35, 2.5)

# 10 tela: trama y pliegues suaves a lo largo de v
tr = 0.5 + 0.25 * np.sin(u * np.pi * 2 * 64) + 0.25 * np.sin(v * np.pi * 2 * 64)
pl = np.sin((u * 4 + fbm(u, v, 3, 110, 2) * 0.5) * np.pi * 2)
m = 0.97 + pl * 0.09 + (tr - 0.5) * 0.12 + (g1 - 0.5) * 0.12
guardar(10, "tela", m, pl * 0.5 + tr * 0.06, np.full((T, T), 0.08), 3.0)

# 11 hoja: manchas de follaje
h = fbm(u, v, 18, 120, 3); h2 = fbm(u, v, 40, 121, 2)
m = 0.55 + suave(h, 0.25, 0.75) * 0.6 + (h2 - 0.5) * 0.5
guardar(11, "hoja", np.dstack([m * (0.95 + h2 * 0.1), m, m * 0.92]), h * 1.0 + h2 * 0.6, np.full((T, T), 0.12), 5.0)

# 12 agua: ondas
on = 0.5 * np.sin((u * 3 + v * 2 + g1 * 1.2) * np.pi * 2) + 0.5 * np.sin((v * 4 - u + g2) * np.pi * 2)
m = 0.95 + on * 0.1 + (g1 - 0.5) * 0.2
guardar(12, "agua", m, on * 0.3 + g2 * 0.4, np.full((T, T), 0.95), 2.5)

# 13 fuego
h = fbm(u, v, (6, 4), 130, 4)
guardar(13, "fuego", np.dstack([0.9 + h * 0.3, 0.55 + h * 0.8, 0.25 + h * 0.9]), h, np.zeros((T, T)), 1.0)

# 14 paja y mies: fibras a lo largo de v
fib = fbm(u, v, (56, 4), 140, 3); man = fbm(u, v, (9, 6), 141, 3)
m = 0.7 + fib * 0.5 + (man - 0.5) * 0.3
guardar(14, "paja", np.dstack([m, m * 0.98, m * 0.88]), fib * 1.1 + man * 0.3, np.full((T, T), 0.1), 4.0)

# 15 ladrillo
d, t, t2, _, _ = celdas(12, 5, 0.5, 15)
junta = suave(d, 0.003, 0.009)
m = 0.78 + t * 0.4 + (g2 - 0.5) * 0.2
col = np.dstack([m, m * (0.97 - t2 * 0.1), m * (0.95 - t2 * 0.12)])
col = col * junta[..., None] + np.array([1.15, 1.2, 1.25]) * 0.75 * (1 - junta[..., None])
guardar(15, "ladrillo", col, junta * 0.8 + g3 * 0.25, np.full((T, T), 0.1), 4.0)

# 16 liso (tinte puro) y 17 brillo (emisivo)
guardar(16, "liso", 1.0 + (g3 - 0.5) * 0.04, g3 * 0.05, np.full((T, T), 0.3), 1.0)
guardar(17, "brillo", 1.0 + (g1 - 0.5) * 0.15, g1 * 0.1, np.full((T, T), 0.6), 1.0)

# 18 hierba
h = fbm(u, v, (40, 40), 150, 3)
m = 0.72 + h * 0.45 + (g1 - 0.5) * 0.35
guardar(18, "hierba", np.dstack([m * (0.95 + g1 * 0.12), m, m * 0.9]), h * 0.9, np.full((T, T), 0.05), 4.0)

# 19 cuero / lona de las tiendas: costuras cada cuarto
cos = np.minimum(np.abs((u * 4) % 1 - 0.5) * 2, 1); cos = suave(1 - cos, 0.94, 0.99)
m = 0.95 + (g1 - 0.5) * 0.3 + (g3 - 0.5) * 0.12 - cos * 0.3
guardar(19, "lona", np.dstack([m, m * 0.98, m * 0.95]), g2 * 0.4 - cos * 0.6, np.full((T, T), 0.12), 3.0)

# ── las de las otras civilizaciones ──

# 20 azulejo (Zahar): estrellas de ocho puntas vidriadas, con su junta
cel = 4
x = (u * cel) % 1.0 * 2 - 1; y = (v * cel) % 1.0 * 2 - 1
ix, iy = np.floor(u * cel).astype(int), np.floor(v * cel).astype(int)
ax, ay = np.abs(x), np.abs(y)
estrella = np.minimum(np.maximum(ax, ay), (ax + ay) / np.sqrt(2) * 1.0)
borde = suave(np.abs(estrella - 0.62), 0.0, 0.07)
dentro = estrella < 0.62
roseta = suave(np.hypot(x, y), 0.16, 0.22)
junta = suave(np.minimum(1 - ax, 1 - ay), 0.0, 0.05)
tono = np.random.default_rng(20).random((cel, cel))[iy % cel, ix % cel]
lum = np.where(dentro, 1.18, 0.88) * mezcla(0.55, 1, borde) * mezcla(1.25, 1, roseta)
lum = lum * (0.94 + tono * 0.1 + (g3 - 0.5) * 0.06) * mezcla(0.5, 1, junta)
col = np.dstack([lum * np.where(dentro, 1.02, 0.92), lum, lum * np.where(dentro, 0.96, 1.06)])
guardar(20, "azulejo", col, junta * 0.7 + (1 - borde) * 0.15, 0.85 * junta, 2.5)

# 21 jeroglífico (Nekhar): arenisca con columnas de signos tallados
cols, filas = 6, 9
cx, cy = u * cols, v * filas
ic, jf = np.floor(cx).astype(int), np.floor(cy).astype(int)
lx, ly = (cx - ic) * 2 - 1, (cy - jf) * 2 - 1
r = np.random.default_rng(21)
signo = r.integers(0, 7, (filas, cols))[jf % filas, ic % cols]
def anillo(px, py, rr, g): return np.abs(np.hypot(px, py) - rr) < g
tallado = np.zeros((T, T), bool)
tallado |= (signo == 0) & anillo(lx, ly, 0.42, 0.09)
tallado |= (signo == 1) & (np.abs(ly) < 0.12) & (np.abs(lx) < 0.6)
tallado |= (signo == 2) & (np.abs(lx) < 0.11) & (np.abs(ly) < 0.6)
tallado |= (signo == 3) & (ly > -0.5) & (np.abs(lx) < (0.5 - (ly + 0.5) * 0.45)) & (ly < 0.55)
tallado |= (signo == 4) & (anillo(lx, ly - 0.3, 0.2, 0.08) | ((np.abs(lx) < 0.08) & (ly < 0.1) & (ly > -0.6)) | ((np.abs(ly + 0.1) < 0.07) & (np.abs(lx) < 0.4)))   # ankh
tallado |= (signo == 5) & (np.abs(ly - 0.18 * np.sin(lx * 9)) < 0.08) & (np.abs(lx) < 0.6)       # agua
tallado |= (signo == 6) & (anillo(lx * 0.6, ly, 0.28, 0.07) | (np.hypot(lx, ly) < 0.12))            # ojo
registro = suave(np.minimum((cx % 1.0), 1 - (cx % 1.0)), 0.0, 0.04)
d, t, t2, _, _ = celdas(3, 2, 0.5, 22, 0.2)
junta = suave(d, 0.002, 0.01)
m = (0.92 + t * 0.12 + (g2 - 0.5) * 0.22 - sucio * 0.08) * mezcla(0.6, 1, junta) * mezcla(0.78, 1, registro)
m = np.where(tallado, m * 0.7, m)
col = np.dstack([m, m * (0.97 - t2 * 0.02), m * (0.9 - t2 * 0.04)])
guardar(21, "jeroglifo", col, junta * 0.6 + registro * 0.3 - tallado * 0.5 + g3 * 0.1, np.full((T, T), 0.15), 4.0)

# 22 mampostería (Avalorn): piedra seca de cantos irregulares, más anchos que altos
r = np.random.default_rng(23)
P = r.random((64, 2))
f1 = np.full((T, T), 9.0); f2 = np.full((T, T), 9.0); idp = np.zeros((T, T), int)
for k, (px, py) in enumerate(P):
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            dd = np.hypot((u - px - ox) * 1.0, (v - py - oy) * 1.7)
            menor = dd < f1
            f2 = np.where(menor, f1, np.minimum(f2, dd)); idp = np.where(menor, k, idp); f1 = np.where(menor, dd, f1)
borde = f2 - f1
junta = suave(borde, 0.0015, 0.011)
redondeo = suave(borde, 0.0, 0.022)
tono = r.random(len(P))[idp]; tono2 = r.random(len(P))[idp]
m = (0.78 + tono * 0.36 + (g2 - 0.5) * 0.3 + (g3 - 0.5) * 0.15) * mezcla(0.22, 1, junta) * mezcla(0.82, 1, redondeo)
musgo = suave(fbm(u, v, 6, 24, 4), 0.6, 0.75)[..., None] * (1 - junta[..., None]) * 0.5
col = np.dstack([m * (0.98 + tono2 * 0.04), m, m * (0.98 - tono2 * 0.05)])
col = col * (1 - musgo) + np.array([0.75, 0.85, 0.55]) * col * musgo
guardar(22, "mamposteria", col, redondeo * 0.9 + g3 * 0.2, 0.2 * junta, 4.5)

# 23 troncos (Nordmark): troncos tumbados uno sobre otro, con su musgo en las juntas
filas = 5
y = v * filas; f = np.floor(y).astype(int); fy = y - f
r = np.random.default_rng(25)
tono = r.random(filas)[f % filas]
redondo = np.sqrt(np.clip(np.sin(fy * np.pi), 0, 1))
corteza = fbm(u + tono, v, (4, 40), 26, 4)
grieta = suave(fbm(u + tono * 0.3, v, (3, 30), 27, 3), 0.66, 0.72)
m = (0.72 + tono * 0.22 + (corteza - 0.5) * 0.6 - grieta * 0.12) * mezcla(0.25, 1.06, redondo)
calafate = suave(redondo, 0.0, 0.3)
col = np.dstack([m, m * 0.95, m * 0.88])
col = col * calafate[..., None] + np.array([0.55, 0.6, 0.4]) * 0.6 * (1 - calafate[..., None])
guardar(23, "troncos", col, redondo * 1.1 + corteza * 0.2 - grieta * 0.2, np.full((T, T), 0.12), 5.0)
# ── las de las tropas (y las criaturas) ──
# 24 cuero: grano fino, arrugas y alguna costura
arr = suave(fbm(u, v, 6, 81, 4), 0.45, 0.6)
poro = fbm(u, v, 64, 82, 2)
costura = (np.abs(((v * 4) % 1) - 0.5) < 0.006) & (((u * 40) % 1) < 0.55)
m = (0.9 + (g2 - 0.5) * 0.25 + (poro - 0.5) * 0.12 - arr * 0.08) * np.where(costura, 0.75, 1.0)
guardar(24, "cuero", np.dstack([m, m * 0.97, m * 0.93]), poro * 0.3 - arr * 0.3 - costura * 0.4, 0.28 + poro * 0.1, 3.0)

# 25 piel: casi lisa, con un leve moteado (el tinte lo pone cada tropa)
m = 1.0 + (g1 - 0.5) * 0.06 + (g3 - 0.5) * 0.05
guardar(25, "piel", np.dstack([m, m * 0.99, m * 0.98]), g3 * 0.08, np.full((T, T), 0.22), 1.0)

# 26 malla: anillos de cota en hileras al tresbolillo
filas, cols = 24, 24
y = v * filas; f = np.floor(y); fy = y - f
x = u * cols + (f % 2) * 0.5; fx = x - np.floor(x)
d = np.hypot(fx - 0.5, (fy - 0.5) * 1.15)
aro = suave(0.42 - np.abs(d - 0.3), 0.27, 0.36)
m = 0.6 + aro * 0.5 + (g3 - 0.5) * 0.1 + (g2 - 0.5) * 0.12
guardar(26, "malla", np.dstack([m, m, m * 1.02]), aro, 0.35 + aro * 0.55, 3.5)

# 27 pelaje: mechones en una dirección (v hacia abajo), con puntas claras
mech = fbm(u, v, (48, 6), 83, 3)
onda = fbm(u, v, (6, 3), 84, 3)
m = 0.84 + mech * 0.24 + (onda - 0.5) * 0.14
guardar(27, "pelaje", np.dstack([m, m * 0.97, m * 0.92]), mech * 0.9 + onda * 0.3, np.full((T, T), 0.1), 4.0)

# 28 escamas: medias lunas superpuestas (armadura de escamas, piel de reptil)
filas, cols = 10, 10
y = v * filas; f = np.floor(y); fy = y - f
x = u * cols + (f % 2) * 0.5; fx = x - np.floor(x)
d = np.hypot(fx - 0.5, (fy - 1.0) * 0.8)
borde = suave(d, 0.5, 0.58)
rr = np.random.default_rng(85).random((filas, cols))
tono = rr[(f % filas).astype(int), (np.floor(x) % cols).astype(int)]
m = (0.8 + tono * 0.2 + fy * 0.22) * mezcla(1.0, 0.6, borde)
guardar(28, "escamas", np.dstack([m, m, m * 0.98]), (1 - borde) * (0.4 + fy * 0.6), 0.4 * (1 - borde) + 0.1, 4.0)

# 29 plumas: hileras de plumas con su cañón
filas, cols = 6, 9
y = v * filas; f = np.floor(y); fy = y - f
x = u * cols + (f % 2) * 0.5; fx = x - np.floor(x)
punta = suave(np.abs(fx - 0.5) * 2, 0.75 - fy * 0.5, 1.0)
canon = np.abs(fx - 0.5) < 0.02
barbas = 0.85 + 0.15 * np.sin((fx - 0.5) * 90 + fy * 20)
m = (0.8 + fy * 0.3) * barbas * mezcla(1, 0.55, punta) * np.where(canon, 1.15, 1.0)
guardar(29, "plumas", np.dstack([m, m, m * 0.98]), fy * 0.6 - punta * 0.4, np.full((T, T), 0.15), 3.0)

print("[Texturas]", DEST, len(os.listdir(DEST)))
