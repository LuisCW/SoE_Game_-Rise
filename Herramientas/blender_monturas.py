# -*- coding: utf-8 -*-
"""
Las monturas de las tropas, modeladas por código con su propio esqueleto: los caballos de la caballería (cada tropa con sus
arreos) y el elefante de guerra de Zahar con su torre. El juego las anima por código (AnimadorMontura: paso, galope, la cabeza,
la cola, la trompa y las orejas) y sienta encima al jinete (la tropa de Modelos/Tropas, con el esqueleto de los héroes).

Cada una sale en Assets/Resources/Modelos/Monturas/<id>.fbx con:
  <id>_Cuerpo   la malla (pesada a los huesos), con el material de los edificios (UV2.x = textura, color de vértice = tinte)
  Esqueleto     raiz, cuerpo, cuello, cabeza, cola y, por pata, pata_<DI|DD|TI|TD>_1..3 (de arriba abajo); el elefante, además,
                trompa_1..4 y oreja_I / oreja_D
  Pies, Frente, Silla (donde va la pelvis del jinete); el elefante: Conductor, Torre_1, Torre_2 (los pies de los de la torre)
Medidas en metros, de verdad (un hombre mide 1,8): el juego escala montura y jinete igual. Delante es −y; la izquierda, +x.
El aspecto de los arreos y de la torre es una propuesta, no canon.

    blender --background --factory-startup --python Herramientas/blender_monturas.py -- [--solo halcon,elefante]
        [--salida <carpeta>] [--renders <carpeta>]
"""
import bpy, json, math, os, sys, time
from contextlib import contextmanager
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
from blender_imperial import Pieza, MATERIALES
import detalle_figuras as DF
from anatomia import Escultor

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.normpath(os.path.join(AQUI, ".."))
SALIDA = os.path.abspath(opcion("--salida", os.path.join(PROY, "Assets", "Resources", "Modelos", "Monturas")))
RENDERS = opcion("--renders"); RENDERS = os.path.abspath(RENDERS) if RENDERS else None
SOLO = [x for x in (opcion("--solo") or "").split(",") if x]
DETALLE = "--sin-detalle" not in argv          # texturas propias horneadas (detalle_figuras.py), como los héroes
TAM = int(opcion("--textura", "2048"))
TEX = os.path.join(PROY, "Assets", "Resources", "Modelos", "Edificios", "Texturas")
t0 = time.time()
def log(*a): print("[Monturas %4.0fs]" % (time.time() - t0), *a, flush=True)
DATOS = os.path.join(PROY, "Assets", "Resources", "Datos")
_c = json.load(open(os.path.join(DATOS, "civilizaciones.json"), encoding="utf-8"))
CIVS = {c["id"]: c for c in (_c["civilizaciones"] if isinstance(_c, dict) else _c)}


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def mul(c, k): return tuple(min(1.0, x * k) for x in c)
def S(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
V = Vector
ORO = ("Oro", (0.95, 0.75, 0.3)); BRONCE = ("Bronce", (0.72, 0.5, 0.26))
def tela(c): return ("Tela", c)
def cuero(c=(0.36, 0.22, 0.12)): return ("Cuero", c)
def metal(c=(0.62, 0.63, 0.66)): return ("Metal", c)
def madera(c=(0.5, 0.34, 0.2)): return ("Madera", c)


# ───────────────────────── esqueleto y pesos ─────────────────────────

class Esq:
    """Los huesos de una montura: nombre → (cabeza, cola, padre)."""
    def __init__(self): self.b = {}
    def hueso(self, n, a, b, padre=None): self.b[n] = (V(a), V(b), padre)
    def H(self, n): return self.b[n][0]
    def T(self, n): return self.b[n][1]

    def crear(self):
        arm = bpy.data.armatures.new("Esqueleto"); ob = bpy.data.objects.new("Esqueleto", arm)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        for o in bpy.context.view_layer.objects:
            if o: o.select_set(False)
        ob.select_set(True); bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        for n, (a, b, p) in self.b.items():
            e = arm.edit_bones.new(n); e.head = a; e.tail = b; e.roll = 0
        for n, (a, b, p) in self.b.items():
            if p: arm.edit_bones[n].parent = arm.edit_bones[p]
        bpy.ops.object.mode_set(mode="OBJECT")
        return ob


class Figura(Pieza):
    """Pieza que recuerda de cada isla cómo pesa: («rigido», hueso), («cadena», [huesos]) o («cuerpo», None)."""
    def __init__(self, semilla=1):
        super().__init__(semilla); self.tag = {}; self.actual = ("rigido", "cuerpo"); self.desfase = V((0, 0, 0))
    def nueva(self):
        super().nueva(); self.tag[self.n_isla] = self.actual + (self.desfase.copy(),)
    @contextmanager
    def desplazado(self, d):
        """Lo que se haga dentro sale movido «d», pero pesa a los huesos como si estuviera en su sitio: los dos caballos de
        un carro comparten esqueleto (el paso y el galope giran en torno al eje x, así que da igual a qué lado estén)."""
        prev = self.desfase; self.desfase = V(d)
        try:
            with self.en(*d): yield self
        finally: self.desfase = prev
    @contextmanager
    def peso(self, modo, que):
        prev = self.actual; self.actual = (modo, que)
        try: yield self
        finally: self.actual = prev
    def loft(self, pts, radios, mat, cerrar=(True, True), seg=12, lateral=V((1, 0, 0)), giro=None):
        """Un tubo por los puntos dados; en cada uno, una elipse (radio lateral, radio en el otro sentido)."""
        self.nueva()
        pts = [V(p) for p in pts]
        aros = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            e1 = (lateral - t * lateral.dot(t)).normalized(); e2 = t.cross(e1)
            r1, r2 = radios[i]
            aros.append([p + e1 * (math.cos(2 * math.pi * j / seg) * r1) + e2 * (math.sin(2 * math.pi * j / seg) * r2) for j in range(seg)])
        for A, B in zip(aros, aros[1:]):
            for j in range(seg):
                self.cara([A[j], A[(j + 1) % seg], B[(j + 1) % seg], B[j]], mat, suave=True)
        if cerrar[0]: self.cara(aros[0], mat, suave=True)
        if cerrar[1]: self.cara(list(reversed(aros[-1])), mat, suave=True)
        return aros


def pesos_cadena(p, E, cadena, mezcla=0.05):
    """El hueso de la cadena más cercano al punto, mezclado con el vecino junto a las articulaciones."""
    mejor = None
    for i, n in enumerate(cadena):
        a, b = E.H(n), E.T(n); d = b - a; L2 = max(d.length_squared, 1e-9)
        t = max(0.0, min(1.0, (p - a).dot(d) / L2))
        dist = (p - (a + d * t)).length
        if mejor is None or dist < mejor[0]: mejor = (dist, i, (p - a).dot(d) / L2, math.sqrt(L2))
    _, i, t, L = mejor
    w = {cadena[i]: 1.0}
    k = mezcla / L
    if i > 0 and t < k:
        f = 0.5 * (1 - max(t, -k) / k) if t < k else 0
        f = min(0.5, 0.5 * (k - t) / (2 * k)) if t > -k else 0.5
        w[cadena[i - 1]] = f; w[cadena[i]] -= f
    if i + 1 < len(cadena) and t > 1 - k:
        f = min(0.5, 0.5 * (t - (1 - k)) / (2 * k))
        w[cadena[i + 1]] = f; w[cadena[i]] -= f
    return w


def malla(fig, E, ESQ, nombre, peso_cuerpo):
    ob = fig.terminar(nombre, ao=True, rayos=16, radio=0.6)
    me = ob.data
    isla = me.attributes.get("isla")
    tag_v = {}
    for p in me.polygons:
        tg = fig.tag.get(isla.data[p.index].value, ("rigido", "cuerpo", V((0, 0, 0))))
        for vi in p.vertices: tag_v.setdefault(vi, tg)
    me.attributes.remove(isla)
    grupos = {}
    for v in me.vertices:
        modo, que, d_ = tag_v.get(v.index, ("rigido", "cuerpo", V((0, 0, 0))))
        co = v.co - d_
        if modo == "rigido": w = {que: 1.0}
        elif modo == "cadena": w = pesos_cadena(co, E, que)
        elif modo == "auto": w = que(co)
        else: w = peso_cuerpo(co)
        s = sum(w.values()) or 1
        for n, k in w.items():
            if k / s < 0.01: continue
            g = grupos.get(n) or ob.vertex_groups.new(name=n); grupos[n] = g
            g.add([v.index], k / s, "REPLACE")
    ob.parent = ESQ
    md = ob.modifiers.new("Esqueleto", "ARMATURE"); md.object = ESQ
    return ob


# ───────────────────────── el caballo ─────────────────────────

def esqueleto_caballo():
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0.25, 1.17), (0, -0.25, 1.17), "raiz")
    E.hueso("cuello", (0, -0.58, 1.36), (0, -0.92, 1.8), "cuerpo")
    E.hueso("cabeza", (0, -0.95, 1.86), (0, -1.33, 1.46), "cuello")
    E.hueso("cola", (0, 0.8, 1.24), (0, 1.0, 0.62), "cuerpo")
    for nom, x, y, ys, delantera in (("DI", 0.15, -0.5, None, True), ("DD", -0.15, -0.5, None, True), ("TI", 0.16, 0.52, None, False), ("TD", -0.16, 0.52, None, False)):
        if delantera:
            j = [(x, y, 1.02), (x * 0.97, y - 0.02, 0.48), (x * 0.95, y, 0.15), (x * 0.95, y - 0.05, 0.0)]
        else:
            j = [(x, y, 1.08), (x * 0.95, y + 0.12, 0.56), (x * 0.95, y + 0.05, 0.15), (x * 0.95, y + 0.02, 0.0)]
        for k in range(3):
            E.hueso("pata_%s_%d" % (nom, k + 1), j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s_%d" % (nom, k))
    return E


CUERPO_C = [  # y, z del centro, radio lateral, radio vertical
    (0.86, 1.22, 0.06, 0.07), (0.8, 1.22, 0.15, 0.2), (0.68, 1.21, 0.24, 0.29), (0.5, 1.19, 0.28, 0.33), (0.28, 1.16, 0.28, 0.32),
    (0.0, 1.15, 0.29, 0.33), (-0.25, 1.16, 0.28, 0.34), (-0.45, 1.2, 0.26, 0.34), (-0.62, 1.26, 0.2, 0.3), (-0.72, 1.3, 0.12, 0.2), (-0.76, 1.32, 0.04, 0.06)]


def seccion(tabla, y):
    """(z del centro, radio lateral, radio vertical) del tronco a la altura y (interpolando la tabla y, z, rl, rv)."""
    t = sorted(tabla)
    if y <= t[0][0]: return t[0][1:]
    for a, b in zip(t, t[1:]):
        if a[0] <= y <= b[0]:
            k = (y - a[0]) / (b[0] - a[0]); return tuple(a[i] + (b[i] - a[i]) * k for i in (1, 2, 3))
    return t[-1][1:]


def manto(m, tabla, y0, y1, ang, extra, mat, borde=None, n=6, seg=10, caida=0.0):
    """Una tela sobre el lomo, ceñida al tronco: de y0 a y1 y de −ang a +ang grados desde arriba, «extra» por fuera; «caida»:
    cuánto se separa por abajo. Con borde, una orla en los dos bordes de abajo. Por las dos caras."""
    filas = []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        zc, rl, rv = seccion(tabla, y)
        fila = []
        for j in range(seg + 1):
            a = math.radians(-ang + 2 * ang * j / seg)
            e = extra + caida * (abs(a) / math.radians(ang)) ** 2
            fila.append(V((math.sin(a) * (rl + e), y, zc + math.cos(a) * (rv + e))))
        filas.append(fila)
    m.nueva()
    for i in range(n):
        for j in range(seg):
            q = [filas[i][j], filas[i][j + 1], filas[i + 1][j + 1], filas[i + 1][j]]
            m.cara(q, mat, suave=True); m.cara(list(reversed(q)), mat, suave=True)
    if borde:
        for j in (0, seg):
            for i in range(n):
                m.barra(filas[i][j], filas[i + 1][j], 0.03, borde, seg=4)
    return filas



# ───────────────────────── cuerpos orgánicos (anatomia.py) ─────────────────────────

def cadena_suave(p, E, cadena, mezcla=0.12):
    """Como pesos_cadena, pero con una zona de mezcla más ancha en las articulaciones (la piel de un cuerpo de una pieza)."""
    return pesos_cadena(p, E, cadena, mezcla)


def dist_cadena(p, E, cadena):
    d = 9.0
    for n in cadena:
        a, b = E.H(n), E.T(n); v = b - a; L2 = max(v.length_squared, 1e-9)
        t = max(0.0, min(1.0, (p - a).dot(v) / L2)); d = min(d, (p - (a + v * t)).length)
    return d


def peso_organico(E, pc, cuello=("cuello", "cabeza"), extra=(), patas_alto=0.28, patas_radio=(0.3, 0.17), cuello_y=(-0.5, -0.7), cuello_z=1.15):
    """Pesos de una piel de una pieza: el tronco como peso_cuerpo_de; el cuello y la cabeza, por su cadena (mezclándose con
    el tronco en la base); cada pata, por su cadena, de la axila o la babilla para abajo; «extra»: más zonas, cada una
    (función de pertenencia, cadena)."""
    patas = [[n.replace("_1", "_%d" % k) for k in (1, 2, 3)] for n in E.b if n.startswith("pata_") and n.endswith("_1")]
    def w(p):
        cand = []
        for f, cad in extra: cand.append((f(p), cad))
        cand.append((S(cuello_y[0], cuello_y[1], p.y) * S(cuello_z - 0.1, cuello_z + 0.1, p.z), list(cuello)))
        patas_k = []
        for cad in patas:
            top = E.H(cad[0])
            patas_k.append((S(top.z + 0.02, top.z - patas_alto, p.z) * S(patas_radio[0], patas_radio[1], dist_cadena(p, E, cad)), cad))
        tp = sum(k for k, _ in patas_k)
        if tp > 1: patas_k = [(k / tp, c) for k, c in patas_k]
        zonas, rem = [], 1.0
        for k, cad in cand:            # por prioridad: la trompa antes que el cuello
            k = min(k, 1.0) * rem
            if k > 1e-4: zonas.append((k, cad)); rem -= k
        for k, cad in patas_k:
            k = k * rem
            if k > 1e-4: zonas.append((k, cad))
        tot = min(1.0, sum(k for k, _ in zonas))
        r = {}
        for k, cad in zonas:
            for n, x in cadena_suave(p, E, cad).items(): r[n] = r.get(n, 0) + k * x
        if tot < 1:
            for n, x in pc(p).items(): r[n] = r.get(n, 0) + (1 - tot) * x
        return r
    return w


def volcar(m, verts, caras, color_de):
    """Pasa la piel fundida a la figura: una isla, cada triángulo con el material que diga color_de(centro)."""
    m.nueva()
    for f in caras:
        P = [V(verts[i]) for i in f]
        m.cara([tuple(q) for q in P], color_de(sum(P, V()) / 3), suave=True)


# ── la cabeza del caballo (2026-12-07): con cara de verdad. Antes era un tubo con un morro y los ojos, dos bolas negras
#    pegadas encima: de cerca no se leía como caballo. Ejes de la cabeza: de la nuca (CAB_P0) al morro, «delante» (la frente
#    y la caña de la nariz) y de lado.
CAB_P0 = V((0, -0.99, 1.88)); CAB_D = V((0, -0.638, -0.770)); CAB_F = V((0, -0.770, 0.638)); CAB_L = 0.53; CAB_ROT = (50.4, 0, 0)
def cab(t, f=0.0, x=0.0): return CAB_P0 + CAB_D * (t * CAB_L) + CAB_F * f + V((x, 0, 0))
def ojo_caballo(s): return cab(0.25, 0.02, s * 0.079)
def ollar_caballo(s): return cab(1.035, 0.02, s * 0.031)      # en la cara de delante del morro, abiertos hacia los lados


def cabeza_caballo(A):
    R = CAB_ROT
    A.elipsoide(cab(0.06, -0.005), (0.088, 0.11, 0.088), R)                   # el cráneo (la nuca)
    A.elipsoide(cab(0.24, 0.02), (0.088, 0.13, 0.058), R)                     # la frente, ancha y plana
    A.tubo([cab(0.2, 0.0), cab(0.45, -0.005), cab(0.68, -0.012), cab(0.86, -0.012)],
           [(0.075, 0.07), (0.064, 0.062), (0.054, 0.058), (0.052, 0.058)], lateral=(1, 0, 0), seg=18)   # la caña de la nariz
    for s in (-1, 1):
        A.elipsoide(cab(0.2, -0.085, s * 0.056), (0.05, 0.11, 0.105), R)       # los carrillos: grandes y redondos
        A.tubo([cab(0.27, -0.005, s * 0.078), cab(0.4, -0.02, s * 0.07), cab(0.52, -0.03, s * 0.06)],
               [(0.012, 0.012), (0.011, 0.011), (0.006, 0.006)], seg=10)         # la cresta del pómulo, bajo el ojo
        o = ojo_caballo(s)
        A.elipsoide(o + V((s * -0.008, 0, 0)) + CAB_F * 0.024 + CAB_D * -0.008, (0.03, 0.045, 0.02), R)   # el arco del ojo (arriba y atrás)
        A.elipsoide(o + V((s * -0.006, 0, 0)) + CAB_F * -0.02, (0.024, 0.036, 0.013), R)                   # el párpado de abajo
        A.hueco(o + V((s * 0.012, 0, 0)), (0.021, 0.027, 0.017), R)                                        # la cuenca del globo
    A.elipsoide(cab(0.93, -0.008), (0.064, 0.078, 0.066), R)                  # el morro (el belfo de arriba)
    A.elipsoide(cab(0.86, -0.078), (0.046, 0.06, 0.034), R)                   # el belfo de abajo
    A.elipsoide(cab(0.76, -0.088), (0.034, 0.04, 0.028), R)                   # la barbilla
    for s in (-1, 1):
        A.elipsoide(ollar_caballo(s) + V((s * 0.006, 0, 0)) + CAB_D * -0.014, (0.022, 0.03, 0.024), R)    # el reborde del ollar
        A.hueco(ollar_caballo(s) + V((s * 0.006, 0, 0)), (0.012, 0.022, 0.017), (50.4, 0, s * 22))          # el ollar, abierto
        A.hueco(cab(0.86, -0.05, s * 0.05), (0.03, 0.1, 0.005), R)                                         # la boca (la comisura)
        # las orejas: hoja con su hueco por delante
        A.tubo([V((s * 0.045, -0.955, 1.915)), V((s * 0.056, -0.955, 1.985)), V((s * 0.064, -0.95, 2.05)), V((s * 0.068, -0.948, 2.075))],
               [(0.03, 0.022), (0.027, 0.02), (0.016, 0.012), (0.004, 0.004)], lateral=(1, 0, 0), seg=12)
        A.hueco(V((s * 0.058, -0.968, 2.0)), (0.017, 0.011, 0.04), (0, 0, s * 15))
    A.proteger(cab(0.5, 0.0), 0.36)


def cuerpo_caballo(E, cabeza=True):
    """La anatomía del caballo, a la medida de su esqueleto y de CUERPO_C (donde va la silla): tronco, pecho, cruz,
    paletillas, cuartos traseros, vientre, cuello con su cresta, cabeza (frente, carrillos, quijada, morro y ollares), orejas
    y patas con antebrazo, rodilla, caña, menudillo y cuartilla (las traseras con muslo, babilla, pierna y corvejón)."""
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in CUERPO_C], [(a * 0.97, b * 0.97) for _, _, a, b in CUERPO_C], seg=22)
    A.elipsoide((0, -0.66, 1.1), (0.21, 0.17, 0.25))                       # pecho
    for s in (-1, 1):
        A.elipsoide((s * 0.1, -0.7, 1.02), (0.1, 0.1, 0.14))                  # los pectorales, entre las manos
    A.elipsoide((0, -0.42, 1.41), (0.075, 0.26, 0.1), (-8, 0, 0))            # la cruz
    for s in (-1, 1):
        A.elipsoide((s * 0.16, -0.5, 1.2), (0.12, 0.17, 0.3), (-28, 0, 0))   # paletilla
        A.elipsoide((s * 0.15, -0.54, 1.0), (0.11, 0.13, 0.13))              # el brazo (encuentro)
        A.elipsoide((s * 0.155, 0.52, 1.2), (0.14, 0.25, 0.29), (12, 0, 0))  # cuartos traseros
        A.elipsoide((s * 0.16, 0.4, 0.93), (0.1, 0.13, 0.18), (-15, 0, 0))   # babilla
    A.elipsoide((0, 0.56, 1.37), (0.19, 0.3, 0.1))                          # la grupa
    A.elipsoide((0, 0.04, 0.97), (0.25, 0.46, 0.19))                         # vientre
    A.elipsoide((0, 0.8, 1.27), (0.07, 0.07, 0.08))                          # el nacimiento de la cola
    if not cabeza:      # el centauro: el pecho sube redondo hasta donde nace el torso de hombre
        A.elipsoide((0, -0.6, 1.36), (0.2, 0.2, 0.22)); A.elipsoide((0, -0.68, 1.2), (0.2, 0.14, 0.2))
    else:
        # cuello: alto y estrecho, con la cresta arriba
        npts = [(0, -0.5, 1.2), (0, -0.64, 1.42), (0, -0.78, 1.62), (0, -0.89, 1.78), (0, -0.96, 1.88)]
        A.tubo(npts, [(0.15, 0.3), (0.125, 0.25), (0.1, 0.19), (0.085, 0.14), (0.075, 0.11)], seg=18)
        A.tubo([(0, -0.55, 1.48), (0, -0.7, 1.67), (0, -0.84, 1.83), (0, -0.93, 1.93)], [(0.07, 0.07), (0.06, 0.06), (0.05, 0.05), (0.04, 0.04)], seg=12)
        cabeza_caballo(A)
    # patas
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        x = j[0].x
        if nom[0] == "D":
            A.tubo([j[0] + V((0, 0, 0.05)), j[0].lerp(j[1], 0.3), j[0].lerp(j[1], 0.7), j[1]], [(0.1, 0.12), (0.085, 0.1), (0.06, 0.07), (0.05, 0.055)], seg=14)
            A.elipsoide(j[1] + V((0, -0.008, 0)), (0.048, 0.055, 0.06))                    # rodilla
        else:
            A.tubo([j[0] + V((0, 0, 0.05)), j[0].lerp(j[1], 0.35), j[0].lerp(j[1], 0.75), j[1]], [(0.13, 0.17), (0.1, 0.14), (0.065, 0.085), (0.048, 0.07)], seg=14)
            A.elipsoide(j[1] + V((0, 0.012, 0.0)), (0.045, 0.07, 0.065))                   # corvejón
            A.elipsoide(j[1] + V((0, 0.065, 0.035)), (0.025, 0.03, 0.04))                 # la punta del corvejón
        A.tubo([j[1], j[1].lerp(j[2], 0.5), j[2]], [(0.036, 0.048), (0.032, 0.042), (0.036, 0.046)], seg=12)       # caña
        A.elipsoide(j[2] + V((0, 0.012, 0.0)), (0.042, 0.052, 0.045))                     # menudillo
        A.tubo([j[2], j[2].lerp(j[3], 0.55), j[3] + V((0, 0, 0.075))], [(0.036, 0.04), (0.034, 0.038), (0.042, 0.046)], seg=12)  # cuartilla
    return A


def colores_caballo(E, pelo, crin, calzas=None, puntas=None):
    """El color de cada parte: el pelo, las patas oscuras («puntas», como en el castaño), las calzas blancas, el morro gris
    y algo más claro el vientre y la cara interna de las patas."""
    rod = {n: E.H("pata_%s_2" % n).z for n in ("DI", "DD", "TI", "TD")}
    men = {n: E.H("pata_%s_3" % n).z for n in ("DI", "DD", "TI", "TD")}
    oscuro_ = mul((0.16, 0.13, 0.12), 1.0 if sum(pelo) < 1.5 else 1.4)
    def c(p):
        for s_ in (-1, 1):
            if (V(p) - ollar_caballo(s_)).length < 0.019: return ("Liso", (0.07, 0.05, 0.05))      # dentro del ollar
            if (V(p) - ojo_caballo(s_)).length < 0.03: return ("Pelaje", oscuro_)                   # la piel fina del párpado
        if p.y < -1.2 and p.z < 1.62: return ("Pelaje", mul((0.24, 0.2, 0.19), 1.0 if sum(pelo) < 1.5 else 1.5))
        if p.z < 0.75:
            nom = ("D" if p.y < 0 else "T") + ("I" if p.x > 0 else "D")
            if calzas and p.z < men[nom] + 0.1 + 0.05 * math.sin(p.x * 60 + p.y * 40): return ("Pelaje", calzas)
            if puntas and p.z < rod[nom] + 0.04: return ("Pelaje", puntas)
        if p.z < 0.95 and abs(p.x) < 0.14 and -0.4 < p.y < 0.4: return ("Pelaje", mul(pelo, 1.12))
        return ("Pelaje", pelo)
    return c


