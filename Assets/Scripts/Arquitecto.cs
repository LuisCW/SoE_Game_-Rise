using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Construye la geometría de cada edificio con el estilo de su civilización.
    /// El origen local es el centro de la huella del edificio, a ras de suelo; una casilla mide 1.
    /// Estilos: imperial (Varenna), celta (Avalorn), nordico (Nordmark), persa (Zahar), nilotico (Nekhar).
    /// </summary>
    public class Arquitecto
    {
        readonly Civilizacion civ;
        readonly string estilo;
        Transform p;
        int nivel;
        readonly System.Random rng;

        Color Piedra, Piedra2, Techo, Madera, Acento, Estandarte, Camino;
        static readonly Color Oscuro = new Color(0.12f, 0.1f, 0.09f);
        static readonly Color Oro = new Color(0.95f, 0.76f, 0.2f);
        static readonly Color Hierro = new Color(0.42f, 0.44f, 0.47f);
        static readonly Color Fuego = new Color(1f, 0.55f, 0.15f);

        public Arquitecto(Civilizacion civ, int semilla = 1)
        {
            this.civ = civ;
            estilo = civ.estilo;
            rng = new System.Random(semilla);
            Piedra = civ.Piedra; Piedra2 = civ.Piedra2; Techo = civ.Techo; Madera = civ.Madera;
            Acento = civ.Acento; Estandarte = civ.Estandarte; Camino = civ.Camino;
        }

        float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);

        // ───────────────────────── entrada ─────────────────────────

        public GameObject Edificio(TipoEdificio t, int nivelEdificio, bool enObra, Transform padre)
        {
            var raiz = new GameObject(t.nombre);
            raiz.transform.SetParent(padre, false);
            p = raiz.transform;
            nivel = Mathf.Max(1, nivelEdificio);
            int tam = t.tamano;

            // los modelados en Blender traen su propio solar y ya llenan su huella (el centro imperial sigue en Centro(), con el Palacio)
            if (nivelEdificio > 0 && !t.EsMuro && (t.Forma != "centro" || estilo != "imperial") && ModeloEdificio.Crear(p, estilo, t, nivel) != null)
            {
                if (enObra) Andamio(tam);
                return raiz;
            }

            GameObject losa = null;
            if (!t.EsMuro)
                losa = Visual.Cubo(p, new Vector3(0, 0.03f, 0), new Vector3(tam - 0.12f, 0.06f, tam - 0.12f), Camino);

            if (nivelEdificio <= 0)
            {
                Cimientos(tam);
            }
            else
            {
                switch (t.Forma)
                {
                    case "centro": Centro(); break;
                    case "aserradero": Aserradero(); break;
                    case "cantera": Cantera(); break;
                    case "almacen": AlmacenObras(); break;
                    case "guarida": Guarida(); break;
                    case "biblioteca": Biblioteca(); break;
                    case "capitania": Capitania(); break;
                    case "lonja": Lonja(); break;
                    case "pesqueria": Pesqueria(); break;
                    case "astillero": Astillero(); break;
                    case "darsena": Darsena(); break;
                    case "balista": Balista(); break;
                    case "faro": Faro(); break;
                    case "mina": Mina(); break;
                    case "granja": Granja(); break;
                    case "almacenOro": AlmacenOro(); break;
                    case "almacenGrano": AlmacenGrano(); break;
                    case "cuartel": Cuartel(); break;
                    case "campamento": Campamento(); break;
                    case "constructor": Constructor(); break;
                    case "torre": TorreArqueros(); break;
                    case "catapulta": Catapulta(); break;
                    case "especial": Especial(); break;
                    case "laboratorio": Laboratorio(); break;
                    case "tallerNaval": TallerNaval(); break;
                    case "alquimia": Alquimia(); break;
                    default: Casa(Vector3.zero, tam * 0.6f, tam * 0.6f, 1f); break;
                }
            }
            // los corrientes crecen hasta 1,45 veces; los emblemáticos (4 casillas o más) lo que haga falta para llenar su
            // huella, y el centro algo más que nadie: tiene que imponerse a las torres aun con el zoom alejado
            if (!t.EsMuro) Ampliar(raiz.transform, losa, tam, t.EsCentro ? 2.8f : tam >= 4 ? 2.3f : 1.45f, t.EsCentro ? 0.5f : 0.47f);
            if (t.EsCentro) Alzar(raiz.transform, losa, 1.35f);
            if (enObra) Andamio(tam);
            return raiz;
        }

        /// <summary>
        /// Agranda el edificio (todo menos la losa del suelo) hasta que llene su huella, como en Clash: la mayoría se
        /// dibujaban ocupando un 60-70 % de sus casillas y, con la parcela entera en pantalla, se veían diminutos.
        /// Se escala desde el centro de la huella, en las tres direcciones (también crecen en altura), hasta 2,3 veces (los emblemáticos
        /// ocupan ahora más casillas que las que tenía su dibujo).
        /// </summary>
        /// <summary>
        /// Estira hacia arriba todo menos la losa: el centro, además de llenar su huella de 8×8, es más alto que el resto
        /// para que se imponga a las torres aun con el zoom alejado.
        /// </summary>
        static void Alzar(Transform raiz, GameObject losa, float alto)
        {
            var alzado = new GameObject("Alzado").transform;
            alzado.SetParent(raiz, false);
            var hijos = new System.Collections.Generic.List<Transform>();
            foreach (Transform h in raiz) if (h != alzado && (losa == null || h.gameObject != losa)) hijos.Add(h);
            foreach (var h in hijos) h.SetParent(alzado, false);
            alzado.localScale = new Vector3(1f, alto, 1f);
        }

        static void Ampliar(Transform raiz, GameObject losa, int tam, float tope, float llenado)
        {
            float alcance = 0f;
            foreach (var r in raiz.GetComponentsInChildren<Renderer>())
            {
                if (losa != null && r.gameObject == losa) continue;
                var b = r.bounds;
                Vector3 a = raiz.InverseTransformPoint(b.min), c = raiz.InverseTransformPoint(b.max);
                alcance = Mathf.Max(alcance, Mathf.Abs(a.x), Mathf.Abs(c.x), Mathf.Abs(a.z), Mathf.Abs(c.z));
            }
            if (alcance < 0.05f) return;
            float k = Mathf.Clamp(tam * llenado / alcance, 1f, tope);
            if (k < 1.02f) return;
            foreach (Transform h in raiz)
            {
                if (losa != null && h.gameObject == losa) continue;
                h.localPosition *= k;
                h.localScale *= k;
            }
        }

        /// <summary>Un tramo de muro. Se dibuja hacia +x y +z si hay muro vecino en esas direcciones.</summary>
        public GameObject Muro(int nivelMuro, bool haciaX, bool haciaZ, Transform padre, string tipo = "muro")
        {
            var raiz = new GameObject("Muro");
            raiz.transform.SetParent(padre, false);
            p = raiz.transform;
            nivel = Mathf.Max(1, nivelMuro);
            if (ModeloEdificio.CrearMuro(p, estilo, tipo, nivel, haciaX, haciaZ)) return raiz;
            Color c = nivel >= 4 ? Piedra2 : Piedra;
            Color tapa = nivel >= 3 ? Color.Lerp(c, Acento, 0.55f) : Visual.Variar(c, -0.06f);
            float alto = 0.6f + 0.06f * nivel;

            if (estilo == "nordico")
            {
                Estaca(Vector3.zero, alto + 0.25f, c);
                if (haciaX) for (int i = 1; i <= 2; i++) Estaca(new Vector3(i / 3f, 0, 0), alto + R(0, 0.15f), c);
                if (haciaZ) for (int i = 1; i <= 2; i++) Estaca(new Vector3(0, 0, i / 3f), alto + R(0, 0.15f), c);
                if (haciaX) Visual.Cubo(p, new Vector3(0.5f, alto * 0.45f, 0), new Vector3(1f, 0.07f, 0.1f), Madera);
                if (haciaZ) Visual.Cubo(p, new Vector3(0, alto * 0.45f, 0.5f), new Vector3(0.1f, 0.07f, 1f), Madera);
                return raiz;
            }

            float grosor = estilo == "celta" ? 0.5f : 0.42f;
            Visual.Cubo(p, new Vector3(0, alto * 0.55f, 0), new Vector3(0.56f, alto * 1.1f, 0.56f), c);
            Visual.Cubo(p, new Vector3(0, alto * 1.1f + 0.04f, 0), new Vector3(0.62f, 0.08f, 0.62f), tapa);
            if (haciaX) Tramo(new Vector3(0.5f, 0, 0), new Vector3(1f, alto, grosor), c, tapa, true);
            if (haciaZ) Tramo(new Vector3(0, 0, 0.5f), new Vector3(grosor, alto, 1f), c, tapa, false);
            return raiz;
        }

        void Tramo(Vector3 pos, Vector3 esc, Color c, Color tapa, bool enX)
        {
            if (estilo == "celta")
            {
                // piedra seca: bloques irregulares
                for (int i = 0; i < 3; i++)
                {
                    float off = (i - 1) * 0.33f;
                    var d = enX ? new Vector3(off, 0, 0) : new Vector3(0, 0, off);
                    float h = esc.y * R(0.8f, 1.05f);
                    Visual.Cubo(p, pos + d + Vector3.up * h * 0.5f,
                        enX ? new Vector3(0.36f, h, esc.z * R(0.85f, 1f)) : new Vector3(esc.x * R(0.85f, 1f), h, 0.36f),
                        Visual.Variar(c, R(-0.06f, 0.04f)));
                }
                return;
            }
            Visual.Cubo(p, pos + Vector3.up * esc.y * 0.5f, esc, c);
            if (estilo == "nilotico")
                Visual.Cubo(p, pos + Vector3.up * esc.y * 0.75f, esc + new Vector3(0.02f, -esc.y + 0.06f, 0.02f), Techo);
            // almenas
            if (estilo == "imperial" || estilo == "persa")
            {
                for (int i = -1; i <= 1; i += 2)
                {
                    var d = enX ? new Vector3(i * 0.22f, 0, 0) : new Vector3(0, 0, i * 0.22f);
                    var e = enX ? new Vector3(0.2f, 0.14f, esc.z) : new Vector3(esc.x, 0.14f, 0.2f);
                    Visual.Cubo(p, pos + d + Vector3.up * (esc.y + 0.07f), e, estilo == "persa" ? c : tapa);
                }
            }
        }

        void Estaca(Vector3 pos, float alto, Color c)
        {
            Visual.Cilindro(p, pos, 0.16f, alto, Madera);
            Visual.Cono(p, pos + Vector3.up * alto, 0.17f, 0.18f, Visual.Variar(Madera, 0.08f), 6);
            _ = c;
        }

        // ───────────────────────── piezas de estilo ─────────────────────────

        /// <summary>Casa del estilo de la civilización. Devuelve la altura del tejado.</summary>
        public float Casa(Vector3 pos, float w, float d, float h, float rotY = 0, bool porticos = false)
        {
            h *= 1f + 0.06f * (nivel - 1);
            bool largaEnX = w > d;
            switch (estilo)
            {
                case "imperial":
                {
                    Visual.Cubo(p, pos + Vector3.up * h * 0.5f, new Vector3(w, h, d), Piedra, rotY);
                    Visual.Cubo(p, pos + Vector3.up * (h + 0.04f), new Vector3(w + 0.1f, 0.08f, d + 0.1f), Piedra2, rotY);
                    Visual.Tejado(p, pos + Vector3.up * (h + 0.08f), largaEnX ? d + 0.12f : w + 0.12f, largaEnX ? w + 0.12f : d + 0.12f,
                                  Mathf.Min(w, d) * 0.28f, Techo, rotY + (largaEnX ? 90 : 0));
                    if (porticos)
                    {
                        int n = Mathf.Max(3, Mathf.RoundToInt(w / 0.45f));
                        for (int i = 0; i < n; i++)
                        {
                            float x = -w * 0.45f + i * (w * 0.9f / (n - 1));
                            Visual.Cilindro(p, pos + Rot(new Vector3(x, 0, -d * 0.5f - 0.18f), rotY), 0.14f, h, Piedra);
                        }
                        Visual.Cubo(p, pos + Rot(new Vector3(0, h + 0.04f, -d * 0.5f - 0.18f), rotY), new Vector3(w + 0.1f, 0.08f, 0.3f), Piedra2, rotY);
                    }
                    Puerta(pos, d, rotY, h);
                    return h + Mathf.Min(w, d) * 0.28f;
                }
                case "celta":
                {
                    if (Mathf.Abs(w - d) < 0.3f)
                    {
                        float diam = Mathf.Min(w, d);
                        Visual.Cilindro(p, pos, diam, h, Piedra);
                        Visual.Cono(p, pos + Vector3.up * h, diam * 1.25f, h * 0.95f, Techo, 14);
                        Puerta(pos, diam * 0.95f, rotY, h);
                        return h * 1.95f;
                    }
                    Visual.Cubo(p, pos + Vector3.up * h * 0.5f, new Vector3(w, h, d), Piedra, rotY);
                    Visual.Tejado(p, pos + Vector3.up * h, (largaEnX ? d : w) + 0.25f, (largaEnX ? w : d) + 0.15f,
                                  Mathf.Min(w, d) * 0.85f, Techo, rotY + (largaEnX ? 90 : 0));
                    Puerta(pos, d, rotY, h);
                    return h + Mathf.Min(w, d) * 0.85f;
                }
                case "nordico":
                {
                    float hp = h * 0.55f;
                    Visual.Cubo(p, pos + Vector3.up * hp * 0.5f, new Vector3(w, hp, d), Madera, rotY);
                    // troncos marcados
                    for (int i = 1; i <= 2; i++)
                        Visual.Cubo(p, pos + Vector3.up * (hp * i / 3f), new Vector3(w + 0.03f, 0.04f, d + 0.03f), Visual.Variar(Madera, -0.08f), rotY);
                    float corto = Mathf.Min(w, d), largo = Mathf.Max(w, d);
                    Visual.Tejado(p, pos + Vector3.up * hp, corto + 0.35f, largo + 0.1f, h * 1.0f, Techo, rotY + (largaEnX ? 90 : 0));
                    // postes tallados en los extremos de la cumbrera
                    for (int s = -1; s <= 1; s += 2)
                    {
                        var e = largaEnX ? new Vector3(s * (largo * 0.5f + 0.02f), hp + h, 0) : new Vector3(0, hp + h, s * (largo * 0.5f + 0.02f));
                        Visual.Primitiva(PrimitiveType.Cube, p, pos + Rot(e, rotY), new Vector3(0.06f, 0.35f, 0.06f), Visual.Variar(Madera, -0.1f),
                                         Quaternion.Euler(largaEnX ? 0 : 25, rotY, largaEnX ? 25 : 0));
                    }
                    Puerta(pos, d, rotY, hp);
                    return hp + h;
                }
                case "persa":
                {
                    Visual.Cubo(p, pos + Vector3.up * h * 0.5f, new Vector3(w, h, d), Piedra, rotY);
                    Visual.Cubo(p, pos + Vector3.up * (h * 0.82f), new Vector3(w + 0.03f, 0.08f, d + 0.03f), Techo, rotY);
                    float cd = Mathf.Min(w, d) * 0.72f;
                    Visual.Cilindro(p, pos + Vector3.up * h, cd * 0.92f, 0.12f, Piedra2);
                    Visual.Esfera(p, pos + Vector3.up * (h + 0.12f), cd, Techo, 0.5f);
                    Visual.Esfera(p, pos + Vector3.up * (h + 0.12f + cd * 0.5f), 0.09f, Oro, 0.7f);
                    Arco(pos, d, rotY, h);
                    return h + cd * 0.6f;
                }
                default: // nilotico
                {
                    Visual.Pilono(p, pos, new Vector3(w, h, d), Piedra, 0.86f, rotY);
                    Visual.Pilono(p, pos + Vector3.up * h * 0.72f, new Vector3(w * 0.91f, 0.1f, d * 0.91f), Techo, 0.97f, rotY);
                    Visual.Cubo(p, pos + Vector3.up * (h + 0.03f), new Vector3(w * 0.88f, 0.06f, d * 0.88f), Piedra2, rotY);
                    Puerta(pos, d * 0.93f, rotY, h);
                    return h + 0.06f;
                }
            }
        }

        void Puerta(Vector3 pos, float d, float rotY, float h)
        {
            float alto = Mathf.Min(0.45f, h * 0.55f);
            Visual.Cubo(p, pos + Rot(new Vector3(0, alto * 0.5f, -d * 0.5f - 0.01f), rotY), new Vector3(0.22f, alto, 0.04f), Oscuro, rotY);
        }

        void Arco(Vector3 pos, float d, float rotY, float h)
        {
            float alto = Mathf.Min(0.5f, h * 0.6f);
            Visual.Cubo(p, pos + Rot(new Vector3(0, alto * 0.45f, -d * 0.5f - 0.01f), rotY), new Vector3(0.24f, alto * 0.9f, 0.04f), Oscuro, rotY);
            Visual.Cubo(p, pos + Rot(new Vector3(0, alto * 0.95f, -d * 0.5f - 0.02f), rotY), new Vector3(0.34f, 0.06f, 0.05f), Techo, rotY);
        }

        static Vector3 Rot(Vector3 v, float rotY) => Quaternion.Euler(0, rotY, 0) * v;

        /// <summary>Torre del estilo. Devuelve la altura de la plataforma.</summary>
        public float Torre(Vector3 pos, float ancho, float alto)
        {
            alto *= 1f + 0.07f * (nivel - 1);
            switch (estilo)
            {
                case "imperial":
                    Visual.Cubo(p, pos + Vector3.up * alto * 0.5f, new Vector3(ancho, alto, ancho), Piedra);
                    Visual.Cubo(p, pos + Vector3.up * (alto * 0.7f), new Vector3(ancho + 0.04f, 0.1f, ancho + 0.04f), nivel >= 3 ? Oro : Piedra2);
                    Visual.Cubo(p, pos + Vector3.up * (alto + 0.05f), new Vector3(ancho + 0.2f, 0.1f, ancho + 0.2f), Piedra2);
                    Almenas(pos + Vector3.up * (alto + 0.1f), ancho + 0.2f, Piedra);
                    return alto + 0.1f;
                case "celta":
                    Visual.Cilindro(p, pos, ancho, alto, Piedra);
                    Visual.Cilindro(p, pos + Vector3.up * alto, ancho * 1.12f, 0.12f, Piedra2);
                    Visual.Cono(p, pos + Vector3.up * (alto + 0.55f), ancho * 1.25f, alto * 0.45f, Techo, 14);
                    return alto + 0.12f;
                case "nordico":
                    for (int i = 0; i < 4; i++)
                    {
                        var d = new Vector3((i % 2 == 0 ? -1 : 1) * ancho * 0.38f, 0, (i < 2 ? -1 : 1) * ancho * 0.38f);
                        Visual.Cilindro(p, pos + d, 0.14f, alto, Madera);
                    }
                    Visual.Cubo(p, pos + Vector3.up * alto * 0.45f, new Vector3(ancho * 0.85f, 0.06f, 0.06f), Madera, 0);
                    Visual.Cubo(p, pos + Vector3.up * alto * 0.45f, new Vector3(0.06f, 0.06f, ancho * 0.85f), Madera, 0);
                    Visual.Cubo(p, pos + Vector3.up * alto, new Vector3(ancho, 0.1f, ancho), Visual.Variar(Madera, 0.05f));
                    for (int i = 0; i < 4; i++)
                    {
                        var d = new Vector3((i % 2 == 0 ? -1 : 1) * ancho * 0.45f, 0, (i < 2 ? -1 : 1) * ancho * 0.45f);
                        Visual.Cilindro(p, pos + d + Vector3.up * alto, 0.07f, 0.75f, Madera);
                    }
                    Visual.Tejado(p, pos + Vector3.up * (alto + 0.75f), ancho + 0.15f, ancho + 0.15f, 0.45f, Techo);
                    return alto + 0.05f;
                case "persa":
                    Visual.Cilindro(p, pos, ancho * 0.7f, alto, Piedra);
                    Visual.Cilindro(p, pos + Vector3.up * alto * 0.5f, ancho * 0.74f, 0.08f, Techo);
                    Visual.Cilindro(p, pos + Vector3.up * alto, ancho * 1.05f, 0.1f, Piedra2);
                    for (int i = 0; i < 6; i++)
                    {
                        float a = i * 60 * Mathf.Deg2Rad;
                        Visual.Cilindro(p, pos + new Vector3(Mathf.Cos(a), 0, Mathf.Sin(a)) * ancho * 0.45f + Vector3.up * alto, 0.06f, 0.5f, Piedra2);
                    }
                    Visual.Esfera(p, pos + Vector3.up * (alto + 0.55f), ancho * 0.95f, Techo, 0.5f);
                    Visual.Esfera(p, pos + Vector3.up * (alto + 0.55f + ancho * 0.48f), 0.1f, Oro, 0.7f);
                    return alto + 0.1f;
                default: // nilotico
                    Visual.Pilono(p, pos, new Vector3(ancho, alto, ancho), Piedra, 0.7f);
                    Visual.Pilono(p, pos + Vector3.up * alto * 0.8f, new Vector3(ancho * 0.76f, 0.1f, ancho * 0.76f), Techo, 0.97f);
                    Visual.Cubo(p, pos + Vector3.up * (alto + 0.04f), new Vector3(ancho * 0.8f, 0.08f, ancho * 0.8f), Piedra2);
                    return alto + 0.08f;
            }
        }

        void Almenas(Vector3 pos, float ancho, Color c)
        {
            for (int i = 0; i < 4; i++)
                for (int j = -1; j <= 1; j++)
                {
                    var d = i switch
                    {
                        0 => new Vector3(j * ancho * 0.36f, 0, -ancho * 0.45f),
                        1 => new Vector3(j * ancho * 0.36f, 0, ancho * 0.45f),
                        2 => new Vector3(-ancho * 0.45f, 0, j * ancho * 0.36f),
                        _ => new Vector3(ancho * 0.45f, 0, j * ancho * 0.36f),
                    };
                    Visual.Cubo(p, pos + d + Vector3.up * 0.09f, new Vector3(0.14f, 0.18f, 0.14f), c);
                }
        }

        public void Estandarte_(Vector3 pos, float alto)
        {
            Visual.Cilindro(p, pos, 0.05f, alto, estilo == "imperial" ? Oro : Madera);
            Visual.Cubo(p, pos + new Vector3(0.18f, alto - 0.25f, 0), new Vector3(0.34f, 0.42f, 0.02f), Estandarte);
            Visual.Esfera(p, pos + new Vector3(0.18f, alto - 0.25f, -0.015f), 0.13f, Acento, 0.6f);
            if (estilo == "imperial") Visual.Esfera(p, pos + Vector3.up * (alto + 0.05f), 0.1f, Oro, 0.8f);
        }

        /// <summary>Figura pequeña (soldado) para poner sobre las torres.</summary>
        void Figura(Vector3 pos, bool arco = true)
        {
            Visual.Primitiva(PrimitiveType.Capsule, p, pos + Vector3.up * 0.2f, new Vector3(0.16f, 0.2f, 0.16f), civ.Tropa);
            Visual.Esfera(p, pos + Vector3.up * 0.45f, 0.13f, civ.Piel);
            if (arco) Visual.Cubo(p, pos + new Vector3(0.1f, 0.3f, -0.05f), new Vector3(0.03f, 0.36f, 0.03f), Madera);
        }

        void Cimientos(int tam)
        {
            float s = tam - 0.4f;
            Visual.Cubo(p, new Vector3(0, 0.08f, 0), new Vector3(s, 0.12f, s), Visual.Variar(Piedra, -0.12f));
            for (int i = 0; i < tam; i++)
                Visual.Cubo(p, new Vector3(R(-s, s) * 0.35f, 0.2f, R(-s, s) * 0.35f), new Vector3(0.3f, 0.18f, 0.22f), Piedra2, R(0, 90));
            Visual.Cubo(p, new Vector3(s * 0.3f, 0.25f, -s * 0.3f), new Vector3(0.5f, 0.06f, 0.15f), Madera, 30);
        }

        void Andamio(int tam)
        {
            float s = tam * 0.5f - 0.15f;
            float alto = 1.1f + tam * 0.25f;
            for (int i = 0; i < 4; i++)
            {
                var d = new Vector3((i % 2 == 0 ? -1 : 1) * s, 0, (i < 2 ? -1 : 1) * s);
                Visual.Cilindro(p, d, 0.07f, alto, Madera);
            }
            foreach (float y in new[] { alto * 0.45f, alto * 0.95f })
            {
                Visual.Cubo(p, new Vector3(0, y, -s), new Vector3(s * 2, 0.05f, 0.05f), Madera);
                Visual.Cubo(p, new Vector3(0, y, s), new Vector3(s * 2, 0.05f, 0.05f), Madera);
                Visual.Cubo(p, new Vector3(-s, y, 0), new Vector3(0.05f, 0.05f, s * 2), Madera);
                Visual.Cubo(p, new Vector3(s, y, 0), new Vector3(0.05f, 0.05f, s * 2), Madera);
            }
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, alto * 0.5f, -s), new Vector3(0.05f, s * 2.7f, 0.05f), Madera, Quaternion.Euler(0, 0, 45));
        }

        // ───────────────────────── edificios ─────────────────────────

        void Centro()
        {
            switch (estilo)
            {
                case "imperial":
                    // el Palacio Imperial modelado en Blender (uno por nivel); si falta el modelo, el de primitivas
                    if (ModeloPalacio.Crear(p, nivel, civ) != null) break;
                    Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(3.7f, 0.2f, 3.7f), Piedra2);
                    Visual.Cubo(p, new Vector3(0, 0.25f, 0.1f), new Vector3(3.3f, 0.12f, 3.2f), Piedra);
                    Casa(new Vector3(0, 0.3f, 0.45f), 2.9f, 2.0f, 1.35f, 0, true);
                    float alturaCupula = 1.35f * (1f + 0.06f * (nivel - 1)) + 0.3f;
                    Visual.Cilindro(p, new Vector3(0, alturaCupula, 0.5f), 1.15f, 0.45f, Piedra);
                    Visual.Esfera(p, new Vector3(0, alturaCupula + 0.45f, 0.5f), 1.15f, Oro, 0.6f);
                    Visual.Esfera(p, new Vector3(0, alturaCupula + 1.05f, 0.5f), 0.16f, Oro, 0.8f, new Color(0.4f, 0.3f, 0.05f));
                    Estandarte_(new Vector3(-1.6f, 0, -1.6f), 1.8f);
                    Estandarte_(new Vector3(1.6f, 0, -1.6f), 1.8f);
                    if (nivel >= 3) { Estandarte_(new Vector3(-1.6f, 0, 1.6f), 1.6f); Estandarte_(new Vector3(1.6f, 0, 1.6f), 1.6f); }
                    break;
                case "celta":
                    Casa(new Vector3(-0.2f, 0, 0.2f), 2.8f, 1.6f, 1.15f);
                    Torre(new Vector3(1.25f, 0, -1.0f), 1.0f, 1.7f);
                    Casa(new Vector3(-1.2f, 0, -1.2f), 0.9f, 0.9f, 0.6f);
                    Estandarte_(new Vector3(0.4f, 0, -1.4f), 1.8f);
                    if (nivel >= 3) Estandarte_(new Vector3(-1.6f, 0, 1.5f), 1.6f);
                    break;
                case "nordico":
                    Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0, -0.25f, 0), new Vector3(3.9f, 0.9f, 3.9f), Visual.Variar(civ.Suelo, 0.04f));
                    Casa(new Vector3(0, 0.18f, 0.1f), 3.4f, 1.7f, 1.35f);
                    Visual.Cilindro(p, new Vector3(-1.5f, 0, -1.4f), 0.35f, 0.25f, Piedra);
                    Visual.Esfera(p, new Vector3(-1.5f, 0.35f, -1.4f), 0.25f, Fuego, 0.1f, Fuego * 1.5f);
                    Estandarte_(new Vector3(1.55f, 0, -1.4f), 1.9f);
                    if (nivel >= 3) Estandarte_(new Vector3(-1.55f, 0, 1.5f), 1.6f);
                    break;
                case "persa":
                    Visual.Cubo(p, new Vector3(0, 0.08f, 0), new Vector3(3.7f, 0.16f, 3.7f), Piedra2);
                    Visual.Cubo(p, new Vector3(0, 0.75f, 0), new Vector3(2.8f, 1.2f, 2.8f), Piedra);
                    Visual.Cubo(p, new Vector3(0, 1.2f, 0), new Vector3(2.85f, 0.12f, 2.85f), Techo);
                    Arco(Vector3.zero, 2.8f, 0, 1.3f);
                    Visual.Cilindro(p, new Vector3(0, 1.35f, 0), 1.9f, 0.35f, Piedra2);
                    Visual.Esfera(p, new Vector3(0, 1.7f, 0), 2.0f, Techo, 0.55f);
                    Visual.Cilindro(p, new Vector3(0, 2.7f, 0), 0.06f, 0.35f, Oro);
                    Visual.Esfera(p, new Vector3(0, 3.1f, 0), 0.14f, Oro, 0.8f);
                    foreach (var esq in new[] { new Vector3(-1.55f, 0, -1.55f), new Vector3(1.55f, 0, -1.55f), new Vector3(-1.55f, 0, 1.55f), new Vector3(1.55f, 0, 1.55f) })
                    {
                        Visual.Cilindro(p, esq, 0.32f, 2.4f + 0.12f * nivel, Piedra);
                        Visual.Cilindro(p, esq + Vector3.up * 1.6f, 0.4f, 0.08f, Techo);
                        Visual.Esfera(p, esq + Vector3.up * (2.45f + 0.12f * nivel), 0.36f, Techo, 0.5f);
                    }
                    break;
                default: // nilotico
                    Visual.Cubo(p, new Vector3(0, 0.08f, 0), new Vector3(3.8f, 0.16f, 3.8f), Piedra2);
                    Visual.Cono(p, new Vector3(0, 0.16f, 0.55f), 2.7f, 2.3f + 0.1f * nivel, Piedra, 4);
                    Visual.Cono(p, new Vector3(0, 0.16f + (2.3f + 0.1f * nivel) * 0.8f, 0.55f), 2.7f * 0.2f, (2.3f + 0.1f * nivel) * 0.2f, Oro, 4);
                    Visual.Pilono(p, new Vector3(-0.95f, 0.16f, -1.3f), new Vector3(1.1f, 1.5f, 0.6f), Piedra2, 0.8f);
                    Visual.Pilono(p, new Vector3(0.95f, 0.16f, -1.3f), new Vector3(1.1f, 1.5f, 0.6f), Piedra2, 0.8f);
                    Visual.Cubo(p, new Vector3(-0.95f, 1.2f, -1.62f), new Vector3(0.8f, 0.12f, 0.02f), Techo);
                    Visual.Cubo(p, new Vector3(0.95f, 1.2f, -1.62f), new Vector3(0.8f, 0.12f, 0.02f), Techo);
                    Obelisco(new Vector3(-1.6f, 0.16f, 1.5f), 1.6f);
                    Obelisco(new Vector3(1.6f, 0.16f, 1.5f), 1.6f);
                    break;
            }
        }

        void Obelisco(Vector3 pos, float alto)
        {
            Visual.Pilono(p, pos, new Vector3(0.28f, alto, 0.28f), Piedra2, 0.75f);
            Visual.Cono(p, pos + Vector3.up * alto, 0.22f, 0.22f, Oro, 4);
        }

        void Mina()
        {
            Color roca = estilo == "persa" || estilo == "nilotico" ? Visual.Variar(Piedra2, -0.15f) : new Color(0.45f, 0.43f, 0.4f);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0.3f, 0.2f, 0.4f), new Vector3(2.4f, 1.3f, 1.9f), roca);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(-0.7f, 0.1f, 0.6f), new Vector3(1.3f, 0.9f, 1.3f), Visual.Variar(roca, -0.05f));
            // entrada
            Visual.Cubo(p, new Vector3(0.1f, 0.35f, -0.45f), new Vector3(0.6f, 0.7f, 0.3f), Oscuro);
            Visual.Cubo(p, new Vector3(-0.25f, 0.4f, -0.62f), new Vector3(0.09f, 0.8f, 0.09f), Madera);
            Visual.Cubo(p, new Vector3(0.45f, 0.4f, -0.62f), new Vector3(0.09f, 0.8f, 0.09f), Madera);
            Visual.Cubo(p, new Vector3(0.1f, 0.82f, -0.62f), new Vector3(0.85f, 0.1f, 0.12f), Madera);
            // carro con oro
            Visual.Cubo(p, new Vector3(0.9f, 0.25f, -1.0f), new Vector3(0.5f, 0.25f, 0.35f), Madera);
            for (int i = 0; i < 3 + nivel; i++)
                Visual.Esfera(p, new Vector3(0.9f + R(-0.15f, 0.15f), 0.42f, -1.0f + R(-0.1f, 0.1f)), 0.14f, Oro, 0.8f);
            Visual.Cubo(p, new Vector3(-0.2f, 0.03f, -1.05f), new Vector3(1.9f, 0.04f, 0.1f), Hierro);
            for (int i = 0; i < nivel; i++)
                Visual.Esfera(p, new Vector3(R(-0.9f, 0.9f), R(0.5f, 0.85f), R(0.1f, 0.9f)), 0.12f, Oro, 0.8f);
        }

        void Granja()
        {
            Color campo = estilo == "nordico" ? Visual.Variar(civ.Suelo, 0.1f) : new Color(0.83f, 0.71f, 0.33f);
            Color surco = Visual.Variar(campo, -0.15f);
            if (estilo == "nordico")
            {
                Visual.Cubo(p, new Vector3(0.35f, 0.08f, 0.3f), new Vector3(2.0f, 0.06f, 2.0f), campo);
                for (int i = 0; i < 3 + nivel; i++)
                {
                    var o = new Vector3(R(-0.5f, 1.1f), 0, R(-0.4f, 1.0f));
                    Visual.Cubo(p, o + Vector3.up * 0.22f, new Vector3(0.18f, 0.16f, 0.3f), new Color(0.92f, 0.9f, 0.85f), R(0, 180));
                    Visual.Cubo(p, o + Vector3.up * 0.25f + Vector3.forward * 0.17f, new Vector3(0.1f, 0.1f, 0.1f), Oscuro);
                }
                // cerca
                for (int i = 0; i < 4; i++)
                {
                    float a = i * 90;
                    Visual.Cubo(p, new Vector3(0.35f, 0.18f, 0.3f) + Rot(new Vector3(0, 0, 1.05f), a), new Vector3(2.1f, 0.05f, 0.05f), Madera, a);
                }
            }
            else
            {
                for (int i = 0; i < 4; i++)
                {
                    Visual.Cubo(p, new Vector3(0.35f, 0.1f, -0.6f + i * 0.5f), new Vector3(2.0f, 0.1f, 0.34f), campo);
                    Visual.Cubo(p, new Vector3(0.35f, 0.08f, -0.35f + i * 0.5f), new Vector3(2.0f, 0.06f, 0.14f), surco);
                }
                if (estilo == "nilotico" || estilo == "persa")
                    Visual.Cubo(p, new Vector3(0.35f, 0.07f, -1.05f), new Vector3(2.2f, 0.04f, 0.18f), new Color(0.25f, 0.5f, 0.75f));
            }
            Casa(new Vector3(-1.0f, 0, -0.9f), 0.8f, 0.7f, 0.55f);
            Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(-1.05f, 0.2f, 0.9f), new Vector3(0.45f, 0.2f, 0.45f), new Color(0.85f, 0.72f, 0.3f));
        }

        void AlmacenOro()
        {
            float h = Casa(new Vector3(0, 0, 0.35f), 2.1f, 1.6f, 0.95f);
            _ = h;
            // cofres y monedas
            Visual.Cubo(p, new Vector3(-0.7f, 0.18f, -0.95f), new Vector3(0.45f, 0.3f, 0.3f), Madera);
            Visual.Cubo(p, new Vector3(-0.7f, 0.34f, -0.95f), new Vector3(0.47f, 0.05f, 0.32f), Oro);
            int n = 4 + nivel * 2;
            for (int i = 0; i < n; i++)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(0.45f + R(-0.35f, 0.35f), 0.07f + (i % 3) * 0.05f, -0.95f + R(-0.2f, 0.2f)),
                                 new Vector3(0.22f, 0.02f, 0.22f), Oro, null, 0.8f);
            Visual.Esfera(p, new Vector3(0.45f, 0.15f, -0.95f), 0.35f, Oro, 0.8f);
            if (nivel >= 3) Estandarte_(new Vector3(1.2f, 0, -1.1f), 1.3f);
        }

        void AlmacenGrano()
        {
            float[] xs = nivel >= 3 ? new[] { -0.75f, 0f, 0.75f } : new[] { -0.45f, 0.45f };
            foreach (var x in xs)
            {
                var pos = new Vector3(x, 0, 0.3f);
                float alto = 1.2f + 0.08f * nivel;
                switch (estilo)
                {
                    case "imperial":
                        Visual.Cilindro(p, pos, 0.7f, alto, Piedra);
                        Visual.Cono(p, pos + Vector3.up * alto, 0.8f, 0.35f, Techo, 12);
                        break;
                    case "celta":
                        Visual.Cilindro(p, pos, 0.7f, alto * 0.8f, Piedra);
                        Visual.Cono(p, pos + Vector3.up * alto * 0.8f, 0.9f, 0.6f, Techo, 12);
                        break;
                    case "nordico":
                        Visual.Cilindro(p, pos, 0.7f, alto * 0.75f, Madera);
                        Visual.Cono(p, pos + Vector3.up * alto * 0.75f, 0.85f, 0.5f, Techo, 8);
                        break;
                    case "persa":
                        Visual.Cilindro(p, pos, 0.7f, alto * 0.8f, Piedra);
                        Visual.Esfera(p, pos + Vector3.up * alto * 0.8f, 0.7f, Techo, 0.5f);
                        break;
                    default:
                        Visual.Cilindro(p, pos, 0.72f, alto * 0.7f, Piedra);
                        Visual.Esfera(p, pos + Vector3.up * alto * 0.7f, 0.72f, Piedra2);
                        break;
                }
            }
            for (int i = 0; i < 3 + nivel; i++)
                Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(R(-1, 1), 0.14f, -0.9f + R(-0.2f, 0.2f)), new Vector3(0.22f, 0.13f, 0.22f),
                                 new Color(0.8f, 0.7f, 0.5f), Quaternion.Euler(90, R(0, 180), 0));
        }

        void Cuartel()
        {
            // patio vallado
            Color valla = estilo == "imperial" || estilo == "persa" || estilo == "nilotico" ? Piedra2 : Madera;
            for (int i = 0; i < 4; i++)
            {
                float a = i * 90;
                if (i == 0) continue; // entrada
                Visual.Cubo(p, Rot(new Vector3(0, 0.15f, -1.38f), a), new Vector3(2.8f, 0.3f, 0.1f), valla, a);
            }
            Casa(new Vector3(0, 0, 0.7f), 2.0f, 1.0f, 0.9f);
            // muñecos de entrenamiento
            for (int i = 0; i < 2; i++)
            {
                var pos = new Vector3(-0.6f + i * 1.2f, 0, -0.6f);
                Visual.Cilindro(p, pos, 0.08f, 0.7f, Madera);
                Visual.Cubo(p, pos + Vector3.up * 0.55f, new Vector3(0.5f, 0.06f, 0.06f), Madera);
                Visual.Esfera(p, pos + Vector3.up * 0.78f, 0.18f, new Color(0.8f, 0.72f, 0.5f));
            }
            // armero
            for (int i = 0; i < 3 + Mathf.Min(nivel, 3); i++)
                Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(-1.1f + i * 0.12f, 0.35f, 0.1f), new Vector3(0.03f, 0.7f, 0.03f), Hierro, Quaternion.Euler(0, 0, 10));
            Estandarte_(new Vector3(1.15f, 0, -1.15f), 1.5f);
        }

        /// <summary>Dónde está la hoguera del campamento y hasta dónde llega su explanada (VistaCiudad forma allí las tropas).</summary>
        public static readonly Vector3 HogueraCampamento = new Vector3(0, 0, 1.0f);
        public const float RadioHoguera = 0.5f, FondoCampamento = 1.12f;

        /// <summary>
        /// La explanada de armas: tierra batida donde forman las tropas entrenadas (como los campamentos de Clash); la hoguera
        /// y las tiendas, al fondo, y una empalizada baja a los lados. Las tiendas aumentan con el nivel.
        /// </summary>
        void Campamento()
        {
            Visual.Cubo(p, new Vector3(0, 0.05f, -0.1f), new Vector3(3.7f, 0.03f, 3.5f), Visual.Variar(Color.Lerp(Camino, new Color(0.55f, 0.45f, 0.32f), 0.5f), -0.04f));
            var h = HogueraCampamento;
            Visual.Cilindro(p, h, RadioHoguera, 0.1f, Piedra2);
            Visual.Esfera(p, h + Vector3.up * 0.15f, 0.3f, Fuego, 0.1f, Fuego * 2f);
            for (int i = 0; i < 4; i++)
                Visual.Primitiva(PrimitiveType.Cube, p, h + Vector3.up * 0.12f, new Vector3(0.62f, 0.06f, 0.06f), Madera, Quaternion.Euler(0, i * 45, 0));
            int tiendas = 2 + Mathf.Min(nivel - 1, 3);
            for (int i = 0; i < tiendas; i++)
            {
                float x = tiendas == 1 ? 0 : -1.42f + i * 2.84f / (tiendas - 1);
                Tienda(new Vector3(x, 0, 1.55f), 180);
            }
            // empalizada baja a los lados (estacas)
            for (int s = -1; s <= 1; s += 2)
                for (int i = 0; i < 7; i++)
                    Visual.Cilindro(p, new Vector3(s * 1.88f, 0, -1.7f + i * 0.5f), 0.05f, 0.32f + (i % 2) * 0.06f, Madera);
            Estandarte_(new Vector3(1.85f, 0, 1.85f), 1.6f);
        }

        void Tienda(Vector3 pos, float a)
        {
            switch (estilo)
            {
                case "imperial":
                    Visual.Cubo(p, pos + Vector3.up * 0.15f, new Vector3(0.6f, 0.3f, 0.7f), new Color(0.75f, 0.65f, 0.5f), a);
                    Visual.Tejado(p, pos + Vector3.up * 0.3f, 0.66f, 0.74f, 0.3f, new Color(0.62f, 0.5f, 0.36f), a);
                    break;
                case "celta":
                case "persa":
                    Visual.Cono(p, pos, 0.75f, 0.75f, estilo == "persa" ? (Color.Lerp(Estandarte, Color.white, 0.25f)) : new Color(0.6f, 0.5f, 0.38f), 10);
                    if (estilo == "persa") Visual.Esfera(p, pos + Vector3.up * 0.75f, 0.08f, Oro, 0.8f);
                    break;
                case "nordico":
                    Visual.Tejado(p, pos, 0.6f, 0.8f, 0.55f, new Color(0.55f, 0.45f, 0.33f), a);
                    break;
                default:
                    for (int i = 0; i < 4; i++)
                        Visual.Cilindro(p, pos + Rot(new Vector3(i % 2 == 0 ? -0.28f : 0.28f, 0, i < 2 ? -0.28f : 0.28f), a), 0.04f, 0.5f, Madera);
                    Visual.Cubo(p, pos + Vector3.up * 0.5f, new Vector3(0.66f, 0.04f, 0.66f), Color.Lerp(Techo, Color.white, 0.4f), a);
                    break;
            }
        }

        void Constructor()
        {
            Casa(new Vector3(0.1f, 0, 0.2f), 1.1f, 0.9f, 0.6f);
            Visual.Cubo(p, new Vector3(-0.55f, 0.15f, -0.55f), new Vector3(0.3f, 0.3f, 0.2f), Hierro);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(-0.5f, 0.35f, -0.55f), new Vector3(0.04f, 0.04f, 0.35f), Madera, Quaternion.Euler(0, 30, 0));
            Visual.Cubo(p, new Vector3(0.55f, 0.1f, -0.6f), new Vector3(0.3f, 0.2f, 0.25f), Piedra2, 15);
            Visual.Cubo(p, new Vector3(0.6f, 0.28f, -0.6f), new Vector3(0.25f, 0.16f, 0.2f), Piedra, 40);
        }

        /// <summary>Academia militar: taller con fragua, yunque, armero y un muñeco de prácticas.</summary>
        void Laboratorio()
        {
            float alto = Casa(new Vector3(0.25f, 0, 0.3f), 1.7f, 1.4f, 0.95f, 0, nivel >= 3);
            // chimenea de la fragua con brasas
            Visual.Cubo(p, new Vector3(0.85f, alto * 0.6f, 0.75f), new Vector3(0.34f, alto * 1.2f + 0.3f, 0.34f), Piedra2);
            Visual.Esfera(p, new Vector3(0.85f, alto * 1.2f + 0.48f, 0.75f), 0.2f, Fuego, 0.3f, Fuego * 1.4f);
            // fragua abierta y yunque
            Visual.Cubo(p, new Vector3(-0.75f, 0.2f, -0.55f), new Vector3(0.6f, 0.4f, 0.5f), Piedra2);
            Visual.Esfera(p, new Vector3(-0.75f, 0.42f, -0.55f), 0.28f, Fuego, 0.3f, Fuego * 1.2f);
            Visual.Cubo(p, new Vector3(-0.1f, 0.14f, -0.8f), new Vector3(0.16f, 0.28f, 0.16f), Madera);
            Visual.Cubo(p, new Vector3(-0.1f, 0.33f, -0.8f), new Vector3(0.36f, 0.1f, 0.16f), Hierro);
            // armero con lanzas
            Visual.Cubo(p, new Vector3(-1.1f, 0.3f, 0.45f), new Vector3(0.1f, 0.6f, 0.9f), Madera);
            for (int i = 0; i < 4; i++)
            {
                Visual.Cubo(p, new Vector3(-1.02f, 0.55f, 0.1f + i * 0.22f), new Vector3(0.04f, 1.0f, 0.04f), Visual.Variar(Madera, 0.1f));
                Visual.Cono(p, new Vector3(-1.02f, 1.05f, 0.1f + i * 0.22f), 0.08f, 0.16f, Hierro, 5);
            }
            // muñeco de prácticas
            Visual.Cilindro(p, new Vector3(0.75f, 0, -0.85f), 0.08f, 0.7f, Madera);
            Visual.Cubo(p, new Vector3(0.75f, 0.55f, -0.85f), new Vector3(0.5f, 0.07f, 0.07f), Madera);
            Visual.Esfera(p, new Vector3(0.75f, 0.82f, -0.85f), 0.2f, new Color(0.8f, 0.7f, 0.45f));
            Visual.Cubo(p, new Vector3(0.75f, 0.5f, -0.85f), new Vector3(0.26f, 0.32f, 0.2f), Estandarte);
            if (nivel >= 4) Estandarte_(new Vector3(-1.2f, 0, -1.15f), 1.5f);
        }

        /// <summary>Taller de alquimia: casa con cúpula, un caldero que hierve, un alambique y estantes de frascos.</summary>
        void Alquimia()
        {
            var verde = new Color(0.35f, 1f, 0.45f);
            float alto = Casa(new Vector3(0.35f, 0, 0.35f), 1.5f, 1.5f, 1.0f);
            // torrecilla con cúpula de cristal
            Visual.Cilindro(p, new Vector3(-0.7f, 0, 0.75f), 0.75f, 1.7f + 0.1f * nivel, Piedra2);
            Visual.Esfera(p, new Vector3(-0.7f, 1.75f + 0.1f * nivel, 0.75f), 0.75f, new Color(0.55f, 0.85f, 0.95f), 0.9f, new Color(0.2f, 0.6f, 0.8f) * 0.6f);
            // caldero
            Visual.Cilindro(p, new Vector3(-0.55f, 0, -0.7f), 0.7f, 0.42f, new Color(0.18f, 0.18f, 0.2f));
            Visual.Cilindro(p, new Vector3(-0.55f, 0.4f, -0.7f), 0.6f, 0.04f, verde * 0.9f).GetComponent<Renderer>().sharedMaterial = Visual.Mat(verde, 0.5f, verde * 1.3f);
            for (int i = 0; i < 3; i++)
                Visual.Esfera(p, new Vector3(-0.55f + (i - 1) * 0.16f, 0.5f + i * 0.08f, -0.7f + (i % 2) * 0.1f), 0.12f, verde, 0.5f, verde);
            Visual.Esfera(p, new Vector3(-0.55f, 0.05f, -0.7f), 0.5f, Fuego, 0.3f, Fuego);
            // alambique
            Visual.Esfera(p, new Vector3(0.75f, 0.45f, -0.75f), 0.42f, new Color(0.7f, 0.4f, 0.9f), 0.9f, new Color(0.5f, 0.2f, 0.7f) * 0.6f);
            Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(0.95f, 0.75f, -0.55f), new Vector3(0.06f, 0.25f, 0.06f), new Color(0.75f, 0.6f, 0.3f), Quaternion.Euler(35, 0, 0));
            Visual.Cubo(p, new Vector3(0.75f, 0.12f, -0.75f), new Vector3(0.5f, 0.24f, 0.5f), Madera);
            // estante con frascos de colores
            Visual.Cubo(p, new Vector3(1.15f, 0.35f, 0.3f), new Vector3(0.14f, 0.7f, 0.9f), Madera);
            Color[] frascos = { new Color(1f, 0.48f, 0.12f), new Color(0.43f, 0.94f, 0.54f), new Color(0.85f, 0.23f, 0.85f), new Color(0.56f, 0.89f, 1f) };
            for (int i = 0; i < 4; i++)
                Visual.Esfera(p, new Vector3(1.05f, 0.22f + (i / 2) * 0.32f, 0.05f + (i % 2) * 0.45f), 0.17f, frascos[i], 0.6f, frascos[i] * 0.5f);
            if (nivel >= 3) Estandarte_(new Vector3(1.2f, 0, -1.2f), 1.4f);
        }

        /// <summary>Arsenal naval: cobertizo con un casco en grada, una grúa y rollos de cabo.</summary>
        void TallerNaval()
        {
            // cobertizo abierto: postes y tejado
            var tabla = Visual.Variar(Madera, 0.1f);
            foreach (var x in new[] { -1.15f, 0.25f })
                foreach (var z in new[] { -0.9f, 1.0f })
                    Visual.Cubo(p, new Vector3(x, 0.55f, z), new Vector3(0.12f, 1.1f, 0.12f), Madera);
            Visual.Tejado(p, new Vector3(-0.45f, 1.1f, 0.05f), 1.6f, 2.2f, 0.4f, Techo, 0);
            // casco en la grada
            Visual.Cubo(p, new Vector3(-0.45f, 0.12f, 0.05f), new Vector3(0.5f, 0.24f, 1.8f), Piedra2);
            Visual.Cubo(p, new Vector3(-0.45f, 0.42f, 0.05f), new Vector3(0.62f, 0.36f, 1.5f), tabla);
            Visual.Cubo(p, new Vector3(-0.45f, 0.42f, 0.8f), new Vector3(0.44f, 0.36f, 0.44f), tabla, 45);
            for (int i = 0; i < 4; i++) Visual.Cubo(p, new Vector3(-0.45f, 0.45f, -0.55f + i * 0.4f), new Vector3(0.7f, 0.06f, 0.06f), Madera);
            // grúa
            Visual.Cubo(p, new Vector3(0.95f, 0.8f, -0.7f), new Vector3(0.14f, 1.6f, 0.14f), Madera);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0.65f, 1.55f, -0.45f), new Vector3(0.08f, 0.08f, 1.0f), Madera, Quaternion.Euler(0, -40, 0));
            Visual.Cubo(p, new Vector3(0.42f, 1.15f, -0.2f), new Vector3(0.02f, 0.75f, 0.02f), new Color(0.75f, 0.68f, 0.5f));
            Visual.Cubo(p, new Vector3(0.42f, 0.72f, -0.2f), new Vector3(0.22f, 0.16f, 0.22f), Hierro);
            // cabos, barriles y un ancla
            Visual.Cilindro(p, new Vector3(0.9f, 0, 0.6f), 0.4f, 0.14f, new Color(0.72f, 0.62f, 0.42f));
            Visual.Cilindro(p, new Vector3(0.95f, 0, 1.05f), 0.32f, 0.4f, Visual.Variar(Madera, -0.05f));
            Visual.Cubo(p, new Vector3(0.55f, 0.3f, 1.1f), new Vector3(0.06f, 0.6f, 0.06f), Hierro);
            Visual.Cubo(p, new Vector3(0.55f, 0.06f, 1.1f), new Vector3(0.4f, 0.06f, 0.06f), Hierro);
            if (nivel >= 3) Estandarte_(new Vector3(1.2f, 0, -1.2f), 1.4f);
        }

        void TorreArqueros()
        {
            Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(2.1f, 0.2f, 2.1f), Piedra2);
            float alto = Torre(new Vector3(0, 0.2f, 0), 1.4f, 2.1f);
            Figura(new Vector3(0, 0.2f + alto, 0));
            if (nivel >= 2) Figura(new Vector3(0.35f, 0.2f + alto, 0.3f));
            if (nivel >= 4) Estandarte_(new Vector3(-0.9f, 0, -0.9f), 1.4f);
        }

        void Catapulta()
        {
            Visual.Cubo(p, new Vector3(0, 0.15f, 0), new Vector3(2.0f, 0.3f, 2.0f), estilo == "nordico" ? Madera : Piedra2);
            Visual.Cubo(p, new Vector3(0, 0.4f, 0), new Vector3(1.2f, 0.16f, 0.9f), Madera);
            Visual.Cubo(p, new Vector3(-0.35f, 0.75f, 0), new Vector3(0.1f, 0.7f, 0.1f), Madera);
            Visual.Cubo(p, new Vector3(0.35f, 0.75f, 0), new Vector3(0.1f, 0.7f, 0.1f), Madera);
            Visual.Cubo(p, new Vector3(0, 1.05f, 0), new Vector3(0.8f, 0.08f, 0.08f), Madera);
            var brazo = Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, 1.0f, 0.2f), new Vector3(0.1f, 0.1f, 1.6f), Visual.Variar(Madera, 0.06f), Quaternion.Euler(-35, 0, 0));
            brazo.name = "Brazo";
            Visual.Esfera(p, new Vector3(0, 1.5f, -0.45f), 0.3f, new Color(0.5f, 0.48f, 0.45f));
            for (int i = 0; i < 4; i++)
                Visual.Esfera(p, new Vector3(0.7f + R(-0.1f, 0.1f), 0.38f, 0.6f + R(-0.15f, 0.15f)), 0.22f, new Color(0.55f, 0.52f, 0.48f));
            for (int s = -1; s <= 1; s += 2)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(s * 0.65f, 0.4f, 0), new Vector3(0.45f, 0.04f, 0.45f), Madera, Quaternion.Euler(0, 0, 90));
            if (nivel >= 3) Estandarte_(new Vector3(-0.85f, 0.3f, -0.85f), 1.2f);
        }

        void Especial()
        {
            switch (estilo)
            {
                case "imperial": // torre de escorpiones
                {
                    Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(2.2f, 0.2f, 2.2f), Piedra2);
                    float alto = Torre(new Vector3(0, 0.2f, 0), 1.6f, 1.9f) + 0.2f;
                    Visual.Cubo(p, new Vector3(0, alto + 0.25f, 0), new Vector3(0.18f, 0.18f, 1.0f), Madera);
                    Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0, alto + 0.32f, -0.3f), new Vector3(1.1f, 0.06f, 0.08f), Oscuro, Quaternion.Euler(0, 0, 0));
                    Visual.Cubo(p, new Vector3(0, alto + 0.36f, 0), new Vector3(0.04f, 0.04f, 1.1f), Oro);
                    Visual.Cilindro(p, new Vector3(0, alto, 0), 0.25f, 0.2f, Oro);
                    Estandarte_(new Vector3(0.95f, 0, -0.95f), 1.6f);
                    break;
                }
                case "celta": // círculo de los nueve
                {
                    Visual.Cilindro(p, Vector3.zero, 2.6f, 0.08f, Visual.Variar(civ.Suelo, 0.06f));
                    for (int i = 0; i < 9; i++)
                    {
                        float a = i * 40f;
                        var pos = Rot(new Vector3(0, 0, 1.1f), a);
                        float h = 0.9f + 0.06f * nivel + R(-0.1f, 0.2f);
                        Visual.Cubo(p, pos + Vector3.up * h * 0.5f, new Vector3(0.28f, h, 0.18f), new Color(0.52f, 0.54f, 0.55f), a);
                    }
                    Visual.Cubo(p, new Vector3(0, 0.25f, 0), new Vector3(0.6f, 0.3f, 0.4f), new Color(0.45f, 0.47f, 0.48f));
                    var luz = new Color(0.35f, 0.95f, 0.75f);
                    Visual.Esfera(p, new Vector3(0, 0.65f, 0), 0.35f, luz, 0.2f, luz * 1.5f).name = "Brillo";
                    break;
                }
                case "nordico": // atalaya de los cuervos
                {
                    float alto = Torre(Vector3.zero, 1.5f, 2.6f);
                    Visual.Cilindro(p, new Vector3(0, alto, 0), 0.06f, 0.9f, Madera);
                    Visual.Cubo(p, new Vector3(0, alto + 0.8f, 0), new Vector3(0.9f, 0.05f, 0.05f), Madera);
                    for (int i = 0; i < 4 + nivel; i++)
                    {
                        var pos = new Vector3(R(-0.6f, 0.6f), alto + 0.85f + R(0, 0.5f), R(-0.4f, 0.4f));
                        Visual.Primitiva(PrimitiveType.Sphere, p, pos, new Vector3(0.14f, 0.12f, 0.2f), new Color(0.08f, 0.08f, 0.1f));
                    }
                    break;
                }
                case "persa": // torre del fuego de Azhar
                {
                    Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(2.1f, 0.2f, 2.1f), Piedra2);
                    Visual.Cilindro(p, new Vector3(0, 0.2f, 0), 1.3f, 1.6f + 0.1f * nivel, Piedra);
                    float alto = 1.8f + 0.1f * nivel;
                    Visual.Cilindro(p, new Vector3(0, alto, 0), 1.5f, 0.12f, Techo);
                    Visual.Cilindro(p, new Vector3(0, alto + 0.12f, 0), 0.9f, 0.25f, Oro);
                    Visual.Esfera(p, new Vector3(0, alto + 0.55f, 0), 0.65f, Fuego, 0.1f, Fuego * 2.2f).name = "Brillo";
                    Visual.Esfera(p, new Vector3(0, alto + 0.85f, 0), 0.35f, new Color(1f, 0.85f, 0.3f), 0.1f, new Color(1f, 0.8f, 0.3f) * 2f);
                    break;
                }
                default: // obelisco del sol
                {
                    Visual.Cubo(p, new Vector3(0, 0.12f, 0), new Vector3(2.0f, 0.24f, 2.0f), Piedra2);
                    Visual.Cubo(p, new Vector3(0, 0.36f, 0), new Vector3(1.4f, 0.24f, 1.4f), Piedra);
                    float alto = 2.8f + 0.15f * nivel;
                    Visual.Pilono(p, new Vector3(0, 0.48f, 0), new Vector3(0.55f, alto, 0.55f), Piedra, 0.7f);
                    Visual.Cono(p, new Vector3(0, 0.48f + alto, 0), 0.4f, 0.4f, Oro, 4);
                    Visual.Esfera(p, new Vector3(0, 0.6f + alto, 0), 0.25f, new Color(1f, 0.9f, 0.5f), 0.2f, new Color(1f, 0.85f, 0.4f) * 2f).name = "Brillo";
                    for (int i = 0; i < 4; i++)
                        Visual.Cubo(p, new Vector3(0, 1.3f + i * 0.5f, -0.24f), new Vector3(0.2f, 0.06f, 0.02f), Techo);
                    break;
                }
            }
        }

        // ───────────────────────── edificios nuevos (madera, mármol, criaturas, investigación y puerto) ─────────────────────────

        static readonly Color Agua = new Color(0.22f, 0.45f, 0.62f);
        static readonly Color Marmol = new Color(0.93f, 0.92f, 0.89f);

        void Troncos(Vector3 pos, int n, float rotY = 0)
        {
            for (int i = 0; i < n; i++)
            {
                var o = pos + Rot(new Vector3((i % 3 - 1) * 0.2f, 0.1f + (i / 3) * 0.17f, 0), rotY);
                Visual.Primitiva(PrimitiveType.Cylinder, p, o, new Vector3(0.18f, 0.45f, 0.18f), Visual.Variar(Madera, R(-0.04f, 0.06f)), Quaternion.Euler(90, rotY, 0));
            }
        }

        void Aserradero()
        {
            for (int i = 0; i < 4; i++)
                Visual.Cilindro(p, new Vector3(i % 2 == 0 ? -0.9f : 0.5f, 0, i < 2 ? -0.2f : 0.9f), 0.1f, 0.9f, Madera);
            Visual.Tejado(p, new Vector3(-0.2f, 0.9f, 0.35f), 1.7f, 1.5f, 0.45f, Techo, 90);
            Visual.Cubo(p, new Vector3(-0.2f, 0.35f, 0.35f), new Vector3(1.2f, 0.1f, 0.35f), Visual.Variar(Madera, 0.08f));
            Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(-0.2f, 0.5f, 0.35f), new Vector3(0.45f, 0.02f, 0.45f), Hierro, Quaternion.Euler(90, 0, 0));
            Troncos(new Vector3(0.8f, 0, -0.8f), 3 + nivel, 0);
            Troncos(new Vector3(-0.9f, 0, -0.9f), 2 + nivel / 2, 90);
            if (estilo == "celta" || estilo == "nordico")
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(1.15f, 0.2f, 0.9f), new Vector3(0.5f, 0.2f, 0.5f), Visual.Variar(Madera, -0.1f));
        }

        void Cantera()
        {
            Color roca = estilo == "persa" || estilo == "nilotico" ? Visual.Variar(Piedra2, -0.05f) : new Color(0.72f, 0.71f, 0.69f);
            Visual.Cubo(p, new Vector3(0.3f, 0.45f, 0.6f), new Vector3(2.2f, 0.9f, 1.4f), roca, 4);
            Visual.Cubo(p, new Vector3(-0.7f, 0.3f, 0.5f), new Vector3(1.0f, 0.6f, 1.2f), Visual.Variar(roca, -0.04f), -8);
            Visual.Cubo(p, new Vector3(0.3f, 0.92f, 0.55f), new Vector3(1.5f, 0.06f, 1.0f), Marmol);
            for (int i = 0; i < 2 + nivel; i++)
                Visual.Cubo(p, new Vector3(R(-1.1f, 1.1f), 0.15f, R(-1.1f, -0.3f)), new Vector3(0.4f, 0.28f, 0.3f), Marmol, R(-20, 20));
            Visual.Cilindro(p, new Vector3(-1.1f, 0, -0.2f), 0.08f, 1.5f, Madera);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(-0.7f, 1.45f, -0.2f), new Vector3(0.9f, 0.06f, 0.06f), Madera, Quaternion.Euler(0, 0, -12));
            Visual.Cubo(p, new Vector3(-0.3f, 1.05f, -0.2f), new Vector3(0.02f, 0.75f, 0.02f), Oscuro);
        }

        void AlmacenObras()
        {
            Casa(new Vector3(0.4f, 0, 0.5f), 1.6f, 1.3f, 0.85f);
            Troncos(new Vector3(-0.9f, 0, 0.6f), 3 + Mathf.Min(nivel, 6), 90);
            for (int i = 0; i < 2 + nivel; i++)
                Visual.Cubo(p, new Vector3(-0.6f + (i % 4) * 0.45f, 0.13f + (i / 4) * 0.25f, -0.9f), new Vector3(0.38f, 0.24f, 0.3f), Marmol);
        }

        void Guarida()
        {
            Color roca = estilo == "persa" || estilo == "nilotico" ? Piedra2 : new Color(0.4f, 0.4f, 0.38f);
            Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0.2f, 0.1f, 0.6f), new Vector3(2.3f, 1.6f, 1.6f), roca);
            Visual.Cubo(p, new Vector3(0.2f, 0.4f, -0.15f), new Vector3(0.9f, 0.8f, 0.3f), Oscuro);
            for (int i = 0; i < 5; i++)
                Visual.Cubo(p, new Vector3(-0.15f + i * 0.18f, 0.42f, -0.32f), new Vector3(0.04f, 0.82f, 0.04f), Hierro);
            for (int i = 0; i < 6; i++)
            {
                float a = -60 + i * 24;
                Visual.Primitiva(PrimitiveType.Cylinder, p, Rot(new Vector3(0, 0.3f, -1.25f), a), new Vector3(0.08f, 0.3f, 0.08f), Madera, Quaternion.Euler(-15, a, 0));
            }
            var ojo = new Color(1f, 0.75f, 0.2f);
            Visual.Esfera(p, new Vector3(0.05f, 0.55f, -0.05f), 0.07f, ojo, 0.1f, ojo * 2f);
            Visual.Esfera(p, new Vector3(0.35f, 0.55f, -0.05f), 0.07f, ojo, 0.1f, ojo * 2f);
            if (nivel >= 2) Estandarte_(new Vector3(-1.2f, 0, -1.1f), 1.5f);
            if (nivel >= 3) Estandarte_(new Vector3(1.2f, 0, -1.1f), 1.5f);
        }

        void Biblioteca()
        {
            Casa(new Vector3(0, 0, 0.3f), 2.3f, 1.7f, 1.05f, 0, estilo == "imperial" || estilo == "nilotico");
            Visual.Cubo(p, new Vector3(0, 0.3f, -0.95f), new Vector3(0.35f, 0.6f, 0.25f), Madera);
            Visual.Cubo(p, new Vector3(0, 0.62f, -0.95f), new Vector3(0.45f, 0.04f, 0.32f), new Color(0.93f, 0.88f, 0.75f));
            for (int i = 0; i < 4; i++)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(-0.9f + i * 0.12f, 0.1f, -1.0f), new Vector3(0.1f, 0.18f, 0.1f), new Color(0.9f, 0.84f, 0.68f), Quaternion.Euler(0, 0, 90));
            var luz = new Color(1f, 0.8f, 0.45f);
            Visual.Esfera(p, new Vector3(0.9f, 0.5f, -0.95f), 0.14f, luz, 0.1f, luz * 1.6f);
            Visual.Cilindro(p, new Vector3(0.9f, 0, -0.95f), 0.06f, 0.45f, Hierro);
        }

        void Capitania()
        {
            Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(3.7f, 0.2f, 3.7f), Piedra2);
            Casa(new Vector3(-0.3f, 0.2f, 0.45f), 2.6f, 1.9f, 1.25f, 0, estilo == "imperial");
            float alto = Torre(new Vector3(1.25f, 0.2f, -1.0f), 1.0f, 1.9f + 0.1f * nivel);
            var luz = new Color(1f, 0.75f, 0.3f);
            Visual.Esfera(p, new Vector3(1.25f, 0.4f + alto, -1.0f), 0.3f, luz, 0.1f, luz * 1.8f);
            Visual.Cilindro(p, new Vector3(-1.5f, 0.2f, -1.4f), 0.08f, 2.6f, Madera);
            Visual.Cubo(p, new Vector3(-1.5f, 2.2f, -1.4f), new Vector3(1.0f, 0.05f, 0.05f), Madera);
            Visual.Cubo(p, new Vector3(-1.2f, 2.45f, -1.4f), new Vector3(0.55f, 0.35f, 0.02f), civ.Vela);
            Visual.Cubo(p, new Vector3(0.2f, 0.4f, -1.55f), new Vector3(0.06f, 0.4f, 0.06f), Hierro);
            Visual.Cubo(p, new Vector3(0.2f, 0.25f, -1.55f), new Vector3(0.36f, 0.06f, 0.06f), Hierro);
            if (nivel >= 3) Estandarte_(new Vector3(-1.6f, 0.2f, 1.5f), 1.6f);
        }

        void Lonja()
        {
            for (int i = 0; i < 4; i++)
                Visual.Cilindro(p, new Vector3(-1.0f + i * 0.66f, 0, -0.2f), 0.14f, 0.9f, Piedra);
            Visual.Cubo(p, new Vector3(0, 0.95f, 0.45f), new Vector3(2.4f, 0.12f, 1.5f), Piedra2);
            Visual.Tejado(p, new Vector3(0, 1.0f, 0.45f), 2.4f, 1.5f, 0.4f, Techo, 90);
            Visual.Cubo(p, new Vector3(0, 0.45f, 0.9f), new Vector3(2.3f, 0.9f, 0.4f), Piedra);
            for (int i = 0; i < 3 + nivel; i++)
                Visual.Cubo(p, new Vector3(R(-1.1f, 1.1f), 0.15f, R(-1.2f, -0.5f)), new Vector3(0.35f, 0.3f, 0.3f), new Color(0.75f, 0.63f, 0.45f), R(0, 60));
            for (int i = 0; i < 3; i++)
                Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(-0.8f + i * 0.25f, 0.25f, 0.35f), new Vector3(0.2f, 0.25f, 0.2f), new Color(0.7f, 0.42f, 0.25f));
            Visual.Esfera(p, new Vector3(0.7f, 0.25f, 0.3f), 0.3f, Oro, 0.8f);
        }

        void Pesqueria()
        {
            Casa(new Vector3(-0.5f, 0, 0.5f), 1.5f, 1.2f, 0.75f);
            for (int i = 0; i < 3; i++) Visual.Cilindro(p, new Vector3(0.2f + i * 0.5f, 0, -0.7f), 0.06f, 0.8f, Madera);
            Visual.Cubo(p, new Vector3(0.7f, 0.55f, -0.7f), new Vector3(1.0f, 0.5f, 0.02f), new Color(0.55f, 0.5f, 0.4f));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0.8f, 0.12f, 0.7f), new Vector3(0.45f, 0.6f, 0.3f), Madera, Quaternion.Euler(90, 20, 0));
            for (int i = 0; i < 2 + nivel; i++)
                Visual.Primitiva(PrimitiveType.Sphere, p, new Vector3(0.3f + (i % 4) * 0.25f, 0.42f, -0.62f), new Vector3(0.08f, 0.2f, 0.05f), new Color(0.7f, 0.75f, 0.78f));
            Visual.Cilindro(p, new Vector3(-1.1f, 0, -0.9f), 0.4f, 0.3f, Madera);
        }

        void Astillero()
        {
            Visual.Cubo(p, new Vector3(0, 0.08f, 0), new Vector3(3.6f, 0.16f, 3.6f), Visual.Variar(Madera, 0.1f));
            for (int i = 0; i < 7; i++)
                Visual.Primitiva(PrimitiveType.Cylinder, p, new Vector3(-1.2f + i * 0.4f, 0.4f, 0), new Vector3(0.08f, 0.55f, 0.08f), Madera, Quaternion.Euler(90, 0, 0));
            Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 0.45f, 0), new Vector3(0.9f, 1.4f, 0.55f), Madera, Quaternion.Euler(0, 0, 90));
            Visual.Cubo(p, new Vector3(0, 0.9f, 0), new Vector3(2.6f, 0.05f, 0.08f), Visual.Variar(Madera, -0.1f));
            Visual.Cilindro(p, new Vector3(1.6f, 0.16f, 1.4f), 0.12f, 2.2f, Madera);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(1.0f, 2.2f, 1.4f), new Vector3(1.4f, 0.08f, 0.08f), Madera, Quaternion.Euler(0, 0, -10));
            Troncos(new Vector3(-1.3f, 0.16f, 1.3f), 3 + nivel, 0);
            Casa(new Vector3(1.1f, 0.16f, -1.2f), 1.1f, 0.9f, 0.6f);
            Estandarte_(new Vector3(-1.6f, 0.16f, -1.6f), 1.6f);
        }

        /// <summary>Los atraques de la dársena (en coordenadas del edificio): VistaCiudad amarra allí los barcos entrenados.</summary>
        public static readonly Vector3[] AtraquesDarsena =
        {
            new Vector3(0, 0, -0.35f), new Vector3(0, 0, 0.8f), new Vector3(-1.07f, 0, -0.35f), new Vector3(1.07f, 0, -0.35f),
            new Vector3(-1.07f, 0, 0.8f), new Vector3(1.07f, 0, 0.8f),
        };
        /// <summary>Largo y ancho de cada atraque (el del centro es el ancho, para los grandes).</summary>
        public static Vector2 HuecoAtraque(int i) => i < 2 ? new Vector2(1.08f, 1.1f) : new Vector2(1.08f, 0.5f);

        void Darsena()
        {
            Visual.Cubo(p, new Vector3(0, 0.03f, 0), new Vector3(3.4f, 0.06f, 3.4f), Visual.Variar(Madera, 0.12f));
            var ag = Visual.Cubo(p, new Vector3(0, 0.05f, 0.2f), new Vector3(2.8f, 0.05f, 2.4f), Agua);
            ag.GetComponent<Renderer>().sharedMaterial = Visual.Mat(Agua, 0.85f);
            for (int i = -1; i <= 1; i += 2)
            {
                Visual.Cubo(p, new Vector3(i * 0.72f, 0.1f, 0.2f), new Vector3(0.16f, 0.06f, 2.2f), Madera);
                for (int k = 0; k < 4; k++) Visual.Cilindro(p, new Vector3(i * 0.72f, 0, -0.75f + k * 0.65f), 0.05f, 0.22f, Visual.Variar(Madera, -0.1f));
            }
            for (int i = 0; i < 6; i++)
                Visual.Cilindro(p, new Vector3(-1.55f + i * 0.62f, 0, -1.55f), 0.1f, 0.35f, Madera);
            Estandarte_(new Vector3(1.6f, 0, 1.6f), 1.5f);
        }

        void Balista()
        {
            Visual.Cubo(p, new Vector3(0, 0.15f, 0), new Vector3(2.0f, 0.3f, 2.0f), Piedra2);
            Visual.Cilindro(p, new Vector3(0, 0.3f, 0), 0.7f, 0.3f, Madera);
            Visual.Cubo(p, new Vector3(0, 0.7f, 0), new Vector3(0.25f, 0.2f, 1.4f), Madera);
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(-0.45f, 0.75f, -0.45f), new Vector3(0.9f, 0.08f, 0.08f), Madera, Quaternion.Euler(0, 35, 0));
            Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0.45f, 0.75f, -0.45f), new Vector3(0.9f, 0.08f, 0.08f), Madera, Quaternion.Euler(0, -35, 0));
            Visual.Cubo(p, new Vector3(0, 0.82f, -0.1f), new Vector3(0.05f, 0.05f, 1.3f), Hierro);
            for (int i = 0; i < 3; i++)
                Visual.Cubo(p, new Vector3(0.75f, 0.35f + i * 0.06f, 0.6f), new Vector3(0.05f, 0.05f, 0.8f), Madera, 10);
            if (nivel >= 3) Estandarte_(new Vector3(-0.85f, 0.3f, 0.85f), 1.2f);
        }

        void Faro()
        {
            Visual.Cubo(p, new Vector3(0, 0.1f, 0), new Vector3(2.2f, 0.2f, 2.2f), Piedra2);
            float alto = 3.0f + 0.25f * nivel;
            Visual.ConMalla(Visual.MallaTronco(0.7f), p, new Vector3(0, 0.2f, 0), new Vector3(1.3f, alto, 1.3f), Piedra);
            for (int i = 1; i < 4; i++)
                Visual.Cilindro(p, new Vector3(0, 0.2f + alto * i / 4f, 0), 1.3f * (1f - 0.3f * i / 4f) + 0.05f, 0.08f, Techo);
            Visual.Cilindro(p, new Vector3(0, 0.2f + alto, 0), 1.1f, 0.12f, Piedra2);
            var fuego = new Color(1f, 0.55f, 0.15f);
            Visual.Esfera(p, new Vector3(0, 0.55f + alto, 0), 0.6f, fuego, 0.1f, fuego * 2.4f).name = "Brillo";
            Visual.Cono(p, new Vector3(0, 0.95f + alto, 0), 0.9f, 0.45f, Techo, 8);
        }

        // ───────────────────────── decoración ─────────────────────────

        public GameObject Arbol(Transform padre, Vector3 pos, float escala)
        {
            var g = new GameObject("Arbol");
            g.transform.SetParent(padre, false);
            g.transform.localPosition = pos;
            g.transform.localScale = Vector3.one * escala;
            p = g.transform;
            var tronco = new Color(0.36f, 0.25f, 0.15f);
            float v = (rng.Next(3) - 1) * 0.035f; // tres tonos de hoja para que el bosque no sea plano
            switch (civ.decoracion)
            {
                case "cipres":
                    Visual.Cilindro(p, Vector3.zero, 0.12f, 0.3f, tronco);
                    Visual.Primitiva(PrimitiveType.Capsule, p, new Vector3(0, 1.1f, 0), new Vector3(0.45f, 0.95f, 0.45f), Visual.Variar(new Color(0.16f, 0.3f, 0.16f), v));
                    break;
                case "roble":
                    Visual.Cilindro(p, Vector3.zero, 0.22f, 0.9f, tronco);
                    Visual.Esfera(p, new Vector3(0, 1.25f, 0), 1.3f, Visual.Variar(new Color(0.2f, 0.42f, 0.2f), v));
                    Visual.Esfera(p, new Vector3(0.35f, 1.0f, 0.2f), 0.8f, Visual.Variar(new Color(0.24f, 0.46f, 0.22f), v));
                    break;
                case "pino":
                    Visual.Cilindro(p, Vector3.zero, 0.14f, 0.4f, tronco);
                    for (int i = 0; i < 3; i++)
                        Visual.Cono(p, new Vector3(0, 0.3f + i * 0.45f, 0), 1.1f - i * 0.28f, 0.8f, Visual.Variar(new Color(0.14f, 0.28f, 0.2f), v), 8);
                    Visual.Cono(p, new Vector3(0, 1.45f, 0), 0.35f, 0.35f, new Color(0.92f, 0.94f, 0.96f), 8);
                    break;
                default: // palmera
                    for (int i = 0; i < 5; i++)
                        Visual.Cilindro(p, new Vector3(i * 0.03f, i * 0.4f, 0), 0.13f, 0.42f, new Color(0.5f, 0.38f, 0.22f));
                    for (int i = 0; i < 6; i++)
                        Visual.Primitiva(PrimitiveType.Cube, p, new Vector3(0.15f, 2.05f, 0) + Rot(new Vector3(0, 0, 0.45f), i * 60),
                                         new Vector3(0.18f, 0.03f, 0.95f), Visual.Variar(new Color(0.25f, 0.5f, 0.2f), v), Quaternion.Euler(18, i * 60, 0));
                    break;
            }
            return g;
        }

        public GameObject Roca(Transform padre, Vector3 pos, float escala)
        {
            var c = estilo == "persa" || estilo == "nilotico" ? Visual.Variar(Piedra2, -0.1f) : new Color(0.5f, 0.5f, 0.48f);
            var g = Visual.Primitiva(PrimitiveType.Sphere, padre, pos, new Vector3(escala, escala * 0.6f, escala * 0.8f), c,
                                     Quaternion.Euler(0, R(0, 180), 0));
            return g;
        }

        /// <summary>Lo que queda de un edificio destruido: la ruina modelada de la civilización (&lt;estilo&gt;_ruinas.fbx, de
        /// Herramientas/blender_ruinas.py: Ruina_&lt;casillas&gt;_&lt;variante&gt; y Muro_&lt;v&gt;), elegida por el número del edificio y
        /// girada, con sus rescoldos encendidos; si no está, unas piedras de primitivas.</summary>
        public GameObject Ruinas(Transform padre, int tam, bool muro = false, int semilla = 0)
        {
            var g = new GameObject("Ruinas");
            g.transform.SetParent(padre, false);
            p = g.transform;
            string archivo = estilo + "_ruinas";
            string nombre = null;
            float escala = 1f;
            if (muro) nombre = ModeloEdificio.TienePieza(archivo, "Muro_1") ? "Muro_" + (1 + Mathf.Abs(semilla) % (ModeloEdificio.TienePieza(archivo, "Muro_2") ? 2 : 1)) : null;
            else
            {
                // el tamaño modelado más cercano por debajo (7 casillas: la de 6, algo ampliada)
                for (int k = tam; k >= 1 && nombre == null; k--)
                {
                    int vars = 0;
                    while (ModeloEdificio.TienePieza(archivo, "Ruina_" + k + "_" + (vars + 1))) vars++;
                    if (vars > 0) { nombre = "Ruina_" + k + "_" + (1 + Mathf.Abs(semilla) % vars); escala = tam / (float)k; }
                }
            }
            if (nombre != null)
            {
                var r = new GameObject("Ruina").transform;
                r.SetParent(g.transform, false);
                r.localRotation = Quaternion.Euler(0, 90 * (Mathf.Abs(semilla / 3) % 4), 0);
                r.localScale = Vector3.one * escala;
                if (ModeloEdificio.PiezaConFuegos(r, archivo, nombre) != null) return g;
                Object.Destroy(r.gameObject);
            }
            var c = Color.Lerp(Piedra, new Color(0.3f, 0.28f, 0.26f), 0.45f);
            int n = tam == 1 ? 3 : 3 + tam * 2;
            for (int i = 0; i < n; i++)
                Visual.Cubo(p, new Vector3(R(-tam, tam) * 0.3f, R(0.05f, 0.15f), R(-tam, tam) * 0.3f),
                            new Vector3(R(0.15f, 0.45f), R(0.08f, 0.25f), R(0.15f, 0.45f)) * (tam == 1 ? 0.8f : 1f), Visual.Variar(c, R(-0.08f, 0.06f)), R(0, 90));
            if (tam > 1)
            {
                Visual.Cubo(p, new Vector3(0, 0.03f, 0), new Vector3(tam * 0.8f, 0.04f, tam * 0.8f), Color.Lerp(Camino, new Color(0.22f, 0.2f, 0.18f), 0.55f));
                // vigas quemadas
                for (int i = 0; i < tam - 1; i++)
                    Visual.Cubo(p, new Vector3(R(-tam, tam) * 0.25f, 0.1f, R(-tam, tam) * 0.25f), new Vector3(0.08f, 0.08f, R(0.6f, 1.1f)), new Color(0.15f, 0.12f, 0.1f), R(0, 180));
            }
            return g;
        }
    }
}
