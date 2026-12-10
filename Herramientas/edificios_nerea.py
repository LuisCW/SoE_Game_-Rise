# -*- coding: utf-8 -*-
"""Los edificios del puerto (los llama blender_edificios_imperio.py): piedra tallada y mármol con los estucos de Nerea,
tejados rojos, cúpulas de teja azul y el tridente de la Clase de Tharos. Cada función dibuja un nivel."""
import math
from blender_imperial import *
from edificios_varenna import Z0, est, linterna, escorpion, muro_poste, muro_tramo, HUECO

MAR = (0.33, 0.58, 0.70)      # como el mar del juego
NEGRA = ("Roca", ROCA_NEGRA)
COSTA = ("Roca", (0.50, 0.46, 0.43))


def ep(n, tinte=OCRE):
    """El aspecto en el puerto: estuco de color siempre, y la piedra y el mármol van ganando."""
    e = dict(muro=("Estuco", tinte), zocalo="Sillar", cornisa="Sillar", marco="Sillar", pil=None, col="Sillar", cap="Sillar", franja=None)
    if n >= 2: e.update(pil="Sillar")
    if n >= 3: e.update(cornisa="Marmol", marco="Marmol", col="Marmol", cap="Marmol", pil="Marmol")
    if n >= 5: e.update(cap="Oro", franja=("Estuco", AZUL))
    return e


def agua(m, x0, y0, x1, y1, z=0.045, paso=0.45): m.suelo(x0, y0, x1, y1, z, ("Agua", MAR), paso)


def buganvilla(m, x, y, z, w=0.4, h=0.5, rot=0.0, c=(0.80, 0.16, 0.46)):
    """Buganvilla que trepa por una pared (la pared a +Y)."""
    with m.en(x, y, z, rot):
        m.barra((0, 0, 0), (w * 0.1, 0, h), 0.03, "Madera")
        for k in range(6):
            a = -w / 2 + w * ((k * 37) % 100) / 100; zz = h * (0.35 + 0.65 * ((k * 53) % 100) / 100)
            m.esfera(a, -0.03, zz, 0.085, ("Hoja", c if k % 3 else (0.28, 0.42, 0.18)), 6, 4, sz=0.85)


def pila_cajas(m, x, y, z, n):
    pos = [(0, 0, 0, 0.26), (0.29, 0.04, 0, 0.24), (0.1, -0.28, 0, 0.22), (0.1, 0.02, 0.26, 0.22), (0.36, -0.26, 0, 0.2), (-0.26, -0.1, 0, 0.2)]
    for k in range(min(n, len(pos))):
        a, b, c, s = pos[k]; m.caja_madera(x + a, y + b, z + c, s, (k * 17) % 30 - 10)


def muelle_frente(m, s, n, bolardos=4):
    """Borde de muelle de piedra en el frente, con bolardos y norays."""
    m.caja(0, -s + 0.09, 0, 2 * s + 0.03, 0.22, 0.13, "Sillar" if n < 3 else "Marmol")
    for k in range(bolardos): m.bolardo(-s + 0.25 + (2 * s - 0.5) * k / (bolardos - 1), -s + 0.1, 0.13, 0.16, "Sillar" if n < 3 else ("Metal", (0.30, 0.30, 0.33)))


