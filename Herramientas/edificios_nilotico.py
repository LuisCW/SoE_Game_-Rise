# -*- coding: utf-8 -*-
"""
Los edificios de Nekhar (Saphiris y su puerto en el Hapet), estilo «nilotico»: muros en talud de adobe y de arenisca
con la gola (la cornisa curva) y el bocel, los relieves de jeroglíficos, las bandas azul y oro, las columnas de loto y
de papiro, los pilonos con sus mástiles y gallardetes, los obeliscos, las esfinges, los colosos sentados, las palmeras,
el cigoñal (shaduf) junto al agua, los silos de colmena, las barcas de papiro y los gatos («no se pisa a un gato»).
Azul y oro del disco solar alado. (Propuesta, no canon: la arquitectura, el emblema y cómo crece cada edificio.)
Los llama blender_edificios_imperio.py con --estilo nilotico.
"""
import math
from civ_comun import *
import civ_comun as C

AZUL = (0.14, 0.30, 0.62)
AZUL_V = (0.10, 0.45, 0.55)
ORO_N = (0.92, 0.72, 0.28)
ROJO_N = (0.66, 0.24, 0.14)
ADOBE = ("Estuco", (0.66, 0.52, 0.38))
CAL = ("Estuco", (0.92, 0.88, 0.78))
ARENISCA = ("Sillar", (0.90, 0.78, 0.56))
CALIZA = ("Sillar", (0.95, 0.92, 0.84))
GLIFOS = ("Jeroglifo", (0.90, 0.79, 0.57))
GRANITO = ("Roca", (0.55, 0.40, 0.38))
MADERA = ("Madera", (0.50, 0.36, 0.22))
PALMA = ("Madera", (0.52, 0.40, 0.26))
JUNCO = ("Paja", (0.76, 0.68, 0.40))
ROCA = ("Roca", (0.78, 0.66, 0.48))
PIEL_N = (0.62, 0.42, 0.28)
NEGRO_PELO = (0.07, 0.06, 0.06)
ORO = ("Oro", (1.0, 0.78, 0.32))
BRILLO_SOL = ("Brillo", (1.0, 0.85, 0.4))


class PiezaNilotica(PiezaCiv):
    def cara(self, pts, mat, *a, **k):
        if isinstance(mat, tuple) and len(mat) == 3 and not isinstance(mat[0], str): mat = ("Liso", mat)      # un color suelto: pintura
        return super().cara(pts, mat, *a, **k)


def talud(m, x, y, z, w0, d0, h, mat, k=0.12, w1=None, d1=None, tapa=True):
    """Bloque con los muros en talud (más estrecho arriba). k: cuánto entra cada lado por unidad de altura."""
    w1 = w0 - 2 * k * h if w1 is None else w1
    d1 = d0 - 2 * k * h if d1 is None else d1
    b = [(x - w0 / 2, y - d0 / 2, z), (x + w0 / 2, y - d0 / 2, z), (x + w0 / 2, y + d0 / 2, z), (x - w0 / 2, y + d0 / 2, z)]
    t = [(x - w1 / 2, y - d1 / 2, z + h), (x + w1 / 2, y - d1 / 2, z + h), (x + w1 / 2, y + d1 / 2, z + h), (x - w1 / 2, y + d1 / 2, z + h)]
    m.nueva()
    if tapa: m.cara(t, mat)
    for i in range(4):
        j = (i + 1) % 4
        m.cara([b[i], b[j], t[j], t[i]], mat)
    return w1, d1


def piramide(m, x, y, z, w, h, mat, punta=None):
    b = [(x - w / 2, y - w / 2, z), (x + w / 2, y - w / 2, z), (x + w / 2, y + w / 2, z), (x - w / 2, y + w / 2, z)]
    a = (x, y, z + h)
    hp = h * 0.14 if punta else 0
    if punta:
        wp = w * 0.14
        talud(m, x, y, z, w, w, h - hp, mat, w1=wp, d1=wp, tapa=False)
        m.nueva()
        tp = [(x - wp / 2, y - wp / 2, z + h - hp), (x + wp / 2, y - wp / 2, z + h - hp), (x + wp / 2, y + wp / 2, z + h - hp), (x - wp / 2, y + wp / 2, z + h - hp)]
        for i in range(4): m.cara([tp[i], tp[(i + 1) % 4], a], punta)
        return
    m.nueva()
    for i in range(4): m.cara([b[i], b[(i + 1) % 4], a], mat)


def gola(m, x, y, z, w, d, mat, sal=0.07, h=0.12, bocel=None):
    """La cornisa curva (gola egipcia) con el bocel debajo, sobre un rectángulo w×d."""
    if bocel is not False:
        for s in (-1, 1):
            m.barra((x - w / 2 - 0.015, y + s * (d / 2 + 0.012), z), (x + w / 2 + 0.015, y + s * (d / 2 + 0.012), z), 0.028, bocel or mat, seg=6)
            m.barra((x + s * (w / 2 + 0.012), y - d / 2 - 0.015, z), (x + s * (w / 2 + 0.012), y + d / 2 + 0.015, z), 0.028, bocel or mat, seg=6)
    pasos = ((0.0, 0.3), (0.25, 0.25), (0.6, 0.25), (1.0, 0.2))
    zz = z + 0.012
    for f, ph in pasos:
        m.caja(x, y, zz, w + 2 * sal * f, d + 2 * sal * f, h * ph, mat, bis=False)
        zz += h * ph
    return zz


