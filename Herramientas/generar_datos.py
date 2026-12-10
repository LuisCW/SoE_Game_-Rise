# -*- coding: utf-8 -*-
"""
Genera los JSON de contenido de «Dominios de Asterra» con fórmulas comunes, para que el equilibrio
(costes, tiempos, vida, daño, espacio) sea coherente entre civilizaciones y niveles.

    python Herramientas/generar_datos.py [carpeta]

Escribe en Assets/Resources/Datos (o en la carpeta indicada, para probar sin recompilar con
«SoE_Dominios.exe -contenido <carpeta>»): edificios.json, tropas.json, investigaciones.json, edictos.json
y civilizaciones.json (sin tocar los nombres que ya tenga). Al final imprime una tabla de comprobación.

Los ajustes medidos en las pruebas de equilibrio (Herramientas/analizar_equilibrio.py) están en
Herramientas/ajustes_equilibrio.json y se aplican al final, tropa por tropa.
"""
import json, math, os, sys

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Assets", "Resources", "Datos")
SALIDA = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else RAIZ
AJUSTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ajustes_equilibrio.json")
CENTRO_MAX = 7     # niveles del centro de la ciudad
CAPITANIA_MAX = 5  # niveles de la capitanía del puerto


def redondear(v):
    if v <= 0: return 0
    if v < 100: return int(round(v / 5.0) * 5)
    if v < 1000: return int(round(v / 25.0) * 25)
    if v < 10000: return int(round(v / 100.0) * 100)
    return int(round(v / 500.0) * 500)


def coste(total, mezcla, centro, marmol_desde=3):
    """Reparte un coste total entre recursos. A partir de cierto nivel del centro, parte se paga en mármol."""
    m = dict(mezcla)
    if centro >= marmol_desde and "marmol" not in m:
        f = 0.2 if centro < 5 else 0.3
        m = {k: v * (1 - f) for k, v in m.items()}
        m["marmol"] = f
    return {k: redondear(total * v) for k, v in m.items() if total * v > 0}


def niveles(n, desde, coste0, crece, mezcla, tiempo0, tiempo_crece, vida0, vida_crece, extra=None, centro_de=None,
            marmol_desde=3):
    """Lista de niveles. «desde» = nivel del centro que pide el nivel 1; luego uno más por nivel."""
    r = []
    for i in range(n):
        c = centro_de(i) if centro_de else min(desde + i, 99)
        nv = {"centro": c, "coste": coste(coste0 * crece ** i, mezcla, c, marmol_desde),
              "tiempo": int(round(tiempo0 * tiempo_crece ** i)), "vida": redondear(vida0 * vida_crece ** i)}
        if extra:
            for k, lista in extra.items():
                nv[k] = lista[i]
        r.append(nv)
    return r


ORO_MADERA = {"oro": 0.7, "madera": 0.3}

# ───────────────────────────── edificios ─────────────────────────────

E = []

def edif(**k):
    E.append(k)
    return k

# — ciudad —
# Los edificios importantes y emblemáticos ocupan más casillas que los corrientes: el centro de la ciudad 8×8 (lo más
# emblemático: tiene que imponer aun con el zoom alejado), la capitanía 6×6;
# la guarida, la biblioteca, la academia, el taller de alquimia, el arsenal, el faro y la defensa propia 4×4; el astillero 5×5.
edif(tipo="centro", base="ciudad", nombre="Centro de la ciudad", tamano=8, categoria="centro",
     guarda=["oro", "comida", "madera", "marmol"], maximos=[1] * 7,
     descripcion="Corazón de la ciudad. Su nivel marca hasta dónde puede crecer todo lo demás.",
     niveles=[dict(centro=0, coste=coste(t, {"oro": 0.65, "madera": 0.35}, i + 1), tiempo=tt, vida=v, capacidad=cap)
              for i, (t, tt, v, cap) in enumerate(zip([0, 1200, 5000, 14000, 32000, 60000, 100000],
                                                    [0, 30, 90, 180, 300, 420, 600],
                                                    [900, 1400, 2100, 3000, 4200, 5500, 7000],
                                                    [1000, 2500, 5000, 8000, 12000, 17000, 24000]))])

PROD = [40, 70, 110, 160, 230, 310, 400]
CAPP = [400, 900, 1800, 3000, 5000, 7500, 11000]
for tipo, nombre, produce, mezcla, desc in [
    ("mina", "Mina de oro", "oro", {"comida": 0.6, "madera": 0.4}, "Produce oro, incluso con el juego cerrado."),
    ("granja", "Granja", "comida", {"oro": 0.6, "madera": 0.4}, "Produce comida para entrenar tropas y criaturas."),
    ("aserradero", "Aserradero", "madera", {"oro": 0.7, "comida": 0.3}, "Corta y sierra madera para las obras y los barcos."),
]:
    edif(tipo=tipo, base="ciudad", nombre=nombre, descripcion=desc, tamano=3, categoria="recurso", produce=produce,
         maximos=[1, 2, 3, 4, 5, 5, 6] if tipo != "aserradero" else [1, 1, 2, 3, 3, 4, 4],
         niveles=niveles(7, 1, 150, 2.25, mezcla, 5, 1.85, 300, 1.15, {"produccion": PROD, "capacidad": CAPP}))
edif(tipo="cantera", base="ciudad", nombre="Cantera de mármol", tamano=3, categoria="recurso", produce="marmol",
     descripcion="Saca bloques de mármol. Hace falta para los niveles altos.", desbloqueaCentro=2,
     maximos=[0, 1, 1, 2, 2, 3, 3],
     niveles=niveles(6, 2, 600, 2.2, {"oro": 0.6, "madera": 0.4}, 15, 1.7, 360, 1.15,
                     {"produccion": [25, 40, 60, 85, 115, 150], "capacidad": [300, 700, 1300, 2200, 3500, 5200]}))

CAPA = [2000, 5000, 10000, 18000, 30000, 45000, 65000]
for tipo, nombre, guarda, mezcla, desc, maxs in [
    ("almacenOro", "Tesoro", ["oro"], {"comida": 0.5, "madera": 0.5}, "Guarda el oro.", [1, 1, 2, 2, 3, 3, 4]),
    ("almacenGrano", "Granero", ["comida"], {"oro": 0.5, "madera": 0.5}, "Guarda la comida.", [1, 1, 2, 2, 3, 3, 4]),
    ("almacen", "Almacén de obras", ["madera", "marmol"], {"oro": 0.6, "comida": 0.4},
     "Guarda la madera y el mármol.", [1, 1, 2, 2, 2, 3, 3]),
]:
    edif(tipo=tipo, base="ciudad", nombre=nombre, descripcion=desc, tamano=3, categoria="almacen", guarda=guarda,
         maximos=maxs, niveles=niveles(7, 1, 300, 2.3, mezcla, 8, 1.75, 450, 1.18, {"capacidad": CAPA}))

edif(tipo="cuartel", base="ciudad", nombre="Cuartel", tamano=3, categoria="militar", maximos=[1] * 7,
     descripcion="Entrena las tropas. Cada nivel desbloquea una tropa nueva.",
     niveles=niveles(5, 1, 200, 3.0, {"comida": 0.5, "madera": 0.5}, 10, 2.0, 400, 1.2))
edif(tipo="guarida", base="ciudad", nombre="Guarida de bestias", tamano=4, categoria="militar", desbloqueaCentro=3,
     maximos=[0, 0, 1, 1, 1, 1, 1],
     descripcion="Donde se crían y doman las criaturas. Cada nivel desbloquea una criatura.",
     niveles=niveles(3, 3, 4000, 2.6, {"oro": 0.6, "madera": 0.4}, 60, 2.0, 700, 1.25,
                     centro_de=lambda i: [3, 4, 6][i]))
edif(tipo="campamento", base="ciudad", nombre="Campamento", tamano=4, categoria="militar", maximos=[1, 1, 2, 2, 3, 3, 4],
     descripcion="Aloja al ejército. Cuanto más grande, más tropas caben.",
     niveles=niveles(7, 1, 250, 2.3, {"comida": 0.6, "madera": 0.4}, 10, 1.8, 300, 1.12,
                     {"capacidad": [20, 28, 35, 42, 50, 58, 66]}))
edif(tipo="biblioteca", base="ciudad", nombre="Biblioteca", tamano=4, categoria="otro", desbloqueaCentro=2,
     maximos=[0, 1, 1, 1, 1, 1, 1],
     descripcion="Aquí se estudian las investigaciones. Cada nivel del centro abre otras nuevas.",
     niveles=[dict(centro=2, coste={"oro": 1500, "madera": 800}, tiempo=30, vida=600)])
edif(tipo="laboratorio", base="ciudad", nombre="Academia militar", tamano=4, categoria="otro", desbloqueaCentro=2,
     maximos=[0, 1, 1, 1, 1, 1, 1], forma="laboratorio",
     descripcion="Como el laboratorio: aquí se mejoran las tropas y criaturas de la ciudad, de una en una. "
                 "Su nivel marca hasta qué nivel pueden subir.",
     niveles=niveles(6, 2, 2500, 2.0, {"oro": 0.6, "madera": 0.4}, 30, 1.7, 500, 1.16))
edif(tipo="alquimia", base="ciudad", nombre="Taller de alquimia", tamano=4, categoria="otro", desbloqueaCentro=3,
     maximos=[0, 0, 1, 1, 1, 1, 1], forma="alquimia",
     descripcion="Como la fábrica de hechizos: aquí se destilan las pociones que se lanzan en batalla, con fórmulas "
                 "que vienen de Eryndhal, el reino de los oráculos. Su nivel da más espacio y pociones nuevas.",
     niveles=niveles(5, 3, 4000, 2.0, {"oro": 0.5, "madera": 0.5}, 45, 1.6, 600, 1.16, {"capacidad": [2, 4, 6, 8, 10]}))
