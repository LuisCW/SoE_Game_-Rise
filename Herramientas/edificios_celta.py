# -*- coding: utf-8 -*-
"""
Los edificios de Avalorn (Caerwyn y su puerto), estilo «celta»: piedra gris de mampostería, casas redondas y salones con
techo de paja (de pizarra en los niveles altos), torres redondas, robles, piedras erguidas con muescas de ogam y el
Círculo de los Nueve. Azul de la Casa Caerwyn y verde de los clanes. (Propuesta, no canon: la arquitectura, el emblema
del círculo de nueve piedras y cómo crece cada edificio.) Los llama blender_edificios_imperio.py con --estilo celta.
"""
import math
from civ_comun import *
import civ_comun as C

AZUL = (0.12, 0.31, 0.54)
VERDE = (0.18, 0.42, 0.27)
GRIS = (0.66, 0.67, 0.67)
PIEDRA = ("Mamposteria", GRIS)
SILLAR = ("Sillar", (0.66, 0.67, 0.68))
PIZARRA = ("Teja", (0.36, 0.40, 0.47))
PAJA = ("Paja", (0.70, 0.58, 0.34))
ENCALADO = ("Estuco", (0.90, 0.89, 0.84))
MADERA = ("Madera", (0.42, 0.29, 0.18))
ROCA = ("Roca", (0.55, 0.56, 0.55))
PELIRROJO = (0.52, 0.24, 0.10)
BRILLO_DRUIDA = ("Brillo", (0.45, 0.95, 0.75))


class PiezaCelta(PiezaCiv):
    def cumbrera(self, a, b, mat="Teja"):
        self.barra(a, b, 0.09, mat if mat != "Teja" else PIZARRA, seg=6)