def caballo(m, E, pelo, crin, cascos=("Liso", (0.12, 0.1, 0.09)), calzas=None, puntas=None, crin_mat="Pelaje",
            ojos=("Liso", (0.04, 0.03, 0.03)), cabeza=True):
    """El caballo: tronco, cuello, cabeza, patas, crin y cola."""
    pel = ("Pelaje", pelo)
    npts = [(0, -0.5, 1.3), (0, -0.66, 1.46), (0, -0.8, 1.64), (0, -0.92, 1.8), (0, -0.98, 1.88)]
    verts, caras = cuerpo_caballo(E, cabeza).fundir("caballo", voxel=0.0085, suave=8, tris=16000, factor=0.45)
    with m.peso("auto", peso_organico(E, peso_cuerpo_de(E))):
        volcar(m, verts, caras, colores_caballo(E, pelo, crin, calzas, puntas))
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1) if cabeza else ():   # los ojos, grandes y oscuros (el pardo casi negro del caballo), en su cuenca
            o = ojo_caballo(s)
            m.esfera(o.x + s * 0.002, o.y, o.z, 0.02, ojos, seg=16, anillos=10)
    # la crin: mechones a lo largo del cuello, y el copete
    rr_ = m.rng
    with m.peso("cadena", ["cuello", "cabeza"]):
        if not cabeza: pass
        elif DETALLE:
            # la crin: mechones que nacen en la cresta del cuello y caen hacia la derecha (y algunos a la izquierda), y el copete
            radios = [(0.17, 0.27), (0.14, 0.22), (0.11, 0.17), (0.09, 0.13), (0.075, 0.1)]
            def cuello_en(k):
                f = k * (len(npts) - 1); j = min(int(f), len(npts) - 2); t = f - j
                c = V(npts[j]).lerp(V(npts[j + 1]), t)
                ra = radios[j][0] + (radios[j + 1][0] - radios[j][0]) * t; rb = radios[j][1] + (radios[j + 1][1] - radios[j][1]) * t
                eje = (V(npts[j + 1]) - V(npts[j])).normalized()
                arriba = V((1, 0, 0)).cross(eje).normalized()
                if arriba.z < 0: arriba = -arriba
                return c, ra, rb, arriba
            for i in range(40):
                k = min(0.98, (i + rr_.uniform(0, 1)) / 40)
                c, ra, rb, arriba = cuello_en(k)
                lado = -1 if i % 4 else 1
                giro = math.radians(rr_.uniform(55, 80))            # cuánto cae por el lado del cuello
                pts = []
                for u in (0, 0.25, 0.5, 0.75, 1.0):
                    t = giro * u
                    pts.append(c + arriba * (math.cos(t) * rb * 1.04 + 0.012) + V((lado * math.sin(t) * ra * 1.1, 0, 0)) + V((0, 0.03 * u, -0.02 * u)))
                w = rr_.uniform(0.03, 0.045)
                m.loft(pts, [(w * (1 - 0.7 * u), 0.009 * (1 - 0.5 * u)) for u in (0, 0.25, 0.5, 0.75, 1.0)], (crin_mat, mul(crin, rr_.uniform(0.82, 1.12))), seg=6,
                       lateral=(V((0, 1, 0)) - arriba * arriba.y).normalized())
            for j in range(6):
                raiz = V(((j - 2.5) * 0.008, -0.985, 1.92))
                pts = [raiz + V((0, -0.06 * u, -0.1 * u * u)) for u in (0, 0.33, 0.66, 1.0)]
                m.loft(pts, [(0.022 * (1 - 0.8 * u), 0.007) for u in (0, 0.33, 0.66, 1.0)], (crin_mat, mul(crin, 0.95)), seg=6)
        else:
            for i in range(9):
                k = i / 8
                p = V((0, -0.55 - 0.4 * k, 1.5 + 0.38 * k))
                m.caja(0, p.y + 0.06, p.z - 0.02, 0.05, 0.07, 0.14 - 0.04 * k, ("Pelaje", crin), r=0.4)
            m.caja(0, -0.99, 1.88, 0.06, 0.05, 0.08, ("Pelaje", crin), r=0.5)
    with m.peso("cadena", ["cuerpo", "cola"]):
        m.loft([(0, 0.82, 1.25), (0, 0.9, 1.1), (0, 0.96, 0.9), (0, 1.0, 0.7), (0, 1.0, 0.58)], [(0.04, 0.05), (0.06, 0.07), (0.07, 0.06), (0.06, 0.05), (0.02, 0.02)], (crin_mat, crin), seg=8)
        if DETALLE:     # la cola: mechones sueltos que caen hasta el corvejón
            for j in range(22):
                a_ = 2 * math.pi * j / 22
                raiz = V((math.cos(a_) * 0.035, 0.86 + math.sin(a_) * 0.03, 1.18 - 0.05 * (j % 3)))
                L = rr_.uniform(0.5, 0.68)
                pts = [raiz + V((math.cos(a_) * 0.05 * u, 0.12 * u - 0.04 * u * u + math.sin(a_) * 0.04 * u, -L * u)) for u in (0, 0.25, 0.5, 0.75, 1.0)]
                m.loft(pts, [(0.03 * (1 - 0.75 * u), 0.01 * (1 - 0.5 * u)) for u in (0, 0.25, 0.5, 0.75, 1.0)], (crin_mat, mul(crin, rr_.uniform(0.82, 1.1))), seg=6,
                       lateral=V((-math.sin(a_), math.cos(a_), 0)))
    # los cascos (las patas van en la piel)
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        with m.peso("rigido", cad[2]):
            c = j[3]
            m.torno(c.x, c.y + 0.008, [(0.0, 0.0), (0.06, 0.0), (0.057, 0.03), (0.048, 0.075), (0.0, 0.08)], cascos, seg=14)


def silla(m, manta, borde, cuero_c, alto=1.5, y=-0.08):
    """La manta, la silla (con su borrén delante y detrás), la cincha y los estribos."""
    with m.peso("cuerpo", None):
        # la manta sobre el lomo, cayendo por los costados (ceñida al cuerpo)
        manto(m, CUERPO_C, y - 0.3, y + 0.32, 68, 0.012 + (alto - 1.5), manta, borde=borde, caida=0.02)
        m.caja(0, y, alto - 0.04, 0.24, 0.46, 0.05, cuero(cuero_c), r=0.9)
        m.caja(0, y - 0.22, alto - 0.03, 0.22, 0.05, 0.11, cuero(cuero_c), r=0.7)
        m.caja(0, y + 0.22, alto - 0.03, 0.24, 0.05, 0.12, cuero(cuero_c), r=0.7)
        # la cincha y el pretal
        with m.en(0, y + 0.05, 1.15):
            m.torno(0, 0, [(0.305, -0.03), (0.305, 0.03)], cuero(mul(cuero_c, 0.8)), seg=16, abajo=False)
    for s in (-1, 1):
        with m.peso("cuerpo", None):
            m.barra(V((s * 0.2, y - 0.04, alto - 0.08)), V((s * 0.33, y - 0.17, 0.92)), 0.012, cuero(mul(cuero_c, 0.8)), seg=4)
            with m.en(s * 0.34, y - 0.17, 0.86):
                m.caja(0, 0, 0, 0.012, 0.09, 0.06, metal((0.45, 0.45, 0.47)))


def bridas(m, cuero_c, adorno=None):
    """La cabezada (correas de la cabeza), el bocado y las riendas hasta delante de la silla."""
    c = cuero(mul(cuero_c, 0.8))
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            m.barra(V((s * 0.075, -0.97, 1.88)), V((s * 0.055, -1.27, 1.52)), 0.014, c, seg=4)
            m.esfera(s * 0.05, -1.29, 1.5, 0.014, metal(), seg=6, anillos=3)
        m.torno(0, -1.2, [(0.07, 1.56), (0.075, 1.6)], c, seg=12, abajo=False) if False else None
        m.barra(V((-0.08, -0.96, 1.9)), V((0.08, -0.96, 1.9)), 0.014, c, seg=4)
        m.barra(V((-0.07, -1.12, 1.78)), V((0.07, -1.12, 1.78)), 0.012, c, seg=4)
        if adorno:
            m.cil(0, -0.96, 1.92, 0.012, 0.03, ORO, seg=6)
            m.cono(0, -0.96, 1.95, 0.03, 0.12, adorno, seg=8)
    with m.peso("cadena", ["cuello", "cabeza"]):
        for s in (-1, 1):
            m.barra(V((s * 0.05, -1.28, 1.5)), V((s * 0.09, -0.9, 1.55)), 0.01, c, seg=4)
            m.barra(V((s * 0.09, -0.9, 1.55)), V((s * 0.11, -0.45, 1.5)), 0.01, c, seg=4)


def barda(m, mat, borde):
    """La barda de escamas del catafracto: cubre el cuerpo hasta medio costado, el pecho y el cuello; y la testera."""
    with m.peso("cuerpo", None):
        pts = [(0, y, z) for y, z, _, _ in CUERPO_C[1:-1]]
        # (por encima de las paletillas y los cuartos traseros, que abultan)
        manto(m, CUERPO_C, -0.66, 0.72, 105, 0.095, mat, borde=borde, n=12, seg=18, caida=0.035)
    with m.peso("cadena", ["cuerpo", "cuello"]):
        m.loft([(0, -0.5, 1.3), (0, -0.66, 1.46), (0, -0.8, 1.64), (0, -0.9, 1.78)], [(0.2, 0.3), (0.165, 0.25), (0.13, 0.2), (0.11, 0.155)], mat, cerrar=(False, False), seg=12)
    with m.peso("rigido", "cabeza"):
        m.loft([(0, -0.98, 1.9), (0, -1.08, 1.8), (0, -1.18, 1.67), (0, -1.27, 1.56)], [(0.095, 0.115), (0.085, 0.112), (0.072, 0.1), (0.062, 0.085)], metal((0.7, 0.62, 0.42)), cerrar=(False, False), seg=12)


# ───────────────────────── el elefante ─────────────────────────

def esqueleto_elefante():
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.4, 0))
    E.hueso("cuerpo", (0, 0.5, 1.95), (0, -0.5, 1.95), "raiz")
    E.hueso("cuello", (0, -1.0, 2.15), (0, -1.35, 2.3), "cuerpo")
    E.hueso("cabeza", (0, -1.35, 2.3), (0, -1.75, 2.05), "cuello")
    for k, (a, b) in enumerate((((0, -1.78, 1.95), (0, -1.9, 1.5)), ((0, -1.9, 1.5), (0, -1.95, 1.05)), ((0, -1.95, 1.05), (0, -1.93, 0.62)), ((0, -1.93, 0.62), (0, -1.85, 0.3)))):
        E.hueso("trompa_%d" % (k + 1), a, b, "cabeza" if k == 0 else "trompa_%d" % k)
    E.hueso("oreja_I", (0.32, -1.38, 2.35), (0.62, -1.25, 1.95), "cabeza")
    E.hueso("oreja_D", (-0.32, -1.38, 2.35), (-0.62, -1.25, 1.95), "cabeza")
    E.hueso("cola", (0, 1.25, 2.0), (0, 1.38, 1.15), "cuerpo")
    for nom, x, y in (("DI", 0.36, -0.75), ("DD", -0.36, -0.75), ("TI", 0.36, 0.8), ("TD", -0.36, 0.8)):
        d = nom[0] == "D"
        j = [(x, y, 1.7), (x, y + (0.0 if d else 0.06), 0.85), (x, y, 0.2), (x, y - 0.04, 0.0)]
        for k in range(3):
            E.hueso("pata_%s_%d" % (nom, k + 1), j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s_%d" % (nom, k))
    return E


ELEF_C = [(1.32, 2.0, 0.1, 0.12), (1.22, 2.02, 0.4, 0.5), (1.0, 2.02, 0.6, 0.66), (0.6, 1.98, 0.68, 0.72), (0.0, 1.95, 0.7, 0.74),
          (-0.6, 2.0, 0.68, 0.76), (-0.95, 2.1, 0.58, 0.68), (-1.12, 2.15, 0.36, 0.48), (-1.2, 2.18, 0.12, 0.15)]


def OJO_ELEFANTE(s): return V((s * 0.352, -1.665, 2.25))      # en la superficie (medida: x 0,36 ahí)


def cuerpo_elefante(E):
    """El elefante asiático de Zahar: tronco alto con el lomo arqueado, vientre caído, hombros y ancas, la cabeza con su doble
    frente abombada y los carrillos, la trompa (más gruesa arriba), y patas de columna con el pie de almohadilla."""
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in ELEF_C], [(a * 0.97, b * 0.97) for _, _, a, b in ELEF_C], seg=24)
    A.elipsoide((0, 0.0, 1.55), (0.6, 0.95, 0.42))                  # vientre
    A.elipsoide((0, -0.1, 2.5), (0.4, 0.95, 0.22), (4, 0, 0))       # el lomo arqueado
    for s in (-1, 1):
        A.elipsoide((s * 0.4, -0.72, 1.85), (0.3, 0.4, 0.58), (-10, 0, 0))    # hombro y brazo
        A.elipsoide((s * 0.38, 0.78, 1.95), (0.3, 0.44, 0.55), (12, 0, 0))    # anca
    A.tubo([(0, -0.95, 2.1), (0, -1.2, 2.25), (0, -1.42, 2.32), (0, -1.6, 2.25), (0, -1.74, 2.08), (0, -1.8, 1.92)],
           [(0.5, 0.58), (0.48, 0.58), (0.45, 0.54), (0.38, 0.46), (0.3, 0.36), (0.23, 0.25)], seg=22)
    for s in (-1, 1):
        A.elipsoide((s * 0.14, -1.47, 2.58), (0.17, 0.22, 0.19))           # la doble frente
        A.elipsoide((s * 0.26, -1.6, 2.08), (0.13, 0.2, 0.2), (-20, 0, 0))  # carrillos
        A.elipsoide((s * 0.29, -1.66, 2.27), (0.06, 0.07, 0.06))          # el arco del ojo
        # el ojo (2026-12-07): pequeño y hundido entre pliegues de piel, con el párpado grueso
        o = OJO_ELEFANTE(s)
        A.elipsoide(o + V((s * 0.002, 0.006, 0.03)), (0.03, 0.056, 0.022), (0, 0, s * 20))     # el párpado de arriba, grueso
        A.elipsoide(o + V((s * 0.0, 0.0, -0.03)), (0.026, 0.05, 0.018), (0, 0, s * 20))         # el de abajo
        A.elipsoide(o + V((-s * 0.004, 0.012, 0.0)), (0.026, 0.06, 0.05), (0, 0, s * 20))       # el pliegue alrededor
        A.hueco(o + V((s * 0.018, 0, 0)), (0.024, 0.032, 0.021), (0, 0, s * 20))                # la cuenca
        A.hueco(V((s * 0.13, -1.86, 1.72)), (0.1, 0.05, 0.008), (0, 0, -s * 20))               # la boca bajo la trompa
    A.proteger(V((0, -1.66, 2.2)), 0.42)
    A.elipsoide((0, -1.78, 1.78), (0.2, 0.14, 0.14))                       # el labio de arriba, bajo la trompa
    cad = ["trompa_%d" % k for k in (1, 2, 3, 4)]
    pts = [E.H(cad[0])] + [E.T(n) for n in cad]
    tp = [pts[0], pts[0].lerp(pts[1], 0.5), pts[1], pts[2], pts[3], pts[4], pts[4] + V((0, -0.07, 0.06))]
    A.tubo(tp, [(0.22, 0.21), (0.18, 0.17), (0.145, 0.14), (0.11, 0.105), (0.085, 0.08), (0.065, 0.062), (0.06, 0.055)], seg=18)
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        d = nom[0] == "D"
        A.tubo([j[0] + V((0, 0, 0.15)), j[0].lerp(j[1], 0.45), j[1], j[1].lerp(j[2], 0.5), j[2], j[3] + V((0, 0, 0.1))],
               [(0.33, 0.37), (0.27, 0.31), (0.23, 0.25), (0.205, 0.215), (0.21, 0.22), (0.245, 0.255)], seg=18)
        A.elipsoide(j[1] + V((0, -0.03 if d else 0.03, 0)), (0.2, 0.2, 0.17))     # codo o rodilla
        A.elipsoide(j[3] + V((0, 0, 0.07)), (0.255, 0.265, 0.08))                  # el pie, ancho y plano
    A.tubo([(0, 1.22, 2.05), (0, 1.32, 1.65), (0, 1.38, 1.25)], [(0.06, 0.07), (0.04, 0.045), (0.028, 0.03)], seg=10)
    return A


def colores_elefante(piel_c):
    """Piel gris de cuero arrugado; las manchas rosadas de despigmentación en la cara y la base de la trompa (las tienen
    los elefantes asiáticos viejos); los pies más oscuros y polvorientos."""
    def c(p):
        # (2026-12-08: a baja frecuencia salían triángulos rosas grandes, como parches; ahora pecas finas y más apagadas,
        # más densas hacia la trompa)
        if p.y < -1.55 and 1.75 < p.z < 2.45:
            f = math.sin(p.x * 83 + p.z * 11) * math.sin(p.z * 71 + p.y * 23) * math.sin(p.x * 37 - p.y * 53)
            if f > 0.42 - 0.25 * max(0.0, min(1.0, (2.2 - p.z) / 0.45)):
                return ("Cuero", (0.6, 0.5, 0.47))
        if p.z < 0.28: return ("Cuero", mul(piel_c, 0.78))
        return ("Cuero", mul(piel_c, 0.96 + 0.06 * math.sin(p.x * 7 + p.y * 5)))
    return c


def elefante(m, E, piel_c):
    pi = ("Cuero", piel_c)
    trompa = ["cabeza"] + ["trompa_%d" % k for k in (1, 2, 3, 4)]
    def en_trompa(p): return S(-1.7, -1.82, p.y) * S(2.0, 1.86, p.z)
    verts, caras = cuerpo_elefante(E).fundir("elefante", voxel=0.016, suave=8, tris=16000, factor=0.45)
    with m.peso("auto", peso_organico(E, peso_cuerpo_de(E), extra=[(en_trompa, trompa)], patas_alto=0.5, patas_radio=(0.6, 0.42),
                                      cuello_y=(-0.85, -1.1), cuello_z=1.7)):
        volcar(m, verts, caras, colores_elefante(piel_c))
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            o = OJO_ELEFANTE(s)      # pardo ámbar, en su cuenca entre pliegues
            m.esfera(o.x + s * 0.004, o.y, o.z, 0.025, ("Liso", (0.16, 0.09, 0.04)), seg=14, anillos=8)
            m.esfera(o.x + s * 0.024, o.y - 0.004, o.z, 0.01, ("Liso", (0.03, 0.02, 0.02)), seg=8, anillos=5)
            # colmillos de marfil, con anillas de bronce
            m.barra(V((s * 0.17, -1.78, 1.85)), V((s * 0.2, -2.12, 1.62)), 0.075, ("Liso", (0.92, 0.88, 0.76)), 0.03, seg=6)
            m.barra(V((s * 0.2, -2.12, 1.62)), V((s * 0.18, -2.28, 1.72)), 0.03, ("Liso", (0.92, 0.88, 0.76)), 0.006, seg=6)
            m.cil(s * 0.19, -2.0, 1.66, 0.045, 0.04, BRONCE, seg=8)
    for s, n in ((1, "oreja_I"), (-1, "oreja_D")):
        with m.peso("rigido", n):
            # la oreja asiática: ancha arriba, con el lóbulo que cae hacia atrás y abajo, abombada hacia fuera, gruesa, y con
            # el borde de arriba enrollado hacia delante
            raiz = V((s * 0.47, -1.36, 2.44))
            perfil = [(0.0, 0.06), (0.1, 0.2), (0.26, 0.24), (0.4, 0.14), (0.47, -0.06), (0.43, -0.28), (0.33, -0.46), (0.2, -0.56),
                      (0.1, -0.5), (0.05, -0.32), (0.02, -0.14)]
            def P(dy, dz, f=0.0):
                return raiz + V((s * (0.03 + 0.16 * dy - 0.12 * dy * dy + 0.05 * (-dz) + f), dy, dz))
            borde_e = [P(dy, dz, 0.018) for dy, dz in perfil]; borde_i = [P(dy, dz, -0.018) for dy, dz in perfil]
            cy = sum(q[0] for q in perfil) / len(perfil); cz = sum(q[1] for q in perfil) / len(perfil)
            ce, ci = P(cy, cz, 0.03), P(cy, cz, -0.01)
            m.nueva()
            k_ = len(perfil)
            for k in range(k_):
                k2 = (k + 1) % k_
                tri_e = [ce, borde_e[k], borde_e[k2]]; tri_i = [ci, borde_i[k2], borde_i[k]]
                m.cara(tri_e if s > 0 else list(reversed(tri_e)), pi, suave=True)
                m.cara(tri_i if s > 0 else list(reversed(tri_i)), pi, suave=True)
                q = [borde_e[k], borde_i[k], borde_i[k2], borde_e[k2]]
                m.cara(q if s > 0 else list(reversed(q)), pi, suave=True)
            m.loft([P(dy, dz, 0.01) for dy, dz in perfil[:5]], [(0.03, 0.03)] * 5, pi, seg=8)
    with m.peso("cadena", ["cuerpo", "cola"]):
        for j in range(10):      # el pincel de la cola
            a_ = 2 * math.pi * j / 10
            m.barra(V((math.cos(a_) * 0.02, 1.38, 1.3)), V((math.cos(a_) * 0.05, 1.4 + math.sin(a_) * 0.03, 1.02)), 0.018, ("Pelaje", (0.12, 0.1, 0.09)), 0.004, seg=4)
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j3 = E.T(cad[2])
        with m.peso("rigido", cad[2]):
            for k in range(5):   # las uñas
                a = math.pi * (-0.42 + 0.21 * k)
                m.esfera(j3.x + math.sin(a) * 0.235, j3.y - math.cos(a) * 0.235, 0.05, 0.05, ("Liso", (0.82, 0.77, 0.68)), seg=8, anillos=4, sz=0.8)


def torre(m, c1, c2):
    """La gualdrapa y la torre de madera para los arqueros, con su toldo; el cojín del conductor en el cuello."""
    with m.peso("cuerpo", None):
        # la gualdrapa a los costados, con orla
        manto(m, ELEF_C, -0.65, 0.65, 72, 0.015, tela(c1), borde=tela(c2), n=6, seg=12, caida=0.04)
        # la plataforma y las barandas (cajas de tablas), con los postes y el toldo
        m.caja(0, 0, 2.65, 1.0, 1.1, 0.08, madera((0.5, 0.34, 0.2)))
        for x in (-0.48, 0.48):
            m.caja(x, 0, 2.73, 0.05, 1.1, 0.42, madera((0.55, 0.38, 0.22)))
        for y in (-0.53, 0.53):
            m.caja(0, y, 2.73, 1.0, 0.05, 0.42, madera((0.55, 0.38, 0.22)))
        for x in (-0.46, 0.46):
            for y in (-0.51, 0.51):
                m.cil(x, y, 2.73, 0.035, 1.05, madera((0.45, 0.3, 0.17)), seg=6)
                m.esfera(x, y, 3.8, 0.05, ORO, seg=6, anillos=3)
        m.torno(0, 0, [(0.78, 3.72), (0.55, 3.86), (0.2, 3.98), (0.0, 4.02)], tela(c2), seg=4, giro=45)
        for x in (-0.48, 0.48):    # escudos colgados de la baranda
            for y in (-0.3, 0.3):
                with m.en(x * 1.06, y, 2.95, ry=90 * (1 if x > 0 else -1)):
                    m.cil(0, 0, 0, 0.16, 0.02, tela(c2), seg=12)
                    m.esfera(0, 0, 0.02, 0.04, BRONCE, seg=6, anillos=3)
        # cincha
        with m.en(0, 0.0, 1.95):
            m.torno(0, 0, [(0.73, -0.05), (0.73, 0.05)], cuero(), seg=18, abajo=False)
    with m.peso("cadena", ["cuello", "cabeza"]):
        m.caja(0, -1.15, 2.72, 0.5, 0.42, 0.06, tela(c2))
        m.caja(0, -1.15, 2.74, 0.42, 0.34, 0.06, tela(c1), r=0.85)
    with m.peso("rigido", "cabeza"):
        m.esfera(0, -1.55, 2.62, 0.16, ORO, seg=10, anillos=4, sz=0.4, media=True)   # el frontal de oro


