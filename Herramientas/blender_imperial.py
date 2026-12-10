# -*- coding: utf-8 -*-
"""
Piezas para los edificios de Varenna y su puerto (las usa blender_edificios_imperio.py).

Cada edificio es UNA malla con UN material (así se pinta de una vez en Unity): la textura de cada cara va en la 2.ª UV (índice),
el tinte en el color de vértice y la oclusión (rincones y encuentros oscurecidos) en su alfa. La 1.ª UV la calcula `terminar`
proyectando cada cara en su plano (a lo ancho y hacia arriba), así las tejas, tablas y sillares salen siempre derechos.
Ejes: X a la derecha, −Y hacia delante (la fachada), Z arriba; 1 unidad = 1 casilla.
"""
import bpy, bmesh, math, os, random
from contextlib import contextmanager
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

# nombre → (índice de textura, unidades que ocupa una repetición, tinte por defecto)
MATERIALES = {
    "Marmol":   (0, 1.5, (0.95, 0.93, 0.89)),
    "Sillar":   (1, 1.1, (0.87, 0.81, 0.70)),
    "Estuco":   (2, 1.6, (0.90, 0.82, 0.67)),
    "Teja":     (3, 0.75, (0.72, 0.36, 0.25)),
    "Madera":   (4, 0.75, (0.50, 0.34, 0.20)),
    "Losas":    (5, 1.5, (0.82, 0.77, 0.68)),
    "Tierra":   (6, 1.6, (0.66, 0.54, 0.38)),
    "Roca":     (7, 1.5, (0.55, 0.52, 0.48)),
    "Oro":      (8, 0.8, (1.00, 0.77, 0.30)),
    "Metal":    (9, 0.8, (0.50, 0.51, 0.54)),
    "Bronce":   (9, 0.8, (0.62, 0.42, 0.22)),
    "Tela":     (10, 0.8, (0.62, 0.13, 0.12)),
    "Ramas":    (30, 1.0, (0.30, 0.45, 0.20)),      # tarjetas recortadas de hoja ancha (texturas_follaje.py)
    "Agujas":   (31, 1.0, (0.16, 0.30, 0.18)),      # tarjetas recortadas de abeto y pino
    "Corteza":  (32, 0.9, (0.46, 0.38, 0.30)),      # corteza de árbol (foto CC0)
    "Hoja":     (11, 0.6, (0.27, 0.42, 0.18)),
    "Agua":     (12, 1.6, (0.20, 0.50, 0.58)),
    "Fuego":    (13, 0.5, (1.00, 0.62, 0.22)),
    "Paja":     (14, 0.6, (0.90, 0.72, 0.36)),
    "Ladrillo": (15, 0.9, (0.70, 0.38, 0.27)),
    "Liso":     (16, 1.0, (0.80, 0.80, 0.80)),
    "Brillo":   (17, 1.0, (0.45, 1.00, 0.50)),
    "Hierba":   (18, 1.3, (0.46, 0.56, 0.26)),
    "Lona":     (19, 1.2, (0.76, 0.62, 0.43)),
    # las de las otras civilizaciones
    "Azulejo":  (20, 0.6, (0.16, 0.60, 0.60)),
    "Jeroglifo": (21, 1.2, (0.88, 0.77, 0.55)),
    "Mamposteria": (22, 1.3, (0.62, 0.63, 0.63)),
    "Troncos":  (23, 0.9, (0.55, 0.38, 0.22)),
    # las de las tropas y las criaturas
    "Cuero":    (24, 1.2, (0.45, 0.30, 0.18)),
    "Piel":     (25, 1.0, (0.85, 0.66, 0.52)),
    "Malla":    (26, 2.4, (0.60, 0.61, 0.63)),
    "Pelaje":   (27, 1.6, (0.45, 0.36, 0.26)),
    "Escamas":  (28, 2.2, (0.55, 0.56, 0.58)),
    "Plumas":   (29, 1.6, (0.80, 0.78, 0.74)),
}
NEGRO = (0.10, 0.10, 0.11)
ROJO = (0.62, 0.13, 0.12)
CREMA = (0.93, 0.87, 0.74)
OCRE = (0.91, 0.70, 0.38)
ROSA = (0.86, 0.50, 0.42)
ROJIZO = (0.74, 0.33, 0.25)
AZUL = (0.20, 0.36, 0.55)
HUECO = (0.09, 0.075, 0.065)
VERDE = (0.35, 0.50, 0.30)
ROCA_NEGRA = (0.26, 0.25, 0.26)
CUERDA = (0.74, 0.62, 0.40)
PIEL = (0.83, 0.62, 0.47)


