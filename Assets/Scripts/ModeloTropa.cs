using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Figuras provisionales de las tropas, con los colores de su civilización.
    /// La figura mira hacia +z. Mide alrededor de 0,8 de alto (una casilla mide 1).
    /// </summary>
    public static class ModeloTropa
    {
        static readonly Color Hierro = new Color(0.55f, 0.57f, 0.6f);
        static readonly Color Madera = new Color(0.45f, 0.3f, 0.17f);
        static readonly Color Oro = new Color(0.95f, 0.76f, 0.2f);
        static readonly Color Caballo = new Color(0.38f, 0.26f, 0.17f);
        public const float Escala = 2.5f;
        /// <summary>Los héroes, además, son bastante más grandes que las tropas: se tienen que distinguir en la batalla.</summary>
        public const float EscalaHeroe = 1.35f;

        /// <summary>Escala total de la figura de una tropa (la que usa la batalla para poner las barras de vida encima).</summary>
        public static float EscalaDe(TipoTropa t) => t.tamano * (t.forma == "barco" ? EscalaBarco : Escala) * (t.heroe && t.forma != "barco" ? EscalaHeroe : 1f)
                                                     * EscalaMitica(t);
        /// <summary>Los barcos: bastante más grandes que una tropa (una trirreme tiene que imponer junto a los soldados).</summary>
        public const float EscalaBarco = 2.5f;

        /// <summary>Las formas de las criaturas míticas.</summary>
        static readonly HashSet<string> FormasMiticas = new HashSet<string>
        { "grifo", "minotauro", "gigante", "bestia", "alado", "centauro", "sirena", "serpiente", "kraken", "cocodrilo", "caballo", "insecto" };
        /// <summary>
        /// Las criaturas míticas son más grandes que las tropas, pero menos que los héroes (que miden 1,7–2 veces una tropa):
        /// por defecto ×1,3 sobre su tamaño. Los gigantes, algo más. Las de baja estatura (duendes, enanos…) irían en
        /// <see cref="Pequenas"/> y conservan su tamaño.
        /// </summary>
        static readonly Dictionary<string, float> MiticaPropia = new Dictionary<string, float>
        { { "troll", 1.6f }, { "minotauro", 1.45f }, { "ciclope", 1.3f }, { "jotunn", 1.3f } };
        static readonly HashSet<string> Pequenas = new HashSet<string>();
        public static float EscalaMitica(TipoTropa t)
        {
            if (t == null || t.heroe || !FormasMiticas.Contains(t.forma ?? "") || Pequenas.Contains(t.id)) return 1f;
            return MiticaPropia.TryGetValue(t.id, out var k) ? k : 1.3f;
        }

        public static GameObject Crear(TipoTropa t, Civilizacion civ, Transform padre)
        {
            var raiz = new GameObject(t.nombre);
            raiz.transform.SetParent(padre, false);
            var cuerpo = new GameObject("Cuerpo").transform;
            cuerpo.SetParent(raiz.transform, false);
            Color ropa = !string.IsNullOrEmpty(t.colorPropio) ? Visual.Hex(t.colorPropio) : civ.Tropa;
            Color detalle = civ.Tropa2;
            Color piel = civ.Piel;

            // los héroes con modelo propio (Aria, Nyssa), la caballería y el elefante con su montura, las tropas modeladas por
            // código (con el mismo esqueleto) y las
            // criaturas modeladas en Blender (el grifo)
            bool modelado = (t.heroe ? (t.forma == "barco" && ModeloBarco.Crear(t, cuerpo)) || (t.forma == "jinete" && ModeloMontura.Crear(t, cuerpo)) || ModeloHeroe.Crear(t, cuerpo) : ModeloMontura.Crear(t, cuerpo) || ModeloHeroe.CrearTropa(t, cuerpo)) || ModeloCriatura.Crear(t, cuerpo)
                            || ModeloBarco.Crear(t, cuerpo);

            if (!modelado)
            switch (t.forma)
            {
                case "jinete":
                    CaballoYJinete(cuerpo, t, ropa, detalle, piel);
                    break;
                case "bestia":
                    Wulfen(cuerpo, ropa);
                    break;
                case "gigante":
                    if (t.arma == "ciclope") Ciclope(cuerpo, piel, detalle);
                    else if (t.arma == "jotunn") Jotunn(cuerpo);
                    else Troll(cuerpo, ropa);
                    break;
                case "grifo":
                    Grifo(cuerpo, t, ropa, piel);
                    break;
                case "minotauro":
                    Minotauro(cuerpo, detalle);
                    break;
                case "alado":
                    Alado(cuerpo, t, ropa, detalle, piel);
                    break;
                case "centauro":
                    Centauro(cuerpo, t, ropa, detalle, piel);
                    break;
                case "carro":
                    Carro(cuerpo, t, civ, ropa, detalle, piel);
                    break;
                case "elefante":
                    Elefante(cuerpo, civ, ropa, detalle);
                    break;
                case "insecto":
                    Insecto(cuerpo, t, ropa);
                    break;
                case "barco":
                    Barco(cuerpo, t, civ);
                    break;
                case "sirena":
                    Sirena(cuerpo, ropa, piel);
                    break;
                case "serpiente":
                    Serpiente(cuerpo, ropa);
                    break;
                case "kraken":
                    Kraken(cuerpo, ropa);
                    break;
                case "cocodrilo":
                    Cocodrilo(cuerpo, ropa);
                    break;
                case "caballo":
                    CaballoDeAgua(cuerpo, ropa);
                    break;
                case "sacerdote":
                    Sacerdote(cuerpo, t, civ, ropa, detalle, piel);
                    break;
                case "ariete":
                    Ariete(cuerpo, civ);
                    break;
                default:
                    Infante(cuerpo, t, Vector3.zero, ropa, detalle, piel);
                    break;
            }
            if (t.heroe && t.forma != "barco")
            {
                // aro dorado a los pies para distinguir al héroe
                Visual.Primitiva(PrimitiveType.Cylinder, cuerpo, new Vector3(0, 0.01f, 0), new Vector3(0.6f, 0.008f, 0.6f), new Color(0.8f, 0.62f, 0.15f), null, 0.5f, Oro * 0.15f);
            }
            // algo más grandes que «a escala» para que se lean bien entre los edificios
            raiz.transform.localScale = Vector3.one * EscalaDe(t);
            return raiz;
        }

        static void Infante(Transform p, TipoTropa t, Vector3 o, Color ropa, Color detalle, Color piel)
        {
            // piernas
            Visual.Cubo(p, o + new Vector3(-0.07f, 0.13f, 0), new Vector3(0.09f, 0.26f, 0.1f), Visual.Variar(ropa, -0.08f));
            Visual.Cubo(p, o + new Vector3(0.07f, 0.13f, 0), new Vector3(0.09f, 0.26f, 0.1f), Visual.Variar(ropa, -0.08f));
            // torso
            Visual.Primitiva(PrimitiveType.Capsule, p, o + new Vector3(0, 0.4f, 0), new Vector3(0.28f, 0.2f, 0.2f), ropa);
            Visual.Cubo(p, o + new Vector3(0, 0.3f, 0), new Vector3(0.3f, 0.05f, 0.22f), detalle);
            // cabeza
            Visual.Esfera(p, o + new Vector3(0, 0.67f, 0), 0.19f, piel);
            if (t.casco)
            {
                Visual.Primitiva(PrimitiveType.Sphere, p, o + new Vector3(0, 0.71f, -0.01f), new Vector3(0.21f, 0.15f, 0.21f), detalle, null, 0.5f);
                Visual.Cubo(p, o + new Vector3(0, 0.82f, 0), new Vector3(0.04f, 0.08f, 0.2f), new Color(0.65f, 0.12f, 0.1f));
            }
            else if (!string.IsNullOrEmpty(t.pelo))
            {
                var pelo = Visual.Hex(t.pelo);
                Visual.Primitiva(PrimitiveType.Sphere, p, o + new Vector3(0, 0.7f, -0.03f), new Vector3(0.21f, 0.17f, 0.21f), pelo);
                Visual.Primitiva(PrimitiveType.Capsule, p, o + new Vector3(0, 0.52f, -0.1f), new Vector3(0.16f, 0.16f, 0.08f), pelo);
            }
            Arma(p, t.arma, o, detalle);
            if (t.escudo)
            {
                var esc = Visual.Primitiva(PrimitiveType.Cylinder, p, o + new Vector3(-0.19f, 0.4f, 0.04f), new Vector3(0.3f, 0.02f, 0.3f), detalle,
                                           Quaternion.Euler(0, 0, 90));
                esc.name = "Escudo";
                Visual.Esfera(p, o + new Vector3(-0.215f, 0.4f, 0.04f), 0.07f, Hierro, 0.6f);
            }
        }

        static void Arma(Transform p, string arma, Vector3 o, Color detalle)
        {
            Transform mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = o + new Vector3(0.2f, 0.4f, 0.05f);
            switch (arma)
            {
                case "lanza":
                case "jabalina":
                    float largo = arma == "lanza" ? 1.0f : 0.7f;
                    Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.1f, 0.1f), new Vector3(0.03f, largo * 0.5f, 0.03f), Madera, Quaternion.Euler(20, 0, 0));
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.1f + largo * 0.47f, 0.1f + largo * 0.17f), new Vector3(0.05f, 0.12f, 0.02f), Hierro, Quaternion.Euler(20, 0, 0));
                    break;
                case "arco":
                case "arcoLargo":
                    float h = arma == "arcoLargo" ? 0.75f : 0.55f;
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.05f, 0.08f), new Vector3(0.03f, h, 0.03f), Madera);
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.05f, 0.04f), new Vector3(0.01f, h * 0.95f, 0.01f), new Color(0.9f, 0.88f, 0.8f));
                    break;
                case "hacha":
                    Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.12f, 0), new Vector3(0.035f, 0.22f, 0.035f), Madera);
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.3f, 0.07f), new Vector3(0.03f, 0.14f, 0.14f), Hierro);
                    break;
                case "baston":
                case "vara":
                    Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.1f, 0), new Vector3(0.035f, 0.42f, 0.035f), Madera);
                    break;
                case "pico":
                    Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.12f, 0), new Vector3(0.035f, 0.22f, 0.035f), Madera);
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.32f, 0), new Vector3(0.03f, 0.04f, 0.3f), Hierro, Quaternion.Euler(-10, 0, 0));
                    break;
                case "fuego":
                    Visual.Esfera(mano, new Vector3(0, 0.1f, 0.08f), 0.16f, new Color(1f, 0.55f, 0.1f), 0.2f, new Color(1f, 0.45f, 0.05f) * 1.8f);
                    break;
                default: // espada
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.0f, 0.18f), new Vector3(0.04f, 0.03f, 0.34f), Hierro, null, 0.6f);
                    Visual.Primitiva(PrimitiveType.Cube, mano, new Vector3(0, 0.0f, 0.0f), new Vector3(0.12f, 0.03f, 0.03f), detalle);
                    break;
            }
        }

        static void CaballoYJinete(Transform p, TipoTropa t, Color ropa, Color detalle, Color piel)
        {
            Color pelaje = t.casco ? Visual.Variar(Caballo, -0.12f) : Caballo;
            Visual.Cubo(p, new Vector3(0, 0.42f, 0), new Vector3(0.28f, 0.26f, 0.62f), pelaje);
            for (int i = 0; i < 4; i++)
                Visual.Cubo(p, new Vector3(i % 2 == 0 ? -0.1f : 0.1f, 0.15f, i < 2 ? -0.22f : 0.22f), new Vector3(0.07f, 0.32f, 0.07f), Visual.Variar(pelaje, -0.08f));
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.62f, 0.36f), new Vector3(0.14f, 0.3f, 0.14f), pelaje, Quaternion.Euler(30, 0, 0));
            Visual.Cubo(p, new Vector3(0, 0.74f, 0.47f), new Vector3(0.13f, 0.12f, 0.24f), pelaje);
            Visual.Cubo(p, new Vector3(0, 0.6f, -0.33f), new Vector3(0.05f, 0.28f, 0.05f), Visual.Variar(pelaje, -0.15f));
            if (t.casco) // caballo acorazado (catafracto)
                Visual.Cubo(p, new Vector3(0, 0.44f, 0), new Vector3(0.31f, 0.2f, 0.58f), detalle);
            else
                Visual.Cubo(p, new Vector3(0, 0.56f, -0.02f), new Vector3(0.3f, 0.04f, 0.3f), detalle);
            // jinete sentado
            var o = new Vector3(0, 0.36f, -0.02f);
            Visual.Primitiva(PrimitiveType.Capsule, p, o + new Vector3(0, 0.4f, 0), new Vector3(0.26f, 0.18f, 0.2f), ropa);
            Visual.Esfera(p, o + new Vector3(0, 0.64f, 0), 0.18f, piel);
            if (t.casco) Visual.Primitiva(PrimitiveType.Sphere, p, o + new Vector3(0, 0.68f, -0.01f), new Vector3(0.2f, 0.15f, 0.2f), detalle, null, 0.5f);
            Arma(p, t.arma, o, detalle);
        }

        static void Wulfen(Transform p, Color pelaje)
        {
            Visual.Cubo(p, new Vector3(-0.08f, 0.15f, 0), new Vector3(0.1f, 0.3f, 0.12f), Visual.Variar(pelaje, -0.08f));
            Visual.Cubo(p, new Vector3(0.08f, 0.15f, 0), new Vector3(0.1f, 0.3f, 0.12f), Visual.Variar(pelaje, -0.08f));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.45f, 0.06f), new Vector3(0.34f, 0.24f, 0.26f), pelaje, Quaternion.Euler(25, 0, 0));
            Visual.Esfera(p, new Vector3(0, 0.66f, 0.2f), 0.24f, pelaje);
            Visual.Cubo(p, new Vector3(0, 0.62f, 0.36f), new Vector3(0.11f, 0.1f, 0.18f), Visual.Variar(pelaje, -0.1f));
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(-0.07f, 0.8f, 0.17f), new Vector3(0.05f, 0.12f, 0.04f), pelaje, Quaternion.Euler(0, 0, 15));
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0.07f, 0.8f, 0.17f), new Vector3(0.05f, 0.12f, 0.04f), pelaje, Quaternion.Euler(0, 0, -15));
            Visual.Esfera(p, new Vector3(-0.06f, 0.7f, 0.31f), 0.04f, new Color(1f, 0.8f, 0.2f), 0.2f, new Color(1f, 0.7f, 0.1f));
            Visual.Esfera(p, new Vector3(0.06f, 0.7f, 0.31f), 0.04f, new Color(1f, 0.8f, 0.2f), 0.2f, new Color(1f, 0.7f, 0.1f));
            var brazo = new Transform[2];
            for (int s = 0; s < 2; s++)
                brazo[s] = Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(s == 0 ? -0.2f : 0.2f, 0.42f, 0.15f), new Vector3(0.08f, 0.3f, 0.08f), pelaje, Quaternion.Euler(-40, 0, 0)).transform;
            brazo[1].name = "Arma";
        }

        static void Troll(Transform p, Color piel)
        {
            Visual.Cubo(p, new Vector3(-0.2f, 0.3f, 0), new Vector3(0.24f, 0.6f, 0.26f), Visual.Variar(piel, -0.1f));
            Visual.Cubo(p, new Vector3(0.2f, 0.3f, 0), new Vector3(0.24f, 0.6f, 0.26f), Visual.Variar(piel, -0.1f));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 1.0f, 0.05f), new Vector3(0.85f, 0.55f, 0.6f), piel, Quaternion.Euler(15, 0, 0));
            Visual.Cubo(p, new Vector3(0, 0.66f, 0), new Vector3(0.7f, 0.25f, 0.5f), new Color(0.35f, 0.26f, 0.16f));
            Visual.Esfera(p, new Vector3(0, 1.5f, 0.25f), 0.38f, piel);
            Visual.Cubo(p, new Vector3(0, 1.45f, 0.43f), new Vector3(0.12f, 0.16f, 0.1f), Visual.Variar(piel, -0.1f));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(-0.5f, 0.95f, 0.1f), new Vector3(0.2f, 0.4f, 0.2f), piel);
            var mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = new Vector3(0.5f, 0.9f, 0.1f);
            Visual.Primitiva(PrimitiveType.Capsule, mano, Vector3.zero, new Vector3(0.2f, 0.4f, 0.2f), piel);
            Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, -0.1f, 0.4f), new Vector3(0.12f, 0.45f, 0.12f), Madera, Quaternion.Euler(80, 0, 0));
            Visual.Primitiva(PrimitiveType.Sphere, mano, new Vector3(0, -0.02f, 0.82f), new Vector3(0.28f, 0.28f, 0.34f), Madera);
        }

        static void Sacerdote(Transform p, TipoTropa t, Civilizacion civ, Color ropa, Color detalle, Color piel)
        {
            Color tunica = t.cura > 0 ? (civ.estilo == "celta" ? new Color(0.88f, 0.88f, 0.82f) : new Color(0.95f, 0.93f, 0.85f)) : ropa;
            Visual.Cono(p, Vector3.zero, 0.42f, 0.62f, tunica, 10);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.45f, 0), new Vector3(0.24f, 0.16f, 0.2f), tunica);
            Visual.Esfera(p, new Vector3(0, 0.66f, 0), 0.18f, piel);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, 0.7f, -0.03f), new Vector3(0.22f, 0.2f, 0.22f), Visual.Variar(tunica, -0.12f));
            Visual.Cubo(p, new Vector3(0, 0.35f, 0.1f), new Vector3(0.2f, 0.04f, 0.04f), detalle);
            var mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = new Vector3(0.2f, 0.35f, 0.05f);
            Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.15f, 0), new Vector3(0.035f, 0.42f, 0.035f), Madera);
            Color brillo = t.cura > 0 ? new Color(0.4f, 1f, 0.6f) : new Color(1f, 0.5f, 0.1f);
            Visual.Esfera(mano, new Vector3(0, 0.6f, 0), 0.13f, brillo, 0.2f, brillo * 1.8f);
        }

        // ───────────── criaturas ─────────────

        static void Ala(Transform p, Vector3 pos, float lado, Color c, float largo = 0.6f)
        {
            var ala = Visual.Primitiva(PrimitiveType.Cube, p, pos + new Vector3(lado * largo * 0.45f, 0.05f, 0), new Vector3(largo, 0.03f, 0.34f), c,
                                       Quaternion.Euler(0, lado * -12, lado * 20));
            ala.name = "Ala";
            Visual.Primitiva(PrimitiveType.Cube, p, pos + new Vector3(lado * largo * 0.75f, 0.12f, -0.08f), new Vector3(largo * 0.5f, 0.025f, 0.24f), Visual.Variar(c, 0.08f),
                             Quaternion.Euler(0, lado * -25, lado * 30));
        }

        static void Cuadrupedo(Transform p, Color c, float alto, float largo, float ancho)
        {
            Visual.Cubo(p, new Vector3(0, alto, 0), new Vector3(ancho, ancho * 0.9f, largo), c);
            for (int i = 0; i < 4; i++)
                Visual.Cubo(p, new Vector3(i % 2 == 0 ? -ancho * 0.35f : ancho * 0.35f, alto * 0.45f, i < 2 ? -largo * 0.36f : largo * 0.36f),
                            new Vector3(ancho * 0.25f, alto * 0.95f, ancho * 0.25f), Visual.Variar(c, -0.08f));
        }

        static void Grifo(Transform p, TipoTropa t, Color pelaje, Color piel)
        {
            Cuadrupedo(p, pelaje, 0.38f, 0.6f, 0.3f);
            Color alas = t.arma == "humano" ? new Color(0.85f, 0.72f, 0.4f) : Visual.Variar(pelaje, 0.12f);
            Ala(p, new Vector3(-0.12f, 0.5f, 0.05f), -1, alas);
            Ala(p, new Vector3(0.12f, 0.5f, 0.05f), 1, alas);
            if (t.arma == "humano") // esfinge: cabeza humana con tocado
            {
                Visual.Esfera(p, new Vector3(0, 0.66f, 0.34f), 0.24f, piel);
                Visual.Pilono(p, new Vector3(0, 0.62f, 0.3f), new Vector3(0.34f, 0.3f, 0.18f), new Color(0.2f, 0.35f, 0.7f));
                Visual.Cubo(p, new Vector3(0, 0.82f, 0.32f), new Vector3(0.26f, 0.06f, 0.24f), Oro);
            }
            else if (t.arma == "cola") // mantícora: melena y cola de escorpión
            {
                Visual.Esfera(p, new Vector3(0, 0.6f, 0.34f), 0.34f, Visual.Variar(pelaje, -0.2f));
                Visual.Esfera(p, new Vector3(0, 0.6f, 0.42f), 0.22f, piel);
                var cola = new GameObject("Arma").transform;
                cola.SetParent(p, false);
                cola.localPosition = new Vector3(0, 0.5f, -0.3f);
                for (int i = 0; i < 4; i++)
                    Visual.Esfera(cola, new Vector3(0, i * 0.1f, -0.06f * i + (i > 2 ? 0.08f : 0)), 0.1f - i * 0.012f, Visual.Variar(pelaje, -0.1f));
                Visual.Cono(cola, new Vector3(0, 0.42f, 0.06f), 0.08f, 0.14f, new Color(0.25f, 0.2f, 0.15f));
                return;
            }
            else // grifo: cabeza de águila
            {
                Visual.Esfera(p, new Vector3(0, 0.62f, 0.34f), 0.22f, new Color(0.93f, 0.9f, 0.82f));
                Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.6f, 0.47f), new Vector3(0.06f, 0.06f, 0.12f), Oro, Quaternion.Euler(25, 0, 0));
            }
            var garra = new GameObject("Arma").transform;
            garra.SetParent(p, false);
            garra.localPosition = new Vector3(0, 0.3f, 0.3f);
            Visual.Cubo(garra, Vector3.zero, new Vector3(0.08f, 0.08f, 0.08f), Visual.Variar(pelaje, -0.2f));
        }

        static void Minotauro(Transform p, Color detalle)
        {
            Color piel = new Color(0.42f, 0.27f, 0.17f);
            Visual.Cubo(p, new Vector3(-0.1f, 0.18f, 0), new Vector3(0.13f, 0.36f, 0.14f), Visual.Variar(piel, -0.1f));
            Visual.Cubo(p, new Vector3(0.1f, 0.18f, 0), new Vector3(0.13f, 0.36f, 0.14f), Visual.Variar(piel, -0.1f));
            Visual.Cubo(p, new Vector3(0, 0.4f, 0), new Vector3(0.34f, 0.1f, 0.24f), detalle);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.64f, 0), new Vector3(0.46f, 0.3f, 0.3f), piel);
            Visual.Esfera(p, new Vector3(0, 0.95f, 0.06f), 0.28f, piel);
            Visual.Cubo(p, new Vector3(0, 0.9f, 0.2f), new Vector3(0.14f, 0.12f, 0.12f), Visual.Variar(piel, 0.08f));
            for (int s = -1; s <= 1; s += 2)
            {
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(s * 0.2f, 1.06f, 0.04f), new Vector3(0.05f, 0.11f, 0.05f), new Color(0.9f, 0.85f, 0.7f), Quaternion.Euler(0, 0, s * -60));
                Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(s * -0.29f, 0.6f, 0.05f), new Vector3(0.13f, 0.24f, 0.13f), piel);
            }
            var mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = new Vector3(0.3f, 0.55f, 0.1f);
            Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.2f, 0), new Vector3(0.04f, 0.32f, 0.04f), Madera);
            Visual.Cubo(mano, new Vector3(-0.1f, 0.48f, 0), new Vector3(0.18f, 0.16f, 0.03f), Hierro);
            Visual.Cubo(mano, new Vector3(0.1f, 0.48f, 0), new Vector3(0.18f, 0.16f, 0.03f), Hierro);
        }

        static void Ciclope(Transform p, Color piel, Color detalle)
        {
            piel = new Color(0.78f, 0.62f, 0.48f);
            Visual.Cubo(p, new Vector3(-0.18f, 0.3f, 0), new Vector3(0.22f, 0.6f, 0.24f), Visual.Variar(piel, -0.1f));
            Visual.Cubo(p, new Vector3(0.18f, 0.3f, 0), new Vector3(0.22f, 0.6f, 0.24f), Visual.Variar(piel, -0.1f));
            Visual.Cubo(p, new Vector3(0, 0.66f, 0), new Vector3(0.62f, 0.22f, 0.44f), detalle);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 1.0f, 0), new Vector3(0.72f, 0.48f, 0.5f), piel);
            Visual.Esfera(p, new Vector3(0, 1.46f, 0.1f), 0.36f, piel);
            Visual.Esfera(p, new Vector3(0, 1.5f, 0.26f), 0.14f, Color.white);
            Visual.Esfera(p, new Vector3(0, 1.5f, 0.32f), 0.07f, new Color(0.15f, 0.25f, 0.5f));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(-0.45f, 0.95f, 0.05f), new Vector3(0.18f, 0.36f, 0.18f), piel);
            var mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = new Vector3(0.45f, 0.95f, 0.05f);
            Visual.Primitiva(PrimitiveType.Capsule, mano, Vector3.zero, new Vector3(0.18f, 0.36f, 0.18f), piel);
            Visual.Esfera(mano, new Vector3(0, 0.38f, 0.1f), 0.34f, new Color(0.5f, 0.48f, 0.45f)); // la roca que lanza
        }

        static void Jotunn(Transform p)
        {
            Color hielo = new Color(0.62f, 0.75f, 0.88f);
            Troll(p, hielo);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, 1.62f, 0.15f), new Vector3(0.5f, 0.2f, 0.45f), new Color(0.92f, 0.95f, 1f)); // escarcha
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 1.25f, 0.42f), new Vector3(0.3f, 0.3f, 0.12f), new Color(0.9f, 0.92f, 0.95f)); // barba
        }

        static void Alado(Transform p, TipoTropa t, Color ropa, Color detalle, Color piel)
        {
            if (t.arma == "fuego") // ifrit: cuerpo de llama sin piernas
            {
                Color fuego = new Color(0.95f, 0.4f, 0.08f);
                Visual.Cono(p, new Vector3(0, 0.05f, 0), 0.3f, 0.4f, new Color(1f, 0.7f, 0.15f), 8);
                Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.45f, 0), new Vector3(0.32f, 0.24f, 0.24f), fuego, null, 0.2f, fuego * 1.2f);
                Visual.Esfera(p, new Vector3(0, 0.72f, 0), 0.2f, new Color(0.7f, 0.18f, 0.05f), 0.2f, fuego * 0.6f);
                Visual.Cono(p, new Vector3(0, 0.8f, -0.02f), 0.16f, 0.24f, new Color(1f, 0.8f, 0.2f), 8);
                var mano = new GameObject("Arma").transform;
                mano.SetParent(p, false);
                mano.localPosition = new Vector3(0.22f, 0.45f, 0.08f);
                Visual.Esfera(mano, Vector3.zero, 0.15f, new Color(1f, 0.75f, 0.2f), 0.2f, new Color(1f, 0.6f, 0.1f) * 2f);
                return;
            }
            Infante(p, t, Vector3.zero, ropa, detalle, piel);
            Ala(p, new Vector3(-0.1f, 0.48f, -0.1f), -1, new Color(0.95f, 0.95f, 0.92f), 0.5f);
            Ala(p, new Vector3(0.1f, 0.48f, -0.1f), 1, new Color(0.95f, 0.95f, 0.92f), 0.5f);
        }

        static void Centauro(Transform p, TipoTropa t, Color ropa, Color detalle, Color piel)
        {
            Cuadrupedo(p, Caballo, 0.4f, 0.56f, 0.26f);
            Visual.Cubo(p, new Vector3(0, 0.5f, -0.3f), new Vector3(0.05f, 0.24f, 0.05f), Visual.Variar(Caballo, -0.15f));
            var o = new Vector3(0, 0.26f, 0.22f);
            Visual.Primitiva(PrimitiveType.Capsule, p, o + new Vector3(0, 0.42f, 0), new Vector3(0.26f, 0.22f, 0.2f), piel);
            Visual.Cubo(p, o + new Vector3(0, 0.36f, 0), new Vector3(0.27f, 0.08f, 0.21f), ropa);
            Visual.Esfera(p, o + new Vector3(0, 0.68f, 0), 0.18f, piel);
            Visual.Primitiva(PrimitiveType.Sphere, p, o + new Vector3(0, 0.72f, -0.03f), new Vector3(0.2f, 0.16f, 0.2f), new Color(0.3f, 0.2f, 0.1f));
            Arma(p, t.arma, o, detalle);
        }

        static void Carro(Transform p, TipoTropa t, Civilizacion civ, Color ropa, Color detalle, Color piel)
        {
            // dos caballos delante y la caja con ruedas detrás
            for (int s = -1; s <= 1; s += 2)
            {
                var c = new GameObject("Caballo").transform;
                c.SetParent(p, false);
                c.localPosition = new Vector3(s * 0.15f, 0, 0.35f);
                c.localScale = Vector3.one * 0.75f;
                Cuadrupedo(c, Caballo, 0.4f, 0.5f, 0.2f);
                Visual.Primitiva(PrimitiveType.Cube, c, new Vector3(0, 0.55f, 0.28f), new Vector3(0.1f, 0.24f, 0.1f), Caballo, Quaternion.Euler(30, 0, 0));
            }
            Visual.Cubo(p, new Vector3(0, 0.32f, -0.18f), new Vector3(0.44f, 0.22f, 0.34f), civ.Madera);
            Visual.Cubo(p, new Vector3(0, 0.44f, -0.03f), new Vector3(0.44f, 0.04f, 0.05f), detalle);
            for (int s = -1; s <= 1; s += 2)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(s * 0.26f, 0.18f, -0.2f), new Vector3(0.34f, 0.03f, 0.34f), Visual.Variar(Madera, -0.1f), Quaternion.Euler(0, 0, 90));
            var o = new Vector3(0, 0.3f, -0.18f);
            Visual.Primitiva(PrimitiveType.Capsule, p, o + new Vector3(0, 0.4f, 0), new Vector3(0.24f, 0.18f, 0.2f), ropa);
            Visual.Esfera(p, o + new Vector3(0, 0.62f, 0), 0.17f, piel);
            Arma(p, t.arma, o, detalle);
        }

        static void Elefante(Transform p, Civilizacion civ, Color ropa, Color detalle)
        {
            Color gris = new Color(0.52f, 0.5f, 0.5f);
            Cuadrupedo(p, gris, 0.55f, 0.8f, 0.55f);
            Visual.Esfera(p, new Vector3(0, 0.78f, 0.5f), 0.42f, gris);
            for (int s = -1; s <= 1; s += 2)
            {
                Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(s * 0.24f, 0.8f, 0.44f), new Vector3(0.2f, 0.3f, 0.04f), Visual.Variar(gris, -0.06f), Quaternion.Euler(0, s * 30, 0));
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(s * 0.1f, 0.56f, 0.72f), new Vector3(0.05f, 0.14f, 0.05f), new Color(0.95f, 0.92f, 0.82f), Quaternion.Euler(60, 0, 0));
            }
            var trompa = new GameObject("Arma").transform;
            trompa.SetParent(p, false);
            trompa.localPosition = new Vector3(0, 0.62f, 0.7f);
            Visual.Primitiva(PrimitiveType.Cylinder, trompa, new Vector3(0, -0.15f, 0.04f), new Vector3(0.1f, 0.2f, 0.1f), gris, Quaternion.Euler(15, 0, 0));
            // torre de guerra en el lomo
            Visual.Cubo(p, new Vector3(0, 0.88f, -0.05f), new Vector3(0.6f, 0.06f, 0.6f), detalle);
            Visual.Cubo(p, new Vector3(0, 1.02f, -0.05f), new Vector3(0.42f, 0.24f, 0.42f), civ.Madera);
            Visual.Esfera(p, new Vector3(0, 1.24f, -0.05f), 0.16f, civ.Piel);
            Visual.Cubo(p, new Vector3(0, 1.16f, -0.05f), new Vector3(0.18f, 0.08f, 0.14f), ropa);
        }

        static void Insecto(Transform p, TipoTropa t, Color color)
        {
            bool escorpion = t.arma == "escorpion";
            Color c = escorpion ? new Color(0.35f, 0.24f, 0.12f) : color;
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, 0.22f, 0), new Vector3(0.42f, 0.24f, 0.56f), c, null, 0.6f);
            Visual.Esfera(p, new Vector3(0, 0.2f, 0.3f), 0.18f, Visual.Variar(c, -0.1f), 0.5f);
            for (int s = -1; s <= 1; s += 2)
                for (int i = 0; i < 3; i++)
                    Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(s * 0.26f, 0.1f, -0.15f + i * 0.15f), new Vector3(0.18f, 0.03f, 0.03f), Visual.Variar(c, -0.15f), Quaternion.Euler(0, 0, s * -25));
            var arma = new GameObject("Arma").transform;
            arma.SetParent(p, false);
            if (escorpion)
            {
                for (int s = -1; s <= 1; s += 2)
                    Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(s * 0.14f, 0.2f, 0.46f), new Vector3(0.08f, 0.06f, 0.2f), Visual.Variar(c, -0.1f), Quaternion.Euler(0, s * 20, 0));
                arma.localPosition = new Vector3(0, 0.25f, -0.28f);
                for (int i = 0; i < 4; i++) Visual.Esfera(arma, new Vector3(0, i * 0.11f, -0.04f * i + (i > 2 ? 0.12f : 0)), 0.11f - i * 0.012f, c, 0.5f);
                Visual.Cono(arma, new Vector3(0, 0.44f, 0.1f), 0.08f, 0.14f, new Color(0.9f, 0.3f, 0.15f));
            }
            else
            {
                // escarabajo sagrado: caparazón brillante con línea dorada
                arma.localPosition = new Vector3(0, 0.22f, 0.4f);
                Visual.Cubo(p, new Vector3(0, 0.35f, 0), new Vector3(0.02f, 0.03f, 0.5f), Oro);
                Visual.Primitiva(PrimitiveType.Cube, arma, Vector3.zero, new Vector3(0.12f, 0.04f, 0.12f), Visual.Variar(c, -0.2f));
            }
        }

        // ───────────── barcos y bestias marinas ─────────────

        static void Barco(Transform p, TipoTropa t, Civilizacion civ)
        {
            Color casco = civ.Madera;
            Color vela = civ.Vela;
            float largo, ancho, mastil;
            int remos;
            switch (t.arma)
            {
                case "lancha": largo = 0.9f; ancho = 0.32f; mastil = 0.6f; remos = 3; break;
                case "transporte": largo = 1.1f; ancho = 0.5f; mastil = 0.65f; remos = 2; break;
                case "insignia": largo = 1.35f; ancho = 0.5f; mastil = 1.0f; remos = 6; break;
                default: largo = 1.2f; ancho = 0.4f; mastil = 0.85f; remos = 5; break; // galera
            }
            // casco: cuerpo, proa en cuña y popa alzada
            Visual.Cubo(p, new Vector3(0, 0.12f, 0), new Vector3(ancho, 0.2f, largo * 0.8f), casco);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.15f, largo * 0.42f), new Vector3(ancho * 0.7f, 0.2f, ancho * 0.7f), casco, Quaternion.Euler(0, 45, 0));
            Visual.Cubo(p, new Vector3(0, 0.26f, -largo * 0.38f), new Vector3(ancho * 0.9f, 0.1f, largo * 0.16f), Visual.Variar(casco, 0.08f));
            Visual.Cubo(p, new Vector3(0, 0.22f, 0), new Vector3(ancho * 1.02f, 0.04f, largo * 0.8f), civ.Acento); // franja
            Visual.Cubo(p, new Vector3(0, 0.23f, 0), new Vector3(ancho * 0.8f, 0.02f, largo * 0.7f), Visual.Variar(casco, 0.18f)); // cubierta
            // mascarón según la civilización
            Color mascaron = civ.estilo == "nordico" ? Visual.Variar(casco, -0.1f) : Oro;
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.36f, largo * 0.58f), new Vector3(0.05f, 0.24f, 0.06f), mascaron, Quaternion.Euler(-30, 0, 0));
            if (civ.estilo == "nordico") Visual.Esfera(p, new Vector3(0, 0.48f, largo * 0.64f), 0.1f, mascaron);
            // remos
            for (int s = -1; s <= 1; s += 2)
                for (int i = 0; i < remos; i++)
                    Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(s * (ancho * 0.5f + 0.1f), 0.08f, -largo * 0.3f + i * (largo * 0.6f / Mathf.Max(1, remos - 1))),
                                     new Vector3(0.24f, 0.02f, 0.03f), Madera, Quaternion.Euler(0, 0, s * 25));
            // escudos en la borda (nórdicos y transportes)
            if (civ.estilo == "nordico" || t.arma == "transporte")
                for (int s = -1; s <= 1; s += 2)
                    for (int i = 0; i < 4; i++)
                        Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(s * ancho * 0.52f, 0.26f, -largo * 0.25f + i * largo * 0.17f), new Vector3(0.12f, 0.01f, 0.12f),
                                         i % 2 == 0 ? civ.Tropa : civ.Tropa2, Quaternion.Euler(0, 0, 90));
            // mástil y vela
            Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(0, 0.25f + mastil * 0.5f, 0.02f), new Vector3(0.04f, mastil * 0.5f, 0.04f), Madera);
            Visual.Cubo(p, new Vector3(0, 0.25f + mastil * 0.92f, 0.04f), new Vector3(ancho * 1.6f, 0.03f, 0.03f), Madera);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.25f + mastil * 0.62f, 0.06f), new Vector3(ancho * 1.5f, mastil * 0.6f, 0.02f), vela, Quaternion.Euler(-6, 0, 0));
            Visual.Cubo(p, new Vector3(0, 0.25f + mastil * 0.62f, 0.075f), new Vector3(ancho * 0.4f, mastil * 0.25f, 0.01f), civ.Acento); // emblema
            if (t.heroe) // banderola dorada del almirante
                Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0.1f, 0.3f + mastil, 0.02f), new Vector3(0.2f, 0.08f, 0.01f), Oro, null, 0.4f, Oro * 0.3f);
            if (t.dano > 0 && t.arma != "transporte")
            {
                // tripulantes que disparan desde cubierta
                var arma = new GameObject("Arma").transform;
                arma.SetParent(p, false);
                arma.localPosition = new Vector3(0, 0.32f, largo * 0.25f);
                Visual.Esfera(arma, Vector3.zero, 0.1f, civ.Piel);
                Visual.Cubo(arma, new Vector3(0, -0.06f, 0), new Vector3(0.12f, 0.1f, 0.1f), civ.Tropa);
            }
            if (t.id == "naveFuego" || t.arma == "galera" && civ.id == "zahar")
                Visual.Esfera(p, new Vector3(0, 0.36f, largo * 0.4f), 0.1f, new Color(1f, 0.5f, 0.1f), 0.2f, new Color(1f, 0.45f, 0.05f) * 1.8f);
        }

        static void Sirena(Transform p, Color escamas, Color piel)
        {
            Color cola = new Color(0.2f, 0.6f, 0.62f);
            for (int i = 0; i < 4; i++)
                Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, 0.08f + i * 0.02f, -0.3f + i * 0.1f), new Vector3(0.2f - i * 0.01f + i * 0.02f, 0.12f, 0.16f), Visual.Variar(cola, i * 0.04f), null, 0.6f);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.08f, -0.42f), new Vector3(0.3f, 0.02f, 0.12f), Visual.Variar(cola, -0.1f), null, 0.6f);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.36f, 0.06f), new Vector3(0.24f, 0.18f, 0.18f), piel);
            Visual.Esfera(p, new Vector3(0, 0.58f, 0.06f), 0.18f, piel);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.5f, -0.03f), new Vector3(0.2f, 0.2f, 0.1f), new Color(0.15f, 0.35f, 0.3f));
            var mano = new GameObject("Arma").transform;
            mano.SetParent(p, false);
            mano.localPosition = new Vector3(0.18f, 0.36f, 0.1f);
            Visual.Primitiva(PrimitiveType.Cylinder, mano, new Vector3(0, 0.15f, 0), new Vector3(0.03f, 0.3f, 0.03f), Oro);
            Visual.Cubo(mano, new Vector3(0, 0.46f, 0), new Vector3(0.14f, 0.04f, 0.02f), Oro);
        }

        static void Serpiente(Transform p, Color c)
        {
            if (c.r > 0.7f && c.g > 0.6f) c = new Color(0.2f, 0.42f, 0.36f); // sin color propio: verde mar
            for (int i = 0; i < 6; i++)
            {
                float z = -0.6f + i * 0.2f;
                float y = 0.12f + Mathf.Abs(Mathf.Sin(i * 1.1f)) * 0.18f;
                Visual.Esfera(p, new Vector3(Mathf.Sin(i * 0.9f) * 0.08f, y, z), 0.26f - i * 0.012f, Visual.Variar(c, (i % 2) * 0.06f), 0.5f);
            }
            var cabeza = new GameObject("Arma").transform;
            cabeza.SetParent(p, false);
            cabeza.localPosition = new Vector3(0, 0.62f, 0.5f);
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.45f, 0.48f), new Vector3(0.2f, 0.22f, 0.2f), c, null, 0.5f);
            Visual.Primitiva(PrimitiveType.Sphere, cabeza, Vector3.zero, new Vector3(0.3f, 0.22f, 0.38f), c, null, 0.5f);
            Visual.Esfera(cabeza, new Vector3(-0.09f, 0.06f, 0.12f), 0.06f, new Color(1f, 0.85f, 0.2f), 0.2f, new Color(1f, 0.7f, 0.1f));
            Visual.Esfera(cabeza, new Vector3(0.09f, 0.06f, 0.12f), 0.06f, new Color(1f, 0.85f, 0.2f), 0.2f, new Color(1f, 0.7f, 0.1f));
            for (int i = 0; i < 3; i++) Visual.Cono(p, new Vector3(0, 0.36f + i * 0.02f, -0.3f + i * 0.25f), 0.08f, 0.16f, Visual.Variar(c, -0.15f), 6);
        }

        static void Kraken(Transform p, Color c)
        {
            if (c.r > 0.7f && c.g > 0.6f) c = new Color(0.55f, 0.2f, 0.28f);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, 0.45f, -0.05f), new Vector3(0.6f, 0.75f, 0.6f), c, null, 0.4f);
            Visual.Esfera(p, new Vector3(-0.14f, 0.4f, 0.24f), 0.1f, new Color(1f, 0.9f, 0.3f), 0.2f, new Color(1f, 0.8f, 0.2f));
            Visual.Esfera(p, new Vector3(0.14f, 0.4f, 0.24f), 0.1f, new Color(1f, 0.9f, 0.3f), 0.2f, new Color(1f, 0.8f, 0.2f));
            for (int i = 0; i < 8; i++)
            {
                float a = i / 8f * Mathf.PI * 2;
                var d = new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a));
                var tent = Visual.Primitiva(PrimitiveType.Capsule, p, d * 0.38f + Vector3.up * 0.12f, new Vector3(0.09f, 0.3f, 0.09f), Visual.Variar(c, -0.06f), Quaternion.LookRotation(d) * Quaternion.Euler(70, 0, 0));
                if (i == 2) tent.name = "Arma";
            }
        }

        static void Cocodrilo(Transform p, Color c)
        {
            if (c.r > 0.7f && c.g > 0.6f) c = new Color(0.3f, 0.4f, 0.22f);
            Visual.Cubo(p, new Vector3(0, 0.13f, 0), new Vector3(0.36f, 0.18f, 0.7f), c);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.12f, -0.5f), new Vector3(0.2f, 0.12f, 0.4f), Visual.Variar(c, -0.05f), Quaternion.Euler(0, 8, 0));
            for (int i = 0; i < 4; i++)
                Visual.Cubo(p, new Vector3(i % 2 == 0 ? -0.22f : 0.22f, 0.06f, i < 2 ? -0.2f : 0.2f), new Vector3(0.1f, 0.1f, 0.1f), Visual.Variar(c, -0.1f));
            for (int i = 0; i < 5; i++) Visual.Cubo(p, new Vector3(0, 0.24f, -0.3f + i * 0.15f), new Vector3(0.06f, 0.04f, 0.06f), Visual.Variar(c, -0.15f));
            var boca = new GameObject("Arma").transform;
            boca.SetParent(p, false);
            boca.localPosition = new Vector3(0, 0.13f, 0.5f);
            Visual.Cubo(boca, Vector3.zero, new Vector3(0.24f, 0.08f, 0.34f), c);
            Visual.Cubo(boca, new Vector3(0, -0.05f, 0), new Vector3(0.22f, 0.03f, 0.32f), new Color(0.95f, 0.9f, 0.8f));
            Visual.Esfera(p, new Vector3(-0.08f, 0.24f, 0.32f), 0.06f, new Color(0.9f, 0.8f, 0.2f));
            Visual.Esfera(p, new Vector3(0.08f, 0.24f, 0.32f), 0.06f, new Color(0.9f, 0.8f, 0.2f));
        }

        static void CaballoDeAgua(Transform p, Color c)
        {
            if (c.r > 0.7f && c.g > 0.6f) c = new Color(0.22f, 0.38f, 0.42f);
            Cuadrupedo(p, c, 0.42f, 0.62f, 0.28f);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.64f, 0.36f), new Vector3(0.14f, 0.32f, 0.14f), c, Quaternion.Euler(30, 0, 0));
            var cabeza = new GameObject("Arma").transform;
            cabeza.SetParent(p, false);
            cabeza.localPosition = new Vector3(0, 0.76f, 0.47f);
            Visual.Cubo(cabeza, Vector3.zero, new Vector3(0.13f, 0.12f, 0.26f), c);
            // crin de algas y cola de agua
            Visual.Cubo(p, new Vector3(0, 0.76f, 0.3f), new Vector3(0.04f, 0.22f, 0.2f), new Color(0.15f, 0.45f, 0.3f));
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 0.5f, -0.38f), new Vector3(0.18f, 0.04f, 0.24f), new Color(0.35f, 0.7f, 0.8f), Quaternion.Euler(-30, 0, 0), 0.6f);
        }

        static void Ariete(Transform p, Civilizacion civ)
        {
            Visual.Cubo(p, new Vector3(0, 0.3f, 0), new Vector3(0.5f, 0.12f, 0.9f), Madera);
            for (int i = 0; i < 4; i++)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(i % 2 == 0 ? -0.28f : 0.28f, 0.16f, i < 2 ? -0.3f : 0.3f),
                                 new Vector3(0.28f, 0.03f, 0.28f), Visual.Variar(Madera, -0.1f), Quaternion.Euler(0, 0, 90));
            Visual.Tejado(p, new Vector3(0, 0.36f, 0), 0.6f, 1.0f, 0.4f, civ.Tropa);
            var tronco = new GameObject("Arma").transform;
            tronco.SetParent(p, false);
            tronco.localPosition = new Vector3(0, 0.45f, 0.1f);
            Visual.Primitiva(PrimitiveType.Cylinder, tronco, Vector3.zero, new Vector3(0.16f, 0.6f, 0.16f), new Color(0.5f, 0.35f, 0.2f), Quaternion.Euler(90, 0, 0));
            Visual.Primitiva(PrimitiveType.Sphere, tronco, new Vector3(0, 0, 0.6f), new Vector3(0.22f, 0.22f, 0.26f), new Color(0.7f, 0.5f, 0.2f), null, 0.6f);
        }
    }
}
