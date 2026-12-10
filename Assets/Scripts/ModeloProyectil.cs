using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Lo que vuela en las batallas y cómo acaba: las flechas, virotes, jabalinas, piedras y vasijas de fuego modeladas en
    /// Blender (Resources/Modelos/Edificios/proyectiles.fbx, de Herramientas/blender_proyectiles.py), los cuervos de la Atalaya
    /// que baten las alas, las bolas de fuego, los orbes de los sacerdotes y el canto de las sirenas, con su estela y su
    /// impacto (flechas que se quedan clavadas, polvo y cascotes, estallidos de fuego, plumas, destellos).
    /// El proyectil mira hacia +Z (Batalla lo gira hacia donde vuela). Si falta el modelo, Crear devuelve null y Batalla pone
    /// la figura de siempre.
    /// </summary>
    public static class ModeloProyectil
    {
        const string Archivo = "proyectiles";

        /// <summary>El tipo de proyectil de una tropa (Batalla.ProyectilDe usa esto primero).</summary>
        public static string De(TipoTropa t)
        {
            switch (t.id)
            {
                case "nyssa": case "arqueroLargo": case "centauro": return "flechaLarga";
                case "farid": case "arqueroCaballo": return "flechaRecurva";
                case "arqueroDesierto": case "carroNekhar": return "flechaNilo";
                case "magoFuego": case "ifrit": case "azhdaha": return "bolaFuego";
                case "mehran": case "naveFuego": return "fuego";
                case "alessia": return "orbeLuz";
                case "nadia": case "sacerdote": return "orbeSol";
                case "druida": return "orbeVida";
                case "medico": return "orbeLuz";
                case "skald": return "orbeRuna";
                case "lauren": case "aren": case "magnus": case "zainab": return "piedraNaval";
            }
            return null;
        }

        static Color Tinte(string tipo)
        {
            switch (tipo)
            {
                case "orbeSol": return new Color(1f, 0.78f, 0.3f);
                case "orbeVida": return new Color(0.45f, 1f, 0.55f);
                case "orbeRuna": return new Color(0.45f, 0.75f, 1f);
                case "canto": return new Color(0.5f, 0.9f, 1f);
                default: return new Color(1f, 0.95f, 0.8f);       // orbeLuz
            }
        }

        public static bool Hay => ModeloEdificio.TienePieza(Archivo, "Flecha");

        /// <summary>La figura de un proyectil (con su estela y sus partículas); null si no hay modelos.</summary>
        public static GameObject Crear(string tipo, Transform padre, float escala = 1f)
        {
            if (!Efectos.Listo) return null;
            var g = new GameObject("Proyectil " + tipo);
            g.transform.SetParent(padre, false);
            var t = g.transform;
            string pieza = null;
            switch (tipo)
            {
                case "flecha": pieza = "Flecha"; break;
                case "flechaLarga": pieza = "FlechaLarga"; break;
                case "flechaRecurva": pieza = "FlechaRecurva"; break;
                case "flechaNilo": pieza = "FlechaNilo"; break;
                case "virote": pieza = "Virote"; break;
                case "jabalina": pieza = "Jabalina"; break;
                case "piedra": pieza = "Piedra_" + Random.Range(1, 4); break;
                case "piedraNaval": pieza = "PiedraNaval"; break;
                case "fuego": pieza = "Olla"; break;
                case "cuervo": pieza = "Cuervo"; break;
            }
            if (pieza != null)
            {
                var giro = new GameObject("Giro").transform;
                giro.SetParent(t, false);
                giro.localScale = Vector3.one * escala;
                if (ModeloEdificio.Pieza(giro, Archivo, pieza) == null) { Object.Destroy(g); return null; }
                foreach (var r in giro.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                if (tipo == "cuervo")
                {
                    var i = ModeloEdificio.Pieza(giro, Archivo, "Cuervo_AlaI");
                    var d = ModeloEdificio.Pieza(giro, Archivo, "Cuervo_AlaD");
                    g.AddComponent<AleteoCuervo>().Alas(i ? i.transform : null, d ? d.transform : null);
                    giro.localScale = Vector3.one * 2.2f * escala;      // un cuervo grande, que se vea desde la cámara
                }
                if (tipo.StartsWith("piedra") || tipo == "fuego") g.AddComponent<Rodar>().Iniciar(giro, tipo == "fuego" ? 1.2f : 2.2f);
            }
            switch (tipo)
            {
                case "flecha": case "flechaLarga": case "flechaRecurva": case "flechaNilo":
                    Efectos.Estela(g, 0.05f * escala, 0.14f, new Color(1f, 1f, 1f, 0.35f));
                    break;
                case "virote": case "jabalina":
                    Efectos.Estela(g, 0.09f * escala, 0.18f, new Color(1f, 1f, 0.95f, 0.4f));
                    break;
                case "piedra": case "piedraNaval":
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes
                    {
                        mat = Efectos.Mat("humo", 1f), n = 22, vidaMin = 0.35f, vidaMax = 0.6f, velMin = 0.05f, velMax = 0.2f, tamMin = 0.2f, tamMax = 0.32f,
                        c0 = new Color(0.62f, 0.58f, 0.52f), c1 = new Color(0.75f, 0.72f, 0.68f), alfa0 = 0.35f, alfaMedio = 0.25f, crece = 2f, radio = 0.12f,
                    });
                    break;
                case "fuego":
                    Fuego.Crear(t, new Vector3(0, 0.12f, 0), 0.1f * escala);
                    Rastro(t, escala, 0.8f);
                    break;
                case "bolaFuego":
                    BolaFuego(t, escala);
                    break;
                case "cuervo":
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes
                    {
                        mat = Efectos.Mat("humo", 1f), n = 14, vidaMin = 0.4f, vidaMax = 0.7f, velMin = 0f, velMax = 0.1f, tamMin = 0.25f, tamMax = 0.4f,
                        c0 = new Color(0.12f, 0.12f, 0.16f), c1 = new Color(0.2f, 0.2f, 0.25f), alfa0 = 0.5f, alfaMedio = 0.3f, crece = 1.8f, radio = 0.1f,
                    });
                    break;
                case "canto":
                    Canto(t, escala);
                    break;
                default:
                    if (tipo.StartsWith("orbe")) { Orbe(t, escala, Tinte(tipo)); break; }
                    Object.Destroy(g);
                    return null;
            }
            return g;
        }

        // humo negro y chispas que deja detrás lo que arde
        static void Rastro(Transform t, float escala, float humo)
        {
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 1f), n = Mathf.RoundToInt(28 * humo), vidaMin = 0.6f, vidaMax = 1.1f, velMin = 0.05f, velMax = 0.25f,
                tamMin = 0.22f * escala, tamMax = 0.38f * escala, c0 = new Color(0.22f, 0.19f, 0.17f), c1 = new Color(0.5f, 0.48f, 0.46f),
                alfa0 = 0.55f, alfaMedio = 0.4f, crece = 2.6f, radio = 0.08f, subida = 0.35f,
            });
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("chispa", 0f, 2.2f), n = 30, vidaMin = 0.25f, vidaMax = 0.5f, velMin = 0.2f, velMax = 0.8f,
                tamMin = 0.03f * escala, tamMax = 0.06f * escala, c0 = new Color(1f, 0.85f, 0.4f), c1 = new Color(1f, 0.35f, 0.05f), radio = 0.1f, gravedad = -0.05f,
            });
        }

        static void BolaFuego(Transform t, float escala)
        {
            // el núcleo (sigue al proyectil) y las llamas que se quedan atrás
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("punto", 0f, 2.4f), n = 40, vidaMin = 0.12f, vidaMax = 0.22f, velMin = 0f, velMax = 0.1f, mundo = false,
                tamMin = 0.4f * escala, tamMax = 0.55f * escala, c0 = new Color(1f, 0.92f, 0.6f), c1 = new Color(1f, 0.55f, 0.12f), radio = 0.03f,
            });
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 0f, 1.8f), n = 60, vidaMin = 0.25f, vidaMax = 0.45f, velMin = 0.1f, velMax = 0.5f,
                tamMin = 0.3f * escala, tamMax = 0.48f * escala, c0 = new Color(1f, 0.6f, 0.15f), c1 = new Color(0.6f, 0.12f, 0.02f), crece = 0.3f, radio = 0.1f, giro = 0.5f,
            });
            Rastro(t, escala, 0.6f);
            Efectos.Luz(t, t.position, new Color(1f, 0.55f, 0.2f), 1.6f, 3f);
        }

        static void Orbe(Transform t, float escala, Color c)
        {
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("punto", 0f, 2.2f), n = 36, vidaMin = 0.12f, vidaMax = 0.2f, velMin = 0f, velMax = 0f, mundo = false,
                tamMin = 0.32f * escala, tamMax = 0.4f * escala, c0 = Color.Lerp(c, Color.white, 0.6f), c1 = c, radio = 0.01f,
            });
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("estrella", 0f, 2f), n = 26, vidaMin = 0.3f, vidaMax = 0.6f, velMin = 0.1f, velMax = 0.4f,
                tamMin = 0.08f * escala, tamMax = 0.16f * escala, c0 = Color.Lerp(c, Color.white, 0.4f), c1 = c, radio = 0.12f, giro = 0.6f,
            });
            Efectos.Estela(t.gameObject, 0.18f * escala, 0.22f, new Color(c.r, c.g, c.b, 0.6f));
            Efectos.Luz(t, t.position, c, 1.1f, 2.2f);
        }

        static void Canto(Transform t, float escala)
        {
            var c = Tinte("canto");
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("onda", 0f, 1.6f), n = 9, vidaMin = 0.35f, vidaMax = 0.45f, velMin = 0f, velMax = 0f,
                tamMin = 0.25f * escala, tamMax = 0.3f * escala, crece = 3.2f, c0 = Color.Lerp(c, Color.white, 0.5f), c1 = c, alfa0 = 0.9f, alfaMedio = 0.6f, radio = 0.01f,
            });
            Efectos.Continuo(t, t.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("estrella", 0f, 2f), n = 18, vidaMin = 0.3f, vidaMax = 0.6f, velMin = 0.2f, velMax = 0.5f,
                tamMin = 0.07f * escala, tamMax = 0.12f * escala, c0 = Color.white, c1 = c, radio = 0.15f, giro = 0.8f,
            });
        }

        /// <summary>Lo que pasa al llegar: <paramref name="dir"/> es hacia dónde volaba; <paramref name="clavar"/>, si dio en un
        /// edificio o en el suelo (las flechas se quedan clavadas un momento; en una tropa, no).</summary>
        public static void Impacto(string tipo, Vector3 pos, Vector3 dir, Transform padre, bool clavar, float escala = 1f)
        {
            if (!Efectos.Listo) return;
            switch (tipo)
            {
                case "flecha": case "flechaLarga": case "flechaRecurva": case "flechaNilo": case "virote": case "jabalina":
                    {
                        if (clavar)
                        {
                            string pieza = tipo == "virote" ? "Virote" : tipo == "jabalina" ? "Jabalina" : tipo == "flecha" ? "Flecha" : tipo == "flechaLarga" ? "FlechaLarga" : tipo == "flechaRecurva" ? "FlechaRecurva" : "FlechaNilo";
                            var g = new GameObject("Clavada");
                            g.transform.SetParent(padre, false);
                            var d = dir.sqrMagnitude > 1e-4f ? dir.normalized : Vector3.forward;
                            d = (d + Random.insideUnitSphere * 0.12f).normalized;
                            float hunde = tipo == "virote" ? 0.32f : tipo == "jabalina" ? 0.25f : 0.17f;
                            g.transform.position = pos + d * hunde * escala;
                            g.transform.rotation = Quaternion.LookRotation(d);
                            var m = ModeloEdificio.Pieza(g.transform, Archivo, pieza);
                            if (m != null) { m.transform.localScale *= escala; m.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
                            g.AddComponent<Clavada>().Iniciar(tipo == "virote" ? 2.5f : 1.6f);
                        }
                        Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                        {
                            mat = Efectos.Mat("humo", 1f), n = tipo == "virote" ? 7 : 3, vidaMin = 0.25f, vidaMax = 0.45f, velMin = 0.3f, velMax = 0.8f,
                            tamMin = 0.12f, tamMax = 0.22f, c0 = new Color(0.66f, 0.6f, 0.52f), c1 = new Color(0.75f, 0.72f, 0.68f), alfa0 = 0.5f, alfaMedio = 0.3f, crece = 2f, radio = 0.05f, arrastre = 3f,
                        });
                        if (tipo == "virote")
                            Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                            {
                                mat = Efectos.Mat("fragmento", 1f), n = 8, vidaMin = 0.4f, vidaMax = 0.7f, velMin = 1.5f, velMax = 3f, tamMin = 0.06f, tamMax = 0.12f,
                                c0 = new Color(0.5f, 0.36f, 0.22f), c1 = new Color(0.4f, 0.3f, 0.2f), gravedad = 1f, giro = 2f, radio = 0.05f,
                            });
                        break;
                    }
                case "piedra": case "piedraNaval":
                    {
                        bool agua = pos.y < 0.05f && tipo == "piedraNaval";
                        // polvo que se abre a ras de suelo, cascotes que saltan y una marca
                        Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                        {
                            mat = Efectos.Mat("humo", 1f), n = 14, vidaMin = 0.8f, vidaMax = 1.4f, velMin = 1.2f, velMax = 2.4f, tamMin = 0.4f, tamMax = 0.7f,
                            c0 = new Color(0.6f, 0.55f, 0.48f), c1 = new Color(0.72f, 0.69f, 0.64f), alfa0 = 0.75f, alfaMedio = 0.45f, crece = 2.4f,
                            forma = ParticleSystemShapeType.Circle, radio = 0.25f, rotForma = new Vector3(-90, 0, 0), arrastre = 2.5f, subida = 0.25f, giro = 0.15f,
                        });
                        Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                        {
                            mat = Efectos.Mat("fragmento", 1f), n = 14, vidaMin = 0.6f, vidaMax = 1f, velMin = 2f, velMax = 4f, tamMin = 0.06f, tamMax = 0.14f,
                            c0 = new Color(0.45f, 0.42f, 0.38f), c1 = new Color(0.4f, 0.37f, 0.34f), gravedad = 1.4f, giro = 1.5f,
                            forma = ParticleSystemShapeType.Hemisphere, radio = 0.15f, rotForma = new Vector3(-90, 0, 0),
                        });
                        Efectos.PonerCalco(padre, pos, 0.55f * escala, "quemado", new Color(0.55f, 0.5f, 0.45f, 0.55f), 1f, 3f);
                        break;
                    }
                case "fuego": case "bolaFuego":
                    Estallido(padre, pos, escala * (tipo == "fuego" ? 1.2f : 0.9f));
                    break;
                case "cuervo":
                    Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                    {
                        mat = Efectos.Mat("pluma", 1f), n = 9, vidaMin = 0.8f, vidaMax = 1.4f, velMin = 0.6f, velMax = 1.6f, tamMin = 0.12f, tamMax = 0.2f,
                        c0 = new Color(0.1f, 0.1f, 0.12f), c1 = new Color(0.12f, 0.12f, 0.15f), gravedad = 0.15f, giro = 0.8f, arrastre = 2f, ruido = 0.4f,
                    });
                    break;
                case "canto":
                    Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                    {
                        mat = Efectos.Mat("onda", 0f, 1.6f), n = 3, vidaMin = 0.4f, vidaMax = 0.6f, velMin = 0f, velMax = 0f, tamMin = 0.4f, tamMax = 0.6f, crece = 4f,
                        c0 = Color.white, c1 = Tinte("canto"), alfa0 = 0.9f, alfaMedio = 0.5f, radio = 0.01f,
                    });
                    break;
                default:
                    if (tipo != null && tipo.StartsWith("orbe"))
                    {
                        var c = Tinte(tipo);
                        Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                        {
                            mat = Efectos.Mat("punto", 0f, 2.2f), n = 1, vidaMin = 0.25f, vidaMax = 0.25f, velMin = 0, velMax = 0, tamMin = 1.2f, tamMax = 1.2f,
                            c0 = Color.Lerp(c, Color.white, 0.5f), c1 = c, crece = 1.6f, radio = 0.01f,
                        });
                        Efectos.Rafaga(padre, pos, new Efectos.Ajustes
                        {
                            mat = Efectos.Mat("estrella", 0f, 2f), n = 16, vidaMin = 0.4f, vidaMax = 0.8f, velMin = 1f, velMax = 2.4f, tamMin = 0.1f, tamMax = 0.18f,
                            c0 = Color.white, c1 = c, arrastre = 3f, giro = 1f, subida = 0.4f,
                        });
                    }
                    break;
            }
        }

        /// <summary>Un edificio que se viene abajo: nube de polvo que se abre a ras de suelo y sube, cascotes que saltan,
        /// astillas y unas pavesas. <paramref name="tam"/>: lado de la huella en casillas.</summary>
        public static void Derrumbe(Transform padre, Vector3 centro, float tam, bool muro)
        {
            if (!Efectos.Listo) return;
            float k = Mathf.Max(0.6f, tam * (muro ? 0.45f : 0.6f));
            var p = new Vector3(centro.x, 0.1f, centro.z);
            Efectos.Rafaga(padre, p, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 1f), n = Mathf.RoundToInt(10 + tam * 6), vidaMin = 1.4f, vidaMax = 2.4f, velMin = 1f * k, velMax = 2.2f * k,
                tamMin = 0.7f * k, tamMax = 1.2f * k, c0 = new Color(0.55f, 0.5f, 0.44f), c1 = new Color(0.74f, 0.71f, 0.66f), alfa0 = 0.85f, alfaMedio = 0.6f, crece = 2.2f,
                forma = ParticleSystemShapeType.Circle, radio = tam * 0.35f, rotForma = new Vector3(-90, 0, 0), arrastre = 2.2f, subida = 0.35f, giro = 0.12f, max = 80,
            });
            Efectos.Rafaga(padre, p + Vector3.up * tam * 0.4f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 1f), n = Mathf.RoundToInt(4 + tam * 2), vidaMin = 1.8f, vidaMax = 2.8f, velMin = 0.3f, velMax = 0.8f,
                tamMin = 0.9f * k, tamMax = 1.4f * k, c0 = new Color(0.5f, 0.46f, 0.42f), c1 = new Color(0.7f, 0.68f, 0.65f), alfa0 = 0f, alfaMedio = 0.55f, crece = 2f,
                radio = tam * 0.3f, subida = 0.8f, giro = 0.1f,
            });
            Efectos.Rafaga(padre, p + Vector3.up * 0.4f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("fragmento", 1f), n = Mathf.RoundToInt(12 + tam * 5), vidaMin = 0.8f, vidaMax = 1.3f, velMin = 2.5f, velMax = 5f, tamMin = 0.08f, tamMax = 0.2f,
                c0 = new Color(0.48f, 0.44f, 0.4f), c1 = new Color(0.38f, 0.35f, 0.32f), gravedad = 1.5f, giro = 1.5f, forma = ParticleSystemShapeType.Hemisphere,
                radio = tam * 0.3f, rotForma = new Vector3(-90, 0, 0),
            });
            if (!muro)
                Efectos.Rafaga(padre, p + Vector3.up * 0.5f, new Efectos.Ajustes
                {
                    mat = Efectos.Mat("chispa", 0f, 2.2f), n = 18, vidaMin = 0.8f, vidaMax = 1.6f, velMin = 1f, velMax = 2.5f, tamMin = 0.04f, tamMax = 0.07f,
                    c0 = new Color(1f, 0.8f, 0.4f), c1 = new Color(1f, 0.3f, 0.05f), gravedad = -0.1f, ruido = 0.5f, radio = tam * 0.3f,
                });
        }

        /// <summary>El pulso del Círculo de los Nueve: una onda de runas verde que se abre por el suelo hasta su alcance.</summary>
        public static void Pulso(Transform padre, Vector3 centro, float alcance)
        {
            if (!Efectos.Listo) return;
            var c = new Color(0.35f, 0.95f, 0.75f);
            Efectos.Rafaga(padre, new Vector3(centro.x, 0.08f, centro.z), new Efectos.Ajustes
            {
                mat = Efectos.Mat("onda", 0f, 1.8f), n = 1, vidaMin = 0.55f, vidaMax = 0.55f, velMin = 0, velMax = 0, tamMin = 0.6f, tamMax = 0.6f,
                crece = alcance * 2f / 0.6f, c0 = Color.Lerp(c, Color.white, 0.4f), c1 = c, alfa0 = 1f, alfaMedio = 0.8f, radio = 0.01f,
                modo = ParticleSystemRenderMode.HorizontalBillboard,
            });
            Efectos.Rafaga(padre, new Vector3(centro.x, 0.2f, centro.z), new Efectos.Ajustes
            {
                mat = Efectos.Mat("estrella", 0f, 2f), n = 30, vidaMin = 0.5f, vidaMax = 0.9f, velMin = alcance * 0.9f, velMax = alcance * 1.4f, tamMin = 0.12f, tamMax = 0.22f,
                c0 = Color.white, c1 = c, forma = ParticleSystemShapeType.Circle, radio = 0.3f, rotForma = new Vector3(-90, 0, 0), arrastre = 1.5f, giro = 1f, subida = 0.5f,
            });
        }

        /// <summary>Donde da el rayo del Obelisco: chispas y un destello; arriba, otro destello en la punta.</summary>
        public static void Chispazo(Transform padre, Vector3 pos, Vector3 origen, float k)
        {
            if (!Efectos.Listo) return;
            var c = new Color(1f, 0.85f, 0.4f);
            foreach (var (q, t) in new[] { (pos, 1f), (origen, 0.7f) })
                Efectos.Rafaga(padre, q, new Efectos.Ajustes
                {
                    mat = Efectos.Mat("punto", 0f, 2.4f), n = 1, vidaMin = 0.18f, vidaMax = 0.18f, velMin = 0, velMax = 0, tamMin = 0.9f * k * t, tamMax = 0.9f * k * t,
                    c0 = Color.white, c1 = c, crece = 1.5f, radio = 0.01f,
                });
            Efectos.Rafaga(padre, pos, new Efectos.Ajustes
            {
                mat = Efectos.Mat("chispa", 0f, 2.4f), n = Mathf.RoundToInt(8 + 8 * k), vidaMin = 0.2f, vidaMax = 0.45f, velMin = 1.5f, velMax = 3.5f, tamMin = 0.04f, tamMax = 0.07f,
                c0 = Color.white, c1 = c, gravedad = 0.6f, modo = ParticleSystemRenderMode.Stretch, estirar = 0.05f, radio = 0.05f,
            });
        }

        /// <summary>El ácido se come un edificio: humo verdoso que sube de él.</summary>
        public static void Corroer(Transform padre, Vector3 centro, float tam, Color c)
        {
            if (!Efectos.Listo) return;
            Efectos.Rafaga(padre, centro + Vector3.up * 0.6f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 1f), n = 8, vidaMin = 1.6f, vidaMax = 2.6f, velMin = 0.2f, velMax = 0.5f, tamMin = 0.4f, tamMax = 0.8f,
                c0 = new Color(c.r * 0.7f, c.g * 0.8f, c.b * 0.35f), c1 = new Color(0.55f, 0.6f, 0.45f), alfa0 = 0f, alfaMedio = 0.5f, crece = 2.2f,
                radio = tam * 0.35f, subida = 0.6f, giro = 0.2f,
            });
            Efectos.Rafaga(padre, centro + Vector3.up * 0.3f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("burbuja", 0f, 1.6f), n = 14, vidaMin = 0.4f, vidaMax = 0.8f, velMin = 0.3f, velMax = 0.8f, tamMin = 0.06f, tamMax = 0.14f,
                c0 = Color.Lerp(c, Color.white, 0.4f), c1 = c, radio = tam * 0.35f, gravedad = 0.3f,
            });
        }

        /// <summary>Un estallido de fuego: bola que se abre, brasas que saltan, humo que sube y una mancha de hollín.</summary>
        public static void Estallido(Transform padre, Vector3 pos, float k)
        {
            Efectos.Rafaga(padre, pos + Vector3.up * 0.2f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 0f, 2f), n = 18, vidaMin = 0.35f, vidaMax = 0.6f, velMin = 1f * k, velMax = 2.4f * k, tamMin = 0.5f * k, tamMax = 0.9f * k,
                c0 = new Color(1f, 0.85f, 0.45f), c1 = new Color(0.7f, 0.15f, 0.02f), crece = 1.6f, arrastre = 4f, giro = 0.4f, subida = 0.6f,
            });
            Efectos.Rafaga(padre, pos + Vector3.up * 0.2f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("humo", 1f), n = 10, vidaMin = 1.2f, vidaMax = 2f, velMin = 0.4f * k, velMax = 1f * k, tamMin = 0.6f * k, tamMax = 1f * k,
                c0 = new Color(0.2f, 0.18f, 0.16f), c1 = new Color(0.45f, 0.43f, 0.42f), alfa0 = 0f, alfaMedio = 0.55f, crece = 2.2f, arrastre = 2f, subida = 0.9f, giro = 0.2f,
            });
            Efectos.Rafaga(padre, pos + Vector3.up * 0.2f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("chispa", 0f, 2.4f), n = 26, vidaMin = 0.5f, vidaMax = 1.1f, velMin = 2f * k, velMax = 4.5f * k, tamMin = 0.04f, tamMax = 0.08f,
                c0 = new Color(1f, 0.9f, 0.5f), c1 = new Color(1f, 0.35f, 0.05f), gravedad = 0.8f, forma = ParticleSystemShapeType.Hemisphere, radio = 0.1f,
                modo = ParticleSystemRenderMode.Stretch, estirar = 0.06f,
            });
            Efectos.PonerCalco(padre, pos, 0.7f * k, "quemado", new Color(0.3f, 0.26f, 0.22f, 0.8f), 1f, 4f);
            var l = Efectos.Luz(padre, pos + Vector3.up * 0.6f, new Color(1f, 0.55f, 0.2f), 3f * k, 4f * k);
            Apagar.Ya(l.gameObject, 0.5f);
        }
    }

    /// <summary>Gira una piedra o una vasija mientras vuela.</summary>
    public class Rodar : MonoBehaviour
    {
        Transform t; Vector3 eje; float vel;
        public void Iniciar(Transform giro, float vueltas) { t = giro; eje = Random.onUnitSphere; vel = vueltas * 360f; }
        void Update() { if (t != null) t.Rotate(eje, vel * Time.deltaTime, Space.Self); }
    }

    /// <summary>Bate las alas del cuervo.</summary>
    public class AleteoCuervo : MonoBehaviour
    {
        Transform izq, der; Quaternion ri, rd; float fase;
        public void Alas(Transform i, Transform d) { izq = i; der = d; if (i) ri = i.localRotation; if (d) rd = d.localRotation; fase = Random.value * 6f; }
        void Update()
        {
            fase += Time.deltaTime * 15f;
            float a = Mathf.Sin(fase) * 38f + 8f;
            if (izq) izq.localRotation = ri * Quaternion.AngleAxis(-a, Vector3.forward);
            if (der) der.localRotation = rd * Quaternion.AngleAxis(a, Vector3.forward);
        }
    }

    /// <summary>Una flecha clavada: se queda quieta, tiembla al principio y se hunde hasta desaparecer.</summary>
    public class Clavada : MonoBehaviour
    {
        float t, dur; Quaternion r0; Vector3 p0;
        public void Iniciar(float d) { dur = d; r0 = transform.rotation; p0 = transform.position; }
        void Update()
        {
            t += Time.deltaTime;
            float temblor = Mathf.Exp(-t * 9f) * Mathf.Sin(t * 70f) * 5f;
            transform.rotation = r0 * Quaternion.Euler(temblor, 0, 0);
            float fin = Mathf.Clamp01((t - dur * 0.7f) / (dur * 0.3f));
            transform.position = p0 + transform.forward * fin * 0.25f;
            transform.localScale = Vector3.one * (1f - fin * 0.6f);
            if (t >= dur) Destroy(gameObject);
        }
    }
}
