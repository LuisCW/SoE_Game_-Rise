# -*- coding: utf-8 -*-
"""El detalle de la cara del retrato, sin su luz, para pintarlo sobre la piel del modelo (detalle_figuras.py, Cara.retrato).

    PYTHONPATH=<mp_lib> "<Blender>/5.1/python/bin/python.exe" Herramientas/detalle_retrato.py <carpeta> id [id …]

Para cada héroe deja <carpeta>/<id>_detalle.png, del tamaño del retrato:
  RGB = retrato / retrato desenfocado (por canal), × 0,5: lo que cambia de cerca (cejas, párpados, arrugas, surcos, el rojo de
        los labios, la sombra de la barba) y no la luz, que cambia despacio. 0,5 = sin cambio; se multiplica por 2 al usarlo.
  A   = dónde vale: el óvalo de la cara (los puntos del contorno), algo encogido y con el borde suave; menos en la frente
        alta (el pelo la tapa) y nada fuera.
"""
import sys, os, json
import numpy as np, cv2

carpeta = sys.argv[1]
puntos = json.load(open(os.path.join(carpeta, "puntos.json"), encoding="utf-8"))
OVALO = [10, 338, 297, 332, 284, 251, 389, 356, 454, 323, 361, 288, 397, 365, 379, 378, 400, 377, 152, 148, 176, 149, 150, 136, 172, 58,
         132, 93, 234, 127, 162, 21, 54, 103, 67, 109]
for hid in sys.argv[2:]:
    d = puntos[hid]
    img = cv2.imdecode(np.fromfile(d["ruta"], np.uint8), 1).astype(np.float32) / 255.0
    p = np.array(d["puntos"])[:, :2]
    io = np.linalg.norm((p[33] + p[133]) / 2 - (p[263] + p[362]) / 2)
    lin = img ** 2.2                                   # en lineal (el horneado trabaja en lineal)
    sig = io * 0.42
    borrosa = cv2.GaussianBlur(lin, (0, 0), sig)
    rat = np.clip(lin / np.maximum(borrosa, 1e-3), 0.3, 1.7)
    # el contraste del retrato, algo suavizado (la luz dura de algunos retratos marca demasiado los pliegues)
    rat = 1.0 + (rat - 1.0) * 0.85
    # la máscara: el óvalo encogido hacia su centro, con el borde suave
    ov = p[OVALO]; c = ov.mean(0)
    ov = c + (ov - c) * 0.9
    m = np.zeros(img.shape[:2], np.float32)
    cv2.fillPoly(m, [ov.astype(np.int32)], 1.0)
    # la frente alta, a medias (el nacimiento del pelo y los mechones que caen)
    ceja_y = min(p[105][1], p[334][1])
    yy = np.arange(img.shape[0], dtype=np.float32)[:, None]
    m *= np.clip(1.0 - (ceja_y - io * 0.25 - yy) / (io * 0.5), 0.35, 1.0)
    m = cv2.GaussianBlur(m, (0, 0), io * 0.12)
    out = np.dstack([rat[..., 2] * 0.5, rat[..., 1] * 0.5, rat[..., 0] * 0.5, m])      # RGBA (cv2 es BGR)
    out = np.clip(out * 65535, 0, 65535).astype(np.uint16)
    # cv2 escribe BGRA: se le da en ese orden
    cv2.imencode(".png", out[..., [2, 1, 0, 3]])[1].tofile(os.path.join(carpeta, hid + "_detalle.png"))
    # para mirarlo: el detalle sobre un gris de piel, solo dentro de la máscara
    ver = (np.clip(rat * 0.55, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    ver = (ver * m[..., None] + 60 * (1 - m[..., None])).astype(np.uint8)
    x0, y0 = p.min(0).astype(int); x1, y1 = p.max(0).astype(int)
    cv2.imencode(".png", ver[max(0, y0 - 40):y1 + 40, max(0, x0 - 40):x1 + 40])[1].tofile(os.path.join(carpeta, hid + "_detalle_ver.png"))
    print("detalle", hid, "io %.0f px" % io, flush=True)
