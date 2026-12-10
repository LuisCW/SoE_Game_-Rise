# -*- coding: utf-8 -*-
"""Los edificios de la ciudad de Varenna (los llama blender_edificios_imperio.py). Cada función dibuja un nivel."""
import math
from blender_imperial import *

Z0 = 0.06
TRIGO = (1.0, 0.82, 0.40)


def est(n, tinte=None):
    """El aspecto según el nivel: del estuco y el ladrillo al mármol y el oro."""
    e = dict(muro="Estuco", zocalo="Ladrillo", cornisa="Madera", marco="Madera", pil=None, cap="Marmol", col="Sillar", franja=None)
    if n >= 2: e.update(zocalo="Sillar", cornisa="Sillar", marco="Sillar")
    if n >= 3: e.update(muro="Sillar", zocalo="Sillar", cornisa="Marmol", marco="Marmol", col="Marmol")
    if n >= 4: e.update(pil="Marmol")
    if n >= 5: e.update(muro="Marmol", zocalo="Sillar")
    if n >= 6: e.update(cap="Oro")
    if n >= 7: e.update(franja=("Liso", NEGRO))
    if tinte and n < 3: e["muro"] = ("Estuco", tinte)
    return e


def linterna(m, x, y, z, w, d, e, h=0.34, luz=True):
    """Cuerpo alto con ventanas que asoma sobre la cumbrera (lucernario)."""
    zt = m.cuerpo(x, y, z, w, d, h, e["muro"], None, e["cornisa"], e["pil"])
    for s in (-1, 1):
        for k in range(max(1, round(w / 0.28))):
            c = max(1, round(w / 0.28)); xx = x - w / 2 + w * (k + 0.5) / c
            m.ventana(xx, y + s * (d / 2 + 0.003), z + h * 0.45, 0.1, 0.12, e["marco"], rot=0 if s < 0 else 180, luz=luz)
        m.ventana(x + s * (w / 2 + 0.003), y, z + h * 0.45, 0.1, 0.12, e["marco"], rot=s * 90, luz=luz)
    m.tejado4(x - w / 2, y - d / 2, x + w / 2, y + d / 2, zt, 0.18, alero=0.07)


