# -*- coding: utf-8 -*-
"""
Arcos y flechas para Dominios de Asterra, modelados por código en Blender y pensados para reutilizar.

Cada tipo de arco es una entrada de TIPOS (largo, alto de la empuñadura, curva, sección de las palas, recurva de las
puntas, materiales y adornos): para hacer un arco nuevo basta con copiar una entrada y cambiar los números. Todos comparten
la misma construcción:

  - Las palas se barren a lo largo de su línea central con una sección en «D» (lomo plano hacia el blanco, vientre
    redondo hacia el arquero), que se estrecha hacia las puntas. En el tejo, el lomo es albura clara y el vientre duramen.
  - Empuñadura de cuero con vueltas en espiral, reposaflechas y, si se pide, anillas de bronce y puntas de cuerno.
  - Un esqueleto (Empunadura → Pala_Arriba_1..3 → Punta_Arriba, y lo mismo abajo) con la malla pesada a lo largo: el juego
    dobla las palas al tensar. La cuerda no va en el modelo: la pone el juego entre Punta_Arriba y Punta_Abajo.
  - Marcas: Frente (hacia el blanco) y Apoyo (por donde pasa la flecha, a la izquierda del arquero).

La flecha (flecha.fbx) lleva Culatin y Punta como marcas.

    blender --background --factory-startup --python Herramientas/blender_arco.py -- <carpeta_fbx> [<carpeta_renders>] [<archivo.blend>] [tipos]

Ejes: Z arriba, −Y hacia el blanco, X a la izquierda del arquero; 1 unidad = 1 metro.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from blender_comun import material

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SALIDA = os.path.abspath(argv[0]) if argv else None
RENDERS = os.path.abspath(argv[1]) if len(argv) > 1 and argv[1] != "-" else None
BLEND = os.path.abspath(argv[2]) if len(argv) > 2 and argv[2] != "-" else None
SOLO = argv[3].split(",") if len(argv) > 3 else None

bpy.ops.wm.read_factory_settings(use_empty=True)
esc = bpy.context.scene

P = "Arma"
MAT = {
    "Madera":      material(P, "Madera", (0.46, 0.20, 0.07), 0.55),        # duramen de tejo (vientre)
    "MaderaClara": material(P, "MaderaClara", (0.74, 0.55, 0.30), 0.55),   # albura (lomo)
    "MaderaOscura": material(P, "MaderaOscura", (0.20, 0.10, 0.05), 0.5),  # arco compuesto lacado
    "Cuero":       material(P, "Cuero", (0.20, 0.11, 0.06), 0.8),
    "CueroRojo":   material(P, "CueroRojo", (0.42, 0.08, 0.05), 0.75),
    "Cuerno":      material(P, "Cuerno", (0.10, 0.08, 0.06), 0.3),
    "Hueso":       material(P, "Hueso", (0.86, 0.80, 0.66), 0.45),
    "Bronce":      material(P, "Bronce", (0.72, 0.48, 0.20), 0.3, 1.0),
    "Acero":       material(P, "Acero", (0.62, 0.63, 0.66), 0.3, 1.0),
    "MaderaFlecha": material(P, "MaderaFlecha", (0.74, 0.58, 0.36), 0.6),
    "Pluma":       material(P, "Pluma", (0.90, 0.88, 0.82), 0.8),
    "PlumaRoja":   material(P, "PlumaRoja", (0.62, 0.12, 0.07), 0.8),
}

def veta(m, oscuro):
    """Vetas a lo largo de la pala (para el .blend y los renders)."""
    nt = m.node_tree; b = nt.nodes.get("Principled BSDF")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (60, 60, 2.5)
    wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
    wv.inputs["Scale"].default_value = 1.0; wv.inputs["Distortion"].default_value = 6.0
    cr = nt.nodes.new("ShaderNodeValToRGB")
    c0 = b.inputs["Base Color"].default_value
    cr.color_ramp.elements[0].color = (c0[0] * oscuro, c0[1] * oscuro, c0[2] * oscuro, 1)
    cr.color_ramp.elements[1].color = c0
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], wv.inputs["Vector"])
    nt.links.new(wv.outputs["Fac"], cr.inputs["Fac"]); nt.links.new(cr.outputs["Color"], b.inputs["Base Color"])


for _m, _k in (("Madera", 0.7), ("MaderaClara", 0.82), ("MaderaOscura", 0.7), ("MaderaFlecha", 0.8)):
    veta(MAT[_m], _k)

# ───────────────────────── los tipos de arco ─────────────────────────
#  alto: de punta a punta (m) · empu: largo de la empuñadura · curva: cuánto adelanta la empuñadura respecto a las puntas
#  ancho/grueso: sección junto a la empuñadura; afina: cuánto se estrechan hacia la punta (0–1)
#  recurva: cuánto se doblan las puntas hacia el blanco (0 = arco recto) · lomo/vientre: materiales de las dos caras
TIPOS = {
    # El arco de Nyssa (arma «arcoLargo»): tejo de una pieza, con anillas de bronce y puntas de cuerno. [Propuesta]
    "arco_largo": dict(alto=1.80, empu=0.12, curva=0.16, ancho=0.042, grueso=0.036, afina=0.58, recurva=0.0,
                       lomo="MaderaClara", vientre="Madera", puntas="Cuerno", cuero="Cuero", anillas="Bronce"),
    # Arco compuesto de jinete (arma «arco»: Farid, arqueros a caballo): corto, palas anchas y planas y orejas recurvas.
    "arco_recurvo": dict(alto=1.20, empu=0.10, curva=0.10, ancho=0.046, grueso=0.022, afina=0.45, recurva=0.075,
                         lomo="MaderaOscura", vientre="Cuerno", puntas="Hueso", cuero="CueroRojo", anillas="Bronce"),
    # Arco sencillo de cazador o de tropa: más corto, sin adornos.
    "arco_simple": dict(alto=1.45, empu=0.10, curva=0.13, ancho=0.038, grueso=0.032, afina=0.55, recurva=0.0,
                        lomo="Madera", vientre="Madera", puntas=None, cuero="Cuero", anillas=None),
}


def smooth(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


class Arco:
    def __init__(self, nombre, d):
        self.n, self.d = nombre, d
        self.h = d["alto"] / 2
        self.g = d["empu"] / d["alto"]          # media empuñadura en fracción de medio arco

    # la línea central: s de −1 (punta de abajo) a 1 (arriba); y < 0 = hacia el blanco
    def centro(self, s):
        d, a = self.d, abs(s)
        # las palas se curvan desde la empuñadura (forma de «D» al estar montado); la empuñadura es casi recta
        u = max(0.0, (a - self.g) / (1 - self.g))
        y = -d["curva"] * (1 - u ** 1.7)
        # recurva: la última quinta parte se vuelve hacia el blanco
        if d["recurva"] > 0:
            r = smooth(0.72, 1.0, a)
            y -= d["recurva"] * r * r
        return Vector((0.0, y, s * self.h))

    def tangente(self, s):
        e = 1e-3
        return (self.centro(min(1, s + e)) - self.centro(max(-1, s - e))).normalized()

    def seccion(self, s):
        """Ancho y grueso de la pala en s."""
        d, a = self.d, abs(s)
        if a <= self.g:
            return d["ancho"] * 0.95, d["grueso"] * 1.25
        u = (a - self.g) / (1 - self.g)
        k = 1 - d["afina"] * u ** 0.9
        g = d["grueso"] * (1 - 0.5 * d["afina"] * u)
        if d["recurva"] > 0 and a > 0.8:        # las orejas: estrechas y gruesas (rígidas)
            k *= 0.8; g *= 1.25
        # transición suave desde la empuñadura (los «fades»)
        f = smooth(self.g, self.g + 0.08, a)
        return d["ancho"] * (0.95 + (k - 0.95) * f), d["grueso"] * (1.25 + (g / d["grueso"] - 1.25) * f)


def malla(nombre, bm, mats, recalc=True):
    me = bpy.data.meshes.new(nombre)
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(MAT[m])
    o = bpy.data.objects.new(nombre, me)
    esc.collection.objects.link(o)
    for p in me.polygons:
        p.use_smooth = True
    return o


def tubo(bm, puntos, radios, mat_i, uv, seg=10, aplanar=None, mat_cara=None, cerrar=True, capa_uv=None):
    """Barre un anillo a lo largo de puntos [(centro, X, N)], radios [(rx, ry)]. Devuelve los anillos."""
    anillos = []
    for k, ((c, X, N), (rx, ry)) in enumerate(zip(puntos, radios)):
        an = []
        for i in range(seg):
            th = 2 * math.pi * i / seg
            x, y = math.cos(th) * rx, math.sin(th) * ry
            if aplanar and y < 0:
                y *= aplanar                     # el lomo (hacia el blanco, −N) plano: sección en «D»
            an.append(bm.verts.new(c + X * x + N * y))
        anillos.append(an)
    bm.verts.ensure_lookup_table()
    long_acum = [0.0]
    for k in range(1, len(puntos)):
        long_acum.append(long_acum[-1] + (puntos[k][0] - puntos[k - 1][0]).length)
    for k in range(len(anillos) - 1):
        for i in range(seg):
            j = (i + 1) % seg
            f = bm.faces.new((anillos[k][i], anillos[k][j], anillos[k + 1][j], anillos[k + 1][i]))
            th = 2 * math.pi * (i + 0.5) / seg
            f.material_index = mat_cara(math.sin(th), k) if mat_cara else mat_i
            if capa_uv is not None:
                for lo, (ii, kk) in zip(f.loops, ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))):
                    lo[capa_uv].uv = (ii / seg, long_acum[kk] * uv)
    if cerrar:
        for an, inv in ((anillos[0], True), (anillos[-1], False)):
            f = bm.faces.new(list(reversed(an)) if inv else an)
            f.material_index = mat_i
    return anillos


def construir(nombre, d):
    a = Arco(nombre, d)
    mats = [d["lomo"], d["vientre"], d["cuero"]] + [m for m in (d["puntas"], d["anillas"]) if m]
    mats = list(dict.fromkeys(mats))
    I = {m: i for i, m in enumerate(mats)}
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UV")
    X = Vector((1, 0, 0))

    def marco(s):
        t = a.tangente(s)
        N = X.cross(t).normalized()      # perpendicular a la pala en el plano YZ; +N = hacia el arquero
        if N.y < 0: N = -N
        return a.centro(s), X, N

    # palas y empuñadura de madera, de una pieza
    n = 90
    ss = [-1 + 2 * i / n for i in range(n + 1)]
    pts = [marco(s) for s in ss]
    rad = []
    for s in ss:
        w, g = a.seccion(s)
        rad.append((w / 2, g / 2))
    lomo, vientre = I[d["lomo"]], I[d["vientre"]]
    tubo(bm, pts, rad, vientre, 1.0, seg=12, aplanar=0.45,
         mat_cara=lambda sn, k: lomo if sn < -0.2 else vientre, capa_uv=uvl)

    # puntas: casquillos de cuerno o hueso con la muesca para la cuerda
    if d["puntas"]:
        for sg in (1, -1):
            s0, s1 = sg * 0.955, sg * 1.0
            q = [marco(s0 + (s1 - s0) * t / 6) for t in range(7)]
            r = []
            for t in range(7):
                w, g = a.seccion(s0 + (s1 - s0) * t / 6)
                e = 1.25 - 0.35 * (t / 6) ** 2
                r.append((w / 2 * e, g / 2 * e))
            tubo(bm, q, r, I[d["puntas"]], 1.0, seg=10, capa_uv=uvl)
            # un pitón para que la punta no acabe roma
            c, Xx, N = marco(s1)
            t_ = a.tangente(s1) * sg
            ret = bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=r[-1][0] * 0.85, radius2=r[-1][0] * 0.3,
                                        depth=0.016, matrix=_matriz(c + t_ * 0.007, t_))
            _pintar(ret["verts"], I[d["puntas"]])

    # empuñadura: funda de cuero y encima una tira de cuero enrollada en espiral
    gs = a.g * 1.05
    w0, g0 = a.seccion(0)
    q = [marco(-gs + 2 * gs * t / 6) for t in range(7)]
    tubo(bm, q, [(w0 / 2 * 1.08, g0 / 2 * 1.08)] * 7, I[d["cuero"]], 2.0, seg=14, capa_uv=uvl)
    vueltas, rc, n_h = 12, 0.0034, 320
    hel = []
    for i in range(n_h + 1):
        t = i / n_h
        sv = -gs * 0.97 + 2 * gs * 0.97 * t
        c, Xx, N = marco(sv)
        ang = 2 * math.pi * vueltas * t
        radial = Xx * math.cos(ang) + N * math.sin(ang)
        ea, eb = w0 / 2 * 1.08, g0 / 2 * 1.08
        rr = 1.0 / math.sqrt((math.cos(ang) / ea) ** 2 + (math.sin(ang) / eb) ** 2) + rc * 0.55
        hel.append(c + radial * rr)
    fr = []
    for i, p_ in enumerate(hel):
        tg = (hel[min(i + 1, n_h)] - hel[max(i - 1, 0)]).normalized()
        c, Xx, N = marco(-gs * 0.97 + 2 * gs * 0.97 * i / n_h)
        radial = (p_ - c); radial -= tg * radial.dot(tg); radial.normalize()
        fr.append((p_, tg.cross(radial).normalized(), radial))
    tubo(bm, fr, [(rc, rc * 0.7)] * len(fr), I[d["cuero"]], 4.0, seg=6, capa_uv=uvl)
    # anillas en los extremos de la empuñadura
    if d["anillas"]:
        for sg in (1, -1):
            for s in (sg * gs * 1.02, sg * gs * 1.25):
                q = [marco(s + sg * t * 0.004) for t in range(3)]
                w, g = a.seccion(s)
                tubo(bm, q, [(w / 2 * 1.22, g / 2 * 1.3)] * 3, I[d["anillas"]], 2.0, seg=12, capa_uv=uvl)
    # reposaflechas: una cuña de cuero a la izquierda del arquero, justo encima de la mano
    c, Xx, N = marco(gs * 1.05)
    w, g = a.seccion(gs)
    ret = bmesh.ops.create_cube(bm, size=1.0, matrix=_matriz_caja(c + X * (w * 0.6) + Vector((0, 0, 0.004)), (0.008, 0.022, 0.008)))
    _pintar(ret["verts"], I[d["cuero"]])

    o = malla(nombre, bm, mats)

    # ── esqueleto: la empuñadura y tres huesos por pala, para que el juego las doble al tensar ──
    ar = bpy.data.armatures.new(nombre + "_Esqueleto")
    arm = bpy.data.objects.new(nombre + "_Esqueleto", ar)
    esc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = ar.edit_bones
    raiz = eb.new("Empunadura"); raiz.head = a.centro(0); raiz.tail = a.centro(0) + Vector((0, 0, 0.05))
    cortes = [a.g, a.g + (1 - a.g) / 3, a.g + 2 * (1 - a.g) / 3, 1.0]
    huesos = {}
    for lado, sg in (("Arriba", 1), ("Abajo", -1)):
        padre = raiz
        for i in range(3):
            b = eb.new("Pala_%s_%d" % (lado, i + 1))
            b.head = a.centro(sg * cortes[i]); b.tail = a.centro(sg * cortes[i + 1])
            b.parent = padre; b.use_connect = i > 0
            padre = b
        p = eb.new("Punta_" + lado)
        p.head = a.centro(sg * 1.0); p.tail = a.centro(sg * 1.0) + a.tangente(sg * 1.0) * sg * 0.03
        p.parent = padre; p.use_connect = True
        huesos[lado] = cortes
    bpy.ops.object.mode_set(mode="OBJECT")

    # pesos: según la altura de cada vértice a lo largo del arco (mezcla suave en las juntas)
    grupos = {nm: o.vertex_groups.new(name=nm) for nm in ["Empunadura"] + ["Pala_%s_%d" % (l, i) for l in ("Arriba", "Abajo") for i in (1, 2, 3)]}
    for v in o.data.vertices:
        s = max(-1.0, min(1.0, v.co.z / a.h))
        lado = "Arriba" if s >= 0 else "Abajo"
        x = abs(s)
        pesos = {}
        if x <= cortes[0]:
            pesos["Empunadura"] = 1.0
        else:
            k = min(2, int((x - cortes[0]) / ((1 - cortes[0]) / 3)))
            pesos["Pala_%s_%d" % (lado, k + 1)] = 1.0
        # mezcla de ±30 % de tramo alrededor de cada junta
        tramo = (1 - cortes[0]) / 3
        for i, c in enumerate(cortes[:3]):
            dd = (x - c) / (tramo * 0.3)
            if abs(dd) < 1:
                t = 0.5 + 0.5 * dd                      # 0 = el de antes, 1 = el de después
                antes = "Empunadura" if i == 0 else "Pala_%s_%d" % (lado, i)
                despues = "Pala_%s_%d" % (lado, i + 1)
                pesos = {antes: 1 - t, despues: t}
        for nm, w in pesos.items():
            if w > 1e-4:
                grupos[nm].add([v.index], w, "REPLACE")
    o.parent = arm
    mo = o.modifiers.new("Esqueleto", "ARMATURE"); mo.object = arm

    marcas = []
    def vacio(nm, p):
        e = bpy.data.objects.new(nm, None); e.location = p; e.empty_display_size = 0.03
        esc.collection.objects.link(e); marcas.append(e); return e
    vacio("Frente", a.centro(0) + Vector((0, -0.5, 0)))
    w, g = a.seccion(0)
    vacio("Apoyo", a.centro(gs * 1.05) + Vector((w * 0.75, 0, 0.012)))
    return [arm, o] + marcas


def _pintar(verts, mi):
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = mi


def _matriz(p, eje):
    from mathutils import Matrix
    q = Vector((0, 0, 1)).rotation_difference(eje.normalized())
    return Matrix.Translation(p) @ q.to_matrix().to_4x4()


def _matriz_caja(p, tam):
    from mathutils import Matrix
    return Matrix.Translation(p) @ Matrix.Diagonal((*tam, 1.0))


def flecha(nombre="flecha", largo=0.80, pluma="Pluma"):
    """Flecha hacia −Y: astil, culatín de cuerno, tres plumas y punta de acero de hoja (bodkin ancho)."""
    mats = ["MaderaFlecha", "Cuerno", pluma, "Acero"]
    I = {m: i for i, m in enumerate(mats)}
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UV")
    X, N = Vector((1, 0, 0)), Vector((0, 0, 1))
    def P(y): return (Vector((0, y, 0)), X, N)
    r = 0.006
    tubo(bm, [P(0.0), P(-largo + 0.06)], [(r, r), (r * 0.9, r * 0.9)], I["MaderaFlecha"], 1.0, seg=8, capa_uv=uvl)
    # culatín con la muesca (dos lengüetas)
    tubo(bm, [P(0.012), P(0.0)], [(r * 1.1, r * 1.1)] * 2, I["Cuerno"], 1.0, seg=8, capa_uv=uvl)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # plumas: tres aletas (0°, 120°, 240°) en forma de escudo alargado
    for k in range(3):
        ang = math.radians(90 + 120 * k)
        d = Vector((math.cos(ang), 0, math.sin(ang)))
        prof = [(0.03, 0.0), (0.05, 0.016), (0.11, 0.018), (0.15, 0.0)]
        lado = d.cross(Vector((0, 1, 0))).normalized() * 0.0006
        for sg in (1, -1):            # dos caras (una hacia cada lado), para que se vea desde los dos
            vs_in = [bm.verts.new(Vector((0, -y, 0)) + d * r + lado * sg) for y, h in prof]
            vs_out = [bm.verts.new(Vector((0, -y, 0)) + d * (r + h) + lado * sg) for y, h in prof]
            for i in range(len(prof) - 1):
                q = (vs_in[i], vs_in[i + 1], vs_out[i + 1], vs_out[i])
                f = bm.faces.new(q if sg > 0 else tuple(reversed(q)))
                f.material_index = I[pluma]
    # punta: pirámide de cuatro caras con aletas cortas
    y0 = -largo + 0.06
    base = [bm.verts.new(Vector((math.cos(a) * 0.009, y0, math.sin(a) * 0.004)))
            for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
    cuello = [bm.verts.new(Vector((math.cos(a) * 0.004, y0 + 0.012, math.sin(a) * 0.004)))
              for a in (0, math.pi / 2, math.pi, 3 * math.pi / 2)]
    pico = bm.verts.new(Vector((0, -largo, 0)))
    nuevas = []
    for i in range(4):
        j = (i + 1) % 4
        nuevas.append(bm.faces.new((base[i], base[j], pico))); nuevas[-1].material_index = I["Acero"]
        nuevas.append(bm.faces.new((cuello[i], cuello[j], base[j], base[i]))); nuevas[-1].material_index = I["Acero"]
    bmesh.ops.recalc_face_normals(bm, faces=nuevas)
    o = malla(nombre, bm, mats, recalc=False)
    for p in o.data.polygons:
        p.use_smooth = False
    em = []
    for nm, p in (("Culatin", (0, 0, 0)), ("Punta", (0, -largo, 0))):
        e = bpy.data.objects.new(nm, None); e.location = p; e.empty_display_size = 0.02
        esc.collection.objects.link(e); em.append(e)
    return [o] + em


def exportar(objs, ruta, esqueleto):
    bpy.ops.object.select_all(action="DESELECT")
    for x in objs:
        x.select_set(True)
    bpy.ops.export_scene.fbx(filepath=ruta, use_selection=True,
                             object_types={"MESH", "EMPTY", "ARMATURE"} if esqueleto else {"MESH", "EMPTY"},
                             use_mesh_modifiers=True, apply_scale_options="FBX_SCALE_ALL",
                             bake_space_transform=not esqueleto, use_armature_deform_only=False, add_leaf_bones=False,
                             bake_anim=False, primary_bone_axis="Y", secondary_bone_axis="X",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="FACE", path_mode="STRIP", embed_textures=False)
    print("[Arco] FBX:", ruta)


def coleccion(nombre, objs):
    c = bpy.data.collections.new(nombre)
    esc.collection.children.link(c)
    for x in objs:
        for cc in list(x.users_collection):
            cc.objects.unlink(x)
        c.objects.link(x)


hechos = []
if SALIDA:
    os.makedirs(SALIDA, exist_ok=True)
for nombre, d in TIPOS.items():
    if SOLO and nombre not in SOLO:
        continue
    objs = construir(nombre, d)
    # (las marcas se renombran por arco en el .blend; en el FBX van con su nombre corto)
    if SALIDA:
        exportar(objs, os.path.join(SALIDA, nombre + ".fbx"), True)
    tri = sum(len(p.vertices) - 2 for x in objs if x.type == "MESH" for p in x.data.polygons)
    print("[Arco]", nombre, "triángulos:", tri)
    for x in objs:
        if x.type == "EMPTY":
            x.name = nombre + "_" + x.name
    hechos.append((nombre, objs))
if not SOLO or "flecha" in SOLO:
    fo = flecha()
    if SALIDA:
        exportar(fo, os.path.join(SALIDA, "flecha.fbx"), False)
    for x in fo:
        if x.type == "EMPTY":
            x.name = "flecha_" + x.name
    hechos.append(("flecha", fo))

# en el .blend y en los renders, uno al lado del otro (cada uno en su colección)
for i, (nombre, objs) in enumerate(hechos):
    raiz = [x for x in objs if x.parent is None]
    for x in raiz:
        x.location.x += 0.45 * i
    coleccion(nombre, objs)

if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    esc.render.engine = "CYCLES"
    esc.cycles.samples = 48
    esc.cycles.device = "CPU"
    try: esc.view_settings.view_transform = "AgX"; esc.view_settings.look = "AgX - Punchy"
    except Exception: pass
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.7, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    sl = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sl.data.energy = 3.5
    sl.rotation_euler = (math.radians(50), 0, math.radians(-35)); esc.collection.objects.link(sl)
    ancho = 0.45 * (len(hechos) - 1)
    esc.render.resolution_x, esc.render.resolution_y = 1400, 1100
    tomas = [("arcos_frente", Vector((ancho / 2 + 0.6, -3.4, 0.25)), Vector((ancho / 2, 0, 0)), 50),
             ("arcos_lado", Vector((ancho / 2 + 3.6, 0.0, 0.2)), Vector((ancho / 2, 0, 0)), 50)]
    for nm, pos, mira, lente in tomas:
        cd = bpy.data.cameras.new("C"); cd.lens = lente
        cam = bpy.data.objects.new("C", cd); esc.collection.objects.link(cam)
        cam.location = pos
        cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
        esc.camera = cam
        esc.render.filepath = os.path.join(RENDERS, nm + ".png")
        bpy.ops.render.render(write_still=True)
        print("[Arco] render", nm)
    # de cerca: la empuñadura y una punta del arco largo
    if hechos and hechos[0][0] == "arco_largo":
        for nm, mira, dist in (("arco_largo_empunadura", Vector((0, -0.16, 0.0)), 0.55), ("arco_largo_punta", Vector((0, 0, 0.86)), 0.5)):
            cd = bpy.data.cameras.new("C"); cd.lens = 60
            cam = bpy.data.objects.new("C", cd); esc.collection.objects.link(cam)
            pos = mira + Vector((0.35, -0.9, 0.12)).normalized() * dist
            cam.location = pos
            cam.rotation_euler = (mira - pos).to_track_quat("-Z", "Y").to_euler()
            esc.camera = cam
            esc.render.resolution_x, esc.render.resolution_y = 900, 900
            esc.render.filepath = os.path.join(RENDERS, nm + ".png")
            bpy.ops.render.render(write_still=True)
            print("[Arco] render", nm)

if BLEND:
    os.makedirs(os.path.dirname(BLEND), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    print("[Arco] blend:", BLEND)