# ───────────────────────── las monturas ─────────────────────────

def m_halcon(m, E, C):
    """Caballería ligera de la Legión del Halcón: caballo castaño, manta negra con orla dorada, silla y bridas con penacho rojo."""
    caballo(m, E, (0.42, 0.25, 0.13), (0.12, 0.08, 0.06), calzas=(0.85, 0.82, 0.78), puntas=(0.1, 0.08, 0.07))
    silla(m, tela((0.14, 0.14, 0.15)), ORO, (0.3, 0.18, 0.1))
    bridas(m, (0.3, 0.18, 0.1), adorno=tela((0.7, 0.1, 0.08)))
    return {"Silla": (0, -0.08, 1.61)}


def m_arqueroCaballo(m, E, C):
    """La caballería de Farid: caballo tordo, manta púrpura con orla dorada, ligera para disparar al galope."""
    caballo(m, E, (0.72, 0.7, 0.66), (0.3, 0.29, 0.28))
    silla(m, tela(hx(C["c1"])), tela(hx(C["c2"])), (0.45, 0.28, 0.14))
    bridas(m, (0.45, 0.28, 0.14), adorno=tela(hx(C["c2"])))
    return {"Silla": (0, -0.08, 1.61)}


def m_catafracto(m, E, C):
    """Caballería pesada de Bahman: caballo negro con barda de escamas doradas, testera de bronce y manta púrpura."""
    caballo(m, E, (0.12, 0.1, 0.09), (0.06, 0.05, 0.05))
    barda(m, ("Escamas", (0.72, 0.6, 0.35)), tela(hx(C["c1"])))
    silla(m, tela(hx(C["c1"])), ORO, (0.3, 0.18, 0.1), alto=1.565)
    bridas(m, (0.3, 0.18, 0.1), adorno=tela(hx(C["c2"])))
    return {"Silla": (0, -0.08, 1.675)}


def m_elefante(m, E, C):
    """El elefante de guerra de Zahar: gualdrapa púrpura y oro, frontal de oro, colmillos anillados y la torre de los arqueros."""
    elefante(m, E, (0.46, 0.43, 0.41))
    torre(m, hx(C["c1"]), hx(C["c2"]))
    return {"Conductor": (0, -1.15, 2.9), "Torre_1": (0.2, 0.15, 2.73), "Torre_2": (-0.2, -0.15, 2.73)}


# ───────────────────────── criaturas de cuatro patas (2026-12-06) ─────────────────────────
# Sin jinete: el juego las anima con AnimadorMontura (paso o galope; las de forma «cocodrilo», reptando), con huesos de más:
# cola_1..n (la cola en cadena), ala_I / ala_I_2 / ala_D / ala_D_2 (hombro→muñeca, muñeca→punta) y mandibula.
# Su aspecto es propuesta: los libros apenas las describen.

from mathutils import Euler


def rad_de(radios, h):
    if h in radios: return radios[h]
    for k, r in radios.items():
        if h.startswith(k): return r
    return 0.06


def peso_envolvente(E, radios, huesos=None, potencia=6, n=3):
    """Pesos por cercanía a los huesos, medida en radios de cada hueso (una pata fina no se lleva el vientre de al lado):
    los «n» más cercanos, con más peso cuanto más cerca."""
    hs = huesos or [h for h in E.b if h != "raiz"]
    segs = [(h, E.H(h), E.T(h), rad_de(radios, h)) for h in hs]
    def w(p):
        ds = []
        for h, a, b, r in segs:
            v = b - a; t = max(0.0, min(1.0, (p - a).dot(v) / max(v.length_squared, 1e-9)))
            ds.append((max(0.05, (p - (a + v * t)).length / r), h))
        ds.sort()
        ws = {h: d ** -potencia for d, h in ds[:n]}
        s = sum(ws.values())
        return {h: x / s for h, x in ws.items()}
    return w


def patas_de(E): return [n for n in E.b if n.startswith("pata_")]
def cola_de(E): return sorted([n for n in E.b if n.startswith("cola_")], key=lambda n: int(n.split("_")[1]))


def escultura(m, A, color_de, voxel, tris, suave=6, nombre="esc"):
    verts, caras = A.fundir(nombre, voxel=voxel, suave=suave, tris=tris, factor=0.45)
    volcar(m, verts, caras, color_de)


def en_elipsoide(p, c, r):
    return ((p.x - c[0]) / r[0]) ** 2 + ((p.y - c[1]) / r[1]) ** 2 + ((p.z - c[2]) / r[2]) ** 2 < 1.0


def quilla(m, c, lat, lon, arriba, L, W, h, mat):
    """Una escama ósea con quilla (los escudos del lomo del cocodrilo): base de L por W y un filo de altura h."""
    c = V(c); lat = V(lat).normalized(); lon = V(lon).normalized(); arriba = V(arriba).normalized()
    b = [c - lon * L / 2 - lat * W / 2, c + lon * L / 2 - lat * W / 2, c + lon * L / 2 + lat * W / 2, c - lon * L / 2 + lat * W / 2]
    t = [c - lon * L * 0.3 + arriba * h, c + lon * L * 0.3 + arriba * h * 0.8]
    m.nueva()
    m.cara([b[0], b[1], t[1], t[0]], mat); m.cara([b[2], b[3], t[0], t[1]], mat)
    m.cara([b[3], b[0], t[0]], mat); m.cara([b[1], b[2], t[1]], mat)


def dos_caras(m, quads, mat, mat2=None, normal=None):
    """Una lámina (membrana, aleta, pluma) por las dos caras, en islas aparte (si compartieran vértices, la luz se anularía)."""
    m.nueva()
    for q in quads: m.cara([tuple(p) for p in q], mat, suave=True, normal=normal)
    m.nueva()
    for q in quads:
        n_ = (q[1] - q[0]).cross(q[-1] - q[0])
        n_ = n_.normalized() * 0.0015 if n_.length > 1e-9 else V((0, 0, 0))
        m.cara([tuple(p - n_) for p in reversed(q)], mat2 or (mat[0], mul(mat[1], 0.8)), suave=True, normal=normal)


def rejilla(bordeA, bordeB, n):
    """Cuadros entre dos bordes (listas de puntos del mismo largo), en n filas."""
    filas = [[a.lerp(b, k / n) for a, b in zip(bordeA, bordeB)] for k in range(n + 1)]
    return [[filas[k][i], filas[k][i + 1], filas[k + 1][i + 1], filas[k + 1][i]] for k in range(n) for i in range(len(bordeA) - 1)]


# ── el felino (mantícora y esfinge) ──

FELINO_C = [(0.66, 1.0, 0.05, 0.06), (0.6, 1.0, 0.14, 0.17), (0.48, 0.99, 0.2, 0.24), (0.28, 0.97, 0.19, 0.22), (0.08, 0.97, 0.2, 0.25),
            (-0.15, 0.99, 0.23, 0.3), (-0.38, 1.02, 0.24, 0.31), (-0.55, 1.05, 0.2, 0.25), (-0.62, 1.07, 0.1, 0.13)]


def esqueleto_felino(cola, alas=True, mandibula=True, humano=False):
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0.45, 0.98), (0, -0.45, 1.02), "raiz")
    if humano:
        E.hueso("cuello", (0, -0.5, 1.12), (0, -0.66, 1.46), "cuerpo")
        E.hueso("cabeza", (0, -0.66, 1.46), (0, -0.68, 1.8), "cuello")
    else:
        E.hueso("cuello", (0, -0.55, 1.08), (0, -0.8, 1.32), "cuerpo")
        E.hueso("cabeza", (0, -0.82, 1.34), (0, -1.12, 1.24), "cuello")
    if mandibula: E.hueso("mandibula", (0, -0.86, 1.22), (0, -1.1, 1.14), "cabeza")
    for k in range(len(cola) - 1):
        E.hueso("cola_%d" % (k + 1), cola[k], cola[k + 1], "cuerpo" if k == 0 else "cola_%d" % k)
    if alas:
        for s, L in ((1, "I"), (-1, "D")):
            E.hueso("ala_" + L, (s * 0.14, -0.34, 1.26), (s * 0.6, -0.2, 1.64), "cuerpo")
            E.hueso("ala_%s_2" % L, (s * 0.6, -0.2, 1.64), (s * 1.28, 0.05, 1.8), "ala_" + L)
    for nom, x in (("DI", 0.16), ("DD", -0.16), ("TI", 0.16), ("TD", -0.16)):
        if nom[0] == "D": j = [(x, -0.5, 0.96), (x, -0.47, 0.2), (x, -0.49, 0.07), (x, -0.6, 0.0)]
        else: j = [(x, 0.5, 0.96), (x, 0.62, 0.36), (x, 0.58, 0.07), (x, 0.5, 0.0)]
        for k in range(3):
            E.hueso("pata_%s_%d" % (nom, k + 1), j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s_%d" % (nom, k))
    return E


MELENA = [((0, -0.72, 1.24), (0.27, 0.26, 0.31), (-40, 0, 0)), ((0, -0.84, 1.38), (0.25, 0.14, 0.25), (0, 0, 0))]


def cuerpo_felino(E, humano=False, melena=False):
    """El león: tronco de pecho hondo y cintura recogida, paletillas, cuartos traseros, muslos; cuello; la cabeza (cráneo,
    carrillos, morro, trufa, almohadillas de los bigotes, cejas, orejas) si no es humana; y patas con zarpas de cuatro dedos."""
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in FELINO_C], [(a, b) for _, _, a, b in FELINO_C], seg=22)
    for s in (-1, 1):
        A.elipsoide((s * 0.14, -0.4, 1.08), (0.1, 0.17, 0.25), (-25, 0, 0))
        A.elipsoide((s * 0.15, -0.5, 0.78), (0.1, 0.13, 0.18))
        A.elipsoide((s * 0.14, 0.42, 0.95), (0.12, 0.24, 0.25), (15, 0, 0))
        A.elipsoide((s * 0.15, 0.52, 0.66), (0.09, 0.14, 0.17), (-20, 0, 0))
    A.elipsoide((0, -0.42, 0.8), (0.16, 0.2, 0.17))
    A.elipsoide((0, 0.15, 0.84), (0.14, 0.3, 0.09))
    if humano:
        A.tubo([(0, -0.46, 1.04), (0, -0.55, 1.2), (0, -0.62, 1.36), (0, -0.67, 1.5)], [(0.18, 0.21), (0.15, 0.16), (0.11, 0.11), (0.09, 0.09)], seg=16)
    else:
        A.tubo([(0, -0.48, 1.02), (0, -0.62, 1.12), (0, -0.75, 1.25), (0, -0.84, 1.33)], [(0.19, 0.25), (0.17, 0.21), (0.15, 0.17), (0.13, 0.14)], seg=16)
        A.elipsoide((0, -0.9, 1.37), (0.135, 0.14, 0.12))
        for s in (-1, 1):
            A.elipsoide((s * 0.085, -0.98, 1.29), (0.075, 0.095, 0.085))
            A.elipsoide((s * 0.04, -1.14, 1.225), (0.045, 0.04, 0.038))
            A.elipsoide((s * 0.055, -1.0, 1.4), (0.045, 0.04, 0.03))
            A.elipsoide((s * 0.105, -0.86, 1.48), (0.045, 0.025, 0.05), (0, s * 20, 0))
        A.tubo([(0, -0.97, 1.31), (0, -1.07, 1.28), (0, -1.15, 1.255)], [(0.1, 0.085), (0.085, 0.07), (0.065, 0.058)], seg=16)
        A.elipsoide((0, -1.04, 1.345), (0.05, 0.11, 0.04), (-12, 0, 0))
        A.elipsoide((0, -1.165, 1.285), (0.042, 0.024, 0.03))
        if melena:
            for c, r, rot in MELENA: A.elipsoide(c, r, rot)
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        if nom[0] == "D":
            A.tubo([j[0] + V((0, 0, 0.04)), j[0].lerp(j[1], 0.3), j[0].lerp(j[1], 0.62), j[1]], [(0.1, 0.13), (0.085, 0.11), (0.06, 0.07), (0.05, 0.055)], seg=14)
            A.tubo([j[1], j[2]], [(0.05, 0.055), (0.055, 0.06)], seg=12)
        else:
            A.tubo([j[0] + V((0, 0, 0.04)), j[0].lerp(j[1], 0.35), j[0].lerp(j[1], 0.75), j[1]], [(0.11, 0.17), (0.08, 0.12), (0.055, 0.075), (0.045, 0.06)], seg=14)
            A.elipsoide(j[1] + V((0, 0.03, 0.02)), (0.035, 0.05, 0.05))
            A.tubo([j[1], j[1].lerp(j[2], 0.5), j[2]], [(0.042, 0.05), (0.04, 0.048), (0.045, 0.05)], seg=12)
        p = V((j[2].x, (j[2].y + j[3].y) / 2, 0.055))
        A.elipsoide(p, (0.07, 0.1, 0.055))
        for t in range(4):
            A.elipsoide(p + V(((t - 1.5) * 0.03, -0.075 - 0.012 * (1 - abs(t - 1.5) / 1.5), -0.012)), (0.02, 0.028, 0.03))
    return A


def colores_felino(pelo, vientre, morro=None, melena=None, nariz=(0.12, 0.08, 0.08)):
    def c(p):
        if morro:
            if p.y < -1.15 and p.z > 1.255 and abs(p.x) < 0.045: return ("Liso", nariz)
            if p.y < -0.93 and p.z < 1.215: return ("Liso", (0.3, 0.12, 0.1))                  # el labio y la boca
            if p.y < -1.08 and p.z < 1.3: return ("Pelaje", morro)
        if melena and p.y > -0.96 and p.z > 0.98 and any(en_elipsoide(p, c_, (r[0] * 1.08, r[1] * 1.15, r[2] * 1.1)) for c_, r, _ in MELENA):
            return ("Pelaje", melena)
        if p.z < 0.86 and abs(p.x) < 0.13 and -0.35 < p.y < 0.45: return ("Pelaje", vientre)
        if p.z < 0.12: return ("Pelaje", mul(pelo, 0.8))
        return ("Pelaje", pelo)
    return c


def mandibula_felina(m, piel, dientes=(0.93, 0.9, 0.8)):
    A = Escultor()
    A.tubo([(0, -0.88, 1.2), (0, -1.0, 1.175), (0, -1.12, 1.165)], [(0.085, 0.05), (0.065, 0.04), (0.045, 0.035)], seg=14)
    A.elipsoide((0, -1.11, 1.16), (0.045, 0.03, 0.035))
    with m.peso("rigido", "mandibula"):
        escultura(m, A, lambda p: ("Liso", (0.3, 0.12, 0.1)) if p.z > 1.195 and abs(p.x) < 0.04 else ("Pelaje", piel), 0.005, 1800, 4, "mandibula")
        for s in (-1, 1):
            m.barra(V((s * 0.033, -1.1, 1.19)), V((s * 0.03, -1.105, 1.235)), 0.016, ("Liso", dientes), 0.002, seg=6)
            for k in range(3): m.barra(V((s * (0.02 - 0.006 * k), -1.125 + 0.004 * k, 1.195)), V((s * (0.02 - 0.006 * k), -1.128, 1.21)), 0.007, ("Liso", dientes), 0.002, seg=4)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            m.barra(V((s * 0.04, -1.13, 1.235)), V((s * 0.038, -1.14, 1.16)), 0.02, ("Liso", dientes), 0.002, seg=6)
            for k in range(3): m.barra(V((s * (0.024 - 0.007 * k), -1.15 + 0.004 * k, 1.225)), V((s * (0.024 - 0.007 * k), -1.152, 1.205)), 0.008, ("Liso", dientes), 0.002, seg=4)


