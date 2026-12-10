# Sombras de un Imperio: Dominios de Asterra

Juego de construcción y asalto en Unity, en la línea de Clash of Clans, ambientado en Asterra.
Cada jugador levanta dos bases separadas, como la aldea normal y la nocturna de CoC:

- **La ciudad**, que se ataca por tierra con tropas, criaturas mitológicas y héroes.
- **El puerto**, que se ataca por mar con barcos, transportes que desembarcan tropas, bestias marinas y un almirante.

Cada **civilización** tiene su arquitectura, sus nombres, sus tropas, sus criaturas, su flota, sus héroes,
su defensa propia, su forma de gobierno y una ventaja. Es un prototipo jugable: todo está hecho con
figuras provisionales generadas por código.

## Abrir el proyecto

1. En Unity Hub: **Add → Add project from disk** y elige esta carpeta (`SoE_Dominios`). Si ya la tenías añadida con el nombre
   antiguo (`SoE_Ciudades`), quítala de la lista y vuelve a añadirla.
2. La primera vez se crea sola la escena `Assets/Escenas/Dominios.unity`. Si no aparece, usa el
   menú **Sombras de un Imperio → Crear o reparar la escena**.
3. Pulsa **Play**.

Versión de Unity: **6000.6.9f1** (Built-in Render Pipeline, sin paquetes externos).
Ya hay una versión compilada en `Builds/Windows/SoE_Dominios.exe`.

## Recursos

Hay cuatro: **oro, comida, madera y mármol**. Se producen tanto en la ciudad (mina, granja, aserradero,
cantera) como en el puerto (lonja, pesquería, muelle maderero, cantera de la costa), también con el juego cerrado.
**El tesoro es uno solo para las dos bases**: lo que se recoge en el puerto sirve para construir en la
ciudad y al revés, y la capacidad es la suma de los almacenes de ambas.

- Oro: obras, mejoras de tropas e investigaciones.
- Comida: entrenar tropas, criaturas y héroes.
- Madera: obras y, sobre todo, barcos.
- Mármol: a partir del nivel 3 del centro, las obras grandes y las criaturas lo piden.

## El centro lo desbloquea todo

El centro de la ciudad (Palacio Imperial, Salón del Rey…) tiene **7 niveles**. Cada nivel abre:

- más edificios y niveles más altos de los que hay,
- edificios nuevos (cantera y biblioteca a nivel 2, guarida de bestias y defensa propia a nivel 3…),
- tropas y criaturas nuevas (al subir el cuartel y la guarida) y **niveles más altos de las que ya hay**,
- un **héroe** nuevo a nivel 3, 5 y 7,
- investigaciones nuevas y huecos de edictos.

El botón **Progreso** (abajo, o en el panel del centro) muestra esta historia nivel a nivel, para la ciudad y para el
puerto: edificios nuevos, cuántos más se pueden tener, niveles máximos, tropas y héroes (con su retrato),
constructores, investigaciones y huecos de edictos. El nivel actual sale resaltado.

### Constructores

Cada base tiene sus propios constructores: dos al empezar y más con la **casa de constructores** (hasta 5 en la
ciudad con el centro a 7 y 3 en el puerto; la tercera cuesta 2.000 oro, la cuarta 8.000 y la quinta 20.000). Se compran desde la tienda o con el botón
**+** del recuadro «Constructores» de arriba. Cada obra ocupa un constructor, y **entrenar a un héroe también**.

El **puerto** se abre con el centro a nivel 2. Su centro es la **capitanía** (5 niveles), que nunca puede
estar por encima del centro de la ciudad.

## Tropas, criaturas y niveles

Cada civilización tiene en la ciudad 5 tropas normales (cuartel), 3 criaturas (guarida) y 3 héroes; en el
puerto, 3 barcos, 2 bestias marinas (astillero) y un almirante.

- **Niveles:** las tropas suben de nivel con oro (las criaturas también con mármol; los barcos con madera).
  Cada nivel da +12 % de vida y daño (+11 % las criaturas). El tope lo marca el centro: una tropa que se
  desbloquea con el centro a 2 llega a nivel 2 con el centro a 2, a nivel 3 con el centro a 3, etc.
- **Academia y arsenal (los «laboratorios»):** las tropas y criaturas se mejoran en la **Academia militar** de la
  ciudad; los barcos y las bestias marinas, en el **Arsenal naval** del puerto (los dos se abren con su centro a nivel 2
  y cada civilización les da su nombre: Fábrica de la legión, Forja del clan…). Su nivel marca hasta qué nivel pueden
  subir las tropas (nivel del edificio + 1, sin pasar del tope del centro). Cada uno mejora **una tropa a la vez**, y
  mientras mejora no se puede ampliar.
- **Equilibrio:** todas las tropas siguen la misma regla de «poder por espacio» (raíz de vida × daño).
  Las criaturas rinden algo más por espacio pero cuestan bastante más (y piden mármol); lo que vuela o
  dispara de lejos rinde algo menos; los barcos son frágiles y las bestias marinas, anfibias, pueden salir a tierra.
- **Héroes:** uno por batalla de cada uno, con una **habilidad** de un solo uso (botón o tecla H), algunos con un aura
  pasiva. Suben de nivel con oro y comida y **cada entrenamiento ocupa un constructor**, como en Clash; mientras
  entrenan no luchan. Si caen, tardan 2 minutos en volver.

### Retratos de los héroes

Los retratos salen en el panel de héroes, en la historia de progreso y en las tarjetas de la batalla. Están en
`Assets/Resources/Retratos/<id>.png` (384×512, recortados de la carpeta `Imagenes` de la saga). Los héroes sin imagen
con su nombre tienen el marco en blanco («Retrato pendiente»): harald, magnus, farid, darius, ezana,
nadia, sahir, zainab y mehran. Aria (la de la trenza) y Nyssa (el cabello suelto) salen de su carpeta de imágenes. Para poner uno basta con dejar `<id>.png` en esa carpeta y recompilar, o sin
recompilar, en una carpeta `Retratos` junto a `SoE_Dominios.exe` (tiene prioridad). Cualquier tamaño vale; se
recorta en proporción 3:4.

| Civilización | Tropas | Criaturas | Héroes (centro 3 / 5 / 7) | Flota y almirante |
|---|---|---|---|---|
| El Imperio | Legionario, Sagitario, Jinete del Halcón, Ariete, Médico | Grifo, Minotauro, Cíclope | Marcus Draven, Alessia Renzo, Adrian Varek | Liburna, Trirreme, Nave de desembarco, Sirena, Leviatán · Lauren Marcell |
| Avalorn | Guerrero de clan, Arquero largo, Lancero real, Druida, Carro de guerra | Faoladh, Valkiria, Centauro | Aria, Nyssa, Alrik | Currach, Nave de guerra, Barcaza, Each-uisge, Serpiente del lago · Aren |
| Nordmark | Hachero, Jabalinero, Huscarle, Skald, Berserker | Wulfen, Troll, Jötunn | Eirik, Freya, Harald Skall | Snekkja, Skeid, Drakkar, Nøkk, Kraken · Magnus |
| Zahar | Inmortal, Arquero a caballo, Catafracto, Mago del fuego, Zapador | Mantícora, Elefante de guerra, Ifrit | Cyrus, Farid, Darius | Galera ligera, Nave de fuego, Transporte, Makara, Azhdaha · Mehran |
| Nekhar | Soldado del río, Arquero del desierto, Gladiador, Sacerdote, Carro | Escarabajo, Guardián escorpión, Esfinge | Ezana, Nadia Sar, Sahir | Barca de papiro, Barco del Hapet, Barcaza del río, Cocodrilo sagrado, Serpiente del Abismo · Zainab Kesh |

Habilidades de los héroes: **escudo** (reduce el daño y cura), **furia** (más daño y velocidad, algunos roban vida),
**curar** (a los cercanos), **golpe** (un gran golpe en área), **lluvia** (de flechas sobre las defensas) e **invocar**
(llama a tropas o bestias a su lado).

