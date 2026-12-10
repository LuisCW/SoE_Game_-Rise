# -*- coding: utf-8 -*-
"""
Convierte un personaje de alta calidad (los modelos de Aria y Nyssa del autor, en Documents/Asterra_Modelos) en una
versión para el juego, en alta calidad (2.ª versión, 23-11-2026):

- se elige el vestuario (colección <Prefijo>_<Ropa>: LegionFenix, LegionLeon, Gala, Rustico); el resto se apaga;
- cuerpo, ropa, ojos y armas: se aplican la pose y los modificadores y cada pieza se reduce con su propio presupuesto
  (la tabla PIEZAS; la cara, la que más): unos 70.000 triángulos en total;
- cada pieza tiene su recuadro en la textura (más densidad para la cara y la coraza) y se hornea solo contra su original;
  la cabeza, los ojos y el cuerpo conservan las UV del autor. Texturas de 4096:
    <id>_color.png   el color base REAL de cada material (se hornea como emisión: el horneado «difuso» de antes ponía
                     negros los metales y obligaba a aclarar todo, lo que lavaba la piel),
    <id>_normal.png  el relieve del modelo alto (pliegues, anillas, repujados, costuras) en espacio tangente,
    <id>_metal.png   R = metálico, A = lisura (1 − rugosidad), como el «Metallic» del shader estándar de Unity (a 2048);
- pestañas: cintas finas con color por vértice;
- pelo: «mechones con textura» (hair cards, como en los juegos): las hebras se agrupan por su recorrido (k-medias sobre
  raíz, mitad y punta), y cada grupo se vuelve una cinta que sigue su recorrido, con el ancho del grupo y una textura de
  hebras con transparencia (<id>_pelo.png). Debajo va un volumen interior más pequeño que tapa los huecos. Las normales de
  las cintas apuntan hacia fuera de la cabeza (luz suave, de volumen) y la dirección de la hebra va en la UV (el juego
  le pone un brillo anisótropo);
- marcas vacías: Frente, Cabeza, Pies, Mano_L / Mano_R y el arma aparte («<id>_Arma», con el origen en la mano).

    blender --background <personaje.blend> --python Herramientas/blender_heroe_juego.py -- <Prefijo> <id> <carpeta_salida> [<renders>] [--ropa <Ropa>] [--sin Lanza,Escudo] [--con Cejas]
        [--pelo 86,33,16:174,82,42] [--cabeza Objeto] [--todo] [--textura 4096] [--mechones 1500] [--sin-horneado] [--solo-uv]

Escribe en <carpeta_salida>: <id>.fbx, <id>_color.png, <id>_normal.png, <id>_metal.png y <id>_pelo.png.
No toca el archivo original (no guarda).
"""
import bpy, bmesh, math, os, sys, random, time
import numpy as np
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree

T0 = time.time()
def log(*a): print("[Heroe %5.0fs]" % (time.time() - T0), *a, flush=True)

argv = sys.argv[sys.argv.index("--") + 1:]
ROPA = None
SIN_HORNEADO = "--sin-horneado" in argv      # reutiliza las texturas ya horneadas (para retocar el pelo sin esperar)
if SIN_HORNEADO: argv.remove("--sin-horneado")
SIN = []          # piezas que no se llevan (por nombre), p. ej. la lanza y el escudo de Nyssa, que en el juego es arquera
if "--ropa" in argv:
    i = argv.index("--ropa"); ROPA = argv[i + 1]; del argv[i:i + 2]
if "--sin" in argv:
    i = argv.index("--sin"); SIN = [x for x in argv[i + 1].split(",") if x]; del argv[i:i + 2]
def opcion(nombre, defecto=None):
    if nombre not in argv: return defecto
    i = argv.index(nombre); v = argv[i + 1]; del argv[i:i + 2]
    return v


CON = [x for x in (opcion("--con") or "").split(",") if x]     # piezas que sí se llevan aunque normalmente se quiten (p. ej. Cejas)
PELO_ARG = opcion("--pelo")           # color del pelo: raíz y punta, en sRGB 0–255: «86,33,16:174,82,42»
CABEZA = opcion("--cabeza")           # nombre del objeto de la cabeza, si no es <Prefijo>_Cabeza
TEX = int(opcion("--textura", "4096"))
TODO = "--todo" in argv               # toma todos los objetos visibles, sin mirar el prefijo
if TODO: argv.remove("--todo")
SOLO_UV = "--solo-uv" in argv
if SOLO_UV: argv.remove("--solo-uv")
SIN_ESQUELETO = "--sin-esqueleto" in argv   # malla rígida, como antes de las animaciones (sin huesos ni pesos)
if SIN_ESQUELETO: argv.remove("--sin-esqueleto")
PREF, ID, SALIDA = argv[0], argv[1], os.path.abspath(argv[2])
RENDERS = os.path.abspath(argv[3]) if len(argv) > 3 else None
os.makedirs(SALIDA, exist_ok=True)
MECHONES = int(opcion("--mechones", "1500"))        # cintas de pelo
TRIS_PELO_BASE = 7000
random.seed(5); np.random.seed(5)

esc = bpy.context.scene
vl = bpy.context.view_layer


def capa(layer, nombre):
    if layer.collection.name == nombre: return layer
    for c in layer.children:
        r = capa(c, nombre)
        if r: return r


def poner(nombre, on):
    """Enciende o apaga una colección entera."""
    c = bpy.data.collections.get(nombre); lc = capa(vl.layer_collection, nombre)
    if not c or not lc: return False
    lc.exclude = False; lc.hide_viewport = not on; c.hide_render = not on; c.hide_viewport = False
    return True


if ROPA:
    # fuera los demás personajes del archivo y los demás vestuarios de este
    for c in list(bpy.data.collections):
        if c.name.endswith("_Base") and c.name != PREF + "_Base": poner(c.name[:-5], False)
        if c.name.startswith(PREF + "_") and c.name not in (PREF + "_Base", PREF + "_Cabello", PREF + "_" + ROPA): poner(c.name, False)
    for sufijo in ("", "_Base", "_Cabello", "_" + ROPA):
        if not poner(PREF + sufijo, True): log("falta la colección", PREF + sufijo)
    # la ropa elegida entera: el autor apaga cada conjunto también pieza a pieza
    for o in list(bpy.data.collections[PREF + "_" + ROPA].all_objects):
        if o is None: continue
        o.hide_render = False; o.hide_viewport = False
        if o.name in vl.objects: o.hide_set(False)
    log("ropa:", ROPA)
vl.update()
dg = bpy.context.evaluated_depsgraph_get()

FUERA = tuple(x for x in ("Teeth", "Tongue", "Pestanas", "Cejas") if x not in CON)      # no se ven a la escala del juego


def nodo(nt, tipo):
    return next((n for n in nt.nodes if n.type == tipo), None) or nt.nodes.new({"BSDF_PRINCIPLED": "ShaderNodeBsdfPrincipled", "BACKGROUND": "ShaderNodeBackground"}[tipo])


def visible(o):
    return o.name in vl.objects and o.visible_get() and not o.hide_render


def en_ropa_ajena(o):
    """Objetos que solo están en otro vestuario (p. ej. la ropa de gala, que el autor deja visible)."""
    cols = [c.name for c in o.users_collection]
    if not ROPA: return False
    propias = {PREF, PREF + "_Base", PREF + "_Cabello", PREF + "_" + ROPA}
    return not any(c in propias for c in cols)


objs = [o for o in esc.objects if visible(o) and (TODO or o.name.startswith(PREF + "_")) and not any(f in o.name for f in FUERA + tuple(SIN))
        and not en_ropa_ajena(o)]
mallas = [o for o in objs if o.type == "MESH"]
curvas_pelo = [o for o in objs if o.type == "CURVES" and "Cejas" not in o.name and "Pestanas" not in o.name]
curvas_viejas = [o for o in objs if o.type == "CURVE"]
curvas_cara = [o for o in esc.objects if o.type == "CURVES" and visible(o) and
               ("Pestanas" in o.name or ("Cejas" in o.name and "Cejas" in CON)) and (TODO or o.name.startswith(PREF + "_"))]
# (en Aria y Nyssa las cejas ya van pintadas en la piel; las hebras de CejasHebras no siguen a la cara y salían descolocadas)
arma_nombres = [o.name for o in mallas if any(k in o.name for k in ("Lanza", "Arco", "Espada", "Hacha", "Vara", "Baston", "Cetro", "Maza", "Daga"))]
log("mallas", len(mallas), "pelo", [(o.name, len(o.data.curves)) for o in curvas_pelo], "armas", arma_nombres)

# ── 0. el esqueleto del autor (para las animaciones del juego) ──
# Cada copia alta guarda los pesos de sus vértices (los 4 huesos que más pesan): de su modificador Armature o, si la pieza
# cuelga de un hueso (la lanza de la mano, los pendientes de la cabeza), todo a ese hueso. Al final se pasan a la malla baja
# por el punto más cercano de su propia pieza, y el esqueleto se exporta con la pose guardada como pose de reposo.
RIG = None if SIN_ESQUELETO else next((o for o in esc.objects if o.type == "ARMATURE" and (TODO or o.name.startswith(PREF))
                                       and any(m.type == "ARMATURE" and m.object == o for x in mallas for m in x.modifiers)), None)
