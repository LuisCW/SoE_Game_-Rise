using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Un fuego vivo: llamas (lenguas que suben, se mecen y se apagan de amarillo a rojo), un resplandor, chispas que saltan,
    /// humo (solo en los fuegos grandes) y una luz anaranjada que tiembla. Lo ponen los edificios en sus marcas Fuego_* (hogueras,
    /// braseros, antorchas, faros; ver ModeloEdificio.Fuegos y Pieza.llama en blender_imperial.py). Todo se hace por código:
    /// las texturas se dibujan al empezar y las partículas usan el sombreador SoE/Particula.
    /// </summary>
    public class Fuego : MonoBehaviour
    {
        /// <summary>Radio de la base de la llama, en las unidades del padre (el fuego mide unas 2,7 veces de alto).</summary>
        public float radio = 0.1f;

        /// <summary>Cuántos fuegos se han encendido (para la prueba automática).</summary>
        public static int Encendidos { get; private set; }

        const int MaxLuces = 14;
        static int luces;
        static Material matLlama, matBrillo, matChispa, matHumo;

        Light luz;
        float baseLuz, semilla;

        public static Fuego Crear(Transform padre, Vector3 pos, float radio)
        {
            if (!Materiales()) return null;
            var g = new GameObject("Fuego");
            g.transform.SetParent(padre, false);
            g.transform.localPosition = pos;
            var f = g.AddComponent<Fuego>();
            f.radio = Mathf.Max(0.005f, radio);
            Encendidos++;
            return f;
        }

        // en Start, no al crearlo: el edificio aún se escala después (Arquitecto.Ampliar) y el tamaño en el mundo decide
        // si lleva humo y luz
        void Start() => Montar();

        /// <summary>Radio en el mundo del fuego más grande encendido (para la prueba).</summary>
        public static float MayorRadio { get; private set; }

        void Montar()
        {
            float r = radio;
            semilla = Random.value * 100f;
            float escMundo = Mathf.Max(1e-4f, transform.lossyScale.x);
            float rMundo = r * escMundo;
            bool grande = rMundo >= 0.09f;
            MayorRadio = Mathf.Max(MayorRadio, rMundo);

            // las lenguas de fuego
            var llamas = Sistema("Llamas", matLlama, 60);
            {
                var m = llamas.main;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.42f, 0.78f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(2.2f * r, 4.2f * r);
                m.startSize = new ParticleSystem.MinMaxCurve(1.15f * r, 1.75f * r);
                m.startRotation = new ParticleSystem.MinMaxCurve(-0.25f, 0.25f);
                m.startColor = Color.white;
                var e = llamas.emission; e.rateOverTime = grande ? 42f : 24f;
                var s = llamas.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = 9f; s.radius = 0.42f * r; s.rotation = new Vector3(-90, 0, 0);
                var c = llamas.colorOverLifetime; c.enabled = true;
                c.color = Degradado(new[] { (0f, new Color(1f, 0.96f, 0.75f)), (0.35f, new Color(1f, 0.62f, 0.16f)), (0.7f, new Color(0.85f, 0.2f, 0.03f)), (1f, new Color(0.35f, 0.05f, 0.01f)) },
                                    new[] { (0f, 0f), (0.1f, 1f), (0.55f, 0.85f), (1f, 0f) });
                var z = llamas.sizeOverLifetime; z.enabled = true;
                z.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0, 0.65f), new Keyframe(0.22f, 1f), new Keyframe(1f, 0.22f)));
                var n = llamas.noise; n.enabled = true; n.strength = 1.4f * r; n.frequency = 1.6f; n.scrollSpeed = 1.3f; n.damping = true;
                var t = llamas.textureSheetAnimation; t.enabled = true; t.numTilesX = 2; t.numTilesY = 2;
                t.frameOverTime = new ParticleSystem.MinMaxCurve(0f); t.startFrame = new ParticleSystem.MinMaxCurve(0f, 3.99f);
            }

            // el resplandor de la base
            var brillo = Sistema("Resplandor", matBrillo, 8);
            {
                brillo.transform.localPosition = Vector3.up * 0.7f * r;
                var m = brillo.main;
                m.startLifetime = 0.5f; m.startSpeed = 0f; m.startSize = new ParticleSystem.MinMaxCurve(3.4f * r, 4.2f * r);
                m.startColor = new Color(1f, 0.5f, 0.14f, 0.32f);
                var e = brillo.emission; e.rateOverTime = 7f;
                var s = brillo.shape; s.enabled = false;
                var c = brillo.colorOverLifetime; c.enabled = true;
                c.color = Degradado(new[] { (0f, Color.white), (1f, Color.white) }, new[] { (0f, 0f), (0.4f, 1f), (1f, 0f) });
            }

            // chispas
            var chispas = Sistema("Chispas", matChispa, 30);
            {
                var m = chispas.main;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.7f, 1.5f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(3f * r, 7f * r);
                m.startSize = new ParticleSystem.MinMaxCurve(0.09f * r, 0.16f * r);
                m.startColor = new Color(1f, 0.85f, 0.45f);
                m.gravityModifier = -0.02f;
                var e = chispas.emission; e.rateOverTime = grande ? 9f : 2.5f;
                var s = chispas.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = 22f; s.radius = 0.35f * r; s.rotation = new Vector3(-90, 0, 0);
                var c = chispas.colorOverLifetime; c.enabled = true;
                c.color = Degradado(new[] { (0f, new Color(1f, 0.95f, 0.6f)), (0.6f, new Color(1f, 0.5f, 0.1f)), (1f, new Color(0.8f, 0.2f, 0.02f)) },
                                    new[] { (0f, 1f), (0.7f, 0.9f), (1f, 0f) });
                var n = chispas.noise; n.enabled = true; n.strength = 2.2f * r; n.frequency = 2.5f; n.scrollSpeed = 2f;
            }

            // humo: en los fuegos grandes
            if (grande)
            {
                var humo = Sistema("Humo", matHumo, 24);
                humo.transform.localPosition = Vector3.up * 2.2f * r;
                var m = humo.main;
                m.startLifetime = new ParticleSystem.MinMaxCurve(2.6f, 4f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(1.6f * r, 2.6f * r);
                m.startSize = new ParticleSystem.MinMaxCurve(1.4f * r, 2.1f * r);
                m.startRotation = new ParticleSystem.MinMaxCurve(0f, 6.28f);
                m.startColor = new Color(0.32f, 0.3f, 0.29f, 1f);
                var e = humo.emission; e.rateOverTime = 3.2f;
                var s = humo.shape; s.shapeType = ParticleSystemShapeType.Cone; s.angle = 6f; s.radius = 0.3f * r; s.rotation = new Vector3(-90, 0, 0);
                var c = humo.colorOverLifetime; c.enabled = true;
                c.color = Degradado(new[] { (0f, new Color(0.45f, 0.42f, 0.4f)), (1f, new Color(0.75f, 0.74f, 0.73f)) }, new[] { (0f, 0f), (0.15f, 0.42f), (1f, 0f) });
                var z = humo.sizeOverLifetime; z.enabled = true;
                z.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0, 0.6f), new Keyframe(1, 2.6f)));
                var v = humo.velocityOverLifetime; v.enabled = true; v.space = ParticleSystemSimulationSpace.World;
                v.x = new ParticleSystem.MinMaxCurve(0.25f * rMundo, 0.45f * rMundo); v.y = new ParticleSystem.MinMaxCurve(0f, 0f); v.z = new ParticleSystem.MinMaxCurve(0.1f * rMundo, 0.2f * rMundo);
                var rot = humo.rotationOverLifetime; rot.enabled = true; rot.z = new ParticleSystem.MinMaxCurve(-0.4f, 0.4f);
                humo.Play();
            }

            llamas.Play(); brillo.Play(); chispas.Play();

            // la luz, que tiembla (solo los fuegos que alumbran algo y sin pasarse de luces)
            if (rMundo >= 0.07f && luces < MaxLuces)
            {
                var gl = new GameObject("Luz");
                gl.transform.SetParent(transform, false);
                gl.transform.localPosition = Vector3.up * 1.4f * r;
                luz = gl.AddComponent<Light>();
                luz.type = LightType.Point;
                luz.color = new Color(1f, 0.56f, 0.22f);
                luz.range = Mathf.Clamp(rMundo * 16f, 1.2f, 6f);
                baseLuz = grande ? 2.2f : 1.4f;
                luz.intensity = baseLuz;
                luz.shadows = LightShadows.None;
                luz.renderMode = LightRenderMode.Auto;
                luces++;
            }
        }

        void Update()
        {
            if (luz == null) return;
            float t = Time.time * 7f + semilla;
            luz.intensity = baseLuz * (0.78f + 0.3f * Mathf.PerlinNoise(t, semilla) + 0.08f * Mathf.Sin(t * 3.1f));
        }

        void OnDestroy()
        {
            if (luz != null) luces = Mathf.Max(0, luces - 1);
        }

        ParticleSystem Sistema(string nombre, Material mat, int max)
        {
            var g = new GameObject(nombre);
            g.layer = gameObject.layer;
            g.transform.SetParent(transform, false);
            var ps = g.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var m = ps.main;
            m.loop = true; m.prewarm = true; m.playOnAwake = true; m.duration = 2f;
            m.simulationSpace = ParticleSystemSimulationSpace.Local;
            m.scalingMode = ParticleSystemScalingMode.Hierarchy;
            m.maxParticles = max;
            var rend = g.GetComponent<ParticleSystemRenderer>();
            rend.sharedMaterial = mat;
            rend.renderMode = ParticleSystemRenderMode.Billboard;
            rend.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rend.receiveShadows = false;
            rend.sortingFudge = nombre == "Humo" ? 2f : 0f;
            return ps;
        }

        static ParticleSystem.MinMaxGradient Degradado((float t, Color c)[] colores, (float t, float a)[] alfas)
        {
            var g = new Gradient();
            var ck = new GradientColorKey[colores.Length];
            for (int i = 0; i < colores.Length; i++) ck[i] = new GradientColorKey(colores[i].c, colores[i].t);
            var ak = new GradientAlphaKey[alfas.Length];
            for (int i = 0; i < alfas.Length; i++) ak[i] = new GradientAlphaKey(alfas[i].a, alfas[i].t);
            g.SetKeys(ck, ak);
            return new ParticleSystem.MinMaxGradient(g);
        }

        // ── materiales y texturas, dibujados una vez ──
        static bool Materiales()
        {
            if (matLlama != null) return true;
            var sh = Resources.Load<Shader>("Shaders/Particula") ?? Shader.Find("SoE/Particula");
            if (sh == null) { Debug.LogWarning("[SoE] Falta el sombreador SoE/Particula: sin fuego vivo."); return false; }
            Material Nuevo(string n, Texture2D tex, float cubre, float brillo)
            {
                var m = new Material(sh) { name = n, mainTexture = tex };
                m.SetFloat("_Cubre", cubre); m.SetFloat("_Brillo", brillo);
                return m;
            }
            var punto = Punto(32, 2.2f);
            matLlama = Nuevo("Fuego llamas", Lenguas(64), 0f, 1.7f);
            matBrillo = Nuevo("Fuego resplandor", Punto(64, 1.4f), 0f, 1f);
            matChispa = Nuevo("Fuego chispas", punto, 0f, 2.2f);
            matHumo = Nuevo("Fuego humo", Bocanada(64), 1f, 1f);
            return true;
        }

        static Texture2D Nueva(int w, int h)
        {
            return new Texture2D(w, h, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, name = "Fuego" };
        }

        /// <summary>Un punto blando (blanco, el alfa cae hacia el borde).</summary>
        static Texture2D Punto(int n, float dureza)
        {
            var t = Nueva(n, n);
            var px = new Color32[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (x + 0.5f) / n * 2 - 1, dy = (y + 0.5f) / n * 2 - 1;
                    float a = Mathf.Pow(Mathf.Clamp01(1 - Mathf.Sqrt(dx * dx + dy * dy)), dureza);
                    px[y * n + x] = new Color32(255, 255, 255, (byte)(a * 255));
                }
            t.SetPixels32(px); t.Apply(true, true);
            return t;
        }

        /// <summary>Cuatro lenguas de fuego distintas en una rejilla de 2×2: ancha abajo, se afila y ondula hacia arriba, con
        /// el centro más denso y jirones de ruido en los bordes.</summary>
        static Texture2D Lenguas(int celda)
        {
            int n = celda * 2;
            var t = Nueva(n, n);
            var px = new Color32[n * n];
            for (int k = 0; k < 4; k++)
            {
                int ox = (k % 2) * celda, oy = (k / 2) * celda;
                float fase = k * 1.7f, onda = 0.10f + 0.05f * k;
                for (int y = 0; y < celda; y++)
                    for (int x = 0; x < celda; x++)
                    {
                        float v = (y + 0.5f) / celda;               // 0 abajo, 1 arriba
                        float u = (x + 0.5f) / celda * 2 - 1;
                        float centro = onda * Mathf.Sin(v * 5.5f + fase) * v;
                        float ancho = 0.62f * Mathf.Pow(Mathf.Sin(Mathf.PI * Mathf.Min(1f, v * 0.9f + 0.1f)), 0.6f) * (1 - v * 0.72f);
                        float d = Mathf.Abs(u - centro) / Mathf.Max(0.02f, ancho);
                        float ruido = Mathf.PerlinNoise(x * 0.11f + k * 13.1f, y * 0.07f - k * 5.3f);
                        float a = Mathf.Clamp01((1 - d) * 1.6f) * Mathf.Lerp(0.55f, 1.15f, ruido);
                        a *= Mathf.Clamp01(v * 6f) * Mathf.Clamp01((1 - v) * 3f);
                        a = Mathf.Clamp01(a);
                        float blanco = Mathf.Clamp01(1.3f - d * 1.2f);    // el centro, casi blanco
                        byte g = (byte)(Mathf.Lerp(200, 255, blanco)), b = (byte)(Mathf.Lerp(150, 255, blanco));
                        px[(oy + y) * n + ox + x] = new Color32(255, g, b, (byte)(a * 255));
                    }
            }
            t.SetPixels32(px); t.Apply(true, true);
            return t;
        }

        /// <summary>Una bocanada de humo: mancha blanda con nubecillas de ruido.</summary>
        static Texture2D Bocanada(int n)
        {
            var t = Nueva(n, n);
            var px = new Color32[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float dx = (x + 0.5f) / n * 2 - 1, dy = (y + 0.5f) / n * 2 - 1;
                    float d = Mathf.Sqrt(dx * dx + dy * dy);
                    float r = 0.6f * Mathf.PerlinNoise(x * 0.09f, y * 0.09f) + 0.4f * Mathf.PerlinNoise(x * 0.21f + 7, y * 0.21f + 3);
                    float a = Mathf.Clamp01((1 - d) * 1.4f) * Mathf.Lerp(0.35f, 1f, r);
                    byte c = (byte)Mathf.Lerp(200, 255, r);
                    px[y * n + x] = new Color32(c, c, c, (byte)(a * a * 255));
                }
            t.SetPixels32(px); t.Apply(true, true);
            return t;
        }
    }
}
