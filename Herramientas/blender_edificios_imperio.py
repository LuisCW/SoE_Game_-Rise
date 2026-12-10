# -*- coding: utf-8 -*-
"""
Los edificios de las civilizaciones (ciudad y puerto), modelados por código en Blender, con una malla por nivel.
Por defecto los de Varenna y Nerea (estilo imperial); con --estilo, los de otra civilización (edificios_<estilo>.py).

    blender --background --factory-startup --python Herramientas/blender_edificios_imperio.py -- [opciones]
        --estilo celta          imperial (por defecto), celta, nordico, persa o nilotico
        --salida <carpeta>      exporta <estilo>_<tipo>.fbx (Nivel_1…Nivel_n, Huella, Frente)
        --renders <carpeta>     hoja con los niveles de cada edificio, vistos como en el juego
        --solo mina,torre       solo esos tipos (por defecto, todos)
        --niveles 1,4,7         solo esos niveles (para probar; con --salida no se usa)
        --muestras 24 --rapido  calidad del render / sin oclusión
"""
import bpy, importlib, math, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
import blender_imperial as bi
from blender_imperial import Pieza, MATERIALES

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
ESTILO = opcion("--estilo", "imperial")
if ESTILO == "imperial":
    from edificios_varenna import CIUDAD
    from edificios_nerea import PUERTO
    PIEZA = Pieza
else:
    _mod = importlib.import_module("edificios_" + ESTILO)
    CIUDAD, PUERTO, PIEZA = _mod.CIUDAD, _mod.PUERTO, getattr(_mod, "PIEZA", Pieza)
# los árboles, matas, flores y rocas de los edificios: las piezas del paisaje nuevo (vegetacion_edificios.py)
if "--vegetacion-vieja" not in argv:
    import vegetacion_edificios as _VE
    if ESTILO == "imperial":       # la ciudad y el puerto imperiales vienen de dos módulos (los dos importan civ_comun)
        import edificios_varenna as _v1, edificios_nerea as _v2
        _VE.aplicar(_v1); _VE.aplicar(_v2)
    else:
        _VE.aplicar(_mod)
SALIDA, RENDERS = opcion("--salida"), opcion("--renders")
SOLO = [x for x in (opcion("--solo") or "").split(",") if x]
NIV = [int(x) for x in (opcion("--niveles") or "").split(",") if x]
MUESTRAS = int(opcion("--muestras", "20"))
ANCHO = int(opcion("--ancho", "420"))
RAPIDO = "--rapido" in argv
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
TODOS = {**CIUDAD, **PUERTO}
t0 = time.time()
def log(*a): print("[Edif %4.0fs]" % (time.time() - t0), *a, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

# ── materiales para los renders (los mismos que arma el juego) ──
BR = {}
def mat_render(i):
    if i in BR: return BR[i]
    nombre = next(k for k, v in MATERIALES.items() if v[0] == i)
    m = bpy.data.materials.new("R_" + nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    arch = [f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png")]
    im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(TEX, next(f for f in arch if not f.endswith("_n.png"))))
    im.image.alpha_mode = "CHANNEL_PACKED"
    nor = N("ShaderNodeTexImage"); nor.image = bpy.data.images.load(os.path.join(TEX, next(f for f in arch if f.endswith("_n.png")))); nor.image.colorspace_settings.name = "Non-Color"
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"; L(uv.outputs[0], im.inputs[0]); L(uv.outputs[0], nor.inputs[0])
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])       # el tinte se piensa en sRGB
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.45 * 1.6; mr.inputs[4].default_value = 1.0 * 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L(im.outputs[1], inv.inputs[1]); L(inv.outputs[0], b.inputs["Roughness"])
    nm = N("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs[0].default_value = 0.7; L(nor.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    if nombre in ("Oro", "Metal", "Bronce"): b.inputs["Metallic"].default_value = 0.8
    if i in (30, 31):      # follaje recortado: el alfa de la textura es la máscara (como en Edificio.shader)
        mk = N("ShaderNodeMath"); mk.operation = "GREATER_THAN"; mk.inputs[1].default_value = 0.5; L(im.outputs[1], mk.inputs[0]); L(mk.outputs[0], b.inputs["Alpha"])
        b.inputs["Roughness"].default_value = 0.75
        for l_ in list(b.inputs["Roughness"].links): nt.links.remove(l_)
    if nombre in ("Fuego", "Brillo"): L(k.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.4 if nombre == "Fuego" else 0.8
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


def construir(tipo, n):
    tam, nmax, fn = TODOS[tipo]
    if isinstance(fn, tuple):
        res = []
        for nom, f in zip(("Poste", "Tramo"), fn):
            m = PIEZA(n * 7 + 3); m.nivel = min(7, n + (1 if tipo != "muro" else 0)); f(m, n, *(() if tipo == "muro" else (True,)))
            res.append(m.terminar("%s_%d" % (nom, n), ao=not RAPIDO))
        return res
    m = PIEZA(len(tipo) * 13 + n)
    m.rng.seed(tipo)      # el mismo azar en todos los niveles: el edificio crece, no cambia de sitio
    m.nivel = 1 if nmax == 1 else round(1 + 6 * (n - 1) / (nmax - 1))
    fn(m, n)
    return [m.terminar("Nivel_%d" % n, ao=not RAPIDO)]


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    esc.render.engine = "CYCLES"; esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 3
    esc.render.threads_mode = "AUTO"
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.75
    sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.6; sd.angle = math.radians(3); sd.color = (1.0, 0.94, 0.84)
    so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-20))
    esc.view_settings.view_transform = "Standard"
    gm = bpy.data.meshes.new("Suelo"); gm.from_pydata([(-60, -60, 0), (60, -60, 0), (60, 60, 0), (-60, 60, 0)], [], [(0, 1, 2, 3)])
    mg = bpy.data.materials.new("Suelo"); mg.use_nodes = True; mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.19, 0.24, 0.07, 1); mg.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    gm.materials.append(mg); go = bpy.data.objects.new("Suelo", gm); esc.collection.objects.link(go)
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam


