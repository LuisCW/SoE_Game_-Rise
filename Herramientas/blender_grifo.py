# -*- coding: utf-8 -*-
"""
El Grifo del Imperio (criatura de la guarida; en el canon se crían en el Reino de los Grifos, conquistado por Adrian),
modelado por código en Blender: cuerpo de león con el modificador Piel (Skin) y subdivisión, cabeza de águila con pico
curvo, gorguera de plumas, patas delanteras de ave con garras y traseras de león, cola de león con borla y dos alas de
plumas en capas (primarias, secundarias y coberteras).

Las alas (Ala_L, Ala_R) y la cola (Cola) van como objetos aparte, con el origen en la articulación, para que el juego las
mueva (aleteo y vaivén). Marcas vacías: Pies, Cabeza y Frente (como los héroes).

    blender --background --python Herramientas/blender_grifo.py -- <salida.fbx> [<carpeta_renders>] [<archivo.blend>]

Ejes: X a los lados, −Y hacia delante (adonde mira), Z arriba; ~1 unidad = 1 metro.
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_comun import material

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = os.path.abspath(argv[0]) if argv else None
RENDERS = os.path.abspath(argv[1]) if len(argv) > 1 else None
BLEND = os.path.abspath(argv[2]) if len(argv) > 2 else None
random.seed(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

P = "Criatura"
MAT = {
    "Pelaje":   material(P, "Pelaje", (0.62, 0.42, 0.20), 0.85),
    "Pelaje2":  material(P, "Pelaje2", (0.45, 0.28, 0.12), 0.85),
    "Vientre":  material(P, "Vientre", (0.80, 0.66, 0.44), 0.85),
    "Plumas":   material(P, "Plumas", (0.93, 0.90, 0.82), 0.7),
    "PlumaClara": material(P, "PlumaClara", (0.72, 0.52, 0.28), 0.7),
    "PlumaOscura": material(P, "PlumaOscura", (0.30, 0.19, 0.10), 0.7),
    "PlumaPunta": material(P, "PlumaPunta", (0.92, 0.84, 0.62), 0.7),
    "Pico":     material(P, "Pico", (0.95, 0.70, 0.18), 0.35),
    "Escamas":  material(P, "Escamas", (0.85, 0.62, 0.20), 0.5),
    "Garras":   material(P, "Garras", (0.10, 0.08, 0.07), 0.3),
    "Ojo":      material(P, "Ojo", (0.03, 0.02, 0.02), 0.1),
    "Iris":     material(P, "Iris", (1.0, 0.62, 0.08), 0.2),
}
NOMBRES = list(MAT.keys())


def objeto_bm(nombre, bm, mats, suave=True):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); esc.collection.objects.link(ob)
    for m in mats: me.materials.append(MAT[m])
    for p in me.polygons: p.use_smooth = suave
    return ob


def piel(nombre, puntos, aristas, radios, mat, sub=2, raiz=0):
    """Un cuerpo orgánico: un esqueleto de aristas con un radio en cada punto (modificador Skin) y subdivisión."""
    me = bpy.data.meshes.new(nombre)
    me.from_pydata([tuple(p) for p in puntos], aristas, [])
    ob = bpy.data.objects.new(nombre, me); esc.collection.objects.link(ob)
    sk = ob.modifiers.new("Piel", "SKIN")
    sk.use_smooth_shade = True
    for i, r in enumerate(radios):
        rr = r if isinstance(r, tuple) else (r, r)
        me.skin_vertices[0].data[i].radius = rr
        me.skin_vertices[0].data[i].use_root = (i == raiz)
    sd = ob.modifiers.new("Suave", "SUBSURF"); sd.levels = sub; sd.render_levels = sub
    me.materials.append(MAT[mat])
    return ob


def plano_a(ob):
    """Aplica los modificadores (para juntar o exportar la malla final)."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); ob.data = me
    return ob