def capitania(m, n):
    """Prefectura de la flota: el centro del puerto."""
    e = ep(n, OCRE)
    m.base(6, "Losas", z=Z0, paso=0.75)
    s = 2.88
    # muelle y agua delante
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -2.1, 0.1, 0.8)
    for x in (-2.0, 0, 2.0): m.caja(x, -2.45, 0, 0.62, 0.78, 0.22, "Sillar" if n < 3 else "Marmol"); m.bolardo(x - 0.2, -2.72, 0.22, 0.16, ("Metal", (0.30, 0.30, 0.33))); m.bolardo(x + 0.2, -2.72, 0.22, 0.16, ("Metal", (0.30, 0.30, 0.33)))
    m.caja(0, -2.02, 0, 2 * s - 0.04, 0.2, 0.22, "Sillar")
    m.casco(-1.0, -2.46, 0.02, 1.1 if False else 0.9, 0.42, 0.22, rot=90, cuadernas=False, cubierta=True, n=8)
    m.casco(1.0, -2.46, 0.02, 0.9, 0.42, 0.22, rot=90, cuadernas=False, cubierta=True, n=8, raya=(0.62, 0.14, 0.12))
    # podio
    zp = 0.36 + 0.04 * n
    m.caja(0, 0.45, 0, 4.7, 3.3, zp - 0.05, "Sillar"); m.caja(0, 0.45, zp - 0.05, 4.8, 3.4, 0.05, "Marmol" if n >= 3 else "Sillar")
    m.escalera(0, -1.252, Z0, 1.9, 0.55, zp, "Marmol" if n >= 2 else "Sillar", 5)
    # cuerpo central y alas
    h = 1.15 + 0.1 * n
    yf = -0.35
    zc = m.cuerpo(0, 0.75, zp, 2.3, 2.0, h + 0.2, e["muro"] if n < 4 else "Marmol", e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    for sx in (-1, 1):
        zw = m.cuerpo(sx * 1.68, 0.75, zp, 1.15, 1.7, h * 0.78, ("Estuco", OCRE if sx < 0 else ROSA), e["zocalo"], e["cornisa"], e["pil"], e["franja"])
        m.tejado4(sx * 1.68 - 0.575, -0.1, sx * 1.68 + 0.575, 1.6, zw, 0.4, alero=0.12)
        for k in (-1, 1):
            m.ventana(sx * 1.68 + k * 0.28, -0.105, zp + h * 0.3, 0.2, 0.3, e["marco"], arco=True, postigos=None)
            m.caja(sx * 1.68 + k * 0.28, -0.14, zp + h * 0.3 - 0.06, 0.32, 0.1, 0.06, "Madera", bis=False); m.mata(sx * 1.68 + k * 0.28, -0.16, zp + h * 0.3, 0.07, flores=(0.85, 0.2, 0.45))
        for k in range(3): m.ventana(sx * 2.26, 0.3 + 0.45 * k, zp + h * 0.3, 0.18, 0.28, e["marco"], rot=sx * 90, arco=True)
        if n >= 2: buganvilla(m, sx * 1.16, -0.16, zp, 0.3, h * 0.7)
    m.tejado4(-1.15, -0.25, 1.15, 1.75, zc, 0.42, alero=0.12)
    # pórtico con frontón
    nc = 4 if n < 3 else 6
    hp = h + 0.02
    for k in range(nc): m.col(-1.0 + 2.0 * k / (nc - 1), yf - 0.45, zp, hp, 0.085, e["col"], e["cap"], seg=10)
    m.caja(0, yf - 0.2, zp + hp, 2.3, 0.75, 0.16, "Marmol" if n >= 3 else "Sillar")
    m.prisma([(-1.2, zp + hp + 0.16), (1.2, zp + hp + 0.16), (0, zp + hp + 0.62)], yf - 0.5, yf + 0.6, "Marmol" if n >= 3 else ("Estuco", CREMA))
    for sx in (-1, 1): m.barra((sx * 1.28, yf - 0.55, zp + hp + 0.14), (0, yf - 0.55, zp + hp + 0.68), 0.07, "Sillar" if n < 3 else "Marmol")
    m.faldon((-1.3, yf - 0.58, zp + hp + 0.15), (-1.3, yf - 0.58, zp + hp + 0.15), (0, yf + 0.5, zp + hp + 0.66), (0, yf - 0.58, zp + hp + 0.66)) if False else None
    for sx in (-1, 1):
        a, b = (sx * 1.3, yf - 0.58, zp + hp + 0.14), (sx * 1.3, yf + 0.6, zp + hp + 0.14)
        c, d = (0, yf + 0.6, zp + hp + 0.68), (0, yf - 0.58, zp + hp + 0.68)
        m.faldon(a, b, c, d) if sx > 0 else m.faldon(b, a, d, c)
    m.tridente(0, yf - 0.53, zp + hp + 0.2, 0.4)
    m.puerta(0, yf + 0.095, zp, 0.46, 0.66, "Bronce", e["marco"], arco=True)
    for k in (-1, 1): m.ventana(k * 0.66, yf + 0.095, zp + 0.4, 0.24, 0.36, e["marco"], arco=True, luz=True)
    for k in (-1, 1): m.pendon(k * 1.02, yf + 0.08, zp + hp * 0.95, 0.24, 0.6, emblema="tridente") if n >= 2 else None
    # cúpula de teja azul
    if n >= 2:
        r = 0.5 + 0.05 * n
        m.cupula(0, 0.95, zc + 0.16, r, "Teja", 0.55, e["muro"] if n < 4 else "Marmol", 16, nervios=8 if n >= 4 else 0, linterna="Marmol", ventanas=8, tinte=AZUL)
    # torre con su luz, atrás a la derecha
    ht = 2.3 + 0.24 * n
    m.caja(1.95, 1.75, 0, 0.95, 0.95, 0.5, "Sillar", r=0.93); m.caja(1.95, 1.75, 0.4, 0.8, 0.8, ht - 0.4, "Sillar" if n < 4 else "Marmol")
    for zz in (0.5, 0.78): m.caja(1.95, 1.75, ht * zz, 0.88, 0.88, 0.08, "Marmol", bis=False)
    for r_ in (0, -90):
        with m.en(1.95, 1.75, 0, r_): m.ventana(0, -0.405, ht * 0.58, 0.16, 0.3, "Marmol", arco=True); m.ventana(0, -0.405, ht * 0.84, 0.2, 0.2, "Marmol", arco=True, luz=True)
    m.caja(1.95, 1.75, ht, 1.0, 1.0, 0.1, "Marmol")
    for sx in (-1, 1):
        for sy in (-1, 1): m.col(1.95 + sx * 0.36, 1.75 + sy * 0.36, ht + 0.1, 0.5, 0.06, "Marmol", e["cap"])
    m.brasero(1.95, 1.75, ht + 0.1, 0.16, 0.17)
    m.caja(1.95, 1.75, ht + 0.6, 1.0, 1.0, 0.08, "Marmol"); m.tejado4(1.5, 1.3, 2.4, 2.2, ht + 0.68, 0.4, alero=0.06); m.esfera(1.95, 1.75, ht + 1.14, 0.08, "Oro", 8, 5)
    # columna rostral
    with m.en(-2.3, -1.45, Z0):
        m.caja(0, 0, 0, 0.5, 0.5, 0.2, "Sillar"); m.col(0, 0, 0.2, 1.25 + 0.1 * n, 0.14, "Marmol", e["cap"], seg=12)
        for k in range(min(3, n)):
            for sx in (-1, 1): m.barra((sx * 0.1, 0, 0.55 + 0.33 * k), (sx * 0.36, 0, 0.6 + 0.33 * k), 0.12, "Bronce", 0.04)
        zt = 1.45 + 0.1 * n
        if n >= 3: m.estatua(0, 0, zt, 0.5, "Bronce" if n < 5 else "Oro", 0)
        else: m.esfera(0, 0, zt + 0.1, 0.13, "Bronce", 8, 5)
    # anclas, estandartes, cipreses
    m.ancla(2.2, -1.5, Z0, 0.75, 20, rx=-18); m.cuerda(1.75, -1.6, Z0, 0.17); pila_cajas(m, 1.25, -1.65, Z0, 1 + n)
    for k in range(min(4, n)): m.anfora(-1.35 + 0.17 * k, -1.7 + 0.06 * (k % 2), Z0, 0.32)
    for sx in (-1, 1):
        m.estandarte(sx * 1.3, -1.35, Z0, 1.5 + 0.06 * n, 0.34, emblema="tridente" if sx < 0 else "sol")
        m.cipres(sx * 2.62, -0.4, Z0, 1.1) if n >= 2 else None
        m.cipres(sx * 2.62, 0.5, Z0, 1.25) if n >= 3 else None
    if n >= 4: m.soldado(-0.75, -1.5, Z0, 0.55, 0, "lanza", capa=(0.14, 0.2, 0.34)); m.soldado(0.75, -1.5, Z0, 0.55, 0, "lanza", capa=(0.14, 0.2, 0.34))
    if n >= 5:
        for sx in (-1, 1): m.estatua(sx * 1.2, yf - 0.4, zp + hp + 0.16, 0.4, "Oro", 0); m.brasero(sx * 1.05, -1.86, Z0, 0.4, 0.14)
        m.estatua(0, yf - 0.35, zp + hp + 0.66, 0.42, "Oro", 0)


def lonja(m, n):
    """Lonja: el mercado cubierto del muelle."""
    e = ep(n, CREMA)
    m.base(3, "Losas")
    muelle_frente(m, 1.38, n)
    h = 0.66 + 0.08 * n
    x0, x1, y0, y1 = -1.15, 1.15, 0.0, 1.15
    for k in range(4): m.arco(-0.8625 + 0.575 * k, y0, Z0, 0.575, h, 0.14, 0.42, h * 0.44, e["muro"], intrados="Sillar")
    for k in range(2): m.arco(x0, y0 + 0.29 + 0.575 * k, Z0, 0.575, h, 0.14, 0.4, h * 0.44, e["muro"], rot=90)
    for k in range(2): m.arco(x1, y0 + 0.29 + 0.575 * k, Z0, 0.575, h, 0.14, 0.4, h * 0.44, e["muro"], rot=90)
    m.caja(0, y1, Z0, 2.3, 0.14, h, e["muro"])
    for k in range(5):
        if n >= 3: m.col(x0 + 0.575 * k, y0 - 0.1, Z0, h, 0.05, e["col"], e["cap"])
        else: m.caja(x0 + 0.575 * k, y0, Z0, 0.17, 0.2, h, "Sillar")
    zc = Z0 + h
    m.caja(0, 0.575, zc, 2.36, 1.2, 0.07, e["cornisa"])
    m.tejado4(x0, y0, x1, y1, zc + 0.07, 0.42, alero=0.12)
    if n >= 4:      # linterna central de teja azul
        m.cupula(0, 0.575, zc + 0.3, 0.3, "Teja", 0.6, e["muro"], 12, linterna="Marmol", ventanas=6, tinte=AZUL)
    # puestos
    cols = [(ROJO, CREMA), ((0.16, 0.34, 0.5), CREMA), ((0.82, 0.6, 0.18), CREMA), ((0.3, 0.46, 0.3), CREMA)]
    for k in range(min(3, n)):
        x = -0.85 + 0.85 * k; c1, c2 = cols[k]
        m.toldo(x, -0.16, Z0 + 0.62, 0.66, 0.46, 0.14, c1, c2, 6, alto=0.62)
        m.caja(x, -0.5, Z0, 0.62, 0.26, 0.24, "Madera"); m.caja(x, -0.5, Z0 + 0.24, 0.66, 0.3, 0.025, ("Madera", (0.66, 0.48, 0.3)), bis=False)
        if k == 0:
            for j in range(5): m.pez(x - 0.22 + 0.11 * j, -0.5, Z0 + 0.275, 0.15, 90)
        elif k == 1:
            for j in range(5): m.esfera(x - 0.2 + 0.1 * j, -0.5 + 0.05 * (j % 2), Z0 + 0.31, 0.055, ("Liso", [(0.9, 0.5, 0.1), (0.75, 0.15, 0.12), (0.5, 0.65, 0.2)][j % 3]), 6, 4)
        else:
            for j in range(4): m.anfora(x - 0.2 + 0.13 * j, -0.5, Z0 + 0.26, 0.2)
    for k in range(2 + n): m.anfora(-1.15 + 0.15 * (k % 4), -0.95 - 0.12 * (k // 4), Z0, 0.27)
    pila_cajas(m, 0.35, -0.88, Z0, 1 + n); m.barril(0.95, -0.9, Z0)
    if n >= 2: m.barril(1.15, -0.72, Z0, tinte=(0.4, 0.26, 0.16)); m.saco(0.1, -0.98, Z0)
    if n >= 3: m.estandarte(1.2, -1.12, 0.12, 1.2, emblema="tridente"); m.monedas(-0.3, -1.0, Z0, 0.13, 0.1, 6)
    if n >= 4: m.maceta(-1.22, -0.3, Z0); m.maceta(1.22, -0.3, Z0)
    if n >= 5:
        for sx in (-1, 1): m.caja(sx * 1.15, 0.02, zc, 0.3, 0.3, 0.42, e["muro"]); m.caja(sx * 1.15, 0.02, zc + 0.42, 0.38, 0.38, 0.05, "Marmol"); m.cupula(sx * 1.15, 0.02, zc + 0.46, 0.15, "Teja", 0.3, "Marmol", 10, ventanas=0, tinte=AZUL)
    if n >= 5: m.estatua(-0.02, -1.0, Z0, 0.45, "Bronce", 0.18); m.tridente(0, -0.09, zc - 0.2, 0.22); m.cofre(0.75, -1.1, Z0, 0.28, 20)


def pesqueria(m, n):
    """Pesquería: la casa del pescador, sus redes y su barca."""
    e = ep(n, ROSA)
    m.base(3, "Losas" if n >= 3 else "Tierra")
    agua(m, -1.27, -1.27, 1.27, -0.75, 0.1)
    m.caja(0, -0.72, 0, 2.6, 0.12, 0.16, "Sillar" if n >= 2 else "Madera")
    # casa
    h = 0.62 + 0.07 * n
    zc = m.cuerpo(0.55, 0.75, Z0, 1.25, 0.9, h, e["muro"], e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    m.tejado2(-0.075, 0.3, 1.175, 1.2, zc, 0.34, muro=e["muro"])
    m.puerta(0.35, 0.295, Z0, 0.22, 0.36, marco=e["marco"], tinte=(0.2, 0.38, 0.52), arco=n >= 3)
    m.ventana(0.82, 0.295, Z0 + 0.28, 0.2, 0.2, e["marco"], postigos=(0.2, 0.38, 0.52))
    m.ventana(-0.08, 0.75, Z0 + 0.3, 0.2, 0.2, e["marco"], rot=-90, postigos=(0.2, 0.38, 0.52))
    if n >= 2: buganvilla(m, 1.1, 0.24, Z0, 0.2, 0.6)
    if n >= 3:
        zb = m.cuerpo(-0.75, 0.85, Z0, 0.85, 0.7, 0.5, ("Estuco", OCRE), e["zocalo"], e["cornisa"])
        m.tejado2(-1.175, 0.5, -0.325, 1.2, zb, 0.24, eje="y", muro=("Estuco", OCRE))
        m.puerta(-0.75, 0.495, Z0, 0.3, 0.3, marco=e["marco"], arco=True, tinte=(0.2, 0.38, 0.52))
    else: m.red(-0.75, 0.75, Z0, 0.8, 0.6)
    # secadero de pescado
    for k in range(1 + min(2, n // 2)):
        y = 0.05 - 0.28 * k
        for s in (-1, 1):
            m.barra((-0.95 + s * 0.4, y - 0.1, Z0), (-0.95 + s * 0.4, y, Z0 + 0.5), 0.035, "Madera"); m.barra((-0.95 + s * 0.4, y + 0.1, Z0), (-0.95 + s * 0.4, y, Z0 + 0.5), 0.035, "Madera")
        m.barra((-1.38, y, Z0 + 0.48), (-0.52, y, Z0 + 0.48), 0.03, "Madera")
        for j in range(6):
            with m.en(-1.25 + 0.12 * j, y, Z0 + 0.42, 0, ry=90): m.pez(0.02, 0, -0.035, 0.16)
    # barca (y otra más con el nivel), barriles, nasas
    m.casco(-0.35, -1.0, 0.08, 1.0, 0.4, 0.24, rot=90, cuadernas=False, cubierta=False, n=8, raya=(0.18, 0.36, 0.5))
    m.barra((-0.35, -1.0, 0.12), (-0.35, -1.0, 0.95), 0.03, "Madera"); m.barra((-0.72, -0.98, 0.5), (0.02, -0.98, 0.92), 0.025, "Madera")
    if n >= 4: m.casco(0.82, -1.02, 0.08, 0.75, 0.34, 0.2, rot=90, cuadernas=False, n=8, raya=ROJO)
    m.barril(0.15, -0.35, Z0); m.barril(0.95, -0.2, Z0, tumbado=20); m.cuerda(-0.2, -0.5, Z0, 0.13)
    for k in range(1 + n // 2):
        m.torno(0.5 + 0.28 * k, -0.45, [(0.11, Z0), (0.14, Z0 + 0.1), (0.1, Z0 + 0.2), (0.04, Z0 + 0.22)], ("Paja", (0.62, 0.45, 0.25)), 8, True)
        for j in range(2): m.pez(0.5 + 0.28 * k, -0.45 + 0.05 * j, Z0 + 0.2, 0.16, 40 * j)
    if n >= 2: m.red(1.05, 0.05, Z0, 0.5, 0.5, 90 if False else 0)
    if n >= 3: m.caja_madera(0.2, 0.05, Z0, 0.24); m.farol(1.2, -0.55, Z0, 0.5)
    if n >= 5: linterna(m, 0.55, 0.75, zc + 0.2, 0.45, 0.32, e); m.estandarte(-0.15, 0.2, Z0, 1.1, emblema="tridente"); m.estatua(1.2, 0.0, Z0, 0.36, "Bronce", 0.14) if False else m.arbol(-1.1, 0.25, Z0, 0.4, 0.14)


def maderero(m, n):
    """Muelle maderero."""
    e = ep(n, ROJIZO)
    m.base(3, "Tierra", "Sillar" if n >= 2 else None)
    agua(m, -1.27, -1.27, 1.27, -0.7, 0.1)
    m.caja(0, -0.66, 0, 2.6, 0.14, 0.16, "Madera" if n < 3 else "Sillar")
    for k in range(5): m.cil(-1.1 + 0.55 * k, -0.75, 0, 0.06, 0.26, "Madera", 7)
    # troncos flotando y balsa
    for k in range(2 + min(n, 3)): m.tronco((-1.1 + 0.02 * k, -0.9 - 0.14 * (k % 3), 0.12), (-0.25 + 0.1 * (k % 2), -0.92 - 0.14 * (k % 3), 0.12), 0.07)
    # nave abierta con la sierra
    h = 0.7 + 0.07 * n
    for x in (0.0, 1.15):
        for y in (0.2, 1.15):
            if n < 3: m.caja(x, y, Z0, 0.1, 0.1, h, "Madera")
            else: m.caja(x, y, Z0, 0.18, 0.18, h, e["muro"]);
    if n >= 3: m.caja(0.575, 1.16, Z0, 1.2, 0.08, h, e["muro"], bis=False)
    for y in (0.2, 1.15): m.caja(0.575, y, Z0 + h, 1.35, 0.1, 0.08, "Madera")
    m.tejado2(-0.08, 0.1, 1.23, 1.25, Z0 + h + 0.08, 0.36, muro="Madera")
    m.caja(0.575, 0.6, Z0 + 0.26, 0.95, 0.3, 0.06, "Madera"); m.tronco((0.1, 0.6, Z0 + 0.41), (0.95, 0.6, Z0 + 0.41), 0.09)
    with m.en(0.6, 0.6, Z0 + 0.44, 0, rx=90): m.cil(0, 0, -0.01, 0.2, 0.02, "Metal", 14, suave=False)
    for x in (0.2, 0.95): m.caja(x, 0.6, Z0, 0.07, 0.26, 0.26, "Madera", bis=False)
    # troncos y tablas en tierra, grúa
    m.troncos(-0.75, 0.85, Z0, min(10, 3 + n), 0.95, 0.085, 90, 4)
    m.tablas(-0.95, 0.05, Z0, 2 + n, 0.75, 0.36, 90)
    if n >= 2: m.tablas(0.1, -0.3, Z0, 1 + n, 0.7, 0.32, 90)
    m.grua(0.9, -0.12, Z0, 1.15 + 0.06 * n, 0.55, 12, "troncos" if n >= 2 else None, n >= 3)
    m.cuerda(-0.45, -0.42, Z0, 0.13)
    if n >= 3: m.casco(0.55, -1.0, 0.08, 0.95, 0.4, 0.22, rot=90, cuadernas=False, cubierta=True, n=8); [m.tronco((0.25, -1.0 + 0.1 * j, 0.32), (0.85, -1.0 + 0.1 * j, 0.32), 0.05, 6) for j in (-1, 0, 1)]
    if n >= 4: m.estandarte(-1.2, -0.45, Z0, 1.1, emblema="tridente")
    if n >= 5: linterna(m, 0.575, 0.675, Z0 + h + 0.3, 0.5, 0.32, e); m.tridente(-0.16, 0.67, Z0 + h + 0.16, 0.24, rot=-90); m.farol(1.2, -0.5, Z0, 0.55); m.troncos(-0.2, 1.1, Z0, 3, 0.3, 0.07, 0, 2)


def canteraCostera(m, n):
    """Cantera costera: el acantilado oscuro, el mármol y la barcaza que se lo lleva."""
    m.base(3, "Tierra", None)
    agua(m, -1.36, -1.36, 1.36, -0.72, 0.09)
    m.caja(0.1, -0.68, 0, 2.5, 0.16, 0.16, "Sillar" if n >= 2 else COSTA)
    m.roca(0.75, 0.95, 0, 0.66, 0.46, 1.5 + 0.08 * n, COSTA, irr=0.22); m.roca(-0.5, 1.08, 0, 0.6, 0.32, 1.05, COSTA, irr=0.22); m.roca(1.15, 0.1, 0, 0.28, 0.5, 0.75, COSTA, irr=0.25); m.roca(-1.12, 0.75, 0, 0.28, 0.4, 0.6, COSTA, irr=0.25)
    m.roca(-1.15, -1.1, 0, 0.2, 0.18, 0.25, NEGRA, irr=0.25); m.roca(1.2, -0.95, 0, 0.16, 0.2, 0.22, NEGRA, irr=0.25)
    m.caja(0.25, 0.6, 0, 1.6, 0.8, 0.42, "Marmol"); m.caja(0.5, 0.75, 0.42, 1.1, 0.55, 0.36 + 0.03 * n, "Marmol"); m.caja(0.75, 0.86, 0.78 + 0.03 * n, 0.65, 0.36, 0.3, "Marmol")
    m.caja(-0.4, 0.3, 0, 0.5, 0.42, 0.24, "Marmol")
    for k in range(5): m.caja(-0.4 + 0.28 * k, 0.195, 0.3, 0.04, 0.02, 0.1, "Madera", bis=False)
    pos = [(-0.1, -0.3, 6), (0.35, -0.22, -10), (0.75, -0.4, 14), (-0.5, -0.35, -5), (0.15, -0.02, 20), (0.62, -0.02, 2)]
    for k in range(2 + n):
        x, y, r = pos[k]; m.bloque(x, y, Z0, 0.36, 0.28, 0.23, r)
    m.grua(-0.95, -0.25, Z0, 1.2 + 0.07 * n, 0.5, 35, "marmol", n >= 2)
    # barcaza
    m.casco(0.2, -1.04, 0.07, 1.3, 0.46, 0.2, rot=90, cuadernas=False, cubierta=True, n=8)
    for k in range(min(3, n)): m.bloque(-0.1 + 0.32 * k, -1.04, 0.2, 0.28, 0.26, 0.2, 4 * k)
    if n >= 2: m.bolardo(-0.6, -0.68, 0.16); m.bolardo(0.9, -0.68, 0.16); m.cuerda(-0.75, -0.5, Z0, 0.12)
    if n >= 3: m.estandarte(1.2, -0.5, Z0, 1.1, emblema="tridente"); m.torno(0.1, 0.45, [(0.12, 0.42), (0.11, 0.95), (0.1, 1.0)], "Marmol", 10, True)
    if n >= 4: m.estatua(-0.4, 0.3, 0.24, 0.5, "Marmol", 0.06); m.tridente(0.75, 0.66, 0.8, 0.28); m.carro(1.05, -0.1, Z0, -100, "marmol")


def almacenPuerto(m, n):
    """Almacenes del puerto: naves abovedadas con arcos sobre el muelle."""
    e = ep(n, OCRE)
    m.base(3, "Losas")
    muelle_frente(m, 1.38, n)
    naves = 2 if n < 4 else 3
    W = 2.3 / naves
    h = 0.66 + 0.08 * n
    cols = [OCRE, ROSA, CREMA] if naves == 3 else [OCRE, ROJIZO]
    for i in range(naves):
        x = -1.15 + W * (i + 0.5); y0, y1 = -0.15, 1.15
        mt = ("Estuco", cols[i])
        m.arco(x, y0, Z0, W, h, 0.12, W * 0.62, h * 0.42, mt, intrados="Sillar"); m.caja(x, y0 + 0.04, Z0, W * 0.66, 0.03, h * 0.82, ("Liso", HUECO), bis=False)
        m.caja(x, (y0 + y1) / 2 + 0.04, Z0, W, y1 - y0 - 0.06, h, mt, bis=False)
        # bóveda de cañón, con su frente
        R = W / 2 + 0.03; seg = 8
        per = [(R * math.cos(math.pi * k / seg), R * 0.62 * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
        with m.en(x, 0, Z0 + h):
            m.prisma(per, y0 + 0.02, y1, mt, lados="Teja")
            for (a, b), (c, d) in zip(per, per[1:]): m.barra((a, y0 + 0.0, b), (c, y0 + 0.0, d), 0.08, e["cornisa"])
            for k in range(6):
                yy = y0 + 0.2 + (y1 - y0 - 0.25) * k / 5
                for (a, b), (c, d) in zip(per, per[1:]): m.barra((a, yy, b), (c, yy, d), 0.045, "Teja")
            m.ventana(0, y0 + 0.01, 0.06, 0.16, 0.12, e["marco"], arco=True)
        if n >= 2: m.puerta(x, y0 + 0.02, Z0, W * 0.4, h * 0.4, "Madera", "Sillar", arco=True)
        if n >= 3: m.pendon(x + W / 2 - 0.02, y0 - 0.06, Z0 + h * 0.9, 0.16, 0.36, emblema="tridente") if i < naves - 1 else None
    for k in range(naves + 1): m.caja(-1.15 + W * k, -0.17, Z0, 0.14, 0.18, h + 0.04, e["pil"] or "Sillar")
    for k in range(2): m.ventana(-1.155, 0.3 + 0.5 * k, Z0 + 0.3, 0.2, 0.2, e["marco"], rot=-90, reja=True)
    m.caja(0, -0.17, Z0 + h, 2.45, 0.2, 0.06, e["cornisa"], bis=False)
    for k in range(4 + n): m.anfora(-1.15 + 0.15 * (k % 6), -0.6 - 0.14 * (k // 6), Z0, 0.29)
    pila_cajas(m, 0.35, -0.6, Z0, 2 + n); m.barril(0.0, -0.85, Z0)
    for k in range(min(3, n)): m.barril(1.0, -0.55 - 0.22 * k, Z0, tumbado=0)
    if n >= 2: m.saco(-0.35, -0.95, Z0); m.saco(-0.2, -0.85, Z0)
    if n >= 3: m.grua(-0.85, -0.85, Z0, 1.1, 0.35, -30, "caja", False) if False else m.carro(-0.75, -0.95, Z0, 100, "sacos")
    if n >= 4: m.estandarte(1.22, -0.95, Z0, 1.15); m.cuerda(0.55, -1.02, Z0); m.grua(-1.1, -0.62, Z0, 1.0, 0.35, 40, "caja", False)
    if n >= 5: m.cupula(0, 0.6, Z0 + h + W * 0.22, 0.3, "Teja", 0.6, ("Estuco", CREMA), 12, nervios=6, ventanas=6, tinte=AZUL)
    if n >= 5:
        for i in range(naves): m.tridente(-1.15 + W * (i + 0.5), -0.18, Z0 + h + 0.1, 0.17); m.esfera(-1.15 + W * (i + 0.5), -0.15, Z0 + h + W * 0.36, 0.06, "Oro", 7, 5)


def astillero(m, n):
    """Navalia: los varaderos con arcos y la nave en grada, más avanzada en cada nivel."""
    e = ep(n, ROJIZO)
    m.base(5, "Losas", paso=0.6)
    s = 2.36
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -1.6, 0.1, 0.7)
    m.caja(0, -1.54, 0, 2 * s - 0.1, 0.14, 0.16, "Sillar")
    # grada central
    m.prisma_x([(-2.2, 0.02), (0.95, 0.02), (0.95, 0.2), (-2.2, 0.06)], 1.25, "Sillar")
    for k in range(9): m.caja(-0.55, -1.5 + 0.28 * k, 0.1 + 0.012 * k, 1.1, 0.08, 0.05, "Madera", bis=False) if False else m.barra((-0.6, -1.6 + 0.28 * k, 0.11 + 0.012 * k), (0.6, -1.6 + 0.28 * k, 0.11 + 0.012 * k), 0.09, "Madera", seg=6)
    # la nave
    forro = {1: 0.0, 2: 0.36, 3: 0.71, 4: 1.0, 5: 1.0}[n]
    m.casco(0, -0.25, 0.26, 2.3, 0.78, 0.5, forro=forro, cuadernas=n < 4, cubierta=n >= 4, raya=ROJO if n >= 4 else None, n=12, espolon=n >= 3)
    for k in (-1, 0, 1):
        for sx in (-1, 1): m.barra((sx * 0.62, -0.25 + 0.7 * k, 0.12), (sx * 0.33, -0.25 + 0.7 * k, 0.5), 0.06, "Madera")
    if n >= 5:
        m.cil(0, -0.35, 0.5, 0.035, 1.5, "Madera", 7); m.barra((-0.6, -0.37, 1.65), (0.6, -0.37, 1.65), 0.05, "Madera")
        m.prisma([(-0.55, 0.9), (0.55, 0.9), (0.58, 1.62), (-0.58, 1.62)], -0.42, -0.4, ("Tela", ROJO)); m.sol(0, -0.43, 1.27, 0.16)
        for k in range(5):
            for sx in (-1, 1): m.remo((sx * 0.3, -0.75 + 0.22 * k, 0.72), (sx * 0.72, -0.8 + 0.22 * k, 0.3))
    # naves cubiertas al fondo (navalia)
    h = 1.0 + 0.08 * n
    for k, x in enumerate((-1.62, 0.0, 1.62)):
        W = 1.5
        mt = e["muro"] if n < 4 else "Sillar"
        m.arco(x, 1.0, Z0, W, h + 0.1, 0.2, W * 0.66, h * 0.4, mt, intrados="Sillar", seg=8)
        m.caja(x, 1.14, Z0, W * 0.7, 0.04, h * 0.9, ("Liso", HUECO), bis=False)
        for sx in (-1, 1): m.caja(x + sx * (W / 2 - 0.08), 1.6, Z0, 0.16, 1.1, h + 0.1, mt, bis=False)
        m.caja(x, 2.13, Z0, W, 0.12, h + 0.1, mt, bis=False)
        m.caja(x, 1.6, Z0 + h + 0.1, W + 0.08, 1.3, 0.06, e["cornisa"], bis=False)
        m.tejado2(x - W / 2, 1.0, x + W / 2, 2.18, Z0 + h + 0.16, 0.42, eje="y", muro=mt, alero=0.06)
        if n >= 3: m.tridente(x, 0.95, Z0 + h + 0.2, 0.28)
        for sx in (-1, 1): m.col(x + sx * (W / 2 - 0.06), 0.84, Z0, h + 0.05, 0.065, e["col"], e["cap"]) if n >= 3 else m.caja(x + sx * (W / 2 - 0.06), 0.92, Z0, 0.16, 0.12, h + 0.1, "Sillar", bis=False)
        if n >= 4: m.estatua(x + W / 2 + 0.06, 0.95, Z0 + h + 0.16, 0.34, "Bronce" if n < 5 else "Oro", 0) if k < 2 else None
        if k != 1 and n >= 2:   # proas que asoman
            with m.en(x, 1.0, 0): m.casco(0, 0.35, 0.12, 1.5, 0.6, 0.42, n=8, cuadernas=False, cubierta=True, raya=(0.18, 0.36, 0.5) if k == 0 else ROJO, espolon=True)
    # materiales
    m.troncos(-1.75, -0.55, Z0, 4 + n, 1.0, 0.09, 0, 4); m.tablas(-1.3, -1.25, Z0, 2 + n, 0.8, 0.4, 90)
    m.grua(1.55, 0.1, Z0, 1.6 + 0.08 * n, 0.65, -50, "troncos" if n >= 2 else None, n >= 2)
    m.tablas(1.75, -0.7, Z0, 1 + n, 0.7, 0.34); m.barril(1.2, -1.25, Z0); m.cuerda(1.55, -1.3, Z0, 0.16)
    with m.en(0.98, -0.95, Z0):      # caldera de brea
        m.llama(0, 0, 0.02, 0.1); m.torno(0, 0, [(0.1, 0.12), (0.17, 0.2), (0.17, 0.34), (0.13, 0.34)], ("Metal", (0.2, 0.2, 0.22)), 9, True); m.cil(0, 0, 0.3, 0.13, 0.02, ("Liso", (0.06, 0.05, 0.05)), 9)
    if n >= 2: m.casco(1.4, -1.95, 0.06, 1.1, 0.45, 0.24, rot=90, cuadernas=False, cubierta=True, n=8)
    if n >= 3: m.estandarte(-2.15, -1.35, Z0, 1.5, emblema="tridente"); m.ancla(2.1, -1.25, Z0, 0.6, -20, -15)
    if n >= 4: m.estandarte(2.15, -0.1, Z0, 1.5); m.casco(-1.4, -1.95, 0.06, 1.2, 0.48, 0.26, rot=90, cuadernas=False, cubierta=True, n=8, raya=ROJO)
    if n >= 5: m.brasero(-0.85, -1.35, Z0, 0.36, 0.13); m.brasero(0.85, -1.35, Z0, 0.36, 0.13)


def darsena(m, n):
    """Dársena: los muelles. Los huecos de agua respetan Arquitecto.AtraquesDarsena."""
    s = 1.93
    agua(m, -s, -s, s, s, 0.045, 0.5)
    mt = "Madera" if n == 1 else "Sillar" if n < 4 else "Marmol"
    cu = ("Madera", (0.62, 0.46, 0.3)) if n == 1 else "Losas"
    zc = 0.15 + 0.012 * n
    def muelle(x0, y0, x1, y1):
        if n == 1:
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, zc - 0.05, x1 - x0, y1 - y0, 0.05, cu, bis=False)
            nx, ny = max(2, round((x1 - x0) / 0.5) + 1), max(2, round((y1 - y0) / 0.5) + 1)
            for i in range(nx):
                for j in range(ny): m.cil(x0 + 0.06 + (x1 - x0 - 0.12) * i / (nx - 1), y0 + 0.06 + (y1 - y0 - 0.12) * j / (ny - 1), 0, 0.045, zc + 0.05, "Madera", 6)
        else:
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, 0, x1 - x0, y1 - y0, zc - 0.03, mt, bis=True)
            m.caja((x0 + x1) / 2, (y0 + y1) / 2, zc - 0.03, x1 - x0 + 0.03, y1 - y0 + 0.03, 0.03, "Marmol" if n >= 3 else "Sillar", techo="Losas", bis=False)
    muelle(-s, 1.42, s, s)                        # fondo
    muelle(-s, -1.35, -1.42, 1.42); muelle(1.42, -1.35, s, 1.42)      # costados
    muelle(-0.79, -0.95, -0.57, 1.42); muelle(0.57, -0.95, 0.79, 1.42)      # espigones
    for sx in (-1, 1):
        for y in (-1.15, -0.3, 0.55): m.bolardo(sx * 1.52, y, zc, 0.14, "Madera" if n == 1 else "Sillar" if n < 4 else ("Metal", (0.30, 0.30, 0.33)))
        for y in (-0.8, 0.2, 1.1): m.bolardo(sx * 0.68, y, zc, 0.12, "Madera" if n == 1 else "Sillar" if n < 4 else ("Metal", (0.30, 0.30, 0.33)))
    # mercancía en el muelle del fondo y el costado derecho
    pila_cajas(m, -1.5, 1.68, zc, 1 + n); m.barril(-0.9, 1.7, zc); m.cuerda(-0.5, 1.66, zc, 0.13)
    for k in range(1 + n): m.anfora(0.1 + 0.15 * k, 1.72, zc, 0.26)
    m.ancla(1.7, -0.9, zc, 0.42, 30, -15)
    m.estandarte(1.72, 1.72, zc, 1.3 + 0.05 * n, emblema="tridente")
    if n >= 2: m.farol(-1.72, -1.15, zc, 0.6); m.farol(1.72, -1.15, zc, 0.6); m.barril(1.72, 0.2, zc)
    if n >= 3:      # garita de aduana al fondo
        zt = m.cuerpo(1.05, 1.7, zc, 0.62, 0.4, 0.5, ("Estuco", ROSA), "Sillar", "Marmol")
        m.tejado4(0.74, 1.5, 1.36, 1.9, zt, 0.2, alero=0.06); m.puerta(1.05, 1.495, zc, 0.18, 0.28, marco="Marmol", tinte=(0.2, 0.38, 0.52))
        m.grua(-1.5, 0.55, zc, 1.1, 0.2, -90, "caja", False)
    if n >= 4:
        for sx in (-1, 1): m.caja(sx * 1.67, -1.32, 0, 0.46, 0.46, zc + 0.16, "Sillar"); m.col(sx * 1.67, -1.32, zc + 0.16, 0.7, 0.1, "Marmol", "Marmol" if n < 5 else "Oro", seg=10)
        m.soldado(-1.68, 0.0, zc, 0.5, -60, "lanza", capa=(0.14, 0.2, 0.34))
    if n >= 5:
        for sx in (-1, 1): m.estatua(sx * 1.67, -1.32, zc + 0.86, 0.45, "Oro", 0, True)
        m.brasero(-0.68, -0.85, zc, 0.26, 0.09); m.brasero(0.68, -0.85, zc, 0.26, 0.09)
        m.estandarte(-1.72, 1.72, zc, 1.5)


def tallerNaval(m, n):
    """Arsenal de la flota: espolones, velas, remos y escorpiones de cubierta."""
    e = ep(n + 1, ROJIZO)
    m.base(4, "Losas")
    h = 0.95 + 0.07 * n
    for k in range(2):      # dos naves
        x = -0.9 + 1.72 * k; W = 1.6
        mt = ("Estuco", ROJIZO if k == 0 else OCRE) if n < 3 else ("Sillar" if k == 0 else ("Estuco", OCRE))
        m.arco(x, 0.1, Z0, W, h, 0.16, 0.95, h * 0.36, mt, intrados="Sillar", seg=8); m.caja(x, 0.2, Z0, 1.0, 0.04, h * 0.88, ("Liso", HUECO), bis=False)
        m.caja(x, 0.95, Z0, W, 1.5, h, mt, bis=False); m.caja(x, 0.94, Z0 + h, W + 0.1, 1.75, 0.06, e["cornisa"], bis=False)
        m.tejado2(x - W / 2, 0.08, x + W / 2, 1.75, Z0 + h + 0.06, 0.46, eje="y", muro=mt)
        for sx in (-1, 1): m.caja(x + sx * (W / 2 - 0.08), 0.05, Z0, 0.18, 0.14, h, e["pil"] or "Sillar")
        m.ventana(x, 0.075, Z0 + h + 0.14, 0.18, 0.14, e["marco"], arco=True)
    for k in range(3): m.ventana(-1.705, 0.45 + 0.5 * k, Z0 + 0.38, 0.22, 0.24, e["marco"], rot=-90, arco=True)
    # espolones de bronce en caballete
    for k in range(min(3, 1 + n // 2)):
        with m.en(-1.35 + 0.62 * k, -0.75, Z0):
            for y in (-0.22, 0.22): m.caja(0, y, 0, 0.36, 0.06, 0.16, "Madera", bis=False)
            m.prisma_x([(0.4, 0.14), (0.4, 0.42), (-0.1, 0.36), (-0.5, 0.32), (-0.5, 0.24), (-0.1, 0.18)], 0.22, "Bronce")
            for zz in (0.21, 0.28, 0.35): m.caja(0, -0.2, zz, 0.3, 0.5, 0.025, "Oro" if n >= 4 else "Bronce", bis=False)
    # bastidor de remos y vela colgada
    with m.en(1.35, -0.55, Z0):
        for sx in (-1, 1): m.caja(sx * 0.42, 0, 0, 0.06, 0.06, 0.85, "Madera", bis=False)
        for zz in (0.3, 0.75): m.caja(0, 0, zz, 0.95, 0.06, 0.06, "Madera", bis=False)
        for k in range(min(7, 3 + n)): m.remo((-0.36 + 0.12 * k, -0.12, 0.0), (-0.36 + 0.12 * k, 0.0, 1.0))
    with m.en(-0.04, -0.2, Z0):
        for sx in (-1, 1): m.cil(sx * 0.5, 0, 0, 0.03, 1.1, "Madera", 6)
        m.barra((-0.6, 0, 1.08), (0.6, 0, 1.08), 0.045, "Madera"); m.prisma([(-0.46, 0.25), (0, 0.18), (0.46, 0.25), (0.5, 1.06), (-0.5, 1.06)], -0.03, -0.01, ("Tela", ROJO))
        m.sol(0, -0.035, 0.68, 0.15)
    for k in range(min(3, n)): m.barra((0.35, -1.35 + 0.13 * k, Z0 + 0.07), (1.5, -1.35 + 0.13 * k, Z0 + 0.07), 0.12, ("Tela", CREMA), seg=7)      # velas plegadas
    m.cuerda(-0.4, -1.35, Z0, 0.18); m.cuerda(0.0, -1.5, Z0, 0.15); pila_cajas(m, -1.55, -1.45, Z0, 1 + n)
    m.yunque(0.55, -0.85, Z0, 20)
    if n >= 2: escorpion(m, -0.75, -1.35, Z0, -15, 0.65, n >= 4); m.ancla(1.7, -1.35, Z0, 0.55, -10, -15)
    if n >= 3:
        m.caja(1.6, 1.45, Z0, 0.34, 0.34, h + 0.9, "Ladrillo", r=0.85); m.caja(1.6, 1.45, Z0 + h + 0.9, 0.34, 0.34, 0.07, "Sillar"); m.llama(1.6, 1.45, Z0 + h + 0.95, 0.1)
        m.estandarte(-1.72, -0.2, Z0, 1.4, emblema="tridente")
    if n >= 4: m.estandarte(1.74, -0.1, Z0, 1.4); m.estatua(0.0, -1.0, Z0, 0.5, "Bronce", 0.2, True); m.tridente(-0.9, 0.0, Z0 + h - 0.24, 0.26); m.tridente(0.82, 0.0, Z0 + h - 0.24, 0.26)


def constructorPuerto(m, n):
    """Cabaña del carpintero de ribera."""
    m.base(2, "Losas")
    zc = m.cuerpo(0.2, 0.32, Z0, 0.98, 0.72, 0.56, ("Estuco", ROSA), "Sillar", "Sillar", "Sillar")
    m.tejado2(-0.29, -0.04, 0.69, 0.68, zc, 0.32, muro=("Estuco", ROSA))
    m.puerta(0.42, -0.045, Z0, 0.2, 0.34, marco="Sillar", tinte=(0.2, 0.38, 0.52)); m.ventana(0.02, -0.045, Z0 + 0.24, 0.18, 0.18, "Sillar", postigos=(0.2, 0.38, 0.52)); m.ventana(-0.295, 0.32, Z0 + 0.24, 0.18, 0.18, "Sillar", rot=-90)
    with m.en(-0.35, -0.52, Z0 + 0.46, 70, rx=180): m.casco(0, 0, 0, 0.85, 0.36, 0.26, cuadernas=False, n=8, raya=(0.18, 0.36, 0.5))
    for a in (-0.6, -0.1): m.caja(a, -0.55, Z0, 0.06, 0.36, 0.18, "Madera", bis=False)
    m.tablas(0.5, -0.5, Z0, 4, 0.55, 0.3, 75); m.barril(0.78, -0.2, Z0, 0.09, 0.22); m.cuerda(0.1, -0.78, Z0, 0.1); buganvilla(m, -0.12, -0.1, Z0, 0.2, 0.5)
    m.ancla(-0.72, 0.4, Z0, 0.45, -60, -10)


def torrePuerto(m, n):
    """Torre del puerto: redonda, sobre roca negra, con su almenara."""
    e = ep(n, CREMA)
    m.base(3, "Losas")
    R, h = 0.68 + 0.02 * n, 1.65 + 0.2 * n
    for k in range(7):
        a = k * 0.9
        if abs(a - 4.71) < 0.5: continue
        m.roca(math.cos(a) * 0.86, math.sin(a) * 0.86, 0, 0.3, 0.26, 0.25 + 0.1 * (k % 3), NEGRA, 7, 3, irr=0.25)
    cu = ("Estuco", CREMA) if n < 2 else "Sillar" if n < 4 else "Marmol"
    m.torno(0, 0, [(R + 0.16, 0), (R + 0.1, 0.45), (R, 0.5), (R * 0.93, h)], ["Sillar", "Sillar", cu], 14, True)
    for k, f in enumerate((0.45, 0.75)): m.torno(0, 0, [(R * 0.98, h * f), (R * 1.05, h * f + 0.02), (R * 1.04, h * f + 0.1), (R * 0.95, h * f + 0.12)], ("Estuco", ROJIZO) if n < 5 else "Oro", 14, False, abajo=False)
    for a, f in ((-90, 0.58), (180, 0.58), (-90, 0.86), (180, 0.86), (-135, 0.68)):
        with m.en(math.cos(math.radians(a)) * R * 0.95, math.sin(math.radians(a)) * R * 0.95, 0, a + 90): m.ventana(0, -0.015, h * f, 0.1, 0.22, e["marco"], arco=True)
    with m.en(0, -R - 0.1, 0): m.puerta(0, -0.04, Z0, 0.28, 0.36, marco=e["marco"], arco=True, tinte=(0.2, 0.38, 0.52))
    m.torno(0, 0, [(R * 0.93, h - 0.22), (R + 0.2, h), (R + 0.2, h + 0.1)], e["cornisa"], 14, False)
    for k in range(14):
        with m.en(rot=360 * k / 14): m.caja(R + 0.06, 0, h - 0.18, 0.18, 0.08, 0.16, "Sillar" if n < 3 else "Marmol", bis=False)
    m.cil(0, 0, h + 0.1, R + 0.1, 0.012, "Losas", 14); m.almenas_r(0, 0, h + 0.1, R + 0.2, cu, 11, 0.17, 0.11, tapa="Oro" if n >= 5 else None)
    zt = h + 0.11
    if n < 4: m.brasero(0, 0.15, zt, 0.36, 0.17)
    else:      # linterna con cúpula azul
        for k in range(4):
            a = math.radians(45 + 90 * k); m.col(0.3 * math.cos(a), 0.22 + 0.3 * math.sin(a), zt, 0.62, 0.045, "Marmol", e["cap"])
        m.cil(0, 0.22, zt + 0.62, 0.42, 0.07, "Marmol", 10); m.esfera(0, 0.22, zt + 0.69, 0.36, ("Teja", AZUL), 10, 4, media=True, sz=0.9); m.esfera(0, 0.22, zt + 1.04, 0.07, "Oro", 7, 5); m.brasero(0, 0.22, zt, 0.26, 0.15)
    m.soldado(-0.38, -0.3, zt, 0.58, 30, capa=(0.14, 0.2, 0.34)); m.soldado(0.36, -0.32, zt, 0.58, -20, capa=(0.14, 0.2, 0.34)) if n >= 2 else None
    if n >= 3:
        for a in (-113, -158):
            with m.en(math.cos(math.radians(a)) * R, math.sin(math.radians(a)) * R, 0, a + 90): m.pendon(0, -0.02, h * 0.7, 0.22, 0.44, emblema="tridente")
    m.cuerda(1.05, -1.0, Z0, 0.14); m.barril(-1.05, -1.0, Z0); m.caja_madera(-1.1, -0.7, Z0, 0.22, 10) if n >= 2 else None
    if n >= 2: m.estandarte(1.15, 1.12, Z0, 1.3, emblema="tridente")
    if n >= 5: m.estatua(-1.1, 1.05, Z0, 0.45, "Oro", 0.18, True); m.ancla(1.05, -0.55, Z0, 0.45, 20, -15)


def ballista(m, x, y, z, rot=0.0, esc=1.0, oro=False):
    """Balista pesada de marina, sobre plataforma giratoria; dispara a −Y."""
    with m.en(x, y, z, rot, esc):
        m.cil(0, 0, 0, 0.52, 0.1, "Madera", 14); m.cil(0, 0, 0.1, 0.42, 0.05, "Bronce", 14)
        for sx in (-1, 1): m.barra((sx * 0.28, 0.25, 0.12), (sx * 0.1, 0, 0.62), 0.11, "Madera"); m.barra((sx * 0.28, -0.25, 0.12), (sx * 0.1, 0, 0.62), 0.11, "Madera")
        m.caja(0, 0.12, 0.58, 0.24, 1.6, 0.14, "Madera"); m.caja(0, 0.1, 0.72, 0.07, 1.55, 0.03, "Oro" if oro else "Metal", bis=False)
        for zz in (0.44, 0.96): m.caja(0, -0.52, zz, 1.0, 0.16, 0.09, "Madera")
        for sx in (-1, 1):
            m.caja(sx * 0.45, -0.52, 0.5, 0.09, 0.13, 0.48, "Madera"); m.caja(sx * 0.2, -0.52, 0.5, 0.07, 0.13, 0.48, "Madera")
            m.cil(sx * 0.33, -0.52, 0.5, 0.085, 0.5, ("Paja", CUERDA), 8)
            for zz in (0.4, 1.03): m.cil(sx * 0.33, -0.52, zz, 0.11, 0.07, "Oro" if oro else "Bronce", 9)
            m.barra((sx * 0.33, -0.52, 0.76), (sx * 1.0, -0.22, 0.76), 0.1, "Madera", 0.06); m.barra((sx * 1.0, -0.22, 0.76), (0, 0.5, 0.78), 0.02, ("Liso", CREMA))
        m.barra((0, 0.5, 0.78), (0, -1.0, 0.78), 0.05, "Madera", seg=6); m.barra((0, -1.0, 0.78), (0, -1.24, 0.78), 0.12, "Metal", 0.0)
        with m.en(0, 0.78, 0.62, 0, ry=90): m.cil(0, 0, -0.28, 0.06, 0.56, "Madera", 7)
        for sx in (-1, 1):
            for k in range(4): a = k * 1.57; m.barra((sx * 0.28, 0.78, 0.62), (sx * 0.28, 0.78 + 0.18 * math.cos(a), 0.62 + 0.18 * math.sin(a)), 0.035, "Madera")


def balista(m, n):
    """Batería de balistas del puerto."""
    e = ep(n + 1, CREMA)
    m.base(3, "Losas")
    zp = 0.3 + 0.06 * n
    for k in range(8):
        a = k * 0.785 + 0.3; m.roca(math.cos(a) * 1.08, math.sin(a) * 1.08, 0, 0.26, 0.22, 0.14 + 0.06 * (k % 3), NEGRA, 7, 3, irr=0.25)
    mt = "Sillar" if n < 4 else "Marmol"
    m.torno(0, 0, [(1.16, 0), (1.06, zp)], mt, 10, False, giro=math.pi / 10); m.torno(0, 0, [(1.06, zp - 0.04), (1.12, zp - 0.02), (1.12, zp + 0.03), (1.0, zp + 0.03)], "Marmol" if n >= 2 else "Sillar", 10, False, giro=math.pi / 10, abajo=False)
    m.cil(0, 0, zp, 1.0, 0.012, "Losas", 10)
    for k in range(10):
        if n >= 2:
            with m.en(rot=36 * k): m.caja(1.0, 0, zp + 0.03, 0.14, 0.36, 0.16 + 0.02 * n, mt, techo="Oro" if n >= 4 else None)
        elif k % 2 == 0: m.saco(0.95 * math.cos(0.63 * k), 0.95 * math.sin(0.63 * k), zp, 0.12, (0.7, 0.6, 0.42))
    m.escalera(0, -1.08, 0.02, 0.5, 0.26, zp, "Sillar" if n < 3 else "Marmol", 3)
    ballista(m, 0, 0.05, zp, 0, 0.92 + 0.04 * n, n >= 3)
    for k in range(4 + n): m.barra((0.7 + 0.07 * (k % 4), 0.15, zp + 0.04 + 0.07 * (k // 4)), (0.62 + 0.07 * (k % 4), 0.78, zp + 0.04 + 0.07 * (k // 4)), 0.05, "Madera", seg=6)
    m.soldado(-0.72, 0.1, zp, 0.55, 30, "lanza", capa=(0.14, 0.2, 0.34))
    if n >= 2: m.estandarte(-0.6, 0.72, zp, 1.15, emblema="tridente")
    if n >= 3: m.brasero(0.55, 0.72, zp, 0.36, 0.13); m.soldado(0.66, -0.32, zp, 0.55, -20, "lanza", capa=(0.14, 0.2, 0.34))
    if n >= 4: m.estandarte(1.2, -1.15, Z0, 1.2); m.estatua(-1.15, -1.1, Z0, 0.4, "Bronce", 0.18)
    m.cuerda(-1.1, 1.05, Z0, 0.12)


def faro(m, n):
    """El faro de Nerea: blanco con bandas rojas, sobre roca negra, con su cúpula de bronce."""
    m.base(4, "Losas", None)
    agua(m, -1.86, -1.86, 1.86, 1.86, 0.08, 0.6)
    m.roca(0, 0.05, 0, 1.5, 1.45, 0.62, NEGRA, 14, 4, irr=0.12, plano=True)
    for k in range(9):
        a = k * 0.72; m.roca(math.cos(a) * 1.5, math.sin(a) * 1.5, 0, 0.3, 0.26, 0.28 + 0.14 * (k % 3), NEGRA, 7, 3, irr=0.28)
    zb = 0.6
    m.torno(0, 0.1, [(1.0, zb - 0.25), (1.0, zb + 0.16)], "Sillar" if n < 3 else "Marmol", 8, False, giro=math.pi / 8); m.torno(0, 0.1, [(1.06, zb + 0.14), (1.06, zb + 0.2)], "Marmol", 8, False, giro=math.pi / 8)
    m.cil(0, 0.1, zb + 0.2, 0.96, 0.012, "Losas", 8)
    z0, H = zb + 0.2, 1.9 + 0.5 * n
    R0, R1 = 0.72, 0.5
    bandas = 5
    for k in range(bandas):
        za, zb2 = z0 + H * k / bandas, z0 + H * (k + 1) / bandas
        ra, rb = R0 + (R1 - R0) * k / bandas, R0 + (R1 - R0) * (k + 1) / bandas
        m.torno(0, 0.1, [(ra, za), (rb, zb2)], ("Estuco", (0.72, 0.16, 0.13)) if k % 2 else ("Estuco", (0.97, 0.95, 0.90)), 16, True, abajo=False)
        m.torno(0, 0.1, [(rb, zb2 - 0.03), (rb + 0.05, zb2), (rb + 0.05, zb2 + 0.05), (rb - 0.02, zb2 + 0.07)], "Marmol" if n < 3 else "Oro", 16, False, abajo=False)
        for a in (-90, 180) if k % 2 == 0 else (-135,):
            rm = (ra + rb) / 2
            with m.en(math.cos(math.radians(a)) * rm, 0.1 + math.sin(math.radians(a)) * rm, 0, a + 90): m.ventana(0, -0.02, za + H / bandas * 0.35, 0.13, 0.22, "Marmol", arco=True, luz=True) if k else None
    with m.en(0, 0.1 - R0): m.puerta(0, -0.02, z0, 0.28, 0.42, marco="Marmol", arco=True, tinte=(0.2, 0.38, 0.52))
    zt = z0 + H
    m.torno(0, 0.1, [(R1, zt), (R1 + 0.24, zt + 0.14), (R1 + 0.24, zt + 0.22), (R1 + 0.16, zt + 0.22)], "Marmol", 16, False)
    m.cil(0, 0.1, zt + 0.2, R1 + 0.16, 0.02, "Losas", 16)
    for k in range(12):
        a = math.radians(30 * k); m.cil((R1 + 0.2) * math.cos(a), 0.1 + (R1 + 0.2) * math.sin(a), zt + 0.22, 0.022, 0.2, "Bronce", 5)
    m.torno(0, 0.1, [(R1 + 0.18, zt + 0.4), (R1 + 0.22, zt + 0.4), (R1 + 0.22, zt + 0.43), (R1 + 0.18, zt + 0.43), (R1 + 0.18, zt + 0.4)], "Bronce", 16, False, abajo=False)
    for k in range(8):
        a = math.radians(45 * k + 22); m.col(0.38 * math.cos(a), 0.1 + 0.38 * math.sin(a), zt + 0.22, 0.62, 0.045, "Marmol", "Oro" if n >= 2 else "Marmol")
    m.cil(0, 0.1, zt + 0.22, 0.2, 0.16, "Bronce", 10); m.llama(0, 0.1, zt + 0.36, 0.2)
    m.cil(0, 0.1, zt + 0.84, 0.5, 0.08, "Marmol", 14)
    m.esfera(0, 0.1, zt + 0.92, 0.44, ("Bronce", (0.36, 0.52, 0.42)) if n < 3 else "Oro", 14, 5, media=True, sz=0.95); m.esfera(0, 0.1, zt + 1.36, 0.08, "Oro", 8, 5)
    m.tridente(0, 0.1, zt + 1.38, 0.42)
    # casa del farero, escalera en la roca y embarcadero
    zh = m.cuerpo(0.98, 0.95, 0.5, 0.75, 0.6, 0.52, ("Estuco", OCRE), "Sillar", "Sillar" if n < 2 else "Marmol"); m.tejado2(0.605, 0.65, 1.355, 1.25, zh, 0.26, muro=("Estuco", OCRE)); m.puerta(0.98, 0.645, 0.5, 0.18, 0.3, marco="Sillar", tinte=(0.2, 0.38, 0.52)); m.caja(0.98, 0.95, 0.1, 0.85, 0.7, 0.42, NEGRA, bis=False)
    m.escalera(0, -0.86, 0.08, 0.5, 0.75, zb + 0.16, "Sillar", 6)
    m.caja(0, -1.62, 0, 0.6, 0.42, 0.17, "Sillar"); m.bolardo(-0.22, -1.74, 0.17, 0.14); m.bolardo(0.22, -1.74, 0.17, 0.14)
    m.casco(0.8, -1.6, 0.06, 0.85, 0.36, 0.2, rot=90, cuadernas=False, n=8, raya=(0.18, 0.36, 0.5))
    if n >= 2: m.estandarte(-0.75, -0.35, zb + 0.18, 1.2, emblema="tridente"); m.brasero(0.62, -0.5, zb + 0.2, 0.3, 0.11)
    if n >= 3:
        for a in (-150, -30): m.estatua(0.82 * math.cos(math.radians(a)), 0.1 + 0.82 * math.sin(math.radians(a)), zb + 0.2, 0.55, "Oro", 0.14, True)
        m.brasero(-0.62, -0.55, zb + 0.2, 0.3, 0.11)


PUERTO = {
    "capitania": (6, 5, capitania), "lonja": (3, 5, lonja), "pesqueria": (3, 5, pesqueria), "maderero": (3, 5, maderero),
    "canteraCostera": (3, 4, canteraCostera), "almacenPuerto": (3, 5, almacenPuerto), "astillero": (5, 5, astillero),
    "darsena": (4, 5, darsena), "tallerNaval": (4, 4, tallerNaval), "constructorPuerto": (2, 1, constructorPuerto),
    "torrePuerto": (3, 5, torrePuerto), "balista": (3, 4, balista), "faro": (4, 3, faro), "muroPuerto": (1, 5, (muro_poste, muro_tramo)),
}
