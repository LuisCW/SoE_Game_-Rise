# -*- coding: utf-8 -*-
"""
Las tropas a pie modeladas por código sobre un cuerpo humano de verdad: el hombre de MakeHuman (extensión MPFB), puesto en la
postura de reposo del esqueleto de los héroes (cuerpo_humano.py). Así el Animador del juego las anima igual que a los héroes
(marcha, guardia, ataques, golpes y caída) y los dedos se cierran solos sobre el arma.

La ropa y la armadura se miden sobre el cuerpo de cada tropa (el torso, cada miembro, los pies y la cabeza) y llevan sus
mismos pesos, así que no se cuela la piel al moverse; la piel que queda tapada se quita.

Cada tropa sale en Assets/Resources/Modelos/Tropas/<id>.fbx con:
  <id>_Cuerpo   el cuerpo, la ropa, la armadura y el escudo (pesados a los huesos)
  <id>_Arma     el arma de la mano derecha (toda al hueso de la mano; los arqueros no la llevan: el arco lo pone el juego)
  Esqueleto     los huesos con los nombres del maniquí de Unreal (pelvis, spine_01… hand_r, dedos)
  Pies, Cabeza, Frente, Mano_L, Mano_R   marcas, como en los héroes
Todas las piezas comparten el material de los edificios (texturas en matriz: UV2.x = cuál, color de vértice = tinte, alfa =
oclusión), así que no hay texturas propias. El aspecto de cada tropa es una propuesta, no canon.

    blender --background --python Herramientas/blender_tropas.py -- [--solo legionario,hachero]
        [--salida <carpeta>] [--renders <carpeta>] [--muestras 16]
(sin --factory-startup: hace falta la extensión MPFB del usuario)
"""
import bpy, bmesh, json, math, os, sys, time
from contextlib import contextmanager
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from blender_imperial import Pieza, MATERIALES
import cuerpo_humano
import detalle_figuras as DF
from anatomia import Escultor
# a la escala de una persona (en los edificios se ven de lejos): anillas de la cota de ~2 cm, escamas de ~5 cm
MATERIALES["Malla"] = (MATERIALES["Malla"][0], 0.45, MATERIALES["Malla"][2])
MATERIALES["Escamas"] = (MATERIALES["Escamas"][0], 0.55, MATERIALES["Escamas"][2])

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    if n not in argv: return d
    i = argv.index(n); v = argv[i + 1]; del argv[i:i + 2]; return v
AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.normpath(os.path.join(AQUI, ".."))
SALIDA = os.path.abspath(opcion("--salida", os.path.join(PROY, "Assets", "Resources", "Modelos", "Tropas")))
RENDERS = opcion("--renders"); RENDERS = os.path.abspath(RENDERS) if RENDERS else None
SOLO = [x for x in (opcion("--solo") or "").split(",") if x]
MUESTRAS = int(opcion("--muestras", "16"))
DETALLE = "--sin-detalle" not in argv          # texturas propias horneadas, como los héroes (detalle_figuras.py)
TAM = int(opcion("--textura", "2048"))
TRIS = int(opcion("--tris", "6500"))
TEX = os.path.join(PROY, "Assets", "Resources", "Modelos", "Edificios", "Texturas")
ARIA = os.path.join(PROY, "Assets", "Resources", "Modelos", "Heroes", "aria.fbx")
t0 = time.time()
def log(*a): print("[Tropas %4.0fs]" % (time.time() - t0), *a, flush=True)

DATOS = os.path.join(PROY, "Assets", "Resources", "Datos")
TROPAS = {t["id"]: t for t in json.load(open(os.path.join(DATOS, "tropas.json"), encoding="utf-8"))["tropas"]}
_c = json.load(open(os.path.join(DATOS, "civilizaciones.json"), encoding="utf-8"))
CIVS = {c["id"]: c for c in (_c["civilizaciones"] if isinstance(_c, dict) else _c)}


def hx(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
def mul(c, k): return tuple(min(1.0, x * k) for x in c)
def mez(a, b, t): return tuple(x + (y - x) * t for x, y in zip(a, b))
def S(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def interp(tabla, x):
    """Interpolación lineal en una tabla [(x, valor…)] ordenada por x (fuera de ella, el extremo)."""
    if x <= tabla[0][0]: return tabla[0][1:]
    for a, b in zip(tabla, tabla[1:]):
        if x <= b[0]:
            k = (x - a[0]) / max(b[0] - a[0], 1e-9)
            return tuple(p + (q - p) * k for p, q in zip(a[1:], b[1:]))
    return tabla[-1][1:]


NS = 16       # sectores de los anillos medidos sobre el cuerpo


def polar(pts, cx, cy, minimo=0.01):
    """Radios (NS sectores, empezando en +x y girando hacia +y) de una nube de puntos 2D alrededor de (cx, cy): el más lejano de
    cada sector, sin huecos y algo suavizados (nunca por debajo de lo medido)."""
    r = [0.0] * NS
    for x, y in pts:
        dx, dy = x - cx, y - cy
        k = int(((math.atan2(dy, dx) / (2 * math.pi)) % 1.0) * NS + 0.5) % NS
        d = math.hypot(dx, dy)
        if d > r[k]: r[k] = d
    if max(r) <= 0: return [minimo] * NS
    for _ in range(NS):          # sectores vacíos: el vecino
        for k in range(NS):
            if r[k] <= 0: r[k] = max(r[(k - 1) % NS], r[(k + 1) % NS]) * 0.98
    return [max(r[k], 0.5 * (r[(k - 1) % NS] + r[(k + 1) % NS]), minimo) for k in range(NS)]


def aro_polar(c, e1, e2, radios, extra, seg=None):
    seg = seg or NS
    out = []
    for j in range(seg):
        f = j * NS / seg; k = int(f) % NS; t = f - int(f)
        r = radios[k] * (1 - t) + radios[(k + 1) % NS] * t + extra
        a = 2 * math.pi * j / seg
        out.append(c + e1 * (math.cos(a) * r) + e2 * (math.sin(a) * r))
    return out


# ───────────────────────── la postura de referencia (la de Aria) ─────────────────────────

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=ARIA)
_A = next(o for o in bpy.data.objects if o.type == "ARMATURE")
_dx = -(_A.matrix_world @ _A.data.bones["pelvis"].head_local).x
POSE = {b.name: (_A.matrix_world @ b.head_local + Vector((_dx, 0, 0)), _A.matrix_world @ b.tail_local + Vector((_dx, 0, 0))) for b in _A.data.bones}
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)


def _postura_montado():
    """La de Aria con las piernas de montar: el muslo adelante y abierto (rodea el caballo), la pierna abajo hasta el estribo,
    el pie plano. Solo cuentan las direcciones de los huesos (cuerpo_humano pone cada uno en la suya)."""
    P = dict(POSE)
    for lr in "lr":
        sx = 1.0 if POSE["thigh_" + lr][0].x > 0 else -1.0
        h, t = POSE["thigh_" + lr]; L = (t - h).length
        d = Vector((0.52 * sx, -0.55, -0.65)).normalized(); P["thigh_" + lr] = (h, h + d * L)
        h2 = h + d * L; L2 = (POSE["calf_" + lr][1] - POSE["calf_" + lr][0]).length
        d2 = Vector((0.1 * sx, 0.19, -0.97)).normalized(); P["calf_" + lr] = (h2, h2 + d2 * L2)
        h3 = h2 + d2 * L2
        for b in ("foot_", "ball_"):
            a0, a1 = POSE[b + lr]; off = a0 - POSE["foot_" + lr][0]
            P[b + lr] = (h3 + off, h3 + off + (a1 - a0))
    return P


POSE_MONTADO = _postura_montado()
MONTADOS = {"halcon", "arqueroCaballo", "catafracto", "elefante", "jineteCamello"}   # sentados (el arquero de la torre va de pie)
MONTADO = False

# El torso de las figuras de antes (el «espacio viejo»): las piezas sueltas (zurrones, correas, carcajes) se escribieron
# para él y se llevan al cuerpo nuevo con W(); también las alturas que se dan a tronco(), falda()… (Z()).
TORSO = [(0.84, 0.128), (0.90, 0.146), (0.98, 0.138), (1.05, 0.130), (1.15, 0.142), (1.25, 0.158), (1.33, 0.164),
         (1.39, 0.142), (1.43, 0.088), (1.45, 0.05)]
ESC_T = (1.13, 0.76, 1.0)
YT = -0.005
def R_viejo(z): return interp(TORSO, z)[0]
ALTURAS_VIEJAS = [0.0, 0.482, 0.918, 1.133, 1.443, 1.686]   # suelo, rodilla, pelvis, pecho, cuello, cráneo

BRAZO = ("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")


# ───────────────────────── el cuerpo de cada tropa y sus medidas ─────────────────────────

class Medidas:
    pass


