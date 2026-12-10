using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Las pociones de alquimia en la batalla: el frasco modelado (Resources/Modelos/Edificios/pociones.fbx, de
    /// Herramientas/blender_proyectiles.py: Frasco_/Vidrio_/Liquido_&lt;id&gt;) que cae girando, se rompe en esquirlas y salpica,
    /// y la zona de cada efecto: fuego que prende el suelo, círculo de sanación con luciérnagas que suben, sigilo de furia con
    /// brasas en remolino, escarcha que hiela el suelo y encierra las defensas en cristales, charcos de ácido que burbujean y
    /// humean, y la niebla de los oráculos. El círculo de runas sigue marcando el alcance, como en cualquier juego de este tipo.
    /// </summary>
    public static class EfectosPocion
    {
        const string Archivo = "pociones";
        static Material vidrio, hielo;
        static readonly System.Collections.Generic.Dictionary<string, Material> liquidos = new System.Collections.Generic.Dictionary<string, Material>();

        public static bool Hay(Pocion p) => p != null && ModeloEdificio.TienePieza(Archivo, "Frasco_" + p.id);

        static Material MatVidrio()
        {
            if (vidrio != null) return vidrio;
            var sh = Resources.Load<Shader>("Shaders/Vidrio") ?? Shader.Find("SoE/Vidrio");
            if (sh == null) return null;
            vidrio = new Material(sh) { name = "Vidrio" };
            return vidrio;
        }

        /// <summary>Material de hielo (uno nuevo cada vez: se funde por su cuenta).</summary>
        public static Material MatHielo()
        {
            var sh = Resources.Load<Shader>("Shaders/Vidrio") ?? Shader.Find("SoE/Vidrio");
            if (sh == null) return null;
            var m = new Material(sh) { name = "Hielo" };
            m.SetColor("_Color", new Color(0.72f, 0.9f, 1f, 0.55f));
            m.SetColor("_Borde", new Color(0.92f, 0.98f, 1f, 0.9f));
            m.SetFloat("_Facetas", 1f); m.SetFloat("_Dureza", 40f); m.SetFloat("_Brillo", 1.8f);
            return m;
        }

        static Material MatLiquido(Pocion p)
        {
            if (liquidos.TryGetValue(p.id, out var m) && m != null) return m;
            m = Visual.Mat(p.Color, 0.85f, p.Color * 0.65f);
            liquidos[p.id] = m;
            return m;
        }

        /// <summary>El frasco de una poción, de pie, con la base en el origen y <paramref name="alto"/> de alto (en unidades del
        /// padre); null si no está modelado.</summary>
        public static GameObject Frasco(Pocion p, Transform padre, float alto)
        {
            if (!Hay(p) || MatVidrio() == null) return null;
            var g = new GameObject("Frasco " + p.id);
            g.transform.SetParent(padre, false);
            var caja = ModeloEdificio.Caja(Archivo, "Frasco_" + p.id);
            caja.Encapsulate(ModeloEdificio.Caja(Archivo, "Vidrio_" + p.id));
            float k = alto / Mathf.Max(0.01f, caja.max.y);
            var cuerpo = new GameObject("Cuerpo").transform;
            cuerpo.SetParent(g.transform, false);
            cuerpo.localScale = Vector3.one * k;
            var liq = ModeloEdificio.Pieza(cuerpo, Archivo, "Liquido_" + p.id);
            if (liq != null) liq.GetComponent<Renderer>().sharedMaterial = MatLiquido(p);
            ModeloEdificio.Pieza(cuerpo, Archivo, "Frasco_" + p.id);
            var v = ModeloEdificio.Pieza(cuerpo, Archivo, "Vidrio_" + p.id);
            if (v != null)
            {
                var r = v.GetComponent<Renderer>();
                r.sharedMaterial = vidrio;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            return g;
        }

        /// <summary>El frasco que cae en la batalla (girando, con un brillo del color de la poción).</summary>
        public static GameObject FrascoQueCae(Pocion p, Transform padre)
        {
            var g = Frasco(p, padre, 0.75f);
            if (g == null) return null;
            var c = g.transform.GetChild(0);
            c.localPosition = new Vector3(0, -0.37f, 0);       // que gire por su centro
            Efectos.Continuo(g.transform, g.transform.position, new Efectos.Ajustes
            {
                mat = Efectos.Mat("estrella", 0f, 2f), n = 24, vidaMin = 0.3f, vidaMax = 0.5f, velMin = 0f, velMax = 0.2f, tamMin = 0.12f, tamMax = 0.2f,
                c0 = Color.Lerp(p.Color, Color.white, 0.5f), c1 = p.Color, radio = 0.2f, giro = 0.8f,
            });
            return g;
        }

        /// <summary>El frasco se rompe: esquirlas de vidrio, salpicadura del color de la poción y un destello.</summary>
        public static void Romper(Pocion p, Vector3 pos, Transform padre)
        {
            if (!Efectos.Listo) return;
            var c = p.Color;
            Efectos.Rafaga(padre, pos + Vector3.up * 0.25f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("fragmento", 0f, 1.6f), n = 22, vidaMin = 0.5f, vidaMax = 0.9f, velMin = 2f, velMax = 4.5f, tamMin = 0.06f, tamMax = 0.14f,
                c0 = new Color(0.85f, 0.95f, 1f), c1 = new Color(0.7f, 0.85f, 1f), gravedad = 1.3f, giro = 3f, forma = ParticleSystemShapeType.Hemisphere, radio = 0.1f,
            });
            Efectos.Rafaga(padre, pos + Vector3.up * 0.2f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("gota", 0f, 1.6f), n = 34, vidaMin = 0.4f, vidaMax = 0.8f, velMin = 1.5f, velMax = 3.5f, tamMin = 0.08f, tamMax = 0.16f,
                c0 = Color.Lerp(c, Color.white, 0.3f), c1 = c, gravedad = 1.1f, forma = ParticleSystemShapeType.Hemisphere, radio = 0.1f,
                modo = ParticleSystemRenderMode.Stretch, estirar = 0.05f,
            });
            Efectos.Rafaga(padre, pos + Vector3.up * 0.3f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("punto", 0f, 2.2f), n = 1, vidaMin = 0.3f, vidaMax = 0.3f, velMin = 0, velMax = 0, tamMin = 2.2f, tamMax = 2.2f,
                c0 = Color.Lerp(c, Color.white, 0.6f), c1 = c, crece = 1.8f, radio = 0.01f,
            });
        }

        /// <summary>La zona de una poción mientras dura. Devuelve la raíz: Terminar la apaga.</summary>
        public static GameObject Zona(Pocion p, Vector3 pos, float radio, float dur, Transform padre)
        {
            if (!Efectos.Listo) return null;
            var g = new GameObject("Zona " + p.id);
            g.transform.SetParent(padre, false);
            g.transform.position = new Vector3(pos.x, 0, pos.z);
            var t = g.transform;
            var c = p.Color;
            var cl = Color.Lerp(c, Color.white, 0.45f);
            Vector3 Al(float r) { var v = Random.insideUnitCircle * r; return g.transform.position + new Vector3(v.x, 0, v.y); }
            switch (p.efecto)
            {
                case "fuego":
                    {
                        Efectos.PonerCalco(padre, t.position, radio * 1.05f, "quemado", new Color(0.24f, 0.2f, 0.17f, 0.9f), 1f, dur + 5f);   // el hollín se queda
                        Efectos.PonerCalco(t, t.position, radio, "runas_fuego", new Color(1f, 0.55f, 0.15f, 0.9f), 0f, 0, 0.05f, 0.3f, 0.045f, 1.6f);
                        int n = Mathf.Clamp(Mathf.RoundToInt(radio * 2.6f), 5, 10);
                        for (int i = 0; i < n; i++)
                        {
                            var a = i * Mathf.PI * 2 / n + Random.Range(-0.3f, 0.3f);
                            var d = Random.Range(0.25f, 0.85f) * radio;
                            Fuego.Crear(t, new Vector3(Mathf.Cos(a) * d, 0.02f, Mathf.Sin(a) * d), Random.Range(0.18f, 0.3f));
                        }
                        Fuego.Crear(t, new Vector3(0, 0.02f, 0), 0.4f);
                        ModeloProyectil.Estallido(padre, t.position, radio * 0.6f);
                        Efectos.Luz(t, t.position + Vector3.up * 1.2f, new Color(1f, 0.55f, 0.2f), 3f, radio * 2.5f);
                        break;
                    }
                case "cura":
                    Efectos.PonerCalco(t, t.position, radio, "runas_cura", new Color(c.r, c.g, c.b, 0.85f), 0f, 0, 0.04f, 0.15f, 0.04f, 1.5f);
                    Efectos.PonerCalco(t, t.position, radio * 0.9f, "punto", new Color(c.r * 0.6f, c.g * 0.6f, c.b * 0.5f, 0.5f), 0f, 0, 0, 0.2f, 0.038f);
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes      // luciérnagas que suben
                    {
                        mat = Efectos.Mat("chispa", 0f, 2.4f), n = Mathf.RoundToInt(radio * 14), vidaMin = 1.4f, vidaMax = 2.4f, velMin = 0.3f, velMax = 0.8f,
                        tamMin = 0.08f, tamMax = 0.15f, c0 = Color.white, c1 = c, alfa0 = 0f, alfaMedio = 1f, forma = ParticleSystemShapeType.Circle, radio = radio * 0.9f,
                        ruido = 0.4f, subida = 0.4f,
                    });
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes      // destellos en hojas
                    {
                        mat = Efectos.Mat("estrella", 0f, 2f), n = Mathf.RoundToInt(radio * 5), vidaMin = 0.6f, vidaMax = 1f, velMin = 0.1f, velMax = 0.4f,
                        tamMin = 0.15f, tamMax = 0.28f, c0 = cl, c1 = c, alfa0 = 0f, alfaMedio = 1f, forma = ParticleSystemShapeType.Circle, radio = radio * 0.8f, giro = 0.5f, subida = 0.6f,
                    });
                    Efectos.Continuo(t, t.position + Vector3.up * 0.4f, new Efectos.Ajustes     // velo de luz
                    {
                        mat = Efectos.Mat("humo", 0f, 1.2f), n = Mathf.RoundToInt(radio * 3), vidaMin = 1.2f, vidaMax = 1.8f, velMin = 0f, velMax = 0.1f,
                        tamMin = radio * 0.7f, tamMax = radio * 1f, c0 = c, c1 = cl, alfa0 = 0f, alfaMedio = 0.18f, forma = ParticleSystemShapeType.Circle, radio = radio * 0.5f, subida = 0.3f, giro = 0.1f,
                    });
                    Efectos.Luz(t, t.position + Vector3.up * 1f, c, 1.8f, radio * 2.2f);
                    break;
                case "furia":
                    Efectos.PonerCalco(t, t.position, radio, "runas_furia", new Color(c.r, c.g * 0.6f, c.b, 0.95f), 0f, 0, -0.08f, 0.35f, 0.04f, 1.8f);
                    Efectos.PonerCalco(t, t.position, radio * 1.02f, "quemado", new Color(0.35f, 0.08f, 0.25f, 0.35f), 1f, 0, 0, 0, 0.032f);
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes      // brasas que suben en remolino
                    {
                        mat = Efectos.Mat("chispa", 0f, 2.4f), n = Mathf.RoundToInt(radio * 16), vidaMin = 1f, vidaMax = 1.6f, velMin = 0.2f, velMax = 0.5f,
                        tamMin = 0.06f, tamMax = 0.12f, c0 = new Color(1f, 0.6f, 0.9f), c1 = new Color(0.9f, 0.1f, 0.25f), forma = ParticleSystemShapeType.Circle, radio = radio * 0.95f,
                        orbital = 1.2f, subida = 0.9f, mundo = false,
                    });
                    Efectos.Continuo(t, t.position + Vector3.up * 0.2f, new Efectos.Ajustes  // jirones rojos
                    {
                        mat = Efectos.Mat("humo", 0f, 1.5f), n = Mathf.RoundToInt(radio * 4), vidaMin = 0.8f, vidaMax = 1.3f, velMin = 0f, velMax = 0.2f,
                        tamMin = 0.5f, tamMax = 0.9f, c0 = new Color(0.95f, 0.2f, 0.5f), c1 = new Color(0.5f, 0.05f, 0.2f), alfa0 = 0f, alfaMedio = 0.35f,
                        forma = ParticleSystemShapeType.Circle, radio = radio * 0.8f, orbital = 0.8f, subida = 0.5f, mundo = false, giro = 0.4f,
                    });
                    Efectos.Luz(t, t.position + Vector3.up * 1f, new Color(1f, 0.25f, 0.55f), 2f, radio * 2.2f);
                    break;
                case "hielo":
                    Efectos.PonerCalco(t, t.position, radio * 1.1f, "escarcha", new Color(0.85f, 0.95f, 1f, 0.95f), 0f, dur + 1.5f, 0, 0, 0.04f, 1.3f);
                    Efectos.PonerCalco(t, t.position, radio, "runas_hielo", new Color(0.6f, 0.9f, 1f, 0.7f), 0f, 0, 0.03f, 0f, 0.045f, 1.4f);
                    Efectos.Continuo(t, t.position + Vector3.up * 2.2f, new Efectos.Ajustes      // copos que caen
                    {
                        mat = Efectos.Mat("estrella", 0f, 1.6f), n = Mathf.RoundToInt(radio * 10), vidaMin = 1.6f, vidaMax = 2.4f, velMin = 0f, velMax = 0.1f,
                        tamMin = 0.07f, tamMax = 0.14f, c0 = Color.white, c1 = new Color(0.75f, 0.9f, 1f), alfa0 = 0f, alfaMedio = 1f, gravedad = 0.08f,
                        forma = ParticleSystemShapeType.Circle, radio = radio, ruido = 0.3f, giro = 0.3f,
                    });
                    Efectos.Continuo(t, t.position, new Efectos.Ajustes     // vaho frío a ras de suelo
                    {
                        mat = Efectos.Mat("humo", 1f), n = Mathf.RoundToInt(radio * 4), vidaMin = 1.6f, vidaMax = 2.4f, velMin = 0.1f, velMax = 0.3f,
                        tamMin = 0.8f, tamMax = 1.3f, c0 = new Color(0.85f, 0.94f, 1f), c1 = new Color(0.95f, 0.98f, 1f), alfa0 = 0f, alfaMedio = 0.35f,
                        forma = ParticleSystemShapeType.Circle, radio = radio * 0.9f, crece = 1.6f,
                    });
                    Efectos.Luz(t, t.position + Vector3.up * 1f, new Color(0.6f, 0.85f, 1f), 1.6f, radio * 2f);
                    break;
                case "acido":
                    {
                        Efectos.PonerCalco(t, t.position, radio, "runas_acido", new Color(c.r, c.g, c.b * 0.5f, 0.6f), 0f, 3.5f, 0.05f, 0f, 0.045f, 1.4f);
                        for (int i = 0; i < 6; i++)
                        {
                            var q = i == 0 ? t.position : Al(radio * 0.8f);
                            float r = i == 0 ? radio * 0.55f : Random.Range(0.35f, 0.7f) * radio * 0.5f;
                            Efectos.PonerCalco(t, q, r, "charco", new Color(c.r * 0.75f, c.g * 0.85f, c.b * 0.3f, 0.9f), 1f, 4f + Random.value, 0, 0, 0.034f + i * 0.001f);
                            Efectos.PonerCalco(t, q, r * 0.9f, "charco", new Color(c.r * 0.5f, c.g * 0.6f, c.b * 0.2f, 0.6f), 0f, 4f + Random.value, 0, 0.3f, 0.036f + i * 0.001f, 1.4f);
                        }
                        Efectos.Continuo(t, t.position + Vector3.up * 0.05f, new Efectos.Ajustes      // burbujas que revientan
                        {
                            mat = Efectos.Mat("burbuja", 0f, 1.6f), n = Mathf.RoundToInt(radio * 12), vidaMin = 0.3f, vidaMax = 0.6f, velMin = 0.05f, velMax = 0.2f,
                            tamMin = 0.06f, tamMax = 0.16f, c0 = Color.Lerp(c, Color.white, 0.4f), c1 = c, crece = 1.6f, forma = ParticleSystemShapeType.Circle, radio = radio * 0.7f,
                        });
                        Efectos.Continuo(t, t.position + Vector3.up * 0.15f, new Efectos.Ajustes      // vapores corrosivos
                        {
                            mat = Efectos.Mat("humo", 1f), n = Mathf.RoundToInt(radio * 5), vidaMin = 1.2f, vidaMax = 2f, velMin = 0.1f, velMax = 0.3f,
                            tamMin = 0.5f, tamMax = 0.9f, c0 = new Color(c.r * 0.7f, c.g * 0.8f, c.b * 0.35f), c1 = new Color(0.55f, 0.6f, 0.4f), alfa0 = 0f, alfaMedio = 0.45f,
                            forma = ParticleSystemShapeType.Circle, radio = radio * 0.7f, crece = 2.2f, subida = 0.5f, giro = 0.2f,
                        });
                        Efectos.Luz(t, t.position + Vector3.up * 0.8f, new Color(0.7f, 1f, 0.3f), 1.4f, radio * 1.8f);
                        // el ácido no dura: se va solo
                        g.AddComponent<Temporizador>().Iniciar(3.2f, () => Terminar(g));
                        break;
                    }
                case "niebla":
                    Efectos.PonerCalco(t, t.position, radio, "runas_niebla", new Color(c.r, c.g, c.b, 0.8f), 0f, 0, 0.03f, 0.25f, 0.04f, 1.4f);
                    Efectos.Continuo(t, t.position + Vector3.up * 0.4f, new Efectos.Ajustes      // la niebla, espesa
                    {
                        mat = Efectos.Mat("humo", 0.85f, 1.05f), n = Mathf.RoundToInt(radio * 9), vidaMin = 2f, vidaMax = 3f, velMin = 0.05f, velMax = 0.25f,
                        tamMin = 1.2f, tamMax = 2f, c0 = new Color(0.78f, 0.74f, 0.92f), c1 = new Color(0.9f, 0.88f, 0.98f), alfa0 = 0f, alfaMedio = 0.6f,
                        forma = ParticleSystemShapeType.Circle, radio = radio * 0.85f, crece = 1.4f, giro = 0.08f, ruido = 0.3f, subida = 0.15f, max = 120,
                    });
                    Efectos.Continuo(t, t.position + Vector3.up * 0.6f, new Efectos.Ajustes      // destellos dentro
                    {
                        mat = Efectos.Mat("estrella", 0f, 2f), n = Mathf.RoundToInt(radio * 4), vidaMin = 0.6f, vidaMax = 1f, velMin = 0f, velMax = 0.2f,
                        tamMin = 0.12f, tamMax = 0.22f, c0 = Color.white, c1 = c, alfa0 = 0f, alfaMedio = 1f, forma = ParticleSystemShapeType.Circle, radio = radio * 0.8f, giro = 0.5f,
                    });
                    break;
                default:
                    Efectos.PonerCalco(t, t.position, radio, "runas_otra", new Color(c.r, c.g, c.b, 0.8f), 0f, 0, 0.04f, 0.2f);
                    break;
            }
            return g;
        }

        public static void Terminar(GameObject zona) => Apagar.Ya(zona, 0.7f);

        /// <summary>Una defensa helada: cristales de hielo que la encierran (escalados a su huella), que se funden al final.</summary>
        public static GameObject Hielo(Transform padre, Vector3 centro, float tam, float dur)
        {
            var pieza = "Hielo_" + Random.Range(1, 4);
            if (!ModeloEdificio.TienePieza("proyectiles", pieza)) return null;
            var g = new GameObject("Hielo");
            g.transform.SetParent(padre, false);
            g.transform.position = new Vector3(centro.x, 0, centro.z);
            g.transform.rotation = Quaternion.Euler(0, Random.Range(0, 4) * 90f, 0);
            var m = ModeloEdificio.Pieza(g.transform, "proyectiles", pieza);
            if (m == null) { Object.Destroy(g); return null; }
            var mat = MatHielo();
            var r = m.GetComponent<Renderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            // el racimo mide 1 de ancho (radio 0,5) y 1,4 de alto: a la huella del edificio y algo más alto que ancho
            g.transform.localScale = new Vector3(tam * 0.95f, Mathf.Max(1.6f, tam * 0.85f), tam * 0.95f);
            g.AddComponent<Fundir>().Iniciar(mat, dur);
            Efectos.Rafaga(padre, g.transform.position + Vector3.up * 0.8f, new Efectos.Ajustes
            {
                mat = Efectos.Mat("estrella", 0f, 2f), n = 14, vidaMin = 0.5f, vidaMax = 0.9f, velMin = 0.6f, velMax = 1.6f, tamMin = 0.1f, tamMax = 0.2f,
                c0 = Color.white, c1 = new Color(0.6f, 0.85f, 1f), giro = 1f, radio = tam * 0.4f, arrastre = 2f,
            });
            return g;
        }
    }

    /// <summary>El hielo que crece al aparecer y se funde (se hunde y se aclara) al final.</summary>
    public class Fundir : MonoBehaviour
    {
        Material mat; float dur, t; Vector3 esc;
        public void Iniciar(Material m, float d) { mat = m; dur = Mathf.Max(0.5f, d); esc = transform.localScale; transform.localScale = new Vector3(esc.x, 0.01f, esc.z); }
        void Update()
        {
            t += Time.deltaTime;
            float crece = Mathf.Clamp01(t / 0.25f);
            float funde = Mathf.Clamp01((t - (dur - 0.6f)) / 0.6f);
            transform.localScale = new Vector3(esc.x * (1 - funde * 0.15f), esc.y * (1 - (1 - crece) * (1 - crece)) * (1 - funde * 0.7f), esc.z * (1 - funde * 0.15f));
            if (mat != null) mat.SetFloat("_Alfa", 1 - funde);
            if (t >= dur) Destroy(gameObject);
        }
        void OnDestroy() { if (mat != null) Destroy(mat); }
    }

    /// <summary>Llama a algo pasado un tiempo.</summary>
    public class Temporizador : MonoBehaviour
    {
        float t; System.Action accion;
        public void Iniciar(float tiempo, System.Action a) { t = tiempo; accion = a; }
        void Update() { t -= Time.deltaTime; if (t <= 0 && accion != null) { var a = accion; accion = null; a(); } }
    }
}
