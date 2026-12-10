# -*- coding: utf-8 -*-
"""
La cara de un héroe hecha a partir de su retrato: los rasgos de MakeHuman (nariz, boca, mentón, pómulos, ojos, cejas, forma de
la cabeza) que mejor ponen los 478 puntos de la cara del modelo (MediaPipe Face Landmarker) donde están en el retrato.

    blender --background --python Herramientas/retrato_cara.py -- <id> [<id> …] [--salida Modelado/Heroes_retrato]

(Sin --factory-startup: hace falta la extensión MPFB.) Necesita Modelado/Heroes_retrato/puntos.json, de puntos_retrato.py.

Cómo:
  1. Una sola vez, los puntos atados a la malla: se renderiza de frente la cara de MakeHuman por defecto, MediaPipe busca en
     el render sus 478 puntos y cada uno se ata al triángulo de la malla que hay debajo (índices y pesos baricéntricos). La
     malla de MakeHuman es siempre la misma, así que el atado vale para cualquier cuerpo (mh_puntos.json, en esta carpeta).
  2. Por héroe: el cuerpo con sus parámetros (edad, sexo, raza, peso…), los puntos del retrato girados y escalados sobre los
     del modelo (Procrustes, que quita el giro de la cabeza del retrato) y los pesos de los rasgos por mínimos cuadrados con
     límites y un poco de regularización (para no caricaturizar), alternando las dos cosas unas cuantas veces.
  3. Deja <id>_cara.json (parámetros y rasgos, que lee blender_tropas.py), <id>_ajuste.png (retrato y modelo lado a lado, los
     puntos de los dos encima) y el error medio antes y después, en distancias entre ojos.
"""
import bpy, sys, os, json, math, subprocess, time
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import cuerpo_humano as CH

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def opcion(n, d=None):
    return argv[argv.index(n) + 1] if n in argv else d
SALIDA = os.path.abspath(opcion("--salida", os.path.join(AQUI, "..", "Modelado", "Heroes_retrato")))
IDS = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or not argv[i - 1].startswith("--"))]
PY = r"C:\Program Files\Blender Foundation\Blender 5.1\5.1\python\bin\python.exe"
MP_LIB = r"C:\Users\Luis C\Documents\Asterra_Modelos\herramientas\mp_lib"
ATADO = os.path.join(AQUI, "mh_puntos.json")
t0 = time.time()
def log(*a): print("[Retrato %4.0fs]" % (time.time() - t0), *a, flush=True)

# ── los héroes: parámetros de MakeHuman propuestos a la vista del retrato (la cara fina la pone el ajuste) ──
def raza(a=0.0, c=1.0, f=0.0): return {"asian": a, "caucasian": c, "african": f}
HEROES = {
    "draven":  {"gender": 1.0, "age": 0.78, "muscle": 0.65, "weight": 0.55, "race": raza(0.0, 0.95, 0.05)},
    "alessia": {"gender": 0.0, "age": 0.5, "muscle": 0.45, "weight": 0.45, "race": raza(0.0, 0.95, 0.05)},
    "eirik":   {"gender": 1.0, "age": 0.5, "muscle": 0.72, "weight": 0.5, "race": raza(0.0, 1.0, 0.0)},
    "freya":   {"gender": 0.0, "age": 0.5, "muscle": 0.55, "weight": 0.45, "race": raza(0.0, 1.0, 0.0)},
    "harald":  {"gender": 1.0, "age": 0.62, "muscle": 0.72, "weight": 0.55, "race": raza(0.0, 1.0, 0.0)},
    "cyrus":   {"gender": 1.0, "age": 0.7, "muscle": 0.6, "weight": 0.55, "race": raza(0.05, 0.8, 0.15)},
    "farid":   {"gender": 1.0, "age": 0.6, "muscle": 0.58, "weight": 0.42, "race": raza(0.05, 0.8, 0.15)},
    "darius":  {"gender": 1.0, "age": 0.66, "muscle": 0.7, "weight": 0.6, "race": raza(0.05, 0.75, 0.2)},
    "ezana":   {"gender": 1.0, "age": 0.45, "muscle": 0.65, "weight": 0.45, "race": raza(0.0, 0.1, 0.9)},
    "nadia":   {"gender": 0.0, "age": 0.7, "muscle": 0.4, "weight": 0.55, "race": raza(0.0, 0.7, 0.3)},
    "lauren":  {"gender": 0.0, "age": 0.48, "muscle": 0.5, "weight": 0.42, "race": raza(0.0, 1.0, 0.0)},
    "aren":    {"gender": 1.0, "age": 0.42, "muscle": 0.55, "weight": 0.45, "race": raza(0.0, 1.0, 0.0)},
    "magnus":  {"gender": 1.0, "age": 0.7, "muscle": 0.6, "weight": 0.62, "race": raza(0.0, 1.0, 0.0)},
    "mehran":  {"gender": 1.0, "age": 0.5, "muscle": 0.5, "weight": 0.38, "race": raza(0.05, 0.8, 0.15)},
    "zainab":  {"gender": 0.0, "age": 0.78, "muscle": 0.4, "weight": 0.5, "race": raza(0.05, 0.75, 0.2)},
    "alrik":   {"gender": 1.0, "age": 0.5, "muscle": 0.7, "weight": 0.5, "race": raza(0.0, 1.0, 0.0)},
    "adrian":  {"gender": 1.0, "age": 0.55, "muscle": 0.7, "weight": 0.5, "race": raza(0.0, 1.0, 0.0)},
}
BASE = {"proportions": 0.7, "height": 0.55, "cupsize": 0.5, "firmness": 0.5}
CON_BARBA = {"draven", "harald", "cyrus", "farid", "darius", "magnus", "eirik", "alrik", "adrian"}