class Celta(Kit):
    estilo = "celta"
    piedra, roca, bloque, madera, paja = PIEDRA, ROCA, ("Sillar", (0.74, 0.74, 0.73)), MADERA, PAJA
    pavimento = ("Losas", (0.62, 0.63, 0.62))
    tierra = ("Tierra", (0.52, 0.48, 0.40))
    color, acento = AZUL, (0.92, 0.92, 0.88)
    vela, casco_barco, raya_barco = (0.89, 0.87, 0.78), (0.36, 0.26, 0.16), AZUL

    def est(self, n):
        e = dict(muro=ENCALADO, zocalo=PIEDRA, marco=MADERA, techo=PAJA, acento=AZUL, esquinas=None)
        if n >= 3: e.update(muro=PIEDRA)
        if n >= 5: e.update(techo=PIZARRA, esquinas=SILLAR)
        if n >= 7: e.update(muro=SILLAR, esquinas=("Sillar", (0.78, 0.78, 0.77)))
        return e

    def suelo(self, m, tam, n, mat=None):
        s = tam / 2 - 0.12
        m.suelo(-s, -s, s, s, Z0, mat or ("Hierba", (0.42, 0.55, 0.30)), 0.5)
        if n >= 3:      # murete de piedra seca
            for sg in (-1, 1):
                m.caja(0, sg * (s - 0.05), 0, 2 * s, 0.1, Z0 + 0.07, PIEDRA, bis=False)
                m.caja(sg * (s - 0.05), 0, 0, 0.1, 2 * s - 0.2, Z0 + 0.07, PIEDRA, bis=False)
        return Z0

    # ── tejados ──
    def tejado_paja(self, m, x0, y0, x1, y1, z, h, mat=None, alero=0.14):
        """Paja gruesa a cuatro aguas, con el caballete redondo."""
        mat = mat or PAJA
        if (y1 - y0) > (x1 - x0):
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            with m.en(xm, ym, 0, 90): return self.tejado_paja(m, y0 - ym, x0 - xm, y1 - ym, x1 - xm, z, h, mat, alero)
        hy = (y1 - y0) / 2
        za = z - alero * h / hy
        x0 -= alero; x1 += alero; y0 -= alero; y1 += alero
        ym, mm = (y0 + y1) / 2, (y1 - y0) / 2
        A, B = (x0 + mm * 0.8, ym, z + h), (x1 - mm * 0.8, ym, z + h)
        g = 0.09
        m.faldon((x0, y0, za), (x1, y0, za), B, A, mat, grosor=g, hileras=False)
        m.faldon((x1, y1, za), (x0, y1, za), A, B, mat, grosor=g, hileras=False)
        m.faldon((x0, y1, za), (x0, y0, za), A, A, mat, grosor=g, hileras=False)
        m.faldon((x1, y0, za), (x1, y1, za), B, B, mat, grosor=g, hileras=False)
        osc = (mat[0], oscuro(mat[1], 0.82))
        for c, q in (((x0, y0, za), A), ((x0, y1, za), A), ((x1, y0, za), B), ((x1, y1, za), B)):
            m.barra((c[0], c[1], c[2] + g), (q[0], q[1], q[2] + g), 0.1, osc, seg=6)
        m.barra((A[0] - 0.05, ym, z + h + g), (B[0] + 0.05, ym, z + h + g), 0.15, osc, seg=8)
        return z + h + g

    def tejado(self, m, x0, y0, x1, y1, z, h, n, eje="x", muro=None):
        e = self.est(n)
        if e["techo"] == PAJA: return self.tejado_paja(m, x0, y0, x1, y1, z, h * 0.9)
        m.tejado2(x0, y0, x1, y1, z, h, PIZARRA, eje=eje, alero=0.08, muro=muro or e["muro"])
        return z + h

    def cono_paja(self, m, x, y, z, r, h, mat=None):
        mat = mat or PAJA
        m.torno(x, y, [(r * 0.86, z), (r + 0.13, z - 0.06), (r + 0.14, z + 0.04), (r * 0.35, z + h * 0.72), (0.0, z + h)], mat, 16, True)
        m.torno(x, y, [(0.07, z + h - 0.04), (0.05, z + h + 0.05), (0.0, z + h + 0.07)], (mat[0], oscuro(mat[1], 0.75)), 8, True, abajo=False)
        return z + h

    # ── piezas ──
    def puerta(self, m, x, y, z, w, h, n, rot=0.0):
        m.puerta(x, y, z, w, h, mat="Madera", marco=PIEDRA if n >= 3 else MADERA, arco=n >= 3, rot=rot, tinte=(0.36, 0.24, 0.14))

    def casa(self, m, x, y, w, d, h, n, rot=0.0, eje="x", puerta=True, ventanas=True, techo=None):
        e = self.est(n)
        with m.en(x, y, 0, rot):
            m.caja(0, 0, 0, w + 0.06, d + 0.06, Z0 + 0.08, PIEDRA, bis=False)
            m.caja(0, 0, Z0, w, d, h, e["muro"], bis=True)
            if n < 3:       # entramado de la casa encalada
                for sx in (-1, 1):
                    for sy in (-1, 1): m.caja(sx * (w / 2 - 0.03), sy * (d / 2 - 0.03), Z0, 0.07, 0.07, h, MADERA, bis=False)
                m.caja(0, -d / 2 - 0.005, Z0 + h - 0.06, w, 0.03, 0.06, MADERA, bis=False); m.caja(0, d / 2 + 0.005, Z0 + h - 0.06, w, 0.03, 0.06, MADERA, bis=False)
            if e["esquinas"]:
                for sx in (-1, 1):
                    for sy in (-1, 1):
                        for k in range(max(2, int(h / 0.16))):
                            a = 0.15 if k % 2 == 0 else 0.1
                            m.caja(sx * (w / 2 - a / 2 + 0.012), sy * (d / 2 - 0.1 / 2 + 0.012), Z0 + 0.16 * k, a, 0.1, 0.15, e["esquinas"], bis=False)
            hr = (d if eje == "x" else w) * 0.55
            top = self.tejado(m, -w / 2, -d / 2, w / 2, d / 2, Z0 + h, hr, n, eje)
            if n >= 3:      # chimenea de piedra
                cx = w / 2 - 0.18 if eje == "x" else 0.0
                cy = 0.0 if eje == "x" else d / 2 - 0.18
                m.caja(cx, cy, Z0 + h, 0.16, 0.16, hr + 0.18, PIEDRA, bis=False); m.caja(cx, cy, Z0 + h + hr + 0.18, 0.2, 0.2, 0.04, SILLAR, bis=False)
            if puerta: self.puerta(m, 0, -d / 2 - 0.005, Z0, min(0.24, w * 0.3), min(0.34, h * 0.62), n)
            if ventanas:
                for s in (-1, 1):
                    if w > 0.7: m.ventana(s * w * 0.3, -d / 2 - 0.005, Z0 + h * 0.5, 0.1, 0.13, PIEDRA if n >= 3 else MADERA, postigos=(0.30, 0.38, 0.28) if n < 5 else AZUL)
        return top

    def redonda(self, m, x, y, r, h, n, rot=0.0, porche=True, mat=None):
        """Casa redonda con techo cónico de paja y su porche."""
        e = self.est(min(n, 4))
        mat = mat or e["muro"]
        m.cil(x, y, 0, r + 0.04, Z0 + 0.06, PIEDRA, 16)
        m.cil(x, y, Z0, r, h, mat, 16)
        top = self.cono_paja(m, x, y, Z0 + h, r, r * 1.25 + 0.15)
        if porche:
            with m.en(x, y, 0, rot):
                m.caja(0, -r - 0.05, Z0, 0.34, 0.24, h * 0.92, mat, bis=False)
                m.tejado2(-0.2, -r - 0.2, 0.2, -r + 0.05, Z0 + h * 0.92, 0.17, PAJA, eje="y", alero=0.05, hileras=False, muro=mat)
                self.puerta(m, 0, -r - 0.175, Z0, 0.16, min(0.3, h * 0.7), n)
        return top

    def torre(self, m, x, y, w, h, n):
        """Torre redonda de piedra (de madera arriba en los primeros niveles). Devuelve la altura del adarve."""
        r = w / 2
        if n <= 2:
            m.cil(x, y, 0, r * 0.9, h * 0.45, PIEDRA, 14, r2=r * 0.84)
            z = h * 0.45
            for k in range(8):
                a = 2 * math.pi * (k + 0.5) / 8
                m.caja(x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a), z, 0.09, 0.09, h - z, MADERA, bis=False)
            m.cil(x, y, z, r * 0.74, h - z - 0.05, ("Madera", (0.55, 0.4, 0.25)), 10)
            m.cil(x, y, h - 0.05, r * 0.98, 0.08, MADERA, 14)
            for k in range(14):
                a = 360 * k / 14
                with m.en(x, y, h + 0.03, a): m.caja(r * 0.93, 0, 0, 0.06, 0.08, 0.24, MADERA, bis=False)
            return h + 0.03
        m.cil(x, y, 0, r, h, PIEDRA, 18, r2=r * 0.93)
        m.torno(x, y, [(r * 1.02, 0), (r * 1.02, 0.16), (r * 0.98, 0.2)], SILLAR, 18, False, abajo=False)
        for k in range(3):
            a = 2 * math.pi * (k + 0.25) / 3
            rr = r * (0.97 - 0.07 * 0.55)
            with m.en(x + rr * math.cos(a), y + rr * math.sin(a), h * 0.55, math.degrees(a) + 90): m.ventana(0, 0, 0, 0.06, 0.16, SILLAR)
        if n >= 5:
            for k in range(16):
                a = 360 * k / 16
                with m.en(x, y, h - 0.16, a): m.caja(r * 0.97, 0, 0, 0.12, 0.08, 0.16, SILLAR, bis=False)
        m.cil(x, y, h, r * 1.04 if n >= 5 else r * 0.95, 0.08, SILLAR, 18)
        m.almenas_r(x, y, h + 0.08, r * 1.04 if n >= 5 else r * 0.95, PIEDRA, n=12, alto=0.16, t=0.1)
        if n >= 4: m.torno(x, y, [(r * 0.94, h * 0.7), (r * 0.94, h * 0.7 + 0.05)], ("Liso", AZUL), 18, False, abajo=False)
        return h + 0.08

    def torrecilla(self, m, x, y, r, h, n):
        """Torreta con chapitel cónico de pizarra."""
        m.cil(x, y, 0, r, h, PIEDRA, 14, r2=r * 0.95)
        m.cil(x, y, h, r * 1.05, 0.06, SILLAR, 14)
        m.tejado_torre(x, y, h + 0.06, r * 1.1, r * 2.2, PIZARRA, 12, remate=("Metal", (0.75, 0.75, 0.78)))

    def emblema(self, m, x, y, z, r, rot=0.0, mat=("Liso", (0.93, 0.93, 0.9))):
        """El Círculo de los Nueve: nueve piedras en un anillo, de cara a −Y."""
        with m.en(x, y, z, rot, rx=90):
            m.torno(0, 0, [(r * 0.62, 0.0), (r * 0.78, 0.0), (r * 0.78, 0.012), (r * 0.62, 0.012)], mat, 18, False, abajo=False)
            for k in range(9):
                a = 2 * math.pi * k / 9 + math.pi / 2
                m.cil(r * 0.95 * math.cos(a), r * 0.95 * math.sin(a), 0.0, r * 0.15, 0.02, mat, 6)
            m.cil(0, 0, 0.0, r * 0.2, 0.02, mat, 8)

    def estandarte(self, m, x, y, z, h, rot=0.0):
        bandera(m, x, y, z, h, 0.32, 0.38, AZUL, rot, asta=MADERA, color2=None, emblema=lambda mm, a, b, c, r: self.emblema(mm, a, b, c, r))
        with m.en(x, y, z, rot): m.prisma([(0, h - 0.36), (0.38, h - 0.36 - 0.02), (0.38, h - 0.42), (0, h - 0.42)], -0.01, 0.01, ("Tela", VERDE))

    def pendon(self, m, x, y, z, w, l, rot=0.0):
        with m.en(x, y, z, rot):
            m.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, MADERA, bis=False)
            m.prisma([(-w / 2, -l), (-w / 4, -l - w * 0.18), (0, -l), (w / 4, -l - w * 0.18), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", AZUL))
            m.prisma([(-w / 2, -l + 0.03), (w / 2, -l + 0.03), (w / 2, -l + 0.07), (-w / 2, -l + 0.07)], -0.034, -0.03, ("Tela", VERDE))
            self.emblema(m, 0, -0.035, -l * 0.45, w * 0.3)

    def guerrero(self, m, x, y, z, h=0.55, rot=0.0, arma="arco"):
        if m.guardia(x, y, z, h, rot, arma): return
        figura(m, x, y, z, h, rot, VERDE, (0.52, 0.22, 0.15), casco=None if arma == "arco" else "conico", arma=arma,
               escudo=(AZUL, (0.9, 0.9, 0.85)) if arma == "lanza" else None, capa=AZUL if arma == "lanza" else None, pelo=PELIRROJO)

    def sabio(self, m, x, y, z, h=0.55, rot=0.0):
        tunica(m, x, y, z, h, rot, (0.9, 0.9, 0.86), capucha=True, baston=True, barba=(0.85, 0.85, 0.82))

    def obrero(self, m, x, y, z, rot=0.0):
        figura(m, x, y, z, 0.5, rot, (0.55, 0.45, 0.32), (0.4, 0.3, 0.2), casco=None, arma=None, pelo=PELIRROJO)

    def arbol(self, m, x, y, z, h=0.8): roble(m, x, y, z, h, h * 0.4)

    def adorno(self, m, x, y, z, n, rot=0.0):
        menhir(m, x, y, z, 0.55 + 0.04 * n, 0.18, rot, ("Roca", (0.6, 0.61, 0.6)), ("Liso", (0.25, 0.25, 0.27)))
        if n >= 7: self.emblema(m, x, y - 0.06, z + 0.3, 0.07, rot, ("Liso", AZUL))

    def farol(self, m, x, y, z, h=0.6):
        m.cil(x, y, z, 0.03, h, MADERA, 6)
        for k in range(4):
            a = k * math.pi / 2
            m.barra((x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), z + h), (x + 0.07 * math.cos(a), y + 0.07 * math.sin(a), z + h + 0.14), 0.012, "Metal")
        m.llama(x, y, z + h + 0.02, 0.05)

    def brasero(self, m, x, y, z, h=0.3, r=0.1):
        for k in range(3):
            a = 2 * math.pi * k / 3
            m.barra((x + r * 1.2 * math.cos(a), y + r * 1.2 * math.sin(a), z), (x + r * 0.5 * math.cos(a), y + r * 0.5 * math.sin(a), z + h * 0.8), 0.025, "Metal")
        m.torno(x, y, [(r * 0.4, z + h * 0.7), (r, z + h), (r * 0.9, z + h)], ("Metal", (0.3, 0.3, 0.32)), 8, True)
        m.llama(x, y, z + h * 0.95, r * 0.85)

    def tienda(self, m, x, y, z, w, d, h, rot=0.0, jefe=False):
        m.tienda(x, y, z, w, d, h, rot, tinte=AZUL if jefe else (0.62, 0.5, 0.36), ribete=("Tela", VERDE) if jefe else None)

    def cerca(self, m, a, b, n, h=0.3):
        a, b = Vector(a), Vector(b)
        if n >= 5:
            d = b - a; L = d.length; c = (a + b) / 2
            rot = math.degrees(math.atan2(d.y, d.x))
            m.caja(c.x, c.y, 0, L, 0.16, h + 0.05, PIEDRA, rot=rot)
            m.caja(c.x, c.y, h + 0.05, L, 0.2, 0.05, SILLAR, rot=rot, bis=False)
        else:       # seto de mimbre trenzado
            k = max(2, round((b - a).length / 0.22))
            for i in range(k + 1):
                q = a + (b - a) * i / k; m.cil(q.x, q.y, 0.02, 0.022, h + 0.06, MADERA, 5)
            for j in range(3):
                zz = 0.08 + (h - 0.05) * j / 2
                m.barra((a.x, a.y, zz), (b.x, b.y, zz), 0.05, ("Madera", (0.55, 0.42, 0.26)), seg=5)

    def silo(self, m, x, y, r, h, n):
        """Granero redondo sobre setas de piedra, con su cono de paja."""
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.torno(x + r * 0.7 * math.cos(a), y + r * 0.7 * math.sin(a), [(0.05, Z0), (0.04, Z0 + 0.12), (0.09, Z0 + 0.14), (0.09, Z0 + 0.17)], PIEDRA, 6, False)
        m.cil(x, y, Z0 + 0.17, r + 0.04, 0.04, MADERA, 14)
        m.cil(x, y, Z0 + 0.21, r, h * 0.7, ENCALADO if n < 3 else PIEDRA, 14)
        top = self.cono_paja(m, x, y, Z0 + 0.21 + h * 0.7, r, r * 1.1 + 0.1)
        m.puerta(x, y - r - 0.004, Z0 + 0.24, 0.12, 0.2, mat="Madera", marco=MADERA, tinte=(0.4, 0.28, 0.17))
        return top

    def maquina(self, m, x, y, z, rot=0.0, esc=1.0, n=1):
        """Mangonel: bastidor de roble, madeja de cuerda y el brazo con su cuchara."""
        with m.en(x, y, z, rot, esc=esc):
            for s in (-1, 1):
                m.caja(s * 0.26, 0, 0, 0.1, 1.0, 0.1, MADERA)
                m.barra((s * 0.26, -0.05, 0.1), (s * 0.26, -0.05, 0.62), 0.09, MADERA)
                m.barra((s * 0.26, 0.35, 0.1), (s * 0.26, -0.03, 0.6), 0.06, MADERA)
                m.rueda(s * 0.33, 0.36, 0.12, 0.12, 0.05, radios=6)
                m.rueda(s * 0.33, -0.36, 0.12, 0.12, 0.05, radios=6)
            for yy in (-0.42, 0.42): m.caja(0, yy, 0.0, 0.6, 0.1, 0.1, MADERA)
            m.caja(0, -0.05, 0.6, 0.66, 0.1, 0.09, MADERA)
            with m.en(0, 0.25, 0.22, 0, ry=90): m.cil(0, 0, -0.26, 0.08, 0.52, ("Paja", CUERDA), 10)
            m.barra((0, 0.25, 0.22), (0, -0.25, 0.85), 0.07, MADERA, 0.05)
            m.torno(0, -0.27, [(0.02, 0.83), (0.11, 0.86), (0.13, 0.95), (0.1, 0.95), (0.06, 0.88)], ("Madera", (0.36, 0.25, 0.15)), 9, True)
            m.esfera(0, -0.27, 0.93, 0.07, ROCA, 6, 4)
            if n >= 4:
                for s in (-1, 1): m.caja(s * 0.32, 0, 0.1, 0.02, 0.9, 0.04, "Metal", bis=False)

    def cultivo(self, m, x0, y0, x1, y1, n): cultivo(m, x0, y0, x1, y1, (0.92, 0.80, 0.46), 0.14 + 0.02 * n)

    def animales(self, m, x0, y0, x1, y1, n):
        self.cerca(m, (x0, y0, 0), (x1, y0, 0), 1, 0.22); self.cerca(m, (x0, y0, 0), (x0, y1, 0), 1, 0.22)
        for k in range(2 + n // 2):
            oveja(m, x0 + 0.2 + (x1 - x0 - 0.4) * ((k * 0.37) % 1), y0 + 0.2 + (y1 - y0 - 0.4) * ((k * 0.61) % 1), Z0, k * 70)
        if n >= 4: vaca(m, (x0 + x1) / 2, y1 - 0.25, Z0, 80, (0.62, 0.36, 0.22))

    def barco(self, m, x, y, z, largo, rot=0.0, n=3, forro=1.0, vela=True, cuadernas=False):
        m.casco(x, y, z, largo, largo * 0.38, largo * 0.21, rot=rot, forro=forro, cuadernas=cuadernas, cubierta=forro >= 1, tinte=self.casco_barco, raya=AZUL if n >= 3 else None, n=10)
        if vela and forro >= 1:
            with m.en(x, y, z, rot):
                hm = largo * 0.8
                m.cil(0, -largo * 0.04, largo * 0.15, 0.03, hm, MADERA, 7)
                m.barra((-largo * 0.28, -largo * 0.06, largo * 0.15 + hm * 0.92), (largo * 0.28, -largo * 0.06, largo * 0.15 + hm * 0.92), 0.04, MADERA)
                m.prisma([(-largo * 0.26, largo * 0.15 + hm * 0.92), (largo * 0.26, largo * 0.15 + hm * 0.92), (largo * 0.3, largo * 0.15 + hm * 0.35), (-largo * 0.3, largo * 0.15 + hm * 0.35)], -largo * 0.075, -largo * 0.065, ("Tela", self.vela))
                m.prisma([(-largo * 0.3, largo * 0.15 + hm * 0.5), (largo * 0.3, largo * 0.15 + hm * 0.5), (largo * 0.3, largo * 0.15 + hm * 0.58), (-largo * 0.3, largo * 0.15 + hm * 0.58)], -largo * 0.078, -largo * 0.074, ("Tela", AZUL))
                self.emblema(m, 0, -largo * 0.08, largo * 0.15 + hm * 0.72, largo * 0.09, 0, ("Liso", AZUL))

    def portal_mina(self, m, x, y, n):
        """La boca de la mina entre dos piedras con un dintel, como un dolmen."""
        m.caja(x, y + 0.22, 0, 0.5, 0.4, 0.72, ("Liso", HUECO), bis=False)
        for s in (-1, 1): m.caja(x + s * 0.32, y, 0, 0.16, 0.2, 0.8, ROCA, r=0.88)
        m.caja(x, y, 0.8, 0.95, 0.24, 0.16, ROCA, r=0.95)
        if n >= 3: m.caja(x, y - 0.13, 0.8, 0.5, 0.02, 0.03, ("Liso", (0.25, 0.25, 0.27)), bis=False)


K = Celta()


# ───────────────────────── edificios propios de Avalorn ─────────────────────────

def centro(m, n):
    """Salón del Rey: el gran salón de la Casa Caerwyn sobre su loma, que crece hasta castillo de torres redondas."""
    s = 3.86
    m.suelo(-s, -s, s, s, Z0, ("Hierba", (0.42, 0.55, 0.30)), 0.8)
    zl = 0.3 + 0.03 * n
    # la loma
    m.placa([(-3.1, -2.4), (-2.4, -3.1), (2.4, -3.1), (3.1, -2.4), (3.1, 2.6), (2.6, 3.2), (-2.6, 3.2), (-3.1, 2.6)], 0, zl, ("Hierba", (0.40, 0.52, 0.28)), ("Hierba", (0.44, 0.57, 0.31)))
    m.placa([(-0.6, -3.1), (0.6, -3.1), (0.5, -3.6), (-0.5, -3.6)], 0, 0.06, ("Losas", (0.6, 0.6, 0.58)))
    m.escalera(0, -3.08, 0.0, 1.2, 0.5, zl, ("Losas", (0.6, 0.6, 0.58)), 4)
    e = K.est(n)
    # el gran salón
    L, W = 3.6 if n >= 3 else 3.3, 1.8
    h = 1.15 + 0.09 * n
    yc = 0.6
    with m.en(0, yc, zl):
        m.caja(0, 0, 0, L + 0.1, W + 0.1, 0.12, PIEDRA, bis=False)
        m.caja(0, 0, 0.1, L, W, h, e["muro"])
        if n < 3:
            for k in range(7): m.caja(-L / 2 + L * k / 6, -W / 2 - 0.01, 0.1, 0.08, 0.06, h, MADERA, bis=False)
        if e["esquinas"]:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    for k in range(int(h / 0.18)): m.caja(sx * (L / 2 - 0.06), sy * (W / 2 - 0.05), 0.1 + 0.18 * k, 0.16 if k % 2 else 0.12, 0.12, 0.17, e["esquinas"], bis=False)
        if e["techo"] == PAJA: K.tejado_paja(m, -L / 2, -W / 2, L / 2, W / 2, 0.1 + h, W * 0.72, alero=0.18)
        else:
            m.tejado2(-L / 2, -W / 2, L / 2, W / 2, 0.1 + h, W * 0.62, PIZARRA, alero=0.1, muro=e["muro"])
            for sx in (-1, 1): m.caja(sx * (L / 2 - 0.2), 0, 0.1 + h, 0.24, 0.24, W * 0.62 + 0.35, PIEDRA, bis=False); m.caja(sx * (L / 2 - 0.2), 0, 0.1 + h + W * 0.62 + 0.35, 0.3, 0.3, 0.05, SILLAR, bis=False)
        # pórtico de entrada
        m.caja(0, -W / 2 - 0.22, 0.1, 0.8, 0.46, h * 0.82, e["muro"])
        if e["techo"] == PAJA: K.tejado_paja(m, -0.4, -W / 2 - 0.45, 0.4, -W / 2 + 0.02, 0.1 + h * 0.82, 0.32, alero=0.08)
        else: m.tejado2(-0.4, -W / 2 - 0.45, 0.4, -W / 2 + 0.02, 0.1 + h * 0.82, 0.3, PIZARRA, eje="y", alero=0.06, muro=e["muro"])
        m.puerta(0, -W / 2 - 0.455, 0.1, 0.36, 0.5, mat="Madera", marco=SILLAR if n >= 3 else MADERA, arco=n >= 3, tinte=(0.34, 0.22, 0.12))
        for k in (-1.3, -0.8, 0.8, 1.3):
            m.ventana(k, -W / 2 - 0.005, 0.1 + h * 0.45, 0.12, 0.22, SILLAR if n >= 3 else MADERA, arco=n >= 3, luz=True)
        if n >= 2:
            for sx in (-1, 1): K.pendon(m, sx * 0.55, -W / 2 - 0.02, 0.1 + h - 0.05, 0.3, 0.5)
        if n >= 4: K.emblema(m, 0, -W / 2 - 0.46, 0.1 + h * 0.82 - 0.12, 0.13)
    # casas redondas del recinto
    redondas = [(-2.35, -1.45, 0.45), (2.35, -1.45, 0.45), (-2.4, 2.35, 0.4), (2.4, 2.35, 0.4)]
    for k, (x, y, r) in enumerate(redondas[:2 if n < 4 else 4]):
        if n >= 5 and k < 2: continue          # su sitio lo ocupan las torres
        K.redonda(m, x, y, r, 0.5, n, rot=0 if y < 0 else 180)
    # cerca: empalizada, luego muralla de piedra seca, luego cortina almenada
    R = 3.2
    lados = [((-R, -R), (-0.75, -R)), ((0.75, -R), (R, -R)), ((R, -R), (R, R)), ((R, R), (-R, R)), ((-R, R), (-R, -R))]
    if n <= 2:
        for a, b in lados: m.empalizada((a[0], a[1], 0), (b[0], b[1], 0), zl, 0.5 + 0.05 * n, 0.12)
    else:
        hm = 0.45 + 0.07 * n
        for a, b in lados:
            A, B = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0)); d = B - A; c = (A + B) / 2
            rot = math.degrees(math.atan2(d.y, d.x))
            m.caja(c.x, c.y, zl, d.length + 0.2, 0.26, hm, PIEDRA, rot=rot)
            m.caja(c.x, c.y, zl + hm, d.length + 0.24, 0.3, 0.05, SILLAR, rot=rot, bis=False)
            if n >= 4:
                k = max(2, round(d.length / 0.3))
                for i in range(k):
                    t = (i + 0.5) / k
                    q = A + d * t
                    m.caja(q.x, q.y, zl + hm + 0.05, 0.14, 0.26, 0.14, PIEDRA, rot=rot, bis=False)
    # torres
    if n >= 3:
        zt = K.torre(m, -2.35, -2.35, 1.0 + 0.05 * n, 2.0 + 0.28 * n, n)
        if n >= 5: K.torrecilla(m, -2.35, -2.35, 0.3, zt - 0.05, n) if False else m.tejado_torre(-2.35, -2.35, zt + 0.14, 0.55, 0.85, PIZARRA, 12, remate=("Metal", (0.75, 0.75, 0.78)))
        else: K.guerrero(m, -2.35, -2.5, zt, 0.6, 10, "arco"); K.estandarte(m, -2.3, -2.2, zt, 1.0)
    if n >= 4:
        zt = K.torre(m, 2.35, -2.35, 1.0 + 0.05 * n, 2.0 + 0.28 * n, n)
        if n >= 5: m.tejado_torre(2.35, -2.35, zt + 0.14, 0.55, 0.85, PIZARRA, 12, remate=("Metal", (0.75, 0.75, 0.78)))
        else: K.guerrero(m, 2.35, -2.5, zt, 0.6, -10, "arco")
    # puerta del recinto
    if n >= 3:
        for sx in (-1, 1):
            m.cil(sx * 0.82, -R, zl, 0.34, 0.9 + 0.12 * n, PIEDRA, 14)
            m.almenas_r(sx * 0.82, -R, zl + 0.9 + 0.12 * n, 0.34, PIEDRA, n=8, alto=0.13, t=0.08)
            if n >= 6: m.tejado_torre(sx * 0.82, -R, zl + 0.9 + 0.12 * n + 0.1, 0.38, 0.6, PIZARRA, 10, remate=("Metal", (0.75, 0.75, 0.78)))
        m.arco(0, -R, zl, 1.3, 0.75 + 0.06 * n, 0.3, 0.7, 0.4, PIEDRA, intrados=SILLAR)
        if n >= 4: K.emblema(m, 0, -R - 0.16, zl + 0.62 + 0.06 * n, 0.13)
    else:
        for sx in (-1, 1): m.caja(sx * 0.75, -R, zl, 0.16, 0.16, 0.95, MADERA)
        m.caja(0, -R, zl + 0.85, 1.7, 0.14, 0.12, MADERA)
    # las piedras: dos erguidas junto a la escalera; desde el nivel 3, el círculo de los nueve en el patio
    for sx in (-1, 1): menhir(m, sx * 0.95, -3.45, 0.0, 0.6 + 0.04 * n, 0.2, sx * 8, ("Roca", (0.6, 0.61, 0.6)), ("Liso", (0.25, 0.25, 0.27)))
    if n >= 3:
        rc = 0.55 + 0.04 * n
        for k in range(9):
            a = 2 * math.pi * k / 9 + math.pi / 2
            menhir(m, 1.55 + rc * math.cos(a) * 0.0 + 0.0, 0, 0, 0, 0.0) if False else menhir(m, 0 + rc * math.cos(a), -1.75 + rc * math.sin(a) * 0.62, zl, 0.28 + 0.02 * n, 0.1, math.degrees(a) + 90, ("Roca", (0.6, 0.61, 0.6)))
        m.cil(0, -1.75, zl, 0.12, 0.12, ("Roca", (0.5, 0.5, 0.5)), 8)
        if n >= 6: m.esfera(0, -1.75, zl + 0.2, 0.07, BRILLO_DRUIDA, 8, 5)
    # la torre del homenaje detrás del salón
    if n >= 6:
        zt = K.torre(m, 0, 2.55, 1.25, 3.6 + 0.4 * (n - 6), n)
        m.tejado_torre(0, 2.55, zt + 0.14, 0.66, 1.1, PIZARRA, 14, remate=("Metal", (0.75, 0.75, 0.78)))
        K.estandarte(m, 0.0, 2.55, zt + 1.2, 0.8)
    if n >= 7:
        for x in (-2.4, 2.4):
            zt = K.torre(m, x, 2.4, 1.05, 3.0, n)
            m.tejado_torre(x, 2.4, zt + 0.14, 0.55, 0.9, PIZARRA, 12, remate="Oro")
    # robles, estandartes, hogueras
    for x, y, h in ((-3.45, 0.4, 1.0), (3.45, -0.2, 1.1), (-3.5, 3.35, 0.9), (3.45, 3.4, 0.95)):
        roble(m, x, y, 0.0 if abs(x) > 3.3 else zl, h, h * 0.4)
    K.estandarte(m, -1.15, -2.85, zl, 1.5 + 0.05 * n); K.estandarte(m, 1.15, -2.85, zl, 1.5 + 0.05 * n)
    if n >= 2: K.brasero(m, -0.55, -2.6, zl, 0.3); K.brasero(m, 0.55, -2.6, zl, 0.3)
    if n >= 3: K.guerrero(m, -0.45, -3.3, 0.0, 0.55, 0, "lanza"); K.guerrero(m, 0.45, -3.3, 0.0, 0.55, 0, "lanza")
    if n >= 5: K.sabio(m, 0.6, -1.45, zl, 0.55, -30)


