# -*- coding: utf-8 -*-
"""
Los edificios de Zahar (Shadraz y su puerto), estilo «persa»: ladrillo rojizo y adobe, cúpulas de azulejo turquesa,
portadas de arco apuntado (iwanes) enmarcadas de azulejo, almenas escalonadas, minaretes, torres de viento, jardines
con canales y cipreses, los altares del fuego de Azhar con sus campanas de bronce y los lamassu de Ashur-Kar.
Púrpura y oro de la corte. (Propuesta, no canon: la arquitectura, el emblema de la llama y cómo crece cada edificio.)
Los llama blender_edificios_imperio.py con --estilo persa.
"""
import math
from civ_comun import *
import civ_comun as C

PURPURA = (0.42, 0.12, 0.35)
ORO_C = (0.88, 0.66, 0.22)
LADRILLO = ("Ladrillo", (0.80, 0.50, 0.36))
ADOBE = ("Estuco", (0.86, 0.66, 0.48))
TURQUESA = ("Azulejo", (0.16, 0.60, 0.62))
COBALTO = ("Azulejo", (0.18, 0.30, 0.64))
SILLAR = ("Sillar", (0.84, 0.64, 0.48))
MADERA = ("Madera", (0.42, 0.27, 0.16))
ROCA = ("Roca", (0.68, 0.45, 0.32))
PIEL_Z = (0.79, 0.59, 0.42)
NEGRO_PELO = (0.12, 0.08, 0.06)
FUEGO_AZHAR = ("Brillo", (1.0, 0.55, 0.15))


class PiezaPersa(PiezaCiv):
    pass


def apuntado(w, hs, seg=5):
    """Contorno (x, z) de un arco apuntado de ancho w que arranca a la altura hs."""
    r = w * 0.8
    cx = -w / 2 + r
    th = math.acos((w / 2 - r) / r)
    izq = [(cx + r * math.cos(math.pi - (math.pi - th) * k / seg), hs + r * math.sin(math.pi - (math.pi - th) * k / seg)) for k in range(seg + 1)]
    der = [(-x, z) for x, z in reversed(izq[:-1])]
    return [(-w / 2, 0.0)] + izq + der + [(w / 2, 0.0)]


