# -*- coding: utf-8 -*-
"""
Prepara el modelo del autor «Adrian Varek vNN.blend» para el conversor de héroes (blender_heroe_juego.py), en una COPIA:
el archivo del autor no se toca.

El modelo de Adrian no tiene esqueleto, pero su cuerpo («Adrian · cuerpo humano completo» / «piel visible con armadura»)
es la malla base de MakeHuman (13.380 vértices, mismo orden). Así que:
  1. se crea un humano de MakeHuman (MPFB) con el esqueleto «game_engine» (los mismos huesos y nombres que Aria);
  2. cada articulación se expresa como el centro de sus vértices vecinos de MakeHuman más un pequeño desvío, y se vuelve a
     poner sobre los mismos vértices del cuerpo de Adrian: el esqueleto queda en SU postura y con SUS medidas;
  3. la piel recibe los pesos de MakeHuman vértice a vértice (misma malla);
  4. cada prenda toma los pesos del punto más cercano del cuerpo (la capa y el manto, solo del tronco: no siguen a las
     piernas); la espada cuelga de la mano derecha y el escudo, entero, de la izquierda (como el de Aria);
  5. las piezas visibles se renombran «Adrian_…» con las palabras que entiende el conversor (Cabeza, Capa, Coraza…).

    blender --background "Adrian Varek v30.blend" --python Herramientas/preparar_adrian.py -- <salida.blend>

Sin --factory-startup: la extensión MPFB es del usuario.
"""
import bpy, bmesh, sys, math, addon_utils
import numpy as np
from importlib import import_module
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SALIDA = argv[0]
esc = bpy.context.scene
vl = bpy.context.view_layer
def log(*a): print("[Prep]", *a, flush=True)


def activo(ob):
    for o in vl.objects: o.select_set(False)
    ob.select_set(True); vl.objects.active = ob


CUERPO = bpy.data.objects["Adrian · cuerpo humano completo"]
PIEL = bpy.data.objects["Adrian · piel visible con armadura"]
NV = 13380
assert len(CUERPO.data.vertices) == NV and len(PIEL.data.vertices) == NV

# ── 1. el humano de referencia de MakeHuman, con su esqueleto ──
mods = [m.__name__ for m in addon_utils.modules() if m.__name__.split(".")[-1] == "mpfb"]
addon_utils.enable(mods[0], default_set=True)
HS = import_module(mods[0] + ".services.humanservice").HumanService
antes = set(bpy.data.objects)
ref = HS.create_human()
rig_ref = HS.add_builtin_rig(ref, "game_engine")
mw_ref = ref.matrix_world.copy()
dg = bpy.context.evaluated_depsgraph_get()
# la malla de referencia tal cual se ve en su reposo (con las formas de MakeHuman aplicadas, sin la armadura)
for md in ref.modifiers: md.show_viewport = False
dg.update()
ev = ref.evaluated_get(dg)
me_ev = bpy.data.meshes.new_from_object(ev)
R = np.array([tuple(mw_ref @ v.co) for v in me_ev.vertices[:NV]], np.float64)
# misma malla: las caras del cuerpo tienen los mismos índices
iguales = sum(1 for i in range(0, len(CUERPO.data.polygons), 97)
              if tuple(CUERPO.data.polygons[i].vertices) == tuple(me_ev.polygons[i].vertices))
total = len(range(0, len(CUERPO.data.polygons), 97))
log("caras iguales a MakeHuman:", iguales, "de", total)
assert iguales >= total * 0.98, "el cuerpo de Adrian no es la malla de MakeHuman"

rm = rig_ref.matrix_world
B_REF = {b.name: (rm @ b.head_local, rm @ b.tail_local, (rm @ b.matrix_local).to_3x3().normalized()) for b in rig_ref.data.bones}
PADRE = {b.name: (b.parent.name if b.parent else None) for b in rig_ref.data.bones}
ORDEN = [b.name for b in rig_ref.data.bones]

