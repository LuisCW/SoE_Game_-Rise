# -*- coding: utf-8 -*-
"""
Iconos con relieve para Dominios de Asterra.

Toma las siluetas de game-icons.net (Herramientas/iconos_svg, licencia CC BY 3.0: ver CREDITOS.txt) y las convierte en
iconos «3D»: relieve abombado, metal o esmalte con degradado, reflejo del cielo, brillo especular, contorno oscuro y
sombra. Escribe Assets/Resources/Iconos/<nombre>.png (256×256), que el juego usa en lugar de los iconos dibujados por
código (Iconos.cs). Para cambiar un icono basta con cambiar su SVG o su material en la tabla ICONOS y volver a ejecutar:

    pip install resvg-py pillow numpy
    python Herramientas/iconos_3d.py

Los recursos (oro, comida, madera, mármol) no salen de una silueta: se modelan y renderizan en 3D con
Herramientas/blender_iconos.py (en Herramientas/iconos_render); si hay render de un icono, se usa ese.
"""
import io, os, re, sys
import numpy as np
from PIL import Image, ImageFilter
import resvg_py

RAIZ = os.path.dirname(os.path.abspath(__file__))
SVG = os.path.join(RAIZ, "iconos_svg")
SALIDA = os.path.join(RAIZ, "..", "Assets", "Resources", "Iconos")
RENDERS = os.path.join(RAIZ, "iconos_render")   # iconos modelados en 3D por blender_iconos.py (tienen prioridad)
N = 512          # se pinta a 512 y se reduce a 256 (bordes suaves)
FINAL = 256

# material: (color arriba, color abajo, metal 0..1, brillo especular, dureza)
MATERIALES = {
    "acero":     ((0.95, 0.97, 1.00), (0.42, 0.47, 0.58), 1.0, 0.9, 50),
    "hierro":    ((0.74, 0.76, 0.80), (0.24, 0.26, 0.31), 1.0, 0.7, 40),
    "oro":       ((1.00, 0.90, 0.48), (0.78, 0.42, 0.04), 1.0, 1.0, 45),
    "bronce":    ((0.98, 0.72, 0.45), (0.50, 0.27, 0.10), 1.0, 0.8, 40),
    "cuero":     ((0.78, 0.50, 0.26), (0.38, 0.19, 0.07), 0.0, 0.35, 18),
    "madera":    ((0.86, 0.60, 0.32), (0.44, 0.24, 0.09), 0.0, 0.3, 16),
    "rojo":      ((1.00, 0.46, 0.36), (0.58, 0.06, 0.04), 0.3, 0.8, 60),
    "pergamino": ((1.00, 0.96, 0.82), (0.80, 0.64, 0.40), 0.0, 0.35, 20),
    "piedra":    ((0.92, 0.89, 0.82), (0.50, 0.46, 0.40), 0.0, 0.25, 14),
    "marmol":    ((1.00, 1.00, 0.98), (0.66, 0.68, 0.72), 0.2, 0.6, 40),
    "morado":    ((0.90, 0.66, 1.00), (0.36, 0.10, 0.62), 0.3, 1.0, 70),
    "carne":     ((1.00, 0.58, 0.44), (0.60, 0.16, 0.08), 0.1, 0.6, 35),
    "amarillo":  ((1.00, 0.97, 0.55), (0.96, 0.58, 0.04), 0.4, 0.9, 50),
    "azul":      ((0.55, 0.82, 1.00), (0.08, 0.28, 0.75), 0.3, 0.9, 60),
}

