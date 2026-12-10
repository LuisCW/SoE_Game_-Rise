# -*- coding: utf-8 -*-
"""
Las ruinas de los edificios destruidos en batalla, una colección por civilización (su piedra, sus muros, sus tejados), que se
reutilizan para todos los edificios del mismo tamaño: lo que queda en pie de los muros (hiladas rotas, con las aristas
mordidas), montones de cascotes, trozos del tejado propio (tejas, paja quemada, tepes, azulejos), vigas carbonizadas, columnas
caídas donde las hay, el suelo ennegrecido y rescoldos con fuego vivo (marcas Fuego_, como en los edificios).

    blender --background --factory-startup --python Herramientas/blender_ruinas.py -- [--estilo imperial|celta|nordico|persa|nilotico|todos]
            [--salida <carpeta>] [--renders <carpeta>]

Escribe <estilo>_ruinas.fbx con Ruina_<tam>_<v> (tam = 1…8 casillas, v = variante), Muro_<v> (un tramo de muralla caído) y
la Huella (2×2, para la escala: 1 unidad = 1 casilla). El juego (Arquitecto.Ruinas) elige una al azar y la gira.
"""
import bpy, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from blender_imperial import Pieza

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
ESTILO = opcion("--estilo", "todos")
SALIDA, RENDERS = opcion("--salida"), opcion("--renders")

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

# ── la paleta de cada civilización (la misma que sus edificios) ──
ESTILOS = {
    "imperial": dict(muro=("Sillar", (0.87, 0.81, 0.70)), revoco=("Estuco", (0.90, 0.80, 0.62)), techo=("Teja", (0.72, 0.36, 0.25)), techo_tipo="teja",
                     suelo=("Losas", (0.80, 0.75, 0.66)), columna=("Marmol", (0.95, 0.93, 0.89)), madera=("Madera", (0.45, 0.31, 0.19)),
                     cascote=("Roca", (0.66, 0.62, 0.56)), hiladas="sillares", columnas=True),
    "celta": dict(muro=("Mamposteria", (0.62, 0.63, 0.63)), revoco=("Estuco", (0.90, 0.89, 0.84)), techo=("Paja", (0.70, 0.58, 0.34)), techo_tipo="paja",
                  suelo=("Tierra", (0.58, 0.50, 0.38)), columna=None, madera=("Madera", (0.42, 0.29, 0.18)),
                  cascote=("Roca", (0.55, 0.56, 0.55)), hiladas="mamposteria", columnas=False),
    "nordico": dict(muro=("Troncos", (0.58, 0.42, 0.27)), revoco=None, techo=("Hierba", (0.31, 0.38, 0.19)), techo_tipo="tepe",
                    suelo=("Tierra", (0.50, 0.44, 0.36)), columna=None, madera=("Madera", (0.48, 0.33, 0.20)), zocalo=("Mamposteria", (0.52, 0.51, 0.49)),
                    cascote=("Roca", (0.43, 0.43, 0.42)), hiladas="troncos", columnas=False),
    "persa": dict(muro=("Ladrillo", (0.80, 0.50, 0.36)), revoco=("Estuco", (0.86, 0.66, 0.48)), techo=("Azulejo", (0.16, 0.60, 0.62)), techo_tipo="azulejo",
                  suelo=("Losas", (0.84, 0.66, 0.50)), columna=("Sillar", (0.84, 0.64, 0.48)), madera=("Madera", (0.42, 0.27, 0.16)),
                  cascote=("Roca", (0.68, 0.45, 0.32)), hiladas="adobes", columnas=True),
    "nilotico": dict(muro=("Sillar", (0.90, 0.78, 0.56)), revoco=("Estuco", (0.92, 0.88, 0.78)), techo=("Paja", (0.76, 0.68, 0.40)), techo_tipo="junco",
                     suelo=("Tierra", (0.78, 0.66, 0.48)), columna=("Jeroglifo", (0.90, 0.79, 0.57)), madera=("Madera", (0.52, 0.40, 0.26)),
                     cascote=("Roca", (0.78, 0.66, 0.48)), hiladas="sillares", columnas=True),
}
TAMANOS = [(1, 2), (2, 2), (3, 3), (4, 3), (5, 2), (6, 2), (8, 2)]      # (casillas, variantes)
_solo = opcion("--tamanos")
if _solo: TAMANOS = [(int(x), 1) for x in _solo.split(",")]
import time as _t
T0 = _t.time()
NEGRO = ("Liso", (0.07, 0.055, 0.05))


