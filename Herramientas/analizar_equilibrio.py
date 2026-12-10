# -*- coding: utf-8 -*-
"""
Analiza los CSV de las pruebas de equilibrio («SoE_Dominios.exe -autoprueba -equilibrio -modo todo»).

    python Herramientas/analizar_equilibrio.py <carpeta con equilibrio_*.csv> [--ajustar]

· Tropas: «valor» = vida de edificios destruida de más por cada espacio que se añade de esa tropa a un
  ejército base, frente a la media de su base (ciudad o puerto). Recoge el daño en área en los dos sentidos:
  el que hacen (salpicaduras contra edificios y muros juntos, curas en área) y el que reciben (catapultas,
  faros y defensas propias contra las tropas amontonadas).
· Héroes: lo que suma el héroe sin usar la habilidad y lo que suma además la habilidad.
· Civilizaciones: estrellas y porcentaje medios de cada una atacando a las demás.

Con --ajustar, actualiza Herramientas/ajustes_equilibrio.json: cada tropa se acerca a su objetivo
(1,0 las normales, más las criaturas) multiplicando su vida y su daño. Luego hay que volver a ejecutar
generar_datos.py.
"""
import csv, glob, json, math, os, sys
from collections import defaultdict

AQUI = os.path.dirname(os.path.abspath(__file__))
AJUSTES = os.path.join(AQUI, "ajustes_equilibrio.json")
TROPAS = os.path.join(AQUI, "..", "Assets", "Resources", "Datos", "tropas.json")

# Valor por espacio que debe tener cada clase respecto a la media de su base. Las criaturas cuestan el doble
# por espacio (y piden mármol), así que pueden rendir algo más.
OBJETIVO = {"criatura": 1.25, "bestiaMarina": 1.15}


def leer(carpeta, modo):
    filas = []
    for f in glob.glob(os.path.join(carpeta, "equilibrio_%s*.csv" % modo)):
        with open(f, encoding="utf-8") as h:
            for r in csv.DictReader(h, delimiter=";"):
                for k in ("porcentaje", "vidaDestruida", "vidaTotal", "danoPrueba", "danoHabilidad", "naval0", "naval1",
                          "naval2", "navalOcioso", "navalTotal", "segundos"):
                    r[k] = float(r[k])
                for k in ("espacio", "estrellas", "usadas", "perdidas", "centro", "nivel"):
                    r[k] = int(r[k])
                filas.append(r)
    return filas


def tropas(carpeta, catalogo):
    filas = leer(carpeta, "tropas")
    if not filas: return {}
    base = {}
    for r in filas:
        if r["config"] == "base": base[(r["civ"], r["base"], r["defensor"], r["semilla"])] = r
    ganancia = defaultdict(lambda: [0.0, 0.0, 0.0])  # (civ, base, id) -> [vida de más, espacio de más, daño propio]
    for r in filas:
        if r["config"] != "mas": continue
        b = base[(r["civ"], r["base"], r["defensor"], r["semilla"])]
        g = ganancia[(r["civ"], r["base"], r["prueba"])]
        g[0] += r["vidaDestruida"] - b["vidaDestruida"]
        g[1] += r["espacio"] - b["espacio"]
        g[2] += r["danoPrueba"]
    valor = {k: v[0] / max(1, v[1]) for k, v in ganancia.items()}
    media = {}
    for b in ("ciudad", "puerto"):
        vs = [v for k, v in valor.items() if k[1] == b]
        media[b] = sum(vs) / len(vs) if vs else 1
    res = {}
    print("\n== TROPAS: vida destruida de más por espacio, relativa a la media de su base ==")
    for b in ("ciudad", "puerto"):
        print("\n  %s (media %.0f de vida por espacio)" % (b.upper(), media[b]))
        print("  %-10s %-20s %-12s %6s %8s %8s" % ("civ", "tropa", "clase", "valor", "objetivo", "propio/e"))
        for k in sorted((k for k in valor if k[1] == b), key=lambda k: (k[0], catalogo[k[2]]["nivelEdificio"] + (10 if catalogo[k[2]]["edificio"] == "guarida" else 0))):
            t = catalogo[k[2]]
            rel = valor[k] / media[b]
            obj = OBJETIVO.get(t["clase"], 1.0)
            res[k[2]] = (rel, obj)
            marca = " <<" if rel < obj * 0.7 else " >>" if rel > obj * 1.4 else ""
            print("  %-10s %-20s %-12s %6.2f %8.2f %8.0f%s" % (k[0], k[2], t["clase"], rel, obj, ganancia[k][2] / max(1, ganancia[k][1]), marca))
    return res