# ── los rasgos que se ajustan: pares (aumenta, disminuye) → una variable en [-1, 1]; sueltos → [0, 1].
#    «@» = los dos lados juntos (la cara sale simétrica: la asimetría del retrato es pose y luz, no rasgo)
PARES = [
    ("nose-scale-horiz-incr", "nose-scale-horiz-decr"), ("nose-scale-vert-incr", "nose-scale-vert-decr"),
    ("nose-trans-up", "nose-trans-down"), 
    ("nose-hump-incr", "nose-hump-decr"), ("nose-point-width-incr", "nose-point-width-decr"), ("nose-point-up", "nose-point-down"),
    ("nose-flaring-incr", "nose-flaring-decr"), ("nose-nostrils-width-incr", "nose-nostrils-width-decr"), ("nose-width1-incr", "nose-width1-decr"),
    ("nose-width2-incr", "nose-width2-decr"), ("nose-width3-incr", "nose-width3-decr"), ("nose-base-up", "nose-base-down"),
    ("nose-curve-convex", "nose-curve-concave"), ("nose-greek-incr", "nose-greek-decr"),
    ("mouth-scale-horiz-incr", "mouth-scale-horiz-decr"), ("mouth-scale-vert-incr", "mouth-scale-vert-decr"),
    ("mouth-trans-up", "mouth-trans-down"),
    ("mouth-lowerlip-height-incr", "mouth-lowerlip-height-decr"), ("mouth-upperlip-height-incr", "mouth-upperlip-height-decr"),
    ("mouth-lowerlip-width-incr", "mouth-lowerlip-width-decr"), ("mouth-upperlip-width-incr", "mouth-upperlip-width-decr"),
    ("mouth-lowerlip-volume-incr", "mouth-lowerlip-volume-decr"), ("mouth-upperlip-volume-incr", "mouth-upperlip-volume-decr"),
    ("mouth-angles-up", "mouth-angles-down"), ("mouth-cupidsbow-incr", "mouth-cupidsbow-decr"),
    ("mouth-upperlip-middle-up", "mouth-upperlip-middle-down"), ("mouth-lowerlip-middle-up", "mouth-lowerlip-middle-down"),
    ("chin-prominent-incr", "chin-prominent-decr"), ("chin-width-incr", "chin-width-decr"), ("chin-height-incr", "chin-height-decr"),
    ("chin-bones-incr", "chin-bones-decr"), ("chin-jaw-drop-incr", "chin-jaw-drop-decr"),
    ("@cheek-bones-incr", "@cheek-bones-decr"), ("@cheek-volume-incr", "@cheek-volume-decr"), ("@cheek-inner-incr", "@cheek-inner-decr"),
    ("@cheek-trans-up", "@cheek-trans-down"),
    ("@eye-scale-incr", "@eye-scale-decr"), ("@eye-trans-up", "@eye-trans-down"), ("@eye-trans-out", "@eye-trans-in"),
    ("@eye-height1-incr", "@eye-height1-decr"), ("@eye-height2-incr", "@eye-height2-decr"), ("@eye-height3-incr", "@eye-height3-decr"),
    ("@eye-corner1-up", "@eye-corner1-down"), ("@eye-corner2-up", "@eye-corner2-down"), ("@eye-push1-out", "@eye-push1-in"),
    ("@eye-push2-out", "@eye-push2-in"), ("@eye-eyefold-up", "@eye-eyefold-down"), ("@eye-eyefold-angle-up", "@eye-eyefold-angle-down"),
    ("@eye-bag-incr", "@eye-bag-decr"),
    ("eyebrows-angle-up", "eyebrows-angle-down"), ("eyebrows-trans-up", "eyebrows-trans-down"),
    ("head-scale-horiz-incr", "head-scale-horiz-decr"), ("head-scale-vert-incr", "head-scale-vert-decr"),
    ("head-fat-incr", "head-fat-decr"), ("head-age-incr", "head-age-decr"),
    ("forehead-scale-vert-incr", "forehead-scale-vert-decr"), ("forehead-temple-incr", "forehead-temple-decr"),
    ("head-oval", None), ("head-round", None), ("head-square", None), ("head-triangular", None), ("head-invertedtriangular", None),
    ("head-diamond", None), ("head-rectangular", None), ("chin-triangle", None), ("chin-cleft-incr", None),
]

