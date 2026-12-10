using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Texturas hechas por código que se repiten sin costuras (mármol con vetas, tejas, losas, ruido) y los materiales
    /// triplanares que las usan, para los modelos de Blender que no traen coordenadas UV.
    /// </summary>
    public static class TexturasProcedurales
    {
        static Shader triplanar;
        static readonly System.Collections.Generic.Dictionary<string, Texture2D> cache = new System.Collections.Generic.Dictionary<string, Texture2D>();

        /// <summary>Material triplanar con su textura (null: solo color), metros por repetición, brillo y metal.</summary>
        public static Material Material(string nombre, Color c, Texture2D tex, float escala, float brillo, float metal = 0, Color? emision = null)
        {
            if (triplanar == null) triplanar = Resources.Load<Shader>("Shaders/Triplanar") ?? Shader.Find("SoE/Triplanar");
            var m = triplanar != null ? new Material(triplanar) : new Material(Shader.Find("Standard"));
            m.name = nombre;
            m.color = c;
            if (tex != null) m.mainTexture = tex;
            if (m.HasProperty("_Escala")) m.SetFloat("_Escala", escala);
            m.SetFloat("_Glossiness", brillo);
            m.SetFloat("_Metallic", metal);
            if (emision.HasValue && m.HasProperty("_Emision")) m.SetColor("_Emision", emision.Value);
            return m;
        }

        /// <summary>Una textura por clave (se genera una sola vez).</summary>
        public static Texture2D Una(string clave, System.Func<Texture2D> crear)
        {
            if (!cache.TryGetValue(clave, out var t) || t == null) { t = crear(); cache[clave] = t; }
            return t;
        }

        const int T = 256;

        static float Hash(int x, int y, int s) { unchecked { int h = x * 374761393 + y * 668265263 + s * 982451653; h = (h ^ (h >> 13)) * 1274126177; return ((h ^ (h >> 16)) & 0xffff) / 65535f; } }

        /// <summary>Ruido de valor periódico (la textura se repite sin costuras).</summary>
        static float Valor(float x, float y, int periodo, int s)
        {
            int x0 = Mathf.FloorToInt(x), y0 = Mathf.FloorToInt(y);
            float fx = x - x0, fy = y - y0;
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            int M(int v) => ((v % periodo) + periodo) % periodo;
            float a = Hash(M(x0), M(y0), s), b = Hash(M(x0 + 1), M(y0), s), c = Hash(M(x0), M(y0 + 1), s), d = Hash(M(x0 + 1), M(y0 + 1), s);
            return Mathf.Lerp(Mathf.Lerp(a, b, fx), Mathf.Lerp(c, d, fx), fy);
        }

        static float Fbm(float u, float v, int periodo, int s, int octavas = 4)
        {
            float t = 0, amp = 0.5f, sum = 0;
            for (int o = 0; o < octavas; o++)
            {
                int p = periodo << o;
                t += Valor(u * p, v * p, p, s + o * 17) * amp;
                sum += amp; amp *= 0.5f;
            }
            return t / sum;
        }

        public static Texture2D Nueva(System.Func<float, float, Color> f)
        {
            var px = new Color[T * T];
            for (int y = 0; y < T; y++)
                for (int x = 0; x < T; x++)
                    px[y * T + x] = f((x + 0.5f) / T, (y + 0.5f) / T);
            var t = new Texture2D(T, T, TextureFormat.RGBA32, true) { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4 };
            t.SetPixels(px);
            t.Apply(true);
            return t;
        }

        /// <summary>Mármol: blanco con vetas grises que serpentean.</summary>
        public static Texture2D Marmol(float vetas, bool gastado = false) => Nueva((u, v) =>
        {
            float n = Fbm(u, v, 4, 3, 5);
            float veta = Mathf.Abs(Mathf.Sin((u + v * 0.6f + n * 1.8f) * Mathf.PI * 6f));
            veta = Mathf.Pow(1f - veta, 10f);
            float g = 1f - veta * vetas - (n - 0.5f) * 0.08f;
            if (gastado) g -= Mathf.Pow(Fbm(u, v, 8, 9, 3), 3f) * 0.35f;
            return new Color(g, g * 0.995f, g * 0.985f, 0.8f + n * 0.2f);
        });

        public static Texture2D Ruido(float fuerza, int periodo) => Nueva((u, v) =>
        {
            float n = Fbm(u, v, periodo, 11, 4);
            float g = 1f + (n - 0.5f) * fuerza * 2f;
            return new Color(g, g, g, 1f - n * 0.5f);
        });

        /// <summary>Tejas curvas en hileras: ondas a lo largo de un eje y una sombra en cada hilera.</summary>
        public static Texture2D Tejas() => Nueva((u, v) =>
        {
            float fila = v * 6f, col = u * 8f + (Mathf.FloorToInt(fila) % 2) * 0.5f;
            float onda = 0.75f + 0.25f * Mathf.Sin(col * Mathf.PI * 2f);
            float borde = Mathf.Clamp01((fila - Mathf.Floor(fila)) * 6f);
            float tono = 0.9f + Hash(Mathf.FloorToInt(col), Mathf.FloorToInt(fila), 5) * 0.2f;
            float g = onda * (0.7f + 0.3f * borde) * tono;
            return new Color(g, g * 0.97f, g * 0.95f, 0.7f);
        });

        /// <summary>Losas (o adoquines) con juntas oscuras y un tono distinto cada una.</summary>
        public static Texture2D Losas(int n, float junta, bool adoquin = false) => Nueva((u, v) =>
        {
            float fy = v * n;
            int fila = Mathf.FloorToInt(fy);
            float fx = u * n + (adoquin || fila % 2 == 1 ? 0.5f * (fila % 2) : 0);
            int col = Mathf.FloorToInt(fx);
            float dx = Mathf.Min(fx - col, 1 - (fx - col)), dy = Mathf.Min(fy - fila, 1 - (fy - fila));
            float j = Mathf.Clamp01(Mathf.Min(dx, dy) / junta);
            float tono = 0.88f + Hash(((col % n) + n) % n, fila, 7) * 0.2f;
            float n2 = Fbm(u, v, 8, 21, 3);
            float g = Mathf.Lerp(0.55f, tono + (n2 - 0.5f) * 0.12f, j);
            return new Color(g, g, g * 0.98f, 0.6f * j);
        });
    }
}