HUESOS = [b.name for b in RIG.data.bones] if RIG else []
IDX_HUESO = {n: i for i, n in enumerate(HUESOS)}
PESOS = {}      # nombre de la copia alta -> (índices n×4, pesos n×4); índice −1 = sin peso


def hueso_padre(o):
    """El hueso del que cuelga un objeto (subiendo por sus padres), o None."""
    while o is not None:
        if o.parent == RIG and o.parent_type == "BONE" and o.parent_bone in IDX_HUESO: return o.parent_bone
        o = o.parent
    return None


def pesos_de(o, me):
    n = len(me.vertices)
    idx = np.full((n, 4), -1, dtype=np.int32); w = np.zeros((n, 4), dtype=np.float32)
    deforma = any(m.type == "ARMATURE" and m.object == RIG and m.show_render for m in o.modifiers)
    if deforma:
        nombres = [g.name for g in o.vertex_groups]
        mapa = [IDX_HUESO.get(x, -1) for x in nombres]
        for i, v in enumerate(me.vertices):
            gs = sorted(((g.weight, mapa[g.group]) for g in v.groups if g.group < len(mapa) and mapa[g.group] >= 0 and g.weight > 0.002), reverse=True)[:4]
            s = sum(x[0] for x in gs)
            for k, (pw, hi) in enumerate(gs): idx[i, k] = hi; w[i, k] = pw / s
    else:
        hb = hueso_padre(o)
        if hb: idx[:, 0] = IDX_HUESO[hb]; w[:, 0] = 1.0
    return idx, w

# ── 1. copias «altas»: la malla tal como se ve (pose y modificadores aplicados), con la misma transformación ──
col_alto = bpy.data.collections.new("Alto"); esc.collection.children.link(col_alto)
altos = []
for o in mallas + curvas_viejas:
    ev = o.evaluated_get(dg)
    try:
        me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
    except Exception as e:
        log("no se pudo convertir", o.name, e); continue
    if len(me.polygons) == 0: continue
    n = bpy.data.objects.new(o.name + "_alto", me)
    n.matrix_world = o.matrix_world.copy()        # misma transformación: las texturas de «Object» siguen en su sitio
    col_alto.objects.link(n)
    altos.append(n)
    if RIG: PESOS[n.name] = pesos_de(o, me)
log("copias", len(altos), "caras", sum(len(a.data.polygons) for a in altos))
if RIG:
    sin = sum(int((PESOS[a.name][0][:, 0] < 0).sum()) for a in altos)
    log("esqueleto", RIG.name, len(HUESOS), "huesos; vértices altos sin peso (irán al más cercano):", sin)

for o in esc.objects:
    if o.users_collection and col_alto not in o.users_collection:
        o.hide_render = True
        if o.name in vl.objects: o.hide_set(True)

cab = next((a for a in altos if a.name.startswith(CABEZA or PREF + "_Cabeza")), None)
if cab:
    zc = [(cab.matrix_world @ v.co).z for v in cab.data.vertices]
    Z_CUELLO = min(zc) - 0.03
    Z_CABEZA = max(zc)
    centro_cab = sum((cab.matrix_world @ v.co for v in cab.data.vertices), Vector()) / len(cab.data.vertices)
else:
    # sin objeto de cabeza: se toma el 14 % de arriba de la figura
    pts = [a.matrix_world @ v.co for a in altos if a.name.replace("_alto", "") not in arma_nombres for v in a.data.vertices]
    z0, Z_CABEZA = min(p.z for p in pts), max(p.z for p in pts)
    Z_CUELLO = Z_CABEZA - 0.14 * (Z_CABEZA - z0)
    arriba = [p for p in pts if p.z >= Z_CUELLO]
    centro_cab = sum(arriba, Vector()) / len(arriba)
    log("AVISO: no hay objeto de cabeza (", CABEZA or PREF + "_Cabeza", "); usa --cabeza para darle más detalle")
log("cuello z=%.3f, cabeza z=%.3f" % (Z_CUELLO, Z_CABEZA))


# ── 2. la versión baja, PIEZA A PIEZA (cuerpo, cabeza, cada prenda…): reducida con su propio presupuesto y con su propio
#      recuadro de textura. Así cada pieza se hornea solo contra su original (la ropa de encima no mancha la de debajo) y
#      Blender no lanza los rayos de 16 millones de píxeles contra las 53 piezas (eran ~15 min por textura) ──
#   nombre contiene → (triángulos máximos, densidad de textura, UV del autor que se conserva o None, salida del rayo en m)
PIEZAS = [
    ("_malla",      (2400, 1.2, None, 0.004)),      # cota de malla de anillas (Adrian): la textura lleva el detalle
    ("Fibula",      (3200, 1.0, None, 0.002)),
    ("Remaches",    (1200, 0.8, None, 0.002)),
    ("Faldones",    (2496, 1.3, None, 0.003)),
    ("_Cabeza",     (18000, 5.5, "UVMap", 0.004)),
    ("_Ojo_",       (1000, 5.0, "MapaUV", 0.002)),
    ("_Body",       (6000, 1.0, None, 0.004)),
    ("Pendiente",   (1400, 1.4, None, 0.002)),
    ("Broche",      (2800, 1.4, None, 0.002)),
    ("Ribetes",     (1800, 1.0, None, 0.002)),
    ("Tahali_Herrajes", (1400, 2.0, None, 0.003)),
    ("Herrajes",    (800, 2.0, None, 0.003)),
    ("Tahali",      (800, 1.6, None, 0.004)),
    ("_Capa",       (6000, 0.42, None, 0.006)),
    ("_Manto",      (5000, 0.75, None, 0.005)),
    ("Bufanda",     (3500, 0.95, None, 0.005)),
    ("Tunica",      (5000, 0.65, None, 0.005)),
    ("Falda",       (3500, 0.75, None, 0.005)),
    ("Coraza",      (6000, 1.5, None, 0.004)),
    ("Hombrera",    (2600, 1.3, None, 0.004)),
    ("Escudo",      (3000, 1.1, None, 0.004)),
    ("Botas",       (2600, 0.9, None, 0.004)),
]


def ajustes(nombre, tris, superficie=0.0):
    if CABEZA and nombre.startswith(CABEZA): return (18000, 5.5, None, 0.004)
    for k, v in PIEZAS:
        if k in nombre: return v
    tope = 1800 if superficie < 0.4 else 8000      # las piezas grandes sin entrada en la tabla no se quedan en nada
    return (int(min(tope, max(400, tris * 0.5))), 1.0, None, 0.003)


def unir(lista, nombre):
    bm = bmesh.new()
    for a in lista:
        me2 = a.data.copy(); me2.transform(a.matrix_world)
        bm.from_mesh(me2); bpy.data.meshes.remove(me2)
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); esc.collection.objects.link(ob)
    return ob


def solo(ob):
    for o in vl.objects: o.select_set(False)
    vl.objects.active = ob; ob.select_set(True)


def reducir(ob, objetivo):
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    if tris <= objetivo: return
    md = ob.modifiers.new("Reducir", "DECIMATE"); md.ratio = objetivo / tris; md.use_collapse_triangulate = True
    solo(ob)
    bpy.ops.object.modifier_apply(modifier="Reducir")


def area(me): return sum(p.area for p in me.polygons)


def superficie(a): return area(a.data) * abs(a.matrix_world.determinant()) ** (2 / 3)


mat_bajo = bpy.data.materials.new("Heroe_Cuerpo"); mat_bajo.use_nodes = True
ntb = mat_bajo.node_tree
img_nodo = ntb.nodes.new("ShaderNodeTexImage")
ntb.nodes.active = img_nodo

def principled(m):
    if m is None or not m.use_nodes: return None
    out = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
    n = out.inputs["Surface"].links[0].from_node if out and out.inputs["Surface"].links else None
    if n is None or n.type != "BSDF_PRINCIPLED": return None
    return n


def liso(m):
    """(color, metal, rugosidad) de un material sin texturas, o None."""
    n = principled(m)
    if n is None or any(n.inputs[k].links for k in ("Base Color", "Metallic", "Roughness", "Normal")): return None
    c = n.inputs["Base Color"].default_value
    return (round(c[0], 4), round(c[1], 4), round(c[2], 4), round(n.inputs["Metallic"].default_value, 3), round(n.inputs["Roughness"].default_value, 3))