## Alquimia (las pociones, como los hechizos de Clash)

La alquimia viene de Eryndhal, el Reino de los Oráculos («centro de magia, alquimia, química, medicina, astronomía y
profecía», gobernado por la Alta Oráculo Aestra, alquimista). En la ciudad se construye el **Taller de alquimia**
(desde el centro 3; un taller, 5 niveles) que destila pociones en cola. Ocupan espacio (2 a 10 según el nivel
del taller), van solas a cada ataque de la ciudad y **se gastan al lanzarlas**: en la batalla salen en tarjetas
moradas junto a las tropas y se lanzan con un clic en cualquier sitio. Se mejoran en la academia, como las tropas
(una mejora a la vez; el centro y la academia ponen el tope).

| Poción | Taller | Espacio | Efecto | Coste | Centro |
|---|---|---|---|---|---|
| Fuego alquímico | 1 | 1 | 1.000 de daño en área (a las murallas, un 30 %) | 500 oro, 250 comida | 3 |
| Elixir de sanación | 2 | 2 | cura un 7 % de la vida por segundo durante 10 s | 700 oro, 500 comida | 4 |
| Brebaje de furia | 3 | 2 | +60 % de daño y velocidad durante 12 s | 900 oro, 700 comida | 5 |
| Escarcha de Aldrys | 4 | 1 | congela las defensas 4 s | 900 oro, 300 mármol | 6 |
| Ácido corrosivo | 4 | 1 | corroe un 14 % de la vida de los edificios (×4 las murallas) | 800 oro, 300 mármol | 6 |
| Niebla de los oráculos | 5 | 1 | las tropas dentro no pueden ser blanco durante 5 s | 1.200 oro, 400 mármol | 7 |

Nombres del taller por civilización (propuestas): Officina del alquimista (Imperio), Caldero de los druidas
(Avalorn), Choza de la vidente (Nordmark), Torre de los magos (Zahar), Casa de los ungüentos (Nekhar).

## El puerto y los ataques navales

- Más de medio mapa es agua: mar abierto al sur y dársenas que entran en tierra, de modo que los barcos
  siguen teniendo blancos a tiro durante toda la batalla y no solo en el primer minuto. Los barcos y las bestias se sueltan **en el agua** y solo atacan lo que alcanzan desde ella.
- La capitanía está tierra adentro: para las 3 estrellas hay que **desembarcar**. Los transportes (Nave de
  desembarco, Drakkar, Barcaza…) navegan hasta la orilla, sueltan su carga de tropas y se retiran.
- Las bestias marinas son anfibias: también caminan por tierra.
- Defensas del puerto: torre del puerto, balista costera (mucho daño a un blanco, ideal contra barcos) y faro de fuego (daño en área).

## Investigación y política (sencillas)

- **Investigación** (en la biblioteca, desde el centro 2): un **árbol** de tres ramas, Economía, Guerra y Defensa, con 18
  mejoras permanentes que valen para la ciudad y el puerto. Cada investigación abre las que cuelgan de ella y cada
  fila pide un nivel más del centro. Una a la vez.
- **Política** (el gobierno de cada civilización: Senado, Consejo de clanes, Concilio de las Dos Orillas…):
  se **aprueban edictos** en 1, 2 o 3 huecos (centro 2, 4 y 6). Casi todos tienen un precio: «Pan y fiestas» da
  comida pero quita oro, «Derecho de saqueo» da botín pero debilita las murallas… Aprobar cuesta oro;
  derogar es gratis y se puede cambiar cuando se quiera.

## El menú: las civilizaciones

Cada civilización es una **tarjeta sencilla**: su imagen (el palacio en 3D o la ilustración que pongas), el nombre, la ciudad,
una frase y el lema, con **Conocer** y **Fundar / Continuar**. Al pulsarla se abre su **ficha** a pantalla completa, con
sub-tarjetas a la izquierda:

- **Historia** (y «para saber más»), **Grandes casas** / **Clanes** / **La corte** / **Casas y templos**, **Legiones** (Imperio) y
  **Lugares**: texto sacado del canon y una tarjeta por casa, clan, legión o lugar. Lo que es ampliación de la Biblia aún sin
  confirmar en el manuscrito lleva la marca morada «propuesta».
- **Ejército y flota**: tropas, criaturas, héroes (con su retrato), barcos y almirante, con su figura 3D.
- **Gobierno y ventaja**: el consejo, la bonificación, la defensa propia y los nombres de sus edificios.

El texto está en `Assets/Resources/Datos/cronicas.json` (escrito a mano, **no** lo genera `generar_datos.py`).

### Huecos para imágenes

Cada tarjeta y cada sección tiene un hueco de imagen. Si falta, se ve el marco con el nombre del archivo que espera
(«Ilustraciones/imperio_historia.png»). Para ponerla, deja un `.png` o `.jpg` con ese nombre en una carpeta
**`Ilustraciones` junto a `SoE_Dominios.exe`** (sin recompilar) o en `Assets/Resources/Ilustraciones/` (y recompila).
Cualquier tamaño vale: se recorta a la proporción del hueco.

| Archivo | Dónde sale |
|---|---|
| `<civ>_portada` | la tarjeta del menú y la cabecera de la ficha (si no está, sale el palacio en 3D) |
| `<civ>_historia`, `<civ>_casas`, `<civ>_clanes`, `<civ>_legiones`, `<civ>_lugares` | la imagen ancha de cada sección |
| `<civ>_<tarjeta>` | cada casa, clan o lugar: `imperio_valen`, `imperio_renzo`, `avalorn_redoak`, `nordmark_kjellar`, `nekhar_sar`, `imperio_coliseo`… (el id está en `cronicas.json`) |
| `<civ>_gobierno`, `<civ>_ventaja` | las tarjetas de la sección de gobierno |

`<civ>` es `imperio`, `avalorn`, `nordmark`, `zahar` o `nekhar`.

## El Palacio Imperial, modelado en Blender

El centro del Imperio (el «ayuntamiento» de Clash) ya no está hecho con cajas y cilindros: es un modelo de **Blender**
(generado por código con `Herramientas/blender_palacio.py`) con **una versión por nivel**, que crece como el ayuntamiento:

| Nivel | Qué se ve |
|---|---|
| 1 | Un templete de estuco con cuatro columnas, un estandarte y unas cajas |
| 2 | Templo de mármol con seis columnas, escalinata, remates dorados y dos estandartes |
| 3 | Alas a los lados, azotea y la primera cúpula (de plomo) |
| 4 | Galerías de columnas en las alas, tambor de columnas bajo la cúpula, estatuas en la escalinata y cuatro estandartes |
| 5 | Dos terrazas, pabellones con cúpula en las esquinas, fuentes, estatuas y una linterna dorada |
| 6 | Cúpula y capiteles de oro, el sol de la Casa Valen en el frontón, braseros encendidos, setos y cipreses |
| 7 | Cúpula de oro con nervios, friso negro, una figura dorada sobre el frontón, cenefa de oro y braseros en la terraza |

- El modelo está en `Assets/Resources/Modelos/PalacioImperial.fbx` (de 760 a 4.300 caras por nivel) y el archivo de Blender
  en `Modelado/PalacioImperial.blend`, para abrirlo y retocarlo a mano. En `Modelado/Renders/` hay renders de Blender.
- `ModeloPalacio.cs` lo carga, lo centra en su casilla (cada nivel trae una «huella» y una marca de «frente», así no importa
  cómo lo gire o escale la importación) y lo viste con mármol con vetas, tejas, losas, oro y bronce hechos por código
  (`TexturasProcedurales.cs`) y un sombreador triplanar (`Resources/Shaders/Triplanar.shader`), porque no trae coordenadas
  UV. Toma los colores de la civilización (piedra, tejado, estandarte). Si falta el modelo, se dibuja el palacio de antes.
- Para regenerarlo (y sacar renders):

      blender --background --python Herramientas/blender_palacio.py -- Assets/Resources/Modelos/PalacioImperial.fbx <carpeta_renders> Modelado/PalacioImperial.blend