edif(tipo="constructor", base="ciudad", nombre="Casa de constructores", tamano=2, categoria="otro",
     maximos=[2, 2, 3, 3, 4, 4, 5], costesCompra=[0, 0, 2000, 8000, 20000],
     descripcion="Cada casa da un constructor: una obra a la vez.",
     niveles=[dict(centro=1, coste={}, tiempo=0, vida=250)])
edif(tipo="torre", base="ciudad", nombre="Torre de arqueros", tamano=3, categoria="defensa", maximos=[1, 2, 3, 4, 5, 5, 6],
     alcance=8, cadencia=0.9, proyectil="flecha", descripcion="Dispara a cualquier enemigo, también a los que vuelan.",
     niveles=niveles(7, 1, 500, 2.2, ORO_MADERA, 15, 1.7, 420, 1.17, {"dano": [11, 15, 20, 26, 33, 41, 50]}))
edif(tipo="catapulta", base="ciudad", nombre="Catapulta", tamano=3, categoria="defensa", desbloqueaCentro=2,
     maximos=[0, 1, 1, 2, 2, 3, 3], alcance=10, alcanceMin=3, cadencia=3.0, salpicadura=1.6, proyectil="piedra", aire=False,
     descripcion="Piedras que aplastan a los grupos. No alcanza a lo que vuela ni a lo que está muy cerca.",
     niveles=niveles(6, 2, 1000, 2.3, ORO_MADERA, 30, 1.7, 480, 1.16, {"dano": [26, 34, 44, 57, 72, 90]}))
edif(tipo="muro", base="ciudad", nombre="Muro", tamano=1, categoria="muro", maximos=[20, 40, 60, 80, 100, 120, 140],
     descripcion="Frena a las tropas de a pie. Los que vuelan pasan por encima.",
     niveles=[dict(centro=i + 1, coste=coste(c, {"oro": 1.0}, i + 1, marmol_desde=5), tiempo=0, vida=v)
              for i, (c, v) in enumerate(zip([50, 300, 900, 2200, 4500, 8000, 13000],
                                             [300, 650, 1200, 2000, 3200, 4600, 6300]))])

# — puerto —
edif(tipo="capitania", base="puerto", nombre="Capitanía del puerto", tamano=6, categoria="centro",
     guarda=["oro", "comida", "madera", "marmol"], maximos=[1] * 5, forma="capitania",
     descripcion="Manda en el puerto. Su nivel marca hasta dónde puede crecer el resto del puerto.",
     niveles=[dict(centro=0, coste=coste(t, {"oro": 0.5, "madera": 0.5}, i + 2), tiempo=tt, vida=v, capacidad=cap)
              for i, (t, tt, v, cap) in enumerate(zip([0, 2000, 7000, 18000, 40000], [0, 45, 120, 240, 400],
                                                    [1000, 1600, 2400, 3400, 4700],
                                                    [1000, 2500, 5000, 8000, 12000]))])
for tipo, nombre, produce, mezcla, desc, forma in [
    ("lonja", "Lonja de mercaderes", "oro", {"comida": 0.6, "madera": 0.4}, "Los mercaderes pagan en oro por usar los muelles.", "lonja"),
    ("pesqueria", "Pesquería", "comida", {"oro": 0.6, "madera": 0.4}, "Barcas y redes: comida del mar.", "pesqueria"),
    ("maderero", "Muelle maderero", "madera", {"oro": 0.7, "comida": 0.3}, "Llegan troncos por el río y el mar.", "aserradero"),
]:
    edif(tipo=tipo, base="puerto", nombre=nombre, descripcion=desc, tamano=3, categoria="recurso", produce=produce,
         forma=forma, maximos=[1, 2, 2, 3, 4],
         niveles=niveles(5, 1, 200, 2.3, mezcla, 8, 1.85, 320, 1.15,
                         {"produccion": PROD[:5], "capacidad": CAPP[:5]}, marmol_desde=4))
edif(tipo="canteraCostera", base="puerto", nombre="Cantera de la costa", tamano=3, categoria="recurso", produce="marmol",
     forma="cantera", desbloqueaCentro=2, maximos=[0, 1, 1, 2, 2], descripcion="Mármol de los acantilados.",
     niveles=niveles(4, 2, 800, 2.3, {"oro": 0.6, "madera": 0.4}, 20, 1.7, 380, 1.15,
                     {"produccion": [25, 40, 60, 85], "capacidad": [300, 700, 1300, 2200]}, marmol_desde=4))
edif(tipo="almacenPuerto", base="puerto", nombre="Almacenes del puerto", tamano=3, categoria="almacen", forma="almacen",
     guarda=["oro", "comida", "madera", "marmol"], maximos=[1, 1, 2, 2, 3],
     descripcion="Guardan un poco de todo: oro, comida, madera y mármol.",
     niveles=niveles(5, 1, 400, 2.3, {"oro": 0.5, "madera": 0.5}, 10, 1.8, 500, 1.18,
                     {"capacidad": [1500, 3500, 7000, 12000, 20000]}, marmol_desde=4))
edif(tipo="astillero", base="puerto", nombre="Astillero", tamano=5, categoria="militar", maximos=[1] * 5,
     descripcion="Construye barcos y doma las bestias marinas. Cada nivel desbloquea una nueva.",
     niveles=niveles(5, 1, 300, 3.0, {"madera": 0.6, "oro": 0.4}, 12, 2.0, 500, 1.2, marmol_desde=4))
edif(tipo="darsena", base="puerto", nombre="Dársena", tamano=4, categoria="militar", maximos=[1, 1, 2, 2, 3],
     descripcion="Amarres para la flota. Cuanto más grande, más barcos y bestias caben.",
     niveles=niveles(5, 1, 300, 2.3, {"madera": 0.6, "comida": 0.4}, 10, 1.8, 320, 1.12,
                     {"capacidad": [16, 22, 28, 34, 40]}, marmol_desde=4))
edif(tipo="tallerNaval", base="puerto", nombre="Arsenal naval", tamano=4, categoria="otro", desbloqueaCentro=2,
     maximos=[0, 1, 1, 1, 1], forma="tallerNaval",
     descripcion="El laboratorio del puerto: mejora los barcos y las bestias marinas, de uno en uno. "
                 "Su nivel marca hasta qué nivel pueden subir.",
     niveles=niveles(4, 2, 3000, 2.2, {"madera": 0.6, "oro": 0.4}, 30, 1.8, 480, 1.16, marmol_desde=4))
edif(tipo="constructorPuerto", base="puerto", nombre="Casa de carpinteros de ribera", tamano=2, categoria="otro",
     forma="constructor", maximos=[2, 2, 3, 3, 3], costesCompra=[0, 0, 3000],
     descripcion="Cada casa da un constructor para el puerto.", niveles=[dict(centro=1, coste={}, tiempo=0, vida=250)])
edif(tipo="torrePuerto", base="puerto", nombre="Torre del puerto", tamano=3, categoria="defensa", forma="torre",
     maximos=[1, 2, 2, 3, 3], alcance=8, cadencia=0.9, proyectil="flecha",
     descripcion="Arqueros que vigilan los muelles.",
     niveles=niveles(5, 1, 600, 2.2, ORO_MADERA, 15, 1.7, 450, 1.17, {"dano": [12, 17, 23, 30, 38]}, marmol_desde=4))
edif(tipo="balista", base="puerto", nombre="Balista costera", tamano=3, categoria="defensa", desbloqueaCentro=2,
     maximos=[0, 1, 1, 2, 2], alcance=11, cadencia=2.2, proyectil="virote",
     descripcion="Un arco gigante en el muelle. Mucho daño a un solo blanco: ideal contra barcos.",
     niveles=niveles(4, 2, 1500, 2.3, ORO_MADERA, 30, 1.7, 520, 1.16, {"dano": [60, 80, 104, 135]}, marmol_desde=4))
edif(tipo="faro", base="puerto", nombre="Faro de fuego", tamano=4, categoria="defensa", desbloqueaCentro=3,
     maximos=[0, 0, 1, 1, 2], alcance=8.5, cadencia=1.8, salpicadura=2.0, proyectil="fuego",
     descripcion="Guía a los barcos amigos y quema a los enemigos: fuego que se extiende.",
     niveles=niveles(3, 3, 5000, 2.3, ORO_MADERA, 60, 1.7, 700, 1.16, {"dano": [30, 40, 52]}, marmol_desde=4))
edif(tipo="muroPuerto", base="puerto", nombre="Muro del puerto", tamano=1, categoria="muro", forma="muro",
     maximos=[10, 20, 30, 40, 50], descripcion="Cierra el paso a lo que desembarca.",
     niveles=[dict(centro=i + 1, coste=coste(c, {"oro": 1.0}, i + 1, marmol_desde=4), tiempo=0, vida=v)
              for i, (c, v) in enumerate(zip([80, 400, 1200, 2800, 5500], [350, 750, 1350, 2200, 3400]))])

# Fuerza de las bases frente a los ejércitos, ajustada con las pruebas de equilibrio (-equilibrio -modo civs):
# un ataque del mismo nivel con un ejército completo debe sacar de media 1 o 2 estrellas; 3 cuesta planificarlo.
# Las defensas matan algo menos y todos los edificios aguantan más: así las tropas pequeñas no mueren en bloque
# bajo el daño en área (catapultas, faros, defensas propias) antes de hacer nada, y los barcos tienen tiempo.
FUERZA_DEFENSA = {"ciudad": 3.0, "puerto": 3.2}   # daño de las defensas
VIDA_DEFENSA = 1.6                                # vida de las defensas (además de lo de abajo)
VIDA_EDIFICIOS = {"ciudad": 1.8, "puerto": 2.2}   # vida de todos los edificios y muros