def preparar(c):
    """Toma el cuerpo nuevo y deja en las variables globales sus huesos y sus medidas (las usan todas las piezas)."""
    global ESQ, H, TL, PADRE, SIGUE, COLUMNA, CC, RC, EC, CRANEO, OJOS, CARA, AGARRE, MED, ZMAP, PESOS_KD, PESOS_V
    ESQ = c.esq; H = c.H; TL = c.TL
    PADRE = {b.name: (b.parent.name if b.parent and b.parent.name != "Root" else None) for b in ESQ.data.bones}
    SIGUE = {"pelvis": "spine_01", "spine_01": "spine_02", "spine_02": "spine_03", "spine_03": "neck_01", "neck_01": "head"}
    for s in "lr":
        SIGUE.update({"clavicle_" + s: "upperarm_" + s, "upperarm_" + s: "lowerarm_" + s, "lowerarm_" + s: "hand_" + s,
                      "thigh_" + s: "calf_" + s, "calf_" + s: "foot_" + s, "foot_" + s: "ball_" + s})
    COLUMNA = [(n, H[n].z) for n in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")]
    ob = c.cuerpo; me = ob.data
    nombres = {g.index: g.name for g in ob.vertex_groups}
    V = []
    for v in me.vertices:
        w = {nombres[e.group]: e.weight for e in v.groups if e.weight > 0 and e.group in nombres}
        V.append((v.co.copy(), max(w, key=w.get) if w else "pelvis", w))
    PESOS_V = [w for _, _, w in V]
    PESOS_KD = KDTree(len(V))
    for i, (p, _, _) in enumerate(V): PESOS_KD.insert(p, i)
    PESOS_KD.balance()
    _piel_del_cuerpo(me)
    M = Medidas()

    # el torso (con las piernas por debajo de la cadera), en anillos horizontales elípticos que lo contienen
    # (lo alto del hombro, aunque sea del brazo, va con el torso: si no, entre la camisa y la manga quedaba piel)
    z_hombro = (H["upperarm_l"].z + H["upperarm_r"].z) / 2 - 0.035
    tronco_pts = [p for p, d, _ in V if d != "head" and (not d.startswith(BRAZO) or (d.startswith("upperarm") and p.z > z_hombro))]
    if MONTADO:   # sentado, los muslos van adelante: no son torso (se visten con miembro())
        tronco_pts = [p for p, d, _ in V if d != "head" and not d.startswith(("thigh", "calf", "foot", "ball")) and
                      (not d.startswith(BRAZO) or (d.startswith("upperarm") and p.z > z_hombro))]
    cima = H["head"].z + 0.02
    anillos = []
    z = 0.01
    while z < cima:
        pts = [p for p in tronco_pts if abs(p.z - z) < 0.011]
        if len(pts) >= 6:
            y0 = min(p.y for p in pts); y1 = max(p.y for p in pts)
            cy = (y0 + y1) / 2
            r = polar([(p.x, p.y) for p in pts] + [(-p.x, p.y) for p in pts], 0.0, cy)     # simétrico
            anillos.append([z, cy] + r)
        z += 0.015
    crudos = [list(a) for a in anillos]
    for i in range(len(anillos)):      # suaviza en altura (el mayor de los vecinos, para que ninguno se quede corto)
        vec = crudos[max(0, i - 1):i + 2]
        anillos[i] = [crudos[i][0], sum(a[1] for a in vec) / len(vec)] + [max(a[2 + k] for a in vec) for k in range(NS)]
    M.anillos = anillos

    # cada miembro: anillos a lo largo del hueso, en su propio marco
    M.aros = {}
    for s in "lr":
        for b in ("upperarm_", "lowerarm_", "thigh_", "calf_"):
            b += s
            a, t = H[b], TL[b]; L = (t - a).length; d = (t - a) / L
            e1 = (Vector((1, 0, 0)) - d * d.x).normalized(); e2 = d.cross(e1)
            pts = []
            for p, dom, w in V:
                if w.get(b, 0) < 0.4: continue
                q = p - a; pts.append((q.dot(d) / L, q.dot(e1), q.dot(e2)))
            tabla = []
            for i in range(15):
                tt = -0.2 + i * 0.1
                sel = [x for x in pts if abs(x[0] - tt) < 0.07]
                if len(sel) < 5: continue
                u0, u1 = min(x[1] for x in sel), max(x[1] for x in sel); v0, v1 = min(x[2] for x in sel), max(x[2] for x in sel)
                cu, cv = (u0 + u1) / 2, (v0 + v1) / 2
                tabla.append(tuple([tt, cu, cv] + polar([(x[1], x[2]) for x in sel], cu, cv)))
            M.aros[b] = (a, d, e1, e2, L, tabla)

    # los pies: a lo largo del pie (del talón a la punta), en horizontal
    M.pies = {}
    for s in "lr":
        pts = [p for p, dom, w in V if dom in ("foot_" + s, "ball_" + s)]
        d = TL["ball_" + s] - H["foot_" + s]; d.z = 0; d.normalize()
        e1 = Vector((d.y, -d.x, 0)) if s == "r" else Vector((-d.y, d.x, 0))
        e1 = Vector((1, 0, 0)) - d * d.x; e1.z = 0; e1.normalize()
        o = H["foot_" + s].copy(); o.z = 0
        proj = [((p - o).dot(d), (p - o).dot(e1), p.z) for p in pts]
        s0 = min(x[0] for x in proj); s1 = max(x[0] for x in proj)
        tabla = []
        n = 9
        for i in range(n + 1):
            ss = s0 + (s1 - s0) * i / n
            sel = [x for x in proj if abs(x[0] - ss) < (s1 - s0) / n * 0.8]
            if len(sel) < 3: continue
            u0, u1 = min(x[1] for x in sel), max(x[1] for x in sel); z1 = max(x[2] for x in sel)
            tabla.append((ss, (u0 + u1) / 2, u1 - u0, z1))
        M.pies[s] = (o, d, e1, s0, s1, tabla)

    # la cabeza: los ojos, el cráneo (un elipsoide que lo contiene por encima de las cejas), la barbilla y la boca
    cab = [p for p, dom, w in V if dom == "head"]
    OJOS = c.ojos
    oz = sum(o.z for o, r in OJOS) / 2; oy = sum(o.y for o, r in OJOS) / 2
    CRANEO = max(p.z for p in cab)
    craneo = [p for p in cab if p.z > oz + 0.01 or (p.y > oy + 0.07 and p.z > oz - 0.03)]
    y0 = min(p.y for p in craneo); y1 = max(p.y for p in craneo)
    CC = Vector((0, (y0 + y1) / 2, oz + 0.022))
    ax = max(abs(p.x) for p in craneo); ay = (y1 - y0) / 2; az = CRANEO - CC.z
    k = max(math.sqrt((p.x / ax) ** 2 + ((p.y - CC.y) / ay) ** 2 + ((p.z - CC.z) / az) ** 2) for p in craneo if p.z > CC.z - 0.02)
    RC = az * k; EC = (ax / az, ay / az, 1.0)
    log("cabeza: %d vértices, cráneo %.3f, CC %s, RC %.3f, EC %s, ojos %s" % (len(cab), CRANEO, tuple(round(v, 3) for v in CC), RC,
        tuple(round(v, 2) for v in EC), [(tuple(round(v, 3) for v in o), round(r, 4)) for o, r in OJOS]))
    frente = [p for p in cab if abs(p.x) < 0.02 and p.y < oy + 0.03]
    menton = min(frente, key=lambda p: p.z)
    bz = oz - (oz - menton.z) * 0.6
    labio = [p for p in cab if abs(p.x) < 0.012 and abs(p.z - bz) < 0.01] or frente
    CARA = Medidas(); CARA.menton = menton.copy(); CARA.boca = Vector((0, min(p.y for p in labio), bz)); CARA.ojo_z = oz; CARA.ojo_y = oy
    CARA.ancho = max(abs(p.x) for p in cab if abs(p.z - bz) < 0.02)
    CARA.piel = [p.copy() for p in cab if p.y < oy + 0.06]          # la cara por delante, para posar encima bigote y barba
    CARA.cabeza = [p.copy() for p in cab]
    CARA.pecho = [p.copy() for p, dom, w in V if dom.startswith("spine") and p.y < 0]     # el pecho por delante (las conchas de la sirena)

    ZMAP = list(zip(ALTURAS_VIEJAS, [0.0, (H["calf_l"].z + H["calf_r"].z) / 2, H["pelvis"].z, H["spine_03"].z, H["neck_01"].z, CRANEO]))
    AGARRE = H["hand_r"] + Vector((0.02, -0.08, -0.071))
    MED = M


def _piel_del_cuerpo(me):
    """La piel del cuerpo, tal cual, para hacer de ella las prendas ceñidas: posiciones, normales suavizadas, caras y, de cada
    vértice, cuánto es de cada miembro y por dónde va a lo largo de él (brazo: 0 hombro, 1 codo, 2 muñeca, 3 nudillos;
    pierna: 0 cadera, 1 rodilla, 2 tobillo, 3 empeine, 4 dedos)."""
    global CU
    CU = Medidas()
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.normal_update()
    CU.co = [v.co.copy() for v in bm.verts]
    nn = [v.normal.copy() for v in bm.verts]
    vec = [[e.other_vert(v).index for e in v.link_edges] for v in bm.verts]
    for _ in range(3):     # suavizadas: si no, en los pliegues (axila, ingle) la prenda se abre en picos
        nn = [(nn[i] * 2 + sum((nn[j] for j in vec[i]), Vector())).normalized() for i in range(len(nn))]
    CU.n = nn
    CU.caras = [[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    CU.lim = {}
    dedos = ("thumb", "index", "middle", "ring", "pinky")
    for lr in "lr":
        for clave, huesos in (("brazo", ("upperarm_", "lowerarm_", "hand_")), ("pierna", ("thigh_", "calf_", "foot_", "ball_"))):
            hs = [h + lr for h in huesos]
            Wl = []; Sl = []
            for i, p in enumerate(CU.co):
                w = PESOS_V[i]; tot = 0.0; acc = 0.0
                for k, h in enumerate(hs):
                    x = w.get(h, 0)
                    if x <= 0: continue
                    a, b = H[h], TL[h]; d = b - a
                    t = max(-0.5, min(1.5, (p - a).dot(d) / max(d.length_squared, 1e-8)))
                    tot += x; acc += x * (k + t)
                if clave == "brazo":
                    for n_, x in w.items():
                        if x > 0 and n_.endswith("_" + lr) and n_.startswith(dedos): tot += x; acc += x * 3.5
                Wl.append(tot); Sl.append(acc / tot if tot > 0 else -1.0)
            CU.lim[clave + "_" + lr] = (Wl, Sl)
    CU.cabeza = [PESOS_V[i].get("head", 0.0) for i in range(len(CU.co))]
    CU.brazo = [CU.lim["brazo_l"][0][i] + CU.lim["brazo_r"][0][i] for i in range(len(CU.co))]


def _recorta(poly, k):
    """Sutherland–Hodgman: lo de un polígono (vértices (pos, normal, campos)) donde el campo k es ≥ 0."""
    out = []; n = len(poly)
    for j in range(n):
        A = poly[j]; B = poly[(j + 1) % n]
        a = A[2][k]; b = B[2][k]
        if a >= 0: out.append(A)
        if (a >= 0) != (b >= 0):
            P, Q = (A, B) if tuple(A[0]) <= tuple(B[0]) else (B, A)     # el mismo punto desde las dos caras de la arista
            t = P[2][k] / (P[2][k] - Q[2][k])
            out.append((P[0].lerp(Q[0], t), P[1].lerp(Q[1], t), tuple(x + (y - x) * t for x, y in zip(P[2], Q[2]))))
    return out


def ceñida(m, mat, extra, campos, hueso="pelvis", dobladillo=True):
    """Una prenda pegada al cuerpo: la propia piel donde todos los «campos» (funciones del índice del vértice) son ≥ 0,
    recortada limpia por donde se hacen 0 y separada «extra» hacia fuera (un número, o una función de la posición).
    Así sigue la forma del cuerpo (hombros, pecho, axilas), no la de un tubo. El borde lleva un dobladillo hacia dentro, para
    que por las aberturas no se vea a través."""
    vals = [tuple(f(i) for f in campos) for i in range(len(CU.co))]
    ex = extra if callable(extra) else (lambda p, e=extra: e)
    nk = len(campos)
    with m.hueso(hueso, "piel"), m.ajuste():
        m.nueva()
        usos = {}; nrm = {}; caras = []
        for cara in CU.caras:
            vs = [vals[i] for i in cara]
            if any(all(v[k] < 0 for v in vs) for k in range(nk)): continue
            poly = [(CU.co[i], CU.n[i], vals[i]) for i in cara]
            for k in range(nk):
                if all(v[2][k] >= 0 for v in poly): continue
                poly = _recorta(poly, k)
                if len(poly) < 3: break
            if len(poly) < 3: continue
            pts = [c + nr.normalized() * ex(c) for c, nr, _ in poly]
            m.cara(pts, mat, suave=True)
            idx = []
            for q, (c, nr, _) in zip(pts, poly):
                i = m.p(q)
                if not idx or idx[-1] != i: idx.append(i)
                nrm[i] = nr.normalized()
            if len(idx) > 1 and idx[0] == idx[-1]: idx.pop()
            if len(set(idx)) < 3: continue
            caras.append(idx)
            for a, b in zip(idx, idx[1:] + idx[:1]):
                usos[(min(a, b), max(a, b))] = usos.get((min(a, b), max(a, b)), 0) + 1
    if not dobladillo: return
    oscuro = (mat[0], mul(mat[1], 0.72))
    with m.hueso(hueso, "piel", cubre=False), m.ajuste():
        m.nueva()
        for idx in caras:
            for a, b in zip(idx, idx[1:] + idx[:1]):
                if usos[(min(a, b), max(a, b))] != 1: continue
                A = Vector(m.v[a]); B = Vector(m.v[b])
                da = min(ex(A) + 0.004, 0.03); db = min(ex(B) + 0.004, 0.03)
                q = [A, B, B - nrm[b] * db, A - nrm[a] * da]
                m.cara(q, oscuro, suave=False); m.cara(list(reversed(q)), oscuro, suave=False)


def c_z_min(z):  return lambda i: CU.co[i].z - z
def c_z_max(z):  return lambda i: z - CU.co[i].z
def c_sin_cabeza(i): return 0.5 - CU.cabeza[i]
def c_sin_brazos(i): return 0.5 - CU.brazo[i]
def c_miembro(clave, s0=None, s1=None):
    """Dentro del miembro (peso ≥ 0.5) y entre las posiciones s0 y s1 a lo largo de él."""
    W, Sv = CU.lim[clave]
    fs = [lambda i: W[i] - 0.5]
    if s0 is not None: fs.append(lambda i: Sv[i] - s0)
    if s1 is not None: fs.append(lambda i: s1 - Sv[i])
    return fs
def c_manga(lr, hasta):
    """La manga hasta «hasta» (0 sin manga: corta en la sisa; 1 hasta el codo; 2 hasta la muñeca), continua con el torso."""
    W, Sv = CU.lim["brazo_" + lr]
    def f(i):
        w = W[i]
        s = Sv[i] if w >= 0.5 else (max(Sv[i], 0.0) * (w / 0.5) - (0.5 - w))
        return hasta - s
    return f


def Z(z):
    """Una altura del espacio viejo, en el cuerpo nuevo."""
    return interp([(a, b) for a, b in ZMAP], z)[0]


def anillo_polar(z):
    """(centro y, radios por sector) del torso del cuerpo nuevo a la altura z (nueva)."""
    v = interp(MED.anillos, z)
    return v[0], list(v[1:])


def anillo(z):
    """(centro y, radio x, radio y) del torso del cuerpo nuevo a la altura z (nueva): de lado y por delante."""
    cy, r = anillo_polar(z)
    return cy, max(r[0], r[NS // 2]), r[3 * NS // 4]


def W(p):
    """Un punto del espacio viejo, llevado al cuerpo nuevo (escalado según el torso de una y otra figura a esa altura)."""
    zv = p[2]; zn = Z(zv)
    r = R_viejo(min(max(zv, 0.84), 1.45))
    cy, rx, ry = anillo(zn)
    return Vector((p[0] * rx / (r * ESC_T[0]), cy + (p[1] - YT) * ry / (r * ESC_T[1]), zn))


def _superficie(x, zv, d, signo):
    zn = Z(zv); cy, r = anillo_polar(zn)
    ry = r[3 * NS // 4] if signo < 0 else r[NS // 4]
    rx = max(r[0], 1e-3)
    return Vector((x, cy + signo * (ry * math.sqrt(max(0.0, 1 - (x / rx) ** 2)) + d), zn))


def frente(x, zv, d=0.0):
    """El punto del pecho (o del vientre) a la altura vieja zv y a x del centro, «d» por delante."""
    return _superficie(x, zv, d, -1)


def espalda(x, zv, d=0.0):
    return _superficie(x, zv, d, 1)


# ───────────────────────── la figura: piezas con su hueso ─────────────────────────

class Figura(Pieza):
    """Una Pieza que recuerda, de cada isla, a qué hueso va y cómo (rígida, con los pesos de la piel de debajo, falda,
    columna) y si tapa la piel (para quitar la que queda debajo)."""

    def __init__(self, semilla=1):
        super().__init__(semilla)
        self.tag = {}; self.cubre_isla = {}
        self.actual = ("pelvis", "columna", False)
        self.ajustado = 0
        self.calcos_isla = {}; self.calco_actual = None

    def nueva(self):
        super().nueva(); self.tag[self.n_isla] = self.actual[:2]; self.cubre_isla[self.n_isla] = self.actual[2]
        if self.calco_actual is not None: self.calcos_isla[self.n_isla] = self.calco_actual

    @contextmanager
    def calco(self, nombre, ancho, alto, color=(0.95, 0.75, 0.3), metal=1.0, giro=0.0):
        """Lo que se haga dentro lleva pintado el emblema «nombre» (Herramientas/emblemas/<nombre>.png) en las caras que miran
        hacia +z del marco actual, centrado en su origen: la imagen, de ancho × alto (x del marco hacia arriba de la imagen)."""
        k = len(CALCOS); CALCOS.append((os.path.join(AQUI, "emblemas", nombre + ".png"), tuple(color), metal))
        prev = self.calco_actual; self.calco_actual = (self.M.inverted(), ancho, alto, k, giro)
        try: yield self
        finally: self.calco_actual = prev

    @contextmanager
    def hueso(self, nombre, modo="piel", cubre=None):
        if cubre is None: cubre = modo in ("piel", "falda") or (modo == "rigido" and nombre == "head")
        prev = self.actual; self.actual = (nombre, modo, cubre)
        try: yield self
        finally: self.actual = prev

    @contextmanager
    def ajuste(self):
        """Lo de dentro ya está en el cuerpo nuevo (medido sobre él): no se lleva desde el espacio viejo."""
        self.ajustado += 1
        try: yield self
        finally: self.ajustado -= 1

    def p(self, q):
        w = self.M @ Vector(q)
        if not self.ajustado and (self.actual[0] == "pelvis" or self.actual[0].startswith("spine_")) and self.actual[1] != "piel":
            w = W(w)
        k = (round(w.x, 4), round(w.y, 4), round(w.z, 4))
        i = self.cache.get(k)
        if i is None:
            i = len(self.v); self.v.append((w.x, w.y, w.z)); self.cache[k] = i
        return i

    @contextmanager
    def marco(self, a, b, lado=None):
        """Coordenadas locales: el origen en a, +z hacia b, +x hacia «lado» (lo más parecido que se pueda)."""
        a, b = Vector(a), Vector(b)
        z = (b - a).normalized()
        ref = Vector(lado) if lado is not None else (Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0)))
        x = (ref - z * ref.dot(z)).normalized(); y = z.cross(x)
        M = Matrix(((x.x, y.x, z.x, a.x), (x.y, y.y, z.y, a.y), (x.z, y.z, z.z, a.z), (0, 0, 0, 1)))
        prev = self.M; self.M = prev @ M
        try: yield self
        finally: self.M = prev

    def tubo(self, aros, mat, cerrar=(False, False)):
        """Una superficie que pasa por los anillos dados (cada uno, una lista de puntos del mismo número), sin tapas o con ellas."""
        self.nueva()
        n = len(aros[0])
        # que las caras miren hacia fuera (el juego no pinta el revés): se mira hacia dónde salen respecto al centro de su anillo
        quads = []; signo = 0.0
        for A, B in zip(aros, aros[1:]):
            ca = sum(A, Vector()) / n
            for j in range(n):
                q = [A[j], B[j], B[(j + 1) % n], A[(j + 1) % n]]
                nq = (q[1] - q[0]).cross(q[3] - q[0])
                signo += nq.dot((q[0] + q[2]) / 2 - ca)
                quads.append(q)
        fuera = signo >= 0
        for q in quads: self.cara(q if fuera else list(reversed(q)), mat, suave=True)
        t0, t1 = (list(reversed(aros[0])), aros[-1]) if fuera else (aros[0], list(reversed(aros[-1])))
        if cerrar[0]: self.cara(t0, mat, suave=True)
        if cerrar[1]: self.cara(t1, mat, suave=True)


def elipse(c, e1, e2, r1, r2, seg):
    return [c + e1 * (math.cos(2 * math.pi * j / seg) * r1) + e2 * (math.sin(2 * math.pi * j / seg) * r2) for j in range(seg)]


def pesos_de(p, hueso, modo):
    """Los pesos de un vértice (posición p) de una isla del hueso «hueso»."""
    if modo == "rigido": return {hueso: 1.0}
    if modo == "piel":     # los de la piel de debajo (los 4 vértices más cercanos del cuerpo)
        w = {}; tot = 0
        for co, i, dist in PESOS_KD.find_n(p, 4):
            k = 1.0 / (dist + 0.005); tot += k
            for n, v in PESOS_V[i].items(): w[n] = w.get(n, 0) + v * k
        return {n: v / tot for n, v in w.items()}
    if modo == "columna":
        w = {}
        for i, (n, z) in enumerate(COLUMNA):
            z1 = COLUMNA[i + 1][1] if i + 1 < len(COLUMNA) else 9.0
            zp = COLUMNA[i][1] if i > 0 else -9.0
            entra = S(zp - 0.03, zp + 0.03, p.z) if i > 0 else 1.0
            sale = 1 - S(z1 - 0.03, z1 + 0.03, p.z)
            k = entra * sale
            if k > 1e-3: w[n] = k
        return w
    if modo == "falda":
        lado = "l" if p.x > 0 else "r"
        k = 0.6 * S(H["pelvis"].z + 0.01, H["pelvis"].z - 0.26, p.z) * S(0.0, 0.08, abs(p.x))
        w = {"pelvis": 1 - k}
        if k > 0: w["thigh_" + lado] = k
        return w
    # suave: a lo largo del hueso, mezclado con el padre cerca de su cabeza y con el siguiente cerca de la cola
    a, b = H[hueso], TL[hueso]
    d = b - a; l2 = max(d.length_squared, 1e-8)
    t = (p - a).dot(d) / l2
    w = {hueso: 1.0}
    par = PADRE.get(hueso)
    if par and t < 0.22:
        k = 0.5 * (1 - S(-0.1, 0.22, t)); w[par] = k; w[hueso] -= k
    sig = SIGUE.get(hueso)
    if sig and t > 0.78:
        k = 0.5 * S(0.78, 1.0, t) + 0.5 * S(1.0, 1.3, t); w[sig] = k; w[hueso] -= k
    return w


ENVUELTOS = {MATERIALES[n][0]: MATERIALES[n][1] for n in ("Tela", "Cuero", "Malla", "Escamas", "Pelaje")}


def uv_envolvente(me):
    """Las telas, cueros y cotas, con UV continuas alrededor del cuerpo (u: el arco alrededor del eje vertical; v: la
    altura), no cara a cara: proyectadas por cara, la textura saltaba de una cara a la vecina y la túnica salía a parches.
    (El material se sabe por la capa «Textura»: terminar() borra los índices de material.)"""
    uv = me.uv_layers["UV"]; tx = me.uv_layers["Textura"]
    for p in me.polygons:
        li0 = p.loop_indices[0]
        esc = ENVUELTOS.get(int(round(tx.data[li0].uv[0])))
        if esc is None: continue
        k = 1.0 / esc
        cos_ = [me.vertices[me.loops[li].vertex_index].co for li in p.loop_indices]
        ang = [math.atan2(c.y - 0.02, c.x) for c in cos_]
        if max(ang) - min(ang) > math.pi:           # la costura (bajo el brazo derecho): que la cara no dé la vuelta entera
            ang = [a + 2 * math.pi if a < 0 else a for a in ang]
        for li, a, c in zip(p.loop_indices, ang, cos_):
            uv.data[li].uv = (a * 0.16 * k, c.z * k)


def malla(fig, nombre):
    """La malla de una figura, con sus grupos de vértices (los pesos). Devuelve (objeto, caras que tapan la piel)."""
    ob = fig.terminar(nombre, ao=True, rayos=16, radio=0.35)
    me = ob.data
    uv_envolvente(me)
    isla = me.attributes.get("isla")
    if isla is not None and fig.calcos_isla:
        uc = me.uv_layers.new(name="Calco"); un = me.uv_layers.new(name="CalcoN")
        for p in me.polygons:
            dat = fig.calcos_isla.get(isla.data[p.index].value)
            for li in p.loop_indices: uc.data[li].uv = (-1.0, -1.0); un.data[li].uv = (0.0, 0.0)
            if dat is None: continue
            Mi, ancho, alto, k, giro = dat
            if (Mi.to_3x3() @ p.normal).normalized().z < 0.3: continue
            ca, sa = math.cos(giro), math.sin(giro)
            for li in p.loop_indices:
                q = Mi @ me.vertices[me.loops[li].vertex_index].co
                x, y = q.x * ca - q.y * sa, q.x * sa + q.y * ca
                uc.data[li].uv = (0.5 - y / ancho, 0.5 + x / alto); un.data[li].uv = (k + 1.0, 0.0)
    tag_v = {}; tapan = []
    if isla is not None:
        for p in me.polygons:
            n_i = isla.data[p.index].value
            tg = fig.tag.get(n_i, ("pelvis", "columna"))
            if fig.cubre_isla.get(n_i): tapan.append(p.index)
            for vi in p.vertices: tag_v.setdefault(vi, tg)
        me.attributes.remove(isla)
    grupos = {}
    for v in me.vertices:
        h, modo = tag_v.get(v.index, ("pelvis", "columna"))
        w = pesos_de(v.co, h, modo)
        s = sum(w.values()) or 1.0
        for n, k in w.items():
            if k / s < 0.01: continue
            g = grupos.get(n) or ob.vertex_groups.new(name=n)
            grupos[n] = g
            g.add([v.index], k / s, "REPLACE")
    return ob, tapan


CORTE = [None]
SIN_PIERNAS = {"centauro": 0.86, "ifrit": 0.93, "sirena": 0.9}      # dónde se corta (altura de un hombre de 1,8 m)


def vestir_cuerpo(cuerpo, ropa, tapan, piel):
    """La piel: quita la que queda tapada por la ropa (con un margen junto a los bordes), le pone UV, textura, tinte y
    oclusión como a las demás piezas, y la junta con la ropa en una sola malla."""
    me = ropa.data
    bvh_ropa = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [list(me.polygons[i].vertices) for i in tapan]) if tapan else None
    bm = bmesh.new(); bm.from_mesh(cuerpo.data)
    bm.verts.ensure_lookup_table(); bm.normal_update()
    if bvh_ropa:
        tapado = set()
        for v in bm.verts:
            n = v.normal
            hit = bvh_ropa.ray_cast(v.co - n * 0.002, n, 0.1)
            if hit[0] is not None: tapado.add(v.index)
        for _ in range(2):        # deja una franja de piel bajo los bordes de la ropa
            borde = {v.index for v in bm.verts if v.index in tapado and any(e.other_vert(v).index not in tapado for e in v.link_edges)}
            tapado -= borde
        fuera = [f for f in bm.faces if all(v.index in tapado for v in f.verts)]
        bmesh.ops.delete(bm, geom=fuera, context="FACES")
    if CORTE[0] is not None:          # sin piernas (el centauro: el cuerpo de caballo es otra pieza)
        fuera = [f for f in bm.faces if all(v.co.z < CORTE[0] for v in f.verts)]
        bmesh.ops.delete(bm, geom=fuera, context="FACES")
    bm.to_mesh(cuerpo.data); bm.free()
    cm = cuerpo.data
    for p in cm.polygons: p.use_smooth = True
    # oclusión: contra la ropa y contra el propio cuerpo
    verts = [v.co.copy() for v in me.vertices] + [v.co.copy() for v in cm.vertices]
    off = len(me.vertices)
    caras = [list(p.vertices) for p in me.polygons] + [[i + off for i in p.vertices] for p in cm.polygons]
    bvh = BVHTree.FromPolygons(verts, caras)
    rayos = []
    for i in range(14):
        r2 = (i + 0.5) / 14; an = i * 2.39996
        rayos.append((math.cos(an) * math.sqrt(r2), math.sin(an) * math.sqrt(r2), math.sqrt(1 - r2)))
    ao = {}
    for v in cm.vertices:
        n = v.normal; t = (Vector((1, 0, 0)) if abs(n.x) < 0.9 else Vector((0, 1, 0))).cross(n).normalized(); b = n.cross(t)
        s = 0
        for rx, ry, rz in rayos:
            d = t * rx + b * ry + n * rz
            if bvh.ray_cast(v.co + n * 0.004, d, 0.25)[0] is not None: s += 1
        ao[v.index] = max(0.0, 1 - s / len(rayos))
    i_t, esc, _ = MATERIALES[piel[0]]
    uv = cm.uv_layers.new(name="UV"); idx = cm.uv_layers.new(name="Textura")
    col = cm.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    for li, lp in enumerate(cm.loops):
        co = cm.vertices[lp.vertex_index].co
        uv.data[li].uv = ((co.x * 0.7 + co.y * 0.7) * 2.0 / esc, co.z * 2.0 / esc)
        idx.data[li].uv = (i_t, 0)
        col.data[li].color = (piel[1][0], piel[1][1], piel[1][2], ao[lp.vertex_index])
    cm.materials.clear()
    for o in bpy.context.view_layer.objects: o.select_set(False)
    cuerpo.select_set(True); ropa.select_set(True); bpy.context.view_layer.objects.active = ropa
    bpy.ops.object.join()
    return ropa


def armar(ob):
    ob.parent = ESQ
    md = ob.modifiers.new("Esqueleto", "ARMATURE"); md.object = ESQ
    return ob


# ───────────────────────── piezas ajustadas al cuerpo ─────────────────────────

def lado(s): return "l" if s > 0 else "r"


def _sin_brazos_salvo(z):
    """Fuera los brazos, pero solo por debajo de z (por encima, lo alto del hombro va con la prenda: esclavinas, mantos)."""
    return lambda i: c_sin_brazos(i) + (1.0 if CU.co[i].z > z else 0.0)


def tronco(m, mat, extra, z0, z1, paso=0.05, seg=16, tapas=False, abre=0.0, brazos=False):
    """Una capa sobre el torso (camisa, coraza, banda…) entre las alturas viejas z0 y z1, «extra» por encima de la piel; «abre»:
    cuánto se ensancha por abajo; «brazos»: también cubre lo alto de los brazos (mantos y esclavinas sobre los hombros).
    Es la propia piel separada hacia fuera (ceñida), así que tiene hombros, pecho y sisas."""
    a, b = Z(z0), Z(z1)
    ext = extra if not abre else (lambda p: extra + abre * S(a + (b - a) * 0.5, a, p.z))
    campos = [c_z_min(a), c_z_max(b), c_sin_cabeza]
    campos.append(c_sin_brazos if not brazos else (lambda i: 1.0))
    ceñida(m, mat, ext, campos)


def aro_hueso(b, t, extra):
    a, d, e1, e2, L, tabla = MED.aros[b]
    v = interp(tabla, t)
    return aro_polar(a + d * (t * L) + e1 * v[0] + e2 * v[1], e1, e2, list(v[2:]), extra, 12)


_MIEMBRO = {"upperarm": ("brazo", 0), "lowerarm": ("brazo", 1), "hand": ("brazo", 2),
            "thigh": ("pierna", 0), "calf": ("pierna", 1), "foot": ("pierna", 2), "ball": ("pierna", 3)}


def miembro(m, hueso, mat, extra=0.012, desde=0.0, hasta=1.0, pasos=None):
    """Una manga, una pernera, un brazal o una banda: la piel del miembro de la fracción «desde» a «hasta» del hueso,
    separada «extra» hacia fuera."""
    base, lr = hueso.rsplit("_", 1)
    clave, k = _MIEMBRO[base]
    ceñida(m, mat, extra, c_miembro(clave + "_" + lr, k + desde if desde > -0.1 else None, k + hasta))


def hombro(m, s, mat, extra=0.014):
    """Una hombrera de tela (o metal) que tapa el hombro entre el torso y la manga."""
    lr = lado(s); b = "upperarm_" + lr
    a, d, e1, e2, L, tabla = MED.aros[b]
    v = interp(tabla, 0.0)
    c = a + e1 * v[0] + e2 * v[1]
    with m.hueso(b, "piel"), m.ajuste():
        m.esfera(c.x, c.y, c.z + 0.008, sum(v[2:]) / NS + extra * 0.7, mat, seg=10, anillos=5, sz=0.9)


def mano(*a, **k):
    pass      # las manos son las del cuerpo


def cuerpo(m, piel, brazos=True, piernas=True, fornido=1.0):
    """Lo que el cuerpo de MakeHuman no trae: los globos de los ojos."""
    with m.hueso("head", "rigido", cubre=False):
        for o, r in OJOS:
            if DETALLE:     # el iris y la pupila se pintan en el globo (detalle_figuras._ojos)
                m.esfera(o.x, o.y, o.z, r * 0.95, ("Liso", (1.0, 1.0, 1.0)), seg=16, anillos=10)
                continue
            m.esfera(o.x, o.y, o.z, r * 0.95, ("Liso", (0.92, 0.9, 0.86)), seg=8, anillos=4)
            m.esfera(o.x, o.y - r * 0.62, o.z, r * 0.5, ("Liso", (0.12, 0.08, 0.06)), seg=6, anillos=3)


def aro_pie(s, ss, extra):
    o, d, e1, s0, s1, tabla = MED.pies[s]
    cu, ancho, alto = interp(tabla, ss)
    c = o + d * ss + e1 * cu
    rz = alto / 2 + extra; ry = ancho / 2 + extra
    c.z = alto / 2
    return elipse(c, e1, Vector((0, 0, 1)), ry, rz, 10)


def pies(m, mat, alto=0.0, suela=None):
    """Calzado: la piel del pie (y de la pierna, «alto» por encima del tobillo: la caña de la bota) separada hacia fuera,
    con un ribete en el borde de la caña."""
    for s in (1, -1):
        lr = lado(s)
        L = (TL["calf_" + lr] - H["calf_" + lr]).length
        s0 = 2.0 - max(alto, 0.045) / L
        ceñida(m, mat, 0.009, c_miembro("pierna_" + lr, s0, None), hueso="foot_" + lr)
        if alto > 0.06:
            ceñida(m, (mat[0], mul(mat[1], 0.85)), 0.014, c_miembro("pierna_" + lr, s0, s0 + 0.035 / L), hueso="calf_" + lr)


def suela(m, lr, mat, grosor=0.012, margen=0.007):
    """La suela con la forma de la planta del pie (redonda en el talón y en los dedos), con su canto."""
    o, d, e1, s0, s1, tabla = MED.pies[lr]
    izq = []; der = []
    for ss, cu, ancho, _ in tabla:
        c = o + d * ss + e1 * cu
        izq.append(c + e1 * (ancho / 2 + margen)); der.append(c - e1 * (ancho / 2 + margen))
    # el talón y la punta, redondeados
    c0 = o + d * (s0 - margen) + e1 * tabla[0][1]; c1 = o + d * (s1 + margen) + e1 * tabla[-1][1]
    contorno = [c0] + izq + [c1] + list(reversed(der))
    contorno = [Vector((p.x, p.y, 0.0)) for p in contorno]
    arriba = [p + Vector((0, 0, grosor)) for p in contorno]
    m.nueva()
    c = sum(arriba, Vector()) / len(arriba)
    area = sum((arriba[k].x * arriba[(k + 1) % len(arriba)].y - arriba[(k + 1) % len(arriba)].x * arriba[k].y) for k in range(len(arriba)))
    m.cara(arriba if area > 0 else list(reversed(arriba)), mat)
    for a, b, a2, b2 in zip(contorno, contorno[1:] + contorno[:1], arriba, arriba[1:] + arriba[:1]):
        q = [a, b, b2, a2]
        nq = (q[1] - q[0]).cross(q[3] - q[0]); fuera = (q[0] + q[1]) / 2 - c
        m.cara(q if nq.dot(Vector((fuera.x, fuera.y, 0))) > 0 else list(reversed(q)), (mat[0], mul(mat[1], 0.75)))


def sandalias(m, piel, cuero):
    for s in (1, -1):
        lr = lado(s)
        o, d, e1, s0, s1, tabla = MED.pies[lr]
        with m.hueso("foot_" + lr, "piel"), m.ajuste():
            suela(m, lr, cuero)
            for k in (0.45, 0.72):
                ss = s0 + (s1 - s0) * k
                m.tubo([aro_pie(lr, ss - 0.006, 0.004), aro_pie(lr, ss + 0.006, 0.004)], cuero)
        L = MED.aros["calf_" + lr][4]
        for z in (0.05, 0.11, 0.17):
            miembro(m, "calf_" + lr, cuero, 0.004, 1.0 - z / L - 0.012, 1.0 - z / L + 0.012, pasos=1)


def vendas(m, mat, hasta=0.3):
    """Vendas de las piernas (las de los guerreros del norte), en franjas."""
    for s in (1, -1):
        lr = lado(s)
        L = MED.aros["calf_" + lr][4]
        for i in range(7):
            t1 = 1.0 - i * hasta / 7 / L; t0 = t1 - hasta / 7 / L * 0.92
            miembro(m, "calf_" + lr, (mat[0], mul(mat[1], 1.0 - 0.08 * (i % 2))), 0.008 + 0.002 * (i % 2), t0, t1, pasos=1)


def calzas(m, mat, hasta=1.0):
    """Calzas de la cintura a los tobillos (o a la fracción «hasta» de la pierna), de una pieza."""
    def pierna(lr):
        W, Sv = CU.lim["pierna_" + lr]
        return lambda i: (1.0 + hasta) - Sv[i] if W[i] > 0.05 else 1.0
    ceñida(m, mat, 0.008, [c_z_max(Z(0.98)), c_sin_brazos, pierna("l"), pierna("r")])


def camisa(m, mat, z0=0.88, z1=1.44, mangas=0.5, extra=0.012, puño=None):
    """El torso cubierto y las mangas (fracción del brazo: 0 sin mangas, 0.5 corta, 1.0 hasta el codo, 2.0 hasta la
    muñeca), de una pieza, como una prenda de verdad: la sisa y los hombros son los del cuerpo."""
    a, b = Z(z0), Z(z1)
    # los brazos no los corta la altura (cuelgan por debajo del talle): solo la manga
    bajo = lambda i: (CU.co[i].z - a) + 3.0 * max(0.0, CU.brazo[i] - 0.3)
    ceñida(m, mat, extra, [bajo, c_z_max(b), c_sin_cabeza, c_manga("l", mangas), c_manga("r", mangas)])
    if puño and mangas > 1:
        for lr in "lr":
            ceñida(m, puño, extra + 0.006, c_miembro("brazo_" + lr, mangas - 0.1, mangas), hueso="lowerarm_" + lr)


def falda(m, mat, abajo=0.66, arriba=1.0, vuelo=0.05, seg=18):
    """Faldellín, túnica o falda de cota: del talle (altura vieja «arriba») hacia abajo, abriéndose en pliegues."""
    seg = 60; nf = 10
    n = 8
    zs = [arriba - (arriba - abajo) * i / n for i in range(n + 1)]
    aros = []
    fase = [0.0] * seg
    for zv in zs:
        zn = Z(zv); cy, r = anillo_polar(zn)
        # entre las piernas no se mete: cada sector, al menos lo que la media de los suyos (una falda, no unas perneras)
        rm = sum(r) / NS
        r = [max(x, rm * 0.92) for x in r]
        k = S(arriba, abajo, zv)
        e = 0.016 + vuelo * k + 0.018 * S(0.9, abajo, zv)
        amp = 0.003 + (0.006 + vuelo * 0.12) * k        # los pliegues crecen hacia abajo
        aro = []
        for j in range(seg):
            f = j * NS / seg; kk = int(f) % NS; t = f - int(f)
            ang = 2 * math.pi * j / seg
            rr = r[kk] * (1 - t) + r[(kk + 1) % NS] * t + e + amp * math.cos(nf * ang + 0.7 * math.sin(3 * ang))
            aro.append(Vector((math.cos(ang) * rr, cy + math.sin(ang) * rr, zn)))
        aros.append(aro)
    with m.hueso("pelvis", "falda"), m.ajuste():
        m.tubo(aros, mat)
        # el bajo, con grosor: una franja hacia dentro (por debajo no se ve el hueco)
        ult = aros[-1]; c = sum(ult, Vector()) / len(ult)
        dentro = [p + (c - p).normalized() * 0.012 + Vector((0, 0, 0.012)) for p in ult]
        m.nueva()
        for j in range(seg):
            q = [ult[j], ult[(j + 1) % seg], dentro[(j + 1) % seg], dentro[j]]
            m.cara(q, (mat[0], mul(mat[1], 0.7))); m.cara(list(reversed(q)), (mat[0], mul(mat[1], 0.7)))


def cinturon(m, mat, z=1.0, alto=0.05, hebilla=None):
    tronco(m, mat, 0.026, z, z + alto, paso=alto)
    if hebilla:
        p = frente(0, z, 0.03)
        with m.hueso("pelvis", "columna", cubre=False), m.ajuste():
            m.caja(0, p.y, p.z + 0.004, 0.05, 0.016, (Z(z + alto) - p.z) * 0.85, hebilla)


def capa(m, mat, largo=0.62, ancho=0.2, hombros=True):
    """Capa a la espalda: nace en lo alto de los hombros, se ciñe a los omóplatos y de ahí cae recta (no se mete en la
    cintura), separándose poco a poco de la espalda y abriéndose en pliegues hacia el bajo."""
    zt = Z(1.415); zc = Z(1.25)
    zb = Z(1.415 - largo)
    n = 10; seg = 36; nf = 6
    _, rc = anillo_polar(zc)
    filas = []
    for i in range(n + 1):
        k = i / n
        zn = zt + (zb - zt) * k
        cy, r = anillo_polar(max(zn, Z(0.9)))
        if zn < zc: r = [max(a, b * 0.98) for a, b in zip(r, rc)]       # cae recta desde los omóplatos
        lejos = 0.035 + 0.07 * k ** 1.3
        th0 = 0.06 + 0.24 * S(0.0, 0.3, k)                                # arriba abraza los hombros; abajo, justo detrás de los brazos
        amp = 0.012 * S(0.1, 1.0, k)
        fila = []
        for j in range(seg + 1):
            u = j / seg
            th = th0 + (math.pi - 2 * th0) * u
            f = th / (2 * math.pi) * NS; kk = int(f) % NS; t = f - int(f)
            rr = r[kk] * (1 - t) + r[(kk + 1) % NS] * t + lejos + amp * math.cos(nf * 2 * math.pi * u + 1.3 * k)
            fila.append(Vector((math.cos(th) * rr, cy + math.sin(th) * rr, zn)))
        filas.append(fila)
    cy = anillo_polar(zc)[0]
    with m.hueso("spine_03", "columna", cubre=False), m.ajuste():
        for cara_ in (0, 1):          # fuera y forro, islas aparte (si compartieran vértices, la luz se anularía)
            m.nueva()
            for i in range(n):
                for j in range(seg):
                    q = [filas[i][j], filas[i + 1][j], filas[i + 1][j + 1], filas[i][j + 1]]
                    if cara_ == 0: m.cara(q, mat, suave=True)
                    else:          # el forro, 5 mm hacia dentro (en el mismo sitio, la luz y el render se pelean)
                        q = [Vector((p.x * 0.97, (p.y - cy) * 0.97 + cy, p.z)) for p in q]
                        m.cara(list(reversed(q)), (mat[0], mul(mat[1], 0.78)), suave=True)
    if hombros:
        tronco(m, mat, 0.034, 1.3, 1.43, paso=0.06, brazos=True)


def pelo(m, col, largo=0.0, coleta=False, calvo=False):
    """Pelo corto (un casquete) y, si se pide, largo por la espalda. Las mujeres: largo, recogido en trenza."""
    if MUJER:
        if PELO_MUJER[0] is not None: col = PELO_MUJER[0]
        calvo = False; largo = max(largo, 0.2); coleta = True
        PELO_MUJER[1] = True
    if calvo or CAPUCHA[0]: return          # bajo la capucha no se ve (y la atravesaba)
    mat = ("Pelaje", col)
    with m.hueso("head", "rigido"):
        # inclinado: sube por la frente (se ven los ojos y la frente) y baja por la nuca
        # (la escala fuera y el giro dentro: así solo se inclina el corte; el casquete sigue la forma de la cabeza)
        if DETALLE:         # la base bajo los mechones, recortada por el nacimiento del pelo (una media esfera llegaba
            _casquete_pelo(m, ("Pelaje", mul(col, 0.75)))       # a las cejas y parecía un sombrero)
        else:
            with m.en(CC.x, CC.y + 0.002, CC.z - 0.004, esc=EC), m.en(rx=-12):
                m.esfera(0, 0, 0, RC * 1.11, mat, seg=14, anillos=7, sz=1.0, media=True)
        if not DETALLE:     # (con detalle, la nuca la tapan los mechones)
            with m.en(CC.x, CC.y + RC * EC[1] * 0.35, CC.z - 0.03, esc=(EC[0], EC[1] * 0.75, 1.0)):
                m.cil(0, 0, -0.05, RC * 1.0, 0.06, mat, seg=12)
    if DETALLE:       # los mechones, al terminar la figura (si lleva casco, solo los que asoman por debajo)
        PENDIENTE.append(("pelo", col, largo, coleta)); return
    if largo > 0:
        with m.hueso("neck_01", "rigido", cubre=False):
            m.caja(0, CC.y + RC * EC[1] * 0.8, CC.z - 0.04 - largo, RC * EC[0] * 2.0, 0.05, largo + 0.04, mat, r=0.85)
    if coleta:
        with m.hueso("neck_01", "rigido", cubre=False):
            m.barra(CC + Vector((0, RC * EC[1] * 0.95, -0.02)), CC + Vector((0, RC * EC[1] * 1.1, -0.2)), 0.04, mat, 0.025, seg=6)


# ───────────────────────── mechones (pelo, barba y bigote con detalle) ─────────────────────────

MUJER = False                    # la versión femenina de la tropa (<id>_mujer.fbx): sin barba, pelo largo, cuerpo de mujer
PELO_MUJER = [None, False]       # [color del pelo forzado, ya lleva pelo]
# las tropas que tienen también mujeres en sus filas (propuesta): el juego mezcla <id> y <id>_mujer en cada unidad
MIXTAS = {"arqueroLargo": (0.42, 0.24, 0.12), "jabalinero": (0.72, 0.55, 0.3), "druida": (0.78, 0.76, 0.72), "medico": (0.24, 0.15, 0.09),
          "arqueroCaballo": (0.08, 0.06, 0.05), "arqueroDesierto": (0.06, 0.05, 0.04), "sacerdote": (0.05, 0.04, 0.035),
          "sagitario": (0.2, 0.13, 0.08), "guerreroClan": (0.6, 0.27, 0.11)}
PENDIENTE = []                   # pelo y barba: se hacen al final, sabiendo si lleva casco
TOCADO = False                   # lleva casco, capucha o tocado (el pelo de arriba no se ve y no debe atravesarlo)


def mechon(m, pts, ancho, grueso, mat, fuera):
    """Un mechón: una cinta gruesa que pasa por los puntos «pts», plana de cara a «fuera(p)» (hacia fuera de la cabeza),
    estrechándose hasta la punta."""
    n = len(pts); aros = []
    for k, p in enumerate(pts):
        t = (pts[min(k + 1, n - 1)] - pts[max(k - 1, 0)]).normalized()
        f = fuera(p); f = (f - t * f.dot(t)).normalized()
        sd = t.cross(f).normalized()
        u = k / (n - 1)
        w = ancho * (1.0 - 0.7 * u ** 2.2) / 2; g = grueso * (1.0 - 0.6 * u) / 2      # anchos y planos: se solapan como el pelo de verdad
        aros.append([p + sd * (math.cos(a) * w) + f * (math.sin(a) * g) for a in [2 * math.pi * (j + 0.5) / 5 for j in range(5)]])
    m.tubo(aros, mat, cerrar=(True, True))


def _cabeza_punto(th, ph, k=1.0):
    """Un punto del casquete del pelo (el elipsoide de la cabeza, inclinado como el corte): th desde la coronilla, ph alrededor
    (−90° delante)."""
    a, b, c = RC * EC[0] * 1.13 * k, RC * EC[1] * 1.13 * k, RC * 1.13 * k
    q = Vector((math.sin(th) * math.cos(ph) * a, math.sin(th) * math.sin(ph) * b, math.cos(th) * c))
    q = Matrix.Rotation(math.radians(-12), 3, "X") @ q
    return Vector((CC.x, CC.y + 0.002, CC.z - 0.004)) + q


def _tope_pelo(ph):
    """Dónde acaba el pelo, desde la coronilla (la frente, sobre las orejas, la nuca); ph −90° es delante."""
    # 2026-12-07: más bajo por delante y por las sienes (con 80 + 34·sen, la frente quedaba muy alta: parecían calvos con
    # un casquete); las mujeres, además, tapan las sienes y media oreja
    if MUJER: return math.radians(92 + 32 * math.sin(ph))
    return math.radians(86 + 30 * math.sin(ph))


def _casquete_pelo(m, mat, na=28, nz=7):
    """La base oscura bajo los mechones: el elipsoide de la cabeza de la coronilla al nacimiento del pelo, algo por dentro."""
    o = Vector((CC.x, CC.y, CC.z - 0.02))
    def P(j, i):
        ph = -math.pi + 2 * math.pi * i / na
        return _cabeza_punto((_tope_pelo(ph) - 0.05) * j / nz, ph, 0.985)
    m.nueva()
    for j in range(nz):
        for i in range(na):
            q = [P(j, i), P(j + 1, i), P(j + 1, i + 1)] if j == 0 else [P(j, i), P(j + 1, i), P(j + 1, i + 1), P(j, i + 1)]
            n = (q[1] - q[0]).cross(q[2] - q[0])
            if n.dot(sum(q, Vector()) / len(q) - o) < 0: q = list(reversed(q))
            m.cara([tuple(v) for v in q], mat, suave=True)


def mechones_pelo(m, col, largo, coleta):
    if CAPUCHA[0]: return
    rr = m.rng
    fuera = lambda p: (p - Vector((CC.x, CC.y, CC.z - 0.02))).normalized()
    tope = _tope_pelo
    with m.hueso("head", "rigido", cubre=False):
        n = 280 if MUJER else 190
        for i in range(n):
            ph = rr.uniform(-math.pi, math.pi)
            frente = abs(ph + math.pi / 2) < math.radians(55)
            # en la frente, el borde más igual (si cada mechón acaba a su aire, el nacimiento del pelo sale en dientes de sierra)
            th1 = tope(ph) + (rr.uniform(-0.025, 0.02) if frente else rr.uniform(-0.18, 0.12))   # (de cerca, ±0,05 aún se veía en flecos)
            if TOCADO and th1 < math.radians(96): continue         # tapado por el casco
            # desde la coronilla (los de arriba, en capas: unos empiezan más abajo y tapan las juntas)
            th0 = (rr.uniform(0.0, 0.25) if i % 3 else rr.uniform(0.3, th1 * 0.6)) if not TOCADO else math.radians(92)
            if TOCADO and th1 <= th0 + 0.15: continue
            alza = rr.uniform(0.012, 0.04); deriva = rr.uniform(-0.25, 0.25)       # pegados a la cabeza (si se levantan, parecen astillas)
            ph0 = ph
            if MUJER and not TOCADO and frente:
                # las mujeres: raya en medio; el pelo sale de la raya y se peina hacia los lados, tapando las sienes
                lado = 1 if ph > -math.pi / 2 else -1
                ph0 = -math.pi / 2 + lado * rr.uniform(0.02, 0.06); th0 = rr.uniform(0.05, 0.35)
                ph = -math.pi / 2 + lado * rr.uniform(0.35, 1.25); th1 = tope(ph) + rr.uniform(-0.03, 0.06)
                deriva = 0.0; alza = rr.uniform(0.02, 0.045)
            pts = []
            for k in range(6):
                u = k / 5
                th = th0 + (th1 - th0) * u
                lev = 1.0 + alza * math.sin(math.pi * min(1.0, u * 1.15)) + 0.006 * rr.random()
                phu = ph0 + (ph - ph0) * (1 - (1 - u) ** 2)
                pts.append(_cabeza_punto(th, phu + deriva * u + 0.04 * math.sin(3 * u + i), lev))
            # los de la frente (peinados hacia atrás): la raíz ancha en el nacimiento y la punta hacia la coronilla, donde la
            # tapan los demás (con la punta delante, la frente quedaba bordeada de dientes, como paja cortada)
            if frente and not (MUJER and not TOCADO): pts.reverse()
            c = mul(col, rr.uniform(0.86, 1.1))
            mechon(m, pts, rr.uniform(0.026, 0.038), rr.uniform(0.005, 0.008), ("Pelaje", c), fuera)
    if largo > 0:
        with m.hueso("neck_01", "rigido", cubre=False):
            for i in range(34):
                ph = math.radians(rr.uniform(20, 160))
                th = tope(ph) - 0.15
                p0 = _cabeza_punto(th, ph, 1.04)
                out = Vector((p0.x - CC.x, p0.y - CC.y, 0)).normalized()
                L = largo * rr.uniform(0.75, 1.1) + 0.03
                pts = [p0 + out * (0.012 * math.sin(math.pi * k / 4)) + Vector((0, 0.01 * k / 4, -L * k / 4)) for k in range(5)]
                mechon(m, pts, rr.uniform(0.022, 0.032), 0.007, ("Pelaje", mul(col, rr.uniform(0.82, 1.1))), lambda p, o=out: o)
    if coleta:
        with m.hueso("neck_01", "rigido", cubre=False):
            a = CC + Vector((0, RC * EC[1] * 0.98, -0.03)); b = CC + Vector((0, RC * EC[1] * 1.12, -0.22))
            for k in range(7):        # la trenza: lóbulos alternos
                u = k / 6
                p = a + (b - a) * u
                s_ = 1 if k % 2 else -1
                with m.en(p.x + s_ * 0.007, p.y, p.z, rx=20, ry=s_ * 25):
                    m.esfera(0, 0, 0, 0.022 * (1 - 0.35 * u), ("Pelaje", mul(col, 0.95 + 0.1 * (k % 2))), seg=8, anillos=5, sz=1.5)
            m.cil(b.x, b.y, b.z - 0.01, 0.012, 0.02, ("Cuero", (0.3, 0.2, 0.12)), seg=6)


def sobre_piel(p, encima=0.003, r=0.006):
    """El punto p llevado a la superficie de la cara (por delante) y «encima» por fuera: con la cara de detalle (labios, surco
    de la nariz), los mechones puestos a ojo quedaban metidos en el labio y asomaban como palitos."""
    piel = getattr(CARA, "piel", None)
    if not piel: return p
    cerca = [q.y for q in piel if abs(q.x - p.x) < r and abs(q.z - p.z) < r]
    if not cerca: return p
    return Vector((p.x, min(cerca) - encima, p.z))


def mechones_barba(m, col, larga, bigote, trenzas):
    rr = m.rng
    me, bo = CARA.menton, CARA.boca
    ancho = CARA.ancho
    cen = Vector((0, me.y + 0.04, bo.z + 0.01))
    fuera = lambda p: Vector((p.x, p.y - cen.y, 0)).normalized() if abs(p.x) + abs(p.y - cen.y) > 1e-4 else Vector((0, -1, 0))
    with m.hueso("head", "rigido", cubre=False):
        # el volumen de debajo (más ceñido que antes: la forma la dan los mechones)
        with m.en(0, me.y + 0.03, (me.z + bo.z) / 2 - 0.006 - larga * 0.3, esc=(ancho * 1.02 / 0.05, 0.75, 0.9 + larga * 2.0)):
            m.esfera(0, 0, 0, 0.05, ("Pelaje", mul(col, 0.8)), seg=12, anillos=6)
        n = 80
        for i in range(n):
            a = rr.uniform(-1.0, 1.0)                     # de oreja a oreja por delante
            ang = a * math.radians(98)
            altura = rr.uniform(0.0, 1.0)                 # 0: bajo la boca; 1: patillas
            r_x = ancho * 1.03; r_y = 0.055
            z0 = bo.z - 0.012 + altura * (0.045 * abs(a) ** 0.7) - (1 - abs(a)) * 0.012
            p0 = Vector((math.sin(ang) * r_x, me.y + 0.035 - math.cos(ang) * r_y, z0))
            if abs(a) < 0.28 and z0 > bo.z - 0.016: continue     # la boca, libre
            if abs(a) < 0.6: p0 = sobre_piel(p0, 0.002)          # por delante, nace en la piel (ni dentro ni flotando)
            L = 0.03 + larga * rr.uniform(0.8, 1.1) + 0.015 * (1 - abs(a))
            hacia = Vector((-p0.x * 0.35, -0.01 - 0.02 * (1 - abs(a)), -1.0)).normalized()
            pts = []
            for k in range(5):
                u = k / 4
                q = p0 + hacia * (L * u) + fuera(p0) * (0.004 * math.sin(math.pi * u)) + Vector((0, -0.005 * u, 0))
                pts.append(q)
            mechon(m, pts, rr.uniform(0.02, 0.03), rr.uniform(0.004, 0.006), ("Pelaje", mul(col, rr.uniform(0.88, 1.08))), fuera)
        if bigote:
            # el bigote: del surco bajo la nariz cae por encima del labio hasta las comisuras, pegado a la piel (antes, puesto a
            # ojo, se metía en el labio de la cara nueva y salía en palitos)
            for s in (-1, 1):
                for j in range(4):
                    p0 = Vector((s * (0.002 + 0.0035 * j), 0, bo.z + 0.016 - 0.0025 * j))
                    p1 = Vector((s * (0.016 + 0.002 * j), 0, bo.z + 0.009 - 0.002 * j))
                    p2 = Vector((s * (0.027 + 0.002 * j), 0, bo.z - 0.002 - 0.003 * j))
                    p3 = Vector((s * (0.031 + 0.002 * j), 0, bo.z - 0.014 - 0.004 * j))
                    pts = [sobre_piel(q, 0.0025 + 0.001 * (3 - j)) for q in (p0, p0.lerp(p1, 0.5), p1, p2, p3)]
                    mechon(m, pts, 0.012 - 0.0015 * j, 0.0045, ("Pelaje", mul(col, 0.9 + 0.05 * j)), lambda p: Vector((0, -1, 0.3)).normalized())
        if trenzas:
            for s in (-1, 1):
                a = Vector((s * 0.018, me.y + 0.006, me.z - 0.01 - larga * 0.6)); b = a + Vector((0, 0.004, -0.09))
                for k in range(6):
                    u = k / 5; p = a + (b - a) * u
                    with m.en(p.x + (0.004 if k % 2 else -0.004), p.y, p.z, ry=25 if k % 2 else -25):
                        m.esfera(0, 0, 0, 0.012 * (1 - 0.3 * u), ("Pelaje", mul(col, 0.95)), seg=7, anillos=4, sz=1.5)
                m.cil(b.x, b.y, b.z - 0.006, 0.007, 0.012, ("Oro", (0.95, 0.75, 0.3)), seg=6)


def terminar_pelo(m):
    for p in PENDIENTE:
        if p[0] == "pelo": mechones_pelo(m, *p[1:])
        else: mechones_barba(m, *p[1:])
    PENDIENTE.clear()


def _con_tocado(f):
    def g(*a, **k):
        global TOCADO
        if f.__name__ != "capucha" or k.get("puesta", True) and (len(a) < 3 or a[2]): TOCADO = True
        return f(*a, **k)
    g.__name__ = f.__name__; g.__doc__ = f.__doc__
    return g


CIV = "imperio"
CALCOS = []                      # los emblemas pintados de la tropa: (imagen, color, metal)
CEJAS = None; BARBA = False      # lo que se pinta en la piel al hornear (cejas, sombra de afeitado)


def barba(m, col, larga=0.0, bigote=True, trenzas=False):
    global BARBA
    if MUJER: return
    BARBA = True
    mat = ("Pelaje", col)
    me, bo = CARA.menton, CARA.boca
    if DETALLE:
        PENDIENTE.append(("barba", col, larga, bigote, trenzas)); return
    with m.hueso("head", "rigido", cubre=False):
        with m.en(0, me.y + 0.028, (me.z + bo.z) / 2 - 0.004 - larga * 0.4, esc=(CARA.ancho * 1.12 / 0.05, 0.85, 1.0 + larga * 2.5)):
            m.esfera(0, 0, 0, 0.05, mat, seg=10, anillos=5)
        if bigote:
            for s in (-1, 1):
                m.barra(Vector((0, bo.y - 0.004, bo.z + 0.009)), Vector((s * 0.03, bo.y + 0.006, bo.z - 0.008)), 0.014, mat, 0.008, seg=4)
        if trenzas:
            for s in (-1, 1):
                m.barra(Vector((s * 0.018, me.y + 0.01, me.z - 0.02 - larga)), Vector((s * 0.018, me.y + 0.016, me.z - 0.1 - larga)), 0.02, mat, 0.012, seg=6)


def cejas(m, col):
    global CEJAS
    CEJAS = tuple(col)
    if DETALLE: return        # pintadas en la piel
    with m.hueso("head", "rigido", cubre=False):
        for o, r in OJOS:
            m.caja(o.x * 1.05, o.y - r * 0.85, o.z + r * 1.35, r * 2.2, 0.008, 0.007, ("Pelaje", col))


def _cuello(z0v, z1v):
    """Las alturas del cuello (viejas, de 1.40 a 1.60) en el cuerpo nuevo, para almófares y tocados que bajan al cuello."""
    return Z(z0v), Z(z1v)


# ───────────────────────── cascos y tocados ─────────────────────────

def lamina(m, rango, z0, z1, rho, mat, grosor=0.005, na=10, nz=5):
    """Una chapa curva con grosor que sigue la cabeza (carrilleras, cubrenucas, nasales, caídas de tela): en el marco de la
    cabeza (centro CC y escala EC), cada punto es (sen a·ρ, −cos a·ρ, z): a = 0 delante, ±π/2 los lados, π detrás.
    rango(t) -> (a0, a1) para t de 0 (abajo, z0) a 1 (arriba, z1); rho(a, t) -> el radio; mat, uno o una lista (uno por fila)."""
    m.nueva()
    def P(i, j, dentro=False):
        t = j / nz; a0, a1 = rango(t); a = a0 + (a1 - a0) * i / na
        r = rho(a, t) - (grosor if dentro else 0.0)
        return (math.sin(a) * r, -math.cos(a) * r, z0 + (z1 - z0) * t)
    def mt(j): return mat[min(j, len(mat) - 1)] if isinstance(mat, list) else mat
    def quad(q, fuera, mat_):
        v = [Vector(x) for x in q]; n = (v[1] - v[0]).cross(v[3] - v[0])
        if n.dot(Vector(fuera)) < 0: q = list(reversed(q))
        m.cara(q, mat_, suave=True)
    for j in range(nz):
        for i in range(na):
            o = [P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]
            c = Vector(o[0]) + Vector(o[2]); fuera = (c.x, c.y, 0.0)
            quad(o, fuera, mt(j))
            quad([P(i, j, True), P(i + 1, j, True), P(i + 1, j + 1, True), P(i, j + 1, True)], (-c.x, -c.y, 0.0), mt(j))
    for i in range(na):        # cantos de abajo y de arriba
        quad([P(i, 0), P(i + 1, 0), P(i + 1, 0, True), P(i, 0, True)], (0, 0, -1), mt(0))
        quad([P(i, nz), P(i + 1, nz), P(i + 1, nz, True), P(i, nz, True)], (0, 0, 1), mt(nz - 1))
    for j in range(nz):        # cantos de los lados
        for i, sg in ((0, -1), (na, 1)):
            t = (j + 0.5) / nz; a0, a1 = rango(t); a = a0 if i == 0 else a1
            tg = (math.cos(a) * sg, math.sin(a) * sg, 0.0)
            quad([P(i, j), P(i, j + 1), P(i, j + 1, True), P(i, j, True)], tg, mt(j))


def casco_galea(m, metal, borde, cresta):
    """La galea imperial: casquete liso, ceja de refuerzo, carrilleras curvas con el hueco del ojo, cubrenucas que se abre."""
    R = RC * 1.12
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.004, CC.z - 0.004, esc=EC):
            m.esfera(0, 0, 0, R, metal, seg=28, anillos=10, media=True)
            # el borde enrollado
            m.torno(0, 0, [(R * 0.99, -0.014), (R * 1.03, -0.012), (R * 1.035, -0.002), (R * 1.0, 0.004)], borde, seg=28)
            # la ceja de refuerzo, delante, algo salida
            lamina(m, lambda t: (-1.25, 1.25), 0.004, 0.024, lambda a, t: R * (1.035 + 0.02 * math.cos(a)), borde, 0.006, 16, 2)
            # el cubrenucas: de oreja a oreja por detrás, abriéndose hacia abajo y afuera
            lamina(m, lambda t: (math.pi - 1.45, math.pi + 1.45), -0.075, -0.006,
                   lambda a, t: R * (1.0 + 0.2 * (1 - t) ** 1.3), metal, 0.005, 18, 4)
            lamina(m, lambda t: (math.pi - 1.45, math.pi + 1.45), -0.082, -0.074,
                   lambda a, t: R * 1.205, borde, 0.007, 18, 1)
            # las carrilleras: cuelgan del borde, siguen la mejilla, más estrechas abajo y con el hueco del ojo delante
            # abajo, ceñidas a la mejilla (el ancho de verdad de la cara a la altura de la boca, en el marco escalado de la cabeza)
            rb = (CARA.ancho + 0.012) / EC[0]
            def rho_c(a, t): return rb + (R * 1.0 - rb) * t ** 0.7
            for s in (-1, 1):
                def rango(t, s=s):
                    a0 = 0.58 + 0.2 * (1 - t) + 0.3 * max(0.0, t - 0.55) / 0.45      # el hueco del ojo arriba, delante
                    a1 = 1.78 - 0.25 * (1 - t)
                    return (a0, a1) if s > 0 else (-a1, -a0)
                lamina(m, rango, -0.17, -0.006, rho_c, metal, 0.005, 9, 7)
                for z in (-0.07, -0.13):         # los remaches
                    a = s * 1.2; t = (z + 0.17) / 0.164; r_ = rho_c(a, t) + 0.001
                    m.esfera(math.sin(a) * r_, -math.cos(a) * r_, z, 0.006, borde, 6, 3)
        with m.en(CC.x, CC.y + 0.004, CC.z - 0.004):
            # el soporte de la cresta, de delante atrás sobre el casquete
            m.torno(0, 0, [(0.012, RC * 1.07), (0.012, RC * 1.13), (0.0, RC * 1.14)], borde, seg=8)
            if DETALLE:
                # la cresta de crin: un abanico continuo de delante atrás, más alto en medio
                aros = []
                n = 16
                for i in range(n + 1):
                    a = math.pi * (0.1 + 0.8 * i / n)
                    rad = Vector((0, -math.cos(a) * EC[1], math.sin(a))).normalized()
                    base = Vector((0, -math.cos(a) * RC * EC[1] * 1.02, math.sin(a) * RC * 1.0 + RC * 0.12))
                    alto = 0.035 + 0.06 * math.sin(math.pi * i / n) ** 0.6
                    anc = 0.012 + 0.01 * math.sin(math.pi * i / n)
                    c = base + rad * (alto * 0.5 + 0.01)
                    aros.append([c + Vector((math.cos(t) * anc, 0, 0)) + rad * (math.sin(t) * alto * 0.5) for t in [2 * math.pi * j / 12 for j in range(12)]])
                with m.en():
                    m.tubo(aros, ("Pelaje", cresta[1]), cerrar=(True, True))
                return
            n = 7
            for i in range(n):
                a = math.pi * (0.12 + 0.76 * i / (n - 1))
                y = -math.cos(a) * RC * EC[1] * 0.95; z = math.sin(a) * RC * 0.95 + RC * 0.2
                m.caja(0, y, z + 0.04, 0.035, 0.04, 0.09 - 0.02 * abs(i - n // 2) / n, cresta, r=0.7)


def casco_conico(m, metal, borde, nasal=True, penacho=None, anteojos=False, almofar=None, alza=0.0):
    """El casco cónico de una pieza: liso, con borde, una tira de refuerzo de delante atrás y nasal (o gafas) de chapa curva."""
    perfil = [(RC * 1.12, 0.0), (RC * 1.105, 0.04), (RC * 1.0, 0.085), (RC * 0.78, 0.13), (RC * 0.45, 0.165), (RC * 0.14, 0.185), (0, 0.192)]
    def radio(z):
        for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
            if z <= z1: return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-6)
        return 0.0
    R = RC * 1.12
    with m.hueso("head", "rigido"):
        # (2026-12-07: 2 cm más arriba; con la cara nueva, el borde le pasaba por los ojos: debe ir justo sobre las cejas)
        with m.en(CC.x, CC.y + 0.006, CC.z + 0.012 + alza, esc=EC):
            m.torno(0, 0, perfil, metal, seg=28)
            m.torno(0, 0, [(R * 0.99, -0.016), (R * 1.035, -0.013), (R * 1.04, 0.004), (R * 1.0, 0.01)], borde, seg=28)
            for c in (0.0, math.pi):      # la tira de refuerzo, por delante y por detrás hasta la punta
                lamina(m, lambda t, c=c: (c - 0.07 * (1 - t) - 0.01, c + 0.07 * (1 - t) + 0.01), 0.004, 0.18,
                       lambda a, t: radio(0.004 + 0.176 * t) + 0.004, borde, 0.004, 2, 8)
            if nasal:
                lamina(m, lambda t: (-0.085 - 0.02 * t, 0.085 + 0.02 * t), -0.085, -0.004, lambda a, t: R * (1.0 + 0.02 * t), metal, 0.005, 3, 5)
            if anteojos:
                for s in (-1, 1):
                    f = lambda a0, a1, s=s: (lambda t: (a0, a1) if s > 0 else (-a1, -a0))
                    lamina(m, f(0.08, 0.68), -0.062, -0.05, lambda a, t: R * 0.99, metal, 0.005, 8, 1)     # bajo el ojo
                    lamina(m, f(0.6, 0.72), -0.062, -0.004, lambda a, t: R * 0.995, metal, 0.005, 1, 4)    # el lado
            if penacho:
                m.cil(0, 0, 0.185, 0.012, 0.05, borde, seg=8)
                m.cono(0, 0, 0.225, 0.035, 0.1, penacho, seg=10)
    if almofar:
        z0, z1 = _cuello(1.40, 1.60)
        cy, rx, ry = anillo(z0)
        with m.hueso("neck_01", "rigido"):
            with m.en(0, cy, 0, esc=(1.0, ry / rx, 1.0)):
                m.torno(0, 0, [(rx + 0.035, z0), (rx * 0.85 + 0.02, (z0 * 2 + z1) / 3), (RC * EC[0] * 1.12, CC.z - 0.07), (RC * EC[0] * 1.13, CC.z - 0.01)], almofar, seg=14, abajo=False)


def tiara(m, tela, banda):
    """El tocado de tela de los Inmortales: envuelve la cabeza, cae a los lados de la cara y baja al cuello, con una banda."""
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.008, CC.z + 0.006, esc=EC), m.en(rx=-16):
            m.torno(0, 0, [(RC * 1.14, -0.02), (RC * 1.13, 0.05), (RC * 1.0, 0.1), (RC * 0.7, 0.14), (0, 0.155)], tela, seg=14)
            m.cil(0, 0, -0.01, RC * 1.16, 0.03, banda, seg=14)
        for s in (-1, 1):
            m.caja(s * (CARA.ancho + 0.012), CC.y + 0.01, CC.z - 0.085, 0.022, RC * EC[1] * 1.5, 0.14, tela, r=0.8)
    z0, z1 = _cuello(1.40, 1.60)
    cy, rx, ry = anillo(z0)
    with m.hueso("neck_01", "rigido"):
        with m.en(0, cy, 0, esc=(1.0, ry / rx, 1.0)):
            m.torno(0, 0, [(rx + 0.03, z0), (rx * 0.85 + 0.015, (z0 * 2 + z1) / 3), (RC * EC[0] * 1.1, CC.z - 0.08), (RC * EC[0] * 1.12, CC.z - 0.02)], tela, seg=12, abajo=False)


def nemes(m, c1, c2):
    """El tocado de lino a rayas del Nilo: casquete liso y rayado, las alas que se abren tras las orejas, la banda de la frente
    y dos caídas de tela sobre el pecho, más anchas abajo, también a rayas."""
    T1, T2 = ("Tela", c1), ("Tela", c2)
    R = RC * 1.1
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.004, CC.z + 0.004, esc=EC), m.en(rx=-12):
            n = 12
            perfil = [(R * math.cos(math.pi / 2 * k / n) * (1 + 0.02 * (k % 2 == 0)), R * 0.93 * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]   # algo chato: alto parecía una colmena
            perfil[-1] = (0.0, perfil[-1][1])
            m.torno(0, 0, perfil, [T1 if k % 2 else T2 for k in range(n)], 28)
            # la banda de la frente
            m.torno(0, 0, [(R * 0.98, -0.034), (R * 1.03, -0.03), (R * 1.03, -0.002), (R * 0.99, 0.002)], T2, 28)
    # las alas: el paño cae tras las sienes, tapa las orejas y se abre en dos alas anchas sobre los hombros; detrás se
    # recoge en la nuca. Se mide el cuerpo (cuello, trapecios) para que el borde de abajo no se meta en él.
    o = Vector((CC.x, CC.y + 0.004, CC.z + 0.004))
    z0 = -0.17
    holgura = {}
    for p in CU.co:
        q = p - o; qx, qy, qz = q.x / EC[0], q.y / EC[1], q.z
        if qz < z0 - 0.02 or qz > 0.0: continue
        ia = int((math.atan2(qx, -qy) % (2 * math.pi)) / 0.12); iz = int((qz - z0) / 0.01)
        r = math.hypot(qx, qy)
        if r > holgura.get((ia, iz), 0.0): holgura[(ia, iz)] = r
    def rho_ala(a, t):
        r = R * (1.0 + (0.62 * math.sin(a) ** 2 + 0.03) * (1 - t) ** 1.15)
        ia = int((a % (2 * math.pi)) / 0.12); iz = int((z0 + (0.0 - z0) * t - z0) / 0.01)
        cerca = max((holgura.get((ia + da, iz + dz), 0.0) for da in (-1, 0, 1) for dz in (-1, 0, 1)), default=0.0)
        return max(r, cerca + 0.014)
    rayas = [T2 if k % 2 == 0 else T1 for k in range(12)]
    with m.hueso("head", "rigido"):
        with m.en(o.x, o.y, o.z, esc=EC):
            lamina(m, lambda t: (1.22 + 0.12 * t, math.pi * 2 - 1.22 - 0.12 * t), z0, 0.0, rho_ala, rayas, 0.006, 30, 12)
    # las caídas: del lado de la cara al pecho, una cinta que se ensancha, a rayas
    with m.hueso("spine_03", "columna", cubre=False), m.ajuste():
        for s in (-1, 1):
            a_ = 1.24; zr = z0 + 0.035; r_ = rho_ala(a_, (zr - z0) / (0.0 - z0)) + 0.004     # salen del borde delantero de las alas
            arr = Vector((s * math.sin(a_) * r_ * EC[0] + o.x, -math.cos(a_) * r_ * EC[1] + o.y, o.z + zr))
            ab = frente(s * 0.098, 1.34, 0.014)
            L = (ab - arr).length
            with m.marco(arr, ab, lado=(s, 0, 0)):
                for i in range(6):
                    aros = []
                    for z in (L * i / 6, L * (i + 1) / 6 + 0.001):
                        w = 0.03 + 0.008 * z / L
                        aros.append([Vector((math.cos(t) * 0.008, math.sin(t) * w, z)) for t in [2 * math.pi * j / 12 for j in range(12)]])
                    m.tubo(aros, T1 if i % 2 else T2, cerrar=(i == 0, i == 5))
        # la cola: detrás, el paño se recoge en un rollo atado que baja por la espalda
        arr = Vector((0, CC.y + RC * EC[1] * 0.95, CC.z - 0.15)); ab = espalda(0, 1.36, 0.02)
        L = (ab - arr).length
        with m.marco(arr, ab, lado=(1, 0, 0)):
            for i in range(5):
                aros = []
                for z in (L * i / 5, L * (i + 1) / 5 + 0.001):
                    w = 0.034 - 0.014 * z / L
                    aros.append([Vector((math.cos(t) * w, math.sin(t) * w * 0.7, z)) for t in [2 * math.pi * j / 12 for j in range(12)]])
                m.tubo(aros, T1 if i % 2 else T2, cerrar=(i == 0, i == 4))
            for z in (L * 0.2, L * 0.8):
                m.tubo([[Vector((math.cos(t) * (0.036 - 0.014 * zz / L), math.sin(t) * (0.036 - 0.014 * zz / L) * 0.72, zz)) for t in [2 * math.pi * j / 12 for j in range(12)]]
                        for zz in (z - 0.007, z + 0.007)], ("Metal", (0.8, 0.62, 0.25)), cerrar=(True, True))


CAPUCHA = [False]                # lleva la capucha puesta: el pelo no se dibuja (la atravesaba por la coronilla y la nuca)


def capucha_puesta(m, mat, seg=40):
    """La capucha puesta (2026-12-07): una lámina de tela que envuelve la cabeza algo holgada, baja recta hasta el cuello y deja
    abierto un óvalo para la cara (de sobre las cejas a bajo la barbilla), con un dobladillo en el borde y la punta caída
    por la espalda. Antes era media esfera con dos tablas a los lados de la cara.
    Cada fila de la lámina va de un lado del óvalo al otro por detrás (no se quitan cuadros enteros: el borde salía en
    escalera y, con el dobladillo por fuera, parecía un marco doble, como un casco de buzo)."""
    CAPUCHA[0] = True
    o = Vector((CC.x, CC.y + 0.01, CC.z - 0.004))
    a, b, c = RC * EC[0] * 1.24, RC * EC[1] * 1.2, RC * 1.2
    zn = CARA.menton.z - 0.075                                  # abajo: el cuello, donde entra en la esclavina
    zt, zb = CARA.ojo_z + 0.062, CARA.menton.z - 0.022          # el óvalo de la cara: arriba y abajo
    zc, hz = 0.5 * (zt + zb), 0.5 * (zt - zb)
    def P(ph, z):
        if z >= o.z:
            k = math.sqrt(max(0.0, 1 - ((z - o.z) / c) ** 2))
        else:
            k = 1.0 + 0.1 * (o.z - z) / max(1e-6, o.z - zn)  # baja recta y se abre un poco hacia los hombros
        # un poco de holgura detrás de la cabeza (la tela no se pega a la nuca) y más estrecha por delante, junto a la cara
        hol = 1.0 + 0.06 * max(0.0, math.sin(ph))
        return Vector((o.x + math.cos(ph) * a * k * hol, o.y + math.sin(ph) * b * k * hol, z))
    def mitad(z):        # media anchura del óvalo de la cara (en ángulo, desde delante) a la altura z
        if z >= zt or z <= zb: return 0.0
        return math.radians(66) * math.sqrt(max(0.0, 1 - ((z - zc) / hz) ** 2)) ** 0.75
    zs = [o.z + c * math.cos(math.radians(t)) for t in (3, 12, 21, 30, 39, 48, 57, 66, 75, 84)]
    zs += [o.z - (o.z - zn) * k / 8 for k in range(1, 9)]
    zs += [zt, zb] + [zc + hz * math.sin(math.radians(t)) for t in (-60, -30, 30, 60)]
    zs = sorted(set(round(z, 5) for z in zs), reverse=True)
    frente = -math.pi / 2
    def fila(z):          # los puntos de una fila: de un lado del óvalo, por detrás, al otro
        h = mitad(z)
        return [P(frente + h + (2 * math.pi - 2 * h) * i / seg, z) for i in range(seg + 1)]
    filas = [fila(z) for z in zs]
    quads = []
    for j in range(len(zs) - 1):
        for i in range(seg):
            q = [filas[j][i], filas[j][i + 1], filas[j + 1][i + 1], filas[j + 1][i]]
            n_ = (q[1] - q[0]).cross(q[3] - q[0]); cq = sum(q, Vector()) / 4
            if n_.length < 1e-10: continue
            if n_.dot(Vector((cq.x - o.x, cq.y - o.y, cq.z - o.z + 0.05))) < 0: q = list(reversed(q))
            quads.append(q)
    lamina2c(m, quads, mat)
    # el dobladillo: un cordón por el borde exacto del óvalo, apenas por fuera
    borde = []
    zo = [z for z in zs if zb <= z <= zt]
    for z in zo: borde.append(filas[zs.index(z)][0])
    for z in reversed(zo): borde.append(filas[zs.index(z)][-1])
    finos = []
    for p0, p1 in zip(borde, borde[1:]):
        for t in (0.0, 0.5): finos.append(p0.lerp(p1, t))
    finos.append(borde[-1])
    for p0, p1 in zip(finos, finos[1:]):
        if (p1 - p0).length < 1e-5: continue
        f0 = (p0 - Vector((o.x, o.y, p0.z))).normalized() * 0.003; f1 = (p1 - Vector((o.x, o.y, p1.z))).normalized() * 0.003
        m.barra(p0 + f0, p1 + f1, 0.011, (mat[0], mul(mat[1], 0.85)), seg=6)
    # la punta: cae por la espalda desde lo alto de la nuca
    r0 = P(math.pi / 2, o.z + c * 0.55)
    pts = [r0 + Vector((0, -0.01, 0.01)), r0 + Vector((0, 0.04, -0.04)), r0 + Vector((0, 0.07, -0.13)), r0 + Vector((0, 0.075, -0.24))]
    for k in range(3):
        m.barra(pts[k], pts[k + 1], 0.06 * (1 - 0.3 * k), mat, 0.045 * (1 - 0.35 * k), seg=8)


def capucha(m, mat, puesta=True, esclavina=True):
    """Capucha (puesta sobre la cabeza o caída a la espalda) con su esclavina por los hombros."""
    if puesta:
        with m.hueso("head", "rigido"):
            capucha_puesta(m, mat)
    else:
        with m.hueso("spine_03", "columna", cubre=False):
            with m.en(0, YT + 0.15, 1.37, esc=(1.2, 0.7, 0.8)):
                m.esfera(0, 0, 0, 0.1, mat, seg=10, anillos=5)
    if esclavina:
        tronco(m, mat, 0.045, 1.24, 1.44, paso=0.05, abre=0.04, brazos=True)


def turbante(m, tela, joya=None):
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.008, CC.z - 0.004, esc=EC):
            for i in range(4):
                m.torno(0, 0, [(RC * 1.1 - 0.01 * i, -0.005 + 0.03 * i), (RC * 1.18 - 0.012 * i, 0.012 + 0.03 * i), (RC * 1.08 - 0.012 * i, 0.028 + 0.03 * i)],
                        ("Tela", mul(tela, 1.0 - 0.07 * (i % 2))), seg=12, abajo=False)
            m.esfera(0, 0, 0.1, RC * 0.8, ("Tela", tela), seg=10, anillos=4, media=True)
            if joya: m.esfera(0, -RC * 1.16, 0.045, 0.016, joya, seg=6, anillos=3)


def gorro_alto(m, tela, banda):
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.008, CC.z - 0.004, esc=EC):
            m.torno(0, 0, [(RC * 1.1, -0.01), (RC * 1.05, 0.08), (RC * 0.8, 0.2), (RC * 0.35, 0.3), (0, 0.32)], ("Tela", tela), seg=12)
            m.cil(0, 0, -0.012, RC * 1.13, 0.04, banda, seg=12)