- Canon: mármol blanco, cúpulas y columnatas; el sol dorado de la Casa Valen; negro y oro. **Propuesta:** cómo crece de un
  nivel a otro.

## Los demás edificios de Varenna y de Nerea, modelados en Blender

Todos los edificios del Imperio son modelos de Blender hechos por código, con **una versión por nivel**: 18 tipos en la
ciudad (con las murallas) y 14 en el puerto, además del Palacio. Entre todos, unos 740.000 triángulos (de 2.000 a
10.000 por edificio; los tramos de muralla, de 230 a 560).

| Archivo | Qué es |
|---|---|
| `Herramientas/edificios_varenna.py` | Los edificios de la ciudad: una función por tipo, con todos sus niveles |
| `Herramientas/edificios_nerea.py` | Los del puerto |
| `Herramientas/blender_imperial.py` | Las piezas comunes: muros, columnas, tejados, cúpulas, estandartes, barcas, soldados… y los materiales |
| `Herramientas/texturas_edificios.py` | Las 24 texturas (color y relieve), hechas por código |
| `Herramientas/blender_edificios_imperio.py` | Exporta los FBX o hace renders |
| `Assets/Resources/Modelos/Edificios/` | Los FBX (`imperial_<tipo>.fbx`) y las texturas |
| `ModeloEdificio.cs`, `Shaders/Edificio.shader` | Los cargan y los pintan (todos con un solo material, para que vaya fluido) |

Para cambiar un edificio: se edita su función, se exporta solo ese y se copia el FBX a `Modelos/Edificios`:

    blender --background --factory-startup --python Herramientas/blender_edificios_imperio.py -- --salida <carpeta> --solo torre,granja
    blender --background --factory-startup --python Herramientas/blender_edificios_imperio.py -- --renders <carpeta> --solo torre --niveles 1,4,7

Exportarlos todos tarda unos 15–20 minutos. La prueba rápida `SoE_Dominios.exe -autoprueba -edificios -capturas <carpeta>`
saca una hoja por tipo con todos sus niveles, la ciudad y el puerto completos, un primer plano de cada edificio y los
fotogramas por segundo. Si falta un FBX, el edificio se dibuja con primitivas como antes; así, otra civilización solo
necesita sus FBX con el nombre `<estilo>_<tipo>.fbx`.

**Propuestas, no canon:** la arquitectura de cada edificio y cómo crece; el estuco ocre y rosa y las cúpulas de teja azul de
Nerea; el tridente en los estandartes del puerto; el faro blanco y rojo; la columna con espolones de la capitanía.

### Las otras cuatro civilizaciones

Avalorn, Nordmark, Zahar y Nekhar tienen también todos sus edificios de ciudad y de puerto modelados, cada uno con todos
sus niveles, y aquí **también el centro** (8×8): solo el del Imperio sigue siendo el Palacio.

| Estilo | Archivo | Cómo es (propuesta, no canon) |
|---|---|---|
| `celta` (Avalorn) | `edificios_celta.py` | Casas redondas encaladas con paja gruesa que pasan a mampostería y pizarra; castillo de torres redondas; robles, menhires con ogam, druidas y arqueros de arco largo; especial: el Círculo de los Nueve. Emblema: el anillo de nueve piedras, blanco sobre azul. |
| `nordico` (Nordmark) | `edificios_nordico.py` | Casas largas de troncos sobre zócalo de piedra, techos de turba (de tablillas en los niveles altos), maderos del hastial cruzados y cabezas talladas, empalizada, piedras rúnicas, pinos, drakkar; centro: el gran salón del Consejo en la loma; especial: la atalaya de los cuervos. Sin cascos con cuernos. Emblema: dos hachas cruzadas sobre rojo. |
| `persa` (Zahar) | `edificios_persa.py` | Adobe y ladrillo rojizo, almenas escalonadas, cúpulas de azulejo turquesa, iwanes, minaretes, torres de viento, jardines con canales, cipreses, lamassu, Inmortales de púrpura; centro: el palacio con la terraza, la sala de columnas y la cúpula; especial: la Torre del fuego de Azhar con sus campanas. Emblema: la llama de oro sobre púrpura. |
| `nilotico` (Nekhar) | `edificios_nilotico.py` | Muros en talud con gola, jeroglíficos, bandas azul y oro, columnas de loto y papiro, pilonos con mástiles, obeliscos, esfinges, colosos sentados, palmeras, cigoñal, silos de colmena, barcas de papiro y gatos; centro: el gran templo con la avenida de esfinges y, arriba, la pirámide; especial: el Obelisco del Sol. Emblema: el disco solar alado sobre azul. |

`civ_comun.py` tiene las piezas comunes (figuras, animales, árboles, banderas…), la clase `Kit` que cada estilo rellena con
su casa, su torre, su tejado, su barco… y los programas de los edificios que comparten las cuatro (mina, granja, serrería,
cantera, almacenes, campamento, laboratorio, catapulta, constructor y casi todo el puerto). Cada estilo tiene sus ~11
edificios propios (centro, tesoro, cuartel, guarida, biblioteca, alquimia, torre, especial, murallas, capitanía y faro).
Para estas civilizaciones hay cuatro texturas nuevas: azulejo, jeroglíficos, mampostería y troncos.

    blender --background --factory-startup --python Herramientas/blender_edificios_imperio.py -- --estilo nilotico --salida <carpeta>
    blender ... --python .claude/skills/blender-a-dominios/scripts/probar_edificios.py -- nordico 1,3,5,7      (sin render: errores y lo que se sale)
    SoE_Dominios.exe -autoprueba -edificios -civ nekhar -capturas <carpeta>      (las hojas de esa civilización)

(La prueba anterior, el centro de la ciudad de Varenna entero, se quitó del juego; su script y su modelo siguen en
`Herramientas/blender_varenna.py` y `Modelado/` por si sirven de algo.)

## Aria y Nyssa con sus modelos, y el grifo de Blender

Para llevar otros modelos al juego hay una guía con sus herramientas en `.claude/skills/blender-a-dominios` (en Claude Code: `/blender-a-dominios`). El conversor admite ya personajes con otra estructura: `--todo`, `--cabeza`, `--pelo`, `--con`, `--mechones`, `--textura`.

**Aria y Nyssa** salen en el juego con los modelos del autor (`Documents/Asterra_Modelos`, `Aria_referencia_v41.blend`
y `Nyssa_referencia_v44.blend`), convertidos en alta calidad por `Herramientas/blender_heroe_juego.py` (2.ª versión,
23-11-2026; la primera reducía todo a 30.000 caras con una textura de 2048 y el pelo era un bloque):

- **Vestuario:** las dos llevan el de la **Legión Fénix** (`--ropa LegionFenix`). Aria, con su lanza y su escudo; Nyssa, sin
  lanza ni escudo (`--sin Lanza,Escudo`), porque en el juego es arquera y el juego le pone en la mano el arco largo de
  `Herramientas/blender_arco.py` (ver más abajo).
- **Malla, pieza a pieza:** cada prenda del .blend (y la cabeza, los ojos, cada joya…) se reduce por separado, con su
  presupuesto en la tabla `PIEZAS` del script (la cara, la que más: 18.000). Se quitan las caras que no se ven nunca (el cuerpo
  bajo la ropa) y se corrigen las piezas con las normales hacia dentro. Queda en unos 98.000 triángulos Aria y 67.000 Nyssa,
  más el pelo.
- **Texturas de 4096**, con un recuadro por pieza (la cabeza, 2048). Cada pieza se hornea solo contra su original: la ropa de
  encima no mancha la de debajo y se tarda ~5 minutos en vez de ~45. La cabeza y los ojos conservan las UV del autor. Las
  joyas y ribetes de color liso usan una muestra de color.
  `<id>_color.png` (el color base real de cada material), `<id>_normal.png` (el relieve: pliegues, anillas, repujados,
  costuras), `<id>_metal.png` (metálico en R y lisura en A, a 2048).