def _ajustar_base(e):
    for nv in e["niveles"]:
        nv["vida"] = redondear(nv["vida"] * VIDA_EDIFICIOS[e["base"]])
        if e["categoria"] != "defensa": continue
        nv["vida"] = redondear(nv["vida"] * VIDA_DEFENSA)
        nv["dano"] = redondear(nv["dano"] * FUERZA_DEFENSA[e["base"]]) if nv["dano"] >= 20 else int(round(nv["dano"] * FUERZA_DEFENSA[e["base"]]))

for e in E:
    _ajustar_base(e)

# ───────────────────────────── tropas ─────────────────────────────

T = []

def tropa(**k):
    k.setdefault("base", "ciudad")
    T.append(k)
    return k

def tiempo_de(espacio, factor=3):
    return int(round(factor * espacio + 1))

# plantillas de tropas de la ciudad (por civilización)
def normales(civ, lista):
    for i, t in enumerate(lista):
        t.update(civ=civ, edificio="cuartel", nivelEdificio=i + 1)
        t.setdefault("tiempo", tiempo_de(t["espacio"]))
        tropa(**t)

def criaturas(civ, lista):
    for i, t in enumerate(lista):
        t.update(civ=civ, edificio="guarida", nivelEdificio=i + 1, clase="criatura", mejora=0.11)
        t.setdefault("tiempo", tiempo_de(t["espacio"], 4))
        tropa(**t)

def flota(civ, lista):
    for i, t in enumerate(lista):
        t.update(civ=civ, base="puerto", edificio="astillero", nivelEdificio=i + 1)
        t.setdefault("tiempo", tiempo_de(t["espacio"]))
        tropa(**t)

def heroes(civ, lista):
    for t in lista:
        t.update(civ=civ, heroe=True, clase="heroe", espacio=0, coste=0, tiempo=0, mejora=0.07, nivelMaximo=10)
        tropa(**t)

INF = dict(clase="infanteria", forma="infante", vida=115, dano=13, cadencia=1.0, alcance=0.8, velocidad=1.6, espacio=1, coste=30)
ARC = dict(clase="distancia", forma="infante", arma="arco", vida=46, dano=10, cadencia=1.0, alcance=3.8, velocidad=1.8, espacio=1, coste=45)

def P(base, **k):
    d = dict(base); d.update(k); return d

# — Imperio —
normales("imperio", [
    P(INF, id="legionario", nombre="Legionario", arma="espada", escudo=True, casco=True, vida=125,
      descripcion="Infantería pesada de coraza negra. Aguanta y no retrocede."),
    P(ARC, id="sagitario", nombre="Sagitario auxiliar", descripcion="Arquero auxiliar. Dispara por encima de las murallas."),
    dict(id="halcon", nombre="Jinete del Halcón", clase="caballeria", forma="jinete", arma="lanza", vida=110, dano=15,
         alcance=1.0, velocidad=3.2, espacio=2, coste=80, objetivo="recursos", multRecursos=2,
         descripcion="Caballería ligera de la Legión del Halcón. Va directa a por los recursos y los saquea con el doble de daño."),
    dict(id="ariete", nombre="Ariete de la legión", clase="asedio", forma="ariete", vida=650, dano=45, cadencia=1.5,
         alcance=0.9, velocidad=1.1, espacio=4, coste=150, objetivo="defensas", multMuros=3,
         descripcion="Un tronco con cabeza de bronce bajo un tejadillo. Va a por las torres y las puertas y derriba las murallas que encuentra."),
    dict(id="medico", nombre="Médico de la legión", clase="curandero", forma="sacerdote", arma="baston", vida=120, dano=0,
         cura=22, alcance=3.0, salpicadura=2.0, velocidad=1.5, espacio=6, coste=220, objetivo="aliados", colorPropio="#e8e2d2",
         descripcion="Los medici de las legiones curan a los heridos que tienen cerca. No atacan."),
])
criaturas("imperio", [
    dict(id="grifo", nombre="Grifo", forma="grifo", vida=380, dano=30, cadencia=1.0, alcance=1.0, velocidad=2.6, espacio=4,
         coste=260, vuela=True, colorPropio="#b08a52", tamano=1.1,
         descripcion="Criados en el Reino de los Grifos, conquistado por Adrian. Vuelan por encima de las murallas; las catapultas no los alcanzan."),
    dict(id="minotauro", nombre="Minotauro", forma="minotauro", vida=900, dano=42, cadencia=1.3, alcance=1.1, velocidad=1.6,
         espacio=7, coste=450, salpicadura=0.9, objetivo="defensas", colorPropio="#5a3b28",
         descripcion="De la provincia mítica de Lykaris. Embiste contra las defensas y golpea a todo lo que tiene alrededor."),
    dict(id="ciclope", nombre="Cíclope", forma="gigante", arma="ciclope", vida=2600, dano=60, cadencia=2.2, alcance=1.4,
         velocidad=0.9, espacio=14, coste=900, objetivo="muros", multMuros=4, colorPropio="#a7896b", tamano=1.25,
         descripcion="Como Korgath el Quebrantamurallas: derriba murallas de un golpe y aguanta muchísimo."),
])
heroes("imperio", [
    dict(id="draven", nombre="Marcus Draven", centro=3, forma="infante", arma="espada", escudo=True, casco=True, tamano=1.4,
         vida=1100, dano=42, alcance=0.9, velocidad=1.7,
         descripcion="Comandante de la Legión Imperial, vencedor de Haldrith.",
         habilidad=dict(nombre="Testudo", tipo="escudo", valor=0.8, duracion=10, radio=7, cura=0.5,
                        descripcion="Él y los suyos cierran los escudos: reciben un 80 % menos de daño durante 10 s y se curan.")),
    dict(id="alessia", nombre="Alessia Renzo", centro=5, forma="sacerdote", arma="vara", tamano=1.3, pelo="#2b1d14",
         vida=820, dano=28, alcance=3.6, velocidad=1.7, auraDano=0.15, auraRadio=4.5, colorPropio="#f2efe6",
         descripcion="Princeps de la Casa Renzo, con su vara de marfil. Sus tropas cercanas hacen +15 % de daño.",
         habilidad=dict(nombre="La cohorte de los Renzo", tipo="curar", cura=0.8, radio=7, duracion=0,
                        descripcion="Cura de golpe casi toda la vida a las tropas que tiene cerca.")),
    dict(id="adrian", nombre="Adrian Varek", centro=7, forma="infante", arma="espada", escudo=True, casco=True, tamano=1.45,
         vida=1500, dano=55, alcance=1.0, velocidad=1.7, pelo="#1a1a1a",
         descripcion="General de la Legión del Dragón, conquistador del Reino de los Grifos y de Karghal.",
         habilidad=dict(nombre="La Legión del Dragón", tipo="invocar", invoca="legionario", cantidad=6, radio=1.5,
                        descripcion="Llama a seis legionarios a su lado.")),
])
flota("imperio", [
    dict(id="liburna", nombre="Liburna", clase="barco", forma="barco", arma="lancha", naval=True, vida=420, dano=16,
         alcance=4.0, velocidad=2.6, espacio=3, coste=150, recurso="madera", tamano=0.9,
         descripcion="Nave ligera y rápida de la classis. Hostiga la costa con sus arqueros."),
    dict(id="trirreme", nombre="Trirreme", clase="barco", forma="barco", arma="galera", naval=True, vida=1300, dano=34,
         cadencia=2.0, alcance=6.5, salpicadura=1.2, velocidad=1.4, espacio=8, coste=450, recurso="madera", tamano=1.2,
         descripcion="El buque de guerra de la classis. Sus máquinas bombardean los edificios de la orilla."),
    dict(id="desembarco", nombre="Nave de desembarco", clase="transporte", forma="barco", arma="transporte", naval=True,
         vida=900, dano=0, alcance=0.5, velocidad=1.9, espacio=6, coste=300, recurso="madera", carga="legionario", cargaN=5,
         objetivo="costa", descripcion="Lleva cinco infantes de marina hasta la orilla y los desembarca."),
    dict(id="sirena", nombre="Sirena", clase="bestiaMarina", forma="sirena", anfibio=True, vida=420, dano=26, alcance=3.5,
         velocidad=2.2, espacio=4, coste=260, colorPropio="#6aa6a8",
         descripcion="Hermanas de Telxía, la sirena de Nerea. Su canto hiere desde el agua y desde la orilla."),
    dict(id="leviatan", nombre="Leviatán", clase="bestiaMarina", forma="serpiente", anfibio=True, vida=2400, dano=55,
         cadencia=1.8, alcance=1.3, salpicadura=1.2, velocidad=1.2, espacio=12, coste=800, objetivo="defensas",
         colorPropio="#2f5560", tamano=1.2, descripcion="Una serpiente de mar colosal. Sale a tierra a por las defensas."),
])
heroes("imperio", [
    dict(id="lauren", nombre="Lauren Marcell", base="puerto", centro=3, forma="barco", arma="insignia", naval=True,
         tamano=1.35, vida=2600, dano=40, cadencia=1.5, alcance=6.5, salpicadura=1.0, velocidad=1.5,
         descripcion="Almirante de la Clase de Tharos, en su nave insignia.",
         habilidad=dict(nombre="Andanada de Tharos", tipo="lluvia", valor=320, radio=3.0, duracion=0,
                        descripcion="Toda la flota dispara a la vez sobre el objetivo y lo que lo rodea.")),
])