def almacenOro(m, n):
    """Cámara del tesoro: la torre redonda del tesoro del clan (un broch), con los cofres y su guardia."""
    K.suelo(m, 3, n)
    r = 0.62 + 0.03 * n
    h = 0.75 + 0.18 * n
    y0 = 0.2
    m.cil(0, y0, 0, r + 0.08, 0.14, PIEDRA, 18)
    if n <= 2:
        m.cil(0, y0, 0.14, r, h, PIEDRA, 18)
        K.cono_paja(m, 0, y0, 0.14 + h, r, r * 1.25 + 0.15)
    else:
        m.cil(0, y0, 0.14, r, h, PIEDRA, 18, r2=r * 0.88)
        for k in range(1, 3 if n < 5 else 4):
            m.torno(0, y0, [(r * (1 - 0.12 * k * 0.3) + 0.01, 0.14 + h * k / 3.4), (r * (1 - 0.12 * k * 0.3) + 0.01, 0.14 + h * k / 3.4 + 0.04)], SILLAR, 18, False, abajo=False)
        zt = 0.14 + h
        m.cil(0, y0, zt, r * 0.92, 0.06, SILLAR, 18)
        if n >= 5: m.tejado_torre(0, y0, zt + 0.06, r * 0.98, r * 1.4, PIZARRA, 16, remate="Oro" if n >= 6 else ("Metal", (0.75, 0.75, 0.78)))
        else: m.almenas_r(0, y0, zt + 0.06, r * 0.9, PIEDRA, n=12, alto=0.14, t=0.09)
    m.caja(0, y0 - r + 0.02, 0.14, 0.3, 0.1, 0.42, ("Liso", HUECO), bis=False)
    m.puerta(0, y0 - r - 0.03, 0.14, 0.26, 0.4, mat="Madera", marco=SILLAR, arco=True, tinte=(0.32, 0.2, 0.12))
    for zz in (0.25, 0.45): m.caja(0, y0 - r - 0.05, 0.14 + zz, 0.28, 0.02, 0.03, "Metal", bis=False)
    for k in range(2 if n < 4 else 3):
        a = math.radians(-35 + 70 * k / max(1, (1 if n < 4 else 2)))
        m.ventana(r * math.sin(a) * 0.9, y0 - r * math.cos(a) * 0.9, 0.14 + h * 0.62, 0.07, 0.14, SILLAR, rot=math.degrees(a), luz=n >= 4)
    m.cofre(-0.95, -0.95, Z0, 0.36, 20); m.monedas(0.85, -0.95, Z0, 0.14 + 0.025 * n, 0.1 + 0.03 * n, 4 + n)
    if n >= 2: m.cofre(1.05, -0.45, Z0, 0.32, -40)
    if n >= 3: K.guerrero(m, -0.45, -0.85, Z0, 0.5, 0, "lanza")
    if n >= 4: K.guerrero(m, 0.45, -0.85, Z0, 0.5, 0, "lanza"); K.estandarte(m, -1.15, 1.15, Z0, 1.3)
    if n >= 5: K.estandarte(m, 1.15, 1.15, Z0, 1.3); m.cofre(-1.1, -0.45, Z0, 0.32, 55, False)
    if n >= 6:
        K.brasero(m, -1.15, -1.15, Z0); K.brasero(m, 1.15, -1.15, Z0)
        for k in range(3): m.torno(-0.5 + 0.5 * k, -1.2, [(0.06, Z0), (0.08, Z0 + 0.012), (0.06, Z0 + 0.024)], "Oro", 10, False)      # torques de oro
    if n >= 7: K.emblema(m, 0, y0 - r - 0.04, 0.14 + h * 0.85, 0.12, 0, ("Oro", (1.0, 0.77, 0.3)))


