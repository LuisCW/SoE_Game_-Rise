# -*- coding: utf-8 -*-
"""
Las piezas del paisaje de una civilización (paisaje_piezas.py) en un FBX: paisaje_<estilo>.fbx, una malla por pieza con su
nombre (Arbol_roble_1, Roca_2, Monte_1…), más Huella y Frente como los edificios, para que ModeloEdificio las cargue con
el mismo material. Con --renders, una imagen por pieza (<estilo>_<pieza>.png) vista como desde la cámara del juego.

    blender --background --factory-startup --python Herramientas/blender_paisaje.py -- --estilo celta
        [--salida <carpeta>] [--renders <carpeta>] [--solo Arbol_roble_1,Monte_1] [--rapido] [--muestras 16]
"""
import bpy, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
from blender_imperial import Pieza, MATERIALES
from paisaje_piezas import PIEZAS

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
ESTILO = opcion("--estilo", "celta")
SALIDA, RENDERS = opcion("--salida"), opcion("--renders")
SOLO = [x for x in (opcion("--solo") or "").split(",") if x]
MUESTRAS = int(opcion("--muestras", "16"))
RAPIDO = "--rapido" in argv
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
KIT = PIEZAS[ESTILO]
t0 = time.time()
def log(*a): print("[Paisaje %4.0fs]" % (time.time() - t0), *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

BR = {}
def mat_render(i):
    """El material del juego (textura × tinte × oclusión) para Cycles."""
    if i in BR: return BR[i]
    nombre = next(k for k, v in MATERIALES.items() if v[0] == i)
    m = bpy.data.materials.new("R_" + nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    arch = [f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png")]
    im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(TEX, next(f for f in arch if not f.endswith("_n.png"))))
    im.image.alpha_mode = "CHANNEL_PACKED"
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"; L(uv.outputs[0], im.inputs[0])
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.45 * 1.6; mr.inputs[4].default_value = 1.0 * 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.8
    if nombre in ("Oro", "Metal", "Bronce"): b.inputs["Metallic"].default_value = 0.8
    if i in (30, 31):      # follaje recortado: el alfa de la textura es la máscara (como en Edificio.shader)
        mk = N("ShaderNodeMath"); mk.operation = "GREATER_THAN"; mk.inputs[1].default_value = 0.5; L(im.outputs[1], mk.inputs[0]); L(mk.outputs[0], b.inputs["Alpha"])
    nr = [f for f in arch if f.endswith("_n.png")]
    if nr:     # el relieve también (la corteza y las rocas se leen por él)
        nor = N("ShaderNodeTexImage"); nor.image = bpy.data.images.load(os.path.join(TEX, nr[0])); nor.image.colorspace_settings.name = "Non-Color"
        L(uv.outputs[0], nor.inputs[0]); nm = N("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs[0].default_value = 0.8
        L(nor.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    BR[i] = m
    return m


def vestir(ob):
    me = ob.data
    usados = {}
    idx = me.uv_layers["Textura"].data
    for p in me.polygons:
        i = int(round(idx[p.loop_start].uv[0]))
        if i not in usados: usados[i] = len(usados); me.materials.append(mat_render(i))
        p.material_index = usados[i]


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    esc.render.engine = "CYCLES"; esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 3
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.6; sd.angle = math.radians(3); sd.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-20))
    esc.view_settings.view_transform = "Standard"
    gm = bpy.data.meshes.new("Suelo"); gm.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)])
    mg = bpy.data.materials.new("Suelo"); mg.use_nodes = True
    mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.27, 0.20, 1); mg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    gm.materials.append(mg); go = bpy.data.objects.new("Suelo", gm); esc.collection.objects.link(go)
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam


def foto(ob, nombre):
    vs = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
    hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
    c = (lo + hi) / 2
    lado = max(hi.x - lo.x, hi.y - lo.y, (hi.z - lo.z) * 1.2, 0.8)
    d = Vector((-1, -1, 1.35)).normalized()
    cam.location = c + d * lado * 6
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.clip_end = lado * 20
    cd.ortho_scale = lado * 1.25
    esc.render.resolution_x = esc.render.resolution_y = 300
    esc.render.filepath = os.path.join(RENDERS, "%s_%s.png" % (ESTILO, nombre))
    bpy.ops.render.render(write_still=True)


todos = []
total = 0
for i, (nombre, fn) in enumerate(KIT.items()):
    if SOLO and nombre not in SOLO: continue
    m = Pieza(i * 31 + 7)
    m.rng.seed(ESTILO + nombre)
    fn(m)
    grande = nombre.startswith(("Monte", "Duna", "Colina"))
    # en las piezas enormes la textura, a su tamaño normal, se repetía cientos de veces y salía moteada
    ob = m.terminar(nombre, ao=not RAPIDO and not grande, escala_uv=0.12 if grande else 1.0)
    tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
    total += tris
    xs = [v.co for v in ob.data.vertices]
    log(nombre, "triángulos", tris, "ancho %.1f alto %.1f" % (max(max(abs(v.x), abs(v.y)) for v in xs) * 2, max(v.z for v in xs)))
    if RENDERS:
        vestir(ob); foto(ob, nombre)
        for p in ob.data.polygons: p.material_index = 0
        ob.data.materials.clear()
        ob.hide_render = True       # todas van en el origen: que no salgan en la foto de la siguiente
    todos.append(ob)

if SALIDA:
    os.makedirs(SALIDA, exist_ok=True)
    hm = bpy.data.meshes.new("Huella"); s = 1.0; hm.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); ho = bpy.data.objects.new("Huella", hm)
    fm = bpy.data.meshes.new("Frente"); fm.from_pydata([(-.05, -3.05, 0), (.05, -3.05, 0), (.05, -2.95, 0), (-.05, -2.95, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new("Frente", fm)
    for o in (ho, fo): esc.collection.objects.link(o)
    for o in bpy.data.objects: o.select_set(o in todos or o in (ho, fo))
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, "paisaje_%s.fbx" % ESTILO), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                             apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                             colors_type="LINEAR", path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
log("fin,", len(todos), "piezas,", total, "triángulos")
