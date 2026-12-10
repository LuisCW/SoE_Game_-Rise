using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// El suelo con detalle (sombreador SoE/Suelo): el color de cada zona, pintado en el juego, por las texturas de detalle de
    /// Resources/Suelo (Herramientas/texturas_suelo.py), repartidas por capas con dos mapas de mezcla.
    /// </summary>
    public static class Suelo
    {
        public const int Hierba = 0, Tierra = 1, Arena = 2, Roca = 3, Camino = 4, Hojarasca = 5, Nieve = 6, Losas = 7, Capas = 8;

        static Shader sombreador;
        static Texture2DArray detalles, relieves;
        static bool probado;

        /// <summary>Si están el sombreador y las texturas (si no, el suelo es solo color, como antes).</summary>
        public static bool Hay
        {
            get
            {
                if (!probado)
                {
                    probado = true;
                    sombreador = Resources.Load<Shader>("Shaders/Suelo");
                    var texs = Resources.LoadAll<Texture2D>("Suelo");
                    var col = texs.Where(x => !x.name.EndsWith("_n")).OrderBy(x => x.name, System.StringComparer.Ordinal).ToArray();
                    var rel = texs.Where(x => x.name.EndsWith("_n")).OrderBy(x => x.name, System.StringComparer.Ordinal).ToArray();
                    if (sombreador == null || !sombreador.isSupported || col.Length == 0 || col.Length != rel.Length)
                        Debug.LogWarning("[SoE] Faltan el sombreador o las texturas del suelo: el suelo irá sin detalle.");
                    else
                    {
                        detalles = Juntar(col, "Suelo");
                        relieves = Juntar(rel, "SueloRelieve");
                    }
                    foreach (var x in texs) Resources.UnloadAsset(x);
                }
                return detalles != null;
            }
        }

        /// <summary>
        /// Un material de suelo con su color y sus dos mapas de mezcla (capas 0–3 y 4–7, en RGBA, que sumen 1), todos con
        /// las mismas UV de la malla; null si no hay texturas.
        /// </summary>
        public static Material Material(Texture2D color, Texture2D mezcla1, Texture2D mezcla2)
        {
            if (!Hay) return null;
            var m = new Material(sombreador) { name = "Suelo" };
            m.mainTexture = color;
            m.SetTexture("_Mezcla1", mezcla1);
            m.SetTexture("_Mezcla2", mezcla2);
            m.SetTexture("_Detalles", detalles);
            m.SetTexture("_Relieves", relieves);
            return m;
        }

        /// <summary>Pasa los pesos de las capas (Capas por píxel, seguidos) a los dos mapas de mezcla, normalizados.</summary>
        public static void Mapas(float[] pesos, int ancho, int alto, out Texture2D mezcla1, out Texture2D mezcla2)
        {
            var a = new Color32[ancho * alto];
            var b = new Color32[ancho * alto];
            for (int i = 0; i < a.Length; i++)
            {
                int k = i * Capas;
                float s = 0;
                for (int c = 0; c < Capas; c++) s += Mathf.Max(0, pesos[k + c]);
                if (s <= 0) { a[i] = new Color32(255, 0, 0, 0); continue; }
                byte B(int c) => (byte)Mathf.RoundToInt(Mathf.Clamp01(pesos[k + c] / s) * 255);
                a[i] = new Color32(B(0), B(1), B(2), B(3));
                b[i] = new Color32(B(4), B(5), B(6), B(7));
            }
            mezcla1 = Nueva(ancho, alto, a, "Mezcla1");
            mezcla2 = Nueva(ancho, alto, b, "Mezcla2");
        }

        static Texture2D Nueva(int ancho, int alto, Color32[] px, string nombre)
        {
            var t = new Texture2D(ancho, alto, TextureFormat.RGBA32, true, true)
            { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, name = nombre };
            t.SetPixels32(px);
            t.Apply(true, true);
            return t;
        }

        static Texture2DArray Juntar(Texture2D[] t, string nombre)
        {
            var a = new Texture2DArray(t[0].width, t[0].height, t.Length, t[0].format, t[0].mipmapCount, false)
            { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 8, name = nombre };
            for (int i = 0; i < t.Length; i++)
            {
                if (t[i].width != a.width || t[i].format != a.format) { Debug.LogWarning("[SoE] La textura de suelo " + t[i].name + " no casa con las demás."); continue; }
                Graphics.CopyTexture(t[i], 0, a, i);
            }
            return a;
        }
    }
}
