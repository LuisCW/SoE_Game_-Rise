# -*- coding: utf-8 -*-
"""
El detalle de las figuras hechas por código (tropas, jinetes, monturas, criaturas), al nivel de los héroes del autor:
cada figura sale con sus propias texturas horneadas, como Aria y Nyssa (<id>_color.png, <id>_normal.png, <id>_metal.png),
en vez del material compartido de los edificios (texturas en matriz y tinte por vértice).

Lo que se hornea, sobre la textura de siempre de cada material (la misma matriz, el mismo tinte y la misma oclusión, así que
los colores no cambian):
  - la piel de MakeHuman (cara, labios, párpados, uñas, nudillos), teñida del color de piel de la tropa;
  - los ojos con iris, anillo y pupila; las cejas pintadas en la piel; sombra de barba en los que no la llevan;
  - el pelo y la barba con mechones (relieve y color a lo largo de la hebra, raíz más oscura);
  - el metal martilleado, con arañazos, cantos pulidos y suciedad en los rincones; el oro y el bronce igual, más brillantes;
  - el cuero con grano, arrugas y cantos gastados; la tela con pliegues, manchas y el bajo sucio de polvo;
  - la madera con vetas y golpes; las plumas con barbas; las cotas y escamas con los huecos oscuros;
  - la oclusión fina de cada rincón (correas, hebillas, pliegues), además de la de los vértices.

    import detalle_figuras as DF
    DF.hornear([cuerpo, arma], "legionario", carpeta, tam=2048, cara=DF.Cara(ojos, boca, menton, cejas, barba, iris))

Las mallas tienen que traer las capas de siempre de Pieza.terminar(): «UV» (la de la textura de la matriz), «Textura» (x = cuál)
y el color «Col» (tinte; alfa = oclusión); la piel del cuerpo de MakeHuman, además, su UV original. Al terminar solo queda una UV
(la del atlas) y ningún color de vértice.
"""
import bpy, bmesh, math, os, time
import numpy as np
from mathutils import Vector

AQUI = os.path.dirname(os.path.abspath(__file__))
PROY = os.path.normpath(os.path.join(AQUI, ".."))
TEX = os.path.join(PROY, "Assets", "Resources", "Modelos", "Edificios", "Texturas")
MPFB = os.path.join(os.environ.get("APPDATA", ""), "Blender Foundation", "Blender", "5.1", "extensions", ".user", "blender_org", "mpfb", "data")
PIEL_MH = os.path.join(MPFB, "skins", "young_caucasian_female", "young_lightskinned_female_diffuse.png")
t0 = time.time()
def log(*a): print("[Detalle %4.0fs]" % (time.time() - t0), *a, flush=True)

# los parámetros de cada textura en el juego (ModeloEdificio.Parametros): lisura, metal, emisión, relieve
PARAM = [(.55, 0, 0, .8), (.35, 0, 0, 1), (.4, 0, 0, .7), (.6, 0, 0, .9), (.6, 0, 0, .9), (.45, 0, 0, .9), (.4, 0, 0, 1), (.5, 0, 0, .9),
         (.9, .85, .06, .5), (.85, .7, 0, .6), (.4, 0, 0, .7), (.6, 0, 0, .9), (.95, 0, -.12, .6), (0, 0, .95, 0), (.4, 0, 0, .9), (.4, 0, 0, .9),
         (.6, 0, 0, .3), (.7, 0, .6, .2), (.3, 0, 0, .8), (.5, 0, 0, .8), (.88, 0, 0, .6), (.35, 0, 0, 1), (.3, 0, 0, 1), (.4, 0, 0, 1),
         (.45, 0, 0, .7), (.35, 0, 0, .3), (.8, .8, 0, .9), (.15, 0, 0, .8), (.7, .3, 0, .9), (.25, 0, 0, .7)]
ORO, METAL, TELA, HOJA, FUEGO, LISO, BRILLO, LONA = 8, 9, 10, 11, 13, 16, 17, 19
MADERA, TRONCOS, PAJA = 4, 23, 14
CUERO, PIEL, MALLA, PELAJE, ESCAMAS, PLUMAS = 24, 25, 26, 27, 28, 29


class Cara:
    """Lo que hace falta para pintar la cara: los ojos [(centro, radio)], la boca y la barbilla (Vector), el color de las cejas
    (None: sin cejas pintadas), si lleva barba (sin ella, sombra de afeitado) y el color del iris."""
    def __init__(self, ojos, boca, menton, cejas=None, barba=False, iris=(0.33, 0.2, 0.1), craneo=None, ribete=(0.86, 0.66, 0.3), calcos=(),
                 mujer=False, pestanas=(0.07, 0.05, 0.04), retrato=None):
        self.ojos, self.boca, self.menton, self.cejas, self.barba, self.iris, self.craneo = ojos, boca, menton, cejas, barba, iris, craneo
        self.ribete = ribete; self.calcos = list(calcos); self.mujer = mujer; self.pestanas = pestanas
        # retrato (héroes): {"imagen": <id>_detalle.png de detalle_retrato.py, "A": 2×3, "b": 2, "ancla": centro de los ojos
        # en la figura, "hacia": hacia la cámara del retrato, "fuerza"}: el detalle del retrato se pinta sobre la piel (y
        # entonces no se pintan cejas, labios ni sombra de barba: ya vienen en él)
        self.retrato = retrato


# ───────────────────────── nodos como expresiones ─────────────────────────

