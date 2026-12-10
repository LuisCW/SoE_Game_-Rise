# -*- coding: utf-8 -*-
"""
Cuerpos orgánicos para las monturas y las criaturas: se arma la anatomía con volúmenes (elipsoides para los músculos y los
huesos que asoman, tubos de sección elíptica para cuellos, patas y colas), se funden en una sola piel con un remallado de
vóxeles (la unión de todo, sin costuras ni piezas metidas unas en otras), se suaviza (los músculos se funden unos con otros
como en un animal de verdad) y se reduce a los triángulos que aguanta el juego.

    E = Escultor()
    E.elipsoide((0, 0, 1), (0.3, 0.5, 0.3)); E.tubo([...], [(rl, rv), ...])
    verts, caras = E.fundir("Caballo", voxel=0.01, suave=6, tris=12000)

Las caras salen en triángulos, con la normal hacia fuera. Unidades en metros, como en blender_monturas.py.
"""
import math
import bpy
from mathutils import Vector as V, Euler


class Escultor:
    def __init__(self):
        self.v, self.f = [], []
        self.huecos = None          # otro Escultor: lo que se le quita (cuencas de los ojos, ollares, la boca)
        self.detalle = []           # [(centro, radio)]: zonas (la cara) que se suavizan y reducen menos

    def hueco(self, c, r, rot=(0, 0, 0), seg=14, anillos=9):
        """Un elipsoide que se resta de la piel al fundir (después del remallado): ollares, la comisura de la boca, la
        cuenca del ojo donde va el globo."""
        if self.huecos is None: self.huecos = Escultor()
        self.huecos.elipsoide(c, r, rot, seg, anillos)

    def proteger(self, c, r):
        """La zona de centro c y radio r (la cabeza) conserva su forma: se suaviza poco y se reduce menos."""
        self.detalle.append((V(c), r))

    def _peso_detalle(self, p):
        w = 0.0
        for c, r in self.detalle:
            d = (V(p) - c).length
            w = max(w, 1.0 - suave_paso(r * 0.7, r, d))
        return w

    def elipsoide(self, c, r, rot=(0, 0, 0), seg=18, anillos=11):
        """Elipsoide de centro c y semiejes r (x, y, z), girado rot (grados, XYZ)."""
        R = Euler(tuple(math.radians(a) for a in rot)).to_matrix()
        c = V(c); b = len(self.v)
        self.v.append(tuple(c + R @ V((0, 0, -r[2]))))
        for k in range(1, anillos):
            th = -math.pi / 2 + math.pi * k / anillos
            for i in range(seg):
                ph = 2 * math.pi * i / seg
                self.v.append(tuple(c + R @ V((math.cos(th) * math.cos(ph) * r[0], math.cos(th) * math.sin(ph) * r[1], math.sin(th) * r[2]))))
        top = len(self.v); self.v.append(tuple(c + R @ V((0, 0, r[2]))))
        def P(k, i): return b + 1 + (k - 1) * seg + i % seg
        for i in range(seg):
            self.f.append((b, P(1, i + 1), P(1, i)))
            self.f.append((top, P(anillos - 1, i), P(anillos - 1, i + 1)))
        for k in range(1, anillos - 1):
            for i in range(seg):
                self.f.append((P(k, i), P(k, i + 1), P(k + 1, i + 1), P(k + 1, i)))

    def tubo(self, pts, radios, lateral=(1, 0, 0), seg=16, puntas=(True, True)):
        """Tubo por los puntos, con una elipse en cada uno (radio en «lateral», radio en el otro sentido), cerrado por los dos
        extremos (con un casquete redondo si «puntas»: así no quedan bordes vivos al fundir)."""
        pts = [V(p) for p in pts]; lat = V(lateral)
        aros = []
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            e1 = (lat - t * lat.dot(t)); e1 = e1.normalized() if e1.length > 1e-6 else t.orthogonal().normalized()
            e2 = t.cross(e1)
            r1, r2 = radios[i]
            aros.append([p + e1 * (math.cos(2 * math.pi * j / seg) * r1) + e2 * (math.sin(2 * math.pi * j / seg) * r2) for j in range(seg)])
        b = len(self.v)
        for A in aros: self.v.extend(tuple(q) for q in A)
        def I(k, j): return b + k * seg + j % seg
        for k in range(len(aros) - 1):
            for j in range(seg):
                self.f.append((I(k, j), I(k, j + 1), I(k + 1, j + 1), I(k + 1, j)))
        # tapas: un punto un poco por fuera (casquete) o en el plano del aro
        for extremo, k, signo in ((0, 0, -1), (1, len(aros) - 1, 1)):
            t = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
            r_ = min(radios[k]) * (0.6 if puntas[extremo] else 0.0)
            ci = len(self.v); self.v.append(tuple(pts[k] + t * signo * r_))
            for j in range(seg):
                self.f.append((ci, I(k, j + 1), I(k, j)) if signo < 0 else (ci, I(k, j), I(k, j + 1)))

    def fundir(self, nombre, voxel=0.01, suave=6, tris=12000, factor=0.5):
        """Une todo en una piel (remallado de vóxeles), la suaviza y la reduce a unos «tris» triángulos.
        Devuelve (vértices, triángulos)."""
        me = bpy.data.meshes.new(nombre + "_bruto"); me.from_pydata(self.v, [], self.f); me.update()
        me.validate()
        ob = bpy.data.objects.new(nombre + "_bruto", me); bpy.context.scene.collection.objects.link(ob)
        r = ob.modifiers.new("remallado", "REMESH"); r.mode = "VOXEL"; r.voxel_size = voxel; r.adaptivity = 0.0
        r.use_smooth_shade = True
        hob = None
        if self.huecos is not None:      # lo que se resta (con el sólido exacto, sobre la piel ya fundida)
            hm = bpy.data.meshes.new(nombre + "_huecos"); hm.from_pydata(self.huecos.v, [], self.huecos.f); hm.update(); hm.validate()
            hob = bpy.data.objects.new(nombre + "_huecos", hm); bpy.context.scene.collection.objects.link(hob)
            b = ob.modifiers.new("huecos", "BOOLEAN"); b.operation = "DIFFERENCE"; b.object = hob
            # «Manifold»: rápido y fiable con sólidos cerrados (la piel remallada y los elipsoides lo son); el exacto tardaba
            # más de media hora en una cabeza de vóxel de 3 mm
            try: b.solver = "MANIFOLD"
            except TypeError: b.solver = "FLOAT"
        dg = bpy.context.evaluated_depsgraph_get()
        m1 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(me)
        if hob is not None: hm_ = hob.data; bpy.data.objects.remove(hob, do_unlink=True); bpy.data.meshes.remove(hm_)
        ob = bpy.data.objects.new(nombre + "_piel", m1); bpy.context.scene.collection.objects.link(ob)
        # la zona con detalle: un grupo de vértices (peso 1 = se suaviza del todo; en la cara, poco)
        gs = gd = None
        if self.detalle:
            gs = ob.vertex_groups.new(name="suave"); gd = ob.vertex_groups.new(name="cara")
            for v in m1.vertices:
                w = self._peso_detalle(v.co)
                gs.add([v.index], 1.0 - 0.5 * w, "REPLACE")
                if w > 0.01: gd.add([v.index], w, "REPLACE")
        if suave:
            s = ob.modifiers.new("suave", "LAPLACIANSMOOTH"); s.iterations = suave; s.lambda_factor = factor
            s.use_volume_preserve = True; s.use_normalized = True
            if gs is not None: s.vertex_group = gs.name
        dg = bpy.context.evaluated_depsgraph_get()
        m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bpy.data.objects.remove(ob, do_unlink=True); bpy.data.meshes.remove(m1)
        n0 = sum(len(p.vertices) - 2 for p in m2.polygons)
        ob2 = bpy.data.objects.new(nombre + "_red", m2); bpy.context.scene.collection.objects.link(ob2)
        d = ob2.modifiers.new("reducir", "DECIMATE"); d.ratio = min(1.0, tris / max(1, n0)); d.use_collapse_triangulate = True
        if FACTOR_CARA > 0 and self.detalle and "cara" in ob2.vertex_groups:      # (en el diezmado, invertido = protege)
            d.vertex_group = "cara"; d.invert_vertex_group = True; d.vertex_group_factor = FACTOR_CARA
        t = ob2.modifiers.new("tri", "TRIANGULATE")
        dg = bpy.context.evaluated_depsgraph_get()
        m3 = bpy.data.meshes.new_from_object(ob2.evaluated_get(dg))
        bpy.data.objects.remove(ob2, do_unlink=True); bpy.data.meshes.remove(m2)
        n3 = len(m3.polygons)
        if n3 > tris * 1.15:
            # protegida la cara, el diezmado no llega al total (si toda la pieza es cara, casi no reduce: una cabeza de toro
            # salía con 47.000 triángulos y la tropa tardaba media hora). Segunda pasada, ya sin proteger, hasta «tris»
            ob3 = bpy.data.objects.new(nombre + "_red2", m3); bpy.context.scene.collection.objects.link(ob3)
            d = ob3.modifiers.new("reducir2", "DECIMATE"); d.ratio = tris / n3; d.use_collapse_triangulate = True
            ob3.modifiers.new("tri", "TRIANGULATE")
            dg = bpy.context.evaluated_depsgraph_get()
            m4 = bpy.data.meshes.new_from_object(ob3.evaluated_get(dg))
            bpy.data.objects.remove(ob3, do_unlink=True); bpy.data.meshes.remove(m3); m3 = m4
        verts = [tuple(v.co) for v in m3.vertices]
        caras = [tuple(p.vertices) for p in m3.polygons]
        bpy.data.meshes.remove(m3)
        return verts, caras


FACTOR_CARA = 0.0       # proteger la cara al diezmar (0: no). Con cualquier valor, el diezmado se cebaba en lo demás y
                        # se perdían las orejas del lobo: la cara se protege solo del suavizado


def suave_paso(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