# — Avalorn —
normales("avalorn", [
    P(INF, id="guerreroClan", nombre="Guerrero de clan", arma="espada", escudo=True, vida=100, dano=15, velocidad=1.9,
      descripcion="Milicia de los clanes libres. Rápido y barato."),
    P(ARC, id="arqueroLargo", nombre="Arquero largo", arma="arcoLargo", vida=42, dano=11, alcance=4.8,
      descripcion="El arco largo de Avalorn llega más lejos que ningún otro."),
    dict(id="lanceroReal", nombre="Lancero de la Guardia Real", clase="infanteria", forma="infante", arma="lanza", escudo=True,
         casco=True, tamano=1.35, vida=420, dano=14, cadencia=1.2, alcance=1.2, velocidad=1.3, espacio=5, coste=160,
         objetivo="defensas", descripcion="Escudo grande y lanza larga. Ignora todo lo demás y va a por las defensas."),
    dict(id="druida", nombre="Druida del Círculo", clase="curandero", forma="sacerdote", arma="baston", vida=130, dano=0,
         cura=22, alcance=3.0, salpicadura=2.0, velocidad=1.5, espacio=6, coste=220, objetivo="aliados",
         descripcion="Cura a los aliados que tiene cerca. No ataca edificios."),
    dict(id="carro", nombre="Carro de guerra", clase="caballeria", forma="carro", arma="lanza", vida=520, dano=24,
         cadencia=1.1, alcance=1.1, velocidad=2.7, espacio=6, coste=260, objetivo="recursos", multRecursos=2,
         descripcion="Carros de dos caballos de los clanes del sur. Rápidos; saquean los recursos con el doble de daño."),
])
criaturas("avalorn", [
    dict(id="faoladh", nombre="Faoladh", forma="bestia", vida=330, dano=24, cadencia=0.6, alcance=0.9, velocidad=3.1, espacio=4,
         coste=240, colorPropio="#4a4038", tamano=1.15,
         descripcion="Cambiantes de la estirpe de Alrik. Corren más que nadie y muerden sin pausa."),
    dict(id="valkiria", nombre="Valkiria", forma="alado", arma="lanza", vida=560, dano=34, cadencia=1.0, alcance=1.1,
         velocidad=2.4, espacio=6, coste=420, vuela=True, objetivo="defensas", colorPropio="#cfd3d8", pelo="#e3c77b",
         descripcion="Guerreras del reino de la reina Sigrid, aliada de Nyssa. Bajan del cielo sobre las defensas."),
    dict(id="centauro", nombre="Centauro", forma="centauro", arma="arcoLargo", vida=900, dano=40, cadencia=1.0, alcance=4.2,
         velocidad=2.3, espacio=10, coste=650, colorPropio="#6b4a2e",
         descripcion="Nómadas del pueblo de Theron. Disparan al galope con arcos enormes."),
])
heroes("avalorn", [
    dict(id="aria", nombre="Aria", centro=3, forma="infante", arma="lanza", tamano=1.3, pelo="#b5401f", vida=950, dano=46,
         cadencia=0.9, alcance=1.3, velocidad=2.2,
         descripcion="Reina de Avalorn. La pelirroja de la lanza, la que derribó a Cyrus en Haldrith.",
         habilidad=dict(nombre="Lanza de Haldrith", tipo="golpe", valor=1100, radio=1.5, duracion=0,
                        descripcion="Un golpe de lanza que hace muchísimo daño a su objetivo y algo a lo que tiene al lado.")),
    dict(id="nyssa", nombre="Nyssa", centro=5, forma="infante", arma="arcoLargo", tamano=1.25, pelo="#b5401f", vida=620,
         dano=34, alcance=5.2, velocidad=2.1,
         descripcion="La hermana de Aria. La mejor arquera de Avalorn.",
         habilidad=dict(nombre="Lluvia de flechas", tipo="lluvia", valor=420, radio=3.5, duracion=0,
                        descripcion="Una lluvia de flechas sobre su objetivo y todo lo que lo rodea.")),
    dict(id="alrik", nombre="Alrik", centro=7, forma="bestia", tamano=1.6, colorPropio="#3a332c", vida=1700, dano=58,
         cadencia=0.7, alcance=1.0, velocidad=2.8,
         descripcion="El Faoladh. Combate transformado en lobo.",
         habilidad=dict(nombre="La manada", tipo="invocar", invoca="faoladh", cantidad=4, radio=1.5,
                        descripcion="Aúlla y llegan cuatro Faoladh.")),
])
flota("avalorn", [
    dict(id="currach", nombre="Currach", clase="barco", forma="barco", arma="lancha", naval=True, vida=380, dano=18,
         alcance=4.4, velocidad=2.8, espacio=3, coste=140, recurso="madera", tamano=0.85,
         descripcion="Barca de cuero y mimbre con arqueros largos. Rápida."),
    dict(id="galeraAvalorn", nombre="Nave de guerra de Avalorn", clase="barco", forma="barco", arma="galera", naval=True,
         vida=1250, dano=33, cadencia=2.0, alcance=6.5, salpicadura=1.2, velocidad=1.5, espacio=8, coste=440,
         recurso="madera", tamano=1.15, descripcion="Una nave alta con mangoneles a bordo."),
    dict(id="barcaza", nombre="Barcaza de los clanes", clase="transporte", forma="barco", arma="transporte", naval=True,
         vida=900, dano=0, alcance=0.5, velocidad=2.0, espacio=6, coste=290, recurso="madera", carga="guerreroClan",
         cargaN=6, objetivo="costa", descripcion="Desembarca seis guerreros de clan en la orilla."),
    dict(id="eachUisge", nombre="Each-uisge", clase="bestiaMarina", forma="caballo", anfibio=True, vida=520, dano=28,
         cadencia=0.8, alcance=0.9, velocidad=3.0, espacio=4, coste=250, colorPropio="#3f5d63",
         descripcion="Caballo de agua de los lagos de Avalorn. Sale del mar al galope."),
    dict(id="serpienteLago", nombre="Gran serpiente del lago", clase="bestiaMarina", forma="serpiente", anfibio=True,
         vida=2300, dano=52, cadencia=1.8, alcance=1.3, salpicadura=1.2, velocidad=1.2, espacio=12, coste=780,
         objetivo="defensas", colorPropio="#3c5a3a", tamano=1.15,
         descripcion="Vive en las aguas profundas. Repta hasta las defensas y las aplasta."),
])
heroes("avalorn", [
    dict(id="aren", nombre="Aren", base="puerto", centro=3, forma="barco", arma="insignia", naval=True, tamano=1.3,
         vida=2500, dano=42, cadencia=1.4, alcance=6.0, salpicadura=1.0, velocidad=1.6,
         descripcion="Aren, del clan Redoak, al mando de las naves de Avalorn.",
         habilidad=dict(nombre="Al abordaje", tipo="furia", valor=0.45, duracion=8, radio=6, alcanceExtra=0,
                        descripcion="Las naves y bestias cercanas hacen un 45 % más de daño y van más rápido durante 8 s.")),
])