def gorro(m, mat):
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.004, CC.z, esc=EC):
            m.esfera(0, 0, 0, RC * 1.1, mat, seg=12, anillos=5, media=True)
            m.cil(0, 0, -0.008, RC * 1.1, 0.022, (mat[0], mul(mat[1], 0.8)), seg=12)


def piel_oso(m, col):
    """La cabeza de oso sobre la cabeza y la piel por la espalda (los berserker)."""
    mat = ("Pelaje", col)
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.02, CC.z + 0.01, esc=(EC[0] * 1.05, EC[1] * 1.12, 0.9)):
            m.esfera(0, 0, 0, RC * 1.22, mat, seg=12, anillos=6, media=True)
        with m.en(0, CC.y - RC * EC[1] * 0.8, CC.z + 0.05, rx=-70):
            m.cil(0, 0, 0, 0.05, 0.1, mat, seg=8, r2=0.032)
            m.esfera(0, 0, 0.105, 0.018, ("Liso", (0.08, 0.06, 0.05)), seg=6, anillos=3)
        for s in (-1, 1):
            m.esfera(s * RC * EC[0] * 0.75, CC.y + 0.02, CC.z + RC * 0.92, 0.032, mat, seg=6, anillos=3)
            m.esfera(s * 0.045, CC.y - RC * EC[1] * 1.05, CC.z + 0.06, 0.011, ("Liso", (0.9, 0.85, 0.75)), seg=5, anillos=3)
    capa(m, mat, largo=0.7, ancho=0.2, hombros=True)