TOPE = float(opcion("--tope", "0.8"))       # ningún rasgo al máximo (con 1,0 salían narices y bocas rotas)
REG = float(opcion("--reg", "0.03"))        # regularización: más, más cerca de la cara media

# los puntos de MediaPipe que cuentan, por zona, y cuánto (el contorno de la mandíbula es menos fiable con barba o pelo)
OVALO = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58,
         132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
FRENTE_ALTA = {10, 338, 297, 332, 284, 251, 389, 21, 54, 103, 67, 109, 162, 127, 356}     # el nacimiento del pelo: no se ve bien
MANDIBULA = {361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58, 132}


def coords(datos):
    a = np.empty(len(datos) * 3); datos.foreach_get("co", a); return a.reshape(-1, 3)


def humano(macro):
    """El cuerpo de MakeHuman con esos parámetros, sin reducir ni mover: (objeto, matriz, posiciones mezcladas)."""
    HS = CH._mpfb()
    bm = HS.create_human(macro_detail_dict=macro)
    mw = np.array(bm.matrix_world)
    return bm, mw


def mundo(mw, p):
    return p @ mw[:3, :3].T + mw[:3, 3]


def detectar(img):
    """MediaPipe (con el Python de Blender y mp_lib, en otro proceso) sobre una imagen: los 478 puntos en píxeles."""
    js = img + ".json"
    if os.path.exists(js): os.remove(js)
    env = dict(os.environ, PYTHONPATH=MP_LIB)
    subprocess.run([PY, os.path.join(AQUI, "puntos_retrato.py"), js, "m=" + img], env=env, capture_output=True)
    d = json.load(open(js)) if os.path.exists(js) else {}
    return np.array(d["m"]["puntos"]) if "m" in d else None