def melena_mechones(m, E, col, n=170, largo=0.24):
    """Los mechones de la melena: nacen por la gola (los dos volúmenes de MELENA, menos la cara) y caen hacia atrás y abajo."""
    rr = m.rng
    w = peso_envolvente(E, {"cuerpo": 0.3, "cuello": 0.2, "cabeza": 0.14}, ["cuerpo", "cuello", "cabeza"], potencia=4)
    with m.peso("auto", w):
        for i in range(n):
            c, r, rot = MELENA[i % 2]
            R = Euler(tuple(math.radians(a) for a in rot)).to_matrix()
            th = math.acos(1 - 2 * rr.random()); ph = rr.uniform(0, 2 * math.pi)
            d = V((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
            p = V(c) + R @ V((d.x * r[0], d.y * r[1], d.z * r[2]))
            nrm = (R @ V((d.x / r[0], d.y / r[1], d.z / r[2]))).normalized()
            if p.y < -0.94 or p.z < 0.95: continue                     # ni la cara ni el pecho de abajo
            L = largo * rr.uniform(0.7, 1.25) * (1.2 if p.z < 1.2 else 1.0)
            pts = [p - nrm * 0.02]
            for u in (0.33, 0.66, 1.0):
                pts.append(p + nrm * (0.07 * u) * L / 0.24 + V((0, 0.5 * u, -0.55 * u * u)) * L)
            wd = rr.uniform(0.035, 0.05)
            lat = nrm.cross(V((0, 0, 1))); lat = lat.normalized() if lat.length > 1e-3 else V((1, 0, 0))
            m.loft(pts, [(wd * (1 - 0.75 * u), 0.009 * (1 - 0.5 * u)) for u in (0, 0.33, 0.66, 1.0)], ("Pelaje", mul(col, rr.uniform(0.75, 1.2))), seg=5, lateral=lat)


def garras_zarpa(m, E, col=(0.1, 0.08, 0.07), largo=0.04):
    for nom in ("DI", "DD", "TI", "TD"):
        j2, j3 = E.H("pata_%s_3" % nom), E.T("pata_%s_3" % nom)
        p = V((j2.x, (j2.y + j3.y) / 2, 0.055))
        with m.peso("rigido", "pata_%s_3" % nom):
            for t in range(4):
                b = p + V(((t - 1.5) * 0.03, -0.1 - 0.012 * (1 - abs(t - 1.5) / 1.5), 0.0))
                m.barra(b, b + V((0, -largo * 0.7, -largo * 0.8)), 0.014, ("Liso", col), 0.002, seg=5)


def alas_murcielago(m, E, membrana, hueso_c, garra):
    """Alas de murciélago: el brazo, cuatro dedos largos y la membrana entre ellos y hasta el costado, con el borde de
    atrás recogido en ondas entre dedo y dedo."""
    for L, s in (("I", 1), ("D", -1)):
        S = E.H("ala_" + L); W = E.T("ala_" + L); T = E.T("ala_%s_2" % L)
        F = [T, W + V((s * 0.62, 0.42, -0.22)), W + V((s * 0.34, 0.72, -0.44)), W + V((s * 0.04, 0.82, -0.56))]
        B = V((s * 0.17, 0.42, 1.08))
        w = peso_envolvente(E, {"cuerpo": 0.28, "ala_": 0.05}, ["cuerpo", "ala_" + L, "ala_%s_2" % L], potencia=4)
        with m.peso("auto", w):
            m.barra(S, W, 0.075, hueso_c, 0.05, seg=6)
            m.esfera(W.x, W.y, W.z, 0.035, hueso_c, seg=8, anillos=4)
            for f in F: m.barra(W, f, 0.035, hueso_c, 0.008, seg=5)
            m.barra(W, W + V((s * 0.02, -0.07, 0.07)), 0.026, garra, 0.003, seg=5)
            def borde(a, b, n=6, hondo=0.24):
                return [a.lerp(b, u) + (W - a.lerp(b, u)) * hondo * math.sin(math.pi * u) for u in [i / n for i in range(n + 1)]]
            quads = []
            for i in range(3):
                cur = borde(F[i], F[i + 1])
                quads += rejilla([W] * len(cur), cur, 3)
            cur = borde(F[3], B, 8, 0.14)
            quads += rejilla([W] * len(cur), cur, 3)
            quads += rejilla([S.lerp(W, k / 4) for k in range(5)], [B.lerp(W, k / 4) for k in range(5)], 3)
            dos_caras(m, quads, membrana)
            # las venas de la membrana
            for i in range(3):
                for u in (0.35, 0.65):
                    a = F[i].lerp(F[i + 1], u); a = a + (W - a) * 0.3
                    m.barra(W.lerp(a, 0.15), a, 0.008, hueso_c, 0.003, seg=4)


def cola_escorpion(m, E, caparazon, borde, vesicula, punta):
    """La cola de escorpión desde el segundo hueso: anillos de caparazón que se solapan, una púa en cada uno, la vesícula
    del veneno y el aguijón curvo."""
    cad = cola_de(E)[1:]
    for k, n in enumerate(cad):
        a, b = E.H(n), E.T(n); d = b - a; dn = d.normalized()
        up = V((1, 0, 0)).cross(dn).normalized()
        r = 0.09 - 0.009 * k
        with m.peso("rigido", n):
            for h, (u0, u1) in enumerate(((-0.08, 0.56), (0.46, 1.04))):
                p0 = a + d * u0; p1 = a + d * u1; rr = r * (1 - 0.06 * h)
                m.loft([p0, p0.lerp(p1, 0.25), p0.lerp(p1, 0.75), p1], [(rr * 0.82, rr * 0.72), (rr, rr * 0.9), (rr * 1.02, rr * 0.93), (rr * 0.86, rr * 0.76)],
                       caparazon, seg=12, lateral=V((1, 0, 0)))
                m.loft([p1 - dn * 0.012, p1 + dn * 0.004], [(rr * 0.88, rr * 0.78), (rr * 0.88, rr * 0.78)], borde, seg=12, lateral=V((1, 0, 0)))
                c = p0.lerp(p1, 0.55) + up * rr * 0.88
                m.barra(c, c + up * 0.06 + dn * 0.03, 0.022, borde, 0.002, seg=5)
    n = cad[-1]; a, b = E.H(n), E.T(n); d = (b - a).normalized(); up = V((1, 0, 0)).cross(d).normalized()
    with m.peso("rigido", n):
        m.loft([b - d * 0.02, b + d * 0.06, b + d * 0.15, b + d * 0.22], [(0.05, 0.05), (0.08, 0.075), (0.075, 0.07), (0.03, 0.03)], vesicula, seg=14, lateral=V((1, 0, 0)))
        t0 = b + d * 0.21
        pts = [t0, t0 + d * 0.07 - up * 0.01, t0 + d * 0.11 - up * 0.07, t0 + d * 0.09 - up * 0.15]
        m.loft(pts, [(0.032, 0.032), (0.024, 0.024), (0.013, 0.013), (0.002, 0.002)], punta, seg=8, lateral=V((1, 0, 0)))


def m_manticora(m, E, C):
    """Mantícora de Zahar: león rojizo de melena negra, alas de murciélago color vino, cola de escorpión acorazada con
    aguijón de ámbar, ojos que arden, colmillos y zarpas negras."""
    pelo, melena, vientre = (0.62, 0.37, 0.19), (0.1, 0.06, 0.05), (0.78, 0.6, 0.4)
    A = cuerpo_felino(E, melena=True)
    c1 = cola_de(E)[0]
    A.tubo([E.H(c1) + V((0, -0.08, 0)), E.H(c1).lerp(E.T(c1), 0.5), E.T(c1)], [(0.09, 0.1), (0.085, 0.085), (0.075, 0.075)], seg=12)
    rad = {"cuerpo": 0.3, "cuello": 0.18, "cabeza": 0.14, "pata_": 0.07, "cola_": 0.08}
    with m.peso("auto", peso_envolvente(E, rad, ["cuerpo", "cuello", "cabeza", c1] + patas_de(E))):
        escultura(m, A, colores_felino(pelo, vientre, (0.72, 0.55, 0.38), melena), 0.0075, 17000, 8, "manticora")
    mandibula_felina(m, pelo)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            m.esfera(s * 0.066, -1.035, 1.375, 0.022, ("Brillo", (1.0, 0.55, 0.1)), seg=12, anillos=6)
            m.barra(V((s * 0.04, -1.04, 1.405)), V((s * 0.095, -1.0, 1.4)), 0.014, ("Pelaje", melena), 0.006, seg=4)      # el ceño
    melena_mechones(m, E, melena)
    garras_zarpa(m, E)
    alas_murcielago(m, E, ("Cuero", (0.34, 0.12, 0.1)), ("Cuero", (0.2, 0.1, 0.08)), ("Liso", (0.08, 0.06, 0.05)))
    cola_escorpion(m, E, ("Liso", (0.16, 0.06, 0.05)), ("Liso", (0.5, 0.18, 0.08)), ("Liso", (0.78, 0.38, 0.08)), ("Liso", (0.05, 0.03, 0.03)))
    return {}


# ── la esfinge ──

def cabeza_humana(m, E, piel, f=1.6):
    """Cabeza de estatua viva: cráneo, cara, mentón, pómulos, cejas, nariz, labios y párpados; ojos blancos con iris
    oscuro y el kohl alargado hacia las sienes."""
    H0 = V((0, -0.7, 1.62))
    def P(x, y, z): return H0 + V((x, y, z)) * f
    A = Escultor()
    A.elipsoide(P(0, 0.005, 0.03), (0.075 * f, 0.095 * f, 0.085 * f))
    A.elipsoide(P(0, -0.035, -0.04), (0.062 * f, 0.065 * f, 0.075 * f))
    A.elipsoide(P(0, -0.078, -0.105), (0.026 * f, 0.022 * f, 0.02 * f))
    A.elipsoide(P(0, -0.085, 0.03), (0.058 * f, 0.016 * f, 0.012 * f))
    for s in (-1, 1):
        A.elipsoide(P(s * 0.045, -0.07, -0.005), (0.02 * f, 0.018 * f, 0.016 * f))
        A.elipsoide(P(s * 0.032, -0.073, 0.017), (0.017 * f, 0.01 * f, 0.008 * f))              # el párpado de arriba
        A.elipsoide(P(s * 0.012, -0.106, -0.037), (0.009 * f, 0.008 * f, 0.008 * f))            # las aletas de la nariz
        A.elipsoide(P(s * 0.072, 0.0, -0.01), (0.012 * f, 0.022 * f, 0.03 * f))                 # orejas (bajo el nemes)
    A.tubo([P(0, -0.088, 0.025), P(0, -0.105, -0.01), P(0, -0.114, -0.032)], [(0.008 * f, 0.01 * f), (0.011 * f, 0.012 * f), (0.013 * f, 0.012 * f)], seg=10)
    A.elipsoide(P(0, -0.1, -0.06), (0.022 * f, 0.008 * f, 0.007 * f))
    A.elipsoide(P(0, -0.096, -0.072), (0.019 * f, 0.009 * f, 0.007 * f))
    for s in (-1, 1):       # 2026-12-07: los ollares, la comisura y el surco entre los labios
        A.hueco(P(s * 0.009, -0.112, -0.043), (0.004 * f, 0.005 * f, 0.003 * f))
    A.hueco(P(0, -0.101, -0.066), (0.02 * f, 0.006 * f, 0.0014 * f))
    A.proteger(P(0, -0.07, -0.02), 0.1 * f)
    labio = ("Piel", mul(piel, 0.78))
    with m.peso("rigido", "cabeza"):
        escultura(m, A, lambda p: labio if (p - P(0, -0.1, -0.066)).length < 0.018 * f and abs(p.x) < 0.02 * f else ("Piel", piel), 0.0035, 5200, 4, "cara")
        for s in (-1, 1):
            o = P(s * 0.032, -0.068, 0.008)
            m.esfera(o.x, o.y, o.z, 0.0125 * f, ("Liso", (0.9, 0.87, 0.8)), seg=12, anillos=7)
            m.esfera(o.x, o.y - 0.0085 * f, o.z, 0.0062 * f, ("Liso", (0.12, 0.07, 0.04)), seg=10, anillos=5, sz=0.7)
            k = ("Liso", (0.04, 0.03, 0.03))
            m.barra(P(s * 0.019, -0.081, 0.017), P(s * 0.046, -0.076, 0.016), 0.0035 * f, k, seg=4)
            m.barra(P(s * 0.046, -0.076, 0.016), P(s * 0.07, -0.058, 0.012), 0.004 * f, k, 0.0015, seg=4)          # el kohl
            m.barra(P(s * 0.017, -0.087, 0.036), P(s * 0.05, -0.08, 0.035), 0.004 * f, ("Liso", (0.08, 0.05, 0.04)), 0.002, seg=4)  # la ceja
    return P


def nemes(m, P, f, oro, azul):
    """El nemes: el casquete a rayas, los paños que bajan detrás de las orejas y se abren hasta los hombros, las dos
    bandas que caen sobre el pecho, la cinta de oro de la frente y la cobra (uraeus)."""
    with m.peso("rigido", "cabeza"):
        c = P(0, 0.008, 0.032)
        with m.en(c.x, c.y, c.z, esc=(0.084 * f, 0.104 * f, 0.098 * f)), m.en(rx=-6):
            m.esfera(0, 0, 0, 1.0, [oro if k % 2 == 0 else azul for k in range(9)], seg=24, anillos=9, media=True)
        for s in (-1, 1):
            filas = 9
            top = [c + V((s * math.sin(a) * 0.085 * f, -math.cos(a) * 0.105 * f, 0.0)) for a in [math.radians(66 + 114 * u / 6) for u in range(7)]]
            bot = [P(s * math.sin(a) * 0.19, -math.cos(a) * 0.13 + 0.03, -0.24) for a in [math.radians(66 + 114 * u / 6) for u in range(7)]]
            for k in range(filas):
                A_ = [a.lerp(b, k / filas) for a, b in zip(top, bot)]; B_ = [a.lerp(b, (k + 1) / filas) for a, b in zip(top, bot)]
                q = [[A_[i], A_[i + 1], B_[i + 1], B_[i]] if s > 0 else [A_[i + 1], A_[i], B_[i], B_[i + 1]] for i in range(6)]
                dos_caras(m, q, oro if k % 2 == 0 else azul, (azul[0], mul(azul[1], 0.5)))
            # las bandas del pecho
            a0 = P(s * 0.075, -0.035, -0.03); a1 = P(s * 0.11, -0.075, -0.3)
            n_ = V((0, -1, 0.25)).normalized(); lat = V((1, 0, 0)) * 0.026 * f
            for k in range(8):
                p0 = a0.lerp(a1, k / 8) + n_ * 0.004; p1 = a0.lerp(a1, (k + 1) / 8) + n_ * 0.004
                q = [[p0 - lat, p0 + lat, p1 + lat, p1 - lat]] if s > 0 else [[p0 + lat, p0 - lat, p1 - lat, p1 + lat]]
                dos_caras(m, q, oro if k % 2 == 0 else azul)
        # la cinta de la frente y la cobra
        for i in range(10):
            a0 = math.radians(-78 + 156 * i / 10); a1 = math.radians(-78 + 156 * (i + 1) / 10)
            p0 = c + V((math.sin(a0) * 0.087 * f, -math.cos(a0) * 0.107 * f, -0.002)); p1 = c + V((math.sin(a1) * 0.087 * f, -math.cos(a1) * 0.107 * f, -0.002))
            m.barra(p0, p1, 0.012 * f, ("Oro", (0.98, 0.8, 0.35)), seg=4)
        b = c + V((0, -0.108 * f, 0.0))
        cob = ("Oro", (0.98, 0.8, 0.35))
        m.loft([b + V((0, 0.005, -0.01)), b + V((0, -0.012, 0.03)), b + V((0, -0.016, 0.07)), b + V((0, -0.024, 0.095))],
               [(0.012, 0.01), (0.026, 0.008), (0.03, 0.008), (0.014, 0.012)], cob, seg=8)
        m.esfera(b.x, b.y - 0.028, b.z + 0.1, 0.014, cob, seg=8, anillos=4)
        m.esfera(b.x, b.y - 0.025, b.z + 0.04, 0.012, ("Liso", (0.7, 0.08, 0.06)), seg=8, anillos=4)
        # la barba postiza, trenzada y con anillos de oro
        p0 = P(0, -0.083, -0.115); p1 = P(0, -0.07, -0.25); p2 = P(0, -0.085, -0.28)
        for k in range(7):
            a = p0.lerp(p1, k / 7); b2 = p0.lerp(p1, (k + 1) / 7)
            m.loft([a, b2], [(0.019 * f, 0.016 * f), (0.021 * f, 0.017 * f)], azul if k % 2 == 0 else oro, seg=10)
        m.loft([p1, p2], [(0.021 * f, 0.017 * f), (0.012 * f, 0.012 * f)], oro, seg=10)


def usekh(m, E, colores, centro=(0, -0.57, 1.2), inclina=26, r0=0.17, r1=0.34, caida=0.17):
    """El collar ancho de cuentas sobre el pecho: bandas de colores en abanico."""
    n = len(colores)
    perfil = [(r0 + (r1 - r0) * k / n, -caida * k / n) for k in range(n + 1)]
    w = peso_envolvente(E, {"cuerpo": 0.3, "cuello": 0.15}, ["cuerpo", "cuello"], potencia=4)
    with m.peso("auto", w), m.en(*centro, rx=inclina):
        m.torno(0, 0, perfil, list(colores), seg=28, arco=(140, 400), abajo=False)
        for i in range(29):
            a = math.radians(140 + 260 * i / 28)
            m.esfera(math.cos(a) * (r1 + 0.012), math.sin(a) * (r1 + 0.012), -caida - 0.012, 0.016, colores[i % 2], seg=6, anillos=3)


def alas_egipcias(m, E, colores, raquis):
    """Alas de halcón a la egipcia, alzadas: cuatro filas de plumas (remeras turquesa, secundarias de lapislázuli,
    cobertoras de oro y las pequeñas de cornalina), cada fila sobre la de debajo."""
    for L, s in (("I", 1), ("D", -1)):
        S = E.H("ala_" + L); W = E.T("ala_" + L); T = E.T("ala_%s_2" % L)
        w = peso_envolvente(E, {"cuerpo": 0.28, "ala_": 0.05}, ["cuerpo", "ala_" + L, "ala_%s_2" % L], potencia=4)
        with m.peso("auto", w):
            m.loft([S, S.lerp(W, 0.5), W, W.lerp(T, 0.5), T], [(0.07, 0.05), (0.06, 0.045), (0.045, 0.035), (0.035, 0.025), (0.012, 0.012)], raquis, seg=8, lateral=V((0, 0, 1)))
            filas = ((0.78, 22, colores[0], 0), (0.5, 20, colores[1], 1), (0.3, 18, colores[2], 2), (0.15, 16, colores[3], 3))
            for lg, n, col, capa in filas:
                quads = []
                for k in range(n):
                    t = (k + 0.5) / n
                    base = S.lerp(W, t * 2) if t < 0.5 else W.lerp(T, (t - 0.5) * 2)
                    e = (T - S).normalized()
                    d = (V((0, 1.0, -0.55)) + e * (0.9 * t ** 2 if capa == 0 else 0.3 * t)).normalized()
                    nrm = e.cross(d).normalized()
                    if nrm.z < 0: nrm = -nrm
                    Lf = lg * ((0.55 + 0.6 * t) if capa == 0 else (0.85 + 0.25 * t))
                    lado = (e - d * e.dot(d)).normalized() * (0.055 if capa == 0 else 0.06) * (1.0 + 0.4 * t)
                    b0 = base + nrm * (0.012 * capa) - d * 0.02
                    tip = b0 + d * Lf
                    quads.append([b0 - lado * 0.5, b0 + lado * 0.5, tip + lado * 0.42 - d * 0.03, tip + d * 0.012, tip - lado * 0.42 - d * 0.03])
                dos_caras(m, quads, ("Plumas", col), ("Plumas", mul(col, 0.75)))


def m_esfinge(m, E, C):
    """Esfinge de Nekhar, guardiana de los lugares sagrados: cuerpo de león dorado, cabeza humana con el nemes de oro y
    lapislázuli, la cobra en la frente y la barba trenzada, el collar ancho de cuentas y alas de halcón alzadas."""
    pelo, vientre = (0.8, 0.6, 0.3), (0.9, 0.76, 0.5)
    piel = (0.6, 0.41, 0.28)
    oro = ("Oro", (0.96, 0.78, 0.36)); azul = ("Liso", (0.1, 0.17, 0.48))
    A = cuerpo_felino(E, humano=True)
    cad = cola_de(E)
    A.tubo([E.H(cad[0]) + V((0, -0.06, 0))] + [E.T(n) for n in cad], [(0.07, 0.07)] + [(0.05 - 0.006 * k, 0.05 - 0.006 * k) for k in range(len(cad))], seg=12)
    rad = {"cuerpo": 0.3, "cuello": 0.14, "cabeza": 0.14, "pata_": 0.07, "cola_": 0.05}
    with m.peso("auto", peso_envolvente(E, rad, ["cuerpo", "cuello"] + cad + patas_de(E))):
        escultura(m, A, colores_felino(pelo, vientre), 0.0075, 16000, 8, "esfinge")
    P = cabeza_humana(m, E, piel)
    nemes(m, P, 1.6, oro, azul)
    usekh(m, E, (("Oro", (0.96, 0.78, 0.36)), ("Liso", (0.12, 0.2, 0.52)), ("Liso", (0.2, 0.6, 0.58)), ("Oro", (0.96, 0.78, 0.36)), ("Liso", (0.62, 0.16, 0.1))))
    # el mechón de la cola
    t = E.T(cad[-1]); d = (E.T(cad[-1]) - E.H(cad[-1])).normalized()
    with m.peso("rigido", cad[-1]):
        for i in range(14):
            a = 2 * math.pi * i / 14
            b = t - d * 0.03 + V((math.cos(a) * 0.02, math.sin(a) * 0.02, 0))
            m.loft([b, b + d * 0.06 + V((math.cos(a) * 0.03, math.sin(a) * 0.03, 0)), b + d * 0.12 + V((math.cos(a) * 0.04, math.sin(a) * 0.04, -0.02))],
                   [(0.025, 0.008), (0.022, 0.007), (0.004, 0.004)], ("Pelaje", (0.3, 0.2, 0.1)), seg=5)
    alas_egipcias(m, E, ((0.2, 0.56, 0.55), (0.14, 0.22, 0.55), (0.95, 0.75, 0.32), (0.68, 0.2, 0.12)), ("Oro", (0.96, 0.78, 0.36)))
    garras_zarpa(m, E, (0.25, 0.18, 0.1), 0.025)
    return {}


# ── el reptil (cocodrilo y makara) ──

COCO_C = [(0.62, 0.43, 0.2, 0.16), (0.42, 0.44, 0.29, 0.19), (0.12, 0.45, 0.35, 0.21), (-0.2, 0.46, 0.35, 0.21), (-0.45, 0.46, 0.3, 0.19),
          (-0.62, 0.46, 0.24, 0.16), (-0.8, 0.47, 0.2, 0.13)]
HOCICO = [(-0.95, 0.47, 0.16, 0.075), (-1.2, 0.44, 0.115, 0.055), (-1.45, 0.415, 0.085, 0.045), (-1.64, 0.405, 0.08, 0.045)]
QUIJADA = [(-0.78, 0.385, 0.16, 0.06), (-1.0, 0.36, 0.14, 0.045), (-1.3, 0.345, 0.1, 0.035), (-1.58, 0.335, 0.075, 0.03), (-1.66, 0.345, 0.06, 0.03)]


def esqueleto_reptil(cola, traseras=True):
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0.5, 0.44), (0, -0.45, 0.46), "raiz")
    E.hueso("cuello", (0, -0.55, 0.46), (0, -0.85, 0.47), "cuerpo")
    E.hueso("cabeza", (0, -0.85, 0.48), (0, -1.7, 0.4), "cuello")
    E.hueso("mandibula", (0, -0.8, 0.4), (0, -1.68, 0.33), "cabeza")
    for k in range(len(cola) - 1):
        E.hueso("cola_%d" % (k + 1), cola[k], cola[k + 1], "cuerpo" if k == 0 else "cola_%d" % k)
    for nom, s in (("DI", 1), ("DD", -1), ("TI", 1), ("TD", -1)):
        if nom[0] == "T" and not traseras: continue
        if nom[0] == "D": j = [(0.24, -0.42, 0.42), (0.46, -0.36, 0.3), (0.56, -0.46, 0.05), (0.66, -0.6, 0.0)]
        else: j = [(0.25, 0.42, 0.42), (0.52, 0.34, 0.32), (0.64, 0.5, 0.05), (0.76, 0.38, 0.0)]
        j = [(s * x, y, z) for x, y, z in j]
        for k in range(3):
            E.hueso("pata_%s_%d" % (nom, k + 1), j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s_%d" % (nom, k))
    return E


def perfil_en(tabla, y):
    """(z, radio lateral, radio vertical) de una tabla (y, z, rl, rv) a la altura y."""
    return seccion(tabla, y)


def cuerpo_reptil(E, cola_r, cabeza=True):
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in COCO_C], [(a, b) for _, _, a, b in COCO_C], seg=22)
    cad = cola_de(E)
    A.tubo([E.H(cad[0]) - V((0, 0.1, 0))] + [E.T(n) for n in cad], cola_r, seg=16)
    if cabeza:
        A.elipsoide((0, -0.95, 0.48), (0.19, 0.18, 0.1))
        A.tubo([(0, y, z) for y, z, _, _ in HOCICO], [(a, b) for _, _, a, b in HOCICO], seg=18)
        A.elipsoide((0, -1.665, 0.405), (0.085, 0.055, 0.048))
        A.elipsoide((0, -1.68, 0.445), (0.035, 0.03, 0.02))
        for s in (-1, 1):
            A.elipsoide((s * 0.095, -0.93, 0.56), (0.045, 0.055, 0.04))
            A.elipsoide((s * 0.085, -0.84, 0.55), (0.05, 0.05, 0.03))
            A.elipsoide((s * 0.15, -0.84, 0.44), (0.06, 0.1, 0.07))
    for nom in [n[5:7] for n in E.b if n.startswith("pata_") and n.endswith("_1")]:
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        g = 1.0 if nom[0] == "D" else 1.3
        A.tubo([j[0] - V((j[0].x * 0.3, 0, 0)), j[0].lerp(j[1], 0.5), j[1]], [(0.09 * g, 0.085 * g), (0.072 * g, 0.068 * g), (0.058 * g, 0.054 * g)], lateral=(0, 1, 0), seg=12)
        A.elipsoide(j[1], (0.06 * g, 0.06 * g, 0.058 * g))
        A.tubo([j[1], j[1].lerp(j[2], 0.5), j[2]], [(0.052 * g, 0.052 * g), (0.044 * g, 0.044 * g), (0.04 * g, 0.04 * g)], seg=12)
        pc = V((j[2].x, j[2].y, 0.035))
        A.elipsoide(pc, (0.06 * g, 0.065 * g, 0.032))
        fw = (j[3] - j[2]); fw.z = 0; fw.normalize()
        lat = V((fw.y, -fw.x, 0))
        nd = 5 if nom[0] == "D" else 4
        for t in range(nd):
            a = math.radians(-50 + 100 * t / (nd - 1))
            d = fw * math.cos(a) + lat * math.sin(a)
            L = (0.11 if 0 < t < nd - 1 else 0.08) * g
            A.tubo([pc, pc + d * L * 0.6 - V((0, 0, 0.012)), pc + d * L - V((0, 0, 0.02))], [(0.018, 0.016), (0.014, 0.012), (0.01, 0.009)], lateral=(0, 0, 1), seg=8)
    return A


def colores_reptil(dorso, flanco, vientre, boca=(0.82, 0.68, 0.42), bandas=0.75):
    def c(p):
        if p.y < -0.88:
            zc, rl, rv = perfil_en(HOCICO, max(-1.64, min(-0.95, p.y)))
            if p.z < zc - rv * 0.55 and abs(p.x) < rl * 0.72: return ("Liso", boca)
        if p.y < 0.62: zc, rl, rv = seccion(COCO_C, max(-0.8, p.y))
        else: zc, rl, rv = 0.42 - 0.12 * (p.y - 0.62), 0.2, 0.16
        if p.z < zc - rv * 0.4 and p.z > 0.1 and abs(p.x) < rl * 0.85: return ("Escamas", vientre)
        k = 1.0
        if p.y > 0.5 and math.sin(p.y * 11.0) > 0.45: k = bandas
        hz = math.sin(p.x * 37.0 + p.y * 23.0) * math.sin(p.y * 41.0 - p.x * 13.0)
        if hz > 0.7: k *= 0.8
        if p.z < zc + rv * 0.15: return ("Escamas", mul(flanco, k))
        return ("Escamas", mul(dorso, k))
    return c


def quijada(m, piel, boca, dientes, n=13):
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in QUIJADA], [(a, b) for _, _, a, b in QUIJADA], seg=16)
    def col(p):
        zc, rl, rv = perfil_en(QUIJADA, max(-1.66, min(-0.78, p.y)))
        return ("Liso", boca) if p.z > zc + rv * 0.5 and abs(p.x) < rl * 0.72 else ("Escamas", piel)
    with m.peso("rigido", "mandibula"):
        escultura(m, A, col, 0.007, 2600, 4, "quijada")
        for s in (-1, 1):
            for k in range(n):
                y = -1.02 - 0.6 * k / (n - 1)
                zc, rl, rv = perfil_en(QUIJADA, y)
                b = V((s * rl * 0.9, y, zc + rv * 0.6)); L = 0.04 + (0.02 if k == 9 else 0.0) + 0.006 * math.sin(k * 2.1)
                m.barra(b, b + V((s * 0.008, 0, L)), 0.016, ("Liso", dientes), 0.002, seg=5)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            for k in range(n + 1):
                y = -1.0 - 0.63 * k / n
                zc, rl, rv = perfil_en(HOCICO, max(-1.64, y))
                b = V((s * rl * 0.94, y, zc - rv * 0.55)); L = 0.04 + 0.008 * math.sin(k * 1.7 + 0.5)
                m.barra(b, b + V((s * 0.01, 0, -L)), 0.017, ("Liso", dientes), 0.002, seg=5)


def ojos_reptil(m, col):
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            m.esfera(s * 0.1, -0.945, 0.575, 0.027, ("Liso", col), seg=12, anillos=6)
            m.caja(s * 0.108, -0.968, 0.578, 0.004, 0.006, 0.034, ("Liso", (0.02, 0.02, 0.02)))


def escudos_lomo(m, E, w, mat, mat_cola, cola_r, crestas=True):
    """Los escudos óseos del lomo, en hileras, y las dos crestas de la cola que se juntan en una hacia la punta."""
    with m.peso("auto", w):
        y = -0.72
        while y < 0.56:
            zc, rl, rv = seccion(COCO_C, y)
            xs = (0.05,) if y < -0.6 else (0.05, 0.13, 0.21) if y > -0.48 else (0.05, 0.13)
            big = 1.5 if -0.68 < y < -0.58 else 1.0
            for x in xs:
                for s in (-1, 1):
                    xx = s * x
                    if abs(xx) > rl * 0.85: continue
                    z = zc + rv * math.sqrt(max(0.0, 1 - (xx / rl) ** 2))
                    up = V((xx / rl ** 2, 0, (z - zc) / rv ** 2)).normalized()
                    quilla(m, V((xx, y, z - 0.004)), (1, 0, 0), (0, 1, 0), up, 0.075 * big, 0.07 * big, 0.03 * big, mat)
            y += 0.085
        if not crestas: return
        cad = cola_de(E)
        pts = [E.H(cad[0])] + [E.T(n) for n in cad]
        n = 26
        for i in range(n):
            u = (i + 0.5) / n
            f = u * (len(pts) - 1); k = min(int(f), len(pts) - 2); t = f - k
            p = pts[k].lerp(pts[k + 1], t); d = (pts[k + 1] - pts[k]).normalized()
            rl = cola_r[k + 1][0] * t + cola_r[k][0] * (1 - t)
            rv = cola_r[k + 1][1] * t + cola_r[k][1] * (1 - t)
            h = 0.06 * (1 - 0.5 * u)
            for x in ((-0.45, 0.45) if u < 0.55 else (0.0,)):
                c = p + V((x * rl, 0, rv * (0.85 if x else 0.95)))
                quilla(m, c, (1, 0, 0), d, (0, 0, 1), 0.075, 0.05, h, mat_cola)