def casco_gladiador(m, metal, cresta):
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y, CC.z, esc=EC):
            m.esfera(0, 0, -0.01, RC * 1.16, metal, seg=14, anillos=6, media=True)
            m.cil(0, 0, -0.14, RC * 1.18, 0.13, metal, seg=14)
            m.torno(0, 0, [(RC * 1.18, -0.145), (RC * 1.5, -0.13), (RC * 1.53, -0.115)], metal, seg=16, abajo=False)
        with m.en(CC.x, CC.y, CC.z):
            for i in range(5):
                m.caja(-0.05 + i * 0.025, -RC * EC[1] * 1.18, -0.13, 0.008, 0.01, 0.1, ("Metal", (0.15, 0.15, 0.16)))
            m.caja(0, -RC * EC[1] * 1.19, -0.085, 0.12, 0.01, 0.008, ("Metal", (0.15, 0.15, 0.16)))
            with m.en(0, 0, RC * 1.02):
                m.nueva()
                R = RC * EC[1]
                pts = [(0, -R * 1.15, 0.0), (0, -R * 1.2, 0.07), (0, -R * 0.3, 0.17), (0, R * 0.8, 0.13), (0, R * 1.25, 0.02), (0, R * 1.1, 0.0)]
                for s in (-0.012, 0.012):
                    q = [(s, y, z) for _, y, z in pts]
                    m.cara(q if s > 0 else list(reversed(q)), cresta)
                for a, b in zip(pts, pts[1:] + pts[:1]):
                    m.cara([(-0.012, a[1], a[2]), (-0.012, b[1], b[2]), (0.012, b[1], b[2]), (0.012, a[1], a[2])], cresta)


for _n in ("casco_galea", "casco_conico", "tiara", "nemes", "capucha", "turbante", "gorro_alto", "gorro", "piel_oso", "casco_gladiador"):
    globals()[_n] = _con_tocado(globals()[_n])


def collar_ancho(m, c1, c2):
    """El collar ancho de cuentas (Nilo): anillos alternos sobre los hombros."""
    for i in range(3):
        tronco(m, ("Tela", c1 if i % 2 == 0 else c2) if i != 1 else ("Oro", (0.95, 0.75, 0.3)), 0.016 + 0.006 * i, 1.4 - 0.035 * i, 1.43 - 0.035 * i, paso=0.03)


# ───────────────────────── armaduras ─────────────────────────

def segmentata(m, metal, borde):
    """Coraza de láminas: bandas alrededor del pecho y del vientre, y hombreras de láminas."""
    for i in range(7):
        z = 1.0 + i * 0.052
        tronco(m, metal if i % 2 == 0 else (metal[0], mul(metal[1], 1.15)), 0.03 + 0.004 * (i % 2), z, z + 0.05, paso=0.05)
    tronco(m, borde, 0.036, 1.36, 1.38, paso=0.02)
    hombreras(m, metal)


def hombreras(m, metal, n=3, extra=0.03):
    """Hombreras de láminas: cada lámina, la piel del hombro y de lo alto del brazo, más corta y más fuera que la de debajo."""
    for lr in "lr":
        W, Sv = CU.lim["brazo_" + lr]
        for k in range(n):
            hasta = 0.18 + 0.13 * (n - 1 - k)
            ext = extra + 0.007 * k
            campos = [lambda i, W=W: W[i] - 0.22, lambda i, Sv=Sv, h=hasta: h - Sv[i], c_z_min(H["upperarm_" + lr].z - 0.16)]
            ceñida(m, metal if k % 2 == 0 else (metal[0], mul(metal[1], 1.15)), ext, campos, hueso="upperarm_" + lr)


def malla_larga(m, metal, abajo=0.62, mangas=0.55):
    camisa(m, ("Malla", metal), z0=0.9, z1=1.42, mangas=mangas, extra=0.026)
    falda(m, ("Malla", metal), abajo=abajo, arriba=0.95, vuelo=0.04)


def escamas(m, col, abajo=0.7, mangas=0.5):
    camisa(m, ("Escamas", col), z0=0.9, z1=1.42, mangas=mangas, extra=0.024)
    falda(m, ("Escamas", col), abajo=abajo, arriba=0.95, vuelo=0.05)


def manica(m, s, tela, metal):
    """Brazal acolchado de gladiador en todo el brazo."""
    lr = lado(s)
    for hueso in ("upperarm_" + lr, "lowerarm_" + lr):
        for i in range(5):
            miembro(m, hueso, tela if i % 2 == 0 else metal, 0.014 + 0.004 * (i % 2), -0.05 + i * 0.21, -0.05 + (i + 1) * 0.21, pasos=1)


def greba(m, s, metal):
    lr = lado(s)
    miembro(m, "calf_" + lr, metal, 0.014, 0.12, 0.92)


# ───────────────────────── escudos (al antebrazo izquierdo) ─────────────────────────

def _marco_escudo(m, fuera=0.075, adelante=0.0, alto=0.0, R=None, holgura=0.03):
    """El escudo, embrazado en el antebrazo izquierdo por fuera: z hacia fuera (la cara del escudo), x hacia el codo (arriba con
    el brazo colgando). Va paralelo al antebrazo (si no, el puño, más abajo, se metía en él) y se aparta lo que haga falta para
    que ni la mano, ni los dedos, ni el antebrazo, ni el codo atraviesen su espalda, con holgura para que la muñeca se doble y
    el puño se cierre al moverse. R: el radio de un escudo curvado (sus bordes se echan hacia el brazo)."""
    a, b = H["lowerarm_l"], H["hand_l"]
    d = (b - a).normalized()
    n0 = Vector((1, -0.28, 0)).normalized()
    n = (n0 - d * n0.dot(d)).normalized()
    c = a + (b - a) * 0.5 + n * fuera + Vector((0, -adelante, alto))
    x = -d; y = n.cross(x)
    W, Sm = CU.lim["brazo_l"]
    peor = -1.0
    for i, p in enumerate(CU.co):
        if W[i] < 0.4 or Sm[i] < 0.6: continue                 # el brazo izquierdo del medio del húmero a la punta de los dedos
        q = p - c; lx, ly, lz = q.dot(x), q.dot(y), q.dot(n)
        if abs(lx) > 0.4 or abs(ly) > 0.32: continue           # fuera de lo que tapa el escudo
        sup = (math.cos(min(abs(ly) / R, 1.5)) * R - R) if R else 0.0     # la espalda del escudo a esa altura
        peor = max(peor, lz - sup)
    if peor > -holgura:
        c = c + n * (peor + holgura)
    ESCUDO_APARTADO[0] = max(0.0, peor + holgura)
    return m.marco(c, c + n, lado=tuple(x))


ESCUDO_APARTADO = [0.0]      # cuánto se apartó el último escudo para no tocar el brazo (se anota en el registro)


@contextmanager
def _calco_escudo(m, ancho, alto, sufijo=""):
    """El emblema del pueblo pintado en oro en la cara del escudo (con detalle)."""
    if not DETALLE:
        yield m; return
    with m.calco(EMBLEMA.get(CIV, "ave") + sufijo, ancho, alto, color=(0.92, 0.7, 0.3) if CIV != "nordmark" else (0.85, 0.82, 0.76), metal=1.0):
        yield m


def escudo_curvo(m, w, h, R, cara, borde, umbo, emblema=None, grosor=0.025):
    """Escudo rectangular curvado (scutum): ancho w (en horizontal), alto h, curvado con radio R."""
    with m.hueso("lowerarm_l", "rigido"), _marco_escudo(m, 0.07, R=R), _calco_escudo(m, w * 0.9, w * 0.9):
        n = 8
        pts = []
        for i in range(n + 1):
            a = (i / n - 0.5) * w / R
            pts.append((math.sin(a) * R, math.cos(a) * R - R))
        m.nueva()
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            # (x: alto; y: a lo ancho; z: hacia fuera)
            for x0, x1 in ((-h / 2, h / 2),):
                m.cara([(x0, y0, z0 + grosor), (x0, y1, z1 + grosor), (x1, y1, z1 + grosor), (x1, y0, z0 + grosor)], cara)
                m.cara([(x1, y0, z0), (x1, y1, z1), (x0, y1, z1), (x0, y0, z0)], (cara[0], mul(cara[1], 0.7)))
        for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
            for x in (-h / 2, h / 2):
                q = [(x, y0, z0), (x, y1, z1), (x, y1, z1 + grosor), (x, y0, z0 + grosor)]
                m.cara(q if x > 0 else list(reversed(q)), borde)
        for (y, z), sg in ((pts[0], -1), (pts[-1], 1)):
            q = [(-h / 2, y, z), (h / 2, y, z), (h / 2, y, z + grosor), (-h / 2, y, z + grosor)]
            m.cara(q if sg < 0 else list(reversed(q)), borde)
        # ribete, umbo y emblema por fuera
        for (y, z) in (pts[0], pts[-1]):
            m.barra((-h / 2, y, z + grosor), (h / 2, y, z + grosor), 0.022, borde, seg=4)
        for x in (-h / 2, h / 2):
            for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
                m.barra((x, y0, z0 + grosor), (x, y1, z1 + grosor), 0.022, borde, seg=4)
        m.esfera(0, 0, grosor, 0.06, umbo, seg=10, anillos=4, media=True)
        if emblema and not DETALLE:     # con detalle, el emblema va pintado (con relieve) en la cara
            emblema(m, grosor)


def escudo_redondo(m, r, cara, borde, umbo, gajos=None, ovalado=1.0, grosor=0.025, sitio=(0.075, 0.0, 0.0)):
    with m.hueso("lowerarm_l", "rigido"), _marco_escudo(m, *sitio):
        with m.en(esc=(ovalado, 1, 1)), _calco_escudo(m, 2 * r, 2 * r, "_redondo"):
            m.cil(0, 0, 0, r, grosor, cara, seg=32, r2=r * 0.98)
            m.cil(0, 0, grosor * 0.6, r * 1.01, grosor * 0.6, borde, seg=20, r2=r * 1.0)
            if gajos:
                m.nueva()
                n = 8
                for i in range(n):
                    if i % 2: continue
                    a0 = 2 * math.pi * i / n; a1 = 2 * math.pi * (i + 1) / n
                    pts = [(0, 0, grosor + 0.002)] + [(math.cos(a0 + (a1 - a0) * k / 3) * r * 0.97, math.sin(a0 + (a1 - a0) * k / 3) * r * 0.97, grosor + 0.002) for k in range(4)]
                    m.cara(pts, gajos)
        m.esfera(0, 0, grosor, r * 0.24, umbo, seg=10, anillos=4, media=True)


def escudo_nilo(m, w, h, cara, manchas, borde):
    """Escudo de piel de vaca con la parte de arriba redonda."""
    with m.hueso("lowerarm_l", "rigido"), _marco_escudo(m, 0.07), m.en(h * 0.18, 0, 0), _calco_escudo(m, w * 0.8, w * 0.8), m.en(-h * 0.18, 0, 0):
        pts = [(-h / 2, -w / 2), (-h / 2, w / 2), (h / 2 - w / 2, w / 2)]
        for i in range(1, 8):
            a = math.pi * i / 8
            pts.append((h / 2 - w / 2 + math.sin(a) * w / 2, math.cos(a) * w / 2))
        pts.append((h / 2 - w / 2, -w / 2))
        m.nueva()
        g = 0.02
        m.cara([(x, y, g) for x, y in pts], cara)
        m.cara([(x, y, 0) for x, y in reversed(pts)], (cara[0], mul(cara[1], 0.7)))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.cara([(a[0], a[1], 0), (b[0], b[1], 0), (b[0], b[1], g), (a[0], a[1], g)], borde)
        rr = m.rng
        for k in range(6):
            x = rr.uniform(-h * 0.35, h * 0.3); y = rr.uniform(-w * 0.32, w * 0.32); r = rr.uniform(0.03, 0.06)
            m.nueva()
            m.cara([(x + math.cos(t) * r * 1.3, y + math.sin(t) * r, g + 0.002) for t in [2 * math.pi * j / 7 for j in range(7)]], manchas)


def escudo_mimbre(m, w, h, cara, borde):
    """El escudo rectangular de mimbre de los Inmortales."""
    with m.hueso("lowerarm_l", "rigido"), _marco_escudo(m, 0.07):
        m.caja(0, 0, 0, h, w, 0.03, cara)
        for x in (-h / 2, h / 2):
            m.barra((x, -w / 2, 0.03), (x, w / 2, 0.03), 0.025, borde, seg=4)
        for y in (-w / 2, w / 2):
            m.barra((-h / 2, y, 0.03), (h / 2, y, 0.03), 0.025, borde, seg=4)
        m.barra((0, -w / 2, 0.03), (0, w / 2, 0.03), 0.018, borde, seg=4)


# ───────────────────────── a la espalda y al cinto ─────────────────────────

def carcaj(m, cuero, plumas):
    with m.hueso("spine_03", "rigido"):
        a = Vector((0.07, YT + 0.17, 0.98)); b = Vector((-0.1, YT + 0.17, 1.5))
        m.barra(a, b, 0.11, cuero, 0.12, seg=8)
        d = (b - a).normalized()
        for k in range(5):
            o = Vector(((k - 2) * 0.018, (k % 2) * 0.02 - 0.01, 0))
            m.barra(b + o, b + o + d * 0.12, 0.012, ("Madera", (0.6, 0.45, 0.28)), seg=4)
            m.barra(b + o + d * 0.06, b + o + d * 0.13, 0.03, plumas, 0.012, seg=4)
        m.barra(Vector((0.13, YT - 0.12, 1.33)), Vector((-0.1, YT - 0.13, 1.0)), 0.025, cuero, seg=4)


def bolsa(m, cuero, lado_=1):
    with m.hueso("pelvis", "columna"):
        m.caja(lado_ * 0.17, YT - 0.03, 0.82, 0.07, 0.11, 0.12, cuero, r=0.85)
        m.barra(Vector((lado_ * 0.17, YT - 0.03, 0.94)), Vector((-lado_ * 0.1, YT - 0.12, 1.36)), 0.022, cuero, seg=4)


def lira(m, madera, oro):
    with m.hueso("spine_03", "rigido"):
        with m.en(0.02, YT + 0.17, 1.12, ry=15):
            m.barra((-0.07, 0, 0), (-0.09, 0, 0.3), 0.03, madera, seg=4)
            m.barra((0.07, 0, 0), (0.09, 0, 0.3), 0.03, madera, seg=4)
            m.barra((-0.11, 0, 0.3), (0.11, 0, 0.3), 0.03, madera, seg=4)
            m.caja(0, 0, -0.03, 0.18, 0.04, 0.06, madera)
            for k in range(5):
                m.barra((-0.05 + k * 0.025, -0.01, 0.0), (-0.05 + k * 0.025, -0.01, 0.3), 0.004, oro, seg=4)


# ───────────────────────── armas (en la mano derecha) ─────────────────────────

# el agarre de la lanza de Aria (medido en su FBX): el asta pasa a unos 8 cm de la muñeca, hacia delante y arriba
EJE_ARMA = Vector((0.208, -0.626, 0.751)).normalized()
# (AGARRE, el centro del puño, depende de cada cuerpo: lo pone preparar())


@contextmanager
def en_mano(m):
    """z: a lo largo del arma (hacia la punta, adelante y arriba), desde el centro del puño; x: hacia el cuerpo."""
    with m.hueso("hand_r", "rigido"), m.marco(AGARRE, AGARRE + EJE_ARMA, lado=(1, 0, 0)):
        yield m


def asta(m, largo, atras, madera, g=0.03):
    m.barra((0, 0, -atras), (0, 0, largo - atras), g, madera, g * 0.9, seg=6)


def lanza(m, largo=2.0, atras=0.45, punta=("Metal", (0.72, 0.73, 0.76)), madera=("Madera", (0.48, 0.32, 0.18)), contera=None, hoja=0.2):
    with en_mano(m):
        asta(m, largo, atras, madera)
        z = largo - atras
        m.nueva()
        w = 0.045
        pts = [(0, 0, z), (w, 0, z + hoja * 0.3), (0, 0, z + hoja), (-w, 0, z + hoja * 0.3)]
        for dy in (-0.008, 0.008):
            q = [(x, dy, zz) for x, _, zz in pts]
            m.cara(q if dy > 0 else list(reversed(q)), punta)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.cara([(a[0], -0.008, a[2]), (b[0], -0.008, b[2]), (b[0], 0.008, b[2]), (a[0], 0.008, a[2])], punta)
        m.cil(0, 0, z - 0.06, 0.02, 0.07, punta, seg=6, r2=0.014)
        if contera:
            m.esfera(0, 0, -atras - 0.02, 0.04, contera, seg=8, anillos=4)


def espada(m, largo=0.62, ancho=0.055, hoja=("Metal", (0.78, 0.79, 0.82)), guarda=("Oro", (0.95, 0.75, 0.3)), puno=("Cuero", (0.3, 0.18, 0.1)), pomo=None):
    with en_mano(m):
        m.cil(0, 0, -0.07, 0.019, 0.14, puno, seg=6)
        m.caja(0, 0, 0.07, 0.035, 0.13, 0.025, guarda)
        m.esfera(0, 0, -0.085, 0.028, pomo or guarda, seg=8, anillos=4)
        m.nueva()
        z0 = 0.095; z1 = z0 + largo
        pts = [(-ancho / 2, z0), (ancho / 2, z0), (ancho * 0.45, z1 - ancho * 1.4), (0, z1), (-ancho * 0.45, z1 - ancho * 1.4)]
        g = 0.009
        m.cara([(-g, x, z) for x, z in reversed(pts)], hoja)
        m.cara([(g, x, z) for x, z in pts], hoja)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.cara([(-g, a[0], a[1]), (-g, b[0], b[1]), (g, b[0], b[1]), (g, a[0], a[1])], hoja)


def hacha(m, largo=0.75, ancho=0.2, grande=False, hoja=("Metal", (0.7, 0.71, 0.74)), madera=("Madera", (0.45, 0.3, 0.17))):
    with en_mano(m):
        asta(m, largo, 0.12, madera, g=0.034 if not grande else 0.04)
        z = largo - 0.12 - 0.06
        m.nueva()
        h = ancho
        # hoja barbada hacia delante (x negativa = fuera del cuerpo… la del filo mira hacia −y local: adelante del golpe)
        pts = [(0, -0.02, z - 0.04), (0, -h * 0.55, z - h * 0.55), (0, -h * 0.75, z - h * 0.35), (0, -h * 0.78, z + h * 0.25), (0, -h * 0.5, z + h * 0.25), (0, -0.02, z + 0.05)]
        g = 0.012
        for dx in (-g, g):
            q = [(dx, y, zz) for _, y, zz in pts]
            m.cara(q if dx > 0 else list(reversed(q)), hoja)
        for a, b in zip(pts, pts[1:] + pts[:1]):
            m.cara([(-g, a[1], a[2]), (-g, b[1], b[2]), (g, b[1], b[2]), (g, a[1], a[2])], hoja)
        m.caja(0, 0.0, z - 0.05, 0.05, 0.06, 0.11, hoja)


def pico(m, madera=("Madera", (0.45, 0.3, 0.17)), hierro=("Metal", (0.55, 0.56, 0.58))):
    with en_mano(m):
        asta(m, 0.8, 0.12, madera, g=0.034)
        z = 0.8 - 0.12 - 0.04
        m.barra((0, 0.22, z - 0.04), (0, 0.0, z + 0.02), 0.035, hierro, 0.04, seg=4)
        m.barra((0, 0.0, z + 0.02), (0, -0.26, z - 0.06), 0.04, hierro, 0.012, seg=4)


def baston(m, largo=1.55, atras=0.55, madera=("Madera", (0.42, 0.28, 0.16)), remate=None):
    with en_mano(m):
        asta(m, largo, atras, madera, g=0.036)
        if remate: remate(m, largo - atras)


def remate_oro(m, z):
    m.esfera(0, 0, z + 0.03, 0.04, ("Oro", (0.95, 0.75, 0.3)), seg=8, anillos=4)
    m.cono(0, 0, z + 0.065, 0.02, 0.07, ("Oro", (0.95, 0.75, 0.3)), seg=6)


def remate_muerdago(m, z):
    m.esfera(0, 0, z + 0.02, 0.05, ("Madera", (0.36, 0.24, 0.14)), seg=8, anillos=4)
    for k in range(5):
        a = k * 1.26
        m.esfera(math.cos(a) * 0.05, math.sin(a) * 0.05, z + 0.06 + (k % 2) * 0.03, 0.035, ("Hoja", (0.42, 0.55, 0.25)), seg=6, anillos=3)
    for k in range(4):
        a = k * 1.6 + 0.4
        m.esfera(math.cos(a) * 0.04, math.sin(a) * 0.04, z + 0.05, 0.012, ("Liso", (0.95, 0.95, 0.88)), seg=5, anillos=3)


def remate_fuego(m, z):
    m.cil(0, 0, z - 0.02, 0.05, 0.05, ("Oro", (0.95, 0.72, 0.28)), seg=8, r2=0.07)
    m.esfera(0, 0, z + 0.08, 0.06, ("Fuego", (1.0, 0.55, 0.15)), seg=8, anillos=4, sz=1.4)
    m.cono(0, 0, z + 0.1, 0.045, 0.14, ("Fuego", (1.0, 0.75, 0.25)), seg=6)


def remate_anj(m, z):
    o = ("Oro", (0.95, 0.75, 0.3))
    m.barra((0, 0, z), (0, 0, z + 0.06), 0.03, o, seg=4)
    m.barra((-0.05, 0, z + 0.06), (0.05, 0, z + 0.06), 0.025, o, seg=4)
    with m.en(0, 0, z + 0.11, rx=90):
        m.torno(0, 0, [(0.03, -0.012), (0.045, -0.012), (0.045, 0.012), (0.03, 0.012), (0.03, -0.012)], o, seg=10, abajo=False)


# ───────────────────────── las tropas ─────────────────────────
# Cada una: lo de su civilización (colores) y su equipo. Todo es propuesta: los libros no describen el uniforme.

ORO = ("Oro", (0.95, 0.75, 0.3))
BRONCE = ("Bronce", (0.72, 0.5, 0.26))
def apagado(c, k=0.28, osc=0.94):
    """Los tintes de antes (granza, glasto, múrice) no salían chillones: se acercan al gris de su misma luz y oscurecen un poco."""
    l = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
    return tuple((x + (l - x) * k) * osc for x in c)
def tela(c): return ("Tela", apagado(c))
def cuero(c=(0.42, 0.27, 0.15)): return ("Cuero", c)
def metal(c=(0.62, 0.63, 0.66)): return ("Metal", c)
def madera(c=(0.5, 0.34, 0.2)): return ("Madera", c)
def piel_(c):
    """La piel: algo más cálida y clara que el color de la civilización (con la textura y la luz del juego salía grisácea)."""
    g = sum(c) / 3
    c = tuple(g + (x - g) * 1.35 for x in c)
    return ("Piel", mul((min(1, c[0] * 1.06), c[1], c[2] * 0.95), 1.08))


def legionario(m, a, C):
    """Infantería pesada de coraza negra: lorica de láminas negra con filos dorados, túnica roja oscura, galea con cresta
    roja y el escudo negro con el ave dorada."""
    p = piel_(C["piel"]); negro = metal((0.2, 0.2, 0.22)); ro = tela((0.45, 0.09, 0.08))
    cuerpo(m, p); sandalias(m, p, cuero((0.3, 0.2, 0.12)))
    camisa(m, ro, mangas=0.45); falda(m, ro, abajo=0.7)
    segmentata(m, negro, ORO); cinturon(m, cuero((0.25, 0.16, 0.1)), 0.96, 0.045, ORO)
    with m.hueso("pelvis", "falda"):         # tiras del cinturón
        for x in (-0.05, -0.017, 0.017, 0.05):
            m.caja(x, YT - 0.13, 0.78, 0.022, 0.012, 0.18, cuero((0.25, 0.16, 0.1)))
            m.caja(x, YT - 0.136, 0.79, 0.024, 0.008, 0.02, ORO)
    capa(m, tela((0.4, 0.08, 0.07)), largo=0.5, ancho=0.17, hombros=False)
    casco_galea(m, negro, ORO, tela((0.62, 0.1, 0.08)))
    def ave(m_, g):
        for s in (-1, 1):
            m_.barra((0.02, 0.0, g + 0.004), (0.12, s * 0.12, g + 0.004 - 0.01), 0.03, ORO, 0.012, seg=4)
        m_.barra((-0.04, 0, g + 0.004), (0.14, 0, g + 0.004), 0.03, ORO, 0.02, seg=4)
    escudo_curvo(m, 0.36, 0.66, 0.32, ("Madera", (0.13, 0.13, 0.14)), ORO, ORO, emblema=ave)
    espada(a, 0.5, 0.06)


def sagitario(m, a, C):
    """Arquero auxiliar: casco cónico pequeño, jubón de cuero sobre la túnica negra, calzas y carcaj."""
    p = piel_(C["piel"])
    cuerpo(m, p); pies(m, cuero((0.32, 0.2, 0.12)), alto=0.12)
    calzas(m, tela((0.22, 0.2, 0.2)))
    camisa(m, tela((0.16, 0.16, 0.17)), mangas=1.8, puño=ORO); falda(m, tela((0.16, 0.16, 0.17)), abajo=0.74)
    with m.hueso("pelvis", "columna"): tronco(m, cuero((0.45, 0.3, 0.17)), 0.03, 1.0, 1.38)
    cinturon(m, cuero((0.28, 0.17, 0.1)), 0.97, 0.04, ORO)
    casco_conico(m, metal((0.66, 0.66, 0.68)), ORO, nasal=False)
    cejas(m, (0.2, 0.14, 0.1)); barba(m, (0.22, 0.15, 0.1), bigote=True)
    carcaj(m, cuero((0.4, 0.25, 0.14)), ("Plumas", (0.9, 0.88, 0.82)))


def medico(m, a, C):
    """Medicus de la legión: túnica larga clara, faja dorada, zurrón de cuero y bastón."""
    p = piel_(C["piel"]); b = tela(hx("#e8e2d2"))
    cuerpo(m, p); sandalias(m, p, cuero())
    camisa(m, b, mangas=1.9); falda(m, b, abajo=0.2, arriba=1.0, vuelo=0.1)
    cinturon(m, tela((0.86, 0.66, 0.24)), 0.98, 0.05)
    with m.hueso("spine_03", "columna"):     # la estola del hombro
        tronco(m, tela((0.82, 0.62, 0.22)), 0.036, 1.33, 1.42, paso=0.045)
    bolsa(m, cuero((0.42, 0.28, 0.16)), 1)
    pelo(m, (0.28, 0.2, 0.13)); cejas(m, (0.28, 0.2, 0.13))
    baston(a, remate=remate_oro)


def guerreroClan(m, a, C):
    """Milicia de los clanes: túnica verde, calzas rojizas, capa corta, pelo largo pelirrojo y bigote, escudo oval y espada larga."""
    p = piel_(C["piel"]); verde = tela(hx(C["c1"])); rojo = tela(mul(hx(C["c2"]), 0.85))
    cuerpo(m, p); pies(m, cuero((0.36, 0.23, 0.13)), alto=0.1); calzas(m, rojo)
    camisa(m, verde, mangas=0.5); falda(m, verde, abajo=0.74)
    cinturon(m, cuero(), 0.98, 0.045, BRONCE)
    capa(m, tela(mul(hx(C["c2"]), 0.75)), largo=0.42, ancho=0.18)
    pelo(m, (0.62, 0.3, 0.13), largo=0.12); barba(m, (0.62, 0.3, 0.13), bigote=True); cejas(m, (0.55, 0.26, 0.1))
    escudo_redondo(m, 0.26, madera(mul(hx(C["c1"]), 1.1)), BRONCE, BRONCE, gajos=tela(hx(C["c2"])), ovalado=1.35)
    espada(a, 0.72, 0.05, guarda=BRONCE, pomo=BRONCE)


def arqueroLargo(m, a, C):
    """Arquero largo de Avalorn: capa con capucha verde, jubón de cuero, carcaj a la espalda."""
    p = piel_(C["piel"]); verde = tela(mul(hx(C["c1"]), 0.9))
    cuerpo(m, p); pies(m, cuero((0.34, 0.22, 0.13)), alto=0.2); calzas(m, tela((0.35, 0.33, 0.26)))
    camisa(m, tela((0.5, 0.45, 0.33)), mangas=1.9); falda(m, cuero((0.42, 0.28, 0.16)), abajo=0.74)
    with m.hueso("pelvis", "columna"): tronco(m, cuero((0.42, 0.28, 0.16)), 0.028, 0.98, 1.36)
    cinturon(m, cuero((0.25, 0.15, 0.08)), 0.97, 0.04, BRONCE)
    barba(m, (0.42, 0.28, 0.15)); cejas(m, (0.42, 0.28, 0.15))
    capucha(m, verde, puesta=True); capa(m, verde, largo=0.6, ancho=0.2, hombros=False)
    carcaj(m, cuero((0.4, 0.25, 0.14)), ("Plumas", (0.85, 0.85, 0.8)))