# los pesos de MakeHuman por vértice (solo huesos)
huesos = set(B_REF)
nombres_g = {g.index: g.name for g in ref.vertex_groups}
PESOS = [dict() for _ in range(NV)]
for v in ref.data.vertices[:NV]:
    for e in v.groups:
        n = nombres_g.get(e.group)
        if n in huesos and e.weight > 0.001: PESOS[v.index][n] = e.weight
log("vértices con peso:", sum(1 for p in PESOS if p), "de", NV)

# ── 2. el cuerpo de Adrian (su malla base, en su postura) y sus articulaciones ──
# Las articulaciones y los pesos de la ropa salen de la PIEL VISIBLE, tal como se ve (con sus formas: «Alineación de las
# muñecas», las de la cara), no del «cuerpo humano completo»: en la v36 ese cuerpo está en otra postura y girado 19°
# (hasta 50 cm de diferencia en los pies, 12 cm de media en las manos), y la armadura está hecha sobre la piel (el brazal,
# a 1 cm de ella y a 8 cm del cuerpo). Con el esqueleto sobre el cuerpo, los huesos de las manos y las piernas caían fuera
# de lo que se ve y Adrian se movía como dislocado (2026-12-08).
_mods = [(m, m.show_viewport) for m in PIEL.modifiers]
for m, _ in _mods: m.show_viewport = False
_dg = bpy.context.evaluated_depsgraph_get(); _dg.update()
_me = PIEL.evaluated_get(_dg).to_mesh()
ma = PIEL.matrix_world
A = np.array([tuple(ma @ v.co) for v in _me.vertices], np.float64)
PIEL.evaluated_get(_dg).to_mesh_clear()
for m, s in _mods: m.show_viewport = s
assert len(A) == NV
A_C = np.array([tuple(CUERPO.matrix_world @ v.co) for v in CUERPO.data.vertices], np.float64)
# por hueso dominante: cuánto se separan la piel y el cuerpo
_dif = {}
for i in range(NV):
    if PESOS[i]:
        b = max(PESOS[i], key=PESOS[i].get); _dif.setdefault(b, []).append(float(np.linalg.norm(A[i] - A_C[i])))
log("piel - cuerpo por hueso (cm):", ", ".join("%s %.1f" % (b, 100 * sum(v) / len(v)) for b, v in sorted(_dif.items()) if not b.startswith(("index", "middle", "ring", "pinky", "thumb"))))
# Solo los brazos, las manos y la cabeza (lo que se ve de la piel) van con la piel: las piernas de la piel, tapadas por
# grebas y botas, están en otra postura que no encaja con ellas (la greba izquierda quedaba fuera de la pierna)
VISIBLE_PIEL = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky", "head", "neck", "jaw", "eye", "tongue", "teeth")
_usa_piel = np.array([bool(PESOS[i]) and max(PESOS[i], key=PESOS[i].get).startswith(VISIBLE_PIEL) for i in range(NV)])
A = np.where(_usa_piel[:, None], A, A_C)
log("articulaciones: brazos, manos y cabeza sobre la piel visible (%d vértices); el resto, sobre el cuerpo" % int(_usa_piel.sum()))
alto_ref = R[:, 2].max() - R[:, 2].min(); alto_a = A[:, 2].max() - A[:, 2].min()
ESC = alto_a / alto_ref
log("altura MakeHuman %.3f, Adrian %.3f (x%.3f)" % (alto_ref, alto_a, ESC))
kd = KDTree(NV)
for i in range(NV): kd.insert(R[i], i)
kd.balance()


def llevar(p, k):
    """Un punto del esqueleto de referencia, puesto sobre los mismos vértices del cuerpo de Adrian."""
    vec = kd.find_n(p, k)
    idx = [i for _, i, _ in vec]
    m_r = R[idx].mean(0); m_a = A[idx].mean(0)
    # el desvío, en el marco de esos vértices (su forma principal), para que siga al miembro si está girado
    Cr = R[idx] - m_r; Ca = A[idx] - m_a
    H = Cr.T @ Ca
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    Rot = Vt.T @ np.diag([1, 1, d]) @ U.T
    return Vector(m_a + Rot @ (np.array(p) - m_r) * ESC)