def joyas_templo(m, E, oro, gema):
    """Las joyas de los cocodrilos sagrados: pendientes de oro con una gota de lapislázuli, ajorcas en las patas de delante
    y un collar de oro con un disco en la garganta."""
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            with m.en(s * 0.175, -0.84, 0.47, ry=90):
                m.torno(0, 0, [(0.028, -0.005), (0.034, 0.0), (0.028, 0.005), (0.022, 0.0), (0.028, -0.005)], oro, 12, abajo=False)
            m.esfera(s * 0.175, -0.84, 0.425, 0.014, gema, seg=8, anillos=4)
    for nom in ("DI", "DD"):
        j = E.H("pata_%s_2" % nom).lerp(E.T("pata_%s_2" % nom), 0.62)
        with m.peso("rigido", "pata_%s_2" % nom):
            m.torno(j.x, j.y, [(0.05, j.z - 0.02), (0.058, j.z - 0.012), (0.058, j.z + 0.012), (0.05, j.z + 0.02)], oro, 14, abajo=False)
    w = peso_envolvente(E, {"cuerpo": 0.3, "cuello": 0.2, "cabeza": 0.15}, ["cuerpo", "cuello", "cabeza"], potencia=4)
    with m.peso("auto", w):
        with m.en(0, -0.74, 0.465, rx=90, esc=(1, 0.66, 1)):
            m.torno(0, 0, [(0.226, -0.025), (0.236, -0.018), (0.236, 0.018), (0.226, 0.025)], oro, 20, abajo=False)
        with m.en(0, -0.76, 0.31, rx=70):
            m.cil(0, 0, 0, 0.05, 0.012, oro, seg=14)
            m.cil(0, 0, 0.012, 0.03, 0.006, gema, seg=12)


COLA_COCO = [(0, 0.55, 0.44), (0, 0.95, 0.4), (0, 1.35, 0.34), (0, 1.75, 0.28), (0, 2.15, 0.22), (0, 2.55, 0.17)]
COLA_COCO_R = [(0.2, 0.16), (0.18, 0.15), (0.14, 0.13), (0.1, 0.1), (0.065, 0.075), (0.035, 0.05), (0.012, 0.025)]


def garras_reptil(m, E):
    for nom in [n[5:7] for n in E.b if n.startswith("pata_") and n.endswith("_3")]:
        j2, j3 = E.H("pata_%s_3" % nom), E.T("pata_%s_3" % nom)
        pc = V((j2.x, j2.y, 0.035)); fw = (j3 - j2); fw.z = 0; fw.normalize(); lat = V((fw.y, -fw.x, 0))
        g = 1.0 if nom[0] == "D" else 1.3
        nd = 5 if nom[0] == "D" else 4
        with m.peso("rigido", "pata_%s_3" % nom):
            for t in range(1, nd - 1) if nd == 5 else range(0, 3):
                a = math.radians(-50 + 100 * t / (nd - 1))
                d = fw * math.cos(a) + lat * math.sin(a)
                b = pc + d * 0.11 * g - V((0, 0, 0.02))
                m.barra(b, b + d * 0.035 - V((0, 0, 0.012)), 0.012, ("Liso", (0.12, 0.1, 0.08)), 0.002, seg=4)


def m_cocodrilo(m, E, C):
    """Cocodrilo de los templos del río (Nekhar): enorme, de lomo oliva oscuro con escudos óseos y vientre crema, la
    quijada con los dientes trabados a la vista, ojos de rendija, y las joyas de oro y lapislázuli de los animales sagrados."""
    dorso, flanco, vientre = (0.27, 0.3, 0.17), (0.44, 0.44, 0.24), (0.78, 0.72, 0.52)
    A = cuerpo_reptil(E, COLA_COCO_R)
    rad = {"cuerpo": 0.3, "cuello": 0.2, "cabeza": 0.13, "pata_": 0.06, "cola_1": 0.17, "cola_2": 0.13, "cola_3": 0.1, "cola_4": 0.07, "cola_5": 0.05}
    w = peso_envolvente(E, rad, [n for n in E.b if n not in ("raiz", "mandibula")])
    with m.peso("auto", w):
        escultura(m, A, colores_reptil(dorso, flanco, vientre), 0.009, 18000, 6, "cocodrilo")
    quijada(m, flanco, (0.82, 0.68, 0.42), (0.92, 0.88, 0.74))
    ojos_reptil(m, (0.62, 0.6, 0.16))
    escudos_lomo(m, E, w, ("Escamas", mul(dorso, 0.8)), ("Escamas", mul(dorso, 0.75)), COLA_COCO_R)
    garras_reptil(m, E)
    joyas_templo(m, E, ("Oro", (0.96, 0.78, 0.36)), ("Liso", (0.12, 0.2, 0.55)))
    return {}


COLA_MAKARA = [(0, 0.55, 0.46), (0, 0.95, 0.46), (0, 1.33, 0.47), (0, 1.68, 0.5), (0, 1.98, 0.55), (0, 2.22, 0.6)]
COLA_MAKARA_R = [(0.2, 0.19), (0.18, 0.2), (0.14, 0.18), (0.1, 0.14), (0.065, 0.1), (0.04, 0.07), (0.025, 0.05)]


def aleta(m, rayos, col, rayo_c):
    """Una aleta: membrana entre rayos (pares (base, punta)), por las dos caras, con el borde recortado entre rayo y rayo."""
    quads = []
    for (a0, b0), (a1, b1) in zip(rayos, rayos[1:]):
        mid = b0.lerp(b1, 0.5); mid = mid + (a0.lerp(a1, 0.5) - mid) * 0.18
        quads += rejilla([a0, a0.lerp(a1, 0.5), a1], [b0, mid, b1], 3)
    dos_caras(m, quads, col)
    for a, b in rayos:
        m.barra(a, b, 0.014, rayo_c, 0.004, seg=4)


def m_makara(m, E, C):
    """Makara de los golfos del sur (Zahar): delante, cocodrilo con el hocico vuelto en espiral como una trompa y dos
    colmillos; detrás, pez: escamas verdemar, la cola alzada con una aleta de abanico en dos lóbulos, una gran aleta
    en el lomo, aletas en vez de patas traseras y aletas de oro en las sienes."""
    dorso, flanco, vientre = (0.1, 0.36, 0.38), (0.2, 0.52, 0.5), (0.88, 0.8, 0.55)
    aletas, rayo = ("Liso", (0.96, 0.58, 0.18)), ("Oro", (0.96, 0.78, 0.36))
    A = cuerpo_reptil(E, COLA_MAKARA_R)
    A.tubo([(0, -1.62, 0.44), (0, -1.73, 0.5), (0, -1.76, 0.6), (0, -1.7, 0.67), (0, -1.63, 0.64), (0, -1.64, 0.58)],
           [(0.05, 0.045), (0.045, 0.04), (0.038, 0.034), (0.03, 0.028), (0.024, 0.022), (0.016, 0.016)], seg=12)
    rad = {"cuerpo": 0.3, "cuello": 0.2, "cabeza": 0.13, "pata_": 0.06, "cola_1": 0.19, "cola_2": 0.16, "cola_3": 0.12, "cola_4": 0.09, "cola_5": 0.06}
    w = peso_envolvente(E, rad, [n for n in E.b if n not in ("raiz", "mandibula")])
    with m.peso("auto", w):
        escultura(m, A, colores_reptil(dorso, flanco, vientre, bandas=0.85), 0.009, 18000, 6, "makara")
    quijada(m, flanco, (0.86, 0.5, 0.42), (0.95, 0.92, 0.82))
    ojos_reptil(m, (0.95, 0.75, 0.2))
    escudos_lomo(m, E, w, ("Escamas", mul(dorso, 0.85)), None, COLA_MAKARA_R, crestas=False)
    garras_reptil(m, E)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            a = V((s * 0.11, -1.5, 0.37))
            m.loft([a, a + V((s * 0.04, -0.06, -0.06)), a + V((s * 0.06, -0.06, -0.14)), a + V((s * 0.05, -0.02, -0.19))],
                   [(0.022, 0.022), (0.019, 0.019), (0.012, 0.012), (0.002, 0.002)], ("Liso", (0.95, 0.92, 0.82)), seg=8)
            r0 = V((s * 0.14, -0.86, 0.52))
            aleta(m, [(r0 + V((0, 0.02 * k, 0)), r0 + V((s * (0.1 + 0.03 * k), 0.06 + 0.05 * k, 0.16 - 0.035 * k))) for k in range(5)], aletas, rayo)
        with m.en(0, -1.71, 0.52, ry=90):
            m.torno(0, 0, [(0.046, -0.012), (0.05, 0.0), (0.046, 0.012), (0.042, 0.0), (0.046, -0.012)], rayo, 12, abajo=False)
        m.esfera(0, -1.62, 0.665, 0.02, ("Liso", (0.95, 0.94, 0.9)), seg=8, anillos=4)
    cad = cola_de(E); pts = [E.H(cad[0])] + [E.T(n) for n in cad]
    # la aleta del lomo, del cuello al nacimiento de la cola
    rayos = []
    for i in range(13):
        y = -0.55 + 1.75 * i / 12
        if y < 0.55:
            zc, rl, rv = seccion(COCO_C, y); base = V((0, y, zc + rv - 0.01))
        else:
            u = min(1.0, (y - 0.55) / 0.4); base = pts[0].lerp(pts[1], u) + V((0, 0, 0.17))
        h = 0.32 * math.sin(math.pi * (i + 0.5) / 13) + 0.05
        rayos.append((base, base + V((0, 0.12, h))))
    with m.peso("auto", w):
        aleta(m, rayos, aletas, rayo)
    # la cola de pez: dos lóbulos en abanico
    fin = E.T(cad[-1]); d = (E.T(cad[-1]) - E.H(cad[-1])).normalized()
    with m.peso("rigido", cad[-1]):
        rr = []
        for k in range(11):
            a = math.radians(-58 + 116 * k / 10)
            L = 0.62 * (1.0 - 0.45 * math.cos(math.pi * k / 10) ** 2) if k not in (4, 5, 6) else 0.36
            dd = d * math.cos(a) + V((0, 0, 1)) * math.sin(a)
            rr.append((fin - d * 0.1, fin - d * 0.08 + dd * L))
        aleta(m, rr, aletas, rayo)
    # aletas en lugar de patas traseras, y aletas en los codos
    wc = peso_envolvente(E, {"cuerpo": 0.3, "cola_": 0.15}, ["cuerpo"] + cad[:2], potencia=4)
    with m.peso("auto", wc):
        for s in (-1, 1):
            r0 = V((s * 0.26, 0.45, 0.36))
            aleta(m, [(r0 + V((0, 0.025 * k, 0.01 * k)), r0 + V((s * (0.2 + 0.02 * k), 0.12 + 0.07 * k, -0.18 + 0.02 * k))) for k in range(6)], aletas, rayo)
    for nom, s in (("DI", 1), ("DD", -1)):
        with m.peso("rigido", "pata_%s_1" % nom):
            r0 = E.T("pata_%s_1" % nom) + V((0, 0.03, 0.03))
            aleta(m, [(r0 + V((0, 0.015 * k, 0)), r0 + V((s * 0.05, 0.08 + 0.04 * k, 0.12 - 0.03 * k))) for k in range(5)], aletas, rayo)
    return {}


# ── los caballos de agua ──

def algas(m, E, col, n=26):
    """Cintas de alga sobre el lomo y la cruz, cayendo por los costados y colgando bajo la barriga."""
    rr = m.rng
    with m.peso("cuerpo", None):
        for i in range(n):
            y = rr.uniform(-0.45, 0.6); s = rr.choice((-1, 1))
            zc, rl, rv = seccion(CUERPO_C, y)
            a_max = math.radians(rr.uniform(70, 115))
            pts = []
            for u in (0, 0.25, 0.5, 0.75, 1.0):
                a = a_max * u
                pts.append(V((s * math.sin(a) * (rl + 0.015), y + 0.04 * math.sin(u * 7 + i), zc + math.cos(a) * (rv + 0.015))))
            colgar = rr.uniform(0.05, 0.3)
            pts.append(pts[-1] + V((s * 0.01, 0.03, -colgar)))
            wd = rr.uniform(0.04, 0.07)
            m.loft(pts, [(wd * (1 - 0.3 * u), 0.004) for u in (0, 0.2, 0.4, 0.6, 0.8, 1.0)], ("Hoja", mul(col, rr.uniform(0.75, 1.2))), seg=4, lateral=V((0, 1, 0)))


def conchas(m, sitios):
    rr = m.rng
    for hueso_, c in sitios:
        with (m.peso("rigido", hueso_) if hueso_ else m.peso("cuerpo", None)):
            for k in range(7):
                p = V(c) + V((rr.uniform(-0.04, 0.04), rr.uniform(-0.04, 0.04), rr.uniform(-0.05, 0.05)))
                m.cono(p.x, p.y, p.z, rr.uniform(0.012, 0.022), rr.uniform(0.01, 0.02), ("Liso", (0.86, 0.84, 0.78)), seg=6)


def m_eachUisge(m, E, C):
    """Each-uisge de los lagos de Avalorn: caballo negro verdoso, siempre mojado, con la crin y la cola de algas, cintas de
    alga sobre el lomo, percebes en las patas y ojos de un verde pálido que brilla."""
    caballo(m, E, (0.07, 0.11, 0.1), (0.24, 0.3, 0.12), cascos=("Liso", (0.05, 0.06, 0.05)), crin_mat="Hoja", ojos=("Brillo", (0.6, 0.95, 0.82)))
    algas(m, E, (0.22, 0.3, 0.12))
    conchas(m, [("pata_DI_2", (0.15, -0.52, 0.3)), ("pata_TD_2", (-0.15, 0.62, 0.35)), (None, (0.25, 0.2, 1.0)), ("pata_DD_3", (-0.14, -0.52, 0.1))])
    return {}


def m_nokk(m, E, C):
    """Nøkk de Nordmark: caballo blanco tordo, de crin y cola hechas de agua que corre, ojos azules que brillan y juncos
    enredados en la crin."""
    caballo(m, E, (0.8, 0.82, 0.84), (0.5, 0.78, 0.95), cascos=("Liso", (0.3, 0.32, 0.34)), puntas=(0.46, 0.5, 0.55),
            crin_mat="Agua", ojos=("Brillo", (0.55, 0.82, 1.0)))
    with m.peso("cadena", ["cuello", "cabeza"]):
        rr0 = m.rng
        for i in range(30):        # el agua que corre por el cuello, en cintas
            k = (i + rr0.uniform(0, 1)) / 30
            p = V((rr0.uniform(-0.05, 0.05), -0.55 - 0.4 * k, 1.52 + 0.36 * k))
            lado = rr0.choice((-1, 1))
            pts = [p, p + V((lado * 0.08, 0.05, -0.08)), p + V((lado * 0.13, 0.1, -0.2)), p + V((lado * 0.15, 0.14, -0.33))]
            m.loft(pts, [(0.03, 0.006), (0.028, 0.006), (0.02, 0.005), (0.006, 0.004)], ("Agua", (0.5, 0.78, 0.95)), seg=5, lateral=V((0, 1, 0)))
    rr = m.rng
    with m.peso("cadena", ["cuello", "cabeza"]):
        for i in range(9):
            k = rr.uniform(0.1, 0.9)
            p = V((rr.uniform(-0.06, 0.06), -0.55 - 0.4 * k, 1.55 + 0.35 * k))
            m.barra(p, p + V((rr.uniform(-0.15, 0.15), 0.12, -0.3)), 0.012, ("Hoja", (0.36, 0.48, 0.2)), 0.004, seg=4)
    return {}


def m_centauro(m, E, C):
    """El cuerpo de caballo de los centauros de Theron (Avalorn): alazán, sin cuello ni cabeza (ahí nace el torso de
    hombre, que es la tropa de Modelos/Tropas/centauro)."""
    caballo(m, E, (0.44, 0.26, 0.13), (0.16, 0.1, 0.07), calzas=(0.85, 0.82, 0.78), cabeza=False)
    return {"Silla": (0, -0.6, 1.42)}



# ── la línea central (para colorear y adornar cuerpos largos: serpientes, brazos del kraken) ──

class Linea:
    """Una línea central densa por los puntos dados, con su radio (lateral, vertical) en cada uno: para cada punto del
    espacio dice el más cercano de la línea, su tangente, la «espalda» (la normal hacia el lomo), el radio y el largo
    recorrido desde el principio."""
    def __init__(self, pts, radios, paso=0.02, espalda=None):
        from mathutils.kdtree import KDTree
        pts = [V(p) for p in pts]
        self.m = []
        s = 0.0
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]; L = (b - a).length
            n = max(1, int(L / paso))
            for k in range(n):
                t = k / n
                p = a.lerp(b, t)
                ra = radios[i]; rb = radios[i + 1]
                r = (ra[0] + (rb[0] - ra[0]) * t, ra[1] + (rb[1] - ra[1]) * t)
                tg = (b - a).normalized()
                if i > 0 and t < 0.5: tg = ((pts[i] - pts[i - 1]).normalized() * (0.5 - t) + tg * (0.5 + t)).normalized()
                if i + 2 < len(pts) and t > 0.5: tg = (tg * (1.5 - t) + (pts[i + 2] - b).normalized() * (t - 0.5)).normalized()
                e = espalda(p, tg) if espalda else V((0, -tg.z, tg.y)).normalized()
                e = (e - tg * e.dot(tg)).normalized()
                self.m.append((p, tg, e, r, s + L * t))
            s += L
        self.m.append((pts[-1], (pts[-1] - pts[-2]).normalized(), self.m[-1][2], radios[-1], s))
        self.largo = s
        self.kd = KDTree(len(self.m))
        for i, q in enumerate(self.m): self.kd.insert(q[0], i)
        self.kd.balance()

    def cerca(self, p):
        """(centro, tangente, espalda, radio, recorrido, u, lado): u, de −1 (vientre) a 1 (lomo); lado, de −1 a 1."""
        _, i, _ = self.kd.find(p)
        c, t, e, r, s = self.m[i]
        d = p - c; d = d - t * d.dot(t)
        if d.length < 1e-6: return c, t, e, r, s, 1.0, 0.0
        dn = d.normalized()
        return c, t, e, r, s, dn.dot(e), dn.dot(t.cross(e))

    def en(self, s):
        """El punto de la línea a un recorrido s."""
        for q in self.m:
            if q[4] >= s: return q
        return self.m[-1]


# ── el escarabajo sagrado (Nekhar) ──

PATA_ESC = {"D": [(0.36, -0.5, 0.42), (0.7, -0.74, 0.56), (0.86, -0.98, 0.06), (0.9, -1.18, 0.0)],
            "M": [(0.42, -0.05, 0.4), (0.82, -0.04, 0.56), (1.0, 0.1, 0.05), (1.1, 0.24, 0.0)],
            "T": [(0.4, 0.38, 0.4), (0.76, 0.66, 0.54), (0.92, 1.02, 0.05), (0.98, 1.26, 0.0)]}


