using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// La «piel» de la interfaz: texturas generadas por código (sin archivos) con esquinas redondeadas y suavizadas,
    /// biseles dorados, brillo arriba y un labio oscuro abajo que da relieve a los botones, como en los juegos de móvil.
    /// Todas son de 9 cortes (GUIStyle.border), así que valen para cualquier tamaño.
    /// </summary>
    public static class Piel
    {
        public struct Diseno
        {
            public Color arriba, abajo;            // relleno, en degradado de arriba abajo
            public Color bordeArriba, bordeAbajo;  // bisel
            public float borde;                    // grosor del bisel
            public Color contorno;                 // contorno oscuro exterior
            public float grosorContorno;
            public float radio;                    // esquinas
            public float labio;                    // relieve inferior (botones)
            public Color colorLabio;
            public float brillo;                   // reflejo de arriba
            public float alfa;                     // opacidad del relleno
            public float lineaLuz;                 // filo claro justo dentro del bisel, arriba (botones)
            public bool hundido;                   // botón apretado: la cara baja hasta el sitio del labio
        }

        static float Cobertura(float sd) => Mathf.Clamp01(0.5f - sd);

        /// <summary>Distancia con signo a un rectángulo redondeado (negativa dentro).</summary>
        static float SdRect(float px, float py, float x0, float y0, float x1, float y1, float r)
        {
            float cx = (x0 + x1) * 0.5f, cy = (y0 + y1) * 0.5f;
            float bx = (x1 - x0) * 0.5f - r, by = (y1 - y0) * 0.5f - r;
            float qx = Mathf.Abs(px - cx) - bx, qy = Mathf.Abs(py - cy) - by;
            float fuera = new Vector2(Mathf.Max(qx, 0), Mathf.Max(qy, 0)).magnitude;
            return fuera + Mathf.Min(Mathf.Max(qx, qy), 0) - r;
        }

        static Texture2D Nueva(int w, int h)
        {
            return new Texture2D(w, h, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, hideFlags = HideFlags.DontSave };
        }

        static Color Sobre(Color abajo, Color arriba, float a)
        {
            // «arriba» encima de «abajo» con opacidad a (en premultiplicado sería más exacto; para esto basta)
            return new Color(Mathf.Lerp(abajo.r, arriba.r, a), Mathf.Lerp(abajo.g, arriba.g, a), Mathf.Lerp(abajo.b, arriba.b, a), Mathf.Lerp(abajo.a, 1f, a));
        }

        /// <summary>Caja con bisel, brillo y relieve. Devuelve la textura y el borde de 9 cortes que le corresponde.</summary>
        public static Texture2D Caja(Diseno d, int w, int h, out RectOffset borde)
        {
            var t = Nueva(w, h);
            var px = new Color[w * h];
            // la cara del botón; debajo, el labio. Apretado: la cara baja y el labio desaparece
            float top = d.hundido ? d.labio : 0, carah = h - d.labio;
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float fx = x + 0.5f, fy = h - y - 0.5f; // fy: desde arriba
                    float sdTodo = SdRect(fx, fy, 0, top, w, h, d.radio);
                    float aTodo = Cobertura(sdTodo);
                    if (aTodo <= 0) { px[y * w + x] = Color.clear; continue; }
                    // labio (relieve), con un poco de luz en su borde de abajo
                    Color c = Color.Lerp(d.colorLabio, Color.black, Mathf.Clamp01((fy - carah) / Mathf.Max(1, d.labio)) * 0.35f);
                    c.a = 1;
                    float sdCara = SdRect(fx, fy, 0, top, w, top + carah, d.radio);
                    float aCara = Cobertura(sdCara);
                    float fyc = fy - top;
                    // contorno
                    Color cara = d.contorno;
                    // bisel
                    float dentro = -sdCara;
                    float aBisel = Mathf.Clamp01(dentro - d.grosorContorno + 0.5f);
                    float k = Mathf.Clamp01(fyc / Mathf.Max(1, carah));
                    var bisel = Color.Lerp(d.bordeArriba, d.bordeAbajo, k);
                    cara = Color.Lerp(cara, bisel, aBisel);
                    // relleno
                    float aRelleno = Mathf.Clamp01(dentro - d.grosorContorno - d.borde + 0.5f);
                    var relleno = Color.Lerp(d.arriba, d.abajo, Mathf.SmoothStep(0, 1, k));
                    // sombra interior bajo el bisel
                    float sombra = Mathf.Clamp01(1f - (dentro - d.grosorContorno - d.borde) / 3f) * 0.25f;
                    relleno = Color.Lerp(relleno, Color.black, sombra * aRelleno);
                    // filo de luz arriba, justo dentro del bisel
                    if (d.lineaLuz > 0)
                    {
                        float hasta = fyc - d.grosorContorno - d.borde;
                        if (hasta >= 0 && hasta < 2.2f) relleno = Color.Lerp(relleno, Color.white, d.lineaLuz * (1f - hasta / 2.2f));
                    }
                    // reflejo: un óvalo claro en la mitad de arriba, con el borde de abajo suave
                    if (d.brillo > 0)
                    {
                        float alto = carah * 0.5f;
                        float g = fyc < alto ? Mathf.Pow(1f - fyc / alto, 1.1f) : 0f;
                        g *= Mathf.Clamp01((alto - fyc) / 3f);
                        float lado = Mathf.Abs(fx - w * 0.5f) / (w * 0.5f);
                        g *= Mathf.Clamp01((1f - lado) * 3f);
                        relleno = Color.Lerp(relleno, Color.white, g * d.brillo);
                    }
                    // la parte de abajo de la cara, algo más oscura (volumen)
                    relleno = Color.Lerp(relleno, Color.black, Mathf.Clamp01((k - 0.7f) / 0.3f) * 0.12f);
                    cara = Color.Lerp(cara, relleno, aRelleno);
                    cara.a = 1;
                    c = Color.Lerp(c, cara, aCara);
                    c.a = aTodo * Mathf.Lerp(1f, d.alfa <= 0 ? 1f : d.alfa, aRelleno * aCara);
                    px[y * w + x] = c;
                }
            t.SetPixels(px);
            t.Apply();
            int b = Mathf.CeilToInt(d.radio + d.borde + d.grosorContorno + 2);
            borde = new RectOffset(b, b, b, b + Mathf.CeilToInt(d.labio));
            return t;
        }

        /// <summary>Círculo con bisel, brillo y relieve (botones redondos del HUD).</summary>
        public static Texture2D Circulo(int tam, Color arriba, Color abajo, Color bisel1, Color bisel2, float grosorBisel, float labio, Color colorLabio)
        {
            var t = Nueva(tam, tam);
            var px = new Color[tam * tam];
            float r = tam * 0.5f - 1, rc = r - labio * 0.5f;
            Vector2 c0 = new Vector2(tam * 0.5f, tam * 0.5f);
            Vector2 cc = new Vector2(tam * 0.5f, tam * 0.5f - labio * 0.5f); // la cara, un poco más arriba
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                {
                    var p = new Vector2(x + 0.5f, tam - y - 0.5f);
                    float aTodo = Cobertura((p - c0).magnitude - r);
                    if (aTodo <= 0) { px[y * tam + x] = Color.clear; continue; }
                    float dc = (p - cc).magnitude;
                    float aCara = Cobertura(dc - rc);
                    float k = Mathf.Clamp01((p.y - (cc.y - rc)) / (2 * rc));
                    var col = colorLabio;
                    var cara = new Color(0.06f, 0.04f, 0.03f);
                    float dentro = rc - dc;
                    cara = Color.Lerp(cara, Color.Lerp(bisel1, bisel2, k), Mathf.Clamp01(dentro - 1.5f + 0.5f));
                    var relleno = Color.Lerp(arriba, abajo, Mathf.SmoothStep(0, 1, k));
                    float alto = rc * 0.95f;
                    float py = p.y - (cc.y - rc);
                    if (py < alto)
                    {
                        float g = Mathf.Pow(1f - py / alto, 1.6f) * 0.55f;
                        // el reflejo, en forma de óvalo
                        var q = new Vector2((p.x - cc.x) / (rc * 0.78f), (p.y - (cc.y - rc * 0.45f)) / (rc * 0.5f));
                        g *= Mathf.Clamp01((1f - q.magnitude) * 4f);
                        relleno = Color.Lerp(relleno, Color.white, g);
                    }
                    cara = Color.Lerp(cara, relleno, Mathf.Clamp01(dentro - 1.5f - grosorBisel + 0.5f));
                    col = Color.Lerp(col, cara, aCara);
                    col.a = aTodo;
                    px[y * tam + x] = col;
                }
            t.SetPixels(px);
            t.Apply();
            return t;
        }

        /// <summary>Resplandor radial (blanco en el centro, transparente fuera): para halos y pulsos.</summary>
        public static Texture2D Halo(int tam = 128)
        {
            var t = Nueva(tam, tam);
            var px = new Color[tam * tam];
            float r = tam * 0.5f;
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                {
                    float d = new Vector2(x + 0.5f - r, y + 0.5f - r).magnitude / r;
                    float a = Mathf.Clamp01(1f - d);
                    px[y * tam + x] = new Color(1, 1, 1, a * a * (3 - 2 * a));
                }
            t.SetPixels(px);
            t.Apply();
            return t;
        }

        /// <summary>Sombra suave de un rectángulo redondeado (se dibuja debajo de los paneles).</summary>
        public static Texture2D Sombra(int tam, float radio, float difuminado, out RectOffset borde)
        {
            var t = Nueva(tam, tam);
            var px = new Color[tam * tam];
            float m = difuminado;
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                {
                    float sd = SdRect(x + 0.5f, y + 0.5f, m, m, tam - m, tam - m, radio);
                    float a = Mathf.Clamp01(1f - (sd + m) / (2 * m));
                    a = a * a * (3 - 2 * a);
                    px[y * tam + x] = new Color(0, 0, 0, a * 0.65f);
                }
            t.SetPixels(px);
            t.Apply();
            int b = Mathf.CeilToInt(radio + m * 2);
            borde = new RectOffset(b, b, b, b);
            return t;
        }

        /// <summary>Cinta de título con las puntas en cola de golondrina.</summary>
        public static Texture2D Cinta(int w, int h, Color arriba, Color abajo, Color filo, out RectOffset borde)
        {
            var t = Nueva(w, h);
            var px = new Color[w * h];
            float muesca = h * 0.42f, margen = h * 0.12f;
            const int ss = 3; // supermuestreo para suavizar las diagonales
            for (int y = 0; y < h; y++)
                for (int x = 0; x < w; x++)
                {
                    float a = 0;
                    Color acum = Color.clear;
                    for (int sy = 0; sy < ss; sy++)
                        for (int sx = 0; sx < ss; sx++)
                        {
                            float fx = x + (sx + 0.5f) / ss, fy = h - y - (sy + 0.5f) / ss;
                            if (fy < margen || fy > h - margen) continue;
                            float mid = Mathf.Abs(fy - h * 0.5f) / (h * 0.5f - margen); // 0 en el centro, 1 en los filos
                            float lim = muesca * (1f - mid);
                            if (fx < lim || fx > w - lim) continue;
                            float k = (fy - margen) / (h - 2 * margen);
                            Color c = Color.Lerp(arriba, abajo, k);
                            float distFilo = Mathf.Min(fy - margen, h - margen - fy);
                            if (distFilo < 3f) c = filo;
                            else if (distFilo < 5f) c = Color.Lerp(c, Color.black, 0.35f);
                            if (k < 0.4f) c = Color.Lerp(c, Color.white, (0.4f - k) * 0.35f);
                            acum += c;
                            a += 1;
                        }
                    if (a > 0) { acum /= a; acum.a = a / (ss * ss); }
                    px[y * w + x] = acum;
                }
            t.SetPixels(px);
            t.Apply();
            int b = Mathf.CeilToInt(muesca + 6);
            borde = new RectOffset(b, b, 0, 0);
            return t;
        }

        /// <summary>Estrella de cinco puntas con bisel (llena o apagada).</summary>
        public static Texture2D Estrella(int tam, Color arriba, Color abajo, Color filo)
        {
            var t = Nueva(tam, tam);
            var px = new Color[tam * tam];
            var v = new Vector2[10];
            for (int i = 0; i < 10; i++)
            {
                float ang = Mathf.PI / 2 + i * Mathf.PI / 5;
                float rr = (i % 2 == 0 ? 0.48f : 0.21f) * tam;
                v[i] = new Vector2(tam * 0.5f + Mathf.Cos(ang) * rr, tam * 0.53f + Mathf.Sin(ang) * rr);
            }
            const int ss = 4;
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                {
                    int dentro = 0, cerca = 0;
                    for (int sy = 0; sy < ss; sy++)
                        for (int sx = 0; sx < ss; sx++)
                        {
                            var p = new Vector2(x + (sx + 0.5f) / ss, y + (sy + 0.5f) / ss);
                            if (Dentro(p, v)) { dentro++; if (DistBorde(p, v) < tam * 0.05f) cerca++; }
                        }
                    if (dentro == 0) { px[y * tam + x] = Color.clear; continue; }
                    float k = 1f - y / (float)tam;
                    var c = Color.Lerp(arriba, abajo, k);
                    if (k < 0.45f) c = Color.Lerp(c, Color.white, (0.45f - k) * 0.5f);
                    c = Color.Lerp(c, filo, cerca / (float)dentro);
                    c.a = dentro / (float)(ss * ss);
                    px[y * tam + x] = c;
                }
            t.SetPixels(px);
            t.Apply();
            return t;
        }

        static bool Dentro(Vector2 p, Vector2[] v)
        {
            bool d = false;
            for (int i = 0, k = v.Length - 1; i < v.Length; k = i++)
                if ((v[i].y > p.y) != (v[k].y > p.y) && p.x < (v[k].x - v[i].x) * (p.y - v[i].y) / (v[k].y - v[i].y) + v[i].x) d = !d;
            return d;
        }

        static float DistBorde(Vector2 p, Vector2[] v)
        {
            float m = float.MaxValue;
            for (int i = 0, k = v.Length - 1; i < v.Length; k = i++)
            {
                var a = v[k]; var b = v[i];
                var ab = b - a;
                float tt = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
                m = Mathf.Min(m, (a + ab * tt - p).magnitude);
            }
            return m;
        }

        /// <summary>Franja de luz (blanca en el centro, transparente a los lados): el destello que cruza los botones.</summary>
        public static Texture2D Franja(int ancho = 64)
        {
            var t = Nueva(ancho, 4);
            for (int x = 0; x < ancho; x++)
            {
                float k = 1f - Mathf.Abs((x + 0.5f) / ancho * 2f - 1f);
                float a = k * k * (3 - 2 * k);
                for (int y = 0; y < 4; y++) t.SetPixel(x, y, new Color(1, 1, 1, a));
            }
            t.Apply();
            return t;
        }

        /// <summary>Degradado vertical (para fondos y velos).</summary>
        public static Texture2D Degradado(Color arriba, Color abajo, int alto = 64)
        {
            var t = Nueva(1, alto);
            for (int y = 0; y < alto; y++) t.SetPixel(0, y, Color.Lerp(abajo, arriba, y / (float)(alto - 1)));
            t.Apply();
            return t;
        }

        // ───────────────────────── colores de los botones ─────────────────────────

        public static Diseno Boton(Color arriba, Color abajo, Color labio, float radio = 11, float brillo = 0.38f)
        {
            return new Diseno
            {
                arriba = arriba, abajo = abajo, colorLabio = labio, labio = 7, radio = radio, brillo = brillo,
                bordeArriba = new Color(1f, 0.94f, 0.66f), bordeAbajo = new Color(0.7f, 0.46f, 0.16f), borde = 2.2f,
                contorno = new Color(0.06f, 0.035f, 0.02f), grosorContorno = 2.2f, alfa = 1, lineaLuz = 0.55f,
            };
        }

        public static Diseno Aclarar(Diseno d, float cuanto)
        {
            d.arriba = Color.Lerp(d.arriba, Color.white, cuanto);
            d.abajo = Color.Lerp(d.abajo, Color.white, cuanto * 0.7f);
            d.bordeArriba = Color.Lerp(d.bordeArriba, Color.white, cuanto);
            return d;
        }

        /// <summary>El botón apretado: sin labio (la cara baja) y algo más oscuro.</summary>
        public static Diseno Apretar(Diseno d)
        {
            d.arriba = Color.Lerp(d.arriba, Color.black, 0.12f);
            d.abajo = Color.Lerp(d.abajo, Color.black, 0.12f);
            d.brillo *= 0.5f;
            d.hundido = true;
            return d;
        }
    }
}