def k_de(b):
    if any(b.startswith(x) for x in ("thumb", "index", "middle", "ring", "pinky")): return 10
    if b.startswith(("hand", "foot", "ball")): return 18
    return 30


NUEVO = {}
for b in ORDEN:
    h, t, _ = B_REF[b]
    if b == "Root": NUEVO[b] = (h.copy(), t.copy()); continue
    NUEVO[b] = (llevar(h, k_de(b)), llevar(t, k_de(b)))
# los huesos unidos: la cabeza del hijo = la cola del padre (como en el de referencia)
for b in ORDEN:
    p = PADRE[b]
    if p and p != "Root" and (B_REF[b][0] - B_REF[p][1]).length < 1e-4:
        NUEVO[b] = (NUEVO[p][1], NUEVO[b][1])


def marco_mano(H, lr):
    y = (H["middle_01_" + lr] - H["hand_" + lr]).normalized()
    x = H["index_01_" + lr] - H["pinky_01_" + lr]
    x = (x - y * x.dot(y)).normalized(); z = x.cross(y)
    return Matrix((x, y, z)).transposed()


# el esqueleto de Adrian: copia del de referencia con cada hueso en su sitio (el giro sobre su eje se conserva)
rig = rig_ref.copy(); rig.data = rig_ref.data.copy(); rig.name = "Adrian_Rig"; rig.data.name = "Adrian_Rig"
esc.collection.objects.link(rig)
rig.parent = None; rig.matrix_world = Matrix.Identity(4)
rig.animation_data_clear()
activo(rig)
bpy.ops.object.mode_set(mode="EDIT")
Hr = {b: B_REF[b][0] for b in ORDEN}; Ha = {b: NUEVO[b][0] for b in ORDEN}
for eb in rig.data.edit_bones:
    h, t = NUEVO[eb.name]
    _, _, m3 = B_REF[eb.name]
    if eb.name.startswith("hand_"):
        Rg = marco_mano(Ha, eb.name[-1]) @ marco_mano(Hr, eb.name[-1]).inverted()
    else:
        d_ref = (B_REF[eb.name][1] - B_REF[eb.name][0]).normalized(); d_new = (t - h).normalized()
        Rg = d_ref.rotation_difference(d_new).to_matrix()
    M = (Rg @ m3).to_4x4(); M.translation = h
    eb.matrix = M
    eb.length = max(0.005, (t - h).length)
bpy.ops.object.mode_set(mode="OBJECT")
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
    for c in list(pb.constraints): pb.constraints.remove(c)
log("esqueleto:", len(rig.data.bones), "huesos; pelvis", tuple(round(x, 3) for x in rig.data.bones["pelvis"].head_local),
    "cabeza", tuple(round(x, 3) for x in rig.data.bones["head"].head_local),
    "manos", tuple(round(x, 3) for x in rig.data.bones["hand_l"].head_local), tuple(round(x, 3) for x in rig.data.bones["hand_r"].head_local))

# fuera el humano de referencia
for o in [o for o in bpy.data.objects if o not in antes and o is not rig]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.data.meshes.remove(me_ev)


def armar(ob):
    for md in [m for m in ob.modifiers if m.type == "ARMATURE"]: ob.modifiers.remove(md)
    md = ob.modifiers.new("Esqueleto", "ARMATURE"); md.object = rig
    # la armadura, la primera (antes del subdividir o del solidificar)
    activo(ob); bpy.ops.object.modifier_move_to_index(modifier=md.name, index=0)


