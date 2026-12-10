# -*- coding: utf-8 -*-
"""
Los edificios de Nordmark (la ciudad de los Kjellar y el puerto de Stormulf), estilo «nordico»: la gran aldea de casas
largas de troncos sobre zócalo de piedra, con techos de turba (de tablillas en los niveles altos) y los maderos del
hastial cruzados y tallados, la empalizada de estacas, las piedras rúnicas, los escudos colgados, los pinos y los
drakkar. Rojo de los Kjellar. El canon pide una Germania, no un reino vikingo genérico: nada de cascos con cuernos.
(Propuesta, no canon: la arquitectura, el emblema de las dos hachas cruzadas y cómo crece cada edificio.)
Los llama blender_edificios_imperio.py con --estilo nordico.
"""
import math
from civ_comun import *
import civ_comun as C

ROJO = (0.55, 0.16, 0.12)
OCRE = (0.78, 0.55, 0.22)
TRONCO = ("Troncos", (0.58, 0.42, 0.27))
TRONCO_OSC = ("Troncos", (0.40, 0.29, 0.19))
PIEDRA = ("Mamposteria", (0.52, 0.51, 0.49))
TURBA = ("Hierba", (0.31, 0.38, 0.19))     # musgo apagado: más claro parecía plástico verde lima
TABLILLA = ("Teja", (0.42, 0.31, 0.22))
MADERA = ("Madera", (0.48, 0.33, 0.20))
TABLA = ("Madera", (0.58, 0.43, 0.27))
ROCA = ("Roca", (0.43, 0.43, 0.42))
RUBIO = (0.78, 0.60, 0.30)
BRILLO_SEID = ("Brillo", (0.62, 0.55, 1.0))


class PiezaNordica(PiezaCiv):
    def cara(self, pts, mat, *a, **k):
        if isinstance(mat, tuple) and len(mat) == 3 and not isinstance(mat[0], str): mat = ("Madera", mat)      # un color suelto: madera pintada
        return super().cara(pts, mat, *a, **k)