def render_cara(bm, mw, ruta, R=900):
    """La cara de frente, ortográfica, en arcilla (los ojos oscuros), para que MediaPipe encuentre sus puntos. Devuelve la
    cámara (centro x, z y lado) para volver de píxeles a la malla."""
    me = bm.data
    pos = mundo(mw, CH._mezcla(me)) if me.shape_keys else mundo(mw, coords(me.vertices))
    g = {vg.name: vg.index for vg in bm.vertex_groups}
    def de(nombre):
        gi = g[nombre]; return np.array([any(e.group == gi and e.weight > 0.5 for e in v.groups) for v in me.vertices])
    cab = de("head") if "head" in g else np.ones(len(pos), bool)
    ojo = de("helper-l-eye") | de("helper-r-eye")
    cuerpo = de("body")
    # una copia de la malla con las posiciones mezcladas, solo cuerpo y ojos
    nm = bpy.data.meshes.new("CaraRender")
    vis = cuerpo | ojo
    idx = np.nonzero(vis)[0]; nuevo = -np.ones(len(pos), int); nuevo[idx] = np.arange(len(idx))
    caras = [[int(nuevo[i]) for i in p.vertices] for p in me.polygons if all(vis[i] for i in p.vertices)]
    nm.from_pydata([tuple(pos[i]) for i in idx], [], caras)
    piel = bpy.data.materials.new("PielR"); piel.diffuse_color = (0.75, 0.6, 0.52, 1)
    osc = bpy.data.materials.new("OjoR"); osc.diffuse_color = (0.15, 0.1, 0.08, 1)
    nm.materials.append(piel); nm.materials.append(osc)
    for p, c in zip(nm.polygons, caras):
        p.material_index = 1 if all(ojo[idx[i]] for i in c) else 0
        p.use_smooth = True
    ob = bpy.data.objects.new("CaraRender", nm); bpy.context.scene.collection.objects.link(ob)
    bm.hide_render = True
    for o in bpy.context.scene.objects:
        if o.type == "MESH" and o is not ob: o.hide_render = True
    # el encuadre: los ojos
    ce = pos[ojo].mean(0)
    alto = pos[cuerpo][:, 2].max() - pos[cuerpo][:, 2].min()
    lado = alto * 0.17          # la cabeza (sin esqueleto aún no hay grupo «head»: se encuadra por los ojos)
    cx, cz = 0.0, ce[2] - lado * 0.1
    sc = bpy.context.scene
    cd = bpy.data.cameras.new("CamR"); cd.type = "ORTHO"; cd.ortho_scale = lado
    cam = bpy.data.objects.new("CamR", cd); sc.collection.objects.link(cam)
    cam.location = (cx, ce[1] - 3.0, cz); cam.rotation_euler = (math.radians(90), 0, 0); sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"; sc.display.shading.color_type = "MATERIAL"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = sc.render.resolution_y = R; sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    if sc.world is None: sc.world = bpy.data.worlds.new("W")
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(ob, do_unlink=True); bpy.data.objects.remove(cam, do_unlink=True)
    return (cx, cz, lado, R), pos, ce


def atar(bm, mw):
    """Ata los 478 puntos a la malla de MakeHuman (ver arriba). Se guarda en mh_puntos.json."""
    ruta = os.path.join(SALIDA, "_atado.png")
    (cx, cz, lado, R), pos, _ = render_cara(bm, mw, ruta)
    pts = detectar(ruta)
    if pts is None: raise RuntimeError("MediaPipe no encuentra la cara en el render de MakeHuman: " + ruta)
    me = bm.data
    tris = []
    for p in me.polygons:
        v = list(p.vertices)
        for k in range(1, len(v) - 1): tris.append((v[0], v[k], v[k + 1]))
    # solo los triángulos de la piel (los del cuerpo, no los de las ayudas)
    gi = bm.vertex_groups["body"].index
    enc = np.array([any(e.group == gi and e.weight > 0.5 for e in v.groups) for v in me.vertices])
    tris = [t for t in tris if all(enc[i] for i in t)]
    bvh = BVHTree.FromPolygons([Vector(p) for p in pos], tris)
    atado = []
    for k, (px, py, _) in enumerate(pts):
        x = cx + (px / R - 0.5) * lado; z = cz - (py / R - 0.5) * lado
        hit = bvh.ray_cast(Vector((x, -5.0, z)), Vector((0, 1, 0)))
        if hit[0] is None: atado.append(None); continue
        t = tris[hit[2]]
        a, b, c = (Vector(pos[i]) for i in t); p = hit[0]
        # baricéntricas
        v0, v1, v2 = b - a, c - a, p - a
        d00, d01, d11, d20, d21 = v0.dot(v0), v0.dot(v1), v1.dot(v1), v2.dot(v0), v2.dot(v1)
        den = d00 * d11 - d01 * d01
        w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den
        atado.append([list(t), [1 - w1 - w2, w1, w2]])
    json.dump({"render": ruta, "puntos": atado}, open(ATADO, "w"))
    log("atado:", sum(a is not None for a in atado), "de", len(atado), "puntos en la malla")
    return atado