def poner_grupos(ob, pesos):
    """pesos: lista (por vértice) de {hueso: peso}."""
    grupos = {}
    for i, pw in enumerate(pesos):
        for h, w in pw.items():
            g = grupos.get(h) or ob.vertex_groups.get(h) or ob.vertex_groups.new(name=h)
            grupos[h] = g
            g.add([i], w, "REPLACE")


# ── 3. la piel: pesos de MakeHuman por índice, y partida en cabeza y brazos (cada una con su recuadro de textura) ──
gm = PIEL.vertex_groups["Cabeza, cuello, brazos y manos"]
en_mascara = [any(e.group == gm.index and e.weight > 0.5 for e in v.groups) for v in PIEL.data.vertices]
cab_h = rig.data.bones["neck_01"].head_local
def es_cabeza(i):
    d = PESOS[i]
    if not d: return A[i][2] > cab_h.z
    dom = max(d, key=d.get)
    return dom in ("head", "neck_01") or dom.startswith(("eye", "jaw", "tongue", "teeth")) or (A[i][2] > cab_h.z and not dom.startswith(("clavicle", "upperarm")))
cabeza_v = [en_mascara[i] and es_cabeza(i) for i in range(NV)]
brazo_v = [en_mascara[i] and not cabeza_v[i] for i in range(NV)]
log("piel: cabeza", sum(cabeza_v), "brazos", sum(brazo_v), "vértices")

poner_grupos(PIEL, [PESOS[i] for i in range(NV)])
PIEL_B = PIEL.copy(); PIEL_B.data = PIEL.data.copy()      # la misma malla (con sus formas de la cara), otra máscara
esc.collection.objects.link(PIEL_B)
for ob, sel, nom in ((PIEL, cabeza_v, "Solo_cabeza"), (PIEL_B, brazo_v, "Solo_brazos")):
    g = ob.vertex_groups.get(nom) or ob.vertex_groups.new(name=nom)
    g.add([i for i in range(NV) if sel[i]], 1.0, "REPLACE")
    for md in ob.modifiers:
        if md.type == "MASK": md.vertex_group = nom
    armar(ob)
PIEL.name = "Adrian_Cabeza"; PIEL_B.name = "Adrian_Body_brazos"

# el cuerpo entero, como fuente de pesos para la ropa
me_c = CUERPO.data
me_c.calc_loop_triangles()
TRI = np.array([tuple(t.vertices) for t in me_c.loop_triangles], np.int32)
arbol = BVHTree.FromPolygons([tuple(p) for p in A.tolist()], TRI.tolist(), all_triangles=True)
PIERNA_BRAZO = ("thigh", "calf", "foot", "ball", "upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")
tronco_tri = np.array([all(not (PESOS[v] and max(PESOS[v], key=PESOS[v].get).startswith(PIERNA_BRAZO)) for v in t) for t in TRI])
arbol_tronco = BVHTree.FromPolygons([tuple(p) for p in A.tolist()], TRI[tronco_tri].tolist(), all_triangles=True)
TRI_T = TRI[tronco_tri]
# sin brazos: la mano cuelga junto a la cadera y la túnica o los faldones tomaban sus pesos (se iban con la espada)
BRAZO = PIERNA_BRAZO[4:]
sb_tri = np.array([all(not (PESOS[v] and max(PESOS[v], key=PESOS[v].get).startswith(BRAZO)) for v in t) for t in TRI])
TRI_SB = TRI[sb_tri]
arbol_sb = BVHTree.FromPolygons([tuple(p) for p in A.tolist()], TRI_SB.tolist(), all_triangles=True)


def bari(q, a, b, c):
    v0, v1, v2 = b - a, c - a, q - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01
    if abs(den) < 1e-14: return (1.0, 0.0, 0.0)
    v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return (max(0.0, 1 - v - w), max(0.0, v), max(0.0, w))