def cuartel(m, n):
    """Campo de armas: el patio de los clanes con las dianas de los arqueros largos, la casa larga y la cerca."""
    n2 = {1: 1, 2: 2, 3: 4, 4: 5, 5: 7}[n]
    K.suelo(m, 3, 1, ("Tierra", (0.55, 0.5, 0.40)))
    s = 1.18
    for a, b in (((-s, s), (s, s)), ((-s, -s), (-s, s)), ((s, -s), (s, s)), ((-s, -s), (-0.4, -s)), ((0.4, -s), (s, -s))):
        K.cerca(m, (a[0], a[1], 0), (b[0], b[1], 0), n2, 0.32 + 0.03 * n)
    zc = K.casa(m, 0.18, 0.72, 1.45, 0.6, 0.5 + 0.05 * n, n2)
    # dianas de paja
    for k in range(1 + min(2, n // 2)):
        x = 0.8 - 0.42 * k
        m.barra((x, 0.1, Z0), (x, 0.05, Z0 + 0.45), 0.03, "Madera"); m.barra((x, 0.25, Z0), (x, 0.1, Z0 + 0.4), 0.03, "Madera")
        with m.en(x, 0.08, Z0 + 0.42, 0, rx=80):
            m.cil(0, 0, 0, 0.17, 0.06, PAJA, 12)
            m.cil(0, 0, 0.06, 0.11, 0.004, ("Liso", (0.85, 0.2, 0.15)), 12); m.cil(0, 0, 0.064, 0.05, 0.004, ("Liso", (0.95, 0.9, 0.8)), 10)
    K.guerrero(m, 0.1, -0.75, Z0, 0.5, 180 + 15, "arco")
    if n >= 2: K.guerrero(m, -0.25, -0.78, Z0, 0.5, 180 - 10, "arco")
    if n >= 3: K.guerrero(m, -0.7, -0.3, Z0, 0.5, 60, "lanza"); m.maniqui(-0.75, 0.1, Z0, 0.5)
    m.caja(-0.65, -0.75, Z0 + 0.3, 0.5, 0.05, 0.05, "Madera", bis=False)
    for k in range(4): m.lanza(-0.85 + 0.13 * k, -0.77, Z0, 0.6, rx=-8)
    for k in range(min(4, 1 + n)): escudo_redondo(m, -0.95 + 0.2 * k, 0.32, Z0, 0.1, 0, -14, AZUL, (0.9, 0.9, 0.85) if k % 2 else None)
    if n >= 2: K.estandarte(m, 1.05, -1.0, Z0, 1.2)
    if n >= 3:
        zt = K.torre(m, -0.95, 0.92, 0.5, 1.15 + 0.12 * n, 3)
        K.guerrero(m, -0.95, 0.87, zt, 0.45, 20, "arco")
    if n >= 4: K.brasero(m, 0.55, -1.0, Z0); K.pendon(m, 0, 0.415, Z0 + 0.5, 0.26, 0.3)
    if n >= 5:
        zt = K.torre(m, 1.0, -0.95, 0.5, 1.4, 5); m.tejado_torre(1.0, -0.95, zt + 0.14, 0.32, 0.5, PIZARRA, 10, remate=("Metal", (0.75, 0.75, 0.78)))
        K.adorno(m, 1.0, -0.3, Z0, 7)


def guarida(m, n):
    """Bosque sagrado: el claro de los robles donde viven las bestias, con su cueva, el altar y los postes tallados."""
    K.suelo(m, 4, 1)
    m.cil(0, 0.1, Z0, 1.25, 0.012, ("Tierra", (0.5, 0.45, 0.35)), 22)
    # robles en corro
    N = 7 + 2 * n
    for k in range(N):
        a = 2 * math.pi * (k + 0.5) / N + math.pi / 2
        if abs(math.sin(a) + 1) < 0.25: continue          # la entrada, al frente
        x, y = 1.55 * math.cos(a), 0.1 + 1.5 * math.sin(a)
        roble(m, x, y, Z0, 0.95 + 0.12 * ((k * 3) % 4) * 0.5 + 0.08 * n, 0.32)
    # la cueva en el peñasco
    m.roca(0.15, 0.85, Z0, 0.85, 0.55, 0.85 + 0.12 * n, ("Roca", (0.5, 0.52, 0.5)), irr=0.2)
    m.roca(-0.7, 0.75, Z0, 0.38, 0.32, 0.55, ("Roca", (0.5, 0.52, 0.5)), irr=0.25); m.roca(0.95, 0.55, Z0, 0.3, 0.3, 0.45, ("Roca", (0.5, 0.52, 0.5)), irr=0.25)
    m.caja(0.15, 0.36, Z0, 0.5, 0.3, 0.5, ("Liso", HUECO), bis=False)
    for s in (-1, 1): m.caja(0.15 + s * 0.3, 0.3, Z0, 0.12, 0.14, 0.6, ROCA, r=0.85)
    m.caja(0.15, 0.3, Z0 + 0.58, 0.8, 0.2, 0.12, ROCA, r=0.9)
    # hierba, huesos y el abrevadero
    m.cil(-0.6, -0.35, Z0, 0.2, 0.08, PIEDRA, 10); m.cil(-0.6, -0.35, Z0 + 0.05, 0.16, 0.02, ("Agua", MAR), 10)
    for k in range(3 + n): m.barra((0.35 + 0.12 * (k % 3), -0.3 - 0.12 * (k // 3), Z0 + 0.03), (0.47 + 0.12 * (k % 3), -0.26 - 0.14 * (k // 3), Z0 + 0.03), 0.035, ("Liso", CREMA))
    # postes tallados en la entrada
    for sx in (-1, 1):
        m.cil(sx * 0.5, -1.55, Z0, 0.07, 1.0 + 0.15 * n, MADERA, 8)
        for k in range(3): m.torno(sx * 0.5, -1.55, [(0.075, Z0 + 0.3 + 0.25 * k), (0.085, Z0 + 0.34 + 0.25 * k), (0.075, Z0 + 0.38 + 0.25 * k)], ("Liso", AZUL if k % 2 else VERDE), 8, False, abajo=False)
        m.esfera(sx * 0.5, -1.55, Z0 + 1.05 + 0.15 * n, 0.09, ("Liso", CREMA), 7, 5, sz=1.2)      # calavera de ciervo
        for t in (-1, 1): m.barra((sx * 0.5, -1.55, Z0 + 1.1 + 0.15 * n), (sx * 0.5 + t * 0.18, -1.55, Z0 + 1.35 + 0.15 * n), 0.025, ("Liso", CREMA))
    if n >= 2:
        for k in range(6):
            a = math.pi * (0.15 + 0.7 * k / 5) + math.pi
            menhir(m, 1.05 * math.cos(a) * 1.1, 0.1 + 0.95 * math.sin(a) * 0.8 - 0.1, Z0, 0.4, 0.13, math.degrees(a) + 90, ("Roca", (0.6, 0.61, 0.6)))
        m.cil(-0.15, -0.55, Z0, 0.22, 0.14, ("Roca", (0.55, 0.55, 0.55)), 9)         # altar
        m.esfera(-0.15, -0.55, Z0 + 0.2, 0.06, BRILLO_DRUIDA, 7, 4)
        K.estandarte(m, -1.65, -1.65, Z0, 1.4); K.estandarte(m, 1.65, -1.65, Z0, 1.4)
    if n >= 3:
        K.sabio(m, 0.3, -0.7, Z0, 0.55, 20)
        for x in (-1.0, 1.0): K.farol(m, x, -1.2, Z0, 0.55)
        for k in range(5):      # muérdago que brilla en los robles del fondo
            a = math.pi * (0.25 + 0.5 * k / 4)
            m.esfera(1.55 * math.cos(a), 0.1 + 1.5 * math.sin(a), Z0 + 0.95, 0.06, BRILLO_DRUIDA, 6, 4)


def biblioteca(m, n):
    """Casa de los bardos: la gran casa redonda donde se guardan los cantos, con sus piedras de ogam y el patio del fuego."""
    K.suelo(m, 4, 5)
    m.cil(0, 0.35, Z0, 1.2, 0.08, ("Losas", (0.62, 0.63, 0.62)), 20)
    r = 1.05
    m.cil(0, 0.35, Z0 + 0.08, r, 0.75, PIEDRA, 22)
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        m.caja(r * 1.0 * math.cos(a), 0.35 + r * 1.0 * math.sin(a), Z0 + 0.08, 0.1, 0.1, 0.75, SILLAR, bis=False)
    m.torno(0, 0.35, [(r * 0.86, Z0 + 0.83), (r + 0.18, Z0 + 0.76), (r + 0.19, Z0 + 0.87), (r * 0.42, Z0 + 1.72), (0.18, Z0 + 2.0), (0.0, Z0 + 2.05)], PAJA, 22, True)
    m.cil(0, 0.35, Z0 + 1.95, 0.2, 0.25, PIEDRA, 10); m.llama(0, 0.35, Z0 + 2.18, 0.05)
    # porche
    m.caja(0, 0.35 - r - 0.12, Z0 + 0.08, 0.55, 0.4, 0.7, PIEDRA)
    m.tejado2(-0.3, 0.35 - r - 0.36, 0.3, 0.35 - r + 0.1, Z0 + 0.78, 0.26, PAJA, eje="y", alero=0.06, hileras=False, muro=PIEDRA)
    m.puerta(0, 0.35 - r - 0.325, Z0 + 0.08, 0.26, 0.42, mat="Madera", marco=SILLAR, arco=True, tinte=(0.32, 0.2, 0.12))
    K.emblema(m, 0, 0.35 - r - 0.36, Z0 + 0.85, 0.11, 0, ("Liso", AZUL))
    for k in range(5):
        a = math.radians(-70 + 35 * k)
        if abs(a) < 0.3: continue
        m.ventana(r * math.sin(a), 0.35 - r * math.cos(a), Z0 + 0.42, 0.08, 0.16, SILLAR, rot=math.degrees(a), arco=True, luz=True)
    # piedras de ogam y bancos en el patio
    for k, x in enumerate((-1.55, -1.05, 1.05, 1.55)):
        menhir(m, x, -1.45 + 0.1 * (k % 2), Z0, 0.55 + 0.08 * (k % 2), 0.16, 0, ("Roca", (0.6, 0.61, 0.6)), ("Liso", (0.25, 0.25, 0.27)))
    hoguera(m, -1.2, -0.75, Z0, 0.11)
    for x, y, r_ in ((-1.6, -0.75, 90), (-1.2, -0.35, 0)): m.caja(x, y, Z0, 0.34 if r_ == 0 else 0.1, 0.1 if r_ == 0 else 0.34, 0.12, MADERA)
    K.sabio(m, -0.85, -0.75, Z0, 0.5, 90)
    tunica(m, -1.55, -0.4, Z0, 0.5, -120, (0.25, 0.42, 0.62), capucha=False)
    with m.en(-1.5, -0.55, Z0 + 0.1):        # el arpa del bardo
        m.barra((0, 0, 0), (0.0, 0.0, 0.3), 0.03, "Madera"); m.barra((0, 0, 0.3), (0.14, 0, 0.22), 0.03, "Madera"); m.barra((0.14, 0, 0.22), (0.02, 0, 0.02), 0.025, "Madera")
    K.redonda(m, 1.35, 1.35, 0.38, 0.45, 4, rot=180, porche=False)
    K.redonda(m, -1.45, 1.4, 0.32, 0.42, 4, rot=180, porche=False)
    roble(m, 1.55, -0.45, Z0, 0.95, 0.36)
    K.estandarte(m, -0.75, -1.7, Z0, 1.4); K.estandarte(m, 0.75, -1.7, Z0, 1.4)


def alquimia(m, n):
    """Caldero de los druidas: la cabaña de piedra, el gran caldero verde, las hierbas y las piedras que brillan."""
    K.suelo(m, 4, n)
    K.redonda(m, -0.85, 0.85, 0.62, 0.55 + 0.04 * n, max(3, n), rot=200)
    # el caldero
    with m.en(0.35, -0.25, Z0):
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.3
            m.barra((0.42 * math.cos(a), 0.42 * math.sin(a), 0), (0, 0, 0.85), 0.05, MADERA)
        m.barra((0, 0, 0.85), (0, 0, 0.55), 0.015, "Metal")
        hoguera(m, 0, 0, 0.0, 0.16)
        r = 0.24 + 0.02 * n
        m.torno(0, 0, [(r * 0.5, 0.12), (r, 0.22), (r * 1.02, 0.38), (r * 0.9, 0.48), (r * 0.95, 0.5)], ("Metal", (0.18, 0.18, 0.2)), 12, True)
        m.cil(0, 0, 0.44, r * 0.88, 0.02, BRILLO_DRUIDA, 12)
        for k in range(3 + n): m.esfera(0.12 * math.cos(k * 2.1), 0.12 * math.sin(k * 2.1), 0.5 + 0.06 * (k % 3), 0.03 + 0.008 * (k % 2), BRILLO_DRUIDA, 6, 4)
    # secadero de hierbas
    for x in (0.85, 1.55): m.barra((x, 0.9, Z0), (x, 0.9, Z0 + 0.7), 0.04, MADERA)
    m.barra((0.8, 0.9, Z0 + 0.66), (1.6, 0.9, Z0 + 0.66), 0.03, MADERA)
    for k in range(7):
        m.torno(0.9 + 0.1 * k, 0.9, [(0.0, Z0 + 0.62), (0.035, Z0 + 0.5), (0.02, Z0 + 0.42)], ("Hoja", (0.38 + 0.04 * (k % 3), 0.5, 0.25)), 6, True, abajo=False)
    for k in range(4): m.anfora(0.95 + 0.17 * k, 0.45, Z0, 0.22, (0.5, 0.45, 0.38))
    m.caja(1.25, 0.1, Z0, 0.6, 0.3, 0.3, MADERA)
    for k in range(4): m.cil(1.0 + 0.16 * k, 0.1, Z0 + 0.3, 0.04, 0.1, ("Brillo", (0.4 + 0.15 * k, 0.9, 0.6)), 6)
    K.sabio(m, -0.2, -0.45, Z0, 0.55, -50)
    # piedras que brillan
    nk = 3 + n
    for k in range(nk):
        a = math.pi * (1.1 + 0.8 * k / max(1, nk - 1))
        x, y = 0.35 + 1.25 * math.cos(a) * 1.05, -0.25 + 1.2 * math.sin(a) * 0.9
        if x < -1.75 or y < -1.75: continue
        menhir(m, x, y, Z0, 0.45 + 0.04 * n, 0.14, math.degrees(a) + 90, ("Roca", (0.58, 0.6, 0.6)), BRILLO_DRUIDA if n >= 2 else None)
    if n >= 2: K.estandarte(m, 1.65, -1.65, Z0, 1.3)
    if n >= 3:      # la torre de la vidente
        zt = K.torre(m, 1.25, 1.35, 0.62, 1.5 + 0.18 * n, 4)
        m.esfera(1.25, 1.35, zt + 0.3, 0.12, BRILLO_DRUIDA, 8, 5)
        for k in range(4): m.barra((1.25 + 0.2 * math.cos(k * 1.57), 1.35 + 0.2 * math.sin(k * 1.57), zt + 0.1), (1.25, 1.35, zt + 0.42), 0.02, "Metal")
    if n >= 4: tunica(m, 0.9, -0.55, Z0, 0.5, 30, (0.85, 0.85, 0.8), capucha=True)
    if n >= 5: K.estandarte(m, -1.65, -1.65, Z0, 1.3); roble(m, -1.55, -0.35, Z0, 1.0, 0.36)


def torre(m, n):
    """Torre de los arqueros largos: torre redonda con su guarnición."""
    K.suelo(m, 3, n)
    w = 1.2 + 0.03 * n
    h = 1.5 + 0.17 * n
    zt = K.torre(m, 0, 0, w, h, n)
    m.puerta(0, -w / 2 + (0.0 if n <= 2 else 0.04) - 0.02, 0.02, 0.24, 0.32, mat="Madera", marco=SILLAR if n >= 3 else MADERA, arco=n >= 3, tinte=(0.34, 0.22, 0.12))
    K.guerrero(m, -0.25, -0.25, zt, 0.6, 20, "arco")
    if n >= 2: K.guerrero(m, 0.28, -0.22, zt, 0.6, -20, "arco")
    if n >= 4: K.guerrero(m, -0.25, 0.28, zt, 0.6, -70, "arco")
    if n >= 3: K.brasero(m, 0.1, 0.15, zt, 0.28, 0.1); K.pendon(m, 0, -w / 2 * 0.93 - 0.03, h * 0.62, 0.3, 0.45)
    if n >= 6:      # torreta de la escalera, con su chapitel
        K.torrecilla(m, w * 0.42, w * 0.42, 0.24, h + 0.35, n)
    if n >= 7: K.estandarte(m, -w * 0.3, w * 0.3, zt, 1.0)
    m.barril(1.05, -1.0, Z0); m.caja_madera(-1.08, -1.05, Z0, 0.26, 10)
    for k in range(min(5, n)): m.lanza(0.85 + 0.06 * k, -0.95, Z0, 0.5, rx=-12, ry=5 * k - 10)
    if n >= 2: K.estandarte(m, -1.15, 1.1, Z0, 1.3)
    if n >= 5: roble(m, 1.05, 1.05, Z0, 0.8, 0.3)


def especial(m, n):
    """El Círculo de los Nueve: nueve piedras en corro alrededor del altar; golpea a todos los que se acercan."""
    K.suelo(m, 4, n)
    m.cil(0, 0, Z0, 1.62, 0.06, ("Hierba", (0.38, 0.5, 0.27)), 26)
    m.torno(0, 0, [(1.0, Z0 + 0.06), (1.62, Z0 + 0.06), (1.62, Z0 + 0.1), (1.0, Z0 + 0.1)], ("Losas", (0.6, 0.6, 0.6)), 26, False, abajo=False)
    R = 1.3
    hh = 0.75 + 0.1 * n
    for k in range(9):
        a = 2 * math.pi * k / 9 + math.pi / 2
        x, y = R * math.cos(a), R * math.sin(a)
        menhir(m, x, y, Z0 + 0.06, hh, 0.26, math.degrees(a) + 90, ("Roca", (0.6, 0.61, 0.6)), BRILLO_DRUIDA if n >= 2 else ("Liso", (0.25, 0.25, 0.27)))
    if n >= 4:      # dinteles entre las piedras (trilitos)
        for k in range(9):
            a0, a1 = 2 * math.pi * k / 9 + math.pi / 2, 2 * math.pi * (k + 1) / 9 + math.pi / 2
            p0 = (R * math.cos(a0), R * math.sin(a0)); p1 = (R * math.cos(a1), R * math.sin(a1))
            c = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
            m.caja(c[0], c[1], Z0 + 0.06 + hh + 0.06, math.dist(p0, p1) + 0.12, 0.2, 0.14, ("Roca", (0.6, 0.61, 0.6)), rot=math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0])))
    # el altar con la piedra del poder
    m.cil(0, 0, Z0 + 0.06, 0.36, 0.22, ("Roca", (0.52, 0.53, 0.52)), 10)
    m.cil(0, 0, Z0 + 0.28, 0.3, 0.06, ("Roca", (0.6, 0.6, 0.6)), 10)
    hc = 0.3 + 0.06 * n
    m.torno(0, 0, [(0.0, Z0 + 0.34), (0.11, Z0 + 0.34 + hc * 0.3), (0.08, Z0 + 0.34 + hc * 0.85), (0.0, Z0 + 0.34 + hc)], ("Brillo", (0.45, 0.9, 1.0)), 6, False)
    if n >= 3:
        m.torno(0, 0, [(0.62, Z0 + 0.065), (0.66, Z0 + 0.065), (0.66, Z0 + 0.075), (0.62, Z0 + 0.075)], BRILLO_DRUIDA, 24, False, abajo=False)
        K.sabio(m, 0.0, -0.62, Z0 + 0.06, 0.55, 0)
    if n >= 5:
        for k in range(9):
            a = 2 * math.pi * (k + 0.5) / 9 + math.pi / 2
            m.esfera(0.95 * math.cos(a), 0.95 * math.sin(a), Z0 + 0.2, 0.05, BRILLO_DRUIDA, 6, 4)
    for x, y in ((-1.6, -1.6), (1.6, -1.6), (-1.6, 1.6), (1.6, 1.6)):
        roble(m, x, y, Z0, 0.85 + 0.05 * n, 0.24)
    if n >= 2: K.estandarte(m, -1.75, -0.8, Z0, 1.3); K.estandarte(m, 1.75, -0.8, Z0, 1.3)


def muro_poste(m, n, puerto=False):
    if puerto: n += 1
    h = 0.48 + 0.055 * n
    if n == 1:      # empalizada sobre un talud
        m.caja(0, 0, 0, 0.6, 0.6, 0.14, ("Hierba", (0.42, 0.55, 0.3)), r=0.8)
        m.cil(0, 0, 0.1, 0.12, h + 0.25, MADERA, 8); m.cono(0, 0, h + 0.35, 0.12, 0.14, MADERA, 8)
        return
    mt = PIEDRA if n < 6 else SILLAR
    m.caja(0, 0, 0, 0.62, 0.62, 0.14, ROCA if puerto else PIEDRA, r=0.92)
    m.cil(0, 0, 0.08, 0.3, h + 0.12, mt, 12)
    zc = h + 0.2
    m.cil(0, 0, zc, 0.33, 0.05, SILLAR, 12)
    if n <= 3:
        m.almenas_r(0, 0, zc + 0.05, 0.31, mt, n=6, alto=0.12, t=0.08, pretil=0.04)
    else:
        m.almenas_r(0, 0, zc + 0.05, 0.31, mt, n=8, alto=0.13, t=0.08, pretil=0.06)
        if n >= 5: m.tejado_torre(0, 0, zc + 0.12, 0.25, 0.32 + 0.04 * n, PIZARRA, 10, remate=("Metal", (0.75, 0.75, 0.78)) if n < 7 else "Oro")
    if n >= 4: m.torno(0, 0, [(0.305, h * 0.6), (0.305, h * 0.6 + 0.05)], ("Liso", AZUL), 12, False, abajo=False)


def muro_tramo(m, n, puerto=False):
    if puerto: n += 1
    h = 0.48 + 0.055 * n
    L = 0.6
    if n == 1:
        m.caja(0.5, 0, 0, L, 0.5, 0.12, ("Hierba", (0.42, 0.55, 0.3)), r=0.75)
        for k in range(5):
            x = 0.22 + 0.14 * k
            hh = h + 0.12 * (1 + 0.1 * ((k * 7) % 3))
            m.cil(x, 0, 0.08, 0.06, hh, MADERA, 6); m.cono(x, 0, 0.08 + hh, 0.06, 0.1, MADERA, 6)
        m.barra((0.18, -0.07, 0.35), (0.82, -0.07, 0.35), 0.04, MADERA)
        return
    mt = PIEDRA if n < 6 else SILLAR
    m.caja(0.5, 0, 0, L, 0.42, 0.12, ROCA if puerto else PIEDRA, bis=False)
    m.caja(0.5, 0, 0.1, L, 0.32, h - 0.1, mt, bis=False)
    m.caja(0.5, 0, h, L, 0.38, 0.05, SILLAR, bis=False)
    if n >= 3:
        for s in (-1, 1):
            for k in (-1, 1): m.caja(0.5 + k * 0.15, s * 0.13, h + 0.05, 0.14, 0.1, 0.12, mt, bis=False)
    if n >= 7: m.caja(0.5, 0, h * 0.65, L, 0.34, 0.05, ("Liso", AZUL), bis=False)


# ── puerto ──

def capitania(m, n):
    """Casa del puerto: el salón del señor del puerto con su torre redonda, sobre el muelle."""
    K.suelo(m, 6, n, ("Hierba", (0.42, 0.55, 0.30)))
    s = 2.88
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -2.1, 0.1, 0.8)
    mt = MADERA if n < 2 else PIEDRA
    m.caja(0, -2.02, 0, 2 * s - 0.04, 0.2, 0.22, mt)
    for x in (-2.0, 0, 2.0): m.caja(x, -2.45, 0, 0.62, 0.78, 0.22, mt); m.bolardo(x - 0.2, -2.72, 0.22, 0.16, MADERA if n < 3 else PIEDRA); m.bolardo(x + 0.2, -2.72, 0.22, 0.16, MADERA if n < 3 else PIEDRA)
    K.barco(m, -1.0, -2.46, 0.02, 0.9, 90, n, vela=False); K.barco(m, 1.0, -2.46, 0.02, 0.9, 90, n, vela=n >= 3)
    m.placa([(-2.6, -1.85), (2.6, -1.85), (2.6, 2.6), (-2.6, 2.6)], 0, 0.12, ("Losas", (0.62, 0.63, 0.62)) if n >= 3 else ("Tierra", (0.55, 0.5, 0.42)))
    # el salón
    h = 0.85 + 0.08 * n
    zc = K.casa(m, -0.35, 0.65, 2.6, 1.3, h, n + 1, puerta=False)
    m.puerta(-0.35, 0.0, Z0, 0.34, 0.5, mat="Madera", marco=SILLAR if n >= 2 else MADERA, arco=n >= 2, tinte=(0.32, 0.2, 0.12))
    if n >= 2:
        for sx in (-1, 1): K.pendon(m, -0.35 + sx * 0.5, -0.01, Z0 + h - 0.05, 0.28, 0.45)
    # la torre redonda del vigía
    zt = K.torre(m, 1.65, 1.0, 1.0 + 0.05 * n, 1.8 + 0.25 * n, n + 1)
    if n >= 3: m.tejado_torre(1.65, 1.0, zt + 0.14, 0.58, 0.9, PIZARRA, 12, remate=("Metal", (0.75, 0.75, 0.78)))
    else: K.guerrero(m, 1.65, 0.85, zt, 0.6, 0, "arco"); K.brasero(m, 1.75, 1.15, zt, 0.28)
    # casas redondas de los marineros
    K.redonda(m, -2.05, -1.1, 0.42, 0.48, n, rot=0)
    if n >= 2: K.redonda(m, 0.95, -1.15, 0.38, 0.45, n, rot=0)
    if n >= 3: K.casa(m, -2.05, 1.9, 0.9, 0.7, 0.55, n, rot=90)
    # mercancía, redes, estandartes
    for k in range(2 + n): m.caja_madera(-1.2 + 0.28 * (k % 4), -1.5 - 0.26 * (k // 4), Z0 + 0.06, 0.24, 13 * k)
    m.barril(2.1, -1.5, Z0 + 0.06); m.cuerda(2.4, -1.25, Z0 + 0.06, 0.14); m.red(1.85, -0.35, Z0 + 0.06, 0.6, 0.55)
    K.estandarte(m, -0.95, -1.75, Z0 + 0.06, 1.5 + 0.05 * n); K.estandarte(m, 0.25, -1.75, Z0 + 0.06, 1.5 + 0.05 * n)
    if n >= 2: K.farol(m, -2.55, -1.75, Z0 + 0.06, 0.6); K.farol(m, 2.55, -1.75, Z0 + 0.06, 0.6)
    if n >= 3: K.guerrero(m, -0.75, -0.35, Z0 + 0.06, 0.55, 0, "lanza"); K.guerrero(m, 0.05, -0.35, Z0 + 0.06, 0.55, 0, "lanza")
    if n >= 4: m.grua(2.35, -1.75, Z0, 1.3, 0.5, 30, "caja", True); K.adorno(m, -2.5, 0.25, Z0, 7)
    if n >= 5: roble(m, -2.45, 2.4, Z0, 0.95, 0.34); K.sabio(m, -0.35, -1.0, Z0 + 0.06, 0.55, 10)


def faro(m, n):
    """El faro de la Costa del Cuervo: torre redonda de piedra sobre las rocas, con la hoguera arriba."""
    K.suelo(m, 4, 3, ("Hierba", (0.42, 0.55, 0.30)))
    for x, y, r, h in ((-1.3, -1.25, 0.42, 0.42), (1.35, -1.2, 0.36, 0.36), (-1.4, 1.2, 0.3, 0.3), (1.35, 1.35, 0.36, 0.34), (0.2, -1.5, 0.3, 0.2)):
        m.roca(x, y, 0, r, r * 0.9, h, ("Roca", ROCA_NEGRA), irr=0.25)
    m.roca(0, 0.05, 0, 1.2, 1.15, 0.35, ("Roca", (0.42, 0.42, 0.42)), irr=0.12, plano=True)
    h = 2.3 + 0.7 * n
    r = 0.62
    m.cil(0, 0.05, 0.3, r, h, PIEDRA, 18, r2=r * 0.8)
    for k in range(n + 1): m.torno(0, 0.05, [(r * (1 - 0.2 * (0.3 + k * 0.7 / (n + 1))) + 0.01, 0.3 + h * (0.3 + k * 0.7 / (n + 1))), (r * (1 - 0.2 * (0.3 + k * 0.7 / (n + 1))) + 0.01, 0.34 + h * (0.3 + k * 0.7 / (n + 1)))], SILLAR, 18, False, abajo=False)
    if n >= 2: m.torno(0, 0.05, [(r * 0.93, 0.3 + h * 0.2), (r * 0.93, 0.3 + h * 0.2 + 0.1)], ("Liso", AZUL), 18, False, abajo=False)
    m.puerta(0, 0.05 - r + 0.0, 0.3, 0.24, 0.38, mat="Madera", marco=SILLAR, arco=True, tinte=(0.32, 0.2, 0.12))
    for k in range(3): m.ventana(0, 0.05 - r * (1 - 0.2 * (0.35 + 0.2 * k)) - 0.005, 0.3 + h * (0.35 + 0.2 * k), 0.07, 0.16, SILLAR, luz=True)
    zt = 0.3 + h
    m.cil(0, 0.05, zt, r * 0.95, 0.08, SILLAR, 18)
    m.almenas_r(0, 0.05, zt + 0.08, r * 0.92, PIEDRA, n=10, alto=0.14, t=0.09)
    if n >= 3:      # linterna con su chapitel
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.caja(0.3 * math.cos(a), 0.05 + 0.3 * math.sin(a), zt + 0.08, 0.06, 0.06, 0.55, PIEDRA, bis=False)
        m.cil(0, 0.05, zt + 0.63, 0.4, 0.06, SILLAR, 12)
        m.tejado_torre(0, 0.05, zt + 0.69, 0.42, 0.55, PIZARRA, 12, remate=("Metal", (0.75, 0.75, 0.78)))
    K.brasero(m, 0, 0.05, zt + 0.08, 0.3, 0.2)
    m.llama(0, 0.05, zt + 0.4, 0.2)
    if n >= 2: K.estandarte(m, 1.0, -0.65, 0.3, 1.3); K.redonda(m, -1.05, 0.95, 0.36, 0.42, 4, rot=135, porche=False)
    lena(m, 0.9, 0.7, 0.3, 6, 30)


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
PIEZA = PiezaCelta
