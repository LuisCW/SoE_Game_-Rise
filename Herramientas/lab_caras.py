# -*- coding: utf-8 -*-
"""Laboratorio de caras (2026-12-08): crea cabezas de MakeHuman con distintos macros/rasgos, sin reducir ni vestir, y las
renderiza de frente y a 3/4 en una hoja, para ver qué hace una cara mofletuda.
    blender --background --python Herramientas/lab_caras.py -- <carpeta_salida>"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import cuerpo_humano as CH
from mathutils import Vector
SAL = sys.argv[sys.argv.index("--") + 1]
AV = {"asian": 0.05, "caucasian": 0.9, "african": 0.05}; IM = {"asian": 0.15, "caucasian": 0.75, "african": 0.10}
BASE = {"gender": 1.0, "age": 0.5, "muscle": 0.7, "weight": 0.5, "proportions": 0.7, "height": 0.55, "cupsize": 0.5, "firmness": 0.5}
R0 = {"chin-width-decr": 0.3, "nose-point-width-decr": 0.33, "chin-cleft-incr": 0.47}
R1 = dict(R0, **{"head-fat-decr": 0.65, "head-oval": 0.3, "l-cheek-bones-incr": 0.4, "r-cheek-bones-incr": 0.4})
CASOS = [("A avalorn sin rasgos", dict(BASE, race=AV), {}),
         ("B avalorn rasgos nuevos", dict(BASE, race=AV), R1),
         ("C imperio sin rasgos", dict(BASE, race=IM), {}),
         ("D peso 0.3", dict(BASE, race=AV, weight=0.3), R1),
         ("E edad 0.7", dict(BASE, race=AV, age=0.7), R1),
         ("F musculo 1.0", dict(BASE, race=AV, muscle=1.0), R1),
         ("G cheek-volume-decr", dict(BASE, race=AV), dict(R1, **{"l-cheek-volume-decr": 0.8, "r-cheek-volume-decr": 0.8})),
         ("H todo", dict(BASE, race=AV, weight=0.35, age=0.65), dict(R1, **{"l-cheek-volume-decr": 0.6, "r-cheek-volume-decr": 0.6}))]
HS = CH._mpfb()
sc = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc.render.engine = "BLENDER_WORKBENCH"; sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "SINGLE"
sc.display.shading.single_color = (0.85, 0.66, 0.52); sc.display.shading.show_cavity = True
sc.render.resolution_x = 360; sc.render.resolution_y = 420
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 0.32
imgs = []
for k, (nom, macro, ras) in enumerate(CASOS):
    antes = set(bpy.data.objects)
    bm = HS.create_human(macro_detail_dict=macro)
    CH._activo(bm)
    if ras: CH._targets(bm, ras)
    for o in set(bpy.data.objects) - antes:
        if o != bm: o.hide_render = True
    bpy.context.view_layer.update()
    gi = bm.vertex_groups["head"].index if "head" in bm.vertex_groups else None
    dg = bpy.context.evaluated_depsgraph_get(); ev = bm.evaluated_get(dg); me = ev.to_mesh()
    zs = [(bm.matrix_world @ v.co) for v in me.vertices]
    top = max(zs, key=lambda p: p.z); ev.to_mesh_clear()
    c = Vector((0, top.y, top.z - 0.12))
    for j, ang in enumerate((0, 35)):
        a = math.radians(ang)
        cam.location = c + Vector((math.sin(a) * 2, -math.cos(a) * 2, 0)); cam.rotation_euler = (math.radians(90), 0, a)
        f = os.path.join(SAL, "lab_%d_%d.png" % (k, j)); sc.render.filepath = f
        bpy.ops.render.render(write_still=True); imgs.append((nom, f))
    for o in set(bpy.data.objects) - antes: bpy.data.objects.remove(o)
    print("LAB", nom, flush=True)
