# -*- coding: utf-8 -*-
"""
Centro de Varenna, la Ciudad del Sol (capital del Imperio), modelado por código en Blender.

    blender --background --python Herramientas/blender_varenna.py -- <salida.fbx> <carpeta_renders> [<archivo.blend>]

Canon usado (Biblia v5.11 y manuscrito): ciudad de mármol blanco y tejados rojos que sube en terrazas hacia las
colinas, coronada por cúpulas y columnatas; el palacio imperial (desde sus terrazas se ve el Mar Interior), la Curia,
el Foro, la Vía Imperial que lleva a la Puerta del Norte y a la del Sur, el Coliseo (Anfiteatro Máximo) con sus ludus,
los archivos de las guerras, el templo de Nymera (pequeño, antiguo, de piedra blanca y sin techo en la nave, con la
estatua de la diosa de rostro velado y las manos tendidas hacia arriba) y las villas de las grandes casas.
Emblema de la casa reinante: el sol dorado; las legiones visten negro y oro.
Lo que no dice el canon (dónde está cada cosa, la Columna del Sol, el acueducto, los tamaños) es propuesta.

Ejes: X al este, Y al norte, Z arriba; 1 unidad = 1 metro.
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA_FBX = argv[0] if len(argv) > 0 else None
RENDERS = argv[1] if len(argv) > 1 else None
BLEND = argv[2] if len(argv) > 2 else None
random.seed(7)

# ───────────────────────── escena limpia ─────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
escena = bpy.context.scene

# ───────────────────────── materiales ─────────────────────────
def material(nombre, color, rugosidad=0.6, metal=0.0, emision=None):
    m = bpy.data.materials.new("Varenna_" + nombre)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rugosidad
    b.inputs["Metallic"].default_value = metal
    if emision:
        b.inputs["Emission Color"].default_value = (*emision, 1)
        b.inputs["Emission Strength"].default_value = 2.0
    m.diffuse_color = (*color, 1)
    return m

MAT = {
    "Marmol":     material("Marmol", (0.86, 0.84, 0.80), 0.35),
    "Marmol2":    material("Marmol2", (0.74, 0.72, 0.68), 0.45),
    "MarmolViejo":material("MarmolViejo", (0.70, 0.68, 0.62), 0.7),
    "Estuco":     material("Estuco", (0.83, 0.76, 0.64), 0.8),
    "Ocre":       material("Ocre", (0.78, 0.60, 0.40), 0.8),
    "Teja":       material("Teja", (0.58, 0.22, 0.12), 0.7),
    "Teja2":      material("Teja2", (0.66, 0.30, 0.16), 0.7),
    "Oro":        material("Oro", (0.95, 0.70, 0.22), 0.25, 1.0),
    "Bronce":     material("Bronce", (0.45, 0.30, 0.15), 0.35, 1.0),
    "Negro":      material("Negro", (0.04, 0.04, 0.045), 0.6),
    "Losas":      material("Losas", (0.72, 0.68, 0.60), 0.8),
    "Calzada":    material("Calzada", (0.55, 0.52, 0.48), 0.9),
    "Suelo":      material("Suelo", (0.60, 0.55, 0.44), 0.95),
    "Hierba":     material("Hierba", (0.30, 0.42, 0.16), 0.95),
    "Prado":      material("Prado", (0.38, 0.48, 0.20), 0.95),
    "Cipres":     material("Cipres", (0.10, 0.20, 0.08), 0.9),
    "Pino":       material("Pino", (0.18, 0.30, 0.12), 0.9),
    "Tronco":     material("Tronco", (0.30, 0.20, 0.12), 0.9),
    "Arena":      material("Arena", (0.82, 0.70, 0.50), 0.95),
    "Agua":       material("Agua", (0.12, 0.32, 0.42), 0.1),
    "Madera":     material("Madera", (0.36, 0.24, 0.14), 0.8),
    "Tela":       material("Tela", (0.62, 0.12, 0.10), 0.9),
    "Tela2":      material("Tela2", (0.85, 0.66, 0.30), 0.9),
}
NOMBRES = list(MAT.keys())

# ───────────────────────── constructor de mallas ─────────────────────────
class Malla:
    """Junta muchas piezas en una sola malla (rápido) con un material por cara."""
    def __init__(self, nombre):
        self.nombre = nombre
        self.v, self.f, self.m, self.suave = [], [], [], []

    def cara(self, idx, mat, suave=False):
        self.f.append(idx); self.m.append(NOMBRES.index(mat)); self.suave.append(suave)

    def punto(self, p):
        self.v.append(tuple(p)); return len(self.v) - 1

    def caja(self, c, s, mat, rot=0.0, techo=None):
        """Caja centrada en c (x, y, base z) de tamaño s (ancho, fondo, alto)."""
        cx, cy, z0 = c; hx, hy, h = s[0] / 2, s[1] / 2, s[2]
        co, si = math.cos(rot), math.sin(rot)
        def P(x, y, z): return self.punto((cx + x * co - y * si, cy + x * si + y * co, z0 + z))
        b = [P(-hx, -hy, 0), P(hx, -hy, 0), P(hx, hy, 0), P(-hx, hy, 0)]
        t = [P(-hx, -hy, h), P(hx, -hy, h), P(hx, hy, h), P(-hx, hy, h)]
        self.cara([b[3], b[2], b[1], b[0]], mat)
        self.cara([t[0], t[1], t[2], t[3]], techo or mat)
        for i in range(4):
            j = (i + 1) % 4
            self.cara([b[i], b[j], t[j], t[i]], mat)

    def cilindro(self, c, r, h, mat, seg=16, r2=None, tapa=True, suave=True):
        cx, cy, z0 = c; r2 = r if r2 is None else r2
        a = [self.punto((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        b = [self.punto((cx + r2 * math.cos(2 * math.pi * i / seg), cy + r2 * math.sin(2 * math.pi * i / seg), z0 + h)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([a[i], a[j], b[j], b[i]], mat, suave)
        if tapa:
            self.cara(list(reversed(a)), mat)
            if r2 > 0.001: self.cara(b, mat)

    def cono(self, c, r, h, mat, seg=10):
        cx, cy, z0 = c
        a = [self.punto((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        top = self.punto((cx, cy, z0 + h))
        for i in range(seg):
            self.cara([a[i], a[(i + 1) % seg], top], mat, True)
        self.cara(list(reversed(a)), mat)

    def esfera(self, c, r, mat, seg=12, anillos=8, sz=1.0, media=False):
        cx, cy, cz = c
        filas = []
        n = anillos // 2 if media else anillos
        for k in range(n + 1):
            th = (math.pi / 2) * k / n if media else math.pi * k / anillos - math.pi / 2
            if media: th = th  # de 0 (ecuador) a pi/2 (polo)
            filas.append([self.punto((cx + r * math.cos(th) * math.cos(2 * math.pi * i / seg),
                                      cy + r * math.cos(th) * math.sin(2 * math.pi * i / seg),
                                      cz + r * sz * math.sin(th))) for i in range(seg)])
        for k in range(len(filas) - 1):
            for i in range(seg):
                j = (i + 1) % seg
                self.cara([filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]], mat, True)

    def tejado_dos_aguas(self, x0, y0, x1, y1, z, h, mat, frontal=None, a_lo_largo_x=True):
        """Tejado a dos aguas con la cumbrera a lo largo de X (o de Y). «frontal»: material del frontón."""
        fr = frontal or mat
        if a_lo_largo_x:
            ym = (y0 + y1) / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, ym, z + h), (x1, ym, z + h)]]
            self.cara([p[0], p[1], p[5], p[4]], mat); self.cara([p[2], p[3], p[4], p[5]], mat)
            self.cara([p[3], p[0], p[4]], fr); self.cara([p[1], p[2], p[5]], fr)
        else:
            xm = (x0 + x1) / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (xm, y0, z + h), (xm, y1, z + h)]]
            self.cara([p[3], p[0], p[4], p[5]], mat); self.cara([p[1], p[2], p[5], p[4]], mat)
            self.cara([p[0], p[1], p[4]], fr); self.cara([p[2], p[3], p[5]], fr)

    def tejado_cuatro_aguas(self, x0, y0, x1, y1, z, h, mat):
        w, d = x1 - x0, y1 - y0
        if w >= d:
            m = d / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0 + m, (y0 + y1) / 2, z + h), (x1 - m, (y0 + y1) / 2, z + h)]]
            self.cara([p[0], p[1], p[5], p[4]], mat); self.cara([p[2], p[3], p[4], p[5]], mat)
            self.cara([p[3], p[0], p[4]], mat); self.cara([p[1], p[2], p[5]], mat)
        else:
            m = w / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), ((x0 + x1) / 2, y0 + m, z + h), ((x0 + x1) / 2, y1 - m, z + h)]]
            self.cara([p[3], p[0], p[4], p[5]], mat); self.cara([p[1], p[2], p[5], p[4]], mat)
            self.cara([p[0], p[1], p[4]], mat); self.cara([p[2], p[3], p[5]], mat)

    def columna(self, c, alto, r, mat="Marmol", capitel="Marmol"):
        x, y, z = c
        self.caja((x, y, z), (r * 2.6, r * 2.6, r * 0.5), mat)
        self.cilindro((x, y, z + r * 0.5), r * 1.12, r * 0.35, mat, 16)
        self.cilindro((x, y, z + r * 0.85), r, alto - r * 2.1, mat, 16, r2=r * 0.86)
        self.cilindro((x, y, z + alto - r * 1.25), r * 0.9, r * 0.45, capitel, 16, r2=r * 1.25)
        self.caja((x, y, z + alto - r * 0.8), (r * 2.8, r * 2.8, r * 0.8), capitel)

    def arco(self, c, ancho, alto, grosor, hueco, arranque, mat, rot=0.0, seg=10):
        """Un paño de muro con un arco de medio punto (hueco de ancho «hueco» y arranque a «arranque» metros)."""
        cx, cy, z0 = c
        co, si = math.cos(rot), math.sin(rot)
        hw, hh, rad = ancho / 2, hueco / 2, hueco / 2
        def P(x, z, y): return self.punto((cx + x * co - y * si, cy + x * si + y * co, z0 + z))
        # perfil del hueco (de izquierda a derecha por arriba)
        perfil = [(-hh, 0.0), (-hh, arranque)]
        for k in range(1, seg):
            a = math.pi - math.pi * k / seg
            perfil.append((rad * math.cos(a), arranque + rad * math.sin(a)))
        perfil += [(hh, arranque), (hh, 0.0)]
        # para cada punto del perfil, su punto del borde exterior (izquierda, arriba o derecha)
        def borde(px, pz):
            if pz <= arranque + 1e-6: return (-hw if px < 0 else hw, pz)
            return (px * hw / max(rad, 1e-6) if abs(px) < rad - 1e-6 else (-hw if px < 0 else hw), alto)
        for y in (-grosor / 2, grosor / 2):
            for i in range(len(perfil) - 1):
                a, b = perfil[i], perfil[i + 1]
                ea, eb = borde(*a), borde(*b)
                q = [P(a[0], a[1], y), P(b[0], b[1], y), P(eb[0], eb[1], y), P(ea[0], ea[1], y)]
                self.cara(q if y > 0 else list(reversed(q)), mat)
            # las dos esquinas de arriba (entre el arranque del arco y la cara de arriba)
            for sx, pt in ((-1, perfil[2]), (1, perfil[-3])):
                xb = pt[0] * hw / max(rad, 1e-6)
                q = [P(sx * hw, arranque, y), P(sx * hw, alto, y), P(xb, alto, y)]
                self.cara(q if (y > 0) == (sx > 0) else list(reversed(q)), mat)
        # intradós
        for i in range(len(perfil) - 1):
            a, b = perfil[i], perfil[i + 1]
            self.cara([P(a[0], a[1], -grosor / 2), P(b[0], b[1], -grosor / 2), P(b[0], b[1], grosor / 2), P(a[0], a[1], grosor / 2)], mat, True)
        # cantos exteriores y la cara de arriba
        for x0 in (-hw, hw):
            self.cara([P(x0, 0, -grosor / 2), P(x0, alto, -grosor / 2), P(x0, alto, grosor / 2), P(x0, 0, grosor / 2)], mat)
        self.cara([P(-hw, alto, -grosor / 2), P(hw, alto, -grosor / 2), P(hw, alto, grosor / 2), P(-hw, alto, grosor / 2)], mat)

    def anillo_eliptico(self, c, a0, b0, z0, a1, b1, z1, mat, seg=64, suave=True):
        cx, cy = c
        A = [self.punto((cx + a0 * math.cos(2 * math.pi * i / seg), cy + b0 * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        B = [self.punto((cx + a1 * math.cos(2 * math.pi * i / seg), cy + b1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([A[i], A[j], B[j], B[i]], mat, suave)

    def disco_eliptico(self, c, a, b, z, mat, seg=48):
        cx, cy = c
        p = [self.punto((cx + a * math.cos(2 * math.pi * i / seg), cy + b * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
        self.cara(p, mat)

    def escalera(self, x0, x1, y0, y1, z0, z1, mat, peldanos=None, hacia_y=True):
        n = peldanos or max(2, int(abs(z1 - z0) / 0.3))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            if hacia_y:
                ya, yb = y0 + (y1 - y0) * t0, y1
                self.caja(((x0 + x1) / 2, (ya + yb) / 2, z0), (x1 - x0, abs(yb - ya), z0 + (z1 - z0) * t1 - z0), mat)
            else:
                xa, xb = x0 + (x1 - x0) * t0, x1
                self.caja(((xa + xb) / 2, (y0 + y1) / 2, z0), (abs(xb - xa), y1 - y0, z0 + (z1 - z0) * t1 - z0), mat)

    def objeto(self, biselar=0.0):
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata(self.v, [], self.f)
        me.update()
        for i, p in enumerate(me.polygons):
            p.material_index = self.m[i]; p.use_smooth = self.suave[i]
        ob = bpy.data.objects.new(self.nombre, me)
        for n in NOMBRES: ob.data.materials.append(MAT[n])
        bpy.context.collection.objects.link(ob)
        # limpiar: juntar vértices repetidos y recalcular normales
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        if biselar > 0:
            md = ob.modifiers.new("Bisel", "BEVEL")
            md.width = biselar; md.segments = 2; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50)
            md.harden_normals = False
        # quitar los materiales que no usa
        usados = sorted(set(self.m))
        return ob

# ───────────────────────── el plano de la ciudad ─────────────────────────
# Terrazas: el llano (z 0), la terraza de las villas (y > 60, z 8) y la del palacio (y > 100, |x| < 72, z 18).
Z1, Z2 = 8.0, 18.0
reservado = []   # rectángulos (x0, y0, x1, y1) donde no van casas
def reservar(x0, y0, x1, y1): reservado.append((x0, y0, x1, y1))
def libre(x0, y0, x1, y1):
    return not any(not (x1 < a or x0 > c or y1 < b or y0 > d) for a, b, c, d in reservado)

# ── terreno ──
t = Malla("Terreno")
t.caja((0, 0, -1.0), (900, 900, 1.0), "Prado")
t.caja((0, -5, -0.2), (330, 350, 0.2), "Suelo")
# terraza de las villas, con su muro de contención y contrafuertes
t.caja((0, 118, 0), (330, 116, Z1), "Suelo", techo="Hierba")
for x in range(-160, 161, 10):
    t.caja((x, 59.4, 0), (1.6, 1.4, Z1 + 0.6), "Marmol2")
t.caja((0, 59.6, Z1), (330, 1.2, 1.0), "Marmol")      # pretil
# terraza del palacio
t.caja((0, 135, Z1), (148, 68, Z2 - Z1), "Marmol2", techo="Losas")
for x in range(-72, 73, 8):
    t.caja((x, 100.6, Z1), (1.4, 1.4, Z2 - Z1 + 0.5), "Marmol")
t.caja((0, 101, Z2), (148, 1.0, 1.1), "Marmol")
# colinas al norte y al oeste (el horizonte)
for (x, y, r, h) in [(-120, 260, 120, 40), (60, 300, 150, 55), (220, 220, 110, 35), (-260, 120, 120, 30), (260, 40, 90, 22), (-240, -120, 100, 18)]:
    t.esfera((x, y, -2), r, "Prado", seg=20, anillos=10, sz=h / r, media=True)
obj_terreno = t.objeto()

# ── la Vía Imperial: de la Puerta del Sur al pie de la escalinata del palacio ──
v = Malla("ViaImperial")
v.caja((0, -60, 0), (18, 220, 0.12), "Calzada")
v.caja((-10.5, -60, 0), (3, 220, 0.25), "Losas"); v.caja((10.5, -60, 0), (3, 220, 0.25), "Losas")
# escalinata a la terraza de las villas y luego a la del palacio
v.escalera(-12, 12, 40, 60, 0, Z1, "Marmol", 26)
v.caja((0, 80, Z1), (24, 40, 0.15), "Losas")
v.escalera(-12, 12, 86, 101, Z1, Z2, "Marmol", 30)
for sx in (-1, 1):
    # pedestales con estatuas a los lados de la escalinata
    v.caja((sx * 14, 58, Z1), (3, 3, 2.0), "Marmol2")
    v.caja((sx * 14, 99, Z2), (3, 3, 2.0), "Marmol2")
reservar(-20, -175, 20, 100)
obj_via = v.objeto(0.04)

# ── estatuas y cipreses a lo largo de la vía ──
def estatua(m, x, y, z, alto=3.2, mat="Marmol", brazos_arriba=False, velo=False):
    m.caja((x, y, z), (1.6, 1.6, 1.8), "Marmol2")
    m.cilindro((x, y, z + 1.8), 0.42, alto * 0.55, mat, 10, r2=0.3)          # cuerpo con túnica
    m.esfera((x, y, z + 1.8 + alto * 0.62), 0.22, mat, 10, 6)                 # cabeza
    if velo: m.cono((x, y, z + 1.8 + alto * 0.5), 0.46, alto * 0.32, mat, 10)
    if brazos_arriba:
        for sx in (-1, 1):
            m.cilindro((x + sx * 0.32, y, z + 1.8 + alto * 0.5), 0.07, alto * 0.35, mat, 6, r2=0.06)
    else:
        m.cilindro((x + 0.38, y, z + 1.8 + alto * 0.3), 0.07, alto * 0.25, mat, 6)

e = Malla("Estatuas")
for y in range(-140, 40, 14):
    if -62 < y < 22: continue
    for sx in (-1, 1): estatua(e, sx * 13.5, y, 0, mat="Bronce" if (y // 14) % 2 else "Marmol")
for sx in (-1, 1):
    estatua(e, sx * 14, 58, Z1 + 0.2 - 1.8, mat="Oro")
    estatua(e, sx * 14, 99, Z2 + 0.2 - 1.8, mat="Oro")
obj_estatuas = e.objeto()

arb = Malla("Arboles")
def cipres(m, x, y, z, h=None):
    h = h or random.uniform(9, 13)
    m.cilindro((x, y, z), 0.25, 1.2, "Tronco", 6)
    m.cilindro((x, y, z + 1.0), 1.1, h * 0.35, "Cipres", 8, r2=1.3, tapa=False)
    m.cono((x, y, z + 1.0 + h * 0.35), 1.3, h * 0.65, "Cipres", 8)
def pino(m, x, y, z):
    h = random.uniform(8, 11)
    m.cilindro((x, y, z), 0.35, h, "Tronco", 6, r2=0.25)
    m.esfera((x, y, z + h), random.uniform(4, 5.5), "Pino", 10, 6, sz=0.42)
for y in range(-150, 40, 7):
    if -64 < y < 24: continue
    for sx in (-1, 1): cipres(arb, sx * 16.5, y + 3.5, 0)

# ───────────────────────── la Puerta del Sur (arco triunfal) ─────────────────────────
p = Malla("PuertaDelSur")
YS = -158
p.caja((0, YS, 0), (34, 10, 1.2), "Marmol2")
p.arco((0, YS, 1.2), 12, 17, 10, 8, 10, "Marmol")
for sx in (-1, 1):
    p.arco((sx * 11, YS, 1.2), 10, 17, 10, 4.2, 6, "Marmol")
    for k in (-1, 1):
        p.columna((sx * 6.6 + sx * 0.4, YS - 5.5, 1.2), 13, 0.55)
        p.columna((sx * 15.4, YS - 5.5, 1.2), 13, 0.55)
p.caja((0, YS, 18.2), (34.4, 10.4, 1.4), "Marmol")       # cornisa
p.caja((0, YS, 19.6), (30, 9, 5.5), "Marmol2")          # ático (la inscripción)
p.caja((0, YS - 4.6, 20.4), (16, 0.3, 3.4), "Bronce")
# cuadriga dorada estilizada y el sol de la casa Valen
p.caja((0, YS, 25.1), (8, 5, 1.0), "Marmol")
for k in range(4):
    p.caja((-2.4 + k * 1.6, YS - 0.8, 26.1), (0.6, 3.0, 1.6), "Oro")
    p.caja((-2.4 + k * 1.6, YS - 2.0, 27.4), (0.5, 0.9, 1.0), "Oro")
p.cilindro((0, YS + 1.2, 26.1), 1.2, 2.6, "Oro", 10)
reservar(-24, YS - 10, 24, YS + 8)
obj_puerta = p.objeto(0.05)
# murallas que salen de la puerta
mu = Malla("Murallas")
for sx in (-1, 1):
    mu.caja((sx * 95, YS, 0), (155, 4.5, 12), "Marmol2")
    for k in range(0, 160, 32):
        mu.caja((sx * (24 + k), YS, 0), (7, 7, 16), "Marmol2")
        for m in range(4):
            mu.caja((sx * (24 + k) - 2.6 + m * 1.75, YS - 3.1, 16), (0.9, 0.8, 1.2), "Marmol2")
obj_murallas = mu.objeto(0.04)

# ───────────────────────── el Foro ─────────────────────────
f = Malla("Foro")
FX0, FX1, FY0, FY1 = -36, 36, -62, 22
f.caja((0, (FY0 + FY1) / 2, 0), (FX1 - FX0, FY1 - FY0, 0.3), "Losas")
# bandas de mármol en el pavimento, en retícula
for x in range(FX0 + 6, FX1, 12): f.caja((x, (FY0 + FY1) / 2, 0.3), (0.6, FY1 - FY0, 0.02), "Marmol2")
for y in range(FY0 + 6, FY1, 12): f.caja((0, y, 0.3), (FX1 - FX0, 0.6, 0.02), "Marmol2")
# puestos de mercado con toldos de colores junto a los pórticos
for sx in (-1, 1):
    for y in range(FY0 + 8, FY1 - 4, 9):
        if -30 < y < -10: continue
        px = sx * 30
        f.caja((px, y, 0.3), (3.2, 2.4, 1.0), "Madera")
        for dx in (-1.4, 1.4):
            for dy in (-1.0, 1.0): f.caja((px + dx, y + dy, 0.3), (0.15, 0.15, 2.6), "Madera")
        f.tejado_dos_aguas(px - 2.0, y - 1.6, px + 2.0, y + 1.6, 2.9, 0.7, random.choice(["Tela", "Tela2"]), random.choice(["Tela", "Tela2"]), a_lo_largo_x=False)
# pórticos de dos naves a este y oeste
for sx in (-1, 1):
    xc = sx * 41
    f.caja((xc, (FY0 + FY1) / 2, 0), (10, FY1 - FY0 + 4, 0.6), "Marmol2")
    for y in range(FY0, FY1 + 1, 4):
        f.columna((xc - sx * 4, y, 0.6), 8.5, 0.42)
    f.caja((xc - sx * 4, (FY0 + FY1) / 2, 9.1), (1.6, FY1 - FY0 + 4, 1.3), "Marmol")      # arquitrabe
    f.caja((xc + sx * 1.2, (FY0 + FY1) / 2, 0.6), (7.6, FY1 - FY0 + 4, 9.8), "Estuco")    # tiendas (tabernae)
    f.tejado_dos_aguas(xc - 5.6, FY0 - 2, xc + 5.6, FY1 + 2, 10.4, 2.4, "Teja", "Marmol", a_lo_largo_x=False)
# la Columna del Sol en el centro del foro (propuesta), con el sol dorado de la casa Valen
CX, CY = 0, -20
f.caja((CX, CY, 0.3), (7, 7, 1.0), "Marmol2")
f.caja((CX, CY, 1.3), (5, 5, 4.0), "Marmol")
f.caja((CX, CY - 2.55, 2.0), (3, 0.2, 2.4), "Bronce")
f.cilindro((CX, CY, 5.3), 1.25, 20, "Marmol", 20, r2=1.05)
for k in range(0, 20, 2):     # el friso en espiral, sugerido con anillos
    f.cilindro((CX, CY, 5.8 + k), 1.32 - k * 0.01, 0.35, "Marmol2", 20)
f.caja((CX, CY, 25.3), (3.2, 3.2, 1.0), "Marmol")
f.cilindro((CX, CY, 26.3), 0.5, 2.0, "Oro", 10)
for k in range(12):    # rayos del sol
    a = 2 * math.pi * k / 12
    f.caja((CX + math.cos(a) * 2.2, CY, 29.6 + math.sin(a) * 2.2), (0.35, 0.35, 0.35), "Oro")
f.esfera((CX, CY, 29.6), 1.5, "Oro", 16, 10)
# fuentes a los lados de la columna
for sx in (-1, 1):
    fx, fy = sx * 18, -20
    f.cilindro((fx, fy, 0.3), 4.2, 0.9, "Marmol", 24)
    f.cilindro((fx, fy, 1.2), 3.7, 0.01, "Agua", 24)
    f.cilindro((fx, fy, 1.2), 0.9, 2.4, "Marmol", 12, r2=0.6)
    f.cilindro((fx, fy, 3.6), 1.6, 0.4, "Marmol", 16)
# estatuas del foro
for (x, y) in [(-26, -50), (26, -50), (-26, 10), (26, 10), (-26, -20), (26, -20)]:
    estatua(f, x, y, 0.3, alto=3.6, mat="Bronce")
reservar(FX0 - 12, FY0 - 4, FX1 + 12, FY1 + 4)
obj_foro = f.objeto(0.04)

# ───────────────────────── la Curia (el Senado) ─────────────────────────
c = Malla("Curia")
QX, QY = -64, 6       # al oeste del foro, mirando al este
c.caja((QX, QY, 0), (34, 30, 1.8), "Marmol2")
c.escalera(QX + 17, QX + 24, QY - 9, QY + 9, 0, 1.8, "Marmol", 6, hacia_y=False)
c.caja((QX - 3, QY, 1.8), (24, 26, 15), "Marmol")
c.caja((QX - 3, QY, 16.8), (25, 27, 1.2), "Marmol2")
for k in range(6):
    c.columna((QX + 11.5, QY - 10 + k * 4, 1.8), 13, 0.6)
c.caja((QX + 8.5, QY, 14.8), (7.5, 26, 1.4), "Marmol")
c.tejado_dos_aguas(QX - 15.5, QY - 13.6, QX + 13, QY + 13.6, 18.0, 4.5, "Teja", "Marmol", a_lo_largo_x=True)
c.caja((QX + 8.95, QY, 1.8), (0.2, 4.4, 7.5), "Bronce")    # las puertas de bronce
for k in range(3):
    c.caja((QX + 8.92, QY - 9 + k * 9, 9.5), (0.2, 3.0, 4.0), "Negro")   # ventanales altos
reservar(QX - 20, QY - 18, QX + 26, QY + 18)
obj_curia = c.objeto(0.05)

# ───────────────────────── los archivos de las guerras (una basílica) ─────────────────────────
a = Malla("Archivos")
AX, AY = 68, -22
a.caja((AX, AY, 0), (30, 74, 1.5), "Marmol2")
a.caja((AX + 2, AY, 1.5), (22, 70, 11), "Marmol")
a.caja((AX + 2, AY, 12.5), (12, 66, 5), "Marmol2")     # el claristorio
for k in range(10):
    a.caja((AX - 3.95, AY - 30 + k * 6.6, 14), (0.2, 2.2, 2.4), "Negro")
a.tejado_dos_aguas(AX - 4.5, AY - 34, AX + 8.5, AY + 34, 17.5, 3.0, "Teja2", "Marmol", a_lo_largo_x=False)
a.tejado_dos_aguas(AX - 9.5, AY - 35.5, AX + 13.5, AY + 35.5, 12.5, 1.6, "Teja2", "Marmol", a_lo_largo_x=False)
for k in range(17):
    a.columna((AX - 12, AY - 33 + k * 4.1, 1.5), 9, 0.45)
a.caja((AX - 12, AY, 10.5), (1.6, 70, 1.2), "Marmol")
a.caja((AX - 10.5, AY, 11.7), (4.6, 71, 0.6), "Marmol2")
reservar(AX - 18, AY - 40, AX + 18, AY + 40)
obj_archivos = a.objeto(0.04)

# ───────────────────────── el templo de Nymera (pequeño, antiguo, sin techo en la nave) ─────────────────────────
n = Malla("TemploNymera")
NX, NY = 62, 36
n.caja((NX, NY, 0), (18, 26, 2.6), "MarmolViejo")
n.escalera(NX - 6, NX + 6, NY - 17, NY - 13, 0, 2.6, "MarmolViejo", 8)
for i, (dx, dy) in enumerate([(dx, dy) for dx in (-7, -3.5, 0, 3.5, 7) for dy in (-11,)] + [(dx, 11) for dx in (-7, -3.5, 0, 3.5, 7)] +
                             [(-7, dy) for dy in (-7, -3, 1, 5)] + [(7, dy) for dy in (-7, -3, 1, 5)]):
    alto = 8.0 if i not in (3, 11, 16) else random.uniform(3.0, 5.0)     # algunas columnas rotas
    n.columna((NX + dx, NY + dy, 2.6), alto, 0.42, "MarmolViejo", "MarmolViejo")
# muros bajos de la cella, sin techo: el cielo hace de cúpula
n.caja((NX, NY + 6, 2.6), (10, 0.8, 4.5), "MarmolViejo")
for sx in (-1, 1): n.caja((NX + sx * 4.6, NY + 1, 2.6), (0.8, 10, 4.5), "MarmolViejo")
# arquitrabe a trozos
n.caja((NX, NY - 11, 10.6), (15.4, 1.2, 1.0), "MarmolViejo")
n.caja((NX - 4, NY + 11, 10.6), (7.0, 1.2, 1.0), "MarmolViejo")
n.caja((NX - 7, NY, 10.6), (1.2, 16, 1.0), "MarmolViejo")
estatua(n, NX, NY + 1.5, 2.6, alto=4.2, mat="Marmol", brazos_arriba=True, velo=True)
reservar(NX - 11, NY - 19, NX + 11, NY + 15)
obj_nymera = n.objeto(0.03)

# ───────────────────────── el palacio imperial ─────────────────────────
pa = Malla("Palacio")
PY = 130
# cuerpo central con la gran columnata
pa.caja((0, PY, Z2), (76, 40, 2.0), "Marmol2")
pa.escalera(-16, 16, PY - 26, PY - 20, Z2, Z2 + 2.0, "Marmol", 6)
pa.caja((0, PY + 4, Z2 + 2), (68, 30, 16), "Marmol")
for k in range(14):
    pa.columna((-32.5 + k * 5, PY - 17, Z2 + 2), 14, 0.7)
pa.caja((0, PY - 17, Z2 + 15.2), (70, 3, 1.8), "Marmol")
pa.caja((0, PY - 16.5, Z2 + 17), (70, 3.4, 0.7), "Marmol2")
pa.tejado_dos_aguas(-36, PY - 19, 36, PY - 14, Z2 + 17.7, 0.01, "Marmol")
pa.caja((0, PY + 4, Z2 + 18), (69, 31, 1.0), "Marmol2")
# frontón central
pa.tejado_dos_aguas(-14, PY - 19, 14, PY + 20, Z2 + 19, 6.5, "Teja", "Marmol", a_lo_largo_x=False)
pa.caja((0, PY - 19.15, Z2 + 20.4), (6.0, 0.3, 3.0), "Oro")       # el sol en el frontón
for sx in (-1, 1):
    x0, x1 = (14, 35) if sx > 0 else (-35, -14)
    pa.tejado_dos_aguas(x0, PY - 11, x1, PY + 19, Z2 + 19, 3.5, "Teja", "Marmol", a_lo_largo_x=True)
# la gran cúpula sobre su tambor, coronada por una linterna dorada
pa.cilindro((0, PY + 8, Z2 + 19), 13, 6, "Marmol", 32)
for k in range(16):
    ang = 2 * math.pi * k / 16
    pa.columna((math.cos(ang) * 13.6, PY + 8 + math.sin(ang) * 13.6, Z2 + 19), 6, 0.35)
pa.cilindro((0, PY + 8, Z2 + 25), 14.2, 1.0, "Marmol2", 32)
pa.esfera((0, PY + 8, Z2 + 26), 12.8, "Marmol", 32, 16, sz=0.9, media=True)
pa.cilindro((0, PY + 8, Z2 + 37.3), 1.8, 3.2, "Marmol", 12)
pa.esfera((0, PY + 8, Z2 + 40.5), 1.8, "Oro", 12, 8, media=True)
pa.cilindro((0, PY + 8, Z2 + 42), 0.12, 2.0, "Oro", 6)
pa.esfera((0, PY + 8, Z2 + 44.2), 0.6, "Oro", 10, 6)
# alas con galerías hacia los jardines, y torres de esquina más bajas
for sx in (-1, 1):
    wx = sx * 52
    pa.caja((wx, PY + 2, Z2), (28, 50, 12), "Marmol")
    pa.tejado_cuatro_aguas(wx - 14.5, PY - 23.5, wx + 14.5, PY + 27.5, Z2 + 12, 4.0, "Teja")
    for k in range(11):
        pa.columna((wx - sx * 15, PY - 21 + k * 4.6, Z2), 9.5, 0.4)
    pa.caja((wx - sx * 15, PY + 2, Z2 + 9.5), (1.4, 50, 1.0), "Marmol")
    pa.caja((wx - sx * 15.8, PY + 2, Z2 + 10.5), (3, 51, 0.6), "Teja")
    # pabellón de mirador con cúpula pequeña hacia el sur (el Mar Interior)
    pa.caja((wx, PY - 30, Z2), (12, 12, 10), "Marmol")
    pa.cilindro((wx, PY - 30, Z2 + 10), 5.2, 2, "Marmol", 24)
    pa.esfera((wx, PY - 30, Z2 + 12), 5, "Marmol", 24, 12, sz=0.95, media=True)
    pa.esfera((wx, PY - 30, Z2 + 16.8), 0.7, "Oro", 10, 6)
# estandartes negros con el sol dorado (casa Valen)
for x in (-30, -18, 18, 30):
    pa.cilindro((x, PY - 24, Z2), 0.18, 16, "Bronce", 8, r2=0.14)
    pa.caja((x + 1.6, PY - 24, Z2 + 9), (3.0, 0.08, 6), "Negro")
    pa.caja((x + 1.6, PY - 24.07, Z2 + 11.5), (1.4, 0.06, 1.4), "Oro")
    pa.esfera((x, PY - 24, Z2 + 16.1), 0.35, "Oro", 8, 6)
reservar(-75, 96, 75, 170)
obj_palacio = pa.objeto(0.06)

# jardines de la terraza del palacio y de la de las villas
jd = Malla("Jardines")
for sx in (-1, 1):
    jd.caja((sx * 28, 112, Z2), (22, 8, 0.25), "Hierba")
    for k in range(5): cipres(arb, sx * (19 + k * 4.5), 108, Z2)
    for k in range(5): cipres(arb, sx * (19 + k * 4.5), 116, Z2)
for (x, y) in [(-22, 80), (22, 80), (-36, 72), (36, 72), (-36, 90), (36, 90)]:
    jd.caja((x, y, Z1), (16, 12, 0.25), "Hierba")
    pino(arb, x, y, Z1)
for sx in (-1, 1):
    for y in range(64, 100, 6): cipres(arb, sx * 15, y, Z1)
obj_jardines = jd.objeto()

# ───────────────────────── el Coliseo (Anfiteatro Máximo) con sus ludus ─────────────────────────
co = Malla("Coliseo")
KX, KY = 102, -112
A, B = 45, 37          # semiejes exteriores
NARC = 56
for piso in range(3):
    z = piso * 10.0
    for i in range(NARC):
        ang = 2 * math.pi * (i + 0.5) / NARC
        px, py = KX + A * math.cos(ang), KY + B * math.sin(ang)
        # tangente de la elipse en ese punto
        tx, ty = -A * math.sin(ang), B * math.cos(ang)
        rot = math.atan2(ty, tx)
        largo = 2 * math.pi * math.sqrt((A * A + B * B) / 2) / NARC
        co.arco((px, py, z), largo * 1.02, 10, 2.2, largo * 0.55, 5.5 if piso < 2 else 5.0, "MarmolViejo" if piso == 0 else "Marmol2", rot, 8)
# cornisas entre los pisos y pilastras entre los arcos
for z in (10.0, 20.0, 30.0):
    co.anillo_eliptico((KX, KY), A + 1.6, B + 1.6, z - 0.6, A + 1.6, B + 1.6, z + 0.2, "Marmol", 112, False)
    co.anillo_eliptico((KX, KY), A + 1.6, B + 1.6, z + 0.2, A - 1.0, B - 1.0, z + 0.2, "Marmol", 112, False)
for piso in range(3):
    for i in range(NARC):
        ang = 2 * math.pi * i / NARC
        co.cilindro((KX + (A + 1.15) * math.cos(ang), KY + (B + 1.15) * math.sin(ang), piso * 10.0), 0.42, 9.4, "Marmol", 8)
co.anillo_eliptico((KX, KY), A + 1.2, B + 1.2, 30, A + 1.2, B + 1.2, 35, "Marmol2", 96, False)   # ático
co.anillo_eliptico((KX, KY), A + 1.4, B + 1.4, 35, A - 1.0, B - 1.0, 35.2, "Marmol2", 96, False)
co.anillo_eliptico((KX, KY), A + 1.2, B + 1.2, 30, A + 1.4, B + 1.4, 30, "Marmol2", 96, False)
# la cávea (las gradas) en tres pendientes y la arena
# la cávea en gradas: escalones de mármol alternando tono, con dos pasillos (praecinctiones)
NG = 22
for g in range(NG):
    t0, t1 = g / NG, (g + 1) / NG
    a0, b0, z0 = 22 + (A - 24) * t0, 15 + (B - 17) * t0, 4.5 + 28.5 * t0
    a1, b1, z1 = 22 + (A - 24) * t1, 15 + (B - 17) * t1, 4.5 + 28.5 * t1
    mat = "Marmol" if g % 2 == 0 else "Marmol2"
    if g in (7, 15): mat = "MarmolViejo"
    co.anillo_eliptico((KX, KY), a0, b0, z0, a0, b0, z1, mat, 96, False)
    co.anillo_eliptico((KX, KY), a0, b0, z1, a1, b1, z1, mat, 96, False)
co.anillo_eliptico((KX, KY), 22, 15, 0.3, 22, 15, 4.5, "Marmol", 96, False)
co.disco_eliptico((KX, KY), 22.2, 15.2, 0.35, "Arena", 64)
co.caja((KX, KY - 15.5, 3.6), (8, 2.2, 2.4), "Tela")     # el palco imperial
co.anillo_eliptico((KX, KY), A - 2, B - 2, 33, A - 0.5, B - 0.5, 33.4, "Marmol", 96, False)
# los mástiles del velario
for i in range(0, 80, 2):
    ang = 2 * math.pi * i / 80
    co.cilindro((KX + (A + 0.6) * math.cos(ang), KY + (B + 0.6) * math.sin(ang), 35), 0.15, 5, "Madera", 6)
# los ludus: patios de entrenamiento rodeados de celdas
for (lx, ly) in [(36, -100), (150, -58)]:
    co.caja((lx, ly, 0), (28, 22, 0.2), "Arena")
    for (dx, dy, w, d) in [(0, -11, 28, 2.5), (0, 11, 28, 2.5), (-14, 0, 2.5, 22), (14, 0, 2.5, 22)]:
        co.caja((lx + dx, ly + dy, 0), (w + 0.5, d + 0.5, 5), "Estuco")
    co.tejado_dos_aguas(lx - 14.5, ly - 12.5, lx + 14.5, ly - 9.5, 5, 1.4, "Teja", "Estuco")
    co.tejado_dos_aguas(lx - 14.5, ly + 9.5, lx + 14.5, ly + 12.5, 5, 1.4, "Teja", "Estuco")
reservar(KX - A - 6, KY - B - 6, KX + A + 6, KY + B + 6)
reservar(20, -114, 52, -86); reservar(134, -72, 166, -44)
obj_coliseo = co.objeto(0.04)

# ───────────────────────── el acueducto (propuesta), al oeste ─────────────────────────
aq = Malla("Acueducto")
AQX = -150
for y in range(-150, 175, 9):
    aq.arco((AQX, y, 0), 9, 13, 3, 6.4, 8, "Marmol2", math.pi / 2, 8)
    aq.arco((AQX, y, 13), 9, 8, 2.6, 5.6, 3.8, "Marmol2", math.pi / 2, 8)
aq.caja((AQX, 12, 21), (3.4, 328, 1.8), "Marmol2")
aq.caja((AQX, 12, 22.8), (2.0, 328, 0.2), "Agua")
reservar(AQX - 8, -175, AQX + 8, 180)
obj_acueducto = aq.objeto(0.03)

# ───────────────────────── los barrios (insulae y domus de tejado rojo) y las villas ─────────────────────────
ba = Malla("Barrios")
paredes = ["Estuco", "Estuco", "Ocre", "Marmol2", "Estuco"]
def casa(m, x0, y0, x1, y1, z, h):
    m.caja(((x0 + x1) / 2, (y0 + y1) / 2, z), (x1 - x0, y1 - y0, h), random.choice(paredes))
    # ventanas oscuras en las fachadas largas
    pisos = max(1, int(h / 3.2))
    for k in range(pisos):
        for xx in [x0 + (x1 - x0) * q for q in (0.25, 0.5, 0.75)]:
            m.caja((xx, y0 - 0.05, z + 1.4 + k * 3.2), (0.8, 0.12, 1.2), "Negro")
    m.tejado_cuatro_aguas(x0 - 0.5, y0 - 0.5, x1 + 0.5, y1 + 0.5, z + h, random.uniform(1.6, 2.6), random.choice(["Teja", "Teja2"]))

def manzanas(x0, y0, x1, y1, z, paso=16, calle=5, hmin=6, hmax=14, prob=0.9):
    y = y0
    while y + paso <= y1:
        x = x0
        while x + paso <= x1:
            if random.random() < prob and libre(x, y, x + paso - calle, y + paso - calle):
                # una manzana: dos o tres casas
                if random.random() < 0.5:
                    casa(ba, x, y, x + paso - calle, y + (paso - calle) * 0.5 - 0.4, z, random.uniform(hmin, hmax))
                    casa(ba, x, y + (paso - calle) * 0.5 + 0.4, x + paso - calle, y + paso - calle, z, random.uniform(hmin, hmax))
                else:
                    casa(ba, x, y, x + paso - calle, y + paso - calle, z, random.uniform(hmin, hmax))
            x += paso
        y += paso

manzanas(-165, -150, 165, 58, 0, 16, 5, 6, 15, 0.85)           # el llano
manzanas(-165, 64, 165, 175, Z1, 22, 7, 5, 9, 0.75)             # villas de las grandes casas, más bajas y espaciadas
# pinos y cipreses entre las villas
for _ in range(70):
    x, y = random.uniform(-160, 160), random.uniform(64, 172)
    if libre(x - 2, y - 2, x + 2, y + 2): (pino if random.random() < 0.4 else cipres)(arb, x, y, Z1)
for _ in range(40):
    x, y = random.uniform(-160, 160), random.uniform(-150, 56)
    if libre(x - 2, y - 2, x + 2, y + 2): cipres(arb, x, y, 0)
obj_barrios = ba.objeto(0.03)
obj_arboles = arb.objeto()

# ───────────────────────── luz, cámara y render ─────────────────────────
mundo = bpy.data.worlds.new("Cielo"); escena.world = mundo
mundo.use_nodes = True
bg = mundo.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.45, 0.62, 0.88, 1); bg.inputs["Strength"].default_value = 0.55

sol_d = bpy.data.lights.new("Sol", "SUN"); sol_d.energy = 5.5; sol_d.angle = math.radians(3)
sol_d.color = (1.0, 0.93, 0.82)
sol = bpy.data.objects.new("Sol", sol_d); escena.collection.objects.link(sol)
sol.rotation_euler = (math.radians(52), 0, math.radians(-38))

def camara(nombre, pos, mira, lente=35):
    cd = bpy.data.cameras.new(nombre); cd.lens = lente; cd.clip_end = 3000
    ob = bpy.data.objects.new(nombre, cd); escena.collection.objects.link(ob)
    ob.location = pos
    d = Vector(mira) - Vector(pos)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob

vistas = [
    ("varenna_aerea", (210, -260, 190), (5, -5, 10), 30),
    ("varenna_foro", (0, -118, 9), (0, 60, 22), 26),
    ("varenna_palacio", (-70, 30, 30), (0, 130, 32), 28),
    ("varenna_coliseo", (20, -50, 62), (100, -112, 6), 24),
]

def renderizar():
    if not RENDERS: return
    os.makedirs(RENDERS, exist_ok=True)
    motor = None
    for m in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: escena.render.engine = m; motor = m; break
        except Exception: pass
    if motor is None:
        escena.render.engine = "CYCLES"
        escena.cycles.samples = 24
    try:
        escena.eevee.taa_render_samples = 32
        escena.eevee.use_shadows = True
    except Exception: pass
    try:
        escena.view_settings.view_transform = "AgX"; escena.view_settings.look = "AgX - Punchy"
    except Exception:
        try: escena.view_settings.view_transform = "Filmic"
        except Exception: pass
    escena.render.resolution_x, escena.render.resolution_y = 1600, 900
    escena.render.image_settings.file_format = "PNG"
    for nombre, pos, mira, lente in vistas:
        cam = camara(nombre, pos, mira, lente)
        escena.camera = cam
        escena.render.filepath = os.path.join(RENDERS, nombre + ".png")
        bpy.ops.render.render(write_still=True)
        print("[Varenna] render", nombre, "con", escena.render.engine)

renderizar()

# ───────────────────────── exportar ─────────────────────────
if BLEND:
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
if SALIDA_FBX:
    os.makedirs(os.path.dirname(SALIDA_FBX), exist_ok=True)
    for ob in bpy.data.objects: ob.select_set(ob.type == "MESH")
    bpy.ops.export_scene.fbx(filepath=SALIDA_FBX, use_selection=True, object_types={"MESH"}, use_mesh_modifiers=True,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", path_mode="STRIP", embed_textures=False)
    print("[Varenna] FBX:", SALIDA_FBX)
tot = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print("[Varenna] caras:", tot)