def pesos_cercanos(ob, como):
    arb, tris = {"tronco": (arbol_tronco, TRI_T), "falda": (arbol_sb, TRI_SB)}.get(como, (arbol, TRI))
    mw = ob.matrix_world
    r = []
    for v in ob.data.vertices:
        loc, _, f, _ = arb.find_nearest(mw @ v.co)
        acc = {}
        if f is not None:
            t = tris[f]
            bc = bari(np.array(loc), A[t[0]], A[t[1]], A[t[2]])
            for k in range(3):
                for h, w in PESOS[t[k]].items(): acc[h] = acc.get(h, 0) + bc[k] * w
        gs = sorted(((w, h) for h, w in acc.items() if w > 0.01), reverse=True)[:4]
        s = sum(w for w, _ in gs) or 1
        r.append({h: w / s for w, h in gs} if gs else {"pelvis": 1.0})
    return r


# ── 4. las piezas visibles: nombre para el conversor y pesos ──
def visible(o): return o.name in vl.objects and o.visible_get() and not o.hide_render
# palabra del nombre del autor → (nombre para el conversor, cómo se pesa)
#   "cuerpo" = del punto más cercano del cuerpo; "falda" = del cuerpo sin los brazos; "tronco" = solo del tronco; ("hueso", h) = entero a ese hueso
REGLAS = [
    ("Espada", "Espada", ("hueso", "hand_r")), ("Puño de espada", "Espada_puno", ("hueso", "hand_r")),
    ("Pomo", "Espada_pomo", ("hueso", "hand_r")), ("empuñadura", "Espada_costura", ("hueso", "hand_r")),
    # v36 (2026-12-08): la hoja, la guarda y las virolas cambiaron de nombre; sin regla iban al cuerpo, pesadas a los muslos
    # (la hoja salía curvada y no seguía a la mano). Con «Espada» en el nombre el conversor las lleva en <id>_Arma.
    ("Hoja de doble filo", "Espada_hoja", ("hueso", "hand_r")), ("Guarda de gavilanes", "Espada_guarda", ("hueso", "hand_r")),
    ("Virola", "Espada_virola", ("hueso", "hand_r")), ("Ligadura helicoidal", "Espada_ligadura", ("hueso", "hand_r")),
    ("Escudo", "Escudo", ("hueso", "hand_l")), ("Asa posterior", "Escudo_asa", ("hueso", "hand_l")),
    ("Capa", "Capa", "tronco"), ("Manto", "Manto", "tronco"),
    ("Coraza con dragón", "Coraza", "falda"), ("Borde acabado · Coraza", "Ribetes_coraza", "falda"),
    ("Cinturón", "Cinturon", "falda"), ("Lámina de cuero", "Faldones", "falda"), ("Filete lateral", "Faldones_filete", "falda"),
    ("Remache", "Remaches", "falda"),
    ("Hombrera segmentada", "Hombrera", "cuerpo"),
    ("Lama articulada", "Hombrera_lama", "cuerpo"), ("Canto de bronce", "Hombrera_canto", "cuerpo"), ("Brazal", "Brazal", "cuerpo"), ("Borde acabado · Brazal", "Ribetes_brazal", "cuerpo"),
    ("Manga", "Manga", "cuerpo"), ("Cota de malla", "Manga_malla", "cuerpo"),
    ("Fíbula", "Fibula", "cuerpo"),
    ("Túnica", "Tunica", "falda"), ("Galón", "Ribetes_galon", "falda"), ("Bordado", "Ribetes_bordado", "falda"),
    ("Cuello de cuero", "Cuello_cuero", "cuerpo"),
    ("Bota", "Botas", "falda"), ("Suela", "Botas_suela", "falda"), ("Pierna", "Pierna", "falda"),
    ("Greba", "Greba", "falda"), ("Nervadura", "Greba_nervadura", "falda"), ("Hoja cincelada", "Greba_hoja", "falda"),
    ("Correa", "Greba_correa", "falda"), ("Costura de correa", "Greba_costura", "falda"),
    ("Hebilla", "Greba_hebilla", "falda"), ("Rodillera", "Rodillera", "falda"), ("Reborde de rodillera", "Rodillera_reborde", "falda"),
    ("Cresta de rodillera", "Rodillera_cresta", "falda"), ("Palmetas", "Greba_palmetas", "falda"),
    ("ojo derecho", "Ojo_D", ("hueso", "head")), ("ojo izquierdo", "Ojo_I", ("hueso", "head")),
]
# el pelo: fibras de la melena (las cejas, la barba y el bigote van pintados en la piel)
PELO = ("Raya y capas", "Capas temporales", "Fibras de la nuca", "Cabellos sueltos", "Ondas de la sien")