def hoja(tipo, obs, tam):
    """Los niveles en una fila, desde donde mira la cámara del juego (de frente-izquierda y desde arriba)."""
    k = max(tam, 1.8)
    paso = k * 1.75
    der = Vector((1, -1, 0)).normalized()
    for i, o in enumerate(obs):
        for x in (o if isinstance(o, list) else [o]): x.location = der * paso * i
    nN = len(obs)
    centro = der * paso * (nN - 1) / 2 + Vector((0, 0, k * 0.28))
    d = Vector((-1, -1, 1.35)).normalized()
    cam.location = centro + d * 40
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.clip_end = 200
    cd.ortho_scale = paso * nN if nN > 1 else paso * 1.15
    ancho = ANCHO * nN if nN > 1 else ANCHO * 2
    esc.render.resolution_x = ancho; esc.render.resolution_y = int(ancho * (k * 1.62) / cd.ortho_scale)
    esc.render.filepath = os.path.join(RENDERS, "%s_%s.png" % (ESTILO, tipo))
    bpy.ops.render.render(write_still=True)


def borrar(obs):
    for o in obs:
        me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)


total = 0
for tipo, (tam, nmax, fn) in TODOS.items():
    if SOLO and tipo not in SOLO: continue
    niveles = [n for n in (NIV or range(1, nmax + 1)) if n <= nmax]
    grupos = []
    for n in niveles:
        g = construir(tipo, n); grupos.append(g)
    tris = [sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in g) for g in grupos]
    total += sum(tris)
    lim = max(max(abs(v.co.x), abs(v.co.y)) for g in grupos for o in g for v in o.data.vertices)
    log(tipo, "niveles", niveles, "triángulos", tris, "alcance %.2f de %.2f" % (lim, tam / 2), "altura %.2f" % max(v.co.z for g in grupos for o in g for v in o.data.vertices))
    todos = [o for g in grupos for o in g]
    marcas = [bpy.data.objects[nm] for o in todos for nm in o.get("marcas", [])]
    if marcas: log(tipo, "guardias", len(marcas))
    if SALIDA:
        os.makedirs(SALIDA, exist_ok=True)
        hm = bpy.data.meshes.new("Huella"); s = 1.0; hm.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); ho = bpy.data.objects.new("Huella", hm)
        fm = bpy.data.meshes.new("Frente"); fm.from_pydata([(-.05, -3.05, 0), (.05, -3.05, 0), (.05, -2.95, 0), (-.05, -2.95, 0)], [], [(0, 1, 2, 3)]); fo = bpy.data.objects.new("Frente", fm)
        for o in (ho, fo): esc.collection.objects.link(o)
        for o in todos:
            for p in o.data.polygons: p.material_index = 0
        for o in bpy.data.objects: o.select_set(o in todos or o in marcas or o in (ho, fo))
        bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, "%s_%s.fbx" % (ESTILO, tipo)), use_selection=True, object_types={"MESH"}, use_mesh_modifiers=False,
                                 apply_scale_options="FBX_SCALE_ALL", bake_space_transform=True, axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF",
                                 colors_type="LINEAR", path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
        borrar([ho, fo])
    if RENDERS:
        for o in todos: vestir(o)
        hoja(tipo, grupos, tam)
    borrar(todos + marcas)
log("fin, triángulos en total", total)
