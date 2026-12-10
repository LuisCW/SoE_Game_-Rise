# -*- coding: utf-8 -*-
"""Retrato y modelo lado a lado, con la misma escala (alineados por los ojos), para juzgar el parecido a ojo.
    PYTHONPATH=<mp_lib> "<Blender>/5.1/python/bin/python.exe" Herramientas/panel_retrato.py <carpeta> id [id …]
Lee <carpeta>/puntos.json (el retrato) y <carpeta>/<id>_modelo.png(.json) o cualquier <id>_*.png indicado con id:archivo."""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

carpeta = sys.argv[1]
puntos = json.load(open(os.path.join(carpeta, "puntos.json"), encoding="utf-8"))


def recorte(img, p, W=420, H=520):
    l = (p[33] + p[133]) / 2; r = (p[263] + p[362]) / 2; m = (l + r) / 2; io = np.linalg.norm(r - l)
    s = W / (io * 3.4); ang = np.degrees(np.arctan2(*(r - l)[::-1]))
    M = cv2.getRotationMatrix2D((float(m[0]), float(m[1])), float(ang), float(s))
    M[0, 2] += W / 2 - m[0]; M[1, 2] += H * 0.4 - m[1]
    return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderValue=(40, 40, 40))


filas = []
for arg in sys.argv[2:]:
    hid, _, arch = arg.partition(":")
    ret = cv2.imdecode(np.fromfile(puntos[hid]["ruta"], np.uint8), 1)
    a = np.array(puntos[hid]["puntos"])[:, :2]
    paneles = [recorte(ret, a)]
    for f in (arch.split(",") if arch else [hid + "_modelo.png"]):
        ruta = os.path.join(carpeta, f)
        if not os.path.exists(ruta + ".json"):
            import subprocess
            subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "puntos_retrato.py"), ruta + ".json", "m=" + ruta],
                           capture_output=True, env=os.environ)
        d = json.load(open(ruta + ".json"))
        img = cv2.imdecode(np.fromfile(ruta, np.uint8), 1)
        paneles.append(recorte(img, np.array(d["m"]["puntos"])[:, :2]))
    fila = np.hstack(paneles)
    cv2.putText(fila, hid, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (240, 240, 240), 2)
    filas.append(fila)
w = max(f.shape[1] for f in filas)
filas = [np.hstack([f, np.full((f.shape[0], w - f.shape[1], 3), 40, np.uint8)]) for f in filas]
cv2.imencode(".png", np.vstack(filas))[1].tofile(os.path.join(carpeta, "panel.png"))
print("panel", os.path.join(carpeta, "panel.png"))