def heroes(carpeta):
    filas = leer(carpeta, "heroes")
    if not filas: return
    base = {(r["civ"], r["base"], r["defensor"], r["semilla"]): r for r in filas if r["config"] == "base"}
    acc = defaultdict(lambda: defaultdict(float))
    for r in filas:
        if r["config"] == "base": continue
        b = base[(r["civ"], r["base"], r["defensor"], r["semilla"])]
        a = acc[(r["civ"], r["base"], r["prueba"])]
        a[r["config"]] += r["vidaDestruida"] - b["vidaDestruida"]
        a[r["config"] + "_n"] += 1
        if r["config"] == "con": a["directo"] += r["danoHabilidad"]
    print("\n== HÉROES: vida de edificios destruida de más (media por batalla) ==")
    print("  %-10s %-7s %-10s %9s %11s %9s" % ("civ", "base", "héroe", "héroe", "habilidad", "directo"))
    for k in sorted(acc):
        a = acc[k]
        sin = a["sin"] / max(1, a["sin_n"]); con = a["con"] / max(1, a["con_n"])
        print("  %-10s %-7s %-10s %9.0f %11.0f %9.0f" % (k[0], k[1], k[2], sin, con - sin, a["directo"] / max(1, a["con_n"])))


def civs(carpeta):
    filas = leer(carpeta, "civs")
    if not filas: return
    print("\n== CIVILIZACIONES: ejército completo contra bases del mismo nivel (objetivo: 1,6–2,1★ de media) ==")
    for b in ("ciudad", "puerto"):
        acc = defaultdict(lambda: [0, 0.0, 0, 0.0, 0.0, 0.0, 0.0, 0.0])
        for r in filas:
            if r["base"] != b: continue
            a = acc[r["civ"]]
            a[0] += 1; a[1] += r["porcentaje"]; a[2] += r["estrellas"]
            a[3] += r["naval0"]; a[4] += r["naval1"] + r["naval2"]; a[5] += r["vidaDestruida"]
            a[6] += r["navalOcioso"]; a[7] += r["navalTotal"]
        print("\n  %s" % b.upper())
        for c, a in sorted(acc.items()):
            n = a[0]
            linea = "  %-10s %4.2f★  %5.1f %%" % (c, a[2] / n, a[1] / n)
            if b == "puerto":
                linea += "   barcos: %3.0f %% del daño (1.er min %3.0f %%, después %3.0f %%), sin blanco %3.0f %% del tiempo" % (
                    100 * (a[3] + a[4]) / max(1, a[5]), 100 * a[3] / max(1, a[5]), 100 * a[4] / max(1, a[5]), 100 * a[6] / max(1, a[7]))
            print(linea)


def ajustar(res, catalogo):
    aj = json.load(open(AJUSTES, encoding="utf-8")) if os.path.exists(AJUSTES) else {"tropas": {}}
    cambios = 0
    nuevos = {}
    for id, (rel, obj) in res.items():
        if rel <= 0.02: rel = 0.02
        # amortiguado: el valor crece más rápido que la fuerza (una tropa que aguanta más también llega más lejos)
        f = (obj / rel) ** FUERZA
        nuevos[id] = min(1.33, max(0.75, f))
    # los ajustes solo reparten la fuerza entre tropas: su media geométrica por base se deja en 1, y la dureza
    # de las bases se regula aparte (FUERZA_DEFENSA y VIDA_EDIFICIOS en generar_datos.py)
    for b in ("ciudad", "puerto"):
        ids = [t["id"] for t in catalogo.values() if t["base"] == b and not t.get("heroe") and t.get("espacio")]
        if not ids: continue
        g = math.exp(sum(math.log(aj["tropas"].get(i, 1.0) * nuevos.get(i, 1.0)) for i in ids) / len(ids))
        for i in ids:
            v = round(aj["tropas"].get(i, 1.0) * nuevos.get(i, 1.0) / g, 3)
            if abs(v - aj["tropas"].get(i, 1.0)) > 0.005: cambios += 1
            aj["tropas"][i] = v
    json.dump(aj, open(AJUSTES, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
    print("\n%d tropas ajustadas en %s" % (cambios, AJUSTES))


if __name__ == "__main__":
    carpeta = sys.argv[1]
    catalogo = {t["id"]: t for t in json.load(open(TROPAS, encoding="utf-8"))["tropas"]}
    res = tropas(carpeta, catalogo)
    heroes(carpeta)
    civs(carpeta)
    # --fuerza 0.3: cuánto se corrige en cada pasada (más bajo = más suave; las pruebas tienen ruido de ±0,3)
    FUERZA = float(sys.argv[sys.argv.index("--fuerza") + 1]) if "--fuerza" in sys.argv else 0.3
    if "--ajustar" in sys.argv: ajustar(res, catalogo)