def unir(nombre, obs, origen=(0, 0, 0)):
    bm = bmesh.new()
    mats = []
    for o in obs:
        plano_a(o)
        me = o.data.copy(); me.transform(o.matrix_world)
        # rehacer índices de material sobre la lista común
        mapa = [NOMBRES.index(m.name.split("_", 1)[1].split(".")[0]) for m in o.data.materials]
        for p in me.polygons: p.material_index = mapa[p.material_index] if mapa else 0
        bm.from_mesh(me)
        bpy.data.objects.remove(o)
    bmesh.ops.translate(bm, verts=bm.verts, vec=-Vector(origen))
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); esc.collection.objects.link(ob)
    for n in NOMBRES: me.materials.append(MAT[n])
    ob.location = origen
    return ob


def elipsoide(c, ejes, mat, eje_y=None, seg=12, anillos=8):
    """Elipsoide centrado en c con semiejes (a, b, c); si se da eje_y, su eje largo apunta hacia ahí."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=anillos, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector(ejes), verts=bm.verts)
    if eje_y is not None:
        rot = Vector((0, 1, 0)).rotation_difference(Vector(eje_y).normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(c), verts=bm.verts)
    return objeto_bm("Pieza", bm, [mat])


def pluma(base, dir, normal, largo, ancho, mat):
    """Una pluma: un elipsoide muy plano, de la base hacia dir, con su cara mirando a normal."""
    d = Vector(dir).normalized(); n = Vector(normal).normalized()
    a = d.cross(n).normalized(); n = a.cross(d).normalized()
    m = Matrix((a, d, n)).transposed().to_4x4()
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0)
    # de punta roma y ancha (no de huso): una pluma de verdad es casi igual de ancha hasta cerca del final, y así se solapan con
    # las vecinas y el ala se lee llena, no como un peine de púas
    ancho *= 1.45
    for v in bm.verts:
        y = max(-1.0, min(1.0, v.co.z)); circ = math.sqrt(max(1e-6, 1 - y * y))
        perfil = (1 - abs(y) ** 5) ** 0.5
        v.co.x *= perfil / circ; v.co.y *= perfil / circ
        v.co.x, v.co.y, v.co.z = v.co.x, y, v.co.y       # el eje largo, en y; el grosor, en z
    bmesh.ops.scale(bm, vec=(ancho / 2, largo / 2, 0.012), verts=bm.verts)
    for v in bm.verts:
        t = (v.co.y / (largo / 2) + 1) / 2
        v.co.x *= 1.0 - 0.18 * t
        v.co.z += 0.02 * largo * math.sin(math.pi * t)       # algo curvada, como un álabe
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(base) + d * largo / 2, verts=bm.verts)
    return objeto_bm("Pluma", bm, [mat])


def cono(base, punta, r, mat, seg=8, curva=None):
    bm = bmesh.new()
    eje = Vector(punta) - Vector(base)
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=0.0, depth=eje.length)
    bmesh.ops.translate(bm, vec=(0, 0, eje.length / 2), verts=bm.verts)
    if curva:   # dobla la punta hacia abajo (garras, pico)
        for v in bm.verts:
            t = v.co.z / eje.length
            v.co.x += curva * t * t
    rot = Vector((0, 0, 1)).rotation_difference(eje.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=rot, verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector(base), verts=bm.verts)
    return objeto_bm("Cono", bm, [mat])


# ───────────────────────── cuerpo (metabolas) ─────────────────────────
F = 1 / 0.575          # el radio de una metabola es mayor que su superficie visible (umbral 0.6, rigidez 2)
ELEM = []              # (tipo, datos, material): para crear las metabolas y luego colorear cada cara


def capsula(a, b, r, mat): ELEM.append(("C", (Vector(a), Vector(b), r), mat))
def ovoide(c, ejes, mat):  ELEM.append(("E", (Vector(c), Vector(ejes)), mat))


# tronco de león (la grupa y el lomo), pecho de águila con plumas, cuello y cabeza
ovoide((0, 0.42, 0.95), (0.29, 0.40, 0.30), "Pelaje")
ovoide((0, 0.0, 0.98), (0.31, 0.38, 0.32), "Pelaje")
ovoide((0, 0.05, 0.80), (0.22, 0.42, 0.14), "Vientre")
ovoide((0, -0.42, 1.06), (0.32, 0.30, 0.36), "PlumaClara")
capsula((0, -0.6, 1.22), (0, -0.84, 1.58), 0.17, "Plumas")
ovoide((0, -0.93, 1.72), (0.15, 0.19, 0.15), "Plumas")
ovoide((0, -1.04, 1.69), (0.10, 0.11, 0.10), "Plumas")
for sx in (-1, 1):
    # pata trasera de león: muslo, corvejón, caña y zarpa
    ovoide((sx * 0.21, 0.5, 0.78), (0.13, 0.24, 0.27), "Pelaje")
    capsula((sx * 0.23, 0.62, 0.6), (sx * 0.25, 0.76, 0.36), 0.1, "Pelaje")
    capsula((sx * 0.25, 0.76, 0.36), (sx * 0.25, 0.62, 0.1), 0.07, "Pelaje")
    ovoide((sx * 0.25, 0.53, 0.06), (0.085, 0.12, 0.06), "Pelaje")
    # pata delantera de águila: muslo de plumas y tarso de escamas
    capsula((sx * 0.21, -0.42, 0.9), (sx * 0.25, -0.5, 0.56), 0.13, "PlumaClara")
    capsula((sx * 0.25, -0.5, 0.56), (sx * 0.27, -0.58, 0.08), 0.052, "Escamas")
    ovoide((sx * 0.105, -1.0, 1.81), (0.05, 0.07, 0.025), "Plumas")          # la ceja, que le da el gesto fiero

mb = bpy.data.metaballs.new("Cuerpo"); mb.resolution = 0.028; mb.render_resolution = 0.028
obm = bpy.data.objects.new("Cuerpo", mb); esc.collection.objects.link(obm)
for tipo, d, _ in ELEM:
    if tipo == "C":
        a, b, r = d
        e = mb.elements.new(type="CAPSULE"); e.co = (a + b) / 2; e.radius = r * F; e.size_x = (b - a).length / 2
        e.rotation = Vector((1, 0, 0)).rotation_difference((b - a).normalized())
    else:
        c, ej = d; r = min(ej)
        e = mb.elements.new(type="ELLIPSOID"); e.co = c; e.radius = r * F
        e.size_x, e.size_y, e.size_z = ej.x / r, ej.y / r, ej.z / r
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(obm.evaluated_get(dg))
bpy.data.objects.remove(obm)
masa = bpy.data.objects.new("Masa", me); esc.collection.objects.link(masa)
print("[Grifo] metabolas:", len(me.polygons), "caras")
# aligerar: de decenas de miles de caras a unas cinco mil
dec = masa.modifiers.new("Ligero", "DECIMATE"); dec.ratio = min(1.0, 5200 / max(1, len(me.polygons)))
plano_a(masa)
for n in NOMBRES: masa.data.materials.append(MAT[n])


def lejania(p, tipo, d):
    """Distancia normalizada de un punto a un elemento (1 = en su superficie)."""
    if tipo == "C":
        a, b, r = d; ab = b - a
        t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + ab * t)).length / r
    c, ej = d; q = p - c
    return Vector((q.x / ej.x, q.y / ej.y, q.z / ej.z)).length


for f in masa.data.polygons:
    mejor = min(ELEM, key=lambda e: lejania(f.center, e[0], e[1]))
    f.material_index = NOMBRES.index(mejor[2])
    f.use_smooth = True
piezas = [masa]

# dedos y garras: tres delante y uno atrás en las patas de águila; tres uñas en cada zarpa de león
for sx in (-1, 1):
    for k in (-1, 0, 1):
        piezas.append(cono((sx * 0.25 + k * 0.05, 0.44, 0.05), (sx * 0.25 + k * 0.065, 0.36, 0.01), 0.022, "Garras", 6))
    for ang in (-30, 0, 30):
        a = math.radians(ang)
        ini = Vector((sx * 0.27, -0.6, 0.05))
        fin = ini + Vector((math.sin(a) * 0.17, -math.cos(a) * 0.17, -0.02))
        piezas.append(piel("Dedo", [tuple(ini), tuple(fin)], [(0, 1)], [(0.032, 0.032), (0.024, 0.024)], "Escamas", sub=1))
        piezas.append(cono(fin, fin + Vector((math.sin(a) * 0.08, -math.cos(a) * 0.08, -0.045)), 0.02, "Garras", 6))
    ini = Vector((sx * 0.27, -0.56, 0.05))
    piezas.append(piel("Dedo", [tuple(ini), tuple(ini + Vector((0, 0.1, 0)))], [(0, 1)], [(0.03, 0.03), (0.022, 0.022)], "Escamas", sub=1))
    piezas.append(cono(ini + Vector((0, 0.1, 0)), ini + Vector((0, 0.17, -0.04)), 0.018, "Garras", 6))

# la gorguera: plumas en escamas sobre los hombros y el pecho, donde el águila se vuelve león
for fila in range(3):
    n = 16 - fila * 2
    for k in range(n):
        a = math.pi * (0.08 + 0.84 * k / (n - 1))           # media vuelta, por arriba y los lados
        rad = 0.33 - fila * 0.05
        y = -0.22 - fila * 0.17
        base = Vector((math.cos(a) * rad, y, 1.05 + fila * 0.1 + math.sin(a) * rad))
        d = Vector((math.cos(a) * 0.25, 1.0, math.sin(a) * 0.15 - 0.35))
        nrm = Vector((math.cos(a), 0, math.sin(a)))
        piezas.append(pluma(base, d, nrm, random.uniform(0.24, 0.3), 0.15, "PlumaClara" if fila < 2 else "Plumas"))
# plumas del cuello y penachos detrás de la cabeza
for k in range(14):
    a = math.pi * (0.05 + 0.9 * k / 13)
    base = Vector((math.cos(a) * 0.17, -0.74, 1.42 + math.sin(a) * 0.16))
    piezas.append(pluma(base, (math.cos(a) * 0.2, 1.0, math.sin(a) * 0.2 - 0.5), (math.cos(a), 0, math.sin(a)), 0.22, 0.11, "Plumas"))
for sx in (-1, 1):
    for k in range(3):
        piezas.append(pluma((sx * 0.07, -0.85, 1.8 - k * 0.05), (sx * 0.3, 1.0, 0.35 - k * 0.15), (sx, 0, 0.2), 0.22 - k * 0.03, 0.07, "Plumas"))

# pico curvo en gancho, la mandíbula de abajo, la cera y los ojos
pico = cono((0, -1.08, 1.70), (0, -1.33, 1.67), 0.075, "Pico", 12)
for v in pico.data.vertices:
    t = max(0.0, (-1.08 - v.co.y) / 0.25)
    v.co.z -= 0.14 * t ** 2.4
piezas.append(pico)
piezas.append(cono((0, -1.08, 1.645), (0, -1.25, 1.625), 0.05, "Pico", 10))
piezas.append(elipsoide((0, -1.08, 1.71), (0.08, 0.035, 0.055), "Pico", seg=12, anillos=6))
for sx in (-1, 1):
    piezas.append(elipsoide((sx * 0.1, -1.03, 1.76), (0.032, 0.034, 0.032), "Iris", seg=12, anillos=8))
    piezas.append(elipsoide((sx * 0.117, -1.045, 1.763), (0.017, 0.018, 0.019), "Ojo", seg=10, anillos=6))

cuerpo = unir("Grifo_Cuerpo", piezas)

# ── la cola de león, con su borla; el origen en la grupa para que se balancee ──
raiz_cola = Vector((0, 0.78, 0.98))
cola_p = [piel("Cola", [(0, 0.78, 0.98), (0, 1.12, 0.9), (0, 1.42, 0.66), (0, 1.6, 0.52), (0, 1.76, 0.56)],
               [(0, 1), (1, 2), (2, 3), (3, 4)], [(0.065, 0.065), (0.05, 0.05), (0.04, 0.04), (0.034, 0.034), (0.03, 0.03)], "Pelaje")]
cola_p.append(elipsoide((0, 1.84, 0.59), (0.08, 0.14, 0.08), "Pelaje2", eje_y=(0, 1, 0.3)))
cola = unir("Cola", cola_p, origen=raiz_cola)


# ── las alas: se arman planas (envergadura en +x, hacia atrás en +y, cara en +z) y luego se alzan desde el hombro ──
def ala(sx, nombre):
    hombro = Vector((sx * 0.22, -0.34, 1.3))
    H = Vector((0, 0, 0)); C = Vector((0.6, 0.06, 0.06)); M = Vector((1.2, 0.18, 0.08)); T = Vector((1.62, 0.36, 0.04))
    arriba = Vector((0, -0.12, 1)).normalized()
    partes = [piel("Brazo", [tuple(H), tuple(C), tuple(M), tuple(T)], [(0, 1), (1, 2), (2, 3)],
                   [(0.1, 0.06), (0.07, 0.045), (0.05, 0.035), (0.025, 0.02)], "PlumaClara", sub=1)]
    borde, raiz = [], []      # el borde de fuga (las puntas) y las raíces, para la membrana de debajo

    def remera(base, d, largo, ancho, punta=True):
        d = d.normalized()
        partes.append(pluma(base + Vector((0, 0, random.uniform(-0.006, 0.006))), d, arriba, largo, ancho, "PlumaOscura"))
        if punta:
            partes.append(pluma(base + d * (largo * 0.74) + Vector((0, 0, 0.012)), d, arriba, largo * 0.28, ancho * 0.85, "PlumaPunta"))
        borde.append(base + d * largo * 0.86); raiz.append(base)
    # terciarias (del hombro al codo), secundarias (del codo a la muñeca) y primarias (abanico en la mano)
    for k in range(5):
        t = k / 4
        remera(H.lerp(C, 0.1 + 0.9 * t), Vector((0.05 * t, 1, 0)), 0.46 + 0.08 * t, 0.17, False)
    for k in range(8):
        t = (k + 1) / 8
        remera(C.lerp(M, t), Vector((0.08 + 0.2 * t, 1, 0)), 0.58, 0.17)
    for k in range(9):
        t = k / 8
        ang = math.radians(70 - 62 * t)          # de casi hacia atrás a casi hacia fuera
        remera(M.lerp(T, t), Vector((math.cos(ang), math.sin(ang), 0)), 0.78 - 0.12 * abs(t - 0.4), 0.16)
    # coberteras: dos hileras de plumas cortas y claras encima del brazo
    for fila, (lar, dz, mat) in enumerate(((0.32, 0.03, "PlumaClara"), (0.2, 0.05, "Pelaje"))):
        for k in range(13):
            t = k / 12
            base = (H.lerp(C, t * 2) if t < 0.5 else C.lerp(M, (t - 0.5) * 2)) + Vector((0, 0.02, dz))
            partes.append(pluma(base, Vector((0.1 * t, 1, 0)), arriba, lar, 0.15, mat))
        for k in range(5):
            t = k / 4
            partes.append(pluma(M.lerp(T, t) + Vector((0, 0.02, dz)), Vector((0.5 + 0.4 * t, 1, 0)), arriba, lar * 0.9, 0.13, mat))
    # la membrana: una lámina con grosor bajo las plumas, para que el ala se vea llena
    bm = bmesh.new()
    vs = [(bm.verts.new(r - Vector((0, 0, 0.012))), bm.verts.new(b - Vector((0, 0, 0.012)))) for r, b in zip(raiz, borde)]
    for (r0, b0), (r1, b1) in zip(vs, vs[1:]):
        bm.faces.new((r0, r1, b1, b0))
    lam = objeto_bm("Membrana", bm, ["PlumaOscura"], suave=False)
    so = lam.modifiers.new("Grosor", "SOLIDIFY"); so.thickness = 0.02
    partes.append(lam)
    obj = unir(nombre, partes, origen=(0, 0, 0))
    # alzarla (diedro de 24°), barrerla un poco hacia atrás y ponerla en el hombro; la derecha (−x), en espejo
    me = obj.data
    me.transform(Matrix.Rotation(math.radians(-24), 4, "Y") @ Matrix.Rotation(math.radians(8), 4, "Z"))
    if sx < 0:
        me.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        me.flip_normals()
    obj.location = hombro
    return obj


ala_l = ala(1, "Ala_L")
ala_r = ala(-1, "Ala_R")

# ── marcas ──
zmax = max((cuerpo.matrix_world @ v.co).z for v in cuerpo.data.vertices)
def vacio(n, p):
    e = bpy.data.objects.new(n, None); e.location = p; esc.collection.objects.link(e); return e
marcas = [vacio("Pies", (0, 0, 0)), vacio("Cabeza", (0, -0.93, zmax)), vacio("Frente", (0, -2.0, 0))]
finales = [cuerpo, cola, ala_l, ala_r]
for o in finales:
    md = o.modifiers.new("Bisel", "WEIGHTED_NORMAL") if False else None
print("[Grifo] caras:", {o.name: len(o.data.polygons) for o in finales})

# ── el detalle: texturas propias horneadas, como los héroes (detalle_figuras.py); --sin-detalle, los materiales de antes ──
DETALLE = SALIDA is not None and "--sin-detalle" not in sys.argv
if DETALLE:
    import detalle_figuras as DF
    MAPA = {"Pelaje": (27, (0.7, 0.5, 0.26)), "Pelaje2": (27, (0.52, 0.34, 0.16)), "Vientre": (27, (0.88, 0.76, 0.54)),
            "Plumas": (29, (0.98, 0.96, 0.9)), "PlumaClara": (29, (0.82, 0.62, 0.34)), "PlumaOscura": (29, (0.38, 0.25, 0.13)),
            "PlumaPunta": (29, (0.98, 0.9, 0.7)), "Pico": (16, (0.98, 0.76, 0.24)), "Escamas": (24, (0.95, 0.72, 0.3)),
            "Garras": (16, (0.14, 0.11, 0.1)), "Ojo": (16, (0.04, 0.03, 0.03)), "Iris": (16, (1.0, 0.66, 0.12))}
    for o in finales: DF.desde_materiales(o, MAPA)
    DF.hornear(finales, "grifo", os.path.dirname(SALIDA), tam=2048, cara=None, semilla=77, muestras=12)

# ── renders ──
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    for mo in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: esc.render.engine = mo; break
        except Exception: pass
    try: esc.view_settings.view_transform = "AgX"; esc.view_settings.look = "AgX - Punchy"
    except Exception: pass
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.65, 0.78, 1)
    sl = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sl.data.energy = 4
    sl.rotation_euler = (math.radians(45), 0, math.radians(-40)); esc.collection.objects.link(sl)
    suelo = bmesh.new(); bmesh.ops.create_grid(suelo, x_segments=1, y_segments=1, size=6)
    objeto_bm("Suelo", suelo, ["Vientre"])
    esc.render.resolution_x, esc.render.resolution_y = 1200, 900
    for nombre, pos in (("grifo_tres_cuartos", (-3.6, -4.2, 2.6)), ("grifo_lado", (-5.2, 0.2, 1.5)), ("grifo_juego", (-3.5, -3.5, 5.0))):
        cd = bpy.data.cameras.new("C"); cd.lens = 50
        cam = bpy.data.objects.new("C", cd); esc.collection.objects.link(cam)
        cam.location = pos
        cam.rotation_euler = (Vector((0, 0.2, 1.0)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        esc.camera = cam
        esc.render.filepath = os.path.join(RENDERS, nombre + ".png")
        bpy.ops.render.render(write_still=True)
        print("[Grifo] render", nombre)

if BLEND:
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
if SALIDA:
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    for o in esc.objects: o.select_set(o in finales or o in marcas)
    bpy.ops.export_scene.fbx(filepath=SALIDA, use_selection=True, object_types={"MESH", "EMPTY"}, use_mesh_modifiers=True,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y",
                             mesh_smooth_type="FACE", path_mode="STRIP", embed_textures=False)
    print("[Grifo] FBX:", SALIDA)