def esqueleto_escarabajo():
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0.6, 0.62), (0, -0.5, 0.62), "raiz")
    E.hueso("cabeza", (0, -0.72, 0.55), (0, -1.12, 0.5), "cuerpo")
    for s, nm in ((1, "I"), (-1, "D")):
        E.hueso("pinza_" + nm, (s * 0.14, -1.04, 0.45), (s * 0.06, -1.6, 0.47), "cabeza")
        for par, j in PATA_ESC.items():
            j = [(s * x, y, z) for x, y, z in j]
            for k in range(3):
                n = "pata_%s%s_%d" % (par, nm, k + 1)
                E.hueso(n, j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s%s_%d" % (par, nm, k))
    return E


def m_escarabajo(m, E, C):
    """Gran escarabajo del culto de Khevar (Nekhar): un escarabajo sagrado del tamaño de un buey, de quitina negra azulada
    con brillo de metal: élitros con estrías y el borde de oro, el escudo del tórax ribeteado de oro con incrustaciones de
    lapislázuli, la cabeza en pala con seis dientes, dos grandes pinzas curvas que rompen muros, antenas en abanico, seis
    patas con espinas (las de delante, anchas y dentadas para cavar) y el disco solar de oro sobre la cabeza."""
    quit = (0.07, 0.12, 0.16); quit2 = (0.12, 0.2, 0.24)
    oro = ("Oro", (0.96, 0.78, 0.36)); lapis = ("Liso", (0.1, 0.18, 0.52))
    A = Escultor()
    A.elipsoide((0, 0.32, 0.66), (0.6, 0.82, 0.4))           # los élitros
    A.elipsoide((0, 0.28, 0.46), (0.5, 0.78, 0.17))          # el vientre
    A.elipsoide((0, -0.5, 0.66), (0.56, 0.36, 0.3))          # el escudo del tórax
    A.elipsoide((0, -0.52, 0.48), (0.4, 0.3, 0.16))
    A.elipsoide((0, -0.12, 0.88), (0.1, 0.1, 0.05))          # el escudete
    def col(p):
        en_pron = ((p.x / 0.56) ** 2 + ((p.y + 0.5) / 0.36) ** 2)
        if p.y < -0.16:
            if en_pron > 0.93 and p.z > 0.6: return oro
            if en_pron > 0.62 and p.z > 0.6 and math.sin(math.atan2(p.x, p.y + 0.5) * 9) > 0.6: return lapis
            return ("Metal", mul(quit2, 0.95 + 0.25 * max(0.0, p.z - 0.8)))
        if 0.47 < p.z < 0.53: return oro                       # el borde de los élitros
        if p.z < 0.47: return ("Liso", mul(quit, 0.7))
        if abs(p.x) < 0.018: return ("Metal", mul(quit, 0.55))  # la sutura entre los élitros
        if math.sin(p.x * 46) > 0.82: return ("Metal", mul(quit, 0.75))
        return ("Metal", mul(quit2, 0.9 + 0.35 * max(0.0, p.z - 0.85)))
    with m.peso("rigido", "cuerpo"):
        escultura(m, A, col, 0.008, 6000, 5, "escarabajo")
    # la cabeza en pala, los ojos, las antenas y el disco solar
    with m.peso("rigido", "cabeza"):
        A = Escultor()
        A.elipsoide((0, -0.8, 0.56), (0.27, 0.17, 0.14))
        A.elipsoide((0, -0.94, 0.5), (0.35, 0.24, 0.1))
        escultura(m, A, lambda p: ("Metal", mul(quit2, 0.9)) if p.z > 0.52 else ("Liso", mul(quit, 0.7)), 0.006, 2200, 4, "cabeza_esc")
        for k in range(6):
            a = math.radians(-62 + 124 * k / 5)
            b = V((0.33 * math.sin(a), -0.94 - 0.235 * math.cos(a), 0.49))
            d = V((math.sin(a) * 0.6, -math.cos(a), 0.15)).normalized()
            m.barra(b - d * 0.02, b + d * 0.08, 0.055, ("Metal", quit2), 0.006, seg=5)
        for s in (-1, 1):
            m.esfera(s * 0.25, -0.76, 0.57, 0.05, ("Liso", (0.35, 0.06, 0.05)), seg=12, anillos=6)
            a0 = V((s * 0.2, -0.96, 0.53)); a1 = V((s * 0.32, -1.08, 0.64))
            m.barra(a0, a1, 0.018, ("Liso", (0.2, 0.12, 0.08)), 0.014, seg=5)
            for k in range(3):        # el abanico de laminillas
                d = V((s * (0.3 + 0.25 * k), -0.6, 0.5 - 0.3 * k)).normalized()
                m.volumen(*(a1 + d * 0.04), 0.035, 0.014, 0.05, ("Liso", (0.45, 0.3, 0.12)), 8, 4, 0.0, True)
        with m.en(0, -0.7, 0.84, rx=90):
            m.cil(0, 0, -0.018, 0.15, 0.036, oro, seg=24)
            m.cil(0, 0, 0.018, 0.1, 0.006, ("Liso", (0.75, 0.1, 0.06)), seg=20)
            m.cil(0, 0, -0.024, 0.1, 0.006, ("Liso", (0.75, 0.1, 0.06)), seg=20)
        m.barra((0, -0.7, 0.62), (0, -0.7, 0.7), 0.04, oro, 0.03, seg=6)
    # las pinzas, curvas, con dientes por dentro
    for s, nm in ((1, "I"), (-1, "D")):
        with m.peso("rigido", "pinza_" + nm):
            pts = [V((s * x, y, z)) for x, y, z in ((0.13, -1.0, 0.45), (0.22, -1.22, 0.47), (0.2, -1.43, 0.49), (0.12, -1.56, 0.48), (0.04, -1.62, 0.46))]
            m.loft(pts, [(0.065, 0.05), (0.055, 0.042), (0.042, 0.034), (0.026, 0.022), (0.006, 0.006)], ("Liso", (0.06, 0.06, 0.08)), seg=10, lateral=V((0, 0, 1)))
            for k, (y, L) in enumerate(((-1.18, 0.07), (-1.3, 0.09), (-1.42, 0.06))):
                b = V((s * (0.17 - 0.02 * k), y, 0.47))
                m.barra(b, b + V((-s * L, -0.02, 0)), 0.03, ("Liso", (0.1, 0.09, 0.1)), 0.004, seg=4)
            m.torno(s * 0.14, -1.06, [(0.07, 0.4), (0.075, 0.43), (0.075, 0.47), (0.07, 0.5)], oro, 12, abajo=False)
    # las patas, de quitina: cada tramo rígido en su hueso
    for s, nm in ((1, "I"), (-1, "D")):
        for par in "DMT":
            j = [V((s * x, y, z)) for x, y, z in PATA_ESC[par]]
            n = lambda k: "pata_%s%s_%d" % (par, nm, k)
            with m.peso("rigido", n(1)):
                m.loft([j[0], j[0].lerp(j[1], 0.5), j[1]], [(0.11, 0.075), (0.1, 0.07), (0.075, 0.06)], ("Metal", mul(quit2, 0.85)), seg=10, lateral=V((0, 0, 1)))
                m.esfera(*j[1], 0.055, ("Liso", mul(quit, 0.8)), seg=10, anillos=5)
            with m.peso("rigido", n(2)):
                ancha = par == "D"
                r0 = (0.095, 0.045) if ancha else (0.065, 0.055)
                m.loft([j[1], j[1].lerp(j[2], 0.5), j[2]], [r0, (r0[0] * 0.9, r0[1] * 0.9), (r0[0] * 0.75, r0[1] * 0.8)], ("Metal", mul(quit2, 0.8)), seg=10,
                       lateral=(j[2] - j[1]).cross(V((0, 0, 1))).normalized())
                fuera = V((s, 0, 0))
                for k in range(4 if ancha else 5):
                    p = j[1].lerp(j[2], 0.2 + 0.18 * k) + fuera * (0.04 if ancha else 0.03)
                    d = (fuera * (1.0 if ancha else 0.7) + (j[2] - j[1]).normalized() * 0.5).normalized()
                    m.barra(p, p + d * (0.08 if ancha else 0.05), 0.03 if ancha else 0.016, ("Liso", mul(quit, 0.6)), 0.003, seg=4)
            with m.peso("rigido", n(3)):
                d = (j[3] - j[2]).normalized()
                m.loft([j[2] - d * 0.02, j[2].lerp(j[3], 0.35) + V((0, 0, 0.012)), j[2].lerp(j[3], 0.7) + V((0, 0, 0.01)), j[3]],
                       [(0.03, 0.026), (0.026, 0.022), (0.022, 0.018), (0.014, 0.012)], ("Liso", mul(quit, 0.7)), seg=8)
                for t in (-1, 1):
                    lat = d.cross(V((0, 0, 1))).normalized()
                    m.barra(j[3] - d * 0.02, j[3] + d * 0.03 + lat * t * 0.025 - V((0, 0, 0.01)), 0.012, ("Liso", (0.2, 0.12, 0.08)), 0.002, seg=4)
    return {}


# ── las grandes serpientes ──

def curva_serpiente(y): return 0.45 * math.sin(0.95 * y) * S(0.0, 1.4, y)


def radio_serpiente(y, r0=0.3):
    return r0 * (1 - S(2.2, 6.2, y)) ** 0.85 + 0.035


SERP_CUELLO = [(0, -0.7, 1.52), (0, -0.62, 1.38), (0, -0.54, 1.12), (0, -0.44, 0.84), (0, -0.31, 0.56), (0, -0.14, 0.37)]
SERP_CUELLO_R = [0.17, 0.19, 0.215, 0.24, 0.27, 0.29]


def camino_serpiente(r0=0.3):
    """La línea central de la serpiente, de la nuca a la punta de la cola: el cuello alzado y el cuerpo por el suelo en una ese."""
    pts = [V(p) for p in SERP_CUELLO]; rs = [(r * r0 / 0.3, r * r0 / 0.3 * 0.92) for r in SERP_CUELLO_R]
    for k in range(13):
        y = 0.08 + 0.51 * k
        r = radio_serpiente(y, r0)
        pts.append(V((curva_serpiente(y), y, r * 0.82 + 0.01))); rs.append((r, r * 0.82))
    return pts, rs


def esqueleto_serpiente(r0=0.3):
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    zc = lambda y: radio_serpiente(y, r0) * 0.82 + 0.01
    E.hueso("cuerpo", (curva_serpiente(0.35), 0.35, zc(0.35)), (0, -0.14, 0.37), "raiz")
    E.hueso("cuello", (0, -0.14, 0.37), (0, -0.62, 1.38), "cuerpo")
    E.hueso("cabeza", (0, -0.66, 1.52), (0, -1.32, 1.44), "cuello")
    E.hueso("mandibula", (0, -0.72, 1.42), (0, -1.26, 1.34), "cabeza")
    ys = [0.35 + 0.58 * k for k in range(11)]
    for k in range(10):
        a, b = ys[k], ys[k + 1]
        E.hueso("cola_%d" % (k + 1), (curva_serpiente(a), a, zc(a)), (curva_serpiente(b), b, zc(b)), "cuerpo" if k == 0 else "cola_%d" % k)
    return E


def marco_cabeza():
    B = V((0, -0.7, 1.55)); f = V((0, -1, -0.12)).normalized()
    up = f.cross(V((1, 0, 0))).normalized()
    if up.z < 0: up = -up
    return B, f, up, V((1, 0, 0))


def cabeza_serpiente(m, piel_fn, boca, dientes, ojos, L=0.64, w=0.2, h=0.14, colmillos=False, nd=9, extra=None):
    """La cabeza de las grandes serpientes: cráneo ancho, arcos sobre los ojos, hocico largo, la quijada aparte (en su
    hueso: se abre al morder), dientes en las dos, colmillos si se piden, ojos que brillan y las narinas."""
    B, f, up, sd = marco_cabeza()
    P = lambda a, b, c: B + f * a + up * b + sd * c
    A = Escultor()
    A.elipsoide(P(0.14, 0.0, 0), (w, 0.21, h))
    A.tubo([P(0.18, 0.0, 0), P(0.4, -0.01, 0), P(L - 0.04, -0.03, 0)], [(w * 0.88, h * 0.82), (w * 0.66, h * 0.62), (w * 0.46, h * 0.46)], seg=16)
    A.elipsoide(P(L - 0.05, -0.03, 0), (w * 0.48, 0.07, h * 0.46))
    for s in (-1, 1):
        A.elipsoide(P(0.24, h * 0.62, s * w * 0.62), (0.065, 0.12, 0.045))
        A.elipsoide(P(0.06, -h * 0.2, s * w * 0.82), (0.07, 0.12, 0.09))       # los carrillos
    if extra: extra(A, P)
    def col(p):
        q = p - B
        if q.dot(up) < -h * 0.6 and abs(q.dot(sd)) < w * 0.55 and q.dot(f) > 0.12: return ("Liso", boca)
        return piel_fn(p)
    with m.peso("rigido", "cabeza"):
        escultura(m, A, col, 0.007, 4200, 5, "cabeza_serp")
        for s in (-1, 1):
            for k in range(nd):
                t = 0.2 + (L - 0.3) * k / (nd - 1)
                ww = w * (0.8 - 0.36 * k / (nd - 1))
                b = P(t, -h * 0.55, s * ww)
                Ld = 0.05 + (0.09 if colmillos and k == nd - 2 else 0.0)
                m.barra(b, b - up * Ld + f * 0.008, 0.024 if Ld < 0.1 else 0.034, ("Liso", dientes), 0.003, seg=5)
            m.esfera(*P(0.26, h * 0.4, s * w * 0.8), 0.042, ("Brillo", ojos), seg=12, anillos=6)
            m.caja(*P(0.26 + 0.004, h * 0.4, s * (w * 0.8 + 0.036)), 0.006, 0.01, 0.05, ("Liso", (0.02, 0.02, 0.02)))
            m.esfera(*P(L - 0.06, h * 0.3, s * w * 0.25), 0.016, ("Liso", (0.03, 0.03, 0.03)), seg=8, anillos=4)
    with m.peso("rigido", "mandibula"):
        A = Escultor()
        A.tubo([P(0.04, -h * 0.85, 0), P(0.3, -h * 0.82, 0), P(L - 0.06, -h * 0.68, 0)], [(w * 0.82, h * 0.42), (w * 0.62, h * 0.34), (w * 0.4, h * 0.26)], seg=14)
        def colq(p):
            q = p - B
            return ("Liso", boca) if q.dot(up) > -h * 0.6 and abs(q.dot(sd)) < w * 0.5 else piel_fn(p - up * 0.25)
        escultura(m, A, colq, 0.007, 1800, 4, "quijada_serp")
        for s in (-1, 1):
            for k in range(nd - 1):
                t = 0.24 + (L - 0.36) * k / (nd - 2)
                ww = w * (0.72 - 0.32 * k / (nd - 2))
                b = P(t, -h * 0.62, s * ww)
                m.barra(b, b + up * 0.045, 0.022, ("Liso", dientes), 0.003, seg=5)
    return B, f, up, sd, P


def cuerpo_serpiente(m, E, linea, pts, rs, patron, voxel=0.014, tris=17000, extra=None):
    """El cuerpo fundido, de la nuca a la cola, coloreado por la línea central (patron(u, lado, s, p) → material)."""
    A = Escultor()
    A.tubo(pts, rs, seg=20)
    if extra: extra(A)
    rad = {"cuerpo": 0.34, "cuello": 0.3, "cabeza": 0.22}
    for k in range(1, 11): rad["cola_%d" % k] = max(0.06, radio_serpiente(0.35 + 0.58 * (k - 0.5)))
    w = peso_envolvente(E, rad, [n for n in E.b if n not in ("raiz", "mandibula")])
    def col(p):
        c, t, e, r, s, u, lado = linea.cerca(p)
        return patron(u, lado, s, p)
    with m.peso("auto", w):
        escultura(m, A, col, voxel, tris, 6, "serpiente")
    return w


def escamas_vientre(u, s, vientre, k=0.09):
    """Las placas del vientre: bandas anchas con una línea oscura entre placa y placa."""
    if (s / k) % 1.0 < 0.14: return ("Escamas", mul(vientre, 0.72))
    return ("Escamas", vientre)


def cresta(m, w, linea, s0, s1, paso, alto, col, rayo_c, inclina=0.35, alto_fin=None):
    """Una aleta en el lomo, de s0 a s1: rayos que salen de la espalda, echados hacia atrás, unidos por la membrana."""
    alto_fin = alto if alto_fin is None else alto_fin
    with m.peso("auto", w):
        tramo = []
        s = s0
        while s <= s1:
            c, t, e, r, _ = linea.en(s)
            k = (s - s0) / max(1e-6, s1 - s0)
            h = (alto + (alto_fin - alto) * k) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, k * 6 + 0.1)))
            b = c + e * r[1] * 0.85
            tramo.append((b, b + (e + t * inclina).normalized() * h))
            s += paso
            if len(tramo) == 7:
                aleta(m, tramo, col, rayo_c); tramo = [tramo[-1]]
        if len(tramo) > 1: aleta(m, tramo, col, rayo_c)


def espalda_serp(p, tg):
    e = V((0, -tg.z, tg.y))
    if e.length < 1e-6: e = V((0, 0, 1))
    return e.normalized()


def m_leviatan(m, E, C):
    """Leviatán de los mares del Imperio: una serpiente de mar colosal, de lomo azul abisal y vientre de placas claras, con
    una gran aleta dorsal roja oscura de rayos de hueso desde la nuca hasta media cola, aletas en abanico tras el cráneo,
    hileras de luces frías en los flancos, ojos que brillan y la cola acabada en una aleta vertical."""
    dorso, flanco, vientre = (0.07, 0.17, 0.23), (0.13, 0.3, 0.34), (0.74, 0.72, 0.6)
    pts, rs = camino_serpiente(0.3)
    L = Linea(pts, rs, espalda=espalda_serp)
    def patron(u, lado, s, p):
        if u < -0.45: return escamas_vientre(u, s, vientre)
        if -0.2 < u < 0.1 and (s * 3.1) % 1.0 < 0.18 and s < L.largo * 0.8: return ("Brillo", (0.35, 0.85, 0.95))
        k = 0.85 if math.sin(s * 4.2 + lado * 3.0) > 0.7 else 1.0
        return ("Escamas", mul(dorso if u > 0.25 else flanco, k))
    w = cuerpo_serpiente(m, E, L, pts, rs, patron)
    piel = lambda p: ("Escamas", dorso)
    B, f, up, sd, P = cabeza_serpiente(m, piel, (0.55, 0.2, 0.22), (0.9, 0.88, 0.78), (0.45, 0.95, 1.0), colmillos=True)
    membrana, hueso_c = ("Liso", (0.42, 0.09, 0.08)), ("Liso", (0.85, 0.8, 0.66))
    cresta(m, w, L, 0.25, L.largo * 0.72, 0.13, 0.42, membrana, hueso_c, 0.45, 0.12)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            b = P(0.02, 0.02, s * 0.17)
            rayos = []
            for k in range(6):
                a = math.radians(-35 + 95 * k / 5)
                d = (-f * math.cos(a) + up * math.sin(a) + sd * s * 0.55).normalized()
                b_ = b + up * 0.03 * (k - 2.5)
                rayos.append((b_, b_ + d * (0.32 - 0.03 * abs(k - 2.5))))
            aleta(m, rayos, membrana, hueso_c)
    c, t, e, r, _ = L.en(L.largo - 0.02)
    with m.peso("auto", w):
        rayos = []
        for k in range(7):
            a = math.radians(-70 + 140 * k / 6)
            d = (t * math.cos(a) + e * math.sin(a)).normalized()
            rayos.append((c - t * 0.25 + e * 0.02 * math.sin(a), c + d * (0.42 - 0.12 * math.cos(a * 2))))
        aleta(m, rayos, membrana, hueso_c)
    return {}


def m_serpienteLago(m, E, C):
    """La gran serpiente del lago de Avalorn: verde musgo y pardo, con el vientre amarillento, una hilera de jorobas
    óseas por el lomo, cuernos de carnero en espiral (la serpiente de los cuernos de los dioses antiguos), barbas y
    jirones de algas colgando de la nuca, y ojos de ámbar."""
    dorso, flanco, vientre = (0.18, 0.24, 0.12), (0.3, 0.34, 0.18), (0.78, 0.72, 0.46)
    pts, rs = camino_serpiente(0.3)
    L = Linea(pts, rs, espalda=espalda_serp)
    def patron(u, lado, s, p):
        if u < -0.45: return escamas_vientre(u, s, vientre)
        # manchas en rombo por el lomo, como las de las culebras
        a = (s * 2.6) % 1.0; b_ = abs(lado)
        if u > 0.2 and abs(a - 0.5) * 1.6 + b_ * 0.9 < 0.45: return ("Escamas", (0.1, 0.12, 0.07))
        return ("Escamas", dorso if u > 0.15 else flanco)
    w = cuerpo_serpiente(m, E, L, pts, rs, patron)
    piel = lambda p: ("Escamas", dorso)
    B, f, up, sd, P = cabeza_serpiente(m, piel, (0.6, 0.3, 0.26), (0.88, 0.84, 0.7), (0.95, 0.62, 0.15), L=0.6, w=0.19)
    with m.peso("auto", w):
        s = 0.35
        while s < L.largo - 0.4:
            c, t, e, r, _ = L.en(s)
            g = max(0.3, r[0] / 0.3)
            quilla(m, c + e * r[1] * 0.92, t.cross(e), t, e, 0.12 * g, 0.09 * g, 0.07 * g, ("Escamas", mul(dorso, 0.7)))
            s += 0.16
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):             # los cuernos de carnero, en espiral hacia atrás y abajo
            pts_c = []
            for i in range(14):
                a = i / 13 * 1.6 * math.pi
                rr = 0.19 * (1 - 0.45 * i / 13)
                pts_c.append(P(0.18, 0.12, s * 0.15) + sd * s * (0.04 * i / 13 * 2.5) + (-f * math.sin(a) + up * math.cos(a)) * rr - up * rr * 1.0 + f * 0.0 - f * 0.02 * i)
            for i in range(13):
                g0 = 0.07 * (1 - 0.75 * i / 13); g1 = 0.07 * (1 - 0.75 * (i + 1) / 13)
                cc = (0.68, 0.6, 0.44) if i % 2 == 0 else (0.6, 0.52, 0.38)
                m.barra(pts_c[i], pts_c[i + 1], g0, ("Liso", cc), g1, seg=8)
            for k in range(3):        # las barbas
                b = P(0.5 - 0.05 * k, -0.12, s * 0.1)
                m.loft([b, b - up * 0.08 + f * 0.02, b - up * 0.16 + f * 0.0], [(0.016, 0.01), (0.012, 0.008), (0.003, 0.003)], ("Liso", (0.3, 0.32, 0.18)), seg=6)
    with m.peso("auto", w):
        rr0 = m.rng
        for i in range(36):           # las algas, de la nuca a la cruz
            s = rr0.uniform(0.0, 1.3)
            c, t, e, r, _ = L.en(s)
            lado = rr0.choice((-1, 1)) * rr0.uniform(0.2, 0.9)
            b = c + (e * math.cos(lado) + t.cross(e) * math.sin(lado)) * r[0] * 0.95
            fuera = (b - c).normalized()
            Lg = rr0.uniform(0.18, 0.36)
            pp = [b, b + fuera * 0.05 + t * 0.05 - V((0, 0, Lg * 0.35)), b + fuera * 0.07 + t * 0.12 - V((0, 0, Lg * 0.7)), b + fuera * 0.06 + t * 0.15 - V((0, 0, Lg))]
            m.loft(pp, [(0.03, 0.005), (0.028, 0.005), (0.022, 0.004), (0.006, 0.003)], ("Hoja", mul((0.25, 0.36, 0.14), rr0.uniform(0.8, 1.2))), seg=4,
                   lateral=t, cerrar=(False, False))
    return {}


def m_azhdaha(m, E, C):
    """Azhdaha de Zahar: el dragón-serpiente de las leyendas, carmesí con el vientre de oro, dos cuernos largos echados
    atrás, barbas como bigotes de dragón, una melena de púas de fuego por el cuello, una hilera de púas de oro por el lomo
    y la boca que arde por dentro (escupe fuego)."""
    dorso, flanco, vientre = (0.45, 0.08, 0.06), (0.62, 0.17, 0.08), (0.95, 0.72, 0.32)
    pts, rs = camino_serpiente(0.28)
    L = Linea(pts, rs, espalda=espalda_serp)
    def patron(u, lado, s, p):
        if u < -0.45: return escamas_vientre(u, s, vientre, 0.08)
        if u > 0.75 and (s * 5) % 1.0 < 0.35: return ("Escamas", mul(dorso, 0.7))
        return ("Escamas", dorso if u > 0.2 else flanco)
    w = cuerpo_serpiente(m, E, L, pts, rs, patron)
    piel = lambda p: ("Escamas", dorso)
    B, f, up, sd, P = cabeza_serpiente(m, piel, (1.0, 0.55, 0.15), (0.95, 0.9, 0.75), (1.0, 0.8, 0.2), L=0.62, w=0.19, colmillos=True)
    oro = ("Oro", (0.96, 0.76, 0.3))
    with m.peso("rigido", "cabeza"):
        m.esfera(*P(0.35, -0.08, 0), 0.07, ("Fuego", (1.0, 0.55, 0.15)), seg=10, anillos=6, sz=0.6)      # el fuego en la boca
        for s in (-1, 1):
            pts_c = [P(0.16, 0.12, s * 0.12) + (-f * 0.11 * i + up * 0.05 * i - up * 0.006 * i * i + sd * s * 0.035 * i) for i in range(7)]
            for i in range(6):
                m.barra(pts_c[i], pts_c[i + 1], 0.07 * (1 - i / 6) + 0.006, ("Liso", (0.22, 0.14, 0.1) if i < 3 else (0.82, 0.72, 0.5)), 0.07 * (1 - (i + 1) / 6) + 0.004, seg=7)
            b = P(0.58, -0.05, s * 0.09)    # los bigotes
            pb = [b + sd * s * 0.02, b + sd * s * 0.12 + f * 0.04 - up * 0.02, b + sd * s * 0.22 - f * 0.05 - up * 0.1, b + sd * s * 0.28 - f * 0.18 - up * 0.2]
            m.loft(pb, [(0.016, 0.016), (0.013, 0.013), (0.009, 0.009), (0.003, 0.003)], oro, seg=6)
            for k in range(5):        # las crestas de las mejillas
                b = P(0.02 + 0.04 * k, -0.06 + 0.04 * k, s * 0.2)
                m.barra(b, b - f * 0.16 + sd * s * 0.08 - up * 0.02 * k, 0.04, ("Escamas", flanco), 0.004, seg=4)
    with m.peso("auto", w):
        s = 0.05
        while s < 1.5:                # la melena de púas de fuego del cuello
            c, t, e, r, _ = L.en(s)
            for lado in (-0.5, 0.0, 0.5):
                d = (e * math.cos(lado) + t.cross(e) * math.sin(lado))
                b = c + d * r[0] * 0.9
                m.barra(b, b + (d + t * 0.9).normalized() * (0.22 - 0.08 * s), 0.07, ("Fuego", (1.0, 0.5 + 0.2 * abs(lado), 0.12)), 0.004, seg=5)
            s += 0.11
        while s < L.largo - 0.3:     # las púas de oro del lomo
            c, t, e, r, _ = L.en(s)
            b = c + e * r[1] * 0.85
            h = 0.16 * max(0.35, r[0] / 0.28)
            m.barra(b, b + (e + t * 0.6).normalized() * h, 0.08 * max(0.4, r[0] / 0.28), oro, 0.004, seg=5)
            s += 0.2
    return {}


def m_serpienteAbismo(m, E, C):
    """La Serpiente del Abismo (Nekhar), la que amenaza el orden: negra como la noche entre las estrellas, con una gran
    capucha de cobra con dos ojos pintados, marcas en zigzag que brillan de turquesa a lo largo del lomo, ojos rojos,
    colmillos largos y anillos de púas de obsidiana."""
    dorso, flanco, vientre = (0.06, 0.05, 0.08), (0.14, 0.09, 0.16), (0.32, 0.22, 0.28)
    brillo = ("Brillo", (0.25, 0.95, 0.85))
    pts, rs = camino_serpiente(0.32)
    L = Linea(pts, rs, espalda=espalda_serp)
    def capucha(A):     # un escudo ancho y plano que es el mismo cuello ensanchado, inclinado como él
        A.elipsoide((0, -0.53, 1.08), (0.5, 0.16, 0.42), (18, 0, 0))
        for s in (-1, 1):       # las alas de la capucha, anchas arriba (tres veces el cuello)
            A.elipsoide((s * 0.4, -0.56, 1.16), (0.36, 0.075, 0.36), (18, 0, s * -12))
    def patron(u, lado, s, p):
        if 0.7 < p.z < 1.56 and p.y < -0.3:                   # la capucha
            yc = -0.54 - (p.z - 1.12) * 0.31; ax = abs(p.x)
            if p.y > yc + 0.02:                                # por detrás: el anteojo, que brilla como las marcas del lomo
                q = V((ax - 0.36, 0, (p.z - 1.18) * 0.85))
                if 0.07 < q.length < 0.12: return brillo
                if q.length <= 0.07: return ("Escamas", (0.01, 0.01, 0.02))
                if ax < 0.05 and 1.05 < p.z < 1.3: return brillo
                return ("Escamas", dorso)
            if ax > 0.2:                                       # por delante: franjas
                return ("Escamas", vientre if int(p.z * 11) % 3 else mul(dorso, 1.4))
        if u < -0.45: return escamas_vientre(u, s, vientre, 0.1)
        zig = abs(((s * 1.8) % 1.0) - 0.5) * 2 - 0.5
        if u > 0.1 and abs(lado - zig * 0.8) < 0.09: return brillo
        return ("Escamas", dorso if u > 0.2 else flanco)
    w = cuerpo_serpiente(m, E, L, pts, rs, patron, extra=capucha)
    piel = lambda p: ("Escamas", dorso)
    B, f, up, sd, P = cabeza_serpiente(m, piel, (0.45, 0.08, 0.2), (0.92, 0.9, 0.82), (1.0, 0.15, 0.08), L=0.62, w=0.21, colmillos=True)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            for k in range(4):
                b = P(0.1 + 0.07 * k, 0.13, s * (0.14 - 0.02 * k))
                m.barra(b, b + up * (0.08 - 0.01 * k) - f * 0.06, 0.04, ("Liso", (0.1, 0.08, 0.12)), 0.004, seg=5)
    with m.peso("auto", w):
        s = 1.6
        while s < L.largo - 0.5:      # anillos de púas
            c, t, e, r, _ = L.en(s)
            for lado in (-1.0, 0.0, 1.0):
                d = (e * math.cos(lado) + t.cross(e) * math.sin(lado))
                b = c + d * r[0] * 0.9
                m.barra(b, b + (d + t * 0.5).normalized() * 0.12 * max(0.4, r[0] / 0.3), 0.07 * max(0.4, r[0] / 0.3), ("Liso", (0.12, 0.08, 0.16)), 0.004, seg=5)
            s += 0.55
    return {}