# — Nordmark —
normales("nordmark", [
    P(INF, id="hachero", nombre="Guerrero del hacha", arma="hacha", escudo=True, vida=108, dano=17, cadencia=1.1, coste=35,
      velocidad=1.7, descripcion="Guerrero de clan con hacha y escudo redondo. Golpea fuerte."),
    P(ARC, id="jabalinero", nombre="Lanzador de jabalinas", arma="jabalina", vida=70, dano=13, cadencia=1.1, alcance=3.0,
      descripcion="Corto alcance pero más resistente que un arquero."),
    dict(id="huscarle", nombre="Huscarle", clase="infanteria", forma="infante", arma="hacha", escudo=True, casco=True,
         tamano=1.3, vida=460, dano=22, cadencia=1.1, alcance=0.9, velocidad=1.4, espacio=5, coste=170,
         objetivo="defensas", descripcion="La guardia del jarl. Escudo enorme; va a por las defensas."),
    dict(id="skald", nombre="Skald", clase="curandero", forma="sacerdote", arma="baston", vida=140, dano=0, cura=21,
         alcance=3.0, salpicadura=2.0, velocidad=1.6, espacio=6, coste=210, objetivo="aliados", colorPropio="#6b5236",
         descripcion="Sus cantos devuelven las fuerzas a los que luchan cerca. No ataca."),
    dict(id="berserker", nombre="Berserker", clase="infanteria", forma="infante", arma="hacha", tamano=1.2, vida=360,
         dano=40, cadencia=0.8, alcance=0.9, velocidad=2.3, espacio=5, coste=230, pelo="#a8742f",
         descripcion="Sin escudo ni coraza. Corre más que nadie y hace un daño terrible."),
])
criaturas("nordmark", [
    dict(id="wulfen", nombre="Wulfen", forma="bestia", vida=340, dano=23, cadencia=0.5, alcance=0.8, velocidad=3.0,
         espacio=4, coste=230, colorPropio="#5d5a55", tamano=1.1,
         descripcion="Guerreros-lobo que combaten en manada. Muy rápidos, atacan sin pausa."),
    dict(id="troll", nombre="Troll de bosque", forma="gigante", vida=1250, dano=42, cadencia=2.0, alcance=1.2, salpicadura=1.0,
         velocidad=1.0, espacio=8, coste=480, objetivo="defensas", colorPropio="#5f7046",
         descripcion="Enorme y lento. Va a por las defensas y sus golpes dañan alrededor."),
    dict(id="jotunn", nombre="Jötunn", forma="gigante", arma="jotunn", vida=2900, dano=66, cadencia=2.2, alcance=1.4,
         salpicadura=1.3, velocidad=0.9, espacio=14, coste=920, colorPropio="#9fb3c4", tamano=1.35,
         descripcion="Gigante de hielo, como Einar o Hrolvar. Nada lo detiene."),
])
heroes("nordmark", [
    dict(id="eirik", nombre="Eirik", centro=3, forma="infante", arma="hacha", escudo=True, tamano=1.4, pelo="#d9b46a",
         vida=1200, dano=44, cadencia=1.1, alcance=0.9, salpicadura=0.8, velocidad=1.8,
         descripcion="Jefe de Stormulf, cogobernante del clan Kjellar con su melliza Freya.",
         habilidad=dict(nombre="Furia de Stormulf", tipo="furia", valor=0.6, duracion=9, radio=5, roboVida=0.3,
                        descripcion="Él y los suyos hacen un 60 % más de daño durante 9 s; Eirik se cura con cada golpe.")),
    dict(id="freya", nombre="Freya", centro=5, forma="infante", arma="lanza", escudo=True, tamano=1.35, pelo="#d9b46a",
         vida=1050, dano=38, alcance=1.3, velocidad=1.9,
         descripcion="Melliza de Eirik y cogobernante del clan Kjellar.",
         habilidad=dict(nombre="Muro de escudos", tipo="escudo", valor=0.65, duracion=10, radio=5.5, cura=0.35,
                        descripcion="Las tropas cercanas reciben un 65 % menos de daño durante 10 s y se recomponen un poco.")),
    dict(id="harald", nombre="Harald Skall", centro=7, forma="infante", arma="hacha", casco=True, tamano=1.45, pelo="#6b4a2b",
         vida=1550, dano=56, cadencia=1.1, alcance=0.9, velocidad=1.8,
         descripcion="Jefe del clan Skall, que quiere hacer permanente el Concilio de las Dos Orillas.",
         habilidad=dict(nombre="Llamada del Concilio", tipo="invocar", invoca="hachero", cantidad=6, radio=1.5,
                        descripcion="Acuden seis guerreros del hacha.")),
])
flota("nordmark", [
    dict(id="snekkja", nombre="Snekkja", clase="barco", forma="barco", arma="lancha", naval=True, vida=440, dano=17,
         alcance=3.8, velocidad=2.9, espacio=3, coste=145, recurso="madera", tamano=0.9,
         descripcion="Barco largo y estrecho. Llega antes que nadie."),
    dict(id="skeid", nombre="Skeid", clase="barco", forma="barco", arma="galera", naval=True, vida=1450, dano=31,
         cadencia=1.8, alcance=6.0, salpicadura=1.0, velocidad=1.6, espacio=8, coste=450, recurso="madera", tamano=1.2,
         descripcion="El mayor barco de guerra del norte, con lanzadores a bordo."),
    dict(id="drakkar", nombre="Drakkar", clase="transporte", forma="barco", arma="transporte", naval=True, vida=1000,
         dano=0, alcance=0.5, velocidad=2.2, espacio=6, coste=300, recurso="madera", carga="hachero", cargaN=5,
         objetivo="costa", descripcion="Los mejores drakkar de Nordvyr. Varan en la playa y bajan cinco guerreros del hacha."),
    dict(id="nokk", nombre="Nøkk", clase="bestiaMarina", forma="caballo", anfibio=True, vida=500, dano=29, cadencia=0.8,
         alcance=0.9, velocidad=3.0, espacio=4, coste=250, colorPropio="#5f7378",
         descripcion="Espíritu del agua con forma de caballo. Arrastra a los incautos."),
    dict(id="kraken", nombre="Kraken", clase="bestiaMarina", forma="kraken", anfibio=True, vida=2500, dano=48, cadencia=1.6,
         alcance=1.6, salpicadura=1.6, velocidad=1.1, espacio=12, coste=820, colorPropio="#7a3b46", tamano=1.15,
         descripcion="El monstruo de las rutas del norte. Sus brazos golpean todo lo que hay alrededor."),
])
heroes("nordmark", [
    dict(id="magnus", nombre="Magnus", base="puerto", centro=3, forma="barco", arma="insignia", naval=True, tamano=1.3,
         vida=2700, dano=38, cadencia=1.4, alcance=6.0, salpicadura=1.0, velocidad=1.7,
         descripcion="Capitán de los drakkar de Stormulf.",
         habilidad=dict(nombre="Viento de popa", tipo="furia", valor=0.4, duracion=8, radio=6,
                        descripcion="La flota cercana hace un 40 % más de daño y navega más rápido durante 8 s.")),
])

# — Zahar —
normales("zahar", [
    P(INF, id="inmortal", nombre="Inmortal", arma="lanza", escudo=True, casco=True, vida=148, dano=12, alcance=1.1, coste=40,
      velocidad=1.5, descripcion="La élite de la guardia de Zahar. Más cara que la infantería común, pero aguanta mucho."),
    dict(id="arqueroCaballo", nombre="Arquero a caballo", clase="distancia", forma="jinete", arma="arco", vida=72, dano=10,
         alcance=3.6, velocidad=3.0, espacio=2, coste=70, descripcion="La caballería de Farid: dispara al galope."),
    dict(id="catafracto", nombre="Catafracto", clase="caballeria", forma="jinete", arma="lanza", casco=True, tamano=1.2,
         vida=480, dano=20, cadencia=1.2, alcance=1.2, velocidad=2.0, espacio=5, coste=200, objetivo="defensas",
         descripcion="Caballería pesada acorazada de Bahman. Carga contra las defensas."),
    dict(id="magoFuego", nombre="Mago del fuego de Azhar", clase="distancia", forma="sacerdote", arma="baston", vida=85,
         dano=36, cadencia=1.5, alcance=3.5, salpicadura=1.5, velocidad=1.5, espacio=4, coste=180,
         descripcion="Bolas de fuego que dañan a todo lo que hay alrededor del objetivo."),
    dict(id="zapador", nombre="Zapador de Zahar", clase="asedio", forma="infante", arma="pico", vida=700, dano=50,
         cadencia=1.4, alcance=0.9, velocidad=1.6, espacio=4, coste=150, objetivo="defensas", multMuros=3.5,
         descripcion="Excava bajo las murallas que le cierran el paso y bajo los cimientos de las torres hasta que se derrumban."),
])
# el jinete de camello, en el cuartel de nivel 2 junto al arquero a caballo (el cuartel tiene 5 niveles en todas las civilizaciones)
_camello = dict(id="jineteCamello", nombre="Jinete de camello", clase="caballeria", forma="jinete", arma="lanza", vida=240, dano=15,
                cadencia=1.1, alcance=1.3, velocidad=2.3, espacio=3, coste=100, civ="zahar", edificio="cuartel", nivelEdificio=2,
                descripcion="Los jinetes de las tribus del desierto de Ashmar, con lanza larga y escudo redondo. Más duros y más "
                            "baratos que los catafractos; no les asustan ni la sed ni la arena.")