# las piezas de materiales lisos (joyas, ribetes, repujados) no se hornean: cada material tiene su muestra de color
MUESTRA = 32
muestras = {}
piezas = []
for a in altos:
    nombre = a.name.replace("_alto", "")
    t0 = sum(len(p.vertices) - 2 for p in a.data.polygons)
    max_tris, dens, uv_autor, salida = ajustes(nombre, t0, superficie(a))
    ob = unir([a], ID + "~" + nombre)
    me = ob.data
    if a.matrix_world.determinant() < 0: me.flip_normals()
    if uv_autor and uv_autor not in [u.name for u in me.uv_layers]: uv_autor = None
    if uv_autor:
        for u in [u.name for u in me.uv_layers]:
            if u != uv_autor: me.uv_layers.remove(me.uv_layers[u])
        me.uv_layers[0].name = "UVJuego"
    else:
        while len(me.uv_layers): me.uv_layers.remove(me.uv_layers[0])
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.00005)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    mats = list(a.data.materials)
    lisos = [liso(m) for m in mats]
    es_lisa = bool(mats) and all(l is not None for l in lisos) and len(muestras) + len(mats) <= 60
    for m in (mats or [mat_bajo]): me.materials.append(m)      # (sin vaciar antes: se perdería el material de cada cara)
    for p in me.polygons: p.use_smooth = True
    reducir(ob, max_tris)
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    indices = [min(p.material_index, max(0, len(mats) - 1)) for p in me.polygons]
    me.materials.clear(); me.materials.append(mat_bajo)
    for p in me.polygons: p.material_index = 0
    if not uv_autor: me.uv_layers.new(name="UVJuego")
    if es_lisa:
        for l in lisos: muestras.setdefault(l, len(muestras))
        at = me.attributes.new("muestra", "INT", "FACE")
        at.data.foreach_set("value", [muestras[lisos[k]] for k in indices])
    for at in [x.name for x in me.color_attributes]: me.color_attributes.remove(me.color_attributes[at])
    piezas.append({"nombre": nombre, "alto": a, "bajo": ob, "peso": area(me) * dens * dens, "uv": uv_autor, "lisa": es_lisa, "salida": salida,
                   "arma": nombre in arma_nombres, "t0": t0, "t1": len(me.polygons)})
log("piezas:", len(piezas), "triángulos", sum(p["t0"] for p in piezas), "->", sum(p["t1"] for p in piezas))


# fuera lo que no se ve (el cuerpo y la túnica bajo la ropa, los reversos cerrados): gasta textura y, al reducir, asomaría.
# Una cara está oculta si todos los rayos de su hemisferio chocan con algo a menos de 12 cm; se deja un anillo de margen
from mathutils.bvhtree import BVHTree
vs, fs = [], []
for p in piezas:
    me = p["bajo"].data; b0 = len(vs)
    vs.extend([v.co.copy() for v in me.vertices])
    fs.extend([tuple(i + b0 for i in q.vertices) for q in me.polygons])
arbol = BVHTree.FromPolygons(vs, fs, all_triangles=True)
DIRS = []
for k in range(40):
    z = 1 - (k + 0.5) * 2 / 40; r = math.sqrt(1 - z * z); a = k * 2.399963
    DIRS.append(Vector((math.cos(a) * r, math.sin(a) * r, z)))
def escapes(o, n, dist):
    """Cuántos de los rayos del hemisferio de n salen libres desde o."""
    k = 0
    for d in DIRS:
        if d.dot(n) < 0.1: continue
        if arbol.ray_cast(o, d, dist)[0] is None: k += 1
    return k


def trozos(bm):
    """Los trozos conexos de una malla (listas de caras)."""
    visto_c = set(); r = []
    for f0 in bm.faces:
        if f0.index in visto_c: continue
        trozo = []; pila = [f0]; visto_c.add(f0.index)
        while pila:
            g = pila.pop(); trozo.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in visto_c: visto_c.add(h.index); pila.append(h)
        r.append(trozo)
    return r