# ── el kraken (Nordmark) ──

MANTO_C, MANTO_R, MANTO_ANG = (0, 0.62, 1.42), (0.66, 0.72, 0.9), -58   # el manto, echado atrás sobre la cabeza
KRAKEN_D = [0.35, 0.85, 1.45, 2.05, 2.55, 2.78]
KRAKEN_Z = [0.55, 0.28, 0.16, 0.14, 0.24, 0.55]
KRAKEN_R = [(0.24, 0.2), (0.2, 0.15), (0.15, 0.115), (0.105, 0.08), (0.068, 0.055), (0.038, 0.036)]


def kraken_dir(k):
    a = math.radians(22.5 + 45 * k)
    return V((math.sin(a), -math.cos(a), 0)), a


def kraken_brazo(k):
    d, a = kraken_dir(k)
    lat = V((-d.y, d.x, 0)); ond = 0.18 * (1 if k % 2 else -1)
    pts = [d * r + V((0, 0, z)) + lat * ond * math.sin(math.pi * r / 1.6) * min(1.0, r) for r, z in zip(KRAKEN_D, KRAKEN_Z)]
    pts[-1] = pts[-1] - d * 0.12      # la punta se enrosca hacia dentro
    return pts


def esqueleto_kraken():
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0, 0.45), (0, 0, 1.05), "raiz")
    E.hueso("cabeza", (0, 0, 1.05), (0, 1.3, 1.95), "cuerpo")
    for k in range(8):
        p = kraken_brazo(k)
        for j in range(5):
            E.hueso("brazo_%d_%d" % (k + 1, j + 1), p[j], p[j + 1], "cuerpo" if j == 0 else "brazo_%d_%d" % (k + 1, j))
    return E


def m_kraken(m, E, C):
    """El Kraken de las rutas del norte (Nordmark): un pulpo colosal de piel rojo oscuro moteada, el manto alto echado
    atrás, cubierto de percebes y viejas cicatrices; ojos enormes de pupila en barra bajo arcos carnosos, el sifón, la
    membrana entre los brazos, y ocho brazos que se enroscan con ventosas pálidas por debajo."""
    piel_c, vientre, mancha = (0.46, 0.12, 0.15), (0.86, 0.64, 0.58), (0.3, 0.06, 0.09)
    A = Escultor()
    A.elipsoide((0, -0.05, 0.92), (0.62, 0.58, 0.5))
    A.elipsoide(MANTO_C, MANTO_R, (MANTO_ANG, 0, 0))
    A.elipsoide((0, 0.05, 0.5), (0.5, 0.5, 0.25))
    for s in (-1, 1):
        A.elipsoide((s * 0.4, -0.3, 1.16), (0.17, 0.13, 0.08))         # los arcos de los ojos
        A.elipsoide((s * 0.43, -0.3, 1.0), (0.15, 0.13, 0.14))
    A.tubo([(-0.5, 0.05, 0.78), (-0.7, 0.08, 0.72), (-0.8, 0.1, 0.66)], [(0.1, 0.09), (0.08, 0.075), (0.075, 0.07)], seg=12)    # el sifón
    lineas = []
    for k in range(8):
        p = kraken_brazo(k)
        A.tubo(p, KRAKEN_R, seg=14)
        lineas.append(Linea(p, KRAKEN_R, espalda=lambda q, tg: V((0, 0, 1))))
        d0, a0 = kraken_dir(k); d1, _ = kraken_dir(k + 1)
        dm = (d0 + d1).normalized()
        A.elipsoide(dm * 0.62 + V((0, 0, 0.34)), (0.34, 0.26, 0.07), (0, 0, math.degrees(math.atan2(-dm.x, dm.y))))     # la membrana
    def col(p):
        mejor = None
        for Lb in lineas:
            c, t, e, r, s, u, lado = Lb.cerca(p)
            dd = (p - c).length / max(r[0], 0.02)
            if mejor is None or dd < mejor[0]: mejor = (dd, u, s)
        n_ = math.sin(p.x * 9.1 + p.z * 4.3) * math.sin(p.y * 7.7 - p.x * 3.1) + 0.5 * math.sin(p.z * 15 + p.y * 11)
        if mejor[0] < 1.4 and mejor[2] > 0.45:
            if mejor[1] < -0.3: return ("Liso", vientre)
            return ("Liso", mancha if n_ > 0.75 else piel_c)
        if p.z < 0.42: return ("Liso", vientre)
        return ("Liso", mancha if n_ > 0.7 else mul(piel_c, 1.0 + 0.15 * max(0.0, p.z - 1.6)))
    rad = {"cuerpo": 0.55, "cabeza": 0.6, "brazo_": 0.14}
    w = peso_envolvente(E, rad, [n for n in E.b if n != "raiz"])
    with m.peso("auto", w):
        escultura(m, A, col, 0.016, 22000, 6, "kraken")
        # las ventosas: dos hileras por debajo de cada brazo, desde la mitad
        for k in range(8):
            Lb = lineas[k]
            s = 0.9
            while s < Lb.largo - 0.05:
                c, t, e, r, _ = Lb.en(s)
                lat = t.cross(e).normalized()
                for lado in (-1, 1):
                    dirv = (-e * 0.8 + lat * lado * 0.6).normalized()
                    b = c + dirv * r[0] * 0.86
                    g = max(0.02, r[0] * 0.55)
                    m.barra(b - dirv * 0.012, b + dirv * 0.008, g, ("Liso", (0.92, 0.78, 0.72)), g * 0.9, seg=8)
                s += max(0.07, 0.6 * KRAKEN_R[0][0] * (1 - s / Lb.largo) + 0.05)
    with m.peso("rigido", "cuerpo"):
        for s in (-1, 1):
            m.esfera(s * 0.5, -0.36, 1.0, 0.13, ("Liso", (0.95, 0.78, 0.2)), seg=16, anillos=10)
            mira = V((s * 0.7, -0.7, 0)).normalized(); tan = V((0.7, s * 0.7, 0)).normalized()
            pc = V((s * 0.5, -0.36, 1.0)) + mira * 0.122
            m.barra(pc - tan * 0.065, pc + tan * 0.065, 0.034, ("Liso", (0.02, 0.02, 0.02)), seg=4)
    with m.peso("rigido", "cabeza"):
        rr = m.rng
        for i in range(34):           # percebes
            Rm = Euler((math.radians(MANTO_ANG), 0, 0)).to_matrix(); cm = V(MANTO_C)
            a = rr.uniform(0, 2 * math.pi); h = rr.uniform(-0.2, 0.95)
            u_ = V((math.cos(a) * math.sqrt(1 - h * h), math.sin(a) * math.sqrt(1 - h * h), h))
            p = cm + Rm @ V((u_.x * MANTO_R[0], u_.y * MANTO_R[1], u_.z * MANTO_R[2]))
            n_ = (Rm @ V((u_.x / MANTO_R[0] ** 2, u_.y / MANTO_R[1] ** 2, u_.z / MANTO_R[2] ** 2))).normalized()
            g = rr.uniform(0.03, 0.06)
            m.barra(p - n_ * 0.01, p + n_ * g * 0.9, g, ("Roca", (0.72, 0.7, 0.64)), g * 0.5, seg=6)
        for i in range(5):            # cicatrices
            a = rr.uniform(-1.5, 1.5)
            p0 = V(MANTO_C) + V((math.sin(a) * 0.55, -0.2, rr.uniform(0.1, 0.45)))
            m.barra(p0, p0 + V((rr.uniform(-0.15, 0.15), 0.05, rr.uniform(0.1, 0.25))), 0.022, ("Liso", (0.78, 0.55, 0.52)), 0.012, seg=4)
    return {}


# ── el camello (dromedario) de Zahar ──

CAMELLO_C = [(0.88, 1.56, 0.07, 0.09), (0.74, 1.56, 0.2, 0.27), (0.5, 1.55, 0.27, 0.34), (0.18, 1.52, 0.3, 0.37), (-0.15, 1.52, 0.3, 0.39),
             (-0.42, 1.55, 0.27, 0.38), (-0.62, 1.58, 0.19, 0.3), (-0.74, 1.6, 0.08, 0.12)]
JOROBA = ((0, 0.02, 1.92), (0.25, 0.46, 0.38))          # centro, radios


def esqueleto_camello():
    E = Esq()
    E.hueso("raiz", (0, 0, 0), (0, -0.3, 0))
    E.hueso("cuerpo", (0, 0.3, 1.55), (0, -0.3, 1.55), "raiz")
    E.hueso("cuello", (0, -0.62, 1.62), (0, -1.36, 1.74), "cuerpo")
    E.hueso("cabeza", (0, -1.42, 1.9), (0, -1.86, 1.74), "cuello")
    E.hueso("cola", (0, 0.86, 1.56), (0, 0.96, 1.05), "cuerpo")
    for nom, x, y, delantera in (("DI", 0.19, -0.5, True), ("DD", -0.19, -0.5, True), ("TI", 0.19, 0.56, False), ("TD", -0.19, 0.56, False)):
        if delantera: j = [(x, y, 1.38), (x * 0.97, y - 0.02, 0.74), (x * 0.95, y, 0.17), (x * 0.95, y - 0.07, 0.0)]
        else: j = [(x, y, 1.42), (x * 0.95, y + 0.12, 0.7), (x * 0.95, y + 0.04, 0.17), (x * 0.95, y - 0.02, 0.0)]
        for k in range(3):
            E.hueso("pata_%s_%d" % (nom, k + 1), j[k], j[k + 1], "cuerpo" if k == 0 else "pata_%s_%d" % (nom, k))
    return E


CUELLO_CAM = [(0, -0.58, 1.64), (0, -0.82, 1.5), (0, -1.05, 1.44), (0, -1.25, 1.52), (0, -1.38, 1.7), (0, -1.43, 1.86)]
CUELLO_CAM_R = [(0.16, 0.26), (0.12, 0.2), (0.095, 0.15), (0.085, 0.125), (0.08, 0.105), (0.075, 0.095)]


def OJO_CAMELLO(s): return V((s * 0.064, -1.555, 1.915))


def cuerpo_camello(E):
    """El dromedario: tronco hondo con la joroba, el pecho y la callosidad del esternón, el cuello largo en U, la cabeza
    pequeña de hocico largo con el labio partido, orejas cortas y patas largas y finas con rodilleras y pies anchos."""
    A = Escultor()
    A.tubo([(0, y, z) for y, z, _, _ in CAMELLO_C], [(a, b) for _, _, a, b in CAMELLO_C], seg=22)
    A.elipsoide(*JOROBA)
    A.elipsoide((0, 0.08, 2.16), (0.15, 0.27, 0.13))
    A.elipsoide((0, -0.58, 1.42), (0.2, 0.19, 0.27))                         # pecho
    A.elipsoide((0, -0.3, 1.14), (0.12, 0.2, 0.08))                          # la callosidad del pecho
    A.elipsoide((0, 0.05, 1.22), (0.24, 0.46, 0.15))                         # vientre
    for s in (-1, 1):
        A.elipsoide((s * 0.18, -0.48, 1.5), (0.1, 0.15, 0.27), (-20, 0, 0))   # paletilla
        A.elipsoide((s * 0.17, 0.55, 1.5), (0.11, 0.22, 0.25), (10, 0, 0))   # cuarto trasero (enjuto)
    A.tubo(CUELLO_CAM, CUELLO_CAM_R, seg=18)
    A.elipsoide((0, -1.48, 1.9), (0.085, 0.11, 0.09))                        # cráneo
    for s in (-1, 1):
        A.elipsoide((s * 0.065, -1.52, 1.95), (0.035, 0.045, 0.028))           # arcos de los ojos
        A.elipsoide((s * 0.05, -1.56, 1.84), (0.04, 0.09, 0.06))               # carrillos
        A.tubo([(s * 0.06, -1.44, 1.97), (s * 0.075, -1.43, 2.02)], [(0.022, 0.018), (0.008, 0.008)], seg=8)     # orejas
    A.tubo([(0, -1.52, 1.89), (0, -1.68, 1.82), (0, -1.83, 1.75)], [(0.07, 0.07), (0.06, 0.066), (0.056, 0.062)], seg=14)
    for s in (-1, 1):
        A.elipsoide((s * 0.026, -1.86, 1.74), (0.032, 0.035, 0.04))            # el labio partido
    A.elipsoide((0, -1.82, 1.68), (0.042, 0.06, 0.026))                      # el belfo de abajo
    # la cara (2026-12-07): ojos grandes en su cuenca, bajo un párpado pesado; ollares en rendija; la boca
    for s in (-1, 1):
        o = OJO_CAMELLO(s)
        A.elipsoide(o + V((-s * 0.006, 0.004, 0.022)), (0.03, 0.042, 0.016), (12, 0, 0))     # el párpado de arriba, pesado
        A.elipsoide(o + V((-s * 0.004, 0.0, -0.018)), (0.024, 0.034, 0.011), (12, 0, 0))     # el de abajo
        A.hueco(o + V((s * 0.01, 0, 0)), (0.019, 0.024, 0.015), (12, 0, 0))                 # la cuenca del globo
        A.hueco(V((s * 0.032, -1.872, 1.775)), (0.006, 0.02, 0.013), (20, 0, s * 25))        # el ollar en rendija
        A.hueco(V((s * 0.04, -1.78, 1.705)), (0.022, 0.09, 0.0045), (-18, 0, 0))            # la comisura de la boca
    A.hueco(V((0, -1.885, 1.735)), (0.004, 0.012, 0.04))                                    # el labio partido
    A.proteger(V((0, -1.68, 1.84)), 0.3)
    for nom in ("DI", "DD", "TI", "TD"):
        cad = ["pata_%s_%d" % (nom, k) for k in (1, 2, 3)]
        j = [E.H(cad[0]), E.H(cad[1]), E.H(cad[2]), E.T(cad[2])]
        if nom[0] == "D":
            A.tubo([j[0] + V((0, 0, 0.05)), j[0].lerp(j[1], 0.35), j[0].lerp(j[1], 0.75), j[1]], [(0.09, 0.11), (0.07, 0.085), (0.05, 0.055), (0.045, 0.048)], seg=14)
            A.elipsoide(j[1] + V((0, -0.02, 0)), (0.05, 0.05, 0.06))          # la rodillera (callosidad)
        else:
            A.tubo([j[0] + V((0, 0, 0.05)), j[0].lerp(j[1], 0.35), j[0].lerp(j[1], 0.75), j[1]], [(0.11, 0.16), (0.08, 0.11), (0.055, 0.07), (0.045, 0.06)], seg=14)
            A.elipsoide(j[1] + V((0, 0.02, 0)), (0.045, 0.06, 0.06))
        A.tubo([j[1], j[1].lerp(j[2], 0.5), j[2]], [(0.035, 0.042), (0.03, 0.038), (0.034, 0.042)], seg=12)
        A.elipsoide(j[2], (0.04, 0.045, 0.045))
        A.tubo([j[2], j[2].lerp(j[3], 0.6) + V((0, 0, 0.03))], [(0.036, 0.04), (0.05, 0.06)], seg=12)
        A.elipsoide(V((j[3].x, j[3].y - 0.02, 0.035)), (0.085, 0.11, 0.04))     # el pie ancho y blando
        for t in (-1, 1):
            A.elipsoide(V((j[3].x + t * 0.035, j[3].y - 0.11, 0.03)), (0.035, 0.04, 0.03))   # los dos dedos
    return A


def colores_camello(pelo, oscuro, claro):
    def c(p):
        for s_ in (-1, 1):
            if (V(p) - V((s_ * 0.032, -1.872, 1.775))).length < 0.014: return ("Liso", (0.08, 0.06, 0.05))   # el ollar
            if (V(p) - OJO_CAMELLO(s_)).length < 0.03: return ("Pelaje", mul(oscuro, 0.6))                 # los párpados
        if p.y < -1.8: return ("Pelaje", mul(oscuro, 0.75))
        if p.z < 0.07: return ("Liso", (0.32, 0.27, 0.22))
        if p.z < 1.25 and abs(p.x) < 0.12 and -0.45 < p.y < -0.15: return ("Pelaje", mul(oscuro, 0.8))     # la callosidad del pecho
        for nom_z in (0.74, 0.7):
            if abs(p.z - nom_z) < 0.05 and abs(abs(p.x) - 0.18) < 0.07: return ("Pelaje", mul(oscuro, 0.85))
        if p.z > 2.05: return ("Pelaje", oscuro)
        if p.z < 1.3 and abs(p.x) < 0.2 and -0.35 < p.y < 0.45: return ("Pelaje", claro)
        return ("Pelaje", pelo)
    return c


def gualdrapa(m, y0, y1, extra, mat, borde=None, n=8, seg=14, ang=78, borlas=None):
    """La manta sobre la joroba y el lomo, cayendo por los costados (ceñida al tronco y a la joroba), con borlas."""
    jc, jr = V(JOROBA[0]), V(JOROBA[1])
    def sup(y, a):
        zc, rl, rv = seccion(CAMELLO_C, y)
        o = V((0, y, zc)); d = V((math.sin(a), 0, math.cos(a)))
        best = math.hypot(math.sin(a) * rl, math.cos(a) * rv)
        oo = V(((o.x - jc.x) / jr.x, (o.y - jc.y) / jr.y, (o.z - jc.z) / jr.z)); dd = V((d.x / jr.x, d.y / jr.y, d.z / jr.z))
        A_ = dd.dot(dd); B_ = 2 * oo.dot(dd); C_ = oo.dot(oo) - 1
        disc = B_ * B_ - 4 * A_ * C_
        if disc > 0: best = max(best, (-B_ + math.sqrt(disc)) / (2 * A_))
        return o + d * (best + extra)
    filas = [[sup(y0 + (y1 - y0) * i / n, math.radians(-ang + 2 * ang * j / seg)) for j in range(seg + 1)] for i in range(n + 1)]
    m.nueva()
    for i in range(n):
        for j in range(seg):
            q = [filas[i][j], filas[i][j + 1], filas[i + 1][j + 1], filas[i + 1][j]]
            col = mat(i, j) if callable(mat) else mat
            m.cara(q, col, suave=True); m.cara(list(reversed(q)), col, suave=True)
    if borde:
        for j in (0, seg):
            for i in range(n): m.barra(filas[i][j], filas[i + 1][j], 0.035, borde, seg=4)
    if borlas:
        for j in (0, seg):
            for i in range(n + 1):
                b = filas[i][j]
                m.barra(b, b - V((0, 0, 0.1)), 0.012, borlas[i % len(borlas)], seg=4)
                m.esfera(b.x, b.y, b.z - 0.13, 0.035, borlas[i % len(borlas)], seg=6, anillos=4, sz=1.4)
    return filas