def tint(mat, k):
    return (mat[0], tuple(min(1.0, c * k) for c in mat[1]))


def mez_(a, b, t):
    return tuple(x * (1 - t) + y * t for x, y in zip(a, b))


def quemado(mat, k=0.45):
    """El mismo material, ennegrecido por el fuego."""
    return (mat[0], tuple(c * k for c in mat[1]))


class Ruina:
    def __init__(self, est, tam, var):
        self.E = ESTILOS[est]; self.est = est; self.tam = tam
        self.m = Pieza(1000 * tam + var * 37 + sum(map(ord, est)) % 97)
        self.m.rng.seed("%s-%d-%d" % (est, tam, var))
        self.r = self.m.rng
        self.h = tam / 2 - 0.08          # media huella útil

    def u(self, a, b): return self.r.uniform(a, b)

    # ── el suelo ──
    def suelo(self):
        m, E, h = self.m, self.E, self.h
        # el solar, con losas rotas y manchas de hollín
        m.suelo(-h, -h, h, h, 0.05, tint(E["suelo"], 0.8), paso=0.35, ondas=0.012)
        # (2026-12-09: antes, discos negros aplastados: de lejos parecían círculos pintados) el hollín: manchas bajas e
        # irregulares de ceniza parda, de varios tonos, y carbonilla suelta
        for k in range(int(2 + self.tam * 0.8)):
            x, y = self.u(-h * 0.75, h * 0.75), self.u(-h * 0.75, h * 0.75)
            r = self.u(0.12, 0.26) * min(1.5, 0.6 + self.tam * 0.2)
            m.volumen(x, y, 0.046, r, r * self.u(0.55, 0.95), 0.01, tint(("Tierra", (0.27, 0.23, 0.2)), self.u(0.85, 1.15)),
                      9, 3, 0.4, plano_abajo=True)
        for k in range(int(4 + self.tam * 5)):
            x, y = self.u(-h * 0.85, h * 0.85), self.u(-h * 0.85, h * 0.85)
            m.piedra(x, y, 0.05, self.u(0.012, 0.03), ("Liso", (0.09, 0.075, 0.065)), aplasta=0.5, irr=0.35, seg=5, anillos=3)

    # ── un trozo de muro roto entre a y b (en planta), con la altura que le queda en cada punto ──
    def muro(self, a, b, alto, grosor=0.16, roto_izq=True, roto_der=True):
        m, E = self.m, self.E
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        if L < 0.1: return
        d = (b - a).normalized(); n = Vector((-d.y, d.x, 0))
        rot = math.degrees(math.atan2(d.y, d.x))
        tipo = E["hiladas"]
        # perfil de alturas: alto en el centro, mordido hacia los extremos rotos, con escalones
        def altura(t):
            hh = alto
            if roto_izq: hh *= min(1.0, 0.25 + t * 2.2)
            if roto_der: hh *= min(1.0, 0.25 + (1 - t) * 2.2)
            return max(0.06, hh * self.u(0.78, 1.08))
        if tipo == "troncos":
            # troncos horizontales que se cruzan en las esquinas, quemados por arriba y con zócalo de piedra
            zocalo = E.get("zocalo")
            if zocalo:
                with m.en(*(a + d * L / 2).to_tuple()[:2], 0.05, rot): m.caja(0, 0, 0, L + 0.05, grosor + 0.05, 0.08, zocalo, bis=True)
            r = grosor * 0.45; z = 0.13 + r
            fila = 0
            while z < alto + 0.13:
                t0 = self.u(0.0, 0.12) if roto_izq else -0.04
                t1 = 1 - (self.u(0.0, 0.12) if roto_der else -0.04)
                # cuanto más alto, más corto (se partió)
                corte = (z - 0.13) / max(0.1, alto)
                if roto_izq: t0 = max(t0, corte * self.u(0.2, 0.5))
                if roto_der: t1 = min(t1, 1 - corte * self.u(0.2, 0.5))
                if t1 - t0 < 0.15: break
                p0 = a + d * L * t0 + n * self.u(-0.01, 0.01); p1 = a + d * L * t1
                arriba = z > alto * 0.6
                mat = quemado(E["muro"], self.u(0.3, 0.5)) if arriba else tint(E["muro"], self.u(0.85, 1.05))
                m.barra((p0.x, p0.y, z), (p1.x, p1.y, z), r * 2, mat, seg=7)
                # punta carbonizada
                m.barra((p1.x, p1.y, z), tuple(p1 + d * 0.04 + Vector((0, 0, 0.0))) [:2] + (z,), r * 1.6, NEGRO, seg=6)
                z += r * 1.85; fila += 1
            return
        # sillares, adobes o mampostería: hiladas de bloques con juntas, que se interrumpen en el borde roto
        hil = {"sillares": 0.11, "adobes": 0.075, "mamposteria": 0.085}[tipo]
        largo = {"sillares": 0.24, "adobes": 0.15, "mamposteria": 0.13}[tipo]
        nfil = max(1, int(alto / hil) + 1)
        for f in range(nfil):
            z = 0.05 + f * hil
            x = -self.u(0, largo) if f % 2 else 0.0
            while x < L:
                lb = largo * (self.u(0.7, 1.3) if tipo == "mamposteria" else self.u(0.92, 1.08))
                t = min(1.0, max(0.0, (x + lb / 2) / L))
                if z + hil * 0.5 > 0.05 + altura(t): x += lb; continue
                x0, x1 = max(0.0, x), min(L, x + lb)
                if x1 - x0 > 0.03:
                    c = a + d * (x0 + x1) / 2 + n * self.u(-0.008, 0.008)
                    caido = z + hil > 0.05 + altura(t) - hil      # el bloque de arriba, a punto de caerse
                    mt = tint(E["muro"], self.u(0.82, 1.08))
                    # el tizne del incendio: más arriba, más negro, a manchas (antes, la mitad de los de arriba, negros: un damero)
                    k_ = max(0.0, min(1.0, (z / max(0.1, alto) - 0.25) / 0.75)) * self.u(0.35, 1.0)
                    mt = quemado(mt, 1.0 - 0.55 * k_)
                    with m.en(c.x, c.y, z, rot + (self.u(-6, 6) if caido else self.u(-1, 1)), rx=self.u(-4, 4) if caido else 0):
                        g = grosor * (self.u(0.85, 1.1) if tipo == "mamposteria" else 1.0)
                        m.caja(0, 0, 0, (x1 - x0) * 0.97, g, hil * 0.94, mt, bis=True, r=0.94 if tipo == "mamposteria" else None)
                x += lb
        # revoco que queda pegado a trozos (estuco, cal) por la cara de fuera
        if E.get("revoco") and tipo != "mamposteria":
            for k in range(int(L * 2)):
                t = self.u(0.1, 0.9); zz = altura(t) * self.u(0.2, 0.7)
                c = a + d * L * t - n * (grosor / 2 + 0.006)
                with m.en(c.x, c.y, 0.05 + zz * 0.3, rot):
                    m.caja(0, 0, 0, self.u(0.12, 0.3), 0.012, zz * self.u(0.4, 0.9), tint(E["revoco"], self.u(0.8, 1.0)), bis=False)

    # ── escombros ──
    def cascotes(self, x, y, r, n):
        m, E = self.m, self.E
        for k in range(n):
            a = self.u(0, 6.283); d = r * math.sqrt(self.r.random())
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            altura = (1 - d / r) * r * 0.45
            s = self.u(0.04, 0.11) * (1 + r * 0.25)
            if self.r.random() < 0.55:
                # bloque del muro, volcado
                mt = tint(E["muro"], self.u(0.75, 1.05)) if E["hiladas"] != "troncos" else tint(E["zocalo"], self.u(0.8, 1.0))
                with m.en(px, py, 0.05 + altura * self.u(0.3, 1.0), self.u(0, 180), rx=self.u(-35, 35), ry=self.u(-35, 35)):
                    m.caja(0, 0, -s * 0.4, s * self.u(1.4, 2.2), s * self.u(0.9, 1.4), s * self.u(0.7, 1.1), mt, bis=True)
            else:
                m.piedra(px, py, 0.05 + altura * self.u(0.2, 0.8), s, tint(E["cascote"], self.u(0.75, 1.1)), aplasta=0.6, irr=0.3, seg=7, anillos=4)
        # el montón debajo: varios bultos de tierra, polvo y cascajo (uno solo, ancho y liso, parecía una placa gris)
        for k in range(3 if r < 0.5 else 5):
            a_ = self.u(0, 6.283); d_ = r * (0.0 if k == 0 else self.u(0.25, 0.6))
            rk = r * (0.75 if k == 0 else self.u(0.35, 0.55))
            k_ = self.u(0.75, 1.0)          # (un solo factor: uno por canal torcía el tono, salían bultos verdes y granates)
            col = tuple(c * k_ for c in mez_(E["cascote"][1], (0.42, 0.36, 0.3), self.u(0.3, 0.7)))
            m.volumen(x + d_ * math.cos(a_), y + d_ * math.sin(a_), 0.04, rk, rk * self.u(0.75, 1.0), rk * self.u(0.35, 0.55), ("Tierra", col),
                      11, 5, 0.3, plano_abajo=True)
        # cascajo menudo por encima
        for k in range(n):
            a_ = self.u(0, 6.283); d_ = r * math.sqrt(self.r.random())
            m.piedra(x + d_ * math.cos(a_), y + d_ * math.sin(a_), 0.04 + (1 - d_ / r) * r * 0.32, self.u(0.02, 0.045),
                     tint(E["cascote"], self.u(0.7, 1.15)), aplasta=0.6, irr=0.35, seg=5, anillos=3)

    def tejado(self, x, y, r, n):
        """Trozos del tejado caído, según la civilización."""
        m, E = self.m, self.E
        t = E["techo_tipo"]
        for k in range(n):
            a = self.u(0, 6.283); d = r * math.sqrt(self.r.random())
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            z = 0.06 + self.u(0, 0.12) * r
            if t == "teja":       # tejas curvas sueltas y un trozo de faldón
                with m.en(px, py, z, self.u(0, 180), rx=self.u(-25, 25), ry=self.u(-25, 25)):
                    m.caja(0, 0, 0, 0.09, 0.16, 0.018, tint(E["techo"], self.u(0.75, 1.1)), bis=False)
            elif t == "azulejo":  # azulejos de la cúpula, turquesa y cobalto
                col = E["techo"] if self.r.random() < 0.6 else ("Azulejo", (0.18, 0.30, 0.64))
                with m.en(px, py, z, self.u(0, 180), rx=self.u(-30, 30)):
                    m.caja(0, 0, 0, 0.11, 0.11, 0.02, tint(col, self.u(0.8, 1.1)), bis=False)
            elif t == "paja" or t == "junco":    # haces de paja medio quemados
                col = quemado(E["techo"], self.u(0.35, 0.8))
                m.volumen(px, py, 0.06, self.u(0.1, 0.2), self.u(0.08, 0.16), self.u(0.03, 0.06), col, 8, 4, 0.3, plano_abajo=True)
            elif t == "tepe":     # tepes de hierba con su tierra
                with m.en(px, py, z * 0.5, self.u(0, 180), rx=self.u(-20, 20)):
                    m.caja(0, 0, 0, self.u(0.14, 0.24), self.u(0.12, 0.2), 0.035, ("Tierra", (0.32, 0.26, 0.2)), bis=True)
                    m.caja(0, 0, 0.035, self.u(0.13, 0.22), self.u(0.11, 0.18), 0.02, tint(E["techo"], self.u(0.7, 1.0)), bis=False)

    def viga(self, x, y, largo, z0, z1, rot):
        m, E = self.m, self.E
        d = Vector((math.cos(math.radians(rot)), math.sin(math.radians(rot)), 0))
        a = Vector((x, y, z0)) - d * largo / 2; b = Vector((x, y, z1)) + d * largo / 2
        g = 0.06 + 0.012 * min(4, self.tam)
        mid = a.lerp(b, self.u(0.45, 0.65))
        m.barra(a.to_tuple(), mid.to_tuple(), g, quemado(E["madera"], 0.55), seg=4)
        m.barra(mid.to_tuple(), b.to_tuple(), g * 0.9, NEGRO, g * 0.55, seg=4)

    def columna(self, x, y, alto, caida=False, rot=0.0):
        m, E = self.m, self.E
        c = E["columna"]
        r = 0.06 + 0.012 * min(5, self.tam)
        if not caida:
            m.cil(x, y, 0.05, r * 1.35, 0.05, tint(c, 0.95), 10)       # basa
            m.cil(x, y, 0.1, r, alto, tint(c, self.u(0.9, 1.0)), 12)
            # rotura: un bisel inclinado arriba
            with m.en(x, y, 0.1 + alto, self.u(0, 180), rx=self.u(12, 25)):
                m.cil(0, 0, -0.03, r * 0.98, 0.05, tint(c, 0.8), 12)
        else:
            # tambores caídos en fila
            d = Vector((math.cos(math.radians(rot)), math.sin(math.radians(rot)), 0))
            for k in range(3):
                p = Vector((x, y, 0.05 + r)) + d * k * (r * 2.6 + 0.02)
                with m.en(p.x, p.y, p.z, rot + self.u(-12, 12), ry=90):
                    m.cil(0, 0, -r * 1.1, r, r * 2.2, tint(c, self.u(0.82, 1.0)), 12)

    def rescoldo(self, x, y, r):
        m, E = self.m, self.E
        # tizones cruzados y el fuego vivo
        for k in range(3):
            a = self.u(0, 3.14)
            d = Vector((math.cos(a), math.sin(a), 0)) * r * 1.4
            m.barra((x - d.x, y - d.y, 0.07), (x + d.x, y + d.y, 0.09), r * 0.35, NEGRO, seg=5)
        m.llama(x, y, 0.07, r)

    def objetos(self, n):
        """Lo que queda de lo que había dentro: barriles reventados, ánforas rotas, un escudo."""
        m, E = self.m, self.E
        for k in range(n):
            x, y = self.u(-self.h * 0.8, self.h * 0.8), self.u(-self.h * 0.8, self.h * 0.8)
            q = self.r.random()
            if q < 0.4:
                with m.en(x, y, 0.06, self.u(0, 180)):
                    m.barril(0, 0, 0, 0.1, 0.24, tinte=(0.35, 0.25, 0.16), tumbado=self.u(0, 180))
            elif q < 0.7:
                with m.en(x, y, 0.05, self.u(0, 180), rx=self.u(60, 95)):
                    m.anfora(0, 0, -0.06, 0.24, (0.66, 0.38, 0.24))
            else:
                for j in range(3):
                    m.caja(x + self.u(-0.15, 0.15), y + self.u(-0.15, 0.15), 0.06, self.u(0.15, 0.3), 0.025, 0.025, quemado(E["madera"], 0.6),
                           rot=self.u(0, 180), bis=False)

    # ── la composición ──
    def hacer(self):
        tam, h = self.tam, self.h
        self.suelo()
        alto = min(1.25, 0.32 + 0.16 * tam) * self.u(0.8, 1.1)
        g = 0.14 + 0.02 * min(4, tam)
        # los muros que quedan: dos o tres lados de un recinto, rotos
        esquinas = [(-h + g / 2, -h + g / 2), (h - g / 2, -h + g / 2), (h - g / 2, h - g / 2), (-h + g / 2, h - g / 2)]
        inicio = self.r.randrange(4)
        lados = 2 if tam <= 2 else self.r.choice((2, 3, 3))
        for k in range(lados):
            a = Vector(esquinas[(inicio + k) % 4]); b = Vector(esquinas[(inicio + k + 1) % 4])
            # no siempre entero: el tramo empieza o acaba antes
            t0 = 0.0 if k > 0 else self.u(0.0, 0.25)
            t1 = 1.0 if k < lados - 1 else self.u(0.45, 0.9)
            pa = a.lerp(b, t0); pb = a.lerp(b, t1)
            hk = alto * (1.0 if k == 1 else self.u(0.45, 0.8))
            self.muro(pa.to_tuple()[:2], pb.to_tuple()[:2], hk, g, roto_izq=k == 0, roto_der=k == lados - 1)
        # un muro interior en los grandes
        if tam >= 5:
            y = self.u(-h * 0.3, h * 0.3)
            self.muro((-h * 0.6, y), (h * 0.2, y), alto * 0.5, g * 0.85)
        # cascotes: un montón grande donde cayó el tejado y otros menores
        self.cascotes(self.u(-h * 0.2, h * 0.2), self.u(-h * 0.2, h * 0.2), min(h * 0.75, 0.35 + 0.22 * tam), int(14 + tam * 7))
        for k in range(max(0, tam - 2)):
            self.cascotes(self.u(-h * 0.7, h * 0.7), self.u(-h * 0.7, h * 0.7), self.u(0.2, 0.4), int(6 + tam * 1.5))
        self.tejado(0, 0, h * 0.85, int(8 + tam * 5))
        # vigas que se quedaron apoyadas en los muros
        for k in range(1 + tam // 2):
            self.viga(self.u(-h * 0.5, h * 0.5), self.u(-h * 0.5, h * 0.5), self.u(0.6, 1.0) * min(tam, 4) * 0.45 + 0.3,
                      0.07, self.u(0.1, alto * 0.7), self.u(0, 180))
        # columnas (las civilizaciones que las tienen) en los edificios medianos y grandes
        if self.E["columnas"] and tam >= 3:
            n = 1 + tam // 3
            for k in range(n):
                x = -h * 0.6 + k * (h * 1.2 / max(1, n - 1)) if n > 1 else 0
                y = -h * 0.55
                if self.r.random() < 0.6: self.columna(x, y, alto * self.u(0.5, 1.15))
                else: self.columna(x, y, 0, caida=True, rot=self.u(0, 180))
        self.objetos(1 + tam // 2)
        # rescoldos (fuego vivo): uno en los pequeños, más en los grandes, uno grande con humo desde 4 casillas
        for k in range(1 if tam <= 2 else 2 if tam <= 4 else 3):
            r = 0.05 + 0.012 * tam if not (k == 0 and tam >= 4) else 0.11 + 0.01 * tam
            self.rescoldo(self.u(-h * 0.5, h * 0.5), self.u(-h * 0.5, h * 0.5), r)
        return self.m


def tramo_muralla(est, var):
    """Un tramo de muralla caído (1 casilla): el arranque de los dos pilares y los bloques derramados."""
    R = Ruina(est, 1, var + 10)
    m, E, h = R.m, R.E, 0.5
    R.suelo()
    alto = R.u(0.2, 0.35)
    R.muro((-h, 0), (-h + R.u(0.2, 0.35), 0), alto, 0.32, roto_izq=False, roto_der=True)
    R.muro((h - R.u(0.15, 0.3), 0), (h, 0), alto * R.u(0.6, 1.0), 0.32, roto_izq=True, roto_der=False)
    R.cascotes(R.u(-0.1, 0.1), R.u(-0.15, 0.15), 0.42, 22)
    return m


# ───────────────────────── exportar y ver ─────────────────────────

def huella():
    hm = bpy.data.meshes.new("Huella"); hm.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    ho = bpy.data.objects.new("Huella", hm); esc.collection.objects.link(ho); return ho


def una(est):
    obs = []
    for tam, nv in TAMANOS:
        for v in range(1, nv + 1):
            m_ = Ruina(est, tam, v).hacer()
            print("CARAS", est, tam, v, len(m_.f), "%.0fs" % (_t.time() - T0), flush=True)
            ob = m_.terminar("Ruina_%d_%d" % (tam, v), ancho_bisel=0.008, rayos=8, radio=0.5)
            obs.append(ob)
            print("RUINA", est, ob.name, sum(len(p.vertices) - 2 for p in ob.data.polygons), "tris", "%.0fs" % (_t.time() - T0), flush=True)
    for v in (1, 2):
        obs.append(tramo_muralla(est, v).terminar("Muro_%d" % v, ancho_bisel=0.008))
    marcas = [bpy.data.objects[nm] for o in obs for nm in o.get("marcas", [])]
    if SALIDA:
        os.makedirs(SALIDA, exist_ok=True)
        ho = huella()
        for o in obs:
            for p in o.data.polygons: p.material_index = 0
        for o in bpy.data.objects: o.select_set(o in obs or o in marcas or o == ho)
        bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, "%s_ruinas.fbx" % est), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                                 apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                                 colors_type="LINEAR", path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
        bpy.data.objects.remove(ho)
        print("EXPORTADO", est, len(obs), "ruinas,", len(marcas), "fuegos", flush=True)
    if RENDERS:
        import render_piezas as RP
        # todas a la misma escala (no ampliadas): en fila por tamaño
        RP.hoja(obs, os.path.join(RENDERS, "ruinas_%s.png" % est), columnas=6, agrupar=lambda o: o.name, celda=320,
                vista=(-1, -1, 1.2), suelo=0.0, ampliar=False)
    for o in obs + marcas:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)


for est in (ESTILOS if ESTILO == "todos" else ESTILO.split(",")):
    una(est)
print("fin", flush=True)