- **El pelo** son **mechones con textura** (como en los juegos): las hebras del .blend se agrupan por su recorrido en unos
  1.500–1.700 mechones (más en las trenzas finas); cada uno es una cinta que sigue su recorrido con su ancho, con una textura de hebras transparente
  (`<id>_pelo.png`) y el color por vértice (raíz oscura, puntas claras). Debajo va un volumen interior que tapa los huecos.
  El shader `SoE/Pelo` le da un brillo que corre a lo largo de la hebra.
- El cuerpo usa el shader `SoE/Heroe` (color, normales, metal y lisura, una luz propia suave para que los paños oscuros no
  se vuelvan negros y una luz de borde). `Editor/ImportarHeroes.cs` importa esas texturas a 4096 y como toca (normales,
  lineales, el pelo con mipmaps que conservan la cobertura).
- Se quitan dientes, lengua y las hebras sueltas de las cejas (ya van pintadas en la piel); las pestañas son cintas finas.
  La piel tiene una luz cálida propia y los mechones no hacen sombra, para que la cara no se oscurezca.
- **Animaciones (27-11-2026):** el FBX lleva el **esqueleto del autor** (56 huesos) con los pesos de cada prenda; el pelo
  sigue a la cabeza y al pecho, la lanza y el escudo a sus manos. `Animador.cs` mueve los huesos por código: respiración y
  cambio de peso en reposo, marcha con los pies que pisan sin patinar (IK de piernas), guardia en combate, estocada de lanza
  (Aria) y disparo de arco con la cuerda tensada hasta la cara y la flecha encocada (Nyssa), sincronizados con el golpe del
  juego, reacción al recibir un golpe y caída al morir (se desploma y se hunde). Las poses están en
  `Resources/Datos/animaciones.json` (un `Animaciones.json` junto al .exe lo sustituye y se relee en caliente). Prueba:
  `SoE_Dominios.exe -autoprueba -animaciones -heroes aria,nyssa -capturas <dir>` (hojas `anim_<id>_<estado>.png`).
  Guía: la skill `.claude/skills/animar-personajes` (antes `blender-a-dominios/references/animaciones.md`). Los FBX rígidos anteriores están en
  `Modelado/Copias_heroes_sin_esqueleto_2026-11-27`.
- **Repaso de animaciones (30-11-2026):** al tensar, la mano de Nyssa se metía en la mandíbula y el antebrazo le cruzaba
  la cara (el anclaje se medía desde la nuca); ahora tensa hasta delante de la barbilla con el codo alto y atrás, sube el
  arco desde una guardia con la flecha ya encocada y suelta hacia atrás. Las manos nunca atraviesan el tronco al pasar de
  una pose a otra (`Animador.FueraDelCuerpo`). Aria lleva el escudo de pie y delante en guardia (antes, plano como una
  bandeja), y al andar la lanza va vertical y el arco de Nyssa separado, sin barrer las piernas (`reposo` de cada estilo);
  al caer, la lanza queda tendida. La prueba de animaciones saca también vistas de frente y desde arriba y mide los cruces.
  Nyssa tiene golpe recibido y caída propios: al encajar un golpe retrocede sin soltar la flecha encocada (antes la mano
  de la cuerda se le metía en el vientre) y al caer el arco queda tendido en el suelo, no clavado en vertical.
- **Segundo repaso de animaciones (30-11-2026):** al correr abrían las piernas en tijera, casi de rodillas: el pie, mientras
  pisaba, recorría el ciclo entero en vez de lo que avanza el cuerpo (iba más rápido que el suelo). Ahora no patina, la
  zancada es más larga y pausada, hay un instante en el aire y el talón se recoge detrás. La estocada de Aria lleva carga
  atrás, paso largo con el pie izquierdo y el cuerpo detrás de la lanza, y el escudo empuja; en guardia cierra algo más el
  escudo. En guardia, la flecha de Nyssa apunta al frente y abajo (antes, a su izquierda), con el arco delante del pecho
  y los pies girados hacia la postura de tiro.
- **Disparo y caída (30-11-2026, a petición del autor, con una foto de arquera olímpica como modelo):** Nyssa sube las dos
  manos a la vez con la flecha ya a la altura de la barbilla, tensa recto hacia atrás hasta anclar la mano bajo la mandíbula
  (brazo del arco recto y horizontal al hombro, codo atrás y alto, en línea con la flecha) y al soltar la mano resbala hacia
  atrás por el cuello. **Caída nueva para todos** (corta, 1 s, al estilo de los juegos de estrategia): ceden las rodillas,
  cae de espaldas de una pieza con los brazos sueltos, rebota un poco y queda tendida con las manos a los costados; la lanza
  de Aria queda a su derecha y el escudo boca arriba a su izquierda, el arco de Nyssa de plano junto a ella.
- **Muñecas y lanza (30-11-2026, a petición del autor: «el brazo no se mueve como uno real» y «Aria ataca atravesando su
  escudo»):** la mano con IK se mezclaba desde su orientación de ANTES de la IK, así que se quedaba vieja mientras el
  antebrazo cambiaba y la muñeca se doblaba de más; ahora parte de la de después. Las manos sin arma (la de la cuerda de
  Nyssa; las vacías al caer) siguen al antebrazo con la muñeca como en reposo (`libreL`/`libreR` en el JSON). Tras soltar,
  la mano de la cuerda iba casi encima del hombro y la IK la subía por encima de la cabeza: ahora resbala hacia atrás por
  la mandíbula con el codo atrás; y el codo de la cuerda, que quedaba por encima de la cabeza, va ahora a la altura del
  hombro y en línea con la flecha (su polo apunta hacia fuera, no atrás). La lanza de Aria apuntaba 12° a la izquierda y cruzaba el escudo por el centro (en
  guardia y en toda la estocada): ahora va recta, por la derecha del escudo (a ~0,1 alturas del borde), y el escudo se
  queda delante en vez de acompañar a la lanza. La prueba mide ambas cosas (`m` y `e`/`E!` en `cruces`).
  Al empezar el disparo, el brazo de la cuerda iba hacia dentro y atravesaba el pecho: la mano tenía el destino fuera del
  alcance y el brazo iba recto del hombro (que con el giro queda tras el cuello) a delante de la cara. Ahora sube por
  delante del hombro derecho con el codo hacia fuera. Nueva medida `t` en `cruces`: brazos contra la malla real del tronco.
- **Manos y agarre (1-12-2026, a petición del autor: «falta el agarre y el movimiento de las manos»):** los 15 huesos de
  los dedos de cada mano se quedaban como en el .blend, medio abiertos, y ni la lanza ni el arco estaban agarrados. Ahora
  el Animador los mueve: cada dedo se cierra hasta tocar el arma (la lanza de Aria, el asta del arco) y ahí se para. El arco
  cuelga de la mano con la empuñadura cruzando la palma (`Animador.Empunar`; antes iba a lo largo de los dedos), y el giro
  de `hand_l` en el estilo `arco` es ahora el del arco (`[0, 0, 0]` = vertical). La lanza de Aria pasaba por delante de los
  dedos y no por la palma: se desplaza 3 cm, sin girarla (`AsentarArmaPiel`). Al tensar, índice, corazón y anular hacen
  gancho en la cuerda y al soltar se abren de golpe; las manos libres se mueven un poco en reposo, se sueltan al andar con
  la muñeca algo atrasada, van a medio puño al correr, se abren con el golpe recibido y quedan flojas al caer. Datos:
  `dedosL`/`dedosR` en `animaciones.json`; vistas de prueba `-animVistas manoD,manoI,…`; registro `agarre <id>: …`.
  Copias de antes en `Modelado/Copias/2026-12-01_antes_dedos/`.