usados = {}
def nombre_nuevo(base):
    usados[base] = usados.get(base, 0) + 1
    return "Adrian_" + base + ("" if usados[base] == 1 else "_%d" % usados[base])


piezas = [o for o in esc.objects if visible(o) and o.type in ("MESH", "CURVE") and o not in (PIEL, PIEL_B, CUERPO) and o.name != "Suelo de estudio"]
convertidas = 0
for o in piezas:
    regla = None
    for clave, nom, como in REGLAS:
        if clave.lower() in o.name.lower():
            regla = (nom, como)       # la última que encaja gana (de lo general a lo particular)
    if regla is None:
        if "pestañas" in o.name.lower(): continue       # no se ven a la escala del juego
        log("SIN REGLA:", o.name); regla = (o.name.split(" ")[0], "cuerpo")
    nom, como = regla
    if o.type == "CURVE":
        activo(o); bpy.ops.object.convert(target="MESH"); convertidas += 1
    nuevo = nombre_nuevo(nom)
    if isinstance(como, tuple):
        h = rig.data.bones[como[1]]
        mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = h.name
        o.matrix_world = mw
    else:
        if o.data.users > 1: o.data = o.data.copy()
        o.vertex_groups.clear()
        poner_grupos(o, pesos_cercanos(o, como))
        armar(o)
    o.name = nuevo
log("curvas convertidas en malla:", convertidas)

# las piezas repetidas (Faldones, Faldones_2…), juntas: el conversor hornea cada pieza aparte y cada horneado cuesta unos
# segundos de preparación (185 piezas eran ~45 min). Los pesos y el hueso del que cuelgan se conservan.
grupos = {}
for o in list(esc.objects):
    if o.name.startswith("Adrian_") and o.type == "MESH" and o not in (PIEL, PIEL_B):
        base = o.name.rsplit("_", 1)[0] if o.name.rsplit("_", 1)[-1].isdigit() else o.name
        grupos.setdefault((base, o.parent_bone if o.parent == rig else ""), []).append(o)
juntadas = 0
for (base, hb), lista in grupos.items():
    if len(lista) < 2: continue
    for o in lista:
        if o.data.users > 1: o.data = o.data.copy()
        activo(o)
        for md in [m for m in o.modifiers if m.type != "ARMATURE"]:
            bpy.ops.object.modifier_apply(modifier=md.name)
    destino = next((o for o in lista if o.name == base), lista[0])
    for o in vl.objects: o.select_set(False)
    for o in lista: o.select_set(True)
    vl.objects.active = destino
    bpy.ops.object.join()
    destino.name = base; juntadas += len(lista) - 1
log("piezas juntadas:", juntadas)


