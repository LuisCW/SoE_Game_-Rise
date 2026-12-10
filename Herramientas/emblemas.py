# -*- coding: utf-8 -*-
"""
Los emblemas pintados de los escudos y estandartes de las figuras (detalle_figuras.py los calca con relieve): los mismos de los
edificios de cada pueblo, dibujados con más detalle. Cada PNG es blanco sobre transparente; la luminancia lleva el relieve
interior (las plumas, las vetas), el alfa la silueta.

    python Herramientas/emblemas.py          → Herramientas/emblemas/<nombre>.png  (1024×1024)

  ave      el águila de la legión con las alas abiertas, en una corona de laurel (Imperio)
  nueve    el Círculo de los Nueve: nueve piedras en un anillo y un trisquel (Avalorn)
  hachas   dos hachas cruzadas en un anillo de nudos (Nordmark)
  llama    la llama de Azhar en un sol de rayos (Zahar)
  disco    el disco solar alado (Nekhar)
  orla     una orla de cenefa para el borde de los escudos redondos
Los diseños son una propuesta (los pueblos y sus símbolos de los edificios, no canon).
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
SAL = os.path.join(AQUI, "emblemas")
T = 1024; K = 2            # se dibuja al doble y se reduce (bordes suaves)
W = T * K


def lienzo():
    return Image.new("L", (W, W), 0), Image.new("L", (W, W), 0)


def P(x, y):
    """De coordenadas −1…1 (y hacia arriba) a píxeles."""
    return ((x * 0.5 + 0.5) * W, (0.5 - y * 0.5) * W)


def poli(d, pts, v=255):
    d.polygon([P(*p) for p in pts], fill=v)


def elipse(d, cx, cy, rx, ry, v=255, ancho=0):
    a = P(cx - rx, cy + ry); b = P(cx + rx, cy - ry)
    if ancho: d.ellipse([a, b], outline=v, width=int(ancho * W / 2))
    else: d.ellipse([a, b], fill=v)


def linea(d, pts, ancho, v=255):
    d.line([P(*p) for p in pts], fill=v, width=max(1, int(ancho * W / 2)), joint="curve")


def bezier(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def guardar(nombre, a, l):
    """a: silueta; l: luminancia (relieve). Blanco con el alfa de la silueta y la luminancia de dentro."""
    a = a.resize((T, T), Image.LANCZOS); l = l.resize((T, T), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1.2))
    im = Image.merge("RGBA", (l, l, l, a))
    os.makedirs(SAL, exist_ok=True)
    im.save(os.path.join(SAL, nombre + ".png"))
    print("emblema", nombre)


def espejo(pts): return [(-x, y) for x, y in reversed(pts)]


# ───────────────────────── el águila de la legión ─────────────────────────

def ave():
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    # la corona de laurel: dos ramas de hojas alrededor
    for s in (-1, 1):
        for k in range(11):
            t = 0.12 + k * 0.075
            ang = -math.pi / 2 - s * (t * math.pi)
            cx, cy = 0.86 * math.cos(ang), 0.86 * math.sin(ang) * 1.0
            tg = ang - s * math.pi / 2
            for lado in (-1, 1):
                aa = tg + lado * 0.75
                hoja = [(cx, cy), (cx + 0.09 * math.cos(aa - 0.25), cy + 0.09 * math.sin(aa - 0.25)),
                        (cx + 0.17 * math.cos(aa), cy + 0.17 * math.sin(aa)), (cx + 0.09 * math.cos(aa + 0.25), cy + 0.09 * math.sin(aa + 0.25))]
                poli(da, hoja); poli(dl, hoja, 210)
                linea(dl, [(cx, cy), (cx + 0.15 * math.cos(aa), cy + 0.15 * math.sin(aa))], 0.008, 120)
        tallo = [(0.86 * math.cos(-math.pi / 2 - s * t * math.pi), 0.86 * math.sin(-math.pi / 2 - s * t * math.pi)) for t in [0.08 + i * 0.02 for i in range(40)]]
        linea(da, tallo, 0.022); linea(dl, tallo, 0.022, 170)
    # las alas: plumas largas en abanico (de dentro afuera), hacia arriba
    for s in (-1, 1):
        for k in range(7):
            base = (s * (0.1 + 0.035 * k), 0.12 + 0.02 * k)
            ang = math.radians(80 - k * 13) if s > 0 else math.radians(100 + k * 13)
            L = 0.38 + 0.05 * k - 0.004 * k * k
            punta = (base[0] + L * math.cos(ang), base[1] + L * math.sin(ang))
            nrm = (-math.sin(ang), math.cos(ang))
            w = 0.055
            pl = [(base[0] - nrm[0] * w * s, base[1] - nrm[1] * w * s), (punta[0] - nrm[0] * w * 0.5 * s, punta[1] - nrm[1] * w * 0.5 * s), punta,
                  (punta[0] + nrm[0] * w * 0.4 * s, punta[1] + nrm[1] * w * 0.4 * s), (base[0] + nrm[0] * w * s, base[1] + nrm[1] * w * s)]
            poli(da, pl); poli(dl, pl, 235 - 12 * (k % 2))
            linea(dl, [base, punta], 0.01, 140)
        # cobertoras: escamas junto al cuerpo
        for k in range(5):
            for j in range(3):
                cx = s * (0.12 + 0.06 * j + 0.012 * k); cy = 0.3 - 0.06 * k + 0.02 * j
                elipse(da, cx, cy, 0.045, 0.035); elipse(dl, cx, cy, 0.045, 0.035, 200)
                elipse(dl, cx, cy - 0.012, 0.03, 0.016, 150)
    # el cuerpo, el cuello, la cabeza mirando a un lado, el pico
    cuerpo = [(-0.11, 0.32), (-0.13, 0.05), (-0.1, -0.22), (-0.04, -0.34), (0.04, -0.34), (0.1, -0.22), (0.13, 0.05), (0.11, 0.32)]
    poli(da, cuerpo); poli(dl, cuerpo, 225)
    for k in range(6):
        y = 0.26 - k * 0.09
        linea(dl, bezier((-0.1, y), (-0.04, y - 0.04), (0.04, y - 0.04), (0.1, y), 10), 0.012, 150)
    cuello = [(-0.07, 0.3), (-0.06, 0.45), (0.0, 0.53), (0.08, 0.5), (0.08, 0.3)]
    poli(da, cuello); poli(dl, cuello, 230)
    elipse(da, 0.04, 0.55, 0.085, 0.075); elipse(dl, 0.04, 0.55, 0.085, 0.075, 240)
    pico = [(0.1, 0.58), (0.22, 0.56), (0.24, 0.5), (0.18, 0.52), (0.11, 0.5)]
    poli(da, pico); poli(dl, pico, 255)
    elipse(dl, 0.06, 0.57, 0.016, 0.016, 60)
    # la cola en abanico y las garras sobre el rayo
    for k in range(5):
        x = -0.08 + k * 0.04
        cola = [(x - 0.025, -0.3), (x * 1.8 - 0.03, -0.55), (x * 1.8 + 0.03, -0.55), (x + 0.025, -0.3)]
        poli(da, cola); poli(dl, cola, 220 - 15 * (k % 2))
    rayo = [(-0.42, -0.36), (-0.05, -0.4), (-0.12, -0.44), (0.42, -0.42), (0.05, -0.38), (0.12, -0.34)]
    poli(da, rayo); poli(dl, rayo, 250)
    for s in (-1, 1):
        linea(da, [(s * 0.06, -0.3), (s * 0.08, -0.37)], 0.03); linea(dl, [(s * 0.06, -0.3), (s * 0.08, -0.37)], 0.03, 200)
    guardar("ave", a, l)


# ───────────────────────── el Círculo de los Nueve ─────────────────────────

def nueve():
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    elipse(da, 0, 0, 0.66, 0.66, 255, 0.07); elipse(dl, 0, 0, 0.66, 0.66, 220, 0.07)
    elipse(dl, 0, 0, 0.66, 0.66, 130, 0.012)
    for k in range(9):
        ang = 2 * math.pi * k / 9 + math.pi / 2
        cx, cy = 0.82 * math.cos(ang), 0.82 * math.sin(ang)
        pts = [(cx + 0.1 * math.cos(ang + t) * (1.0 + 0.15 * math.sin(3 * t + k)), cy + 0.13 * math.sin(ang + t)) for t in [2 * math.pi * j / 9 for j in range(9)]]
        poli(da, pts); poli(dl, pts, 235)
        elipse(dl, cx, cy, 0.05, 0.06, 180)
    # el trisquel: tres espirales
    for k in range(3):
        a0 = 2 * math.pi * k / 3
        pts = []
        for i in range(60):
            t = i / 59
            r = 0.05 + 0.4 * t
            ang = a0 + t * 3.2
            pts.append((r * math.cos(ang) * 0.95, r * math.sin(ang) * 0.95))
        linea(da, pts, 0.075); linea(dl, pts, 0.075, 235); linea(dl, pts, 0.018, 140)
    elipse(da, 0, 0, 0.08, 0.08); elipse(dl, 0, 0, 0.08, 0.08, 255)
    guardar("nueve", a, l)


# ───────────────────────── las hachas cruzadas ─────────────────────────

def hachas():
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    # anillo de nudos: dos cintas que se cruzan en ondas
    for fase in (0.0, math.pi):
        pts = [((0.8 + 0.06 * math.sin(12 * t + fase)) * math.cos(t), (0.8 + 0.06 * math.sin(12 * t + fase)) * math.sin(t)) for t in [2 * math.pi * i / 400 for i in range(401)]]
        linea(da, pts, 0.05); linea(dl, pts, 0.05, 210 if fase == 0 else 180); linea(dl, pts, 0.012, 120)
    for s in (-1, 1):
        ang = math.radians(90 + s * 38)
        d = (math.cos(ang), math.sin(ang)); n = (-d[1], d[0])
        base = (-d[0] * 0.62, -d[1] * 0.62); punta = (d[0] * 0.55, d[1] * 0.55)
        asta = [(base[0] + n[0] * 0.035, base[1] + n[1] * 0.035), (punta[0] + n[0] * 0.03, punta[1] + n[1] * 0.03),
                (punta[0] - n[0] * 0.03, punta[1] - n[1] * 0.03), (base[0] - n[0] * 0.035, base[1] - n[1] * 0.035)]
        poli(da, asta); poli(dl, asta, 170)
        for k in range(4):
            t = -0.5 + k * 0.08
            linea(dl, [(d[0] * t + n[0] * 0.035, d[1] * t + n[1] * 0.035), (d[0] * (t + 0.03) - n[0] * 0.035, d[1] * (t + 0.03) - n[1] * 0.035)], 0.01, 100)
        # la hoja barbuda hacia fuera
        o = (punta[0] - d[0] * 0.08, punta[1] - d[1] * 0.08)
        hs = s
        hoja = [(o[0] + n[0] * 0.02 * hs, o[1] + n[1] * 0.02 * hs), (o[0] + d[0] * 0.1 + n[0] * 0.05 * hs, o[1] + d[1] * 0.1 + n[1] * 0.05 * hs),
                (o[0] + d[0] * 0.2 + n[0] * 0.34 * hs, o[1] + d[1] * 0.2 + n[1] * 0.34 * hs),
                (o[0] - d[0] * 0.25 + n[0] * 0.36 * hs, o[1] - d[1] * 0.25 + n[1] * 0.36 * hs),
                (o[0] - d[0] * 0.16 + n[0] * 0.05 * hs, o[1] - d[1] * 0.16 + n[1] * 0.05 * hs)]
        poli(da, hoja); poli(dl, hoja, 245)
        filo = [hoja[2], hoja[3]]
        linea(dl, filo, 0.03, 255)
        linea(dl, [(o[0] + n[0] * 0.08 * hs, o[1] + n[1] * 0.08 * hs), (o[0] + d[0] * 0.02 + n[0] * 0.25 * hs, o[1] + d[1] * 0.02 + n[1] * 0.25 * hs)], 0.012, 150)
    guardar("hachas", a, l)


# ───────────────────────── la llama de Azhar ─────────────────────────

def llama():
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    for k in range(24):
        ang = 2 * math.pi * k / 24
        r0, r1 = 0.62, 0.9 if k % 2 == 0 else 0.78
        w = 0.07 if k % 2 == 0 else 0.05
        pts = [(r0 * math.cos(ang - w), r0 * math.sin(ang - w)), (r1 * math.cos(ang), r1 * math.sin(ang)), (r0 * math.cos(ang + w), r0 * math.sin(ang + w))]
        poli(da, pts); poli(dl, pts, 220)
    elipse(da, 0, 0, 0.62, 0.62, 255, 0.05); elipse(dl, 0, 0, 0.62, 0.62, 200, 0.05)
    def lengua(esc, v):
        izq = bezier((0.0, -0.42 * esc), (-0.42 * esc, -0.3 * esc), (-0.3 * esc, 0.15 * esc), (-0.12 * esc, 0.2 * esc), 20) + \
              bezier((-0.12 * esc, 0.2 * esc), (-0.2 * esc, 0.35 * esc), (-0.05 * esc, 0.45 * esc), (0.0, 0.6 * esc), 16)
        pts = izq + espejo(izq)
        poli(da, pts); poli(dl, pts, v)
    lengua(1.0, 200); lengua(0.72, 235); lengua(0.45, 255)
    base = [(-0.3, -0.45), (0.3, -0.45), (0.25, -0.52), (-0.25, -0.52)]
    poli(da, base); poli(dl, base, 230)
    guardar("llama", a, l)


# ───────────────────────── el disco solar alado ─────────────────────────

def disco():
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    for s in (-1, 1):
        for fila in range(4):
            y0 = 0.1 - fila * 0.075
            largo = 0.95 - fila * 0.13
            for k in range(9 - fila):
                x0 = s * (0.22 + k * (largo - 0.22) / (9 - fila))
                x1 = s * (0.22 + (k + 1) * (largo - 0.22) / (9 - fila))
                caida = 0.04 * (k / 8) ** 1.5
                pl = [(x0, y0 + 0.04 - caida), (x1, y0 + 0.04 - caida - 0.01), (x1 + s * 0.01, y0 - 0.05 - caida), (x0, y0 - 0.04 - caida)]
                poli(da, pl); poli(dl, pl, 240 - 10 * ((k + fila) % 2)); linea(dl, [(x1, y0 + 0.04 - caida), (x1 + s * 0.01, y0 - 0.05 - caida)], 0.01, 150)
        # las serpientes (uraeus) a los lados del disco
        cobra = [(s * 0.2, -0.2), (s * 0.24, 0.05), (s * 0.3, 0.12), (s * 0.27, 0.2), (s * 0.22, 0.12), (s * 0.18, -0.2)]
        poli(da, cobra); poli(dl, cobra, 210)
    elipse(da, 0, 0.05, 0.22, 0.22); elipse(dl, 0, 0.05, 0.22, 0.22, 255)
    elipse(dl, 0, 0.05, 0.16, 0.16, 215)
    guardar("disco", a, l)


def orla():
    """Cenefa para el borde de un escudo redondo: un anillo con olas y puntos (se calca sobre toda la cara)."""
    a, l = lienzo(); da = ImageDraw.Draw(a); dl = ImageDraw.Draw(l)
    elipse(da, 0, 0, 0.97, 0.97, 255, 0.025); elipse(dl, 0, 0, 0.97, 0.97, 230, 0.025)
    elipse(da, 0, 0, 0.82, 0.82, 255, 0.02); elipse(dl, 0, 0, 0.82, 0.82, 230, 0.02)
    pts = [((0.895 + 0.04 * math.sin(32 * t)) * math.cos(t), (0.895 + 0.04 * math.sin(32 * t)) * math.sin(t)) for t in [2 * math.pi * i / 800 for i in range(801)]]
    linea(da, pts, 0.018); linea(dl, pts, 0.018, 220)
    for k in range(32):
        t = 2 * math.pi * (k + 0.25) / 32
        r = 0.895 - 0.04
        elipse(da, r * math.cos(t), r * math.sin(t), 0.012, 0.012); elipse(dl, r * math.cos(t), r * math.sin(t), 0.012, 0.012, 255)
    guardar("orla", a, l)


def redondos():
    """Para los escudos redondos (con umbo en el centro): la orla y el emblema pequeño cuatro veces alrededor del umbo."""
    orl = Image.open(os.path.join(SAL, "orla.png"))
    for n in ("ave", "nueve", "hachas", "llama", "disco"):
        em = Image.open(os.path.join(SAL, n + ".png"))
        out = orl.copy()
        t = int(T * 0.27)
        pq = em.resize((t, t), Image.LANCZOS)
        for k in range(4):
            ang = math.pi / 2 * k
            cx = T / 2 + math.cos(ang) * T * 0.27; cy = T / 2 - math.sin(ang) * T * 0.27
            out.alpha_composite(pq.rotate(math.degrees(ang) - 90, resample=Image.BICUBIC), (int(cx - t / 2), int(cy - t / 2)))
        out.save(os.path.join(SAL, n + "_redondo.png"))
        print("emblema", n + "_redondo")


if __name__ == "__main__":
    ave(); nueve(); hachas(); llama(); disco(); orla(); redondos()
