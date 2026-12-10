using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Piezas de efectos que comparten los proyectiles (ModeloProyectil) y las pociones (EfectosPocion): ráfagas de partículas
    /// que se borran solas, emisores continuos, calcos en el suelo (círculos de runas, quemaduras, escarcha, charcos) y estelas.
    /// Todo por código: las texturas se dibujan la primera vez y las partículas usan el sombreador SoE/Particula (el del fuego):
    /// «cubre» 0 suma luz (chispas, runas que brillan), 1 tapa (humo, hollín).
    /// </summary>
    public static class Efectos
    {
        static Shader sombreador;
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();
        static readonly Dictionary<string, Texture2D> texs = new Dictionary<string, Texture2D>();

        public static bool Listo => Sombreador() != null;

        static Shader Sombreador()
        {
            if (sombreador == null) sombreador = Resources.Load<Shader>("Shaders/Particula") ?? Shader.Find("SoE/Particula");
            return sombreador;
        }

        /// <summary>Material de partículas con una de las texturas de aquí (por nombre: punto, humo, chispa, fragmento, pluma,
        /// estrella, franja, runas_*, quemado, escarcha, charco, onda, gota).</summary>
        public static Material Mat(string textura, float cubre, float brillo = 1f)
        {
            string clave = textura + "|" + cubre + "|" + brillo;
            if (mats.TryGetValue(clave, out var m) && m != null) return m;
            if (Sombreador() == null) return null;
            m = new Material(sombreador) { name = "Efecto " + textura, mainTexture = Tex(textura) };
            m.SetFloat("_Cubre", cubre); m.SetFloat("_Brillo", brillo);
            mats[clave] = m;
            return m;
        }

        // ───────────────────────── partículas ─────────────────────────

        public class Ajustes
        {
            public Material mat;
            public int n = 20;                       // ráfaga: cuántas; continuo: por segundo
            public float vidaMin = 0.4f, vidaMax = 0.8f;
            public float velMin = 1f, velMax = 3f;
            public float tamMin = 0.1f, tamMax = 0.2f;
            public Color c0 = Color.white, c1 = Color.white;
            public float alfa0 = 1f, alfaMedio = 1f;   // alfa al nacer y a mitad de vida (al morir, 0)
            public float crece = 1f;                 // tamaño al morir respecto al de nacer
            public float gravedad;
            public float arrastre;
            public float giro;                       // vueltas por segundo (al azar en los dos sentidos)
            public ParticleSystemShapeType forma = ParticleSystemShapeType.Sphere;
            public float radio = 0.05f, angulo = 25f;
            public Vector3 rotForma = new Vector3(-90, 0, 0);   // los conos, hacia arriba
            public bool mundo = true;                // simular en el mundo (las estelas se quedan atrás)
            public float ruido;
            public float orbital;                    // remolino alrededor del eje vertical
            public float subida;                     // velocidad hacia arriba añadida
            public ParticleSystemRenderMode modo = ParticleSystemRenderMode.Billboard;
            public float estirar = 0f;               // con modo Stretch
            public int max = 200;
        }

        /// <summary>Una ráfaga que nace de golpe y se borra sola.</summary>
        public static ParticleSystem Rafaga(Transform padre, Vector3 pos, Ajustes a)
        {
            var ps = Sistema(padre, pos, a, true);
            if (ps == null) return null;
            var em = ps.emission; em.rateOverTime = 0;
            em.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)a.n) });
            ps.Play();
            return ps;
        }

        /// <summary>Un emisor continuo (lo apaga Apagar o el que lo tenga).</summary>
        public static ParticleSystem Continuo(Transform padre, Vector3 pos, Ajustes a)
        {
            var ps = Sistema(padre, pos, a, false);
            if (ps == null) return null;
            var em = ps.emission; em.rateOverTime = a.n;
            ps.Play();
            return ps;
        }

        static ParticleSystem Sistema(Transform padre, Vector3 pos, Ajustes a, bool unaVez)
        {
            if (a.mat == null) return null;
            var g = new GameObject(unaVez ? "Rafaga" : "Emisor");
            g.transform.SetParent(padre, false);
            g.transform.position = pos;
            if (padre != null) g.layer = padre.gameObject.layer;
            var ps = g.AddComponent<ParticleSystem>();
            ps.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var m = ps.main;
            m.loop = !unaVez; m.duration = unaVez ? 0.1f : 1f; m.playOnAwake = false;
            m.startLifetime = new ParticleSystem.MinMaxCurve(a.vidaMin, a.vidaMax);
            m.startSpeed = new ParticleSystem.MinMaxCurve(a.velMin, a.velMax);
            m.startSize = new ParticleSystem.MinMaxCurve(a.tamMin, a.tamMax);
            m.startRotation = new ParticleSystem.MinMaxCurve(0f, 6.283f);
            m.startColor = Color.white;
            m.gravityModifier = a.gravedad;
            m.simulationSpace = a.mundo ? ParticleSystemSimulationSpace.World : ParticleSystemSimulationSpace.Local;
            m.scalingMode = ParticleSystemScalingMode.Hierarchy;
            m.maxParticles = a.max;
            if (unaVez) m.stopAction = ParticleSystemStopAction.Destroy;
            var s = ps.shape; s.shapeType = a.forma; s.radius = a.radio; s.angle = a.angulo; s.rotation = a.rotForma;
            var c = ps.colorOverLifetime; c.enabled = true;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(a.c0, 0f), new GradientColorKey(a.c1, 1f) },
                       new[] { new GradientAlphaKey(a.alfa0, 0f), new GradientAlphaKey(a.alfaMedio, 0.45f), new GradientAlphaKey(0f, 1f) });
            c.color = new ParticleSystem.MinMaxGradient(gr);
            if (Mathf.Abs(a.crece - 1f) > 0.01f)
            {
                var z = ps.sizeOverLifetime; z.enabled = true;
                z.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0, 1f), new Keyframe(1, a.crece)));
            }
            if (a.arrastre > 0) { var l = ps.limitVelocityOverLifetime; l.enabled = true; l.limit = new ParticleSystem.MinMaxCurve(100f); l.dampen = 0f; l.drag = new ParticleSystem.MinMaxCurve(a.arrastre); }
            if (a.giro != 0) { var r = ps.rotationOverLifetime; r.enabled = true; r.z = new ParticleSystem.MinMaxCurve(-a.giro * 6.283f, a.giro * 6.283f); }
            if (a.ruido > 0) { var n = ps.noise; n.enabled = true; n.strength = a.ruido; n.frequency = 1.2f; n.scrollSpeed = 0.8f; n.damping = true; }
            if (a.orbital != 0 || a.subida != 0)
            {
                var v = ps.velocityOverLifetime; v.enabled = true; v.space = ParticleSystemSimulationSpace.Local;
                v.x = new ParticleSystem.MinMaxCurve(0f); v.z = new ParticleSystem.MinMaxCurve(0f);
                v.y = new ParticleSystem.MinMaxCurve(a.subida);
                if (a.orbital != 0) { v.orbitalY = new ParticleSystem.MinMaxCurve(a.orbital); v.radial = new ParticleSystem.MinMaxCurve(0f); }
            }
            var rend = g.GetComponent<ParticleSystemRenderer>();
            rend.sharedMaterial = a.mat;
            rend.renderMode = a.modo;
            if (a.modo == ParticleSystemRenderMode.Stretch) { rend.lengthScale = 1f; rend.velocityScale = a.estirar; }
            rend.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            rend.receiveShadows = false;
            return ps;
        }

        // ───────────────────────── calcos en el suelo ─────────────────────────

        /// <summary>Un calco plano sobre el suelo (no proyecta: el solar de la batalla es llano), que aparece, puede girar y
        /// latir, y se apaga con Apagar o al cumplir <paramref name="dur"/> (0: hasta que lo apaguen).</summary>
        public static Calco PonerCalco(Transform padre, Vector3 pos, float radio, string textura, Color color, float cubre, float dur = 0,
                                       float giro = 0, float latido = 0, float alto = 0.035f, float brillo = 1f)
        {
            var mat = Mat(textura, cubre, brillo);
            if (mat == null) return null;
            var g = new GameObject("Calco " + textura);
            g.transform.SetParent(padre, false);
            g.transform.position = new Vector3(pos.x, alto, pos.z);
            g.transform.rotation = Quaternion.Euler(0, Random.Range(0f, 360f), 0);
            if (padre != null) g.layer = padre.gameObject.layer;
            var me = new Mesh { name = "Calco" };
            me.vertices = new[] { new Vector3(-radio, 0, -radio), new Vector3(radio, 0, -radio), new Vector3(radio, 0, radio), new Vector3(-radio, 0, radio) };
            me.uv = new[] { new Vector2(0, 0), new Vector2(1, 0), new Vector2(1, 1), new Vector2(0, 1) };
            me.triangles = new[] { 0, 2, 1, 0, 3, 2 };
            me.colors = new[] { color, color, color, color };
            me.RecalculateBounds();
            g.AddComponent<MeshFilter>().sharedMesh = me;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = false;
            var c = g.AddComponent<Calco>();
            c.Iniciar(me, color, dur, giro, latido);
            return c;
        }

        // ───────────────────────── estelas ─────────────────────────

        public static TrailRenderer Estela(GameObject g, float ancho, float tiempo, Color c, float cubre = 0f)
        {
            var mat = Mat("franja", cubre);
            if (mat == null) return null;
            var t = g.AddComponent<TrailRenderer>();
            t.sharedMaterial = mat;
            t.time = tiempo;
            t.minVertexDistance = 0.08f;
            t.widthCurve = new AnimationCurve(new Keyframe(0, 1f), new Keyframe(1, 0.1f));
            t.widthMultiplier = ancho;
            var gr = new Gradient();
            gr.SetKeys(new[] { new GradientColorKey(c, 0), new GradientColorKey(c, 1) }, new[] { new GradientAlphaKey(c.a, 0), new GradientAlphaKey(0, 1) });
            t.colorGradient = gr;
            t.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            t.receiveShadows = false;
            t.textureMode = LineTextureMode.Stretch;
            t.alignment = LineAlignment.View;
            return t;
        }

        public static Light Luz(Transform padre, Vector3 pos, Color c, float intensidad, float alcance)
        {
            var g = new GameObject("Luz efecto");
            g.transform.SetParent(padre, false);
            g.transform.position = pos;
            var l = g.AddComponent<Light>();
            l.type = LightType.Point; l.color = c; l.intensity = intensidad; l.range = alcance; l.shadows = LightShadows.None;
            return l;
        }

        // ───────────────────────── texturas ─────────────────────────

        public static Texture2D Tex(string nombre)
        {
            if (texs.TryGetValue(nombre, out var t) && t != null) return t;
            switch (nombre)
            {
                case "punto": t = Dibujar(64, (u, v) => { float d = Radio(u, v); float a = Mathf.Pow(Mathf.Clamp01(1 - d), 2f); return new Color(1, 1, 1, a); }); break;
                case "chispa": t = Dibujar(32, (u, v) => { float d = Radio(u, v); float a = Mathf.Pow(Mathf.Clamp01(1 - d), 3.5f); return new Color(1, 1, 1, a); }); break;
                case "humo": t = Humo(64); break;
                case "estrella": t = Dibujar(64, (u, v) => { float x = Mathf.Abs(u * 2 - 1), y = Mathf.Abs(v * 2 - 1); float a = Mathf.Clamp01(1 - (x * 6f + y * 0.9f)) + Mathf.Clamp01(1 - (y * 6f + x * 0.9f)) + Mathf.Pow(Mathf.Clamp01(1 - Radio(u, v) * 1.6f), 3); return new Color(1, 1, 1, Mathf.Clamp01(a)); }); break;
                case "fragmento": t = Fragmento(64); break;
                case "pluma": t = Pluma(64); break;
                case "franja": t = Dibujar(32, (u, v) => { float a = Mathf.Pow(Mathf.Sin(v * Mathf.PI), 1.6f); return new Color(1, 1, 1, a); }); break;
                case "gota": t = Dibujar(32, (u, v) => { float x = u * 2 - 1, y = v * 2 - 1; float d = Mathf.Sqrt(x * x + (y + 0.2f) * (y + 0.2f) * 1.6f); float a = Mathf.Clamp01((1 - d) * 3f); float bri = Mathf.Clamp01(1 - Vector2.Distance(new Vector2(x, y), new Vector2(-0.3f, 0.25f)) * 3f); return new Color(0.75f + bri * 0.25f, 0.75f + bri * 0.25f, 0.75f + bri * 0.25f, a); }); break;
                case "onda": t = Dibujar(128, (u, v) => { float d = Radio(u, v); float a = Mathf.Pow(Mathf.Clamp01(1 - Mathf.Abs(d - 0.85f) * 9f), 1.5f) + 0.5f * Mathf.Pow(Mathf.Clamp01(1 - Mathf.Abs(d - 0.7f) * 14f), 2); return new Color(1, 1, 1, Mathf.Clamp01(a)); }); break;
                case "quemado": t = Quemado(256); break;
                case "escarcha": t = Escarcha(256); break;
                case "charco": t = Charco(256); break;
                case "burbuja": t = Dibujar(32, (u, v) => { float d = Radio(u, v); float a = Mathf.Clamp01(1 - Mathf.Abs(d - 0.8f) * 7f) * 0.9f + Mathf.Clamp01(1 - Vector2.Distance(new Vector2(u, v), new Vector2(0.35f, 0.65f)) * 9f); return new Color(1, 1, 1, Mathf.Clamp01(a)); }); break;
                default:
                    if (nombre.StartsWith("runas_")) t = Runas(256, nombre.Substring(6));
                    else t = Tex("punto");
                    break;
            }
            t.name = "Efecto " + nombre;
            texs[nombre] = t;
            return t;
        }

        static float Paso(float borde, float x) => x >= borde ? 1f : 0f;

        static float Radio(float u, float v) { float x = u * 2 - 1, y = v * 2 - 1; return Mathf.Sqrt(x * x + y * y); }

        static Texture2D Dibujar(int n, System.Func<float, float, Color> f)
        {
            var t = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                    px[y * n + x] = f((x + 0.5f) / n, (y + 0.5f) / n);
            t.SetPixels(px); t.Apply(true, true);
            return t;
        }

        static Texture2D Humo(int n) => Dibujar(n, (u, v) =>
        {
            float d = Radio(u, v);
            float r = 0.6f * Mathf.PerlinNoise(u * 5.8f, v * 5.8f) + 0.4f * Mathf.PerlinNoise(u * 13f + 7, v * 13f + 3);
            float a = Mathf.Clamp01((1 - d) * 1.4f) * Mathf.Lerp(0.35f, 1f, r);
            float c = Mathf.Lerp(0.78f, 1f, r);
            return new Color(c, c, c, a * a);
        });

        static Texture2D Fragmento(int n) => Dibujar(n, (u, v) =>
        {
            // un triángulo alargado con un canto brillante
            var p = new Vector2(u, v);
            Vector2 a = new Vector2(0.5f, 0.95f), b = new Vector2(0.22f, 0.1f), c = new Vector2(0.75f, 0.2f);
            float d1 = Lado(p, a, b), d2 = Lado(p, b, c), d3 = Lado(p, c, a);
            float dentro = Mathf.Min(d1, Mathf.Min(d2, d3));
            if (dentro < 0) return new Color(1, 1, 1, 0);
            float borde = Mathf.Clamp01(1 - dentro * 22f);
            float c0 = 0.65f + 0.35f * borde;
            return new Color(c0, c0, c0, Mathf.Clamp01(dentro * 40f) * (0.55f + 0.45f * borde));
        });

        static float Lado(Vector2 p, Vector2 a, Vector2 b)
        {
            var e = b - a; var nrm = new Vector2(-e.y, e.x).normalized;
            return Vector2.Dot(p - a, nrm) * -1f;
        }

        static Texture2D Pluma(int n) => Dibujar(n, (u, v) =>
        {
            float x = u * 2 - 1, y = v;
            float ancho = 0.42f * Mathf.Sin(Mathf.PI * Mathf.Clamp01(y * 1.05f)) * (1 - y * 0.3f);
            float d = Mathf.Abs(x + 0.08f * Mathf.Sin(y * 3f));
            float barbas = 0.75f + 0.25f * Mathf.Sin((y * 30f + d * 12f));
            float a = Mathf.Clamp01((ancho - d) * 12f) * barbas;
            float raquis = Mathf.Clamp01(1 - d * 30f) * 0.6f;
            float c = 0.8f + raquis * 0.2f;
            return new Color(c, c, c, Mathf.Clamp01(a + raquis * Paso(0.02f, y)));
        });

        static Texture2D Quemado(int n) => Dibujar(n, (u, v) =>
        {
            float x = u * 2 - 1, y = v * 2 - 1;
            float ang = Mathf.Atan2(y, x);
            float d = Mathf.Sqrt(x * x + y * y);
            float borde = 0.72f + 0.18f * Mathf.PerlinNoise(Mathf.Cos(ang) * 2.2f + 5, Mathf.Sin(ang) * 2.2f + 5) + 0.06f * Mathf.Sin(ang * 9);
            float r = Mathf.PerlinNoise(u * 9f, v * 9f) * 0.6f + Mathf.PerlinNoise(u * 23f + 3, v * 23f + 9) * 0.4f;
            float a = Mathf.Clamp01((borde - d) * 4f) * Mathf.Lerp(0.55f, 1f, r);
            // vetas de ceniza clara y el centro más negro
            float c = Mathf.Lerp(0.05f, 0.25f, r) * (0.6f + d * 0.6f);
            return new Color(c, c * 0.92f, c * 0.85f, a);
        });

        static Texture2D Escarcha(int n)
        {
            var rnd = new System.Random(5);
            var px = new float[n * n];
            // ramas de cristal que salen del centro, con ramitas a 60°
            void Raya(Vector2 a, Vector2 b, float w, float k)
            {
                int pasos = Mathf.CeilToInt(Vector2.Distance(a, b) * n * 1.5f);
                for (int i = 0; i <= pasos; i++)
                {
                    var p = Vector2.Lerp(a, b, i / (float)pasos);
                    int cx = Mathf.RoundToInt(p.x * n), cy = Mathf.RoundToInt(p.y * n);
                    int R = Mathf.CeilToInt(w * n) + 1;
                    for (int y = cy - R; y <= cy + R; y++)
                        for (int x = cx - R; x <= cx + R; x++)
                        {
                            if (x < 0 || y < 0 || x >= n || y >= n) continue;
                            float dd = Mathf.Sqrt((x - p.x * n) * (x - p.x * n) + (y - p.y * n) * (y - p.y * n)) / (w * n);
                            px[y * n + x] = Mathf.Max(px[y * n + x], Mathf.Clamp01(1 - dd) * k);
                        }
                }
            }
            var c0 = new Vector2(0.5f, 0.5f);
            for (int r = 0; r < 14; r++)
            {
                float a = r * Mathf.PI * 2 / 14 + (float)rnd.NextDouble() * 0.3f;
                var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                float L = 0.3f + 0.17f * (float)rnd.NextDouble();
                Raya(c0 + dir * 0.04f, c0 + dir * L, 0.009f, 1f);
                for (int k = 1; k < 5; k++)
                {
                    var base_ = c0 + dir * L * k / 5f;
                    float l2 = L * 0.28f * (1 - k / 6f);
                    foreach (float s in new[] { -1f, 1f })
                    {
                        float b = a + s * Mathf.PI / 3;
                        Raya(base_, base_ + new Vector2(Mathf.Cos(b), Mathf.Sin(b)) * l2, 0.006f, 0.8f);
                    }
                }
            }
            var t = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp };
            var col = new Color[n * n];
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    float u = (x + 0.5f) / n, v = (y + 0.5f) / n, d = Radio(u, v);
                    float velo = Mathf.Clamp01((0.95f - d) * 3f) * (0.25f + 0.25f * Mathf.PerlinNoise(u * 14, v * 14));
                    float a = Mathf.Clamp01(px[y * n + x] * Mathf.Clamp01((1 - d) * 2.5f) + velo);
                    col[y * n + x] = new Color(1, 1, 1, a);
                }
            t.SetPixels(col); t.Apply(true, true);
            return t;
        }

        static Texture2D Charco(int n) => Dibujar(n, (u, v) =>
        {
            float x = u * 2 - 1, y = v * 2 - 1;
            float ang = Mathf.Atan2(y, x);
            float d = Mathf.Sqrt(x * x + y * y);
            float borde = 0.62f + 0.22f * Mathf.PerlinNoise(Mathf.Cos(ang) * 1.6f + 11, Mathf.Sin(ang) * 1.6f + 2) + 0.08f * Mathf.Sin(ang * 5 + 1);
            float a = Mathf.Clamp01((borde - d) * 9f);
            // el borde más claro (espuma) y burbujitas
            float espuma = Mathf.Clamp01(1 - Mathf.Abs(borde - d - 0.04f) * 18f);
            float burb = Paso(0.78f, Mathf.PerlinNoise(u * 26f, v * 26f)) * 0.5f;
            float c = 0.7f + espuma * 0.3f + burb * 0.2f;
            return new Color(c, c, c, a * (0.75f + espuma * 0.25f));
        });

        /// <summary>Un círculo de runas: doble aro, una banda de signos y, en el centro, una figura propia de cada poción.</summary>
        static Texture2D Runas(int n, string figura)
        {
            var rnd = new System.Random(figura.GetHashCode());
            const int signos = 18;
            // cada signo: tres trazos al azar en su casilla
            var trazos = new Vector4[signos * 3];
            for (int i = 0; i < trazos.Length; i++)
                trazos[i] = new Vector4((float)rnd.NextDouble(), (float)rnd.NextDouble(), (float)rnd.NextDouble(), (float)rnd.NextDouble());
            return Dibujar(n, (u, v) =>
            {
                float x = u * 2 - 1, y = v * 2 - 1;
                float d = Mathf.Sqrt(x * x + y * y);
                float ang = Mathf.Atan2(y, x); if (ang < 0) ang += Mathf.PI * 2;
                float a = 0;
                a = Mathf.Max(a, Mathf.Clamp01(1 - Mathf.Abs(d - 0.95f) * 70f));          // aro de fuera
                a = Mathf.Max(a, Mathf.Clamp01(1 - Mathf.Abs(d - 0.76f) * 90f) * 0.9f);   // aro de dentro
                a = Mathf.Max(a, Mathf.Clamp01(1 - Mathf.Abs(d - 0.985f) * 120f) * 0.6f);
                if (d > 0.79f && d < 0.92f)        // banda de signos
                {
                    float s = ang / (Mathf.PI * 2) * signos; int k = Mathf.FloorToInt(s);
                    float lu = s - k, lv = (d - 0.79f) / 0.13f;
                    if (lu > 0.18f && lu < 0.82f)
                    {
                        var p = new Vector2((lu - 0.18f) / 0.64f, lv);
                        for (int j = 0; j < 3; j++)
                        {
                            var t4 = trazos[(k % signos) * 3 + j];
                            var A = new Vector2(t4.x, t4.y); var B = new Vector2(t4.z, t4.w);
                            a = Mathf.Max(a, Mathf.Clamp01(1 - DistSeg(p, A, B) * 11f) * 0.95f);
                        }
                    }
                }
                if (d < 0.76f)
                {
                    float f = 0;
                    switch (figura)
                    {
                        case "cura":       // flor de seis pétalos (la semilla de la vida)
                            for (int i = 0; i < 6; i++)
                            {
                                float an = i * Mathf.PI / 3;
                                var c = new Vector2(Mathf.Cos(an), Mathf.Sin(an)) * 0.32f;
                                f = Mathf.Max(f, Mathf.Clamp01(1 - Mathf.Abs(Vector2.Distance(new Vector2(x, y), c) - 0.32f) * 60f));
                            }
                            f = Mathf.Max(f, Mathf.Clamp01(1 - Mathf.Abs(d - 0.32f) * 60f));
                            break;
                        case "furia":      // estrella de ocho puntas afiladas
                            {
                                float r8 = 0.28f + 0.4f * Mathf.Pow(Mathf.Abs(Mathf.Cos(ang * 4f)), 6f);
                                f = Mathf.Clamp01(1 - Mathf.Abs(d - r8) * 45f);
                                f = Mathf.Max(f, Mathf.Clamp01(1 - Mathf.Abs(d - 0.2f) * 60f));
                            }
                            break;
                        case "niebla":     // el ojo de los oráculos
                            {
                                float ojo = Mathf.Abs(y) - 0.42f * Mathf.Sqrt(Mathf.Clamp01(1 - (x / 0.62f) * (x / 0.62f)));
                                f = Mathf.Clamp01(1 - Mathf.Abs(ojo) * 45f) * Paso(Mathf.Abs(x), 0.62f);
                                f = Mathf.Max(f, Mathf.Clamp01(1 - Mathf.Abs(d - 0.18f) * 50f));
                                f = Mathf.Max(f, Mathf.Clamp01((0.09f - d) * 40f));
                            }
                            break;
                        case "fuego":      // triángulo hacia arriba con su llama
                            for (int i = 0; i < 3; i++)
                            {
                                float a0 = Mathf.PI / 2 + i * Mathf.PI * 2 / 3, a1 = a0 + Mathf.PI * 2 / 3;
                                f = Mathf.Max(f, Mathf.Clamp01(1 - DistSeg(new Vector2(x, y), new Vector2(Mathf.Cos(a0), Mathf.Sin(a0)) * 0.62f, new Vector2(Mathf.Cos(a1), Mathf.Sin(a1)) * 0.62f) * 55f));
                            }
                            break;
                        default:           // hexagrama
                            for (int i = 0; i < 6; i++)
                            {
                                float a0 = i * Mathf.PI / 3, a1 = a0 + Mathf.PI * 2 / 3;
                                f = Mathf.Max(f, Mathf.Clamp01(1 - DistSeg(new Vector2(x, y), new Vector2(Mathf.Cos(a0), Mathf.Sin(a0)) * 0.7f, new Vector2(Mathf.Cos(a1), Mathf.Sin(a1)) * 0.7f) * 55f));
                            }
                            break;
                    }
                    a = Mathf.Max(a, f * 0.85f);
                    a = Mathf.Max(a, Mathf.Clamp01(0.76f - d) * 0.25f);      // un velo suave dentro
                }
                return new Color(1, 1, 1, Mathf.Clamp01(a) * Mathf.Clamp01((1 - d) * 25f));
            });
        }

        static float DistSeg(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a; float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(1e-6f, ab.sqrMagnitude));
            return Vector2.Distance(p, a + ab * t);
        }
    }

    /// <summary>Un calco en el suelo: aparece, gira, late y se apaga.</summary>
    public class Calco : MonoBehaviour
    {
        Mesh malla; Color color; float dur, giro, latido, t, fuera = -1, aparecer = 0.25f;
        static readonly Color[] cs = new Color[4];

        public void Iniciar(Mesh m, Color c, float duracion, float vueltas, float lat) { malla = m; color = c; dur = duracion; giro = vueltas; latido = lat; Pintar(0); }

        /// <summary>Se apaga en <paramref name="tiempo"/> segundos y se borra.</summary>
        public void Apagar(float tiempo) { if (fuera < 0) { fuera = Mathf.Max(0.05f, tiempo); dur = t + fuera; } }

        void Update()
        {
            t += Time.deltaTime;
            if (giro != 0) transform.Rotate(0, giro * 360f * Time.deltaTime, 0, Space.World);
            float k = Mathf.Clamp01(t / aparecer);
            if (dur > 0)
            {
                float queda = dur - t;
                float apagado = fuera > 0 ? fuera : Mathf.Min(0.6f, dur * 0.35f);
                k *= Mathf.Clamp01(queda / apagado);
                if (queda <= 0) { Destroy(gameObject); return; }
            }
            if (latido > 0) k *= 1f - latido * 0.5f * (1 + Mathf.Sin(t * 5f));
            Pintar(k);
        }

        void Pintar(float k)
        {
            if (malla == null) return;
            var c = color; c.a = color.a * k;
            cs[0] = cs[1] = cs[2] = cs[3] = c;
            malla.colors = cs;
        }

        void OnDestroy() { if (malla != null) Destroy(malla); }
    }

    /// <summary>Apaga un efecto compuesto: deja de emitir sus partículas, apaga sus calcos y sus luces y lo borra.</summary>
    public class Apagar : MonoBehaviour
    {
        float t, dur = 1f; Light[] luces; float[] l0;

        public static void Ya(GameObject g, float dur = 0.8f)
        {
            if (g == null) return;
            var a = g.GetComponent<Apagar>();
            if (a == null) a = g.AddComponent<Apagar>();
            a.dur = dur; a.t = 0;
            foreach (var ps in g.GetComponentsInChildren<ParticleSystem>()) { var e = ps.emission; e.enabled = false; }
            foreach (var c in g.GetComponentsInChildren<Calco>()) c.Apagar(dur);
            foreach (var f in g.GetComponentsInChildren<Fuego>()) { foreach (var ps in f.GetComponentsInChildren<ParticleSystem>()) { var e = ps.emission; e.enabled = false; } }
            a.luces = g.GetComponentsInChildren<Light>();
            a.l0 = new float[a.luces.Length];
            for (int i = 0; i < a.luces.Length; i++) a.l0[i] = a.luces[i].intensity;
        }

        void Update()
        {
            t += Time.deltaTime;
            float k = 1 - Mathf.Clamp01(t / dur);
            if (luces != null) for (int i = 0; i < luces.Length; i++) if (luces[i] != null) luces[i].intensity = l0[i] * k;
            if (t >= dur + 1.6f) Destroy(gameObject);       // lo que queda de las partículas se acaba de ir
        }
    }
}