def orientar_alto(alto, bm_bajo):
    """El horneado solo acepta caras de frente: el original de una pieza volteada se voltea igual que ella."""
    bm_bajo.normal_update()
    caras = [g for g in bm_bajo.faces]
    kdc = KDTree(len(caras))
    for i, g in enumerate(caras): kdc.insert(g.calc_center_median(), i)
    kdc.balance()
    m = alto.matrix_world; mn = m.to_3x3().inverted().transposed()
    if m.determinant() < 0: mn = -mn
    bm = bmesh.new(); bm.from_mesh(alto.data); bm.faces.ensure_lookup_table()
    for tr in trozos(bm):
        paso = max(1, len(tr) // 60); voto = 0
        for g in tr[::paso]:
            n = (mn @ g.normal).normalized()
            for _, i, d in kdc.find_n(m @ g.calc_center_median(), 3): voto += n.dot(caras[i].normal) / (0.0005 + d)
        if voto < 0: bmesh.ops.reverse_faces(bm, faces=tr)
    if alto.data.users > 1: alto.data = alto.data.copy()
    bm.to_mesh(alto.data); bm.free()


volteadas = []
for p in piezas:
    if p["uv"]: continue
    me = p["bajo"].data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    # a) orientación: en cada trozo conexo, la cara buena es la que da a más espacio abierto (el autor trabaja sin ocultar
    #    reversos y alguna pieza, como el tahalí, tiene las normales hacia dentro)
    n_volt = 0
    for trozo in trozos(bm):
        paso = max(1, len(trozo) // 40); sal = 0
        for g in trozo[::paso]:
            c = g.calc_center_median()
            sal += (escapes(c + g.normal * 0.0008, g.normal, 3.0) - escapes(c - g.normal * 0.0008, -g.normal, 3.0)) * g.calc_area()
        if sal < 0:
            bmesh.ops.reverse_faces(bm, faces=trozo); n_volt += len(trozo)
    if n_volt:
        volteadas.append((p["nombre"], n_volt, len(bm.faces)))
        orientar_alto(p["alto"], bm)
    # b) caras ocultas
    if not p["arma"]:
        visto = [escapes(g.calc_center_median() + g.normal * 0.0012, g.normal, 0.12) > 0 for g in bm.faces]
        vis_v = set(v.index for g in bm.faces if visto[g.index] for v in g.verts)
        fuera = [g for g in bm.faces if not any(v.index in vis_v for v in g.verts)]
        if fuera and len(fuera) < len(bm.faces): bmesh.ops.delete(bm, geom=fuera, context="FACES")
    bm.to_mesh(me); bm.free()
    p["t1"] = len(me.polygons)
log("normales volteadas:", volteadas)
for p in piezas:
    d = ajustes(p["nombre"], p["t0"])[1]; p["peso"] = area(p["bajo"].data) * d * d
log("sin lo oculto:", sum(p["t1"] for p in piezas), "triángulos; muestras lisas:", len(muestras))


# el lado (potencia de dos) del recuadro de cada pieza: el mayor que deje todas dentro de la textura
def lados(k):
    r = []
    for p in texturizadas:
        l = k * math.sqrt(p["peso"])
        r.append(int(min(2048, max(128, 2 ** round(math.log2(max(1.0, l)))))))
    return r


texturizadas = [p for p in piezas if not p["lisa"]]
LADO_MUESTRAS = 256      # 8 × 8 muestras
k0, k1 = 10.0, 100000.0
for _ in range(60):
    km = math.sqrt(k0 * k1)
    if sum(l * l for l in lados(km)) + LADO_MUESTRAS ** 2 <= TEX * TEX: k0 = km
    else: k1 = km
for p, l in zip(texturizadas, lados(k0)): p["lado"] = l
bloque = {"lado": LADO_MUESTRAS, "nombre": "(muestras lisas)", "t0": 0, "t1": 0}
# los recuadros, de mayor a menor en orden de Morton: encajan sin huecos
cursor = 0
for p in sorted(texturizadas + [bloque], key=lambda q: -q["lado"]):
    x = y = 0
    for b in range(16):
        x |= ((cursor >> (2 * b)) & 1) << b; y |= ((cursor >> (2 * b + 1)) & 1) << b
    p["x"], p["y"] = x * 64, y * 64
    cursor += (p["lado"] // 64) ** 2
log("textura ocupada: %.0f %%" % (100.0 * cursor * 64 * 64 / (TEX * TEX)))
for p in sorted(texturizadas, key=lambda q: -q["lado"]):
    log("   ", p["nombre"], p["t0"], "->", p["t1"], "tris, recuadro", p["lado"])

# UV de cada pieza en su propio recuadro 0–1
for p in texturizadas:
    solo(p["bajo"])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    if not p["uv"]:
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.0, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
        bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.select_all(action="SELECT")
    m_px = 3.0 if p["lado"] <= 128 else (4.0 if p["lado"] <= 512 else 6.0)
    bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", scale=True, margin_method="FRACTION", margin=m_px / p["lado"], shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
log("UV listas")
if SOLO_UV: sys.exit(0)

# ── 3. horneados: color base, metálico/rugosidad y normales, del modelo alto al bajo ──
NOMBRE_ENTRADA = {"color": "Base Color", "metal": "Metallic", "rugosidad": "Roughness"}
POR_DEFECTO = {"color": (0.5, 0.5, 0.5), "metal": (0.0, 0.0, 0.0), "rugosidad": (0.6, 0.6, 0.6)}
originales = {}   # material -> (nodo de salida, socket original de la superficie)


def fuente(nt, nd, que, prof=0):
    """Devuelve (socket, None) o (None, valor) con el color base / metálico / rugosidad de un nodo de sombreado."""
    if nd is None or prof > 8: return None, POR_DEFECTO[que]
    t = nd.type
    def entrada(nombre):
        inp = nd.inputs.get(nombre)
        if inp is None: return None, POR_DEFECTO[que]
        if inp.links: return inp.links[0].from_socket, None
        v = inp.default_value
        try: v = tuple(v)[:3]
        except TypeError: v = (v, v, v)
        return None, v
    if t == "BSDF_PRINCIPLED": return entrada(NOMBRE_ENTRADA[que])
    if t in ("MIX_SHADER", "ADD_SHADER"):
        i0 = 1 if t == "MIX_SHADER" else 0
        a = nd.inputs[i0].links[0].from_node if nd.inputs[i0].links else None
        b = nd.inputs[i0 + 1].links[0].from_node if nd.inputs[i0 + 1].links else None
        fa, va = fuente(nt, a, que, prof + 1)
        fb, vb = fuente(nt, b, que, prof + 1)
        if a is None or a.type in ("BSDF_TRANSPARENT", "HOLDOUT"): return fb, vb
        if b is None or b.type in ("BSDF_TRANSPARENT", "HOLDOUT"): return fa, va
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.label = "_horneado"
        fac = next(s for s in mx.inputs if s.identifier == "Factor_Float")
        sa = next(s for s in mx.inputs if s.identifier == "A_Color")
        sb = next(s for s in mx.inputs if s.identifier == "B_Color")
        if t == "MIX_SHADER":
            if nd.inputs[0].links: nt.links.new(nd.inputs[0].links[0].from_socket, fac)
            else: fac.default_value = nd.inputs[0].default_value
        else: fac.default_value = 0.0
        for s, f, v in ((sa, fa, va), (sb, fb, vb)):
            if f is not None: nt.links.new(f, s)
            else: s.default_value = (v[0], v[1], v[2], 1)
        return next(s for s in mx.outputs if s.identifier == "Result_Color"), None
    if que == "color":
        for nombre in ("Color", "Base Color"):
            if nd.inputs.get(nombre) is not None: return entrada(nombre)
    if que == "rugosidad" and nd.inputs.get("Roughness") is not None: return entrada("Roughness")
    return None, POR_DEFECTO[que]


def preparar(que):
    """Cambia la salida de cada material alto por una emisión con el dato pedido."""
    hechos = set()
    for a in altos:
        for m in a.data.materials:
            if m is None or m.name in hechos or not m.use_nodes: continue
            hechos.add(m.name)
            nt = m.node_tree
            for n in [n for n in nt.nodes if n.label in ("_horneado", "_emision")]: nt.nodes.remove(n)
            out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) \
                or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
            if out is None: continue
            if m.name not in originales:
                originales[m.name] = out.inputs["Surface"].links[0].from_node if out.inputs["Surface"].links else None
            src = originales[m.name]
            em = nt.nodes.new("ShaderNodeEmission"); em.label = "_emision"; em.inputs["Strength"].default_value = 1.0
            if que == "metal_rugosidad":
                # los dos en un horneado: metálico en R, rugosidad en G
                cmb = nt.nodes.new("ShaderNodeCombineColor"); cmb.label = "_horneado"
                for canal, q2 in (("Red", "metal"), ("Green", "rugosidad")):
                    f, v = fuente(nt, src, q2)
                    if f is not None: nt.links.new(f, cmb.inputs[canal])
                    else: cmb.inputs[canal].default_value = v[0]
                cmb.inputs["Blue"].default_value = 0.0
                nt.links.new(cmb.outputs["Color"], em.inputs["Color"])
            else:
                f, v = fuente(nt, src, que)
                if f is not None: nt.links.new(f, em.inputs["Color"])
                else: em.inputs["Color"].default_value = (v[0], v[1], v[2], 1)
            nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
            # el desplazamiento del material moveria la superficie en el horneado de emision: fuera
            if out.inputs.get("Displacement") is not None and out.inputs["Displacement"].links:
                nt.links.remove(out.inputs["Displacement"].links[0])


def restaurar():
    for nombre, src in originales.items():
        m = bpy.data.materials[nombre]; nt = m.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None) \
            or next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        for n in [n for n in nt.nodes if n.label in ("_horneado", "_emision")]: nt.nodes.remove(n)
        if src is not None and out is not None:
            salida = src.outputs[0] if src.outputs else None
            if salida is not None: nt.links.new(salida, out.inputs["Surface"])


esc.render.engine = "CYCLES"
esc.cycles.device = "CPU"
esc.cycles.samples = 1
esc.cycles.use_denoising = False
esc.render.bake.margin_type = "EXTEND"
for a in altos: a.hide_set(False); a.hide_render = True
for p in piezas: p["bajo"].hide_render = True


def rellenar(b, hecho):
    """Extiende los píxeles horneados sobre los vacíos (para los mipmaps y los rayos fallados)."""
    b, hecho = b.copy(), hecho.copy()
    for _ in range(24):
        if hecho.all(): break
        suma = np.zeros_like(b); n = np.zeros(hecho.shape, dtype=np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            h2 = np.roll(hecho, (dy, dx), (0, 1)); n += h2
            suma += np.roll(b, (dy, dx), (0, 1)) * h2[..., None]
        nuevo = ~hecho & (n > 0)
        b[nuevo] = suma[nuevo] / n[nuevo][:, None]
        hecho |= nuevo
    if not hecho.all(): b[~hecho] = b[hecho].mean(0)
    return b


def hornear(nombre, tipo, divisor=1, **extra):
    """Hornea cada pieza en su recuadro y devuelve la textura completa (numpy, lado × lado × 4)."""
    lado_t = TEX // divisor
    atlas = np.zeros((lado_t, lado_t, 4), dtype=np.float32); atlas[..., 3] = 1
    if tipo == "NORMAL": atlas[..., :3] = (0.5, 0.5, 1.0)
    t1 = time.time()
    for p in texturizadas:
        l = p["lado"] // divisor
        img = bpy.data.images.new("_pieza", l, l, alpha=True, float_buffer=False)
        img.generated_color = (0, 0, 0, 0)
        if nombre != "color": img.colorspace_settings.name = "Non-Color"
        img_nodo.image = img
        for o in vl.objects: o.select_set(False)
        p["alto"].hide_render = False; p["bajo"].hide_render = False
        p["alto"].select_set(True); p["bajo"].select_set(True); vl.objects.active = p["bajo"]
        t_p = time.time()
        bpy.ops.object.bake(type=tipo, use_selected_to_active=True, cage_extrusion=p["salida"], max_ray_distance=p["salida"] * 4,
                            margin=max(3, l // 128), use_clear=False, **extra)
        if time.time() - t_p > 20 or (nombre == "color" and os.environ.get("HEROE_TIEMPOS")): log("   horneado lento:", p["nombre"], "%.0f s" % (time.time() - t_p), "(alto", len(p["alto"].data.polygons), "caras)")
        p["alto"].hide_render = True; p["bajo"].hide_render = True
        b = np.empty(l * l * 4, dtype=np.float32); img.pixels.foreach_get(b)
        x, y = p["x"] // divisor, p["y"] // divisor
        b = b.reshape(l, l, 4)
        hecho = b[..., 3] > 0.5
        if divisor == 1: p["cubierto"] = round(float(hecho.mean()), 2)
        if hecho.any(): b = rellenar(b, hecho)
        b[..., 3] = 1
        atlas[y:y + l, x:x + l] = b
        img_nodo.image = None; bpy.data.images.remove(img)
    m = MUESTRA // divisor
    for v, k in muestras.items():
        x, y = bloque["x"] // divisor + (k % 8) * m, bloque["y"] // divisor + (k // 8) * m
        if nombre == "color":
            atlas[y:y + m, x:x + m, :3] = [12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055 for c in v[:3]]
        elif nombre == "metal_rugosidad": atlas[y:y + m, x:x + m, :3] = (v[3], v[4], 0)
    log("horneado", nombre, "en %.0f s" % (time.time() - t1), "cubierto:", {p["nombre"]: p.get("cubierto") for p in texturizadas} if nombre == "color" else "")
    return atlas


def guardar(nombre, destino, pixeles, no_color=False, alfa=False):
    h, w = pixeles.shape[:2]
    img = bpy.data.images.new(nombre, w, h, alpha=alfa)
    if no_color: img.colorspace_settings.name = "Non-Color"
    if alfa: img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(pixeles.astype(np.float32).ravel())
    img.filepath_raw = destino; img.file_format = "PNG"; img.save()
    log("textura", destino)
    return img


def ruta(s): return os.path.join(SALIDA, ID + "_" + s + ".png")


TEX_MR = TEX // 2   # metal y lisura no necesitan tanto detalle
if SIN_HORNEADO:
    def cargar(s, nc):
        im = bpy.data.images.load(ruta(s))
        if nc: im.colorspace_settings.name = "Non-Color"
        return im
    img_color, img_mr, img_normal = cargar("color", False), cargar("metal", True), cargar("normal", True)
    img_mr.alpha_mode = "CHANNEL_PACKED"
else:
    preparar("color"); px = hornear("color", "EMIT")
    preparar("metal_rugosidad"); pm = hornear("metal_rugosidad", "EMIT", 2)
    restaurar()
    pn = hornear("normal", "NORMAL", normal_space="TANGENT")
    # color: una pizca más de luz en las sombras (los paños oscuros de la legión), sin lavar la piel
    rgb = np.clip(px[..., :3], 0, 1)
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    lum2 = lum ** 0.9
    rgb = rgb * (lum2 / np.maximum(lum, 1e-4))[..., None]
    px[..., :3] = np.clip(rgb, 0, 1); px[..., 3] = 1
    log("luminancia media", round(float(lum.mean()), 3), "->", round(float(lum2.mean()), 3))
    img_color = guardar(ID + "_color", ruta("color"), px)
    mr = np.zeros((TEX_MR, TEX_MR, 4), dtype=np.float32)
    mr[..., 0] = mr[..., 1] = mr[..., 2] = np.clip(pm[..., 0], 0, 1)
    mr[..., 3] = np.clip(1.0 - pm[..., 1], 0, 1)
    img_mr = guardar(ID + "_metal", ruta("metal"), mr, True, True)
    img_normal = guardar(ID + "_normal", ruta("normal"), pn, True)

# las UV de cada pieza pasan a su recuadro y las piezas se juntan: el cuerpo (con la ropa) y, aparte, el arma
for p in piezas:
    me = p["bajo"].data
    uvd = me.uv_layers["UVJuego"].data
    if p["lisa"]:
        # todas las caras de un material, en el centro de su muestra (un triangulito, para que la tangente exista)
        k = np.empty(len(me.polygons), dtype=np.int32); me.attributes["muestra"].data.foreach_get("value", k)
        base = np.stack([bloque["x"] + (k % 8 + 0.5) * MUESTRA, bloque["y"] + (k // 8 + 0.5) * MUESTRA], 1)
        b = base[:, None, :] + np.array([[-3, -3], [3, -3], [0, 3]], dtype=np.float32)[None]
        uvd.foreach_set("uv", (b / TEX).astype(np.float32).ravel())
        me.attributes.remove(me.attributes["muestra"])
        continue
    b = np.empty(len(uvd) * 2, dtype=np.float32); uvd.foreach_get("uv", b); b = b.reshape(-1, 2)
    b = (b * p["lado"] + np.array([p["x"], p["y"]], dtype=np.float32)) / TEX
    uvd.foreach_set("uv", b.astype(np.float32).ravel())


def baricentricas(q, a, b, c):
    v0, v1, v2 = b - a, c - a, q - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14: return (1.0, 0.0, 0.0)
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return (max(0.0, 1 - v - w), max(0.0, v), max(0.0, w))


def top4(acc):
    """{hueso: peso} -> los 4 que más pesan, normalizados."""
    gs = sorted(((pw, h) for h, pw in acc.items() if pw > 0.002), reverse=True)[:4]
    s = sum(x[0] for x in gs)
    return [(h, pw / s) for pw, h in gs] if s > 0 else []


def pesos_bajos(p):
    """Los pesos de la malla baja de una pieza: los del punto más cercano de SU copia alta (interpolados en el triángulo).
    Por pieza, no contra todo el cuerpo: así la manga no toma los pesos del torso que roza."""
    a = p["alto"]; ia, wa = PESOS[a.name]
    me_a = a.data; me_a.calc_loop_triangles()
    co = np.empty(len(me_a.vertices) * 3, np.float32); me_a.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    mw = np.array(a.matrix_world, np.float32); co = co @ mw[:3, :3].T + mw[:3, 3]
    tri = np.empty(len(me_a.loop_triangles) * 3, np.int32); me_a.loop_triangles.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
    me = p["bajo"].data; n = len(me.vertices)
    idx = np.full((n, 4), -1, np.int32); w = np.zeros((n, 4), np.float32)
    if (ia[:, 0] < 0).all() or len(tri) == 0: return idx, w
    if (ia[:, 1:] < 0).all() and (ia[:, 0] == ia[0, 0]).all():      # pieza rígida (cuelga de un hueso): no hace falta buscar
        idx[:, 0] = ia[0, 0]; w[:, 0] = 1.0; return idx, w
    arbol_a = BVHTree.FromPolygons([tuple(x) for x in co.tolist()], [tuple(x) for x in tri.tolist()], all_triangles=True)
    bco = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", bco); bco = bco.reshape(-1, 3)
    for i in range(n):
        loc, _, f, _ = arbol_a.find_nearest(Vector(bco[i].tolist()))
        if f is None: continue
        t = tri[f]
        bc = baricentricas(np.array(loc, np.float32), co[t[0]], co[t[1]], co[t[2]])
        acc = {}
        for k in range(3):
            for j in range(4):
                h = ia[t[k], j]
                if h >= 0: acc[h] = acc.get(h, 0.0) + bc[k] * wa[t[k], j]
        for j, (h, pw) in enumerate(top4(acc)): idx[i, j] = h; w[i, j] = pw
    return idx, w


# Faldas, faldones y lo que va sobre ellos (remaches, repujados, la túnica): el autor los pesa casi enteros a los muslos
# y, al andar, se abrían en cuña entre las piernas como tablas. En toda prenda que no vaya ceñida a la pierna, parte del
# peso de las piernas pasa a la pelvis: acompañan a la pierna, pero cuelgan. (Por nombre de pieza, sin mayúsculas.)
CENIDAS = ("body", "cuerpo", "calza", "bota", "empeine", "zapato", "greba", "rodillera", "pierna", "pie")
FALDA_PIERNA = 0.5          # lo que conservan de las piernas (1 = como el autor)


def faldas(p, idx, w):
    nom = p["nombre"].lower()
    if any(k in nom for k in CENIDAS) or "pelvis" not in IDX_HUESO: return idx, w
    piernas = {IDX_HUESO[h] for h in IDX_HUESO if h.split("_")[0] in ("thigh", "calf", "foot", "ball")}
    pel = IDX_HUESO["pelvis"]
    cambiadas = 0
    for i in range(len(idx)):
        if not any(idx[i, j] in piernas for j in range(4) if idx[i, j] >= 0): continue
        cambiadas += 1
        acc = {}
        for j in range(4):
            h = idx[i, j]
            if h < 0: continue
            if h in piernas:
                acc[h] = acc.get(h, 0) + w[i, j] * FALDA_PIERNA
                acc[pel] = acc.get(pel, 0) + w[i, j] * (1 - FALDA_PIERNA)
            else: acc[h] = acc.get(h, 0) + w[i, j]
        idx[i] = -1; w[i] = 0
        for j, (h, pw) in enumerate(top4(acc)): idx[i, j] = h; w[i, j] = pw
    if cambiadas: log("  colgante", p["nombre"], cambiadas, "vértices con", int(FALDA_PIERNA * 100), "% del peso de las piernas")
    return idx, w


def rellenar(ob, idx, w):
    """Los vértices sin peso toman los de su vecino con peso más cercano."""
    falta = np.where(idx[:, 0] < 0)[0]
    if len(falta) == 0: return
    hay = np.where(idx[:, 0] >= 0)[0]
    if len(hay) == 0:
        idx[:, 0] = IDX_HUESO.get("pelvis", 0); w[:, 0] = 1; return
    kd = KDTree(len(hay))
    for k, i in enumerate(hay): kd.insert(ob.data.vertices[int(i)].co, k)
    kd.balance()
    for i in falta:
        _, k, _ = kd.find(ob.data.vertices[int(i)].co)
        idx[i] = idx[hay[k]]; w[i] = w[hay[k]]
    log("  ", ob.name, len(falta), "vértices sin peso: copiados del vecino")


def poner_pesos(ob, idx, w):
    """Escribe los pesos como grupos de vértices con el nombre de cada hueso."""
    rellenar(ob, idx, w)
    # fuera los pesos que la malla trae de las copias altas: son índices de los grupos del objeto ORIGINAL y, al crear los
    # grupos nuevos, pasarían a apuntar a otros huesos (salían pies movidos por la clavícula y el pulgar)
    bm = bmesh.new(); bm.from_mesh(ob.data)
    for capa_d in list(bm.verts.layers.deform): bm.verts.layers.deform.remove(capa_d)
    bm.to_mesh(ob.data); bm.free()
    ob.vertex_groups.clear()
    grupos = {}
    for i in range(len(idx)):
        for j in range(4):
            h = idx[i, j]
            if h < 0 or w[i, j] <= 0: continue
            g = grupos.get(h)
            if g is None: g = grupos[h] = ob.vertex_groups.new(name=HUESOS[h])
            g.add([i], float(w[i, j]), "REPLACE")
    log("  ", ob.name, "pesos en", len(grupos), "huesos")


def juntar(lista, nombre):
    ob = unir([p["bajo"] for p in lista], nombre)
    ob.data.materials.append(mat_bajo)
    for q in ob.data.polygons: q.use_smooth = True; q.material_index = 0
    if RIG:
        pz = [faldas(p, *pesos_bajos(p)) for p in lista]
        idx = np.concatenate([x[0] for x in pz]); w = np.concatenate([x[1] for x in pz])
        if len(idx) != len(ob.data.vertices):
            log("AVISO: los vértices no cuadran al juntar", nombre, len(idx), len(ob.data.vertices)); idx = np.full((len(ob.data.vertices), 4), -1, np.int32); w = np.zeros(idx.shape, np.float32)
        poner_pesos(ob, idx, w)
    return ob


bajo = juntar([p for p in piezas if not p["arma"]], ID + "_Cuerpo")
partes_bajas = [bajo]
arma = None
if any(p["arma"] for p in piezas):
    arma = juntar([p for p in piezas if p["arma"]], ID + "_Arma")
    partes_bajas.append(arma)
for p in piezas: bpy.data.objects.remove(p["bajo"])
log("cuerpo:", len(bajo.data.polygons), "triángulos; arma:", len(arma.data.polygons) if arma else 0)

# ── 4. el pelo: mechones con textura (hair cards) y un volumen interior ──
PELO = {"Aria": ((86, 33, 16), (174, 82, 42)), "Nyssa": ((92, 36, 17), (188, 92, 46))}
raiz_s, punta_s = PELO.get(PREF, ((62, 42, 28), (128, 92, 62)))      # castaño si no se dice otra cosa
if PELO_ARG: raiz_s, punta_s = [tuple(float(x) for x in c.split(",")) for c in PELO_ARG.split(":")]
lin = lambda c: np.array([(x / 255.0) ** 2.2 for x in c], dtype=np.float32)
raiz_c, punta_c = lin(raiz_s), lin(punta_s)
R = 48   # puntos por hebra remuestreada (la trenza necesita muchos; las cintas rectas se aligeran luego)


def hebras(o, minimo=0.006):
    """Las hebras de un objeto de pelo, remuestreadas a R puntos por longitud (mundo), y sus longitudes."""
    d = o.data
    n = len(d.curves)
    pos = np.zeros(len(d.points) * 3, dtype=np.float32)
    d.attributes["position"].data.foreach_get("vector", pos); pos = pos.reshape(-1, 3)
    mw = np.array(o.matrix_world, dtype=np.float32)
    pos = pos @ mw[:3, :3].T + mw[:3, 3]
    offs = np.zeros(n + 1, dtype=np.int32); d.curve_offset_data.foreach_get("value", offs)
    out = np.zeros((n, R, 3), dtype=np.float32); largos = np.zeros(n, dtype=np.float32); ok = np.zeros(n, dtype=bool)
    ts = np.linspace(0, 1, R)
    for i in range(n):
        p = pos[offs[i]:offs[i + 1]]
        if len(p) < 2: continue
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        L = s[-1]
        if L < minimo: continue
        q = ts * L
        out[i] = np.stack([np.interp(q, s, p[:, k]) for k in range(3)], axis=1)
        largos[i] = L; ok[i] = True
    return out[ok], largos[ok]


def kmedias(X, k, iters=10):
    c = X[np.random.choice(len(X), k, replace=False)].copy()
    xx = (X * X).sum(1)[:, None]
    for _ in range(iters):
        d = xx - 2 * X @ c.T + (c * c).sum(1)[None, :]
        e = d.argmin(1)
        for j in range(k):
            m = e == j
            if m.any(): c[j] = X[m].mean(0)
            else: c[j] = X[np.random.randint(len(X))]
    d = xx - 2 * X @ c.T + (c * c).sum(1)[None, :]
    return d.argmin(1)


def hacia_fuera(p):
    """Dirección «hacia fuera»: desde el centro de la cabeza arriba; desde el eje vertical del cuerpo más abajo."""
    eje = np.array([centro_cab.x, centro_cab.y, min(p[2], centro_cab.z)], dtype=np.float32)
    v = p - eje
    n = np.linalg.norm(v)
    return v / n if n > 1e-6 else np.array([0, -1, 0], dtype=np.float32)


todas = [(o, *hebras(o)) for o in curvas_pelo if "Suelta" not in o.name]
todas = [t for t in todas if len(t[1])]
pelo = pelo_base = None
if not todas: log("sin pelo de curvas (CURVES): calvo, o el pelo es malla y va con el cuerpo")
if todas:
    # densidad del pelo: un mechón es tan ancho como hebras haya alrededor (los pelillos sueltos no se vuelven tiras)
    _pts = np.concatenate([H[::3, ::4].reshape(-1, 3) for _, H, _ in todas if len(H)])
    kd_h = KDTree(len(_pts))
    for i, q in enumerate(_pts): kd_h.insert(tuple(map(float, q)), i)
    kd_h.balance()
    _mu = [len(kd_h.find_range(tuple(map(float, _pts[i])), 0.008)) for i in np.random.choice(len(_pts), min(600, len(_pts)), replace=False)]
    DENS_REF = max(1.5, float(np.median(_mu)))
    log("densidad de pelo de referencia:", DENS_REF)


    def densidad(p): return len(kd_h.find_range(tuple(map(float, p)), 0.008)) / DENS_REF


    def reparto(o):
        """Los recogidos (trenzas finas) necesitan más mechones por hebra; el relleno de la coronilla, menos."""
        if any(k in o.name for k in ("Cruces", "Giros", "Atado")): return 4.0
        if any(k in o.name for k in ("Coronilla", "Nacimiento")): return 0.5
        return 1.0


    total = sum(len(h) for _, h, _ in todas)
    log("hebras de pelo:", total)
    if total < 12 * MECHONES:
        MECHONES = max(60, total // 12)      # con pocas hebras, menos mechones y más anchos: uno por hebra deja calvas
        log("AVISO: pocas hebras; mechones:", MECHONES)
    verts, caras, uvs, cols, normales = [], [], [], [], []
    puntos_kd, valores_kd = [], []
    n_mech = 0
    for o, H, L in todas:
        if len(H) == 0: continue
        k = int(max(8, min(len(H), round(MECHONES * len(H) * reparto(o) / total))))
        # el recorrido entero, no solo raíz, mitad y punta: en la trenza, tres cabos distintos comparten raíz y punta
        X = H[:, ::4].reshape(len(H), -1) * 0.35
        et = kmedias(X, k) if k < len(H) else np.arange(len(H))
        for j in range(k):
            m = et == j
            if not m.any(): continue
            G = H[m]
            camino = G.mean(0)                                  # R × 3
            tang = np.gradient(camino, axis=0)
            tang /= np.maximum(np.linalg.norm(tang, axis=1, keepdims=True), 1e-6)
            dev = G - camino[None]
            dev -= (dev * tang[None]).sum(2, keepdims=True) * tang[None]         # solo lo perpendicular
            disp = np.sqrt((dev ** 2).sum(2).mean(0))                               # R
            var = random.uniform(-0.16, 0.2)
            base = len(verts)
            # solo los puntos que hacen falta: los que dejan el recorrido a menos de 1,5 mm
            usar = list(range(R))
            for nn in (6, 8, 12, 16, 24):
                idx = np.round(np.linspace(0, R - 1, nn)).astype(int)
                rec = np.stack([np.interp(np.arange(R), idx, camino[idx, kk]) for kk in range(3)], 1)
                if np.linalg.norm(rec - camino, axis=1).max() < 0.0015: usar = list(idx); break
            for ir, r in enumerate(usar):
                t = r / (R - 1)
                fuera = hacia_fuera(camino[r])
                lado = np.cross(tang[r], fuera); nl = np.linalg.norm(lado)
                lado = lado / nl if nl > 1e-6 else np.array([1, 0, 0], dtype=np.float32)
                nrm = np.cross(lado, tang[r]); nrm /= max(np.linalg.norm(nrm), 1e-6)
                if np.dot(nrm, fuera) < 0: nrm = -nrm
                lleno = float(np.clip(densidad(camino[r]) * 2.5, 0.0, 1.0)) * min(1.0, len(G) / 10.0)
                ancho = float(np.clip(2.4 * disp[r] + 0.004 * lleno, 0.0012 + 0.0038 * lleno, 0.002 + 0.026 * lleno)) * (1.0 - 0.45 * t ** 1.5)
                centro = camino[r] + nrm * 0.0025
                for s in (-1, 1):
                    verts.append(centro + lado * ancho * 0.5 * s)
                    uvs.append((0.0 if s < 0 else 1.0, t))
                    normales.append(nrm)
                    c = (raiz_c + (punta_c - raiz_c) * min(1.0, 0.1 + 0.9 * t)) * (1.0 + var)
                    cols.append((min(1, c[0]), min(1, c[1]), min(1, c[2]), 1.0))
                puntos_kd.append(camino[r]); valores_kd.append((t, var))
                if ir > 0:
                    a = base + (ir - 1) * 2
                    caras.append((a, a + 1, a + 3, a + 2))
            n_mech += 1
    log("mechones:", n_mech, "caras", len(caras))
    me_p = bpy.data.meshes.new(ID + "_Pelo")
    me_p.from_pydata([tuple(map(float, v)) for v in verts], [], caras)
    me_p.update()
    uvl = me_p.uv_layers.new(name="UVPelo")
    lvp = np.empty(len(me_p.loops), dtype=np.int64); me_p.loops.foreach_get("vertex_index", lvp)
    uvl.data.foreach_set("uv", np.array(uvs, dtype=np.float32)[lvp].ravel())
    atr = me_p.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    atr.data.foreach_set("color", np.array(cols, dtype=np.float32).ravel())
    for p in me_p.polygons: p.use_smooth = True
    me_p.normals_split_custom_set_from_vertices([tuple(map(float, n)) for n in normales])
    pelo = bpy.data.objects.new(ID + "_Pelo", me_p); esc.collection.objects.link(pelo)

    # textura de hebras (gris en RGB, transparencia en A): hebras finas onduladas, algunas más cortas, bordes más ralos
    TW, TH = 512, 1024
    uu = np.arange(TW, dtype=np.float32)[None, :] + 0.5
    vv = (np.arange(TH, dtype=np.float32)[:, None] + 0.5) / TH
    alfa = np.zeros((TH, TW), dtype=np.float32); brillo = np.full((TH, TW), 0.55, dtype=np.float32)
    rng = np.random.default_rng(7)
    for _ in range(190):
        u0 = rng.uniform(0.04, 0.96) * TW
        if abs(u0 / TW - 0.5) > 0.38 and rng.random() < 0.5: continue
        an = rng.uniform(1.6, 3.4)
        ond = rng.uniform(2.0, 7.0) * np.sin(vv * rng.uniform(6, 16) + rng.uniform(0, 6.28))
        fin = rng.uniform(0.72, 1.0)
        cob = np.exp(-((uu - u0 - ond) / an) ** 2) * np.clip((fin - vv) / 0.08, 0, 1)
        b = rng.uniform(0.82, 1.1)
        mas = cob > alfa
        brillo = np.where(mas, b * (0.85 + 0.15 * np.cos(vv * 40 + u0)), brillo)
        alfa = np.maximum(alfa, cob)
    alfa *= np.clip(vv / 0.03, 0.6, 1.0)
    tex_pelo = np.zeros((TH, TW, 4), dtype=np.float32)
    tex_pelo[..., 0] = tex_pelo[..., 1] = tex_pelo[..., 2] = np.clip(brillo, 0, 1)
    tex_pelo[..., 3] = np.clip(alfa * 1.15, 0, 1)
    img_pelo = guardar(ID + "_pelo", ruta("pelo"), tex_pelo, False, True)

    # volumen interior: tubos más finos fundidos con vóxeles, encogido para quedar debajo de los mechones
    cu = bpy.data.curves.new("PeloTubos", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.0032; cu.bevel_resolution = 0; cu.resolution_u = 1; cu.use_fill_caps = True
    for o, H, L in todas:
        paso = max(1, len(H) // max(1, int(6000 * len(H) / total)))
        for h in H[::paso]:
            # solo los tramos con pelo alrededor: los pelillos sueltos no hacen volumen
            denso = np.repeat([densidad(h[kk]) >= 0.45 for kk in range(0, R, 4)], 4)[:R]
            ini = 0
            while ini < R:
                if not denso[ini]: ini += 1; continue
                fin = ini
                while fin < R and denso[fin]: fin += 1
                if fin - ini >= 4:
                    sp = cu.splines.new("POLY"); sp.points.add(fin - ini - 1)
                    for kk in range(ini, fin):
                        p = h[kk]
                        sp.points[kk - ini].co = (float(p[0]), float(p[1]), float(p[2]), 1.0)
                        sp.points[kk - ini].radius = 1.0 - 0.5 * kk / (R - 1)
                ini = fin
    tubos = bpy.data.objects.new(ID + "_Tubos", cu); esc.collection.objects.link(tubos)
    dg = bpy.context.evaluated_depsgraph_get()
    me_b = bpy.data.meshes.new_from_object(tubos.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(tubos)
    pelo_base = bpy.data.objects.new(ID + "_PeloBase", me_b); esc.collection.objects.link(pelo_base)
    for o in vl.objects: o.select_set(False)
    vl.objects.active = pelo_base; pelo_base.select_set(True)
    rm = pelo_base.modifiers.new("Fundir", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = 0.005; rm.adaptivity = 0.0
    bpy.ops.object.modifier_apply(modifier="Fundir")
    sm = pelo_base.modifiers.new("Alisar", "CORRECTIVE_SMOOTH"); sm.factor = 0.8; sm.iterations = 10; sm.use_only_smooth = True
    bpy.ops.object.modifier_apply(modifier="Alisar")
    bm = bmesh.new(); bm.from_mesh(pelo_base.data); bm.faces.ensure_lookup_table()
    sueltos = [tr for tr in trozos(bm) if sum(g.calc_area() for g in tr) < 0.008]      # pegotes sueltos
    if sueltos: bmesh.ops.delete(bm, geom=[g for tr in sueltos for g in tr], context="FACES")
    bm.to_mesh(pelo_base.data); bm.free()
    log("pegotes quitados del volumen:", len(sueltos))
    reducir(pelo_base, TRIS_PELO_BASE)
    bm = bmesh.new(); bm.from_mesh(pelo_base.data)
    bm.normal_update()
    arbol_p = BVHTree.FromBMesh(bm)
    encoger = {}
    for v in bm.verts:
        d = arbol_p.ray_cast(v.co - v.normal * 0.0005, -v.normal, 0.05)[3]
        encoger[v] = min(0.0045, 0.38 * (d if d is not None else 0.05))
    for v, e in encoger.items(): v.co = v.co - v.normal * e
    bm.to_mesh(pelo_base.data); bm.free()
    for p in pelo_base.data.polygons: p.use_smooth = True
    kd = KDTree(len(puntos_kd))
    for i, p in enumerate(puntos_kd): kd.insert(Vector(tuple(map(float, p))), i)
    kd.balance()
    cb = []
    for v in pelo_base.data.vertices:
        _, i, _ = kd.find(v.co)
        t, var = valores_kd[i]
        c = (raiz_c + (punta_c - raiz_c) * min(1.0, 0.1 + 0.9 * t)) * (0.85 + var * 0.5)
        cb.append((min(1, c[0]), min(1, c[1]), min(1, c[2]), 1.0))
    atr = pelo_base.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    atr.data.foreach_set("color", np.array(cb, dtype=np.float32).ravel())
    log("volumen interior:", len(pelo_base.data.polygons), "caras")

    mat_pelo = bpy.data.materials.new("Heroe_Pelo"); mat_pelo.use_nodes = True
    nt = mat_pelo.node_tree; bsdf = nodo(nt, "BSDF_PRINCIPLED")
    vc = nt.nodes.new("ShaderNodeVertexColor"); vc.layer_name = "Col"
    ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = img_pelo
    mul = nt.nodes.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"
    next(s for s in mul.inputs if s.identifier == "Factor_Float").default_value = 1.0
    nt.links.new(vc.outputs["Color"], next(s for s in mul.inputs if s.identifier == "A_Color"))
    nt.links.new(ti.outputs["Color"], next(s for s in mul.inputs if s.identifier == "B_Color"))
    nt.links.new(next(s for s in mul.outputs if s.identifier == "Result_Color"), bsdf.inputs["Base Color"])
    nt.links.new(ti.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Roughness"].default_value = 0.45
    me_p.materials.append(mat_pelo)
# cejas y pestañas: una cinta fina por hebra, mirando hacia fuera
CEJAS = {"Aria": (96, 40, 20), "Nyssa": (104, 46, 22)}
ve, ca, co, no = [], [], [], []
for o in curvas_cara:
    pest = "Pestanas" in o.name
    H, L = hebras(o, 0.0008)
    color = lin((46, 26, 18) if pest else CEJAS.get(PREF, tuple(0.8 * x for x in raiz_s)))
    ancho0 = 0.0005 if pest else 0.0009
    for h in H:
        q = h[np.round(np.linspace(0, R - 1, 4)).astype(int)]
        tg = np.gradient(q, axis=0); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
        b0 = len(ve)
        for r in range(4):
            fuera = hacia_fuera(q[r]); lado = np.cross(tg[r], fuera); lado = lado / max(np.linalg.norm(lado), 1e-9)
            w = ancho0 * (1.0 - 0.7 * r / 3)
            for s in (-1, 1):
                ve.append(q[r] + lado * w * 0.5 * s + fuera * (0.0 if pest else 0.0004)); no.append(fuera)
                co.append((color[0], color[1], color[2], 1.0))
            if r > 0:
                a = b0 + (r - 1) * 2; ca.append((a, a + 1, a + 3, a + 2))
    log(o.name, "hebras", len(H))
cejas = None
if ve:
    me_c = bpy.data.meshes.new(ID + "_Cejas_PeloBase")
    me_c.from_pydata([tuple(map(float, v)) for v in ve], [], ca); me_c.update()
    atr = me_c.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    atr.data.foreach_set("color", np.array(co, dtype=np.float32).ravel())
    for p in me_c.polygons: p.use_smooth = True
    me_c.normals_split_custom_set_from_vertices([tuple(map(float, n)) for n in no])
    cejas = bpy.data.objects.new(ID + "_Cejas_PeloBase", me_c); esc.collection.objects.link(cejas)
mat_pb = bpy.data.materials.new("Heroe_PeloBase"); mat_pb.use_nodes = True
vc2 = mat_pb.node_tree.nodes.new("ShaderNodeVertexColor"); vc2.layer_name = "Col"
mat_pb.node_tree.links.new(vc2.outputs["Color"], nodo(mat_pb.node_tree, "BSDF_PRINCIPLED").inputs["Base Color"])
nodo(mat_pb.node_tree, "BSDF_PRINCIPLED").inputs["Roughness"].default_value = 0.6
if pelo_base: pelo_base.data.materials.append(mat_pb)
if cejas: cejas.data.materials.append(mat_pb)

# ── 5. marcas: frente, lo alto de la cabeza, pies, manos y el arma con el origen en la mano ──
todos_v = [v.co for v in bajo.data.vertices]
cx = sum(v.x for v in todos_v) / len(todos_v); cy = sum(v.y for v in todos_v) / len(todos_v)
zmin = min(v.z for v in todos_v)
def vacio(nombre, pos):
    e = bpy.data.objects.new(nombre, None); e.location = pos; esc.collection.objects.link(e); return e
marcas = [vacio("Frente", (cx, cy - 1.0, zmin)), vacio("Cabeza", (cx, cy, Z_CABEZA)), vacio("Pies", (cx, cy, zmin))]
rig = next((o for o in esc.objects if o.type == "ARMATURE" and (TODO or o.name.startswith(PREF))), None)
manos = {}
if rig:
    for lado, nombres in (("R", ("hand_r", "hand.R", "Hand.R", "DEF-hand.R", "mixamorig:RightHand", "RightHand")), ("L", ("hand_l", "hand.L", "Hand.L", "DEF-hand.L", "mixamorig:LeftHand", "LeftHand"))):
        for nb in nombres:
            if nb in rig.pose.bones:
                pb = rig.pose.bones[nb]
                manos[lado] = rig.matrix_world @ ((pb.head + pb.tail) / 2)
                marcas.append(vacio("Mano_" + lado, manos[lado]))
                break
log("manos:", {k: tuple(round(x, 3) for x in v) for k, v in manos.items()})
if arma is not None:
    mano = None
    if manos:
        centro_arma = sum((v.co for v in arma.data.vertices), Vector()) / len(arma.data.vertices)
        mano = min(manos.values(), key=lambda m: (Vector((m.x, m.y)) - Vector((centro_arma.x, centro_arma.y))).length)
    if mano is None:
        mano = min((v.co for v in arma.data.vertices), key=lambda q: (Vector((q.x, q.y)) - Vector((cx, cy))).length).copy()      # copia: si no, se mueve con la malla
    arma.data.transform(Matrix.Translation(-mano)); arma.location = mano

# material de vista previa del cuerpo (color + metal + normales), para los renders
ntb.nodes.clear()
outb = ntb.nodes.new("ShaderNodeOutputMaterial"); pb_ = ntb.nodes.new("ShaderNodeBsdfPrincipled")
ntb.links.new(pb_.outputs[0], outb.inputs["Surface"])
tc = ntb.nodes.new("ShaderNodeTexImage"); tc.image = img_color
tm = ntb.nodes.new("ShaderNodeTexImage"); tm.image = img_mr
tn = ntb.nodes.new("ShaderNodeTexImage"); tn.image = img_normal
nm = ntb.nodes.new("ShaderNodeNormalMap")
inv = ntb.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
ntb.links.new(tc.outputs["Color"], pb_.inputs["Base Color"])
ntb.links.new(tm.outputs["Color"], pb_.inputs["Metallic"])
ntb.links.new(tm.outputs["Alpha"], inv.inputs[1]); ntb.links.new(inv.outputs[0], pb_.inputs["Roughness"])
ntb.links.new(tn.outputs["Color"], nm.inputs["Color"]); ntb.links.new(nm.outputs["Normal"], pb_.inputs["Normal"])

# ── 6. renders de comprobación ──
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    for a in altos: a.hide_render = True
    for o in curvas_pelo + curvas_viejas + curvas_cara: o.hide_render = True
    esc.render.engine = "CYCLES"
    esc.cycles.samples = 24; esc.cycles.use_denoising = True
    esc.render.resolution_x, esc.render.resolution_y = 560, 720
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    nodo(w.node_tree, "BACKGROUND").inputs[0].default_value = (0.6, 0.65, 0.7, 1)
    sol = bpy.data.objects.new("SolR", bpy.data.lights.new("SolR", "SUN")); sol.data.energy = 3.5
    sol.rotation_euler = (math.radians(50), 0, math.radians(-30)); esc.collection.objects.link(sol)
    alto_total = Z_CABEZA - zmin
    tomas = [("frente", 0, 1.25, 0.55), ("tres_cuartos", 35, 1.25, 0.55), ("espalda", 180, 1.25, 0.55), ("cara", 20, 0.3, 0.93)]
    for nombre, ang, zoom, alt in tomas:
        cd = bpy.data.cameras.new("C"); cd.type = "ORTHO"; cd.ortho_scale = alto_total * zoom
        cam = bpy.data.objects.new("C", cd); esc.collection.objects.link(cam)
        r = 4.0; a = math.radians(ang)
        mira = Vector((cx, cy, zmin + alto_total * alt))
        cam.location = (cx + math.sin(a) * r, cy - math.cos(a) * r, mira.z)
        cam.rotation_euler = (mira - cam.location).to_track_quat("-Z", "Y").to_euler()
        esc.camera = cam
        esc.render.filepath = os.path.join(RENDERS, ID + "_" + nombre + ".png")
        bpy.ops.render.render(write_still=True)
    log("renders en", RENDERS)

# ── 6b. el esqueleto: la pose guardada pasa a ser la de reposo y las mallas bajas se pegan a él ──
esqueleto = None
if RIG:
    def pesos_pelo(ob):
        """El pelo no tiene pesos del autor: por encima del cuello sigue a la cabeza; lo que cae por la espalda o el pecho
        (la trenza, las ondas sueltas), al pecho, con una transición en el cuello."""
        n = len(ob.data.vertices)
        idx = np.full((n, 4), -1, np.int32); w = np.zeros((n, 4), np.float32)
        hc, hn, hs = (IDX_HUESO.get(x, -1) for x in ("head", "neck_01", "spine_03"))
        if hc < 0: return idx, w
        for i, v in enumerate(ob.data.vertices):
            z = (ob.matrix_world @ v.co).z
            t = min(1.0, max(0.0, (z - (Z_CUELLO - 0.10)) / 0.14))       # 1 = cabeza, 0 = pecho
            acc = {hc: t * t}
            if hn >= 0: acc[hn] = acc.get(hn, 0) + 2 * t * (1 - t)
            acc[hs if hs >= 0 else hc] = acc.get(hs if hs >= 0 else hc, 0) + (1 - t) ** 2
            for j, (h, pw) in enumerate(top4(acc)): idx[i, j] = h; w[i, j] = pw
        return idx, w

    for ob in [o for o in (pelo, pelo_base, cejas) if o]:
        poner_pesos(ob, *pesos_pelo(ob))
    if arma is not None:
        # el arma, rígida en la mano más cercana (la lanza ya venía colgada de hand_r)
        mano_h = min((h for h in ("hand_r", "hand_l") if h in IDX_HUESO),
                     key=lambda h: (RIG.matrix_world @ RIG.pose.bones[h].head - arma.matrix_world.translation).length, default=None)
        if mano_h and not arma.vertex_groups:
            arma.vertex_groups.new(name=mano_h).add(list(range(len(arma.data.vertices))), 1.0, "REPLACE")

    esqueleto = RIG.copy(); esqueleto.data = RIG.data.copy(); esqueleto.name = ID + "_Esqueleto"
    esc.collection.objects.link(esqueleto)
    esqueleto.animation_data_clear()
    for pb in esqueleto.pose.bones:
        for c in list(pb.constraints): pb.constraints.remove(c)
    # la pose que se ve (la del autor: la lanza en la mano, los brazos) se copia hueso a hueso y se aplica como reposo
    for pb in esqueleto.pose.bones:
        pb.matrix_basis = RIG.pose.bones[pb.name].matrix_basis.copy()
    esqueleto.hide_set(False); esqueleto.hide_render = False
    solo(esqueleto)
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.select_all(action="SELECT")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # comprobación: la cabeza del hueso de la mano tiene que quedar donde estaba en la pose
    for h in ("hand_r", "head", "foot_l"):
        if h in IDX_HUESO:
            d = (esqueleto.matrix_world @ esqueleto.data.bones[h].head_local - RIG.matrix_world @ RIG.pose.bones[h].head).length
            log("  reposo", h, "desvío %.4f m" % d)
    for ob in partes_bajas + [o for o in (pelo, pelo_base, cejas) if o]:
        mw = ob.matrix_world.copy()
        ob.parent = esqueleto; ob.matrix_world = mw
        md = ob.modifiers.new("Esqueleto", "ARMATURE"); md.object = esqueleto
    log("esqueleto:", esqueleto.name, len(esqueleto.data.bones), "huesos")

# ── 7. exportar ──
for o in vl.objects: o.select_set(False)
exp = partes_bajas + [o for o in (pelo, pelo_base) if o] + ([cejas] if cejas else []) + marcas + ([esqueleto] if esqueleto else [])
for o in exp: o.hide_set(False); o.select_set(True)
bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, ID + ".fbx"), use_selection=True,
                         object_types={"MESH", "EMPTY", "ARMATURE"} if esqueleto else {"MESH", "EMPTY"},
                         use_mesh_modifiers=True, apply_scale_options="FBX_SCALE_ALL",
                         # (bake_space_transform rompe los esqueletos: con huesos, el giro de ejes lo deshace el juego con las marcas)
                         bake_space_transform=not esqueleto, use_armature_deform_only=False, bake_anim=False,
                         primary_bone_axis="Y", secondary_bone_axis="X",
                         axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", use_tspace=False, colors_type="SRGB",
                         path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
log("FBX", os.path.join(SALIDA, ID + ".fbx"), "caras:", sum(len(o.data.polygons) for o in exp if o.type == "MESH"))