- **Escudo con asa y mano de la cuerda (1-12-2026, segunda vuelta: «Aria lleva el escudo como si estuviera flotando… la mano
  de Nyssa que tensa el arco está doblada de una manera muy extraña»):** el escudo de Aria se recoloca al empezar con un asa
  de embrazadura central en el puño (`Animador.AsentarEscudo`); la mano de la cuerda de Nyssa va con la muñeca recta y los
  nudillos en vertical (`nudillosR`), y la cuerda y la flecha salen de los dedos (`Animador.PuntoCuerda`). Detalles en la
  skill `animar-personajes`, `references/manos.md`.
- **Arco de Nyssa de Blender (30-11-2026):** `Herramientas/blender_arco.py` hace los arcos y la flecha (arco largo de tejo
  con anillas de bronce y puntas de cuerno, compuesto recurvo de jinete y uno sencillo de tropa), con huesos en las palas
  que se doblan al tensar. Van en `Assets/Resources/Modelos/Armas/` y los pone `ModeloArma.cs`; el .blend editable está en
  `Modelado/Armas/Arcos.blend` y los renders en `Modelado/Renders/arcos_*.png`. El diseño es una propuesta.
- Se guardan en `Assets/Resources/Modelos/Heroes/`; `ModeloHeroe.cs` los pone de pie, a su altura y mirando hacia delante
  gracias a unas marcas (Pies, Cabeza, Frente, manos).
- Si cambias los modelos en Blender, se vuelven a convertir así (una vez por héroe, con su .blend; tarda unos minutos):

      blender --background "<carpeta>/Aria_referencia_v41.blend" --python Herramientas/blender_heroe_juego.py -- Aria aria Assets/Resources/Modelos/Heroes <carpeta_renders> --ropa LegionFenix
      blender --background "<carpeta>/Nyssa_referencia_v44.blend" --python Herramientas/blender_heroe_juego.py -- Nyssa nyssa Assets/Resources/Modelos/Heroes <carpeta_renders> --ropa LegionFenix --sin Lanza,Escudo

  (El primer argumento es el prefijo de los objetos del .blend; el segundo, el id del héroe en el juego. `--ropa` admite
  LegionFenix, LegionLeon, Gala o Rustico.) Los renders de comprobación incluyen un primer plano de la cara.
  Con `--sin-horneado` se reutilizan las texturas ya hechas y solo se rehace la malla y el pelo (2 minutos).
  La prueba `-autoprueba -vistas` saca capturas de las dos de frente, de espaldas y de cara (`v05_*`).

**El grifo** (la criatura de la guarida del Imperio) es un modelo de Blender hecho por código
(`Herramientas/blender_grifo.py`): cuerpo de león modelado con metabolas, pecho y cabeza de águila con pico en gancho,
gorguera de plumas, patas delanteras de ave con garras, cola de león con borla y alas de plumas en capas (primarias,
secundarias, terciarias y coberteras). Las alas y la cola van aparte, con el origen en la articulación, y en el juego
**baten y se balancean** (`ModeloCriatura.cs`, componente `Aleteo`). Unas 19.500 caras en total.

    blender --background --python Herramientas/blender_grifo.py -- Assets/Resources/Modelos/Criaturas/grifo.fbx <carpeta_renders> Modelado/Grifo.blend

Los renders de Blender de los tres están en `Modelado/Renders/`. La prueba automática guarda `08b_modelos_blender.png` con
las miniaturas de Aria, Nyssa y el grifo. Otras criaturas se pueden añadir igual: un `blender_<criatura>.py` que exporte a
`Resources/Modelos/Criaturas/<id>.fbx` y su altura en `ModeloCriatura.Altura`.

## Caras, mujeres en las filas, tamaños y tarjetas (2026-12-07)

El autor: «tienen un rostro sencillo, horrible, los ojos son puntos, la nariz no está definida… necesito cierta variedad de
rostros, también necesito tropas mujeres… y su posición neutra sea más natural».

- **Caras de las tropas** (`cuerpo_humano.py`): la cabeza de MakeHuman se reduce aparte (≈3.500 triángulos; antes el cuerpo
  entero se reducía de una vez y la cara quedaba en ~700 vértices): párpados, nariz y labios. `detalle_figuras.py` pinta
  pestañas, el pliegue del párpado y el color de los labios. Cada tropa lleva 5 formas de cara (`Cara_1…5`: nariz, boca,
  mentón, pómulos, ojos, cejas y la forma de la cara); el juego mezcla dos al azar en cada soldado
  (`ModeloHeroe.CaraAlAzar`). Bigote y barba se posan sobre la piel (`sobre_piel`); el litham del jinete de camello se ciñe
  a la cara (`velo_cara`).
- **Mujeres** (propuesta: qué tropas): `arqueroLargo, jabalinero, druida, medico, arqueroCaballo, arqueroDesierto, sacerdote,
  sagitario, guerreroClan` tienen también `<id>_mujer.fbx`; en cada unidad, ~45 % son mujeres (algo más bajas, pelo largo
  con raya en medio y trenza, sin barba).
- **Reposo natural** (`Animador.cs`): cada soldado carga el peso en una pierna (cadera ladeada, la otra rodilla floja y el pie
  adelantado), el tronco compensa, hombros caídos y codos sueltos; cambia de un soldado a otro.
- **Caras de monturas y criaturas** (`anatomia.py`: `Escultor.hueco()` para cuencas, ollares y boca; `proteger()` para que la
  cara no se suavice): caballo, dromedario, elefante, lobo (faoladh, wulfen), toro (minotauro) y esfinge.
- **Tamaños** (propuesta): criaturas míticas ×1,3 sobre su tamaño (troll 1,6, minotauro 1,45, cíclope y jotunn 1,3), nunca
  más que un héroe; barcos ×2,5 (trirreme más largo); los guardias de las torres ×1,6 (`ModeloEdificio.AumentoGuardias`).
- **Tarjetas de tropas** (`Miniaturas.cs`): retrato de tres cuartos de cada tropa (448×300, con luz de retrato), en vez de la
  miniatura diminuta.
- **Vegetación de los edificios** (`vegetacion_edificios.py`): árboles, cipreses, pinos, palmeras, matas con flores y rocas
  de los edificios son ya las piezas del paisaje nuevo (antes, bolas y conos). `--vegetacion-vieja` para comparar.
- Exportación de tropas: `bash Herramientas/exportar_tropas_caras.sh` (una por Blender, ~12 min cada una; se puede cortar y
  retomar) → `Modelado/Tropas_caras`.

## Adrian Varek en el juego (2026-12-08)

El modelo del autor «Adrian Varek v36.blend» → `Herramientas/preparar_adrian.py` (copia preparada, esqueleto MakeHuman)
→ `blender_heroe_juego.py` → `Assets/Resources/Modelos/Heroes/adrian.*`. Arreglos de la conversión:
- El frente del escudo era una sola cara de 8 lados: se parte en triángulos antes de hornear (si no, una cuña marrón tapaba los
  grabados).
- La hoja, la guarda, las virolas y la ligadura de la espada cambiaron de nombre en la v36 y no tenían regla: iban pesadas a
  los muslos (la hoja salía curvada y no seguía a la mano). Ahora van con la espada en `adrian_Arma`.

Animación (propuesta: cómo lleva el scutum): estilo nuevo **`espadaEscudo`** (`animaciones.json`, armas `espada+escudo`,
`hacha+escudo`), solo para héroes con escudo (`Animaciones.De`). En reposo, el escudo derecho a su costado y mirando al frente,
y la espada junto a la pierna con la punta al frente y abajo: el giro lo hace el antebrazo y la muñeca solo se dobla 28°. En
guardia, el escudo delante del cuerpo y la espada a la altura de la cadera. El ataque es una estocada que sale por la derecha
del escudo, con un paso adelante. Al caer, el escudo queda boca abajo a su izquierda y la espada tendida a su lado. Antes usaba
el estilo `espada`, escrito para figuras sin escudo: el escudo se veía de canto y daba bandazos.

