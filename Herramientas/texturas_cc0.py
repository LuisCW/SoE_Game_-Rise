# -*- coding: utf-8 -*-
"""
Sustituye las texturas de los edificios (Assets/Resources/Modelos/Edificios/Texturas, ver texturas_edificios.py) por fotos de
materiales reales de Poly Haven (polyhaven.com, licencia CC0: libres, sin obligación de citar). Las que no están en la tabla
(agua, fuego, hoja, oro, jeroglífico, las de tropas…) se quedan las dibujadas por código, reescaladas al mismo tamaño.

    python Herramientas/texturas_cc0.py              (descarga lo que falte a Modelado/Texturas_CC0 y escribe las texturas)
    python Herramientas/texturas_cc0.py --sin-red    (solo con lo ya descargado)

Ejecútalo DESPUÉS de texturas_edificios.py: esa escribe las 30 a 512 px y esta deja todas a LADO px (la matriz del juego
exige el mismo tamaño en todas; ImportarEdificios.cs las importa hasta 1024).

Formato que espera el juego (Edificio.shader): NN_nombre.png = color en torno a 0,8 (se multiplica por el tinte del
material, ×1,26) con la lisura en el alfa; NN_nombre_n.png = normales en espacio tangente (convención OpenGL, la de Unity).
"""
import json
import os
import sys
import urllib.request

import numpy as np
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(AQUI, "..", "Assets", "Resources", "Modelos", "Edificios", "Texturas")
CACHE = os.path.join(AQUI, "..", "Modelado", "Texturas_CC0")
LADO = 1024
RES = "2k"          # se descarga a 2k y se reduce: sale más nítida que la de 1k

# índice: (nombre del archivo, recurso de Poly Haven, color que conserva la foto 0–1, contraste, fuerza de la oclusión de la foto[, giro])
# El azulejo (20) se queda el dibujado: sus estrellas persas no las tiene ninguna foto.
# «color que conserva»: 0 = solo el tinte del material manda el color; 1 = las variaciones de color de la foto enteras.
TABLA = {
    0:  ("marmol",      "marble_01",                0.6, 1.0, 0.3),
    1:  ("sillar",      "sandstone_blocks_08",      0.5, 1.1, 0.8),
    2:  ("estuco",      "white_rough_plaster",      0.4, 0.8, 0.4),
    3:  ("teja",        "clay_roof_tiles_02",       0.6, 1.1, 0.9),
    4:  ("madera",      "weathered_brown_planks",   0.5, 1.0, 0.7),
    5:  ("losas",       "large_floor_tiles_02",     0.5, 1.1, 0.8),
    6:  ("tierra",      "dirt",                     0.6, 1.0, 0.5),
    7:  ("roca",        "rock_face",                0.6, 1.0, 0.7),
    10: ("tela",        "rough_linen",              0.2, 1.3, 0.4),
    14: ("paja",        "thatch_roof_angled",       0.6, 1.0, 0.8),
    15: ("ladrillo",    "medieval_red_brick",       0.6, 1.0, 0.8),
    19: ("lona",        "hessian_230",              0.3, 1.2, 0.5),
    22: ("mamposteria", "old_stone_wall",           0.6, 1.0, 0.8),
    23: ("troncos",     "wood_trunk_wall",          0.6, 1.0, 0.8, 90),
    32: ("corteza",     "bark_brown_02",            0.5, 1.15, 0.8),      # los troncos del paisaje
}


def bajar(recurso, red):
    """Las imágenes de un recurso (color, normales GL, rugosidad, oclusión) en la caché; None las que no haya."""
    os.makedirs(os.path.join(CACHE, recurso), exist_ok=True)
    mapas = {"color": "Diffuse", "normal": "nor_gl", "rugosidad": "Rough", "ao": "AO"}
    res = {}
    info = None
    for clave, nombre in mapas.items():
        ruta = os.path.join(CACHE, recurso, "%s_%s.jpg" % (clave, RES))
        if not os.path.exists(ruta) and red:
            if info is None:
                req = urllib.request.Request("https://api.polyhaven.com/files/" + recurso, headers={"User-Agent": "asset-fetch/1.0"})
                info = json.load(urllib.request.urlopen(req, timeout=60))
            try:
                url = info[nombre][RES]["jpg"]["url"]
            except KeyError:
                url = None
            if url:
                req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"})
                with open(ruta, "wb") as f: f.write(urllib.request.urlopen(req, timeout=120).read())
                print("  bajado", recurso, clave)
        res[clave] = ruta if os.path.exists(ruta) else None
    return res


def leer(ruta, modo="RGB"):
    im = Image.open(ruta).convert(modo)
    if im.size != (LADO, LADO): im = im.resize((LADO, LADO), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def convertir(i, nombre, recurso, conserva, contraste, f_ao, red, giro=0):
    m = bajar(recurso, red)
    if not m["color"] or not m["normal"]:
        print("FALTA", recurso, "(se queda la dibujada)"); return False
    c = leer(m["color"])
    if m["ao"] and f_ao > 0:
        c = c * (1 - f_ao + f_ao * leer(m["ao"], "L")[..., None])
    media = c.reshape(-1, 3).mean(0)
    n = c / np.maximum(media, 1e-3)                       # media 1 por canal: el tinte del material pone el color
    gris = (n * np.array([0.299, 0.587, 0.114])).sum(2, keepdims=True)
    n = gris + (n - gris) * conserva
    n = 1 + (n - 1) * contraste
    # las luces muy fuertes se comprimen en vez de recortarse (el juego guarda a 0,8 para poder aclarar hasta 1,25)
    n = np.where(n > 1.0, 1.0 + (1 - np.exp(-(n - 1.0) * 1.6)) / 1.6, n)
    rug = leer(m["rugosidad"], "L") if m["rugosidad"] else np.full((LADO, LADO), 0.7, np.float32)
    rgba = np.dstack([np.clip(n * 0.8, 0, 1), np.clip(1 - rug, 0, 1)])
    col = Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA")
    nor = Image.open(m["normal"]).convert("RGB").resize((LADO, LADO), Image.LANCZOS)
    if giro == 90:      # girar el mapa de normales también gira sus vectores: (x, y) → (−y, x)
        col = col.transpose(Image.Transpose.ROTATE_90)
        a = np.asarray(nor.transpose(Image.Transpose.ROTATE_90)).astype(np.int16)
        nor = Image.fromarray(np.dstack([255 - a[..., 1], a[..., 0], a[..., 2]]).astype(np.uint8), "RGB")
    col.save(os.path.join(DEST, "%02d_%s.png" % (i, nombre)))
    nor.save(os.path.join(DEST, "%02d_%s_n.png" % (i, nombre)))
    print("%02d %-12s <- %s" % (i, nombre, recurso))
    return True


def main():
    red = "--sin-red" not in sys.argv
    hechos = set()
    for i, fila in sorted(TABLA.items()):
        if convertir(i, *fila[:5], red, *fila[5:]): hechos.add(i)
    # las demás (dibujadas por código), al mismo tamaño
    for f in sorted(os.listdir(DEST)):
        if not f.endswith(".png"): continue
        if int(f[:2]) in hechos: continue
        ruta = os.path.join(DEST, f)
        im = Image.open(ruta)
        if im.size != (LADO, LADO):
            im.resize((LADO, LADO), Image.LANCZOS).save(ruta)
            print("reescalada", f)


if __name__ == "__main__":
    main()
