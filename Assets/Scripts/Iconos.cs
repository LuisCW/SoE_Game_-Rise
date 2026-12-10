using System;
using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Iconos dibujados por código, como los de los juegos de móvil: formas vectoriales (campos de distancia) con
    /// contorno oscuro, degradado, bisel con luz desde arriba a la izquierda, brillo y sombra. No hacen falta modelos
    /// ni imágenes: espadas, martillo, escudo, copa, recursos, candado, corazón… Se generan la primera vez que se piden.
    /// </summary>
    public static class Iconos
    {
        const int Tam = 128;
        static readonly Dictionary<string, Texture2D> cache = new Dictionary<string, Texture2D>();

        class Capa
        {
            public Func<Vector2, float> sd;
            public Color a, b;            // degradado de arriba abajo
            public float contorno = 0.024f;
            public Color borde = Oscuro;
            public float bisel = 1f, brillo = 0.3f;
        }

        static readonly Color Oscuro = new Color(0.11f, 0.065f, 0.035f);

        // paleta
        static readonly Color[] Acero = { new Color(0.98f, 0.99f, 1f), new Color(0.52f, 0.57f, 0.68f) };
        static readonly Color[] Oro = { new Color(1f, 0.93f, 0.5f), new Color(0.86f, 0.5f, 0.06f) };
        static readonly Color[] Cuero = { new Color(0.62f, 0.37f, 0.18f), new Color(0.35f, 0.18f, 0.08f) };
        static readonly Color[] Madera = { new Color(0.78f, 0.52f, 0.28f), new Color(0.46f, 0.27f, 0.12f) };
        static readonly Color[] Rojo = { new Color(1f, 0.45f, 0.34f), new Color(0.66f, 0.08f, 0.05f) };
        static readonly Color[] Verde = { new Color(0.66f, 0.98f, 0.4f), new Color(0.18f, 0.52f, 0.08f) };
        static readonly Color[] Azul = { new Color(0.55f, 0.82f, 1f), new Color(0.1f, 0.32f, 0.82f) };
        static readonly Color[] Crema = { new Color(1f, 0.98f, 0.9f), new Color(0.86f, 0.75f, 0.56f) };
        static readonly Color[] Piedra = { new Color(0.9f, 0.87f, 0.8f), new Color(0.56f, 0.52f, 0.47f) };
        static readonly Color[] Blanco = { Color.white, new Color(0.82f, 0.84f, 0.9f) };
        static readonly Color[] Morado = { new Color(0.9f, 0.62f, 1f), new Color(0.45f, 0.14f, 0.72f) };

        /// <summary>El icono con ese nombre (128×128, fondo transparente). Si no existe, un círculo con interrogación.</summary>
        public static Texture2D Get(string nombre)
        {
            if (string.IsNullOrEmpty(nombre)) return null;
            if (cache.TryGetValue(nombre, out var t)) return t;
            // primero, los iconos con relieve hechos a partir de game-icons.net (Herramientas/iconos_3d.py) o los que
            // el autor deje en una carpeta «Iconos» junto al ejecutable; si no hay, se dibuja por código
            t = Externo(nombre);
            if (t != null) { cache[nombre] = t; return t; }
            List<Capa> capas;
            try { capas = Definir(nombre); }
            catch (Exception ex) { Debug.LogWarning("[SoE] Icono «" + nombre + "»: " + ex.Message); capas = null; }
            t = capas == null ? null : Pintar(capas);
            cache[nombre] = t;
            return t;
        }

        /// <summary>Desactiva los iconos de imagen (para comparar con los dibujados por código).</summary>
        public static bool SoloCodigo;

        static Texture2D Externo(string nombre)
        {
            if (SoloCodigo) return null;
            try
            {
                string ruta = System.IO.Path.Combine(Application.dataPath, "..", "Iconos", nombre + ".png");
                if (System.IO.File.Exists(ruta))
                {
                    var t = new Texture2D(2, 2, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear };
                    if (t.LoadImage(System.IO.File.ReadAllBytes(ruta))) return t;
                }
            }
            catch { }
            return Resources.Load<Texture2D>("Iconos/" + nombre);
        }

        // ───────────────────────── pintar ─────────────────────────

        static Texture2D Pintar(List<Capa> capas)
        {
            int n = Tam;
            var px = new Color[n * n];
            int k = capas.Count;
            // límites verticales de cada capa (para su degradado)
            var y0 = new float[k];
            var y1 = new float[k];
            for (int i = 0; i < k; i++)
            {
                float mn = 1, mx = 0;
                for (int gy = 0; gy < 48; gy++)
                    for (int gx = 0; gx < 48; gx++)
                    {
                        var p = new Vector2((gx + 0.5f) / 48, (gy + 0.5f) / 48);
                        if (capas[i].sd(p) < 0) { mn = Mathf.Min(mn, p.y); mx = Mathf.Max(mx, p.y); }
                    }
                if (mx < mn) { mn = 0; mx = 1; }
                y0[i] = mn - 0.02f; y1[i] = mx + 0.02f;
            }
            var luzDir = new Vector2(-0.5f, 0.86f).normalized;
            var sombraDesp = new Vector2(-0.012f, 0.03f);
            float e = 1f / n;
            for (int y = 0; y < n; y++)
                for (int x = 0; x < n; x++)
                {
                    var p = new Vector2((x + 0.5f) / n, (y + 0.5f) / n);
                    // sombra de todo el icono, abajo a la derecha
                    float sdTodo = float.MaxValue;
                    for (int i = 0; i < k; i++) sdTodo = Mathf.Min(sdTodo, capas[i].sd(p + sombraDesp) - capas[i].contorno);
                    float aS = Mathf.Clamp01((0.02f - sdTodo) / 0.045f);
                    var col = new Color(0, 0, 0, aS * aS * 0.45f);
                    for (int i = 0; i < k; i++)
                    {
                        var c = capas[i];
                        float d = c.sd(p);
                        float dpx = d * n, cpx = c.contorno * n;
                        float aT = Mathf.Clamp01(0.5f - (dpx - cpx));
                        if (aT <= 0) continue;
                        float aF = Mathf.Clamp01(0.5f - dpx);
                        Color f = c.borde;
                        if (aF > 0)
                        {
                            float kk = Mathf.InverseLerp(y1[i], y0[i], p.y);
                            var relleno = Color.Lerp(c.a, c.b, Mathf.SmoothStep(0, 1, kk));
                            var g = new Vector2(c.sd(p + new Vector2(e, 0)) - c.sd(p - new Vector2(e, 0)), c.sd(p + new Vector2(0, e)) - c.sd(p - new Vector2(0, e)));
                            if (g.sqrMagnitude > 1e-12f) g.Normalize();
                            float cerca = Mathf.Clamp01(1f + dpx / (n * 0.065f));
                            cerca *= cerca;
                            float luz = Vector2.Dot(g, luzDir);
                            if (luz > 0) relleno = Color.Lerp(relleno, Color.white, luz * cerca * 0.65f * c.bisel);
                            else relleno = Color.Lerp(relleno, Color.black, -luz * cerca * 0.4f * c.bisel);
                            relleno = Color.Lerp(relleno, Color.white, c.brillo * Mathf.Clamp01(1f - kk * 2.2f) * 0.55f);
                            relleno.a = c.a.a;
                            f = Color.Lerp(c.borde, relleno, aF);
                            f.a = Mathf.Lerp(1f, c.a.a, aF);
                        }
                        col = Encima(col, f, aT * f.a);
                    }
                    px[y * n + x] = col;
                }
            var t = new Texture2D(n, n, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Trilinear, hideFlags = HideFlags.DontSave };
            t.SetPixels(px);
            t.Apply(true);
            return t;
        }

        static Color Encima(Color abajo, Color c, float a)
        {
            float oa = a + abajo.a * (1f - a);
            if (oa <= 0.0001f) return new Color(0, 0, 0, 0);
            float r = (c.r * a + abajo.r * abajo.a * (1f - a)) / oa;
            float g = (c.g * a + abajo.g * abajo.a * (1f - a)) / oa;
            float b = (c.b * a + abajo.b * abajo.a * (1f - a)) / oa;
            return new Color(r, g, b, oa);
        }

        // ───────────────────────── formas (coordenadas 0..1, y hacia arriba) ─────────────────────────

        static float Circ(Vector2 p, float cx, float cy, float r) => new Vector2(p.x - cx, p.y - cy).magnitude - r;

        static float Caja(Vector2 p, float cx, float cy, float hx, float hy, float r = 0)
        {
            float qx = Mathf.Abs(p.x - cx) - hx + r, qy = Mathf.Abs(p.y - cy) - hy + r;
            return new Vector2(Mathf.Max(qx, 0), Mathf.Max(qy, 0)).magnitude + Mathf.Min(Mathf.Max(qx, qy), 0) - r;
        }

        static float Seg(Vector2 p, float ax, float ay, float bx, float by, float r)
        {
            var pa = new Vector2(p.x - ax, p.y - ay);
            var ba = new Vector2(bx - ax, by - ay);
            float h = Mathf.Clamp01(Vector2.Dot(pa, ba) / Mathf.Max(1e-6f, ba.sqrMagnitude));
            return (pa - ba * h).magnitude - r;
        }

        static float Anillo(Vector2 p, float cx, float cy, float r, float w) => Mathf.Abs(Circ(p, cx, cy, r)) - w;

        static float Elipse(Vector2 p, float cx, float cy, float rx, float ry)
        {
            float qx = (p.x - cx) / rx, qy = (p.y - cy) / ry;
            float k0 = Mathf.Sqrt(qx * qx + qy * qy);
            float q2x = (p.x - cx) / (rx * rx), q2y = (p.y - cy) / (ry * ry);
            float k1 = Mathf.Sqrt(q2x * q2x + q2y * q2y);
            return k1 < 1e-6f ? -Mathf.Min(rx, ry) : k0 * (k0 - 1f) / k1;
        }

        static Vector2[] V(params float[] xy)
        {
            var v = new Vector2[xy.Length / 2];
            for (int i = 0; i < v.Length; i++) v[i] = new Vector2(xy[2 * i], xy[2 * i + 1]);
            return v;
        }

        /// <summary>Distancia con signo a un polígono (Inigo Quilez).</summary>
        static float Poli(Vector2 p, Vector2[] v)
        {
            float d = Vector2.Dot(p - v[0], p - v[0]);
            float s = 1f;
            for (int i = 0, j = v.Length - 1; i < v.Length; j = i, i++)
            {
                var ed = v[j] - v[i];
                var w = p - v[i];
                var b = w - ed * Mathf.Clamp01(Vector2.Dot(w, ed) / ed.sqrMagnitude);
                d = Mathf.Min(d, Vector2.Dot(b, b));
                bool c1 = p.y >= v[i].y, c2 = p.y < v[j].y, c3 = ed.x * w.y > ed.y * w.x;
                if ((c1 && c2 && c3) || (!c1 && !c2 && !c3)) s = -s;
            }
            return s * Mathf.Sqrt(d);
        }

        static Vector2[] PuntosEstrella(float cx, float cy, float r, float ri, int puntas = 5)
        {
            var v = new Vector2[puntas * 2];
            for (int i = 0; i < v.Length; i++)
            {
                float a = Mathf.PI / 2 + i * Mathf.PI / puntas;
                float rr = i % 2 == 0 ? r : ri;
                v[i] = new Vector2(cx + Mathf.Cos(a) * rr, cy + Mathf.Sin(a) * rr);
            }
            return v;
        }

        /// <summary>Gira el punto para que la forma aparezca girada «grados» (en sentido antihorario) alrededor de (cx, cy).</summary>
        static Vector2 Rot(Vector2 p, float cx, float cy, float grados)
        {
            float a = -grados * Mathf.Deg2Rad, c = Mathf.Cos(a), s = Mathf.Sin(a);
            float x = p.x - cx, y = p.y - cy;
            return new Vector2(cx + x * c - y * s, cy + x * s + y * c);
        }

        static Capa C(Func<Vector2, float> sd, Color[] col, float contorno = 0.024f, float brillo = 0.3f, float bisel = 1f)
            => new Capa { sd = sd, a = col[0], b = col[1], contorno = contorno, brillo = brillo, bisel = bisel };

        static Capa Det(Func<Vector2, float> sd, Color a, Color b) => new Capa { sd = sd, a = a, b = b, contorno = 0, brillo = 0, bisel = 0.3f };

        static Color[] Par(Color a, Color b) => new[] { a, b };

        // ───────────────────────── catálogo ─────────────────────────

        static void Espada(List<Capa> l, float ang, float cx = 0.5f, float cy = 0.5f, float esc = 1f)
        {
            var hoja = V(0.455f, 0.36f, 0.545f, 0.36f, 0.545f, 0.8f, 0.5f, 0.93f, 0.455f, 0.8f);
            Vector2 R(Vector2 p)
            {
                var q = Rot(p, cx, cy, ang);
                return new Vector2(0.5f + (q.x - cx) / esc, 0.5f + (q.y - cy) / esc);
            }
            l.Add(C(p => Poli(R(p), hoja) * esc, Acero, brillo: 0.5f));
            l.Add(Det(p => Seg(R(p), 0.5f, 0.42f, 0.5f, 0.8f, 0.009f) * esc, new Color(0.62f, 0.67f, 0.78f), new Color(0.45f, 0.5f, 0.6f)));
            l.Add(C(p => Seg(R(p), 0.34f, 0.35f, 0.66f, 0.35f, 0.036f) * esc, Oro));
            l.Add(C(p => Seg(R(p), 0.5f, 0.31f, 0.5f, 0.19f, 0.03f) * esc, Cuero));
            l.Add(C(p => Circ(R(p), 0.5f, 0.15f, 0.047f) * esc, Oro));
        }

        static List<Capa> Escudo(Color campo, Color campo2, Color[] marco, bool cruz = true)
        {
            var l = new List<Capa>();
            var fuera = V(0.16f, 0.88f, 0.84f, 0.88f, 0.84f, 0.52f, 0.5f, 0.06f, 0.16f, 0.52f);
            var dentro = V(0.24f, 0.8f, 0.76f, 0.8f, 0.76f, 0.53f, 0.5f, 0.17f, 0.24f, 0.53f);
            l.Add(C(p => Poli(p, fuera) - 0.015f, marco));
            l.Add(new Capa { sd = p => Poli(p, dentro), a = campo, b = campo2, contorno = 0.014f, brillo = 0.35f });
            if (cruz) l.Add(C(p => Mathf.Min(Caja(p, 0.5f, 0.5f, 0.045f, 0.24f, 0.01f), Caja(p, 0.5f, 0.6f, 0.17f, 0.045f, 0.01f)), Oro, 0.014f));
            return l;
        }

        static List<Capa> Definir(string nombre)
        {
            var l = new List<Capa>();
            switch (nombre)
            {
                case "espadas":
                    Espada(l, 38); Espada(l, -38);
                    break;
                case "espada":
                    Espada(l, -42);
                    break;
                case "martillo":
                {
                    Vector2 R(Vector2 p) => Rot(p, 0.5f, 0.5f, -35);
                    l.Add(C(p => Seg(R(p), 0.5f, 0.1f, 0.5f, 0.66f, 0.052f), Madera));
                    l.Add(C(p => Caja(R(p), 0.5f, 0.73f, 0.26f, 0.115f, 0.035f), Acero, brillo: 0.5f));
                    l.Add(C(p => Caja(R(p), 0.5f, 0.73f, 0.055f, 0.13f, 0.012f), Oro, 0.016f));
                    break;
                }
                case "escudo":
                    l = Escudo(Azul[0], Azul[1], Oro);
                    break;
                case "liga0": l = Escudo(new Color(0.85f, 0.6f, 0.4f), new Color(0.5f, 0.28f, 0.14f), Cuero, false); break;
                case "liga1": l = Escudo(new Color(0.9f, 0.92f, 0.96f), new Color(0.5f, 0.55f, 0.64f), Acero, false); break;
                case "liga2": l = Escudo(new Color(1f, 0.88f, 0.42f), new Color(0.8f, 0.48f, 0.06f), Oro, false); break;
                case "liga3": l = Escudo(new Color(0.85f, 0.6f, 1f), new Color(0.38f, 0.12f, 0.62f), Oro, false); break;
                case "liga4": l = Escudo(new Color(1f, 0.45f, 0.35f), new Color(0.55f, 0.05f, 0.05f), Oro, false); break;
                case "liga5": l = Escudo(new Color(0.4f, 0.4f, 0.48f), new Color(0.08f, 0.08f, 0.12f), Oro, false); break;
                case "copa":
                {
                    var copa = V(0.27f, 0.88f, 0.73f, 0.88f, 0.68f, 0.6f, 0.58f, 0.47f, 0.42f, 0.47f, 0.32f, 0.6f);
                    l.Add(C(p => Mathf.Min(Anillo(p, 0.28f, 0.7f, 0.1f, 0.028f), Anillo(p, 0.72f, 0.7f, 0.1f, 0.028f)), Oro));
                    l.Add(C(p => Poli(p, copa), Oro, brillo: 0.55f));
                    l.Add(C(p => Caja(p, 0.5f, 0.38f, 0.045f, 0.1f), Oro));
                    l.Add(C(p => Caja(p, 0.5f, 0.26f, 0.12f, 0.04f, 0.012f), Oro));
                    l.Add(C(p => Caja(p, 0.5f, 0.17f, 0.21f, 0.055f, 0.02f), Oro));
                    var est = PuntosEstrella(0.5f, 0.7f, 0.09f, 0.04f);
                    l.Add(C(p => Poli(p, est), Rojo, 0.012f));
                    break;
                }
                case "estrella":
                case "estrellaOro":
                {
                    var est = PuntosEstrella(0.5f, 0.47f, 0.47f, 0.21f);
                    var dentro = PuntosEstrella(0.5f, 0.47f, 0.3f, 0.135f);
                    var col = nombre == "estrella" ? Azul : Oro;
                    l.Add(C(p => Poli(p, est) - 0.02f, col, brillo: 0.5f));
                    l.Add(Det(p => Poli(p, dentro), Color.Lerp(col[0], Color.white, 0.4f), col[0]));
                    break;
                }
                case "libro":
                    l.Add(C(p => Caja(p, 0.55f, 0.46f, 0.27f, 0.35f, 0.03f), Crema));
                    l.Add(Det(p => Mathf.Min(Caja(p, 0.8f, 0.46f, 0.008f, 0.3f), Caja(p, 0.76f, 0.46f, 0.006f, 0.31f)), new Color(0.7f, 0.6f, 0.45f), new Color(0.6f, 0.5f, 0.38f)));
                    l.Add(C(p => Caja(p, 0.48f, 0.53f, 0.27f, 0.36f, 0.04f), Rojo));
                    l.Add(C(p => Caja(p, 0.24f, 0.53f, 0.05f, 0.36f, 0.02f), Par(new Color(0.7f, 0.15f, 0.1f), new Color(0.4f, 0.04f, 0.03f))));
                    l.Add(C(p => Circ(p, 0.51f, 0.57f, 0.1f), Oro, 0.015f));
                    l.Add(C(p => Caja(p, 0.51f, 0.3f, 0.2f, 0.022f), Oro, 0.012f));
                    break;
                case "pergamino":
                    l.Add(C(p => Caja(p, 0.5f, 0.5f, 0.27f, 0.3f, 0.015f), Crema, brillo: 0.15f));
                    l.Add(Det(p => Mathf.Min(Mathf.Min(Seg(p, 0.33f, 0.62f, 0.67f, 0.62f, 0.014f), Seg(p, 0.33f, 0.52f, 0.65f, 0.52f, 0.014f)), Seg(p, 0.33f, 0.42f, 0.55f, 0.42f, 0.014f)),
                              new Color(0.45f, 0.32f, 0.2f), new Color(0.4f, 0.28f, 0.16f)));
                    l.Add(C(p => Seg(p, 0.17f, 0.81f, 0.83f, 0.81f, 0.07f), Par(new Color(0.98f, 0.9f, 0.72f), new Color(0.72f, 0.58f, 0.38f))));
                    l.Add(C(p => Seg(p, 0.17f, 0.19f, 0.83f, 0.19f, 0.07f), Par(new Color(0.98f, 0.9f, 0.72f), new Color(0.72f, 0.58f, 0.38f))));
                    l.Add(C(p => Circ(p, 0.67f, 0.33f, 0.09f), Rojo));
                    break;
                case "engranaje":
                {
                    l.Add(C(p =>
                    {
                        float d = Circ(p, 0.5f, 0.5f, 0.3f);
                        for (int i = 0; i < 8; i++) d = Mathf.Min(d, Caja(Rot(p, 0.5f, 0.5f, i * 45), 0.5f, 0.83f, 0.075f, 0.09f, 0.02f));
                        return Mathf.Max(d, -Circ(p, 0.5f, 0.5f, 0.11f));
                    }, Acero, brillo: 0.45f));
                    l.Add(Det(p => Anillo(p, 0.5f, 0.5f, 0.2f, 0.012f), new Color(0.5f, 0.54f, 0.62f), new Color(0.4f, 0.44f, 0.52f)));
                    break;
                }
                case "nota":
                {
                    var bandera = V(0.47f, 0.86f, 0.75f, 0.7f, 0.73f, 0.57f, 0.49f, 0.71f);
                    l.Add(C(p => Mathf.Min(Mathf.Min(Elipse(Rot(p, 0.37f, 0.24f, 22), 0.37f, 0.24f, 0.14f, 0.1f), Caja(p, 0.485f, 0.55f, 0.03f, 0.31f)), Poli(p, bandera)), Oro, brillo: 0.5f));
                    break;
                }
                case "saco":
                {
                    var cuello = V(0.36f, 0.58f, 0.64f, 0.58f, 0.57f, 0.72f, 0.43f, 0.72f);
                    var boca = V(0.43f, 0.7f, 0.57f, 0.7f, 0.69f, 0.88f, 0.5f, 0.8f, 0.31f, 0.88f);
                    var tela = Par(new Color(0.95f, 0.82f, 0.56f), new Color(0.62f, 0.45f, 0.24f));
                    l.Add(C(p => Poli(p, boca), tela));
                    l.Add(C(p => Mathf.Min(Circ(p, 0.5f, 0.36f, 0.3f), Poli(p, cuello)), tela));
                    l.Add(C(p => Seg(p, 0.37f, 0.71f, 0.63f, 0.71f, 0.03f), Cuero));
                    l.Add(C(p => Circ(p, 0.5f, 0.34f, 0.12f), Oro));
                    l.Add(Det(p => Anillo(p, 0.5f, 0.34f, 0.075f, 0.012f), new Color(0.85f, 0.55f, 0.1f), new Color(0.75f, 0.45f, 0.05f)));
                    break;
                }
                case "matraz":
                {
                    var vidrio = Par(new Color(0.9f, 0.97f, 1f, 1f), new Color(0.62f, 0.76f, 0.86f, 1f));
                    l.Add(C(p => Mathf.Min(Circ(p, 0.5f, 0.35f, 0.28f), Caja(p, 0.5f, 0.66f, 0.085f, 0.17f, 0.02f)), vidrio, brillo: 0.1f));
                    l.Add(C(p => Mathf.Max(Circ(p, 0.5f, 0.35f, 0.22f), p.y - 0.43f), Morado, 0.012f, 0.2f));
                    l.Add(Det(p => Mathf.Min(Circ(p, 0.43f, 0.31f, 0.04f), Mathf.Min(Circ(p, 0.57f, 0.24f, 0.03f), Circ(p, 0.53f, 0.38f, 0.022f))), new Color(1f, 0.9f, 1f), new Color(0.95f, 0.8f, 1f)));
                    l.Add(Det(p => Elipse(Rot(p, 0.36f, 0.45f, -25), 0.36f, 0.45f, 0.035f, 0.09f), new Color(1, 1, 1, 0.85f), new Color(1, 1, 1, 0.6f)));
                    l.Add(C(p => Caja(p, 0.5f, 0.86f, 0.075f, 0.055f, 0.015f), Madera));
                    break;
                }
                case "castillo":
                {
                    l.Add(C(p => Mathf.Min(Caja(p, 0.5f, 0.31f, 0.3f, 0.17f), Mathf.Min(Mathf.Min(Caja(p, 0.37f, 0.5f, 0.035f, 0.03f), Caja(p, 0.5f, 0.5f, 0.035f, 0.03f)), Caja(p, 0.63f, 0.5f, 0.035f, 0.03f))), Piedra));
                    l.Add(C(p => Mathf.Min(Caja(p, 0.2f, 0.44f, 0.1f, 0.31f), Caja(p, 0.8f, 0.44f, 0.1f, 0.31f)), Piedra));
                    var t1 = V(0.07f, 0.74f, 0.33f, 0.74f, 0.2f, 0.95f);
                    var t2 = V(0.67f, 0.74f, 0.93f, 0.74f, 0.8f, 0.95f);
                    l.Add(C(p => Mathf.Min(Poli(p, t1), Poli(p, t2)), Rojo));
                    l.Add(C(p => Mathf.Min(Caja(p, 0.5f, 0.22f, 0.08f, 0.08f), Circ(p, 0.5f, 0.3f, 0.08f)), Par(new Color(0.45f, 0.28f, 0.15f), new Color(0.25f, 0.14f, 0.06f)), 0.016f));
                    l.Add(Det(p => Mathf.Min(Caja(p, 0.2f, 0.52f, 0.025f, 0.05f, 0.02f), Caja(p, 0.8f, 0.52f, 0.025f, 0.05f, 0.02f)), new Color(0.25f, 0.18f, 0.12f), new Color(0.2f, 0.14f, 0.1f)));
                    break;
                }
                case "barco":
                {
                    var casco = V(0.09f, 0.4f, 0.91f, 0.4f, 0.76f, 0.17f, 0.24f, 0.17f);
                    var vela = V(0.53f, 0.86f, 0.82f, 0.46f, 0.53f, 0.43f);
                    var vela2 = V(0.47f, 0.8f, 0.47f, 0.43f, 0.22f, 0.46f);
                    var band = V(0.5f, 0.95f, 0.66f, 0.9f, 0.5f, 0.85f);
                    l.Add(C(p => Caja(p, 0.5f, 0.12f, 0.44f, 0.035f, 0.035f), Azul, 0.016f));
                    l.Add(C(p => Seg(p, 0.5f, 0.38f, 0.5f, 0.93f, 0.022f), Madera));
                    l.Add(C(p => Poli(p, band), Rojo, 0.014f));
                    l.Add(C(p => Mathf.Min(Poli(p, vela), Poli(p, vela2)), Crema, brillo: 0.4f));
                    l.Add(C(p => Poli(p, casco), Madera));
                    l.Add(Det(p => Caja(p, 0.5f, 0.33f, 0.37f, 0.018f), Oro[0], Oro[1]));
                    break;
                }
                case "ancla":
                {
                    l.Add(C(p =>
                    {
                        float d = Seg(p, 0.5f, 0.22f, 0.5f, 0.74f, 0.045f);
                        d = Mathf.Min(d, Seg(p, 0.32f, 0.62f, 0.68f, 0.62f, 0.04f));
                        d = Mathf.Min(d, Mathf.Max(Anillo(p, 0.5f, 0.42f, 0.3f, 0.04f), p.y - 0.4f));
                        d = Mathf.Min(d, Anillo(p, 0.5f, 0.83f, 0.08f, 0.035f));
                        return d;
                    }, Acero, brillo: 0.45f));
                    break;
                }
                case "corona":
                {
                    var cuerpo = V(0.19f, 0.33f, 0.81f, 0.33f, 0.87f, 0.74f, 0.67f, 0.53f, 0.5f, 0.8f, 0.33f, 0.53f, 0.13f, 0.74f);
                    l.Add(C(p => Mathf.Min(Mathf.Min(Poli(p, cuerpo), Circ(p, 0.13f, 0.77f, 0.048f)), Mathf.Min(Circ(p, 0.5f, 0.84f, 0.052f), Circ(p, 0.87f, 0.77f, 0.048f))), Oro, brillo: 0.5f));
                    l.Add(C(p => Caja(p, 0.5f, 0.28f, 0.32f, 0.075f, 0.02f), Oro));
                    l.Add(C(p => Circ(p, 0.5f, 0.28f, 0.055f), Rojo, 0.014f));
                    l.Add(C(p => Circ(p, 0.3f, 0.28f, 0.038f), Azul, 0.014f));
                    l.Add(C(p => Circ(p, 0.7f, 0.28f, 0.038f), Verde, 0.014f));
                    break;
                }
                case "casco":
                    l.Add(C(p => Mathf.Max(Elipse(p, 0.5f, 0.78f, 0.33f, 0.12f), 0.73f - p.y), Rojo));
                    l.Add(C(p => Mathf.Max(Circ(p, 0.5f, 0.47f, 0.3f), 0.35f - p.y), Acero, brillo: 0.5f));
                    l.Add(C(p => Mathf.Min(Caja(p, 0.31f, 0.27f, 0.075f, 0.13f, 0.035f), Caja(p, 0.69f, 0.27f, 0.075f, 0.13f, 0.035f)), Acero));
                    l.Add(C(p => Caja(p, 0.5f, 0.37f, 0.33f, 0.04f, 0.02f), Oro));
                    break;
                case "yunque":
                {
                    var cuerpo = V(0.07f, 0.68f, 0.18f, 0.58f, 0.33f, 0.58f, 0.38f, 0.46f, 0.31f, 0.36f, 0.31f, 0.27f, 0.72f, 0.27f, 0.72f, 0.36f, 0.65f, 0.46f, 0.69f, 0.58f, 0.92f, 0.58f, 0.92f, 0.71f, 0.2f, 0.71f);
                    var hierro = Par(new Color(0.72f, 0.75f, 0.82f), new Color(0.3f, 0.32f, 0.38f));
                    l.Add(C(p => Poli(p, cuerpo), hierro, brillo: 0.45f));
                    l.Add(C(p => Caja(p, 0.515f, 0.2f, 0.28f, 0.065f, 0.02f), Par(new Color(0.5f, 0.52f, 0.58f), new Color(0.22f, 0.23f, 0.27f))));
                    l.Add(C(p => Poli(p, PuntosEstrella(0.74f, 0.86f, 0.075f, 0.03f, 4)), Par(new Color(1f, 0.95f, 0.6f), new Color(1f, 0.55f, 0.1f)), 0.012f));
                    l.Add(C(p => Poli(p, PuntosEstrella(0.58f, 0.9f, 0.045f, 0.018f, 4)), Par(new Color(1f, 0.95f, 0.6f), new Color(1f, 0.55f, 0.1f)), 0.01f));
                    break;
                }
                case "pluma":
                {
                    l.Add(C(p => Mathf.Min(Caja(p, 0.32f, 0.2f, 0.16f, 0.11f, 0.05f), Caja(p, 0.32f, 0.33f, 0.07f, 0.035f, 0.01f)), Par(new Color(0.3f, 0.35f, 0.6f), new Color(0.08f, 0.1f, 0.25f))));
                    l.Add(C(p => Elipse(Rot(p, 0.6f, 0.62f, -38), 0.6f, 0.62f, 0.12f, 0.33f), Blanco, brillo: 0.2f));
                    l.Add(Det(p => Seg(p, 0.38f, 0.32f, 0.8f, 0.9f, 0.011f), new Color(0.55f, 0.5f, 0.45f), new Color(0.45f, 0.4f, 0.36f)));
                    break;
                }
                case "info":
                    l.Add(C(p => Circ(p, 0.5f, 0.5f, 0.42f), Azul, brillo: 0.5f));
                    l.Add(C(p => Mathf.Min(Circ(p, 0.5f, 0.73f, 0.07f), Caja(p, 0.5f, 0.41f, 0.06f, 0.18f, 0.03f)), Blanco, 0.0f));
                    break;
                case "cerrar":
                    l.Add(C(p => Circ(p, 0.5f, 0.5f, 0.42f), Rojo, brillo: 0.5f));
                    l.Add(C(p => Mathf.Min(Seg(p, 0.34f, 0.34f, 0.66f, 0.66f, 0.065f), Seg(p, 0.34f, 0.66f, 0.66f, 0.34f, 0.065f)), Blanco, 0.0f));
                    break;
                case "mas":
                    l.Add(C(p => Circ(p, 0.5f, 0.5f, 0.42f), Verde, brillo: 0.5f));
                    l.Add(C(p => Mathf.Min(Caja(p, 0.5f, 0.5f, 0.22f, 0.065f, 0.03f), Caja(p, 0.5f, 0.5f, 0.065f, 0.22f, 0.03f)), Blanco, 0.0f));
                    break;
                case "candado":
                    l.Add(C(p => Mathf.Max(Anillo(p, 0.5f, 0.6f, 0.17f, 0.045f), 0.56f - p.y), Acero));
                    l.Add(C(p => Caja(p, 0.5f, 0.37f, 0.27f, 0.22f, 0.05f), Oro, brillo: 0.45f));
                    l.Add(Det(p => Mathf.Min(Circ(p, 0.5f, 0.42f, 0.05f), Poli(p, V(0.47f, 0.42f, 0.53f, 0.42f, 0.555f, 0.27f, 0.445f, 0.27f))), new Color(0.25f, 0.15f, 0.05f), new Color(0.15f, 0.08f, 0.02f)));
                    break;
                case "reloj":
                    l.Add(C(p => Circ(p, 0.5f, 0.5f, 0.42f), Oro, brillo: 0.5f));
                    l.Add(C(p => Circ(p, 0.5f, 0.5f, 0.32f), Crema, 0.014f, 0.1f));
                    l.Add(Det(p => Mathf.Min(Mathf.Min(Seg(p, 0.5f, 0.5f, 0.5f, 0.74f, 0.026f), Seg(p, 0.5f, 0.5f, 0.67f, 0.41f, 0.026f)), Circ(p, 0.5f, 0.5f, 0.045f)), new Color(0.2f, 0.12f, 0.06f), new Color(0.15f, 0.09f, 0.04f)));
                    break;
                case "corazon":
                {
                    var punta = V(0.17f, 0.56f, 0.83f, 0.56f, 0.5f, 0.12f);
                    l.Add(C(p => Mathf.Min(Mathf.Min(Circ(p, 0.35f, 0.62f, 0.19f), Circ(p, 0.65f, 0.62f, 0.19f)), Poli(p, punta) - 0.02f), Rojo, brillo: 0.45f));
                    l.Add(Det(p => Elipse(Rot(p, 0.31f, 0.69f, 35), 0.31f, 0.69f, 0.045f, 0.075f), new Color(1, 1, 1, 0.85f), new Color(1, 1, 1, 0.6f)));
                    break;
                }
                case "diana":
                    l.Add(C(p => Circ(p, 0.46f, 0.46f, 0.4f), Rojo));
                    l.Add(Det(p => Circ(p, 0.46f, 0.46f, 0.29f), Blanco[0], Blanco[1]));
                    l.Add(Det(p => Circ(p, 0.46f, 0.46f, 0.19f), Rojo[0], Rojo[1]));
                    l.Add(Det(p => Circ(p, 0.46f, 0.46f, 0.08f), Blanco[0], Blanco[1]));
                    l.Add(C(p => Seg(p, 0.47f, 0.47f, 0.84f, 0.84f, 0.025f), Madera, 0.016f));
                    l.Add(C(p => Mathf.Min(Poli(p, V(0.8f, 0.8f, 0.94f, 0.82f, 0.86f, 0.88f)), Poli(p, V(0.8f, 0.8f, 0.82f, 0.94f, 0.88f, 0.86f))), Rojo, 0.014f));
                    break;
                case "rayo":
                    l.Add(C(p => Poli(p, V(0.6f, 0.95f, 0.23f, 0.47f, 0.46f, 0.47f, 0.35f, 0.05f, 0.79f, 0.56f, 0.55f, 0.56f, 0.71f, 0.95f)), Par(new Color(1f, 0.97f, 0.55f), new Color(1f, 0.58f, 0.05f)), brillo: 0.4f));
                    break;
                case "flecha":
                    l.Add(C(p => Poli(p, V(0.5f, 0.92f, 0.87f, 0.52f, 0.65f, 0.52f, 0.65f, 0.1f, 0.35f, 0.1f, 0.35f, 0.52f, 0.13f, 0.52f)) - 0.015f, Verde, brillo: 0.45f));
                    break;
                case "bota":
                    l.Add(C(p => Poli(p, V(0.3f, 0.9f, 0.58f, 0.9f, 0.58f, 0.42f, 0.86f, 0.3f, 0.86f, 0.12f, 0.22f, 0.12f, 0.22f, 0.3f, 0.3f, 0.38f)) - 0.02f, Cuero));
                    l.Add(C(p => Caja(p, 0.44f, 0.86f, 0.17f, 0.045f, 0.02f), Oro, 0.014f));
                    break;
                case "oro":
                    l.Add(C(p => Circ(p, 0.64f, 0.62f, 0.25f), Oro));
                    l.Add(C(p => Circ(p, 0.42f, 0.42f, 0.33f), Oro, brillo: 0.55f));
                    l.Add(Det(p => Anillo(p, 0.42f, 0.42f, 0.245f, 0.018f), new Color(0.88f, 0.55f, 0.08f), new Color(0.78f, 0.45f, 0.04f)));
                    l.Add(C(p => Poli(p, PuntosEstrella(0.42f, 0.42f, 0.14f, 0.06f)), Par(new Color(1f, 0.98f, 0.75f), new Color(1f, 0.75f, 0.2f)), 0.01f));
                    break;
                case "comida":
                    l.Add(C(p => Mathf.Min(Circ(p, 0.4f, 0.42f, 0.28f), Circ(p, 0.6f, 0.42f, 0.28f)), Rojo, brillo: 0.4f));
                    l.Add(C(p => Seg(p, 0.5f, 0.64f, 0.55f, 0.84f, 0.026f), Cuero, 0.016f));
                    l.Add(C(p => Elipse(Rot(p, 0.67f, 0.79f, 28), 0.67f, 0.79f, 0.14f, 0.065f), Verde, 0.016f));
                    l.Add(Det(p => Elipse(Rot(p, 0.33f, 0.52f, -20), 0.33f, 0.52f, 0.05f, 0.1f), new Color(1, 1, 1, 0.75f), new Color(1, 1, 1, 0.4f)));
                    break;
                case "madera":
                {
                    var corte = Par(new Color(1f, 0.87f, 0.6f), new Color(0.82f, 0.6f, 0.34f));
                    l.Add(C(p => Seg(p, 0.33f, 0.66f, 0.86f, 0.66f, 0.15f), Madera));
                    l.Add(C(p => Elipse(p, 0.33f, 0.66f, 0.1f, 0.15f), corte, 0.016f));
                    l.Add(Det(p => Mathf.Abs(Elipse(p, 0.33f, 0.66f, 0.055f, 0.085f)) - 0.008f, new Color(0.7f, 0.48f, 0.25f), new Color(0.6f, 0.4f, 0.2f)));
                    l.Add(C(p => Seg(p, 0.2f, 0.32f, 0.8f, 0.32f, 0.15f), Madera));
                    l.Add(C(p => Elipse(p, 0.2f, 0.32f, 0.1f, 0.15f), corte, 0.016f));
                    l.Add(Det(p => Mathf.Abs(Elipse(p, 0.2f, 0.32f, 0.055f, 0.085f)) - 0.008f, new Color(0.7f, 0.48f, 0.25f), new Color(0.6f, 0.4f, 0.2f)));
                    break;
                }
                case "marmol":
                {
                    var arriba = V(0.5f, 0.86f, 0.87f, 0.67f, 0.5f, 0.48f, 0.13f, 0.67f);
                    var izq = V(0.13f, 0.67f, 0.5f, 0.48f, 0.5f, 0.09f, 0.13f, 0.28f);
                    var der = V(0.5f, 0.48f, 0.87f, 0.67f, 0.87f, 0.28f, 0.5f, 0.09f);
                    l.Add(C(p => Poli(p, izq), Par(new Color(0.9f, 0.91f, 0.95f), new Color(0.72f, 0.74f, 0.8f)), 0.02f, 0.1f, 0.4f));
                    l.Add(C(p => Poli(p, der), Par(new Color(0.72f, 0.74f, 0.81f), new Color(0.52f, 0.54f, 0.62f)), 0.02f, 0.05f, 0.4f));
                    l.Add(C(p => Poli(p, arriba), Par(Color.white, new Color(0.88f, 0.89f, 0.93f)), 0.02f, 0.2f, 0.4f));
                    l.Add(Det(p => Mathf.Min(Seg(p, 0.2f, 0.5f, 0.32f, 0.38f, 0.008f), Mathf.Min(Seg(p, 0.32f, 0.38f, 0.36f, 0.22f, 0.007f), Seg(p, 0.62f, 0.36f, 0.78f, 0.5f, 0.008f))),
                              new Color(0.55f, 0.57f, 0.66f), new Color(0.5f, 0.52f, 0.6f)));
                    l.Add(Det(p => Seg(p, 0.42f, 0.7f, 0.6f, 0.66f, 0.007f), new Color(0.75f, 0.76f, 0.82f), new Color(0.7f, 0.72f, 0.8f)));
                    break;
                }
                case "gema":
                {
                    var g = V(0.5f, 0.1f, 0.88f, 0.58f, 0.72f, 0.82f, 0.28f, 0.82f, 0.12f, 0.58f);
                    l.Add(C(p => Poli(p, g), Morado, brillo: 0.6f));
                    l.Add(Det(p => Poli(p, V(0.28f, 0.82f, 0.72f, 0.82f, 0.62f, 0.62f, 0.38f, 0.62f)), new Color(1f, 0.85f, 1f), new Color(0.9f, 0.7f, 1f)));
                    break;
                }
                default:
                    return null;
            }
            return l;
        }
    }
}