def lanceroReal(m, a, C):
    """Guardia Real: cota de malla larga, sobreveste verde con ribete rojo, yelmo cónico con penacho rojo, escudo oval grande."""
    p = piel_(C["piel"]); verde = tela(hx(C["c1"])); rojo = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.3, 0.2, 0.12)), alto=0.22); calzas(m, tela((0.3, 0.3, 0.3)))
    malla_larga(m, (0.62, 0.63, 0.66), abajo=0.6, mangas=1.0)
    with m.hueso("pelvis", "columna"): tronco(m, verde, 0.045, 0.94, 1.38)
    falda(m, verde, abajo=0.66, arriba=0.95, vuelo=0.07)
    with m.hueso("pelvis", "columna"): tronco(m, rojo, 0.05, 1.36, 1.39, paso=0.03)
    cinturon(m, cuero((0.25, 0.15, 0.08)), 0.97, 0.045, ORO)
    casco_conico(m, metal(), ORO, nasal=True, penacho=rojo, almofar=("Malla", (0.6, 0.61, 0.64)))
    barba(m, (0.4, 0.26, 0.15), bigote=True)
    escudo_redondo(m, 0.3, madera(hx(C["c1"])), rojo, ORO, gajos=None, ovalado=1.6)
    lanza(a, 2.3, 0.5)


def druida(m, a, C):
    """Druida del Círculo: túnica larga blanca, manto gris verdoso con capucha caída, barba larga blanca y bastón de muérdago."""
    p = piel_(C["piel"]); blanco = tela((0.88, 0.86, 0.78)); manto = tela((0.42, 0.5, 0.4))
    cuerpo(m, p); pies(m, cuero((0.35, 0.24, 0.14)))
    camisa(m, blanco, mangas=1.95); falda(m, blanco, abajo=0.14, arriba=1.0, vuelo=0.12)
    cinturon(m, tela((0.4, 0.3, 0.18)), 0.98, 0.04)
    with m.hueso("pelvis", "columna"):     # la hoz de oro
        with m.en(0.16, YT - 0.06, 0.9, ry=25):
            m.torno(0, 0, [(0.05, -0.006), (0.065, -0.006), (0.065, 0.006), (0.05, 0.006), (0.05, -0.006)], ORO, seg=10, arco=(0, 200), abajo=False)
    capucha(m, manto, puesta=False); capa(m, manto, largo=0.9, ancho=0.21, hombros=False)
    pelo(m, (0.9, 0.9, 0.88), largo=0.18); barba(m, (0.92, 0.92, 0.9), larga=0.12); cejas(m, (0.9, 0.9, 0.88))
    baston(a, 1.7, 0.6, remate=remate_muerdago)


def hachero(m, a, C):
    """Guerrero del hacha: túnica parda, calzas con vendas, trenzas rubias y barba, escudo redondo de tablas y hacha."""
    p = piel_(C["piel"]); pardo = tela(hx(C["c1"])); rojo = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.3, 0.2, 0.12))); calzas(m, tela((0.4, 0.42, 0.45)))
    vendas(m, cuero((0.5, 0.42, 0.32)), 0.3)
    camisa(m, pardo, mangas=1.6); falda(m, pardo, abajo=0.72)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.98, 0.045, BRONCE)
    pelo(m, (0.78, 0.6, 0.32), coleta=True); barba(m, (0.78, 0.6, 0.32), larga=0.06, trenzas=True); cejas(m, (0.7, 0.52, 0.26))
    escudo_redondo(m, 0.28, madera((0.6, 0.44, 0.28)), metal((0.4, 0.4, 0.42)), metal(), gajos=rojo)
    hacha(a, 0.72, 0.18)


def jabalinero(m, a, C):
    """Lanzador de jabalinas: túnica roja y chaleco de piel, sin casco; jabalina."""
    p = piel_(C["piel"]); rojo = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.3, 0.2, 0.12))); calzas(m, tela((0.38, 0.34, 0.28)))
    vendas(m, cuero((0.45, 0.38, 0.3)), 0.25)
    camisa(m, rojo, mangas=1.0); falda(m, rojo, abajo=0.74)
    with m.hueso("pelvis", "columna"): tronco(m, ("Pelaje", (0.55, 0.45, 0.34)), 0.04, 1.02, 1.4)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.98, 0.045, BRONCE)
    pelo(m, (0.45, 0.3, 0.16), largo=0.1); barba(m, (0.45, 0.3, 0.16)); cejas(m, (0.42, 0.27, 0.14))
    with m.hueso("spine_03", "rigido"):      # dos jabalinas más a la espalda
        for k in (-1, 1):
            m.barra(Vector((0.12 + k * 0.02, YT + 0.17, 0.85)), Vector((-0.18 + k * 0.02, YT + 0.17, 1.75)), 0.022, madera((0.5, 0.36, 0.2)), seg=4)
    lanza(a, 1.4, 0.35, hoja=0.14)


def huscarle(m, a, C):
    """Huscarle, la guardia del jarl: cota larga, yelmo con anteojeras y almófar, escudo enorme y hacha grande."""
    p = piel_(C["piel"]); rojo = tela(hx(C["c2"]))
    cuerpo(m, p, fornido=1.08); pies(m, cuero((0.28, 0.18, 0.1)), alto=0.2); calzas(m, tela((0.32, 0.3, 0.28)))
    camisa(m, tela(hx(C["c1"])), mangas=1.9)
    malla_larga(m, (0.6, 0.61, 0.64), abajo=0.58, mangas=1.0)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.97, 0.05, ORO)
    casco_conico(m, metal((0.58, 0.58, 0.6)), BRONCE, nasal=True, anteojos=True, almofar=("Malla", (0.6, 0.61, 0.64)))
    barba(m, (0.55, 0.4, 0.24), larga=0.08)
    escudo_redondo(m, 0.36, madera((0.82, 0.78, 0.7)), metal((0.35, 0.35, 0.37)), metal(), gajos=rojo)
    hacha(a, 0.95, 0.24, grande=True)


def skald(m, a, C):
    """Skald: túnica larga, manto de piel sobre los hombros, barba gris trenzada, lira a la espalda y bastón tallado."""
    p = piel_(C["piel"]); t = tela(hx("#6b5236"))
    cuerpo(m, p); pies(m, cuero((0.3, 0.2, 0.12)), alto=0.14)
    camisa(m, t, mangas=1.9); falda(m, t, abajo=0.3, arriba=1.0, vuelo=0.08)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.98, 0.045, BRONCE)
    with m.hueso("spine_03", "columna"): tronco(m, ("Pelaje", (0.72, 0.66, 0.56)), 0.05, 1.22, 1.44, abre=0.03, brazos=True)
    capa(m, tela(mul(hx(C["c2"]), 0.8)), largo=0.75, ancho=0.2, hombros=False)
    pelo(m, (0.7, 0.7, 0.68), largo=0.16); barba(m, (0.72, 0.72, 0.7), larga=0.1, trenzas=True); cejas(m, (0.7, 0.7, 0.68))
    lira(m, madera((0.55, 0.38, 0.22)), ORO)
    baston(a, 1.6, 0.6, madera=madera((0.38, 0.26, 0.15)), remate=lambda m_, z: m_.esfera(0, 0, z + 0.04, 0.05, BRONCE, seg=8, anillos=4, sz=1.3))


def berserker(m, a, C):
    """Berserker: sin escudo ni coraza; el torso al aire, la piel de oso por cabeza y espalda, barba y un hacha grande."""
    p = piel_(C["piel"]); pelo_c = hx("#a8742f")
    cuerpo(m, p, fornido=1.1); pies(m, cuero((0.3, 0.2, 0.12))); calzas(m, tela((0.3, 0.27, 0.24)))
    vendas(m, cuero((0.45, 0.38, 0.3)), 0.3)
    falda(m, ("Pelaje", (0.4, 0.3, 0.2)), abajo=0.74, arriba=0.98)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.96, 0.06, BRONCE)
    with m.hueso("spine_03", "columna"):     # tiras de cuero cruzadas y pintura de guerra
        for s in (-1, 1):
            m.barra(Vector((s * 0.15, YT - 0.11, 1.38)), Vector((-s * 0.11, YT - 0.13, 1.0)), 0.025, cuero((0.3, 0.2, 0.12)), seg=4)
    barba(m, pelo_c, larga=0.1); cejas(m, pelo_c)
    with m.hueso("head", "rigido", cubre=False):
        o, r = OJOS[0]
        m.caja(0, o.y - r * 0.4, o.z - 0.01, 0.1, 0.012, 0.022, ("Liso", (0.2, 0.28, 0.5)))
    piel_oso(m, (0.32, 0.23, 0.15))
    hacha(a, 0.95, 0.26, grande=True)


def inmortal(m, a, C):
    """Inmortal de Zahar: túnica larga púrpura con mangas y orla dorada, calzones, el tocado que envuelve la cabeza, escudo de
    mimbre y lanza con la granada de oro en la contera."""
    p = piel_(C["piel"]); pu = tela(hx(C["c1"])); oro = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.6, 0.45, 0.2)), alto=0.05); calzas(m, tela((0.6, 0.48, 0.24)))
    escamas(m, (0.72, 0.6, 0.35), abajo=0.74, mangas=0.5)
    camisa(m, pu, z0=0.92, z1=1.43, mangas=1.95, extra=0.04, puño=ORO)
    falda(m, pu, abajo=0.5, arriba=0.95, vuelo=0.08)
    falda(m, oro, abajo=0.5, arriba=0.53, vuelo=0.0)
    cinturon(m, oro, 0.97, 0.05, ORO)
    tiara(m, tela((0.86, 0.8, 0.62)), ORO)
    barba(m, (0.1, 0.08, 0.07), larga=0.06); cejas(m, (0.1, 0.08, 0.07))
    carcaj(m, cuero((0.5, 0.3, 0.15)), ("Plumas", (0.9, 0.85, 0.7)))
    escudo_mimbre(m, 0.36, 0.72, ("Paja", (0.82, 0.68, 0.42)), cuero((0.4, 0.25, 0.14)))
    lanza(a, 2.0, 0.55, contera=ORO)


def zapador(m, a, C):
    """Zapador: mandil de cuero, túnica ocre, turbante y pico."""
    p = piel_(C["piel"])
    cuerpo(m, p); sandalias(m, p, cuero()); calzas(m, tela(mul(hx(C["c1"]), 0.9)), hasta=0.7)
    camisa(m, tela((0.62, 0.48, 0.28)), mangas=0.9); falda(m, tela((0.62, 0.48, 0.28)), abajo=0.74)
    with m.hueso("pelvis", "falda"):
        m.caja(0, YT - 0.15, 0.62, 0.24, 0.02, 0.44, cuero((0.4, 0.26, 0.15)))
    cinturon(m, cuero((0.3, 0.18, 0.1)), 0.97, 0.05, BRONCE)
    turbante(m, (0.84, 0.76, 0.6)); barba(m, (0.12, 0.09, 0.08)); cejas(m, (0.12, 0.09, 0.08))
    bolsa(m, cuero((0.42, 0.28, 0.16)), -1)
    pico(a)


def magoFuego(m, a, C):
    """Mago del fuego de Azhar: túnica larga púrpura con orlas de oro, gorro alto, barba negra y el bastón con la llama."""
    p = piel_(C["piel"]); pu = tela(hx(C["c1"])); oro = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.35, 0.2, 0.15)))
    camisa(m, pu, mangas=1.95, puño=ORO); falda(m, pu, abajo=0.12, arriba=1.0, vuelo=0.13)
    falda(m, oro, abajo=0.12, arriba=0.16, vuelo=0.13)
    with m.hueso("pelvis", "columna"):
        m.caja(0, YT - 0.11, 0.98, 0.07, 0.03, 0.42, oro)
    cinturon(m, oro, 0.98, 0.05, ORO)
    gorro_alto(m, mul(hx(C["c1"]), 0.85), ORO)
    barba(m, (0.08, 0.06, 0.06), larga=0.12); cejas(m, (0.08, 0.06, 0.06))
    capa(m, tela(mul(hx(C["c1"]), 0.7)), largo=0.95, ancho=0.2, hombros=True)
    baston(a, 1.6, 0.55, madera=madera((0.3, 0.2, 0.12)), remate=remate_fuego)


def soldadoRio(m, a, C):
    """Soldado del río: faldellín blanco con cinto azul, torso al aire, collar ancho, tocado a rayas, lanza y escudo de piel."""
    p = piel_(C["piel"]); lino = tela(hx(C["c1"])); azul = tela(hx(C["c2"]))
    cuerpo(m, p); sandalias(m, p, cuero((0.5, 0.36, 0.2)))
    falda(m, lino, abajo=0.68, arriba=1.0, vuelo=0.04)
    with m.hueso("pelvis", "falda"):
        m.caja(0, YT - 0.155, 0.72, 0.08, 0.012, 0.26, azul, r=0.6)
    cinturon(m, azul, 0.97, 0.05, ORO)
    collar_ancho(m, hx(C["c2"]), (0.85, 0.6, 0.25))
    nemes(m, hx(C["c1"]), hx(C["c2"]))
    escudo_nilo(m, 0.32, 0.56, ("Pelaje", (0.9, 0.86, 0.78)), ("Pelaje", (0.3, 0.2, 0.13)), cuero((0.4, 0.26, 0.14)))
    lanza(a, 1.9, 0.5, punta=BRONCE)


def arqueroDesierto(m, a, C):
    """Arquero del desierto: faldellín, paño de lino en la cabeza, correas de cuero cruzadas y carcaj."""
    p = piel_(C["piel"]); lino = tela(hx(C["c1"])); azul = tela(hx(C["c2"]))
    cuerpo(m, p); sandalias(m, p, cuero((0.5, 0.36, 0.2)))
    falda(m, lino, abajo=0.7, arriba=1.0, vuelo=0.03)
    cinturon(m, azul, 0.97, 0.045, BRONCE)
    with m.hueso("spine_03", "columna"):
        for s in (-1, 1):
            m.barra(Vector((s * 0.15, YT - 0.11, 1.38)), Vector((-s * 0.1, YT - 0.13, 1.0)), 0.028, cuero((0.45, 0.3, 0.16)), seg=4)
    if MUJER:       # las arqueras: túnica corta de lino ceñida (no van con el pecho al aire como los hombres)
        with m.hueso("pelvis", "piel"): tronco(m, lino, 0.018, 0.98, 1.45, paso=0.04)
    global TOCADO
    TOCADO = True   # el paño tapa el pelo (si no, el pelo largo de las mujeres salía por encima de la tela)
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.004, CC.z + 0.004, esc=EC), m.en(rx=-12):
            m.esfera(0, 0, 0, RC * 1.1, lino, seg=12, anillos=6, media=True)
            m.cil(0, 0, -0.02, RC * 1.08, 0.028, azul, seg=12)
    with m.hueso("neck_01", "rigido", cubre=False):
        m.caja(0, CC.y + RC * EC[1] * 0.8, Z(1.32), RC * EC[0] * 2.0, 0.04, CC.z - Z(1.32), lino, r=0.85)
    cejas(m, (0.08, 0.06, 0.05))
    carcaj(m, cuero((0.5, 0.33, 0.18)), ("Plumas", (0.9, 0.88, 0.8)))


def gladiador(m, a, C):
    """Gladiador de Kushar: casco de rejilla con cresta, brazal acolchado en el brazo de la espada, greba, cinturón ancho
    dorado, escudo rectangular azul y gladius."""
    p = piel_(C["piel"]); lino = tela(hx(C["c1"])); azul = hx(C["c2"])
    cuerpo(m, p, fornido=1.1); sandalias(m, p, cuero((0.45, 0.3, 0.16)))
    falda(m, lino, abajo=0.78, arriba=1.0, vuelo=0.03)
    cinturon(m, ORO, 0.95, 0.09, ORO)
    manica(m, -1, tela((0.86, 0.82, 0.72)), cuero((0.5, 0.33, 0.18)))
    greba(m, 1, BRONCE)
    casco_gladiador(m, BRONCE, tela(azul))
    def disco(m_, g):
        m_.esfera(0, 0, g, 0.1, ORO, seg=12, anillos=3, media=True, sz=0.2)
    escudo_curvo(m, 0.42, 0.72, 0.4, ("Madera", azul), ORO, ORO, emblema=disco)
    espada(a, 0.55, 0.065)


def sacerdote(m, a, C):
    """Sacerdote de Saphiris: cabeza rapada, túnica larga de lino, piel de leopardo al hombro y bastón con el anj de oro."""
    p = piel_(C["piel"]); lino = tela(hx(C["c1"]))
    cuerpo(m, p); sandalias(m, p, cuero((0.5, 0.36, 0.2)))
    camisa(m, lino, mangas=0.4, z0=0.9, z1=1.3); falda(m, lino, abajo=0.12, arriba=1.0, vuelo=0.08)
    cinturon(m, tela(hx(C["c2"])), 0.98, 0.045, ORO)
    collar_ancho(m, hx(C["c2"]), (0.85, 0.6, 0.25))
    leo = ("Pelaje", (0.86, 0.66, 0.32))
    with m.hueso("spine_03", "piel", cubre=False), m.ajuste():   # la piel de leopardo, en bandolera, pegada al pecho y a la espalda
        for sup in (frente, espalda):
            filas = []
            for i in range(7):
                k = i / 6; zv = 1.39 - 0.45 * k; x = 0.13 - 0.28 * k
                p0 = sup(x - 0.045, zv + 0.03, 0.016); p1 = sup(x + 0.045, zv - 0.03, 0.016)
                filas.append((p0, p1))
            m.nueva()
            for (a0, a1), (b0, b1) in zip(filas, filas[1:]):
                q = [a0, b0, b1, a1] if sup is espalda else [a1, b1, b0, a0]
                m.cara(q, leo, suave=True)
            for (p0, p1) in filas[1:-1:2]:
                c = (p0 + p1) / 2
                m.esfera(c.x, c.y + (0.006 if sup is espalda else -0.006), c.z, 0.011, ("Liso", (0.15, 0.1, 0.07)), seg=5, anillos=3)
    baston(a, 1.6, 0.55, madera=madera((0.3, 0.2, 0.12)), remate=remate_anj)


# ── la caballería y el elefante (propuestas, no canon): sentados en la postura de montar; las monturas, en blender_monturas.py ──

def montado_piernas(m, calza, bota, alto=0.3, faldon=None):
    """Las piernas del jinete: calzas por muslo y pierna, botas altas y, si se da, el faldón de la túnica sobre los muslos."""
    for s in (1, -1):
        lr = lado(s)
        miembro(m, "thigh_" + lr, calza, 0.01, -0.15, 1.02)
        miembro(m, "calf_" + lr, calza, 0.01, -0.06, 1.0)
        if faldon: miembro(m, "thigh_" + lr, faldon, 0.026, -0.2, 0.42)
    pies(m, bota, alto=alto)


def halcon(m, a, C):
    """Caballería ligera de la Legión del Halcón: túnica roja, coraza de cuero con filos dorados, galea con cresta, capa corta,
    escudo redondo pequeño y lanza larga."""
    p = piel_(C["piel"]); ro = tela((0.5, 0.1, 0.08)); cu = cuero((0.42, 0.27, 0.14))
    cuerpo(m, p)
    camisa(m, ro, z0=0.9, mangas=0.45)
    montado_piernas(m, cuero((0.32, 0.22, 0.14)), cuero((0.25, 0.16, 0.1)), alto=0.24, faldon=ro)
    with m.hueso("pelvis", "piel"): tronco(m, cu, 0.03, 0.96, 1.4)
    with m.hueso("pelvis", "piel"): tronco(m, ORO, 0.034, 1.37, 1.4, paso=0.03)
    cinturon(m, cuero((0.25, 0.16, 0.1)), 0.96, 0.045, ORO)
    capa(m, tela((0.42, 0.08, 0.07)), largo=0.42, ancho=0.17, hombros=False)
    casco_galea(m, metal((0.66, 0.6, 0.48)), ORO, tela((0.62, 0.1, 0.08)))
    escudo_redondo(m, 0.2, madera((0.45, 0.1, 0.08)), ORO, ORO)
    lanza(a, 2.6, 0.75)


def arqueroCaballo(m, a, C):
    """Arquero a caballo de Zahar (la caballería de Farid): caftán púrpura de mangas largas con orla dorada, calzones de lino,
    botas blandas, turbante y el carcaj a la espalda (el arco lo pone el juego)."""
    p = piel_(C["piel"]); pu = tela(hx(C["c1"])); oro = tela(hx(C["c2"]))
    cuerpo(m, p)
    camisa(m, pu, z0=0.9, mangas=1.95, extra=0.02, puño=ORO)
    montado_piernas(m, tela((0.82, 0.74, 0.56)), cuero((0.5, 0.32, 0.16)), alto=0.2, faldon=pu)
    with m.hueso("pelvis", "piel"): tronco(m, oro, 0.026, 1.36, 1.41, paso=0.03)
    cinturon(m, oro, 0.96, 0.05, ORO)
    turbante(m, (0.92, 0.88, 0.78), joya=ORO)
    barba(m, (0.1, 0.08, 0.07), larga=0.03); cejas(m, (0.1, 0.08, 0.07))
    carcaj(m, cuero((0.5, 0.3, 0.15)), ("Plumas", (0.9, 0.85, 0.7)))


def velo_cara(m, z0, z1, mat, holgura=0.007, seg=28, filas=7):
    """Un velo ceñido a la cara de verdad (de la barbilla a bajo los ojos): cada punto, a la distancia de la piel más saliente
    en esa dirección y altura, más la holgura, y tenso entre la nariz y los pómulos (la tela no se mete en los huecos). Antes
    era un torno redondo con la medida del cráneo, y la nariz y los labios de la cara nueva lo atravesaban."""
    pts = getattr(CARA, "cabeza", None) or []
    cx, cy = CC.x, CC.y
    def radio(a, z):
        d = Vector((math.cos(a), math.sin(a)))
        best = 0.0
        for q in pts:
            if abs(q.z - z) > 0.012: continue
            v = Vector((q.x - cx, q.y - cy))
            if v.length < 1e-6 or v.normalized().dot(d) < 0.94: continue
            best = max(best, v.dot(d))
        return best
    aros = []
    for j in range(filas + 1):
        z = z0 + (z1 - z0) * j / filas
        rs = [radio(2 * math.pi * i / seg, z) for i in range(seg)]
        # tenso: cada radio, al menos la media de sus vecinos (puentea los huecos bajo los pómulos y junto a la nariz)
        for _ in range(2):
            rs = [max(rs[i], 0.5 * (rs[i - 1] + rs[(i + 1) % seg]) - 0.002) for i in range(seg)]
        rf = RC * 0.9
        rs = [(r if r > 0 else rf) + holgura + (0.004 if j == 0 else 0.0) for r in rs]
        aros.append([Vector((cx + math.cos(2 * math.pi * i / seg) * rs[i], cy + math.sin(2 * math.pi * i / seg) * rs[i], z)) for i in range(seg)])
    # el borde de abajo no se mete bajo la mandíbula: al menos tan fuera como la fila de encima (la tela cae recta)
    for i in range(seg):
        a0 = Vector((aros[0][i].x - cx, aros[0][i].y - cy)); a1 = Vector((aros[1][i].x - cx, aros[1][i].y - cy))
        if a0.length < a1.length:
            k = a1.length / max(a0.length, 1e-6); aros[0][i].x = cx + a0.x * k; aros[0][i].y = cy + a0.y * k
    m.nueva()
    o = Vector((cx, cy, 0.5 * (z0 + z1)))
    for j in range(filas):
        for i in range(seg):
            q = [aros[j][i], aros[j][(i + 1) % seg], aros[j + 1][(i + 1) % seg], aros[j + 1][i]]
            n = (q[1] - q[0]).cross(q[3] - q[0]); c = sum(q, Vector()) / 4
            if n.dot(Vector((c.x - o.x, c.y - o.y, 0))) < 0: q = list(reversed(q))
            m.cara([tuple(v) for v in q], mat, suave=True)


def jineteCamello(m, a, C):
    """Jinete de camello de las tribus del desierto de Ashmar (Zahar): túnica de lino crudo y manto añil, el litham (el velo
    que tapa boca y nariz) bajo el turbante añil, cinto de cuero con la daga curva, calzones claros y botas blandas, escudo
    redondo de cuero con tachones de bronce y una lanza larga."""
    p = piel_(C["piel"]); anil = (0.16, 0.2, 0.42); crudo = (0.86, 0.8, 0.66)
    cuerpo(m, p)
    camisa(m, tela(crudo), z0=0.9, mangas=1.9, extra=0.02, puño=tela(anil))
    montado_piernas(m, tela((0.82, 0.76, 0.6)), cuero((0.48, 0.32, 0.18)), alto=0.22, faldon=tela(crudo))
    with m.hueso("pelvis", "piel"): tronco(m, tela(anil), 0.032, 1.3, 1.42, paso=0.04)
    cinturon(m, cuero((0.36, 0.22, 0.12)), 0.97, 0.06, BRONCE)
    capa(m, tela(anil), largo=0.5, ancho=0.2, hombros=True)
    turbante(m, anil)
    with m.hueso("head", "rigido"):                # el litham: tapa de la nariz a la barbilla
        velo_cara(m, CARA.menton.z - 0.012, CARA.ojo_z - 0.022, ("Tela", mul(anil, 1.1)))
    cejas(m, (0.1, 0.08, 0.07))
    with m.hueso("pelvis", "rigido"):              # la daga curva al cinto
        m.barra((0.05, YT - 0.16, 0.99), (0.11, YT - 0.17, 0.82), 0.03, cuero((0.3, 0.18, 0.1)), 0.02, seg=5)
        m.esfera(0.05, YT - 0.16, 1.0, 0.018, BRONCE, 6, 4)
    escudo_redondo(m, 0.25, cuero((0.55, 0.38, 0.2)), cuero((0.3, 0.18, 0.1)), BRONCE, gajos=tela(anil))
    lanza(a, 2.9, 0.8)

def catafracto(m, a, C):
    """Catafracto de Bahman: cubierto de escamas doradas de los hombros a las rodillas, brazos y piernas de malla, yelmo
    cónico con almófar y penacho púrpura, y la pica larga (kontos)."""
    p = piel_(C["piel"]); pu = tela(hx(C["c1"])); es = ("Escamas", (0.72, 0.6, 0.35)); ma = ("Malla", (0.6, 0.61, 0.64))
    cuerpo(m, p)
    camisa(m, ma, z0=0.9, mangas=1.95, extra=0.014)
    montado_piernas(m, ma, metal((0.55, 0.55, 0.58)), alto=0.3, faldon=es)
    camisa(m, es, z0=0.9, z1=1.42, mangas=0.6, extra=0.032)
    with m.hueso("pelvis", "piel"): tronco(m, pu, 0.04, 0.95, 1.0, paso=0.03)
    for s in (1, -1): greba(m, s, metal((0.62, 0.55, 0.38)))
    casco_conico(m, metal((0.66, 0.6, 0.45)), ORO, nasal=True, penacho=pu, almofar=ma)
    barba(m, (0.1, 0.08, 0.07), larga=0.04)
    lanza(a, 3.2, 1.0, hoja=0.28)


def elefante(m, a, C):
    """El conductor del elefante (mahout): túnica corta de lino con faja púrpura, turbante, piernas desnudas y la aguijada."""
    p = piel_(C["piel"]); lino = tela((0.9, 0.86, 0.76)); pu = tela(hx(C["c1"]))
    cuerpo(m, p)
    camisa(m, lino, z0=0.9, mangas=0.4)
    for s in (1, -1): miembro(m, "thigh_" + lado(s), lino, 0.02, -0.2, 0.35)
    sandalias(m, p, cuero((0.35, 0.22, 0.12)))
    with m.hueso("pelvis", "piel"): tronco(m, pu, 0.024, 0.94, 1.02, paso=0.04)
    turbante(m, hx(C["c2"]))
    barba(m, (0.1, 0.08, 0.07), larga=0.05); cejas(m, (0.1, 0.08, 0.07))
    lanza(a, 0.95, 0.3, hoja=0.07)


def elefante_arquero(m, a, C):
    """Arquero de la torre del elefante: túnica púrpura de mangas largas bajo un peto de escamas, turbante y carcaj."""
    p = piel_(C["piel"]); pu = tela(hx(C["c1"])); oro = tela(hx(C["c2"]))
    cuerpo(m, p); pies(m, cuero((0.5, 0.32, 0.16)), alto=0.12); calzas(m, tela((0.82, 0.74, 0.56)))
    camisa(m, pu, z0=0.9, mangas=1.95, extra=0.02, puño=ORO); falda(m, pu, abajo=0.6, arriba=0.95, vuelo=0.06)
    with m.hueso("pelvis", "piel"): tronco(m, ("Escamas", (0.72, 0.6, 0.35)), 0.036, 1.0, 1.4)
    cinturon(m, oro, 0.97, 0.05, ORO)
    turbante(m, (0.92, 0.88, 0.78), joya=ORO)
    barba(m, (0.1, 0.08, 0.07), larga=0.03); cejas(m, (0.1, 0.08, 0.07))
    carcaj(m, cuero((0.5, 0.3, 0.15)), ("Plumas", (0.9, 0.85, 0.7)))


# ───────────────────────── criaturas de forma humana (2026-12-06) ─────────────────────────
# Sobre el mismo cuerpo y esqueleto que las tropas (el Animador las mueve igual); las cabezas de bestia se esculpen con
# anatomia.Escultor (volúmenes fundidos en una piel) y tapan la cabeza humana. Todo su aspecto es propuesta, no canon.

def esculpir(m, A, mat_fn, voxel=0.0045, tris=5000, suave=5):
    """Funde los volúmenes del Escultor y los añade a la figura (en el hueso y modo que estén puestos)."""
    verts, caras = A.fundir("esc", voxel=voxel, suave=suave, tris=tris, factor=0.4)
    m.nueva()
    for f in caras:
        P = [Vector(verts[i]) for i in f]
        m.cara([tuple(q) for q in P], mat_fn(sum(P, Vector()) / 3), suave=True)


def lamina2c(m, quads, mat, mat2=None):
    """Una lámina por las dos caras (plumas, aletas), la de atrás 1,5 mm apartada (si coinciden, la luz se pelea)."""
    m.nueva()
    for q in quads: m.cara([tuple(p) for p in q], mat, suave=True)
    m.nueva()
    for q in quads:
        n_ = (q[1] - q[0]).cross(q[-1] - q[0])
        n_ = n_.normalized() * 0.0015 if n_.length > 1e-9 else Vector()
        m.cara([tuple(p - n_) for p in reversed(q)], mat2 or (mat[0], mul(mat[1], 0.8)), suave=True)


def cuerno(m, pts, g0, mat, punta=0.15, seg=8):
    """Un cuerno por los puntos: grueso en la base, afilado en la punta, más oscuro en la base."""
    n = len(pts) - 1
    for i in range(n):
        k0, k1 = i / n, (i + 1) / n
        c = mez(mul(mat[1], 0.55), mat[1], min(1.0, k0 * 2))
        m.barra(pts[i], pts[i + 1], g0 * (1 - (1 - punta) * k0), (mat[0], c), g0 * (1 - (1 - punta) * k1), seg=seg)


def garras(m, lr, col=(0.9, 0.86, 0.76), largo=0.035):
    """Uñas en punta en la yema de cada dedo de la mano."""
    with m.hueso("hand_" + lr, "rigido", cubre=False):
        for d in ("index", "middle", "ring", "pinky", "thumb"):
            n = d + "_03_" + lr
            if n not in TL: continue
            a, b = H[n], TL[n]; v = (b - a).normalized()
            m.barra(b - v * 0.004, b + v * largo + Vector((0, 0, -0.01)), 0.012, ("Liso", col), 0.002, seg=5)


