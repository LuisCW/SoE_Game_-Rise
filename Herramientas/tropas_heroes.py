# -*- coding: utf-8 -*-
"""
Los héroes sin modelo del autor, hechos con las piezas de las tropas (blender_tropas.py) pero a su nivel: cuerpo de MakeHuman con
la cara ajustada a su retrato (retrato_cara.py) y el detalle del retrato pintado en la piel (detalle_retrato.py), más triángulos,
texturas de 4096, melenas de verdad que caen sobre los hombros, trenzas, recogidos, joyas, y el vestuario y las armas de su
retrato (Imagenes/<nombre>.png). Lo que no está en el retrato (qué lleva en la otra mano, el color de la espalda) es propuesta.

No se ejecuta solo: blender_tropas.py lo carga con «--heroes id,id» (exec en sus globales: usa sus funciones y su estado).
"""
import math
from mathutils import Vector, Matrix

# ───────────────────────── pelo largo ─────────────────────────

def _cabeza_marco():
    """Centro, radios y giro del elipsoide del pelo (el de _cabeza_punto con k = 1)."""
    c = Vector((CC.x, CC.y + 0.002, CC.z - 0.004))
    r = Vector((RC * EC[0] * 1.13, RC * EC[1] * 1.13, RC * 1.13))
    return c, r, Matrix.Rotation(math.radians(-12), 3, "X")


def _tope_heroe(ph, mujer):
    """El nacimiento del pelo (desde la coronilla); ph −90° es delante."""
    return math.radians((92 + 32 * math.sin(ph)) if mujer else (88 + 30 * math.sin(ph)))