# ── 5. de pie y simétrico: las piernas, rectas y bajo las caderas ──
# El modelo del autor está posado: la pierna derecha ~10 cm adelantada y la rodilla izquierda bloqueada hacia atrás (por
# detrás de la recta cadera-tobillo). El juego anima sumando a ese reposo: Adrian andaba con un pie siempre delante y la
# rodilla izquierda se doblaba al revés (2026-12-08: «camina como con una pierna que pareciera dislocada»). Aquí cada
# pierna se pone con el tobillo bajo su cadera, a la misma altura (los pies siguen en el suelo) y la rodilla un poco hacia
# delante; las mallas se deforman con sus pesos (como el modificador de armadura, también en sus formas de la cara) y esa
# postura pasa a ser el reposo del esqueleto.
def pierna_neutra():
    B = rig.data.bones
    ADELANTE = Vector((0, -1, 0))          # MakeHuman mira hacia -Y
    # las dos piernas, del mismo largo: las articulaciones salen del centro de sus vértices y, con su postura (la derecha
    # doblada, la izquierda bloqueada), el muslo derecho medía 1,7 cm más; puestas rectas, esa rodilla quedaba el doble de
    # adelantada que la otra. Rodilla y tobillo se corren a lo largo de su hueso (menos de 1 cm, sin mover la piel) hasta
    # los largos medios. (Moverlos hacia otro lado no vale: con la pierna casi recta, cambiar 1 cm el largo desplazaba la
    # rodilla 4 cm fuera de la piel)
    def lp(lr): return ((B["calf_" + lr].head_local - B["thigh_" + lr].head_local).length, (B["foot_" + lr].head_local - B["calf_" + lr].head_local).length)
    L1 = (lp("l")[0] + lp("r")[0]) / 2; L2 = (lp("l")[1] + lp("r")[1]) / 2
    activo(rig); bpy.ops.object.mode_set(mode="EDIT")
    E = rig.data.edit_bones
    for lr in ("l", "r"):
        H = E["thigh_" + lr].head.copy(); K = E["calf_" + lr].head.copy(); A_ = E["foot_" + lr].head.copy()
        K2 = H + (K - H).normalized() * L1
        A2 = K2 + (A_ - K).normalized() * L2
        E["thigh_" + lr].tail = K2; E["calf_" + lr].head = K2; E["calf_" + lr].tail = A2; E["foot_" + lr].head = A2
        log("pierna %s igualada: rodilla %.2f cm, tobillo %.2f cm" % (lr, (K2 - K).length * 100, (A2 - A_).length * 100))
    bpy.ops.object.mode_set(mode="OBJECT")
    B = rig.data.bones
    D = {}
    ap = (abs(B["foot_l"].head_local.x - B["thigh_l"].head_local.x) + abs(B["foot_r"].head_local.x - B["thigh_r"].head_local.x)) / 2
    for lr in ("l", "r"):
        H = B["thigh_" + lr].head_local.copy(); K = B["calf_" + lr].head_local.copy(); A_ = B["foot_" + lr].head_local.copy()
        l1, l2 = (K - H).length, (A_ - K).length
        # el tobillo, bajo la cadera (con la apertura media de las dos piernas), con la rodilla doblada 6°: casi recta,
        # como de pie relajado. Si así el pie baja un poco, baja igual en las dos: el juego pone en el suelo lo más bajo
        lado = 1 if H.x > 0 else -1
        d = math.sqrt(l1 * l1 + l2 * l2 + 2 * l1 * l2 * math.cos(math.radians(6)))
        dy = -0.005
        A2 = Vector((H.x + lado * ap, H.y + dy, H.z - math.sqrt(max(1e-6, d * d - ap * ap - dy * dy))))
        # la rodilla: en el plano de la pierna, hacia delante
        u = (A2 - H).normalized()
        cosa = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
        a = math.acos(max(-1.0, min(1.0, cosa)))
        pol = (ADELANTE - u * ADELANTE.dot(u)).normalized()
        K2 = H + u * (l1 * math.cos(a)) + pol * (l1 * math.sin(a))
        R1 = (K - H).rotation_difference(K2 - H).to_matrix().to_4x4()
        Dm = Matrix.Translation(H) @ R1 @ Matrix.Translation(-H)
        R2 = (R1.to_3x3() @ (A_ - K)).rotation_difference(A2 - K2).to_matrix().to_4x4() @ R1
        Dc = Matrix.Translation(K2) @ R2 @ Matrix.Translation(-K)
        Dp = Matrix.Translation(A2 - A_)        # el pie, con su giro de antes (pisaba plano)
        D["thigh_" + lr], D["calf_" + lr], D["foot_" + lr] = Dm, Dc, Dp
        log("pierna %s: tobillo %s → %s, rodilla %s → %s" % (lr, tuple(round(x, 3) for x in A_), tuple(round(x, 3) for x in A2),
                                                              tuple(round(x, 3) for x in K), tuple(round(x, 3) for x in K2)))
    # cada hueso, con la deformación de su tramo (los de giro del muslo, la del muslo; los dedos del pie, la del pie)
    def tramo(b):
        x = b
        while x is not None:
            if x.name in D: return D[x.name]
            x = x.parent
        return None
    DEF = {b.name: tramo(b) for b in B if tramo(b) is not None}
    # las mallas armadas: lo mismo que hace el modificador de armadura (pesos normalizados entre los grupos de huesos)
    n_ob = 0
    for ob in esc.objects:
        if ob.type != "MESH" or not any(m.type == "ARMATURE" and m.object == rig for m in ob.modifiers): continue
        nombres = {g.index: g.name for g in ob.vertex_groups}
        mw = ob.matrix_world; mi = mw.inverted()
        claves = [k.data for k in ob.data.shape_keys.key_blocks] if ob.data.shape_keys else []
        movidos = 0
        for v in ob.data.vertices:
            tot = 0.0; parts = []
            for e in v.groups:
                n = nombres.get(e.group)
                if n in B and e.weight > 0:
                    tot += e.weight
                    if n in DEF: parts.append((e.weight, DEF[n]))
            if not parts or tot < 1e-4: continue
            def mover(co):
                p = mw @ co; s = Vector((0, 0, 0))
                for w, M in parts: s += (M @ p - p) * w
                return mi @ (p + s / tot)
            v.co = mover(v.co)
            for kd_ in claves: kd_[v.index].co = mover(kd_[v.index].co)
            movidos += 1
        if movidos: n_ob += 1
        ob.data.update()
    # el esqueleto: esa postura, como reposo
    activo(rig)
    bpy.ops.object.mode_set(mode="POSE")
    for b in rig.data.bones:
        if b.name in DEF:
            rig.pose.bones[b.name].matrix = DEF[b.name] @ b.matrix_local
            vl.update()
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    log("piernas en reposo neutro; mallas deformadas:", n_ob)


