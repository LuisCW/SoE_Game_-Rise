# -*- coding: utf-8 -*-
"""
Las texturas recortadas del follaje del paisaje (copas de los árboles, matas): ramilletes dibujados hoja a hoja, con el alfa
como máscara (el sombreador SoE/Edificio recorta las capas 30 y 31: ver Edificio.shader).

    python Herramientas/texturas_follaje.py

Escribe en Assets/Resources/Modelos/Edificios/Texturas (al lado de las de los edificios, mismo tamaño y formato):
    30_ramas.png / 30_ramas_n.png     cuatro ramilletes de hoja ancha (rejilla de 2×2: cada tarjeta usa uno)
    31_agujas.png / 31_agujas_n.png   cuatro ramas de abeto o pino (agujas a los dos lados de cada ramilla)
El color va en torno a 0,8 y casi gris: el tinte del material (la especie y la estación) pone el verde, el amarillo otoñal…
Las normales, en espacio tangente (OpenGL): cada hoja es un poco abombada, con el nervio hundido.
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.environ.get("FOLLAJE_DEST") or os.path.join(AQUI, "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
LADO = 1024
SS = 2                      # se dibuja al doble y se reduce (bordes suaves)
N = LADO * SS
CELDA = N // 2


def lienzo():
    return np.zeros((N, N, 3), np.float32), np.zeros((N, N), np.float32), np.zeros((N, N), np.float32)


def hoja(col, alfa, alto, cx, cy, ang, largo, ancho, tono, rng):
    """Una hoja lanceolada desde (cx, cy) en la dirección ang: se pinta encima de lo que haya."""
    ca, sa = math.cos(ang), math.sin(ang)
    r = largo + ancho
    x0, x1 = int(max(0, cx - r)), int(min(N, cx + r + 1)); y0, y1 = int(max(0, cy - r)), int(min(N, cy + r + 1))
    if x1 <= x0 or y1 <= y0: return
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    dx, dy = xs - cx, ys - cy
    u = (dx * ca + dy * sa) / largo                 # 0 en el pecíolo, 1 en la punta
    v = (-dx * sa + dy * ca)
    curva = 0.12 * largo * math.sin(rng.uniform(0, 6.28))     # algo curvada
    v = v - curva * u * u
    semi = ancho * 0.5 * np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** 0.75 * (1 - 0.25 * u)
    dentro = (u > 0.02) & (u < 1) & (np.abs(v) < semi)
    if not dentro.any(): return
    t = np.where(dentro, np.abs(v) / np.maximum(semi, 1e-3), 1)
    domo = np.sqrt(np.clip(1 - t * t, 0, 1))
    nervio = np.clip(1 - np.abs(v) / (ancho * 0.05 + 1), 0, 1) * (u < 0.92)
    luz = (0.86 + 0.14 * domo) * (1 - 0.18 * nervio) * (0.94 + 0.12 * u)      # la punta, algo más clara
    c = np.array(tono, np.float32)[None, None, :] * luz[..., None]
    sub = (slice(y0, y1), slice(x0, x1))
    col[sub][dentro] = c[dentro]
    alfa[sub][dentro] = 1.0
    alto[sub][dentro] = (0.35 + 0.65 * domo[dentro] - 0.25 * nervio[dentro]) + rng.uniform(0, 0.4)


def tallo(dib, a, b, g, gris=(120, 110, 95)):
    dib.line([a, b], fill=gris, width=g)


def ramillete(col, alfa, alto, ox, oy, rng):
    """Una ramita con 40–55 hojas que salen a los dos lados, abiertas en abanico (vista desde arriba de la copa)."""
    cx, cy = ox + CELDA * 0.5, oy + CELDA * 0.92
    tallo_img = Image.new("L", (N, N), 0); dib = ImageDraw.Draw(tallo_img)
    tallo_col = Image.new("RGB", (N, N), (0, 0, 0)); dibc = ImageDraw.Draw(tallo_col)
    puntos = []
    # eje principal y 4–6 ramillas
    eje_ang = -math.pi / 2 + rng.uniform(-0.25, 0.25)
    L = CELDA * 0.78
    fin = (cx + math.cos(eje_ang) * L, cy + math.sin(eje_ang) * L)
    for d in (dib, dibc): d.line([(cx, cy), fin], fill=255 if d is dib else (110, 100, 85), width=int(10 * SS))
    ramas = [((cx, cy), fin, L)]
    for k in range(rng.randint(6, 8)):
        t = rng.uniform(0.18, 0.8)
        p = (cx + (fin[0] - cx) * t, cy + (fin[1] - cy) * t)
        lado = 1 if k % 2 else -1
        an = eje_ang + lado * rng.uniform(0.75, 1.25)
        l2 = L * rng.uniform(0.42, 0.6) * (1.1 - t * 0.5)
        q = (p[0] + math.cos(an) * l2, p[1] + math.sin(an) * l2)
        for d in (dib, dibc): d.line([p, q], fill=255 if d is dib else (110, 100, 85), width=int(6 * SS))
        ramas.append((p, q, l2))
    # el tallo, debajo de las hojas
    m = np.asarray(tallo_img, np.float32) / 255 > 0.5
    col[m] = np.asarray(tallo_col, np.float32)[m] / 255 * 0.9
    alfa[m] = 1; alto[m] = 0.2
    # las hojas, de abajo arriba (las de la punta, encima)
    hojas = []
    for (a, b, l) in ramas:
        n = max(4, int(l / (CELDA * 0.055)))
        base_ang = math.atan2(b[1] - a[1], b[0] - a[0])
        for i in range(n):
            t = (i + 0.5) / n
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            for lado in (-1, 1):
                ang = base_ang + lado * rng.uniform(0.55, 1.05) * (1 - 0.4 * t)
                largo = CELDA * rng.uniform(0.13, 0.19) * (1.05 - 0.3 * t)
                hojas.append((t + rng.uniform(0, 0.2), p, ang, largo))
        hojas.append((1.3, b, base_ang + rng.uniform(-0.2, 0.2), CELDA * 0.17))     # la hoja de la punta
    hojas.sort(key=lambda h: h[0])
    for _, p, ang, largo in hojas:
        g = rng.uniform(0.72, 1.0)
        tono = (g * rng.uniform(0.94, 1.04), g, g * rng.uniform(0.86, 1.0))     # gris con un punto amarillo o azulado
        hoja(col, alfa, alto, p[0], p[1], ang, largo, largo * rng.uniform(0.36, 0.46), tono, rng)


def ramita_abeto(col, alfa, alto, ox, oy, rng):
    """Una rama de abeto: eje, ramillas en espiga y agujas cortas y densas a los dos lados."""
    img = Image.new("RGB", (N, N), (0, 0, 0)); dib = ImageDraw.Draw(img)
    msk = Image.new("L", (N, N), 0); dm = ImageDraw.Draw(msk)
    hgt = Image.new("L", (N, N), 0); dh = ImageDraw.Draw(hgt)
    cx, cy = ox + CELDA * 0.5, oy + CELDA * 0.95
    eje_ang = -math.pi / 2 + rng.uniform(-0.15, 0.15)
    L = CELDA * 0.85

    def linea(a, b, g, color, h):
        dib.line([a, b], fill=color, width=g); dm.line([a, b], fill=255, width=g); dh.line([a, b], fill=h, width=g)

    def agujas(a, b, largo, densidad):
        n = int(math.hypot(b[0] - a[0], b[1] - a[1]) / densidad)
        an = math.atan2(b[1] - a[1], b[0] - a[0])
        for i in range(n):
            t = i / max(1, n - 1)
            p = (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
            for lado in (-1, 1):
                aa = an + lado * rng.uniform(0.7, 1.15)
                ll = largo * rng.uniform(0.75, 1.1) * (1 - 0.35 * t)
                q = (p[0] + math.cos(aa) * ll, p[1] + math.sin(aa) * ll)
                g = int(rng.uniform(0.62, 1.0) * 255)
                linea(p, q, int(4 * SS), (g, g, int(g * rng.uniform(0.85, 1.0))), int(120 + rng.uniform(0, 135)))

    fin = (cx + math.cos(eje_ang) * L, cy + math.sin(eje_ang) * L)
    linea((cx, cy), fin, int(9 * SS), (105, 92, 78), 60)
    for k in range(7):
        t = 0.12 + 0.12 * k
        p = (cx + (fin[0] - cx) * t, cy + (fin[1] - cy) * t)
        for lado in (-1, 1):
            an = eje_ang + lado * rng.uniform(0.75, 1.05)
            l2 = L * 0.42 * (1.05 - t * 0.85)
            q = (p[0] + math.cos(an) * l2, p[1] + math.sin(an) * l2)
            linea(p, q, int(5 * SS), (105, 92, 78), 70)
            agujas(p, q, CELDA * 0.07, 7 * SS)
    agujas((cx, cy), fin, CELDA * 0.085, 7 * SS)
    m = np.asarray(msk, np.float32) / 255
    sel = m > 0.5
    col[sel] = np.asarray(img, np.float32)[sel] / 255
    alfa[sel] = 1
    alto[sel] = np.asarray(hgt, np.float32)[sel] / 255


def guardar(nombre, col, alfa, alto, rng):
    # reduce al tamaño final (bordes suaves) y extiende el color bajo lo transparente (los mipmaps no se manchan de negro)
    a = Image.fromarray((alfa * 255).astype(np.uint8)).resize((LADO, LADO), Image.LANCZOS)
    c = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8)).resize((LADO, LADO), Image.LANCZOS)
    h = Image.fromarray((np.clip(alto, 0, 1) * 255).astype(np.uint8)).resize((LADO, LADO), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
    an = np.asarray(a, np.float32) / 255
    cn = np.asarray(c, np.float32) / 255
    lleno = an > 0.3
    media = cn[lleno].mean(0) if lleno.any() else np.array([0.8, 0.8, 0.8])
    cn = cn / np.maximum(media.mean(), 1e-3) * 0.8           # en torno a 0,8, como las demás
    borroso = np.asarray(Image.fromarray((np.clip(cn, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255
    pes = np.asarray(Image.fromarray((an * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32)[..., None] / 255
    relleno = np.where(pes > 0.01, borroso / np.maximum(pes, 1e-3), media * 0.8 / media.mean())
    cn = np.where(lleno[..., None], cn, np.clip(relleno, 0, 1))
    rgba = np.dstack([np.clip(cn, 0, 1), an])
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(DEST, nombre + ".png"))
    # normales del relieve (OpenGL: verde hacia arriba de la imagen)
    hh = np.asarray(h, np.float32) / 255
    gy, gx = np.gradient(hh)
    k = 6.0
    nx, ny, nz = -gx * k, gy * k, np.ones_like(hh)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    nor = np.dstack([nx / l, ny / l, nz / l]) * 0.5 + 0.5
    Image.fromarray((nor * 255 + 0.5).astype(np.uint8), "RGB").save(os.path.join(DEST, nombre + "_n.png"))
    print("escrita", nombre)


def main():
    rng = random.Random(30)
    col, alfa, alto = lienzo()
    for k in range(4): ramillete(col, alfa, alto, (k % 2) * CELDA, (k // 2) * CELDA, rng)
    guardar("30_ramas", col, alfa, alto, rng)
    rng = random.Random(31)
    col, alfa, alto = lienzo()
    for k in range(4): ramita_abeto(col, alfa, alto, (k % 2) * CELDA, (k // 2) * CELDA, rng)
    guardar("31_agujas", col, alfa, alto, rng)


if __name__ == "__main__":
    main()