def mina(m, n):
    """Ceca imperial: la boca de la mina de oro y el taller donde se acuñan los denarios."""
    e = est(n)
    m.base(3, "Tierra")
    # el cerro, con las vetas a la vista
    m.roca(0.55, 0.62, 0, 0.85, 0.72, 1.15 + 0.06 * n, irr=0.22)
    for k in range(3 + 2 * n):      # vetas clavadas en la ladera, más y mayores con el nivel
        a = math.radians(-115 - (k * 47) % 130); zz = 0.7 + 0.22 * (k % 6)
        q = m.en_superficie((0.55 + 3 * math.cos(a), 0.62 + 3 * math.sin(a), zz + 0.6), (0.55, 0.62, zz))
        if q is not None: m.veta(q.x, q.y, q.z, 0.065 + 0.011 * n)
    m.roca(1.05, 0.15, 0, 0.36, 0.5, 0.75, irr=0.25); m.roca(-0.15, 0.95, 0, 0.5, 0.38, 0.7, irr=0.25); m.roca(1.0, 0.95, 0, 0.4, 0.36, 0.9, irr=0.25)
    # boca de la galería
    mt = "Madera" if n < 3 else e["marco"]
    m.caja(0.42, -0.06, 0, 0.5, 0.4, 0.72, ("Liso", HUECO), bis=False)
    for s in (-1, 1): m.caja(0.42 + s * 0.3, -0.28, 0, 0.12, 0.14, 0.78, mt)
    m.caja(0.42, -0.28, 0.78, 0.82, 0.17, 0.12, mt)
    if n >= 3: m.prisma([(0.02, 0.9), (0.82, 0.9), (0.42, 1.16)], -0.36, -0.2, mt)
    else: m.caja(0.42, -0.28, 0.9, 0.5, 0.12, 0.08, mt)
    if n >= 5: m.sol(0.42, -0.365, 0.99, 0.07)
    for s in (-1, 1): m.antorcha(0.42 + s * 0.3, -0.35, 0.5) if n >= 2 else None
    # vía y vagoneta
    for s in (-1, 1): m.caja(0.42 + s * 0.11, -0.8, Z0, 0.035, 1.1, 0.035, "Metal", bis=False)
    for k in range(6): m.caja(0.42, -0.33 - 0.19 * k, Z0, 0.36, 0.07, 0.02, "Madera", bis=False)
    with m.en(0.42, -0.85, Z0 + 0.04):
        m.caja(0, 0, 0.1, 0.3, 0.42, 0.2, "Madera" if n < 4 else "Metal", r=1.15)
        for sx in (-1, 1):
            for sy in (-1, 1): m.rueda(sx * 0.14, sy * 0.13, 0.08, 0.075, 0.035, radios=0, mat="Metal")
        m.esfera(0, 0, 0.27, 0.17, "Oro", 8, 4, sz=0.7, media=True)
        for k in range(4): m.veta(0.09 * math.cos(k * 1.6), 0.12 * math.sin(k * 1.6), 0.36, 0.06)
    # el taller de acuñar
    h = 0.56 + 0.065 * n
    zc = m.cuerpo(-0.78, 0.5, Z0, 0.95, 0.95, h, e["muro"], e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    m.tejado2(-1.255, 0.025, -0.305, 0.975, zc, 0.36, eje="y", muro=e["muro"])
    m.puerta(-0.78, 0.02, Z0, 0.24, 0.36, marco=e["marco"], arco=n >= 4)
    m.ventana(-1.26, 0.5, Z0 + 0.28, 0.2, 0.2, marco=e["marco"], rot=-90, reja=True)
    if n >= 2:   # horno con chimenea
        m.caja(-0.42, 0.85, Z0, 0.26, 0.26, h + 0.75, "Ladrillo"); m.caja(-0.42, 0.85, Z0 + h + 0.75, 0.32, 0.32, 0.06, "Sillar"); m.llama(-0.42, 0.85, Z0 + h + 0.78, 0.07)
    # cuños, yunque y montones de denarios
    m.yunque(-0.95, -0.42, Z0, 20)
    m.monedas(-0.45, -0.85, Z0, 0.16 + 0.03 * n, 0.1 + 0.035 * n, 4 + 2 * n)
    if n >= 3: m.cofre(-1.0, -0.95, Z0, 0.36, 15)
    if n >= 5: m.monedas(-1.05, -0.62, Z0, 0.16, 0.14, 6)
    if n >= 4: m.estandarte(1.2, -1.15, Z0, 1.2)
    if n >= 6: m.estandarte(-1.2, -0.2, Z0, 1.3); m.estatua(0.95, -0.55, Z0, 0.4, "Oro", 0.15)
    if n >= 7:
        m.caja(-0.78, 0.0, Z0 + h * 0.86, 0.5, 0.06, 0.14, "Oro", bis=False); m.sol(-0.78, -0.02, zc + 0.16, 0.08)


def granja(m, n):
    """Villa agrícola: el trigo de Seravia, la casa, el pozo y los olivos."""
    e = est(n, CREMA)
    m.base(3, "Tierra", "Sillar" if n >= 3 else None)
    m.suelo(-1.25, -1.25, 1.25, 1.25, Z0 + 0.005, "Hierba", 0.5)
    # bancales de trigo
    filas = 5
    for k in range(filas):
        y = -1.02 + 0.33 * k
        x0, x1 = -1.18, (0.62 if k < 3 else 0.05)
        m.caja((x0 + x1) / 2, y, 0, x1 - x0, 0.29, 0.1, "Tierra", bis=False)
        h = 0.14 + 0.022 * n
        num = round((x1 - x0) / 0.115)
        for i in range(num):
            xx = x0 + (i + 0.5) * (x1 - x0) / num
            for s in (-1, 0, 1):
                jj = m.u(-0.03, 0.03); hh = h * m.u(0.82, 1.18)
                m.torno(xx + jj, y + s * 0.085 + m.u(-0.015, 0.015), [(0.022, 0.1), (0.05, 0.1 + hh * 0.75), (0.0, 0.1 + hh * 1.25)], ("Paja", (TRIGO[0] * m.u(.92, 1.04), TRIGO[1] * m.u(.9, 1.04), TRIGO[2])), 4, False, abajo=False, giro=m.u(0, 1))
    # la casa
    h = 0.58 + 0.06 * n
    zc = m.cuerpo(0.72, 0.72, Z0, 1.0, 0.85, h, e["muro"], e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    m.tejado2(0.22, 0.295, 1.22, 1.145, zc, 0.36, muro=e["muro"])
    m.puerta(0.72, 0.29, Z0, 0.22, 0.36, marco=e["marco"], arco=n >= 4)
    for s in (-1, 1): m.ventana(0.72 + s * 0.32, 0.29, Z0 + 0.32, 0.14, 0.18, marco=e["marco"], postigos=(0.30, 0.42, 0.30))
    m.ventana(0.215, 0.72, Z0 + 0.32, 0.18, 0.18, marco=e["marco"], rot=-90)
    if n >= 3:   # porche
        for s in (-1, 0, 1): m.col(0.72 + s * 0.45, 0.0, Z0, 0.5, 0.045, e["col"], e["cap"])
        m.tejado1(0.22, -0.02, 1.22, 0.29, Z0 + 0.5, Z0 + 0.66)
    else: m.toldo(0.72, 0.28, Z0 + 0.58, 0.6, 0.3, n=5, alto=0.58)
    if n >= 5:   # ala nueva
        zb = m.cuerpo(-0.3, 0.92, Z0, 0.85, 0.5, 0.5, e["muro"], e["zocalo"], e["cornisa"])
        m.tejado2(-0.725, 0.67, 0.125, 1.17, zb, 0.22, muro=e["muro"])
        for k in (-1, 1): m.ventana(-0.3 + k * 0.2, 0.665, Z0 + 0.22, 0.13, 0.15, marco=e["marco"], arco=True)
    # pajar, pozo, carro
    if n < 5: m.torno(-0.35, 0.95, [(0.26, Z0), (0.32, Z0 + 0.22), (0.2, Z0 + 0.5), (0, Z0 + 0.66)], "Paja", 9, True)
    else: m.torno(-0.98, 0.95, [(0.2, Z0), (0.25, Z0 + 0.18), (0.16, Z0 + 0.4), (0, Z0 + 0.52)], "Paja", 9, True)
    if n >= 2:
        m.torno(1.0, -0.3, [(0.17, Z0), (0.17, Z0 + 0.2), (0.12, Z0 + 0.2), (0.12, Z0 + 0.1)], "Sillar", 10, False)
        m.cil(1.0, -0.3, Z0, 0.12, 0.14, "Agua", 10)
        for s in (-1, 1): m.caja(1.0 + s * 0.16, -0.3, Z0, 0.04, 0.04, 0.52, "Madera", bis=False)
        m.tejado2(0.82, -0.42, 1.18, -0.18, Z0 + 0.5, 0.12, alero=0.03, hileras=False)
    m.carro(0.95, -0.72, Z0, 0, "paja" if n < 4 else "sacos")
    if n >= 4: m.arbol(-0.95 if n < 5 else -0.9, 0.6, Z0, 0.7, 0.24)
    if n >= 3:
        for k in range(3): m.saco(0.38 + 0.14 * k, -0.12, Z0, 0.09)
    if n >= 6: m.estatua(0.78, -0.55, Z0, 0.4, "Oro", 0.16)      # la diosa de la mies
    if n >= 7:
        m.estandarte(1.22, 0.12, Z0, 1.15); m.arbol(-1.1, 0.62, Z0, 0.55, 0.18, (0.55, 0.45, 0.15))
        m.sol(0.21, 0.72, zc + 0.13, 0.07, rot=-90)


def aserradero(m, n):
    """Serrería de la legión."""
    e = est(n)
    m.base(3, "Tierra", "Sillar" if n >= 3 else None)
    col = "Madera" if n < 4 else e["col"]
    # cobertizo
    h = 0.8 + 0.06 * n
    for x in (-0.55, 0.3, 1.15):
        for y in (-0.05, 1.1):
            if n < 4: m.caja(x, y, Z0, 0.11, 0.11, h, "Madera")
            else: m.col(x, y, Z0, h, 0.065, col, e["cap"])
    for y in (-0.05, 1.1): m.caja(0.3, y, Z0 + h, 1.9, 0.11, 0.09, "Madera")
    m.tejado2(-0.65, -0.1, 1.25, 1.15, Z0 + h + 0.09, 0.42, muro="Madera" if n < 3 else e["muro"])
    if n >= 3: m.caja(0.3, 1.1, Z0, 1.75, 0.08, h, e["muro"], bis=False)
    # banco y sierra
    m.caja(0.3, 0.4, Z0 + 0.3, 1.35, 0.34, 0.07, "Madera")
    for x in (-0.25, 0.85): m.caja(x, 0.4, Z0, 0.1, 0.3, 0.3, "Madera", bis=False)
    m.tronco((-0.4, 0.4, Z0 + 0.46), (0.62, 0.4, Z0 + 0.46), 0.1)
    with m.en(0.3, 0.4, Z0 + 0.52, 0, rx=90): m.cil(0, 0, -0.012, 0.22, 0.024, "Metal", 16, suave=False)
    for y in (0.2, 0.6): m.caja(0.3, y, Z0 + 0.3, 0.05, 0.05, 0.5, "Madera", bis=False)
    m.caja(0.3, 0.4, Z0 + 0.78, 0.06, 0.5, 0.06, "Madera", bis=False)
    # troncos y tablas
    m.troncos(-0.85, -0.78, Z0, min(10, 3 + n), 0.95, 0.085, 0, 4)
    m.tablas(0.25, -0.85, Z0, 2 + n, 0.75, 0.42, 90)
    if n >= 2: m.tablas(0.98, -0.75, Z0, 1 + n, 0.85, 0.36, 0)
    if n >= 3:   # la rueda de agua que mueve la sierra
        m.suelo(-1.28, 0.15, -0.78, 1.25, Z0 + 0.03, "Agua", 0.4)
        m.caja(-0.76, 0.7, 0, 0.06, 1.1, 0.16, "Sillar", bis=False); m.caja(-1.3, 0.7, 0, 0.06, 1.1, 0.16, "Sillar", bis=False)
        m.rueda(-1.02, 0.7, 0.5, 0.46, 0.22, radios=8)
        for k in range(10):
            a = 2 * math.pi * k / 10
            with m.en(-1.02, 0.7 + 0.46 * math.cos(a), 0.5 + 0.46 * math.sin(a), 0, rx=math.degrees(a)): m.caja(0, 0, 0, 0.24, 0.12, 0.02, "Madera", bis=False)
        m.barra((-1.02, 0.7, 0.5), (-0.3, 0.7, 0.5), 0.07, "Madera")
    else:
        m.troncos(-0.95, 0.62, Z0, 3 * n, 0.8, 0.085, 90, 3)
        if n == 2:
            for x in (-1.25, -0.72):
                for y in (0.15, 1.1): m.caja(x, y, Z0, 0.07, 0.07, 0.6 if y < 1 else 0.78, "Madera", bis=False)
            m.tejado1(-1.28, 0.15, -0.7, 1.15, Z0 + 0.6, Z0 + 0.8)
    if n >= 4: m.grua(-0.35, -0.2, Z0, 1.15, 0.3, 25, "troncos", False)
    if n >= 5: linterna(m, 0.3, 0.525, Z0 + h + 0.36, 0.7, 0.36, e)
    # tajo con hacha
    m.cil(-0.25, -0.75, Z0, 0.1, 0.16, ("Madera", (0.42, 0.28, 0.17)), 8); m.barra((-0.25, -0.75, 0.26), (-0.12, -0.9, 0.46), 0.03, "Madera")
    if n >= 5: m.estandarte(1.22, -1.22, Z0, 1.25)
    if n >= 6: m.pendon(0.3, -0.12, Z0 + h + 0.07, 0.24, 0.3)
    if n >= 7: m.sol(1.255, 0.52, Z0 + h + 0.24, 0.09, rot=90); m.sol(-0.665, 0.52, Z0 + h + 0.24, 0.09, rot=-90); m.estatua(-0.35, -1.15, Z0, 0.35, "Oro", 0.12)


def cantera(m, n):
    """Cantera de mármol de Varenna: el frente de la montaña cortado en bancos."""
    m.base(3, "Tierra", None)
    roca = ("Roca", (0.70, 0.68, 0.64))
    m.roca(0.75, 0.95, 0, 0.68, 0.5, 1.45 + 0.05 * n, roca, irr=0.2); m.roca(-0.55, 1.05, 0, 0.6, 0.35, 0.95, roca, irr=0.22); m.roca(1.15, 0.2, 0, 0.3, 0.55, 0.8, roca, irr=0.22)
    # bancos de mármol
    m.caja(0.25, 0.55, 0, 1.7, 0.9, 0.42, "Marmol"); m.caja(0.5, 0.72, 0.42, 1.2, 0.62, 0.36 + 0.02 * n, "Marmol"); m.caja(0.72, 0.85, 0.78 + 0.02 * n, 0.72, 0.4, 0.28, "Marmol")
    m.caja(-0.32, 0.22, 0, 0.5, 0.42, 0.24, "Marmol"); m.caja(0.62, 0.02, 0, 0.72, 0.3, 0.2, "Marmol")
    for k in range(6): m.caja(-0.45 + 0.28 * k, 0.095, 0.3, 0.04, 0.02, 0.1, "Madera", bis=False)      # cuñas
    # bloques cortados
    pos = [(-0.15, -0.5, 8), (0.35, -0.62, -12), (-0.1, -0.95, 20), (0.5, -1.05, 5), (0.85, -0.72, 30), (0.95, -1.12, -8), (-0.55, -1.1, 14), (0.15, -0.28, -5), (0.62, -0.35, 10)]
    for k in range(min(len(pos), 2 + n)):
        x, y, r = pos[k]; m.bloque(x, y, Z0, 0.38, 0.3, 0.24, r)
        if n >= 4 and k < n - 2: m.bloque(x + 0.02, y, Z0 + 0.24, 0.32, 0.26, 0.2, r + 12)
    m.grua(-0.85, -0.15, Z0, 1.2 + 0.05 * n, 0.5, 40, "marmol", n >= 2)
    m.carro(-0.85, -1.05, Z0, 78, "marmol")
    if n >= 2:
        m.tejado1(-1.25, 0.55, -0.55, 1.1, Z0 + 0.5, Z0 + 0.72)
        for x in (-1.2, -0.6): m.caja(x, 0.58, Z0, 0.07, 0.07, 0.5, "Madera", bis=False)
        m.caja_madera(-0.9, 0.8, Z0, 0.24)
    if n >= 3:      # andamio contra el frente
        m.escalera(0.95, 0.4, 0.06, 0.28, 0.5, 0.42, "Marmol", 4)
        for x in (0.02, 0.5, 0.98):
            for y in (0.12, 0.34): m.caja(x, y, Z0 + 0.2, 0.05, 0.05, 1.05, "Madera", bis=False)
        for zz in (0.62, 1.02): m.caja(0.5, 0.23, zz, 1.08, 0.3, 0.035, ("Madera", (0.66, 0.48, 0.3)), bis=False)
        m.barra((0.02, 0.11, 0.62), (0.5, 0.11, 1.02), 0.04, "Madera"); m.soldado(0.75, 0.23, 1.055, 0.42, 10, "lanza") if n >= 5 else None
    if n >= 4:      # otra tanda de bloques escuadrados
        for k in range(2 * (n - 3)): m.bloque(-0.2 + 0.36 * (k % 2), -0.42 + 0.01 * k, Z0 + 0.22 * (k // 2) + 0.24, 0.32, 0.26, 0.21, 3 * k)
    if n >= 4: m.estandarte(1.2, -1.2, Z0, 1.2); m.torno(0.18, 0.42, [(0.14, 0.42), (0.13, 1.05), (0.12, 1.12)], "Marmol", 10, True)
    if n >= 5: m.estatua(-0.35, 0.62, 0.42, 0.55, "Marmol", 0); m.grua(0.98, 0.15, 0.2, 1.0, 0.4, -20, "marmol", False)
    if n >= 6: m.sol(0.72, 0.64, 0.95, 0.11); m.caja(0.5, 0.405, 0.62, 1.22, 0.02, 0.06, "Oro", bis=False); m.estatua(0.72, 0.78, 1.06 + 0.12, 0.75, "Oro", 0.1, True)


def almacenOro(m, n):
    """Tesoro del Foro: un templete redondo con el oro a la vista entre las columnas."""
    e = est(n)
    m.base(3, "Losas")
    R = 0.92 + 0.02 * n
    zp = Z0 + 0.14 + 0.02 * n
    m.torno(0, 0.12, [(R + 0.22, 0), (R + 0.22, zp - 0.07), (R + 0.12, zp - 0.07), (R + 0.12, zp)], e["zocalo"] if n < 5 else "Marmol", 18, False)
    m.cil(0, 0.12, zp, R + 0.06, 0.01, "Losas", 18)
    m.escalera(0, 0.12 - R - 0.1, 0, 0.6, 0.22, zp, "Marmol" if n >= 3 else "Sillar", 3)
    h = 0.8 + 0.055 * n
    # cella abierta por delante, con el tesoro dentro
    m.torno(0, 0.12, [(R - 0.3, zp), (R - 0.3, zp + h), (R - 0.4, zp + h), (R - 0.4, zp)], e["muro"], 14, True, arco=(-40, 220))
    m.monedas(0, 0.02, zp, 0.42, 0.22 + 0.06 * n, 10 + n)
    nc = 8 if n < 4 else 10 if n < 6 else 12
    for k in range(nc):
        a = 2 * math.pi * (k + 0.5) / nc - math.pi / 2
        m.col((R - 0.08) * math.cos(a), 0.12 + (R - 0.08) * math.sin(a), zp, h, 0.06, e["col"] if n > 1 else "Estuco", e["cap"])
    zt = zp + h
    m.torno(0, 0.12, [(R - 0.2, zt), (R + 0.02, zt), (R + 0.02, zt + 0.12), (R + 0.1, zt + 0.12), (R + 0.1, zt + 0.17), (R - 0.02, zt + 0.17)], e["cornisa"] if n >= 2 else "Madera", 20, False)
    if n >= 7: m.torno(0, 0.12, [(R + 0.025, zt + 0.03), (R + 0.03, zt + 0.1)], ("Liso", NEGRO), 20, False, abajo=False)
    if n < 3: m.tejado_torre(0, 0.12, zt + 0.15, R + 0.12, 0.5, seg=12)
    else:
        cup = "Bronce" if n < 5 else "Oro"
        m.torno(0, 0.12, [(R + 0.02, zt + 0.15), (R * 0.72, zt + 0.26), (R * 0.72, zt + 0.2)], "Teja", 20, False, abajo=False)
        m.cupula(0, 0.12, zt + 0.16, R * 0.66, cup, 0.3, e["muro"], 16, nervios=12 if n >= 6 else 0, linterna="Marmol" if n < 6 else "Oro", ventanas=0)
    # cofres y monedas alrededor
    m.cofre(-0.95, -0.98, Z0, 0.36, 20); m.monedas(0.85, -0.95, Z0, 0.14 + 0.025 * n, 0.1 + 0.03 * n, 4 + n)
    if n >= 2: m.cofre(1.08, -0.6, Z0, 0.32, -40)
    if n >= 4: m.cofre(-1.12, -0.6, Z0, 0.32, 55, False); m.soldado(-0.55, -1.15, Z0, 0.5, 0, "lanza")
    if n >= 5: m.soldado(0.5, -1.15, Z0, 0.5, 0, "lanza")
    if n >= 3: m.estandarte(1.2, 1.18, Z0, 1.3); m.estandarte(-1.2, 1.18, Z0, 1.3)
    if n >= 6: m.brasero(-1.2, -1.2, Z0); m.brasero(1.2, -1.2, Z0)


def almacenGrano(m, n):
    """Horreum: el granero de piedra con contrafuertes y el suelo levantado."""
    e = est(n, OCRE)
    m.base(3, "Losas" if n >= 3 else "Tierra")
    naves = 1 if n < 3 else 2
    W = 1.5 if naves == 1 else 1.12
    h = 0.74 + 0.07 * n
    for i in range(naves):
        x = 0.28 if naves == 1 else -0.62 + 1.24 * i
        y0, y1 = -0.35, 1.2
        for px in (-W / 2 + 0.12, 0, W / 2 - 0.12):
            for py in (y0 + 0.1, (y0 + y1) / 2, y1 - 0.1): m.caja(x + px, py, Z0, 0.16, 0.16, 0.14, "Sillar", bis=False)
        zb = Z0 + 0.14
        zc = m.cuerpo(x, (y0 + y1) / 2, zb, W, y1 - y0, h, e["muro"], e["zocalo"], e["cornisa"], None, e["franja"])
        for k in range(4):
            yy = y0 + 0.12 + (y1 - y0 - 0.24) * k / 3
            for s in (-1, 1): m.caja(x + s * (W / 2 + 0.06), yy, 0, 0.14, 0.16, zb + h * 0.8, e["zocalo"] if n < 5 else "Marmol", r=0.8)
            if k < 3:
                for s in (-1, 1): m.caja(x + s * W / 2, yy + 0.22, zb + h * 0.45, 0.03, 0.07, 0.26, ("Liso", HUECO), bis=False)
        m.tejado2(x - W / 2, y0, x + W / 2, y1, zc, 0.36 if naves == 1 else 0.32, eje="y", muro=e["muro"])
        m.puerta(x, y0 - 0.005, zb, 0.36, 0.42, marco=e["marco"], arco=n >= 3)
        m.ventana(x, y0 - 0.005, zc + 0.02, 0.12, 0.12, marco=e["marco"])
        m.escalera(x, y0 - 0.02, Z0, 0.5, 0.26, zb, "Sillar", 2)
        # grano que rebosa
        if n >= 2: m.torno(x + 0.28, y0 - 0.06, [(0.2, Z0), (0.12, Z0 + 0.12), (0, Z0 + 0.22)], "Paja", 8, True)
    if naves == 1:
        m.torno(-0.92, 0.55, [(0.34, Z0), (0.36, Z0 + 0.5), (0.34, Z0 + 0.78)], e["muro"], 12, True); m.tejado_torre(-0.92, 0.55, Z0 + 0.78, 0.42, 0.34, seg=10, remate=None)
        m.puerta(-0.92, 0.2, Z0, 0.18, 0.3, marco=e["marco"])
    if n == 2: m.toldo(0.28, -0.37, Z0 + 0.14 + h * 0.8, 0.6, 0.4, n=5, alto=0.14 + h * 0.8)
    if n >= 5:
        for i in range(2): linterna(m, -0.62 + 1.24 * i, 0.45, zc + 0.24, 0.34, 0.75, e, 0.26)
    if n >= 6:
        for i in range(2):
            for s in (-1, 1): m.col(-0.62 + 1.24 * i + s * 0.3, -0.56, Z0, 0.14 + h * 0.75, 0.05, "Marmol", "Oro")
            m.caja(-0.62 + 1.24 * i, -0.5, Z0 + 0.14 + h * 0.75, 0.82, 0.34, 0.07, "Marmol"); m.prisma([(-1.02 + 1.24 * i, Z0 + 0.21 + h * 0.75), (-0.22 + 1.24 * i, Z0 + 0.21 + h * 0.75), (-0.62 + 1.24 * i, Z0 + 0.4 + h * 0.75)], -0.64, -0.34, "Marmol")
    if n >= 4:
        m.toldo(0, -0.36, Z0 + 0.14 + h * 0.75, 0.5, 0.35, n=4, postes=False)
    for k in range(3 + n): m.saco(-1.05 + (k % 6) * 0.2, -0.95 - 0.2 * (k // 6), Z0 + 0.0, 0.1, rot=k * 50)
    for k in range(min(5, n)): m.anfora(0.55 + 0.16 * k, -1.08 + 0.07 * (k % 2), Z0, 0.28)
    m.carro(1.0 if naves == 1 else 0.05, -0.8, Z0, -60 if naves == 1 else 70, "sacos") if n < 6 else m.carro(0.0, -0.9, Z0, 80, "paja")
    if n >= 5: m.estandarte(1.22, -0.75, Z0, 1.2)
    if n >= 6:
        for i in range(2): m.cono(-0.62 + 1.24 * i, -0.45, zc + 0.36, 0.05, 0.16, "Oro", 6)
        m.estatua(-1.18, -0.6, Z0, 0.38, "Oro", 0.16)
    if n >= 7:
        for i in range(2): m.sol(-0.62 + 1.24 * i, -0.36, zc + 0.12, 0.09)


def almacen(m, n):
    """Almacén de obras: madera y mármol bajo techado."""
    e = est(n)
    m.base(3, "Losas" if n >= 3 else "Tierra")
    h = 0.7 + 0.07 * n
    # nave al fondo
    zc = m.cuerpo(0.1, 0.92, Z0, 2.2, 0.6, h, e["muro"], e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    m.tejado2(-1.0, 0.62, 1.2, 1.22, zc, 0.26, muro=e["muro"])
    for k in range(3): m.arco(-0.6 + 0.7 * k, 0.6, Z0, 0.62, h * 0.82, 0.06, 0.42, h * 0.42, e["marco"]); m.caja(-0.6 + 0.7 * k, 0.612, Z0, 0.4, 0.03, h * 0.7, ("Liso", HUECO), bis=False)
    # cobertizo a la izquierda con la madera
    for y in (-0.6, 0.45):
        m.caja(-1.2, y, Z0, 0.08, 0.08, 0.62, "Madera"); m.caja(-0.45, y, Z0, 0.08, 0.08, 0.78, "Madera")
    m.faldon((-1.34, 0.6, Z0 + 0.6), (-1.34, -0.75, Z0 + 0.6), (-0.36, -0.75, Z0 + 0.82), (-0.36, 0.6, Z0 + 0.82)) if n >= 2 else None
    m.troncos(-0.83, -0.08, Z0, min(10, 3 + n), 1.0, 0.085, 0, 4)
    # mármol a la derecha
    for k in range(3 + 2 * n):
        fila, col = k // 6, k % 6
        m.bloque(0.12 + (col % 3) * 0.4, -0.1 - (col // 3) * 0.36, Z0 + fila * 0.22, 0.36, 0.3, 0.21, m.u(-4, 4))
    m.tablas(-0.75, -1.05, Z0, 2 + n, 0.8, 0.4, 90)
    if n >= 2: m.grua(0.95, 0.2, Z0, 1.15 + 0.04 * n, 0.55, -75, "marmol", n >= 4)
    for k in range(min(4, n)): m.caja_madera(0.2 + 0.3 * k, -1.08, Z0, 0.24, 8 * k)
    if n >= 3: m.cuerda(0.95, -0.8, Z0)
    if n >= 4: m.torno(0.1, -1.0, [(0.12, Z0), (0.11, Z0 + 0.5), (0.1, Z0 + 0.55)], "Marmol", 10, True) if False else m.col(-0.15, -0.95, Z0, 0.6, 0.08, "Marmol", e["cap"])
    if n >= 5: m.estandarte(1.22, 0.5, Z0, 1.35); linterna(m, 0.1, 0.92, zc + 0.16, 0.7, 0.36, e)
    if n >= 6: linterna(m, -0.6, 0.92, zc + 0.14, 0.3, 0.3, e, 0.26); linterna(m, 0.8, 0.92, zc + 0.14, 0.3, 0.3, e, 0.26)
    if n >= 7: m.cupula(0.1, 0.92, zc + 0.66, 0.2, "Oro", 0.4, "Marmol", 12, ventanas=0)
    if n >= 6: m.sol(-1.005, 0.92, zc + 0.09, 0.08, rot=-90); m.estatua(1.12, -0.95, Z0, 0.4, "Oro", 0.16)
    if n >= 7:
        for k in range(2): m.bloque(1.05 + 0.02 * k, -0.45, Z0 + 0.12 * k, 0.28, 0.2, 0.11, 10 * k, "Oro")


def cuartel(m, n):
    """Castra: el fuerte de instrucción, con su puerta, sus torres y el patio."""
    n2 = {1: 1, 2: 2, 3: 3, 4: 5, 5: 7}[n]
    e = est(n2)
    m.base(3, "Tierra")
    s = 1.16
    hm = 0.44 + 0.05 * n
    mw = e["muro"] if n >= 2 else "Madera"
    if n == 1:
        for a, b in (((-s, s, 0), (s, s, 0)), ((-s, -s, 0), (-s, s, 0)), ((s, -s, 0), (s, s, 0)), ((-s, -s, 0), (-0.42, -s, 0)), ((0.42, -s, 0), (s, -s, 0))): m.empalizada(a, b, Z0, 0.42)
    else:
        g = 0.14
        for x, y, w, d in ((0, s, 2 * s, g), (-s, 0, g, 2 * s), (s, 0, g, 2 * s), (-0.78, -s, 0.75, g), (0.78, -s, 0.75, g)):
            m.caja(x, y, 0, w, d, hm, mw if n > 2 else ("Estuco", CREMA));
            k = max(2, round(max(w, d) / 0.26))
            for i in range(k):
                t = (i + 0.5) / k - 0.5
                m.caja(x + (w * t if w > d else 0), y + (d * t if d > w else 0), hm, 0.13, 0.13, 0.12, mw if n > 2 else ("Estuco", CREMA), bis=False)
    # torres de esquina
    ht = 0.72 + 0.12 * n
    for x, y in ((-s, -s), (s, -s), (-s, s), (s, s)):
        if n == 1:
            for dx in (-1, 1):
                for dy in (-1, 1): m.caja(x + dx * 0.1, y + dy * 0.1, Z0, 0.06, 0.06, ht, "Madera", bis=False)
            m.caja(x, y, ht, 0.32, 0.32, 0.05, "Madera"); m.tejado4(x - 0.16, y - 0.16, x + 0.16, y + 0.16, ht + 0.3, 0.18, alero=0.05, hileras=False)
            for dx in (-1, 1):
                for dy in (-1, 1): m.caja(x + dx * 0.13, y + dy * 0.13, ht, 0.04, 0.04, 0.3, "Madera", bis=False)
        else:
            m.cuerpo(x, y, 0, 0.36, 0.36, ht, mw, e["zocalo"], e["cornisa"], None, "Oro" if n >= 4 else None)
            m.tejado4(x - 0.18, y - 0.18, x + 0.18, y + 0.18, ht + 0.05, 0.26, alero=0.05)
            m.ventana(x, y - 0.185, ht * 0.6, 0.08, 0.14, marco=e["marco"])
            m.ventana(x - 0.185, y, ht * 0.6, 0.08, 0.14, marco=e["marco"], rot=-90)
    # puerta
    hp = 0.78 + 0.06 * n
    for sx in (-1, 1): m.caja(sx * 0.34, -s, 0, 0.2, 0.26, hp, "Madera" if n == 1 else mw)
    if n == 1: m.caja(0, -s, hp - 0.14, 0.9, 0.12, 0.14, "Madera")
    else:
        m.arco(0, -s, 0, 0.5, hp, 0.2, 0.42, 0.36, mw); m.caja(0, -s, hp, 0.98, 0.3, 0.07, e["cornisa"])
        for i in range(4): m.caja(-0.36 + 0.24 * i, -s, hp + 0.07, 0.12, 0.28, 0.1, mw, bis=False)
    if n >= 3: m.sol(0, -s - 0.14, hp - 0.1, 0.07)
    for sx in (-1, 1): m.pendon(sx * 0.34, -s - 0.13, hp - 0.05, 0.14, 0.4) if n >= 2 else None
    # cuartel interior (principia)
    h = 0.55 + 0.05 * n
    zc = m.cuerpo(0, 0.66, Z0, 1.6, 0.62, h, e["muro"] if n > 1 else "Madera", e["zocalo"], e["cornisa"], e["pil"], e["franja"])
    m.tejado2(-0.8, 0.35, 0.8, 0.97, zc, 0.32, muro=e["muro"] if n > 1 else "Madera")
    m.puerta(0, 0.345, Z0, 0.24, 0.34, marco=e["marco"])
    for k in (-0.55, -0.28, 0.28, 0.55): m.ventana(k, 0.345, Z0 + 0.28, 0.1, 0.16, marco=e["marco"])
    if n >= 3:
        for k in range(6): m.col(-0.75 + 0.3 * k, 0.12, Z0, 0.42, 0.04, e["col"], e["cap"])
        m.tejado1(-0.8, 0.1, 0.8, 0.35, Z0 + 0.42, Z0 + 0.54)
    # patio: maniquíes, armero, escudos, legionarios
    m.maniqui(-0.65, -0.35, Z0, 0.5); m.maniqui(-0.3, -0.6, Z0, 0.5)
    if n >= 2: m.maniqui(-0.75, -0.75, Z0, 0.5)
    m.caja(0.72, -0.2, Z0 + 0.3, 0.5, 0.05, 0.05, "Madera", bis=False)
    for k in range(4): m.lanza(0.52 + 0.13 * k, -0.22, Z0, 0.6, rx=-8)
    for k in range(min(4, 1 + n)): m.escudo(0.5 + 0.16 * k, -0.62, Z0, 0.3)
    m.soldado(0.1, -0.35, Z0, 0.5, -30, "lanza")
    if n >= 3: m.soldado(-0.1, 0.0, Z0, 0.5, 30, "lanza")
    if n >= 4:
        m.estandarte(0, -0.02, Z0, 1.15); m.brasero(0.55, -0.95, Z0); m.brasero(-0.55, -0.95, Z0)
    if n >= 4: linterna(m, 0, 0.66, zc + 0.18, 0.5, 0.36, e)
    if n >= 5:
        m.estatua(0.85, 0.02, Z0, 0.42, "Oro", 0.14, True); m.cupula(0, 0.66, zc + 0.64, 0.17, "Oro", 0.4, "Marmol", 12, ventanas=0)
        for x, y in ((-s, -s), (s, -s), (-s, s), (s, s)): m.prisma([(x, ht + 0.62), (x + 0.26, ht + 0.54), (x, ht + 0.46)], y - 0.008, y + 0.008, ("Tela", NEGRO)); m.cil(x, y, ht + 0.28, 0.014, 0.36, "Oro", 5)


def guarida(m, n):
    """Vivarium de bestias: un anfiteatro pequeño con jaulas y, en el centro, el peñasco del grifo."""
    e = est({1: 2, 2: 4, 3: 7}[n])
    m.base(4, "Losas")
    R = 1.74
    m.cil(0, 0.1, Z0, 1.15, 0.015, ("Tierra", (0.85, 0.74, 0.52)), 24)      # la arena
    h = 0.62 + 0.14 * n
    N = 14
    for k in range(N):
        a = 360 * (k + 0.5) / N - 90
        if abs(((a + 90 + 180) % 360) - 180) < 27: continue      # la entrada, al frente
        r = math.radians(a)
        alt = h if math.sin(r) > -0.45 else h * 0.78
        with m.en(R * 0.93 * math.cos(r), 0.1 + R * 0.93 * math.sin(r), Z0, a + 90):
            an = 2 * math.pi * R * 0.93 / N * 1.03
            m.arco(0, 0, 0, an, alt, 0.3, an * 0.6, alt * 0.45, e["muro"])
            m.caja(0, 0.1, 0, an * 0.62, 0.05, alt * 0.85, ("Liso", HUECO), bis=False)
            for j in range(5): m.caja(-an * 0.24 + an * 0.12 * j, -0.12, 0, 0.025, 0.025, alt * 0.45 + 0.16, "Metal", bis=False)
            for j in range(5): m.caja(-an * 0.24 + an * 0.12 * j, 0.14, 0, 0.025, 0.025, alt * 0.45 + 0.16, "Metal", bis=False)
            if n >= 2:
                for j in (-1, 1): m.caja(j * an * 0.46, -0.16, 0, 0.1, 0.08, alt, "Marmol", bis=False)
                m.caja(0, -0.05, alt + 0.07, an, 0.1, 0.12, e["muro"], bis=False)
            if n >= 3 and k % 2 == 0: m.estatua(0, 0.02, alt + 0.07, 0.32, "Oro", 0)
    for a0, a1, al in ((-62, 0, 0.78), (0, 180, 1), (180, 242, 0.78)):      # la grada, corrida
        zg = Z0 + h * al
        m.torno(0, 0.1, [(R * 0.93 - 0.2, zg), (R * 0.93 + 0.2, zg), (R * 0.93 + 0.2, zg + 0.07), (R * 0.93 - 0.2, zg + 0.07)], e["cornisa"], 12 if a1 - a0 > 90 else 4, False, abajo=False, arco=(a0, a1))
        m.torno(0, 0.1, [(R * 0.93 - 0.2, zg + 0.07), (R * 0.93 - 0.2, zg)], e["cornisa"], 12 if a1 - a0 > 90 else 4, False, abajo=False, arco=(a0, a1))
    for sx in (-1, 1):
        m.cipres(sx * 1.66, 1.66, Z0, 0.75 + 0.1 * n)
        if n >= 2: m.cipres(sx * 1.38, 1.72, Z0, 0.6)
    m.caja_madera(-1.66, -1.25, Z0, 0.28, 8); m.barril(-1.68, -0.95, Z0); m.saco(1.66, -1.25, Z0, 0.11)
    # puerta monumental
    for s in (-1, 1):
        m.cuerpo(s * 0.58, -1.35, Z0, 0.42, 0.42, h + 0.35, e["muro"], e["zocalo"], e["cornisa"], e["pil"])
        m.tejado4(s * 0.58 - 0.21, -1.56, s * 0.58 + 0.21, -1.14, Z0 + h + 0.4, 0.26, alero=0.06) if n < 3 else m.cupula(s * 0.58, -1.35, Z0 + h + 0.4, 0.19, "Oro", 0.3, "Marmol", 10, ventanas=0)
        m.pendon(s * 0.58, -1.57, Z0 + h + 0.2, 0.2, 0.45)
        m.estatua(s * 1.1, -1.62, Z0, 0.3, "Bronce" if n < 3 else "Oro", 0.14) if n >= 2 else None
    m.arco(0, -1.35, Z0, 0.76, h + 0.12, 0.26, 0.6, 0.42, e["muro"]); m.caja(0, -1.35, Z0 + h + 0.12, 0.8, 0.34, 0.07, e["cornisa"])
    for j in range(6): m.caja(-0.25 + 0.1 * j, -1.35, Z0 + 0.3, 0.028, 0.028, 0.4, "Metal", bis=False)
    m.caja(0, -1.35, Z0 + 0.32, 0.58, 0.03, 0.03, "Metal", bis=False)
    if n >= 2: m.sol(0, -1.49, Z0 + h + 0.02, 0.08)
    # el peñasco con el nido
    m.roca(0.05, 0.35, Z0, 0.52, 0.45, 0.6 + 0.12 * n, irr=0.18); m.roca(-0.42, 0.15, Z0, 0.26, 0.24, 0.35, irr=0.25); m.roca(0.5, 0.2, Z0, 0.22, 0.2, 0.28, irr=0.25)
    zn = Z0 + 0.52 + 0.12 * n
    m.torno(0.05, 0.35, [(0.18, zn), (0.32, zn + 0.06), (0.34, zn + 0.14), (0.22, zn + 0.14), (0.14, zn + 0.07)], "Paja", 11, False)
    for k in range(14):
        a = k * 0.45; m.barra((0.05 + 0.3 * math.cos(a), 0.35 + 0.3 * math.sin(a), zn + 0.09), (0.05 + 0.34 * math.cos(a + 0.7), 0.35 + 0.34 * math.sin(a + 0.7), zn + 0.14), 0.025, "Madera")
    for k in range(n): m.esfera(0.05 + 0.1 * math.cos(k * 2.1), 0.35 + 0.1 * math.sin(k * 2.1), zn + 0.14, 0.075, ("Estuco", (0.93, 0.86, 0.68)), 8, 6, sz=1.3)
    # huesos, abrevadero, plumas
    m.torno(-0.6, -0.5, [(0.2, Z0), (0.2, Z0 + 0.1), (0.15, Z0 + 0.1), (0.15, Z0 + 0.04)], "Sillar", 10, False); m.cil(-0.6, -0.5, Z0, 0.15, 0.075, "Agua", 10)
    for k in range(4 + n): m.barra((0.35 + 0.12 * (k % 3), -0.4 - 0.12 * (k // 3), Z0 + 0.03), (0.47 + 0.12 * (k % 3), -0.36 - 0.14 * (k // 3), Z0 + 0.03), 0.035, ("Liso", CREMA))
    if n >= 2: m.estandarte(-1.7, -1.68, Z0, 1.4); m.estandarte(1.7, -1.68, Z0, 1.4)
    if n >= 3: m.brasero(-0.28, -1.72, Z0); m.brasero(0.28, -1.72, Z0)


def campamento(m, n):
    """Campo de la legión. El centro queda libre: ahí forman las tropas (hoguera en (0, 1.0), como en Arquitecto)."""
    s = 1.86
    m.suelo(-s, -s, s, s, 0.05, "Tierra", 0.45, 0.004)
    m.torno(0, 1.0, [(0.34, 0.05), (0.36, 0.1), (0.3, 0.12), (0.24, 0.09)], "Sillar", 9, False)     # el hogar de sillares de la legión
    m.hoguera(0, 1.0, 0.1, 0.13, piedras=False)
    # las tiendas, al fondo; la del legado, roja y mayor
    t = 2 + min(n - 1, 3)
    for k in range(t):
        x = -1.4 + 2.8 * k / (t - 1)
        legado = n >= 3 and k == t // 2 and t % 2 == 1 or (n >= 4 and t % 2 == 0 and k == t // 2 - 1)
        m.tienda(x, 1.5, 0.05, 0.56 if not legado else 0.62, 0.6, 0.5 if not legado else 0.64, 0, tinte=(0.60, 0.15, 0.13) if legado else None, ribete="Oro" if legado else None)
    # empalizada (o murete) a los lados y detrás
    if n < 5:
        m.empalizada((-s, -1.7, 0), (-s, 1.82, 0), 0.04, 0.26 + 0.03 * n, 0.13); m.empalizada((s, -1.7, 0), (s, 1.82, 0), 0.04, 0.26 + 0.03 * n, 0.13)
        m.empalizada((-s, s, 0), (s, s, 0), 0.04, 0.26 + 0.03 * n, 0.13)
    else:
        mt = "Sillar" if n < 6 else "Marmol"
        for x, y, w, d in ((-s, 0.06, 0.12, 3.6), (s, 0.06, 0.12, 3.6), (0, s, 3.6, 0.12)):
            m.caja(x, y, 0, w, d, 0.32, mt)
            k = 10
            for i in range(k): m.caja(x + (w * ((i + .5) / k - .5) if w > d else 0), y + (d * ((i + .5) / k - .5) if d > w else 0), 0.32, 0.14, 0.14, 0.1, mt, bis=False)
    for sx in (-1, 1):      # armeros contra la valla
        for k in range(min(3, 1 + n // 2)): m.escudo(sx * 1.68, -0.9 + 0.3 * k, 0.05, 0.28, rot=-sx * 90)
        m.lanza(sx * 1.74, 0.15, 0.05, 0.62, rx=4); m.lanza(sx * 1.74, 0.28, 0.05, 0.62, rx=-4)
    m.estandarte(-1.72, -1.7, 0.05, 1.15 + 0.05 * n)
    if n >= 2: m.estandarte(1.72, -1.7, 0.05, 1.15 + 0.05 * n)
    if n >= 4:      # torreta de vigía al fondo
        for dx in (-1, 1):
            for dy in (-1, 1): m.caja(1.62 + dx * 0.13, 1.1 + dy * 0.13, 0.05, 0.06, 0.06, 1.0, "Madera", bis=False)
        m.caja(1.62, 1.1, 0.85, 0.42, 0.42, 0.05, "Madera"); m.tejado4(1.44, 0.92, 1.8, 1.28, 1.2, 0.22, alero=0.06, hileras=False)
        for dx in (-1, 1):
            for dy in (-1, 1): m.caja(1.62 + dx * 0.17, 1.1 + dy * 0.17, 0.85, 0.04, 0.04, 0.36, "Madera", bis=False)
    if n >= 6:
        m.brasero(-1.62, -1.35, 0.05, 0.26); m.brasero(1.62, -1.35, 0.05, 0.26)
    if n >= 7:
        m.caja(-1.6, 1.12, 0.05, 0.3, 0.3, 0.14, "Marmol"); m.cil(-1.6, 1.12, 0.19, 0.02, 0.75, "Oro", 6); m.sol(-1.6, 1.11, 1.0, 0.09)
        for sx in (-1, 1): m.barra((-1.6, 1.12, 1.16), (-1.6 + sx * 0.2, 1.12, 1.24), 0.05, "Oro", 0.02)


def biblioteca(m, n):
    """Archivo imperial: fachada de dos pisos, cúpula de bronce y la esfera armilar en el patio."""
    e = est(6); e["cap"] = "Marmol"
    m.base(4, "Losas")
    zp = Z0 + 0.2
    m.caja(0, 0.5, 0, 3.3, 2.3, zp, "Sillar"); m.caja(0, 0.5, zp, 3.34, 2.34, 0.03, "Marmol", bis=False); zp += 0.03
    m.escalera(0, -0.672, 0, 1.7, 0.36, zp, "Marmol", 4)
    h1, h2 = 0.88, 0.7
    m.cuerpo(0, 0.75, zp, 2.7, 1.7, h1, "Marmol", "Sillar", "Marmol")
    z2 = zp + h1 + 0.04
    m.cuerpo(0, 0.8, z2, 2.5, 1.55, h2, "Marmol", None, "Marmol")
    z3 = z2 + h2 + 0.04
    # fachada: columnas de dos en dos con su entablamento, en los dos pisos
    yf = -0.1
    for x in (-1.2, -0.85, -0.3, 0.3, 0.85, 1.2): m.col(x, yf - 0.28, zp, h1, 0.07, "Marmol", "Marmol")
    for xc, w in ((-1.025, 0.62), (0, 0.9), (1.025, 0.62)): m.caja(xc, yf - 0.16, zp + h1, w, 0.48, 0.12, "Marmol"); m.caja(xc, yf - 0.16, zp + h1 + 0.12, w + 0.08, 0.54, 0.035, "Sillar", bis=False)
    for x in (-1.2, -0.85, -0.3, 0.3, 0.85, 1.2): m.col(x, yf - 0.26, z2 + 0.12, h2 - 0.1, 0.055, "Marmol", "Oro")
    for xc in (-1.025, 1.025): m.prisma([(xc - 0.33, z3 + 0.02), (xc + 0.33, z3 + 0.02), (xc, z3 + 0.24)], yf - 0.36, yf + 0.1, "Marmol")
    m.caja(0, yf - 0.14, z3 - 0.04, 2.6, 0.45, 0.07, "Marmol")
    m.prisma([(-0.5, z3 + 0.03), (0.5, z3 + 0.03), (0, z3 + 0.36)], yf - 0.38, yf + 0.1, "Marmol"); m.sol(0, yf - 0.39, z3 + 0.15, 0.085)
    # puertas, ventanas y estatuas en los nichos
    for x in (-0.58, 0, 0.58): m.puerta(x, yf - 0.005, zp, 0.24 if x else 0.3, 0.46 if x else 0.56, "Bronce", "Marmol", arco=True)
    for x in (-1.025, 1.025): m.estatua(x, yf - 0.15, zp, 0.5, "Marmol", 0.1)
    for x in (-1.025, -0.58, 0, 0.58, 1.025): m.ventana(x, yf + 0.12 - 0.1, z2 + 0.2, 0.2, 0.28, "Marmol", arco=True, luz=True)
    for sx in (-1, 1):
        for k in range(4):
            m.ventana(sx * 1.355, 0.15 + 0.38 * k, zp + 0.36, 0.14, 0.26, "Marmol", rot=sx * 90, arco=True)
            m.ventana(sx * 1.255, 0.2 + 0.38 * k, z2 + 0.22, 0.14, 0.22, "Marmol", rot=sx * 90, arco=True)
            m.caja(sx * 1.36, -0.04 + 0.38 * k, zp, 0.06, 0.08, h1, "Sillar", bis=False)
    m.tejado4(-1.28, 0.02, 1.28, 1.6, z3 + 0.02, 0.3, alero=0.1)
    m.cupula(0, 0.85, z3 + 0.1, 0.62, "Bronce", 0.5, "Marmol", 16, nervios=0, linterna="Marmol", ventanas=10, tinte=(0.50, 0.50, 0.34))
    # patio: esfera armilar, pergaminos, cipreses y faroles
    with m.en(-1.1, -1.25, Z0):
        m.torno(0, 0, [(0.26, 0), (0.26, 0.06), (0.18, 0.06), (0.16, 0.3), (0.22, 0.34)], "Marmol", 8, False)
        c = 0.72
        for rot, rx in ((0, 90), (60, 90), (0, 0), (30, 25)):
            with m.en(0, 0, c, rot, rx=rx): m.torno(0, 0, [(0.31, -0.014), (0.335, -0.014), (0.335, 0.014), (0.31, 0.014), (0.31, -0.014)], "Oro", 18, False, abajo=False)
        m.esfera(0, 0, c, 0.1, "Oro", 10, 6); m.barra((0, 0, 0.34), (0, 0, 1.12), 0.025, "Bronce")
    with m.en(1.1, -1.25, Z0, -15):
        m.caja(0, 0, 0.26, 0.6, 0.34, 0.05, "Madera")
        for dx in (-1, 1): m.caja(dx * 0.24, 0, 0, 0.06, 0.3, 0.26, "Marmol", bis=False)
        m.caja(-0.08, 0, 0.31, 0.26, 0.22, 0.015, ("Lona", (0.95, 0.89, 0.72)), bis=False)
        for k in range(3): m.barra((0.12, -0.1 + 0.1 * k, 0.34), (0.26, -0.08 + 0.1 * k, 0.34), 0.06, ("Lona", (0.95, 0.89, 0.72)), seg=7)
    for sx in (-1, 1):
        m.cipres(sx * 1.72, 0.3, Z0, 1.15); m.cipres(sx * 1.72, 1.1, Z0, 1.0); m.cipres(sx * 1.72, -0.5, Z0, 0.95)
        m.farol(sx * 0.95, -0.9, Z0, 0.62); m.estandarte(sx * 1.7, -1.0, Z0, 1.4)
    m.fuente(0, -1.35, Z0, 0.28)


def laboratorio(m, n):
    """Fábrica de la legión: fraguas, yunques y armas."""
    e = est(n + 1)
    m.base(4, "Losas" if n >= 2 else "Tierra")
    h = 0.85 + 0.06 * n
    zc = m.cuerpo(0.35, 0.75, Z0, 2.4, 1.5, h, "Ladrillo" if n < 4 else e["muro"], "Sillar", e["cornisa"], "Sillar" if n < 4 else None, e["franja"])
    m.tejado2(-0.85, 0.0, 1.55, 1.5, zc, 0.5, muro="Ladrillo" if n < 4 else e["muro"])
    # lucernario sobre la cumbrera
    if n >= 3:
        m.caja(0.35, 0.75, zc + 0.36, 1.2, 0.42, 0.26, "Madera"); m.tejado2(-0.25, 0.54, 0.95, 0.96, zc + 0.62, 0.14, alero=0.06)
        for k in range(4): m.caja(-0.13 + 0.32 * k, 0.535, zc + 0.45, 0.16, 0.02, 0.12, ("Brillo", (1.0, 0.5, 0.15)), bis=False)
    # bocas de fragua abiertas al frente
    for k, x in enumerate((-0.35, 0.35, 1.05)):
        m.arco(x, -0.01, Z0, 0.66, h * 0.86, 0.1, 0.46, h * 0.42, e["marco"]); m.caja(x, 0.0, Z0, 0.46, 0.04, h * 0.72, ("Liso", HUECO), bis=False)
        if k != 1 or n >= 2: m.caja(x, -0.02, Z0, 0.4, 0.02, 0.2, ("Brillo", (1.0, 0.42, 0.10)), bis=False)
    for k in range(2): m.ventana(-0.855, 0.45 + 0.6 * k, Z0 + 0.35, 0.2, 0.26, e["marco"], rot=-90, reja=True, luz=n >= 2)
    # chimeneas
    for k in range(1 if n < 3 else 2 if n < 5 else 3):
        x, y = ((1.15, 1.2), (-0.45, 1.2), (0.35, 1.32))[k]
        hc = zc + 0.62 + 0.05 * n
        m.caja(x, y, Z0, 0.36, 0.36, hc, "Ladrillo", r=0.82); m.caja(x, y, hc + Z0, 0.36, 0.36, 0.08, "Sillar"); m.llama(x, y, hc + Z0 + 0.05, 0.1)
    # la fragua exterior
    with m.en(-1.25, 0.2, Z0):
        m.caja(0, 0, 0, 0.7, 0.6, 0.36, "Ladrillo"); m.caja(0, 0, 0.36, 0.56, 0.46, 0.03, ("Brillo", (1.0, 0.4, 0.08)), bis=False); m.llama(0, 0, 0.36, 0.13)
        for dx in (-1, 1): m.caja(dx * 0.3, 0.24, 0.36, 0.1, 0.1, 0.5, "Sillar", bis=False)
        m.torno(0, 0.08, [(0.44, 0.84), (0.2, 1.1), (0.15, 1.5)], "Metal", 8, False)
    with m.en(-1.28, -0.5, Z0, 90):      # fuelle
        m.prisma([(-0.22, 0.1), (0.22, 0.2), (0.22, 0.34), (-0.22, 0.14)], -0.12, 0.12, ("Lona", (0.5, 0.3, 0.16))); m.barra((-0.22, 0, 0.12), (-0.36, 0, 0.14), 0.04, "Metal")
    m.yunque(-0.75, -0.72, Z0, -15)
    if n >= 2: m.yunque(0.35, -0.6, Z0, 20)
    m.torno(-0.55, -1.15, [(0.16, Z0), (0.17, Z0 + 0.2), (0.14, Z0 + 0.2), (0.14, Z0 + 0.12)], "Madera", 9, False); m.cil(-0.55, -1.15, Z0, 0.14, 0.16, "Agua", 9)
    # armeros
    with m.en(0.95, -1.05, Z0):
        for zz in (0.18, 0.5): m.caja(0, 0, zz, 1.1, 0.06, 0.06, "Madera", bis=False)
        for dx in (-1, 1): m.caja(dx * 0.55, 0, 0, 0.07, 0.24, 0.6, "Madera")
        for k in range(min(8, 4 + n)):
            x = -0.46 + 0.13 * k
            if k % 2: m.lanza(x, -0.04, 0, 0.72, rx=-5)
            else: m.caja(x, -0.05, 0.08, 0.05, 0.02, 0.5, "Metal", bis=False); m.caja(x, -0.05, 0.5, 0.14, 0.03, 0.03, "Oro", bis=False); m.caja(x, -0.05, 0.53, 0.03, 0.03, 0.1, "Madera", bis=False)
    for k in range(min(5, 1 + n)): m.escudo(0.5 + 0.22 * k, -1.5, Z0, 0.36)
    m.maniqui(-1.35, -1.25, Z0, 0.62, 15)
    for k in range(3): m.caja_madera(1.65, 0.0 + 0.32 * k, Z0, 0.28, 5 * k) if n >= 2 else None
    if n >= 3: m.estandarte(-1.7, -1.68, Z0, 1.4)
    if n >= 4: m.estandarte(1.7, -1.68, Z0, 1.4); m.sol(0.35, -0.075, Z0 + h * 0.93, 0.07)
    if n >= 5: m.estatua(-0.1, -1.5, Z0, 0.5, "Bronce" if n < 6 else "Oro", 0.2, True)
    if n >= 6: m.brasero(-1.0, -1.65, Z0); m.brasero(0.25, -1.65, Z0); m.sol(-0.87, 0.75, zc + 0.2, 0.12, rot=-90)


def alquimia(m, n):
    """Officina del alquimista: la torre de la cúpula de cristal, el caldero y los alambiques."""
    e = est(n + 2)
    m.base(4, "Losas")
    vid = ("Brillo", (0.24, 0.52, 0.64))
    # torre octogonal
    R, h = 0.78, 1.35 + 0.16 * n
    cx, cy = 0.75, 0.75
    m.torno(cx, cy, [(R + 0.1, 0), (R + 0.1, 0.2), (R, 0.24), (R, h)], e["muro"], 8, False, giro=math.pi / 8)
    m.torno(cx, cy, [(R, h - 0.02), (R + 0.12, h + 0.05), (R + 0.12, h + 0.11), (R, h + 0.11)], e["cornisa"], 8, False, giro=math.pi / 8)
    for k in range(8):
        a = 45 * k + 22.5; r = math.radians(a)
        m.caja(cx + R * 1.0 * math.cos(r), cy + R * math.sin(r), 0, 0.12, 0.12, h, "Marmol" if n >= 2 else "Sillar", rot=a, bis=False)
    for a in (-90, 180, -135, 0, 90):
        r = math.radians(a); d = R * math.cos(math.pi / 8)
        with m.en(cx + d * math.cos(r), cy + d * math.sin(r), 0, a + 90):
            m.ventana(0, -0.005, h * 0.62, 0.2, 0.3, e["marco"], arco=True, luz=True)
            if a != -90: m.ventana(0, -0.005, h * 0.26, 0.16, 0.24, e["marco"], arco=True)
    with m.en(cx, cy - R * math.cos(math.pi / 8), Z0): m.puerta(0, -0.01, 0, 0.3, 0.46, marco=e["marco"], arco=True, tinte=(0.25, 0.42, 0.34))
    # cúpula de cristal con nervios
    rc = R * 0.86; zc = h + 0.11
    m.torno(cx, cy, [(rc, zc), (rc, zc + 0.12)], e["muro"], 12, False)
    m.torno(cx, cy, [(rc * 0.97 * math.cos(t * 0.262), zc + 0.12 + rc * 0.97 * math.sin(t * 0.262)) for t in range(6)] + [(0.0, zc + 0.12 + rc * 0.97)], vid, 12, True, abajo=False)
    for k in range(12 if n >= 3 else 6):
        a = 2 * math.pi * k / (12 if n >= 3 else 6) + 0.26
        pts = [(rc * math.cos(math.pi / 2 * t / 5), zc + 0.12 + rc * math.sin(math.pi / 2 * t / 5)) for t in range(6)]
        for (r0, z0), (r1, z1) in zip(pts, pts[1:]): m.barra((cx + r0 * math.cos(a), cy + r0 * math.sin(a), z0), (cx + r1 * math.cos(a), cy + r1 * math.sin(a), z1), 0.05, "Bronce" if n < 4 else "Oro")
    m.esfera(cx, cy, zc + 0.16 + rc, 0.1, "Oro", 8, 5); m.cono(cx, cy, zc + 0.22 + rc, 0.04, 0.2, "Oro", 6)
    # la casa del taller
    hc = 0.72 + 0.04 * n
    zt = m.cuerpo(-0.72, 0.95, Z0, 1.5, 1.1, hc, e["muro"], e["zocalo"], e["cornisa"], e["pil"])
    m.tejado2(-1.47, 0.4, 0.03, 1.5, zt, 0.42, muro=e["muro"])
    m.puerta(-0.95, 0.395, Z0, 0.26, 0.4, marco=e["marco"], tinte=(0.25, 0.42, 0.34))
    m.ventana(-0.4, 0.395, Z0 + 0.32, 0.2, 0.22, e["marco"], postigos=(0.25, 0.42, 0.34), luz=True)
    m.ventana(-1.475, 0.95, Z0 + 0.32, 0.2, 0.22, e["marco"], rot=-90, luz=True)
    m.caja(-1.15, 1.25, Z0, 0.24, 0.24, zt + 0.5, "Ladrillo"); m.esfera(-1.15, 1.25, zt + 0.64, 0.09, ("Brillo", (0.5, 1.0, 0.55)), 7, 5); m.esfera(-1.08, 1.25, zt + 0.82, 0.12, ("Brillo", (0.6, 1.0, 0.6)), 7, 5)
    # caldero
    with m.en(-0.95, -0.55, Z0):
        for k in range(3):
            a = k * 2.09; m.barra((0.36 * math.cos(a), 0.36 * math.sin(a), 0), (0, 0, 0.95), 0.05, "Metal")
        for k in range(5):
            a = k * 1.256; m.barra((0.28 * math.cos(a), 0.28 * math.sin(a), 0.03), (0, 0, 0.1), 0.07, "Madera", seg=5)
        m.llama(0, 0, 0.04, 0.13)
        m.torno(0, 0, [(0.12, 0.2), (0.32, 0.3), (0.36, 0.48), (0.3, 0.6), (0.34, 0.64), (0.29, 0.64), (0.27, 0.58)], ("Metal", (0.25, 0.25, 0.28)), 12, True)
        m.cil(0, 0, 0.56, 0.28, 0.04, ("Brillo", (0.35, 1.0, 0.42)), 12)
        for k in range(4): m.esfera(0.13 * math.cos(k * 1.7), 0.13 * math.sin(k * 1.7), 0.62 + 0.05 * k, 0.05 + 0.012 * (k % 2), ("Brillo", (0.5, 1.0, 0.55)), 6, 4)
    # mesa de los alambiques
    def alambique(x, y, z, c, t=1.0):
        with m.en(x, y, z, esc=t):
            m.torno(0, 0, [(0.05, 0), (0.15, 0.08), (0.16, 0.18), (0.05, 0.3), (0.045, 0.36)], ("Brillo", c), 9, True)
            m.barra((0, 0, 0.36), (0.12, 0, 0.42), 0.04, "Bronce"); m.barra((0.12, 0, 0.42), (0.28, 0, 0.18), 0.035, "Bronce")
            m.torno(0.3, 0, [(0.03, 0), (0.08, 0.05), (0.07, 0.12), (0.03, 0.17)], ("Brillo", c), 8, True)
    m.caja(0.25, -0.85, Z0 + 0.28, 1.1, 0.42, 0.05, "Madera")
    for dx in (-1, 1): m.caja(0.25 + dx * 0.48, -0.85, Z0, 0.07, 0.36, 0.28, "Madera", bis=False)
    cs = [(0.62, 0.30, 0.82), (0.85, 0.36, 0.10), (0.25, 0.55, 0.80), (0.85, 0.66, 0.16), (0.78, 0.18, 0.34)]
    for k in range(min(3, 1 + n // 2)): alambique(-0.12 + 0.42 * k, -0.85, Z0 + 0.33, cs[k], 0.8)
    if n >= 2: alambique(1.15, -0.65, Z0, cs[3], 1.5)
    # estante de frascos
    with m.en(1.5, -1.25, Z0, -25):
        for zz in (0.1, 0.36, 0.62): m.caja(0, 0, zz, 0.8, 0.2, 0.035, "Madera", bis=False)
        for dx in (-1, 1): m.caja(dx * 0.4, 0, 0, 0.05, 0.22, 0.72, "Madera", bis=False)
        for k in range(4 + n):
            m.torno(-0.3 + 0.2 * (k % 4), 0, [(0.05, 0.135 + 0.26 * (k // 4)), (0.06, 0.2 + 0.26 * (k // 4)), (0.02, 0.25 + 0.26 * (k // 4)), (0.025, 0.3 + 0.26 * (k // 4))], ("Brillo", cs[k % 5]), 7, True)
    # jardín de hierbas
    for k in range(3 + n):
        m.mata(-1.6 + 0.3 * (k % 5), -1.5 + 0.3 * (k // 5), Z0, 0.12, (0.28, 0.46, 0.22), [(0.75, 0.4, 0.95), (0.95, 0.8, 0.25), (0.9, 0.3, 0.35)][k % 3])
    if n >= 2: m.farol(-1.65, 0.1, Z0, 0.6)
    if n >= 3: m.estandarte(1.72, 0.1, Z0, 1.3); m.arbol(-1.6, -0.45, Z0, 0.75, 0.22)
    if n >= 4: m.estatua(0.75, -1.5, Z0, 0.5, "Marmol", 0.2); m.sol(cx, cy - R * math.cos(math.pi / 8) - 0.03, h * 0.97, 0.08)
    if n >= 5:
        for k in range(8):
            a = math.radians(45 * k + 22.5); m.torno(cx + (R + 0.06) * math.cos(a), cy + (R + 0.06) * math.sin(a), [(0.04, h + 0.11), (0.07, h + 0.2), (0.0, h + 0.38)], ("Brillo", (0.55, 0.9, 1.0)), 5, False)


def constructor(m, n):
    """Taller de arquitectos."""
    m.base(2, "Losas")
    zc = m.cuerpo(0.18, 0.28, Z0, 1.0, 0.8, 0.58, ("Estuco", CREMA), "Sillar", "Sillar", "Sillar")
    m.tejado2(-0.32, -0.12, 0.68, 0.68, zc, 0.34, muro=("Estuco", CREMA))
    m.puerta(0.4, -0.125, Z0, 0.2, 0.34, marco="Sillar"); m.ventana(-0.02, -0.125, Z0 + 0.26, 0.18, 0.18, "Sillar", postigos=(0.30, 0.42, 0.55))
    m.ventana(-0.325, 0.28, Z0 + 0.26, 0.18, 0.18, "Sillar", rot=-90)
    m.grua(-0.62, 0.35, Z0, 1.15, 0.35, 0, "marmol", False)
    # mesa de planos y groma
    m.caja(-0.45, -0.6, Z0 + 0.22, 0.5, 0.32, 0.04, "Madera")
    for dx in (-1, 1): m.caja(-0.45 + dx * 0.2, -0.6, Z0, 0.05, 0.26, 0.22, "Madera", bis=False)
    m.caja(-0.45, -0.6, Z0 + 0.26, 0.34, 0.22, 0.012, ("Lona", (0.95, 0.89, 0.72)), bis=False); m.barra((-0.2, -0.66, Z0 + 0.29), (-0.2, -0.5, Z0 + 0.29), 0.05, ("Lona", (0.95, 0.89, 0.72)), seg=6)
    m.cil(0.1, -0.68, Z0, 0.016, 0.62, "Madera", 5); m.caja(0.1, -0.68, Z0 + 0.6, 0.34, 0.025, 0.02, "Bronce", bis=False); m.caja(0.1, -0.68, Z0 + 0.6, 0.025, 0.34, 0.02, "Bronce", bis=False)
    for a, b in ((-0.16, 0), (0.16, 0), (0, -0.16), (0, 0.16)): m.barra((0.1 + a, -0.68 + b, 0.66), (0.1 + a, -0.68 + b, 0.45), 0.012, "Bronce")
    m.col(0.62, -0.6, Z0, 0.42, 0.075, "Marmol", "Marmol"); m.bloque(0.4, -0.72, Z0, 0.22, 0.18, 0.15, 20)
    m.maceta(0.75, -0.2, Z0)


def torre(m, n):
    """Torre de vigía con sus sagitarios."""
    e = est(n)
    m.base(3, "Losas" if n >= 3 else "Tierra")
    w = 1.22 + 0.03 * n
    h = 1.55 + 0.17 * n
    c = 0.0
    if n <= 2:      # basamento de piedra y cuerpo de madera
        m.caja(c, c, 0, w + 0.25, w + 0.25, 0.5 if n == 1 else 0.9, "Sillar", r=0.92)
        z = 0.5 if n == 1 else 0.9
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * w * 0.44, sy * w * 0.44, z, 0.15, 0.15, h - z, "Madera")
        m.caja(c, c, z, w * 0.86, w * 0.86, h - z - 0.05, ("Madera", (0.62, 0.45, 0.28)))
        for zz in (z + 0.15, h - 0.3): m.caja(c, c, zz, w * 1.02, w * 1.02, 0.08, "Madera", bis=False)
        for yy, r_ in ((-w * 0.46, 0), (0, -90)):
            with m.en(0 if r_ == 0 else -w * 0.46, yy if r_ == 0 else 0, 0, r_):
                m.barra((-w * 0.42, 0, z + 0.2), (w * 0.42, 0, h - 0.32), 0.07, "Madera"); m.barra((w * 0.42, -0.01, z + 0.2), (-w * 0.42, -0.01, h - 0.32), 0.07, "Madera")
        m.caja(c, c, h, w + 0.3, w + 0.3, 0.1, "Madera")
        mt = ("Madera", (0.62, 0.45, 0.28))
        m.almenas(c, c, h + 0.1, w + 0.3, w + 0.3, mt, t=0.09, alto=0.12, sep=0.3)
    else:
        m.caja(c, c, 0, w + 0.3, w + 0.3, 0.3, "Sillar", r=0.94)
        m.caja(c, c, 0.3, w, w, h - 0.3, e["muro"])
        if n >= 4:
            for sx in (-1, 1):
                for sy in (-1, 1): m.caja(sx * w * 0.48, sy * w * 0.48, 0.3, 0.2, 0.2, h - 0.3, "Marmol" if n < 5 else "Sillar")
        m.caja(c, c, h * 0.55, w + 0.08, w + 0.08, 0.09, "Marmol" if n < 6 else "Oro", bis=False)
        # matacanes y plataforma
        for k in range(5):
            t = -w * 0.44 + w * 0.22 * k
            for s in (-1, 1): m.caja(t, s * (w / 2 + 0.08), h - 0.18, 0.1, 0.2, 0.18, e["cornisa"], bis=False); m.caja(s * (w / 2 + 0.08), t, h - 0.18, 0.2, 0.1, 0.18, e["cornisa"], bis=False)
        m.caja(c, c, h, w + 0.36, w + 0.36, 0.1, e["cornisa"])
        m.caja(c, c, h + 0.1, w + 0.1, w + 0.1, 0.012, "Losas", bis=False)
        m.almenas(c, c, h + 0.1, w + 0.36, w + 0.36, e["muro"], tapa="Oro" if n >= 6 else None)
        for r_ in (0, -90):
            with m.en(rot=r_):
                m.ventana(0, -w / 2 - 0.005, h * 0.68, 0.13, 0.26, e["marco"], arco=True); m.ventana(-w * 0.27, -w / 2 - 0.005, h * 0.3, 0.07, 0.24, e["marco"]); m.ventana(w * 0.27, -w / 2 - 0.005, h * 0.3, 0.07, 0.24, e["marco"])
    m.puerta(0, -w / 2 - (0.13 if n <= 2 else 0.145), 0.02, 0.26, 0.3, marco="Sillar", arco=n >= 3)
    zt = h + 0.11
    m.soldado(-0.3, -0.32, zt, 0.6, 20)
    if n >= 2: m.soldado(0.32, -0.3, zt, 0.6, -20)
    if n >= 4: m.soldado(-0.32, 0.3, zt, 0.6, -70)
    if n >= 3: m.brasero(0.0, 0.1, zt, 0.32, 0.13)
    if n >= 3: m.pendon(0, -w / 2 - 0.03, h * 0.52, 0.3, 0.5); m.pendon(-w / 2 - 0.03, 0, h * 0.52, 0.3, 0.5, rot=-90)
    if n >= 5:      # garitas en las esquinas de atrás
        for s in (-1, 1) if n >= 6 else (1,):
            m.torno(s * (w / 2 + 0.05), w / 2 + 0.05, [(0.02, h - 0.4), (0.26, h - 0.05), (0.26, h + 0.6)], e["muro"], 10, True); m.tejado_torre(s * (w / 2 + 0.05), w / 2 + 0.05, h + 0.6, 0.32, 0.42, seg=8)
    if n >= 7:
        for s in (-1, 1): m.estatua(s * (w / 2 + 0.06), -w / 2 - 0.06, h + 0.36, 0.34, "Oro", 0)
    # al pie
    m.barril(1.05, -1.0, Z0); m.caja_madera(-1.08, -1.05, Z0, 0.26, 10)
    for k in range(min(5, n)): m.lanza(0.85 + 0.06 * k, -0.95, Z0, 0.5, rx=-12, ry=5 * k - 10)
    if n >= 2: m.estandarte(-1.15, 1.1, Z0, 1.3)


def onagro(m, x, y, z, rot=0.0, esc=1.0, fuego=False, oro=False):
    """Onagro: bastidor, madeja de torsión, brazo armado y honda."""
    with m.en(x, y, z, rot, esc):
        for s in (-1, 1):
            m.caja(s * 0.34, 0, 0.14, 0.13, 1.5, 0.17, "Madera")
            m.rueda(s * 0.46, -0.45, 0.17, 0.17, 0.07, radios=6); m.rueda(s * 0.46, 0.45, 0.17, 0.17, 0.07, radios=6)
            m.barra((s * 0.34, 0.1, 0.3), (s * 0.34, -0.28, 0.95), 0.1, "Madera"); m.barra((s * 0.34, -0.62, 0.3), (s * 0.34, -0.28, 0.95), 0.09, "Madera")
            m.cil(s * 0.42, 0.12, 0.2, 0.001, 0.001, "Metal", 4)
            with m.en(s * 0.42, 0.12, 0.23, 0, ry=90): m.cil(0, 0, -0.04, 0.12, 0.08, "Bronce" if not oro else "Oro", 10)
        for yy in (-0.66, 0.66): m.caja(0, yy, 0.15, 0.62, 0.12, 0.14, "Madera")
        m.barra((-0.36, -0.28, 0.95), (0.36, -0.28, 0.95), 0.1, "Madera"); m.barra((-0.3, -0.27, 0.95), (0.3, -0.27, 0.95), 0.15, ("Lona", (0.5, 0.3, 0.18)), seg=7)
        m.barra((-0.36, 0.12, 0.23), (0.36, 0.12, 0.23), 0.17, ("Paja", CUERDA), seg=8)
        # el brazo, tensado hacia atrás
        m.barra((0, 0.12, 0.23), (0, 0.86, 0.62), 0.12, "Madera", 0.085)
        m.torno(0, 0.93, [(0.04, 0.62), (0.15, 0.67), (0.17, 0.75), (0.13, 0.75), (0.08, 0.69)], "Bronce", 8, False)
        m.esfera(0, 0.93, 0.78, 0.13, ("Fuego", (1.0, 0.5, 0.15)) if fuego else ("Roca", (0.6, 0.58, 0.55)), 7, 5)
        if fuego: m.llama(0, 0.93, 0.85, 0.1)
        m.barra((0, 0.8, 0.58), (0, 0.66, 0.24), 0.025, ("Paja", CUERDA))
        with m.en(0, 0.55, 0.33, 0, ry=90): m.cil(0, 0, -0.42, 0.045, 0.84, "Madera", 6)
        for s in (-1, 1):
            for k in range(4):
                a = k * math.pi / 2; m.barra((s * 0.42, 0.55, 0.33), (s * 0.42, 0.55 + 0.15 * math.cos(a), 0.33 + 0.15 * math.sin(a)), 0.03, "Madera")


def catapulta(m, n):
    """Batería de onagros."""
    e = est(n + 1)
    m.base(3, "Tierra")
    R = 1.22
    zp = 0.2 + 0.04 * n
    m.torno(0, 0, [(R + 0.06, 0), (R, zp)], e["muro"] if n >= 2 else "Sillar", 12, False, giro=math.pi / 12)
    m.cil(0, 0, zp, R - 0.04, 0.012, "Losas", 12)
    if n == 1:
        for k in range(16):
            a = math.radians(22.5 * k)
            if math.sin(a) < -0.8: continue
            m.saco(1.05 * math.cos(a), 1.05 * math.sin(a), zp, 0.12, (0.72, 0.62, 0.44), 22.5 * k)
    else:
        for k in range(12):
            a = 30 * k + 15
            if n < 4 and k % 2: continue
            with m.en(rot=a): m.caja(R - 0.1, 0, zp, 0.16, 0.36, 0.2 + 0.02 * n, e["muro"], techo="Oro" if n >= 6 else None)
    onagro(m, 0, -0.02, zp, 180 if False else 0, 0.95 + 0.03 * n, fuego=n >= 5, oro=n >= 5)
    for k in range(4 + n):
        a = 0.35 + 0.28 * (k % 5); r = 0.8
        m.esfera(0.78 + 0.18 * (k % 2) - 0.1, 0.45 - 0.2 * (k % 4), zp + 0.1 + 0.16 * (k // 5), 0.11, ("Roca", (0.6, 0.58, 0.55)), 7, 5)
    m.barril(-0.85, 0.5, zp)
    if n >= 2: m.soldado(-0.8, -0.1, zp, 0.55, 60, "lanza")
    if n >= 3: m.estandarte(-0.85, -0.75, zp, 1.2); m.soldado(0.75, -0.55, zp, 0.55, -30, "lanza")
    if n >= 4: m.brasero(0.85, 0.75, zp, 0.34, 0.13)
    if n >= 5: m.estandarte(0.9, -0.85, zp, 1.2)
    if n >= 6:
        m.torno(0, 0, [(R + 0.03, zp * 0.45), (R + 0.04, zp * 0.7)], "Oro", 12, False, giro=math.pi / 12, abajo=False)
        for s in (-1, 1): m.sol(s * 0.55, -R * 0.87 - 0.06, zp * 0.55, 0.06, rot=s * 28) if False else None
    m.escalera(0, -R + 0.02, 0, 0.5, 0.2, zp, "Sillar" if n < 5 else "Marmol", 2)
    # munición y pertrechos en las esquinas del solar
    for k in range(3): m.esfera(-1.12 + 0.2 * (k % 2), -1.1 + 0.16 * (k // 2) + 0.05 * k, Z0 + 0.08, 0.11, ("Roca", (0.6, 0.58, 0.55)), 7, 5)
    m.esfera(-1.02, -1.02, Z0 + 0.25, 0.11, ("Roca", (0.6, 0.58, 0.55)), 7, 5)
    m.barril(1.14, 1.12, Z0); m.caja_madera(-1.12, 1.1, Z0, 0.24, 12); m.cuerda(1.1, -1.1, Z0, 0.13)
    if n >= 4: m.barril(1.16, 0.86, Z0); m.caja_madera(-1.1, 1.12, Z0 + 0.24, 0.18, 30)
    if n >= 6: m.estatua(1.12, -1.12, Z0, 0.4, "Oro", 0.18, True); m.sol(0, -R - 0.2, zp * 0.3, 0.05) if False else None


def escorpion(m, x, y, z, rot=0.0, esc=1.0, oro=False):
    """Escorpión (balista ligera) sobre trípode; dispara a −Y."""
    with m.en(x, y, z, rot, esc):
        for k in range(3):
            a = math.radians(90 + 120 * k); m.barra((0.28 * math.cos(a), 0.28 * math.sin(a), 0), (0, 0, 0.4), 0.06, "Madera")
        m.caja(0, 0, 0.36, 0.14, 0.14, 0.1, "Metal")
        m.caja(0, 0.05, 0.45, 0.13, 1.1, 0.1, "Madera"); m.caja(0, 0.05, 0.55, 0.04, 1.1, 0.02, "Oro" if oro else "Metal", bis=False)
        m.caja(0, -0.38, 0.34, 0.62, 0.1, 0.06, "Madera"); m.caja(0, -0.38, 0.66, 0.62, 0.1, 0.06, "Madera")
        for s in (-1, 1):
            m.caja(s * 0.27, -0.38, 0.4, 0.06, 0.08, 0.26, "Madera", bis=False); m.caja(s * 0.12, -0.38, 0.4, 0.04, 0.08, 0.26, "Madera", bis=False)
            m.cil(s * 0.2, -0.38, 0.38, 0.055, 0.32, ("Paja", CUERDA), 8); m.cil(s * 0.2, -0.38, 0.7, 0.07, 0.05, "Oro" if oro else "Bronce", 8); m.cil(s * 0.2, -0.38, 0.3, 0.07, 0.05, "Oro" if oro else "Bronce", 8)
            m.barra((s * 0.2, -0.38, 0.54), (s * 0.62, -0.18, 0.54), 0.06, "Madera", 0.04)
            m.barra((s * 0.62, -0.18, 0.54), (0, 0.4, 0.58), 0.014, ("Liso", CREMA))
        m.barra((0, 0.4, 0.59), (0, -0.75, 0.59), 0.03, "Madera", seg=5); m.barra((0, -0.75, 0.59), (0, -0.92, 0.59), 0.08, "Metal", 0.0)
        with m.en(0, 0.5, 0.48, 0, ry=90): m.cil(0, 0, -0.2, 0.04, 0.4, "Madera", 6)


def especial(m, n):
    """Torre de escorpiones: el bastión de los virotes de largo alcance."""
    e = est(n + 2)
    m.base(4, "Losas")
    w, h = 2.0 + 0.04 * n, 1.35 + 0.16 * n
    m.caja(0, 0, 0, w + 0.5, w + 0.5, 0.32, "Sillar", r=0.94)
    m.caja(0, 0, 0.3, w + 0.12, w + 0.12, h - 0.3, e["muro"], r=0.95)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.torno(sx * w * 0.5, sy * w * 0.5, [(0.44, 0), (0.4, 0.3), (0.36, h + 0.1)], e["muro"], 12, True)
            m.torno(sx * w * 0.5, sy * w * 0.5, [(0.37, h * 0.55), (0.41, h * 0.57), (0.41, h * 0.57 + 0.08), (0.37, h * 0.6 + 0.06)], "Marmol" if n < 4 else "Oro", 12, False, abajo=False)
            m.torno(sx * w * 0.5, sy * w * 0.5, [(0.36, h), (0.46, h + 0.1), (0.46, h + 0.2)], e["cornisa"], 12, False)
            m.cil(sx * w * 0.5, sy * w * 0.5, h + 0.2, 0.4, 0.012, "Losas", 12); m.almenas_r(sx * w * 0.5, sy * w * 0.5, h + 0.2, 0.46, e["muro"], 7, 0.15)
    m.caja(0, 0, h - 0.06, w + 0.3, w + 0.3, 0.12, e["cornisa"]); m.caja(0, 0, h + 0.06, w, w, 0.012, "Losas", bis=False)
    for s in (-1, 1):
        for k in range(3):
            m.caja(-0.45 + 0.45 * k, s * (w / 2 + 0.09), h + 0.06, 0.24, 0.14, 0.26, e["muro"]); m.caja(s * (w / 2 + 0.09), -0.45 + 0.45 * k, h + 0.06, 0.14, 0.24, 0.26, e["muro"])
    m.puerta(0, -w / 2 - 0.1, 0.3, 0.36, 0.42, marco="Marmol", arco=True); m.escalera(0, -w / 2 - 0.2, 0, 0.6, 0.4, 0.3, "Marmol", 3)
    for r_ in (0, -90):
        with m.en(rot=r_):
            for k in (-1, 1): m.pendon(k * 0.55, -w / 2 - 0.06, h * 0.82, 0.28, 0.62); m.ventana(k * 0.22, -w / 2 - 0.03, h * 0.66, 0.07, 0.26, e["marco"])
            m.sol(0, -w / 2 - 0.05, h * 0.86, 0.11)
    # los escorpiones: 1, 2, 3, 4… y el grande del centro
    zt = h + 0.07
    escorpion(m, 0, 0.0, zt, 0, 1.15 + 0.05 * n, n >= 4)
    esq = [(-0.5, -0.5, 45), (0.5, -0.5, -45), (-0.5, 0.5, 90), (0.5, 0.5, 180)]
    for k in range(min(4, n - 1)):
        sx, sy, r_ = esq[k]; escorpion(m, sx * w, sy * w, h + 0.2, -r_ if False else (45 if sx < 0 else -45) * (1 if sy < 0 else 3), 0.62, n >= 5)
    m.soldado(0.45, 0.45, zt, 0.58, 0, "lanza"); m.soldado(-0.5, 0.35, zt, 0.58, 10, "lanza")
    for k in range(5): m.barra((0.62 + 0.04 * k, -0.1, zt + 0.03 + 0.03 * (k % 2)), (0.6 + 0.04 * k, 0.5, zt + 0.03 + 0.03 * (k % 2)), 0.03, "Madera", seg=5)
    if n >= 3: m.estandarte(-1.68, -1.68, Z0, 1.6); m.estandarte(1.68, -1.68, Z0, 1.6)
    if n >= 4: m.brasero(-0.55, -1.6, Z0, 0.36, 0.13); m.brasero(0.55, -1.6, Z0, 0.36, 0.13)
    if n >= 5: m.estatua(-0.95, -1.62, Z0, 0.5, "Oro", 0.22, True); m.estatua(0.95, -1.62, Z0, 0.5, "Oro", 0.22, True)


# ── murallas: un pilar (en el centro de la casilla) y un lienzo (hacia +X, de pilar a pilar) ──
def muro_aspecto(n, puerto=False):
    if puerto: n += 1
    h = 0.5 + 0.055 * n
    mt = ["", "Ladrillo", "Sillar", "Sillar", "Sillar", "Marmol", "Marmol", "Marmol"][min(n, 7)]
    if puerto: mt = ["", "", ("Roca", (0.55, 0.52, 0.50)), "Sillar", "Sillar", "Sillar", "Marmol"][min(n, 6)]
    return h, mt


def muro_poste(m, n, puerto=False):
    h, mt = muro_aspecto(n, puerto)
    if puerto: n += 1
    w = 0.5
    m.caja(0, 0, 0, w + 0.1, w + 0.1, 0.16, "Sillar" if not puerto else ("Roca", ROCA_NEGRA), r=0.92)
    m.caja(0, 0, 0.1, w, w, h + 0.08, mt, bis=True)
    zc = h + 0.18
    cor = "Sillar" if n < 3 else "Marmol"
    m.caja(0, 0, zc, w + 0.1, w + 0.1, 0.07, cor, bis=False)
    if n == 1:
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * 0.17, sy * 0.17, zc + 0.07, 0.16, 0.16, 0.1, mt, bis=False)
    elif n <= 3:
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * 0.19, sy * 0.19, zc + 0.07, 0.16, 0.16, 0.13, mt, bis=False)
    else:
        m.caja(0, 0, zc + 0.07, w - 0.06, w - 0.06, 0.08, mt, bis=True)
        if n <= 4: m.caja(0, 0, zc + 0.15, 0.3, 0.3, 0.14, "Marmol", r=0.1, bis=False)
        elif n == 5: m.esfera(0, 0, zc + 0.24, 0.13, "Marmol", 8, 5)
        elif n == 6: m.esfera(0, 0, zc + 0.25, 0.14, "Oro", 8, 5)
        else: m.cil(0, 0, zc + 0.15, 0.17, 0.06, ("Liso", NEGRO), 8); m.esfera(0, 0, zc + 0.32, 0.15, "Oro", 8, 5); m.cono(0, 0, zc + 0.45, 0.04, 0.12, "Oro", 5)
    if n >= 4 and not puerto: m.caja(0, 0, h * 0.75, w + 0.03, w + 0.03, 0.05, "Oro" if n >= 6 else "Marmol", bis=False)
    if puerto and n >= 4: m.caja(0, 0, h * 0.7, w + 0.03, w + 0.03, 0.07, ("Estuco", ROJIZO), bis=False)
    if n >= 7:
        for r_ in (0, -90):
            with m.en(rot=r_): m.sol(0, -w / 2 - 0.02, h * 0.45, 0.08)


def muro_tramo(m, n, puerto=False):
    h, mt = muro_aspecto(n, puerto)
    if puerto: n += 1
    L, g = 0.56, 0.34
    m.caja(0.5, 0, 0, L, g + 0.1, 0.13, "Sillar" if not puerto else ("Roca", ROCA_NEGRA), bis=False)
    m.caja(0.5, 0, 0.1, L, g, h - 0.1, mt, bis=False)
    cor = "Sillar" if n < 3 else "Marmol"
    m.caja(0.5, 0, h, L, g + 0.08, 0.05, cor, bis=False)
    if n >= 7: m.caja(0.5, 0, h * 0.72, L, g + 0.02, 0.06, ("Liso", NEGRO), bis=False)
    if n == 6: m.caja(0.5, 0, h * 0.75, L, g + 0.02, 0.04, "Oro", bis=False)
    for s in (-1, 1):
        for k in (-1, 1): m.caja(0.5 + k * 0.14, s * (g / 2 - 0.05), h + 0.05, 0.15, 0.1, 0.13, mt, techo="Oro" if n >= 7 else None, bis=False)


CIUDAD = {
    "mina": (3, 7, mina), "granja": (3, 7, granja), "aserradero": (3, 7, aserradero), "cantera": (3, 6, cantera),
    "almacenOro": (3, 7, almacenOro), "almacenGrano": (3, 7, almacenGrano), "almacen": (3, 7, almacen), "cuartel": (3, 5, cuartel),
    "guarida": (4, 3, guarida), "campamento": (4, 7, campamento), "biblioteca": (4, 1, biblioteca), "laboratorio": (4, 6, laboratorio),
    "alquimia": (4, 5, alquimia), "constructor": (2, 1, constructor), "torre": (3, 7, torre), "catapulta": (3, 6, catapulta),
    "especial": (4, 5, especial), "muro": (1, 7, (muro_poste, muro_tramo)),
}