# nombre del icono en el juego → (archivo SVG, material)
ICONOS = {
    "espadas":   ("crossed-swords", "acero"),
    "espada":    ("broadsword", "acero"),
    "martillo":  ("claw-hammer", "hierro"),
    "escudo":    ("roman-shield", "rojo"),
    "copa":      ("trophy-cup", "oro"),
    "libro":     ("spell-book", "rojo"),
    "pergamino": ("scroll-unfurled", "pergamino"),
    "engranaje": ("cog", "acero"),
    "nota":      ("musical-notes", "oro"),
    "saco":      ("swap-bag", "cuero"),
    "matraz":    ("round-bottom-flask", "morado"),
    "castillo":  ("castle", "piedra"),
    "barco":     ("galleon", "madera"),
    "ancla":     ("anchor", "hierro"),
    "corona":    ("crown", "oro"),
    "casco":     ("centurion-helmet", "bronce"),
    "yunque":    ("anvil", "hierro"),
    "pluma":     ("quill-ink", "pergamino"),
    "candado":   ("padlock", "oro"),
    "reloj":     ("hourglass", "oro"),
    "diana":     ("archery-target", "rojo"),
    "rayo":      ("focused-lightning", "amarillo"),
    "flecha":    ("barbed-arrow", "acero"),
    "bota":      ("boots", "cuero"),
    "oro":       ("two-coins", "oro"),
    "comida":    ("meat", "carne"),
    "madera":    ("wood-pile", "madera"),
    "marmol":    ("stone-block", "marmol"),
    "gema":      ("cut-diamond", "morado"),
}