Esqueleto (2026-12-08, «camina como con una pierna que pareciera dislocada, tiene las muñecas también como dislocadas»): el
modelo del autor está de zancada (pierna derecha adelantada, rodilla izquierda bloqueada hacia atrás) y el juego anima
sumando a esa postura. `preparar_adrian.py` deja ahora las piernas iguales, rectas y bajo las caderas (paso 5) antes de
convertir. Y el fallo de fondo: el esqueleto se ajustaba al «cuerpo humano completo» del .blend, que está en otra postura que la piel visible (sobre la que está hecha la armadura); los huesos de las manos quedaban a 6 cm de los dedos. Ahora brazos, manos y cabeza se ajustan a la piel visible (`Modelado/Adrian/Adrian_preparado_v36p.blend`, `conv36/v6`). En `Animador.cs`, ninguna rodilla se dobla hacia
atrás (`Rodilla`) y ninguna muñeca pasa de lo que puede una de verdad (`LimitarMuneca`: la torsión de más la hace el
antebrazo).

## La guarnición: héroes que defienden y tropas en los campamentos

- **Los héroes defienden su base**, como en Clash. Los que están disponibles (desbloqueados, sin entrenar y sin estar
  recuperándose) tienen un puesto junto al centro: delante, a la derecha, a la izquierda y detrás, en un hueco libre. Los
  héroes navales (los almirantes) están en el agua frente a la capitanía. En casa pasean despacio alrededor de su puesto.
- En una batalla, el héroe defensor ve venir a los atacantes que se acercan a su puesto (a 9 casillas), sale a por ellos
  (prefiere a los héroes enemigos) y los persigue hasta 12 casillas; luego vuelve. Los de cuerpo a cuerpo no alcanzan a
  lo que vuela ni a lo que está en el agua. Los atacantes que lo tienen encima, o a los que está golpeando, le plantan
  cara. Las defensas no le disparan y rodea sus propias murallas. Si cae, no pasa nada más: no tiene que recuperarse.
  Esto vale también para las bases rivales (defienden sus héroes) y para los asedios a tu ciudad o tu puerto.
- **Las tropas entrenadas se ven en los campamentos**: el campamento es una explanada de tierra batida con la hoguera y
  las tiendas al fondo, y las tropas forman en filas (primero las grandes), a algo más de la mitad de su tamaño de
  batalla. Respiran y giran la cabeza de vez en cuando. Los barcos se ven **amarrados en las dársenas** (seis atraques;
  los grandes, en el central). En las bases rivales también se ve su ejército (solo de adorno: allí defienden sus héroes).
- Código: `Guardia.cs` (puestos, reparto entre campamentos, formación, el paseo `Paseante` y el reposo `Reposo`);
  `VistaCiudad.cs` dibuja a los héroes y la guarnición; `Batalla.cs` hace luchar a los héroes defensores (`Guardias`).
- Para medir el equilibrio sin los héroes defensores (y compararlo con las mediciones anteriores), añade `-sinGuardias`
  a la prueba de equilibrio.

## Cómo se juega

- En el menú se elige una civilización y se **funda** su ciudad. Cada civilización tiene su propia partida.
- La pantalla está montada como en Clash: arriba a la izquierda el **perfil** (la estrella azul con tu nivel de
  experiencia, tu nombre y la barra de experiencia; debajo la liga y la gloria, y la base con el nivel de su centro);
  al pulsarlo se abre el panel del perfil. Arriba en el centro constructores (con «+» para comprar otro), ejército y pociones; arriba a la derecha los
  cuatro recursos con su barra; abajo a la izquierda **¡Atacar!**, abajo a la derecha **Construir** (B) y en medio
  la fila de botones redondos: **Ejército/Flota** (T), **Academia/Arsenal**, **Héroes**, **Alquimia**, **Investigar**,
  **Política**, **Progreso**, **Crónica** y **Recoger**.
- La cámara encuadra la **zona ocupada** de la base (sus edificios y un margen) a pantalla completa, en proporción a la
  ventana (también al cambiarla de tamaño);
  alrededor hay prado, matas, flores y un bosque del estilo de cada civilización (y mar al sur en el puerto).
- **Ir al puerto / Ir a la ciudad**: cambia de base. Cada base tiene sus constructores y su ejército.
- **¡Atacar!:** se muestra una base rival del mismo tipo (ciudad contra ciudad, puerto contra puerto) para
  explorarla. La batalla empieza al desplegar la primera unidad y dura 3 minutos. Una estrella por el 50 %,
  otra por destruir el centro y otra por el 100 %. Las tropas enviadas se gastan; el botín y la gloria se suman.
- **El marcador de la batalla** (arriba): reloj de arena que da la vuelta cada segundo y late en rojo al final; cada
  estrella entra girando con un destello y chispas y un cartel dice por qué se ganó (50 %, el centro o destrucción total);
  la barra del porcentaje se llena con un brillo y marca el 50 % y el 100 %. Abajo a la derecha, **velocidad** (×1, ×2,
  ×3, botón redondo) y **terminar**.
- **Simular un asedio / un ataque:** otra civilización ataca tu base con un ejército de su nivel. Mientras te atacan, abajo
  se ve el **ejército enemigo** tipo por tipo: cuántas tropas esperan por desplegar (×N), cuántas luchan (pastilla dorada) y
  cuántas han caído (†N); al pasar el ratón por una tarjeta sale su ficha rápida (clase, nivel, qué hace). El resultado
  muestra con qué te atacaron, y la **Crónica** tiene una pestaña **Defensas** con los 30 últimos ataques sufridos: quién,
  cuándo, estrellas, porcentaje, lo que se llevaron y su ejército con las bajas, como el registro de defensas de Clash.

### Controles

| Acción | Control |
|---|---|
| Mover la cámara | arrastrar con el botón izquierdo, o WASD / flechas |
| Acercar / alejar | rueda del ratón (o + / −); de cerca la cámara baja para ver las tropas de frente |
| Girar | botón derecho + arrastrar, o Q / E |
| Seleccionar / recoger | clic en un edificio |
| Desplegar tropas | clic (mantén pulsado para soltar varias); 1-9 elige la tropa |
| Habilidad de héroe | botón sobre las tropas, o H |
| Construir / Ejército | B / T |
| Cancelar | Esc |
| Música | M |

## Ampliar o reequilibrar el juego

Todo el contenido está en `Assets/Resources/Datos/` y **se genera** con
`Herramientas/generar_datos.py` (`python Herramientas/generar_datos.py`), que aplica las mismas fórmulas
a todas las civilizaciones y al final imprime una tabla de comprobación. Para cambiar costes, tiempos,
vida o daño conviene tocar el script, no los JSON: si no, la siguiente ejecución los sobrescribe.
Los factores `FUERZA_DEFENSA`, `VIDA_DEFENSA` y `VIDA_EDIFICIOS` del script ajustan de golpe lo difícil que
es atacar cada base, y `Herramientas/ajustes_equilibrio.json` guarda la corrección medida de cada tropa.

- `civilizaciones.json`: estilo, colores, ventaja (`modificadores`), nombres locales, defensa propia, gobierno, puerto.
- `edificios.json`: edificios de la ciudad y del puerto (`base`), niveles, coste en los cuatro recursos y `maximos` por nivel del centro.
- `tropas.json`: tropas, criaturas, barcos, bestias y héroes (`clase`, `naval`, `anfibio`, `vuela`, `carga`, `habilidad`…).
- `investigaciones.json` y `edictos.json`: efectos con la forma `tipo` + `valor` (%), p. ej. `produccion:madera`, `dano:criatura`, `vida:muro`, `botin`.

Los tiempos de obra y entrenamiento son cortos a propósito (segundos o pocos minutos) para probar el juego.
Las partidas antiguas (solo ciudad, oro y grano) se convierten solas al abrirlas: el grano pasa a comida.

## Cómo se ha equilibrado

El equilibrio se mide jugando miles de batallas automáticas (aceleradas y reproducibles), no a ojo:

    SoE_Dominios.exe -batchmode -nographics -autoprueba -equilibrio -modo todo -capas 3 -reps 2 -capturas <carpeta> [-contenido <datos>]
    python Herramientas/analizar_equilibrio.py <carpeta> [--ajustar] [--fuerza 0.3]