def m_jineteCamello(m, E, C):
    """El camello de los jinetes de Ashmar: dromedario color arena con la joroba más oscura, la gualdrapa de rayas añil y
    roja con borlas sobre la joroba, la silla de armazón de madera encima, collar de cuero con campanillas de bronce, la
    cabezada con borlas y el ronzal."""
    pelo, oscuro, claro = (0.74, 0.58, 0.38), (0.56, 0.42, 0.26), (0.84, 0.72, 0.54)
    A = cuerpo_camello(E)
    rad = {"cuerpo": 0.42, "cuello": 0.14, "cabeza": 0.1, "cola": 0.05, "pata_": 0.07}
    w = peso_envolvente(E, rad, [n for n in E.b if n != "raiz"])
    with m.peso("auto", w):
        escultura(m, A, colores_camello(pelo, oscuro, claro), 0.009, 16000, 7, "camello")
        if DETALLE:          # el pelo largo de la joroba y de debajo del cuello
            rr = m.rng
            for i in range(30):
                t = rr.uniform(0.05, 0.75); k = min(int(t * 5), 4); u = t * 5 - k
                c = V(CUELLO_CAM[k]).lerp(V(CUELLO_CAM[k + 1]), u)
                r = CUELLO_CAM_R[k][1]
                b = c - V((rr.uniform(-0.04, 0.04), 0, r * 0.9))
                m.loft([b, b + V((0, 0.02, -0.06)), b + V((0, 0.04, -0.12))], [(0.025, 0.008), (0.02, 0.006), (0.004, 0.003)], ("Pelaje", mul(oscuro, rr.uniform(0.85, 1.1))), seg=5)
    with m.peso("rigido", "cabeza"):
        for s in (-1, 1):
            o = OJO_CAMELLO(s)       # el ojo, grande y oscuro, en su cuenca (los ollares ya van hundidos en la piel)
            m.esfera(o.x + s * 0.001, o.y, o.z, 0.0175, ("Liso", (0.05, 0.035, 0.03)), seg=16, anillos=10)
        c = cuero((0.42, 0.2, 0.1))
        for s in (-1, 1):
            m.barra(V((s * 0.085, -1.47, 1.95)), V((s * 0.06, -1.78, 1.76)), 0.014, c, seg=4)
        m.barra(V((-0.09, -1.46, 1.96)), V((0.09, -1.46, 1.96)), 0.014, c, seg=4)
        m.barra(V((-0.068, -1.74, 1.79)), V((0.068, -1.74, 1.79)), 0.014, c, seg=4)
        for s, col in ((-1, (0.7, 0.1, 0.08)), (1, (0.16, 0.2, 0.42))):
            m.barra(V((s * 0.09, -1.58, 1.88)), V((s * 0.1, -1.58, 1.76)), 0.01, ("Tela", col), seg=4)
            m.esfera(s * 0.1, -1.58, 1.74, 0.025, ("Tela", col), seg=6, anillos=4, sz=1.3)
    with m.peso("cadena", ["cuello", "cabeza"]):
        m.barra(V((0, -1.82, 1.74)), V((0.12, -1.3, 1.6)), 0.012, ("Paja", (0.7, 0.6, 0.42)), seg=4)
        m.barra(V((0.12, -1.3, 1.6)), V((0.16, -0.5, 2.0)), 0.012, ("Paja", (0.7, 0.6, 0.42)), seg=4)
    with m.peso("cadena", ["cuerpo", "cuello"]):           # el collar con campanillas
        with m.en(0, -0.8, 1.5, rx=-55, esc=(1, 0.78, 1)):
            m.torno(0, 0, [(0.165, -0.03), (0.175, 0.0), (0.165, 0.03)], cuero((0.42, 0.2, 0.1)), seg=16, abajo=False)
        for k in range(5):
            a = math.radians(-60 + 30 * k)
            b = V((math.sin(a) * 0.15, -0.8 - math.cos(a) * 0.1 - 0.02, 1.44 - 0.07 * math.cos(a)))
            m.barra(b, b - V((0, 0, 0.05)), 0.006, ("Cuero", (0.3, 0.16, 0.08)), seg=4)
            m.cono(b.x, b.y, b.z - 0.1, 0.024, 0.05, ("Bronce", (0.6, 0.4, 0.18)), seg=8)
    with m.peso("cadena", ["cuerpo", "cola"]):
        m.loft([(0, 0.87, 1.56), (0, 0.92, 1.35), (0, 0.95, 1.15), (0, 0.97, 1.02)], [(0.03, 0.035), (0.028, 0.03), (0.025, 0.025), (0.04, 0.03)], ("Pelaje", oscuro), seg=8)
    anil, rojo, crudo = (0.16, 0.2, 0.42), (0.62, 0.12, 0.08), (0.86, 0.8, 0.66)
    with m.peso("cuerpo", None):
        gualdrapa(m, -0.5, 0.55, 0.02, lambda i, j: tela(anil if (j // 2) % 3 == 0 else rojo if (j // 2) % 3 == 1 else crudo),
                  borde=tela((0.85, 0.66, 0.25)), borlas=[tela(rojo), tela(anil), tela((0.85, 0.66, 0.25))])
        top = JOROBA[0][2] + JOROBA[1][2] + 0.03
        for yy in (-0.28, 0.28):            # el armazón de la silla: dos arcos de madera sobre la joroba
            pts = [V((s * 0.3 * math.sin(a), yy, top - 0.42 + 0.48 * math.cos(a))) for s in (1,) for a in [math.radians(-80 + 160 * k / 8) for k in range(9)]]
            for p0, p1 in zip(pts, pts[1:]): m.barra(p0, p1, 0.06, ("Madera", (0.42, 0.28, 0.16)), seg=5)
            m.esfera(0, yy, top + 0.1, 0.05, ("Bronce", (0.78, 0.55, 0.28)), seg=8, anillos=4)
        for s in (-1, 1):
            m.barra(V((s * 0.22, -0.28, top - 0.1)), V((s * 0.22, 0.28, top - 0.1)), 0.05, ("Madera", (0.42, 0.28, 0.16)), seg=5)
        m.caja(0, 0, top - 0.04, 0.4, 0.5, 0.08, tela(rojo), r=0.85)
    return {"Silla": (0, 0.0, top + 0.06)}


# ── los carros de guerra: dos caballos en un mismo esqueleto, el carro y sus ruedas ──

CABALLOS_X = 0.44         # cada caballo, a este lado del timón


def esqueleto_carro(eje_y, radio, ancho_eje):
    def f():
        E = esqueleto_caballo()
        for nom, s in (("rueda_I", 1), ("rueda_D", -1)):
            E.hueso(nom, (s * ancho_eje, eje_y, radio), (s * (ancho_eje + 0.2), eje_y, radio), "raiz")
        return E
    return f


def rueda(m, c, r, rayos, llanta, madera_, cubo, g=0.07, ancho=0.08):
    """Una rueda de radios: la llanta (con su aro de hierro o de cuero), los radios y el cubo, de cara al eje x."""
    x, y, z = c
    with m.en(x, y, z, ry=90):
        m.torno(0, 0, [(r - g, -ancho / 2), (r, -ancho / 2), (r, ancho / 2), (r - g, ancho / 2), (r - g, -ancho / 2)], madera_, 28, abajo=False)
        m.torno(0, 0, [(r, -ancho / 2 - 0.005), (r + 0.014, -ancho / 2), (r + 0.014, ancho / 2), (r, ancho / 2 + 0.005), (r, -ancho / 2 - 0.005)], llanta, 28, abajo=False)
        for k in range(rayos):
            a = 2 * math.pi * (k + 0.5) / rayos
            m.barra(V((0, 0, 0)), V((math.cos(a) * (r - g * 0.6), math.sin(a) * (r - g * 0.6), 0)), 0.022, madera_, seg=5)
        m.cil(0, 0, -0.13, 0.065, 0.26, cubo, seg=12)
        m.cil(0, 0, -0.16, 0.035, 0.32, cubo, seg=8)


def tiro(m, E, cuero_c, adorno, yugo_mat, timon_y1, timon_z1):
    """El yugo sobre la cruz de los dos caballos, el timón hasta el carro, las colleras, los petrales y las riendas."""
    c = cuero(mul(cuero_c, 0.8))
    with m.peso("cuerpo", None):
        y0, z0 = -0.44, 1.5
        m.barra(V((-CABALLOS_X - 0.28, y0, z0)), V((CABALLOS_X + 0.28, y0, z0)), 0.06, yugo_mat, seg=6)
        for s in (-1, 1):
            for t in (-1, 1):                       # las horquillas del yugo, a los lados del cuello de cada caballo
                m.barra(V((s * CABALLOS_X + t * 0.15, y0, z0)), V((s * CABALLOS_X + t * 0.17, y0 - 0.05, z0 - 0.32)), 0.035, yugo_mat, seg=5)
            m.esfera(s * CABALLOS_X, y0, z0 + 0.07, 0.04, adorno, seg=8, anillos=4)
            with m.en(s * CABALLOS_X, -0.66, 1.18, rx=-30):          # el petral
                m.torno(0, 0, [(0.26, -0.025), (0.265, 0.0), (0.26, 0.025)], c, seg=16, abajo=False, arco=(200, 340))
        m.barra(V((0, y0 - 0.3, z0 - 0.1)), V((0, timon_y1, timon_z1)), 0.06, yugo_mat, seg=6)   # el timón
    with m.peso("rigido", "raiz"):
        for s in (-1, 1):
            for t in (-1, 1):
                m.barra(V((s * CABALLOS_X + t * 0.08, -0.9, 1.55)), V((t * 0.2, timon_y1 + 0.15, timon_z1 + 0.45)), 0.008, c, seg=4)


def caja_celta(m, y0, y1, ancho, piso, verde, rojo, mimbre):
    """La caja del carro celta: el piso de tablas con la manta, los dos arcos dobles de los costados (de madera curvada con
    el mimbre trenzado) y el pretil delantero bajo."""
    with m.peso("rigido", "raiz"):
        m.caja(0, (y0 + y1) / 2, piso, ancho, y1 - y0, 0.06, madera((0.5, 0.34, 0.2)))
        m.caja(0, (y0 + y1) / 2, piso + 0.035, ancho * 0.9, (y1 - y0) * 0.86, 0.015, tela(rojo))
        for k in range(5):                                       # el cuadro de la manta
            m.caja(0, y0 + (y1 - y0) * (0.15 + 0.17 * k), piso + 0.045, ancho * 0.9, 0.04, 0.006, tela(verde))
        for s in (-1, 1):
            for arco_, h in ((0.0, 0.62), (0.12, 0.48)):        # los arcos dobles
                pts = [V((s * ancho / 2, y0 + arco_ + (y1 - y0 - 2 * arco_) * t, piso + h * math.sin(math.pi * t))) for t in [k / 12 for k in range(13)]]
                for a_, b_ in zip(pts, pts[1:]): m.barra(a_, b_, 0.035, madera((0.45, 0.3, 0.18)), seg=5)
            pts = [V((s * ancho / 2, y0 + (y1 - y0) * t, piso + 0.55 * math.sin(math.pi * t))) for t in [k / 12 for k in range(13)]]
            for k in range(1, 12):                               # el mimbre entre los arcos
                b_ = pts[k]
                m.barra(V((b_.x, b_.y, piso + 0.04)), b_, 0.012, ("Paja", mimbre), seg=4)
            m.barra(V((s * ancho / 2, y0 + 0.02, piso)), V((s * ancho / 2, y1 - 0.02, piso)), 0.04, madera((0.45, 0.3, 0.18)), seg=5)
        # el pretil delantero: bajo, de mimbre trenzado entre varas, con el pasamanos de madera y sus remates de bronce
        for k in range(13):
            x = -ancho / 2 + ancho * k / 12
            m.barra(V((x, y0 + 0.02, piso + 0.03)), V((x, y0 + 0.02, piso + 0.34)), 0.011, madera((0.45, 0.3, 0.18)), seg=4)
        for j in range(5):
            z = piso + 0.07 + 0.06 * j
            for k in range(12):
                x0, x1 = -ancho / 2 + ancho * k / 12, -ancho / 2 + ancho * (k + 1) / 12
                d_ = 0.012 if (k + j) % 2 else -0.012
                m.barra(V((x0, y0 + 0.02 + d_, z)), V((x1, y0 + 0.02 - d_, z)), 0.013, ("Paja", mimbre), seg=4)
        m.barra(V((-ancho / 2, y0 + 0.02, piso + 0.36)), V((ancho / 2, y0 + 0.02, piso + 0.36)), 0.03, madera((0.45, 0.3, 0.18)), seg=6)
        for s in (-1, 1): m.esfera(s * ancho / 2, y0 + 0.02, piso + 0.36, 0.045, BRONCE, seg=8, anillos=4)


def m_carro(m, E, C):
    """Carro de guerra de los clanes del sur (Avalorn): dos caballos (castaño y bayo) con bridas de bronce esmaltado en
    rojo, el yugo con anillas de bronce, el timón, la caja de arcos dobles con mimbre trenzado y la manta a cuadros, y dos
    ruedas de doce radios con aro de hierro, el eje en medio de la caja."""
    verde, rojo = hx(C["c1"]), hx(C["c2"])
    for x, pelo, crin, calzas in ((CABALLOS_X, (0.42, 0.25, 0.13), (0.12, 0.08, 0.06), (0.85, 0.82, 0.78)),
                                  (-CABALLOS_X, (0.66, 0.5, 0.3), (0.16, 0.12, 0.08), None)):
        with m.desplazado((x, 0, 0)):
            caballo(m, E, pelo, crin, calzas=calzas, puntas=(0.1, 0.08, 0.07))
            bridas(m, (0.36, 0.22, 0.12), adorno=tela(rojo))
    y0, y1, piso, R_, X_ = 1.45, 2.15, 0.62, 0.48, 0.72
    tiro(m, E, (0.36, 0.22, 0.12), BRONCE, madera((0.5, 0.34, 0.2)), y0 + 0.05, piso + 0.05)
    caja_celta(m, y0, y1, 1.0, piso, verde, rojo, (0.62, 0.5, 0.3))
    with m.peso("rigido", "raiz"):
        m.barra(V((-X_, 1.8, R_)), V((X_, 1.8, R_)), 0.05, madera((0.45, 0.3, 0.18)), seg=6)   # el eje
        for s in (-1, 1): m.barra(V((s * 0.3, 1.8, R_)), V((s * 0.3, 1.8, piso)), 0.05, madera((0.45, 0.3, 0.18)), seg=5)
    for nom, s in (("rueda_I", 1), ("rueda_D", -1)):
        with m.peso("rigido", nom):
            rueda(m, (s * X_, 1.8, R_), R_, 12, metal((0.4, 0.4, 0.42)), madera((0.5, 0.34, 0.2)), BRONCE)
    return {"Silla": (0, 1.8, piso + 0.98), "Pies": (0, 0.42, 0)}


def caja_egipcia(m, y0, y1, ancho, piso, rojo, oro, cuero_c):
    """La caja del carro de Nekhar: el piso de correas trenzadas, los costados en D de madera forrada de cuero rojo con
    la orla y las rosetas de oro, el pasamanos y la aljaba y la funda del arco cruzadas en el costado."""
    with m.peso("rigido", "raiz"):
        m.caja(0, (y0 + y1) / 2, piso, ancho, y1 - y0, 0.05, cuero(cuero_c))
        for s in (-1, 1):
            filas = []
            for i in range(9):
                t = i / 8; y = y0 + (y1 - y0) * t
                h = 0.7 * (1 - t ** 2.2) ** 0.5 if t < 1 else 0.0
                filas.append((V((s * ancho / 2, y, piso)), V((s * ancho / 2, y, piso + max(0.02, h)))))
            m.nueva()
            for (a0, a1), (b0, b1) in zip(filas, filas[1:]):
                q = [a0, b0, b1, a1]
                m.cara(q, ("Cuero", rojo))
                m.cara([v - V((s * 0.014, 0, 0)) for v in reversed(q)], ("Cuero", mul(rojo, 0.8)))   # el forro, un dedo adentro
            for (a0, a1), (b0, b1) in zip(filas, filas[1:]): m.barra(a1, b1, 0.03, oro, seg=5)
            for k in range(3):
                c = filas[1 + 2 * k][0].lerp(filas[1 + 2 * k][1], 0.5)
                m.esfera(c.x + s * 0.012, c.y, c.z, 0.04, oro, seg=8, anillos=4, sz=0.4)
        # el frente: un antepecho bajo de cuero con su orla y su roseta, y el pasamanos de oro encima, sobre dos montantes
        m.caja(0, y0 + 0.015, piso + 0.22, ancho, 0.025, 0.42, ("Cuero", rojo))
        m.barra(V((-ancho / 2, y0, piso + 0.43)), V((ancho / 2, y0, piso + 0.43)), 0.025, oro, seg=5)
        m.esfera(0, y0 - 0.005, piso + 0.24, 0.07, oro, seg=10, anillos=4, sz=0.35)
        for s in (-1, 1): m.barra(V((s * ancho * 0.36, y0, piso + 0.43)), V((s * ancho * 0.4, y0 + 0.04, piso + 0.74)), 0.022, oro, seg=5)
        m.barra(V((-ancho * 0.42, y0 + 0.04, piso + 0.74)), V((ancho * 0.42, y0 + 0.04, piso + 0.74)), 0.028, oro, seg=6)
        # la aljaba y la funda del arco, cruzadas en el costado derecho (−x)
        m.barra(V((-ancho / 2 - 0.06, y0 + 0.05, piso + 0.15)), V((-ancho / 2 - 0.06, y0 + 0.55, piso + 0.75)), 0.07, ("Cuero", mul(rojo, 0.7)), seg=6)
        m.barra(V((-ancho / 2 - 0.1, y0 + 0.5, piso + 0.12)), V((-ancho / 2 - 0.1, y0 + 0.05, piso + 0.78)), 0.05, ("Cuero", (0.62, 0.5, 0.3)), seg=6)
        for k in range(5):
            m.barra(V((-ancho / 2 - 0.06, y0 + 0.55, piso + 0.75)), V((-ancho / 2 - 0.06 + (k - 2) * 0.012, y0 + 0.6, piso + 0.88)), 0.01, ("Liso", (0.9, 0.88, 0.8)), seg=4)


def penacho(m, base, alto, cols):
    """El penacho de plumas de avestruz sobre la cabeza del caballo: un mazo de plumas que se abre y se curva."""
    b = V(base)
    for k, col in enumerate(cols):
        a = 2 * math.pi * k / len(cols)
        d = V((math.cos(a) * 0.05, -0.02 + math.sin(a) * 0.04, 1.0))
        pts = [b + d * alto * t + V((0, 0.12 * t * t, 0)) for t in (0, 0.33, 0.66, 1.0)]
        m.loft(pts, [(0.012, 0.012), (0.03, 0.01), (0.04, 0.008), (0.012, 0.004)], ("Tela", col), seg=6)


def m_carroNekhar(m, E, C):
    """Carro de Nekhar: dos caballos tordos con mantas de franjas y oro, penachos de plumas rojas y azules sobre la cabeza
    y bridas doradas; la caja ligera en D forrada de cuero rojo con rosetas de oro, la aljaba y la funda del arco en el
    costado, y las ruedas de seis radios con el eje atrás, debajo del borde trasero de la caja."""
    azul, lino = hx(C["c2"]), hx(C["c1"])
    rojo, oro = (0.66, 0.14, 0.1), ORO
    for x, pelo in ((CABALLOS_X, (0.86, 0.84, 0.8)), (-CABALLOS_X, (0.74, 0.72, 0.7))):
        with m.desplazado((x, 0, 0)):
            caballo(m, E, pelo, (0.4, 0.38, 0.36), puntas=(0.3, 0.29, 0.28))
            bridas(m, (0.5, 0.2, 0.12), adorno=None)
            with m.peso("cuerpo", None):          # la manta de franjas
                manto(m, CUERPO_C, -0.5, 0.55, 75, 0.012, ("Tela", azul), borde=oro, n=8, seg=12)
            with m.peso("rigido", "cabeza"):
                penacho(m, (0, -0.99, 1.95), 0.42, [rojo, azul, rojo, (0.92, 0.88, 0.8), azul, rojo])
                m.cil(0, -0.99, 1.92, 0.035, 0.05, oro, seg=8)
    y0, y1, piso, R_, X_ = 1.35, 1.95, 0.55, 0.46, 0.7
    tiro(m, E, (0.5, 0.2, 0.12), oro, madera((0.55, 0.38, 0.22)), y0 + 0.05, piso + 0.1)
    caja_egipcia(m, y0, y1, 0.95, piso, rojo, oro, (0.45, 0.3, 0.16))
    with m.peso("rigido", "raiz"):
        m.barra(V((-X_, y1 - 0.02, R_)), V((X_, y1 - 0.02, R_)), 0.045, madera((0.55, 0.38, 0.22)), seg=6)
        for s in (-1, 1): m.barra(V((s * 0.3, y1 - 0.02, R_)), V((s * 0.3, y1 - 0.08, piso)), 0.045, madera((0.55, 0.38, 0.22)), seg=5)
    for nom, s in (("rueda_I", 1), ("rueda_D", -1)):
        with m.peso("rigido", nom):
            rueda(m, (s * X_, y1 - 0.02, R_), R_, 6, cuero((0.4, 0.26, 0.14)), madera((0.6, 0.42, 0.24)), oro, g=0.06)
    return {"Silla": (0, 1.68, piso + 0.98), "Pies": (0, 0.35, 0)}


MONTURAS = {"halcon": ("imperio", esqueleto_caballo, m_halcon), "arqueroCaballo": ("zahar", esqueleto_caballo, m_arqueroCaballo), "jineteCamello": ("zahar", esqueleto_camello, m_jineteCamello), "carro": ("avalorn", esqueleto_carro(1.8, 0.48, 0.72), m_carro), "carroNekhar": ("nekhar", esqueleto_carro(1.93, 0.46, 0.7), m_carroNekhar),
            "catafracto": ("zahar", esqueleto_caballo, m_catafracto), "elefante": ("zahar", esqueleto_elefante, m_elefante),
            # las criaturas de cuatro patas (sin jinete; el centauro lleva el torso de hombre en la «silla»)
            "manticora": ("zahar", lambda: esqueleto_felino([(0, 0.6, 1.02), (0, 0.84, 1.12), (0, 1.0, 1.38), (0, 1.0, 1.68), (0, 0.84, 1.9), (0, 0.6, 2.0)]), m_manticora),
            "esfinge": ("nekhar", lambda: esqueleto_felino([(0, 0.6, 1.0), (0, 0.78, 0.86), (0, 0.88, 0.62), (0, 0.92, 0.4), (0, 1.0, 0.24)], mandibula=False, humano=True), m_esfinge),
            "cocodrilo": ("nekhar", lambda: esqueleto_reptil(COLA_COCO), m_cocodrilo),
            "makara": ("zahar", lambda: esqueleto_reptil(COLA_MAKARA, traseras=False), m_makara),
            "eachUisge": ("avalorn", esqueleto_caballo, m_eachUisge), "nokk": ("nordmark", esqueleto_caballo, m_nokk),
            "centauro": ("avalorn", esqueleto_caballo, m_centauro),
            "escarabajo": ("nekhar", esqueleto_escarabajo, m_escarabajo),
            "leviatan": ("imperio", lambda: esqueleto_serpiente(0.3), m_leviatan),
            "serpienteLago": ("avalorn", lambda: esqueleto_serpiente(0.3), m_serpienteLago),
            "azhdaha": ("zahar", lambda: esqueleto_serpiente(0.28), m_azhdaha),
            "serpienteAbismo": ("nekhar", lambda: esqueleto_serpiente(0.32), m_serpienteAbismo),
            "kraken": ("nordmark", esqueleto_kraken, m_kraken)}


def peso_cuerpo_de(E):
    """El tronco: al cuerpo; por delante se mezcla con el cuello, por detrás con la cola, y junto a las patas, con su hueso de
    arriba (las paletillas y los cuartos traseros acompañan un poco a la pata)."""
    patas = [n for n in E.b if n.startswith("pata_") and n.endswith("_1")]
    def w(p):
        r = {"cuerpo": 1.0}
        yc = E.H("cuello").y
        k = 0.6 * S(yc + 0.2, yc - 0.1, p.y) if p.z > E.H("cuerpo").z - 0.1 else 0
        if k > 0: r["cuello"] = k; r["cuerpo"] -= k
        for n in patas:
            a = E.H(n)
            d = math.hypot((p.x - a.x) * 1.4, p.y - a.y)
            if p.z < a.z + 0.15 and d < 0.35:
                k = 0.45 * S(0.35, 0.1, d) * S(a.z + 0.15, a.z - 0.25, p.z)
                if k > 0: r[n] = k; r["cuerpo"] -= k
        return r
    return w


# ───────────────────────── render de comprobación (como en blender_tropas) ─────────────────────────

BR = {}
def mat_render(i):
    if i in BR: return BR[i]
    nombre = next(k for k, v in MATERIALES.items() if v[0] == i)
    mt = bpy.data.materials.new("R_" + nombre); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    arch = [f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png") and not f.endswith("_n.png")]
    im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(TEX, arch[0])); im.image.alpha_mode = "CHANNEL_PACKED"
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"; L(uv.outputs[0], im.inputs[0])
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.96; mr.inputs[4].default_value = 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    if nombre in ("Oro", "Metal", "Bronce", "Malla", "Escamas"): b.inputs["Metallic"].default_value = 0.5
    BR[i] = mt
    return mt


def vestir(ob):
    me = ob.data; usados = {}
    idx = me.uv_layers["Textura"].data
    for p in me.polygons:
        i = int(round(idx[p.loop_start].uv[0]))
        if i not in usados: usados[i] = len(usados); me.materials.append(mat_render(i))
        p.material_index = usados[i]


def preparar_render():
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"; esc.cycles.samples = 12; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 3
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.color = (0.62, 0.7, 0.82)
    sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.4
    so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    esc.view_settings.view_transform = "Standard"
    gm = bpy.data.meshes.new("Suelo"); gm.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    go = bpy.data.objects.new("Suelo", gm); esc.collection.objects.link(go)
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"
    cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam
    esc.render.resolution_x = 520; esc.render.resolution_y = 420
    return cam


def foto(cam, ruta, desde, centro, escala):
    d = V(desde).normalized(); cam.data.ortho_scale = escala
    cam.location = V(centro) + d * 12; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = ruta; bpy.ops.render.render(write_still=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
cam = preparar_render() if RENDERS else None
if RENDERS: os.makedirs(RENDERS, exist_ok=True)
os.makedirs(SALIDA, exist_ok=True)
for i, (mid, (civ, fesq, fn)) in enumerate(MONTURAS.items()):
    if SOLO and mid not in SOLO: continue
    c = CIVS[civ]; C = {"c1": c["colorTropa"], "c2": c["colorTropa2"]}
    E = fesq(); ESQ = E.crear()
    m = Figura(i * 7 + 3)
    sitios = fn(m, E, C)
    ob = malla(m, E, ESQ, mid + "_Cuerpo", peso_cuerpo_de(E))
    mk = []
    alto = max(v.co.z for v in ob.data.vertices)
    for nombre, pos in list(sitios.items()) + [(n_, p_) for n_, p_ in (("Pies", (0, 0, 0)), ("Frente", (0, -1.0, 0))) if n_ not in sitios]:
        e = bpy.data.objects.new(nombre, None); e.location = pos; bpy.context.scene.collection.objects.link(e); mk.append(e)
    if DETALLE: DF.hornear([ob], mid, SALIDA, tam=TAM, cara=None, semilla=i + 31, muestras=12)
    log(mid, "triángulos", sum(len(p.vertices) - 2 for p in ob.data.polygons), "alto %.2f" % alto)
    for o in bpy.context.view_layer.objects:
        if o: o.select_set(False)
    for o in [ob, ESQ] + mk: o.select_set(True)
    bpy.context.view_layer.objects.active = ESQ
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, mid + ".fbx"), use_selection=True, object_types={"MESH", "EMPTY", "ARMATURE"},
                             use_mesh_modifiers=False, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=False,
                             use_armature_deform_only=False, bake_anim=False, primary_bone_axis="Y", secondary_bone_axis="X",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", colors_type="LINEAR", add_leaf_bones=False)
    if RENDERS:
        if not DETALLE: vestir(ob)
        ys = [v.co.y for v in ob.data.vertices]
        largo = max(ys) - min(ys)
        cen = (0, (max(ys) + min(ys)) / 2, alto * 0.5)
        esc_ = max(alto * 1.9, largo * 1.15)
        foto(cam, os.path.join(RENDERS, mid + "_a.png"), (-1, -0.7, 0.35), cen, esc_)
        foto(cam, os.path.join(RENDERS, mid + "_b.png"), (1, 0.9, 0.4), cen, esc_)
        zs = [v.co.z for v in ob.data.vertices if v.co.y < min(ys) + 0.9]      # de cerca, la cabeza
        foto(cam, os.path.join(RENDERS, mid + "_c.png"), (-1, -1.1, 0.3), (0, min(ys) + 0.45, (max(zs) + min(zs)) / 2), max(1.0, (max(zs) - min(zs)) * 1.5))
        if "cabeza" in E.b:      # la cara, muy de cerca (ojos, ollares, boca)
            hc = E.H("cabeza").lerp(E.T("cabeza"), 0.5)
            foto(cam, os.path.join(RENDERS, mid + "_d.png"), (-1, -1.25, 0.25), hc, 0.75 if alto < 3 else 1.3)
    for o in [ob, ESQ] + mk: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.update()
log("fin")