def en_malla(atado, P):
    """Las posiciones de los puntos atados sobre las posiciones P de los vértices (n×3)."""
    out = np.zeros((len(atado), 3))
    for k, a in enumerate(atado):
        if a is None: continue
        t, w = a
        out[k] = P[t[0]] * w[0] + P[t[1]] * w[1] + P[t[2]] * w[2]
    return out


def procrustes(Q, L, W):
    """s, R, t que llevan Q sobre L (pesos W), con giro propio (sin espejo)."""
    w = W / W.sum()
    mq = (Q * w[:, None]).sum(0); ml = (L * w[:, None]).sum(0)
    q = Q - mq; l = L - ml
    H = (q * w[:, None]).T @ l
    U, S, Vt = np.linalg.svd(H)
    D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ D @ U.T
    s = (S * np.diag(D)).sum() / (w * (q ** 2).sum(1)).sum()
    return s, R, ml - s * (R @ mq)


def mmcc_acotado(A, b, lo, hi, lam):
    """min |A x - b|² + lam |x|², lo ≤ x ≤ hi (conjunto activo sencillo: se fijan en el límite las que se salen)."""
    n = A.shape[1]; libre = np.ones(n, bool); x = np.zeros(n)
    for _ in range(40):
        fijo = ~libre
        r = b - A[:, fijo] @ x[fijo]
        Af = A[:, libre]
        xf = np.linalg.solve(Af.T @ Af + lam * np.eye(libre.sum()), Af.T @ r)
        x[libre] = xf
        fuera = libre & ((x < lo) | (x > hi))
        if not fuera.any(): break
        x = np.clip(x, lo, hi); libre &= ~fuera
    return np.clip(x, lo, hi)