def _empuja(p, margen, frente_hombro):
    """El punto p fuera de la cabeza, del cuello y del torso (con «margen» de ropa); si cae sobre el hombro, resbala hacia
    delante o hacia atrás (frente_hombro: hacia delante), como el pelo de verdad, en vez de saltar hacia fuera."""
    c, r, Rm = _cabeza_marco()
    q = Rm.transposed() @ (p - c)
    s = math.sqrt((q.x / r.x) ** 2 + (q.y / r.y) ** 2 + (q.z / r.z) ** 2)
    kmin = 1.02
    if s < kmin and s > 1e-6:
        p = c + Rm @ (q * (kmin / s))
    # el cuello: un cilindro de la base del cuello a la cabeza
    cu0 = H["neck_01"]; cu1 = H["head"]
    if cu0.z - 0.04 < p.z < cu1.z + 0.02:
        cy = cu0.y + (cu1.y - cu0.y) * max(0.0, min(1.0, (p.z - cu0.z) / max(1e-3, cu1.z - cu0.z)))
        d = Vector((p.x, p.y - cy, 0)); rn = 0.062 + margen
        if d.length < rn:
            d = d.normalized() if d.length > 1e-5 else Vector((0, 1, 0))
            p = Vector((d.x * rn, cy + d.y * rn, p.z))
    # el torso: la elipse de la sección a esa altura; dentro, resbala por delante o por detrás
    z_top = Z(1.47)
    if p.z < z_top:
        try:
            cy, rx, ry = anillo(p.z)
            _, rr = anillo_polar(p.z); ryb = rr[NS // 4]
        except Exception:
            return p
        rx += margen; ryf = ry + margen; ryb += margen
        dx = p.x; dy = p.y - cy
        ryl = ryf if dy < 0 else ryb
        if (dx / rx) ** 2 + (dy / ryl) ** 2 < 1.0:
            if abs(dx) >= rx: return p
            lado_ = -1 if (frente_hombro if abs(dx) > rx * 0.45 else dy < 0) else 1
            ryl = ryf if lado_ < 0 else ryb
            p = Vector((p.x, cy + lado_ * ryl * math.sqrt(max(0.0, 1 - (dx / rx) ** 2)), p.z))
    return p


def camino_pelo(rr, th0, ph0, ph1, largo, margen=0.02, ondas=0.0, delante=False, capa=1.03, paso=0.028, mujer=False):
    """Los puntos de un mechón largo: de la raíz (th0, ph0) por el cuero cabelludo hasta dejar la cabeza (hacia ph1), y de
    ahí cae, apartándose de la cabeza, el cuello y los hombros. Devuelve la lista de puntos."""
    th1 = max(_tope_heroe(ph1, mujer) + rr.uniform(0.04, 0.14), math.radians(100))
    pts = []
    nn = max(3, int((th1 - th0) / 0.22) + 2)
    for k in range(nn):
        u = k / (nn - 1)
        th = th0 + (th1 - th0) * u
        ph = ph0 + (ph1 - ph0) * (1 - (1 - u) ** 2)
        pts.append(_cabeza_punto(th, ph, capa + 0.01 * math.sin(math.pi * u)))
    # el resto cae: sale algo hacia fuera de la cabeza y la gravedad lo dobla
    c, r, Rm = _cabeza_marco()
    p = pts[-1]
    fuera = Vector((p.x - c.x, p.y - c.y, 0))
    fuera = fuera.normalized() if fuera.length > 1e-5 else Vector((0, 1, 0))
    d = (fuera * 0.35 + Vector((0, -0.25 if delante else 0.0, -1.0))).normalized()
    hecho = 0.0
    lateral = Vector((-fuera.y, fuera.x, 0))
    fase = rr.uniform(0, 6.28); lam = rr.uniform(0.07, 0.11)
    while hecho < largo:
        d = (d + Vector((0, 0, -0.35))).normalized()
        q = p + d * paso
        if ondas: q += lateral * (ondas * 0.01 * (math.sin(fase + (hecho + paso) / lam * 6.28) - math.sin(fase + hecho / lam * 6.28)))
        q = _empuja(q, margen, delante)
        d = (q - p).normalized() if (q - p).length > 1e-6 else d
        p = q; pts.append(p); hecho += paso
    return pts


def melena(m, col, largo=0.25, n=150, ondas=0.6, delante=0.35, margen=0.025, raya=True, ancho=(0.03, 0.045), mujer=False,
           mechas=None, flequillo=0, calvo=0.0):
    """Pelo largo suelto: mechones que nacen por todo el cuero cabelludo (raya en medio si «raya»), se peinan hacia los lados y
    hacia atrás y caen sobre los hombros y la espalda («delante»: la parte de los laterales que cae por delante de los
    hombros). mechas: [(color, proporción)] de reflejos."""
    rr = m.rng
    if not calvo: _casquete_pelo(m, ("Pelaje", mul(col, 0.7)))
    ctr = lambda p: (p - Vector((CC.x, CC.y, CC.z - 0.03))).normalized()
    if calvo: raya = False          # (calvo: ángulo desde la coronilla donde empieza el pelo; la coronilla, piel)
    for i in range(n):
        if raya and i < n * 0.28:      # los de la raya: nacen junto a ella y se peinan a un lado
            s = 1 if i % 2 else -1
            ph0 = -math.pi / 2 + s * rr.uniform(0.02, 0.08); th0 = rr.uniform(0.04, 0.55)
            ph1 = -math.pi / 2 + s * rr.uniform(0.75, 1.45)
        else:
            ph0 = rr.uniform(-math.pi, math.pi)
            if abs(ph0 + math.pi / 2) < math.radians(50) and raya: ph0 += math.copysign(math.radians(50), ph0 + math.pi / 2)
            th0 = rr.uniform(0.05, _tope_heroe(ph0, mujer) * 0.8) if not calvo else rr.uniform(calvo, max(calvo + 0.05, _tope_heroe(ph0, mujer) * 0.92))
            if calvo and abs(ph0 + math.pi / 2) < math.radians(60): continue      # la frente despejada
            ph1 = ph0 + rr.uniform(-0.15, 0.15)
            if abs(ph1 + math.pi / 2) < math.radians(45): ph1 = -math.pi / 2 + math.copysign(math.radians(45), ph1 + math.pi / 2)
        lado_ = abs(abs(ph1 + math.pi / 2) - math.pi / 2) < math.radians(40)     # cae por los lados
        dl = lado_ and rr.random() < delante
        L = largo * rr.uniform(0.8, 1.1) * (0.85 if dl else 1.0)
        capa = 1.02 + 0.03 * (1 - th0 / 1.6) + rr.uniform(0, 0.012)
        pts = camino_pelo(rr, th0, ph0, ph1, L, margen, ondas, dl, capa, mujer=mujer)
        c_ = mul(col, rr.uniform(0.82, 1.12))
        if mechas:
            for cm, pr in mechas:
                if rr.random() < pr: c_ = mul(cm, rr.uniform(0.9, 1.1))
        hueso_ = "neck_01" if L > 0.1 else "head"
        with m.hueso(hueso_, "rigido", cubre=False):
            mechon(m, pts, rr.uniform(*ancho), rr.uniform(0.005, 0.008), ("Pelaje", c_), ctr)
    for i in range(flequillo):        # mechones sueltos que caen sobre la frente
        s = rr.choice((-1, 1))
        ph0 = -math.pi / 2 + s * rr.uniform(0.05, 0.4); th0 = rr.uniform(0.3, 0.6)
        pts = [_cabeza_punto(th0 + (math.radians(95) - th0) * k / 5, ph0 + s * 0.08 * k / 5, 1.04 + 0.012 * math.sin(k / 5 * math.pi)) for k in range(6)]
        with m.hueso("head", "rigido", cubre=False):
            mechon(m, pts, rr.uniform(0.018, 0.028), 0.005, ("Pelaje", mul(col, rr.uniform(0.85, 1.05))), ctr)


def trenza(m, pts, r0, col, remate=None, hueso_="neck_01", r1=None):
    """Una trenza a lo largo de los puntos: lóbulos alternos (a un lado y a otro), más finos hacia la punta, y un remate."""
    r1 = r1 if r1 is not None else r0 * 0.6
    L = sum((b - a).length for a, b in zip(pts, pts[1:]))
    n = max(4, int(L / (r0 * 1.5)))
    # reparto uniforme por la polilínea
    def en(t):
        obj = t * L; acc = 0.0
        for a, b in zip(pts, pts[1:]):
            l = (b - a).length
            if acc + l >= obj: return a.lerp(b, (obj - acc) / max(l, 1e-6)), (b - a).normalized()
            acc += l
        return pts[-1], (pts[-1] - pts[-2]).normalized()
    with m.hueso(hueso_, "rigido", cubre=False):
        for k in range(n):
            u = k / (n - 1)
            p, t = en(u)
            s_ = 1 if k % 2 else -1
            lat = t.cross(Vector((0, 0, 1)))
            lat = lat.normalized() if lat.length > 1e-4 else Vector((1, 0, 0))
            rk = r0 + (r1 - r0) * u
            q = p + lat * (s_ * rk * 0.35)
            # cada lóbulo, un elipsoide alargado a lo largo de la trenza e inclinado hacia su lado
            eje = (t + lat * s_ * 0.6).normalized()
            rot = Vector((0, 0, 1)).rotation_difference(eje).to_euler()
            m.nueva()
            M_ = rot.to_matrix()
            aros = []
            for j in range(5):
                zz = -1 + 2 * j / 4
                rad = rk * math.sqrt(max(0.05, 1 - zz * zz))
                aros.append([q + M_ @ Vector((rad * math.cos(a_), rad * math.sin(a_), zz * rk * 1.5))
                             for a_ in [2 * math.pi * (i + 0.5) / 6 for i in range(6)]])
            m.tubo(aros, ("Pelaje", mul(col, 0.92 + 0.12 * (k % 2))), cerrar=(True, True))
        if remate:
            p, t = en(1.0)
            m.cil(p.x, p.y, p.z - 0.008, r1 * 1.1, 0.016, remate, seg=8)


def camino_trenza(m, th0, ph0, largo, delante=False, margen=0.03, mujer=False):
    """La polilínea de una trenza que nace en (th0, ph0) y cae (como un mechón, sin ondas)."""
    return camino_pelo(m.rng, th0, ph0, ph0, largo, margen, 0.0, delante, 1.05, paso=0.03, mujer=mujer)


def recogido(m, col, moño=(115, 90), rizos=4):
    """Pelo recogido hacia atrás en un moño bajo (Alessia): los mechones van por la cabeza hasta el moño; el moño, vueltas de
    mechón; unos rizos sueltos en las sienes."""
    rr = m.rng
    _casquete_pelo(m, ("Pelaje", mul(col, 0.7)))
    thb, phb = math.radians(moño[0]), math.radians(moño[1])
    B = _cabeza_punto(thb, phb, 1.06)
    ctr = lambda p: (p - Vector((CC.x, CC.y, CC.z - 0.02))).normalized()
    with m.hueso("head", "rigido", cubre=False):
        for i in range(120):
            ph0 = rr.uniform(-math.pi, math.pi)
            th0 = _tope_heroe(ph0, True) + rr.uniform(-0.04, 0.03)
            # del nacimiento al moño, por la superficie (interpolando ángulos por el camino corto)
            dph = (phb - ph0 + math.pi) % (2 * math.pi) - math.pi
            pts = []
            for k in range(7):
                u = k / 6
                th = th0 + (thb - th0) * u - math.sin(math.pi * u) * 0.35 * (1 if abs(dph) > 1.0 else 0.3)
                pts.append(_cabeza_punto(max(0.05, th), ph0 + dph * u, 1.025 + 0.02 * math.sin(math.pi * u) + rr.uniform(0, 0.006)))
            mechon(m, pts, rr.uniform(0.022, 0.032), 0.005, ("Pelaje", mul(col, rr.uniform(0.85, 1.1))), ctr)
        # el moño: vueltas de mechón alrededor de B, mirando hacia atrás y abajo
        n_ = (B - Vector((CC.x, CC.y, CC.z))).normalized()
        u_ = n_.cross(Vector((0, 0, 1))).normalized(); v_ = n_.cross(u_).normalized()
        for j in range(9):
            r = 0.03 + 0.012 * rr.random(); a0 = rr.uniform(0, 6.28); off = n_ * (0.012 + 0.012 * (j % 3))
            pts = [B + off + (u_ * math.cos(a0 + 1.1 * k) + v_ * math.sin(a0 + 1.1 * k)) * r * (1 - 0.15 * k / 6) for k in range(7)]
            mechon(m, pts, 0.03, 0.01, ("Pelaje", mul(col, rr.uniform(0.85, 1.1))), lambda p, B=B: (p - B + n_ * 0.02).normalized())
        # los rizos de las sienes
        for s in (-1, 1):
            for j in range(rizos // 2):
                ph = -math.pi / 2 + s * rr.uniform(1.0, 1.3); th = _tope_heroe(ph, True)
                p0 = _cabeza_punto(th, ph, 1.02)
                pts = [p0 + Vector((s * 0.006 * math.sin(k * 1.4), -0.004 * math.cos(k * 1.4), -0.016 * k)) for k in range(7)]
                mechon(m, pts, 0.012, 0.004, ("Pelaje", mul(col, 0.95)), lambda p: Vector((s, -0.5, 0)).normalized())


# ───────────────────────── joyas y tocados ─────────────────────────

def diadema(m, mat, th=0.62, abre=1.25, joya=None, alto=0.012):
    """Una diadema que cruza la cabeza de oreja a oreja (por delante, a th de la coronilla), con su joya en el centro."""
    with m.hueso("head", "rigido", cubre=False):
        pts = [_cabeza_punto(th + 0.35 * abs(t) ** 2, -math.pi / 2 + t * abre, 1.045) for t in [-1 + 2 * k / 14 for k in range(15)]]
        aros = []
        for k, p in enumerate(pts):
            t = (pts[min(k + 1, 14)] - pts[max(k - 1, 0)]).normalized()
            f = (p - CC).normalized(); f = (f - t * f.dot(t)).normalized(); s = t.cross(f)
            h_ = alto * (1.0 + 0.6 * math.exp(-((k - 7) / 3.0) ** 2))
            aros.append([p + s * (h_ * math.cos(a)) + f * (0.003 * math.sin(a)) for a in [2 * math.pi * j / 6 for j in range(6)]])
        m.nueva(); m.tubo(aros, mat, cerrar=(True, True))
        if joya:
            p = pts[7]; f = (p - CC).normalized()
            q = p + f * 0.006
            m.esfera(q.x, q.y, q.z, 0.009, joya, seg=8, anillos=5, sz=1.2)


def corona_rayos(m, mat, th=0.5, n=11, alto=0.05):
    """La corona de Cyrus: un aro ancho de oro con rayos (el sol de Zahar) y un disco al frente."""
    with m.hueso("head", "rigido", cubre=False):
        aros = []
        for j in range(25):
            ph = 2 * math.pi * j / 24
            aros.append(ph)
        anillo_ = [_cabeza_punto(th + 0.06, ph, 1.07) for ph in aros]
        for k in range(24):
            a, b = anillo_[k], anillo_[(k + 1) % 24]
            m.barra(tuple(a), tuple(b), 0.016, mat, seg=4)
        for k in range(n):
            ph = -math.pi / 2 + (k - (n - 1) / 2) * (math.pi * 1.4 / n)
            p = _cabeza_punto(th + 0.06, ph, 1.08); f = (p - CC).normalized()
            q = p + Vector((0, 0, alto * (1.2 if k == n // 2 else 0.75))) + f * 0.012
            m.barra(tuple(p), tuple(q), 0.012, mat, 0.003, seg=4)
        p = _cabeza_punto(th + 0.04, -math.pi / 2, 1.1)
        m.esfera(p.x, p.y - 0.005, p.z, 0.018, mat, seg=10, anillos=5, sz=0.5)


def pendientes(m, mat, r=0.006, cae=0.012):
    """Aretes: un aro bajo cada lóbulo (las orejas, a los lados del cráneo a la altura de los ojos y algo detrás)."""
    o, rad = OJOS[0]
    with m.hueso("head", "rigido", cubre=False):
        for s in (-1, 1):
            p = Vector((s * RC * EC[0] * 0.98, CC.y + 0.006, o.z - 0.045))
            m.barra(tuple(p), tuple(p + Vector((0, 0, -cae))), 0.003, mat, seg=4)
            m.esfera(p.x, p.y, p.z - cae - r, r, mat, seg=8, anillos=4)


def brazalete(m, lr, mat, desde=0.15, hasta=0.3, hueso_="upperarm"):
    miembro(m, hueso_ + "_" + lr, mat, 0.016, desde, hasta)


def remate_sol(m, z):
    """El remate del bastón de Nadia: el disco solar de oro entre dos cuernos."""
    o = ("Oro", (0.95, 0.75, 0.3))
    m.cil(0, 0, z - 0.02, 0.022, 0.04, o, seg=8)
    with m.en(0, 0, z + 0.06, rx=90):
        m.cil(0, 0, -0.006, 0.05, 0.012, o, seg=16)
    for s in (-1, 1):
        m.barra((0, 0, z + 0.01), (s * 0.06, 0, z + 0.07), 0.012, o, 0.004, seg=4)


# ───────────────────────── los héroes ─────────────────────────
# (colores de los retratos; ORO, BRONCE, tela(), cuero(), metal() son los de blender_tropas)

def h_draven(m, a, C):
    """Marcus Draven, general del Imperio: coraza negra con el águila y filos de oro, pteruges de cuero, capa negra larga,
    brazales de oro, melena negra ondulada hasta los hombros; el gran escudo negro con el águila dorada y el gladius."""
    p = piel_(hx("#b88a6a")); negro = metal((0.07, 0.07, 0.08)); oro = ORO; ro = tela((0.3, 0.05, 0.05))
    cuerpo(m, p, fornido=1.06); pies(m, cuero((0.12, 0.1, 0.09)), alto=0.32)
    for s in (1, -1): greba(m, s, negro)
    camisa(m, ro, mangas=0.4); falda(m, ro, abajo=0.68)
    with m.hueso("pelvis", "falda"):         # pteruges: tiras de cuero negro con remate de oro
        for k in range(11):
            ang = math.radians(-80 + k * 16)
            x = math.sin(ang) * 0.17; y = YT - math.cos(ang) * 0.13
            m.caja(x, y, 0.77, 0.04, 0.012, 0.2, cuero((0.08, 0.07, 0.07)), rot=math.degrees(ang))
            m.caja(x, y - 0.002 * math.cos(ang), 0.68, 0.042, 0.014, 0.018, oro, rot=math.degrees(ang))
    with m.hueso("spine_03", "columna"):
        tronco(m, negro, 0.034, 0.95, 1.45, paso=0.04)                     # la coraza
        tronco(m, oro, 0.04, 0.95, 0.975, paso=0.025)                      # filos de oro
        tronco(m, oro, 0.04, 1.425, 1.45, paso=0.025)
    hombreras(m, negro, n=3, extra=0.04)
    with m.hueso("spine_03", "rigido", cubre=False):                     # el águila y los medallones del pecho
        c = frente(0.0, 1.3, 0.045)
        for s in (-1, 1):
            m.barra(tuple(c), tuple(c + Vector((s * 0.09, -0.004, 0.035))), 0.022, oro, 0.008, seg=4)
        m.esfera(c.x, c.y, c.z, 0.018, oro, seg=8, anillos=4, sz=0.6)
        for x in (-0.07, 0.07):
            q = frente(x, 1.12, 0.045); m.esfera(q.x, q.y, q.z, 0.014, oro, seg=8, anillos=4, sz=0.4)
    cinturon(m, cuero((0.1, 0.08, 0.07)), 0.95, 0.05, oro)
    for lr in "lr": miembro(m, "lowerarm_" + lr, oro, 0.02, 0.5, 0.95)
    capa(m, tela((0.035, 0.035, 0.04)), largo=1.0, ancho=0.24)
    cejas(m, (0.06, 0.05, 0.045))
    melena(m, (0.045, 0.04, 0.038), largo=0.2, n=150, ondas=0.9, delante=0.45, margen=0.045)
    def ave(m_, g):
        for s in (-1, 1):
            m_.barra((0.02, 0.0, g + 0.004), (0.16, s * 0.15, g + 0.004 - 0.01), 0.035, ORO, 0.014, seg=4)
        m_.barra((-0.06, 0, g + 0.004), (0.18, 0, g + 0.004), 0.034, ORO, 0.022, seg=4)
        m_.esfera(0.2, 0, g + 0.004, 0.03, ORO, seg=8, anillos=4, sz=0.4)
    escudo_curvo(m, 0.44, 0.82, 0.34, ("Madera", (0.06, 0.06, 0.065)), ORO, ORO, emblema=ave)
    espada(a, 0.56, 0.065)


def h_alessia(m, a, C):
    """Alessia, sacerdotisa del Imperio: túnica roja larga bajo la palla de lino crudo con orla de oro, brazaletes y ajorcas de
    oro, pelo negro recogido en moño bajo con diadema de oro, aretes de perla y su vara."""
    p = piel_(hx("#e2b89c")); rojo = tela((0.48, 0.07, 0.06)); lino = tela(hx("#e6dcc6"))
    cuerpo(m, p); sandalias(m, p, cuero((0.5, 0.35, 0.18)))
    camisa(m, rojo, mangas=0.55); falda(m, rojo, abajo=0.04, arriba=1.0, vuelo=0.1)
    # la palla: cae del hombro izquierdo cruzando el pecho hasta la cadera derecha, y de ahí al bajo
    with m.hueso("spine_03", "piel", cubre=False), m.ajuste():
        for sup in (frente, espalda):
            filas = []
            for i in range(9):
                k = i / 8; zv = 1.44 - 0.52 * k; x = -0.15 + 0.3 * k
                filas.append((sup(x - 0.08, zv + 0.05, 0.022), sup(x + 0.08, zv - 0.05, 0.022)))
            m.nueva()
            for (a0, a1), (b0, b1) in zip(filas, filas[1:]):
                q = [a0, b0, b1, a1] if sup is espalda else [a1, b1, b0, a0]
                m.cara(q, lino, suave=True)
    falda(m, lino, abajo=0.12, arriba=0.95, vuelo=0.16)
    falda(m, ORO, abajo=0.12, arriba=0.135, vuelo=0.16)
    cinturon(m, tela((0.86, 0.66, 0.24)), 0.99, 0.03)
    for lr in "lr":
        brazalete(m, lr, ORO, 0.28, 0.4)
        miembro(m, "lowerarm_" + lr, ORO, 0.012, 0.82, 0.9)
    cejas(m, (0.05, 0.04, 0.035))
    recogido(m, (0.05, 0.04, 0.035))
    diadema(m, ORO, th=0.55, joya=("Brillo", (0.75, 0.1, 0.12)))
    pendientes(m, ("Liso", (0.92, 0.9, 0.86)), r=0.007)
    baston(a, 1.6, 0.55, madera=madera((0.45, 0.32, 0.18)), remate=remate_oro)


def h_eirik(m, a, C):
    """Eirik: jubón de cuero pardo sobre la camisa, pieles en los hombros, cinto y tahalí cruzado, brazales de cuero, melena
    castaña larga y suelta con dos trenzas finas; escudo redondo y hacha."""
    p = piel_(hx("#c99a7c")); pardo = cuero((0.3, 0.2, 0.13))
    cuerpo(m, p, fornido=1.06); pies(m, cuero((0.24, 0.16, 0.1)), alto=0.24); calzas(m, tela((0.22, 0.17, 0.13)))
    camisa(m, tela((0.3, 0.24, 0.18)), mangas=0.5)
    with m.hueso("spine_03", "columna"): tronco(m, pardo, 0.03, 0.92, 1.42, paso=0.04)
    falda(m, pardo, abajo=0.72, arriba=0.95, vuelo=0.04)
    with m.hueso("spine_03", "columna"): tronco(m, ("Pelaje", (0.36, 0.28, 0.2)), 0.055, 1.3, 1.46, abre=0.02, brazos=True)
    cinturon(m, cuero((0.2, 0.13, 0.08)), 0.96, 0.05, BRONCE)
    correa_pecho(m, 0.15, 1.4, -0.14, 0.98, cuero((0.22, 0.14, 0.09)))
    for lr in "lr": miembro(m, "lowerarm_" + lr, cuero((0.2, 0.13, 0.08)), 0.02, 0.45, 0.95)
    cejas(m, (0.18, 0.12, 0.08))
    col = (0.2, 0.13, 0.085)
    melena(m, col, largo=0.28, n=160, ondas=0.7, delante=0.3, margen=0.06)
    for s in (-1, 1):
        trenza(m, camino_trenza(m, 0.9, -math.pi / 2 + s * 1.15, 0.2, delante=True, margen=0.06), 0.008, col, remate=cuero((0.3, 0.2, 0.12)))
    escudo_redondo(m, 0.3, madera((0.32, 0.22, 0.14)), metal((0.3, 0.3, 0.32)), metal(), gajos=tela((0.35, 0.1, 0.08)))
    hacha(a, 0.78, 0.2)


def h_freya(m, a, C):
    """Freya: túnica y jubón de cuero, pieles al cuello, brazales, melena castaña larga con trenzas en las sienes; escudo
    redondo de madera oscura tallada y lanza."""
    p = piel_(hx("#d9ad92")); pardo = cuero((0.28, 0.18, 0.11))
    cuerpo(m, p); pies(m, cuero((0.24, 0.16, 0.1)), alto=0.26); calzas(m, tela((0.2, 0.16, 0.12)))
    camisa(m, tela((0.32, 0.25, 0.18)), mangas=0.45)
    with m.hueso("spine_03", "columna"): tronco(m, pardo, 0.026, 0.94, 1.42, paso=0.04)
    falda(m, pardo, abajo=0.66, arriba=0.95, vuelo=0.05)
    with m.hueso("spine_03", "columna"): tronco(m, ("Pelaje", (0.34, 0.27, 0.2)), 0.05, 1.33, 1.46, abre=0.02, brazos=True)
    cinturon(m, cuero((0.2, 0.13, 0.08)), 0.97, 0.045, BRONCE)
    correa_pecho(m, -0.14, 1.4, 0.14, 0.98, cuero((0.22, 0.14, 0.09)))
    for lr in "lr": miembro(m, "lowerarm_" + lr, cuero((0.2, 0.13, 0.08)), 0.02, 0.45, 0.95)
    cejas(m, (0.16, 0.1, 0.07))
    col = (0.17, 0.11, 0.07)
    melena(m, col, largo=0.34, n=190, ondas=0.6, delante=0.4, margen=0.05, mujer=True)
    for s in (-1, 1):
        trenza(m, camino_trenza(m, 0.85, -math.pi / 2 + s * 1.2, 0.26, delante=True, margen=0.05, mujer=True), 0.009, col,
               remate=BRONCE)
    def nudos(m_, g):
        for k in range(3):
            with m_.en(0, 0, g + 0.004, rot=120 * k):
                m_.barra((0.04, -0.06, 0), (0.04, 0.06, 0), 0.018, BRONCE, seg=4)
    escudo_redondo(m, 0.3, madera((0.16, 0.12, 0.09)), metal((0.3, 0.28, 0.26)), BRONCE)
    lanza(a, 2.0, 0.5)


def h_harald(m, a, C):
    """Harald: pelo rubio oscuro peinado hacia atrás con trenzas a los lados, barba, capa negra de pieles, armadura de cuero
    negro con tachones; hacha grande."""
    p = piel_(hx("#d4a88c")); negro = cuero((0.08, 0.075, 0.07))
    cuerpo(m, p, fornido=1.1); pies(m, cuero((0.12, 0.1, 0.08)), alto=0.26); calzas(m, tela((0.12, 0.11, 0.1)))
    camisa(m, tela((0.14, 0.13, 0.13)), mangas=1.9)
    with m.hueso("spine_03", "columna"): tronco(m, negro, 0.032, 0.92, 1.43, paso=0.04)
    falda(m, negro, abajo=0.7, arriba=0.95, vuelo=0.05)
    with m.hueso("spine_03", "rigido", cubre=False):
        for k in range(14):
            x = -0.11 + 0.22 * (k % 7) / 6; zv = 1.32 if k < 7 else 1.08
            q = frente(x, zv, 0.038); m.esfera(q.x, q.y, q.z, 0.008, metal((0.5, 0.5, 0.52)), seg=6, anillos=3, sz=0.6)
    with m.hueso("spine_03", "columna"): tronco(m, ("Pelaje", (0.1, 0.09, 0.085)), 0.07, 1.26, 1.47, abre=0.03, brazos=True)
    capa(m, ("Pelaje", (0.07, 0.065, 0.06)), largo=0.9, ancho=0.24)
    cinturon(m, cuero((0.1, 0.08, 0.06)), 0.96, 0.055, metal((0.55, 0.55, 0.57)))
    for lr in "lr": miembro(m, "lowerarm_" + lr, negro, 0.022, 0.4, 0.95)
    cejas(m, (0.42, 0.32, 0.2))
    col = (0.52, 0.4, 0.24)
    melena(m, col, largo=0.14, n=120, ondas=0.3, delante=0.0, margen=0.08, raya=False, mechas=[((0.7, 0.58, 0.38), 0.25)])
    for s in (-1, 1):
        trenza(m, camino_trenza(m, 0.95, -math.pi / 2 + s * 1.35, 0.18, delante=True, margen=0.08), 0.009, col, remate=metal())
    barba(m, mul(col, 0.95), larga=0.05, bigote=True)
    hacha(a, 0.95, 0.26, grande=True)


def h_darius(m, a, C):
    """Darius, general de Zahar: coraza de escamas de bronce sobre túnica y calzones azul oscuro, pelo negro rizado y barba
    cerrada; escudo redondo de bronce y lanza (propuesta: el retrato no muestra las armas)."""
    p = piel_(hx("#b98463")); azul = tela((0.08, 0.1, 0.2))
    cuerpo(m, p, fornido=1.08); pies(m, cuero((0.25, 0.16, 0.1)), alto=0.2); calzas(m, azul)
    camisa(m, azul, mangas=1.9); falda(m, azul, abajo=0.55, arriba=1.0, vuelo=0.06)
    escamas(m, (0.62, 0.45, 0.25), abajo=0.74, mangas=0.55)
    hombreras(m, ("Escamas", (0.6, 0.44, 0.24)), n=2, extra=0.045)
    cinturon(m, cuero((0.25, 0.15, 0.08)), 0.96, 0.05, ORO)
    with m.hueso("spine_03", "columna"): tronco(m, tela((0.1, 0.12, 0.24)), 0.05, 1.36, 1.44, abre=0.01, brazos=True)
    cejas(m, (0.06, 0.05, 0.045))
    pelo(m, (0.05, 0.045, 0.04)); barba(m, (0.05, 0.045, 0.04), larga=0.05)
    escudo_redondo(m, 0.28, BRONCE, BRONCE, ORO)
    lanza(a, 2.1, 0.55, punta=BRONCE, contera=ORO)


def h_ezana(m, a, C):
    """Ezana de Nekhar: túnica corta de lino crudo con orla roja, hombrera y bandolera de cuero, pelo muy corto, aro en la
    oreja; escudo de piel y jopesh."""
    p = piel_(hx("#5a3a28")); lino = tela(hx("#d8cbb0"))
    cuerpo(m, p, fornido=1.04); sandalias(m, p, cuero((0.4, 0.26, 0.14)))
    camisa(m, lino, mangas=0.3); falda(m, lino, abajo=0.66, arriba=1.0, vuelo=0.04)
    falda(m, tela((0.55, 0.12, 0.08)), abajo=0.66, arriba=0.685, vuelo=0.04)
    with m.hueso("spine_03", "columna"): tronco(m, tela((0.55, 0.12, 0.08)), 0.016, 1.41, 1.44, paso=0.03)
    correa_pecho(m, 0.15, 1.42, -0.15, 0.98, cuero((0.4, 0.26, 0.14)), g=0.03)
    with m.hueso("upperarm_l", "rigido", cubre=False):
        pass
    hombreras(m, cuero((0.4, 0.26, 0.14)), n=2, extra=0.035)
    cinturon(m, cuero((0.36, 0.22, 0.12)), 0.97, 0.05, BRONCE)
    cejas(m, (0.05, 0.04, 0.035))
    pelo(m, (0.04, 0.035, 0.03))
    pendientes(m, ORO, r=0.005, cae=0.004)
    escudo_nilo(m, 0.3, 0.54, ("Pelaje", (0.9, 0.86, 0.78)), ("Pelaje", (0.3, 0.2, 0.13)), cuero((0.4, 0.26, 0.14)))
    jopesh(a)


def h_nadia(m, a, C):
    """Nadia Sar, sacerdotisa de Nekhar: vestido de lino con faja roja a rayas, velo de lino sobre la cabeza que cae a la
    espalda, collar de oro con medallón, brazalete; pelo negro rizado en una trenza sobre el hombro; bastón con el disco solar."""
    p = piel_(hx("#b07e5e")); lino = tela(hx("#d9c7a4")); rojo = tela((0.5, 0.12, 0.08))
    cuerpo(m, p); sandalias(m, p, cuero((0.45, 0.3, 0.16)))
    camisa(m, lino, mangas=0.5); falda(m, lino, abajo=0.05, arriba=1.0, vuelo=0.1)
    cinturon(m, rojo, 0.96, 0.08)
    with m.hueso("pelvis", "falda"): m.caja(0.06, YT - 0.15, 0.8, 0.06, 0.012, 0.3, rojo, r=0.6)
    with m.hueso("spine_03", "columna"): tronco(m, rojo, 0.03, 1.34, 1.44, abre=0.0, brazos=True)       # el chal rojo
    collar_ancho(m, (0.86, 0.66, 0.26), (0.72, 0.5, 0.2))
    with m.hueso("spine_03", "rigido", cubre=False):
        c = frente(0.0, 1.27, 0.03); m.esfera(c.x, c.y, c.z, 0.022, ORO, seg=10, anillos=5, sz=0.35)
    for lr in "lr": brazalete(m, lr, ORO, 0.3, 0.38)
    cejas(m, (0.06, 0.045, 0.04))
    col = (0.06, 0.045, 0.04)
    melena(m, col, largo=0.1, n=110, ondas=1.0, delante=0.0, margen=0.04, mujer=True)
    trenza(m, camino_trenza(m, 1.2, -math.pi / 2 - 1.35, 0.36, delante=True, margen=0.05, mujer=True), 0.016, col, remate=ORO)
    # el velo: un casquete de lino sobre la coronilla que cae por la espalda
    with m.hueso("head", "rigido"):
        with m.en(CC.x, CC.y + 0.012, CC.z + 0.006, esc=(EC[0] * 1.05, EC[1] * 1.05, 1.0)), m.en(rx=-28):
            m.esfera(0, 0, 0, RC * 1.2, lino, seg=14, anillos=7, media=True)
    with m.hueso("neck_01", "rigido", cubre=False):
        m.caja(0, CC.y + RC * EC[1] * 0.9, Z(1.2), RC * EC[0] * 2.3, 0.02, CC.z - Z(1.2), lino, r=0.9)
    pendientes(m, ORO, r=0.007, cae=0.014)
    baston(a, 1.6, 0.55, madera=madera((0.3, 0.2, 0.12)), remate=remate_sol)


def h_cyrus(m, a, C):
    """Cyrus, rey de Zahar, a caballo: túnica larga negra y azul con bordados de oro, manto azul oscuro, corona de oro con el
    sol, pelo negro largo hasta los hombros y barba; espada (propuesta: el retrato lo muestra en el trono, sin armas)."""
    p = piel_(hx("#b98a6a")); negro = tela((0.05, 0.05, 0.07)); azul = tela((0.08, 0.12, 0.3))
    cuerpo(m, p)
    camisa(m, negro, z0=0.9, mangas=1.95, extra=0.02, puño=ORO)
    montado_piernas(m, tela((0.07, 0.07, 0.1)), cuero((0.2, 0.13, 0.08)), alto=0.24, faldon=negro)
    with m.hueso("pelvis", "piel"):
        tronco(m, ORO, 0.026, 1.36, 1.42, paso=0.03)                 # el cuello bordado
        tronco(m, azul, 0.03, 1.0, 1.3, paso=0.04)                   # el peto de tela azul con orla
    with m.hueso("spine_03", "rigido", cubre=False):
        for x in (-0.06, 0.0, 0.06):
            q = frente(x, 1.18, 0.04); m.esfera(q.x, q.y, q.z, 0.015, ORO, seg=8, anillos=4, sz=0.4)
    cinturon(m, ORO, 0.96, 0.06, ORO)
    capa(m, azul, largo=0.6, ancho=0.24)
    with m.hueso("spine_03", "columna"): tronco(m, ORO, 0.05, 1.4, 1.45, brazos=True)
    cejas(m, (0.06, 0.05, 0.045))
    col = (0.06, 0.05, 0.045)
    melena(m, col, largo=0.14, n=130, ondas=0.8, delante=0.2, margen=0.05, mechas=[((0.32, 0.3, 0.28), 0.12)])
    barba(m, col, larga=0.05, bigote=True)
    corona_rayos(m, ORO)
    espada(a, 0.7, 0.05, guarda=ORO, pomo=ORO)


def h_farid(m, a, C):
    """Farid, jinete arquero de Zahar: turbante índigo, túnica de lino crudo con chaleco azul, pañuelo ocre al cuello, perilla;
    carcaj a la espalda (el arco lo pone el juego)."""
    p = piel_(hx("#c39472")); lino = tela(hx("#ddd2bb")); azul = tela((0.2, 0.26, 0.38))
    cuerpo(m, p)
    camisa(m, lino, z0=0.9, mangas=1.95, extra=0.02)
    montado_piernas(m, tela((0.62, 0.55, 0.45)), cuero((0.38, 0.24, 0.13)), alto=0.22, faldon=lino)
    with m.hueso("pelvis", "piel"): tronco(m, azul, 0.03, 1.0, 1.4, paso=0.04)
    with m.hueso("spine_03", "columna"): tronco(m, tela((0.72, 0.58, 0.3)), 0.045, 1.38, 1.47, abre=0.01, brazos=True)
    cinturon(m, tela((0.55, 0.42, 0.25)), 0.96, 0.06)
    turbante(m, (0.22, 0.24, 0.42))
    cejas(m, (0.07, 0.05, 0.04))
    barba(m, (0.07, 0.05, 0.04), larga=0.0, bigote=True)
    carcaj(m, cuero((0.45, 0.28, 0.15)), ("Plumas", (0.9, 0.85, 0.7)))


def cabeza_chacal(m, col, ojos=(1.0, 0.72, 0.18)):
    """La cabeza de chacal de Sahir: como la de lobo, pero el hocico más fino y largo, sin gorguera, y las orejas muy altas,
    anchas y rectas (las del dios chacal del Nilo)."""
    c = CC
    A = Escultor()
    A.elipsoide(c + Vector((0, 0.01, 0.0)), (0.088, 0.11, 0.095))
    A.elipsoide(c + Vector((0, 0.07, -0.08)), (0.085, 0.09, 0.11))
    A.tubo([c + Vector((0, -0.05, -0.012)), c + Vector((0, -0.16, -0.045)), c + Vector((0, -0.27, -0.06))], [(0.05, 0.05), (0.034, 0.036), (0.02, 0.022)], seg=14)
    A.tubo([c + Vector((0, -0.04, -0.07)), c + Vector((0, -0.15, -0.09)), c + Vector((0, -0.24, -0.098))], [(0.036, 0.022), (0.026, 0.016), (0.016, 0.01)], seg=12)
    for s_ in (-1, 1):
        A.elipsoide(c + Vector((s_ * 0.06, -0.02, -0.04)), (0.04, 0.06, 0.055))
        # las orejas: altas, anchas en la base y algo abiertas
        A.tubo([c + Vector((s_ * 0.05, 0.02, 0.06)), c + Vector((s_ * 0.07, 0.03, 0.17)), c + Vector((s_ * 0.085, 0.035, 0.27))],
               [(0.042, 0.014), (0.03, 0.011), (0.004, 0.004)], lateral=(0, 1, 0), seg=10)
        o = c + Vector((s_ * 0.042, -0.072, 0.006))
        A.elipsoide(o + Vector((-s_ * 0.004, 0.006, 0.015)), (0.018, 0.02, 0.008), (0, 0, s_ * 25))
        A.hueco(o + Vector((s_ * 0.004, -0.002, 0)), (0.013, 0.015, 0.008), (0, 0, s_ * 25))
        A.hueco(c + Vector((s_ * 0.009, -0.285, -0.06)), (0.004, 0.006, 0.0035))
    A.elipsoide(c + Vector((0, -0.282, -0.058)), (0.016, 0.011, 0.012))
    A.proteger(c + Vector((0, -0.12, -0.03)), 0.22)
    def mat(p):
        if p.y < c.y - 0.26 and p.z > c.z - 0.08: return ("Liso", (0.03, 0.025, 0.025))
        if p.z > c.z + 0.1 and abs(p.x) > 0.05 and p.y < c.y + 0.03: return ("Pelaje", mul(col, 0.6))
        return ("Pelaje", col)
    with m.hueso("head", "rigido", cubre=True):
        esculpir(m, A, mat, voxel=0.003, tris=12000)
    with m.hueso("head", "rigido", cubre=False):
        for s_ in (-1, 1):
            m.esfera(c.x + s_ * 0.044, c.y - 0.074, c.z + 0.006, 0.0105, ("Brillo", ojos), 14, 8)
            m.esfera(c.x + s_ * 0.05, c.y - 0.08, c.z + 0.006, 0.005, ("Liso", (0.02, 0.015, 0.01)), 10, 6, sz=1.4)


def h_sahir(m, a, C):
    """Sahir de Nekhar, el de cabeza de chacal: pelaje negro, túnica larga de lino crudo, manto de lino cruzado, cinto y
    correas de cuero, collar ancho; lanza."""
    negro = (0.08, 0.07, 0.065); lino = tela(hx("#d6c9ad"))
    C["piel"] = (0.12, 0.1, 0.09)
    piel_pelo(m, negro, mangas=1.95, piernas=True)
    sandalias(m, ("Pelaje", negro), cuero((0.4, 0.26, 0.14)))
    garras(m, "l", (0.2, 0.18, 0.16), 0.03); garras(m, "r", (0.2, 0.18, 0.16), 0.03)
    camisa(m, lino, mangas=0.35, extra=0.02); falda(m, lino, abajo=0.15, arriba=1.0, vuelo=0.1)
    with m.hueso("spine_03", "piel", cubre=False), m.ajuste():          # el manto cruzado, del hombro derecho a la cadera
        for sup in (frente, espalda):
            filas = []
            for i in range(8):
                k = i / 7; zv = 1.44 - 0.48 * k; x = 0.15 - 0.3 * k
                filas.append((sup(x - 0.07, zv + 0.05, 0.03), sup(x + 0.07, zv - 0.05, 0.03)))
            m.nueva()
            for (a0, a1), (b0, b1) in zip(filas, filas[1:]):
                q = [a0, b0, b1, a1] if sup is espalda else [a1, b1, b0, a0]
                m.cara(q, lino, suave=True)
    cinturon(m, cuero((0.36, 0.22, 0.12)), 0.97, 0.06, BRONCE)
    correa_pecho(m, -0.15, 1.42, 0.15, 0.98, cuero((0.36, 0.22, 0.12)), g=0.026)
    collar_ancho(m, (0.78, 0.58, 0.24), (0.18, 0.3, 0.5))
    cabeza_chacal(m, negro)
    lanza(a, 2.0, 0.5, punta=BRONCE)


def h_alrik(m, a, C):
    """Alrik en su forma de lobo: lobo gris pardo enorme en pie, con arnés y cintos de cuero, el medallón de los clanes al
    pecho, brazales y el faldón de pieles y cuero."""
    pelo_c = hx("#5a5148"); C["piel"] = (0.33, 0.3, 0.27)
    piel_pelo(m, pelo_c)
    pies(m, ("Pelaje", mul(pelo_c, 0.85)), alto=0.05)
    gorguera(m, pelo_c)
    cola_peluda(m, pelo_c)
    cabeza_lobo(m, pelo_c, (0.7, 0.66, 0.6), ojos=(0.95, 0.8, 0.35))
    garras(m, "l", (0.86, 0.82, 0.72), 0.05); garras(m, "r", (0.86, 0.82, 0.72), 0.05)
    cu = cuero((0.24, 0.17, 0.11))
    falda(m, ("Pelaje", (0.3, 0.26, 0.22)), abajo=0.72, arriba=0.98, vuelo=0.06)
    with m.hueso("pelvis", "falda"):
        for x in (-0.09, -0.03, 0.03, 0.09):
            m.caja(x, YT - 0.15, 0.78, 0.045, 0.014, 0.22, cu)
    cinturon(m, cu, 0.98, 0.07, ("Metal", (0.55, 0.55, 0.57)))
    for s in (-1, 1): correa_pecho(m, s * 0.16, 1.42, -s * 0.14, 1.0, cu, g=0.03)
    with m.hueso("spine_03", "rigido", cubre=False):
        q = frente(0.0, 1.22, 0.05); m.esfera(q.x, q.y, q.z, 0.03, ("Metal", (0.6, 0.58, 0.55)), seg=12, anillos=5, sz=0.35)
    for lr in "lr": miembro(m, "lowerarm_" + lr, cu, 0.035, 0.4, 0.85)
    hombreras(m, cu, n=2, extra=0.05)


# ── los almirantes (van de pie en la cubierta del barco grande de su pueblo: ModeloBarco.AlmiranteEnCubierta) ──

def h_lauren(m, a, C):
    """Lauren, almirante del Imperio: coraza negra labrada con el tridente de oro, hombreras, pteruges con remates de oro, capa
    negra, brazales; melena castaña larga."""
    p = piel_(hx("#e3b99f")); negro = metal((0.08, 0.075, 0.07)); ro = tela((0.25, 0.06, 0.05))
    cuerpo(m, p); pies(m, cuero((0.12, 0.1, 0.09)), alto=0.3)
    for s_ in (1, -1): greba(m, s_, negro)
    camisa(m, ro, mangas=0.4); falda(m, ro, abajo=0.68)
    with m.hueso("pelvis", "falda"):
        for k in range(11):
            ang = math.radians(-80 + k * 16); x = math.sin(ang) * 0.16; y = YT - math.cos(ang) * 0.12
            m.caja(x, y, 0.77, 0.038, 0.012, 0.19, negro, rot=math.degrees(ang))
            m.caja(x, y, 0.69, 0.04, 0.014, 0.016, ORO, rot=math.degrees(ang))
    with m.hueso("spine_03", "columna"):
        tronco(m, negro, 0.03, 0.95, 1.44, paso=0.04)
        tronco(m, ORO, 0.036, 0.95, 0.97, paso=0.02)
    hombreras(m, negro, n=3, extra=0.04)
    with m.hueso("spine_03", "rigido", cubre=False):          # el tridente del pecho
        c = frente(0.0, 1.16, 0.04)
        m.barra(tuple(c + Vector((0, 0, -0.07))), tuple(c + Vector((0, 0, 0.08))), 0.01, ORO, seg=4)
        for x in (-0.03, 0.03):
            m.barra(tuple(c + Vector((x, 0, 0.04))), tuple(c + Vector((x * 1.2, 0, 0.1))), 0.008, ORO, 0.003, seg=4)
        m.barra(tuple(c + Vector((-0.03, 0, 0.04))), tuple(c + Vector((0.03, 0, 0.04))), 0.008, ORO, seg=4)
    cinturon(m, cuero((0.1, 0.08, 0.07)), 0.95, 0.05, ORO)
    for lr in "lr": miembro(m, "lowerarm_" + lr, negro, 0.02, 0.5, 0.95)
    capa(m, tela((0.04, 0.04, 0.045)), largo=0.95, ancho=0.22)
    cejas(m, (0.2, 0.13, 0.08))
    melena(m, (0.22, 0.14, 0.09), largo=0.32, n=170, ondas=0.5, delante=0.35, margen=0.045, mujer=True)


def h_aren(m, a, C):
    """Aren, almirante de Avalorn: joven, pelo castaño rizado y corto, túnica y calzas de lana parda, manto pardo con broche,
    cinto de cuero."""
    p = piel_(hx("#dcae90")); pardo = tela((0.3, 0.2, 0.13))
    cuerpo(m, p); pies(m, cuero((0.24, 0.16, 0.1)), alto=0.22); calzas(m, tela((0.22, 0.16, 0.12)))
    camisa(m, pardo, mangas=1.9); falda(m, pardo, abajo=0.66, arriba=1.0, vuelo=0.05)
    cinturon(m, cuero((0.25, 0.16, 0.1)), 0.97, 0.04, BRONCE)
    with m.hueso("spine_03", "columna"): tronco(m, tela((0.26, 0.17, 0.11)), 0.045, 1.3, 1.46, abre=0.02, brazos=True)
    capa(m, tela((0.26, 0.17, 0.11)), largo=0.8, ancho=0.22)
    with m.hueso("spine_03", "rigido", cubre=False):
        q = frente(-0.1, 1.4, 0.05); m.esfera(q.x, q.y, q.z, 0.016, BRONCE, seg=10, anillos=5, sz=0.4)
    cejas(m, (0.22, 0.14, 0.08))
    melena(m, (0.26, 0.16, 0.09), largo=0.04, n=140, ondas=1.4, delante=0.0, margen=0.03, raya=False, ancho=(0.025, 0.035))


def h_magnus(m, a, C):
    """Magnus, almirante de Nordmark: calvo por arriba, pelo largo a los lados con trenzas, barba; capa de pieles sobre túnica
    verde oscura y cuero."""
    p = piel_(hx("#d6a88a")); verde = tela((0.12, 0.15, 0.11))
    cuerpo(m, p, fornido=1.08); pies(m, cuero((0.2, 0.14, 0.09)), alto=0.24); calzas(m, tela((0.16, 0.14, 0.12)))
    camisa(m, verde, mangas=1.9); falda(m, verde, abajo=0.66, arriba=1.0, vuelo=0.05)
    with m.hueso("spine_03", "columna"): tronco(m, cuero((0.2, 0.14, 0.09)), 0.03, 0.94, 1.4, paso=0.04)
    with m.hueso("spine_03", "columna"): tronco(m, ("Pelaje", (0.35, 0.3, 0.25)), 0.075, 1.24, 1.47, abre=0.03, brazos=True)
    capa(m, ("Pelaje", (0.3, 0.26, 0.22)), largo=0.85, ancho=0.24)
    cinturon(m, cuero((0.18, 0.12, 0.08)), 0.96, 0.055, metal())
    cejas(m, (0.3, 0.22, 0.14))
    col = (0.34, 0.25, 0.16)
    melena(m, col, largo=0.2, n=110, ondas=0.5, delante=0.3, margen=0.08, calvo=0.75)
    for s_ in (-1, 1):
        trenza(m, camino_trenza(m, 1.1, -math.pi / 2 + s_ * 1.4, 0.2, delante=True, margen=0.08), 0.009, col, remate=metal())
    barba(m, mul(col, 1.05), larga=0.04, bigote=True)


def h_mehran(m, a, C):
    """Mehran, almirante de Zahar: túnica larga de lino blanco con bordados azules en el cuello y las mangas, banda azul
    cruzada, pelo negro ondulado hasta los hombros; un rollo de cartas en la mano."""
    p = piel_(hx("#c79a7a")); lino = tela(hx("#e8e2d4")); azul = tela((0.12, 0.2, 0.45))
    cuerpo(m, p); sandalias(m, p, cuero((0.4, 0.26, 0.14)))
    camisa(m, lino, mangas=1.95, puño=("Tela", (0.12, 0.2, 0.45))); falda(m, lino, abajo=0.1, arriba=1.0, vuelo=0.1)
    with m.hueso("spine_03", "columna"): tronco(m, azul, 0.02, 1.38, 1.44, paso=0.03)
    correa_pecho(m, 0.15, 1.42, -0.15, 0.96, azul, g=0.06, n=11)
    cinturon(m, azul, 0.97, 0.07)
    with m.hueso("pelvis", "falda"): m.caja(-0.1, YT - 0.15, 0.78, 0.07, 0.012, 0.28, azul, r=0.6)
    cejas(m, (0.05, 0.04, 0.035))
    melena(m, (0.05, 0.04, 0.035), largo=0.08, n=130, ondas=1.1, delante=0.0, margen=0.035)
    with en_mano(a):
        a.cil(0, 0, -0.1, 0.022, 0.2, ("Lona", (0.86, 0.8, 0.66)), seg=10)
        for z in (-0.1, 0.1): a.cil(0, 0, z - 0.01, 0.026, 0.02, ("Madera", (0.35, 0.22, 0.12)), seg=8)


def h_zainab(m, a, C):
    """Zainab Kesh, almirante de Nekhar: pañuelo de rayas rojas sobre la cabeza, trenza larga negra con canas, vestido de
    lino y manto rojo oscuro, aretes de oro."""
    p = piel_(hx("#b88566")); lino = tela(hx("#d4c4a2")); rojo = tela((0.42, 0.1, 0.07))
    cuerpo(m, p); sandalias(m, p, cuero((0.4, 0.26, 0.14)))
    camisa(m, lino, mangas=1.9); falda(m, lino, abajo=0.05, arriba=1.0, vuelo=0.1)
    with m.hueso("spine_03", "columna"): tronco(m, rojo, 0.04, 1.0, 1.46, abre=0.02, brazos=True)
    falda(m, rojo, abajo=0.3, arriba=0.95, vuelo=0.12)
    cinturon(m, cuero((0.3, 0.18, 0.1)), 0.97, 0.05, ORO)
    cejas(m, (0.06, 0.05, 0.045))
    col = (0.07, 0.06, 0.055)
    melena(m, col, largo=0.06, n=90, ondas=0.8, delante=0.0, margen=0.04, mujer=True, mechas=[((0.45, 0.43, 0.4), 0.2)])
    trenza(m, camino_trenza(m, 1.25, -math.pi / 2 - 1.4, 0.4, delante=True, margen=0.06, mujer=True), 0.016, col, remate=ORO)
    with m.hueso("head", "rigido"):          # el pañuelo
        with m.en(CC.x, CC.y + 0.01, CC.z + 0.008, esc=(EC[0] * 1.06, EC[1] * 1.06, 1.0)), m.en(rx=-24):
            m.esfera(0, 0, 0, RC * 1.2, rojo, seg=14, anillos=7, media=True)
    with m.hueso("neck_01", "rigido", cubre=False):
        m.caja(0, CC.y + RC * EC[1] * 0.92, Z(1.25), RC * EC[0] * 2.3, 0.02, CC.z - Z(1.25), rojo, r=0.9)
    pendientes(m, ORO, r=0.008, cae=0.014)


HEROES_FIG = {"lauren": h_lauren, "aren": h_aren, "magnus": h_magnus, "mehran": h_mehran, "zainab": h_zainab, "sahir": h_sahir, "alrik": h_alrik, "cyrus": h_cyrus, "farid": h_farid, "draven": h_draven, "alessia": h_alessia, "eirik": h_eirik, "freya": h_freya, "harald": h_harald,
              "darius": h_darius, "ezana": h_ezana, "nadia": h_nadia}
# los ojos (color del iris) a la vista de los retratos
IRIS_HEROE = {"draven": (0.25, 0.2, 0.12), "alessia": (0.18, 0.22, 0.2), "eirik": (0.28, 0.34, 0.3), "freya": (0.26, 0.2, 0.12),
              "harald": (0.3, 0.38, 0.42), "darius": (0.16, 0.1, 0.06), "ezana": (0.12, 0.07, 0.04), "nadia": (0.18, 0.11, 0.06),
              "cyrus": (0.14, 0.09, 0.05), "farid": (0.2, 0.13, 0.07), "lauren": (0.22, 0.16, 0.1), "aren": (0.3, 0.32, 0.26),
              "magnus": (0.32, 0.38, 0.4), "mehran": (0.14, 0.09, 0.05), "zainab": (0.14, 0.09, 0.05), "sahir": (0.9, 0.7, 0.2),
              "alrik": (0.9, 0.75, 0.3)}
MONTADOS.update({"cyrus", "farid"})
CARA_POR_DEFECTO = {"sahir": {"gender": 1.0, "age": 0.5, "muscle": 0.8, "weight": 0.45, "race": {"asian": 0.0, "caucasian": 0.2, "african": 0.8}},
                    "alrik": {"gender": 1.0, "age": 0.5, "muscle": 1.0, "weight": 0.6, "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0}}}