class Persa(Kit):
    estilo = "persa"
    piedra, roca, bloque, madera, paja = LADRILLO, ROCA, ("Sillar", (0.86, 0.66, 0.5)), MADERA, ("Paja", (0.85, 0.7, 0.4))
    pavimento = ("Losas", (0.86, 0.72, 0.55))
    tierra = ("Tierra", (0.74, 0.52, 0.34))
    color, acento = PURPURA, ORO_C
    vela, casco_barco, raya_barco = (0.18, 0.56, 0.54), (0.46, 0.30, 0.18), (0.16, 0.6, 0.62)
    agua = (0.25, 0.55, 0.62)

    def est(self, n):
        e = dict(muro=ADOBE, zocalo=LADRILLO, marco=LADRILLO, techo=None, acento=ORO_C, azulejo=None, cupula=TURQUESA, remate=("Metal", (0.62, 0.42, 0.22)))
        if n >= 3: e.update(muro=LADRILLO, zocalo=SILLAR, azulejo=TURQUESA)
        if n >= 5: e.update(marco=TURQUESA, remate="Oro")
        if n >= 7: e.update(azulejo=COBALTO)
        return e

    def suelo(self, m, tam, n, mat=None):
        s = tam / 2 - 0.12
        if mat is None and n >= 3:
            return m.base(tam, self.pavimento, LADRILLO)
        m.suelo(-s, -s, s, s, Z0, mat or self.tierra, 0.5)
        return Z0

    # ── piezas ──
    def arco(self, m, x, y, z, w, hs, rot=0.0, marco=None, fondo=("Liso", HUECO), prof=0.03):
        """Hueco de arco apuntado (oscuro) con su marco, de cara a −Y."""
        with m.en(x, y, z, rot):
            if marco:
                f = [(px * 1.0, pz) for px, pz in apuntado(w + 0.08, hs)]
                m.prisma(f, -prof * 0.6, 0.0, marco)
            m.prisma(apuntado(w, hs), -prof, -prof * 0.6 + 0.004, fondo)

    def portada(self, m, x, y, z, w, h, n, rot=0.0, prof=0.12):
        """Iwan: el gran marco rectangular de azulejo con el arco apuntado hondo."""
        e = self.est(n)
        with m.en(x, y, z, rot):
            m.caja(0, prof / 2, 0, w, prof, h, e["muro"])
            marco = e["azulejo"] or LADRILLO
            m.caja(0, -0.008, h * 0.05, w * 0.94, 0.02, h * 0.9, marco, bis=False)
            m.prisma(apuntado(w * 0.62, h * 0.48), -0.03, -0.012, ("Liso", HUECO))
            m.prisma(apuntado(w * 0.7, h * 0.47), -0.022, -0.016, e["marco"] if n >= 5 else SILLAR)
            m.caja(0, -0.02, h * 0.88, w * 0.94, 0.03, 0.04, ("Oro", (1, 0.77, 0.3)) if n >= 5 else SILLAR, bis=False)
            self.almenas_esc(m, 0, prof / 2, h, w, prof, e["muro"])

    def cupula(self, m, x, y, z, r, n, mat=None, tambor=0.3, remate=True):
        """Cúpula bulbosa sobre su tambor, con el remate."""
        e = self.est(n)
        mat = mat or (("Oro", (1, 0.77, 0.3)) if n >= 7 else e["cupula"])
        zt = z + r * tambor
        m.torno(x, y, [(r * 1.04, z), (r * 1.04, zt), (r * 1.1, zt), (r * 1.1, zt + r * 0.06)], e["muro"] if n < 3 else e["zocalo"], 16, True)
        for k in range(8):
            a = 360 * (k + 0.5) / 8
            with m.en(x, y, z + r * tambor * 0.15, a): m.caja(r * 1.03, 0, 0, 0.02, r * 0.18, r * tambor * 0.6, ("Liso", HUECO), bis=False)
        z1 = zt + r * 0.06
        per = [(r, z1), (r * 1.1, z1 + r * 0.35), (r * 1.06, z1 + r * 0.62), (r * 0.82, z1 + r * 0.95), (r * 0.45, z1 + r * 1.25), (r * 0.12, z1 + r * 1.45), (0.0, z1 + r * 1.52)]
        m.torno(x, y, per, mat, 16, True, abajo=False)
        if remate:
            m.esfera(x, y, z1 + r * 1.52, max(0.03, r * 0.1), e["remate"], 6, 4)
            m.cono(x, y, z1 + r * 1.55, max(0.015, r * 0.04), r * 0.4, e["remate"], 5)
        return z1 + r * 1.52

    def almenas_esc(self, m, x, y, z, w, d, mat, alto=0.12, sep=0.22):
        """Pretil con almenas escalonadas (de dientes en escalera)."""
        t = 0.08
        for s in (-1, 1):
            m.caja(x, y + s * (d / 2 - t / 2), z, w, t, 0.05, mat, bis=False)
            m.caja(x + s * (w / 2 - t / 2), y, z, t, max(0.01, d - 2 * t), 0.05, mat, bis=False)
        def diente(px, py, rot):
            with m.en(px, py, z + 0.05, rot):
                m.caja(0, 0, 0, 0.13, t, alto * 0.5, mat, bis=False); m.caja(0, 0, alto * 0.5, 0.08, t, alto * 0.3, mat, bis=False); m.caja(0, 0, alto * 0.8, 0.035, t, alto * 0.2, mat, bis=False)
        nx, ny = max(2, round(w / sep)), max(2, round(d / sep))
        for s in (-1, 1):
            for k in range(nx): diente(x - w / 2 + 0.07 + (w - 0.14) * k / (nx - 1), y + s * (d / 2 - t / 2), 0)
            for k in range(1, ny - 1): diente(x + s * (w / 2 - t / 2), y - d / 2 + 0.07 + (d - 0.14) * k / (ny - 1), 90)

    def badgir(self, m, x, y, z, h, n):
        """Torre de viento."""
        e = self.est(n)
        m.caja(x, y, z, 0.24, 0.24, h, e["muro"])
        for r_ in (0, 90, 180, 270):
            with m.en(x, y, 0, r_):
                for k in (-1, 1): m.caja(k * 0.055, -0.121, z + h - 0.3, 0.035, 0.01, 0.24, ("Liso", HUECO), bis=False)
        m.caja(x, y, z + h, 0.28, 0.28, 0.04, e["zocalo"], bis=False)

    def casa(self, m, x, y, w, d, h, n, rot=0.0, eje="x", puerta=True, ventanas=True, techo=None):
        e = self.est(n)
        with m.en(x, y, 0, rot):
            m.caja(0, 0, 0, w + 0.06, d + 0.06, Z0 + 0.1, e["zocalo"], bis=False)
            m.caja(0, 0, Z0 + 0.1, w, d, h - 0.1, e["muro"], bis=True)
            if e["azulejo"]: m.caja(0, 0, Z0 + h - 0.13, w + 0.012, d + 0.012, 0.06, e["azulejo"], bis=False)
            m.caja(0, 0, Z0 + h, w + 0.05, d + 0.05, 0.035, e["zocalo"], bis=False)
            self.almenas_esc(m, 0, 0, Z0 + h + 0.035, w + 0.05, d + 0.05, e["muro"])
            top = Z0 + h + 0.2
            if puerta:
                pw = min(0.24, w * 0.32)
                self.arco(m, 0, -d / 2 - 0.004, Z0 + 0.1, pw, min(0.24, h * 0.42), marco=e["marco"] if n >= 3 else SILLAR)
            if ventanas and w > 0.7:
                for s in (-1, 1): self.arco(m, s * w * 0.3, -d / 2 - 0.004, Z0 + h * 0.45, 0.08, 0.1, marco=SILLAR, fondo=("Madera", (0.3, 0.2, 0.12)))
            if n >= 3 and w * d >= 0.7:
                r = min(w, d) * 0.3
                top = self.cupula(m, w * 0.12 if eje == "x" else 0.0, d * 0.05, Z0 + h + 0.035, r, n)
            if n >= 4 and w * d >= 0.9:
                self.badgir(m, -w / 2 + 0.17, d / 2 - 0.17, Z0 + h + 0.035, 0.42, n)
        return top

    def cobertizo(self, m, x0, y0, x1, y1, h, n, eje="x"):
        """Pórtico de bazar: pilares de ladrillo, techo plano de vigas y toldo a rayas."""
        e = self.est(n)
        for xx in (x0, x1):
            for yy in (y0, y1): m.caja(xx, yy, Z0, 0.12, 0.12, h, e["zocalo"])
        m.caja((x0 + x1) / 2, (y0 + y1) / 2, Z0 + h, x1 - x0 + 0.16, y1 - y0 + 0.16, 0.06, MADERA)
        for k in range(max(2, round((x1 - x0) / 0.25))):
            xx = x0 + (x1 - x0) * (k + 0.5) / max(2, round((x1 - x0) / 0.25))
            m.caja(xx, (y0 + y1) / 2, Z0 + h + 0.06, 0.05, y1 - y0 + 0.16, 0.04, MADERA, bis=False)
        m.toldo((x0 + x1) / 2, y0 - 0.06, Z0 + h - 0.02, x1 - x0 + 0.1, 0.25, 0.1, (0.16, 0.5, 0.5), CREMA, max(4, round((x1 - x0) / 0.18)), postes=False)

    def torre(self, m, x, y, w, h, n):
        """Minarete de arqueros: esbelto, de ladrillo con bandas de azulejo y el balcón arriba."""
        e = self.est(n)
        r = w * 0.36
        if n <= 2:
            m.caja(x, y, 0, w * 0.82, w * 0.82, h, e["muro"], r=0.9)
            m.caja(x, y, h, w * 0.9, w * 0.9, 0.05, LADRILLO, bis=False)
            self.almenas_esc(m, x, y, h + 0.05, w * 0.9, w * 0.9, e["muro"])
            for r_ in (0, 90):
                with m.en(x, y, 0, r_): self.arco(m, 0, -w * 0.38, h * 0.6, 0.07, 0.12, marco=SILLAR)
            return h + 0.05
        m.caja(x, y, 0, w * 0.9, w * 0.9, 0.35, SILLAR)
        m.cil(x, y, 0.35, r * 1.2, h * 0.3, e["muro"], 16)
        m.cil(x, y, 0.35 + h * 0.3, r, h * 0.7 - 0.35, e["muro"], 16, r2=r * 0.92)
        for k in range(2 + (n >= 5)):
            zz = 0.35 + h * (0.3 + 0.22 * k)
            m.torno(x, y, [(r * 1.03 - 0.02 * k, zz), (r * 1.03 - 0.02 * k, zz + 0.1)], e["azulejo"], 16, False, abajo=False)
        # balcón con su cornisa en voladizo
        zb = h - 0.1
        m.torno(x, y, [(r * 0.92, zb - 0.25), (r * 1.25, zb - 0.1), (r * 1.55, zb), (r * 1.55, zb + 0.06)], e["zocalo"], 16, True)
        m.cil(x, y, zb + 0.06, r * 1.55, 0.02, self.pavimento, 16)
        m.torno(x, y, [(r * 1.55, zb + 0.06), (r * 1.55, zb + 0.22), (r * 1.47, zb + 0.22), (r * 1.47, zb + 0.06), (r * 1.55, zb + 0.06)], e["azulejo"] or LADRILLO, 18, False, abajo=False)
        if n >= 5:
            for k in range(6):
                a = 2 * math.pi * (k + 0.5) / 6
                m.cil(x + r * 0.95 * math.cos(a), y + r * 0.95 * math.sin(a), zb + 0.06, 0.03, 0.55, e["zocalo"], 6)
            self.cupula(m, x, y, zb + 0.61, r * 1.05, n, tambor=0.08)
        return zb + 0.08

    def emblema(self, m, x, y, z, r, rot=0.0, mat=("Oro", (1.0, 0.77, 0.3))):
        """La llama de Azhar, de cara a −Y."""
        with m.en(x, y, z, rot):
            m.prisma([(-r * 0.5, -r * 0.6), (r * 0.5, -r * 0.6), (r * 0.62, -r * 0.1), (r * 0.3, r * 0.35), (r * 0.12, r * 0.05), (0.0, r * 1.0), (-r * 0.12, r * 0.05), (-r * 0.3, r * 0.35), (-r * 0.62, -r * 0.1)], -0.02, -0.006, mat)
            m.caja(0, -0.013, -r * 0.82, r * 1.1, 0.014, r * 0.16, mat, bis=False)

    def estandarte(self, m, x, y, z, h, rot=0.0):
        """El derafsh: paño púrpura colgado de un travesaño, con la llama de oro y las borlas, y el asta rematada en oro."""
        with m.en(x, y, z, rot):
            m.caja(0, 0, 0, 0.14, 0.14, 0.08, SILLAR)
            m.cil(0, 0, 0.06, 0.022, h, MADERA, 6)
            m.caja(0, -0.03, h - 0.08, 0.42, 0.025, 0.025, "Oro", bis=False)
            w, l = 0.36, h * 0.38
            zt = h - 0.09
            m.prisma([(-w / 2, zt - l), (w / 2, zt - l), (w / 2, zt), (-w / 2, zt)], -0.045, -0.03, ("Tela", PURPURA))
            m.prisma([(-w / 2, zt - l), (w / 2, zt - l), (w / 2, zt - l + 0.04), (-w / 2, zt - l + 0.04)], -0.048, -0.044, ("Tela", ORO_C))
            for k in range(4): m.esfera(-w / 2 + w * (k + 0.5) / 4, -0.04, zt - l - 0.04, 0.02, ("Tela", ORO_C), 5, 3)
            self.emblema(m, 0, -0.048, zt - l * 0.48, w * 0.22)
            m.esfera(0, 0, h + 0.03, 0.04, "Oro", 6, 4)
            self.emblema(m, 0, 0.0, h + 0.12, 0.07, 0)

    def pendon(self, m, x, y, z, w, l, rot=0.0):
        with m.en(x, y, z, rot):
            m.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, "Oro", bis=False)
            m.prisma([(-w / 2, -l), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", PURPURA))
            m.prisma([(-w / 2, -l), (w / 2, -l), (w / 2, -l + 0.035), (-w / 2, -l + 0.035)], -0.034, -0.03, ("Tela", ORO_C))
            self.emblema(m, 0, -0.035, -l * 0.5, w * 0.24)

    def guerrero(self, m, x, y, z, h=0.55, rot=0.0, arma="lanza"):
        if m.guardia(x, y, z, h, rot, arma): return
        figura(m, x, y, z, h, rot, PURPURA, ORO_C, PIEL_Z, casco="tiara", arma=arma, escudo="oblongo" if arma == "lanza" else None, pelo=NEGRO_PELO)

    def sabio(self, m, x, y, z, h=0.55, rot=0.0):
        tunica(m, x, y, z, h, rot, (0.74, 0.22, 0.12), PIEL_Z, capucha=False, baston=True, barba=(0.9, 0.9, 0.88))
        with m.en(x, y, z, rot, esc=h / 0.6): m.cil(0, 0.0, 0.52, 0.06, 0.08, ("Tela", (0.92, 0.9, 0.85)), 8)

    def obrero(self, m, x, y, z, rot=0.0):
        figura(m, x, y, z, 0.5, rot, (0.82, 0.70, 0.50), (0.55, 0.38, 0.25), PIEL_Z, casco="gorro", arma=None, pelo=NEGRO_PELO)

    def arbol(self, m, x, y, z, h=0.8):
        if (round(x * 7 + y * 3) % 2) == 0: m.cipres(x, y, z, h * 1.15, 0.13)
        else: granado(m, x, y, z, h * 0.8, h * 0.28)

    def lamassu(self, m, x, y, z, h=0.45, rot=0.0, mat=None, pedestal=True):
        """Toro alado con cabeza de hombre barbado y tiara (el guardián de las puertas de Ashur-Kar). Mira a −Y."""
        mt = mat or ("Sillar", (0.88, 0.8, 0.66))
        with m.en(x, y, z, rot, esc=h / 0.45):
            if pedestal: m.caja(0, 0, 0, 0.2, 0.42, 0.06, SILLAR)
            zb = 0.06 if pedestal else 0
            for sy in (-0.13, 0.13):
                for sx in (-0.05, 0.05): m.caja(sx, sy, zb, 0.04, 0.05, 0.13, mt, bis=False)
            m.caja(0, 0, zb + 0.13, 0.14, 0.34, 0.12, mt, r=0.95)
            for s in (-1, 1):
                m.prisma([(-0.17, zb + 0.18), (0.15, zb + 0.2), (0.17, zb + 0.4), (-0.12, zb + 0.32)], s * 0.071, s * 0.071 + s * 0.012, mt) if False else None
                with m.en(s * 0.072, 0, 0, 90):
                    m.prisma([(-0.15, zb + 0.18), (0.16, zb + 0.22), (0.17, zb + 0.42), (-0.08, zb + 0.3)], -0.008, 0.008, mt)
            m.caja(0, -0.19, zb + 0.18, 0.09, 0.08, 0.12, mt, bis=False)
            m.caja(0, -0.22, zb + 0.13, 0.07, 0.03, 0.1, ("Sillar", oscuro(mt[1] if isinstance(mt, tuple) else (0.8, 0.7, 0.55), 0.8)) if isinstance(mt, tuple) else mt, bis=False)
            m.cil(0, -0.19, zb + 0.3, 0.045, 0.07, mt, 8)

    def adorno(self, m, x, y, z, n, rot=0.0):
        self.lamassu(m, x, y, z, 0.42 + 0.02 * n, rot, ("Oro", (1, 0.77, 0.3)) if n >= 7 else None)

    def farol(self, m, x, y, z, h=0.6): m.farol(x, y, z, h)

    def brasero(self, m, x, y, z, h=0.3, r=0.1):
        """Altar del fuego: pedestal escalonado con su cuenco."""
        m.caja(x, y, z, r * 2.4, r * 2.4, h * 0.2, SILLAR, bis=False)
        m.caja(x, y, z + h * 0.2, r * 1.5, r * 1.5, h * 0.5, SILLAR, bis=False)
        m.torno(x, y, [(r * 0.6, z + h * 0.7), (r * 1.15, z + h * 0.95), (r * 1.1, z + h)], ("Metal", (0.62, 0.42, 0.22)), 8, True)
        m.llama(x, y, z + h * 0.95, r * 0.85)

    def tienda(self, m, x, y, z, w, d, h, rot=0.0, jefe=False):
        """Pabellón redondo de seda a franjas, con remate."""
        r = min(w, d) * 0.52
        col = PURPURA if jefe else (0.86, 0.80, 0.66)
        with m.en(x, y, z, rot):
            for k in range(8):
                m.torno(0, 0, [(r, 0), (r, h * 0.55)], ("Lona", col if k % 2 == 0 else ((0.16, 0.5, 0.5) if jefe else (0.72, 0.36, 0.24))), 2, False, abajo=False, arco=(45 * k, 45 * k + 45))
            m.torno(0, 0, [(r + 0.04, h * 0.52), (r * 0.55, h * 0.8), (0.0, h)], ("Lona", col), 12, True)
            m.cil(0, 0, h - 0.02, 0.012, 0.12, "Oro", 5); m.esfera(0, 0, h + 0.1, 0.025, "Oro", 5, 3)
            m.prisma([(-r * 0.25, 0), (r * 0.25, 0), (0, h * 0.45)], -r - 0.012, -r + 0.02, ("Liso", HUECO))

    def cerca(self, m, a, b, n, h=0.3):
        a, b = Vector(a), Vector(b); d = b - a; c = (a + b) / 2
        rot = math.degrees(math.atan2(d.y, d.x))
        e = self.est(n)
        with m.en(c.x, c.y, 0, rot):
            m.caja(0, 0, 0, d.length, 0.14, h, e["muro"])
            if e["azulejo"]: m.caja(0, 0, h * 0.62, d.length + 0.01, 0.15, 0.05, e["azulejo"], bis=False)
            self.almenas_esc(m, 0, 0, h, d.length, 0.14, e["muro"], 0.1, 0.2)

    def silo(self, m, x, y, r, h, n):
        """Silo de adobe con cúpula."""
        e = self.est(min(n, 2))
        m.cil(x, y, Z0, r * 1.05, 0.08, LADRILLO, 14)
        m.cil(x, y, Z0 + 0.08, r, h * 0.55, ADOBE, 14)
        m.torno(x, y, [(r, Z0 + 0.08 + h * 0.55), (r * 0.95, Z0 + 0.08 + h * 0.7), (r * 0.6, Z0 + 0.08 + h * 0.95), (r * 0.15, Z0 + 0.08 + h * 1.05), (0.0, Z0 + 0.1 + h * 1.05)], ADOBE, 14, True, abajo=False)
        m.cil(x, y, Z0 + 0.08 + h * 1.05, 0.04, 0.06, LADRILLO, 6)
        if n >= 4: m.torno(x, y, [(r * 1.01, Z0 + 0.08 + h * 0.4), (r * 1.01, Z0 + 0.08 + h * 0.46)], TURQUESA, 14, False, abajo=False)
        self.arco(m, x, y - r - 0.003, Z0 + 0.08, 0.1, 0.12, marco=LADRILLO, fondo=("Madera", (0.3, 0.2, 0.12)))
        return Z0 + 0.16 + h * 1.05

    def maquina(self, m, x, y, z, rot=0.0, esc=1.0, n=1):
        """Trabuco de contrapeso: el caballete alto, el brazo, la caja de piedras y la honda."""
        with m.en(x, y, z, rot, esc=esc):
            for s in (-1, 1):
                m.caja(s * 0.25, 0, 0, 0.09, 1.0, 0.09, MADERA)
                m.barra((s * 0.25, -0.4, 0.08), (s * 0.22, 0.0, 0.95), 0.07, MADERA)
                m.barra((s * 0.25, 0.4, 0.08), (s * 0.22, 0.0, 0.95), 0.07, MADERA)
            for yy in (-0.45, 0.45): m.caja(0, yy, 0, 0.6, 0.09, 0.09, MADERA)
            m.barra((-0.28, 0, 0.95), (0.28, 0, 0.95), 0.06, MADERA)
            m.barra((0, 0.3, 0.62), (0, -0.55, 1.45), 0.06, MADERA, 0.04)
            m.caja(0, 0.33, 0.32, 0.26, 0.22, 0.24, MADERA)
            for k in range(3): m.esfera(-0.06 + 0.06 * k, 0.33, 0.58, 0.05, ROCA, 5, 3)
            m.barra((0, -0.55, 1.45), (0.0, -0.5, 1.05), 0.012, ("Paja", CUERDA)); m.esfera(0, -0.5, 1.02, 0.07, ROCA, 6, 4)
            if n >= 4:
                for s in (-1, 1): m.caja(s * 0.25, 0, 0.09, 0.1, 0.92, 0.02, ("Metal", (0.62, 0.42, 0.22)), bis=False)
                self.emblema(m, 0, 0.21, 0.42, 0.07)

    def cultivo(self, m, x0, y0, x1, y1, n):
        """Huerto de regadío: bancales entre acequias, con granados."""
        filas = 3
        for k in range(filas):
            ya = y0 + (y1 - y0) * k / filas; yb = y0 + (y1 - y0) * (k + 1) / filas
            cultivo(m, x0, ya + 0.03, x1 - 0.35, yb - 0.08, (0.95, 0.80, 0.42), 0.13, surcos=True)
            m.suelo(x0, yb - 0.07, x1, yb - 0.01, Z0 + 0.02, ("Agua", self.agua), 0.3)
        for k in range(2): granado(m, x1 - 0.2, y0 + 0.25 + 0.42 * k, Z0, 0.55, 0.15)

    def animales(self, m, x0, y0, x1, y1, n):
        camello(m, (x0 + x1) / 2, (y0 + y1) / 2, Z0, 30)
        for k in range(1 + n // 3): oveja(m, x0 + 0.2 + 0.25 * k, y0 + 0.2, Z0, 60 * k, (0.55, 0.42, 0.3))

    def barco(self, m, x, y, z, largo, rot=0.0, n=3, forro=1.0, vela=True, cuadernas=False):
        """Galera de Zahar con vela latina."""
        m.casco(x, y, z, largo, largo * 0.34, largo * 0.2, rot=rot, forro=forro, cuadernas=cuadernas, cubierta=forro >= 1, tinte=self.casco_barco, raya=(0.16, 0.6, 0.62) if n >= 3 else None, n=10, espolon=n >= 4)
        if forro < 1: return
        with m.en(x, y, z, rot):
            if n >= 3: self.emblema(m, 0, largo * 0.52, largo * 0.38, largo * 0.06, 180)
            if vela:
                hm = largo * 0.7
                m.cil(0, -largo * 0.08, largo * 0.15, 0.03, hm, MADERA, 7)
                a, b = (0, largo * 0.35, largo * 0.32), (0, -largo * 0.55, largo * 0.15 + hm * 1.05)
                m.barra(a, b, 0.03, MADERA)
                m.prisma_x([(a[1], a[2]), (b[1], b[2]), (largo * 0.3, largo * 0.4)], 0.012, ("Tela", self.vela))


def camello(m, x, y, z, rot=0.0):
    piel = ("Liso", (0.72, 0.56, 0.36))
    with m.en(x, y, z, rot):
        for sx in (-1, 1):
            for sy in (-1, 1): m.barra((sx * 0.05, sy * 0.1, 0), (sx * 0.05, sy * 0.1, 0.2), 0.03, piel)
        m.esfera(0, 0, 0.24, 0.12, piel, 8, 5, sz=0.6)
        m.esfera(0, 0.02, 0.3, 0.07, piel, 7, 4, sz=1.0)
        m.barra((0, -0.11, 0.24), (0, -0.2, 0.38), 0.05, piel, 0.04)
        m.caja(0, -0.24, 0.36, 0.05, 0.1, 0.05, piel, bis=False)
        m.caja(0, 0.0, 0.25, 0.16, 0.18, 0.02, ("Tela", PURPURA), bis=False)


K = Persa()


# ───────────────────────── edificios propios de Zahar ─────────────────────────

def columnas(m, x0, y0, x1, y1, nx, ny, z, h, n, r=0.055):
    """Bosque de columnas esbeltas con capitel de toros (simplificado)."""
    for i in range(nx):
        for j in range(ny):
            x = x0 + (x1 - x0) * i / max(1, nx - 1); y = y0 + (y1 - y0) * j / max(1, ny - 1)
            m.torno(x, y, [(r * 1.6, z), (r * 1.6, z + 0.05), (r, z + 0.09), (r * 0.9, z + h - 0.12)], SILLAR, 8, True)
            m.caja(x, y, z + h - 0.12, r * 2.0, r * 2.0, 0.06, SILLAR if n < 5 else ("Oro", (1, 0.77, 0.3)), bis=False)
            m.caja(x, y, z + h - 0.06, r * 4.0, r * 1.8, 0.06, SILLAR, bis=False)
            for s in (-1, 1): m.esfera(x + s * r * 1.8, y, z + h - 0.04, r * 0.75, SILLAR, 6, 4)


def centro(m, n):
    """Palacio del rey de reyes: la terraza con la escalinata doble, la sala de columnas, el gran iwan y la cúpula de turquesa."""
    s = 3.86
    m.suelo(-s, -s, s, s, Z0, ("Losas", (0.84, 0.70, 0.52)), 0.8)
    e = K.est(max(3, n))
    # jardines con canales a los lados del frente
    for sx in (-1, 1):
        m.suelo(sx * 2.35 - 1.0, -3.6, sx * 2.35 + 1.0, -2.1, Z0 + 0.005, ("Hierba", (0.45, 0.55, 0.3)), 0.5)
        m.suelo(sx * 2.35 - 0.07, -3.55, sx * 2.35 + 0.07, -2.15, Z0 + 0.012, ("Agua", K.agua), 0.3)
        for k in range(3): m.cipres(sx * 2.35 + 0.35, -3.35 + 0.55 * k, Z0, 0.9 + 0.05 * n, 0.14); m.cipres(sx * 2.35 - 0.35, -3.35 + 0.55 * k, Z0, 0.9 + 0.05 * n, 0.14)
        if n >= 4: m.fuente(sx * 2.35, -2.85, Z0, 0.22)
    # la terraza
    zt = 0.42 + 0.04 * n
    m.caja(0, 0.55, 0, 6.6, 5.0, zt, SILLAR)
    m.caja(0, 0.55, zt - 0.06, 6.68, 5.08, 0.06, LADRILLO if n < 5 else TURQUESA, bis=False)
    for sx in (-1, 1):      # escalinata doble
        with m.en(sx * 0.95, -1.95, 0, 0): m.escalera(0, 0, 0.0, 0.85, 0.75, zt, SILLAR, 6)
    if n >= 3:
        for k in range(5): m.caja(-2.6 + 1.3 * k, -1.96, zt * 0.3, 0.42, 0.02, zt * 0.45, ("Sillar", (0.74, 0.56, 0.42)), bis=False)      # relieves
    K.almenas_esc(m, 0, 0.55, zt, 6.6, 5.0, SILLAR, 0.1, 0.3) if False else None
    with m.en(0, 0, zt - Z0):
        # la sala de columnas (apadana)
        nx = 4 + (n >= 3) + (n >= 5)
        W, D = 3.2 + 0.25 * (n >= 3), 2.3
        hc = 1.25 + 0.1 * n
        yc = 0.35
        columnas(m, -W / 2, yc - D / 2, W / 2, yc + D / 2, nx, 4, Z0, hc, n)
        m.caja(0, yc, Z0 + hc, W + 0.4, D + 0.4, 0.12, MADERA)
        m.caja(0, yc, Z0 + hc + 0.12, W + 0.46, D + 0.46, 0.08, e["zocalo"], bis=False)
        if n >= 3: m.caja(0, yc, Z0 + hc + 0.03, W + 0.42, D + 0.42, 0.06, e["azulejo"], bis=False)
        K.almenas_esc(m, 0, yc, Z0 + hc + 0.2, W + 0.46, D + 0.46, e["muro"], 0.14, 0.26)
        # muro y gran iwan detrás de la sala
        hw = hc + 0.45
        m.caja(0, yc + D / 2 + 0.55, Z0, W + 1.2, 0.7, hw, e["muro"])
        K.almenas_esc(m, 0, yc + D / 2 + 0.55, Z0 + hw, W + 1.2, 0.7, e["muro"], 0.14, 0.26)
        hi = hw + 0.7 + 0.08 * n
        K.portada(m, 0, yc + D / 2 + 0.08, Z0, 1.6, hi, max(n, 3), prof=0.3)
        # la cúpula
        rc = 0.85 + 0.06 * n
        zc = Z0 + hw + 0.05
        m.cil(0, yc + D / 2 + 1.1, Z0, rc * 1.1, hw + 0.05, e["muro"], 18)
        top = K.cupula(m, 0, yc + D / 2 + 1.1, zc, rc, max(n, 3), tambor=0.35)
        # alas
        for sx in (-1, 1):
            K.casa(m, sx * 2.55, yc + 0.4, 1.0, 1.5, 0.9 + 0.06 * n, max(n, 2))
        # minaretes
        if n >= 4:
            for sx in (-1, 1): K.torre(m, sx * 2.55, yc + D / 2 + 1.2, 0.7, 2.4 + 0.3 * n, max(n, 5))
        if n >= 6:
            for sx in (-1, 1): K.torre(m, sx * 1.85, yc + D / 2 + 1.55, 0.6, 2.0 + 0.25 * n, n)
        # lamassu en la puerta de la terraza
        for sx in (-1, 1):
            K.lamassu(m, sx * 0.45, -1.15, Z0, 0.55 + 0.03 * n, 0, ("Oro", (1, 0.77, 0.3)) if n >= 7 else None)
        if n >= 2:
            for sx in (-1, 1): K.brasero(m, sx * 1.35, -1.25, Z0, 0.4, 0.13)
        if n >= 3:
            for sx in (-1, 1): K.pendon(m, sx * 0.55, yc + D / 2 + 0.06, Z0 + hi * 0.8, 0.3, 0.6)
        if n >= 5:
            for sx in (-1, 1): K.lamassu(m, sx * 1.65, -1.15, Z0, 0.5, 0)
    for sx in (-1, 1): K.estandarte(m, sx * 1.65, -3.5, Z0, 1.6 + 0.06 * n)
    if n >= 3: K.guerrero(m, -0.25, -3.1, Z0, 0.55, 0, "lanza"); K.guerrero(m, 0.25, -3.1, Z0, 0.55, 0, "lanza")
    if n >= 5: K.sabio(m, 0.35, -1.05 + zt - Z0 + 0.0, zt, 0.55, 0) if False else K.guerrero(m, -0.25, -2.6, Z0, 0.55, 0, "lanza")


def almacenOro(m, n):
    """Tesoro real: la cámara cuadrada de ladrillo con su cúpula y la portada, guardada por los Inmortales."""
    K.suelo(m, 3, n)
    e = K.est(n)
    w = 1.4 + 0.03 * n
    h = 0.6 + 0.07 * n
    m.caja(0, 0.3, 0, w + 0.14, w + 0.14, Z0 + 0.12, e["zocalo"])
    m.caja(0, 0.3, Z0 + 0.12, w, w, h, e["muro"])
    if e["azulejo"]: m.caja(0, 0.3, Z0 + 0.12 + h - 0.14, w + 0.012, w + 0.012, 0.07, e["azulejo"], bis=False)
    zc = Z0 + 0.12 + h
    m.caja(0, 0.3, zc, w + 0.05, w + 0.05, 0.04, e["zocalo"], bis=False)
    K.almenas_esc(m, 0, 0.3, zc + 0.04, w + 0.05, w + 0.05, e["muro"])
    if n <= 2:
        m.torno(0, 0.3, [(w * 0.4, zc + 0.04), (w * 0.36, zc + 0.2), (w * 0.22, zc + 0.4), (0.0, zc + 0.48)], ADOBE, 14, True)
    else:
        K.cupula(m, 0, 0.3, zc + 0.04, w * 0.34, n, ("Oro", (1, 0.77, 0.3)) if n >= 6 else None)
    K.portada(m, 0, 0.3 - w / 2 - 0.02, Z0 + 0.12, 0.62, h + 0.25, n, prof=0.1)
    m.caja(0, 0.3 - w / 2 - 0.05, Z0 + 0.12, 0.24, 0.02, 0.3, ("Madera", (0.36, 0.22, 0.12)), bis=False)
    for zz in (0.08, 0.22): m.caja(0, 0.3 - w / 2 - 0.065, Z0 + 0.12 + zz, 0.26, 0.012, 0.025, "Oro", bis=False)
    m.cofre(-0.95, -0.95, Z0, 0.36, 20); m.monedas(0.85, -0.95, Z0, 0.14 + 0.025 * n, 0.1 + 0.03 * n, 4 + n)
    if n >= 2: m.cofre(1.05, -0.45, Z0, 0.32, -40)
    if n >= 3: K.guerrero(m, -0.5, -0.75, Z0, 0.5, 0, "lanza")
    if n >= 4: K.guerrero(m, 0.5, -0.75, Z0, 0.5, 0, "lanza"); K.estandarte(m, -1.15, 1.15, Z0, 1.3)
    if n >= 5: K.estandarte(m, 1.15, 1.15, Z0, 1.3); m.cofre(-1.1, -0.45, Z0, 0.32, 55, False)
    if n >= 6: K.brasero(m, -1.15, -1.15, Z0); K.brasero(m, 1.15, -1.15, Z0)
    if n >= 7: K.adorno(m, -1.1, 0.0, Z0, 7, -90); K.adorno(m, 1.1, 0.0, Z0, 7, 90)


def cuartel(m, n):
    """Patio de los Inmortales: el patio de armas rodeado de arcadas, con su portada."""
    n2 = {1: 1, 2: 2, 3: 4, 4: 5, 5: 7}[n]
    e = K.est(n2)
    K.suelo(m, 3, n2)
    s = 1.18
    hm = 0.45 + 0.05 * n
    # arcada del fondo y de los lados
    for (x, y, w, d, rot) in ((0, s - 0.22, 2 * s, 0.44, 0), (-s + 0.22, -0.1, 0.44, 2 * s - 0.6, 90), (s - 0.22, -0.1, 0.44, 2 * s - 0.6, -90)):
        m.caja(x, y, Z0, w, d, hm, e["muro"])
        K.almenas_esc(m, x, y, Z0 + hm, w, d, e["muro"], 0.1, 0.22)
        L = max(w, d)
        k = max(2, round(L / 0.42))
        with m.en(x, y, 0, rot):
            for i in range(k):
                xx = -L / 2 + L * (i + 0.5) / k
                K.arco(m, xx, -0.225, Z0 + 0.02, 0.22, hm * 0.42, marco=e["marco"] if n2 >= 3 else None)
    # muro delantero con la portada
    for sx in (-1, 1): m.caja(sx * 0.78, -s + 0.07, Z0, 0.75, 0.14, hm * 0.85, e["muro"]); K.almenas_esc(m, sx * 0.78, -s + 0.07, Z0 + hm * 0.85, 0.75, 0.14, e["muro"], 0.1, 0.2)
    K.portada(m, 0, -s + 0.02, Z0, 0.7, hm + 0.35, n2, prof=0.18)
    # el patio
    for k in range(2 + n // 2): K.guerrero(m, -0.45 + 0.3 * (k % 4), -0.15 + 0.32 * (k // 4), Z0, 0.5, 0, "lanza")
    m.maniqui(0.55, -0.5, Z0, 0.5)
    for k in range(3 + n): m.lanza(0.35 + 0.08 * k, 0.6, Z0, 0.6, rx=-10)
    if n >= 2: K.estandarte(m, 0.0, 0.55, Z0, 1.3)
    if n >= 3:
        for sx in (-1, 1): K.torre(m, sx * (s - 0.1), s - 0.1, 0.4, 1.3 + 0.1 * n, 3)
    if n >= 4: K.brasero(m, -0.6, -0.7, Z0); K.brasero(m, 0.6, -0.75, Z0)
    if n >= 5: K.cupula(m, 0, s - 0.22, Z0 + hm + 0.05, 0.3, 7)


def guarida(m, n):
    """Casa de las fieras: el recinto de las bestias de la corte, con jaulas en arcada, el estanque y el pabellón."""
    e = K.est({1: 3, 2: 5, 3: 7}[n])
    K.suelo(m, 4, 5)
    s = 1.75
    hm = 0.62 + 0.12 * n
    for (x, y, w, d, rot) in ((0, s - 0.25, 2 * s, 0.5, 0), (-s + 0.25, 0.05, 0.5, 2 * s - 0.9, 90), (s - 0.25, 0.05, 0.5, 2 * s - 0.9, -90)):
        m.caja(x, y, Z0, w, d, hm, e["muro"])
        m.caja(x, y, Z0 + hm - 0.12, w + 0.01, d + 0.01, 0.06, e["azulejo"], bis=False)
        K.almenas_esc(m, x, y, Z0 + hm, w, d, e["muro"], 0.12, 0.24)
        L = max(w, d); k = max(2, round(L / 0.55))
        with m.en(x, y, 0, rot):
            for i in range(k):
                xx = -L / 2 + L * (i + 0.5) / k
                K.arco(m, xx, -0.255, Z0 + 0.02, 0.34, hm * 0.42, marco=e["marco"])
                for j in range(5): m.caja(xx - 0.12 + 0.06 * j, -0.27, Z0, 0.02, 0.02, hm * 0.55, "Metal", bis=False)
    # portada al frente, abierta
    for sx in (-1, 1):
        m.caja(sx * 1.2, -s + 0.1, Z0, 1.0, 0.2, hm * 0.8, e["muro"]); K.almenas_esc(m, sx * 1.2, -s + 0.1, Z0 + hm * 0.8, 1.0, 0.2, e["muro"], 0.1, 0.22)
        K.lamassu(m, sx * 0.5, -s + 0.15, Z0, 0.5 + 0.05 * n, 0, ("Oro", (1, 0.77, 0.3)) if n >= 3 else None)
    # estanque central y el pabellón
    m.torno(0, 0.1, [(0.62, Z0), (0.62, Z0 + 0.1), (0.54, Z0 + 0.1), (0.54, Z0 + 0.03)], SILLAR, 18, False)
    m.cil(0, 0.1, Z0, 0.54, 0.07, ("Agua", K.agua), 18)
    if n >= 2:
        for sx in (-1, 1):
            for sy in (-1, 1): m.cil(sx * 0.32, 0.75 + sy * 0.25, Z0, 0.04, 0.6, SILLAR, 8)
        m.caja(0, 0.75, Z0 + 0.6, 0.8, 0.65, 0.06, SILLAR)
        K.cupula(m, 0, 0.75, Z0 + 0.66, 0.26, 5 if n < 3 else 7, tambor=0.1)
    for x, y in ((-0.85, -0.6), (0.85, -0.6)): m.cipres(x, y, Z0, 0.9, 0.14)
    for k in range(2 + n): m.barra((-0.35 + 0.12 * (k % 3), -0.75 - 0.12 * (k // 3), Z0 + 0.03), (-0.23 + 0.12 * (k % 3), -0.71 - 0.13 * (k // 3), Z0 + 0.03), 0.035, ("Liso", CREMA))
    K.estandarte(m, -1.65, -1.6, Z0, 1.4); K.estandarte(m, 1.65, -1.6, Z0, 1.4)
    if n >= 3: K.sabio(m, 0.5, -0.35, Z0, 0.55, 20)


def biblioteca(m, n):
    """Biblioteca de Shadraz: la madrasa de cuatro iwanes alrededor del patio, con la cúpula y dos minaretes."""
    e = K.est(6)
    K.suelo(m, 4, 5)
    s = 1.75
    h = 0.75
    m.caja(0, 0.15, 0, 3.3, 3.0, Z0 + 0.1, SILLAR)
    for (x, y, w, d) in ((0, s - 0.35, 3.1, 0.55), (-s + 0.3, 0.15, 0.55, 2.0), (s - 0.3, 0.15, 0.55, 2.0), (-1.05, -1.2, 1.0, 0.5), (1.05, -1.2, 1.0, 0.5)):
        m.caja(x, y, Z0 + 0.1, w, d, h, e["muro"])
        m.caja(x, y, Z0 + 0.1 + h - 0.14, w + 0.01, d + 0.01, 0.07, TURQUESA, bis=False)
        K.almenas_esc(m, x, y, Z0 + 0.1 + h, w, d, e["muro"], 0.11, 0.24)
    # los cuatro iwanes hacia el patio
    K.portada(m, 0, s - 0.66, Z0 + 0.1, 0.95, h + 0.55, 6, prof=0.2)
    K.portada(m, 0, -1.48, Z0 + 0.1, 0.8, h + 0.5, 6, prof=0.25)
    for sx in (-1, 1): K.portada(m, sx * (s - 0.6), 0.15, Z0 + 0.1, 0.7, h + 0.3, 6, rot=90 * sx, prof=0.15)
    # el patio con su estanque
    m.caja(0, 0.15, Z0 + 0.1, 0.9, 1.3, 0.04, SILLAR, bis=False)
    m.caja(0, 0.15, Z0 + 0.14, 0.75, 1.15, 0.01, ("Agua", K.agua), bis=False)
    for sx in (-1, 1): m.cipres(sx * 0.7, -0.4, Z0 + 0.1, 0.8, 0.12); m.cipres(sx * 0.7, 0.75, Z0 + 0.1, 0.8, 0.12)
    # la cúpula sobre el iwan del fondo y los minaretes
    m.cil(0, s - 0.3, Z0 + 0.1, 0.55, h + 0.65, e["muro"], 16)
    K.cupula(m, 0, s - 0.3, Z0 + h + 0.75, 0.52, 6, tambor=0.35)
    for sx in (-1, 1): K.torre(m, sx * (s - 0.25), -1.45, 0.42, 2.6, 6)
    K.sabio(m, -0.2, -0.3, Z0 + 0.14, 0.5, 30); tunica(m, 0.25, -0.15, Z0 + 0.14, 0.45, -60, (0.85, 0.82, 0.72), PIEL_Z, capucha=False)
    for k in range(3): m.caja(-0.35 + 0.35 * k, 0.6, Z0 + 0.14, 0.2, 0.14, 0.1, MADERA)


def alquimia(m, n):
    """Torre de los magos: la torre del fuego, el laboratorio de la cúpula, los alambiques y el altar."""
    e = K.est(max(3, n + 1))
    K.suelo(m, 4, n + 1)
    zc = K.casa(m, -0.7, 0.65, 1.5, 1.3, 0.75 + 0.05 * n, max(3, n + 1))
    # la torre del fuego
    h = 1.8 + 0.3 * n
    r = 0.3
    m.caja(1.05, 1.05, 0, 0.8, 0.8, 0.3, SILLAR)
    m.cil(1.05, 1.05, 0.3, r * 1.15, h, e["muro"], 14, r2=r)
    for k in range(3): m.torno(1.05, 1.05, [(r * 1.12 - 0.04 * k, 0.3 + h * (0.25 + 0.25 * k)), (r * 1.12 - 0.04 * k, 0.4 + h * (0.25 + 0.25 * k))], e["azulejo"], 14, False, abajo=False)
    m.torno(1.05, 1.05, [(r * 0.95, 0.3 + h), (r * 1.5, 0.4 + h), (r * 1.5, 0.48 + h)], SILLAR, 14, True)
    m.torno(1.05, 1.05, [(r * 0.5, 0.48 + h), (r * 0.9, 0.62 + h), (r * 0.85, 0.66 + h)], ("Metal", (0.62, 0.42, 0.22)), 10, True)
    m.llama(1.05, 1.05, 0.6 + h, 0.24 + 0.02 * n)
    K.arco(m, 1.05, 1.05 - r * 1.15 - 0.005, 0.3, 0.16, 0.24, marco=e["marco"])
    # alambiques y mesas
    with m.en(0.25, -0.5, Z0):
        m.caja(0, 0, 0.3, 0.8, 0.36, 0.05, MADERA)
        for x in (-0.33, 0.33): m.caja(x, 0, 0, 0.05, 0.3, 0.3, MADERA, bis=False)
        for k in range(3):
            x = -0.25 + 0.25 * k
            m.torno(x, 0, [(0.0, 0.35), (0.06, 0.38), (0.07, 0.45), (0.025, 0.52), (0.02, 0.58)], ("Brillo", (1.0, 0.5 + 0.15 * k, 0.2 + 0.25 * k)), 8, True)
        m.barra((-0.25, 0, 0.58), (0.0, 0.05, 0.66), 0.012, "Metal"); m.barra((0.0, 0.05, 0.66), (0.25, 0, 0.58), 0.012, "Metal")
    K.brasero(m, -0.55, -0.55, Z0, 0.4, 0.13)
    K.sabio(m, -0.15, -0.95, Z0, 0.55, -20)
    for k in range(3 + n): m.anfora(-1.55 + 0.17 * (k % 6), -1.5 + 0.17 * (k // 6), Z0, 0.24, (0.25, 0.45, 0.55) if k % 2 else (0.7, 0.42, 0.27))
    if n >= 2: K.estandarte(m, 1.65, -1.65, Z0, 1.4)
    if n >= 3: K.sabio(m, 0.85, -0.35, Z0, 0.55, 40); K.adorno(m, -1.5, -0.6, Z0, n, -90)
    if n >= 4:
        for k in range(4): m.esfera(1.05 + 0.5 * math.cos(k * 1.57 + 0.4), 1.05 + 0.5 * math.sin(k * 1.57 + 0.4), 0.9 + h * 0.6 + 0.12 * k, 0.05, FUEGO_AZHAR, 6, 4)
    if n >= 5: K.estandarte(m, -1.65, -1.65 + 0.0, Z0, 1.4)


def torre(m, n):
    """Minarete de arqueros: los arqueros en lo alto de la torre esbelta."""
    K.suelo(m, 3, n)
    w = 1.15 + 0.03 * n
    h = 1.7 + 0.22 * n
    zt = K.torre(m, 0, 0, w, h, n)
    K.arco(m, 0, -(w * 0.45 if n >= 3 else w * 0.41) - 0.005, 0.02 if n <= 2 else 0.35, 0.18, 0.2, marco=K.est(n)["marco"])
    K.guerrero(m, -0.15, -0.15, zt, 0.55, 20, "arco")
    if n >= 2: K.guerrero(m, 0.18, -0.12, zt, 0.55, -20, "arco")
    if n >= 4: K.guerrero(m, -0.1, 0.2, zt, 0.55, -70, "arco")
    if n >= 3: K.pendon(m, 0, -w * 0.45 - 0.03, 0.6 + h * 0.25, 0.26, 0.4)
    m.barril(1.05, -1.0, Z0); m.caja_madera(-1.08, -1.05, Z0, 0.26, 10)
    for k in range(min(5, n)): m.lanza(0.85 + 0.06 * k, -0.95, Z0, 0.5, rx=-12, ry=5 * k - 10)
    if n >= 2: K.estandarte(m, -1.15, 1.1, Z0, 1.3)
    if n >= 5: m.cipres(1.05, 1.05, Z0, 1.0, 0.14)
    if n >= 6: K.adorno(m, -1.05, -0.4, Z0, n, -90)


def especial(m, n):
    """Torre del fuego de Azhar: el templo de los cuatro arcos con la cúpula, el fuego que no se apaga y las campanas de bronce."""
    e = K.est(max(3, n + 2))
    K.suelo(m, 4, n + 2)
    zp = 0.3 + 0.04 * n
    m.caja(0, 0.1, 0, 2.9, 2.9, zp, SILLAR)
    m.caja(0, 0.1, zp - 0.05, 2.96, 2.96, 0.05, e["azulejo"], bis=False)
    m.escalera(0, 0.1 - 1.45, 0.0, 0.9, 0.36, zp, SILLAR, 4)
    with m.en(0, 0.1, zp - Z0):
        # chahar taq: cuatro pilares, cuatro arcos y la cúpula
        W = 1.7 + 0.05 * n
        h = 0.95 + 0.1 * n
        for sx in (-1, 1):
            for sy in (-1, 1): m.caja(sx * (W / 2 - 0.2), sy * (W / 2 - 0.2), Z0, 0.4, 0.4, h, e["muro"])
        for r_ in (0, 90, 180, 270):
            with m.en(0, 0, 0, r_):
                m.caja(0, -W / 2 + 0.2, Z0 + h * 0.62, W - 0.8, 0.4, h * 0.38, e["muro"])
                m.prisma(apuntado(W - 0.8, h * 0.4), -W / 2 + 0.0, -W / 2 + 0.01, e["azulejo"]) if False else None
                m.caja(0, -W / 2 - 0.004, Z0 + h * 0.62, W - 0.78, 0.02, 0.05, e["azulejo"], bis=False)
                K.campana(m, 0, -W / 2 + 0.2, Z0 + h * 0.62, 0.12 + 0.01 * n) if n >= 2 else None
        m.caja(0, 0, Z0 + h, W + 0.06, W + 0.06, 0.06, e["zocalo"], bis=False)
        K.almenas_esc(m, 0, 0, Z0 + h + 0.06, W + 0.06, W + 0.06, e["muro"], 0.12, 0.24)
        top = K.cupula(m, 0, 0, Z0 + h + 0.06, W * 0.36, max(n + 2, 3), ("Oro", (1, 0.77, 0.3)) if n >= 5 else None, tambor=0.25)
        # el fuego en su altar, en medio
        m.caja(0, 0, Z0, 0.5, 0.5, 0.12, SILLAR); m.caja(0, 0, Z0 + 0.12, 0.32, 0.32, 0.3, SILLAR)
        m.torno(0, 0, [(0.12, Z0 + 0.42), (0.26, Z0 + 0.52), (0.25, Z0 + 0.56)], ("Metal", (0.62, 0.42, 0.22)), 10, True)
        m.llama(0, 0, Z0 + 0.5, 0.2 + 0.03 * n)
        m.esfera(0, 0, Z0 + 0.65, 0.08, FUEGO_AZHAR, 7, 4)
        K.sabio(m, 0.0, -0.55, Z0, 0.55, 0)
        if n >= 3: K.sabio(m, -0.5, 0.0, Z0, 0.55, -90); K.sabio(m, 0.5, 0.0, Z0, 0.55, 90)
    for sx in (-1, 1):
        K.brasero(m, sx * 1.62, -1.62, Z0, 0.42, 0.13)
        m.cipres(sx * 1.65, 1.55, Z0, 1.0 + 0.06 * n, 0.15)
    if n >= 2: K.estandarte(m, -1.65, -0.5, Z0, 1.5); K.estandarte(m, 1.65, -0.5, Z0, 1.5)
    if n >= 4: K.lamassu(m, -0.75, -1.65, Z0, 0.45, 0); K.lamassu(m, 0.75, -1.65, Z0, 0.45, 0)


def campana(m, x, y, z, r):
    """Campana de bronce colgada (bajo un arco)."""
    m.barra((x, y, z), (x, y, z - r * 0.5), 0.012, "Metal")
    m.torno(x, y, [(r * 0.25, z - r * 0.5), (r * 0.45, z - r * 0.65), (r * 0.55, z - r * 1.2), (r * 0.75, z - r * 1.45), (r * 0.6, z - r * 1.45)], ("Metal", (0.66, 0.45, 0.22)), 10, True)


Persa.campana = staticmethod(campana)


def muro_poste(m, n, puerto=False):
    if puerto: n += 1
    e = K.est(n)
    h = 0.5 + 0.055 * n
    m.cil(0, 0, 0, 0.31, 0.12, SILLAR if n >= 3 else LADRILLO, 12)
    m.cil(0, 0, 0.1, 0.28, h, e["muro"], 12, r2=0.26)
    if e["azulejo"]: m.torno(0, 0, [(0.272, h * 0.65), (0.272, h * 0.65 + 0.06)], e["azulejo"], 12, False, abajo=False)
    m.cil(0, 0, h + 0.1, 0.3, 0.04, e["zocalo"], 12)
    for k in range(6):
        a = 360 * k / 6
        with m.en(0, 0, h + 0.14, a):
            m.caja(0.25, 0, 0, 0.07, 0.12, 0.06, e["muro"], bis=False); m.caja(0.25, 0, 0.06, 0.07, 0.07, 0.04, e["muro"], bis=False); m.caja(0.25, 0, 0.1, 0.07, 0.03, 0.03, e["muro"], bis=False)
    if n >= 6: K.cupula(m, 0, 0, h + 0.14, 0.15, n, tambor=0.1)


def muro_tramo(m, n, puerto=False):
    if puerto: n += 1
    e = K.est(n)
    h = 0.5 + 0.055 * n
    m.caja(0.5, 0, 0, 0.6, 0.4, 0.1, SILLAR if n >= 3 else LADRILLO, bis=False)
    m.caja(0.5, 0, 0.08, 0.6, 0.3, h - 0.02, e["muro"], bis=False)
    if e["azulejo"]: m.caja(0.5, 0, h * 0.65, 0.6, 0.31, 0.06, e["azulejo"], bis=False)
    m.caja(0.5, 0, h + 0.06, 0.6, 0.34, 0.04, e["zocalo"], bis=False)
    for s in (-1, 1):
        for k in (-1, 1):
            with m.en(0.5 + k * 0.15, s * 0.12, h + 0.1):
                m.caja(0, 0, 0, 0.13, 0.08, 0.07, e["muro"], bis=False); m.caja(0, 0, 0.07, 0.08, 0.08, 0.05, e["muro"], bis=False); m.caja(0, 0, 0.12, 0.035, 0.08, 0.035, e["muro"], bis=False)


# ── puerto ──

def capitania(m, n):
    """Almirantazgo: el palacio de la flota con su cúpula y su iwan, las arcadas sobre el muelle y las galeras."""
    e = K.est(n + 1)
    K.suelo(m, 6, n + 1)
    s = 2.88
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -2.1, 0.1, 0.8, K.agua)
    m.caja(0, -2.02, 0, 2 * s - 0.04, 0.2, 0.22, SILLAR if n >= 2 else LADRILLO)
    for x in (-2.0, 0, 2.0): m.caja(x, -2.45, 0, 0.62, 0.78, 0.22, SILLAR); m.bolardo(x - 0.2, -2.72, 0.22, 0.16, SILLAR); m.bolardo(x + 0.2, -2.72, 0.22, 0.16, SILLAR)
    K.barco(m, -1.0, -2.46, 0.02, 0.9, 90, n, vela=False); K.barco(m, 1.0, -2.46, 0.02, 0.9, 90, n, vela=n >= 3)
    # arcada del muelle
    hm = 0.6 + 0.05 * n
    m.caja(0, -1.45, Z0, 5.2, 0.42, hm, e["muro"])
    K.almenas_esc(m, 0, -1.45, Z0 + hm, 5.2, 0.42, e["muro"], 0.1, 0.24)
    if e["azulejo"]: m.caja(0, -1.45, Z0 + hm - 0.12, 5.21, 0.43, 0.06, e["azulejo"], bis=False)
    for k in range(9):
        x = -2.3 + 4.6 * k / 8
        if abs(x) < 0.4: continue
        K.arco(m, x, -1.665, Z0, 0.3, hm * 0.42, marco=e["marco"])
    K.portada(m, 0, -1.68, Z0, 0.75, hm + 0.42, n + 1, prof=0.2)
    # el palacio
    h = 0.95 + 0.1 * n
    m.caja(0, 0.75, Z0, 3.2, 1.8, h, e["muro"])
    if e["azulejo"]: m.caja(0, 0.75, Z0 + h - 0.15, 3.21, 1.81, 0.07, e["azulejo"], bis=False)
    K.almenas_esc(m, 0, 0.75, Z0 + h, 3.2, 1.8, e["muro"], 0.13, 0.26)
    K.portada(m, 0, -0.17, Z0, 1.0, h + 0.55, n + 1, prof=0.22)
    for sx in (-1, 1):
        for k in (0.6, 1.15): K.arco(m, sx * k, -0.155, Z0 + h * 0.35, 0.18, 0.2, marco=e["marco"], fondo=("Madera", (0.3, 0.2, 0.12)))
    K.cupula(m, 0, 0.95, Z0 + h, 0.62 + 0.05 * n, n + 1, tambor=0.3)
    if n >= 2:
        for sx in (-1, 1): K.badgir(m, sx * 1.35, 1.35, Z0 + h, 0.5, n + 1)
    if n >= 3:
        for sx in (-1, 1): K.torre(m, sx * 2.3, 0.9, 0.62, 2.1 + 0.25 * n, n + 1)
    K.casa(m, -2.15, -0.5, 0.9, 0.8, 0.6, n + 1)
    if n >= 2: K.casa(m, 2.15, -0.5, 0.9, 0.8, 0.6, n + 1)
    for k in range(2 + n): m.caja_madera(-1.6 + 0.28 * (k % 4), -1.9 + 0.0 * k, Z0 + 0.16, 0.22, 13 * k) if False else m.anfora(-1.6 + 0.2 * k, -1.88, 0.22, 0.26)
    K.estandarte(m, -0.75, -1.95, 0.22, 1.5 + 0.05 * n); K.estandarte(m, 0.75, -1.95, 0.22, 1.5 + 0.05 * n)
    if n >= 3: K.guerrero(m, -0.4, -0.55, Z0, 0.55, 0, "lanza"); K.guerrero(m, 0.4, -0.55, Z0, 0.55, 0, "lanza")
    if n >= 4: K.lamassu(m, -0.75, -0.55, Z0, 0.5, 0); K.lamassu(m, 0.75, -0.55, Z0, 0.5, 0)
    if n >= 5:
        for sx in (-1, 1): m.cipres(sx * 2.5, 2.45, Z0, 1.1, 0.15)


def faro(m, n):
    """El faro de Shadraz: un minarete alto de ladrillo y azulejo, con el fuego bajo su cupulilla."""
    e = K.est(n + 3)
    K.suelo(m, 4, 3, ("Tierra", (0.74, 0.52, 0.34)))
    for x, y, r, h in ((-1.3, -1.25, 0.42, 0.42), (1.35, -1.2, 0.36, 0.36), (-1.4, 1.2, 0.3, 0.3), (1.35, 1.35, 0.36, 0.34), (0.2, -1.5, 0.3, 0.2)):
        m.roca(x, y, 0, r, r * 0.9, h, ROCA, irr=0.25)
    m.caja(0, 0.05, 0, 1.6, 1.6, 0.4, SILLAR)
    K.almenas_esc(m, 0, 0.05, 0.4, 1.6, 1.6, LADRILLO, 0.12, 0.26)
    h = 2.6 + 0.7 * n
    r = 0.45
    m.cil(0, 0.05, 0.4, r, h, e["muro"], 16, r2=r * 0.78)
    for k in range(2 + n): m.torno(0, 0.05, [(r * (1 - 0.22 * (0.2 + 0.25 * k)) + 0.012, 0.4 + h * (0.2 + 0.25 * k) * 0.9), (r * (1 - 0.22 * (0.2 + 0.25 * k)) + 0.012, 0.5 + h * (0.2 + 0.25 * k) * 0.9)], TURQUESA if k % 2 == 0 else COBALTO, 16, False, abajo=False)
    K.arco(m, 0, 0.05 - r - 0.004, 0.4, 0.2, 0.26, marco=TURQUESA)
    zt = 0.4 + h
    m.torno(0, 0.05, [(r * 0.75, zt - 0.2), (r * 1.15, zt - 0.05), (r * 1.25, zt), (r * 1.25, zt + 0.06)], SILLAR, 16, True)
    for k in range(6):
        a = 2 * math.pi * (k + 0.5) / 6
        m.cil(r * 0.85 * math.cos(a), 0.05 + r * 0.85 * math.sin(a), zt + 0.06, 0.035, 0.55, SILLAR, 6)
    K.brasero(m, 0, 0.05, zt + 0.06, 0.32, 0.18)
    m.llama(0, 0.05, zt + 0.35, 0.18)
    K.cupula(m, 0, 0.05, zt + 0.61, r * 1.05, n + 4, tambor=0.06)
    if n >= 2: K.estandarte(m, 0.95, -0.6, 0.4, 1.3); K.estandarte(m, -0.95, -0.6, 0.4, 1.3)
    if n >= 3: K.lamassu(m, -0.45, -0.6, 0.4, 0.4, 0); K.lamassu(m, 0.45, -0.6, 0.4, 0.4, 0)


CIUDAD = {
    "centro": (8, 7, centro),
    "mina": (3, 7, lambda m, n: C.mina(K, m, n)), "granja": (3, 7, lambda m, n: C.granja(K, m, n)),
    "aserradero": (3, 7, lambda m, n: C.aserradero(K, m, n)), "cantera": (3, 6, lambda m, n: C.cantera(K, m, n)),
    "almacenOro": (3, 7, almacenOro), "almacenGrano": (3, 7, lambda m, n: C.almacenGrano(K, m, n)),
    "almacen": (3, 7, lambda m, n: C.almacen(K, m, n)), "cuartel": (3, 5, cuartel), "guarida": (4, 3, guarida),
    "campamento": (4, 7, lambda m, n: C.campamento(K, m, n)), "biblioteca": (4, 1, biblioteca),
    "laboratorio": (4, 6, lambda m, n: C.laboratorio(K, m, n)), "alquimia": (4, 5, alquimia),
    "constructor": (2, 1, lambda m, n: C.constructor(K, m, n)), "torre": (3, 7, torre),
    "catapulta": (3, 6, lambda m, n: C.catapulta(K, m, n)), "especial": (4, 5, especial),
    "muro": (1, 7, (muro_poste, muro_tramo)),
}
PUERTO = {
    "capitania": (6, 5, capitania), "lonja": (3, 5, lambda m, n: C.lonja(K, m, n)), "pesqueria": (3, 5, lambda m, n: C.pesqueria(K, m, n)),
    "maderero": (3, 5, lambda m, n: C.maderero(K, m, n)), "canteraCostera": (3, 4, lambda m, n: C.canteraCostera(K, m, n)),
    "almacenPuerto": (3, 5, lambda m, n: C.almacenPuerto(K, m, n)), "astillero": (5, 5, lambda m, n: C.astillero(K, m, n)),
    "darsena": (4, 5, lambda m, n: C.darsena(K, m, n)), "tallerNaval": (4, 4, lambda m, n: C.tallerNaval(K, m, n)),
    "constructorPuerto": (2, 1, lambda m, n: C.constructorPuerto(K, m, n)), "torrePuerto": (3, 5, lambda m, n: C.torrePuerto(K, m, n)),
    "balista": (3, 4, lambda m, n: C.balista(K, m, n)), "faro": (4, 3, faro), "muroPuerto": (1, 5, (muro_poste, muro_tramo)),
}
PIEZA = PiezaPersa