def ajustar(hid, atado, portrait):
    macro = dict(BASE); macro.update(HEROES[hid]); macro["race"] = dict(macro["race"])
    bm, mw = humano(macro)
    me = bm.data
    P0 = mundo(mw, CH._mezcla(me)) if me.shape_keys else mundo(mw, coords(me.vertices))
    # los desplazamientos de cada rasgo sobre los puntos atados (cargando el rasgo como forma y quitándolo)
    usados = sorted({i for a in atado if a for i in a[0]})
    sub = np.array(usados); mapa = {v: k for k, v in enumerate(usados)}
    at_sub = [None if a is None else [[mapa[i] for i in a[0]], a[1]] for a in atado]
    M3 = mw[:3, :3]
    def delta(nombre):
        noms = [lado + nombre[1:] for lado in ("l-", "r-")] if nombre.startswith("@") else [nombre]
        D = np.zeros((len(sub), 3))
        for nm in noms:
            ruta = CH._TS.target_full_path(nm)
            if ruta is None: raise RuntimeError("no hay rasgo " + nm)
            kb = CH._TS.load_target(bm, ruta, weight=1.0, name="fit_" + nm)
            d = coords(kb.data) - coords(kb.relative_key.data)
            D += d[sub] @ M3.T
            bm.shape_key_remove(kb)
        return D
    cols, lo, hi, nombres = [], [], [], []
    for inc, dec in PARES:
        Di = en_malla(at_sub, delta(inc))
        if dec is None: cols.append(Di); lo.append(0.0); hi.append(1.0)
        else:
            Dd = en_malla(at_sub, delta(dec))
            # una variable: + aumenta, − disminuye (los dos targets son casi opuestos; se toma la media de los dos sentidos)
            cols.append((Di - Dd) / 2); lo.append(-1.0); hi.append(1.0)
        nombres.append((inc, dec))
    L0 = en_malla(atado, P0)
    ok = np.array([a is not None for a in atado])
    # el retrato, en ejes de Blender: x, profundidad (z de MediaPipe; hacia la cámara = −y), arriba = −y de la imagen
    Q = np.stack([portrait[:, 0], portrait[:, 2], -portrait[:, 1]], 1)
    W = np.ones(len(atado)) * ok
    for i in FRENTE_ALTA: W[i] *= 0.15
    if hid in CON_BARBA:
        for i in MANDIBULA: W[i] *= 0.3
    # la profundidad de MediaPipe es una estimación: pesa menos (se repite cada punto como 3 filas x, y, z con pesos)
    eje = np.array([1.0, 0.0, 1.0])     # (la profundidad solo sirve para quitar el giro de la cabeza)
    io = lambda X: np.linalg.norm((X[33] + X[133]) / 2 - (X[263] + X[362]) / 2)
    A = np.stack(cols, 2)          # puntos × 3 × variables
    x = np.zeros(A.shape[2])
    err0 = None
    for it in range(8):
        L = L0 + A @ x
        s, R, t = procrustes(Q[ok], L[ok], W[ok])
        Qa = (s * (R @ Q.T)).T + t
        res = (Qa - L)
        e = np.sqrt((res[ok][:, [0, 2]] ** 2).sum(1)).mean() / io(L)
        if err0 is None: err0 = e
        Wf = (W[:, None] * eje[None, :]).reshape(-1)
        Am = A.reshape(-1, A.shape[2]) * np.sqrt(Wf)[:, None]
        bv = ((Qa - L0).reshape(-1)) * np.sqrt(Wf)
        sc = io(L) ** 2 * 0.02             # regularización relativa al tamaño de la cara
        x = mmcc_acotado(Am, bv, np.array(lo) * TOPE, np.array(hi) * TOPE, sc * ok.sum() * REG)
    L = L0 + A @ x
    s, R, t = procrustes(Q[ok], L[ok], W[ok]); Qa = (s * (R @ Q.T)).T + t
    e1 = np.sqrt(((Qa - L)[ok][:, [0, 2]] ** 2).sum(1)).mean() / io(L)
    rasgos = {}
    for (inc, dec), v in zip(nombres, x):
        if abs(v) < 0.03: continue
        nom = inc if v > 0 or dec is None else dec
        for nm in ([lado + nom[1:] for lado in ("l-", "r-")] if nom.startswith("@") else [nom]):
            rasgos[nm] = round(float(abs(v)), 3)
    log(hid, "error medio %.3f → %.3f (distancias entre ojos), %d rasgos" % (err0, e1, len(rasgos)))
    giro = math.degrees(math.atan2(R[0, 1], R[0, 0]))
    res = {"id": hid, "macro": macro, "rasgos": rasgos, "error_antes": round(float(err0), 4), "error_despues": round(float(e1), 4)}
    json.dump(res, open(os.path.join(SALIDA, hid + "_cara.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    # comprobación: render del modelo ajustado (con los rasgos aplicados) junto al retrato
    for nm, w in rasgos.items(): CH._TS.load_target(bm, CH._TS.target_full_path(nm), weight=w, name="r_" + nm)
    ruta = os.path.join(SALIDA, hid + "_modelo.png")
    _, _, ancla = render_cara(bm, mw, ruta)
    # la proyección del retrato sobre la cara (para pintar su detalle en la piel): píxel = A·(p − ancla) + b, con p en el
    # sitio del modelo y el ancla en el centro de los dos ojos (en la figura final la cabeza solo se traslada)
    c = R.T @ (ancla - t) / s
    A = np.stack([R[:, 0] / s, -R[:, 2] / s])
    b = np.array([c[0], -c[2]])
    res["proyeccion"] = {"ancla": [float(v) for v in ancla], "A": A.tolist(), "b": b.tolist(), "hacia": (-R[:, 1]).tolist(),
                         "giro_grados": round(float(np.degrees(np.arccos(np.clip(R[1, 1], -1, 1)))), 1)}
    json.dump(res, open(os.path.join(SALIDA, hid + "_cara.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes): bpy.data.meshes.remove(m)
    return res


def main():
    os.makedirs(SALIDA, exist_ok=True)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    if os.path.exists(ATADO) and "--reatar" not in argv:
        atado = json.load(open(ATADO))["puntos"]
    else:
        bm, mw = humano(dict(BASE, gender=1.0, age=0.5, muscle=0.5, weight=0.5, race=raza()))
        atado = atar(bm, mw)
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    puntos = json.load(open(os.path.join(SALIDA, "puntos.json"), encoding="utf-8"))
    for hid in IDS:
        if hid not in puntos: log("sin puntos del retrato:", hid); continue
        ajustar(hid, atado, np.array(puntos[hid]["puntos"]))
    log("fin")


main()