class Pieza:
    """Una malla hecha de muchas piezas. Cada llamada de primitiva es una isla suelta (no se sueldan entre sí)."""

    def __init__(self, semilla=1):
        self.v, self.f, self.slot, self.suave, self.isla, self.bis = [], [], [], [], [], []
        self.slots, self.idx_slot = [], {}
        self.M = Matrix.Identity(4)
        self.n_isla, self.cache = 0, {}
        self.rng = random.Random(semilla)
        self.nivel = 1      # de 1 a 7: los tejados y las pilastras se enriquecen solos
        self.guardias = []  # (pies, delante, alto, arma): los pone el juego con el modelo de la tropa (ver guardia())
        self.uvf, self.nrm = [], []     # por cara: UV propias {punto: uv} y normal propia (las tarjetas del follaje), o None
        self.fuegos = []    # (sitio, radio): el fuego vivo (llamas, brasas, humo y luz) lo pone el juego (ver llama())

    # ── transformaciones ──
    @contextmanager
    def en(self, x=0, y=0, z=0, rot=0.0, esc=1.0, rx=0.0, ry=0.0):
        previa = self.M
        e = esc if isinstance(esc, (tuple, list)) else (esc, esc, esc)
        self.M = previa @ Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(rot), 4, "Z") @ \
            Matrix.Rotation(math.radians(ry), 4, "Y") @ Matrix.Rotation(math.radians(rx), 4, "X") @ Matrix.Diagonal((*e, 1))
        try: yield self
        finally: self.M = previa

    def u(self, a, b): return self.rng.uniform(a, b)

    # ── básico ──
    def nueva(self): self.n_isla += 1; self.cache = {}

    def p(self, q):
        w = self.M @ Vector(q)
        k = (round(w.x, 4), round(w.y, 4), round(w.z, 4))
        i = self.cache.get(k)
        if i is None:
            i = len(self.v); self.v.append((w.x, w.y, w.z)); self.cache[k] = i
        return i

    def cara(self, pts, mat, suave=False, bis=False, uv=None, normal=None):
        """mat: «Nombre», o («Nombre», tinte). uv: una (u, v) por punto, en vez de la proyección de siempre (las tarjetas
        recortadas del follaje usan un ramillete entero de su textura); normal: la que se le da a la luz (las tarjetas,
        la de la copa hacia fuera: así la copa se ilumina como un volumen y no como cien cartas)."""
        idx = [self.p(q) for q in pts]
        lim = []
        for i in idx:
            if not lim or (lim[-1] != i): lim.append(i)
        if len(lim) > 1 and lim[0] == lim[-1]: lim.pop()
        if len(set(lim)) < 3: return
        nombre, tinte = (mat, None) if isinstance(mat, str) else mat
        t = MATERIALES[nombre]
        clave = (nombre, tuple(tinte or t[2]))
        if clave not in self.idx_slot:
            self.idx_slot[clave] = len(self.slots); self.slots.append(clave)
        self.f.append(lim); self.slot.append(self.idx_slot[clave]); self.suave.append(suave)
        self.isla.append(self.n_isla); self.bis.append(bis)
        self.uvf.append({tuple(round(c, 4) for c in self.v[i]): tuple(t) for i, t in zip(idx, uv)} if uv else None)
        self.nrm.append(tuple((self.M.to_3x3() @ Vector(normal)).normalized()) if normal else None)

    # ── primitivas ──
    def caja(self, x, y, z, w, d, h, mat, techo=None, rot=0.0, bis=None, r=None, fondo=True):
        """Caja con la base centrada en (x, y, z). r: cuánto se estrecha arriba (0–1)."""
        self.nueva()
        k = 1.0 if r is None else r
        co, si = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        def P(a, b, c): return (x + a * co - b * si, y + a * si + b * co, z + c)
        hx, hy = w / 2, d / 2
        b = [P(-hx, -hy, 0), P(hx, -hy, 0), P(hx, hy, 0), P(-hx, hy, 0)]
        t = [P(-hx * k, -hy * k, h), P(hx * k, -hy * k, h), P(hx * k, hy * k, h), P(-hx * k, hy * k, h)]
        bb = (min(w, d, h) > 0.05) if bis is None else bis
        if fondo: self.cara([b[3], b[2], b[1], b[0]], mat, bis=bb)
        if min(w, d) > 0.8 and not bb and r is None:      # techo grande: con un marco, para que los rincones no lo oscurezcan entero
            m_ = 0.22
            i_ = [P(-hx + m_, -hy + m_, h), P(hx - m_, -hy + m_, h), P(hx - m_, hy - m_, h), P(-hx + m_, hy - m_, h)]
            self.cara(i_, techo or mat)
            for k_ in range(4): self.cara([t[k_], t[(k_ + 1) % 4], i_[(k_ + 1) % 4], i_[k_]], techo or mat)
        else: self.cara(t, techo or mat, bis=bb)
        for i in range(4):
            j = (i + 1) % 4
            self.cara([b[i], b[j], t[j], t[i]], mat, bis=bb)

    def barra(self, a, b, g, mat, g2=None, seg=4):
        """Barra de sección cuadrada (o de «seg» lados) entre dos puntos."""
        self.nueva()
        a, b = Vector(a), Vector(b); d = (b - a)
        if d.length < 1e-5: return
        d.normalize()
        up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
        s = d.cross(up).normalized(); t = s.cross(d)
        g2 = g if g2 is None else g2
        A, B = [], []
        for i in range(seg):
            an = 2 * math.pi * (i + 0.5) / seg
            o = s * math.cos(an) + t * math.sin(an)
            k = 0.7071 if seg == 4 else 0.5
            A.append(tuple(a + o * g * k)); B.append(tuple(b + o * g2 * k))
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([A[i], A[j], B[j], B[i]], mat, suave=seg > 4)
        self.cara(list(reversed(A)), mat); self.cara(B, mat)

    def torno(self, x, y, perfil, mat, seg=10, suave=True, giro=0.0, abajo=True, arco=(0, 360)):
        """Superficie de revolución: perfil = [(radio, z), …] de abajo arriba; mat puede ser una lista (uno por tramo)."""
        self.nueva()
        total = abs(arco[1] - arco[0]) >= 359.9
        n = seg if total else seg + 1
        an = [math.radians(arco[0] + (arco[1] - arco[0]) * i / seg + giro) for i in range(n)]
        fil = [[(x + r * math.cos(a), y + r * math.sin(a), z) for a in an] for r, z in perfil]
        for k in range(len(perfil) - 1):
            mt = mat[k] if isinstance(mat, list) else mat
            for i in range(seg):
                j = (i + 1) % n
                self.cara([fil[k][i], fil[k][j], fil[k + 1][j], fil[k + 1][i]], mt, suave)
        if abajo and perfil[0][0] > 1e-4: self.cara(list(reversed(fil[0])), mat[0] if isinstance(mat, list) else mat)
        if perfil[-1] != perfil[0] and perfil[-1][0] > 1e-4 and (total or arco[1] - arco[0] > 359): self.tapa(fil[-1], (x, y, perfil[-1][1]), mat[-1] if isinstance(mat, list) else mat)

    def cil(self, x, y, z, r, h, mat, seg=10, r2=None, suave=True, techo=None):
        r2 = r if r2 is None else r2
        self.nueva()
        a = [(x + r * math.cos(2 * math.pi * (i + .5) / seg), y + r * math.sin(2 * math.pi * (i + .5) / seg), z) for i in range(seg)]
        b = [(x + r2 * math.cos(2 * math.pi * (i + .5) / seg), y + r2 * math.sin(2 * math.pi * (i + .5) / seg), z + h) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([a[i], a[j], b[j], b[i]], mat, suave)
        self.cara(list(reversed(a)), mat)
        if r2 > 1e-4: self.tapa(b, (x, y, z + h), techo or mat)

    def tapa(self, aro, c, mat):
        """Tapa de un cilindro; las grandes, con un aro interior y centro (para la oclusión)."""
        R = math.hypot(aro[0][0] - c[0], aro[0][1] - c[1])
        if R < 0.28: return self.cara(aro, mat)
        n = len(aro)
        den = [(c[0] + (q[0] - c[0]) * 0.72, c[1] + (q[1] - c[1]) * 0.72, q[2]) for q in aro]
        for i in range(n):
            j = (i + 1) % n
            self.cara([aro[i], aro[j], den[j], den[i]], mat); self.cara([den[i], den[j], c], mat)

    def cono(self, x, y, z, r, h, mat, seg=8, suave=True): self.cil(x, y, z, r, h, mat, seg, r2=0.0, suave=suave)

    def esfera(self, x, y, z, r, mat, seg=8, anillos=5, sz=1.0, media=False):
        n = anillos
        perfil = []
        for k in range(n + 1):
            th = (math.pi / 2) * k / n if media else math.pi * k / n - math.pi / 2
            perfil.append((max(0.0, r * math.cos(th)) if abs(abs(th) - math.pi / 2) > 1e-4 else 0.0, z + r * sz * math.sin(th)))
        self.torno(x, y, perfil, mat, seg, True, abajo=media)

    def prisma(self, pts, y0, y1, mat, lados=None, bis=False):
        """Polígono (x, z) convexo o no, extruido de y0 a y1."""
        self.nueva()
        A = [(a, y0, b) for a, b in pts]; B = [(a, y1, b) for a, b in pts]
        self.cara(A, mat, bis=bis); self.cara(list(reversed(B)), mat, bis=bis)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.cara([A[i], B[i], B[j], A[j]], lados or mat, bis=bis)

    def placa(self, pts, z0, z1, mat, techo=None, bis=False):
        """Polígono en planta (x, y) extruido en altura."""
        self.nueva()
        A = [(a, b, z0) for a, b in pts]; B = [(a, b, z1) for a, b in pts]
        self.cara(list(reversed(A)), mat, bis=bis); self.cara(B, techo or mat, bis=bis)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.cara([A[i], A[j], B[j], B[i]], mat, bis=bis)

    def suelo(self, x0, y0, x1, y1, z, mat, paso=0.5, ondas=0.0):
        """Suelo en cuadrícula (para que la oclusión tenga dónde posarse), con faldón hasta z=0."""
        self.nueva()
        nx, ny = max(1, round((x1 - x0) / paso)), max(1, round((y1 - y0) / paso))
        H = [[z + (self.u(-ondas, ondas) if 0 < i < nx and 0 < j < ny else 0) for i in range(nx + 1)] for j in range(ny + 1)]
        P = lambda i, j: (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, H[j][i])
        for j in range(ny):
            for i in range(nx):
                self.cara([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)], mat, suave=ondas > 0)

    def arco(self, x, y, z, ancho, alto, grosor, hueco, arranque, mat, rot=0.0, seg=6, intrados=None):
        """Paño de muro con un arco de medio punto."""
        self.nueva()
        rad, hw = hueco / 2, ancho / 2
        with self.en(x, y, z, rot):
            per = [(-rad, 0.0), (-rad, arranque)] + [(-rad * math.cos(math.pi * k / seg), arranque + rad * math.sin(math.pi * k / seg)) for k in range(1, seg)] + [(rad, arranque), (rad, 0.0)]
            for s in (-1, 1):
                yy = s * grosor / 2
                def Q(*pts):
                    q = [(a, yy, b) for a, b in pts]
                    self.cara(q if s < 0 else list(reversed(q)), mat)
                Q((-hw, 0), (-rad, 0), (-rad, arranque), (-hw, arranque)); Q((rad, 0), (hw, 0), (hw, arranque), (rad, arranque))
                m = len(per) // 2
                izq, der = per[1:m + 1], per[m:-1]
                for a, b in zip(izq, izq[1:]): Q(a, b, (-hw, alto))
                Q((-hw, arranque), izq[0], (-hw, alto))
                for a, b in zip(der, der[1:]): Q(a, b, (hw, alto))
                Q(der[-1], (hw, arranque), (hw, alto))
                Q(per[m], (hw, alto), (-hw, alto))
            for a, b in zip(per, per[1:]):
                self.cara([(a[0], -grosor / 2, a[1]), (a[0], grosor / 2, a[1]), (b[0], grosor / 2, b[1]), (b[0], -grosor / 2, b[1])], intrados or mat, False)
            for s in (-1, 1):
                q = [(s * hw, -grosor / 2, 0), (s * hw, grosor / 2, 0), (s * hw, grosor / 2, alto), (s * hw, -grosor / 2, alto)]
                self.cara(q if s > 0 else list(reversed(q)), mat)
            self.cara([(-hw, -grosor / 2, alto), (hw, -grosor / 2, alto), (hw, grosor / 2, alto), (-hw, grosor / 2, alto)], mat)

    # ── tejados de teja ──
    def faldon(self, a, b, c, d, mat="Teja", paso=0.14, grosor=0.035, hileras=True):
        """Faldón: a–b es el alero (de izquierda a derecha visto desde fuera), c–d la cumbrera (c sobre b, d sobre a)."""
        a, b, c, d = map(Vector, (a, b, c, d))
        ux = (b - a); L = ux.length; ux.normalize()
        n = ux.cross(((d + c) / 2 - (a + b) / 2)).normalized()
        self.nueva()
        g = n * grosor
        arriba = [a + g, b + g, c + g] + ([d + g] if (d - c).length > 1e-4 else [])
        abajo = [a, b, c] + ([d] if (d - c).length > 1e-4 else [])
        self.cara([tuple(q) for q in arriba], mat); self.cara([tuple(q) for q in reversed(abajo)], "Madera")
        for i in range(len(arriba)):
            j = (i + 1) % len(arriba)
            self.cara([tuple(abajo[i]), tuple(abajo[j]), tuple(arriba[j]), tuple(arriba[i])], mat)
        if not hileras: return
        vy = n.cross(ux)
        H = max((c - a).dot(vy), (d - a).dot(vy))
        dx, cx = (d - a).dot(ux), (c - a).dot(ux)
        num = max(2, round(L / paso))
        for k in range(num):
            s = (k + 0.5) * L / num
            # hasta dónde sube la hilera
            h = H
            if dx > 1e-4 and s < dx: h = H * s / dx
            if cx < L - 1e-4 and s > cx: h = min(h, H * (L - s) / (L - cx))
            if h < 0.05: continue
            w1, w2, alto = 0.036, 0.016, 0.026
            base = a + ux * s + g - vy * 0.012
            fin = a + ux * s + g + vy * (h - (0.0 if h >= H - 1e-4 else 0.02))
            self.nueva()
            def sec(q): return [tuple(q - ux * w1), tuple(q - ux * w2 + n * alto), tuple(q + ux * w2 + n * alto), tuple(q + ux * w1)]
            A, B = sec(base), sec(fin)
            for i in range(3): self.cara([A[i], A[i + 1], B[i + 1], B[i]], mat)
            self.cara([A[3], A[2], A[1], A[0]], mat)

    def cumbrera(self, a, b, mat="Teja"):
        oro = self.nivel >= 6
        self.barra(a, b, 0.1 if oro else 0.085, "Oro" if oro else mat, seg=6)
        if self.nivel < 4: return
        d = (Vector(b) - Vector(a)).normalized()      # acróteras en los dos cabos
        for q, s in ((Vector(a), 1), (Vector(b), -1)):
            q = q + d * s * 0.03
            mt = "Oro" if oro else "Marmol"
            self.caja(q.x, q.y, q.z - 0.02, 0.09, 0.09, 0.07, mt, bis=False)
            self.torno(q.x, q.y, [(0.03, q.z + 0.05), (0.055, q.z + 0.1), (0.03, q.z + 0.15), (0.0, q.z + 0.21)], mt, 6, True, abajo=False)

    def tejado2(self, x0, y0, x1, y1, z, h, mat="Teja", eje="x", alero=0.1, muro=None, hileras=True):
        """A dos aguas. eje: dirección de la cumbrera. muro: material de los hastiales (se cierran)."""
        if eje == "y":
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            with self.en(xm, ym, 0, 90): return self.tejado2(y0 - ym, x0 - xm, y1 - ym, x1 - xm, z, h, mat, "x", alero, muro, hileras)
        ym = (y0 + y1) / 2; hy = (y1 - y0) / 2
        k = h / hy; za = z - alero * k
        X0, X1 = x0 - alero * 0.8, x1 + alero * 0.8
        self.faldon((X0, y0 - alero, za), (X1, y0 - alero, za), (X1, ym, z + h), (X0, ym, z + h), mat, hileras=hileras)
        self.faldon((X1, y1 + alero, za), (X0, y1 + alero, za), (X0, ym, z + h), (X1, ym, z + h), mat, hileras=hileras)
        self.cumbrera((X0, ym, z + h + 0.04), (X1, ym, z + h + 0.04), mat)
        if muro:
            for s, xx in ((-1, x0), (1, x1)):
                self.nueva()
                q = [(xx, y0, z), (xx, ym, z + h), (xx, y1, z)]
                self.cara(q if s < 0 else list(reversed(q)), muro)
                # dos maderos (o cornisas) que siguen el hastial
                for yy in (y0 - alero, y1 + alero):
                    self.barra((xx + s * alero * 0.75, yy, za - 0.01), (xx + s * alero * 0.75, ym, z + h - 0.01), 0.04, "Madera")

    def tejado4(self, x0, y0, x1, y1, z, h, mat="Teja", alero=0.1, hileras=True):
        """A cuatro aguas."""
        if (y1 - y0) > (x1 - x0):
            xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
            with self.en(xm, ym, 0, 90): return self.tejado4(y0 - ym, x0 - xm, y1 - ym, x1 - xm, z, h, mat, alero, hileras)
        hy = (y1 - y0) / 2
        za = z - alero * h / hy
        x0 -= alero; x1 += alero; y0 -= alero; y1 += alero
        ym, m = (y0 + y1) / 2, (y1 - y0) / 2
        A, B = (x0 + m, ym, z + h), (x1 - m, ym, z + h)
        self.faldon((x0, y0, za), (x1, y0, za), B, A, mat, hileras=hileras)
        self.faldon((x1, y1, za), (x0, y1, za), A, B, mat, hileras=hileras)
        self.faldon((x0, y1, za), (x0, y0, za), A, A, mat, hileras=hileras)
        self.faldon((x1, y0, za), (x1, y1, za), B, B, mat, hileras=hileras)
        for c, q in (((x0, y0, za), A), ((x0, y1, za), A), ((x1, y0, za), B), ((x1, y1, za), B)):
            self.barra((c[0], c[1], c[2] + 0.045), (q[0], q[1], q[2] + 0.045), 0.06, mat, seg=5)
        if (x1 - x0) - 2 * m > 0.02: self.cumbrera((A[0], ym, z + h + 0.045), (B[0], ym, z + h + 0.045), mat)

    def tejado1(self, x0, y0, x1, y1, z0, z1, mat="Teja", alero=0.08):
        """A un agua: alero delante (y0, a z0) y alto detrás (y1, a z1)."""
        k = (z1 - z0) / (y1 - y0)
        self.faldon((x0 - alero, y0 - alero, z0 - alero * k), (x1 + alero, y0 - alero, z0 - alero * k), (x1 + alero, y1, z1), (x0 - alero, y1, z1), mat)

    def tejado_torre(self, x, y, z, r, h, mat="Teja", seg=8, remate="Oro"):
        """Tejado cónico con hileras."""
        self.torno(x, y, [(r, z), (r, z + 0.03), (r * 0.5, z + h * 0.52), (0, z + h)], mat, seg, False, giro=180 / seg)
        for i in range(seg):
            a = 2 * math.pi * (i + 0.5) / seg
            self.barra((x + r * math.cos(a), y + r * math.sin(a), z + 0.03), (x, y, z + h + 0.015), 0.05, mat, 0.02)
        if remate:
            self.esfera(x, y, z + h + 0.03, 0.05, remate, 6, 4); self.cono(x, y, z + h + 0.06, 0.02, 0.1, remate, 5)

    # ── arquitectura ──
    def col(self, x, y, z, h, r=0.06, mat="Marmol", capitel=None, seg=8, base=True):
        cap = capitel or mat
        if base: self.caja(x, y, z, r * 2.7, r * 2.7, r * 0.6, mat, bis=False)
        zb = z + (r * 0.6 if base else 0)
        self.torno(x, y, [(r * 1.15, zb), (r, zb + r * 0.5), (r * 0.86, z + h - r * 1.6), (r * 1.3, z + h - r * 0.7)], [mat, mat, cap], seg, True, abajo=False)
        self.caja(x, y, z + h - r * 0.7, r * 2.8, r * 2.8, r * 0.7, cap, bis=False)

    def puerta(self, x, y, z, w, h, mat="Madera", marco="Marmol", arco=False, rot=0.0, tinte=None):
        with self.en(x, y, z, rot):
            t = w * 0.16
            for s in (-1, 1): self.caja(s * (w / 2 + t / 2), -0.02, 0, t, 0.07, h, marco, bis=False)
            hoja = (mat, tinte) if tinte else mat
            if arco:
                seg = 6
                pts = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(math.pi * k / seg), h + w / 2 * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
                self.prisma(pts, -0.012, 0.02, hoja)
                ro = w / 2 + t
                for k in range(seg):
                    a0, a1 = math.pi * k / seg, math.pi * (k + 1) / seg
                    self.prisma([(w / 2 * math.cos(a0), h + w / 2 * math.sin(a0)), (ro * math.cos(a0), h + ro * math.sin(a0)),
                                 (ro * math.cos(a1), h + ro * math.sin(a1)), (w / 2 * math.cos(a1), h + w / 2 * math.sin(a1))], -0.055, 0.01, marco)
            else:
                self.caja(0, -0.0, 0, w, 0.03, h, hoja, bis=False)
                self.caja(0, -0.02, h, w + t * 3, 0.1, t * 0.9, marco, bis=False)
            self.caja(0, -0.018, 0, 0.012, 0.012, h, ("Liso", HUECO), bis=False)
            for zz in (0.25, 0.7): self.caja(0, -0.02, h * zz, w, 0.012, 0.02, "Bronce", bis=False)

    def ventana(self, x, y, z, w, h, marco="Marmol", rot=0.0, arco=False, postigos=None, reja=False, luz=False):
        with self.en(x, y, z, rot):
            fondo = ("Brillo", (1.0, 0.72, 0.32)) if luz else ("Liso", HUECO)
            t = 0.03
            if arco:
                seg = 5
                pts = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(math.pi * k / seg), h + w / 2 * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
                self.prisma(pts, -0.008, 0.02, fondo)
                ro = w / 2 + t
                for k in range(seg):
                    a0, a1 = math.pi * k / seg, math.pi * (k + 1) / seg
                    self.prisma([(w / 2 * math.cos(a0), h + w / 2 * math.sin(a0)), (ro * math.cos(a0), h + ro * math.sin(a0)),
                                 (ro * math.cos(a1), h + ro * math.sin(a1)), (w / 2 * math.cos(a1), h + w / 2 * math.sin(a1))], -0.035, 0.01, marco)
            else:
                self.caja(0, 0, 0, w, 0.025, h, fondo, bis=False)
                self.caja(0, -0.015, h, w + t * 3, 0.06, t * 1.2, marco, bis=False)
            for s in (-1, 1): self.caja(s * (w / 2 + t / 2), -0.01, 0, t, 0.05, h, marco, bis=False)
            self.caja(0, -0.025, -0.035, w + t * 3.5, 0.08, 0.035, marco, bis=False)
            if postigos:
                for s in (-1, 1): self.caja(s * (w / 2 + t + w * 0.25), -0.025, 0, w * 0.5, 0.02, h, ("Madera", postigos), bis=False)
            if reja:
                for k in range(3): self.caja(-w / 2 + w * (k + 0.5) / 3, -0.02, 0, 0.012, 0.012, h, "Metal", bis=False)

    def cuerpo(self, x, y, z, w, d, h, mat, zocalo="Sillar", cornisa="Marmol", pilastras=None, franja=None):
        """Cuerpo de edificio: muro con zócalo, cornisa y (si se pide) pilastras en las esquinas."""
        self.caja(x, y, z, w, d, h, mat, bis=True)
        if zocalo: self.caja(x, y, z, w + 0.05, d + 0.05, 0.12, zocalo, bis=False)
        if cornisa:
            self.caja(x, y, z + h - 0.05, w + 0.05, d + 0.05, 0.05, cornisa, bis=False)
            self.caja(x, y, z + h, w + 0.11, d + 0.11, 0.04, cornisa, bis=False)
        if pilastras:
            for sx in (-1, 1):
                for sy in (-1, 1):
                    self.caja(x + sx * (w / 2 - 0.03), y + sy * (d / 2 - 0.03), z, 0.12, 0.12, h, pilastras, bis=False)
                    if self.nivel >= 6: self.caja(x + sx * (w / 2 - 0.03), y + sy * (d / 2 - 0.03), z + h - 0.17, 0.15, 0.15, 0.11, "Oro", bis=False)
        if franja: self.caja(x, y, z + h * 0.8, w + 0.02, d + 0.02, 0.06, franja, bis=False)
        return z + h + (0.04 if cornisa else 0)

    def almenas(self, x, y, z, w, d, mat, t=0.12, alto=0.17, sep=0.28, tapa=None, pretil=0.1):
        """Pretil con almenas alrededor de una azotea."""
        for s in (-1, 1):
            self.caja(x, y + s * (d / 2 - t / 2), z, w, t, pretil, mat, bis=False)
            self.caja(x + s * (w / 2 - t / 2), y, z, t, d - 2 * t, pretil, mat, bis=False)
        def fila(n, f):
            for k in range(n): f(k / (n - 1))
        nx, ny = max(2, round(w / sep)), max(2, round(d / sep))
        for s in (-1, 1):
            for k in range(nx):
                xx = x - w / 2 + t / 2 + 0.02 + (w - t - 0.04) * k / (nx - 1)
                self.caja(xx, y + s * (d / 2 - t / 2), z + pretil, 0.14, t + 0.02, alto, mat, techo=tapa, bis=True)
            for k in range(1, ny - 1):
                yy = y - d / 2 + t / 2 + (d - t) * k / (ny - 1)
                self.caja(x + s * (w / 2 - t / 2), yy, z + pretil, t + 0.02, 0.14, alto, mat, techo=tapa, bis=True)

    def almenas_r(self, x, y, z, r, mat, n=10, alto=0.17, t=0.1, pretil=0.1, tapa=None):
        self.torno(x, y, [(r, z), (r, z + pretil), (r - t, z + pretil), (r - t, z)], mat, 16, False, abajo=False)
        for k in range(n):
            a = 360 * k / n
            with self.en(x, y, z + pretil, a): self.caja(r - t / 2, 0, 0, t + 0.02, 2 * math.pi * r / n * 0.52, alto, mat, techo=tapa, bis=True)

    def escalera(self, x, y, z0, w, fondo, z1, mat="Marmol", n=3, rot=0.0):
        """Escalera que sube hacia +Y; su borde trasero queda en y."""
        with self.en(x, y, 0, rot):
            for k in range(n):
                f = fondo * (n - k) / n
                self.caja(0, -f / 2, z0 + (z1 - z0) * k / n, w, f, (z1 - z0) / n, mat, bis=False)

    def base(self, tam, mat="Losas", borde="Sillar", z=0.06, margen=0.12, paso=0.5):
        """Solar del edificio: bordillo y pavimento."""
        s = tam / 2 - margen
        if borde:
            for sg in (-1, 1):
                self.caja(0, sg * (s - 0.06), 0, 2 * s, 0.12, z + 0.03, borde, bis=True)
                self.caja(sg * (s - 0.06), 0, 0, 0.12, 2 * s - 0.24, z + 0.03, borde, bis=True)
            s -= 0.1
        self.suelo(-s, -s, s, s, z, mat, paso)
        return z

    def cupula(self, x, y, z, r, mat="Bronce", tambor=0.45, mtambor="Marmol", seg=14, nervios=0, linterna="Marmol", ventanas=8, tinte=None):
        m = (mat, tinte) if tinte else mat
        zt = z + r * tambor
        self.torno(x, y, [(r * 1.08, z), (r * 1.08, z + r * 0.06), (r, z + r * 0.08), (r, zt), (r * 1.1, zt), (r * 1.1, zt + r * 0.07), (r, zt + r * 0.07)], mtambor, seg, True)
        for k in range(ventanas):
            a = 360 * (k + 0.5) / ventanas
            with self.en(x, y, z + r * tambor * 0.28, a): self.caja(r * 0.99, 0, 0, 0.03, r * 0.2, r * tambor * 0.55, ("Liso", HUECO), bis=False)
        zc = zt + r * 0.07
        per = [(r * math.cos(math.pi / 2 * k / 6), zc + r * math.sin(math.pi / 2 * k / 6)) for k in range(6)] + [(r * 0.12, zc + r * 0.995)]
        self.torno(x, y, per, m, seg, True, abajo=False)
        for k in range(nervios):
            a = 2 * math.pi * k / nervios
            pts = [((r * 1.01) * math.cos(math.pi / 2 * t / 5), zc + (r * 1.01) * math.sin(math.pi / 2 * t / 5)) for t in range(6)]
            for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
                self.barra((x + r0 * math.cos(a), y + r0 * math.sin(a), z0), (x + r1 * math.cos(a), y + r1 * math.sin(a), z1), r * 0.06, "Oro")
        if linterna:
            zl = zc + r * 0.97
            self.cil(x, y, zl, r * 0.2, r * 0.25, linterna, 8)
            self.esfera(x, y, zl + r * 0.25, r * 0.2, m, 8, 3, media=True)
            self.esfera(x, y, zl + r * 0.52, r * 0.08, "Oro", 6, 4)

    # ── emblemas y banderas ──
    def sol(self, x, y, z, r, rot=0.0, mat="Oro", rayos=10):
        """El sol dorado de la Casa Valen, mirando a −Y."""
        with self.en(x, y, z, rot):
            n = 10
            self.prisma([(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)], -r * 0.22, 0, mat)
            for k in range(rayos):
                a = 2 * math.pi * k / rayos; l = r * (1.85 if k % 2 == 0 else 1.5); w = 0.26
                self.prisma([(r * 0.95 * math.cos(a - w), r * 0.95 * math.sin(a - w)), (l * math.cos(a), l * math.sin(a)), (r * 0.95 * math.cos(a + w), r * 0.95 * math.sin(a + w))], -r * 0.1, 0, mat)

    def tridente(self, x, y, z, h, rot=0.0, mat="Oro"):
        """El tridente dorado de la Clase de Tharos (emblema provisional), mirando a −Y."""
        with self.en(x, y, z, rot):
            g = h * 0.07
            self.caja(0, 0, 0, g, g, h * 0.6, mat, bis=False)
            self.caja(0, 0, h * 0.55, h * 0.5, g, g, mat, bis=False)
            for dx, hh in ((-0.25, 0.4), (0, 0.48), (0.25, 0.4)):
                self.caja(h * dx, 0, h * 0.55, g, g, h * hh * 0.7, mat, bis=False)
                self.cono(h * dx, 0, h * 0.55 + h * hh * 0.65, g * 1.1, h * 0.16, mat, 4, False)

    def estandarte(self, x, y, z, h, w=0.3, rot=0.0, color=NEGRO, emblema="sol", asta="Bronce"):
        with self.en(x, y, z, rot):
            self.caja(0, 0, 0, 0.14, 0.14, 0.08, "Sillar")
            self.cil(0, 0, 0.06, 0.02, h, asta, 6)
            self.caja(0, -0.025, z * 0 + h - 0.06, w + 0.1, 0.025, 0.025, asta, bis=False)
            l = h * 0.46
            zt = h - 0.06
            self.prisma([(-w / 2, zt), (-w / 2, zt - l), (0, zt - l + w * 0.28), (w / 2, zt - l), (w / 2, zt)][::-1], -0.045, -0.03, ("Tela", color))
            for s in (-1, 1): self.caja(s * (w / 2 - 0.012), -0.04, zt - l, 0.024, 0.022, l, "Oro", bis=False)
            if emblema == "sol": self.sol(0, -0.046, zt - l * 0.45, w * 0.19)
            elif emblema == "tridente": self.tridente(0, -0.055, zt - l * 0.78, l * 0.6)
            self.esfera(0, 0, h + 0.09, 0.04, "Oro", 6, 4); self.cono(0, 0, h + 0.11, 0.025, 0.1, "Oro", 5)

    def pendon(self, x, y, z, w, l, rot=0.0, color=NEGRO, emblema="sol"):
        """Paño colgado de una pared (z es lo alto)."""
        with self.en(x, y, z, rot):
            self.caja(0, -0.02, -0.02, w + 0.06, 0.03, 0.03, "Bronce", bis=False)
            self.prisma([(-w / 2, -l), (0, -l - w * 0.3), (w / 2, -l), (w / 2, 0), (-w / 2, 0)], -0.03, -0.012, ("Tela", color))
            if emblema == "sol": self.sol(0, -0.03, -l * 0.42, w * 0.2)
            elif emblema == "tridente": self.tridente(0, -0.045, -l * 0.85, l * 0.65)

    def toldo(self, x, y, z, w, fondo, caida=0.16, c1=ROJO, c2=CREMA, n=6, rot=0.0, postes=True, alto=None):
        """Toldo a rayas que sale de una pared hacia −Y; z: altura en la pared."""
        with self.en(x, y, z, rot):
            for k in range(n):
                a, b = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n
                mt = ("Tela", c1 if k % 2 == 0 else c2)
                self.nueva()
                q = [(a, 0, 0), (b, 0, 0), (b, -fondo, -caida), (a, -fondo, -caida)]
                t = 0.015
                A = [(p[0], p[1], p[2] + t) for p in q]
                self.cara([A[3], A[2], A[1], A[0]], mt); self.cara(q, mt)
                for i in range(4):
                    j = (i + 1) % 4
                    self.cara([q[i], A[i], A[j], q[j]], mt)
                self.prisma([(a, -caida - 0.07), ((a + b) / 2, -caida - 0.1), (b, -caida - 0.07), (b, -caida + 0.012), (a, -caida + 0.012)], -fondo - 0.012, -fondo, mt)
            if postes and alto:
                for s in (-1, 1): self.cil(s * (w / 2 - 0.03), -fondo + 0.02, -alto, 0.02, alto - caida, "Madera", 5)

    # ── objetos ──
    def anfora(self, x, y, z, h=0.26, tinte=(0.72, 0.42, 0.27), seg=7):
        r = h * 0.3
        self.torno(x, y, [(r * 0.35, z), (r, z + h * 0.5), (r * 0.75, z + h * 0.72), (r * 0.32, z + h * 0.82), (r * 0.5, z + h)], ("Estuco", tinte), seg, True)
        for s in (-1, 1): self.barra((x + s * r * 0.4, y, z + h * 0.92), (x + s * r * 0.95, y, z + h * 0.66), 0.018, ("Estuco", tinte))

    def barril(self, x, y, z, r=0.11, h=0.26, tinte=None, tumbado=None):
        mt = ("Madera", tinte) if tinte else "Madera"
        ctx = self.en(x, y, z + r, tumbado, rx=90) if tumbado is not None else self.en(x, y, z)
        with ctx:
            z0 = -h / 2 if tumbado is not None else 0
            self.torno(0, 0, [(r * 0.82, z0), (r, z0 + h * 0.3), (r, z0 + h * 0.7), (r * 0.82, z0 + h), (r * 0.7, z0 + h), (r * 0.7, z0 + h * 0.94)], mt, 9, True)
            for k in (0.2, 0.72): self.torno(0, 0, [(r * 0.98, z0 + h * k), (r * 1.03, z0 + h * k), (r * 1.03, z0 + h * (k + 0.09)), (r * 0.98, z0 + h * (k + 0.09))], "Metal", 9, True, abajo=False)

    def caja_madera(self, x, y, z, s=0.26, rot=0.0, h=None, tinte=None):
        h = h or s
        mt = ("Madera", tinte or (0.62, 0.45, 0.27))
        self.caja(x, y, z, s * 0.94, s * 0.94, h * 0.96, mt, rot=rot, bis=False)
        with self.en(x, y, z, rot):
            o = s / 2 - 0.015
            for sx in (-1, 1):
                for sy in (-1, 1): self.caja(sx * o, sy * o, 0, 0.035, 0.035, h, "Madera", bis=False)
            for s_ in (-1, 1):
                for zz in (0, h - 0.03):
                    self.caja(0, s_ * o, zz, s, 0.03, 0.03, "Madera", bis=False); self.caja(s_ * o, 0, zz, 0.03, s, 0.03, "Madera", bis=False)

    def saco(self, x, y, z, r=0.12, tinte=(0.80, 0.70, 0.52), rot=0.0):
        with self.en(x, y, z, rot):
            self.torno(0, 0, [(r * 0.75, 0), (r, r * 0.45), (r * 0.9, r * 1.05), (r * 0.35, r * 1.4), (r * 0.5, r * 1.65)], ("Lona", tinte), 7, True)

    def monedas(self, x, y, z, r, h, n=10):
        """Montón de monedas: un cono bajo con discos sueltos por encima."""
        self.torno(x, y, [(r, z), (r * 0.8, z + h * 0.35), (r * 0.4, z + h * 0.8), (0, z + h)], "Oro", 9, False)
        for k in range(n):
            a, t = self.u(0, 6.28), self.u(0.15, 1.1)
            px, py = x + math.cos(a) * r * t, y + math.sin(a) * r * t
            zz = z + max(0.0, h * (1 - t)) + 0.005
            with self.en(px, py, zz, self.u(0, 360), rx=self.u(-28, 28)): self.cil(0, 0, 0, 0.05, 0.016, "Oro", 7, suave=False)

    def cofre(self, x, y, z, w=0.34, rot=0.0, abierto=True):
        with self.en(x, y, z, rot):
            d, h = w * 0.6, w * 0.45
            self.caja(0, 0, 0, w, d, h, ("Madera", (0.42, 0.25, 0.13)))
            for k in (-0.4, 0, 0.4): self.caja(w * k, 0, 0, 0.03, d + 0.015, h + 0.005, "Oro", bis=False)
            if abierto:
                self.esfera(0, 0, h * 0.85, w * 0.42, "Oro", 8, 4, sz=0.5, media=True)
                with self.en(0, d / 2, h, rx=-65): self.caja(0, -d / 2, 0, w, d, 0.05, ("Madera", (0.42, 0.25, 0.13)))
            else: self.caja(0, 0, h, w + 0.02, d + 0.02, 0.06, ("Madera", (0.42, 0.25, 0.13)))

    def tronco(self, a, b, r=0.09, seg=8):
        self.barra(a, b, r * 2, ("Madera", (0.44, 0.29, 0.17)), seg=seg)
        d = (Vector(b) - Vector(a)).normalized()
        for q, s in ((Vector(a), -1), (Vector(b), 1)):
            self.barra(tuple(q), tuple(q + d * s * 0.006), r * 1.66, ("Liso", (0.80, 0.62, 0.40)), seg=seg)

    def troncos(self, x, y, z, n, largo=0.9, r=0.085, rot=0.0, porfila=4):
        with self.en(x, y, z, rot):
            k = fila = 0
            while k < n:
                cuantos = max(1, porfila - fila)
                for i in range(cuantos):
                    if k >= n: break
                    xx = (i - (porfila - 1) / 2 + fila / 2) * r * 2.05
                    j = self.u(-0.05, 0.05)
                    self.tronco((xx, -largo / 2 + j, r + fila * r * 1.75), (xx, largo / 2 + j, r + fila * r * 1.75), r)
                    k += 1
                fila += 1
                if fila >= porfila: break

    def tablas(self, x, y, z, n, largo=0.8, ancho=0.4, rot=0.0):
        with self.en(x, y, z, rot):
            for k in range(n):
                self.caja(self.u(-.015, .015), self.u(-.03, .03), k * 0.055 + 0.03, ancho, largo, 0.04, ("Madera", (0.72 + self.u(-.05, .05), 0.54, 0.33)), bis=False)
            for s in (-1, 1): self.caja(0, s * largo * 0.3, 0, ancho + 0.06, 0.06, 0.03, "Madera", bis=False)

    def bloque(self, x, y, z, w=0.36, d=0.28, h=0.22, rot=0.0, mat="Marmol"): self.caja(x, y, z, w, d, h, mat, rot=rot, bis=True)

    def rueda(self, x, y, z, r=0.18, g=0.05, eje="x", radios=6, mat="Madera"):
        ctx = self.en(x, y, z, 90 if eje == "x" else 0, rx=90)
        with ctx:
            self.torno(0, 0, [(r * 0.8, -g / 2), (r, -g / 2), (r, g / 2), (r * 0.8, g / 2), (r * 0.8, -g / 2)], mat, 12, False, abajo=False)
            self.cil(0, 0, -g * 0.7, r * 0.2, g * 1.4, mat, 7)
            for k in range(radios):
                a = 2 * math.pi * k / radios
                self.barra((0, 0, 0), (r * 0.85 * math.cos(a), r * 0.85 * math.sin(a), 0), g * 0.7, mat)

    def carro(self, x, y, z, rot=0.0, carga=None):
        with self.en(x, y, z, rot):
            self.caja(0, 0, 0.17, 0.4, 0.62, 0.04, "Madera", bis=False)
            for s in (-1, 1):
                self.caja(s * 0.2, 0, 0.19, 0.03, 0.62, 0.14, ("Madera", (0.6, 0.43, 0.26)), bis=False)
                self.caja(0, s * 0.3, 0.19, 0.4, 0.03, 0.14, ("Madera", (0.6, 0.43, 0.26)), bis=False)
                self.rueda(s * 0.25, 0.05, 0.16, 0.16, 0.045)
                self.barra((s * 0.12, -0.3, 0.2), (s * 0.06, -0.72, 0.12), 0.035, "Madera")
            if carga == "oro": self.esfera(0, 0, 0.24, 0.2, "Oro", 8, 4, sz=0.8, media=True)
            elif carga == "paja": self.esfera(0, 0, 0.24, 0.27, "Paja", 8, 4, sz=0.9, media=True)
            elif carga == "marmol": self.bloque(0, 0.03, 0.21, 0.32, 0.42, 0.24)
            elif carga == "sacos":
                for k in range(3): self.saco(-0.1 + 0.1 * k, 0.12 - 0.12 * k, 0.21, 0.1, rot=40 * k)

    def cuerda(self, x, y, z, r=0.14, vueltas=3):
        for k in range(vueltas):
            rr = r * (1 - 0.06 * k); zz = z + k * 0.04
            self.torno(x, y, [(rr * 0.62, zz), (rr, zz + 0.0), (rr * 1.04, zz + 0.02), (rr, zz + 0.04), (rr * 0.62, zz + 0.04)], ("Paja", CUERDA), 10, True, abajo=False)

    def ancla(self, x, y, z, h=0.5, rot=0.0, rx=0.0, mat="Metal"):
        with self.en(x, y, z, rot, rx=rx):
            self.caja(0, 0, 0.06, 0.045, 0.045, h, mat, bis=False)
            self.caja(0, 0, h * 0.86, h * 0.55, 0.05, 0.05, "Madera", bis=False)
            pts = [(-h * 0.36, h * 0.34), (-h * 0.24, h * 0.14), (0, 0.04), (h * 0.24, h * 0.14), (h * 0.36, h * 0.34)]
            for a, b in zip(pts, pts[1:]): self.barra((a[0], 0, a[1]), (b[0], 0, b[1]), 0.055, mat)
            for s in (-1, 1): self.cono(s * h * 0.37, 0, h * 0.3, 0.05, 0.12, mat, 4, False)
            self.torno(0, 0, [(0.03, h + 0.04), (0.055, h + 0.06), (0.03, h + 0.1)], mat, 6, True)

    def bolardo(self, x, y, z, h=0.2, mat="Sillar"):
        self.torno(x, y, [(0.06, z), (0.05, z + h * 0.6), (0.075, z + h * 0.75), (0.06, z + h)], mat, 7, True)

    def tarjeta(self, c, n, tam, mat, var=None, giro=None, normal=None):
        """Una tarjeta de follaje recortada, de dos caras: centro c, mirando hacia n, de lado tam; var = cuál de los cuatro
        ramilletes de la textura (al azar si no se dice). normal: la que ve la luz (por defecto, n)."""
        n = Vector(n).normalized()
        up = Vector((0, 0, 1)) if abs(n.z) < 0.95 else Vector((1, 0, 0))
        ux = up.cross(n).normalized(); uy = n.cross(ux)
        g = self.u(0, 6.283) if giro is None else giro
        ux, uy = ux * math.cos(g) + uy * math.sin(g), -ux * math.sin(g) + uy * math.cos(g)
        var = self.rng.randrange(4) if var is None else var
        u0, v0 = (var % 2) * 0.5, (var // 2) * 0.5
        h = tam / 2; c = Vector(c)
        P = [tuple(c - ux * h - uy * h), tuple(c + ux * h - uy * h), tuple(c + ux * h + uy * h), tuple(c - ux * h + uy * h)]
        U = [(u0 + 0.004, v0 + 0.004), (u0 + 0.496, v0 + 0.004), (u0 + 0.496, v0 + 0.496), (u0 + 0.004, v0 + 0.496)]
        nn = tuple(normal) if normal is not None else tuple(n)
        self.nueva(); self.cara(P, mat, True, uv=U, normal=nn)
        self.nueva(); self.cara(list(reversed(P)), mat, True, uv=list(reversed(U)), normal=nn)

    def volumen(self, x, y, z, rx, ry, rz, mat, seg=12, anillos=7, irr=0.12, plano_abajo=False):
        """Bulto liso e irregular (el interior de una copa, una mata, una peña redondeada)."""
        self.nueva()
        filas = []
        for k in range(1, anillos):
            th = -math.pi / 2 + math.pi * k / anillos
            if plano_abajo and th < -0.35: th = -0.35
            fila = []
            for i in range(seg):
                a = 2 * math.pi * (i + 0.5 * (k % 2)) / seg
                f = 1 + self.u(-irr, irr)
                fila.append((x + rx * math.cos(th) * math.cos(a) * f, y + ry * math.cos(th) * math.sin(a) * f, z + rz * math.sin(th) * (1 + self.u(-irr, irr) * 0.5)))
            filas.append(fila)
        fondo = (x, y, z - rz * (0.35 if plano_abajo else 1.0)); cima = (x, y, z + rz)
        n = len(filas)
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([filas[0][j], filas[0][i], fondo], mat, True)
            self.cara([filas[-1][i], filas[-1][j], cima], mat, True)
        for k in range(n - 1):
            for i in range(seg):
                j = (i + 1) % seg
                self.cara([filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]], mat, True)

    def copa(self, x, y, z, rx, ry, rz, tinte, tam=None, densidad=1.0, mat="Ramas", interior=True, plano_abajo=False, cuelga=0.0):
        """Copa de árbol o mata como en los juegos de ahora: un volumen interior oscuro (lo que se ve entre los huecos) y,
        por encima, muchas tarjetas de ramilletes recortados, repartidas por la superficie y mirando hacia fuera, con la
        luz de una copa redonda. Menos tarjetas abajo, algo más claras arriba. cuelga: cuánto miran hacia abajo (sauces, abetos)."""
        r_med = (rx + ry + rz) / 3
        tam = (tam or max(0.18, r_med * 0.62)) * 0.78
        if interior:
            self.volumen(x, y, z, rx * 0.78, ry * 0.78, rz * 0.74, ("Hoja", tuple(c * 0.5 for c in tinte)), 10, 6, 0.1, plano_abajo)
        area = 4 * math.pi * ((rx * ry) ** 1.6 + (rx * rz) ** 1.6 + (ry * rz) ** 1.6) ** (1 / 1.6) / 3 ** (1 / 1.6)
        n = max(6, int(area / (tam * tam) * 2.2 * densidad))
        oro = math.pi * (3 - math.sqrt(5))
        for i in range(n):
            zz = 1 - 2 * (i + 0.5) / n
            if plano_abajo and zz < -0.3: zz = -0.3 + (zz + 0.3) * 0.25
            if zz < -0.55 and self.rng.random() < 0.5: continue          # por debajo, más clara
            rr = math.sqrt(max(0.0, 1 - zz * zz)); a = i * oro + self.u(-0.3, 0.3)
            d = Vector((rr * math.cos(a), rr * math.sin(a), zz))
            k = self.u(0.82, 1.06)
            pt = Vector((x + d.x * rx * k, y + d.y * ry * k, z + d.z * rz * k))
            fuera = Vector((d.x / rx, d.y / ry, d.z / rz)).normalized()
            mira = (fuera + Vector((self.u(-0.6, 0.6), self.u(-0.6, 0.6), self.u(-0.3, 0.5) - cuelga))).normalized()
            t = 0.88 + 0.22 * (zz + 1) / 2 + self.u(-0.07, 0.07)
            self.tarjeta(tuple(pt), tuple(mira), tam * self.u(0.85, 1.15), (mat, tuple(min(1.0, c * t) for c in tinte)), normal=tuple(fuera))

    def piedra(self, x, y, z, r, mat, aplasta=0.6, irr=0.2, seg=9, anillos=5):
        """Canto rodado irregular: una esfera baja con cada vértice desplazado (no dos iguales)."""
        self.nueva()
        rng = self.rng
        giro = rng.random() * 6.283; ex = 1 + (rng.random() - 0.5) * 0.5
        fil = []
        for k in range(anillos + 1):
            th = math.pi * k / anillos - math.pi / 2
            if k in (0, anillos):
                fil.append([(x, y, z + r * aplasta * math.sin(th) * (1 + (rng.random() - 0.5) * irr))] * seg); continue
            fila = []
            for i in range(seg):
                a = 2 * math.pi * i / seg + giro
                rr = r * math.cos(th) * (1 + (rng.random() - 0.5) * 2 * irr)
                fila.append((x + rr * math.cos(a) * ex, y + rr * math.sin(a) / ex, z + r * aplasta * math.sin(th) * (1 + (rng.random() - 0.5) * irr)))
            fil.append(fila)
        for k in range(anillos):
            for i in range(seg):
                j = (i + 1) % seg
                q = [fil[k][i], fil[k][j], fil[k + 1][j], fil[k + 1][i]]
                if k == 0: q = [fil[0][0], fil[1][j], fil[1][i]]
                elif k == anillos - 1: q = [fil[k][i], fil[k][j], fil[k + 1][0]]
                self.cara(q, mat, True)

    def hoguera(self, x, y, z, r=0.14, piedras=True, mat_piedra=("Roca", (0.42, 0.40, 0.37))):
        """Fogata de campamento: lecho de ceniza, corro de cantos de varios tamaños, leños en pirámide quemados por la punta,
        brasas y leña de repuesto al lado. La llama es viva (ver llama())."""
        rng = self.rng
        self.esfera(x, y, z, r * 1.3, ("Tierra", (0.5, 0.45, 0.4)), 14, 3, sz=0.06, media=True)          # tierra quemada
        self.esfera(x, y, z, r * 0.95, ("Tierra", (0.3, 0.28, 0.27)), 12, 3, sz=0.1, media=True)          # ceniza
        if piedras:
            n = 11
            for k in range(n):
                a = 2 * math.pi * (k + rng.random() * 0.3) / n
                rr = r * (1.12 + 0.06 * rng.random()); t = 0.85 + 0.3 * rng.random()
                c = tuple(min(1, v * t) for v in mat_piedra[1])
                self.piedra(x + rr * math.cos(a), y + rr * math.sin(a), z + 0.01, r * (0.2 + 0.1 * rng.random()), (mat_piedra[0], c))
        # leños en pirámide: la madera clara abajo, carbonizada arriba
        nl = 6
        for k in range(nl):
            a = 2 * math.pi * (k + rng.random() * 0.25) / nl
            pie = Vector((x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a), z + 0.01))
            cima = Vector((x + r * 0.08 * math.cos(a + 2), y + r * 0.08 * math.sin(a + 2), z + r * (1.05 + 0.2 * rng.random())))
            medio = pie.lerp(cima, 0.55)
            g = r * (0.2 + 0.06 * rng.random())
            self.barra(tuple(pie), tuple(medio), g, ("Madera", (0.34, 0.24, 0.15)), g * 0.95, seg=6)
            self.barra(tuple(medio), tuple(cima), g * 0.95, ("Liso", (0.07, 0.05, 0.045)), g * 0.6, seg=6)
        # leña de repuesto
        a0 = rng.random() * 6.283
        for k in range(3):
            c = Vector((x + r * 2.1 * math.cos(a0), y + r * 2.1 * math.sin(a0), z + r * 0.13 + (r * 0.24 if k == 2 else 0)))
            d = Vector((-math.sin(a0), math.cos(a0), 0)) * r * 0.75; o = Vector((math.cos(a0), math.sin(a0), 0)) * r * 0.22 * (k - 1 if k < 2 else 0)
            if k == 2: o = Vector((math.cos(a0), math.sin(a0), 0)) * 0.0
            self.barra(tuple(c + o - d), tuple(c + o + d), r * 0.24, ("Madera", (0.42, 0.3, 0.18)), seg=6)
        self.llama(x, y, z + r * 0.08, r * 0.9)

    def brasero(self, x, y, z, h=0.3, r=0.1):
        self.torno(x, y, [(r * 0.8, z), (r * 0.25, z + 0.05), (r * 0.25, z + h * 0.7), (r, z + h), (r * 0.8, z + h)], "Bronce", 8, True)
        self.llama(x, y, z + h * 0.95, r * 0.85)

    # Con FUEGOS_VIVOS, las llamas no se modelan: se deja el lecho de brasas y una marca (Fuego_<pieza>_<k>) donde el juego pone
    # el fuego animado (ModeloEdificio.Fuegos → Fuego.cs: llamas, chispas, humo y una luz que tiembla).
    FUEGOS_VIVOS = True

    def llama(self, x, y, z, r):
        if Pieza.FUEGOS_VIVOS:
            sitio = self.M @ Vector((x, y, z)); radio = (self.M.to_3x3() @ Vector((r, 0, 0))).length
            self.fuegos.append((sitio, radio))
            # brasas: un montoncito encendido (lo que se ve cuando la llama baja)
            self.esfera(x, y, z, r * 0.62, ("Brillo", (1.0, 0.34, 0.05)), 8, 3, sz=0.32, media=True)
            for k in range(5):
                a = k * 2.4 + self.rng.random()
                self.esfera(x + r * 0.42 * math.cos(a), y + r * 0.42 * math.sin(a), z + r * 0.05, r * (0.12 + 0.08 * self.rng.random()),
                            ("Brillo", (1.0, 0.55 + 0.25 * self.rng.random(), 0.12)), 5, 3, sz=0.7)
            return
        self.torno(x, y, [(r * 0.6, z), (r, z + r * 0.6), (r * 0.5, z + r * 1.7), (0, z + r * 2.7)], "Fuego", 7, True)
        self.torno(x + r * 0.45, y - r * 0.2, [(r * 0.3, z), (r * 0.45, z + r * 0.6), (0, z + r * 1.8)], ("Fuego", (1.0, 0.85, 0.45)), 5, True)
        self.torno(x - r * 0.4, y + r * 0.25, [(r * 0.3, z), (r * 0.42, z + r * 0.5), (0, z + r * 1.5)], ("Fuego", (1.0, 0.45, 0.12)), 5, True)

    def antorcha(self, x, y, z, rot=0.0):
        """Antorcha en una pared (la pared a su espalda, +Y)."""
        with self.en(x, y, z, rot):
            self.barra((0, 0, 0), (0, -0.07, 0.1), 0.03, "Metal"); self.llama(0, -0.075, 0.1, 0.035)

    def farol(self, x, y, z, h=0.7):
        self.cil(x, y, z, 0.05, 0.06, "Sillar", 7); self.cil(x, y, z + 0.05, 0.018, h, "Bronce", 5)
        self.cil(x, y, z + h, 0.05, 0.1, ("Brillo", (1.0, 0.75, 0.35)), 6); self.cono(x, y, z + h + 0.1, 0.075, 0.07, "Bronce", 6)

    def cipres(self, x, y, z, h=0.9, r=0.13):
        self.cil(x, y, z, 0.03, 0.1, "Madera", 5)
        self.torno(x, y, [(r * 0.6, z + 0.07), (r, z + h * 0.28), (r * 0.75, z + h * 0.6), (r * 0.3, z + h * 0.88), (0, z + h)], ("Hoja", (0.16, 0.30, 0.14)), 7, True)

    def arbol(self, x, y, z, h=0.7, r=0.3, tinte=(0.45, 0.50, 0.30)):
        self.barra((x, y, z), (x + 0.03, y, z + h * 0.5), 0.07, "Madera", 0.05)
        self.esfera(x + 0.02, y, z + h * 0.72, r, ("Hoja", tinte), 8, 5, sz=0.8)
        self.esfera(x - r * 0.5, y - r * 0.3, z + h * 0.6, r * 0.6, ("Hoja", tuple(c * 0.9 for c in tinte)), 7, 4, sz=0.8)
        self.esfera(x + r * 0.55, y + r * 0.2, z + h * 0.62, r * 0.6, ("Hoja", tuple(min(1, c * 1.1) for c in tinte)), 7, 4, sz=0.8)

    def mata(self, x, y, z, r=0.12, tinte=(0.30, 0.45, 0.18), flores=None):
        self.esfera(x, y, z + r * 0.3, r, ("Hoja", tinte), 7, 4, sz=0.75)
        if flores:
            for k in range(5):
                a = k * 1.256 + 0.4
                self.esfera(x + math.cos(a) * r * 0.75, y + math.sin(a) * r * 0.75, z + r * (0.55 + 0.25 * (k % 2)), r * 0.24, ("Liso", flores), 5, 3)

    def maceta(self, x, y, z, flores=(0.82, 0.22, 0.45)):
        self.torno(x, y, [(0.06, z), (0.09, z + 0.12), (0.1, z + 0.14), (0.08, z + 0.14)], ("Estuco", (0.75, 0.42, 0.28)), 7, True)
        self.mata(x, y, z + 0.13, 0.1, flores=flores)

    def estatua(self, x, y, z, h=0.5, mat="Marmol", pedestal=0.22, lanza=False, rot=0.0):
        with self.en(x, y, z, rot):
            if pedestal:
                self.caja(0, 0, 0, 0.24, 0.24, pedestal, "Sillar"); self.caja(0, 0, pedestal, 0.28, 0.28, 0.035, "Marmol", bis=False)
            zb = pedestal + (0.035 if pedestal else 0)
            self.torno(0, 0, [(h * 0.15, zb), (h * 0.1, zb + h * 0.35), (h * 0.13, zb + h * 0.62), (h * 0.14, zb + h * 0.74), (h * 0.05, zb + h * 0.82)], mat, 8, True)
            self.esfera(0, 0, zb + h * 0.9, h * 0.085, mat, 7, 5)
            self.barra((h * 0.13, 0, zb + h * 0.72), (h * 0.24, -h * 0.1, zb + h * 0.95), h * 0.07, mat)
            self.barra((-h * 0.13, 0, zb + h * 0.72), (-h * 0.18, -h * 0.06, zb + h * 0.42), h * 0.07, mat)
            if lanza: self.barra((h * 0.24, -h * 0.1, zb), (h * 0.24, -h * 0.1, zb + h * 1.25), 0.02, "Oro")

    def fuente(self, x, y, z, r=0.3):
        self.torno(x, y, [(r, z), (r, z + 0.13), (r * 0.86, z + 0.13), (r * 0.86, z + 0.04)], "Marmol", 12, False)
        self.cil(x, y, z + 0.08, r * 0.86, 0.015, "Agua", 12)
        self.torno(x, y, [(0.05, z), (0.035, z + 0.26), (r * 0.42, z + 0.34), (r * 0.36, z + 0.34), (0.04, z + 0.3)], "Marmol", 10, True)
        self.esfera(x, y, z + 0.36, 0.045, "Oro", 6, 4)

    def lanza(self, x, y, z, h=0.8, rx=0.0, ry=0.0, rot=0.0):
        with self.en(x, y, z, rot, rx=rx, ry=ry):
            self.cil(0, 0, 0, 0.014, h, "Madera", 5); self.cono(0, 0, h, 0.03, 0.12, "Metal", 4, False)

    def escudo(self, x, y, z, h=0.36, rot=0.0, rx=-10, color=NEGRO, emblema=True):
        """Scutum negro con umbo dorado, apoyado (mira a −Y)."""
        w = h * 0.62
        with self.en(x, y, z, rot, rx=rx):
            self.nueva()
            n = 4; R = w * 0.9
            q = []
            for k in range(n + 1):
                a = (k / n - 0.5) * 1.15
                q.append((R * math.sin(a), -R * math.cos(a) + R))
            for g, (mt) in ((0, ("Tela", color)),):
                for (a, b), (c, d) in zip(q, q[1:]):
                    self.cara([(a, b - 0.02, 0), (c, d - 0.02, 0), (c, d - 0.02, h), (a, b - 0.02, h)], mt)
                    self.cara([(a, b, h), (c, d, h), (c, d, 0), (a, b, 0)], mt)
                    self.cara([(a, b - 0.02, h), (c, d - 0.02, h), (c, d, h), (a, b, h)], "Oro")
                    self.cara([(a, b, 0), (c, d, 0), (c, d - 0.02, 0), (a, b - 0.02, 0)], "Oro")
                for k, s in ((0, 1), (n, -1)):
                    a, b = q[k]; r_ = [(a, b - 0.02, 0), (a, b - 0.02, h), (a, b, h), (a, b, 0)]
                    self.cara(r_ if s > 0 else r_[::-1], "Oro")
            if emblema: self.sol(0, -0.02, h * 0.5, w * 0.2, rayos=8)

    def maniqui(self, x, y, z, h=0.6, rot=0.0):
        with self.en(x, y, z, rot):
            self.cil(0, 0, 0, 0.03, h * 0.9, "Madera", 6); self.caja(0, 0, h * 0.68, 0.46, 0.045, 0.045, "Madera", bis=False)
            self.torno(0, 0, [(0.08, h * 0.38), (0.12, h * 0.55), (0.1, h * 0.75), (0.03, h * 0.8)], "Paja", 8, True)
            self.esfera(0, 0, h * 0.94, 0.085, "Paja", 7, 5)
            self.esfera(0, 0, h * 0.96, 0.09, "Metal", 7, 3, media=True)
            self.escudo(-0.2, -0.05, h * 0.38, 0.28, rx=0, color=ROJO, emblema=False)

    # Con GUARDIAS_VIVOS, los soldados de los edificios no se modelan: se deja una marca (Guardia_<pieza>_<k>_<arma>) y el juego
    # pone ahí la tropa de la civilización con su modelo y su animación (ModeloEdificio.Guardias). Sin él, la figurita de antes.
    GUARDIAS_VIVOS = True

    def guardia(self, x, y, z, h, rot, arma):
        """Apunta un guardia (True) o dice que hay que dibujarlo (False, sin GUARDIAS_VIVOS)."""
        if not Pieza.GUARDIAS_VIVOS: return False
        with self.en(x, y, z, rot):
            pies = self.M @ Vector((0, 0, 0)); delante = self.M @ Vector((0, -1, 0)); arriba = self.M @ Vector((0, 0, h))
        self.guardias.append((pies, (delante - pies).normalized(), (arriba - pies).length, arma or "nada"))
        return True

    def soldado(self, x, y, z, h=0.55, rot=0.0, arma="arco", capa=(0.10, 0.10, 0.11)):
        """Legionario de coraza negra y oro."""
        if self.guardia(x, y, z, h, rot, arma): return
        with self.en(x, y, z, rot, esc=h / 0.6):
            for s in (-1, 1):
                self.barra((s * 0.045, 0, 0), (s * 0.05, 0, 0.2), 0.07, ("Liso", PIEL)); self.caja(s * 0.045, -0.01, 0, 0.07, 0.1, 0.06, ("Liso", (0.25, 0.15, 0.08)), bis=False)
            self.torno(0, 0, [(0.115, 0.15), (0.09, 0.27)], ("Tela", ROJO), 8, False)
            self.torno(0, 0, [(0.09, 0.25), (0.12, 0.36), (0.11, 0.42), (0.04, 0.45)], ("Metal", (0.14, 0.14, 0.15)), 8, True)
            self.torno(0, 0, [(0.1, 0.25), (0.1, 0.28)], "Oro", 8, True)
            self.esfera(0, 0, 0.5, 0.062, ("Liso", PIEL), 7, 5)
            self.esfera(0, 0.006, 0.51, 0.072, ("Metal", (0.14, 0.14, 0.15)), 8, 4, media=True)
            self.caja(0, 0.01, 0.565, 0.03, 0.15, 0.07, ("Tela", ROJO), bis=False)
            for s in (-1, 1): self.esfera(s * 0.12, 0, 0.4, 0.05, "Oro", 6, 4)
            self.prisma([(-0.11, 0.1), (0.11, 0.1), (0.08, 0.43), (-0.08, 0.43)], 0.1, 0.125, ("Tela", capa))
            if arma == "arco":
                self.barra((0.12, 0, 0.4), (0.06, -0.2, 0.39), 0.05, ("Liso", PIEL)); self.barra((-0.12, 0, 0.4), (-0.02, -0.14, 0.38), 0.05, ("Liso", PIEL))
                pts = [(0.06, -0.13, 0.16), (0.06, -0.21, 0.28), (0.06, -0.23, 0.39), (0.06, -0.21, 0.5), (0.06, -0.13, 0.62)]
                for a, b in zip(pts, pts[1:]): self.barra(a, b, 0.022, "Madera")
                self.barra(pts[0], pts[-1], 0.006, ("Liso", CREMA))
            else:
                self.barra((0.12, 0, 0.4), (0.17, -0.08, 0.28), 0.05, ("Liso", PIEL)); self.barra((0.17, -0.08, 0.0), (0.17, -0.08, 0.72), 0.02, "Madera")
                self.cono(0.17, -0.08, 0.72, 0.03, 0.1, "Metal", 4, False)
                self.escudo(-0.13, -0.07, 0.08, 0.32, rx=0)

    def yunque(self, x, y, z, rot=0.0):
        with self.en(x, y, z, rot):
            self.cil(0, 0, 0, 0.12, 0.16, ("Madera", (0.4, 0.27, 0.16)), 8)
            self.caja(0, 0, 0.16, 0.12, 0.1, 0.06, "Metal"); self.caja(0, 0, 0.21, 0.26, 0.13, 0.07, "Metal")
            self.cono_x(0.13, 0, 0.25, 0.04, 0.14)

    def cono_x(self, x, y, z, r, l, mat="Metal"):
        with self.en(x, y, z, 0, ry=90): self.cono(0, 0, 0, r, l, mat, 6)

    def grua(self, x, y, z, h=1.2, brazo=0.9, rot=0.0, carga="marmol", rueda=True):
        """Grúa romana de trípode con tambor."""
        with self.en(x, y, z, rot):
            for s in (-1, 1): self.barra((s * 0.22, 0.12, 0), (0, -brazo, h), 0.075, "Madera", 0.06)
            self.barra((0, 0.3, 0), (0, -brazo, h), 0.022, ("Paja", CUERDA))
            self.barra((-0.22, 0.12, 0.12), (0.22, 0.12, 0.12), 0.06, "Madera"); self.barra((-0.13, -brazo * 0.45, h * 0.45), (0.13, -brazo * 0.45, h * 0.45), 0.05, "Madera")
            if rueda: self.rueda(0.36, 0.12, 0.27, 0.25, 0.12, radios=8)
            else: self.cil(0, 0.12, 0.1, 0.05, 0.1, "Madera", 6)
            self.rueda(0, -brazo, h - 0.02, 0.07, 0.04, radios=0)
            largo = h * 0.5 if carga else h * 0.3
            self.barra((0, -brazo - 0.03, h), (0, -brazo - 0.03, h - largo), 0.02, ("Paja", CUERDA))
            zc = h - largo
            if carga == "marmol":
                for s in (-1, 1): self.barra((0, -brazo - 0.03, zc), (s * 0.14, -brazo - 0.03, zc - 0.14), 0.014, ("Paja", CUERDA))
                self.bloque(0, -brazo - 0.03, zc - 0.36, 0.34, 0.26, 0.22)
            elif carga == "troncos":
                for s in (-1, 1): self.barra((0, -brazo - 0.03, zc), (s * 0.22, -brazo - 0.03, zc - 0.16), 0.014, ("Paja", CUERDA))
                for k, (dy, dz) in enumerate(((-0.07, -0.26), (0.07, -0.26), (0, -0.15))): self.tronco((-0.42, -brazo - 0.03 + dy, zc + dz), (0.42, -brazo - 0.03 + dy, zc + dz), 0.065, 7)
            elif carga == "caja": self.caja_madera(0, -brazo - 0.03, zc - 0.28, 0.26)

    def roca(self, x, y, z, rx, ry, h, mat="Roca", seg=9, anillos=4, irr=0.2, plano=False, suave=False):
        """Peñasco irregular apoyado en el suelo (facetado; con suave, redondeado y con bultos: las rocas del paisaje)."""
        self.nueva()
        fil = []
        for k in range(anillos + 1):
            th = math.pi / 2 * k / anillos
            c = math.cos(th) ** (0.6 if plano else 0.85)
            fila = []
            for i in range(seg):
                a = 2 * math.pi * (i + 0.5 * (k % 2)) / seg
                f = 1 + self.u(-irr, irr) * (0.5 if k == 0 else 1)
                fila.append((x + rx * c * f * math.cos(a), y + ry * c * f * math.sin(a), z + (h * math.sin(th) * (1 + self.u(-irr, irr) * 0.4) if k else 0)))
            fil.append(fila)
        for k in range(anillos):
            for i in range(seg):
                j = (i + 1) % seg
                if k == anillos - 1: self.cara([fil[k][i], fil[k][j], fil[k + 1][0]], mat, suave)
                else: self.cara([fil[k][i], fil[k][j], fil[k + 1][j]], mat, suave); self.cara([fil[k][i], fil[k + 1][j], fil[k + 1][i]], mat, suave)

    def en_superficie(self, origen, hacia):
        """Punto de lo ya dibujado que se ve desde «origen» mirando a «hacia» (para clavar cosas en la roca)."""
        o, h = self.M @ Vector(origen), self.M @ Vector(hacia)
        b = BVHTree.FromPolygons([Vector(q) for q in self.v], self.f)
        r = b.ray_cast(o, (h - o).normalized())
        return None if r[0] is None else self.M.inverted() @ r[0]

    def veta(self, x, y, z, r, mat="Oro"):
        """Pepita facetada."""
        self.torno(x, y, [(0, z - r * 0.8), (r, z - r * 0.1), (r * 0.8, z + r * 0.5), (0, z + r)], mat, 5, False, giro=self.u(0, 72))

    def red(self, x, y, z, w, h, rot=0.0):
        """Red tendida entre dos postes."""
        with self.en(x, y, z, rot):
            for s in (-1, 1): self.cil(s * w / 2, 0, 0, 0.025, h + 0.12, "Madera", 5)
            self.barra((-w / 2, 0, h + 0.06), (w / 2, 0, h + 0.06), 0.03, "Madera")
            for k in range(1, 8): self.barra((-w / 2 + w * k / 8, 0, 0.12 + 0.05 * abs(k - 4) / 4), (-w / 2 + w * k / 8, 0, h + 0.05), 0.01, ("Paja", (0.5, 0.48, 0.4)))
            for k in range(5):
                zz = 0.14 + (h - 0.12) * k / 4.5
                self.barra((-w / 2, 0, zz + 0.05), (0, 0, zz), 0.01, ("Paja", (0.5, 0.48, 0.4))); self.barra((0, 0, zz), (w / 2, 0, zz + 0.05), 0.01, ("Paja", (0.5, 0.48, 0.4)))

    def pez(self, x, y, z, l=0.2, rot=0.0, rx=0.0):
        with self.en(x, y, z, rot, rx=rx):
            mt = ("Metal", (0.66, 0.72, 0.78))
            self.prisma([(-l * 0.5, 0.03), (-l * 0.2, 0.0), (l * 0.2, 0.005), (l * 0.42, 0.035), (l * 0.2, 0.07), (-l * 0.2, 0.07)], -0.018, 0.018, mt)
            self.prisma([(-l * 0.45, 0.035), (-l * 0.68, 0.085), (-l * 0.6, 0.035), (-l * 0.68, -0.015)], -0.01, 0.01, mt)

    def casco(self, x, y, z, largo=2.0, manga=0.7, puntal=0.5, rot=0.0, forro=1.0, cuadernas=True, cubierta=False, tinte=(0.55, 0.36, 0.2), raya=None, n=10, espolon=False):
        """Casco de nave con la proa hacia −Y. forro: hasta qué altura está entablado (0–1)."""
        with self.en(x, y, z, rot):
            L = largo / 2
            def sec(t):
                """t de −1 (popa, +Y) a 1 (proa, −Y): (y, semimanga, quilla z, borda z)."""
                m = manga / 2 * (1 - abs(t) ** (2.6 if t < 0 else 2.0)) + 0.012
                arr = puntal * (0.35 * max(0, t) ** 2.4 + 0.5 * max(0, -t) ** 3)
                return -t * L, m, puntal * 0.22 * abs(t) ** 3, puntal + arr
            per = [(0.0, 0.0), (0.55, 0.08), (0.88, 0.35), (1.0, 0.7), (1.02, 1.0)]
            T = [-1 + 2 * k / n for k in range(n + 1)]
            filas = []
            for t in T:
                y_, m, zk, zb = sec(t)
                filas.append([(m * a, y_, zk + (zb - zk) * b) for a, b in per])
            tabl = [k for k in range(len(per) - 1) if per[k + 1][1] <= forro + 1e-6]
            g = 0.03
            for s in (-1, 1):
                for k in tabl:
                    self.nueva()
                    mt = ("Madera", raya) if raya and k == len(per) - 2 else ("Madera", tinte)
                    for i in range(n):
                        A, B = filas[i], filas[i + 1]
                        q = [(s * A[k][0], A[k][1], A[k][2]), (s * B[k][0], B[k][1], B[k][2]), (s * B[k + 1][0], B[k + 1][1], B[k + 1][2]), (s * A[k + 1][0], A[k + 1][1], A[k + 1][2])]
                        self.cara(q if s < 0 else q[::-1], mt)
                        qi = [(p_[0] * 0.93, p_[1], p_[2] + 0.015) for p_ in q]
                        self.cara(qi[::-1] if s < 0 else qi, ("Madera", tuple(c * 0.75 for c in tinte)))
                if len(tabl) == len(per) - 1:
                    for i in range(n): self.barra((s * filas[i][-1][0], filas[i][-1][1], filas[i][-1][2]), (s * filas[i + 1][-1][0], filas[i + 1][-1][1], filas[i + 1][-1][2]), 0.04, "Madera")
            # quilla, roda y codaste
            ys = [(sec(t)[0], sec(t)[2]) for t in T]
            for a, b in zip(ys, ys[1:]): self.barra((0, a[0], a[1] - 0.02), (0, b[0], b[1] - 0.02), 0.06, "Madera")
            yb, _, zk, zb = sec(1); self.barra((0, yb, zk), (0, yb - 0.1, zb + 0.12), 0.06, "Madera"); self.barra((0, yb - 0.1, zb + 0.12), (0, yb - 0.02, zb + 0.24), 0.05, "Madera")
            yb, _, zk, zb = sec(-1); self.barra((0, yb, zk), (0, yb + 0.1, zb + 0.1), 0.06, "Madera"); self.barra((0, yb + 0.1, zb + 0.1), (0, yb - 0.04, zb + 0.3), 0.05, "Oro" if espolon else "Madera")
            if cuadernas:
                for i in range(1, n):
                    for s in (-1, 1):
                        for k in range(len(per) - 1):
                            a, b = filas[i][k], filas[i][k + 1]
                            self.barra((s * a[0] * 0.96, a[1], a[2]), (s * b[0] * 0.96, b[1], b[2]), 0.045, ("Madera", (0.66, 0.47, 0.28)))
            if cubierta:
                self.nueva()
                for i in range(1, n - 1):
                    a, b = filas[i], filas[i + 1]
                    za, zc = a[3][2], b[3][2]
                    self.cara([(-a[3][0] * .95, a[3][1], za), (-b[3][0] * .95, b[3][1], zc), (b[3][0] * .95, b[3][1], zc), (a[3][0] * .95, a[3][1], za)], ("Madera", (0.68, 0.5, 0.31)))
            if espolon:
                yb = sec(1)[0]
                self.prisma_x([(yb + 0.1, 0.02), (yb - 0.28, 0.08), (yb - 0.28, 0.13), (yb + 0.1, 0.2)], 0.1, "Bronce")

    def prisma_x(self, pts, g, mat):
        """Polígono (y, z) extruido en x."""
        self.nueva()
        A = [(-g / 2, a, b) for a, b in pts]; B = [(g / 2, a, b) for a, b in pts]
        self.cara(A[::-1], mat); self.cara(B, mat)
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            self.cara([A[i], A[j], B[j], B[i]], mat)

    def remo(self, a, b):
        self.barra(a, b, 0.025, "Madera", seg=5)
        d = (Vector(b) - Vector(a)).normalized()
        self.barra(b, tuple(Vector(b) + d * 0.16), 0.03, "Madera", 0.075)

    def tienda(self, x, y, z, w=0.6, d=0.7, h=0.5, rot=0.0, tinte=None, ribete=None):
        """Tienda de campaña de lona, a dos aguas, con la entrada a −Y."""
        mt = ("Lona", tinte) if tinte else "Lona"
        with self.en(x, y, z, rot):
            self.nueva()
            hm = h * 0.28
            A = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
            k = 0.94
            for s in (-1, 1):
                q = [(s * w / 2, -d / 2, 0), (s * w / 2, d / 2, 0), (s * w / 2 * k, d / 2, hm), (s * w / 2 * k, -d / 2, hm)]
                self.cara(q if s > 0 else q[::-1], mt)
                q = [(s * w / 2 * 1.08, -d / 2 - .03, hm - .02), (s * w / 2 * 1.08, d / 2 + .03, hm - .02), (0, d / 2 + .03, h), (0, -d / 2 - .03, h)]
                self.cara(q if s > 0 else q[::-1], mt)
                if ribete: self.barra((s * w / 2 * 1.08, -d / 2 - .035, hm - .02), (0, -d / 2 - .035, h), 0.035, ribete)
            for yy, s in ((-d / 2, -1), (d / 2, 1)):
                q = [(-w / 2, yy, 0), (w / 2, yy, 0), (w / 2 * k, yy, hm), (0, yy, h * 0.99), (-w / 2 * k, yy, hm)]
                self.cara(q if s < 0 else q[::-1], mt)
            self.prisma([(-w * 0.14, 0), (w * 0.14, 0), (0, h * 0.72)], -d / 2 - 0.012, -d / 2, ("Liso", HUECO))
            for yy in (-d / 2 - .04, d / 2 + .04): self.cil(0, yy, 0, 0.018, h + 0.08, "Madera", 5)
            for s in (-1, 1):
                for yy in (-d / 2, d / 2): self.barra((s * w / 2 * 1.06, yy, hm - .02), (s * (w / 2 + 0.16), yy * 1.05, 0), 0.01, ("Paja", CUERDA))

    def empalizada(self, a, b, z=0.06, h=0.4, paso=0.1):
        a, b = Vector(a), Vector(b); n = max(2, round((b - a).length / paso))
        for k in range(n + 1):
            q = a + (b - a) * k / n; hh = h * (1 + self.u(-.08, .08))
            self.nueva(); self.torno(q.x, q.y, [(0.05, z), (0.048, z + hh), (0, z + hh + 0.08)], ("Madera", (0.48 + self.u(-.05, .05), 0.33, 0.2)), 6, False, abajo=False)
        d = (b - a)
        self.barra((a.x, a.y, z + h * 0.6), (b.x, b.y, z + h * 0.6), 0.05, "Madera")

    def valla(self, a, b, z=0.06, h=0.22, paso=0.4):
        a, b = Vector(a), Vector(b); n = max(1, round((b - a).length / paso))
        for k in range(n + 1):
            q = a + (b - a) * k / n; self.caja(q.x, q.y, z, 0.045, 0.045, h, "Madera", bis=False)
        for zz in (0.45, 0.85): self.barra((a.x, a.y, z + h * zz), (b.x, b.y, z + h * zz), 0.03, "Madera")

    # ───────────────────────── acabado ─────────────────────────
    def terminar(self, nombre, ancho_bisel=0.012, ao=True, rayos=20, radio=0.7, escala_uv=1.0):
        me = bpy.data.meshes.new(nombre)
        me.from_pydata(self.v, [], self.f)
        bm = bmesh.new(); bm.from_mesh(me)
        bm.faces.ensure_lookup_table(); bm.verts.ensure_lookup_table()
        ci = bm.faces.layers.int.new("isla")
        cc = bm.faces.layers.int.new("cara")
        for i, f in enumerate(bm.faces):
            f.material_index = self.slot[i]; f.smooth = self.suave[i]; f[ci] = self.isla[i]; f[cc] = i
        # orientar cada isla hacia fuera (las cerradas por volumen; las abiertas se dejan como se escribieron)
        islas = {}
        for f in bm.faces: islas.setdefault(f[ci], []).append(f)
        for fs in islas.values():
            cerrada = all(len(e.link_faces) == 2 for f in fs for e in f.edges)
            if cerrada: bmesh.ops.recalc_face_normals(bm, faces=fs)
        # bisel solo en los cantos vivos de las piezas marcadas
        mk = {}
        for i, f in enumerate(bm.faces): mk[f.index] = self.bis[i] if i < len(self.bis) else False
        aristas = [e for e in bm.edges if len(e.link_faces) == 2 and all(mk.get(f.index) for f in e.link_faces) and e.calc_face_angle(0) > 0.8 and e.calc_length() > 0.1]
        if aristas and ancho_bisel > 0:
            bmesh.ops.bevel(bm, geom=aristas, offset=ancho_bisel, offset_type="OFFSET", segments=1, profile=0.5, affect="EDGES", clamp_overlap=True, material=-1)
        # fuera lo que mira al suelo (no se ve nunca) y las caras degeneradas
        bm.faces.ensure_lookup_table(); bm.normal_update()
        sobra = [f for f in bm.faces if f.calc_area() < 1e-7 or (f.normal.z < -0.98 and max(v.co.z for v in f.verts) < 0.09)]
        bmesh.ops.delete(bm, geom=sobra, context="FACES")
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bm.to_mesh(me); bm.free()
        me.update()
        try: me.set_sharp_from_angle(angle=math.radians(42))
        except Exception: pass
        # UV, índice de textura, tinte y oclusión
        uv = me.uv_layers.new(name="UV"); idx = me.uv_layers.new(name="Textura")
        col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        bvh = None
        if ao:
            vs = [tuple(v.co) for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
            n0 = len(vs); vs += [(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)]; ps.append((n0, n0 + 1, n0 + 2, n0 + 3))
            bvh = BVHTree.FromPolygons(vs, ps)
            dirs = []
            for i in range(rayos):      # repartidas con densidad coseno (espiral de Fibonacci)
                r2 = (i + 0.5) / rayos; an = i * 2.39996
                dirs.append((math.sqrt(r2) * math.cos(an), math.sqrt(r2) * math.sin(an), math.sqrt(1 - r2)))
        def luz(q, nn):
            """Cuánto cielo se ve desde q (0–1); None si el punto está metido dentro de otra pieza (los rayos salen por detrás de una cara)."""
            t = nn.orthogonal().normalized(); b = nn.cross(t)
            s = 0.0; dentro = 0
            for dx, dy, dz in dirs:
                d = t * dx + b * dy + nn * dz
                h = bvh.ray_cast(q, d, radio)
                if h[0] is None: continue
                if h[1].dot(d) > 0: dentro += 1
                else: s += 1 - 0.75 * h[3] / radio
            return None if dentro > rayos * 0.3 else max(0.0, 1 - s / rayos)
        memo = {}
        Z = Vector((0, 0, 1))
        caras = me.attributes.get("cara")
        propias = {}      # índice de esquina -> normal propia
        for p in me.polygons:
            orig = caras.data[p.index].value if caras is not None else -1
            uvp = self.uvf[orig] if 0 <= orig < len(self.uvf) else None
            nrp = self.nrm[orig] if 0 <= orig < len(self.nrm) else None
            if uvp is not None:
                cos_ = [tuple(round(c, 4) for c in me.vertices[me.loops[li].vertex_index].co) for li in p.loop_indices]
                if all(q in uvp for q in cos_):
                    i_t = MATERIALES[self.slots[p.material_index][0]][0]
                    for li, q in zip(p.loop_indices, cos_): uv.data[li].uv = uvp[q]; idx.data[li].uv = (i_t, 0)
                    nn = Vector(nrp) if nrp else p.normal
                    o = luz(p.center + nn * 0.02, nn) if ao else 1.0
                    if o is None: o = 0.45
                    tinte = self.slots[p.material_index][1]
                    for li in p.loop_indices:
                        col.data[li].color = (tinte[0], tinte[1], tinte[2], o)
                        if nrp: propias[li] = nrp
                    continue
            nombre_m, tinte = self.slots[p.material_index]
            i_t, esc, _ = MATERIALES[nombre_m]
            n = p.normal
            if abs(n.z) > 0.999: ux, uy = Vector((1, 0, 0)), Vector((0, 1, 0))
            else:
                ux = Z.cross(n).normalized(); uy = n.cross(ux)
            if nombre_m == "Madera":     # las tablas, a lo largo de la cara
                v0 = [me.vertices[k].co for k in p.vertices]
                le, dl = 0, None
                for a, b in zip(v0, v0[1:] + v0[:1]):
                    if (b - a).length > le: le, dl = (b - a).length, (b - a).normalized()
                if dl is not None: ux, uy = dl, n.cross(dl)
            k = escala_uv / esc
            emis = nombre_m in ("Fuego", "Brillo", "Agua")
            os_ = []
            for li in p.loop_indices:
                vi = me.loops[li].vertex_index; co = me.vertices[vi].co
                uv.data[li].uv = (co.dot(ux) * k, co.dot(uy) * k)
                idx.data[li].uv = (i_t, 0)
                o = 1.0
                if ao and not emis:
                    nn = me.corner_normals[li].vector
                    cl = (vi, round(nn.x, 1), round(nn.y, 1), round(nn.z, 1))
                    o = memo.get(cl, -1)
                    if o == -1:
                        # el punto se mete un poco hacia el centro de la cara: así no nace dentro de la pieza vecina
                        o = memo[cl] = luz(co + (p.center - co) * 0.06 + nn * 0.006, nn)
                os_.append(o)
            buenos = [o for o in os_ if o is not None]
            if len(buenos) < len(os_):      # esquinas tapadas por otra pieza: toman la luz del resto de la cara
                c = luz(p.center + n * 0.006, n)
                if c is None: c = sum(buenos) / len(buenos) if buenos else 0.7
                os_ = [c if o is None else o for o in os_]
            for li, o in zip(p.loop_indices, os_): col.data[li].color = (tinte[0], tinte[1], tinte[2], o)
        if propias:
            todas = [tuple(c.vector) for c in me.corner_normals]
            for li, n_ in propias.items(): todas[li] = n_
            me.normals_split_custom_set(todas)
        if caras is not None: me.attributes.remove(caras)
        me.materials.clear()
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        ob["marcas"] = []
        for k, (pies, delante, alto, arma) in enumerate(self.guardias):
            # una marca por guardia: un triangulito de 1 de alto, con el origen en los pies, girado hacia donde mira (−Y) y
            # escalado a su altura. El juego solo lee su posición, giro y escala (las mallas no son legibles).
            mm = bpy.data.meshes.new("Guardia")
            mm.from_pydata([(0, 0, 0), (0.02, 0, 1), (-0.02, 0, 1)], [], [(0, 1, 2)])
            mo = bpy.data.objects.new("Guardia_%s_%d_%s" % (nombre, k, arma), mm)
            mo.location = pies
            mo.rotation_euler = (0, 0, math.atan2(delante.x, -delante.y))
            mo.scale = (alto, alto, alto)
            mo.hide_render = True
            bpy.context.scene.collection.objects.link(mo)
            ob["marcas"] = list(ob["marcas"]) + [mo.name]
        for k, (sitio, radio) in enumerate(self.fuegos):
            # una marca por fuego: el triangulito con el origen en la base de la llama y escalado a su radio
            mm = bpy.data.meshes.new("Fuego")
            mm.from_pydata([(0, 0, 0), (0.02, 0, 1), (-0.02, 0, 1)], [], [(0, 1, 2)])
            mo = bpy.data.objects.new("Fuego_%s_%d" % (nombre, k), mm)
            mo.location = sitio
            mo.scale = (radio, radio, radio)
            mo.hide_render = True
            bpy.context.scene.collection.objects.link(mo)
            ob["marcas"] = list(ob["marcas"]) + [mo.name]
        return ob