class Nodos:
    """Un pequeño constructor de expresiones de nodos: cada operación crea su nodo y devuelve la salida."""
    def __init__(self, nt):
        self.nt = nt; self.N = nt.nodes.new; self.L = nt.links.new

    def _in(self, sock, v):
        if isinstance(v, (int, float)): sock.default_value = v
        elif isinstance(v, (tuple, list)):
            n = len(sock.default_value) if hasattr(sock.default_value, "__len__") else 1
            sock.default_value = tuple(v)[:n] if n > 1 else v[0]
        else: self.L(v, sock)

    def m(self, op, a, b=0.0, c=None, clamp=False):
        n = self.N("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if c is not None: self._in(n.inputs[2], c)
        return n.outputs[0]
    def add(self, a, b): return self.m("ADD", a, b)
    def sub(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def div(self, a, b): return self.m("DIVIDE", a, b)
    def mx(self, a, b): return self.m("MAXIMUM", a, b)
    def mn(self, a, b): return self.m("MINIMUM", a, b)
    def ab(self, a): return self.m("ABSOLUTE", a)
    def sat(self, a): return self.m("ADD", a, 0.0, clamp=True)
    def lerp(self, a, b, t): return self.add(a, self.mul(self.sub(b, a), t))
    def S(self, e0, e1, x):
        """smoothstep(e0, e1, x), también con e0 > e1 (baja)."""
        n = self.N("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"; n.clamp = True
        self._in(n.inputs[0], x); self._in(n.inputs[1], e0); self._in(n.inputs[2], e1)
        n.inputs[3].default_value = 0.0; n.inputs[4].default_value = 1.0
        return n.outputs[0]
    def rango(self, x, a0, a1, b0, b1, clamp=True):
        n = self.N("ShaderNodeMapRange"); n.clamp = clamp
        self._in(n.inputs[0], x)
        for k, v in zip((1, 2, 3, 4), (a0, a1, b0, b1)): self._in(n.inputs[k], v)
        return n.outputs[0]

    # vectores
    def xyz(self, v):
        n = self.N("ShaderNodeSeparateXYZ"); self._in(n.inputs[0], v); return n.outputs[0], n.outputs[1], n.outputs[2]
    def vec(self, x, y, z):
        n = self.N("ShaderNodeCombineXYZ")
        for s, v in zip(n.inputs, (x, y, z)): self._in(s, v)
        return n.outputs[0]
    def vm(self, op, a, b=None, esc=None):
        n = self.N("ShaderNodeVectorMath"); n.operation = op
        self._in(n.inputs[0], a)
        if b is not None: self._in(n.inputs[1], b)
        if esc is not None: self._in(n.inputs[3], esc)
        return n.outputs[1] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs[0]

    # colores
    def mezcla(self, a, b, t, modo="MIX"):
        n = self.N("ShaderNodeMix"); n.data_type = "RGBA"; n.blend_type = modo; n.clamp_result = False
        self._in(n.inputs[0], t); self._in(n.inputs[6], a); self._in(n.inputs[7], b)
        return n.outputs[2]
    def cmul(self, a, b): return self.mezcla(a, b, 1.0, "MULTIPLY")
    def cesc(self, a, k):
        """color × escalar (con un vector: escala componente a componente)."""
        return self.vm("SCALE", a, esc=k) if not isinstance(k, (tuple, list)) else self.vm("MULTIPLY", a, k)
    def gris(self, c):
        n = self.N("ShaderNodeRGBToBW"); self._in(n.inputs[0], c); return n.outputs[0]

    # texturas
    def ruido(self, v, escala, detalle=4.0, rugo=0.55, dist=0.0, dim="3D"):
        n = self.N("ShaderNodeTexNoise"); n.noise_dimensions = dim
        self._in(n.inputs["Vector"], v); n.inputs["Scale"].default_value = escala
        n.inputs["Detail"].default_value = detalle; n.inputs["Roughness"].default_value = rugo
        n.inputs["Distortion"].default_value = dist
        return n.outputs["Fac"]
    def voronoi(self, v, escala, salida="Distance", rasgo="F1", alea=1.0):
        n = self.N("ShaderNodeTexVoronoi"); n.feature = rasgo
        self._in(n.inputs["Vector"], v); n.inputs["Scale"].default_value = escala; n.inputs["Randomness"].default_value = alea
        return n.outputs[salida]
    def onda(self, v, escala, tipo="BANDS", direc="X", dist=0.0, detalle=2.0):
        n = self.N("ShaderNodeTexWave"); n.wave_type = tipo; n.bands_direction = direc
        self._in(n.inputs["Vector"], v); n.inputs["Scale"].default_value = escala
        n.inputs["Distortion"].default_value = dist; n.inputs["Detail"].default_value = detalle
        return n.outputs["Fac"]
    def escala_v(self, v, s):
        return self.vm("MULTIPLY", v, s)
    def bump(self, alto, fuerza, distancia=0.02, normal=None):
        n = self.N("ShaderNodeBump"); n.inputs["Strength"].default_value = fuerza; n.inputs["Distance"].default_value = distancia
        self._in(n.inputs["Height"], alto)
        if normal is not None: self.L(normal, n.inputs["Normal"])
        return n.outputs[0]


# ───────────────────────── el atlas ─────────────────────────

def _indice(me):
    tx = me.uv_layers["Textura"].data
    return [int(round(tx[p.loop_start].uv[0])) for p in me.polygons]


def atlas(obs, cara=None, margen=0.004):
    """Una UV nueva («Atlas») para todas las piezas juntas, sin solapes: la cara (piel, ojos, pelo y barba de la cabeza) con
    más resolución, que es lo que se mira de cerca."""
    ctx = bpy.context
    for o in ctx.view_layer.objects: o.select_set(False)
    for o in obs:
        me = o.data
        uv = me.uv_layers.new(name="Atlas"); me.uv_layers.active = uv
        o.select_set(True)
    ctx.view_layer.objects.active = obs[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=margen, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # más resolución donde se mira: la cara ×2,2 (área ×4,8), las manos y el arma ×1,3
    for o in obs:
        me = o.data; idx = _indice(me)
        cab = o.vertex_groups.get("head"); manos = [o.vertex_groups.get(n) for n in ("hand_l", "hand_r")]
        peso = {}
        if cab is not None or any(manos):
            gi = {g.index: g.name for g in o.vertex_groups}
            for v in me.vertices:
                w = {gi[e.group]: e.weight for e in v.groups}
                peso[v.index] = (w.get("head", 0), w.get("hand_l", 0) + w.get("hand_r", 0) +
                                 sum(x for n, x in w.items() if n.endswith(("_l", "_r")) and n.startswith(("thumb", "index", "middle", "ring", "pinky"))))
        bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
        lay = bm.loops.layers.uv["Atlas"]
        # islas de UV
        visto = set(); islas = []
        for f in bm.faces:
            if f.index in visto: continue
            pila = [f]; isla = []; visto.add(f.index)
            while pila:
                g = pila.pop(); isla.append(g)
                for e in g.edges:
                    if e.seam: continue
                    for h in e.link_faces:
                        if h.index in visto: continue
                        # misma isla si comparten UV en los dos extremos de la arista
                        ok = True
                        for v in e.verts:
                            u1 = next(l[lay].uv for l in g.loops if l.vert == v); u2 = next(l[lay].uv for l in h.loops if l.vert == v)
                            if (u1 - u2).length > 1e-5: ok = False; break
                        if ok: visto.add(h.index); pila.append(h)
            islas.append(isla)
        arma = o.name.endswith("_Arma")
        for isla in islas:
            k = 1.3 if arma else 1.0
            if peso:
                hc = sum(sum(peso[v.index][0] for v in f.verts) / len(f.verts) for f in isla) / len(isla)
                hm = sum(sum(peso[v.index][1] for v in f.verts) / len(f.verts) for f in isla) / len(isla)
                es_cara = hc > 0.5 and sum(1 for f in isla if idx[f.index] in (PIEL, LISO, PELAJE)) > len(isla) * 0.5
                if es_cara: k = 2.2
                elif hc > 0.5: k = 1.25
                elif hm > 0.5: k = 1.3
            if k == 1.0: continue
            c = Vector((0, 0)); n = 0
            for f in isla:
                for l in f.loops: c += l[lay].uv; n += 1
            c /= max(n, 1)
            for f in isla:
                for l in f.loops: l[lay].uv = c + (l[lay].uv - c) * k
        bm.to_mesh(me); bm.free()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM", rotate=True, scale=True, margin_method="FRACTION", margin=margen, shape_method="CONCAVE")
    bpy.ops.object.mode_set(mode="OBJECT")


# ───────────────────────── los materiales de horneado ─────────────────────────

_IMG = {}
def _imagen(ruta):
    if ruta not in _IMG:
        im = bpy.data.images.load(ruta, check_existing=True); im.colorspace_settings.name = "Non-Color"; im.alpha_mode = "CHANNEL_PACKED"
        _IMG[ruta] = im
    return _IMG[ruta]


def _tex_matriz(i):
    arch = sorted(f for f in os.listdir(TEX) if f.startswith("%02d_" % i) and f.endswith(".png"))
    col = next(f for f in arch if not f.endswith("_n.png")); nor = next(f for f in arch if f.endswith("_n.png"))
    return _imagen(os.path.join(TEX, col)), _imagen(os.path.join(TEX, nor))


_MEDIA_PIEL = None
def _media_piel():
    """El color medio de la piel de MakeHuman (para teñirla: se pinta tex/media × el color de piel de la tropa)."""
    global _MEDIA_PIEL
    if _MEDIA_PIEL is None:
        im = _imagen(PIEL_MH)
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(im.size[1], im.size[0], 4)
        # el pecho y el vientre (la zona central del mapa), sin los bordes
        h, w = a.shape[:2]
        z = a[int(h * 0.45):int(h * 0.7), int(w * 0.25):int(w * 0.45), :3]
        _MEDIA_PIEL = tuple(float(x) for x in np.median(z.reshape(-1, 3), axis=0))
    return _MEDIA_PIEL


def _uv(n, nombre):
    u = n.N("ShaderNodeUVMap"); u.uv_map = nombre; return u.outputs[0]


def material(i, cara, uv_mh, semilla):
    """El material de horneado de la textura i: tres salidas (color, normal, metal) que se eligen al hornear."""
    nombre = "Det_%02d_%d" % (i, semilla)
    m = bpy.data.materials.new(nombre); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    n = Nodos(nt); N = n.N; L = n.L
    lis, met, emi, rel = PARAM[i] if i < len(PARAM) else (.3, 0, 0, .5)
    out = N("ShaderNodeOutputMaterial"); out.name = "Salida"
    tc = N("ShaderNodeTexCoord"); P = tc.outputs["Object"]
    Pm = n.add if False else None
    geo = N("ShaderNodeNewGeometry")
    sem = n.vec(semilla * 1.37, semilla * 2.11, semilla * 0.73)
    Ps = n.vm("ADD", P, sem)                                # posición con la semilla (cada tropa, distinta)

    # ── la base: la textura de la matriz × 1,26 × tinte × oclusión de vértice (lo mismo que el sombreador de los edificios)
    ic, inr = _tex_matriz(i)
    uvp = _uv(n, "UV")
    t = N("ShaderNodeTexImage"); t.image = ic; t.interpolation = "Cubic"; L(uvp, t.inputs[0])
    tn = N("ShaderNodeTexImage"); tn.image = inr; tn.interpolation = "Cubic"; L(uvp, tn.inputs[0])
    vc = N("ShaderNodeVertexColor"); vc.layer_name = "Col"
    ao_v = vc.outputs["Alpha"]
    alb = n.cesc(n.cmul(t.outputs["Color"], vc.outputs["Color"]), 1.26)
    alb = n.cesc(alb, n.lerp(0.68, 1.0, ao_v))
    nm = N("ShaderNodeNormalMap"); nm.space = "TANGENT"; nm.uv_map = "UV"; nm.inputs["Strength"].default_value = rel
    L(tn.outputs["Color"], nm.inputs["Color"])
    nrm = nm.outputs[0]

    # ── comunes: la oclusión fina (rincones de correas, hebillas, pliegues) y los cantos (con el bisel)
    ao = N("ShaderNodeAmbientOcclusion"); ao.samples = 12; ao.inputs["Distance"].default_value = 0.03
    ao_f = ao.outputs["AO"]
    bev = N("ShaderNodeBevel"); bev.samples = 6; bev.inputs["Radius"].default_value = 0.006
    canto = n.S(0.004, 0.05, n.sub(1.0, n.vm("DOT_PRODUCT", bev.outputs[0], geo.outputs["Normal"])))
    suciedad = n.sub(1.0, ao_f)                              # 0 a la vista, 1 en el rincón
    z = n.xyz(P)[2]
    polvo = n.mul(n.S(0.42, 0.04, z), n.add(0.55, n.mul(0.6, n.ruido(Ps, 9.0, 3))))   # el polvo del camino, de las rodillas abajo
    metal_v = 0.0; lisura = lis * 1.0; brillo = 0.0
    pegote = (0.36, 0.28, 0.2)                               # el color de la suciedad

    if i in (METAL, ORO, MALLA, ESCAMAS):
        oro = i == ORO
        martillo = n.voronoi(Ps, 55.0, "Distance")
        rayas = n.ruido(n.escala_v(Ps, (1.0, 1.0, 14.0)), 160.0, 2, 0.4)
        rayas2 = n.ruido(n.escala_v(Ps, (14.0, 1.0, 1.0)), 160.0, 2, 0.4)
        raya = n.S(0.62, 0.7, n.mx(rayas, rayas2))
        manchas = n.ruido(Ps, 14.0, 5, 0.6)
        h = n.add(n.mul(martillo, 0.6), n.mul(raya, -0.25))
        nrm = n.bump(h, 0.22 if i in (METAL, ORO) else 0.1, 0.004, nrm)
        k = n.add(n.mul(n.sub(manchas, 0.5), 0.35), 1.0)                    # el metal no es de un tono
        k = n.add(k, n.mul(canto, 0.45 if not oro else 0.35))               # los cantos, pulidos por el uso
        k = n.add(k, n.mul(raya, 0.18))
        alb = n.cesc(alb, k)
        sucio_m = n.mul(n.S(0.15, 0.7, suciedad), 0.75)
        alb = n.mezcla(alb, n.cesc(n.cmul(alb, (0.55, 0.45, 0.35, 1)), 0.6), sucio_m)   # mugre y óxido en los rincones
        if i == ESCAMAS or i == MALLA: alb = n.cesc(alb, n.lerp(0.55, 1.0, ao_f))
        metal_v = n.sub(1.0, n.mul(sucio_m, 0.7))
        lisura = n.sat(n.add(n.add(lis * 0.75 - 0.12, n.mul(canto, 0.25)), n.mul(n.sub(manchas, 0.5), -0.3)))
        lisura = n.sub(lisura, n.mul(sucio_m, 0.4))
    elif i == CUERO:
        grano = n.voronoi(Ps, 420.0, "Distance")
        arruga = n.ruido(n.escala_v(Ps, (1.0, 1.0, 3.0)), 38.0, 6, 0.65, 0.3)
        h = n.add(n.mul(grano, 0.35), n.mul(arruga, 0.6))
        nrm = n.bump(h, 0.35, 0.003, nrm)
        manchas = n.ruido(Ps, 9.0, 4, 0.6)
        k = n.add(1.0, n.mul(n.sub(manchas, 0.5), 0.5))
        k = n.add(k, n.mul(canto, 0.4))                                      # gastado en los cantos
        k = n.sub(k, n.mul(n.S(0.55, 0.75, arruga), 0.18))
        alb = n.cesc(alb, k)
        alb = n.cesc(alb, n.lerp(0.62, 1.0, ao_f))
        alb = n.mezcla(alb, n.cmul(alb, (0.8, 0.72, 0.62, 1)), n.mul(polvo, 0.6))
        lisura = n.sat(n.add(0.32, n.mul(n.sub(manchas, 0.5), 0.4)))
        lisura = n.add(lisura, n.mul(canto, 0.15))
    elif i in (TELA, LONA, HOJA, PAJA):
        pliegue = n.ruido(n.escala_v(Ps, (1.0, 1.0, 0.22)), 7.0, 3, 0.5, 0.6)   # caen en vertical
        hilo = n.ruido(Ps, 700.0, 1, 0.5)
        tr = n.onda(_uv(n, "UV"), 260.0, "BANDS", "X", 0.0, 0.0)
        tr2 = n.onda(_uv(n, "UV"), 260.0, "BANDS", "Y", 0.0, 0.0)
        h = n.add(n.mul(pliegue, 1.0), n.mul(n.add(tr, tr2), 0.04))
        nrm = n.bump(h, 0.32, 0.03, nrm)
        nrm = n.bump(hilo, 0.08, 0.002, nrm)
        manchas = n.ruido(Ps, 5.0, 5, 0.6)
        k = n.add(1.0, n.mul(n.sub(manchas, 0.5), 0.32))
        k = n.add(k, n.mul(n.sub(pliegue, 0.5), 0.35))                        # las crestas de los pliegues, más claras
        k = n.add(k, n.mul(canto, 0.12))
        alb = n.cesc(alb, k)
        alb = n.cesc(alb, n.lerp(0.58, 1.0, ao_f))
        alb = n.mezcla(alb, n.cmul(alb, (0.82, 0.74, 0.62, 1)), n.mul(polvo, 0.75))  # el bajo, del color del polvo
        lisura = 0.18
    elif i in (MADERA, TRONCOS):
        veta = n.onda(n.escala_v(Ps, (1.0, 1.0, 0.06)), 60.0, "RINGS", "X", 6.0, 3.0)
        golpe = n.voronoi(Ps, 30.0, "Distance")
        nrm = n.bump(n.add(veta, n.mul(golpe, 0.4)), 0.25, 0.003, nrm)
        alb = n.cesc(alb, n.add(0.82, n.mul(veta, 0.3)))
        alb = n.cesc(alb, n.add(1.0, n.mul(canto, 0.25)))
        alb = n.cesc(alb, n.lerp(0.6, 1.0, ao_f))
        lisura = n.add(0.25, n.mul(canto, 0.25))
    elif i == PELAJE and cara is None:
        alb, nrm, lisura = _pelaje_corto(n, P, Ps, alb, nrm)
    elif i == PELAJE:
        alb, nrm, lisura = _pelo(n, P, Ps, alb, nrm, cara)
    elif i == PLUMAS:
        barba_ = n.onda(n.escala_v(Ps, (1.0, 1.0, 0.2)), 300.0, "BANDS", "X", 1.0, 1.0)
        nrm = n.bump(barba_, 0.3, 0.002, nrm)
        alb = n.cesc(alb, n.add(0.78, n.mul(barba_, 0.3)))
        alb = n.cesc(alb, n.lerp(0.6, 1.0, ao_f))
        lisura = 0.25
    elif i == PIEL:
        alb, nrm, lisura = _piel(n, P, Ps, alb, nrm, cara, uv_mh, ao_f, vc.outputs["Color"])
        alb = n.cesc(alb, (0.9, 0.86, 0.84))         # la textura de la matriz × 1,26 dejaba las pieles claras casi blancas
    elif i == LISO:
        alb, lisura = _ojos(n, P, alb, cara, ao_f)
    elif i == FUEGO:
        brillo = 1.0; lisura = 0.0
        alb = n.cesc(alb, n.add(0.85, n.mul(n.ruido(Ps, 25.0, 3), 0.4)))
    elif i == BRILLO:
        brillo = 0.7
    else:
        alb = n.cesc(alb, n.lerp(0.62, 1.0, ao_f))

    if i not in (METAL, ORO, MALLA, ESCAMAS, FUEGO, LISO):
        alb = n.mezcla(alb, n.cmul(alb, (*pegote, 1)), n.mul(n.S(0.3, 0.9, suciedad), 0.35))

    # ── los bordes de cada prenda o pieza (distancia por la malla al borde abierto, «Borde»; «BordeMax»: lo ancha que es)
    ab_ = N("ShaderNodeAttribute"); ab_.attribute_name = "Borde"; ab_.attribute_type = "GEOMETRY"
    am_ = N("ShaderNodeAttribute"); am_.attribute_name = "BordeMax"; am_.attribute_type = "GEOMETRY"
    d = ab_.outputs["Fac"]; dmax = am_.outputs["Fac"]
    if i in (TELA, LONA):
        # ribete bordado: banda más oscura con dos hilos y una fila de puntadas en rombo, del hilo del pueblo
        wb = 0.024
        hay = n.S(0.045, 0.06, dmax)
        banda = n.mul(n.S(wb, wb - 0.002, d), hay)
        hilo1 = n.S(0.0016, 0.0006, n.ab(n.sub(d, 0.0045)))
        hilo2 = n.S(0.0016, 0.0006, n.ab(n.sub(d, wb - 0.004)))
        pto = n.S(0.0042, 0.0026, n.voronoi(n.escala_v(Ps, (1.0, 1.0, 1.0)), 70.0, "Distance", "F1", 0.15))
        pto = n.mul(pto, n.mul(n.S(0.008, 0.01, d), n.S(wb - 0.008, wb - 0.01, d)))
        bord = n.sat(n.mul(n.add(n.mx(hilo1, hilo2), pto), banda))
        rib = cara.ribete if cara is not None else (0.86, 0.66, 0.3)
        alb = n.mezcla(alb, n.cesc(alb, 0.6), n.mul(banda, 0.85))
        alb = n.mezcla(alb, n.cesc((*rib, 1), n.lerp(0.6, 1.0, ao_f)), bord)
        nrm = n.bump(n.add(n.mul(banda, 0.4), bord), 0.5, 0.0015, nrm)
        lisura = n.add(lisura, n.mul(bord, 0.35))
    elif i == CUERO:
        # el canto repujado y la costura: una línea de puntadas a 6 mm del borde
        hay = n.S(0.012, 0.02, dmax)
        surco = n.mul(n.S(0.0012, 0.0004, n.ab(n.sub(d, 0.0095))), hay)
        punt = n.mul(n.S(0.0014, 0.0006, n.ab(n.sub(d, 0.006))), n.S(0.36, 0.2, n.voronoi(Ps, 160.0, "Distance", "F1", 0.0)))
        punt = n.mul(punt, hay)
        alb = n.mezcla(alb, n.cesc(alb, 0.55), surco)
        alb = n.mezcla(alb, n.cmul(alb, (1.9, 1.7, 1.45, 1)), punt)
        alb = n.cesc(alb, n.add(1.0, n.mul(n.S(0.004, 0.0, d), n.mul(hay, 0.25))))
        nrm = n.bump(n.sub(punt, surco), 0.6, 0.0012, nrm)
    elif i in (METAL, ORO):
        # canto vuelto (más claro y liso) y remaches a 1,3 cm del borde
        hay = n.S(0.016, 0.024, dmax)
        filo = n.mul(n.S(0.005, 0.0015, d), hay)
        rv = n.voronoi(Ps, 28.0, "Distance", "F1", 0.0)
        rem = n.mul(n.mul(n.S(0.0055, 0.0035, rv), n.S(0.004, 0.0015, n.ab(n.sub(d, 0.013)))), hay)
        rem = n.sat(n.mul(rem, 1.6))
        domo = n.mul(rem, n.S(0.0055, 0.0, rv))
        alb = n.cesc(alb, n.add(1.0, n.add(n.mul(filo, 0.35), n.mul(domo, 0.6))))
        alb = n.cesc(alb, n.sub(1.0, n.mul(n.sub(rem, domo), 0.5)))
        nrm = n.bump(n.add(n.mul(filo, 0.6), domo), 0.8, 0.002, nrm)
        lisura = n.add(lisura, n.mul(n.add(filo, domo), 0.25))

    # ── los emblemas pintados (calcos): oro con relieve sobre la cara del escudo
    if cara is not None and cara.calcos:
        uc = _uv(n, "Calco"); idn = n.xyz(_uv(n, "CalcoN"))[0]
        for k, (ruta, color, metal_c) in enumerate(cara.calcos):
            im = N("ShaderNodeTexImage"); im.image = _imagen(ruta); im.extension = "CLIP"; im.interpolation = "Cubic"
            L(uc, im.inputs[0])
            sel = n.S(0.5, 0.3, n.ab(n.sub(idn, k + 1.0)))
            a_ = n.mul(im.outputs["Alpha"], sel)
            lum = n.gris(im.outputs["Color"])
            gasto = n.S(0.55, 0.75, n.ruido(Ps, 60.0, 4, 0.6))      # la pintura saltada aquí y allá
            a_ = n.mul(a_, n.sub(1.0, n.mul(gasto, 0.6)))
            col_c = n.cesc((*color, 1), n.add(0.45, n.mul(lum, 0.7)))
            alb = n.mezcla(alb, col_c, a_)
            nrm = n.bump(n.mul(a_, n.add(0.5, n.mul(lum, 0.5))), 0.7, 0.002, nrm)
            metal_v = n.lerp(metal_v, metal_c, a_) if not isinstance(metal_v, float) else n.mul(a_, metal_c)
            lisura = n.lerp(lisura, 0.62, a_)

    # salidas
    e_col = N("ShaderNodeEmission"); e_col.name = "Color"; L(alb, e_col.inputs["Color"])
    vm_ = n.vec(metal_v, lisura, brillo)
    e_met = N("ShaderNodeEmission"); e_met.name = "Metal"; L(vm_, e_met.inputs["Color"])
    bsdf = N("ShaderNodeBsdfDiffuse"); bsdf.name = "Normal"; L(nrm, bsdf.inputs["Normal"])
    # previsualización (los renders de comprobación usan el resultado horneado; esto es solo por si se abre el .blend)
    L(e_col.outputs[0], out.inputs["Surface"])
    m["indice"] = i
    return m


def _pelaje_corto(n, P, Ps, alb, nrm):
    """El pelo corto de un animal (caballo, elefante): a lo largo del cuerpo (y), con remolinos suaves y el brillo del pelo."""
    x, y, z = n.xyz(P)
    hebra = n.ruido(n.vec(n.mul(x, 70.0), n.mul(y, 9.0), n.mul(z, 70.0)), 6.0, 4, 0.6, 0.8)
    musculo = n.ruido(Ps, 2.5, 3, 0.5)
    nrm = n.bump(musculo, 0.35, 0.05, nrm)
    nrm = n.bump(hebra, 0.18, 0.002, nrm)
    alb = n.cesc(alb, n.add(0.85, n.mul(hebra, 0.25)))
    alb = n.cesc(alb, n.add(0.9, n.mul(musculo, 0.2)))
    return alb, nrm, n.add(0.3, n.mul(hebra, 0.2))


def _pelo(n, P, Ps, alb, nrm, cara):
    """Pelo y barba: hebras que salen de la coronilla y bajan (o, en la barba, bajan por la cara)."""
    c = cara.craneo if cara is not None and cara.craneo is not None else Vector((0, 0.02, 1.62))
    q = n.vm("SUBTRACT", P, tuple(c))
    x, y, zz = n.xyz(q)
    azi = n.m("ARCTAN2", x, y)
    r_h = n.m("POWER", n.add(n.mul(x, x), n.mul(y, y)), 0.5)
    pol = n.m("ARCTAN2", r_h, zz)
    # en la cabeza: (azimut, ángulo desde la coronilla); en la barba (por debajo de la boca): (x, z)
    hebra_c = n.ruido(n.vec(n.mul(azi, 30.0), n.mul(pol, 1.6), 0.0), 3.0, 6, 0.7, 0.4)
    hebra_c2 = n.ruido(n.vec(n.mul(azi, 90.0), n.mul(pol, 4.0), 3.0), 3.0, 3, 0.6)
    bx, by, bz = n.xyz(P)
    hebra_b = n.ruido(n.vec(n.mul(bx, 260.0), n.mul(bz, 24.0), n.mul(by, 40.0)), 1.0, 5, 0.6, 0.3)
    en_barba = n.S(-0.07, -0.11, zz) if cara is None else n.S(cara.boca.z + 0.03, cara.boca.z - 0.01, bz)
    hebra = n.lerp(n.lerp(hebra_c, hebra_c2, 0.4), hebra_b, en_barba)
    nrm = n.bump(hebra, 0.8, 0.004, nrm)
    k = n.add(0.6, n.mul(hebra, 0.8))
    alb = n.cesc(alb, k)
    return alb, nrm, n.add(0.22, n.mul(hebra, 0.3))


def _piel(n, P, Ps, alb, nrm, cara, uv_mh, ao_f, tinte):
    """La piel: la de MakeHuman (cara, labios, uñas, pliegues) teñida del color de la tropa, poros, cejas pintadas y sombra de
    barba en los que van afeitados."""
    N = n.N; L = n.L
    if uv_mh:
        mh = N("ShaderNodeTexImage"); mh.image = _imagen(PIEL_MH); mh.interpolation = "Cubic"; L(_uv(n, uv_mh), mh.inputs[0])
        med = _media_piel()
        rel = n.cesc(mh.outputs["Color"], (1 / med[0], 1 / med[1], 1 / med[2]))
        # los labios de la textura son de mujer: más apagados (hacia el gris de su propio relieve)
        g = n.gris(rel)
        rel = n.mezcla(rel, n.vec(g, g, g), 0.35)
        # donde la UV original no existe (piezas de piel añadidas: vendas, cuello de los añadidos), sin la textura
        u, v, _ = n.xyz(_uv(n, uv_mh))
        hay = n.S(0.0, 0.002, n.add(n.ab(u), n.ab(v)))
        rel = n.mezcla((1, 1, 1, 1), rel, hay)
        alb = n.cmul(alb, rel)
    poro = n.ruido(Ps, 900.0, 2, 0.5)
    nrm = n.bump(poro, 0.06, 0.001, nrm)
    alb = n.cesc(alb, n.add(1.0, n.mul(n.sub(n.ruido(Ps, 40.0, 3), 0.5), 0.1)))
    alb = n.cesc(alb, n.lerp(0.72, 1.0, ao_f))
    lisura = n.add(0.28, n.mul(poro, 0.15))
    if cara is None: return alb, nrm, lisura
    rt = getattr(cara, "retrato", None)
    if rt:
        # el detalle del retrato, proyectado: píxel = A·(P − ancla) + b; solo donde la piel mira hacia la cámara del retrato
        im = _imagen(rt["imagen"]); im.colorspace_settings.name = "Non-Color"
        W_, H_ = im.size
        rel_ = n.vm("SUBTRACT", P, n.vec(*rt["ancla"]))
        px = n.add(n.vm("DOT_PRODUCT", rel_, n.vec(*rt["A"][0])), rt["b"][0])
        py = n.add(n.vm("DOT_PRODUCT", rel_, n.vec(*rt["A"][1])), rt["b"][1])
        tx = N("ShaderNodeTexImage"); tx.image = im; tx.interpolation = "Cubic"; tx.extension = "CLIP"
        L(n.vec(n.div(px, float(W_)), n.sub(1.0, n.div(py, float(H_))), 0.0), tx.inputs[0])
        geo_ = N("ShaderNodeNewGeometry")
        mira = n.S(0.2, 0.55, n.vm("DOT_PRODUCT", geo_.outputs["Normal"], n.vec(*rt["hacia"])))
        k_ = n.mul(n.mul(tx.outputs["Alpha"], mira), rt.get("fuerza", 1.0))
        alb = n.mezcla(alb, n.cmul(alb, n.cesc(tx.outputs["Color"], 2.0)), k_)
        # las arrugas del retrato también en el relieve (lo oscuro y estrecho, hundido)
        g_ = n.gris(tx.outputs["Color"])
        nrm = n.bump(n.mul(n.sub(g_, 0.5), k_), 0.25, 0.002, nrm)
    x, y, zz = n.xyz(P)
    ax = n.ab(x)
    (o, r) = cara.ojos[0]
    ox = abs(o.x); oz = o.z; oy = o.y
    delante = n.S(oy + 0.03, oy - 0.0, y)                # solo la cara (no la nuca)
    if cara.cejas is not None and not rt:
        dx = n.sub(ax, ox * 1.04)
        # el arco de la ceja: sube hacia dentro y cae hacia fuera
        arco = n.add(oz + r * 1.55, n.mul(n.mul(dx, dx), -9.0))
        dz = n.sub(zz, n.add(arco, n.mul(dx, -0.12)))
        gk = 0.62 if getattr(cara, "mujer", False) else 1.0                  # las mujeres: cejas más finas y arqueadas
        grosor = n.lerp(r * 0.42 * gk, r * 0.18 * gk, n.S(-r * 0.9, r * 1.6, dx))      # más gruesa por dentro
        ceja = n.mul(n.S(r * 1.65, r * 1.1, n.ab(n.add(dx, -r * 0.2))), n.S(grosor, n.mul(grosor, 0.45), n.ab(dz)))
        pelos = n.ruido(n.vec(n.mul(x, 60.0), n.mul(zz, 600.0), 0.0), 1.0, 2, 0.5)
        ceja = n.mul(n.mul(ceja, n.add(0.55, n.mul(pelos, 0.7))), delante)
        ceja = n.sat(n.mul(ceja, 1.15))
        alb = n.mezcla(alb, (*cara.cejas, 1), ceja)
    # los párpados: la línea de las pestañas en el borde del de arriba (lo que hace que un ojo se lea como ojo de lejos), una
    # más fina abajo, y el pliegue del párpado algo más oscuro
    dvx = n.sub(ax, ox); dvy = n.sub(y, oy); dvz = n.sub(zz, oz)
    dist = n.vm("LENGTH", n.vec(dvx, dvy, dvz))
    frente_ojo = n.S(oy + r * 0.3, oy - r * 0.5, y)
    arriba = n.S(oz - r * 0.35, oz + r * 0.2, zz)
    borde = n.mul(n.S(r * 0.9, r * 1.02, dist), n.S(r * 1.38 if cara.mujer else r * 1.26, r * 1.08, dist))
    pest = n.mul(n.mul(borde, frente_ojo), n.add(n.mul(arriba, 0.9), n.mul(n.sub(1.0, arriba), 0.38)))
    alb = n.mezcla(alb, (*cara.pestanas, 1), n.sat(pest))
    pliegue = n.mul(n.mul(n.S(r * 1.25, r * 1.5, dist), n.S(r * 2.1, r * 1.6, dist)), n.mul(arriba, frente_ojo))
    alb = n.mezcla(alb, n.cmul(alb, (0.8, 0.7, 0.68, 1)), n.mul(pliegue, 0.45 if cara.mujer else 0.3))
    # los labios: algo más de color (más en las mujeres); la textura de MakeHuman los trae casi del color de la piel
    bo = cara.boca
    labios = n.mul(n.S(0.028, 0.018, ax), n.S(0.013, 0.006, n.ab(n.sub(zz, bo.z))))
    labios = n.mul(labios, n.S(bo.y + 0.012, bo.y + 0.002, y))
    if not rt: alb = n.mezcla(alb, n.cmul(alb, (0.92, 0.62, 0.6, 1) if cara.mujer else (0.95, 0.78, 0.74, 1)), n.mul(labios, 0.75))
    if not cara.barba and not getattr(cara, "mujer", False) and not rt:        # (las mujeres, sin sombra de afeitado)
        b = cara.boca; me = cara.menton
        # la sombra de afeitar: de las patillas a la barbilla, por debajo de los pómulos, sin los labios
        mz = n.S(b.z + 0.035, b.z + 0.012, zz)
        bajo = n.S(me.z - 0.035, me.z - 0.005, zz)
        labio = n.mul(n.S(0.03, 0.022, ax), n.S(0.014, 0.006, n.ab(n.sub(zz, b.z))))
        lado_ = n.S(ox + r * 2.6, ox + r * 1.6, ax)
        sombra = n.mul(n.mul(n.mul(mz, bajo), lado_), n.sub(1.0, labio))
        puntos = n.ruido(Ps, 1500.0, 1, 0.5)
        sombra = n.mul(n.mul(sombra, n.add(0.6, n.mul(puntos, 0.6))), delante)
        alb = n.mezcla(alb, n.cmul(alb, (0.72, 0.68, 0.66, 1)), n.mul(sombra, 0.55))
    return alb, nrm, lisura


def _ojos(n, P, alb, cara, ao_f):
    """Los globos: blanco algo rosado hacia los bordes, iris con estrías y anillo oscuro, pupila; un brillo lo da el juego."""
    if cara is None: return alb, 0.6
    (o, r) = cara.ojos[0]
    x, y, zz = n.xyz(P)
    ox = n.mul(n.m("SIGN", x), abs(o.x))
    d = n.vm("NORMALIZE", n.vec(n.sub(x, ox), n.sub(y, o.y), n.sub(zz, o.z)))
    dx, dy, dz = n.xyz(d)
    # hacia delante y un poco hacia dentro (mirada al frente)
    fw = Vector((0.0, -1.0, -0.05)).normalized()
    c = n.add(n.add(n.mul(dx, fw.x), n.mul(dy, fw.y)), n.mul(dz, fw.z))
    ang = n.m("ARCCOSINE", n.m("MINIMUM", n.m("MAXIMUM", c, -1.0), 1.0))
    iris_r, pupila_r = 0.56, 0.22
    blanco = n.mezcla((0.96, 0.94, 0.91, 1), (0.84, 0.68, 0.64, 1), n.S(1.0, 1.7, ang))
    azi = n.m("ARCTAN2", dx, dz)
    estria = n.ruido(n.vec(n.mul(azi, 12.0), n.mul(ang, 6.0), 0.0), 2.0, 3, 0.6)
    ic = cara.iris
    iris = n.cesc((ic[0], ic[1], ic[2], 1), n.add(0.65, n.mul(estria, 0.8)))
    iris = n.mezcla(iris, n.cesc((ic[0], ic[1], ic[2], 1), 1.6), n.S(iris_r * 0.75, pupila_r, ang))   # más claro junto a la pupila
    iris = n.mezcla(iris, (0.05, 0.04, 0.035, 1), n.S(iris_r * 0.82, iris_r, ang))                     # el anillo
    col = n.mezcla(iris, blanco, n.S(iris_r * 0.97, iris_r * 1.04, ang))
    col = n.mezcla((0.015, 0.012, 0.01, 1), col, n.S(pupila_r * 0.9, pupila_r * 1.1, ang))
    cerca = n.S(r * 1.3, r * 1.05, n.vm("LENGTH", n.vec(n.sub(x, ox), n.sub(y, o.y), n.sub(zz, o.z))))
    col = n.mezcla(alb, col, cerca)
    col = n.cesc(col, n.lerp(0.7, 1.0, ao_f))           # el párpado le echa sombra (menos: con más, el ojo era un punto negro)
    return col, 0.85


# ───────────────────────── hornear ─────────────────────────

def _escena_cycles(muestras):
    esc = bpy.context.scene
    esc.render.engine = "CYCLES"
    esc.cycles.device = "CPU"
    esc.cycles.samples = muestras
    esc.cycles.use_denoising = False
    esc.render.bake.margin = 8
    esc.render.bake.margin_type = "EXTEND"
    esc.render.bake.use_clear = True
    esc.render.bake.use_selected_to_active = False
    esc.render.bake.target = "IMAGE_TEXTURES"
    return esc


def _salida(mats, cual):
    for m in mats:
        nt = m.node_tree
        out = nt.nodes["Salida"]; src = nt.nodes[cual]
        for l in list(out.inputs["Surface"].links): nt.links.remove(l)
        nt.links.new(src.outputs[0], out.inputs["Surface"])


def _px(im):
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
    return a.reshape(im.size[1], im.size[0], 4)


def _guardar(arr, ruta, alfa=False):
    h, w = arr.shape[:2]
    im = bpy.data.images.new("tmp_guardar", w, h, alpha=alfa, float_buffer=False)
    im.colorspace_settings.name = "Non-Color"
    im.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    im.filepath_raw = ruta; im.file_format = "PNG"
    im.save()
    bpy.data.images.remove(im)


def bordes(ob, tope=0.08):
    """De cada vértice, la distancia (por las aristas) al borde abierto más cercano de su pieza («Borde», hasta «tope») y lo
    ancha que es su pieza (la mayor de sus distancias, «BordeMax»): con eso se pintan ribetes, costuras y cantos."""
    import heapq
    me = ob.data
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    dist = [tope] * len(bm.verts)
    cola = []
    for e in bm.edges:
        if len(e.link_faces) == 1:
            for v in e.verts:
                if dist[v.index] > 0: dist[v.index] = 0.0; cola.append((0.0, v.index))
    heapq.heapify(cola)
    vec = [[(e.other_vert(v).index, e.calc_length()) for e in v.link_edges] for v in bm.verts]
    while cola:
        dd, i = heapq.heappop(cola)
        if dd > dist[i]: continue
        for j, l in vec[i]:
            nd = dd + l
            if nd < dist[j]: dist[j] = nd; heapq.heappush(cola, (nd, j))
    # lo ancha que es cada pieza (componente conexa)
    comp = [-1] * len(bm.verts); maxi = []
    for v in bm.verts:
        if comp[v.index] >= 0: continue
        c = len(maxi); pila = [v.index]; comp[v.index] = c; mx = 0.0
        while pila:
            i = pila.pop(); mx = max(mx, dist[i])
            for j, _ in vec[i]:
                if comp[j] < 0: comp[j] = c; pila.append(j)
        maxi.append(mx)
    bm.free()
    a = me.attributes.new("Borde", "FLOAT", "POINT"); b = me.attributes.new("BordeMax", "FLOAT", "POINT")
    a.data.foreach_set("value", dist); b.data.foreach_set("value", [maxi[c] for c in comp])


def desde_materiales(ob, mapa):
    """Para las figuras que no salen de Pieza (el grifo): les pone las capas que espera hornear() a partir de sus materiales.
    mapa: nombre del material (sin prefijo ni «.001») → (índice de textura, tinte). Aplica los modificadores."""
    ctx = bpy.context
    for o in ctx.view_layer.objects: o.select_set(False)
    ob.select_set(True); ctx.view_layer.objects.active = ob
    for md in list(ob.modifiers):
        try: bpy.ops.object.modifier_apply(modifier=md.name)
        except Exception: ob.modifiers.remove(md)
    me = ob.data
    for l in list(me.uv_layers): me.uv_layers.remove(l)
    uv = me.uv_layers.new(name="UV"); tx = me.uv_layers.new(name="Textura")
    col = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
    nombres = [((m.name.split("_", 1)[1] if "_" in m.name else m.name).split(".")[0]) if m else "" for m in me.materials]
    for p in me.polygons:
        i, tinte = mapa.get(nombres[p.material_index] if p.material_index < len(nombres) else "", (16, (0.6, 0.6, 0.6)))
        n = p.normal; ax = max(range(3), key=lambda k: abs(n[k]))
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            a, b = [co[k] for k in range(3) if k != ax]
            k_ = 4.0 if i == 29 else 1.5
            uv.data[li].uv = (a * k_, b * k_); tx.data[li].uv = (i, 0)
            col.data[li].color = (tinte[0], tinte[1], tinte[2], 1.0)
    me.materials.clear()


def hornear(obs, tid, carpeta, tam=2048, cara=None, semilla=1, muestras=12, tam_metal=None):
    """Hornea las texturas de las piezas «obs» (todas en un atlas) en <carpeta>/<tid>_color/_normal/_metal.png y las deja
    listas para exportar: una sola UV (el atlas), sin color de vértice y con un material «<tid>» que usa esas texturas."""
    tam_metal = tam_metal or tam // 2
    esc = _escena_cycles(muestras)
    t1 = time.time()
    for o in obs: bordes(o)
    atlas(obs, cara)
    # la UV original de la piel de MakeHuman (la que no es ninguna de las nuestras)
    uv_mh = None
    for o in obs:
        for l in o.data.uv_layers:
            if l.name not in ("UV", "Textura", "Atlas", "Calco", "CalcoN"): uv_mh = l.name
    # materiales por textura (compartidos entre piezas)
    mats = {}
    for o in obs:
        me = o.data; idx = _indice(me)
        usados = sorted(set(idx))
        me.materials.clear()
        for i in usados:
            if i not in mats: mats[i] = material(i, cara, uv_mh, semilla)
            me.materials.append(mats[i])
        pos = {i: k for k, i in enumerate(usados)}
        for p, i in zip(me.polygons, idx): p.material_index = pos[i]
        at = me.uv_layers["Atlas"]; me.uv_layers.active = at; at.active_render = True
    for o in bpy.context.view_layer.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]

    def una(nombre, tipo, cual, t, muestras_):
        im = bpy.data.images.new("%s_%s" % (tid, nombre), t, t, alpha=False, float_buffer=True)
        im.colorspace_settings.name = "Non-Color"
        for m in mats.values():
            nt = m.node_tree
            nd = nt.nodes.get("Destino") or nt.nodes.new("ShaderNodeTexImage")
            nd.name = "Destino"; nd.image = im; nd.interpolation = "Linear"
            u = nt.nodes.get("UVAtlas") or nt.nodes.new("ShaderNodeUVMap"); u.name = "UVAtlas"; u.uv_map = "Atlas"
            if not nd.inputs[0].links: nt.links.new(u.outputs[0], nd.inputs[0])
            nt.nodes.active = nd
        if cual: _salida(mats.values(), cual)
        esc.cycles.samples = muestras_
        t2 = time.time()
        if tipo == "NORMAL":
            esc.render.bake.normal_space = "TANGENT"
            bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT", margin=8, margin_type="EXTEND", use_clear=True)
        else:
            bpy.ops.object.bake(type="EMIT", margin=8, margin_type="EXTEND", use_clear=True)
        log(tid, nombre, "%dpx" % t, "%.0fs" % (time.time() - t2))
        return im

    im_c = una("color", "EMIT", "Color", tam, muestras)
    im_m = una("metal", "EMIT", "Metal", tam_metal, max(4, muestras // 2))
    im_n = una("normal", "NORMAL", "Normal", tam, 4)
    os.makedirs(carpeta, exist_ok=True)
    c = _px(im_c); c[..., 3] = 1.0
    _guardar(np.clip(c, 0, 1), os.path.join(carpeta, tid + "_color.png"))
    nn = _px(im_n); nn[..., 3] = 1.0
    _guardar(np.clip(nn, 0, 1), os.path.join(carpeta, tid + "_normal.png"))
    mm = _px(im_m)
    # R metal, G y B: brillo propio (fuego), A lisura (como el _metal de los héroes: R = metal, A = lisura)
    met = np.stack([mm[..., 0], mm[..., 2], mm[..., 2], mm[..., 1]], axis=-1)
    _guardar(np.clip(met, 0, 1), os.path.join(carpeta, tid + "_metal.png"), alfa=True)
    for im in (im_c, im_m, im_n): bpy.data.images.remove(im)

    # listo para exportar: solo el atlas, sin colores de vértice, con un material sencillo con las texturas (para verlo)
    mat = material_final(tid, carpeta)
    for o in obs:
        me = o.data
        for l in [l for l in me.uv_layers if l.name != "Atlas"]: me.uv_layers.remove(l)
        me.uv_layers["Atlas"].name = "UV"
        for a in [a for a in me.color_attributes]: me.color_attributes.remove(a)
        for nm_ in ("Borde", "BordeMax"):
            if me.attributes.get(nm_): me.attributes.remove(me.attributes[nm_])
        me.materials.clear(); me.materials.append(mat)
        for p in me.polygons: p.material_index = 0
    for m in mats.values(): bpy.data.materials.remove(m)
    log(tid, "horneada en %.0fs" % (time.time() - t1))
    return mat


def material_final(tid, carpeta):
    """Un material de Blender con las tres texturas, para los renders de comprobación (lo mismo que verá el juego)."""
    m = bpy.data.materials.new(tid); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    N = nt.nodes.new; L = nt.links.new
    out = N("ShaderNodeOutputMaterial"); b = N("ShaderNodeBsdfPrincipled"); L(b.outputs[0], out.inputs[0])
    def carga(suf, color):
        im = bpy.data.images.load(os.path.join(carpeta, tid + suf + ".png"), check_existing=False)
        im.colorspace_settings.name = "sRGB" if color else "Non-Color"
        t = N("ShaderNodeTexImage"); t.image = im; return t
    tc = carga("_color", True); tn = carga("_normal", False); tm = carga("_metal", False)
    L(tc.outputs[0], b.inputs["Base Color"])
    nm = N("ShaderNodeNormalMap"); L(tn.outputs[0], nm.inputs["Color"]); L(nm.outputs[0], b.inputs["Normal"])
    sep = N("ShaderNodeSeparateColor"); L(tm.outputs[0], sep.inputs[0])
    k = N("ShaderNodeMath"); k.operation = "MULTIPLY"; k.inputs[1].default_value = 0.55; L(sep.outputs[0], k.inputs[0])
    L(k.outputs[0], b.inputs["Metallic"])
    inv = N("ShaderNodeMath"); inv.operation = "MULTIPLY_ADD"; inv.inputs[1].default_value = -0.62; inv.inputs[2].default_value = 1.0
    L(tm.outputs["Alpha"], inv.inputs[0]); L(inv.outputs[0], b.inputs["Roughness"])
    L(tc.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 0.0
    return m