_camello["tiempo"] = tiempo_de(_camello["espacio"])
tropa(**_camello)
criaturas("zahar", [
    dict(id="manticora", nombre="Mantícora", forma="grifo", arma="cola", vida=360, dano=31, cadencia=1.0, alcance=1.0,
         velocidad=2.6, espacio=4, coste=260, vuela=True, colorPropio="#a0562f", tamano=1.1,
         descripcion="León alado con cola de escorpión. Vuela sobre las murallas."),
    dict(id="elefante", nombre="Elefante de guerra", forma="elefante", vida=1350, dano=36, cadencia=1.6, alcance=1.2,
         salpicadura=1.0, velocidad=1.1, espacio=8, coste=470, objetivo="defensas", colorPropio="#7d7670",
         descripcion="Una torre con arqueros sobre un elefante. Pisotea las defensas."),
    dict(id="ifrit", nombre="Ifrit", forma="alado", arma="fuego", vida=1500, dano=60, cadencia=1.6, alcance=3.0,
         salpicadura=1.8, velocidad=1.7, espacio=12, coste=880, vuela=True, colorPropio="#e0602a", tamano=1.3,
         descripcion="Espíritu de fuego de los desiertos de Ashmar, atado por los sacerdotes de Azhar. Abrasa desde el aire."),
])
heroes("zahar", [
    dict(id="cyrus", nombre="Cyrus, rey de reyes", centro=3, forma="jinete", arma="espada", casco=True, tamano=1.3,
         vida=1050, dano=40, alcance=1.1, velocidad=2.4,
         descripcion="El rey que depuso a la dinastía anterior y marchó sobre Haldrith.",
         habilidad=dict(nombre="Rey de reyes", tipo="furia", valor=0.35, duracion=8, radio=5,
                        descripcion="Las tropas cercanas hacen un 35 % más de daño y corren más durante 8 s.")),
    dict(id="farid", nombre="Farid", centro=5, forma="jinete", arma="arco", tamano=1.25, vida=800, dano=32, alcance=4.2,
         velocidad=2.8, descripcion="Jefe de la caballería de Zahar.",
         habilidad=dict(nombre="Carga de la caballería", tipo="invocar", invoca="arqueroCaballo", cantidad=4, radio=1.5,
                        descripcion="Llegan cuatro arqueros a caballo.")),
    dict(id="darius", nombre="Darius", centro=7, forma="infante", arma="lanza", escudo=True, casco=True, tamano=1.45,
         vida=1600, dano=50, alcance=1.2, velocidad=1.7,
         descripcion="General de Cyrus, al frente de los Inmortales.",
         habilidad=dict(nombre="Los Inmortales", tipo="invocar", invoca="inmortal", cantidad=7, radio=1.5,
                        descripcion="Siete Inmortales ocupan el sitio de los caídos.")),
])
flota("zahar", [
    dict(id="galeraLigera", nombre="Galera ligera", clase="barco", forma="barco", arma="lancha", naval=True, vida=400,
         dano=17, alcance=4.0, velocidad=2.7, espacio=3, coste=150, recurso="madera", tamano=0.9,
         descripcion="Galera de remos con arqueros."),
    dict(id="naveFuego", nombre="Nave de fuego de Azhar", clase="barco", forma="barco", arma="galera", naval=True,
         vida=1150, dano=30, cadencia=1.8, alcance=6.0, salpicadura=1.8, velocidad=1.5, espacio=8, coste=450,
         recurso="madera", tamano=1.15, descripcion="Lanza ollas de fuego que prenden todo lo que hay alrededor."),
    dict(id="transporteZahar", nombre="Transporte de los Inmortales", clase="transporte", forma="barco", arma="transporte",
         naval=True, vida=950, dano=0, alcance=0.5, velocidad=1.9, espacio=6, coste=310, recurso="madera", carga="inmortal",
         cargaN=5, objetivo="costa", descripcion="Desembarca cinco Inmortales."),
    dict(id="makara", nombre="Makara", clase="bestiaMarina", forma="cocodrilo", anfibio=True, vida=560, dano=26,
         cadencia=0.9, alcance=0.9, velocidad=2.6, espacio=4, coste=250, colorPropio="#4f6b52",
         descripcion="Bestia de los golfos del sur, mitad pez, mitad cocodrilo."),
    dict(id="azhdaha", nombre="Azhdaha", clase="bestiaMarina", forma="serpiente", anfibio=True, vida=2100, dano=58,
         cadencia=1.8, alcance=2.2, salpicadura=1.6, velocidad=1.2, espacio=12, coste=820, colorPropio="#8a3a22", tamano=1.15,
         descripcion="El dragón-serpiente de las leyendas de Zahar. Escupe fuego."),
])
heroes("zahar", [
    dict(id="mehran", nombre="Mehran", base="puerto", centro=3, forma="barco", arma="insignia", naval=True, tamano=1.3,
         vida=2400, dano=44, cadencia=1.5, alcance=6.5, salpicadura=1.4, velocidad=1.5,
         descripcion="Capitán de la flota de Zahar.",
         habilidad=dict(nombre="Fuego de Azhar", tipo="lluvia", valor=380, radio=3.4, duracion=0,
                        descripcion="Una lluvia de fuego sobre el objetivo y lo que lo rodea.")),
])

# — Nekhar —
normales("nekhar", [
    P(INF, id="soldadoRio", nombre="Soldado del río", arma="lanza", escudo=True, vida=100, dano=12, alcance=1.2, velocidad=1.7,
      descripcion="Tropas veteranas del río. Su lanza llega un poco más lejos que una espada."),
    P(ARC, id="arqueroDesierto", nombre="Arquero del desierto", vida=46, dano=10, cadencia=0.9, alcance=4.0, velocidad=2.0,
      coste=40, descripcion="Exploradores de las rutas del desierto. Rápidos y certeros."),
    dict(id="gladiador", nombre="Gladiador de Kushar", clase="infanteria", forma="infante", arma="espada", escudo=True,
         casco=True, tamano=1.3, vida=400, dano=26, alcance=0.9, velocidad=1.6, espacio=5, coste=180, objetivo="defensas",
         descripcion="De la tradición gladiatoria de Axara. Va a por las defensas y golpea muy fuerte."),
    dict(id="sacerdote", nombre="Sacerdote de Saphiris", clase="curandero", forma="sacerdote", arma="baston", vida=120,
         dano=0, cura=24, alcance=3.0, salpicadura=2.0, velocidad=1.5, espacio=6, coste=220, objetivo="aliados",
         descripcion="Los sacerdotes del templo curan a los aliados cercanos. No atacan."),
    dict(id="carroNekhar", nombre="Carro de Nekhar", clase="caballeria", forma="carro", arma="arco", vida=380, dano=20,
         alcance=3.2, velocidad=2.8, espacio=5, coste=230,
         descripcion="Carro ligero con un arquero. Dispara sin detenerse."),
])
criaturas("nekhar", [
    dict(id="escarabajo", nombre="Gran escarabajo", forma="insecto", arma="escarabajo", vida=520, dano=26, cadencia=1.2,
         alcance=0.9, velocidad=1.8, espacio=4, coste=230, objetivo="muros", multMuros=6, colorPropio="#2f4f6a",
         descripcion="Criatura del culto de Khevar. Su caparazón aguanta y sus pinzas rompen muros."),
    dict(id="escorpion", nombre="Guardián escorpión", forma="insecto", arma="escorpion", vida=950, dano=40, cadencia=1.1,
         alcance=1.1, velocidad=1.6, espacio=7, coste=450, objetivo="defensas", colorPropio="#6b4f2a",
         descripcion="Humanoides con rasgos de escorpión de los túneles bajo el desierto. Van a por las defensas."),
    dict(id="esfinge", nombre="Esfinge", forma="grifo", arma="humano", vida=2000, dano=52, cadencia=1.4, alcance=1.2,
         salpicadura=1.0, velocidad=1.6, espacio=12, coste=860, vuela=True, colorPropio="#c9a25e", tamano=1.35,
         descripcion="Guardiana de los lugares sagrados, como la Esfinge de la Ruta Perdida. Vuela y golpea alrededor."),
])
heroes("nekhar", [
    dict(id="ezana", nombre="Ezana", centro=3, forma="infante", arma="espada", escudo=True, tamano=1.45, vida=1150,
         dano=45, cadencia=0.9, alcance=0.9, velocidad=1.8,
         descripcion="Gladiador de Kushar y protector de las hermanas en Nekhar.",
         habilidad=dict(nombre="Golpe de Kushar", tipo="golpe", valor=1000, radio=1.8, duracion=0,
                        descripcion="Un golpe que destroza a su objetivo y daña lo que lo rodea.")),
    dict(id="nadia", nombre="Nadia Sar", centro=5, forma="sacerdote", arma="baston", tamano=1.3, vida=780, dano=26,
         alcance=3.6, velocidad=1.7, auraDano=0.12, auraRadio=4.5, colorPropio="#f2efe6",
         descripcion="Alta sacerdotisa de Saphiris. Las tropas cercanas hacen +12 % de daño.",
         habilidad=dict(nombre="Bendición del templo", tipo="curar", cura=0.8, radio=7, duracion=0,
                        descripcion="Devuelve casi toda la vida a las tropas cercanas.")),
    dict(id="sahir", nombre="Sahir", centro=7, forma="infante", arma="lanza", tamano=1.45, colorPropio="#2a2622",
         vida=1500, dano=52, alcance=1.2, velocidad=1.9,
         descripcion="Anubita del reino de Sah'Khet; conoce los túneles bajo la necrópolis.",
         habilidad=dict(nombre="Los túneles de Sah'Khet", tipo="invocar", invoca="escorpion", cantidad=2, radio=1.5,
                        descripcion="Salen de la arena dos guardianes escorpión.")),
])
flota("nekhar", [
    dict(id="barcaPapiro", nombre="Barca de papiro", clase="barco", forma="barco", arma="lancha", naval=True, vida=380,
         dano=17, alcance=4.2, velocidad=2.7, espacio=3, coste=140, recurso="madera", tamano=0.85,
         descripcion="Barcas del Hapet con arqueros del desierto."),
    dict(id="naveHapet", nombre="Barco de guerra del Hapet", clase="barco", forma="barco", arma="galera", naval=True,
         vida=1300, dano=33, cadencia=2.0, alcance=6.5, salpicadura=1.2, velocidad=1.5, espacio=8, coste=440,
         recurso="madera", tamano=1.15, descripcion="El orgullo de la guardia del río, con catapultas a bordo."),
    dict(id="barcazaRio", nombre="Barcaza de la guardia del río", clase="transporte", forma="barco", arma="transporte",
         naval=True, vida=900, dano=0, alcance=0.5, velocidad=2.0, espacio=6, coste=290, recurso="madera",
         carga="soldadoRio", cargaN=6, objetivo="costa", descripcion="Desembarca seis soldados del río."),
    dict(id="cocodrilo", nombre="Cocodrilo sagrado", clase="bestiaMarina", forma="cocodrilo", anfibio=True, vida=600,
         dano=27, cadencia=0.9, alcance=0.9, velocidad=2.5, espacio=4, coste=250, colorPropio="#56603a",
         descripcion="Los cocodrilos de los templos del río. Salen del agua sin avisar."),
    dict(id="serpienteAbismo", nombre="Serpiente del Abismo", clase="bestiaMarina", forma="serpiente", anfibio=True,
         vida=2600, dano=50, cadencia=1.8, alcance=1.4, salpicadura=1.4, velocidad=1.1, espacio=12, coste=820,
         objetivo="defensas", colorPropio="#3b2f4a", tamano=1.2,
         descripcion="La serpiente colosal que amenaza el orden. Repta hasta las defensas."),
])
heroes("nekhar", [
    dict(id="zainab", nombre="Zainab Kesh", base="puerto", centro=3, forma="barco", arma="insignia", naval=True,
         tamano=1.3, vida=2500, dano=40, cadencia=1.4, alcance=6.0, salpicadura=1.0, velocidad=1.6,
         descripcion="Comerciante de caravanas y barcos. Conoce cada ruta del río y del mar.",
         habilidad=dict(nombre="Rutas seguras", tipo="escudo", valor=0.6, duracion=7, radio=6, cura=0.25,
                        descripcion="La flota cercana recibe un 60 % menos de daño durante 7 s y repara parte del casco.")),
])