def piel_pelo(m, col, mangas=1.95, piernas=True, extra=0.018):
    """El cuerpo cubierto de pelo (camisa y calzas de «Pelaje» ceñidas a la piel)."""
    camisa(m, ("Pelaje", col), z0=0.78, z1=1.46, mangas=mangas, extra=extra)
    if piernas: calzas(m, ("Pelaje", mul(col, 0.92)))


def pelambre(m, centro, raices, col, largo=0.14, ancho=0.04, caida=0.7, n_pts=4, var=0.25):
    """Mechones de pelo que salen de cada raíz hacia fuera (desde «centro») y caen: golas, colas, melenas."""
    rr = m.rng
    for p in raices:
        f = (p - centro); f.z *= 0.5; f = f.normalized() if f.length > 1e-6 else Vector((0, 1, 0))
        L = largo * rr.uniform(1 - var, 1 + var)
        d = (f * (1 - caida) + Vector((0, 0.15, -1)) * caida).normalized()
        pts = [p - f * 0.01] + [p + f * (0.03 * u) + d * (L * u) + Vector((0, 0, -0.03 * u * u)) for u in [k / (n_pts - 1) for k in range(1, n_pts)]]
        mechon(m, pts, ancho * rr.uniform(0.8, 1.2), 0.012, ("Pelaje", mul(col, rr.uniform(0.78, 1.18))), lambda q, c=centro: q - c)


def gorguera(m, col, z=1.43, n=110):
    """La gola de pelo del lobo: alrededor del cuello, por los hombros y la parte alta del pecho y la espalda."""
    rr = m.rng
    with m.hueso("spine_03", "rigido", cubre=False), m.ajuste():
        cn = H["neck_01"]
        c = cn - Vector((0, 0, 0.08))
        raices = []
        for i in range(n):
            a = rr.uniform(0, 2 * math.pi); h = rr.uniform(0, 1)
            r = 0.085 + 0.07 * h
            raices.append(Vector((cn.x + math.cos(a) * r * 1.25, cn.y + math.sin(a) * r * 0.9, cn.z - 0.02 - 0.1 * h)))
        pelambre(m, c, raices, col, 0.085, 0.04, 0.88, var=0.3)
    with m.hueso("neck_01", "rigido", cubre=False):        # el pelo de la nuca y de detrás de las orejas
        raices = [CC + Vector((rr.uniform(-0.07, 0.07), RC * EC[1] * 0.9 + rr.uniform(0, 0.03), rr.uniform(-0.12, 0.0))) for _ in range(30)]
        pelambre(m, CC + Vector((0, 0, -0.06)), raices, col, 0.08, 0.035, 0.8)


def cola_peluda(m, col, largo=0.62):
    """La cola espesa del lobo: un volumen fusionado que nace bajo la espalda y cuelga hacia atrás, cubierto de mechones."""
    a = Vector((0, YT + 0.12, 0.97))
    pts = [a + Vector((0, largo * 0.5 * t, -largo * 0.82 * t * t - 0.03 * t)) for t in (0, 0.25, 0.5, 0.75, 1.0)]
    A = Escultor()
    A.tubo(pts, [(0.035, 0.035), (0.06, 0.065), (0.07, 0.075), (0.06, 0.06), (0.025, 0.025)], seg=12)
    with m.hueso("pelvis", "rigido", cubre=False):
        esculpir(m, A, lambda p: ("Pelaje", mul(col, 0.85)), voxel=0.008, tris=900, suave=3)
        rr = m.rng; raices = []
        for i in range(45):
            u = rr.uniform(0.08, 0.98); k = min(int(u * 4), 3); t = u * 4 - k
            c = pts[k].lerp(pts[k + 1], t); ang = rr.uniform(0, 2 * math.pi)
            r = 0.055 * math.sin(math.pi * (0.15 + 0.8 * u)) + 0.015
            raices.append((c, c + Vector((math.cos(ang) * r, 0, math.sin(ang) * r))))
        for c, p in raices:
            f = (p - c).normalized(); d = (f * 0.4 + Vector((0, 0.5, -0.6))).normalized()
            L = rr.uniform(0.05, 0.09)
            mechon(m, [p - f * 0.01, p + d * L * 0.5, p + d * L], 0.04, 0.012, ("Pelaje", mul(col, rr.uniform(0.8, 1.25))), lambda q, c=c: q - c)
        mechon(m, [pts[-1], pts[-1] + Vector((0, 0.03, -0.07)), pts[-1] + Vector((0, 0.04, -0.12))], 0.05, 0.015, ("Pelaje", mul(col, 1.3)), lambda q: q - pts[-1] + Vector((0, 0.1, 0)))


def cabeza_lobo(m, col, vientre=None, ojos=(1.0, 0.75, 0.15)):
    """Cabeza de lobo que tapa la humana: cráneo, hocico largo, trufa, quijada entreabierta con colmillos, carrillos de pelo,
    orejas altas en punta y ojos amarillos que brillan."""
    c = CC; vi = vientre or mul(col, 1.35)
    A = Escultor()
    A.elipsoide(c + Vector((0, 0.01, 0.0)), (0.098, 0.115, 0.1))
    A.elipsoide(c + Vector((0, 0.08, -0.08)), (0.1, 0.1, 0.12))
    A.tubo([c + Vector((0, -0.05, -0.01)), c + Vector((0, -0.15, -0.042)), c + Vector((0, -0.25, -0.058))], [(0.062, 0.06), (0.046, 0.046), (0.03, 0.032)], seg=14)   # el hocico, largo (2026-12-07: antes corto, de oso)
    A.tubo([c + Vector((0, -0.04, -0.075)), c + Vector((0, -0.14, -0.097)), c + Vector((0, -0.22, -0.107))], [(0.045, 0.028), (0.035, 0.02), (0.022, 0.014)], seg=12)
    for s_ in (-1, 1):
        A.elipsoide(c + Vector((s_ * 0.07, -0.02, -0.04)), (0.05, 0.07, 0.065))
        A.elipsoide(c + Vector((s_ * 0.05, -0.06, 0.03)), (0.03, 0.035, 0.025))
        A.tubo([c + Vector((s_ * 0.055, 0.02, 0.07)), c + Vector((s_ * 0.07, 0.03, 0.14)), c + Vector((s_ * 0.08, 0.035, 0.2))],
               [(0.038, 0.016), (0.026, 0.012), (0.004, 0.004)], lateral=(0, 1, 0), seg=10)
        # la cara (2026-12-07): el ojo almendrado hundido bajo el hueso de la frente, la trufa con sus ollares, la boca
        o = c + Vector((s_ * 0.047, -0.075, 0.005))
        A.elipsoide(o + Vector((-s_ * 0.004, 0.006, 0.016)), (0.02, 0.022, 0.009), (0, 0, s_ * 25))     # el hueso de la ceja
        A.hueco(o + Vector((s_ * 0.004, -0.002, 0)), (0.014, 0.016, 0.009), (0, 0, s_ * 25))            # la cuenca, almendrada
        A.hueco(c + Vector((s_ * 0.011, -0.266, -0.055)), (0.005, 0.007, 0.004))                        # los ollares
        A.hueco(c + Vector((s_ * 0.033, -0.15, -0.075)), (0.012, 0.095, 0.0035), (-12, 0, s_ * 6))      # la comisura
    A.elipsoide(c + Vector((0, -0.262, -0.053)), (0.022, 0.014, 0.016))                                  # la trufa
    A.proteger(c + Vector((0, -0.12, -0.03)), 0.22)
    def mat(p):
        if p.y < c.y - 0.24 and p.z > c.z - 0.08: return ("Liso", (0.06, 0.05, 0.05))
        if p.z < c.z - 0.066 and p.z > c.z - 0.084 and p.y < c.y - 0.06 and abs(p.x) > 0.018: return ("Liso", (0.08, 0.05, 0.05))   # los belfos
        if abs(abs(p.x) - 0.047) < 0.02 and abs(p.y - (c.y - 0.075)) < 0.02 and abs(p.z - c.z) < 0.016: return ("Pelaje", mul(col, 0.35))   # el borde del ojo
        if p.z < c.z - 0.06 and p.y < c.y - 0.02: return ("Pelaje", vi)
        if p.z > c.z + 0.1 and abs(p.x) > 0.05 and p.y < c.y + 0.04: return ("Pelaje", mul(col, 0.7))      # dentro de las orejas
        return ("Pelaje", col)
    with m.hueso("head", "rigido", cubre=True):
        esculpir(m, A, mat, voxel=0.003, tris=12000)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            m.esfera(c.x + s_ * 0.049, c.y - 0.076, c.z + 0.005, 0.0115, ("Brillo", ojos), 14, 8)
            m.esfera(c.x + s_ * 0.056, c.y - 0.082, c.z + 0.005, 0.0055, ("Liso", (0.02, 0.015, 0.01)), 10, 6, sz=1.4)   # la pupila
            for k in range(3):
                y = c.y - 0.2 + 0.045 * k
                m.barra(Vector((c.x + s_ * (0.022 + 0.006 * k), y, c.z - 0.065)), Vector((c.x + s_ * (0.022 + 0.006 * k), y, c.z - 0.09 + 0.004 * k)),
                        0.012 - 0.002 * k, ("Liso", (0.95, 0.92, 0.84)), 0.002, seg=5)
        rr = m.rng
        # la gorguera de los carrillos: mechones que caen hacia atrás y abajo, pegados (antes salían tiesos, como palitos)
        raices = [c + Vector((s_ * rr.uniform(0.066, 0.085), rr.uniform(-0.03, 0.06), rr.uniform(-0.09, -0.01))) for s_ in (-1, 1) for _ in range(22)]
        pelambre(m, c + Vector((0, 0.03, -0.02)), raices, col, 0.06, 0.04, 0.82, var=0.3)


def cabeza_toro(m, pelo, cuerno_c=(0.86, 0.8, 0.66), morro=(0.3, 0.22, 0.21)):
    """Cabeza de toro: cráneo ancho con testuz, morro largo y chato, quijada, carrillos, cuernos que se abren y suben,
    orejas de lado, el tupé rizado y el aro de bronce en el morro."""
    c = CC
    A = Escultor()
    A.elipsoide(c + Vector((0, 0.01, 0.0)), (0.11, 0.12, 0.115))
    A.elipsoide(c + Vector((0, -0.06, 0.06)), (0.095, 0.07, 0.05))
    A.elipsoide(c + Vector((0, 0.08, -0.1)), (0.12, 0.11, 0.13))
    A.tubo([c + Vector((0, -0.06, -0.01)), c + Vector((0, -0.14, -0.07)), c + Vector((0, -0.2, -0.12))], [(0.088, 0.082), (0.077, 0.07), (0.068, 0.06)], seg=16)
    A.elipsoide(c + Vector((0, -0.215, -0.13)), (0.074, 0.05, 0.058), (-30, 0, 0))
    A.elipsoide(c + Vector((0, -0.13, -0.165)), (0.058, 0.085, 0.036), (-25, 0, 0))
    for s_ in (-1, 1):
        A.elipsoide(c + Vector((s_ * 0.08, -0.03, -0.045)), (0.042, 0.072, 0.062))
        A.elipsoide(c + Vector((s_ * 0.085, -0.07, 0.02)), (0.026, 0.03, 0.026))
        A.elipsoide(c + Vector((s_ * 0.13, 0.0, 0.035)), (0.055, 0.022, 0.03), (0, 0, s_ * 15))         # orejas
        # la cara (2026-12-07): el ojo hundido bajo la ceja ósea, los ollares abiertos y la boca
        o = c + Vector((s_ * 0.097, -0.076, 0.008))
        A.elipsoide(o + Vector((-s_ * 0.006, 0.006, 0.02)), (0.026, 0.026, 0.011), (0, 0, s_ * 20))     # la ceja
        A.elipsoide(o + Vector((-s_ * 0.004, 0.0, -0.018)), (0.02, 0.022, 0.008), (0, 0, s_ * 20))      # el párpado de abajo
        A.hueco(o + Vector((s_ * 0.006, 0, 0)), (0.017, 0.019, 0.013), (0, 0, s_ * 20))                 # la cuenca
        A.hueco(c + Vector((s_ * 0.03, -0.262, -0.118)), (0.011, 0.012, 0.014), (0, 0, s_ * 20))        # los ollares
        A.hueco(c + Vector((s_ * 0.05, -0.16, -0.152)), (0.016, 0.085, 0.004), (-25, 0, s_ * 5))        # la comisura
    A.proteger(c + Vector((0, -0.12, -0.05)), 0.24)
    def mat(p):
        for s_ in (-1, 1):
            if (p - (c + Vector((s_ * 0.03, -0.262, -0.118)))).length < 0.016: return ("Liso", (0.07, 0.04, 0.04))   # dentro del ollar
        if p.y < c.y - 0.19 and p.z < c.z - 0.085: return ("Liso", morro)
        return ("Pelaje", pelo)
    with m.hueso("head", "rigido", cubre=True):
        esculpir(m, A, mat, voxel=0.003, tris=14000)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            pts = [c + Vector((s_ * x, y, z)) for x, y, z in ((0.09, -0.01, 0.08), (0.17, -0.03, 0.11), (0.25, -0.07, 0.17), (0.285, -0.12, 0.26), (0.27, -0.16, 0.33))]
            cuerno(m, pts, 0.055, ("Liso", cuerno_c), 0.12)
            # el ojo: rojo de furia, con la pupila oscura (antes una bola encendida sin más)
            m.esfera(c.x + s_ * 0.1, c.y - 0.077, c.z + 0.008, 0.0145, ("Brillo", (0.85, 0.2, 0.08)), 14, 8)
            m.esfera(c.x + s_ * 0.109, c.y - 0.084, c.z + 0.008, 0.0065, ("Liso", (0.03, 0.01, 0.01)), 10, 6, sz=1.3)
        rr = m.rng
        raices = [c + Vector((rr.uniform(-0.07, 0.07), rr.uniform(-0.07, 0.03), 0.1 + rr.uniform(-0.01, 0.02))) for _ in range(26)]
        pelambre(m, c + Vector((0, -0.02, 0.0)), raices, mul(pelo, 0.7), 0.06, 0.035, 0.35)
        with m.en(c.x, c.y - 0.258, c.z - 0.165, rx=90):
            m.torno(0, 0, [(0.026, -0.005), (0.033, 0.0), (0.026, 0.005), (0.019, 0.0), (0.026, -0.005)], BRONCE, 12, abajo=False)


def labrys(m, madera=("Madera", (0.42, 0.28, 0.16)), hoja=("Bronce", (0.8, 0.6, 0.32))):
    """El hacha doble de Lykaris, de asta larga: dos hojas que se abren desde un cuello estrecho junto al asta hasta un filo
    ancho en arco, con los costados cóncavos."""
    def cara(q, n):
        a_, b_, c_ = Vector(q[0]), Vector(q[1]), Vector(q[2])
        if (b_ - a_).cross(c_ - a_).dot(n) < 0: q = list(reversed(q))
        m.cara(q, hoja)
    with en_mano(m):
        asta(m, 1.2, 0.3, madera, g=0.042)
        z = 1.2 - 0.3 - 0.14
        for sg in (-1, 1):
            filas = []
            for i in range(11):
                u = -1 + 2 * i / 10
                filas.append([(sg * 0.028, z + 0.045 * u), (sg * 0.11, z + u * (0.05 + 0.035 * u * u)), (sg * (0.2 + 0.035 * (1 - u * u)), z + 0.17 * u)])
            g = 0.01
            m.nueva()
            for dx in (-g, g):
                for i in range(10):
                    for j in range(2):
                        q = [(dx, *filas[i][j]), (dx, *filas[i + 1][j]), (dx, *filas[i + 1][j + 1]), (dx, *filas[i][j + 1])]
                        cara(q, Vector((dx, 0, 0)))
            borde = [f[0] for f in filas] + [f[2] for f in reversed(filas)]
            bordes = [filas[0][j] for j in range(3)] + [f[2] for f in filas[1:]] + [filas[-1][j] for j in (1, 0)] + [f[0] for f in reversed(filas[1:-1])]
            cy = sum(p[0] for p in bordes) / len(bordes); cz = sum(p[1] for p in bordes) / len(bordes)
            for a_, b_ in zip(bordes, bordes[1:] + bordes[:1]):
                q = [(-g, *a_), (-g, *b_), (g, *b_), (g, *a_)]
                mid = Vector((0, (a_[0] + b_[0]) / 2 - cy, (a_[1] + b_[1]) / 2 - cz))
                cara(q, mid)
        m.cil(0, 0, z - 0.09, 0.05, 0.18, hoja, 8)
        for k in range(4): m.cil(0, 0, z - 0.32 + 0.05 * k, 0.047, 0.02, ("Cuero", (0.3, 0.18, 0.1)), 8)

def garrote(m, largo=1.1, g=0.09, mat=("Corteza", (0.45, 0.33, 0.22)), clavos=None, piedra=None):
    """Garrote de tronco: grueso en la punta, con nudos (y clavos o una piedra atada, si se piden)."""
    with en_mano(m):
        m.barra((0, 0, -0.12), (0, 0, largo * 0.45), g * 0.45, mat, g * 0.7, seg=8)
        m.barra((0, 0, largo * 0.45), (0, 0, largo), g * 0.7, mat, g, seg=8)
        m.esfera(0, 0, largo, g * 0.95, mat, 8, 5)
        rr = m.rng
        for k in range(5):
            a = rr.uniform(0, 6.28); z = rr.uniform(0.3, 0.95) * largo
            m.esfera(math.cos(a) * g * 0.7, math.sin(a) * g * 0.7, z, g * 0.28, mat, 6, 4)
        if clavos:
            for k in range(12):
                a = rr.uniform(0, 6.28); z = rr.uniform(0.6, 1.0) * largo
                d = Vector((math.cos(a), math.sin(a), 0.2))
                b = Vector((0, 0, z)) + d * g * 0.85
                m.barra(b, b + d * 0.07, 0.016, clavos, 0.003, seg=4)
        if piedra:
            m.piedra(0, 0, largo - 0.02, g * 1.5, piedra, 0.9, 0.25)
            for k in range(3):
                m.barra((g * 1.2 * math.cos(k * 2.1), g * 1.2 * math.sin(k * 2.1), largo - 0.1), (-g * 1.2 * math.cos(k * 2.1), -g * 1.2 * math.sin(k * 2.1), largo + 0.06),
                        0.018, ("Cuero", (0.35, 0.24, 0.14)), seg=4)


def alas_plumas(m, col, punta=None, abiertas=0.9, alto=0.45):
    """Dos grandes alas de plumas a la espalda, alzadas y medio abiertas: remeras largas, secundarias, cobertoras y las
    plumas pequeñas del arranque, cada fila sobre la de debajo; el borde de ataque, un brazo con plumas cortas."""
    punta = punta or mul(col, 0.8)
    with m.hueso("spine_03", "rigido", cubre=False):
        for s_ in (-1, 1):
            S = Vector((s_ * 0.07, YT + 0.13, 1.36))
            W = Vector((s_ * 0.42 * abiertas + s_ * 0.05, YT + 0.32, 1.38 + alto * 0.55))
            T = Vector((s_ * 0.82 * abiertas, YT + 0.5, 1.4 + alto))
            m.barra(S, W, 0.06, ("Liso", col), 0.045, seg=6); m.barra(W, T, 0.045, ("Liso", col), 0.015, seg=6)
            e = (T - S).normalized()
            filas = ((0.62, 16, punta, 0), (0.44, 15, mez(col, punta, 0.35), 1), (0.26, 14, col, 2), (0.13, 13, mul(col, 1.03), 3))
            for lg, n, c_, capa in filas:
                quads = []
                for k in range(n):
                    t = (k + 0.5) / n
                    base = S.lerp(W, t * 2) if t < 0.5 else W.lerp(T, (t - 0.5) * 2)
                    d = (Vector((0, 0.3, -1.0)) + e * (0.8 * t ** 2 if capa == 0 else 0.25 * t)).normalized()
                    nrm = e.cross(d).normalized()
                    if nrm.y < 0: nrm = -nrm          # hacia atrás (las filas cortas, por fuera)
                    Lf = lg * ((0.6 + 0.55 * t) if capa == 0 else (0.85 + 0.3 * t))
                    lado_ = (e - d * e.dot(d)).normalized() * (0.075 if capa == 0 else 0.08) * (1.0 + 0.3 * t)
                    b0 = base + nrm * (0.01 * capa) - d * 0.02
                    tip = b0 + d * Lf
                    quads.append([b0 - lado_ * 0.5, b0 + lado_ * 0.5, tip + lado_ * 0.42 - d * 0.03, tip + d * 0.015, tip - lado_ * 0.42 - d * 0.03])
                for q in quads:
                    v_ = m.rng.uniform(0.93, 1.04)
                    lamina2c(m, [q], ("Liso", mul(c_, v_)), ("Liso", mul(c_, 0.8 * v_)))
                    m.barra(q[0].lerp(q[1], 0.5), q[3], 0.006, ("Liso", mul(c_, 0.7)), 0.002, seg=3)    # el cañón


def minotauro(m, a, C):
    """Minotauro de Lykaris: torso de hombre enorme y desnudo, cabeza de toro con cuernos, piernas de pelo con pezuñas,
    taparrabos de cuero con cinto de bronce, correas cruzadas, brazaletes y la labrys."""
    pelo_c = (0.3, 0.2, 0.13); C["piel"] = (0.55, 0.38, 0.27)
    calzas(m, ("Pelaje", pelo_c)); pies(m, ("Liso", (0.12, 0.1, 0.09)), alto=0.04)
    falda(m, cuero((0.32, 0.2, 0.11)), abajo=0.74, arriba=0.99, vuelo=0.03)
    cinturon(m, cuero((0.24, 0.15, 0.08)), 0.98, 0.07, BRONCE)
    for lr in "lr":
        miembro(m, "lowerarm_" + lr, BRONCE, 0.016, 0.55, 0.85)
        miembro(m, "upperarm_" + lr, BRONCE, 0.016, 0.3, 0.38)
    for s_ in (-1, 1):
        correa_pecho(m, s_ * 0.15, 1.42, -s_ * 0.12, 1.02, cuero((0.3, 0.2, 0.12)), g=0.03)
    cabeza_toro(m, pelo_c)
    garras(m, "l", (0.2, 0.17, 0.15), 0.02); garras(m, "r", (0.2, 0.17, 0.15), 0.02)
    labrys(a)


def ciclope(m, a, C):
    """Cíclope, como Korgath: gigante calvo y barrigón, un solo ojo enorme bajo una ceja única, nariz ancha, taparrabos de
    piel, cuerdas y un garrote de tronco con clavos."""
    C["piel"] = hx("#b38f6e")
    pies(m, cuero((0.35, 0.24, 0.14)), alto=0.03)
    falda(m, ("Pelaje", (0.42, 0.32, 0.2)), abajo=0.72, arriba=1.0, vuelo=0.05)
    cinturon(m, ("Paja", (0.62, 0.52, 0.34)), 0.99, 0.04)
    vendas(m, cuero((0.45, 0.35, 0.25)), 0.25)
    barba(m, (0.24, 0.16, 0.1), larga=0.04)
    oz, oy = CARA.ojo_z, CARA.ojo_y
    # el ojo, sobre la raíz de la nariz y hundido en su cuenca (2026-12-07: con la cara nueva, a 3 cm por delante de los
    # ojos sobresalía como un bulto pegado)
    e = Vector((0, oy - 0.012, oz + 0.018))
    pl = piel_(C["piel"])
    # (2ª vuelta: la ceja y los párpados eran bultos sueltos, como salchichas apiladas; ahora una sola masa que tapa la
    # frente baja y las cuencas, con el hueco almendrado del ojo abierto en ella y la ceja y el párpado fundidos encima)
    with m.hueso("head", "rigido", cubre=True):
        A = Escultor()
        # (4ª vuelta, 2026-12-08: con rollos añadidos, ceja y párpado parecían salchichas pegadas sobre la cara. Ahora una sola
        # masa ancha de hueso de la frente, centrada hacia dentro para que sus bordes se fundan con la piel en ángulo suave,
        # y la cuenca TALLADA en ella: el borde de arriba del hueco es la ceja, que cuelga sobre el ojo)
        A.elipsoide(Vector((0, oy + 0.001, oz - 0.002)), (0.064, 0.022, 0.026))            # tapa las cuencas de los dos ojos
        A.elipsoide(e + Vector((0, 0.03, 0.021)), (0.07, 0.05, 0.054))                     # el hueso de la frente y la órbita
        A.elipsoide(e + Vector((0, 0.022, -0.03)), (0.054, 0.04, 0.028))                   # el pómulo bajo el ojo
        A.hueco(e + Vector((0, -0.026, 0.0)), (0.034, 0.03, 0.025))                        # la cuenca, almendrada
        esculpir(m, A, lambda p: pl, voxel=0.0028, tris=6000, suave=12)
    with m.hueso("head", "rigido", cubre=False):
        R = 0.03; ce = e + Vector((0, 0.006, 0))
        m.esfera(ce.x, ce.y, ce.z, R, ("Liso", (0.94, 0.9, 0.84)), 18, 12)
        f_ = ce + Vector((0, -R + 0.0035, 0))           # el iris y la pupila, discos sobre la cara del globo (antes el iris
        with m.en(f_.x, f_.y, f_.z, rx=90):             # se aplastaba en vertical y parecía una yema)
            m.esfera(0, 0, 0, 0.0165, ("Liso", (0.55, 0.36, 0.1)), 16, 6, sz=0.28)
            m.esfera(0, 0, 0.0016, 0.0075, ("Liso", (0.03, 0.02, 0.02)), 12, 5, sz=0.42)
        for k in range(4):        # venas en el blanco del ojo
            a_ = math.radians(15 + 50 * k) if k < 2 else math.radians(115 + 50 * (k - 2))
            p0 = ce + Vector((math.cos(a_) * 0.028, 0, math.sin(a_) * 0.012)); p1 = ce + Vector((math.cos(a_) * 0.019, 0, math.sin(a_) * 0.009))
            for p in (p0, p1): p.y = ce.y - math.sqrt(max(0.0, R * R - (p - ce).x ** 2 - (p - ce).z ** 2)) - 0.0006
            m.barra(p0, p1, 0.0018, ("Liso", (0.7, 0.2, 0.15)), seg=3)
    garrote(a, 1.15, 0.1, clavos=("Metal", (0.4, 0.38, 0.36)))


def cabeza_troll(m, piel):
    """La cabeza del trol (2026-12-07), entera y tapando la humana (antes unas piezas pegadas encima de la cara de hombre: la
    ceja le tapaba los ojos y los colmillos le salían junto a la nariz). Frente baja con el arco de la ceja grueso, ojos
    pequeños y amarillos hundidos con sus párpados, narizota caída en porra con los ollares abiertos, quijada ancha
    adelantada (el labio de abajo por delante del de arriba) con dos colmillos que suben por fuera del labio, pómulos,
    carrillos, orejas largas en punta con su hueco y verrugas."""
    c = CC; pl = piel_(piel); oscuro = piel_(mul(piel, 0.62))
    oy, oz = CARA.ojo_y, CARA.ojo_z; by, bz = CARA.boca.y, CARA.boca.z; mz = CARA.menton.z
    A = Escultor()
    A.elipsoide(c + Vector((0, 0.012, 0.008)), (RC * EC[0] * 0.99, RC * EC[1] * 0.91, RC * 0.9))           # el cráneo (bajo el pelo)
    A.elipsoide(Vector((0, oy - 0.004, oz + 0.031)), (0.074, 0.022, 0.016), (-12, 0, 0))                    # el arco de la ceja
    A.elipsoide(Vector((0, oy + 0.01, oz + 0.05)), (0.07, 0.03, 0.03))                                      # la frente, baja
    nariz = Vector((0, by - 0.05, bz + 0.04))
    A.tubo([Vector((0, oy - 0.016, oz + 0.004)), Vector((0, oy - 0.03, oz - 0.025)), nariz + Vector((0, 0.008, 0.012))],
           [(0.013, 0.012), (0.017, 0.015), (0.021, 0.019)], seg=12)
    A.elipsoide(nariz, (0.029, 0.026, 0.024))                                                               # la porra
    A.elipsoide(Vector((0, by - 0.006, bz + 0.012)), (0.056, 0.034, 0.022))                                 # el labio de arriba
    A.elipsoide(Vector((0, by - 0.011, bz - 0.016)), (0.06, 0.038, 0.022))                                  # el de abajo, adelantado
    A.elipsoide(Vector((0, CARA.menton.y - 0.008, mz + 0.006)), (0.052, 0.036, 0.026))                      # la barbilla
    A.elipsoide(Vector((0, by + 0.045, bz - 0.006)), (0.088, 0.07, 0.052))                                  # la quijada ancha
    A.elipsoide(Vector((0, oy + 0.02, oz - 0.03)), (0.075, 0.045, 0.045))                                   # lo de en medio de la cara
    for s_ in (-1, 1):
        o = Vector((s_ * 0.031, oy, oz))
        A.elipsoide(Vector((s_ * 0.052, oy + 0.004, oz - 0.03)), (0.034, 0.03, 0.026))                      # el pómulo
        A.elipsoide(Vector((s_ * 0.06, by + 0.012, bz + 0.004)), (0.034, 0.034, 0.034))                     # el carrillo
        A.elipsoide(o + Vector((0, -0.005, 0.012)), (0.02, 0.014, 0.0075), (0, 0, s_ * 12))                 # el párpado de arriba
        A.elipsoide(o + Vector((0, -0.006, -0.0135)), (0.018, 0.012, 0.006), (0, 0, s_ * 12))               # el de abajo
        A.hueco(o + Vector((0, -0.012, 0)), (0.0165, 0.014, 0.0115), (0, 0, s_ * 12))                       # la cuenca
        A.hueco(nariz + Vector((s_ * 0.014, -0.012, -0.016)), (0.0075, 0.009, 0.008), (30, 0, s_ * 20))      # los ollares
        A.hueco(Vector((s_ * 0.05, by - 0.02, bz - 0.003)), (0.012, 0.02, 0.004), (0, 0, s_ * 30))          # la comisura
        A.tubo([c + Vector((s_ * 0.08, 0.0, -0.012)), c + Vector((s_ * 0.13, 0.03, 0.018)), c + Vector((s_ * 0.19, 0.06, 0.05))],
               [(0.012, 0.035), (0.01, 0.025), (0.004, 0.006)], lateral=(1, 0, 0), seg=10)                  # las orejas
        A.hueco(c + Vector((s_ * 0.095, 0.006, -0.014)), (0.008, 0.012, 0.016))
        for k in range(3):     # verrugas
            A.elipsoide(Vector((s_ * (0.036 + 0.012 * k), by + 0.004 - 0.004 * k, oz - 0.034 + 0.016 * k)), (0.0065, 0.0065, 0.0065))
    A.elipsoide(nariz + Vector((0.016, -0.018, 0.012)), (0.006, 0.006, 0.006))
    A.hueco(Vector((0, by - 0.045, bz - 0.003)), (0.048, 0.026, 0.0035))                                      # la boca
    def mat(p):
        for s_ in (-1, 1):
            if (p - (nariz + Vector((s_ * 0.014, -0.012, -0.016)))).length < 0.011: return ("Liso", (0.08, 0.05, 0.04))
        if abs(p.z - (bz - 0.003)) < 0.0045 and abs(p.x) < 0.05 and p.y > by - 0.06: return ("Liso", (0.12, 0.05, 0.05))
        if abs(p.z - (bz - 0.003)) < 0.009 and abs(p.x) < 0.055 and p.y < by: return oscuro                    # los labios
        return pl
    with m.hueso("head", "rigido", cubre=True):
        esculpir(m, A, mat, voxel=0.003, tris=12000, suave=4)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            o = Vector((s_ * 0.031, oy, oz))
            m.esfera(o.x, o.y - 0.004, o.z, 0.0125, ("Liso", (0.8, 0.64, 0.2)), 12, 7)                    # ojo amarillo
            m.esfera(o.x + s_ * 0.001, o.y - 0.0155, o.z, 0.0048, ("Liso", (0.03, 0.02, 0.01)), 10, 6)      # pupila
            b0 = Vector((s_ * 0.03, by - 0.042, bz - 0.014)); b1 = Vector((s_ * 0.037, by - 0.052, bz + 0.028))
            m.barra(b0, b0.lerp(b1, 0.6), 0.016, ("Liso", (0.86, 0.82, 0.66)), 0.012, seg=7)                # los colmillos
            m.barra(b0.lerp(b1, 0.6), b1, 0.012, ("Liso", (0.9, 0.87, 0.74)), 0.002, seg=7)


