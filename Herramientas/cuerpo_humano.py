# -*- coding: utf-8 -*-
"""
Un cuerpo humano de verdad para las tropas: el hombre de MakeHuman (la extensión MPFB de Blender) con su esqueleto «game_engine»
(los mismos 53 huesos, con los mismos nombres y ejes, que el de los héroes), vuelto a poner, hueso a hueso, en la postura de
reposo del esqueleto de Aria: así el Animador del juego lo mueve igual que a los héroes, pero con sus propias proporciones.

    c = crear(macro, pose, tris=4200)
      macro  los parámetros de MakeHuman (gender, age, muscle, weight, proportions, height, race{asian, caucasian, african})
      pose   {hueso: (cabeza, cola)} del esqueleto de referencia (el de Aria, centrado): de él solo se toman las direcciones
    c.esq     el esqueleto nuevo (objeto de Blender), en la postura de Aria y con los huesos del tamaño del cuerpo
    c.cuerpo  la malla (reducida a unos «tris» triángulos), con sus grupos de vértices (los pesos de MakeHuman) y sin modificadores
    c.H, c.TL cabeza y cola de cada hueso;  c.ojos [(centro, radio)] (izquierdo, derecho)

Se usa con Blender arrancado normalmente (no con --factory-startup: la extensión es del usuario).
"""
import bpy, math, addon_utils
import numpy as np
from importlib import import_module
from mathutils import Vector, Matrix

_HS = None
_TS = None


def _mpfb():
    global _HS
    if _HS is None:
        mods = [m.__name__ for m in addon_utils.modules() if m.__name__.split(".")[-1] == "mpfb"]
        if not mods: raise RuntimeError("No está la extensión MPFB (MakeHuman) en este Blender")
        addon_utils.enable(mods[0], default_set=True)
        _HS = import_module(mods[0] + ".services.humanservice").HumanService
        global _TS
        _TS = import_module(mods[0] + ".services.targetservice").TargetService
    return _HS


def _coords(datos):
    a = np.empty(len(datos) * 3, dtype=np.float64); datos.foreach_get("co", a); return a.reshape(-1, 3)


def _mezcla(me):
    """Las posiciones de los vértices con todas las formas (targets) de MakeHuman mezcladas, sin aplicarlas."""
    kb = me.shape_keys.key_blocks
    base = _coords(kb[0].data); acc = base.copy()
    cache = {kb[0].name: base}
    for k in kb[1:]:
        if k.mute or abs(k.value) < 1e-6: continue
        rel = cache.get(k.relative_key.name)
        if rel is None: rel = cache[k.relative_key.name] = _coords(k.relative_key.data)
        acc += k.value * (_coords(k.data) - rel)
    return acc


def _targets(bm, rasgos):
    """Carga los rasgos {target: peso} como formas de MakeHuman; devuelve las formas creadas."""
    ks = []
    for nombre, w in rasgos.items():
        if abs(w) < 1e-4: continue
        ruta = _TS.target_full_path(nombre)
        if ruta is None: raise RuntimeError("No existe el rasgo de MakeHuman " + nombre)
        ks.append(_TS.load_target(bm, ruta, weight=float(w), name="rasgo_" + nombre))
    return ks


class Cuerpo: pass


def _activo(ob):
    for o in bpy.context.view_layer.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob


def _marco_mano(H, lr):
    """La mano: y de la muñeca a los nudillos del medio, x de través (del meñique al índice)."""
    y = (H["middle_01_" + lr] - H["hand_" + lr]).normalized()
    x = H["index_01_" + lr] - H["pinky_01_" + lr]
    x = (x - y * x.dot(y)).normalized(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()


def _gira(b):
    """Solo se ponen como en Aria brazos, manos y piernas (lo que el Animador mueve desde el reposo); la columna, el cuello y
    la cabeza se quedan rectos, como los trae MakeHuman (girarlos inclinaba todo el cuerpo hacia delante)."""
    return not (b in ("pelvis", "neck_01", "head") or b.startswith("spine_"))


def crear(macro, pose, tris=4200, nombre="Cuerpo", rasgos=None, variantes=(), cabeza=1.0):
    """rasgos: {target de MakeHuman: peso} de la cara propia de la tropa (nariz, boca, pómulos…).
    variantes: [{target: peso}…] otras caras; se devuelven como desplazamientos (c.caras) para hacer formas (blendshapes)
    con las que el juego da a cada soldado una cara distinta.  cabeza: cuánto se protege la cabeza al reducir triángulos
    (0 = nada, como antes; 1 = la cara conserva casi todo su detalle: nariz, párpados, labios, orejas)."""
    HS = _mpfb()
    antes = set(bpy.data.objects)
    bm = HS.create_human(macro_detail_dict=macro)
    rig = HS.add_builtin_rig(bm, "game_engine")
    _activo(bm)
    if rasgos: _targets(bm, rasgos)
    # las variantes de cara, antes de aplicar las formas: posiciones de cada una (todos los vértices, en el sitio de MakeHuman)
    var_pos = []
    if variantes and bm.data.shape_keys:
        base_pos = _mezcla(bm.data)
        for vr in variantes:
            ks = _targets(bm, vr)
            var_pos.append(_mezcla(bm.data) - base_pos)
            for k in ks: bm.shape_key_remove(k)
    if bm.data.shape_keys: bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    mw = bm.matrix_world.copy()
    # el cuerpo entero sin reducir (para colocar luego las variantes de cara): posiciones, caras y pesos de cada vértice
    gi_body = bm.vertex_groups["body"].index
    orig_pos = np.array([tuple(mw @ v.co) for v in bm.data.vertices])
    en_cuerpo = np.array([any(e.group == gi_body and e.weight > 0.5 for e in v.groups) for v in bm.data.vertices])
    orig_caras = [list(p.vertices) for p in bm.data.polygons if all(en_cuerpo[i] for i in p.vertices)]
    nombres0 = {g.index: g.name for g in bm.vertex_groups}
    orig_pesos = [[(nombres0[e.group], e.weight) for e in v.groups if e.weight > 0] for v in bm.data.vertices]
    M3 = mw.to_3x3()
    var_pos = [np.array([tuple(M3 @ Vector(d)) for d in dv]) for dv in var_pos]

    # los ojos (el globo es geometría de ayuda que luego se quita): centro y radio
    ojos = []
    for g in ("helper-l-eye", "helper-r-eye"):
        gi = bm.vertex_groups[g].index
        pts = [mw @ v.co for v in bm.data.vertices if any(e.group == gi and e.weight > 0.5 for e in v.groups)]
        c = sum(pts, Vector()) / len(pts)
        ojos.append((c, max((p - c).length for p in pts)))

    # el esqueleto de MakeHuman, tal cual sale
    rm = rig.matrix_world
    M = {b.name: (rm @ b.head_local, rm @ b.tail_local, rm @ b.matrix_local) for b in rig.data.bones}
    padre = {b.name: (b.parent.name if b.parent else None) for b in rig.data.bones}
    orden = [b.name for b in rig.data.bones]   # los padres antes que los hijos

    # fuera la armadura y lo oculto (ayudas: ojos, dientes, pelo…); los grupos que no son huesos, también
    for md in list(bm.modifiers):
        if md.type == "ARMATURE": bm.modifiers.remove(md)
    bm.parent = None; bm.matrix_world = mw
    _activo(bm)
    for md in list(bm.modifiers):
        bpy.ops.object.modifier_apply(modifier=md.name)
    for g in list(bm.vertex_groups):
        if g.name not in M: bm.vertex_groups.remove(g)

    # menos triángulos (los pesos se conservan), simétrico. Con «cabeza», en dos pasos: primero el cuerpo (la cabeza protegida
    # por un grupo de peso), luego la cabeza sola hasta cabeza·3500 triángulos: así la cara conserva nariz, párpados y labios.
    # (Ojo: en el diezmado, el peso 1 del grupo es «se diezma»; con invert_vertex_group, «se protege».)
    def diezmar(ratio, grupo=None, invertir=False):
        d = bm.modifiers.new("Menos", "DECIMATE"); d.decimate_type = "COLLAPSE"; d.ratio = max(0.01, min(1.0, ratio))
        d.use_symmetry = True; d.symmetry_axis = "X"
        if grupo: d.vertex_group = grupo; d.invert_vertex_group = invertir; d.vertex_group_factor = 1000.0
        _activo(bm); bpy.ops.object.modifier_apply(modifier=d.name)
    def n_tris(): return sum(len(p.vertices) - 2 for p in bm.data.polygons)
    def grupo_cabeza():
        if "_cabeza" in bm.vertex_groups: bm.vertex_groups.remove(bm.vertex_groups["_cabeza"])
        gh = bm.vertex_groups["head"].index
        gp = bm.vertex_groups.new(name="_cabeza")
        en = set()
        for v in bm.data.vertices:
            w = sum(e.weight for e in v.groups if e.group == gh)
            if w > 0.05: gp.add([v.index], 1.0, "REPLACE"); en.add(v.index)
        return sum(len(p.vertices) - 2 for p in bm.data.polygons if all(i in en for i in p.vertices))
    n = n_tris()
    if tris and n > tris:
        if cabeza > 0 and "head" in bm.vertex_groups:
            ht = grupo_cabeza()
            objetivo_cabeza = int(3500 * cabeza)
            if n - ht > tris: diezmar((tris + ht) / n, "_cabeza", True)          # el cuerpo
            ht = grupo_cabeza(); n = n_tris()
            if ht > objetivo_cabeza: diezmar((n - ht + objetivo_cabeza) / n, "_cabeza", False)    # la cabeza
            bm.vertex_groups.remove(bm.vertex_groups["_cabeza"])
        else:
            diezmar(tris / n)

    # ── a la postura de Aria: cada hueso gira de su dirección a la de Aria, en cadena (los hijos siguen al padre) ──
    X = {}
    nueva = {}
    for b in orden:
        h, t, _ = M[b]
        if b not in pose or padre[b] is None:
            X[b] = Matrix.Identity(4); nueva[b] = h; continue
        hp = X[padre[b]] @ h
        if not _gira(b):
            X[b] = Matrix.Translation(hp - h); nueva[b] = hp; continue
        if b.startswith("hand_"):
            lr = b[-1]
            Hm = {k: v[0] for k, v in M.items()}
            Ha = {k: v[0] for k, v in pose.items()}
            R = (_marco_mano(Ha, lr) @ _marco_mano(Hm, lr).inverted()).to_4x4()
        else:
            dm = (t - h).normalized(); da = (pose[b][1] - pose[b][0]).normalized()
            R = dm.rotation_difference(da).to_matrix().to_4x4()
        X[b] = Matrix.Translation(hp) @ R @ Matrix.Translation(-h)
        nueva[b] = hp

    me = bm.data
    nombres = {g.index: g.name for g in bm.vertex_groups}
    for v in me.vertices:
        p = mw @ v.co
        acc = Vector(); s = 0.0
        for e in v.groups:
            b = nombres.get(e.group)
            if b is None or e.weight <= 0: continue
            acc += (X[b] @ p) * e.weight; s += e.weight
        v.co = mw.inverted() @ (acc / s if s > 0 else X["pelvis"] @ p)

    # al suelo
    dz = -min((mw @ v.co).z for v in me.vertices)
    for v in me.vertices: v.co.z += dz / mw.to_scale()[2]
    T = Matrix.Translation((0, 0, dz))
    for b in X: X[b] = T @ X[b]

    # el esqueleto nuevo: el de MakeHuman con cada hueso movido igual que su malla
    _activo(rig)
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in rig.data.edit_bones:
        _, _, ml = M[eb.name]
        L = eb.length
        eb.matrix = rm.inverted() @ X[eb.name] @ ml
        eb.length = L
    bpy.ops.object.mode_set(mode="OBJECT")
    _activo(rig)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    _activo(bm)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # el cuerpo entero, puesto igual (para las variantes de cara): posiciones y desplazamientos en su sitio final
    def pon(p, pesos):
        acc = Vector(); s_ = 0.0
        for b, w in pesos:
            if b in X: acc += (X[b] @ p) * w; s_ += w
        return acc / s_ if s_ > 0 else X["pelvis"] @ p
    c_full = None
    if var_pos:
        idx = np.nonzero(en_cuerpo)[0]
        nuevo = {int(i): k for k, i in enumerate(idx)}
        pos = [pon(Vector(orig_pos[i]), orig_pesos[i]) for i in idx]
        dels = []
        for dv in var_pos:
            dl = []
            for i in idx:
                if abs(dv[i][0]) + abs(dv[i][1]) + abs(dv[i][2]) < 1e-6: dl.append(Vector()); continue
                # el desplazamiento gira con el hueso (la cabeza no gira, pero así vale para todo)
                R = Vector(); s_ = 0.0
                for b, w in orig_pesos[i]:
                    if b in X: R += (X[b].to_3x3() @ Vector(dv[i])) * w; s_ += w
                dl.append(R / s_ if s_ > 0 else Vector(dv[i]))
            dels.append(dl)
        c_full = (pos, [[nuevo[i] for i in f] for f in orig_caras], dels)

    c = Cuerpo()
    c.caras = c_full
    c.esq = rig; c.cuerpo = bm
    c.H = {b.name: b.head_local.copy() for b in rig.data.bones}
    c.TL = {b.name: b.tail_local.copy() for b in rig.data.bones}
    c.ojos = [(X["head"] @ o + Vector((0, 0, 0)), r) for o, r in ojos]
    bm.name = nombre; rig.name = "Esqueleto"; rig.data.name = "Esqueleto"
    c.otros = [o for o in bpy.data.objects if o not in antes and o not in (bm, rig)]
    for o in c.otros: bpy.data.objects.remove(o, do_unlink=True)
    return c