# niveles máximos: desde que se desbloquea hasta el último nivel del centro
CENTRO_EDIF = {e["tipo"]: e for e in E}

def centro_desbloqueo(t):
    if t.get("heroe"): return t["centro"]
    e = CENTRO_EDIF[t.get("edificio", "cuartel")]
    return e["niveles"][min(t["nivelEdificio"], len(e["niveles"])) - 1]["centro"]

def poder_objetivo(t):
    """Poder por espacio (raíz de vida·daño) que debe tener cada clase. La infantería básica es la referencia (~40):
    las criaturas rinden más por espacio pero cuestan el doble; lo que vuela o dispara rinde algo menos."""
    c = t.get("clase", "infanteria")
    if c == "criatura": return 38 if t.get("vuela") else 46
    if c == "bestiaMarina": return 44
    if c == "barco": return 34
    if c in ("infanteria", "caballeria") and t["espacio"] >= 4: return 32
    if c == "caballeria": return 28
    return None

for t in T:
    if t.get("heroe") or not t.get("espacio"): continue
    obj = poder_objetivo(t)
    if not obj or t.get("dano", 0) <= 0: continue
    actual = math.sqrt(t["vida"] * t["dano"]) / t["espacio"]
    if actual < obj:
        s = obj / actual
        t["vida"] = redondear(t["vida"] * s)
        t["dano"] = round(t["dano"] * s, 1)

# ajustes medidos en las batallas de prueba (analizar_equilibrio.py --ajustar): multiplican vida, daño y cura
_aj = json.load(open(AJUSTES, encoding="utf-8")).get("tropas", {}) if os.path.exists(AJUSTES) else {}
for t in T:
    f = _aj.get(t["id"])
    if not f: continue
    t["vida"] = redondear(t["vida"] * f)
    if t.get("dano", 0) > 0: t["dano"] = round(t["dano"] * f, 1)
    if t.get("cura", 0) > 0: t["cura"] = round(t["cura"] * f, 1)

for t in T:
    if t.get("heroe"): continue
    tope = CAPITANIA_MAX if t["base"] == "puerto" else CENTRO_MAX
    t["nivelMaximo"] = max(1, tope - centro_desbloqueo(t) + 1)
    t.setdefault("objetivo", "cualquiera")
    if t.get("clase") is None: t["clase"] = "infanteria"

# ───────────────────────────── investigaciones y edictos ─────────────────────────────

def inv(id, nombre, rama, centro, requiere, efectos, descripcion):
    total = 900 * 2.1 ** (centro - 2)
    c = {"oro": redondear(total * 0.75)}
    if centro >= 3: c["marmol"] = redondear(total * 0.25)
    return dict(id=id, nombre=nombre, rama=rama, centro=centro, requiere=requiere or "", coste=c,
                tiempo=int(30 * 1.6 ** (centro - 2)), descripcion=descripcion,
                efectos=[dict(tipo=k, valor=v) for k, v in efectos])

INVESTIGACIONES = [
    inv("cultivos", "Rotación de cultivos", "Economía", 2, None, [("produccion:comida", 10)], "Los campos descansan y rinden más."),
    inv("sierras", "Sierras de agua", "Economía", 3, "cultivos", [("produccion:madera", 15)], "Ruedas de agua que mueven las sierras."),
    inv("minas", "Galerías profundas", "Economía", 3, "cultivos", [("produccion:oro", 10)], "Las minas bajan más hondo."),
    inv("gruas", "Grúas y poleas", "Economía", 4, "minas", [("produccion:marmol", 20)], "Bloques más grandes con menos brazos."),
    inv("sellos", "Almacenes sellados", "Economía", 5, "sierras", [("almacen", 15)], "Se pierde menos y cabe más."),
    inv("rutas", "Rutas del mar", "Economía", 6, "sellos", [("produccionPuerto", 20)], "Los mercaderes eligen tu puerto."),
    inv("instruccion", "Instrucción", "Guerra", 2, None, [("entrenamiento", 15)], "Sargentos que enseñan más rápido."),
    inv("forja", "Forja de armas", "Guerra", 3, "instruccion", [("dano:infanteria", 8), ("dano:caballeria", 8)], "Mejor acero para la infantería y la caballería."),
    inv("arcos", "Arcos compuestos", "Guerra", 4, "forja", [("dano:distancia", 10)], "Arcos de cuerno y tendón."),
    inv("doma", "Doma de bestias", "Guerra", 4, "forja", [("vida:criatura", 10), ("vida:bestiaMarina", 10)], "Las criaturas aguantan más."),
    inv("carpinteria", "Carpintería naval", "Guerra", 4, "instruccion", [("vida:barco", 12)], "Cascos dobles y mejor calafateado."),
    inv("logistica", "Logística", "Guerra", 5, "arcos", [("espacio", 10)], "Caben más tropas en los campamentos y las dársenas."),
    inv("leyendas", "Cantares de gesta", "Guerra", 6, "doma", [("dano:heroe", 10), ("heroe", 30)], "Los héroes luchan mejor y se recuperan antes."),
    inv("mamposteria", "Mampostería", "Defensa", 2, None, [("vida:muro", 12)], "Muros mejor trabados."),
    inv("vigias", "Vigías", "Defensa", 3, "mamposteria", [("alcance", 6)], "Las defensas ven venir al enemigo antes."),
    inv("fortificacion", "Fortificación", "Defensa", 4, "vigias", [("vida:defensa", 12)], "Las defensas aguantan más."),
    inv("artilleros", "Artilleros", "Defensa", 5, "fortificacion", [("dano:defensa", 10)], "Las defensas hacen más daño."),
    inv("asedio", "Ingeniería de asedio", "Defensa", 6, "artilleros", [("danoMuros", 25), ("botin", 10)], "Tus tropas rompen murallas y saquean mejor."),
]

def edicto(id, nombre, centro, efectos, descripcion):
    return dict(id=id, nombre=nombre, centro=centro, descripcion=descripcion,
                efectos=[dict(tipo=k, valor=v) for k, v in efectos])

EDICTOS = [
    edicto("panCirco", "Pan y fiestas", 2, [("produccion:comida", 25), ("produccion:oro", -10)],
           "Más comida para el pueblo, aunque se recauda menos."),
    edicto("tributo", "Tributo de las provincias", 2, [("produccion:oro", 25), ("produccion:comida", -10)],
           "Las provincias pagan más oro y guardan menos grano."),
    edicto("leva", "Leva general", 2, [("entrenamiento", 40), ("produccion:madera", -10)],
           "Todo el que puede, a los cuarteles. Faltan brazos en los bosques."),
    edicto("murallas", "Ley de murallas", 3, [("vida:muro", 25), ("vida:defensa", 10), ("botin", -10)],
           "Prioridad a la defensa: se ataca con menos ganas."),
    edicto("saqueo", "Derecho de saqueo", 3, [("botin", 20), ("vida:muro", -10)],
           "Los soldados se quedan parte de lo que toman."),
    edicto("obras", "Obras públicas", 4, [("produccion:madera", 20), ("produccion:marmol", 20), ("produccion:oro", -10)],
           "Canteras y aserraderos del Estado."),
    edicto("comercio", "Libertad de comercio", 4, [("produccionPuerto", 30), ("produccion:comida", -5)],
           "Los barcos extranjeros entran sin pagar."),
    edicto("heroes", "Culto a los héroes", 5, [("dano:heroe", 15), ("heroe", 50)],
           "Estatuas, cantos y recompensas para los héroes."),
    edicto("bestias", "Pacto con las bestias", 5, [("dano:criatura", 15), ("dano:bestiaMarina", 15), ("entrenamiento", -10)],
           "Las criaturas luchan con más fiereza; las tropas tardan más."),
]

# ───────────────────────────── civilizaciones ─────────────────────────────

PATCH = {
    "imperio": dict(puerto="Nerea", consejo="Senado", colorVela="#7a1d1d",
                    puertos=["Nerea", "Ostenza", "Thaleia", "Brisca", "Haldrith"],
                    bonificacion=dict(texto="Disciplina de la legión: las murallas tienen +25 % de vida.",
                                      modificadores=[dict(tipo="vida:muro", valor=25)])),
    "avalorn": dict(puerto="Puerto de Caerwyn", consejo="Consejo de clanes", colorVela="#e3ddc8",
                    puertos=["Costa del Cuervo", "Westford", "Southmoor", "Eastwatch"],
                    bonificacion=dict(texto="Ojos de la niebla: las defensas tienen +15 % de alcance.",
                                      modificadores=[dict(tipo="alcance", valor=15)])),
    "nordmark": dict(puerto="Puerto de Stormulf", consejo="Concilio de las Dos Orillas", colorVela="#a8342c",
                     puertos=["Ravenfjord", "Frostgard", "Skjold", "Varnholm"],
                     bonificacion=dict(texto="Pacto de sangre: las tropas se entrenan un 30 % más rápido.",
                                       modificadores=[dict(tipo="entrenamiento", valor=30)])),
    "zahar": dict(puerto="Puerto de Shadraz", consejo="Corte del rey de reyes", colorVela="#2f8f8a",
                  puertos=["Al-Qareth", "Kerasos", "Mirzahal", "Puerta del Este"],
                  bonificacion=dict(texto="Riqueza de la corte: el oro se produce un 25 % más rápido.",
                                    modificadores=[dict(tipo="produccion:oro", valor=25)])),
    "nekhar": dict(puerto="Muelles del Hapet", consejo="Consejo del Templo", colorVela="#e9dcb5",
                   puertos=["Orillas del Hapet", "Menkhet", "Wadjesh", "Tahenu"],
                   bonificacion=dict(texto="Crecida del Hapet: la comida se produce un 30 % más rápido.",
                                     modificadores=[dict(tipo="produccion:comida", valor=30)])),
}