class Nordico(Kit):
    estilo = "nordico"
    piedra, roca, bloque, madera, paja = PIEDRA, ROCA, ("Sillar", (0.56, 0.56, 0.54)), MADERA, ("Paja", (0.66, 0.55, 0.32))
    pavimento = TABLA
    tierra = ("Tierra", (0.45, 0.38, 0.28))
    color, acento = ROJO, (0.92, 0.88, 0.80)
    vela, casco_barco = (0.66, 0.20, 0.17), (0.30, 0.22, 0.15)
    agua = (0.30, 0.50, 0.58)

    def est(self, n):
        e = dict(muro=TRONCO, zocalo=PIEDRA, marco=MADERA, techo=TURBA, acento=ROJO, tallas=False, cabezas=False)
        if n >= 3: e.update(tallas=True)
        if n >= 5: e.update(techo=TABLILLA, cabezas=True)
        if n >= 7: e.update(muro=TRONCO_OSC)
        return e

    def suelo(self, m, tam, n, mat=None):
        s = tam / 2 - 0.12
        m.suelo(-s, -s, s, s, Z0, mat or ("Hierba", (0.38, 0.45, 0.28)), 0.5)
        if n >= 3:      # bordillo de troncos
            for sg in (-1, 1):
                m.tronco((-s, sg * (s - 0.05), Z0 + 0.04), (s, sg * (s - 0.05), Z0 + 0.04), 0.045, 6)
                m.tronco((sg * (s - 0.05), -s + 0.1, Z0 + 0.04), (sg * (s - 0.05), s - 0.1, Z0 + 0.04), 0.045, 6)
        return Z0

    # ── piezas ──
    def cabeza(self, m, x, y, z, rot=0.0, esc=1.0, mat=None, dorada=False):
        """Cabeza tallada de dragón (o de caballo) al final de un madero; mira a −Y."""
        mt = "Oro" if dorada else (mat or MADERA)
        with m.en(x, y, z, rot, esc=esc):
            m.barra((0, 0.0, 0.0), (0, -0.06, 0.1), 0.05, mt, 0.045)
            m.caja(0, -0.11, 0.08, 0.05, 0.12, 0.05, mt, bis=False)
            m.prisma([(-0.025, 0.12), (0.025, 0.12), (0.0, 0.2)], -0.08, -0.06, mt)
            m.caja(0, -0.15, 0.06, 0.04, 0.06, 0.02, mt, bis=False)

    def hastial(self, m, x, y0, y1, z, h, s, e, alero=0.12):
        """Los maderos del hastial, cruzados sobre el caballete (y con cabezas talladas en los niveles altos). s: a qué lado."""
        ym = (y0 + y1) / 2
        k = h / ((y1 - y0) / 2)
        for yy, d in ((y0 - alero, 1), (y1 + alero, -1)):
            za = z - alero * k
            sobre = 0.18
            fin = (x + s * 0.02, ym - d * sobre, z + h + sobre * k * 0.9)
            m.barra((x + s * 0.02, yy, za), fin, 0.05, ROJO if e["tallas"] and e["cabezas"] else MADERA)
            if e["cabezas"]: self.cabeza(m, fin[0], fin[1], fin[2] - 0.02, 0 if d > 0 else 180, 0.9, ROJO, dorada=False)
            elif e["tallas"]: m.esfera(fin[0], fin[1], fin[2], 0.035, MADERA, 6, 4)

    def tejado(self, m, x0, y0, x1, y1, z, h, n, eje="x", alero=0.12):
        """A dos aguas, muy pendiente: turba gruesa o tablillas, y los maderos del hastial cruzados."""
        if eje == "y":
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            with m.en(xm, ym, 0, 90): return self.tejado(m, y0 - ym, x0 - xm, y1 - ym, x1 - xm, z, h, n, "x", alero)
        e = self.est(n)
        ym = (y0 + y1) / 2; hy = (y1 - y0) / 2; k = h / hy; za = z - alero * k
        X0, X1 = x0 - alero * 0.6, x1 + alero * 0.6
        if e["techo"] == TURBA:
            m.faldon((X0, y0 - alero, za), (X1, y0 - alero, za), (X1, ym, z + h), (X0, ym, z + h), TURBA, grosor=0.08, hileras=False)
            m.faldon((X1, y1 + alero, za), (X0, y1 + alero, za), (X0, ym, z + h), (X1, ym, z + h), TURBA, grosor=0.08, hileras=False)
            m.barra((X0, ym, z + h + 0.07), (X1, ym, z + h + 0.07), 0.12, ("Hierba", (0.36, 0.44, 0.22)), seg=6)
            for xx in (X0 + 0.15, (X0 + X1) / 2, X1 - 0.18):        # matas en la turba
                if X1 - X0 > 0.7: m.mata(xx, ym - hy * 0.45, za + (h + alero * k) * 0.5, 0.06, (0.32, 0.45, 0.2), flores=(0.95, 0.9, 0.5) if n >= 2 else None)
        else:
            m.faldon((X0, y0 - alero, za), (X1, y0 - alero, za), (X1, ym, z + h), (X0, ym, z + h), TABLILLA, paso=0.12)
            m.faldon((X1, y1 + alero, za), (X0, y1 + alero, za), (X0, ym, z + h), (X1, ym, z + h), TABLILLA, paso=0.12)
            m.barra((X0, ym, z + h + 0.04), (X1, ym, z + h + 0.04), 0.08, ("Madera", (0.34, 0.24, 0.15)), seg=6)
        for xx, s in ((x0, -1), (x1, 1)):
            m.nueva()
            q = [(xx, y0, z), (xx, ym, z + h), (xx, y1, z)]
            m.cara(q if s < 0 else list(reversed(q)), TABLA)
            for j in range(-2, 3):      # tablas verticales del hastial
                yy = ym + j * hy * 0.3
                hh = h * (1 - abs(yy - ym) / hy)
                if hh > 0.05: m.caja(xx + s * 0.012, yy, z, 0.012, 0.03, hh * 0.95, MADERA, bis=False)
            self.hastial(m, X0 if s < 0 else X1, y0, y1, z, h, s, e, alero)
        return z + h

    def puerta(self, m, x, y, z, w, h, n, rot=0.0):
        e = self.est(n)
        with m.en(x, y, z, rot):
            m.caja(0, 0, 0, w, 0.03, h, ("Madera", (0.36, 0.25, 0.15)), bis=False)
            for s in (-1, 1): m.caja(s * (w / 2 + 0.035), -0.02, 0, 0.07, 0.07, h + 0.05, ROJO if e["tallas"] else MADERA, bis=False)
            m.caja(0, -0.02, h, w + 0.2, 0.08, 0.07, ROJO if e["tallas"] else MADERA, bis=False)
            for zz in (0.25, 0.65): m.caja(0, -0.02, h * zz, w * 0.9, 0.012, 0.025, "Metal", bis=False)
            if n >= 4:      # cornamenta sobre la puerta
                m.caja(0, -0.04, h + 0.1, 0.06, 0.03, 0.05, ("Liso", CREMA), bis=False)
                for s in (-1, 1):
                    m.barra((s * 0.02, -0.04, h + 0.12), (s * 0.12, -0.05, h + 0.24), 0.018, ("Liso", CREMA))
                    m.barra((s * 0.07, -0.045, h + 0.17), (s * 0.06, -0.05, h + 0.26), 0.014, ("Liso", CREMA))

    def casa(self, m, x, y, w, d, h, n, rot=0.0, eje="x", puerta=True, ventanas=True, techo=None):
        """Casa larga: troncos sobre un zócalo de piedra, paredes bajas y un tejado grande y pendiente."""
        e = self.est(n)
        with m.en(x, y, 0, rot):
            m.caja(0, 0, 0, w + 0.08, d + 0.08, Z0 + 0.12, PIEDRA, bis=False)
            m.caja(0, 0, Z0 + 0.12, w, d, h - 0.12, e["muro"], bis=True)
            for sx in (-1, 1):
                for sy in (-1, 1): m.cil(sx * (w / 2 - 0.02), sy * (d / 2 - 0.02), Z0 + 0.1, 0.05, h - 0.08, MADERA, 7)
            hr = (d if eje == "x" else w) * 0.78
            top = self.tejado(m, -w / 2, -d / 2, w / 2, d / 2, Z0 + h, hr, n, eje)
            if puerta: self.puerta(m, 0, -d / 2 - 0.005, Z0 + 0.1, min(0.24, w * 0.28), min(0.32, h * 0.8 + 0.05), n)
            if e["tallas"] and w > 0.8:      # escudos colgados de la pared
                for k, sx in enumerate((-1, 1)):
                    escudo_redondo(m, sx * w * 0.3, -d / 2 - 0.035, Z0 + h * 0.3, 0.1, 0, -90 + 90, ROJO if k == 0 else (0.85, 0.8, 0.7), (0.85, 0.8, 0.7) if k == 0 else ROJO)
            if n >= 2:      # humero
                m.caja(w * 0.2 if eje == "x" else 0, 0 if eje == "x" else d * 0.2, Z0 + h + hr * 0.6, 0.12, 0.12, hr * 0.5, TABLA, bis=False)
        return top

    def cabana(self, m, x, y, w, d, n, rot=0.0):
        """Choza hundida: el tejado de turba llega hasta el suelo."""
        with m.en(x, y, 0, rot):
            m.caja(0, 0, 0, w, d, Z0 + 0.05, PIEDRA, bis=False)
            self.tejado(m, -w / 2, -d / 2, w / 2, d / 2, Z0 + 0.04, d * 0.8, min(n, 4))
            self.puerta(m, -w / 2 - 0.01, 0, Z0, 0.16, 0.26, n, rot=-90)

    def torre(self, m, x, y, w, h, n):
        """Torre de troncos: armazón con riostras en los primeros niveles, cerrada después, con su plataforma y su techo."""
        e = self.est(n)
        s = w / 2
        z0 = 0.0
        if n >= 3:
            m.caja(x, y, 0, w + 0.12, w + 0.12, 0.3, PIEDRA, r=0.92); z0 = 0.3
        for sx in (-1, 1):
            for sy in (-1, 1): m.cil(x + sx * s * 0.86, y + sy * s * 0.86, z0, 0.07, h - z0, MADERA, 8)
        if n <= 2:
            for r_ in (0, 90, 180, 270):
                with m.en(x, y, 0, r_):
                    m.barra((-s * 0.86, -s * 0.86, z0 + 0.15), (s * 0.86, -s * 0.86, h - 0.3), 0.05, MADERA)
                    m.barra((s * 0.86, -s * 0.86, z0 + 0.15), (-s * 0.86, -s * 0.86, h - 0.3), 0.05, MADERA)
            m.cil(x, y, z0, 0.03, h, MADERA, 5)
        else:
            m.caja(x, y, z0, w * 0.82, w * 0.82, h - z0 - 0.05, e["muro"])
            for r_ in (0, 90):
                with m.en(x, y, 0, r_): m.ventana(0, -w * 0.41 - 0.005, h * 0.62, 0.06, 0.16, MADERA)
        m.caja(x, y, h - 0.06, w + 0.24, w + 0.24, 0.1, TABLA)
        for r_ in (0, 90, 180, 270):        # baranda de estacas
            with m.en(x, y, 0, r_):
                for k in range(7):
                    xx = -s - 0.08 + (w + 0.16) * k / 6
                    m.cil(xx, -s - 0.08, h + 0.04, 0.03, 0.24, MADERA, 5); m.cono(xx, -s - 0.08, h + 0.28, 0.03, 0.06, MADERA, 5)
                m.barra((-s - 0.08, -s - 0.08, h + 0.2), (s + 0.08, -s - 0.08, h + 0.2), 0.03, MADERA)
        if n >= 5:      # tejadillo sobre cuatro postes
            for sx in (-1, 1):
                for sy in (-1, 1): m.cil(x + sx * (s + 0.02), y + sy * (s + 0.02), h + 0.04, 0.035, 0.62, MADERA, 6)
            self.tejado(m, x - s - 0.05, y - s - 0.05, x + s + 0.05, y + s + 0.05, h + 0.66, w * 0.55, n)
        return h + 0.04

    def emblema(self, m, x, y, z, r, rot=0.0, mat=("Liso", (0.08, 0.07, 0.07)), filo=("Metal", (0.8, 0.8, 0.82))):
        """Dos hachas cruzadas, de cara a −Y."""
        with m.en(x, y, z, rot):
            for s in (-1, 1):
                with m.en(0, 0, 0, 0, ry=s * 38):
                    m.caja(0, -0.006, -r, r * 0.12, 0.012, 2 * r, mat, bis=False)
                    m.prisma([(0, r * 0.5), (s * r * 0.6, r * 0.95), (s * r * 0.66, r * 0.25), (0, r * 0.38)], -0.02, -0.004, filo)

    def estandarte(self, m, x, y, z, h, rot=0.0):
        bandera(m, x, y, z, h, 0.3, 0.3, ROJO, rot, asta=MADERA, forma="cola", emblema=lambda mm, a, b, c, r: self.emblema(mm, a, b, c, r * 1.1, 0, ("Liso", (0.08, 0.07, 0.07)), ("Liso", (0.92, 0.88, 0.80))))

    def pendon(self, m, x, y, z, w, l, rot=0.0):
        with m.en(x, y, z, rot):
            m.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, MADERA, bis=False)
            m.prisma([(-w / 2, -l), (0, -l - w * 0.5), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", ROJO))
            self.emblema(m, 0, -0.035, -l * 0.45, w * 0.3, 0, ("Liso", (0.08, 0.07, 0.07)), ("Liso", (0.92, 0.88, 0.80)))

    def guerrero(self, m, x, y, z, h=0.55, rot=0.0, arma="hacha"):
        if m.guardia(x, y, z, h, rot, arma): return
        figura(m, x, y, z, h, rot, (0.45, 0.34, 0.23), ROJO, casco="conico" if arma != "jabalina" else None, arma=arma if arma != "lanza" else "hacha",
               escudo=(ROJO, (0.88, 0.84, 0.74)) if arma in ("hacha", "lanza") else None, capa=(0.36, 0.29, 0.21), pelo=RUBIO)

    def sabio(self, m, x, y, z, h=0.55, rot=0.0):
        tunica(m, x, y, z, h, rot, (0.18, 0.20, 0.32), capucha=True, baston=True)

    def obrero(self, m, x, y, z, rot=0.0):
        figura(m, x, y, z, 0.5, rot, (0.55, 0.46, 0.33), (0.36, 0.28, 0.2), casco=None, arma=None, pelo=RUBIO)

    def arbol(self, m, x, y, z, h=0.8): pino(m, x, y, z, h * 1.2, h * 0.3)

    def adorno(self, m, x, y, z, n, rot=0.0):
        """Piedra rúnica con la serpiente pintada de rojo."""
        hh = 0.5 + 0.04 * n
        with m.en(x, y, z, rot):
            m.caja(0, 0, 0, 0.32, 0.12, hh, ("Roca", (0.6, 0.6, 0.58)), r=0.85)
            m.torno(0, 0, [(0.13, hh), (0.08, hh + 0.08), (0.0, hh + 0.1)], ("Roca", (0.6, 0.6, 0.58)), 6, True, abajo=False)
            pts = [(-0.1, 0.06), (-0.12, hh * 0.5), (-0.07, hh * 0.85), (0.02, hh * 0.95), (0.1, hh * 0.75), (0.11, hh * 0.35), (0.06, 0.08)]
            for a, b in zip(pts, pts[1:]): m.barra((a[0], -0.065, a[1]), (b[0], -0.065, b[1]), 0.03, ("Liso", ROJO))
            for k in range(3): m.caja(-0.03 + 0.03 * k, -0.065, hh * (0.35 + 0.12 * k), 0.06, 0.006, 0.012, ("Liso", (0.12, 0.1, 0.1)), bis=False)
            if n >= 7: m.esfera(0, -0.06, hh * 0.6, 0.04, "Oro", 6, 4)

    def farol(self, m, x, y, z, h=0.6):
        m.cil(x, y, z, 0.03, h, MADERA, 6)
        m.torno(x, y, [(0.03, z + h), (0.07, z + h + 0.1), (0.06, z + h + 0.12)], ("Metal", (0.3, 0.3, 0.32)), 7, True)
        m.llama(x, y, z + h + 0.08, 0.05)

    def brasero(self, m, x, y, z, h=0.3, r=0.1):
        m.cil(x, y, z, 0.03, h * 0.8, MADERA, 6)
        for k in range(6):
            a = 2 * math.pi * k / 6
            m.barra((x, y, z + h * 0.75), (x + r * math.cos(a), y + r * math.sin(a), z + h), 0.016, "Metal")
        m.llama(x, y, z + h * 0.85, r * 0.85)

    def tienda(self, m, x, y, z, w, d, h, rot=0.0, jefe=False):
        m.tienda(x, y, z, w, d, h, rot, tinte=ROJO if jefe else (0.70, 0.60, 0.44), ribete=("Tela", (0.85, 0.8, 0.7)) if jefe else None)
        if jefe:
            with m.en(x, y, z, rot):
                for yy, rr in ((-d / 2 - 0.06, 180), (d / 2 + 0.06, 0)): self.cabeza(m, 0, yy, h + 0.04, rr, 0.8, ROJO)

    def cerca(self, m, a, b, n, h=0.3):
        m.empalizada(a, b, Z0, h + (0.12 if n >= 5 else 0), 0.1)
        if n >= 5:
            a, b = Vector(a), Vector(b)
            m.barra((a.x, a.y, Z0 + 0.1), (b.x, b.y, Z0 + 0.1), 0.06, MADERA)

    def silo(self, m, x, y, r, h, n):
        """Despensa alzada sobre postes (contra la humedad y los ratones), de troncos y con su tejado."""
        w = r * 1.6
        for sx in (-1, 1):
            for sy in (-1, 1):
                m.caja(x + sx * w * 0.38, y + sy * w * 0.38, Z0, 0.07, 0.07, 0.2, MADERA, bis=False)
                m.cil(x + sx * w * 0.38, y + sy * w * 0.38, Z0 + 0.2, 0.08, 0.04, PIEDRA, 7)
        m.caja(x, y, Z0 + 0.24, w + 0.08, w + 0.08, 0.05, TABLA, bis=False)
        m.caja(x, y, Z0 + 0.29, w, w, h * 0.6, self.est(n)["muro"])
        top = self.tejado(m, x - w / 2, y - w / 2, x + w / 2, y + w / 2, Z0 + 0.29 + h * 0.6, w * 0.6, n, alero=0.07)
        m.puerta(x, y - w / 2 - 0.004, Z0 + 0.3, 0.12, 0.2, mat="Madera", marco=MADERA, tinte=(0.4, 0.28, 0.17))
        m.barra((x - 0.05, y - w / 2 - 0.25, Z0), (x - 0.05, y - w / 2 - 0.02, Z0 + 0.3), 0.04, MADERA)
        return top

    def maquina(self, m, x, y, z, rot=0.0, esc=1.0, n=1):
        """Lanzarrocas: brazo largo sobre un caballete de troncos; se tira de las cuerdas del extremo corto."""
        with m.en(x, y, z, rot, esc=esc):
            for s in (-1, 1):
                m.tronco((s * 0.3, -0.45, 0.06), (s * 0.3, 0.45, 0.06), 0.06, 7)
                m.tronco((s * 0.28, -0.4, 0.08), (s * 0.2, 0.0, 0.85), 0.05, 7)
                m.tronco((s * 0.28, 0.4, 0.08), (s * 0.2, 0.0, 0.85), 0.05, 7)
            for yy in (-0.4, 0.4): m.tronco((-0.32, yy, 0.12), (0.32, yy, 0.12), 0.045, 6)
            m.barra((-0.26, 0, 0.85), (0.26, 0, 0.85), 0.05, MADERA)
            m.tronco((0, 0.5, 0.55), (0, -0.62, 1.15), 0.05, 7)
            for k in range(4 + n // 2):
                xx = -0.12 + 0.24 * k / (3 + n // 2)
                m.barra((0, 0.48, 0.56), (xx, 0.62, 0.1), 0.012, ("Paja", CUERDA))
            m.barra((0, -0.62, 1.15), (0, -0.7, 0.75), 0.012, ("Paja", CUERDA))
            m.esfera(0, -0.7, 0.72, 0.08, ROCA, 6, 4)
            if n >= 4:
                for s in (-1, 1): escudo_redondo(m, s * 0.33, -0.25, 0.1, 0.1, 90 * s, 0, ROJO, (0.88, 0.84, 0.74))

    def cultivo(self, m, x0, y0, x1, y1, n):
        cultivo(m, x0, y0, x1, (y0 + y1) / 2 + 0.1, (0.88, 0.78, 0.45), 0.14)
        # secaderos de heno
        yy = (y0 + y1) / 2 + 0.32
        for k in range(1 + min(2, n // 2)):
            xa = x0 + 0.15 + 0.62 * k
            for xx in (xa, xa + 0.48): m.cil(xx, yy, Z0, 0.02, 0.42, MADERA, 5)
            for zz in (0.14, 0.26, 0.38): m.barra((xa, yy, Z0 + zz), (xa + 0.48, yy, Z0 + zz), 0.02, MADERA)
            m.prisma([(xa + 0.02, Z0 + 0.06), (xa + 0.46, Z0 + 0.06), (xa + 0.46, Z0 + 0.4), (xa + 0.02, Z0 + 0.4)], yy - 0.05, yy + 0.05, ("Paja", (0.74, 0.66, 0.36)))

    def animales(self, m, x0, y0, x1, y1, n):
        self.cerca(m, (x0, y0, 0), (x1, y0, 0), 1, 0.2)
        for k in range(1 + n // 2):
            vaca(m, x0 + 0.25 + (x1 - x0 - 0.5) * ((k * 0.43) % 1), y0 + 0.3 + (y1 - y0 - 0.5) * ((k * 0.67) % 1), Z0, k * 65, (0.42, 0.28, 0.18) if k % 2 else (0.25, 0.2, 0.17))
        for k in range(2): oveja(m, x0 + 0.3 + 0.4 * k, y1 - 0.15, Z0, 30 + 90 * k, (0.75, 0.72, 0.66))

    def barco(self, m, x, y, z, largo, rot=0.0, n=3, forro=1.0, vela=True, cuadernas=False):
        """Drakkar: casco largo y bajo, la cabeza de dragón en la proa, la fila de escudos y la vela a rayas."""
        L = largo / 2; puntal = largo * 0.16
        m.casco(x, y, z, largo, largo * 0.26, puntal, rot=rot, forro=forro, cuadernas=cuadernas, cubierta=forro >= 1, tinte=self.casco_barco, raya=ROJO if n >= 3 else None, n=12)
        if forro < 1: return
        with m.en(x, y, z, rot):
            zb = puntal * 1.35
            pts = [(0, -L - 0.02, zb + 0.2), (0, -L - 0.1, zb + 0.32), (0, -L - 0.12, zb + 0.45), (0, -L - 0.08, zb + 0.55)]
            for a, b in zip(pts, pts[1:]): m.barra(a, b, largo * 0.03, ROJO if n >= 3 else MADERA, largo * 0.025)
            self.cabeza(m, 0, -L - 0.08, zb + 0.52, 0, largo * 0.55, ROJO if n >= 3 else MADERA, dorada=n >= 5)
            ys = [(0, L + 0.02, puntal * 1.5 + 0.15), (0, L + 0.1, puntal * 1.5 + 0.3), (0, L + 0.06, puntal * 1.5 + 0.42)]
            for a, b in zip(ys, ys[1:]): m.barra(a, b, largo * 0.028, MADERA, largo * 0.02)
            for k in range(5):      # escudos en la borda
                t = -0.55 + 1.1 * k / 4
                for s in (-1, 1):
                    mm = largo * 0.26 / 2 * (1 - abs(t) ** 2.2) + 0.01
                    escudo_redondo(m, s * (mm + 0.005), -t * L * 0.9, puntal * 0.86 - largo * 0.04, largo * 0.045, 90 * s, 0, ROJO if (k + (s > 0)) % 2 else (0.88, 0.84, 0.74), None)
            if vela:
                hm = largo * 0.75
                m.cil(0, 0, puntal * 0.4, 0.025, hm, MADERA, 7)
                m.barra((-largo * 0.25, -0.02, puntal * 0.4 + hm * 0.92), (largo * 0.25, -0.02, puntal * 0.4 + hm * 0.92), 0.035, MADERA)
                for k in range(6):
                    xa, xb = -largo * 0.23 + largo * 0.46 * k / 6, -largo * 0.23 + largo * 0.46 * (k + 1) / 6
                    m.prisma([(xa, puntal * 0.4 + hm * 0.92), (xb, puntal * 0.4 + hm * 0.92), (xb * 1.1, puntal * 0.4 + hm * 0.35), (xa * 1.1, puntal * 0.4 + hm * 0.35)], -0.05, -0.04, ("Tela", ROJO if k % 2 == 0 else (0.88, 0.84, 0.74)))

    def portal_mina(self, m, x, y, n):
        m.caja(x, y + 0.22, 0, 0.5, 0.4, 0.72, ("Liso", HUECO), bis=False)
        for s in (-1, 1): m.tronco((x + s * 0.3, y, 0.0), (x + s * 0.3, y, 0.82), 0.07, 8)
        m.tronco((x - 0.45, y, 0.8), (x + 0.45, y, 0.8), 0.07, 8)
        if n >= 3:
            for s in (-1, 1): self.cabeza(m, x + s * 0.45, y, 0.78, 90 * s, 0.9, ROJO)
        if n >= 5: self.emblema(m, x, y - 0.08, 0.98, 0.1)


K = Nordico()


# ───────────────────────── edificios propios de Nordmark ─────────────────────────

def torre_escalonada(m, x, y, a, z, pisos, n):
    """Cuerpos cuadrados que menguan hacia arriba, cada uno con tejados a dos aguas cruzados (cuatro hastiales con
    cabezas talladas) y una aguja de tablillas encima."""
    e = K.est(n)
    for k in range(pisos):
        hc = 0.5 - 0.07 * k
        m.caja(x, y, z, a, a, hc, e["muro"], bis=True)
        for sx in (-1, 1):
            for sy in (-1, 1): m.cil(x + sx * (a / 2 - 0.02), y + sy * (a / 2 - 0.02), z, 0.04, hc, ROJO if e["tallas"] else MADERA, 6)
        with m.en(x, y, 0):
            K.tejado(m, -a / 2, -a / 2, a / 2, a / 2, z + hc, a * 0.5, n, alero=0.1)
            K.tejado(m, -a / 2, -a / 2, a / 2, a / 2, z + hc, a * 0.5, n, eje="y", alero=0.1)
        if k == 0: K.pendon(m, x, y - a / 2 - 0.12, z + hc - 0.02, 0.22, 0.32)
        z += hc + a * 0.28
        a *= 0.72
    m.caja(x, y, z - 0.05, a, a, 0.3, e["muro"])
    hs = 0.7 + 0.12 * n
    m.cono(x, y, z + 0.25, a * 0.62, hs, TABLILLA, 8)
    m.cil(x, y, z + 0.2 + hs, 0.025, 0.28, "Oro" if n >= 7 else "Metal", 6)
    m.esfera(x, y, z + 0.5 + hs, 0.06, "Oro" if n >= 7 else ("Liso", ROJO), 8, 6)
    return z + 0.56 + hs


def salon(m, x, y, L, W, h, n, rot=0.0, pisos=False):
    """La gran casa larga del Consejo, con el porche de postes tallados."""
    e = K.est(n)
    with m.en(x, y, 0, rot):
        m.caja(0, 0, 0, L + 0.14, W + 0.14, Z0 + 0.16, PIEDRA, bis=False)
        m.caja(0, 0, Z0 + 0.16, L, W, h - 0.16, e["muro"], bis=True)
        for k in range(9):
            xx = -L / 2 + L * k / 8
            for sy in (-1, 1): m.cil(xx, sy * (W / 2 + 0.02), Z0 + 0.12, 0.055, h - 0.1, ROJO if e["tallas"] and k % 2 == 0 else MADERA, 8)
        top = K.tejado(m, -L / 2, -W / 2, L / 2, W / 2, Z0 + h, W * 0.85, n, alero=0.18)
        if pisos:       # torre de tejados escalonados, como las iglesias de madera: que el salón se vea desde lejos
            top = torre_escalonada(m, 0, 0, W * 0.62, Z0 + h + W * 0.42, 2 if pisos is True else pisos, n)
        # porche
        m.caja(0, -W / 2 - 0.3, Z0 + 0.06, 1.0, 0.6, 0.06, TABLA, bis=False)
        for sx in (-1, 1):
            m.cil(sx * 0.45, -W / 2 - 0.55, Z0 + 0.06, 0.06, h * 0.95, ROJO if e["tallas"] else MADERA, 8)
            if e["tallas"]:
                for k in range(3): m.torno(sx * 0.45, -W / 2 - 0.55, [(0.065, Z0 + 0.2 + 0.2 * k), (0.075, Z0 + 0.25 + 0.2 * k), (0.065, Z0 + 0.3 + 0.2 * k)], ("Liso", OCRE), 8, False, abajo=False)
        K.tejado(m, -0.55, -W / 2 - 0.62, 0.55, -W / 2 + 0.05, Z0 + h * 0.95, 0.38, n, eje="y", alero=0.06)
        K.puerta(m, 0, -W / 2 - 0.005, Z0 + 0.16, 0.36, 0.5, n)
        if n >= 3:
            for sx in (-1, 1): K.pendon(m, sx * 0.85, -W / 2 - 0.02, Z0 + h - 0.05, 0.3, 0.45)
        if e["tallas"]:
            for k, xx in enumerate((-1.6, -1.2, 1.2, 1.6)):
                if abs(xx) < L / 2 - 0.1: escudo_redondo(m, xx, -W / 2 - 0.08, Z0 + h * 0.35, 0.12, 0, 0, ROJO if k % 2 else (0.88, 0.84, 0.74), (0.88, 0.84, 0.74) if k % 2 else ROJO)
    return top


def centro(m, n):
    """Gran salón del Consejo: la casa larga más grande, sobre la loma, donde se reúne el Consejo de los Clanes."""
    s = 3.86
    m.suelo(-s, -s, s, s, Z0, ("Hierba", (0.38, 0.45, 0.28)), 0.8)
    zl = 0.32 + 0.03 * n
    m.placa([(-3.0, -2.2), (-2.2, -3.0), (2.2, -3.0), (3.0, -2.2), (3.0, 2.5), (2.4, 3.1), (-2.4, 3.1), (-3.0, 2.5)], 0, zl, ("Hierba", (0.36, 0.44, 0.26)), ("Hierba", (0.40, 0.47, 0.28)))
    m.placa([(-0.5, -3.0), (0.5, -3.0), (0.4, -3.65), (-0.4, -3.65)], 0, 0.07, TABLA)
    m.escalera(0, -2.98, 0.0, 1.0, 0.55, zl, TABLA, 4)
    with m.en(0, 0, zl - Z0):
        salon(m, 0, 0.75, 3.4 + 0.15 * min(n, 5), 1.75, 0.75 + 0.05 * n, n, pisos=(0, 0, 0, 0, 0, 2, 3, 3)[n] or False)
        # casas largas del recinto
        K.casa(m, -2.15, -1.25, 1.2, 0.75, 0.42, n, rot=90)
        if n >= 2: K.casa(m, 2.15, -1.25, 1.2, 0.75, 0.42, n, rot=-90)
        if n >= 3: K.cabana(m, -2.2, 2.3, 0.8, 0.7, n, rot=180)
        if n >= 4: K.casa(m, 2.15, 2.25, 1.1, 0.7, 0.42, n, rot=180)
        # la hoguera del Consejo y las piedras rúnicas
        hoguera(m, 0, -1.55, Z0, 0.18)
        for k in range(min(6, 2 + n)):
            a = math.pi * (1.15 + 0.7 * k / 5)
            K.adorno(m, 1.15 * math.cos(a) * 1.3, -1.55 + 0.75 * math.sin(a) * -1 + 0.0, Z0, n, math.degrees(a) + 90) if k < 2 else m.caja(1.0 * math.cos(a) * 1.25, -1.55 - 0.65 * math.sin(a), Z0, 0.4, 0.12, 0.12, TABLA, rot=math.degrees(a) + 90)
        # el árbol del mundo (un fresno enorme) y el gran poste tallado
        if n >= 3:
            roble(m, -2.25, 0.85, Z0, 1.45 + 0.1 * n, 0.55, (0.22, 0.38, 0.18))
            m.cil(1.95, 0.45, Z0, 0.11, 1.6 + 0.15 * n, ROJO, 10)
            for k in range(4): m.torno(1.95, 0.45, [(0.115, Z0 + 0.3 + 0.32 * k), (0.13, Z0 + 0.36 + 0.32 * k), (0.115, Z0 + 0.42 + 0.32 * k)], ("Liso", OCRE), 10, False, abajo=False)
            K.cabeza(m, 1.95, 0.45, Z0 + 1.6 + 0.15 * n, 0, 1.6, ROJO, dorada=n >= 7)
    # empalizada con su puerta y torres
    R = 3.25
    lados = [((-R, -R), (-0.7, -R)), ((0.7, -R), (R, -R)), ((R, -R), (R, R)), ((R, R), (-R, R)), ((-R, R), (-R, -R))]
    for a, b in lados: K.cerca(m, (a[0], a[1], 0), (b[0], b[1], 0), n, 0.55 + 0.06 * n)
    with m.en(0, 0, zl - Z0):
        for sx in (-1, 1):
            zt = K.torre(m, sx * 0.95, -R + 0.02, 0.55, 1.2 + 0.1 * n, n) if n >= 2 else None
            if zt is None:
                m.cil(sx * 0.75, -R, Z0 - zl + Z0, 0.08, 1.2, MADERA, 8)
            elif n < 5: K.guerrero(m, sx * 0.95, -R - 0.05, zt, 0.55, 0, "jabalina")
        m.caja(0, -R, Z0 + 0.95 + 0.1 * n, 1.6, 0.16, 0.12, ROJO if n >= 3 else MADERA)
        if n >= 3: K.emblema(m, 0, -R - 0.1, Z0 + 1.2 + 0.1 * n, 0.14, 0, ("Liso", (0.08, 0.07, 0.07)), ("Liso", (0.9, 0.86, 0.78)))
        if n >= 4:
            zt = K.torre(m, -2.6, 2.6, 0.75, 1.9 + 0.12 * n, n)
            if n < 5: K.guerrero(m, -2.6, 2.5, zt, 0.6, -30, "jabalina")
        if n >= 5:
            zt = K.torre(m, 2.6, -2.55, 0.75, 1.9 + 0.12 * n, n)
    for x, y, h in ((-3.5, -0.5, 1.25), (3.5, 0.3, 1.35), (-3.45, 3.4, 1.15), (3.4, 3.35, 1.2), (-3.5, -3.4, 1.0), (3.5, -3.45, 1.05)):
        pino(m, x, y, 0, h, 0.32)
    K.estandarte(m, -0.95, -3.45, 0.0, 1.4 + 0.06 * n); K.estandarte(m, 0.95, -3.45, 0.0, 1.4 + 0.06 * n)
    if n >= 2: K.brasero(m, -0.6, -2.7, zl, 0.32); K.brasero(m, 0.6, -2.7, zl, 0.32)
    if n >= 3: K.guerrero(m, -0.4, -3.35, 0.0, 0.55, 0, "hacha"); K.guerrero(m, 0.4, -3.35, 0.0, 0.55, 0, "hacha")
    if n >= 5: K.sabio(m, 0.45, -1.3, zl, 0.55, -20)
    if n >= 7:
        for sx in (-1, 1): m.cil(sx * 0.7, -2.65, zl, 0.05, 1.2, MADERA, 6); K.cabeza(m, sx * 0.7, -2.65, zl + 1.2, 0, 1.0, ROJO, dorada=True)


def almacenOro(m, n):
    """Arca del jarl: el tesoro de troncos y hierro, con el oro y el ámbar."""
    K.suelo(m, 3, n)
    w, d = 1.35 + 0.03 * n, 1.05
    h = 0.55 + 0.07 * n
    if n >= 3:      # alzada, con la planta de arriba que vuela
        m.caja(0, 0.35, 0, w + 0.14, d + 0.14, Z0 + 0.22, PIEDRA)
        m.caja(0, 0.35, Z0 + 0.22, w, d, h * 0.6, K.est(n)["muro"])
        m.caja(0, 0.35, Z0 + 0.22 + h * 0.6, w + 0.24, d + 0.24, 0.06, TABLA)
        m.caja(0, 0.35, Z0 + 0.28 + h * 0.6, w + 0.2, d + 0.2, h * 0.5, K.est(n)["muro"])
        top = K.tejado(m, -w / 2 - 0.1, 0.35 - d / 2 - 0.1, w / 2 + 0.1, 0.35 + d / 2 + 0.1, Z0 + 0.28 + h * 1.1, d * 0.75, n)
        for k in range(5): m.caja(-w / 2 + w * (k + 0.5) / 5, 0.35 - d / 2 - 0.1, Z0 + 0.12 + h * 0.6, 0.05, 0.16, 0.08, MADERA, bis=False)
    else:
        K.casa(m, 0, 0.35, w, d, h, n, puerta=False)
    m.caja(0, 0.35 - d / 2 - 0.01, Z0 + 0.22 if n >= 3 else Z0 + 0.1, 0.3, 0.03, 0.4, ("Madera", (0.3, 0.2, 0.12)), bis=False)
    for zz in (0.08, 0.2, 0.32): m.caja(0, 0.35 - d / 2 - 0.03, (Z0 + 0.22 if n >= 3 else Z0 + 0.1) + zz, 0.34, 0.02, 0.035, "Metal", bis=False)
    m.esfera(0.1, 0.35 - d / 2 - 0.04, (Z0 + 0.22 if n >= 3 else Z0 + 0.1) + 0.2, 0.025, "Metal", 6, 4)
    # oro y ámbar
    m.cofre(-0.95, -0.95, Z0, 0.36, 20); m.monedas(0.85, -0.95, Z0, 0.14 + 0.025 * n, 0.1 + 0.03 * n, 4 + n)
    for k in range(2 + n):
        m.veta(-0.3 + 0.1 * (k % 4), -0.9 + 0.08 * (k // 4), Z0 + 0.04, 0.05, ("Brillo", (1.0, 0.62, 0.15)))
    if n >= 2: m.cofre(1.05, -0.45, Z0, 0.32, -40)
    if n >= 3: K.guerrero(m, -0.45, -0.55, Z0, 0.5, 0, "hacha")
    if n >= 4: K.guerrero(m, 0.45, -0.55, Z0, 0.5, 0, "hacha"); K.estandarte(m, -1.15, 1.15, Z0, 1.3)
    if n >= 5: K.estandarte(m, 1.15, 1.15, Z0, 1.3); m.cofre(-1.1, -0.45, Z0, 0.32, 55, False)
    if n >= 6: K.brasero(m, -1.15, -1.15, Z0); K.brasero(m, 1.15, -1.15, Z0)
    if n >= 7: K.emblema(m, 0, 0.35 - d / 2 - 0.12, Z0 + 0.28 + h * 0.85, 0.12, 0, "Oro", "Oro")


def cuartel(m, n):
    """Círculo de lucha: el corro donde se prueban los guerreros, la casa larga y los armeros."""
    n2 = {1: 1, 2: 2, 3: 4, 4: 5, 5: 7}[n]
    K.suelo(m, 3, 1, ("Hierba", (0.38, 0.45, 0.28)))
    m.cil(-0.15, -0.3, Z0, 0.82, 0.015, ("Tierra", (0.62, 0.55, 0.42)), 20)
    for k in range(10 + 2 * n):         # el corro de piedras (o de estacas)
        a = 2 * math.pi * k / (10 + 2 * n)
        x, y = -0.15 + 0.86 * math.cos(a), -0.3 + 0.86 * math.sin(a)
        if n >= 3: m.esfera(x, y, Z0, 0.08, ("Roca", (0.55, 0.55, 0.53)), 6, 4, sz=0.9)
        else: m.cil(x, y, Z0, 0.03, 0.22, MADERA, 5)
    K.guerrero(m, -0.35, -0.3, Z0, 0.5, 70, "hacha"); K.guerrero(m, 0.05, -0.3, Z0, 0.5, -110, "hacha")
    if n >= 2: K.guerrero(m, -0.15, -0.75, Z0, 0.5, 0, "jabalina")
    K.casa(m, 0.0, 0.85, 2.1, 0.62, 0.45 + 0.04 * n, n2)
    m.caja(1.0, -0.6, Z0 + 0.3, 0.06, 0.6, 0.05, MADERA, bis=False)
    for k in range(4 + n // 2): m.lanza(0.98, -0.85 + 0.12 * k, Z0, 0.6, ry=8)
    for k in range(min(4, 1 + n)): escudo_redondo(m, 1.15, -0.95 + 0.25 * k, Z0, 0.1, -90, -14, ROJO if k % 2 else (0.88, 0.84, 0.74), (0.88, 0.84, 0.74) if k % 2 else ROJO)
    if n >= 2: K.estandarte(m, -1.15, -1.1, Z0, 1.2)
    if n >= 3:
        zt = K.torre(m, -1.0, 0.95 - 1.9, 0.45, 1.1 + 0.12 * n, 3) if False else K.torre(m, 1.0, -1.05, 0.42, 1.15 + 0.1 * n, 3)
        K.guerrero(m, 1.0, -1.1, zt, 0.42, 20, "jabalina")
        hoguera(m, -1.0, 0.25, Z0, 0.1)
    if n >= 4: K.adorno(m, -1.05, -0.35, Z0, 5, 90); K.brasero(m, 0.75, 0.3, Z0)
    if n >= 5:
        for sx in (-1, 1): m.cil(sx * 0.45, -1.15, Z0, 0.05, 1.0, ROJO, 7); K.cabeza(m, sx * 0.45, -1.15, Z0 + 1.0, 0, 0.9, ROJO)


def guarida(m, n):
    """Cubil de las bestias: el foso de los wulfen y los trolls de bosque, cercado de estacas, con su cueva y el portón."""
    K.suelo(m, 4, 1)
    R = 1.55
    m.cil(0, 0.1, Z0, 1.35, 0.012, ("Tierra", (0.45, 0.38, 0.28)), 22)
    N = 22
    for k in range(N):      # cerca de estacas gruesas, abierta al frente
        a = 2 * math.pi * (k + 0.5) / N - math.pi / 2
        if abs(math.cos(a)) < 0.18 and math.sin(a) < 0: continue
        x, y = R * math.cos(a), 0.1 + R * math.sin(a)
        hh = 0.7 + 0.12 * n + 0.08 * ((k * 5) % 3)
        m.cil(x, y, Z0, 0.07, hh, MADERA, 7); m.cono(x, y, Z0 + hh, 0.07, 0.12, MADERA, 7)
    for zz in (0.25, 0.5 + 0.06 * n):
        m.torno(0, 0.1, [(R - 0.07, Z0 + zz), (R - 0.07, Z0 + zz + 0.05)], MADERA, 22, False, abajo=False, arco=(-70, 250))
    # la cueva bajo el peñasco, al fondo
    m.roca(0.2, 0.85, Z0, 0.82, 0.5, 0.9 + 0.15 * n, ROCA, irr=0.2); m.roca(-0.65, 0.75, Z0, 0.4, 0.34, 0.6, ROCA, irr=0.25)
    m.caja(0.2, 0.42, Z0, 0.55, 0.3, 0.52, ("Liso", HUECO), bis=False)
    for s in (-1, 1): m.tronco((0.2 + s * 0.32, 0.32, Z0), (0.2 + s * 0.32, 0.32, Z0 + 0.62), 0.06, 7)
    m.tronco((-0.18, 0.32, Z0 + 0.62), (0.58, 0.32, Z0 + 0.62), 0.06, 7)
    for k in range(2 + n): m.barra((-0.45 + 0.13 * (k % 4), -0.35 - 0.12 * (k // 4), Z0 + 0.03), (-0.33 + 0.13 * (k % 4), -0.3 - 0.13 * (k // 4), Z0 + 0.03), 0.035, ("Liso", CREMA))
    m.cil(0.55, -0.4, Z0, 0.2, 0.08, ("Madera", (0.4, 0.28, 0.16)), 10); m.cil(0.55, -0.4, Z0 + 0.06, 0.17, 0.02, ("Agua", K.agua), 10)
    # el portón
    hp = 1.0 + 0.15 * n
    for sx in (-1, 1): m.tronco((sx * 0.38, -1.5, Z0), (sx * 0.38, -1.5, Z0 + hp), 0.09, 8)
    m.tronco((-0.62, -1.5, Z0 + hp - 0.05), (0.62, -1.5, Z0 + hp - 0.05), 0.08, 8)
    m.caja(0, -1.5, Z0 + hp, 0.04, 0.04, 0.0001, MADERA, bis=False)
    m.esfera(0, -1.55, Z0 + hp + 0.12, 0.1, ("Liso", CREMA), 7, 5, sz=1.1)
    for t in (-1, 1): m.barra((0, -1.55, Z0 + hp + 0.18), (t * 0.25, -1.55, Z0 + hp + 0.45), 0.03, ("Liso", CREMA))
    for k in range(5): m.barra((-0.3 + 0.15 * k, -1.48, Z0 + 0.05), (-0.3 + 0.15 * k, -1.48, Z0 + hp - 0.1), 0.035, MADERA)
    if n >= 2:
        for sx in (-1, 1): K.brasero(m, sx * 0.75, -1.65, Z0, 0.32)
        K.estandarte(m, -1.65, -1.65, Z0, 1.4); K.estandarte(m, 1.65, -1.65, Z0, 1.4)
        for k in range(3): m.prisma([(-0.2, 0), (0.2, 0), (0.24, 0.32), (-0.24, 0.32)], 0.0, 0.01, ("Lona", (0.5, 0.42, 0.34))) if False else None
        with m.en(-1.2, 0.6, Z0 + 0.4, 70): m.prisma([(-0.22, -0.2), (0.22, -0.2), (0.28, 0.2), (-0.28, 0.2)], -0.01, 0.01, ("Lona", (0.42, 0.36, 0.3)))      # piel de lobo
    if n >= 3:
        K.sabio(m, 0.55, -0.85, Z0, 0.55, 20)
        for x, y in ((-1.7, 0.6), (1.7, 0.7), (-1.65, 1.6), (1.6, 1.65)): pino(m, x, y, Z0, 1.3, 0.3)


def biblioteca(m, n):
    """Salón de las sagas: la casa larga del escaldo, rodeada de piedras rúnicas, con el fuego delante."""
    K.suelo(m, 4, 5)
    salon(m, 0, 0.55, 2.8, 1.25, 0.7, 6)
    for k, (x, y) in enumerate(((-1.55, -0.9), (-1.2, -1.45), (1.2, -1.45), (1.55, -0.9), (-1.6, -1.6), (1.6, -1.6))):
        K.adorno(m, x, y, Z0, 6, 15 * (k - 2))
    hoguera(m, 0, -1.15, Z0, 0.14)
    for x, r_ in ((-0.55, 90), (0.55, 90)): m.caja(x, -1.15, Z0, 0.1, 0.5, 0.1, TABLA)
    K.sabio(m, 0, -1.55, Z0, 0.55, 180)
    for k, (x, y, r_) in enumerate(((-0.55, -0.95, 120), (0.55, -0.95, -120), (-0.5, -1.4, 60))):
        figura(m, x, y, Z0, 0.45, r_, (0.45, 0.34, 0.23), ROJO, arma=None, pelo=RUBIO)
    for x, y in ((-1.7, 1.5), (1.7, 1.55), (-1.75, 0.3), (1.75, 0.2)): pino(m, x, y, Z0, 1.25, 0.3)
    K.estandarte(m, -0.85, -1.75, Z0, 1.35); K.estandarte(m, 0.85, -1.75, Z0, 1.35)


def alquimia(m, n):
    """Choza de la vidente: la cabaña hundida, el caldero, los postes de runas que brillan y el asiento alto del seid."""
    K.suelo(m, 4, n)
    K.cabana(m, -0.95, 0.9, 1.2, 1.0, n, rot=180)
    for k in range(2 + n // 2): m.esfera(-1.5 + 0.2 * k, 0.32, Z0 + 0.62, 0.05, ("Liso", CREMA), 6, 4, sz=1.1)
    with m.en(0.35, -0.25, Z0):
        hoguera(m, 0, 0, 0.0, 0.16)
        for k in range(3):
            a = 2 * math.pi * k / 3 + 0.3
            m.barra((0.42 * math.cos(a), 0.42 * math.sin(a), 0), (0, 0, 0.82), 0.045, MADERA)
        r = 0.22 + 0.02 * n
        m.torno(0, 0, [(r * 0.5, 0.12), (r, 0.22), (r * 1.02, 0.36), (r * 0.9, 0.46)], ("Metal", (0.2, 0.2, 0.22)), 12, True)
        m.cil(0, 0, 0.42, r * 0.86, 0.02, BRILLO_SEID, 12)
        for k in range(3 + n): m.esfera(0.12 * math.cos(k * 2.1), 0.12 * math.sin(k * 2.1), 0.48 + 0.06 * (k % 3), 0.03, BRILLO_SEID, 6, 4)
    nk = 3 + n
    for k in range(nk):      # postes con runas
        a = math.pi * (1.1 + 0.8 * k / max(1, nk - 1))
        x, y = 0.35 + 1.3 * math.cos(a), -0.25 + 1.15 * math.sin(a) * 0.95
        if x < -1.75 or y < -1.75: continue
        hh = 0.6 + 0.06 * n
        m.cil(x, y, Z0, 0.06, hh, MADERA, 7)
        for j in range(3): m.caja(x, y - 0.06, Z0 + hh * (0.3 + 0.2 * j), 0.05, 0.01, 0.06, BRILLO_SEID, bis=False)
        m.esfera(x, y, Z0 + hh + 0.06, 0.07, ("Liso", CREMA), 6, 5, sz=1.1)
    for k in range(5): m.anfora(0.95 + 0.15 * k, 0.75, Z0, 0.22, (0.45, 0.38, 0.3))
    for x in (0.9, 1.6): m.cil(x, 1.25, Z0, 0.03, 0.7, MADERA, 5)
    m.barra((0.85, 1.25, Z0 + 0.66), (1.65, 1.25, Z0 + 0.66), 0.03, MADERA)
    for k in range(7): m.torno(0.95 + 0.1 * k, 1.25, [(0.0, Z0 + 0.62), (0.035, Z0 + 0.5), (0.02, Z0 + 0.42)], ("Hoja", (0.36 + 0.04 * (k % 3), 0.48, 0.25)), 6, True, abajo=False)
    K.sabio(m, -0.15, -0.5, Z0, 0.55, -40)
    if n >= 2: K.estandarte(m, 1.65, -1.65, Z0, 1.3)
    if n >= 3:      # el asiento alto del seid, sobre su plataforma
        for sx in (-1, 1):
            for sy in (-1, 1): m.cil(1.2 + sx * 0.3, 0.05 + sy * 0.3, Z0, 0.05, 0.75 + 0.05 * n, MADERA, 7)
        zp = Z0 + 0.75 + 0.05 * n
        m.caja(1.2, 0.05, zp, 0.8, 0.8, 0.06, TABLA)
        m.caja(1.2, 0.2, zp + 0.06, 0.3, 0.25, 0.15, MADERA); m.caja(1.2, 0.32, zp + 0.06, 0.3, 0.05, 0.42, MADERA)
        for k in range(5): m.barra((1.2 - 0.3 + 0.15 * k * 0 + 0.0, -0.35, Z0), (1.2 - 0.25 + 0.0, -0.35 + 0.0, Z0), 0.0001, MADERA) if False else None
        m.barra((0.9, -0.55, Z0), (0.95, -0.25, zp), 0.04, MADERA); m.barra((1.05, -0.55, Z0), (1.1, -0.25, zp), 0.04, MADERA)
        tunica(m, 1.2, 0.18, zp + 0.06, 0.5, 180, (0.18, 0.2, 0.32), capucha=True)
        for k in range(3): cuervo(m, 0.95 + 0.25 * k, -0.3 + 0.7, zp + 0.02, 180 + 30 * k)
    if n >= 4: m.esfera(1.2, 0.05, zp + 0.95, 0.12, BRILLO_SEID, 8, 5)
    if n >= 5: K.estandarte(m, -1.65, -1.65, Z0, 1.3); pino(m, -1.6, -0.4, Z0, 1.3, 0.3)


def torre(m, n):
    """Torre de jabalinas: torre de troncos con los lanzadores arriba."""
    K.suelo(m, 3, n)
    w = 1.1 + 0.03 * n
    h = 1.45 + 0.17 * n
    zt = K.torre(m, 0, 0, w, h, n)
    K.puerta(m, 0, -w * 0.41 - (0.01 if n >= 3 else 0.12), 0.3 if n >= 3 else 0.0, 0.22, 0.32, n)
    K.guerrero(m, -0.25, -0.25, zt + 0.06, 0.6, 20, "jabalina")
    if n >= 2: K.guerrero(m, 0.28, -0.22, zt + 0.06, 0.6, -20, "jabalina")
    if n >= 4: K.guerrero(m, -0.25, 0.28, zt + 0.06, 0.6, -70, "jabalina")
    if n >= 3: K.brasero(m, 0.15, 0.15, zt + 0.06, 0.28, 0.1); K.pendon(m, 0, -w * 0.41 - 0.03, h * 0.6, 0.3, 0.45)
    if n >= 6:
        for sx in (-1, 1): K.cabeza(m, sx * (w / 2 + 0.12), -(w / 2 + 0.12), h + 0.05, 45 * sx + (0 if sx < 0 else 0), 1.0, ROJO, dorada=n >= 7)
    m.barril(1.05, -1.0, Z0); lena(m, -1.0, -1.0, Z0, 5, 20, 0.35)
    for k in range(min(6, n + 1)): m.lanza(0.8 + 0.06 * k, -0.95, Z0, 0.55, rx=-12, ry=5 * k - 10)
    if n >= 2: K.estandarte(m, -1.15, 1.1, Z0, 1.3)
    if n >= 5: pino(m, 1.05, 1.05, Z0, 1.1, 0.28)


def especial(m, n):
    """Atalaya de los cuervos: la torre alta de los nidos, de donde cae sin pausa la bandada sobre el enemigo."""
    K.suelo(m, 4, n)
    h = 2.2 + 0.32 * n
    w = 1.1
    # torre de troncos en tronco de pirámide, con riostras
    for sx in (-1, 1):
        for sy in (-1, 1): m.tronco((sx * 0.7, sy * 0.7, 0.0), (sx * 0.42, sy * 0.42, h), 0.08, 8)
    for k in range(4):
        z0, z1 = h * k / 4, h * (k + 1) / 4
        r0, r1 = 0.7 - 0.28 * k / 4, 0.7 - 0.28 * (k + 1) / 4
        for r_ in (0, 90, 180, 270):
            with m.en(0, 0, 0, r_):
                m.barra((-r0, -r0, z0 + 0.05), (r1, -r1, z1 - 0.05), 0.045, MADERA)
                m.barra((-r1, -r1, z1), (r1, -r1, z1), 0.05, MADERA)
    m.caja(0, 0, 0.0, 1.2, 1.2, 0.3, PIEDRA, r=0.9)
    if n >= 2: m.caja(0, 0, 0.3, 0.6, 0.6, 0.55, K.est(n)["muro"]); K.puerta(m, 0, -0.305, 0.3, 0.18, 0.3, n)
    # la plataforma de los nidos
    m.caja(0, 0, h, 1.25, 1.25, 0.1, TABLA)
    for r_ in (0, 90, 180, 270):
        with m.en(0, 0, 0, r_):
            for k in range(7):
                xx = -0.58 + 1.16 * k / 6
                m.cil(xx, -0.58, h + 0.08, 0.03, 0.22, MADERA, 5)
            m.barra((-0.6, -0.58, h + 0.26), (0.6, -0.58, h + 0.26), 0.035, MADERA)
    for sx in (-1, 1):
        for sy in (-1, 1): m.cil(sx * 0.55, sy * 0.55, h + 0.08, 0.04, 0.7, MADERA, 6)
    K.tejado(m, -0.62, -0.62, 0.62, 0.62, h + 0.78, 0.55, max(n + 2, 3))
    for k in range(3 + n // 2):     # nidos
        a = 2 * math.pi * k / (3 + n // 2)
        x, y = 0.35 * math.cos(a), 0.35 * math.sin(a)
        m.torno(x, y, [(0.06, h + 0.1), (0.14, h + 0.14), (0.15, h + 0.2), (0.1, h + 0.2), (0.07, h + 0.16)], ("Paja", (0.45, 0.36, 0.24)), 9, False)
        cuervo(m, x, y, h + 0.17, math.degrees(a) + 90)
    # la bandada en el aire
    for k in range(4 + 2 * n):
        a = k * 2.4; r = 0.85 + 0.25 * (k % 3)
        cuervo(m, r * math.cos(a), r * math.sin(a), h * (0.55 + 0.12 * (k % 4)), math.degrees(a), alas=True, esc=1.4)
        m.barra((r * math.cos(a), r * math.sin(a), h * (0.55 + 0.12 * (k % 4))), (r * math.cos(a), r * math.sin(a), h * (0.55 + 0.12 * (k % 4)) + 0.01), 0.001, ("Liso", (0.06, 0.06, 0.08)))
    K.sabio(m, 0.1, -0.1, h + 0.1, 0.5, 0) if n >= 3 else K.guerrero(m, 0.1, -0.1, h + 0.1, 0.5, 0, "jabalina")
    for x, y in ((-1.65, -1.65), (1.65, -1.65)): K.brasero(m, x, y, Z0, 0.32) if n >= 2 else None
    for x, y in ((-1.65, 1.6), (1.65, 1.6)): pino(m, x, y, Z0, 1.3 + 0.08 * n, 0.32)
    K.estandarte(m, -1.7, -0.6, Z0, 1.4)
    if n >= 4: K.estandarte(m, 1.7, -0.6, Z0, 1.4); K.adorno(m, 1.4, 0.2, Z0, n, -90)


def muro_poste(m, n, puerto=False):
    if puerto: n += 1
    h = 0.5 + 0.06 * n
    if n >= 4: m.caja(0, 0, 0, 0.56, 0.56, 0.2, PIEDRA, r=0.9)
    z0 = 0.18 if n >= 4 else 0.0
    m.cil(0, 0, z0, 0.15 + 0.01 * n, h + 0.3, ROJO if n >= 6 else MADERA, 9)
    m.cono(0, 0, z0 + h + 0.3, 0.15 + 0.01 * n, 0.16, MADERA, 9)
    if n >= 3:
        for k in range(2): m.torno(0, 0, [(0.17 + 0.01 * n, z0 + 0.15 + 0.3 * k), (0.17 + 0.01 * n, z0 + 0.2 + 0.3 * k)], "Metal", 9, False, abajo=False)
    if n >= 7: K.cabeza(m, 0, -0.1, z0 + h + 0.32, 0, 1.0, ROJO, dorada=True)


def muro_tramo(m, n, puerto=False):
    if puerto: n += 1
    h = 0.5 + 0.06 * n
    if n >= 4: m.caja(0.5, 0, 0, 0.6, 0.42, 0.18, PIEDRA, bis=False)
    z0 = 0.16 if n >= 4 else 0.0
    for k in range(5):
        x = 0.22 + 0.14 * k
        hh = h + 0.06 * ((k * 7) % 3)
        m.cil(x, 0, z0, 0.065 + 0.004 * n, hh, MADERA if n < 7 else ("Madera", (0.36, 0.25, 0.16)), 7); m.cono(x, 0, z0 + hh, 0.065 + 0.004 * n, 0.12, MADERA, 7)
    m.barra((0.15, 0.07, z0 + h * 0.3), (0.85, 0.07, z0 + h * 0.3), 0.05, MADERA)
    if n >= 3: m.barra((0.15, 0.07, z0 + h * 0.75), (0.85, 0.07, z0 + h * 0.75), 0.05, MADERA)
    if n >= 5:      # adarve
        m.caja(0.5, 0.17, z0 + h * 0.62, 0.62, 0.2, 0.04, TABLA, bis=False)
        for x in (0.25, 0.75): m.barra((x, 0.25, 0.0), (x, 0.2, z0 + h * 0.62), 0.04, MADERA)


# ── puerto ──

def capitania(m, n):
    """Salón de los drakkar: la casa larga del señor del puerto, el cobertizo de las naves y el muelle."""
    K.suelo(m, 6, n)
    s = 2.88
    agua(m, -s + 0.02, -s + 0.02, s - 0.02, -2.1, 0.1, 0.8, K.agua)
    m.caja(0, -2.02, 0, 2 * s - 0.04, 0.2, 0.22, TABLA if n < 3 else PIEDRA)
    for x in (-1.6, 1.6):       # embarcaderos de tablas sobre pilotes
        m.caja(x, -2.5, 0.16, 0.5, 0.85, 0.05, TABLA, bis=False)
        for yy in (-2.2, -2.5, -2.85): m.cil(x - 0.2, yy, 0, 0.04, 0.22, MADERA, 6); m.cil(x + 0.2, yy, 0, 0.04, 0.22, MADERA, 6)
    K.barco(m, 0.0, -2.5, 0.02, 1.5, 90, n, vela=n >= 2)
    with m.en(0, 0, 0.0):
        salon(m, -0.4, 0.9, 3.0 + 0.1 * n, 1.4, 0.7 + 0.05 * n, n + 1, pisos=n >= 5)
    # cobertizo de las naves
    for k in range(4):
        x = 1.7 + 0.0
        y = -1.4 + 0.55 * k
        m.cil(1.25, y, Z0, 0.05, 0.75, MADERA, 6); m.cil(2.35, y, Z0, 0.05, 0.75, MADERA, 6)
    K.tejado(m, 1.2, -1.45, 2.4, 0.25, Z0 + 0.75, 0.55, n + 1, eje="y")
    K.barco(m, 1.8, -0.6, 0.1, 1.4, 0, n, vela=False)
    K.casa(m, -2.15, -1.2, 1.0, 0.7, 0.45, n, rot=90)
    if n >= 2: K.cabana(m, -2.2, 2.3, 0.8, 0.7, n, rot=180)
    for k in range(2 + n): m.barril(-1.3 + 0.22 * (k % 4), -1.55 - 0.22 * (k // 4), Z0)
    m.cuerda(0.6, -1.6, Z0, 0.14); lena(m, -0.9, -0.9, Z0, 6, 0, 0.4)
    K.estandarte(m, -0.85, -1.75, Z0, 1.5 + 0.05 * n); K.estandarte(m, 0.65, -1.75, Z0, 1.5 + 0.05 * n)
    if n >= 2: K.farol(m, -2.55, -1.75, Z0, 0.6); K.farol(m, 2.55, -1.75, Z0, 0.6)
    if n >= 3:
        zt = K.torre(m, 2.25, 2.2, 0.7, 1.8 + 0.15 * n, n + 1)
        if n < 4: K.guerrero(m, 2.25, 2.1, zt, 0.55, 0, "jabalina")
        K.guerrero(m, -1.0, -0.45, Z0, 0.55, 0, "hacha"); K.guerrero(m, 0.2, -0.45, Z0, 0.55, 0, "hacha")
    if n >= 4: K.adorno(m, -2.5, 0.5, Z0, 7, 90); m.grua(-2.4, -1.75, Z0, 1.3, 0.45, 30, "caja", False)
    if n >= 5: pino(m, -2.5, 2.5 - 1.2, Z0, 1.3, 0.3); K.sabio(m, -0.4, -1.05, Z0, 0.55, 0)


def faro(m, n):
    """La almenara de Stormulf: torre de troncos sobre las rocas, con la gran hoguera arriba."""
    K.suelo(m, 4, 3, ("Hierba", (0.38, 0.45, 0.28)))
    for x, y, r, h in ((-1.3, -1.25, 0.42, 0.42), (1.35, -1.2, 0.36, 0.36), (-1.4, 1.2, 0.3, 0.3), (1.35, 1.35, 0.36, 0.34), (0.2, -1.5, 0.3, 0.2)):
        m.roca(x, y, 0, r, r * 0.9, h, ("Roca", ROCA_NEGRA), irr=0.25)
    m.roca(0, 0.05, 0, 1.2, 1.15, 0.35, ROCA, irr=0.12, plano=True)
    h = 2.4 + 0.65 * n
    m.caja(0, 0.05, 0.25, 1.1, 1.1, 0.35, PIEDRA, r=0.9)
    for sx in (-1, 1):
        for sy in (-1, 1): m.tronco((sx * 0.48, 0.05 + sy * 0.48, 0.5), (sx * 0.3, 0.05 + sy * 0.3, h), 0.07, 8)
    for k in range(5):
        z0, z1 = 0.5 + (h - 0.5) * k / 5, 0.5 + (h - 0.5) * (k + 1) / 5
        r0, r1 = 0.48 - 0.18 * k / 5, 0.48 - 0.18 * (k + 1) / 5
        for r_ in (0, 90, 180, 270):
            with m.en(0, 0.05, 0, r_):
                m.barra((-r0, -r0, z0 + 0.04), (r1, -r1, z1 - 0.04), 0.04, MADERA)
                m.barra((-r1, -r1, z1), (r1, -r1, z1), 0.045, MADERA)
    if n >= 2: m.caja(0, 0.05, 0.6, 0.5, 0.5, h * 0.4, K.est(5)["muro"]); K.puerta(m, 0, 0.05 - 0.255, 0.6, 0.16, 0.28, 5)
    m.caja(0, 0.05, h, 0.95, 0.95, 0.1, TABLA)
    m.torno(0, 0.05, [(0.12, h + 0.1), (0.38, h + 0.32), (0.36, h + 0.36), (0.1, h + 0.14)], ("Metal", (0.25, 0.25, 0.27)), 10, False)
    m.llama(0, 0.05, h + 0.25, 0.3)
    if n >= 3:
        for sx in (-1, 1):
            for sy in (-1, 1): m.cil(sx * 0.42, 0.05 + sy * 0.42, h + 0.08, 0.04, 0.85, MADERA, 6)
        K.tejado(m, -0.5, -0.45, 0.5, 0.55, h + 0.92, 0.5, 6)
    if n >= 2: K.estandarte(m, 1.0, -0.65, 0.3, 1.3)
    lena(m, 0.95, 0.75, 0.3, 7, 30); lena(m, -0.95, 0.7, 0.3, 5, -20)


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
PIEZA = PiezaNordica