pierna_neutra()

for o in esc.objects:
    if o.type == "CURVES" and visible(o):
        if any(k in o.name for k in PELO): o.name = nombre_nuevo("Pelo")
        # (barba, bigote y cejas: sin prefijo, el conversor no los toma)

log("piezas Adrian_:", sorted(o.name for o in esc.objects if o.name.startswith("Adrian_")))

# las caras de muchos lados y curvas (el frente del escudo, una sola cara de 8 lados combada, con la imagen de los grabados):
# el conversor las parte en triángulos a su manera y, al hornear, entre su partición y la de Blender los rayos se colaban
# hasta el cuero de detrás (una cuña marrón tapaba los grabados, 2026-12-08). Partidas aquí, las dos mallas son iguales.
import bmesh as _bm
n_tri = 0
for o in esc.objects:
    if o.type != "MESH" or not o.name.startswith("Adrian_"): continue
    if not any(len(p.vertices) > 4 for p in o.data.polygons): continue
    b = _bm.new(); b.from_mesh(o.data)
    grandes = [f for f in b.faces if len(f.verts) > 4]
    _bm.ops.triangulate(b, faces=grandes, quad_method="BEAUTY", ngon_method="BEAUTY")
    b.to_mesh(o.data); b.free(); o.data.update(); n_tri += len(grandes)
log("caras de más de 4 lados partidas en triángulos:", n_tri)
bpy.ops.wm.save_as_mainfile(filepath=SALIDA, copy=True, compress=False)
log("guardado", SALIDA)