def troll(m, a, C):
    """Trol de los bosques de Nordmark: piel verde gris con matas de musgo, narizota, orejas largas, colmillos, pelo de greñas,
    taparrabos de piel, collar de huesos y garrote con una piedra atada."""
    C["piel"] = hx("#7d8f5c"); pelo_c = (0.22, 0.24, 0.16)
    pies(m, ("Liso", (0.3, 0.32, 0.22)), alto=0.02)
    falda(m, ("Pelaje", (0.36, 0.3, 0.22)), abajo=0.7, arriba=1.0, vuelo=0.08)
    cinturon(m, cuero((0.25, 0.18, 0.1)), 0.99, 0.05)
    pelo(m, pelo_c, largo=0.25)
    cabeza_troll(m, C["piel"])
    with m.hueso("spine_03", "rigido", cubre=False), m.ajuste():     # matas de musgo en los hombros
        rr = m.rng
        for lr in "lr":
            h0 = hombro_nuevo(lr, 0.035)
            for k in range(6):
                m.volumen(h0.x * rr.uniform(0.6, 1.05), h0.y + rr.uniform(-0.04, 0.05), h0.z + rr.uniform(-0.02, 0.012), 0.035, 0.03, 0.016,
                          ("Pelaje", mul((0.3, 0.4, 0.17), rr.uniform(0.8, 1.15))), 8, 5, 0.3, True)
        c = H["neck_01"]
        for k in range(9):    # collar de huesos
            ang = math.radians(-140 + 280 * k / 8)
            p0 = c + Vector((math.sin(ang) * 0.1, -math.cos(ang) * 0.085, -0.03 - 0.05 * max(0.0, math.cos(ang))))
            m.barra(p0, p0 + Vector((0, -0.012, -0.06)), 0.016, ("Liso", (0.88, 0.84, 0.72)), 0.008, seg=5)
    garras(m, "l", (0.4, 0.38, 0.3)); garras(m, "r", (0.4, 0.38, 0.3))
    garrote(a, 1.05, 0.09, piedra=("Roca", (0.5, 0.5, 0.48)))


def jotunn(m, a, C):
    """Jötunn, gigante de hielo: piel azul pálida, melena y barba blancas en trenzas, capa de oso blanco, cota de escamas
    escarchada, púas de hielo en los hombros, una corona de carámbanos y una gran hacha de hielo."""
    C["piel"] = hx("#a9bfd0"); blanco = (0.9, 0.92, 0.95); hielo = ("Liso", (0.7, 0.88, 0.98))
    pies(m, ("Pelaje", (0.82, 0.82, 0.8)), alto=0.08); calzas(m, tela((0.36, 0.4, 0.46)))
    escamas(m, (0.6, 0.7, 0.8), abajo=0.66, mangas=0.4)
    cinturon(m, cuero((0.3, 0.26, 0.24)), 0.99, 0.06, ("Metal", (0.8, 0.85, 0.9)))
    capa(m, ("Pelaje", blanco), largo=0.85, ancho=0.22, hombros=True)
    pelo(m, blanco, largo=0.3); barba(m, blanco, larga=0.22, trenzas=True); cejas(m, blanco)
    with m.hueso("spine_03", "rigido", cubre=False), m.ajuste():
        for s_, lr in ((1, "l"), (-1, "r")):
            rr = m.rng; h0 = hombro_nuevo(lr, 0.03)
            if (h0.x > 0) != (s_ > 0): s_ = -s_
            for k in range(7):
                b = Vector((h0.x * rr.uniform(0.7, 1.08), h0.y + rr.uniform(-0.04, 0.05), h0.z + rr.uniform(-0.01, 0.015)))
                d = Vector((s_ * rr.uniform(0.15, 0.55), rr.uniform(0.0, 0.3), 1.0)).normalized()
                L = rr.uniform(0.07, 0.15); g_ = rr.uniform(0.035, 0.05)
                m.barra(b - d * 0.02, b + d * L * 0.75, g_, hielo, g_ * 0.95, seg=6)
                m.barra(b + d * L * 0.75, b + d * L, g_ * 0.95, hielo, 0.003, seg=6)
    with m.hueso("head", "rigido", cubre=False):
        for k in range(7):                  # corona de carámbanos
            ang = math.radians(-75 + 25 * k)
            b = CC + Vector((math.sin(ang) * RC * EC[0] * 0.98, -math.cos(ang) * RC * EC[1] * 0.85, RC * 0.6))
            L = 0.09 + 0.05 * (k == 3) + 0.02 * (k in (2, 4))
            m.barra(b, b + Vector((math.sin(ang) * 0.02, -math.cos(ang) * 0.015, L)), 0.022, hielo, 0.003, seg=6)
        for o, r in OJOS:
            m.esfera(o.x, o.y - r * 0.2, o.z, r * 0.9, ("Brillo", (0.6, 0.85, 1.0)), 10, 6)
    hacha(a, 1.05, 0.34, grande=True, hoja=hielo, madera=("Madera", (0.5, 0.52, 0.55)))


def lobo_comun(m, a, C, pelo_c, vientre, armado):
    piel_pelo(m, pelo_c)
    pies(m, ("Pelaje", mul(pelo_c, 0.85)), alto=0.05)
    gorguera(m, pelo_c)
    cola_peluda(m, pelo_c)
    cabeza_lobo(m, pelo_c, vientre)
    garras(m, "l", (0.86, 0.82, 0.72), 0.045); garras(m, "r", (0.86, 0.82, 0.72), 0.045)
    if armado:
        falda(m, ("Malla", (0.56, 0.57, 0.6)), abajo=0.76, arriba=0.98, vuelo=0.04)
        cinturon(m, cuero((0.28, 0.18, 0.1)), 0.98, 0.06, ("Metal", (0.6, 0.6, 0.62)))
        for lr in "lr": miembro(m, "lowerarm_" + lr, cuero((0.3, 0.2, 0.12)), 0.03, 0.45, 0.85)
    else:
        falda(m, tela((0.3, 0.36, 0.22)), abajo=0.78, arriba=0.98, vuelo=0.06)
        cinturon(m, cuero((0.3, 0.2, 0.1)), 0.98, 0.05)


def faoladh(m, a, C):
    """Faoladh, cambiante de la estirpe de Alrik: lobo pardo oscuro en pie, con los jirones de un kilt y garras."""
    C["piel"] = (0.3, 0.26, 0.22)
    lobo_comun(m, a, C, hx("#4a4038"), (0.62, 0.56, 0.48), False)


def wulfen(m, a, C):
    """Wulfen, guerrero-lobo de Nordmark: lobo gris en pie con faldón de malla, cinto y brazales."""
    C["piel"] = (0.35, 0.34, 0.33)
    lobo_comun(m, a, C, hx("#6a6660"), (0.82, 0.8, 0.76), True)


def valkiria(m, a, C):
    """Valquiria del reino de Sigrid: cota de malla y faldón, casco con alas, trenza rubia, capa azul, escudo redondo,
    lanza y dos grandes alas blancas a la espalda."""
    cuerpo(m, None)        # los globos de los ojos (no los llevaba: se veían las cuencas negras)
    oro_c = hx("#e3c77b")
    pies(m, cuero((0.4, 0.28, 0.16)), alto=0.2); calzas(m, tela((0.3, 0.34, 0.42)))
    malla_larga(m, (0.72, 0.74, 0.78), abajo=0.68, mangas=0.5)
    cinturon(m, cuero((0.35, 0.22, 0.12)), 0.98, 0.05, ORO)
    capa(m, tela((0.32, 0.42, 0.62)), largo=0.7)
    pelo(m, oro_c, largo=0.35, coleta=True); cejas(m, mul(oro_c, 0.8))
    casco_conico(m, metal((0.8, 0.82, 0.86)), ORO, nasal=False, alza=0.022)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            quads = []
            for k in range(6):
                b = CC + Vector((s_ * RC * EC[0] * 1.12, 0.012 * k - 0.02, RC * 0.3 + 0.022 * k))
                d = Vector((s_ * 0.3, 0.45, 0.9 - 0.12 * k)).normalized()
                lado_ = Vector((0, 0.012, 0.0))
                tip = b + d * (0.1 + 0.025 * k)
                quads.append([b - lado_, b + lado_, tip + lado_ * 0.6, tip + d * 0.01, tip - lado_ * 0.6])
            lamina2c(m, quads, ("Liso", (0.95, 0.95, 0.93)))
    escudo_redondo(m, 0.3, tela((0.32, 0.42, 0.62)), ("Metal", (0.7, 0.72, 0.75)), ORO, gajos=tela((0.9, 0.88, 0.82)))
    alas_plumas(m, (0.95, 0.95, 0.93), (0.72, 0.75, 0.8), 0.95, 0.5)
    lanza(a, 2.1, 0.5)


def ifrit(m, a, C):
    """Ifrit de Ashmar: espíritu de fuego musculoso, piel roja encendida, cuernos hacia atrás, ojos que arden, llamas por pelo,
    el collar ancho y los brazaletes de oro, y de cintura para abajo un torbellino de humo que acaba en fuego."""
    C["piel"] = hx("#c8502a")
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            pts = [CC + Vector((s_ * x, y, z)) for x, y, z in ((0.06, -0.03, 0.08), (0.09, 0.02, 0.14), (0.1, 0.1, 0.18), (0.09, 0.19, 0.17))]
            cuerno(m, pts, 0.04, ("Liso", (0.16, 0.1, 0.08)))
        for o, r in OJOS:
            m.esfera(o.x, o.y, o.z, r * 1.05, ("Brillo", (1.0, 0.85, 0.3)), 10, 6)
        rr = m.rng
        for k in range(13):     # llamas por pelo: lenguas que suben y se van hacia atrás
            ang = math.radians(-80 + 160 * k / 12)
            b = CC + Vector((math.sin(ang) * RC * 0.7, 0.02 + 0.05 * abs(math.cos(ang)), RC * 0.8))
            L = rr.uniform(0.12, 0.22)
            pts = [b, b + Vector((0, 0.03, L * 0.45)), b + Vector((0, 0.08, L * 0.8)), b + Vector((0, 0.14, L))]
            for i in range(3):
                m.barra(pts[i], pts[i + 1], 0.05 * (1 - 0.3 * i), ("Fuego", (1.0, 0.5 + 0.12 * i, 0.12 + 0.05 * i)), 0.05 * (1 - 0.3 * (i + 1)), seg=6)
    collar_ancho(m, (0.9, 0.55, 0.15), (0.6, 0.12, 0.08))
    for lr in "lr":
        miembro(m, "lowerarm_" + lr, ORO, 0.016, 0.7, 0.9)
        miembro(m, "upperarm_" + lr, ORO, 0.014, 0.3, 0.36)
    falda(m, ("Tela", (0.5, 0.1, 0.08)), abajo=0.84, arriba=1.0, vuelo=0.04)
    cinturon(m, ORO, 0.99, 0.07, ("Liso", (0.75, 0.1, 0.08)))
    # el torbellino: de las caderas a una punta, girando, de humo oscuro a fuego vivo
    pts = []
    for i in range(9):
        t = i / 8
        pts.append(Vector((0.1 * t * math.sin(2.4 * math.pi * t), YT + 0.04 + 0.12 * t * math.cos(2.4 * math.pi * t), 1.0 - 0.78 * t)))
    rad = [(0.2 * (1 - t) ** 0.8 + 0.015, 0.17 * (1 - t) ** 0.8 + 0.015) for t in [i / 8 for i in range(9)]]
    A = Escultor()
    A.tubo(pts, rad, seg=18)
    for i in range(1, 8):      # los bucles del humo
        t = i / 8; ang = 2.4 * math.pi * t + 1.5
        A.elipsoide(pts[i] + Vector((math.cos(ang) * rad[i][0] * 0.75, math.sin(ang) * rad[i][1] * 0.75, 0.02)), (rad[i][0] * 0.55, rad[i][1] * 0.55, 0.06))
    def humo(p):
        t = max(0.0, min(1.0, (1.0 - p.z) / 0.78))
        if t > 0.72: return ("Fuego", (1.0, 0.55 + 0.3 * (t - 0.72), 0.15))
        return ("Liso", mez((0.32, 0.1, 0.07), (0.85, 0.3, 0.08), t ** 1.6))
    with m.hueso("pelvis", "falda", cubre=False):
        esculpir(m, A, humo, voxel=0.007, tris=3500, suave=6)
        rr = m.rng
        for k in range(16):     # lenguas de fuego que se escapan del torbellino
            i = rr.randrange(2, 9); t = i / 8
            ang = rr.uniform(0, 2 * math.pi)
            b = pts[i] + Vector((math.cos(ang) * rad[i][0] * 0.9, math.sin(ang) * rad[i][1] * 0.9, 0))
            d = Vector((math.cos(ang) * 0.5, math.sin(ang) * 0.5 + 0.3, 0.7)).normalized()
            m.barra(b, b + d * rr.uniform(0.08, 0.18), 0.05 * (0.5 + 0.5 * (1 - t)), ("Fuego", (1.0, rr.uniform(0.45, 0.75), 0.15)), 0.004, seg=6)
    garras(m, "l", (0.15, 0.1, 0.08)); garras(m, "r", (0.15, 0.1, 0.08))


def sirena(m, a, C):
    """Sirena, hermana de Telxía: melena larga verdemar con perlas, conchas en el pecho, collar de perlas, y de la cintura
    abajo una cola de pez de escamas que se estrecha, se curva hacia atrás y acaba en una aleta en abanico."""
    cuerpo(m, None)        # los globos de los ojos (no los llevaba: se veían las cuencas negras)
    pelo_c = (0.42, 0.56, 0.5); cola = hx("#4f9a9c")
    C["piel"] = (0.86, 0.74, 0.66)
    pelo(m, pelo_c, largo=0.5); cejas(m, mul(pelo_c, 0.6))
    # las conchas (2026-12-07): sobre el pecho de verdad (el punto más adelantado de cada lado), la cúpula hacia fuera y las
    # costillas de vieira por encima, abriéndose desde la charnela de abajo. Antes iban altas y del revés (se veía el hueco).
    with m.hueso("spine_03", "rigido", cubre=True):
        for s_ in (-1, 1):
            cand = [p for p in CARA.pecho if 0.03 < s_ * p.x < 0.15 and Z(1.12) < p.z < Z(1.4)]
            ap = min(cand, key=lambda p: p.y) if cand else Vector((s_ * 0.09, YT - 0.125, Z(1.27)))
            r = 0.072; sz = 0.6
            with m.en(ap.x, ap.y + 0.028, ap.z - 0.004, rot=s_ * 12, rx=100):
                m.esfera(0, 0, 0, r, ("Liso", (0.93, 0.84, 0.8)), 16, 7, sz=sz, media=True)
                for k in range(7):
                    ang = math.radians(-66 + 22 * k)
                    h = Vector((0, -0.92 * r, 0)); e = Vector((math.sin(ang) * r * 0.98, math.cos(ang) * r * 0.98, 0))
                    pts = []
                    for j in range(7):
                        q = h.lerp(e, j / 6); rho = q.length
                        q.z = r * sz * math.sqrt(max(0.0, 1 - (rho / r) ** 2)) + 0.002
                        pts.append(q)
                    for p0, p1 in zip(pts, pts[1:]):
                        m.barra(p0, p1, 0.0075, ("Liso", (0.84, 0.68, 0.64)), seg=5)
                m.esfera(0, -0.9 * r, 0.004, 0.016, ("Liso", (0.86, 0.72, 0.66)), 10, 5, sz=0.55)       # la charnela
    with m.hueso("spine_03", "rigido", cubre=False):
        for k in range(15):
            ang = math.radians(-120 + 240 * k / 14)
            m.esfera(math.sin(ang) * 0.11, YT - math.cos(ang) * 0.1 + 0.015, 1.425 - 0.04 * math.cos(ang), 0.011, ("Liso", (0.95, 0.93, 0.9)), 8, 5)
    cen = lambda zv: (frente(0, zv) + espalda(0, zv)) / 2
    # el arranque de la cola envuelve las caderas y las nalgas (por detrás asomaban por encima de las escamas): el fondo de
    # cada altura se mide en el cuerpo, con margen, y el centro se corre hacia donde abulta
    def seccion(zv, rx, holg=0.03):
        f_, e_ = frente(0, zv), espalda(0, zv)
        return (f_ + e_) / 2 + Vector((0, 0.012, 0)), (rx, max(0.11, (e_.y - f_.y) / 2 + holg))
    (c1, r1), (cm, rm), (c0, r0) = seccion(1.03, 0.17), seccion(0.93, 0.175), seccion(0.86, 0.165)
    pts = [c1, cm, c0] + [Vector((0, c0.y + dy, c0.z * k)) for dy, k in ((0.0, 0.72), (0.03, 0.49), (0.08, 0.28), (0.16, 0.14), (0.26, 0.09))]
    rad = [r1, rm, r0, (0.12, 0.1), (0.085, 0.075), (0.06, 0.05), (0.04, 0.034), (0.022, 0.02)]
    A = Escultor(); A.tubo(pts, rad, seg=18)
    def esc(p):
        t = max(0.0, min(1.0, (c1.z - p.z) / max(0.3, c1.z - 0.08)))
        if p.y < c0.y - 0.06 and p.z < c0.z: return ("Escamas", mez(cola, (0.86, 0.9, 0.82), 0.45))     # el vientre, más claro
        return ("Escamas", mez(cola, mul(cola, 0.62), t))
    with m.hueso("pelvis", "falda", cubre=True), m.ajuste():
        esculpir(m, A, esc, voxel=0.006, tris=3800, suave=5)
        for s_ in (-1, 1):          # aletas pequeñas en las caderas
            b = Vector((s_ * 0.15, c0.y + 0.03, c0.z))
            lamina2c(m, [[b, b + Vector((s_ * 0.05, 0.06, -0.05)), b + Vector((s_ * 0.07, 0.1, -0.16)), b + Vector((s_ * 0.01, 0.04, -0.12))]],
                     ("Escamas", mez(cola, (0.9, 0.92, 0.85), 0.35)))
        b = pts[-1]; quads = []
        for k in range(10):
            a0 = math.radians(-80 + 160 * k / 10); a1 = math.radians(-80 + 160 * (k + 1) / 10)
            r0 = 0.3 - 0.07 * math.cos(math.radians(-80 + 160 * (k + 0.5) / 10) * 2.2)
            d0 = Vector((math.sin(a0), math.cos(a0) * 0.8, -0.12)).normalized(); d1 = Vector((math.sin(a1), math.cos(a1) * 0.8, -0.12)).normalized()
            dm = (d0 + d1).normalized()
            quads.append([b, b + d0 * r0, b + dm * (r0 - 0.035), b + d1 * r0])
        lamina2c(m, quads, ("Escamas", mez(cola, (0.85, 0.92, 0.88), 0.4)))

def centauro(m, a, C):
    """Centauro del pueblo de Theron (Avalorn): el torso de hombre que sale del cuerpo de caballo (Monturas/centauro): sin
    piernas, con un faldón de piel del color del caballo que tapa la unión, torques de oro, tahalí de cuero con el carcaj,
    brazaletes, pintura de glasto en los brazos y el pelo largo trenzado (el arco largo lo pone el juego)."""
    cuerpo(m, None)        # los globos de los ojos (no los llevaba: se veían las cuencas negras)
    pel = (0.44, 0.26, 0.13); C["piel"] = (0.8, 0.62, 0.5)
    falda(m, ("Pelaje", pel), abajo=0.8, arriba=1.06, vuelo=0.07)
    cinturon(m, cuero((0.3, 0.2, 0.1)), 1.05, 0.04, ORO)
    correa_pecho(m, 0.15, 1.42, -0.13, 1.04, cuero((0.36, 0.22, 0.12)), g=0.026)
    carcaj(m, cuero((0.4, 0.26, 0.14)), ("Plumas", (0.86, 0.84, 0.8)))
    for lr in "lr":
        miembro(m, "upperarm_" + lr, ORO, 0.012, 0.28, 0.33)
        miembro(m, "lowerarm_" + lr, cuero((0.32, 0.2, 0.1)), 0.016, 0.62, 0.9)
        for k in range(3):
            miembro(m, "upperarm_" + lr, ("Piel", (0.25, 0.36, 0.62)), 0.002, 0.45 + 0.12 * k, 0.49 + 0.12 * k)
    with m.hueso("neck_01", "rigido", cubre=False):
        c = H["neck_01"]
        with m.en(c.x, c.y + 0.005, c.z + 0.01, rx=-14):
            m.torno(0, 0, [(0.066, -0.008), (0.074, 0.0), (0.066, 0.008), (0.06, 0.0), (0.066, -0.008)], ORO, 16, abajo=False, arco=(-60, 240))
    pelo(m, (0.3, 0.18, 0.09), largo=0.3, coleta=True); barba(m, (0.3, 0.18, 0.09), larga=0.1, trenzas=True); cejas(m, (0.26, 0.16, 0.08))

def torques(m, mat=None):
    with m.hueso("neck_01", "rigido", cubre=False):
        c = H["neck_01"]
        with m.en(c.x, c.y + 0.005, c.z + 0.01, rx=-14):
            m.torno(0, 0, [(0.066, -0.008), (0.074, 0.0), (0.066, 0.008), (0.06, 0.0), (0.066, -0.008)], mat or ORO, 16, abajo=False, arco=(-60, 240))


def puas_encaladas(m, col):
    """El pelo encalado de los guerreros del sur: mechones tiesos de cal, de la frente a la coronilla, echados hacia atrás
    y arriba como púas."""
    mat = ("Pelaje", col)
    with m.hueso("head", "rigido", cubre=False):
        for th, n, desde in ((0.3, 5, -0.8), (0.62, 7, -1.5), (0.95, 7, -1.9), (1.25, 4, -2.2)):
            for i in range(n):
                ph = desde + (-2 * desde) * (i + 0.5) / n
                d = Vector((math.sin(th) * math.sin(ph), -math.sin(th) * math.cos(ph), math.cos(th)))
                base = CC + Vector((d.x * RC * EC[0], d.y * RC * EC[1], d.z * RC)) * 0.98
                largo = 0.075 - 0.012 * abs(ph) + (0.01 if (i + n) % 2 else 0)
                atras = Vector((0, 1.0, 0.4)).normalized()
                tip = base + (d * 0.3 + atras * 1.0).normalized() * largo
                mid = base.lerp(tip, 0.45) + d * 0.012
                mechon(m, [base, mid, tip], 0.03, 0.012, mat, lambda p, b=base: (b - CC).normalized())


def carro(m, a, C):
    """Guerrero de carro de los clanes del sur (Avalorn): de pie en el carro, el torso al aire con pintura de glasto, el
    torques de oro, calzas a cuadros, capa a cuadros prendida al hombro, el pelo encalado y peinado hacia atrás, bigote
    largo, escudo oval alto y una lanza larga."""
    p = piel_(C["piel"])
    rojo, verde = hx(C["c2"]), hx(C["c1"])
    cuerpo(m, p, fornido=1.05); pies(m, cuero((0.36, 0.23, 0.13)), alto=0.14)
    calzas(m, tela(mul(rojo, 0.85)))
    for lr in "lr":
        for k in range(4):                                       # las listas de las calzas (por fuera de ellas: 0,008)
            miembro(m, "thigh_" + lr, tela(mul(verde, 0.8)), 0.012, 0.1 + 0.2 * k, 0.18 + 0.2 * k)
            miembro(m, "calf_" + lr, tela(mul(verde, 0.8)), 0.012, 0.08 + 0.22 * k, 0.16 + 0.22 * k)
            miembro(m, "thigh_" + lr, tela((0.86, 0.72, 0.3)), 0.013, 0.19 + 0.2 * k, 0.205 + 0.2 * k)
        for k in range(3):
            miembro(m, "upperarm_" + lr, ("Piel", (0.25, 0.36, 0.62)), 0.002, 0.4 + 0.13 * k, 0.45 + 0.13 * k)
            miembro(m, "lowerarm_" + lr, ("Piel", (0.25, 0.36, 0.62)), 0.002, 0.25 + 0.15 * k, 0.3 + 0.15 * k)
        miembro(m, "lowerarm_" + lr, ORO, 0.014, 0.72, 0.78)
    cinturon(m, cuero((0.3, 0.2, 0.1)), 0.97, 0.06, BRONCE)
    with m.hueso("spine_03", "columna"), m.ajuste():                # las espirales de glasto en el pecho
        for s in (-1, 1):
            c = frente(s * 0.09, 1.3, 0.003)
            pts = [c + Vector((s * 0.035 * math.cos(t) * (1 + t / 6), -0.002, 0.035 * math.sin(t) * (1 + t / 6))) for t in [k * 0.6 for k in range(12)]]
            for a_, b_ in zip(pts, pts[1:]): m.barra(a_, b_, 0.006, ("Piel", (0.25, 0.36, 0.62)), seg=4)
    capa(m, tela(mul(verde, 0.9)), largo=0.5, ancho=0.2, hombros=False)
    torques(m)
    pelo(m, (0.86, 0.8, 0.66), largo=0.05)
    puas_encaladas(m, (0.9, 0.87, 0.78))
    barba(m, (0.7, 0.5, 0.28), bigote=True); cejas(m, (0.55, 0.36, 0.18))
    escudo_redondo(m, 0.3, madera(mul(verde, 1.1)), BRONCE, BRONCE, gajos=tela(rojo), ovalado=1.6)
    lanza(a, 2.4, 0.6, punta=metal((0.6, 0.6, 0.62)))


def carroNekhar(m, a, C):
    """Arquero de carro de Nekhar: de pie en el carro, faldellín de lino con el delantal a rayas, coselete de escamas de
    bronce sobre el lino, collar ancho, el tocado azul de franjas, brazal de cuero en el brazo del arco y el carcaj (el
    arco lo pone el juego)."""
    p = piel_(C["piel"]); lino = tela(hx(C["c1"])); azul = tela(hx(C["c2"]))
    cuerpo(m, p); sandalias(m, p, cuero((0.5, 0.36, 0.2)))
    falda(m, lino, abajo=0.66, arriba=1.0, vuelo=0.05)
    with m.hueso("pelvis", "falda"):
        m.caja(0, YT - 0.16, 0.76, 0.12, 0.012, 0.24, azul, r=0.6)
        for k in range(4):
            m.caja(0, YT - 0.168, 0.66 + 0.05 * k, 0.12, 0.006, 0.012, ORO)
    with m.hueso("pelvis", "piel"): tronco(m, ("Escamas", (0.78, 0.58, 0.3)), 0.022, 1.0, 1.38, paso=0.04)
    cinturon(m, azul, 0.98, 0.05, ORO)
    collar_ancho(m, hx(C["c2"]), (0.85, 0.6, 0.25))
    nemes(m, hx(C["c2"]), (0.85, 0.66, 0.3))
    for lr in "lr":
        miembro(m, "upperarm_" + lr, ORO, 0.012, 0.3, 0.36)
    miembro(m, "lowerarm_l", cuero((0.45, 0.3, 0.16)), 0.014, 0.5, 0.92)
    cejas(m, (0.08, 0.06, 0.05))
    carcaj(m, cuero((0.62, 0.2, 0.12)), ("Plumas", (0.9, 0.88, 0.8)))

def loft_t(m, pts, radios, mat, seg=12, lateral=Vector((1, 0, 0))):
    """Un tubo cerrado por los puntos; en cada uno, una elipse (radio hacia «lateral», radio en el otro sentido)."""
    pts = [Vector(p) for p in pts]; aros = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        e1 = (lateral - t * lateral.dot(t)); e1 = e1.normalized() if e1.length > 1e-6 else t.orthogonal().normalized()
        e2 = t.cross(e1); r1, r2 = radios[i]
        aros.append([p + e1 * (math.cos(2 * math.pi * j / seg) * r1) + e2 * (math.sin(2 * math.pi * j / seg) * r2) for j in range(seg)])
    m.tubo(aros, mat, cerrar=(True, True))

def correa_pecho(m, x0, z0, x1, z1, mat, g=0.022, sep=0.012, n=9):
    """Una correa ceñida al pecho, de (x0, altura vieja z0) a (x1, z1): por la superficie del cuerpo nuevo (con W, una
    barra recta que saliera del torso se estiraba como una tabla)."""
    with m.hueso("spine_03", "columna"), m.ajuste():
        pts = [frente(x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n, sep) for k in range(n + 1)]
        for a_, b_ in zip(pts, pts[1:]):
            m.barra(a_, b_, g, mat, seg=4)


def hombro_nuevo(lr, alto=0.04):
    """Lo alto del hombro en el cuerpo nuevo (para poner cosas encima sin pasar por W)."""
    a = H["upperarm_" + lr]
    return Vector((a.x * 0.85, a.y, a.z + alto))


def jopesh(m, hoja=("Bronce", (0.78, 0.58, 0.3)), puno=("Cuero", (0.3, 0.18, 0.1))):
    """El jopesh de Nekhar: puño, un tramo recto y la hoja en hoz, de bronce, con el filo por fuera del gancho."""
    with en_mano(m):
        m.barra((0, 0, -0.1), (0, 0, 0.09), 0.034, puno, 0.03, seg=6)
        m.esfera(0, 0, -0.11, 0.026, hoja, 8, 5)
        m.barra((0, -0.03, 0.09), (0, 0.03, 0.09), 0.03, hoja, seg=4)
        pts = [Vector(q) for q in ((0, 0, 0.1), (0, 0, 0.26), (0, 0.03, 0.38), (0, 0.09, 0.47), (0, 0.17, 0.5), (0, 0.24, 0.47), (0, 0.28, 0.4))]
        rad = [(0.006, 0.014), (0.006, 0.016), (0.006, 0.026), (0.005, 0.032), (0.005, 0.032), (0.004, 0.026), (0.002, 0.008)]
        loft_t(m, pts, rad, hoja, seg=6, lateral=Vector((1, 0, 0)))


