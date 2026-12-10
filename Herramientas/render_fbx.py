# -*- coding: utf-8 -*-
"""Hoja de comprobación de un FBX ya exportado (ruinas, proyectiles…), con los materiales del juego:
    blender --background --factory-startup --python Herramientas/render_fbx.py -- <archivo.fbx> <salida.png> [columnas] [ampliar 0/1]"""
import bpy, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_piezas as RP
a = sys.argv[sys.argv.index("--") + 1:]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=os.path.abspath(a[0]))
obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("Fuego_", "Huella"))]
for o in bpy.data.objects:
    if o.name.startswith(("Fuego_", "Huella")): o.hide_render = True
bpy.ops.object.select_all(action="DESELECT")
for o in obs:
    o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
RP.hoja(obs, os.path.abspath(a[1]), columnas=int(a[2]) if len(a) > 2 else 6, agrupar=lambda o: o.name, celda=320,
        vista=(-1, -1, 1.2), suelo=0.0, ampliar=(len(a) > 3 and a[3] == "1"))
print("hoja", a[1], len(obs), flush=True)