- **Tropas:** a un ejército mixto normal se le añade un 30 % de espacio de una tropa y se mide cuánto destruye de
  más por espacio, frente a la media. Así cuenta todo a la vez: el **daño en área** que hacen (salpicaduras,
  curas en área) y el que reciben (catapultas, faros de fuego, defensas propias contra tropas amontonadas), el
  alcance, los objetivos preferidos… Con `--ajustar` cada tropa se acerca a su objetivo (1,0; criaturas 1,25;
  bestias marinas 1,15) en `ajustes_equilibrio.json`, que reparte la fuerza sin cambiar la media.
- **Héroes:** cada héroe con su habilidad y sin ella sobre el mismo ejército.
- **Civilizaciones:** cada una ataca a las demás con un ejército completo del mismo nivel.

Resultado actual (ejército completo contra una base del mismo nivel): **ciudad 1,8–2,3★** y **puerto 1,3–1,8★**
de media según la civilización; tres estrellas cuestan planificarlas. En el puerto los barcos hacen la mitad o más
del daño, también después del primer minuto. Las pruebas tienen un ruido de ±0,3 por tropa, así que las cifras
finas conviene confirmarlas jugando.

Cambios de reglas que salieron de las pruebas:

- Las tropas rompemuros (cíclope, escarabajo) solo atacan las murallas que se interponen entre ellas y el
  siguiente edificio; antes se pasaban la batalla picando murallas que no estorbaban.
- El ariete y el zapador van a por las defensas y derriban las murallas que encuentran por el camino.
- Las habilidades de escudo, curación, golpe y lluvia de flechas eran mucho más flojas que las de invocar: ahora
  duran más, alcanzan a más tropas o hacen más daño.
- Bases más duras (más vida en todos los edificios y murallas): un ejército completo ya no lo arrasa todo.

## Compilar y probar sin abrir el editor

- Menú **Sombras de un Imperio → Compilar para Windows** (o por línea de comandos con
  `-executeMethod SombrasDeUnImperio.Dominios.Editor.ConfigurarProyecto.CompilarWindows`).
- Prueba automática: `SoE_Dominios.exe -autoprueba -capturas <carpeta> -datos <carpeta>`. Juega una ciudad desde
  cero (obras, recoger, centro a nivel 2, entrenar, construir la academia y mejorar una tropa, investigar, aprobar un edicto), abre el
  puerto y entrena una flota, dibuja la ciudad y el puerto completos de cada civilización, sube de nivel a un héroe,
  ataca ciudades y puertos, sufre asedios y un ataque naval, guarda y carga, y hace capturas.
