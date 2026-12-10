# -*- coding: utf-8 -*-
"""Piezas comunes para modelar por código en Blender (las usan blender_palacio.py y blender_varenna.py)."""
import bpy, bmesh, math


def material(prefijo, nombre, color, rugosidad=0.6, metal=0.0, emision=None):
    m = bpy.data.materials.new(prefijo + "_" + nombre)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rugosidad
    b.inputs["Metallic"].default_value = metal
    if emision:
        b.inputs["Emission Color"].default_value = (*emision, 1)
        b.inputs["Emission Strength"].default_value = 3.0
    m.diffuse_color = (*color, 1)
    return m


class Malla:
    """Junta muchas piezas en una sola malla (rápido) con un material por cara."""
    def __init__(self, nombre, mats):
        self.nombre = nombre
        self.mats = mats
        self.nombres = list(mats.keys())
        self.v, self.f, self.m, self.suave = [], [], [], []

    def cara(self, idx, mat, suave=False):
        self.f.append(idx); self.m.append(self.nombres.index(mat)); self.suave.append(suave)

    def punto(self, p):
        self.v.append(tuple(p)); return len(self.v) - 1

    def caja(self, c, s, mat, rot=0.0, techo=None):
        """Caja centrada en c (x, y, base z) de tamaño s (ancho, fondo, alto)."""
        cx, cy, z0 = c; hx, hy, h = s[0] / 2, s[1] / 2, s[2]
        co, si = math.cos(rot), math.sin(rot)
        def P(x, y, z): return self.punto((cx + x * co - y * si, cy + x * si + y * co, z0 + z))
        b = [P(-hx, -hy, 0), P(hx, -hy, 0), P(hx, hy, 0), P(-hx, hy, 0)]
        t = [P(-hx, -hy, h), P(hx, -hy, h), P(hx, hy, h), P(-hx, hy, h)]
        self.cara([b[3], b[2], b[1], b[0]], mat)
        self.cara([t[0], t[1], t[2], t[3]], techo or mat)
        for i in range(4):
            j = (i + 1) % 4
            self.cara([b[i], b[j], t[j], t[i]], mat)

    def cilindro(self, c, r, h, mat, seg=16, r2=None, tapa=True, suave=True):
        cx, cy, z0 = c; r2 = r if r2 is None else r2
        a = [self.punto((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        b = [self.punto((cx + r2 * math.cos(2 * math.pi * i / seg), cy + r2 * math.sin(2 * math.pi * i / seg), z0 + h)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([a[i], a[j], b[j], b[i]], mat, suave)
        if tapa:
            self.cara(list(reversed(a)), mat)
            if r2 > 0.001: self.cara(b, mat)

    def cono(self, c, r, h, mat, seg=10):
        cx, cy, z0 = c
        a = [self.punto((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        top = self.punto((cx, cy, z0 + h))
        for i in range(seg):
            self.cara([a[i], a[(i + 1) % seg], top], mat, True)
        self.cara(list(reversed(a)), mat)

    def esfera(self, c, r, mat, seg=12, anillos=8, sz=1.0, media=False):
        cx, cy, cz = c
        filas = []
        n = anillos // 2 if media else anillos
        for k in range(n + 1):
            th = (math.pi / 2) * k / n if media else math.pi * k / anillos - math.pi / 2
            if media: th = th  # de 0 (ecuador) a pi/2 (polo)
            filas.append([self.punto((cx + r * math.cos(th) * math.cos(2 * math.pi * i / seg),
                                      cy + r * math.cos(th) * math.sin(2 * math.pi * i / seg),
                                      cz + r * sz * math.sin(th))) for i in range(seg)])
        for k in range(len(filas) - 1):
            for i in range(seg):
                j = (i + 1) % seg
                self.cara([filas[k][i], filas[k][j], filas[k + 1][j], filas[k + 1][i]], mat, True)

    def tejado_dos_aguas(self, x0, y0, x1, y1, z, h, mat, frontal=None, a_lo_largo_x=True):
        """Tejado a dos aguas con la cumbrera a lo largo de X (o de Y). «frontal»: material del frontón."""
        fr = frontal or mat
        if a_lo_largo_x:
            ym = (y0 + y1) / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, ym, z + h), (x1, ym, z + h)]]
            self.cara([p[0], p[1], p[5], p[4]], mat); self.cara([p[2], p[3], p[4], p[5]], mat)
            self.cara([p[3], p[0], p[4]], fr); self.cara([p[1], p[2], p[5]], fr)
        else:
            xm = (x0 + x1) / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (xm, y0, z + h), (xm, y1, z + h)]]
            self.cara([p[3], p[0], p[4], p[5]], mat); self.cara([p[1], p[2], p[5], p[4]], mat)
            self.cara([p[0], p[1], p[4]], fr); self.cara([p[2], p[3], p[5]], fr)

    def tejado_cuatro_aguas(self, x0, y0, x1, y1, z, h, mat):
        w, d = x1 - x0, y1 - y0
        if w >= d:
            m = d / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0 + m, (y0 + y1) / 2, z + h), (x1 - m, (y0 + y1) / 2, z + h)]]
            self.cara([p[0], p[1], p[5], p[4]], mat); self.cara([p[2], p[3], p[4], p[5]], mat)
            self.cara([p[3], p[0], p[4]], mat); self.cara([p[1], p[2], p[5]], mat)
        else:
            m = w / 2
            p = [self.punto(q) for q in [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), ((x0 + x1) / 2, y0 + m, z + h), ((x0 + x1) / 2, y1 - m, z + h)]]
            self.cara([p[3], p[0], p[4], p[5]], mat); self.cara([p[1], p[2], p[5], p[4]], mat)
            self.cara([p[0], p[1], p[4]], mat); self.cara([p[2], p[3], p[5]], mat)

    def columna(self, c, alto, r, mat="Marmol", capitel="Marmol"):
        x, y, z = c
        self.caja((x, y, z), (r * 2.6, r * 2.6, r * 0.5), mat)
        self.cilindro((x, y, z + r * 0.5), r * 1.12, r * 0.35, mat, 16)
        self.cilindro((x, y, z + r * 0.85), r, alto - r * 2.1, mat, 16, r2=r * 0.86)
        self.cilindro((x, y, z + alto - r * 1.25), r * 0.9, r * 0.45, capitel, 16, r2=r * 1.25)
        self.caja((x, y, z + alto - r * 0.8), (r * 2.8, r * 2.8, r * 0.8), capitel)

    def arco(self, c, ancho, alto, grosor, hueco, arranque, mat, rot=0.0, seg=10):
        """Un paño de muro con un arco de medio punto (hueco de ancho «hueco» y arranque a «arranque» metros)."""
        cx, cy, z0 = c
        co, si = math.cos(rot), math.sin(rot)
        hw, hh, rad = ancho / 2, hueco / 2, hueco / 2
        def P(x, z, y): return self.punto((cx + x * co - y * si, cy + x * si + y * co, z0 + z))
        # perfil del hueco (de izquierda a derecha por arriba)
        perfil = [(-hh, 0.0), (-hh, arranque)]
        for k in range(1, seg):
            a = math.pi - math.pi * k / seg
            perfil.append((rad * math.cos(a), arranque + rad * math.sin(a)))
        perfil += [(hh, arranque), (hh, 0.0)]
        # para cada punto del perfil, su punto del borde exterior (izquierda, arriba o derecha)
        def borde(px, pz):
            if pz <= arranque + 1e-6: return (-hw if px < 0 else hw, pz)
            return (px * hw / max(rad, 1e-6) if abs(px) < rad - 1e-6 else (-hw if px < 0 else hw), alto)
        for y in (-grosor / 2, grosor / 2):
            for i in range(len(perfil) - 1):
                a, b = perfil[i], perfil[i + 1]
                ea, eb = borde(*a), borde(*b)
                q = [P(a[0], a[1], y), P(b[0], b[1], y), P(eb[0], eb[1], y), P(ea[0], ea[1], y)]
                self.cara(q if y > 0 else list(reversed(q)), mat)
            # las dos esquinas de arriba (entre el arranque del arco y la cara de arriba)
            for sx, pt in ((-1, perfil[2]), (1, perfil[-3])):
                xb = pt[0] * hw / max(rad, 1e-6)
                q = [P(sx * hw, arranque, y), P(sx * hw, alto, y), P(xb, alto, y)]
                self.cara(q if (y > 0) == (sx > 0) else list(reversed(q)), mat)
        # intradós
        for i in range(len(perfil) - 1):
            a, b = perfil[i], perfil[i + 1]
            self.cara([P(a[0], a[1], -grosor / 2), P(b[0], b[1], -grosor / 2), P(b[0], b[1], grosor / 2), P(a[0], a[1], grosor / 2)], mat, True)
        # cantos exteriores y la cara de arriba
        for x0 in (-hw, hw):
            self.cara([P(x0, 0, -grosor / 2), P(x0, alto, -grosor / 2), P(x0, alto, grosor / 2), P(x0, 0, grosor / 2)], mat)
        self.cara([P(-hw, alto, -grosor / 2), P(hw, alto, -grosor / 2), P(hw, alto, grosor / 2), P(-hw, alto, grosor / 2)], mat)

    def anillo_eliptico(self, c, a0, b0, z0, a1, b1, z1, mat, seg=64, suave=True):
        cx, cy = c
        A = [self.punto((cx + a0 * math.cos(2 * math.pi * i / seg), cy + b0 * math.sin(2 * math.pi * i / seg), z0)) for i in range(seg)]
        B = [self.punto((cx + a1 * math.cos(2 * math.pi * i / seg), cy + b1 * math.sin(2 * math.pi * i / seg), z1)) for i in range(seg)]
        for i in range(seg):
            j = (i + 1) % seg
            self.cara([A[i], A[j], B[j], B[i]], mat, suave)

    def disco_eliptico(self, c, a, b, z, mat, seg=48):
        cx, cy = c
        p = [self.punto((cx + a * math.cos(2 * math.pi * i / seg), cy + b * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
        self.cara(p, mat)

    def escalera(self, x0, x1, y0, y1, z0, z1, mat, peldanos=None, hacia_y=True):
        n = peldanos or max(2, int(abs(z1 - z0) / 0.3))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            if hacia_y:
                ya, yb = y0 + (y1 - y0) * t0, y1
                self.caja(((x0 + x1) / 2, (ya + yb) / 2, z0), (x1 - x0, abs(yb - ya), z0 + (z1 - z0) * t1 - z0), mat)
            else:
                xa, xb = x0 + (x1 - x0) * t0, x1
                self.caja(((xa + xb) / 2, (y0 + y1) / 2, z0), (abs(xb - xa), y1 - y0, z0 + (z1 - z0) * t1 - z0), mat)

    def objeto(self, biselar=0.0):
        me = bpy.data.meshes.new(self.nombre)
        me.from_pydata(self.v, [], self.f)
        me.update()
        for i, p in enumerate(me.polygons):
            p.material_index = self.m[i]; p.use_smooth = self.suave[i]
        ob = bpy.data.objects.new(self.nombre, me)
        for n in self.nombres: ob.data.materials.append(self.mats[n])
        bpy.context.collection.objects.link(ob)
        # limpiar: juntar vértices repetidos y recalcular normales
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me); bm.free()
        if biselar > 0:
            md = ob.modifiers.new("Bisel", "BEVEL")
            md.width = biselar; md.segments = 2; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50)
            md.harden_normals = False
        return ob