def mascara(nombre):
    """La silueta del SVG (blanca sobre transparente), centrada y con margen para el contorno y la sombra."""
    txt = open(os.path.join(SVG, nombre + ".svg"), encoding="utf-8").read()
    txt = re.sub(r'<path d="M0 0h512v512H0z"\s*/>', "", txt)      # el cuadrado negro de fondo de game-icons
    lado = int(N * 0.8)
    png = bytes(resvg_py.svg_to_bytes(svg_string=txt, width=lado, height=lado))
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    lienzo = Image.new("L", (N, N), 0)
    lienzo.paste(im.getchannel("A"), ((N - lado) // 2, (N - lado) // 2 - 6))
    return lienzo


def desenfocar(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), dtype=np.float32) / 255.0


def pintar(nombre, material):
    top, bot, metal, spec, dureza = MATERIALES[material]
    m = mascara(nombre)
    a = np.asarray(m, dtype=np.float32) / 255.0

    # relieve: un abombado que sube desde los bordes (como un bisel interior redondeado)
    h = 0.55 * desenfocar(a, 5) + 0.45 * desenfocar(a, 14)
    h = np.sqrt(np.clip(h, 0, 1)) * a
    gy, gx = np.gradient(h)
    fuerza = 30.0
    nx, ny, nz = -gx * fuerza, -gy * fuerza, np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / ln, ny / ln, nz / ln

    luz = np.array([-0.55, -0.65, 0.55]); luz /= np.linalg.norm(luz)
    vista = np.array([0, 0, 1.0])
    medio = luz + vista; medio /= np.linalg.norm(medio)
    dif = np.clip(nx * luz[0] + ny * luz[1] + nz * luz[2], 0, 1)
    esp = np.clip(nx * medio[0] + ny * medio[1] + nz * medio[2], 0, 1) ** dureza * spec

    # degradado de arriba abajo en la caja del icono
    ys = np.where(a.max(axis=1) > 0.1)[0]
    y0, y1 = (ys.min(), ys.max()) if len(ys) else (0, N - 1)
    t = np.clip((np.arange(N)[:, None] - y0) / max(1, y1 - y0), 0, 1) * np.ones((1, N))
    base = np.stack([top[i] * (1 - t) + bot[i] * t for i in range(3)], axis=-1)

    # el metal refleja el cielo (claro arriba) y el suelo (oscuro abajo); el esmalte se ilumina más plano
    cielo = np.clip(0.5 - ny * 0.9, 0, 1)[..., None]
    reflejo = 0.55 + 0.75 * cielo
    luzT = (0.42 + 0.75 * dif)[..., None]
    col = base * (luzT * (1 - metal) + reflejo * luzT * metal)
    # oscurecer un poco el borde interior (oclusión) y añadir el brillo
    borde = np.clip(1 - desenfocar(a, 2.5) * 1.15, 0, 1) * a
    col *= (1 - 0.45 * borde)[..., None]
    col += esp[..., None] * np.array([1.0, 0.98, 0.92])
    brillo = np.clip(1 - t * 2.4, 0, 1) * a * 0.14
    col += brillo[..., None]
    col = np.clip(col, 0, 1)

    # contorno oscuro y sombra arrojada
    cont = np.clip(desenfocar(a, 3.2) * 3.2, 0, 1)
    sombra = np.roll(np.roll(cont, 10, axis=0), 4, axis=1)
    sombra = desenfocar(sombra, 7) * 0.5
    oscuro = np.array([0.10, 0.06, 0.03])

    out = np.zeros((N, N, 4), dtype=np.float32)
    # sombra
    out[..., :3] = 0; out[..., 3] = sombra
    # contorno encima
    def encima(dst, rgb, alfa):
        ao = alfa + dst[..., 3] * (1 - alfa)
        with np.errstate(invalid="ignore", divide="ignore"):
            for i in range(3):
                dst[..., i] = np.where(ao > 0, (rgb[..., i] * alfa + dst[..., i] * dst[..., 3] * (1 - alfa)) / ao, 0)
        dst[..., 3] = ao
    encima(out, np.broadcast_to(oscuro, (N, N, 3)), cont)
    encima(out, col, a)
    im = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    return im.resize((FINAL, FINAL), Image.LANCZOS)


def de_render(ruta):
    """Un render 3D de Blender (fondo transparente) → icono: recortado y centrado, con contorno oscuro y sombra."""
    im = Image.open(ruta).convert("RGBA")
    caja = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if caja: im = im.crop(caja)
    lado = int(N * 0.9)
    k = lado / max(im.size)
    im = im.resize((max(1, int(im.size[0] * k)), max(1, int(im.size[1] * k))), Image.LANCZOS)
    lienzo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    lienzo.paste(im, ((N - im.size[0]) // 2, (N - im.size[1]) // 2 - 6))
    a = np.asarray(lienzo.getchannel("A"), dtype=np.float32) / 255.0
    cont = np.clip(desenfocar(a, 3.0) * 3.4, 0, 1)
    sombra = desenfocar(np.roll(np.roll(cont, 10, axis=0), 4, axis=1), 7) * 0.5
    out = np.zeros((N, N, 4), dtype=np.float32)
    out[..., 3] = sombra
    oscuro = np.array([0.10, 0.06, 0.03])
    def encima(dst, rgb, alfa):
        ao = alfa + dst[..., 3] * (1 - alfa)
        with np.errstate(invalid="ignore", divide="ignore"):
            for i in range(3):
                dst[..., i] = np.where(ao > 0, (rgb[..., i] * alfa + dst[..., i] * dst[..., 3] * (1 - alfa)) / ao, 0)
        dst[..., 3] = ao
    encima(out, np.broadcast_to(oscuro, (N, N, 3)), cont)
    col = np.asarray(lienzo, dtype=np.float32)[..., :3] / 255.0
    encima(out, col, a)
    res = Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")
    return res.resize((FINAL, FINAL), Image.LANCZOS)


def main():
    os.makedirs(SALIDA, exist_ok=True)
    solo = sys.argv[1:]
    for clave, (svg, mat) in ICONOS.items():
        if solo and clave not in solo: continue
        ren = os.path.join(RENDERS, clave + ".png")
        if os.path.exists(ren):
            de_render(ren).save(os.path.join(SALIDA, clave + ".png"))
            print("icono", clave, "<- render 3D de Blender")
            continue
        pintar(svg, mat).save(os.path.join(SALIDA, clave + ".png"))
        print("icono", clave, "<-", svg, "(" + mat + ")")


if __name__ == "__main__":
    main()