NOMBRES_NUEVOS = {
    "imperio": {"aserradero": "Serrería de la legión", "cantera": "Cantera de mármol de Varenna", "almacen": "Almacén de obras",
                "almacenGrano": "Horreum", "guarida": "Vivarium de bestias", "biblioteca": "Archivo imperial",
                "capitania": "Prefectura de la flota", "astillero": "Navalia",
                "laboratorio": "Fábrica de la legión", "tallerNaval": "Arsenal de la flota", "alquimia": "Officina del alquimista"},
    "avalorn": {"aserradero": "Aserradero del bosque", "cantera": "Cantera de las colinas", "almacenGrano": "Granero",
                "guarida": "Bosque sagrado", "biblioteca": "Casa de los bardos", "capitania": "Casa del puerto",
                "laboratorio": "Forja del Círculo", "tallerNaval": "Taller de los calafates", "alquimia": "Caldero de los druidas"},
    "nordmark": {"aserradero": "Leñeros de Eisenwald", "cantera": "Cantera del fiordo", "almacenGrano": "Despensa de turba",
                 "guarida": "Cubil de las bestias", "biblioteca": "Salón de las sagas", "capitania": "Salón de los drakkar",
                 "astillero": "Varadero de drakkar", "laboratorio": "Forja del clan", "tallerNaval": "Cobertizo de los remeros",
                 "alquimia": "Choza de la vidente"},
    "zahar": {"aserradero": "Aserradero real", "cantera": "Cantera real", "almacenGrano": "Silo de adobe",
              "guarida": "Casa de las fieras", "biblioteca": "Biblioteca de Shadraz", "capitania": "Almirantazgo",
              "laboratorio": "Arsenal de la corte", "tallerNaval": "Arsenal de las galeras", "alquimia": "Torre de los magos"},
    "nekhar": {"aserradero": "Taller de la madera", "cantera": "Cantera de Saphiris", "almacenGrano": "Granero real",
               "guarida": "Recinto de los guardianes", "biblioteca": "Casa de la Vida", "capitania": "Casa de los barcos del río",
               "laboratorio": "Talleres del templo", "tallerNaval": "Talleres del río", "alquimia": "Casa de los ungüentos"},
}


DANO_ESPECIAL = {"imperio": 70, "avalorn": 14, "nordmark": 9, "zahar": 30, "nekhar": 9}  # daño de nivel 1 sin el factor
VIDA_ESPECIAL = {"imperio": 650, "avalorn": 700, "nordmark": 625, "zahar": 600, "nekhar": 650}


def actualizar_civs():
    ruta = os.path.join(RAIZ, "civilizaciones.json")
    d = json.load(open(ruta, encoding="utf-8"))
    for c in d["civilizaciones"]:
        p = PATCH[c["id"]]
        c.update(p)
        tiene = {n["tipo"] for n in c["nombres"]}
        for tipo, nombre in NOMBRES_NUEVOS[c["id"]].items():
            if tipo not in tiene:
                c["nombres"].append({"tipo": tipo, "nombre": nombre})
        # la defensa propia pasa a tener 5 niveles con coste en varios recursos
        es = c["especial"]
        es.pop("pagaCon", None)
        es["base"] = "ciudad"
        es["maximos"] = [0, 0, 1, 1, 2, 2, 2]
        es["tamano"] = 4          # los edificios emblemáticos ocupan más casillas (la defensa propia, 4×4)
        d0 = DANO_ESPECIAL[c["id"]] * FUERZA_DEFENSA["ciudad"]; v0 = VIDA_ESPECIAL[c["id"]] * VIDA_DEFENSA * VIDA_EDIFICIOS["ciudad"]
        es["niveles"] = niveles(5, 3, 3000, 2.1, ORO_MADERA, 60, 1.6, v0, 1.16,
                                {"dano": [redondear(d0 * 1.28 ** i) if d0 >= 20 else int(round(d0 * 1.3 ** i)) for i in range(5)]})
    os.makedirs(SALIDA, exist_ok=True)
    json.dump(d, open(os.path.join(SALIDA, "civilizaciones.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return d


def escribir(nombre, clave, lista):
    with open(os.path.join(SALIDA, nombre + ".json"), "w", encoding="utf-8") as f:
        f.write("{\n  \"" + clave + "\": [\n")
        f.write(",\n".join("    " + json.dumps(x, ensure_ascii=False) for x in lista))
        f.write("\n  ]\n}\n")


# ───────────────────────────── alquimia (los «hechizos») ─────────────────────────────
# Se destilan en el taller de alquimia de la ciudad y valen para atacar ciudades y puertos.
# «nivelTaller»: nivel del taller que la abre; se mejoran en la academia, como las tropas.

def pocion(id, nombre, efecto, nivelTaller, espacio, radio, valor, duracion, color, coste, tiempo, descripcion, centro):
    return dict(id=id, nombre=nombre, efecto=efecto, nivelTaller=nivelTaller, espacio=espacio, radio=radio, valor=valor,
                duracion=duracion, color=color, coste=coste, tiempo=tiempo, descripcion=descripcion, centro=centro,
                nivelMaximo=max(1, CENTRO_MAX - centro + 1))

POCIONES = [
    pocion("fuegoAlquimico", "Fuego alquímico", "fuego", 1, 1, 2.6, 1000, 1.2, "ff7a1f", {"oro": 500, "comida": 250}, 40,
           "Un frasco que estalla en llamas: cuatro llamaradas que queman los edificios de la zona (poco a las murallas).", 3),
    pocion("elixirSanacion", "Elixir de sanación", "cura", 2, 2, 4.0, 0.07, 10, "6ff08a", {"oro": 700, "comida": 500}, 60,
           "Una niebla verde que cura a tus tropas mientras están dentro (un 7 % de su vida por segundo).", 4),
    pocion("brebajeFuria", "Brebaje de furia", "furia", 3, 2, 4.0, 0.6, 12, "d93ad9", {"oro": 900, "comida": 700}, 70,
           "Las tropas que lo pisan pegan un 60 % más fuerte y corren más mientras dure.", 5),
    pocion("escarcha", "Escarcha de Aldrys", "hielo", 4, 1, 3.4, 4, 4, "8fe3ff", {"oro": 900, "marmol": 300}, 50,
           "Congela las defensas de la zona unos segundos: no disparan.", 6),
    pocion("acidoCorrosivo", "Ácido corrosivo", "acido", 4, 1, 4.0, 0.14, 0, "c9e640", {"oro": 800, "marmol": 300}, 50,
           "Corroe los cimientos: quita a cada edificio una parte de su vida (a las murallas, mucho más).", 6),
    pocion("nieblaOraculos", "Niebla de los oráculos", "niebla", 5, 1, 3.8, 0, 5, "b9a6ff", {"oro": 1200, "marmol": 400}, 60,
           "Una niebla de Eryndhal: las defensas no ven a las tropas que están dentro.", 7),
]


# ───────────────────────────── comprobaciones ─────────────────────────────

def capacidad_maxima(nivel_centro, recurso):
    """Capacidad de almacenaje de la ciudad con todo al nivel del centro (sin el puerto)."""
    cap = CENTRO_EDIF["centro"]["niveles"][nivel_centro - 1]["capacidad"]
    for e in E:
        if e["base"] != "ciudad" or e["categoria"] != "almacen" or recurso not in e["guarda"]: continue
        n = e["maximos"][nivel_centro - 1]
        lv = [x for x in e["niveles"] if x["centro"] <= nivel_centro]
        if lv: cap += n * lv[-1]["capacidad"]
    return cap


def comprobar():
    problemas = 0
    for e in E:
        if e["base"] != "ciudad": continue
        for i, nv in enumerate(e["niveles"]):
            c = nv["centro"] if nv["centro"] > 0 else i  # el centro se mejora desde el nivel anterior
            c = max(1, c if e["categoria"] != "centro" else i)
            for r, v in nv["coste"].items():
                cap = capacidad_maxima(c, r)
                if v > cap:
                    problemas += 1
                    print("  ¡%s nivel %d cuesta %d %s y solo caben %d con el centro a %d!" % (e["tipo"], i + 1, v, r, cap, c))
    print("Tropas (nivel 1): vida·daño por espacio y coste por espacio")
    for t in T:
        if t.get("heroe") or t.get("espacio", 1) == 0: continue
        dps = max(t.get("dano", 0), t.get("cura", 0))
        poder = math.sqrt(t["vida"] * max(dps, 1))
        print("  %-10s %-8s %-20s esp %2d  poder/esp %5.1f  coste/esp %5.1f  máx nivel %d" % (
            t["civ"], t["base"], t["id"], t["espacio"], poder / t["espacio"], t["coste"] / t["espacio"], t["nivelMaximo"]))
    return problemas


if __name__ == "__main__":
    actualizar_civs()
    escribir("edificios", "edificios", E)
    escribir("tropas", "tropas", T)
    escribir("investigaciones", "investigaciones", INVESTIGACIONES)
    escribir("edictos", "edictos", EDICTOS)
    escribir("pociones", "pociones", POCIONES)
    n = comprobar()
    print("%d edificios, %d tropas, %d investigaciones, %d edictos. Problemas: %d" % (
        len(E), len(T), len(INVESTIGACIONES), len(EDICTOS), n))
