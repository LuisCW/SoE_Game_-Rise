# -*- coding: utf-8 -*-
"""Hojas de comprobación para piezas sueltas hechas con blender_imperial.Pieza (proyectiles, frascos, ruinas…): los mismos
materiales que arma el juego (texturas de Modelos/Edificios/Texturas, tinte y oclusión en el color de vértice), en Cycles.
Se usa desde otros guiones de Blender:  import render_piezas as RP; RP.hoja(objetos, salida, columnas=6)"""
import bpy, math, os
from mathutils import Vector
from blender_imperial import MATERIALES

TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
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
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.45 * 1.6; mr.inputs[4].default_value = 1.0 * 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    inv = N("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1; L(im.outputs[1], inv.inputs[1]); L(inv.outputs[0], b.inputs["Roughness"])
    nm = N("ShaderNodeNormalMap"); nm.uv_map = "UV"; nm.inputs[0].default_value = 0.7; L(nor.outputs[0], nm.inputs[1]); L(nm.outputs[0], b.inputs["Normal"])
    if nombre in ("Oro", "Metal", "Bronce"): b.inputs["Metallic"].default_value = 0.8
    if i in (30, 31):
        mk = N("ShaderNodeMath"); mk.operation = "GREATER_THAN"; mk.inputs[1].default_value = 0.5; L(im.outputs[1], mk.inputs[0]); L(mk.outputs[0], b.inputs["Alpha"])
    if nombre in ("Fuego", "Brillo"): L(k.outputs[2], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.4 if nombre == "Fuego" else 0.8
    BR[i] = m
    return m


def vestir(ob):
    me = ob.data
    usados = {}
    if "Textura" not in me.uv_layers: return
    idx = me.uv_layers["Textura"].data
    me.materials.clear()
    for p in me.polygons:
        i = int(round(idx[p.loop_start].uv[0]))
        if i not in usados: usados[i] = len(usados); me.materials.append(mat_render(i))
        p.material_index = usados[i]


def _hex(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def vidrio_y_liquido(ob, colores):
    """Materiales que en el juego no son de la matriz: vidrio, líquido de color, hielo. True si se ocupó del objeto."""
    n = ob.name
    if n.startswith("Vidrio_") or n.startswith("Hielo_"):
        m = bpy.data.materials.new("Vidrio"); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (0.85, 0.95, 1.0, 1) if n.startswith("Hielo") else (0.95, 0.97, 1.0, 1)
        b.inputs["Roughness"].default_value = 0.12 if n.startswith("Hielo") else 0.03
        b.inputs["Transmission Weight"].default_value = 0.92
        b.inputs["IOR"].default_value = 1.31 if n.startswith("Hielo") else 1.45
        ob.data.materials.clear(); ob.data.materials.append(m)
        for p in ob.data.polygons: p.material_index = 0
        return True
    if n.startswith("Liquido_"):
        c = _hex(colores.get(n.split("_", 1)[1], "ffffff"))
        m = bpy.data.materials.new("Liquido"); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.1
        b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = 0.6
        ob.data.materials.clear(); ob.data.materials.append(m)
        for p in ob.data.polygons: p.material_index = 0
        return True
    return False


def escena(fondo=(0.55, 0.6, 0.66)):
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"; esc.cycles.samples = 48; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 6
    esc.view_settings.view_transform = "Standard"
    w = esc.world or bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (*fondo, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    if "Sol" not in bpy.data.objects:
        sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.4; sd.angle = math.radians(4); sd.color = (1.0, 0.95, 0.86)
        so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(48), 0, math.radians(-30))
    return esc


def hoja(obs, salida, columnas=6, agrupar=None, especial=None, colores=None, celda=300, vista=(-1, -1.2, 0.9), suelo=None, ampliar=True):
    """Una rejilla: cada grupo (por defecto, cada objeto) en su celda, ampliado para llenarla, visto de 3/4 desde arriba."""
    esc = escena()
    colores = colores or {}
    grupos = {}
    for o in obs:
        if o.type != "MESH": continue
        k = agrupar(o) if agrupar else o.name.split("_Ala")[0]
        grupos.setdefault(k, []).append(o)
    d = Vector(vista).normalized()        # de lo que se mira hacia la cámara
    der = Vector((d.y, -d.x, 0)).normalized(); arriba = d.cross(der).normalized()
    claves = list(grupos)
    filas = (len(claves) + columnas - 1) // columnas
    for o in bpy.data.objects:
        if o.type == "MESH": o.hide_render = o not in obs
    for o in obs:
        if not (especial and especial(o, colores)): vestir(o)
    def medida(g):
        pts = [o.matrix_world @ Vector(c) for o in g for c in o.bound_box]
        c = sum(pts, Vector()) / len(pts)
        return c, max((p - c).length for p in pts)
    rmax = max(medida(g)[1] for g in grupos.values())
    for i, k in enumerate(claves):
        g = grupos[k]
        c, r = medida(g)
        if not ampliar: c = Vector((c.x, c.y, 0))
        s = 1.0 / max(r if ampliar else rmax, 1e-4)
        col, fil = i % columnas, i // columnas
        destino = der * (col * 2.4) - arriba * (fil * 2.4)
        for o in g:
            o.location = (o.location - c) * s + destino
            o.scale = o.scale * s
    if suelo:
        gm = bpy.data.meshes.new("Suelo"); gm.from_pydata([(-200, -200, suelo), (200, -200, suelo), (200, 200, suelo), (-200, 200, suelo)], [], [(0, 1, 2, 3)])
        go = bpy.data.objects.new("Suelo", gm); esc.collection.objects.link(go)
    cam = bpy.data.objects.get("Cam")
    if cam is None:
        cd = bpy.data.cameras.new("Cam"); cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam)
    cd = cam.data; cd.type = "ORTHO"; esc.camera = cam
    centro = der * (2.4 * (min(columnas, len(claves)) - 1) / 2) - arriba * (2.4 * (filas - 1) / 2)
    cam.location = centro + d * 50; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    cd.clip_end = 300
    ancho_u = 2.4 * min(columnas, len(claves)); alto_u = 2.4 * filas
    cd.ortho_scale = max(ancho_u, alto_u)
    esc.render.resolution_x = int(celda * min(columnas, len(claves))) if ancho_u >= alto_u else int(celda * min(columnas, len(claves)))
    esc.render.resolution_y = int(esc.render.resolution_x * alto_u / ancho_u)
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    esc.render.filepath = salida
    bpy.ops.render.render(write_still=True)
    print("RENDER", salida, flush=True)
