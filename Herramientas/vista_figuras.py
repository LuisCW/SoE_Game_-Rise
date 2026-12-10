# -*- coding: utf-8 -*-
"""
Hoja de comprobación de figuras horneadas (tropas, monturas, criaturas) al lado de Aria, con el mismo encuadre y la misma luz:
cuerpo entero de frente y de espaldas y la cara de cerca. Carga el FBX y sus texturas (<id>_color/_normal/_metal.png) de la
carpeta dada (los de los héroes, de Resources/Modelos/Heroes).

    blender --background --factory-startup --python Herramientas/vista_figuras.py -- <carpeta> <salida.png> id1 [id2 …] [--sin-aria]
"""
import bpy, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
CARPETA, SALIDA = argv[0], argv[1]
IDS = [a for a in argv[2:] if not a.startswith("--")]
AQUI = os.path.dirname(os.path.abspath(__file__))
HEROES = os.path.join(AQUI, "..", "Assets", "Resources", "Modelos", "Heroes")
if "--sin-aria" not in argv: IDS = ["@aria"] + IDS

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene
esc.render.engine = "CYCLES"; esc.cycles.samples = 24; esc.cycles.use_denoising = True
esc.view_settings.view_transform = "Standard"
w = bpy.data.worlds.new("Cielo"); esc.world = w
w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.2; sd.angle = math.radians(4)
so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam


def material(carpeta, tid):
    m = bpy.data.materials.new(tid); nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    def carga(suf, color):
        p = os.path.join(carpeta, tid + suf + ".png")
        if not os.path.exists(p): return None
        im = bpy.data.images.load(p); im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        t = N("ShaderNodeTexImage"); t.image = im; return t
    tc = carga("_color", True); tn = carga("_normal", False); tm = carga("_metal", False)
    if tc: L(tc.outputs[0], b.inputs["Base Color"])
    if tn:
        nm = N("ShaderNodeNormalMap"); L(tn.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    if tm:
        sep = N("ShaderNodeSeparateColor"); L(tm.outputs[0], sep.inputs[0])
        k = N("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.55; L(sep.outputs[0], k.inputs[0]); L(k.outputs[0], b.inputs["Metallic"])
        r = N("ShaderNodeMath"); r.operation = "MULTIPLY_ADD"; r.inputs[1].default_value = -0.62; r.inputs[2].default_value = 1.0
        L(tm.outputs["Alpha"], r.inputs[0]); L(r.outputs[0], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = 0.6
    return m


def cargar(tid):
    heroe = tid.startswith("@")
    tid = tid.lstrip("@"); carpeta = HEROES if heroe else CARPETA
    antes = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(carpeta, tid + ".fbx"))
    obs = [o for o in bpy.data.objects if o not in antes]
    mat = material(carpeta, tid)
    pelo = None
    for o in obs:
        if o.type != "MESH": continue
        if o.name.endswith(("_Pelo", "_PeloBase")):
            if pelo is None:
                pelo = bpy.data.materials.new("Pelo"); bn = pelo.node_tree.nodes["Principled BSDF"]
                at = pelo.node_tree.nodes.new("ShaderNodeVertexColor"); pelo.node_tree.links.new(at.outputs[0], bn.inputs["Base Color"])
                bn.inputs["Roughness"].default_value = 0.5
            o.data.materials.clear(); o.data.materials.append(pelo)
        else:
            o.data.materials.clear(); o.data.materials.append(mat)
    # a la altura de 1,8 m, los pies en el origen
    ms = [o for o in obs if o.type == "MESH"]
    pts = [o.matrix_world @ Vector(c) for o in ms for c in o.bound_box]
    z0 = min(p.z for p in pts); z1 = max(p.z for p in pts)
    cx = (min(p.x for p in pts) + max(p.x for p in pts)) / 2; cy = (min(p.y for p in pts) + max(p.y for p in pts)) / 2
    raiz = [o for o in obs if o.parent is None]
    k = 1.8 / max(z1 - z0, 0.01)
    piv = bpy.data.objects.new("Piv_" + tid, None); esc.collection.objects.link(piv)
    for o in raiz: o.parent = piv
    piv.scale = (k, k, k); piv.location = (-cx * k, -cy * k, -z0 * k)
    cabeza = next((o for o in obs if o.name.startswith("Cabeza")), None)
    bpy.context.view_layer.update()
    zc = (cabeza.matrix_world.translation.z if cabeza else 1.7) - 0.13
    return piv, obs, zc


def foto(ruta, centro, desde, ancho, res):
    d = Vector(desde).normalized()
    cam.location = Vector(centro) + d * 8
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.ortho_scale = ancho
    esc.render.resolution_x, esc.render.resolution_y = res
    esc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


tmp = os.path.splitext(SALIDA)[0] + "_tmp"
os.makedirs(tmp, exist_ok=True)
filas = []
for tid in IDS:
    piv, obs, zc = cargar(tid)
    n = tid.lstrip("@")
    fs = []
    for nombre, centro, desde, ancho, res in (("frente", (0, 0, 0.95), (-0.35, -1, 0.18), 2.1, (420, 520)),
                                               ("espalda", (0, 0, 0.95), (0.4, 1, 0.18), 2.1, (420, 520)),
                                               ("izquierda", (0, 0, 0.95), (1, -0.55, 0.15), 2.1, (420, 520)),
                                               ("cara", (0, 0, zc), (-0.25, -1, 0.05), 0.42, (420, 520))):
        r = os.path.join(tmp, "%s_%s.png" % (n, nombre)); foto(r, centro, desde, ancho, res); fs.append(r)
    filas.append(fs)
    for o in obs + [piv]: bpy.data.objects.remove(o, do_unlink=True)

# la hoja: una fila por figura
ims = [[bpy.data.images.load(r) for r in f] for f in filas]
W, Hh = 420, 520
hoja = bpy.data.images.new("hoja", W * 4, Hh * len(ims), alpha=False)
import numpy as np
A = np.zeros((Hh * len(ims), W * 4, 4), np.float32)
for i, f in enumerate(ims):
    for j, im in enumerate(f):
        a = np.empty(W * Hh * 4, np.float32); im.pixels.foreach_get(a)
        y0 = (len(ims) - 1 - i) * Hh
        A[y0:y0 + Hh, j * W:(j + 1) * W] = a.reshape(Hh, W, 4)
hoja.pixels.foreach_set(A.ravel()); hoja.filepath_raw = SALIDA; hoja.file_format = "PNG"; hoja.save()
print("HOJA", SALIDA)
