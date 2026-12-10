# -*- coding: utf-8 -*-
"""
Iconos de los recursos modelados y renderizados en 3D con Blender (como los de Clash): monedas de oro con canto y
relieve, un jamón asado, troncos con corteza y anillos y un bloque de mármol con vetas. Cada uno se renderiza con fondo
transparente; luego iconos_3d.py les pone el contorno y la sombra y los deja en Assets/Resources/Iconos.

    blender --background --python Herramientas/blender_iconos.py -- <carpeta_salida> [oro comida madera marmol]
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = os.path.abspath(argv[0]) if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "iconos_render")
SOLO = set(argv[1:])
LADO = 512


def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    e = bpy.context.scene
    for mo in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: e.render.engine = mo; break
        except Exception: pass
    try: e.eevee.taa_render_samples = 64
    except Exception: pass
    try: e.view_settings.view_transform = "Standard"; e.view_settings.look = "Medium High Contrast"
    except Exception:
        try: e.view_settings.view_transform = "Standard"
        except Exception: pass
    e.render.film_transparent = True
    e.render.resolution_x = e.render.resolution_y = LADO
    e.render.image_settings.file_format = "PNG"
    e.render.image_settings.color_mode = "RGBA"
    # cielo en degradado: claro y cálido arriba, oscuro abajo (los metales necesitan algo que reflejar)
    w = bpy.data.worlds.new("Cielo"); e.world = w; w.use_nodes = True
    nt = w.node_tree; bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); rampa = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0]); nt.links.new(sep.outputs["Z"], rampa.inputs[0])
    r = rampa.color_ramp
    r.elements[0].position = 0.45; r.elements[0].color = (0.03, 0.025, 0.02, 1)
    r.elements[1].position = 0.75; r.elements[1].color = (0.75, 0.62, 0.45, 1)
    nt.links.new(rampa.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.8
    # luces: principal arriba a la izquierda, relleno y contraluz
    for nombre, pos, energia, color, tam in (("Clave", (-4, -5, 7), 900, (1, 0.95, 0.86), 3),
                                             ("Relleno", (6, -4, 2), 250, (0.8, 0.88, 1), 4),
                                             ("Contra", (2, 6, 5), 700, (1, 0.9, 0.75), 2)):
        ld = bpy.data.lights.new(nombre, "AREA"); ld.energy = energia; ld.color = color; ld.size = tam
        lo = bpy.data.objects.new(nombre, ld); e.collection.objects.link(lo)
        lo.location = pos; lo.rotation_euler = (Vector((0, 0, 0.5)) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    return e


def mat(nombre, color, rug=0.5, metal=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rug; b.inputs["Metallic"].default_value = metal
    return m, m.node_tree, b


def ruido_a_color(nt, b, c0, c1, escala=4.0, detalle=6.0, pos=(0.35, 0.65), bump=0.0, coords="Object"):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = escala; nz.inputs["Detail"].default_value = detalle
    nt.links.new(tc.outputs[coords], nz.inputs["Vector"])
    ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].position = pos[0]; ra.color_ramp.elements[0].color = (*c0, 1)
    ra.color_ramp.elements[1].position = pos[1]; ra.color_ramp.elements[1].color = (*c1, 1)
    nt.links.new(nz.outputs["Fac"], ra.inputs[0]); nt.links.new(ra.outputs[0], b.inputs["Base Color"])
    if bump > 0:
        bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = bump
        nt.links.new(nz.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    return nz


def objeto(nombre, bm, materiales, bisel=0.0, subdiv=0, suave=True):
    me = bpy.data.meshes.new(nombre); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
    for m in materiales: me.materials.append(m)
    for p in me.polygons: p.use_smooth = suave
    if bisel > 0:
        md = ob.modifiers.new("Bisel", "BEVEL"); md.width = bisel; md.segments = 3; md.limit_method = "ANGLE"; md.harden_normals = True
    if subdiv: md = ob.modifiers.new("Sub", "SUBSURF"); md.levels = subdiv; md.render_levels = subdiv
    return ob


def cilindro_bm(r, h, seg=48):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r, radius2=r, depth=h)
    return bm


def encuadrar(e, objs, elev=32, azim=-28, margen=1.12):
    """Cámara ortográfica de 3/4 que encuadra los objetos."""
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"
    cam = bpy.data.objects.new("Cam", cd); e.collection.objects.link(cam); e.camera = cam
    dirc = Vector((math.sin(math.radians(azim)) * math.cos(math.radians(elev)), -math.cos(math.radians(azim)) * math.cos(math.radians(elev)), math.sin(math.radians(elev))))
    bpy.context.view_layer.update()
    pts = []
    for o in objs:
        dg = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pts += [o.matrix_world @ Vector(c) for c in dg.bound_box]
    centro = sum(pts, Vector()) / len(pts)
    cam.location = centro + dirc * 20
    cam.rotation_euler = (-dirc).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()
    inv = cam.matrix_world.inverted()
    loc = [inv @ p for p in pts]
    xs = [p.x for p in loc]; ys = [p.y for p in loc]
    cd.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * margen
    cam.location = cam.matrix_world @ Vector(((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2, 0))


def render(e, nombre):
    os.makedirs(SALIDA, exist_ok=True)
    e.render.filepath = os.path.join(SALIDA, nombre + ".png")
    bpy.ops.render.render(write_still=True)
    print("[Iconos] render", nombre)


# ───────────────────────── oro: un montón de monedas ─────────────────────────
def moneda_bm():
    bm = cilindro_bm(1.0, 0.2, 48)
    arriba = [f for f in bm.faces if f.normal.z > 0.9]
    abajo = [f for f in bm.faces if f.normal.z < -0.9]
    for caras, s in ((arriba, 1), (abajo, -1)):
        r = bmesh.ops.inset_individual(bm, faces=caras, thickness=0.14, depth=-0.035)
        r2 = bmesh.ops.inset_individual(bm, faces=caras, thickness=0.22, depth=0.03)
    # canto estriado: pequeñas muescas alternas
    return bm


def oro():
    e = limpiar()
    m, nt, b = mat("Oro", (1.0, 0.62, 0.12), 0.3, 1.0)
    ruido_a_color(nt, b, (0.92, 0.52, 0.06), (1.0, 0.74, 0.22), escala=6, pos=(0.3, 0.7))
    objs = []
    def coin(pos, rot):
        o = objeto("Moneda", moneda_bm(), [m], bisel=0.025)
        o.location = pos; o.rotation_euler = rot; objs.append(o)
    random.seed(4)
    for k in range(6): coin((-0.55 + random.uniform(-0.05, 0.05), 0.15 + random.uniform(-0.05, 0.05), 0.1 + k * 0.21), (0, 0, random.uniform(0, 3)))
    for k in range(4): coin((0.95 + random.uniform(-0.05, 0.05), 0.55, 0.1 + k * 0.21), (0, 0, random.uniform(0, 3)))
    coin((0.75, -0.75, 0.25), (math.radians(14), math.radians(-8), 0))
    coin((-0.7, -1.25, 0.15), (math.radians(-6), math.radians(10), 0.5))
    coin((0.25, -0.15, 1.15), (math.radians(68), 0, math.radians(-20)))   # una de canto, apoyada
    encuadrar(e, objs, elev=30, azim=-20)
    render(e, "oro")


# ───────────────────────── comida: un jamón asado ─────────────────────────
def comida():
    e = limpiar()
    carne, nt, b = mat("Carne", (0.55, 0.18, 0.06), 0.3)
    ruido_a_color(nt, b, (0.30, 0.07, 0.02), (0.70, 0.27, 0.07), escala=3.5, detalle=8, pos=(0.3, 0.7), bump=0.35)
    hueso, nt2, b2 = mat("Hueso", (0.96, 0.92, 0.82), 0.45)
    ruido_a_color(nt2, b2, (0.86, 0.80, 0.68), (1.0, 0.97, 0.9), escala=5, pos=(0.35, 0.65))
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    for v in bm.verts:
        x = v.co.x
        t = max(0.0, x) / 1.0
        s = 1.0 - 0.55 * t * t
        v.co.y *= 0.88 * s; v.co.z *= 0.8 * s
        v.co.x *= 1.35
        if x < -0.2: v.co.x -= 0.08 * (x + 0.2) ** 2
    car = objeto("Carne", bm, [carne], subdiv=1)
    car.rotation_euler = (0, math.radians(-8), math.radians(18))
    bmh = cilindro_bm(0.17, 1.15, 24)
    bmesh.ops.translate(bmh, verts=bmh.verts, vec=(0, 0, 0))
    hu = objeto("Hueso", bmh, [hueso])
    hu.rotation_euler = (0, math.radians(90 - 8), math.radians(18))
    d = Vector((math.cos(math.radians(18)), math.sin(math.radians(18)), math.sin(math.radians(8))))
    hu.location = d * 1.55
    nudos = []
    for sy in (-1, 1):
        bk = bmesh.new(); bmesh.ops.create_uvsphere(bk, u_segments=24, v_segments=16, radius=0.24)
        k = objeto("Nudo", bk, [hueso])
        perp = Vector((-math.sin(math.radians(18)), math.cos(math.radians(18)), 0))
        k.location = d * 2.15 + perp * sy * 0.17
        nudos.append(k)
    # unas hojas de laurel de adorno
    encuadrar(e, [car, hu] + nudos, elev=28, azim=-12)
    render(e, "comida")


# ───────────────────────── madera: troncos apilados ─────────────────────────
def madera():
    e = limpiar()
    corteza, nt, b = mat("Corteza", (0.30, 0.18, 0.09), 0.85)
    # corteza: ruido estirado a lo largo del tronco (el eje Z del cilindro), oscuro y con mucho relieve
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9.0, 9.0, 1.2)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    wv = nt.nodes.new("ShaderNodeTexNoise"); wv.inputs["Scale"].default_value = 2.5; wv.inputs["Detail"].default_value = 8
    nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    ra = nt.nodes.new("ShaderNodeValToRGB")
    ra.color_ramp.elements[0].position = 0.35; ra.color_ramp.elements[0].color = (0.07, 0.04, 0.02, 1)
    ra.color_ramp.elements[1].position = 0.65; ra.color_ramp.elements[1].color = (0.36, 0.21, 0.09, 1)
    nt.links.new(wv.outputs["Fac"], ra.inputs[0]); nt.links.new(ra.outputs[0], b.inputs["Base Color"])
    bu = nt.nodes.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = 0.9
    nt.links.new(wv.outputs["Fac"], bu.inputs["Height"]); nt.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    anillos, nt2, b2 = mat("Anillos", (0.85, 0.66, 0.40), 0.7)
    tc2 = nt2.nodes.new("ShaderNodeTexCoord")
    wr = nt2.nodes.new("ShaderNodeTexWave"); wr.wave_type = "RINGS"; wr.rings_direction = "Z"
    wr.inputs["Scale"].default_value = 3.2; wr.inputs["Distortion"].default_value = 2.5; wr.inputs["Detail"].default_value = 2
    nt2.links.new(tc2.outputs["Object"], wr.inputs["Vector"])
    ra2 = nt2.nodes.new("ShaderNodeValToRGB")
    ra2.color_ramp.elements[0].position = 0.25; ra2.color_ramp.elements[0].color = (0.55, 0.32, 0.13, 1)
    ra2.color_ramp.elements[1].position = 0.75; ra2.color_ramp.elements[1].color = (0.92, 0.70, 0.40, 1)
    nt2.links.new(wr.outputs["Fac"], ra2.inputs[0]); nt2.links.new(ra2.outputs[0], b2.inputs["Base Color"])
    objs = []
    random.seed(2)
    for (x, z, largo) in ((-0.5, 0.45, 2.3), (0.5, 0.45, 2.2), (0.0, 1.27, 2.4)):
        bm = cilindro_bm(0.47, largo, 28)
        # corteza irregular
        for v in bm.verts:
            if abs(v.co.z) < largo / 2 - 0.01:
                v.co.x *= random.uniform(0.97, 1.04); v.co.y *= random.uniform(0.97, 1.04)
        for f in bm.faces:
            f.material_index = 1 if abs(f.normal.z) > 0.9 else 0
        # corte con un poco de relieve hacia dentro
        tapas = [f for f in bm.faces if abs(f.normal.z) > 0.9]
        bmesh.ops.inset_individual(bm, faces=tapas, thickness=0.06, depth=-0.02)
        o = objeto("Tronco", bm, [corteza, anillos], bisel=0.02)
        o.rotation_euler = (0, math.radians(90), math.radians(-24 + random.uniform(-4, 4)))
        o.location = (x * math.cos(math.radians(66)), x * math.sin(math.radians(66)) * -1 + 0, z)
        objs.append(o)
    encuadrar(e, objs, elev=26, azim=-35)
    render(e, "madera")


# ───────────────────────── mármol: un bloque con vetas ─────────────────────────
def marmol():
    e = limpiar()
    m, nt, b = mat("Marmol", (0.95, 0.94, 0.92), 0.25)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "DIAGONAL"
    wv.inputs["Scale"].default_value = 1.1; wv.inputs["Distortion"].default_value = 9; wv.inputs["Detail"].default_value = 7
    wv.inputs["Detail Scale"].default_value = 1.4
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    ra = nt.nodes.new("ShaderNodeValToRGB")
    els = ra.color_ramp.elements
    els[0].position = 0.0; els[0].color = (0.40, 0.42, 0.46, 1)
    els[1].position = 0.1; els[1].color = (0.95, 0.93, 0.89, 1)
    el = els.new(0.85); el.color = (0.84, 0.83, 0.82, 1)
    nt.links.new(wv.outputs["Fac"], ra.inputs[0]); nt.links.new(ra.outputs[0], b.inputs["Base Color"])
    objs = []
    for (pos, tam, rot) in (((0, 0, 0.5), (1.7, 1.15, 1.0), 0.0), ((1.25, -0.55, 0.28), (0.62, 0.55, 0.56), 0.5)):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * tam[0], v.co.y * tam[1], v.co.z * tam[2]))
        o = objeto("Bloque", bm, [m], bisel=0.07, suave=False)
        o.location = pos; o.rotation_euler = (0, 0, rot); objs.append(o)
    # cuñas de cantero en la cara de arriba (una muesca)
    encuadrar(e, objs, elev=30, azim=-30)
    render(e, "marmol")


for nombre, f in (("oro", oro), ("comida", comida), ("madera", madera), ("marmol", marmol)):
    if SOLO and nombre not in SOLO: continue
    f()
