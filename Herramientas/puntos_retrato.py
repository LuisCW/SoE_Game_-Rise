# -*- coding: utf-8 -*-
"""Los 478 puntos de la cara (MediaPipe Face Landmarker) de los retratos de los héroes, para ajustar a ellos la cara de su
modelo (retrato_cara.py). Corre con el Python de Blender y la carpeta mp_lib del autor:

    set PYTHONPATH=C:/Users/Luis C/Documents/Asterra_Modelos/herramientas/mp_lib
    "<Blender>/5.1/python/bin/python.exe" Herramientas/puntos_retrato.py <salida.json> id=ruta [id=ruta …]

Para cada retrato guarda: el tamaño de la imagen, los puntos (x, y en píxeles; z en píxeles, MediaPipe: negativo = hacia la
cámara), la matriz de giro de la cabeza que estima MediaPipe y las mezclas de expresión (para saber si sonríe o entorna los
ojos). Deja al lado <id>_puntos.png con los puntos dibujados, para comprobarlo a ojo.
"""
import sys, json, os
import numpy as np, cv2, mediapipe as mp
from mediapipe.tasks import python as P
from mediapipe.tasks.python import vision as V

MODELO = "C:/Users/Luis C/Documents/Asterra_Modelos/herramientas/face_landmarker.task"
salida = sys.argv[1]
det = V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(
    base_options=P.BaseOptions(model_asset_path=MODELO), num_faces=1, min_face_detection_confidence=.2, min_face_presence_confidence=.2,
    output_face_blendshapes=True, output_facial_transformation_matrixes=True))
res = json.load(open(salida, encoding="utf-8")) if os.path.exists(salida) else {}
for arg in sys.argv[2:]:
    hid, ruta = arg.split("=", 1)
    img = cv2.imdecode(np.fromfile(ruta, np.uint8), 1)
    H, W = img.shape[:2]

    def detectar(im):
        return det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(im, cv2.COLOR_BGR2RGB)))
    r = detectar(img)
    recorte = (0, 0, 1.0)
    if r.face_landmarks:
        # segunda pasada sobre un recorte de la cara: más precisa en retratos de cuerpo entero
        p = np.array([[l.x * W, l.y * H] for l in r.face_landmarks[0]])
        x0, y0 = p.min(0); x1, y1 = p.max(0)
        lado = max(x1 - x0, y1 - y0) * 2.0; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        X0, Y0 = int(max(0, cx - lado / 2)), int(max(0, cy - lado / 2))
        X1, Y1 = int(min(W, cx + lado / 2)), int(min(H, cy + lado / 2))
        rec = cv2.resize(img[Y0:Y1, X0:X1], None, fx=768 / (X1 - X0), fy=768 / (X1 - X0), interpolation=cv2.INTER_CUBIC)
        r2 = detectar(rec)
        if r2.face_landmarks:
            r = r2; recorte = (X0, Y0, (X1 - X0) / 768)
    if not r.face_landmarks:
        print("SIN CARA", hid, ruta, flush=True); continue
    X0, Y0, k = recorte
    w_ = 768 if k != 1.0 else W; h_ = 768 if k != 1.0 else H
    pts = [[X0 + l.x * w_ * k, Y0 + l.y * h_ * k, l.z * w_ * k] for l in r.face_landmarks[0]]
    bs = {c.category_name: round(c.score, 3) for c in r.face_blendshapes[0]} if r.face_blendshapes else {}
    mat = np.array(r.facial_transformation_matrixes[0]).tolist() if r.facial_transformation_matrixes else None
    res[hid] = {"ruta": ruta, "ancho": W, "alto": H, "puntos": pts, "giro": mat, "expresion": bs}
    vis = img.copy()
    for x, y, _ in pts: cv2.circle(vis, (int(x), int(y)), 2, (0, 255, 0), -1)
    a = np.array(pts)[:, :2]; x0, y0 = a.min(0); x1, y1 = a.max(0); m = (x1 - x0) * 0.4
    vis = vis[int(max(0, y0 - m)):int(y1 + m), int(max(0, x0 - m)):int(x1 + m)]
    cv2.imencode(".png", vis)[1].tofile(os.path.join(os.path.dirname(salida), hid + "_puntos.png"))
    io_ = np.linalg.norm((a[33] + a[133]) / 2 - (a[263] + a[362]) / 2)
    print("OK", hid, "distancia entre ojos %.0f px" % io_, "sonrisa %.2f" % ((bs.get("mouthSmileLeft", 0) + bs.get("mouthSmileRight", 0)) / 2), flush=True)
json.dump(res, open(salida, "w", encoding="utf-8"))