def escorpion(m, a, C):
    """Guardián escorpión de los túneles bajo el desierto (Nekhar): hombre de piel parda con placas de quitina ámbar y
    negra por el pecho, los hombros, los antebrazos y las espinillas; la cabeza cubierta por un caparazón con los ojillos
    negros del escorpión y quelíceros junto a la boca; la cola de escorpión que sale de la espalda y se arquea por encima
    de la cabeza con el aguijón listo; una pinza en la mano izquierda y un jopesh de bronce en la derecha."""
    C["piel"] = (0.52, 0.37, 0.25)
    qa, qn = (0.3, 0.16, 0.05), (0.06, 0.04, 0.03)
    quit = ("Liso", qa); quit_n = ("Liso", qn)
    pies(m, cuero((0.3, 0.2, 0.12)), alto=0.05)
    falda(m, tela((0.86, 0.82, 0.7)), abajo=0.72, arriba=0.99, vuelo=0.04)
    segmentata(m, quit, quit_n)
    cinturon(m, quit_n, 0.98, 0.06, ("Oro", (0.92, 0.74, 0.36)))
    for lr in "lr":
        for k in range(3):
            miembro(m, "lowerarm_" + lr, quit if k % 2 == 0 else quit_n, 0.018, 0.25 + 0.22 * k, 0.45 + 0.22 * k)
        greba(m, 1 if lr == "l" else -1, quit)
    # el caparazón de la cabeza, con los ojos del escorpión y los quelíceros
    oz, oy = CARA.ojo_z, CARA.ojo_y
    with m.hueso("head", "rigido", cubre=True):
        A = Escultor()
        A.elipsoide(CC + Vector((0, 0.01, 0.025)), (RC * EC[0] * 1.13, RC * EC[1] * 1.12, RC * 1.06))
        A.elipsoide(Vector((0, oy - 0.012, oz + 0.04)), (0.075, 0.035, 0.03))
        for k in range(3):
            A.elipsoide(CC + Vector((0, 0.03 + 0.05 * k, RC * 0.95 - 0.04 * k)), (0.03, 0.035, 0.03))
        def col(p):
            if p.z < oz + 0.01 and p.y < CC.y - RC * 0.4: return ("Piel", C["piel"])
            return quit if math.sin((p.y - CC.y) * 60) > -0.6 else quit_n
        esculpir(m, A, col, voxel=0.003, tris=2600, suave=4)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            m.esfera(s_ * 0.018, oy - 0.035, oz + 0.06, 0.012, ("Liso", (0.02, 0.02, 0.02)), 10, 6)
            for k in range(3):
                m.esfera(s_ * (0.055 + 0.008 * k), oy - 0.012 + 0.008 * k, oz + 0.035 - 0.006 * k, 0.006, ("Liso", (0.02, 0.02, 0.02)), 8, 4)
            b = Vector((s_ * 0.028, CARA.boca.y - 0.004, CARA.boca.z + 0.004))
            m.barra(b, b + Vector((s_ * 0.008, -0.02, -0.035)), 0.016, quit_n, 0.004, seg=5)
            m.barra(b + Vector((s_ * 0.008, -0.02, -0.035)), b + Vector((-s_ * 0.004, -0.024, -0.05)), 0.006, quit_n, 0.002, seg=4)
    # la cola: seis anillos que se arquean sobre la cabeza y el aguijón
    with m.hueso("pelvis", "rigido", cubre=False), m.ajuste():
        b0 = espalda(0, 1.0, -0.02)
        pts = [b0 + Vector((0, dy, dz)) for dy, dz in ((0.0, 0.0), (0.17, 0.06), (0.3, 0.24), (0.34, 0.48), (0.28, 0.72), (0.14, 0.9), (-0.04, 0.97))]
        for i in range(len(pts) - 1):
            a_, b_ = pts[i], pts[i + 1]
            r = 0.075 - 0.007 * i
            loft_t(m, [a_, a_.lerp(b_, 0.5), b_], [(r * 0.85, r * 0.75), (r, r * 0.9), (r * 0.82, r * 0.72)], quit if i % 2 == 0 else ("Liso", mul(qa, 1.15)), seg=12)
            loft_t(m, [a_.lerp(b_, 0.92), b_, b_.lerp(pts[min(i + 2, 6)], 0.08)], [(r * 0.88, r * 0.78), (r * 0.9, r * 0.8), (r * 0.86, r * 0.76)], quit_n, seg=12)
            m.barra(a_.lerp(b_, 0.5) + Vector((0, 0.01, 0)) + (b_ - a_).cross(Vector((1, 0, 0))).normalized() * r * 0.85,
                    a_.lerp(b_, 0.5) + (b_ - a_).cross(Vector((1, 0, 0))).normalized() * (r * 0.85 + 0.03), 0.02, quit_n, 0.003, seg=4)
        t0 = pts[-1]
        loft_t(m, [t0, t0 + Vector((0, -0.07, -0.01)), t0 + Vector((0, -0.12, -0.05))], [(0.05, 0.045), (0.065, 0.055), (0.035, 0.03)], ("Liso", (0.62, 0.42, 0.14)), seg=12)
        aguijon = [t0 + Vector((0, -0.12, -0.05)), t0 + Vector((0, -0.16, -0.1)), t0 + Vector((0, -0.165, -0.16)), t0 + Vector((0, -0.14, -0.2))]
        loft_t(m, aguijon, [(0.025, 0.025), (0.018, 0.018), (0.01, 0.01), (0.002, 0.002)], quit_n, seg=8)
    # la pinza de la mano izquierda
    with m.hueso("hand_l", "rigido", cubre=True):
        a_, b_ = H["hand_l"], TL["middle_03_l"] if "middle_03_l" in TL else TL["hand_l"]
        v = (b_ - a_).normalized(); L = (b_ - a_).length
        sd = v.cross(Vector((0, 1, 0))).normalized()
        loft_t(m, [a_ - v * 0.03, a_ + v * L * 0.35, a_ + v * L * 0.75, b_], [(0.055, 0.045), (0.085, 0.06), (0.08, 0.055), (0.05, 0.04)], quit, seg=12, lateral=sd)
        for t_, ln in ((1, 0.17), (-1, 0.14)):
            f0 = b_ + sd * t_ * 0.025
            pf = [f0, f0 + v * ln * 0.45 + sd * t_ * 0.035, f0 + v * ln * 0.85 + sd * t_ * 0.012, f0 + v * ln - sd * t_ * 0.02]
            loft_t(m, pf, [(0.035, 0.03), (0.03, 0.025), (0.02, 0.016), (0.003, 0.003)], quit_n if t_ > 0 else quit, seg=8, lateral=Vector((0, 1, 0)))
            for k in range(3):
                q = f0.lerp(pf[2], 0.3 + 0.25 * k)
                m.barra(q, q - sd * t_ * 0.022, 0.012, ("Liso", (0.75, 0.6, 0.35)), 0.002, seg=4)
    jopesh(a)

DISENOS = {f.__name__: f for f in (legionario, sagitario, medico, guerreroClan, arqueroLargo, lanceroReal, druida, hachero,
                                    jabalinero, huscarle, skald, berserker, inmortal, zapador, magoFuego, soldadoRio,
                                    arqueroDesierto, gladiador, sacerdote, halcon, arqueroCaballo, catafracto, elefante, jineteCamello,
                                    elefante_arquero, minotauro, ciclope, troll, jotunn, faoladh, wulfen, valkiria, ifrit, sirena, centauro, escorpion, carro, carroNekhar)}

# los héroes sin modelo del autor (tropas_heroes.py): con «--heroes id,id» se hacen ellos en vez de las tropas, con la cara
# de su retrato (Modelado/Heroes_retrato/<id>_cara.json y <id>_detalle.png, de retrato_cara.py y detalle_retrato.py)
HEROES_ARG = [x for x in (opcion("--heroes") or "").split(",") if x]
CARAS_RET = os.path.abspath(opcion("--caras-retrato", os.path.join(PROY, "Modelado", "Heroes_retrato")))
TRIS_H = int(opcion("--tris-heroe", "14000")); CABEZA_H = float(opcion("--cabeza-heroe", "2.6")); TAM_H = int(opcion("--textura-heroe", "4096"))
HCARA = {}
if HEROES_ARG:
    exec(open(os.path.join(AQUI, "tropas_heroes.py"), encoding="utf-8").read(), globals())
    for _h in HEROES_ARG:
        _r = os.path.join(CARAS_RET, _h + "_cara.json")
        if _h in CARA_POR_DEFECTO:      # cabeza de bestia: sin cara del retrato
            HCARA[_h] = {"macro": dict(CARA_POR_DEFECTO[_h], proportions=0.7, height=0.6, cupsize=0.5, firmness=0.5), "rasgos": {}}
        else:
            HCARA[_h] = json.load(open(_r, encoding="utf-8"))


# ───────────────────────── render de comprobación ─────────────────────────

BR = {}
def mat_render(i):
    if i in BR: return BR[i]
    nombre = next(k for k, v in MATERIALES.items() if v[0] == i)
    m = bpy.data.materials.new("R_" + nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    arch = [f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png") and not f.endswith("_n.png")]
    im = N("ShaderNodeTexImage"); im.image = bpy.data.images.load(os.path.join(TEX, arch[0])); im.image.alpha_mode = "CHANNEL_PACKED"
    uv = N("ShaderNodeUVMap"); uv.uv_map = "UV"; L(uv.outputs[0], im.inputs[0])
    at = N("ShaderNodeVertexColor"); at.layer_name = "Col"
    g = N("ShaderNodeGamma"); g.inputs[1].default_value = 2.2; L(at.outputs[0], g.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1
    L(im.outputs[0], mx.inputs[6]); L(g.outputs[0], mx.inputs[7])
    k = N("ShaderNodeMix"); k.data_type = "RGBA"; k.blend_type = "MULTIPLY"; k.inputs[0].default_value = 1
    mr = N("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.6 * 1.6; mr.inputs[4].default_value = 1.0 * 1.6; L(at.outputs[1], mr.inputs[0])
    L(mx.outputs[2], k.inputs[6]); L(mr.outputs[0], k.inputs[7]); L(k.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.75
    if nombre in ("Oro", "Metal", "Bronce", "Malla"): b.inputs["Metallic"].default_value = 0.6
    if nombre == "Fuego": b.inputs["Emission Color"].default_value = (1, 0.5, 0.1, 1); b.inputs["Emission Strength"].default_value = 3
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


def preparar_render():
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"; esc.cycles.samples = MUESTRAS; esc.cycles.use_denoising = True; esc.cycles.max_bounces = 3
    w = bpy.data.worlds.new("Cielo"); esc.world = w; w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.70, 0.82, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.7
    sd = bpy.data.lights.new("Sol", "SUN"); sd.energy = 3.4; sd.angle = math.radians(4)
    so = bpy.data.objects.new("Sol", sd); esc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    esc.view_settings.view_transform = "Standard"
    gm = bpy.data.meshes.new("Suelo"); gm.from_pydata([(-20, -20, 0), (20, -20, 0), (20, 20, 0), (-20, 20, 0)], [], [(0, 1, 2, 3)])
    mg = bpy.data.materials.new("Suelo"); mg.use_nodes = True
    mg.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.32, 0.3, 0.24, 1)
    gm.materials.append(mg); go = bpy.data.objects.new("Suelo", gm); esc.collection.objects.link(go)
    cd = bpy.data.cameras.new("Cam"); cd.type = "ORTHO"; cd.ortho_scale = 2.3
    cam = bpy.data.objects.new("Cam", cd); esc.collection.objects.link(cam); esc.camera = cam
    esc.render.resolution_x = 360; esc.render.resolution_y = 420
    return cam


def foto(cam, ruta, desde):
    d = Vector(desde).normalized()
    c = Vector((0, -0.1, 0.92))
    cam.location = c + d * 6
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


# ───────────────────────── a ello ─────────────────────────

# el cuerpo de cada tropa (MakeHuman): todos hombres jóvenes y fuertes; el aire de cada pueblo y la complexión de cada tropa
RAZA = {"imperio": {"asian": 0.15, "caucasian": 0.75, "african": 0.10}, "avalorn": {"asian": 0.05, "caucasian": 0.9, "african": 0.05},
        "nordmark": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}, "zahar": {"asian": 0.3, "caucasian": 0.55, "african": 0.15},
        "nekhar": {"asian": 0.05, "caucasian": 0.3, "african": 0.65}}
COMPLEXION = {"huscarle": {"muscle": 0.9, "weight": 0.6}, "berserker": {"muscle": 1.0, "weight": 0.55}, "gladiador": {"muscle": 0.95, "weight": 0.5},
              "legionario": {"muscle": 0.8}, "lanceroReal": {"muscle": 0.8, "height": 0.7}, "inmortal": {"muscle": 0.75, "height": 0.65},
              "druida": {"age": 0.82, "muscle": 0.4, "weight": 0.45}, "skald": {"age": 0.75, "muscle": 0.5}, "sacerdote": {"muscle": 0.45, "weight": 0.4},
              "medico": {"muscle": 0.45, "age": 0.62}, "magoFuego": {"muscle": 0.4, "age": 0.65}, "zapador": {"muscle": 0.8, "weight": 0.6},
              "minotauro": {"muscle": 1.0, "weight": 0.62, "proportions": 0.9}, "escorpion": {"muscle": 0.85, "weight": 0.45}, "ciclope": {"muscle": 0.75, "weight": 0.95, "age": 0.62},
              "troll": {"muscle": 0.8, "weight": 0.85, "proportions": 0.2}, "jotunn": {"muscle": 1.0, "weight": 0.6, "age": 0.6},
              "faoladh": {"muscle": 0.9, "weight": 0.4}, "wulfen": {"muscle": 0.95, "weight": 0.45}, "ifrit": {"muscle": 1.0, "weight": 0.45},
              "valkiria": {"gender": 0.0, "muscle": 0.6, "weight": 0.45, "cupsize": 0.45}, "sirena": {"gender": 0.0, "muscle": 0.35, "weight": 0.4, "cupsize": 0.55},
              "centauro": {"muscle": 0.95, "weight": 0.5, "proportions": 0.9}}


# el color de los ojos de cada pueblo (dos por pueblo, alternos): una propuesta
IRIS = {"imperio": [(0.30, 0.18, 0.09), (0.36, 0.26, 0.13)], "avalorn": [(0.26, 0.36, 0.2), (0.36, 0.28, 0.14)],
        "nordmark": [(0.28, 0.42, 0.56), (0.42, 0.48, 0.52)], "zahar": [(0.22, 0.13, 0.07), (0.3, 0.2, 0.1)],
        "nekhar": [(0.17, 0.1, 0.05), (0.24, 0.15, 0.08)]}
# el hilo de los ribetes bordados de cada pueblo (propuesta)
RIBETE = {"imperio": (0.86, 0.66, 0.3), "avalorn": (0.78, 0.68, 0.36), "nordmark": (0.72, 0.2, 0.14), "zahar": (0.9, 0.72, 0.32),
          "nekhar": (0.2, 0.42, 0.66)}
EMBLEMA = {"imperio": "ave", "avalorn": "nueve", "nordmark": "hachas", "zahar": "llama", "nekhar": "disco"}
MUESTRAS_HORNO = int(opcion("--muestras-horno", "12"))


def macro_de(tid, civ, mujer=False):
    m = {"gender": 1.0, "age": 0.5, "muscle": 0.7, "weight": 0.5, "proportions": 0.7, "height": 0.55, "cupsize": 0.5, "firmness": 0.5,
         "race": dict(RAZA.get(civ, RAZA["imperio"]))}
    m.update(COMPLEXION.get(tid, {}))
    if mujer:      # guerreras: delgadas y fuertes; la edad y la estatura de la tropa, algo más bajas
        m.update({"gender": 0.0, "muscle": min(0.62, m["muscle"]), "weight": min(0.45, m["weight"]), "cupsize": 0.42, "firmness": 0.7,
                  "height": m["height"] - 0.05, "proportions": 0.75})
    return m


# ── las caras: cada tropa tiene sus rasgos (nariz, boca, mentón, pómulos, ojos, cejas) y varias variantes que el juego mezcla
#    al azar en cada soldado (formas Cara_1…Cara_n del FBX): así no hay dos iguales. Todo dentro de la cara: el cráneo no
#    cambia, para que cascos y capuchas sigan encajando.
EJES_CARA = [   # (target que aumenta, target que disminuye, cuánto)
    ("nose-scale-horiz-incr", "nose-scale-horiz-decr", 0.7), ("nose-scale-vert-incr", "nose-scale-vert-decr", 0.6),
    ("nose-hump-incr", "nose-hump-decr", 0.9), ("nose-point-width-incr", "nose-point-width-decr", 0.7),
    ("nose-curve-convex", "nose-curve-concave", 0.7), ("nose-flaring-incr", "nose-flaring-decr", 0.6),
    ("nose-greek-incr", "nose-greek-decr", 0.5), ("nose-point-up", "nose-point-down", 0.5),
    ("mouth-scale-horiz-incr", "mouth-scale-horiz-decr", 0.5), ("mouth-lowerlip-volume-incr", "mouth-lowerlip-volume-decr", 0.7),
    ("mouth-upperlip-volume-incr", "mouth-upperlip-volume-decr", 0.6), ("mouth-angles-up", "mouth-angles-down", 0.35),
    ("chin-prominent-incr", "chin-prominent-decr", 0.6), ("chin-width-incr", "chin-width-decr", 0.5), ("chin-cleft-incr", None, 0.6),
    ("chin-bones-incr", "chin-bones-decr", 0.5), ("chin-height-incr", "chin-height-decr", 0.35),
    ("@cheek-bones-incr", "@cheek-bones-decr", 0.7), ("@cheek-volume-incr", "@cheek-volume-decr", 0.6),
    ("@eye-scale-incr", "@eye-scale-decr", 0.35), ("@eye-corner2-up", "@eye-corner2-down", 0.45), ("@eye-height2-incr", "@eye-height2-decr", 0.4),
    ("@eye-bag-incr", None, 0.6), ("@eye-eyefold-down", "@eye-eyefold-up", 0.5),
    ("eyebrows-angle-up", "eyebrows-angle-down", 0.6), ("eyebrows-trans-down", "eyebrows-trans-up", 0.35),
    # la forma de la cara (la quijada y los carrillos; el cráneo, que va bajo el casco, casi no cambia)
    ("head-fat-incr", "head-fat-decr", 0.4), ("head-square", None, 0.45), ("head-round", None, 0.35),
    ("head-oval", None, 0.45), ("head-triangular", None, 0.35), ("head-age-incr", "head-age-decr", 0.4),
]
N_CARAS = int(opcion("--caras", "5"))
CABEZA = float(opcion("--cabeza", "1.0"))          # cuánto se protege la cabeza al reducir triángulos (0 = como antes)
SIN_RASGOS = "--sin-rasgos" in argv


def rasgos_azar(rng, fuerza=1.0, ejes=10, forma=True):
    """Una cara al azar: unos cuantos ejes de EJES_CARA, simétricos (los @ van a los dos lados). Sin «forma», no toca la forma
    de la cabeza (la cara de base: si sale rellena, todas las variantes lo son)."""
    r = {}
    # la cara de base tampoco engorda los carrillos (si sale mofletuda, todas las variantes lo son)
    lista = EJES_CARA if forma else [e for e in EJES_CARA if not e[0].startswith("head-") and "cheek-volume" not in e[0]]
    for inc, dec, k in rng.sample(lista, ejes):
        v = rng.uniform(-1, 1) * k * fuerza
        nom = inc if v >= 0 or dec is None else dec
        v = abs(v)
        if "lip-volume-incr" in nom: v = min(v, 0.35)      # más, y salían morros (la druida parecía soplar)
        for lado_ in (("l-", "r-") if nom.startswith("@") else ("",)):
            r[(lado_ + nom[1:]) if nom.startswith("@") else nom] = v
    return r


def formas_de_cara(ob, caras, n_var):
    """Pone en la malla del cuerpo las formas Cara_1…Cara_n: cada vértice (piel, barba, cejas, ojos, la carrillera del casco…)
    se mueve como el punto más cercano del cuerpo entero de MakeHuman en esa variante, del todo si está a menos de 1,2 cm y
    nada a más de 3,5 (así la barba sigue al mentón y el casco no se deforma)."""
    if not caras: return 0
    pos, tris_, dels = caras
    bvh = BVHTree.FromPolygons(pos, tris_)
    me = ob.data
    ob.shape_key_add(name="Basis", from_mix=False)
    movidos = 0
    for k, dl in enumerate(dels[:n_var]):
        sk = ob.shape_key_add(name="Cara_%d" % (k + 1), from_mix=False)
        sk.value = 0.0      # (2026-12-08: salían al 1,0; las cinco sumadas hinchaban la cara en los renders y en el FBX)
        for v in me.vertices:
            hit = bvh.find_nearest(v.co, 0.035)
            if hit[0] is None: continue
            loc, nrm, fi, dist = hit
            f = tris_[fi]
            # el desplazamiento del punto: media de los de su cara, pesados por cercanía
            ws = [1.0 / max(1e-5, (loc - pos[i]).length) for i in f]
            d = sum((dl[i] * w for i, w in zip(f, ws)), Vector()) / sum(ws)
            if d.length < 1e-6: continue
            a = 1.0 if dist < 0.012 else max(0.0, 1.0 - (dist - 0.012) / 0.023)
            sk.data[v.index].co = v.co + d * a
            if k == 0: movidos += 1
    return movidos


def marcas():
    res = []
    for nombre, pos in (("Pies", (0, -0.04, 0)), ("Cabeza", (0, CC.y, CRANEO)), ("Frente", (0, -1.0, 0)),
                        ("Mano_L", tuple(H["hand_l"])), ("Mano_R", tuple(H["hand_r"]))):
        e = bpy.data.objects.new(nombre, None); e.location = pos
        bpy.context.scene.collection.objects.link(e); res.append(e)
    return res


cam = preparar_render() if RENDERS else None
if RENDERS: os.makedirs(RENDERS, exist_ok=True)
os.makedirs(SALIDA, exist_ok=True)
hechas = []
import random as _random
SIN_CARA_HUMANA = {"minotauro", "faoladh", "wulfen", "escorpion", "ciclope", "troll"}     # cabeza de bestia: sin variantes de cara humana
SOLO_MUJER = "--solo-mujeres" in argv
SIN_MUJERES = "--sin-mujeres" in argv
TAREAS = []
for k_, hid in enumerate(HEROES_ARG):
    TAREAS.append((200 + k_, hid, HEROES_FIG[hid], HCARA[hid]["macro"]["gender"] < 0.5))
for i, (tid, fn) in enumerate(DISENOS.items() if not HEROES_ARG else ()):
    if SOLO and tid not in SOLO and not any(x == tid + "_mujer" for x in SOLO): continue
    if not SOLO_MUJER and (not SOLO or tid in SOLO): TAREAS.append((i, tid, fn, False))
    if tid in MIXTAS and not SIN_MUJERES and (not SOLO or tid in SOLO or tid + "_mujer" in SOLO): TAREAS.append((i, tid, fn, True))
for i, tid, fn, MUJER in TAREAS:
    HEROE = tid in HCARA
    sal = tid + ("_mujer" if MUJER and not HEROE else "")
    t = TROPAS.get(tid) or {"civ": "zahar"}; c = CIVS[t["civ"]]
    C = {"c1": c["colorTropa"], "c2": c["colorTropa2"], "piel": hx(c["colorPiel"])}
    MONTADO = tid in MONTADOS
    CIV = t["civ"]
    rng_c = _random.Random(__import__("zlib").crc32(sal.encode()) + 7)
    humana = tid not in SIN_CARA_HUMANA and tid not in globals().get("CARA_POR_DEFECTO", {})
    rasgos = rasgos_azar(rng_c, 0.6 if MUJER else 0.8, 9, forma=False) if humana and not SIN_RASGOS else None
    if rasgos is not None:     # una cara de adulto, no mofletuda (de cerca, el guerrero del clan parecía un niño gordo)
        rasgos.pop("head-fat-incr", None); rasgos["head-fat-decr"] = 0.5 if MUJER else 0.3
        for l_ in "lr":
            rasgos.pop(l_ + "-cheek-bones-decr", None); rasgos[l_ + "-cheek-bones-incr"] = max(0.3, rasgos.get(l_ + "-cheek-bones-incr", 0))
    if rasgos is not None and MUJER:      # las mujeres: cara algo más fina (carrillos y mandíbula)
        rasgos["chin-width-decr"] = max(0.25, rasgos.get("chin-width-decr", 0))
    # (más marcadas que la primera prueba: a la distancia de juego, 1,0 apenas se distinguía una cara de otra)
    variantes = [rasgos_azar(rng_c, 1.45, 12) for _ in range(N_CARAS)] if humana and N_CARAS else ()
    if HEROE:       # la cara de su retrato (y sus parámetros de cuerpo), sin variantes; más triángulos, sobre todo en la cabeza
        rasgos = dict(HCARA[tid]["rasgos"]); variantes = ()
        macro_h = dict(HCARA[tid]["macro"]); macro_h["race"] = dict(macro_h["race"])
    cu = cuerpo_humano.crear(macro_h if HEROE else macro_de(tid, t["civ"], MUJER), POSE_MONTADO if MONTADO else POSE,
                             tris=TRIS_H if HEROE else TRIS, nombre=sal + "_Piel",
                             rasgos=rasgos, variantes=variantes, cabeza=CABEZA_H if HEROE else CABEZA)
    preparar(cu)
    m = Figura(i * 13 + 5); a = Figura(i * 13 + 6)
    CEJAS = None; BARBA = False; CALCOS.clear(); PENDIENTE.clear(); TOCADO = False; CAPUCHA[0] = False
    PELO_MUJER[0] = MIXTAS.get(tid) if MUJER else None; PELO_MUJER[1] = HEROE      # (los héroes llevan su propio peinado)
    CORTE[0] = Z(SIN_PIERNAS[tid]) if tid in SIN_PIERNAS else None
    fn(m, a, C)
    if MUJER and not PELO_MUJER[1]: pelo(m, MIXTAS[tid])
    if DETALLE: terminar_pelo(m)
    ropa, tapan = malla(m, tid + "_Cuerpo")
    ob = armar(vestir_cuerpo(cu.cuerpo, ropa, tapan, piel_(C["piel"])))
    obs = [ob]
    if a.f:
        oa, _ = malla(a, tid + "_Arma"); obs.append(armar(oa))
    if DETALLE:
        retrato = None
        if HEROE and os.path.exists(os.path.join(CARAS_RET, tid + "_detalle.png")) and "proyeccion" in HCARA[tid]:
            pr = HCARA[tid]["proyeccion"]
            ancla = sum((o for o, r in cu.ojos), Vector()) / 2         # el centro de los ojos en la figura (la cabeza solo se trasladó)
            retrato = {"imagen": os.path.join(CARAS_RET, tid + "_detalle.png"), "A": pr["A"], "b": pr["b"], "hacia": pr["hacia"],
                       "ancla": tuple(ancla), "fuerza": 0.9}
        iris = IRIS_HEROE.get(tid) if HEROE else IRIS.get(t["civ"], IRIS["imperio"])[i % 2]
        cara = DF.Cara(OJOS, CARA.boca, CARA.menton, CEJAS, BARBA, iris, craneo=CC.copy(),
                       ribete=RIBETE.get(t["civ"], RIBETE["imperio"]), calcos=list(CALCOS), mujer=MUJER,
                       pestanas=tuple(c * 0.35 for c in (CEJAS or (0.2, 0.15, 0.1))), retrato=retrato)
        DF.hornear(obs, sal, SALIDA, tam=TAM_H if HEROE else TAM, cara=cara, semilla=i + 1, muestras=MUESTRAS_HORNO)
    n_mov = formas_de_cara(ob, cu.caras, N_CARAS)
    if n_mov: log(sal, "caras: %d variantes, %d vértices se mueven" % (len(cu.caras[2]), n_mov))
    mk = marcas()
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)
    log(sal, "triángulos", tris, "grupos", len(ob.vertex_groups), "alto %.2f" % CRANEO)
    if ESCUDO_APARTADO[0] > 0: log(tid, "escudo apartado %.1f cm del brazo para que no lo atraviese la mano" % (ESCUDO_APARTADO[0] * 100))
    ESCUDO_APARTADO[0] = 0.0
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs + mk + [ESQ]: o.select_set(True)
    bpy.context.view_layer.objects.active = ESQ
    bpy.ops.export_scene.fbx(filepath=os.path.join(SALIDA, sal + ".fbx"), use_selection=True, object_types={"MESH", "EMPTY", "ARMATURE"},
                             use_mesh_modifiers=False, apply_scale_options="FBX_SCALE_ALL", bake_space_transform=False,
                             use_armature_deform_only=False, bake_anim=False, primary_bone_axis="Y", secondary_bone_axis="X",
                             axis_forward="-Z", axis_up="Y", mesh_smooth_type="OFF", colors_type="LINEAR",
                             path_mode="STRIP", embed_textures=False, add_leaf_bones=False)
    if RENDERS:
        if not DETALLE:
            for o in obs: vestir(o)
        foto(cam, os.path.join(RENDERS, sal + "_a.png"), (-0.55, -1, 0.35))
        foto(cam, os.path.join(RENDERS, sal + "_b.png"), (0.8, 0.9, 0.3))
        if "--cara" in sys.argv:       # de cerca: la cabeza de tres cuartos (para las criaturas)
            cam.data.ortho_scale = 0.75
            d = Vector((-0.6, -1, 0.15)).normalized(); c = CC + Vector((0, 0, -0.05))
            cam.location = c + d * 6; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.render.filepath = os.path.join(RENDERS, sal + "_c.png"); bpy.ops.render.render(write_still=True)
            if ob.data.shape_keys and "--caras-render" in sys.argv:     # cada variante de cara
                for k, kb in enumerate(ob.data.shape_keys.key_blocks[1:]):
                    kb.value = 1.0
                    bpy.context.scene.render.filepath = os.path.join(RENDERS, sal + "_c%d.png" % (k + 1)); bpy.ops.render.render(write_still=True)
                    kb.value = 0.0
            cam.data.ortho_scale = 0.36      # y más de cerca, la cara sola (para revisar ojos, nariz y boca)
            d = Vector((-0.55, -1, 0.08)).normalized(); c = Vector((0, CARA.ojo_y, (CARA.ojo_z + CARA.menton.z) / 2 + 0.01))
            cam.location = c + d * 6; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
            bpy.context.scene.render.filepath = os.path.join(RENDERS, sal + "_d.png"); bpy.ops.render.render(write_still=True)
            cam.data.ortho_scale = 2.3
    for o in obs + mk + [ESQ]: bpy.data.objects.remove(o, do_unlink=True)
    for me in [me for me in bpy.data.meshes if me.users == 0]: bpy.data.meshes.remove(me)
    hechas.append(sal)
log("fin:", len(hechas), "tropas en", SALIDA)