class Nilotico(Kit):
    estilo = "nilotico"
    piedra, roca, bloque, madera, paja = ARENISCA, ROCA, ("Sillar", (0.92, 0.82, 0.62)), MADERA, JUNCO
    pavimento = ("Losas", (0.90, 0.80, 0.60))
    tierra = ("Tierra", (0.76, 0.62, 0.42))
    color, acento = AZUL, ORO_N
    vela, casco_barco, raya_barco = (0.94, 0.92, 0.84), (0.72, 0.62, 0.36), AZUL
    agua = (0.22, 0.48, 0.52)

    def est(self, n):
        e = dict(muro=ADOBE, zocalo=ADOBE, cornisa=None, banda=None, relieve=None, oro=False)
        if n >= 3: e.update(muro=CAL, zocalo=ARENISCA, cornisa=ARENISCA, banda=AZUL)
        if n >= 5: e.update(muro=ARENISCA, relieve=GLIFOS, oro=True)
        if n >= 7: e.update(muro=CALIZA, zocalo=CALIZA, cornisa=CALIZA, relieve=GLIFOS)
        return e

    def suelo(self, m, tam, n, mat=None):
        s = tam / 2 - 0.12
        if mat is None and n >= 3:
            return m.base(tam, self.pavimento, ARENISCA)
        m.suelo(-s, -s, s, s, Z0, mat or self.tierra, 0.5)
        return Z0

    # ── piezas ──
    def bandas(self, m, x, y, z, w, d, n):
        e = self.est(n)
        if e["banda"]:
            m.caja(x, y, z, w + 0.012, d + 0.012, 0.035, ("Liso", AZUL), bis=False)
            m.caja(x, y, z + 0.035, w + 0.014, d + 0.014, 0.018, ("Liso", ORO_N) if e["oro"] else ("Liso", ROJO_N), bis=False)

    def puerta(self, m, x, y, z, w, h, n, rot=0.0):
        e = self.est(n)
        with m.en(x, y, z, rot):
            m.caja(0, 0.0, 0, w, 0.03, h, ("Liso", HUECO) if n < 3 else ("Madera", (0.40, 0.27, 0.15)), bis=False)
            for s in (-1, 1): m.caja(s * (w / 2 + 0.035), -0.02, 0, 0.07, 0.06, h + 0.02, e["zocalo"], bis=False)
            m.caja(0, -0.025, h, w + 0.2, 0.07, 0.07, e["cornisa"] or e["zocalo"], bis=False)
            if n >= 3: m.caja(0, -0.025, h + 0.07, w + 0.26, 0.09, 0.04, e["cornisa"], bis=False)
            if n >= 5: self.emblema(m, 0, -0.065, h + 0.05, w * 0.2)

    def casa(self, m, x, y, w, d, h, n, rot=0.0, eje="x", puerta=True, ventanas=True, techo=None):
        """Casa de muros en talud, terrado plano con su toldo de palma; en los niveles altos de arenisca, con la gola y las bandas."""
        e = self.est(n)
        with m.en(x, y, 0, rot):
            m.caja(0, 0, 0, w + 0.06, d + 0.06, Z0 + 0.06, e["zocalo"], bis=False)
            w1, d1 = talud(m, 0, 0, Z0 + 0.06, w, d, h, e["muro"], 0.06)
            if e["relieve"] and w > 0.7:
                for s in (-1, 1): m.caja(s * w * 0.27, -d / 2 + h * 0.03 - 0.004, Z0 + 0.1, w * 0.3, 0.012, h * 0.7, e["relieve"], bis=False)
            self.bandas(m, 0, 0, Z0 + 0.06 + h * 0.84, (w + w1) / 2 - 0.015, (d + d1) / 2 - 0.015, n)
            top = Z0 + 0.06 + h
            if e["cornisa"]: top = gola(m, 0, 0, top, w1, d1, e["cornisa"], 0.05, 0.1, ("Liso", AZUL) if n >= 5 else None)
            else: m.caja(0, 0, top, w1 + 0.04, d1 + 0.04, 0.04, ADOBE, bis=False); top += 0.04
            if puerta: self.puerta(m, 0, -d / 2 + 0.01, Z0 + 0.06, min(0.2, w * 0.28), min(0.3, h * 0.65), n)
            if ventanas and w > 0.6:
                for s in (-1, 1): m.caja(s * w * 0.3, -d / 2 + h * 0.05 - 0.005, Z0 + h * 0.62, 0.1, 0.02, 0.06, ("Liso", HUECO), bis=False)
            if n <= 4 and w * d >= 0.5:     # toldo de palma en el terrado, con su escalera
                xs = w1 * 0.22
                for sx in (-1, 1):
                    for sy in (-1, 1): m.cil(xs + sx * w1 * 0.2, sy * d1 * 0.3, top, 0.02, 0.32, PALMA, 5)
                m.caja(xs, 0, top + 0.32, w1 * 0.5, d1 * 0.7, 0.04, JUNCO, bis=False)
                for k in range(3): m.anfora(-w1 * 0.25 + 0.12 * k, d1 * 0.2, top, 0.18)
            elif n >= 5 and w * d >= 0.9:
                m.caja(-w1 * 0.2, d1 * 0.15, top, w1 * 0.4, d1 * 0.5, h * 0.4, e["muro"])
                gola(m, -w1 * 0.2, d1 * 0.15, top + h * 0.4, w1 * 0.4, d1 * 0.5, e["cornisa"], 0.035, 0.07, False)
            if n >= 3 and w > 0.8: gato(m, w / 2 - 0.1, -d / 2 - 0.12, Z0, 0.09, 30)
        return top

    def cobertizo(self, m, x0, y0, x1, y1, h, n, eje="x"):
        """Enramada: postes de palmera con capitel de papiro y techo de junco."""
        for xx in (x0, x1):
            for yy in (y0, y1):
                m.cil(xx, yy, Z0, 0.045, h, PALMA if n < 3 else ARENISCA, 6)
                if n >= 3: m.torno(xx, yy, [(0.045, Z0 + h - 0.1), (0.075, Z0 + h - 0.02), (0.075, Z0 + h)], ("Liso", AZUL_V), 6, True, abajo=False)
        m.caja((x0 + x1) / 2, (y0 + y1) / 2, Z0 + h, x1 - x0 + 0.16, y1 - y0 + 0.16, 0.04, PALMA, bis=False)
        m.caja((x0 + x1) / 2, (y0 + y1) / 2, Z0 + h + 0.04, x1 - x0 + 0.2, y1 - y0 + 0.2, 0.05, JUNCO, bis=False)

    def torre(self, m, x, y, w, h, n):
        """Torre en talud con almenas redondeadas; de adobe, luego de arenisca con la gola."""
        e = self.est(n)
        w1, _ = talud(m, x, y, 0, w, w, h, e["muro"] if n < 3 else e["zocalo"], 0.05)
        if n >= 5 and e["relieve"]:
            m.caja(x, y - w / 2 + h * 0.025 + 0.012, h * 0.2, w * 0.55, 0.012, h * 0.5, e["relieve"], bis=False)
        self.bandas(m, x, y, h * 0.86, (w + w1) / 2 - 0.02, (w + w1) / 2 - 0.02, n)
        top = h
        if e["cornisa"]: top = gola(m, x, y, h, w1, w1, e["cornisa"], 0.05, 0.1, ("Liso", AZUL) if n >= 5 else None)
        ww = w1 + (0.1 if e["cornisa"] else 0)
        k = max(2, round(ww / 0.2))
        for r_ in (0, 90, 180, 270):        # almenas redondeadas
            with m.en(x, y, 0, r_):
                for i in range(k):
                    xx = -ww / 2 + 0.05 + (ww - 0.1) * i / (k - 1)
                    m.caja(xx, -ww / 2 + 0.04, top, 0.08, 0.08, 0.09, e["muro"], bis=False)
                    m.esfera(xx, -ww / 2 + 0.04, top + 0.09, 0.04, e["muro"], 6, 3, media=True)
        for r_ in (0, 90):
            with m.en(x, y, 0, r_): m.caja(0, -w / 2 + h * 0.05 * 0.62 - 0.002, h * 0.62, 0.05, 0.02, 0.12, ("Liso", HUECO), bis=False)
        return top

    def emblema(self, m, x, y, z, r, rot=0.0, mat=ORO):
        """El disco solar alado, de cara a −Y."""
        with m.en(x, y, z, rot):
            m.cil(0, -0.004, 0, r * 0.32, 0.02, mat, 12) if False else None
            with m.en(0, 0, 0, 0, rx=90): m.cil(0, 0, 0.004, r * 0.32, 0.022, mat, 12)
            for s in (-1, 1):
                m.prisma([(s * r * 0.3, r * 0.12), (s * r * 1.15, r * 0.3), (s * r * 1.2, r * 0.15), (s * r * 0.95, -r * 0.05), (s * r * 0.6, -r * 0.18), (s * r * 0.3, -r * 0.12)], -0.02, -0.006, mat)
                m.prisma([(s * r * 0.14, -r * 0.3), (s * r * 0.24, -r * 0.3), (s * r * 0.22, r * 0.05), (s * r * 0.15, r * 0.05)], -0.03, -0.012, mat)

    def estandarte(self, m, x, y, z, h, rot=0.0):
        """Asta alta de templo con el gallardete azul, rematada por el disco alado."""
        bandera(m, x, y, z, h, 0.2, 0.32, AZUL, rot, asta=("Madera", (0.62, 0.46, 0.28)), punta=ORO, forma="cola", color2=ORO_N)
        with m.en(x, y, z, rot): self.emblema(m, 0, -0.03, h + 0.1, 0.1)

    def pendon(self, m, x, y, z, w, l, rot=0.0):
        with m.en(x, y, z, rot):
            m.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, ORO, bis=False)
            m.prisma([(-w / 2, -l), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", AZUL))
            for k in range(3): m.prisma([(-w / 2, -l + 0.03 + 0.05 * k), (w / 2, -l + 0.03 + 0.05 * k), (w / 2, -l + 0.05 + 0.05 * k), (-w / 2, -l + 0.05 + 0.05 * k)], -0.034, -0.03, ("Tela", ORO_N if k % 2 == 0 else (0.85, 0.82, 0.74)))
            self.emblema(m, 0, -0.035, -l * 0.42, w * 0.32)

    def guerrero(self, m, x, y, z, h=0.55, rot=0.0, arma="lanza"):
        if m.guardia(x, y, z, h, rot, arma): return
        figura(m, x, y, z, h, rot, (0.94, 0.92, 0.84), AZUL, PIEL_N, casco="nemes" if arma in ("lanza", "hacha") else None, arma=arma,
               escudo="oblongo" if arma == "lanza" else None, pelo=NEGRO_PELO, falda=True, metal=("Metal", (0.70, 0.52, 0.30)))

    def sabio(self, m, x, y, z, h=0.55, rot=0.0):
        tunica(m, x, y, z, h, rot, (0.95, 0.93, 0.86), PIEL_N, capucha=False, baston=True)
        with m.en(x, y, z, rot, esc=h / 0.6):      # la piel de leopardo del sacerdote y el collar
            m.caja(0.0, -0.065, 0.3, 0.12, 0.015, 0.14, ("Liso", (0.80, 0.58, 0.28)), bis=False)
            m.torno(0, 0, [(0.075, 0.43), (0.095, 0.41)], ("Liso", AZUL_V), 10, False, abajo=False)

    def obrero(self, m, x, y, z, rot=0.0):
        figura(m, x, y, z, 0.5, rot, (0.92, 0.88, 0.78), (0.92, 0.88, 0.78), PIEL_N, casco=None, arma=None, pelo=NEGRO_PELO, falda=True)

    def arbol(self, m, x, y, z, h=0.8): palmera(m, x, y, z, h * 1.15, 7, 0.03 * ((round(x * 5 + y * 3)) % 2), 0.7)

    def esfinge(self, m, x, y, z, h=0.35, rot=0.0, mat=None, pedestal=True):
        """Esfinge tumbada con el nemes: mira a −Y."""
        mt = mat or ARENISCA
        with m.en(x, y, z, rot, esc=h / 0.35):
            zb = 0.0
            if pedestal:
                m.caja(0, 0.02, 0, 0.26, 0.58, 0.08, ARENISCA if mat is None else CALIZA); zb = 0.08
                gola(m, 0, 0.02, zb, 0.26, 0.58, ARENISCA if mat is None else CALIZA, 0.015, 0.03, False); zb += 0.03
            m.caja(0, 0.08, zb, 0.18, 0.36, 0.12, mt, r=0.9)
            for s in (-1, 1): m.caja(s * 0.05, -0.16, zb, 0.05, 0.16, 0.05, mt, bis=False)
            m.caja(0, -0.08, zb + 0.06, 0.14, 0.1, 0.14, mt, r=0.9)
            m.caja(0, -0.11, zb + 0.18, 0.15, 0.1, 0.1, mt, bis=False)
            m.prisma([(-0.08, zb + 0.08), (0.08, zb + 0.08), (0.06, zb + 0.18), (-0.06, zb + 0.18)], -0.07, 0.02, ("Liso", AZUL) if mat else mt)
            m.caja(0, -0.15, zb + 0.18, 0.08, 0.04, 0.09, mt, bis=False)
            m.barra((0, 0.26, zb + 0.05), (0.06, 0.32, zb + 0.02), 0.02, mt)

    def coloso(self, m, x, y, z, h=1.2, rot=0.0, mat=None):
        """Faraón sentado en su trono, manos en las rodillas, con el nemes y la doble corona baja. Mira a −Y."""
        mt = mat or ("Sillar", (0.82, 0.70, 0.52))
        with m.en(x, y, z, rot, esc=h / 1.2):
            m.caja(0, 0.05, 0, 0.5, 0.62, 0.14, mt)
            m.caja(0, 0.12, 0.14, 0.42, 0.42, 0.36, mt)
            m.caja(0, 0.3, 0.5, 0.42, 0.08, 0.22, mt, bis=False)
            for s in (-1, 1):
                m.caja(s * 0.08, -0.14, 0.14, 0.12, 0.12, 0.36, mt, bis=False)     # piernas
                m.caja(s * 0.08, -0.08, 0.44, 0.13, 0.32, 0.1, mt, bis=False)      # muslos
                m.caja(s * 0.08, -0.2, 0.14, 0.12, 0.16, 0.05, mt, bis=False)      # pies
                m.caja(s * 0.15, -0.1, 0.52, 0.07, 0.24, 0.07, mt, bis=False)      # antebrazos
            m.caja(0, 0.1, 0.5, 0.26, 0.18, 0.38, mt, r=0.9)                         # torso
            m.caja(0, 0.08, 0.86, 0.34, 0.16, 0.06, mt, bis=False)                   # hombros
            m.prisma([(-0.14, 0.82), (0.14, 0.82), (0.11, 1.04), (-0.11, 1.04)], 0.02, 0.2, mt)    # nemes
            m.caja(0, 0.02, 0.9, 0.12, 0.12, 0.14, mt, r=0.85)                      # cara
            m.caja(0, -0.04, 0.84, 0.04, 0.02, 0.07, mt, bis=False)                  # barba
            m.cil(0, 0.08, 1.04, 0.07, 0.12, mt, 8, r2=0.05)                         # corona
            if mat is None:
                for s in (-1, 1): m.caja(s * 0.215, 0.12, 0.2, 0.012, 0.36, 0.26, ("Liso", AZUL), bis=False)

    def obelisco(self, m, x, y, z, h, mat=GRANITO, punta=ORO):
        w = h * 0.085
        m.caja(x, y, z, w * 1.9, w * 1.9, h * 0.06, ARENISCA)
        talud(m, x, y, z + h * 0.06, w, w, h * 0.84, mat, w1=w * 0.68, d1=w * 0.68, tapa=False)
        piramide(m, x, y, z + h * 0.9, w * 0.68, h * 0.1, punta)
        m.caja(x, y - w * 0.42, z + h * 0.15, w * 0.3, 0.008, h * 0.65, ("Liso", (0.35, 0.25, 0.22)), bis=False)

    def adorno(self, m, x, y, z, n, rot=0.0):
        self.esfinge(m, x, y, z, 0.32 + 0.015 * n, rot, ORO if n >= 7 else None)

    def farol(self, m, x, y, z, h=0.6):
        m.cil(x, y, z, 0.025, h, ("Madera", (0.62, 0.46, 0.28)), 6)
        m.torno(x, y, [(0.02, z + h), (0.08, z + h + 0.06), (0.07, z + h + 0.08)], ("Metal", (0.72, 0.52, 0.3)), 8, True)
        m.llama(x, y, z + h + 0.07, 0.045)

    def brasero(self, m, x, y, z, h=0.3, r=0.1):
        for k in range(3):
            a = 2 * math.pi * k / 3
            m.barra((x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z), (x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a), z + h * 0.8), 0.016, ("Metal", (0.72, 0.52, 0.3)))
        m.torno(x, y, [(r * 0.4, z + h * 0.75), (r * 1.1, z + h * 0.95), (r * 1.05, z + h)], ("Metal", (0.72, 0.52, 0.3)), 8, True)
        m.llama(x, y, z + h * 0.92, r * 0.8)

    def tienda(self, m, x, y, z, w, d, h, rot=0.0, jefe=False):
        m.tienda(x, y, z, w, d, h, rot, tinte=AZUL if jefe else (0.90, 0.86, 0.74), ribete=("Tela", ORO_N) if jefe else ("Tela", AZUL))

    def cerca(self, m, a, b, n, h=0.3):
        a, b = Vector(a), Vector(b); dv = b - a; c = (a + b) / 2
        rot = math.degrees(math.atan2(dv.y, dv.x))
        e = self.est(n)
        with m.en(c.x, c.y, 0, rot):
            talud(m, 0, 0, 0, dv.length, 0.16, h + 0.04, e["muro"] if n < 5 else e["zocalo"], 0.0, w1=dv.length, d1=0.1)
            if e["cornisa"]: m.caja(0, 0, h + 0.04, dv.length, 0.14, 0.035, e["cornisa"], bis=False)
            if e["banda"]: m.caja(0, 0, h * 0.7, dv.length + 0.005, 0.14, 0.03, ("Liso", AZUL), bis=False)

    def silo(self, m, x, y, r, h, n):
        """Silo de colmena de adobe, con la boca alta y su escalerilla."""
        e = self.est(min(n, 4))
        mt = CAL if n >= 3 else ADOBE
        m.cil(x, y, Z0, r * 1.06, 0.06, ARENISCA if n >= 3 else ADOBE, 12)
        per = [(r, Z0 + 0.06), (r * 1.02, Z0 + 0.06 + h * 0.35), (r * 0.85, Z0 + 0.06 + h * 0.72), (r * 0.45, Z0 + 0.06 + h * 0.95), (r * 0.18, Z0 + 0.06 + h * 1.02), (0.0, Z0 + 0.06 + h * 1.03)]
        m.torno(x, y, per, mt, 12, True, abajo=False)
        m.caja(x, y - r * 0.9, Z0 + 0.06 + h * 0.55, 0.1, 0.06, 0.1, ("Liso", HUECO), bis=False)
        m.barra((x + 0.06, y - r - 0.22, Z0), (x + 0.04, y - r * 0.92, Z0 + 0.06 + h * 0.55), 0.025, PALMA)
        if n >= 4: m.torno(x, y, [(r * 1.03, Z0 + 0.06 + h * 0.18), (r * 1.03, Z0 + 0.06 + h * 0.23)], ("Liso", AZUL), 12, False, abajo=False)
        return Z0 + 0.06 + h * 1.03

    def maquina(self, m, x, y, z, rot=0.0, esc=1.0, n=1):
        """Lanzapiedras de torsión: el bastidor bajo, la madeja de cuerda y el brazo con su cuchara."""
        with m.en(x, y, z, rot, esc=esc):
            for s in (-1, 1):
                m.caja(s * 0.24, 0, 0, 0.09, 1.0, 0.09, MADERA)
                m.barra((s * 0.24, 0.35, 0.09), (s * 0.22, 0.05, 0.55), 0.06, MADERA)
            for yy in (-0.45, 0.0, 0.45): m.caja(0, yy, 0.0, 0.58, 0.09, 0.09, MADERA)
            m.barra((-0.22, 0.05, 0.55), (0.22, 0.05, 0.55), 0.07, MADERA)
            with m.en(0, 0.0, 0.14, 0, ry=90): m.cil(0, 0, -0.18, 0.08, 0.36, ("Paja", CUERDA), 10)
            m.barra((0, 0.0, 0.18), (0, -0.42, 0.72), 0.045, MADERA)
            m.torno(0, -0.44, [(0.0, 0.7), (0.09, 0.74), (0.1, 0.8)], MADERA, 8, True)
            m.esfera(0, -0.44, 0.8, 0.07, ROCA, 6, 4)
            if n >= 3:
                for s in (-1, 1): m.caja(s * 0.24, 0, 0.09, 0.1, 0.9, 0.025, ("Liso", AZUL), bis=False)
            if n >= 5: self.emblema(m, 0, -0.5, 0.08, 0.1)

    def cultivo(self, m, x0, y0, x1, y1, n):
        """Campo junto a la acequia, con el cigoñal que sube el agua."""
        cultivo(m, x0, y0 + 0.12, x1, y1, (0.92, 0.80, 0.40), 0.14)
        m.suelo(x0, y0, x1, y0 + 0.1, Z0 + 0.02, ("Agua", self.agua), 0.3)
        xs = x0 + 0.2
        m.cil(xs, y0 + 0.2, Z0, 0.03, 0.42, PALMA, 5); m.cil(xs + 0.12, y0 + 0.2, Z0, 0.03, 0.42, PALMA, 5)
        m.barra((xs - 0.02, y0 + 0.2, Z0 + 0.42), (xs + 0.14, y0 + 0.2, Z0 + 0.42), 0.025, PALMA)
        m.barra((xs + 0.06, y0 + 0.5, Z0 + 0.28), (xs + 0.06, y0 - 0.05, Z0 + 0.58), 0.02, PALMA)
        m.esfera(xs + 0.06, y0 + 0.5, Z0 + 0.26, 0.06, ADOBE, 6, 4)
        m.barra((xs + 0.06, y0 - 0.05, Z0 + 0.58), (xs + 0.06, y0 - 0.05, Z0 + 0.25), 0.008, ("Paja", CUERDA))
        m.anfora(xs + 0.06, y0 - 0.05, Z0 + 0.12, 0.12)
        if n >= 3: papiro(m, x1 - 0.12, y0 + 0.05, Z0, 4, 0.35)

    def animales(self, m, x0, y0, x1, y1, n):
        self.cerca(m, (x0, y0, 0), (x1, y0, 0), 1, 0.16)
        for k in range(1 + n // 2):
            vaca(m, x0 + 0.25 + (x1 - x0 - 0.5) * ((k * 0.43) % 1), y0 + 0.3 + (y1 - y0 - 0.5) * ((k * 0.67) % 1), Z0, k * 65, (0.85, 0.80, 0.70) if k % 2 else (0.55, 0.36, 0.22))
        gato(m, x1 - 0.15, y1 - 0.15, Z0, 0.09, 200)

    def barco(self, m, x, y, z, largo, rot=0.0, n=3, forro=1.0, vela=True, cuadernas=False):
        """Barca de papiro: casco de haces de junco con las puntas alzadas en umbela, la cabina y la vela alta y estrecha."""
        L = largo / 2; puntal = largo * 0.14
        m.casco(x, y, z, largo, largo * 0.26, puntal, rot=rot, forro=forro, cuadernas=cuadernas, cubierta=forro >= 1, tinte=self.casco_barco, raya=AZUL if n >= 3 else None, n=10)
        if forro < 1: return
        with m.en(x, y, z, rot):
            for d in (-1, 1):       # proa y popa alzadas, rematadas en umbela de papiro
                pts = [(0, d * (L - 0.02), puntal * 1.2), (0, d * (L + 0.08), puntal * 1.6), (0, d * (L + 0.1), puntal * 2.2 + largo * 0.06)]
                for a, b in zip(pts, pts[1:]): m.barra(a, b, largo * 0.035, JUNCO, largo * 0.028)
                m.torno(pts[-1][0], pts[-1][1], [(0.0, pts[-1][2]), (largo * 0.06, pts[-1][2] + largo * 0.05), (largo * 0.05, pts[-1][2] + largo * 0.07)], ("Hoja", (0.45, 0.58, 0.3)) if n < 5 else ORO, 8, True, abajo=False)
            for k in range(6):      # ataduras
                t = -0.7 + 1.4 * k / 5
                m.torno(0, t * L, [(largo * 0.13, puntal * 0.95), (largo * 0.13, puntal * 1.05)], ("Paja", CUERDA), 8, False, abajo=False) if False else None
            m.caja(0, L * 0.35, puntal * 1.1, largo * 0.16, largo * 0.2, largo * 0.12, ("Liso", (0.92, 0.88, 0.76)) if n < 3 else ("Liso", AZUL), bis=False)
            m.caja(0, L * 0.35, puntal * 1.1 + largo * 0.12, largo * 0.19, largo * 0.23, 0.02, JUNCO, bis=False)
            m.barra((0, L * 0.85, puntal * 1.4), (0, L * 1.0, puntal * 0.2), 0.012, MADERA)
            if vela:
                hm = largo * 0.85
                m.barra((-0.05, -L * 0.15, puntal), (0, -L * 0.15, puntal + hm), 0.02, MADERA); m.barra((0.05, -L * 0.15, puntal), (0, -L * 0.15, puntal + hm), 0.02, MADERA)
                m.barra((-largo * 0.16, -L * 0.15 - 0.02, puntal + hm * 0.95), (largo * 0.16, -L * 0.15 - 0.02, puntal + hm * 0.95), 0.016, MADERA)
                m.barra((-largo * 0.16, -L * 0.15 - 0.02, puntal + hm * 0.4), (largo * 0.16, -L * 0.15 - 0.02, puntal + hm * 0.4), 0.014, MADERA)
                m.prisma([(-largo * 0.15, puntal + hm * 0.95), (largo * 0.15, puntal + hm * 0.95), (largo * 0.15, puntal + hm * 0.4), (-largo * 0.15, puntal + hm * 0.4)], -L * 0.15 - 0.04, -L * 0.15 - 0.03, ("Tela", self.vela))
                if n >= 3: self.emblema(m, 0, -L * 0.15 - 0.045, puntal + hm * 0.68, largo * 0.07)

    def portal_mina(self, m, x, y, n):
        e = self.est(max(n, 3))
        m.caja(x, y + 0.22, 0, 0.42, 0.4, 0.62, ("Liso", HUECO), bis=False)
        for s in (-1, 1): talud(m, x + s * 0.3, y, 0, 0.16, 0.16, 0.7, ARENISCA, 0.03)
        m.caja(x, y, 0.7, 0.8, 0.18, 0.1, ARENISCA)
        if n >= 3: gola(m, x, y, 0.8, 0.8, 0.18, ARENISCA, 0.03, 0.06, False)
        if n >= 5: self.emblema(m, x, y - 0.1, 0.74, 0.13)


K = Nilotico()


# ───────────────────────── edificios propios de Nekhar ─────────────────────────

def columna(m, x, y, z, h, r, n, tipo="loto"):
    """Columna de papiro (capitel abierto) o de loto (capitel cerrado), pintada en los niveles altos."""
    e = K.est(n)
    mt = e["muro"] if n >= 3 else ADOBE
    m.cil(x, y, z, r * 1.5, 0.05, ARENISCA, 10)
    m.torno(x, y, [(r * 0.85, z + 0.05), (r * 1.05, z + 0.15), (r, z + h * 0.6), (r * 0.85, z + h * 0.82)], mt, 10, True, abajo=False)
    if e["banda"]:
        for zz in (0.68, 0.74): m.torno(x, y, [(r * 0.92, z + h * zz), (r * 0.92, z + h * zz + 0.03)], ("Liso", AZUL if zz < 0.7 else ORO_N), 10, False, abajo=False)
    if tipo == "papiro":
        m.torno(x, y, [(r * 0.85, z + h * 0.82), (r * 1.7, z + h * 0.97), (r * 1.75, z + h)], ("Liso", AZUL_V) if n >= 5 else mt, 10, True)
    else:
        m.torno(x, y, [(r * 0.85, z + h * 0.82), (r * 1.25, z + h * 0.9), (r * 1.0, z + h * 0.98), (r * 0.9, z + h)], ("Liso", AZUL_V) if n >= 5 else mt, 8, True)
    m.caja(x, y, z + h, r * 2.2, r * 2.2, 0.05, mt, bis=False)


def pilono(m, x, y, z, w, h, d, n, rot=0.0, mastiles=True, puerta_h=None):
    """El pilono: dos torres en talud con la gola, la puerta alta entre ellas y los mástiles con gallardetes."""
    e = K.est(n)
    mt = e["zocalo"] if n >= 3 else ADOBE
    with m.en(x, y, z, rot):
        wt = w * 0.42
        for s in (-1, 1):
            cx = s * (w / 2 - wt / 2)
            w1, d1 = talud(m, cx, 0, 0, wt, d, h, mt, 0.07)
            if e["relieve"]:
                m.caja(cx, -d / 2 + h * 0.035 + 0.01, h * 0.1, wt * 0.62, 0.012, h * 0.68, e["relieve"], bis=False)
            elif n >= 3:
                coloso_relieve(m, cx, -d / 2 + h * 0.035 + 0.008, h * 0.12, h * 0.55)
            K.bandas(m, cx, 0, h * 0.86, (wt + w1) / 2 - 0.02, (d + d1) / 2 - 0.02, n)
            gola(m, cx, 0, h, w1, d1, e["cornisa"] or ADOBE, 0.05, 0.12, ("Liso", AZUL) if n >= 5 else None)
            if mastiles:
                for k in (-1, 1):
                    xm = cx + k * wt * 0.22
                    m.cil(xm, -d / 2 - 0.06, 0, 0.03, h * 1.45, ("Madera", (0.62, 0.46, 0.28)), 6)
                    m.prisma([(xm, h * 1.42), (xm + 0.04, h * 1.42), (xm + 0.32, h * 1.32), (xm + 0.04, h * 1.25)], -d / 2 - 0.07, -d / 2 - 0.05, ("Tela", AZUL if k < 0 else ROJO_N))
        ph = puerta_h or h * 0.72
        pw = w - 2 * wt + 0.02
        m.caja(0, 0, 0, pw + 0.04, d * 0.6, ph, mt)
        m.caja(0, -d * 0.3 - 0.004, 0, pw * 0.55, 0.02, ph * 0.72, ("Madera", (0.42, 0.28, 0.15)) if n >= 3 else ("Liso", HUECO), bis=False)
        if n >= 5:
            for zz in (0.2, 0.45): m.caja(0, -d * 0.3 - 0.016, ph * zz, pw * 0.55, 0.01, 0.03, ORO, bis=False)
        gola(m, 0, 0, ph, pw + 0.04, d * 0.6, e["cornisa"] or ADOBE, 0.04, 0.1, ("Liso", AZUL) if n >= 5 else None)
        if n >= 3: K.emblema(m, 0, -d * 0.3 - 0.06, ph - 0.12, pw * 0.3)


def coloso_relieve(m, x, y, z, h):
    """El faraón golpeando a sus enemigos, en relieve (siluetas)."""
    c = ("Liso", (0.62, 0.48, 0.32))
    m.caja(x - h * 0.05, y, z, h * 0.12, 0.008, h * 0.7, c, bis=False)
    m.caja(x - h * 0.05, y, z + h * 0.7, h * 0.12, 0.008, h * 0.14, c, bis=False)
    m.barra((x - h * 0.05, y - 0.004, z + h * 0.6), (x + h * 0.15, y - 0.004, z + h * 0.88), h * 0.03, c)
    for k in range(3): m.caja(x + h * 0.15 + k * h * 0.07, y, z, h * 0.05, 0.008, h * 0.35, c, bis=False)


def centro(m, n):
    """Gran templo del Sol: la avenida de esfinges, el pilono con los colosos y los obeliscos, el patio, la sala de columnas y, al fondo, la pirámide."""
    s = 3.86
    m.suelo(-s, -s, s, s, Z0, ("Tierra", (0.80, 0.68, 0.48)), 0.8)
    e = K.est(max(n, 2))
    # recinto de adobe
    R = 3.55
    hr = 0.4 + 0.05 * n
    for a, b in (((-R, -R), (-1.0, -R)), ((1.0, -R), (R, -R)), ((R, -R), (R, R)), ((R, R), (-R, R)), ((-R, R), (-R, -R))):
        K.cerca(m, (a[0], a[1], 0), (b[0], b[1], 0), max(1, n - 2), hr)
    # avenida de esfinges
    m.suelo(-0.45, -3.85, 0.45, -1.75, Z0 + 0.008, K.pavimento, 0.5)
    for k in range(min(5, 1 + n)):
        yy = -3.45 + 0.42 * k
        for sx in (-1, 1): K.esfinge(m, sx * 0.62, yy, Z0, 0.3 + 0.01 * n, -90 * sx, ORO if n >= 7 and k == 0 else None)
    # el pilono
    yp = -1.55
    hp = 1.25 + 0.17 * n
    pilono(m, 0, yp, Z0, 3.0 + 0.12 * min(n, 5), hp, 0.62, n)
    if n >= 3:
        for sx in (-1, 1): K.obelisco(m, sx * 0.52, yp - 0.62, Z0, 1.5 + 0.15 * n)
    if n >= 4:
        for sx in (-1, 1): K.coloso(m, sx * 1.15, yp - 0.6, Z0, 0.95 + 0.08 * n, 0, ORO if n >= 7 else None)
    # el patio con sus columnas y la sala hipóstila
    m.caja(0, 0.15, 0, 3.1, 1.6, Z0 + 0.04, K.pavimento, bis=False)
    nc = 2 + min(2, n // 2)
    for sx in (-1, 1):
        for k in range(nc):
            columna(m, sx * 1.35, -0.8 + 1.5 * k / max(1, nc - 1), Z0 + 0.04, 0.8 + 0.06 * n, 0.07, n, "papiro")
    yh = 1.55
    hh = 1.0 + 0.1 * n
    m.caja(0, yh, 0, 3.1, 1.3, Z0 + 0.1, ARENISCA if n >= 3 else ADOBE)
    talud(m, 0, yh + 0.1, Z0 + 0.1, 3.1, 1.1, hh, e["muro"], 0.04)
    for k in range(4 + (n >= 4) * 2):
        xx = -1.2 + 2.4 * k / (3 + (n >= 4) * 2)
        columna(m, xx, yh - 0.62, Z0 + 0.1, hh - 0.02, 0.085, n, "loto")
    m.caja(0, yh - 0.62, Z0 + 0.1 + hh, 3.0, 0.24, 0.08, e["zocalo"], bis=False)
    gola(m, 0, yh + 0.0, Z0 + 0.1 + hh + 0.06, 3.1 - 2 * 0.04 * hh, 1.36, e["cornisa"] or ADOBE, 0.05, 0.12, ("Liso", AZUL) if n >= 5 else None)
    K.bandas(m, 0, yh + 0.1, Z0 + 0.1 + hh * 0.82, 3.1 - 0.04 * hh * 2 * 0.82, 1.1 - 0.04 * hh * 2 * 0.82, n)
    # santuario y pirámide al fondo
    if n >= 2:
        talud(m, 0, 2.75, 0, 1.2, 0.85, hh * 0.85, e["zocalo"] if n >= 3 else ADOBE, 0.05)
        gola(m, 0, 2.75, hh * 0.85, 1.2 - 0.1 * hh * 0.85, 0.85 - 0.1 * hh * 0.85, e["cornisa"] or ADOBE, 0.04, 0.1, False)
    if n >= 6:
        wp = 2.3 + 0.3 * (n - 6)
        piramide(m, -2.2 + (n - 6) * 0.05, 2.25, 0, wp * 0.75, wp * 0.62, CALIZA, ORO)
        piramide(m, 2.35, 2.45, 0, 1.3, 1.0, ARENISCA, ORO if n >= 7 else ARENISCA)
    # lago sagrado, palmeras, gente y gatos
    if n >= 5:
        m.caja(-2.45, 0.3, 0, 1.3, 1.5, Z0 + 0.05, ARENISCA, bis=False)
        m.caja(-2.45, 0.3, Z0 + 0.05, 1.12, 1.32, 0.005, ("Agua", K.agua), bis=False)
        papiro(m, -2.95, -0.25, Z0, 5, 0.4)
    for x, y, h in ((-3.2, -2.9, 1.2), (3.2, -2.9, 1.3), (-3.15, -1.0, 1.15), (3.25, -0.6, 1.25), (3.15, 1.0, 1.1), (-3.2, 3.2, 1.2)):
        if n < 5 or not (x < 0 and -1.5 < y < 1.2): palmera(m, x, y, Z0, h, 7, 0.06)
    if n >= 2:
        for sx in (-1, 1): K.brasero(m, sx * 0.35, yp - 0.45, Z0, 0.35)
    if n >= 3: K.sabio(m, 0.0, 0.0, Z0 + 0.04, 0.55, 180)
    for k in range(min(4, n)): gato(m, -1.0 + 0.7 * k, -0.35 + 0.25 * (k % 2), Z0 + 0.04, 0.09, 50 * k)
    if n >= 3: K.guerrero(m, -0.3, -3.6, Z0, 0.55, 0, "lanza"); K.guerrero(m, 0.3, -3.6, Z0, 0.55, 0, "lanza")
    for sx in (-1, 1): K.estandarte(m, sx * 1.2, -3.55, Z0, 1.6 + 0.06 * n)


def almacenOro(m, n):
    """Casa del oro: la cámara de arenisca con la puerta de bronce, los pequeños obeliscos dorados y el oro de las minas del sur."""
    K.suelo(m, 3, n)
    e = K.est(max(n, 2))
    w, d = 1.45 + 0.03 * n, 1.1
    h = 0.6 + 0.07 * n
    m.caja(0, 0.35, 0, w + 0.14, d + 0.14, Z0 + 0.1, ARENISCA)
    w1, d1 = talud(m, 0, 0.35, Z0 + 0.1, w, d, h, e["muro"] if n >= 2 else ADOBE, 0.06)
    if e["relieve"]: m.caja(0, 0.35 - d / 2 + h * 0.03 - 0.002, Z0 + 0.15, w * 0.8, 0.012, h * 0.7, e["relieve"], bis=False)
    K.bandas(m, 0, 0.35, Z0 + 0.1 + h * 0.84, (w + w1) / 2 - 0.015, (d + d1) / 2 - 0.015, n)
    top = gola(m, 0, 0.35, Z0 + 0.1 + h, w1, d1, e["cornisa"] or ARENISCA, 0.05, 0.1, ("Liso", AZUL) if n >= 4 else None)
    m.caja(0, 0.35 - d / 2 + 0.02, Z0 + 0.1, 0.3, 0.04, 0.42, e["zocalo"], bis=False)
    m.caja(0, 0.35 - d / 2 + 0.0, Z0 + 0.12, 0.22, 0.02, 0.34, ("Metal", (0.72, 0.52, 0.3)), bis=False)
    if n >= 3:
        for sx in (-1, 1): K.obelisco(m, sx * 0.55, 0.35 - d / 2 - 0.12, Z0, 0.7 + 0.06 * n, ARENISCA if n < 6 else ORO, ORO)
    if n >= 5: K.emblema(m, 0, 0.35 - d / 2 + h * 0.06 - 0.01, Z0 + 0.1 + h * 0.75, 0.16)
    if n >= 6: piramide(m, 0, 0.35, top, w1 * 0.4, w1 * 0.3, ORO)
    m.cofre(-0.95, -0.95, Z0, 0.36, 20); m.monedas(0.85, -0.95, Z0, 0.14 + 0.025 * n, 0.1 + 0.03 * n, 4 + n)
    for k in range(1 + n // 2): m.caja(-0.35 + 0.14 * k, -1.0, Z0, 0.12, 0.06, 0.04, ORO, bis=False)
    if n >= 2: m.cofre(1.05, -0.45, Z0, 0.32, -40)
    if n >= 3: K.guerrero(m, -0.25, -0.62, Z0, 0.5, 0, "lanza")
    if n >= 4: K.guerrero(m, 0.25, -0.62, Z0, 0.5, 0, "lanza"); K.estandarte(m, -1.15, 1.15, Z0, 1.3)
    if n >= 5: K.estandarte(m, 1.15, 1.15, Z0, 1.3); m.cofre(-1.1, -0.45, Z0, 0.32, 55, False)
    if n >= 6: K.brasero(m, -1.15, -1.15, Z0); K.brasero(m, 1.15, -1.15, Z0)
    if n >= 7: K.adorno(m, -1.1, 0.25, Z0, 7, -90); K.adorno(m, 1.1, 0.25, Z0, 7, 90)
    gato(m, 0.65, -0.35, Z0, 0.09, -30)


def cuartel(m, n):
    """Patio de los arqueros: el cuartel de adobe con su patio, las dianas, los carros y el pilono de entrada."""
    n2 = {1: 1, 2: 2, 3: 4, 4: 5, 5: 7}[n]
    K.suelo(m, 3, n2)
    K.casa(m, 0.0, 0.85, 2.3, 0.62, 0.48 + 0.05 * n, n2, puerta=True)
    for x in (-1.0, 1.0):
        K.cerca(m, (x * 1.18, -1.15, 0), (x * 1.18, 0.5, 0), n2, 0.32 + 0.03 * n)
    for k in range(2 + n // 2):         # dianas de paja
        xx = 0.95; yy = -0.75 + 0.35 * k
        if yy > 0.4: break
        m.cil(xx, yy, Z0, 0.02, 0.25, PALMA, 5)
        with m.en(xx, yy, Z0 + 0.32, 90, rx=90): m.cil(0, 0, -0.02, 0.12, 0.04, JUNCO, 12); m.cil(0, 0, 0.0, 0.05, 0.025, ("Liso", ROJO_N), 10)
    for k in range(1 + n // 2): K.guerrero(m, -0.55 + 0.25 * k, -0.4 + 0.08 * (k % 2), Z0, 0.5, -90, "arco")
    for k in range(3 + n): m.lanza(-1.0 + 0.07 * k, 0.35, Z0, 0.6, rx=-10)
    if n >= 2: K.estandarte(m, -1.1, -1.1, Z0, 1.25)
    if n >= 3:      # carro de guerra
        with m.en(0.2, -0.95, Z0, 0):
            for s in (-1, 1): m.rueda(s * 0.2, 0, 0.13, 0.13, 0.03, "x", 6, ("Madera", (0.55, 0.38, 0.2)))
            m.caja(0, 0.03, 0.12, 0.34, 0.24, 0.04, MADERA); m.prisma([(-0.17, 0.16), (0.17, 0.16), (0.14, 0.32), (-0.14, 0.32)], -0.09, -0.07, ("Liso", AZUL))
            m.barra((0, -0.08, 0.14), (0, -0.55, 0.2), 0.02, MADERA)
    if n >= 4: pilono(m, 0, -1.25, Z0, 1.0, 0.75, 0.22, n2, mastiles=False, puerta_h=0.45)
    if n >= 5: K.brasero(m, -0.8, 0.25, Z0); K.adorno(m, 1.0, 0.65, Z0, 7, 90)
    gato(m, -0.9, 0.35, Z0, 0.08, 120)


def guarida(m, n):
    """Recinto de las bestias sagradas: el estanque de los cocodrilos, el corral de los leones y las estatuas de los dioses con cabeza de animal."""
    K.suelo(m, 4, {1: 2, 2: 4, 3: 6}[n])
    e = K.est({1: 3, 2: 5, 3: 7}[n])
    # muro con pilono
    R = 1.72
    hr = 0.45 + 0.1 * n
    for a, b in (((-R, -R), (-0.55, -R)), ((0.55, -R), (R, -R)), ((R, -R), (R, R)), ((R, R), (-R, R)), ((-R, R), (-R, -R))):
        K.cerca(m, (a[0], a[1], 0), (b[0], b[1], 0), {1: 3, 2: 5, 3: 7}[n], hr)
    pilono(m, 0, -R, Z0, 1.3, 0.8 + 0.12 * n, 0.3, {1: 3, 2: 5, 3: 7}[n], mastiles=n >= 2, puerta_h=0.55 + 0.05 * n)
    # estanque de los cocodrilos
    m.caja(-0.55, 0.65, 0, 1.6, 1.4, Z0 + 0.06, ARENISCA)
    m.caja(-0.55, 0.65, Z0 + 0.06, 1.4, 1.2, 0.005, ("Agua", K.agua), bis=False)
    for k in range(2 + n):
        x, y, r_ = -0.95 + 0.33 * (k % 3), 0.35 + 0.35 * (k // 3), 40 + 70 * k
        with m.en(x, y, Z0 + 0.05, r_):
            c = ("Liso", (0.30, 0.36, 0.22))
            m.caja(0, 0, 0, 0.07, 0.3, 0.035, c, bis=False); m.caja(0, -0.19, 0, 0.045, 0.1, 0.025, c, bis=False)
            m.barra((0, 0.15, 0.015), (0.03, 0.3, 0.01), 0.025, c, 0.008)
    papiro(m, -1.3, 1.25, Z0, 5, 0.42); papiro(m, 0.2, 1.25, Z0, 4, 0.38)
    # corral de los leones
    with m.en(0.95, 0.15, Z0):
        for k in range(6): m.cil(-0.4 + 0.16 * k, -0.4, 0, 0.018, 0.4, MADERA, 5)
        for k in range(6): m.cil(0.4, -0.4 + 0.16 * k, 0, 0.018, 0.4, MADERA, 5)
        for zz in (0.18, 0.38): m.barra((-0.42, -0.4, zz), (0.4, -0.4, zz), 0.018, MADERA); m.barra((0.4, -0.4, zz), (0.4, 0.42, zz), 0.018, MADERA)
        for k in range(1 + (n >= 2)):
            with m.en(-0.05 + 0.2 * k, 0.05 + 0.15 * k, 0, 30 + 120 * k):
                l = ("Liso", (0.80, 0.62, 0.36))
                m.caja(0, 0, 0.08, 0.1, 0.26, 0.1, l, r=0.9)
                for sx in (-1, 1):
                    for sy in (-1, 1): m.caja(sx * 0.035, sy * 0.09, 0, 0.03, 0.03, 0.09, l, bis=False)
                m.esfera(0, -0.15, 0.17, 0.065, ("Liso", (0.58, 0.40, 0.22)), 7, 4)
    # estatuas de los dioses
    for k, (x, y) in enumerate(((-1.35, -1.25), (1.35, -1.25))):
        with m.en(x, y, Z0, 0, esc=0.9 + 0.1 * n):
            m.caja(0, 0, 0, 0.24, 0.24, 0.1, ARENISCA)
            figura(m, 0, 0, 0.1, 0.62, 0, (0.94, 0.92, 0.84), AZUL, ((0.12, 0.12, 0.12) if k == 0 else (0.30, 0.42, 0.25)), casco="nemes", arma="baston", falda=True)
    if n >= 2: K.brasero(m, -0.4, -1.1, Z0, 0.35); K.brasero(m, 0.4, -1.1, Z0, 0.35)
    if n >= 3: K.sabio(m, 0.2, -0.55, Z0, 0.55, 30); palmera(m, 1.4, 1.35, Z0, 1.2, 7, 0.08)
    gato(m, -0.15, -0.8, Z0, 0.09, 80)


def biblioteca(m, n):
    """Casa de la Vida: la escuela de los escribas, con su pórtico de columnas, los rollos de papiro y los escribas sentados."""
    K.suelo(m, 4, 5)
    e = K.est(6)
    m.caja(0, 0.6, 0, 3.2, 2.0, Z0 + 0.1, ARENISCA)
    w1, d1 = talud(m, 0, 0.75, Z0 + 0.1, 3.0, 1.5, 0.95, e["muro"], 0.04)
    m.caja(0, 0.75 - 0.75 + 0.03, Z0 + 0.15, 2.4, 0.012, 0.7, GLIFOS, bis=False)
    K.bandas(m, 0, 0.75, Z0 + 0.1 + 0.8, (3.0 + w1) / 2 - 0.015, (1.5 + d1) / 2 - 0.015, 6)
    top = gola(m, 0, 0.75, Z0 + 1.05, w1, d1, ARENISCA, 0.05, 0.12, ("Liso", AZUL))
    # pórtico de columnas de papiro
    m.caja(0, -0.3, Z0 + 0.1, 2.9, 0.62, 0.02, K.pavimento, bis=False)
    for k in range(6):
        columna(m, -1.25 + 2.5 * k / 5, -0.48, Z0 + 0.12, 0.85, 0.07, 6, "papiro")
    m.caja(0, -0.3, Z0 + 0.97, 2.9, 0.62, 0.07, ARENISCA)
    gola(m, 0, -0.3, Z0 + 1.04, 2.9, 0.62, ARENISCA, 0.04, 0.09, ("Liso", AZUL))
    K.puerta(m, 0, 0.0, Z0 + 0.1, 0.3, 0.5, 6)
    # escribas
    for k, (x, y, r_) in enumerate(((-0.7, -1.2, 0), (-0.25, -1.3, 0), (0.25, -1.3, 0), (0.7, -1.2, 0))):
        with m.en(x, y, Z0, r_):
            m.caja(0, 0, 0, 0.18, 0.14, 0.04, ("Liso", (0.92, 0.88, 0.76)), bis=False)
            tunica(m, 0, 0.0, -0.18, 0.42, 0, (0.95, 0.93, 0.86), PIEL_N, capucha=False)
            m.caja(0, -0.08, 0.1, 0.14, 0.1, 0.006, ("Liso", (0.94, 0.88, 0.66)), bis=False)
    K.sabio(m, 0, -0.85, Z0, 0.55, 180)
    for k in range(8): m.cil(-1.4 + 0.07 * k, -0.95 + 0.05 * (k % 2), Z0 + 0.03, 0.025, 0.2, ("Liso", (0.94, 0.88, 0.66)), 6) if False else None
    for k in range(4):      # cestos con rollos
        with m.en(1.25 + 0.0 * k, -0.65 - 0.25 * k, Z0):
            m.cil(0, 0, 0, 0.09, 0.12, JUNCO, 8)
            for j in range(3): m.barra((-0.04 + 0.04 * j, 0, 0.12), (-0.04 + 0.04 * j, 0.02, 0.2), 0.02, ("Liso", (0.94, 0.88, 0.66)))
    for x, y in ((-1.45, 1.45), (1.45, 1.45), (-1.45, -1.45), (1.45, -1.45)): palmera(m, x, y, Z0, 1.2, 7, 0.0)
    K.estandarte(m, -1.45, -0.6, Z0, 1.4); K.estandarte(m, 1.45, -0.6, Z0, 1.4)
    for k in range(3): gato(m, -1.3 + 0.35 * k, -1.55, Z0, 0.09, 40 * k)


def alquimia(m, n):
    """Templo de Thot: el santuario del dios ibis, con los sacerdotes-magos, el altar del incienso y el anj que brilla."""
    e = K.est(max(3, n + 2))
    K.suelo(m, 4, n + 2)
    talud(m, 0.25, 0.85, Z0, 2.2, 1.4, 0.75 + 0.08 * n, e["muro"], 0.05)
    w1 = 2.2 - 0.1 * (0.75 + 0.08 * n)
    K.bandas(m, 0.25, 0.85, Z0 + (0.75 + 0.08 * n) * 0.84, w1 + 0.04, 1.4 - 0.1 * (0.75 + 0.08 * n) + 0.04, max(3, n + 2))
    gola(m, 0.25, 0.85, Z0 + 0.75 + 0.08 * n, w1, 1.4 - 0.1 * (0.75 + 0.08 * n), e["cornisa"], 0.05, 0.11, ("Liso", AZUL))
    for k in range(4): columna(m, -0.55 + 0.53 * k, 0.12, Z0, 0.7 + 0.08 * n, 0.065, max(3, n + 2), "loto")
    m.caja(0.25, 0.12, Z0 + 0.7 + 0.08 * n, 1.85, 0.2, 0.06, e["zocalo"], bis=False)
    K.puerta(m, 0.25, 0.85 - 0.7 + 0.02, Z0, 0.24, 0.4, max(3, n + 2))
    # el dios ibis
    with m.en(-1.25, 0.65, Z0, 0, esc=1.0 + 0.1 * n):
        m.caja(0, 0, 0, 0.3, 0.3, 0.12, ARENISCA)
        figura(m, 0, 0, 0.12, 0.7, 0, (0.94, 0.92, 0.84), AZUL, (0.12, 0.12, 0.12), casco="nemes", arma="baston", falda=True)
        m.barra((0, -0.06, 0.12 + 0.62), (0, -0.2, 0.12 + 0.55), 0.015, ("Liso", (0.12, 0.12, 0.12)), 0.006)
    # altar del incienso y el anj
    with m.en(0.3, -0.65, Z0):
        m.caja(0, 0, 0, 0.42, 0.42, 0.1, ARENISCA); m.caja(0, 0, 0.1, 0.28, 0.28, 0.3, ARENISCA)
        gola(m, 0, 0, 0.4, 0.28, 0.28, ARENISCA, 0.03, 0.05, False)
        hz = 0.47
        m.caja(0, 0, hz, 0.04, 0.04, 0.22, BRILLO_SOL, bis=False); m.caja(0, 0, hz + 0.14, 0.18, 0.04, 0.04, BRILLO_SOL, bis=False)
        m.torno(0, 0, [(0.05, hz + 0.22), (0.075, hz + 0.28), (0.05, hz + 0.34), (0.02, hz + 0.3), (0.035, hz + 0.27), (0.02, hz + 0.22)], BRILLO_SOL, 8, False) if False else None
        with m.en(0, 0, hz + 0.28, 0, rx=90): m.torno(0, 0, [(0.07, -0.02), (0.07, 0.02), (0.035, 0.02), (0.035, -0.02), (0.07, -0.02)], BRILLO_SOL, 10, False, abajo=False)
    for k in range(2):
        K.brasero(m, -0.25 + 1.1 * k, -1.15, Z0, 0.32)
    K.sabio(m, -0.25, -0.55, Z0, 0.55, -40)
    if n >= 2: K.sabio(m, 0.85, -0.55, Z0, 0.55, 40); K.estandarte(m, 1.65, -1.6, Z0, 1.35)
    if n >= 3:
        for k in range(2 + n): m.anfora(-1.6 + 0.17 * k, -1.55, Z0, 0.24, (0.25, 0.45, 0.55) if k % 2 else (0.72, 0.5, 0.3))
        K.obelisco(m, 1.5, -0.25, Z0, 1.2 + 0.1 * n)
    if n >= 4:
        for k in range(3 + n): m.esfera(0.3 + 0.35 * math.cos(k * 1.3), -0.65 + 0.35 * math.sin(k * 1.3), Z0 + 0.9 + 0.08 * (k % 3), 0.03, BRILLO_SOL, 6, 4)
    if n >= 5: K.estandarte(m, -1.65, -1.6, Z0, 1.35); palmera(m, -1.45, -0.6, Z0, 1.2, 7, 0.0)
    gato(m, 0.85, -1.0, Z0, 0.09, 200)


def torre(m, n):
    """Torre de los arqueros: torre en talud con almenas redondeadas y los arqueros arriba."""
    K.suelo(m, 3, n)
    w = 1.2 + 0.03 * n
    h = 1.35 + 0.2 * n
    zt = K.torre(m, 0, 0, w, h, n)
    K.puerta(m, 0, -w / 2 + 0.02, 0.0 if n < 3 else Z0, 0.22, 0.34, n)
    K.guerrero(m, -0.2, -0.2, zt, 0.6, 20, "arco")
    if n >= 2: K.guerrero(m, 0.22, -0.18, zt, 0.6, -20, "arco")
    if n >= 4: K.guerrero(m, -0.15, 0.22, zt, 0.6, -70, "arco")
    if n >= 3: K.pendon(m, 0, -w / 2 + h * 0.05 * 0.55 - 0.03, h * 0.62, 0.3, 0.45)
    if n >= 5:
        for sx in (-1, 1): K.estandarte(m, sx * 0.3, 0.3, zt, 0.9)
    m.barril(1.05, -1.0, Z0); m.anfora(-1.05, -1.0, Z0, 0.26)
    for k in range(min(5, n)): m.lanza(0.85 + 0.06 * k, -0.95, Z0, 0.5, rx=-12, ry=5 * k - 10)
    if n >= 2: K.estandarte(m, -1.15, 1.1, Z0, 1.3)
    if n >= 4: palmera(m, 0.95, 0.95, Z0, 1.1, 7, 0.0)
    if n >= 6: K.adorno(m, -1.05, -0.4, Z0, n, -90)
    gato(m, 0.7, -0.75, Z0, 0.08, 10)


def especial(m, n):
    """Obelisco del Sol: la aguja de granito con la punta de oro sobre su plataforma, el altar del disco solar y el rayo que cae sobre el enemigo."""
    K.suelo(m, 4, n + 2)
    zp = 0.25 + 0.05 * n
    m.caja(0, 0.1, 0, 2.6, 2.6, zp, ARENISCA)
    gola(m, 0, 0.1, zp, 2.6, 2.6, ARENISCA, 0.03, 0.06, ("Liso", AZUL) if n >= 3 else False)
    m.escalera(0, 0.1 - 1.3, 0.0, 0.8, 0.36, zp, ARENISCA, 4)
    h = 2.6 + 0.45 * n
    zt = zp + 0.06
    K.obelisco(m, 0, 0.35, zt, h, GRANITO if n < 5 else ("Roca", (0.42, 0.30, 0.30)), ORO)
    w = h * 0.085 * 0.68
    m.esfera(0, 0.35, zt + h * 0.97, w * 0.6 + 0.02 * n, BRILLO_SOL, 8, 5)
    # altar del disco solar delante
    with m.en(0, -0.55, zt):
        m.caja(0, 0, 0, 0.5, 0.4, 0.2, ARENISCA); gola(m, 0, 0, 0.2, 0.5, 0.4, ARENISCA, 0.03, 0.05, False)
        with m.en(0, 0, 0.42, 0, rx=90): m.cil(0, 0, -0.02, 0.17 + 0.01 * n, 0.04, ORO, 16)
        m.caja(0, 0, 0.25, 0.08, 0.04, 0.05, ARENISCA, bis=False)
    for sx in (-1, 1):
        K.esfinge(m, sx * 0.8, -0.65, zt, 0.36, 0, ORO if n >= 5 else None, pedestal=True)
        palmera(m, sx * 1.45, 1.45, Z0, 1.2 + 0.06 * n, 7, 0.0)
        K.brasero(m, sx * 1.6, -1.6, Z0, 0.38)
    if n >= 2:
        for sx in (-1, 1): K.obelisco(m, sx * 0.85, 0.85, zt, 0.9 + 0.1 * n)
    if n >= 3: K.sabio(m, 0.0, -1.0, zt, 0.55, 180); K.estandarte(m, -1.65, -0.5, Z0, 1.5); K.estandarte(m, 1.65, -0.5, Z0, 1.5)
    if n >= 4:
        for sx in (-1, 1): K.coloso(m, sx * 0.8, 0.05, zt, 0.75, 0)
    gato(m, 0.5, -1.15, zt, 0.09, -30)


def muro_poste(m, n, puerto=False):
    if puerto: n += 1
    e = K.est(n)
    h = 0.55 + 0.06 * n
    mt = e["muro"] if n < 5 else e["zocalo"]
    w1, _ = talud(m, 0, 0, 0, 0.6, 0.6, h, mt, 0.06)
    K.bandas(m, 0, 0, h * 0.8, w1 + 0.02, w1 + 0.02, n)
    top = gola(m, 0, 0, h, w1, w1, e["cornisa"], 0.04, 0.08, False) if e["cornisa"] else h
    for r_ in (0, 90, 180, 270):
        with m.en(0, 0, 0, r_):
            for xx in (-0.15, 0.15):
                m.caja(xx, -w1 / 2 + 0.05, top, 0.08, 0.08, 0.08, mt, bis=False); m.esfera(xx, -w1 / 2 + 0.05, top + 0.08, 0.04, mt, 6, 3, media=True)
    if n >= 7: K.emblema(m, 0, -0.32 + h * 0.06, h * 0.5, 0.12)


def muro_tramo(m, n, puerto=False):
    if puerto: n += 1
    e = K.est(n)
    h = 0.5 + 0.055 * n
    mt = e["muro"] if n < 5 else e["zocalo"]
    talud(m, 0.5, 0, 0, 0.6, 0.38, h, mt, 0.0, w1=0.6, d1=0.28)
    if e["banda"]: m.caja(0.5, 0, h * 0.75, 0.6, 0.31, 0.03, ("Liso", AZUL), bis=False)
    top = h
    if e["cornisa"]: m.caja(0.5, 0, h, 0.6, 0.32, 0.04, e["cornisa"], bis=False); top += 0.04
    for s in (-1, 1):
        for xx in (0.32, 0.68):
            m.caja(xx, s * 0.1, top, 0.09, 0.07, 0.08, mt, bis=False); m.esfera(xx, s * 0.1, top + 0.08, 0.04, mt, 6, 3, media=True)


# ── puerto ──

def capitania(m, n):
    """Casa del puerto del Hapet: el pilono sobre el muelle, la casa del jefe de barcas, las barcas de papiro y las palmeras."""
    e = K.est(n + 1)
    K.suelo(m, 6, n + 1)
    s = 2.88
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -2.1, 0.1, 0.8, K.agua)
    m.caja(0, -2.02, 0, 2 * s - 0.04, 0.2, 0.22, ARENISCA if n >= 2 else ADOBE)
    for x in (-1.6, 1.6):
        m.caja(x, -2.45, 0, 0.55, 0.75, 0.22, ARENISCA if n >= 2 else ADOBE)
        m.bolardo(x - 0.18, -2.72, 0.22, 0.16, ARENISCA); m.bolardo(x + 0.18, -2.72, 0.22, 0.16, ARENISCA)
    K.barco(m, 0.0, -2.5, 0.02, 1.4, 90, n, vela=n >= 2)
    papiro(m, -2.6, -2.35, 0.0, 5, 0.42); papiro(m, 2.6, -2.4, 0.0, 4, 0.38)
    pilono(m, 0, -1.25, Z0, 2.4, 1.05 + 0.13 * n, 0.45, n + 1)
    # la casa del jefe de barcas, con su pórtico
    h = 0.85 + 0.08 * n
    talud(m, 0, 1.1, Z0, 3.4, 1.4, h, e["muro"], 0.04)
    K.bandas(m, 0, 1.1, Z0 + h * 0.84, 3.4 - 0.08 * h * 0.84 * 2 + 0.04, 1.4 - 0.08 * h * 0.84 * 2 + 0.04, n + 1)
    gola(m, 0, 1.1, Z0 + h, 3.4 - 0.08 * h, 1.4 - 0.08 * h, e["cornisa"] or ADOBE, 0.05, 0.11, ("Liso", AZUL) if n >= 4 else None)
    for k in range(5): columna(m, -1.2 + 0.6 * k, 0.22, Z0, h * 0.85, 0.06, n + 1, "papiro")
    m.caja(0, 0.3, Z0 + h * 0.85, 2.7, 0.3, 0.06, e["zocalo"], bis=False)
    for sx in (-1, 1): K.casa(m, sx * 2.2, -0.35, 0.95, 0.85, 0.55, n + 1)
    for k in range(2 + n): m.anfora(-1.6 + 0.2 * k, -1.88, 0.22, 0.26)
    m.cuerda(1.2, -1.85, 0.22, 0.12)
    K.estandarte(m, -0.75, -1.95, 0.22, 1.5 + 0.05 * n); K.estandarte(m, 0.75, -1.95, 0.22, 1.5 + 0.05 * n)
    if n >= 3:
        K.guerrero(m, -0.35, -0.7, Z0, 0.55, 0, "lanza"); K.guerrero(m, 0.35, -0.7, Z0, 0.55, 0, "lanza")
        for sx in (-1, 1): K.obelisco(m, sx * 2.45, 2.35, Z0, 1.2 + 0.12 * n)
    if n >= 4:
        for sx in (-1, 1): K.esfinge(m, sx * 1.55, -0.8, Z0, 0.38, 0)
        m.grua(-2.4, -1.75, Z0, 1.3, 0.45, 30, "caja", False)
    for x, y in ((-2.42, 2.4), (2.45, 1.2), (-2.45, 1.1)): palmera(m, x, y, Z0, 1.25, 7, 0.03)
    gato(m, 0.5, -0.35, Z0, 0.09, 30); gato(m, -1.0, 0.0, Z0, 0.08, 160)


def faro(m, n):
    """La Torre de la luz: torre escalonada en talud sobre la escollera, con el cuenco del fuego y el disco de bronce que refleja."""
    e = K.est(n + 3)
    K.suelo(m, 4, 3, ("Tierra", (0.80, 0.68, 0.48)))
    for x, y, r, h in ((-1.3, -1.25, 0.42, 0.42), (1.35, -1.2, 0.36, 0.36), (-1.4, 1.2, 0.3, 0.3), (1.35, 1.35, 0.36, 0.34), (0.2, -1.5, 0.3, 0.2)):
        m.roca(x, y, 0, r, r * 0.9, h, ROCA, irr=0.25)
    z = 0.0
    w = 1.7
    pisos = 2 + (n >= 2) + (n >= 3)
    for k in range(pisos):
        hk = (1.1 + 0.2 * n) * (0.9 ** k)
        w1, _ = talud(m, 0, 0.05, z, w, w, hk, e["muro"] if k else ARENISCA, 0.05)
        K.bandas(m, 0, 0.05, z + hk * 0.84, (w + w1) / 2 - 0.02, (w + w1) / 2 - 0.02, n + 3)
        z = gola(m, 0, 0.05, z + hk, w1, w1, e["cornisa"], 0.04, 0.08, ("Liso", AZUL) if k == pisos - 1 else False)
        if k == 0: K.puerta(m, 0, 0.05 - w / 2 + 0.03, 0.0, 0.26, 0.42, n + 3)
        w = w1 * 0.72
    for sx in (-1, 1):
        for sy in (-1, 1): m.cil(sx * w * 0.42, 0.05 + sy * w * 0.42, z, 0.035, 0.55, ARENISCA, 6)
    m.caja(0, 0.05, z + 0.55, w + 0.08, w + 0.08, 0.06, ARENISCA)
    K.brasero(m, 0, 0.05, z, 0.3, 0.2)
    m.llama(0, 0.05, z + 0.32, 0.2)
    with m.en(0, 0.05 + w * 0.42, z + 0.3, 0, rx=70): m.cil(0, 0, 0, 0.2, 0.025, ("Metal", (0.78, 0.58, 0.32)), 14)
    K.emblema(m, 0, 0.05 - w / 2 - 0.05, z + 0.66, 0.16)
    if n >= 2: K.estandarte(m, 0.95, -0.7, Z0, 1.4); K.estandarte(m, -0.95, -0.7, Z0, 1.4)
    if n >= 3: K.esfinge(m, -0.5, -0.95, Z0, 0.32, 0); K.esfinge(m, 0.5, -0.95, Z0, 0.32, 0)
    gato(m, 0.75, -0.95, Z0, 0.08, -20)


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
PIEZA = PiezaNilotica