- Con `-equilibrio` se lanza el banco de pruebas de equilibrio (ver «Cómo se ha equilibrado»).
- Las partidas se guardan en `%USERPROFILE%\AppData\LocalLow\Sombras de un Imperio\Sombras de un Imperio - Dominios\`.
  Las de cuando el juego se llamaba «Ciudades de Asterra» se copian ahí solas la primera vez.

## Estructura del código (`Assets/Scripts`)

| Archivo | Qué hace |
|---|---|
| `Datos.cs` | Clases de datos, costes en cuatro recursos y lectura de los JSON (`Catalogo`). |
| `Partida.cs` | La partida: tesoro común, ciudad y puerto (`Base`), niveles de tropas, héroes, investigación, edictos y guardado. |
| `GeneradorCiudad.cs` | Ciudades y puertos rivales, y ejércitos para los asedios. |
| `Batalla.cs` | La batalla: despliegue, rutas por tierra, agua o aire, desembarcos, defensas, habilidades, estrellas y botín. |
| `Arquitecto.cs` | La geometría de cada edificio en cada estilo. |
| `ModeloTropa.cs` | Las figuras de tropas, criaturas, barcos y bestias marinas. |
| `VistaCiudad.cs` | Dibuja una base: terreno, agua y playa del puerto, decoración, edificios, iconos y zonas. |
| `CamaraCiudad.cs` | Cámara isométrica; `Encuadrar()` ajusta la zona ocupada (`Juego.ZonaOcupada`) a la pantalla y fija los rangos del zoom. |
| `Juego.cs` | Controlador: modos, ratón, colocación, cambio de base, batallas, música y luz. |
| `Interfaz.cs` | La interfaz (IMGUI, diseñada a 1600×900 y escalada): estilos, botones, HUD, menú, crónica y batalla. |
| `InterfazTarjetas.cs` | Los paneles hechos de tarjetas, la ficha de detalle de cada pieza, el perfil y el panel del edificio. |
| `Iconos.cs` | Iconos: primero los de imagen (`Resources/Iconos`, con relieve, o una carpeta `Iconos` junto al .exe); si falta alguno, lo dibuja por código. |
| `InterfazCivilizaciones.cs` | El menú de tarjetas de civilización y su ficha con historia, casas o clanes, lugares, ejército y gobierno; huecos de imagen. |
| `InterfazDefensa.cs` | El ejército enemigo durante una defensa, la fila «te atacaron con» del resultado y el registro de defensas. |
| `ModeloHeroe.cs` | Aria y Nyssa con los modelos del autor (convertidos con `blender_heroe_juego.py`): materiales `SoE/Heroe` y `SoE/Pelo`; el arco de Nyssa. |
| `Guardia.cs` | Los héroes que defienden la base (puestos, paseo) y las tropas formadas en los campamentos y dársenas. |
| `ModeloCriatura.cs` | Las criaturas de Blender (el grifo) y el `Aleteo` que bate sus alas y mueve la cola. |
| `ModeloPalacio.cs` | El Palacio Imperial de Blender: carga sus 7 niveles, los coloca y los viste. |
| `ModeloEdificio.cs` | Los demás edificios y murallas de Blender (`<estilo>_<tipo>.fbx`), con el sombreador `SoE/Edificio`. |
| `TexturasProcedurales.cs` | Texturas hechas por código (mármol, tejas, losas, ruido) y materiales triplanares para modelos sin UV. |
| `InterfazMarcador.cs` | El marcador de la batalla (reloj, estrellas animadas, barra del porcentaje) y los botones de velocidad y terminar. |
| `Piel.cs` | Genera por código la piel de la interfaz: botones con relieve, paneles biselados, cintas, estrellas, halos. |
| `Miniaturas.cs` | Fotografía en 3D (una cámara aparte, en la capa 30) los edificios, tropas, pociones, recursos e iconos que usa la interfaz. |
| `Visual.cs` | Primitivas, materiales y mallas por código. |
| `AutoPrueba.cs` | La prueba automática. |
| `Equilibrio.cs` | El banco de pruebas de equilibrio (`-equilibrio`). |
| `Editor/ConfigurarProyecto.cs` | Crea la escena y los materiales, compila y añade el menú «Sombras de un Imperio». |
| `Editor/ImportarRetratos.cs` | Importa los retratos sin reescalarlos ni comprimirlos. |
| `Editor/ImportarEdificios.cs` | Importa los FBX y las texturas de los edificios. |
| `Editor/ImportarHeroes.cs` | Importa las texturas de los héroes modelados (4096, normales, metal, pelo). |

## Canon y propuestas

Los nombres de personajes, lugares, criaturas y gobiernos salen del canon (Biblia v5.11, el Excel y los manuscritos).
Son **propuestas de juego, no canon**, y conviene revisarlas:

- Qué criaturas, barcos y bestias marinas tiene cada civilización, y qué héroes y almirantes la representan
  (Magnus, Mehran y Aren como almirantes, Alrik como tercer héroe de Avalorn, etc.).
- Las habilidades de los héroes y sus nombres.
- Las investigaciones y los edictos.
- La academia y el arsenal y sus nombres por civilización.
- El nivel de experiencia (cuánto da cada cosa) y los nombres de las ligas (Bronce, Plata, Oro, Amatista, Rubí,
  Obsidiana).
- El taller de alquimia, sus nombres por civilización y las seis pociones (nombres y efectos), inspiradas en
  Eryndhal y la Alta Oráculo Aestra. «Escarcha de Aldrys» usa el nombre de Aldrys (el de la espada de Eldrann);
  conviene confirmar si encaja o cambiarlo.

## Siguientes pasos posibles

- Sustituir las figuras por modelos de Blender (edificios de las otras cuatro civilizaciones, tropas, barcos).
- Nuevas civilizaciones: Xianlu, Akashima, Maharat, Morvath o los reinos no humanos.
- Trampas y un modo campaña con las batallas de los libros.
- Efectos de sonido para la interfaz y las pociones.

## Música

Las pistas están en `Assets/Resources/Musica/` y se llaman `Lista_Nombre`. Suenan en orden aleatorio y se funden una con
otra (2,5 s):

| Lista | Pistas |
|---|---|
| Menu | Roma Aeterna: The Beginning |
| Ciudad (ciudad, puerto y Varenna) | The Shadow of the Eagle, Cenizas de Roma, Rito Sagrado |
| Batalla (cuando atacas) | Imperium, The March of Legions, Total Conquest |
| Asedio (cuando te atacan) | Sombras de Roma |
| Victoria / Derrota (una vez, en el resultado) | El Honor del Héroe (v1) / The Fall of an Empire (Vocal Lament) |

No se usa *El Honor del Héroe (Versión 2)* (repetiría la 1). Para añadir o cambiar pistas basta con copiar el mp3 con el
prefijo de su lista (`Batalla_Otra.mp3`) y recompilar. Se importan en streaming para no ocupar memoria.

## Iconos

Los **recursos** (oro, comida, madera y mármol) están **modelados y renderizados en 3D con Blender**
(`Herramientas/blender_iconos.py`: monedas con canto y relieve, un jamón asado, troncos con corteza y anillos y un bloque de
mármol con vetas) y luego `iconos_3d.py` les pone contorno y sombra. Para rehacerlos:

    blender --background --python Herramientas/blender_iconos.py -- Herramientas/iconos_render
    python Herramientas/iconos_3d.py oro comida madera marmol

El resto de iconos de los botones son siluetas de **game-icons.net** (Lorc y Delapouite, licencia CC BY 3.0, créditos en
`Herramientas/iconos_svg/CREDITOS.txt` y en el menú) convertidas en iconos con **relieve** por `Herramientas/iconos_3d.py`:
abombado, metal (acero, hierro, oro, bronce) o esmalte con degradado, reflejo, brillo especular, contorno y sombra. Salen en
`Assets/Resources/Iconos/<nombre>.png` (256×256). Para cambiar uno: otro SVG o material en la tabla `ICONOS` del script y
`python Herramientas/iconos_3d.py` (pide `pip install resvg-py pillow numpy`). También se puede dejar un PNG propio con el
mismo nombre en una carpeta `Iconos` junto al ejecutable (por ejemplo, iconos pintados o generados): tiene prioridad.
Los iconos pequeños de la interfaz (info, cerrar, más, corazón, estrellas y escudos de liga) siguen dibujados por código.

## La interfaz

Casi todo lo dibuja el propio juego (los iconos con relieve son la excepción, ver arriba). `Piel.cs` genera las texturas (con bordes
suavizados) de botones de piedra, oro, rojo y verde con relieve y brillo, paneles con bisel dorado, cintas de título,
estrellas y halos; `Iconos.cs` dibuja los iconos de los botones (formas vectoriales con contorno, degradado, bisel y
brillo) y `Miniaturas.cs` hace fotos 3D de las piezas del juego, así un edificio nuevo tiene imagen sin dibujarla.

- **Tarjetas:** cada panel (construir, ejército, héroes, academia, alquimia, investigación, política, progreso) es una
  rejilla de tarjetas con la imagen de la pieza, su nivel, dos o tres números con icono y el botón. Las tarjetas entran
  en cascada, se levantan y brillan al pasar el ratón; las bloqueadas llevan candado y dicen qué falta.
- **Ficha de detalle:** al pulsar una tarjeta (o «Info» en un edificio) se abre su ficha: el modelo 3D girando (o el
  retrato del héroe), qué hace, todos sus datos con lo que gana en el nivel siguiente, sus rasgos (vuela, salta
  murallas, daño en área…) y la acción. Se cierra con la ×, con Esc o pulsando fuera.
- **Perfil:** retrato elegible entre los héroes con imagen (o el emblema), nombre editable, nivel de experiencia, liga
  y marcas. La experiencia no se guarda aparte: sale de lo hecho (niveles de edificios, tropas y héroes,
  investigaciones, victorias y defensas), así las partidas antiguas ya tienen su nivel.
- **Botones:** la cara se hunde al apretarlos, las letras llevan contorno, los verdes y rojos tienen un destello que
  los cruza, los redondos crecen y se mecen, «Recoger» late cuando hay algo y las insignias laten.

Los paneles aparecen con un pequeño rebote, los recursos suben poco a poco con «+N» flotantes, el botón de atacar
late y las estrellas del resultado salen una tras otra.

**Zoom y proporciones:** la parcela mide 40×40 casillas y los edificios 2×2 a 4×4, como en Clash. El zoom de lejos ya no
llega a la parcela entera sino a la **zona ocupada**: los edificios más 2 casillas de margen, con un mínimo de 14×14 (en una
base nueva casi todo era césped vacío y los edificios quedaban diminutos). La zona crece sola al construir más lejos, en el puerto
incluye siempre el mar (por donde llegan los barcos), en una batalla es la de la base rival y, **mientras se coloca un edificio**, se puede alejar hasta la parcela entera. Las esquinas
del rombo pueden quedar un poco fuera de la pantalla, como en Clash. **Al entrar** la cámara ya está bastante cerca (62 % de la
distancia máxima), para ver los detalles sin tener que acercarse. **Los edificios llenan su huella**: se dibujaban ocupando
un 60-70 % de sus casillas y ahora se agrandan (también en altura) hasta ocupar casi toda (`Arquitecto.Ampliar`): los
corrientes hasta 1,45 veces, los emblemáticos lo que haga falta, y **el centro, además, es un 35 % más alto** que su dibujo
(`Arquitecto.Alzar`) para imponerse a las torres.
**Edificios emblemáticos más grandes** (ocupan más casillas): el **centro de la ciudad 8×8** (tiene que imponer aun con el
zoom alejado), la capitanía 6×6, el astillero 5×5 y la guarida, la biblioteca, la academia, el taller de alquimia, el
arsenal, el faro y la defensa propia de cada civilización 4×4. Las partidas guardadas se adaptan solas al cargarlas: los
edificios que ahora se pisan se corren un poco o van al hueco libre más cercano (`Base.ReubicarSolapados`).
Las tropas miden un 28 % más que al principio, los barcos un 12 % más y **los héroes**, además, un 35 % más que las tropas
(`ModeloTropa.EscalaHeroe`), para que se distingan en la batalla. De cerca se llega a 8,5 casillas de distancia (un
edificio llena media pantalla, los héroes se ven con detalle) y la cámara baja de 52° a 34° para verlos de frente. Se usan
antialiasing ×4, filtrado anisótropo y sombras de resolución muy alta para que los detalles no se pierdan de cerca.
Alrededor de la parcela hay menos matas, flores y piedras, pero más grandes: cientos de motas diminutas ensuciaban la vista.
Las tropas se ven un 30 % más grandes que antes (los barcos, algo menos). En Nekhar las pirámides
están junto a la parcela, donde el encuadre normal las ve enteras; el horizonte del desierto son dunas bajas.

Letras: **Cinzel** para títulos y botones; el texto corrido sigue en la letra de Unity para que se lea bien.
**Alegreya Sans** queda incluida por si se quiere probar en los textos. Ambas de Google Fonts con
licencia SIL Open Font License; las licencias están junto a las fuentes en `Assets/Resources/Fuentes/`.
