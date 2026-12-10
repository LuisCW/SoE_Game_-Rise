using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Geometría provisional hecha con primitivas de Unity y mallas generadas por código,
    /// a la espera de los modelos definitivos. Los materiales salen de Resources/Materiales
    /// para que el shader entre en la compilación.
    /// </summary>
    public static class Visual
    {
        static Material materialBase, materialEmision, materialTransparente;
        static readonly Dictionary<long, Material> cache = new Dictionary<long, Material>();
        static readonly Dictionary<string, Mesh> mallas = new Dictionary<string, Mesh>();
        static Font fuente;

        static void Iniciar()
        {
            if (materialBase != null) return;
            materialBase = Resources.Load<Material>("Materiales/Base");
            materialEmision = Resources.Load<Material>("Materiales/BaseEmision");
            materialTransparente = Resources.Load<Material>("Materiales/Transparente");
            if (materialBase == null)
            {
                var g = GameObject.CreatePrimitive(PrimitiveType.Cube);
                materialBase = new Material(g.GetComponent<Renderer>().sharedMaterial);
                Object.DestroyImmediate(g);
            }
            if (materialEmision == null) materialEmision = materialBase;
            if (materialTransparente == null)
            {
                var sh = Shader.Find("Sprites/Default");
                materialTransparente = sh != null ? new Material(sh) : materialBase;
            }
        }

        public static Material Mat(Color c, float brillo = 0.1f, Color? emision = null)
        {
            Iniciar();
            long clave = ((long)ColorAInt(c) * 397 + Mathf.RoundToInt(brillo * 100)) * 397 + (emision.HasValue ? ColorAInt(emision.Value) : 7);
            Material m;
            if (cache.TryGetValue(clave, out m) && m != null) return m;
            m = new Material(emision.HasValue ? materialEmision : materialBase);
            m.color = c;
            if (m.HasProperty("_Glossiness")) m.SetFloat("_Glossiness", brillo);
            if (m.HasProperty("_Metallic")) m.SetFloat("_Metallic", 0f);
            if (emision.HasValue && m.HasProperty("_EmissionColor"))
            {
                m.EnableKeyword("_EMISSION");
                m.SetColor("_EmissionColor", emision.Value);
                m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            }
            cache[clave] = m;
            return m;
        }

        /// <summary>Material semitransparente sin iluminación (para fantasmas, zonas y efectos).</summary>
        public static Material MatTransparente(Color c)
        {
            Iniciar();
            var m = new Material(materialTransparente);
            m.color = c;
            return m;
        }

        public static Material MatTextura(Texture2D tex)
        {
            Iniciar();
            var m = new Material(materialBase);
            m.mainTexture = tex;
            m.color = Color.white;
            if (m.HasProperty("_Glossiness")) m.SetFloat("_Glossiness", 0.05f);
            return m;
        }

        static int ColorAInt(Color c)
        {
            Color32 k = c;
            return (k.r << 24) | (k.g << 16) | (k.b << 8) | k.a;
        }

        public static Color Hex(string hex)
        {
            Color c;
            return ColorUtility.TryParseHtmlString(hex, out c) ? c : Color.magenta;
        }

        public static Color Variar(Color c, float cuanto) =>
            new Color(Mathf.Clamp01(c.r + cuanto), Mathf.Clamp01(c.g + cuanto), Mathf.Clamp01(c.b + cuanto), c.a);

        public static GameObject Primitiva(PrimitiveType tipo, Transform padre, Vector3 pos, Vector3 escala, Color color,
                                           Quaternion? rot = null, float brillo = 0.1f, Color? emision = null)
        {
            var g = GameObject.CreatePrimitive(tipo);
            var col = g.GetComponent<Collider>();
            if (col != null) Object.Destroy(col);
            g.transform.SetParent(padre, false);
            g.transform.localPosition = pos;
            g.transform.localScale = escala;
            if (rot.HasValue) g.transform.localRotation = rot.Value;
            g.GetComponent<Renderer>().sharedMaterial = Mat(color, brillo, emision);
            return g;
        }

        public static GameObject Cubo(Transform p, Vector3 pos, Vector3 esc, Color c, float rotY = 0) =>
            Primitiva(PrimitiveType.Cube, p, pos, esc, c, rotY != 0 ? Quaternion.Euler(0, rotY, 0) : (Quaternion?)null);

        /// <summary>Cilindro apoyado en el suelo: pos es el centro de la base; alto es la altura total.</summary>
        public static GameObject Cilindro(Transform p, Vector3 pos, float diametro, float alto, Color c) =>
            Primitiva(PrimitiveType.Cylinder, p, pos + Vector3.up * alto * 0.5f, new Vector3(diametro, alto * 0.5f, diametro), c);

        public static GameObject Esfera(Transform p, Vector3 pos, float d, Color c, float brillo = 0.1f, Color? emision = null) =>
            Primitiva(PrimitiveType.Sphere, p, pos, Vector3.one * d, c, null, brillo, emision);

        public static GameObject ConMalla(Mesh malla, Transform p, Vector3 pos, Vector3 esc, Color c, Quaternion? rot = null, Color? emision = null)
        {
            var g = new GameObject(malla.name);
            g.transform.SetParent(p, false);
            g.transform.localPosition = pos;
            g.transform.localScale = esc;
            if (rot.HasValue) g.transform.localRotation = rot.Value;
            g.AddComponent<MeshFilter>().sharedMesh = malla;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = Mat(c, 0.1f, emision);
            return g;
        }

        /// <summary>Cono o pirámide con la base (radio 0,5) en y = 0 y el vértice en y = 1.</summary>
        public static GameObject Cono(Transform p, Vector3 pos, float diametro, float alto, Color c, int lados = 12, float rotY = 0) =>
            ConMalla(MallaCono(lados), p, pos, new Vector3(diametro, alto, diametro), c, Quaternion.Euler(0, rotY + (lados == 4 ? 45 : 0), 0));

        /// <summary>Tejado a dos aguas: base de ancho x fondo en y = 0, cumbrera a lo largo de z.</summary>
        public static GameObject Tejado(Transform p, Vector3 pos, float ancho, float fondo, float alto, Color c, float rotY = 0) =>
            ConMalla(MallaPrisma(), p, pos, new Vector3(ancho, alto, fondo), c, Quaternion.Euler(0, rotY, 0));

        /// <summary>Tronco de pirámide (pilono): base 1x1, la cara de arriba se estrecha según «arriba».</summary>
        public static GameObject Pilono(Transform p, Vector3 pos, Vector3 esc, Color c, float arriba = 0.75f, float rotY = 0) =>
            ConMalla(MallaTronco(arriba), p, pos, esc, c, Quaternion.Euler(0, rotY, 0));

        public static Mesh MallaCono(int lados)
        {
            string k = "cono" + lados;
            Mesh m;
            if (mallas.TryGetValue(k, out m)) return m;
            var v = new List<Vector3>();
            var t = new List<int>();
            for (int i = 0; i < lados; i++)
            {
                float a0 = i * Mathf.PI * 2 / lados, a1 = (i + 1) * Mathf.PI * 2 / lados;
                var p0 = new Vector3(Mathf.Cos(a0) * 0.5f, 0, Mathf.Sin(a0) * 0.5f);
                var p1 = new Vector3(Mathf.Cos(a1) * 0.5f, 0, Mathf.Sin(a1) * 0.5f);
                int b = v.Count;
                v.Add(p0); v.Add(Vector3.up); v.Add(p1);
                t.Add(b); t.Add(b + 1); t.Add(b + 2);
                b = v.Count;
                v.Add(p0); v.Add(p1); v.Add(Vector3.zero);
                t.Add(b); t.Add(b + 1); t.Add(b + 2);
            }
            m = Crear(k, v, t);
            mallas[k] = m;
            return m;
        }

        public static Mesh MallaPrisma()
        {
            const string k = "prisma";
            Mesh m;
            if (mallas.TryGetValue(k, out m)) return m;
            var a = new Vector3(-0.5f, 0, -0.5f); var b = new Vector3(0.5f, 0, -0.5f);
            var c = new Vector3(0.5f, 0, 0.5f); var d = new Vector3(-0.5f, 0, 0.5f);
            var e = new Vector3(0, 1, -0.5f); var f = new Vector3(0, 1, 0.5f);
            var v = new List<Vector3>(); var t = new List<int>();
            void Tri(Vector3 p, Vector3 q, Vector3 r) { int i = v.Count; v.Add(p); v.Add(q); v.Add(r); t.Add(i); t.Add(i + 1); t.Add(i + 2); }
            void Quad(Vector3 p, Vector3 q, Vector3 r, Vector3 s) { Tri(p, q, r); Tri(p, r, s); }
            Tri(a, e, b);          // frontón delantero
            Tri(c, f, d);          // frontón trasero
            Quad(a, d, f, e);      // faldón izquierdo
            Quad(b, e, f, c);      // faldón derecho
            Quad(a, b, c, d);      // base
            m = Crear(k, v, t);
            mallas[k] = m;
            return m;
        }

        public static Mesh MallaTronco(float arriba)
        {
            string k = "tronco" + Mathf.RoundToInt(arriba * 100);
            Mesh m;
            if (mallas.TryGetValue(k, out m)) return m;
            float s = 0.5f * arriba;
            var b0 = new Vector3(-0.5f, 0, -0.5f); var b1 = new Vector3(0.5f, 0, -0.5f);
            var b2 = new Vector3(0.5f, 0, 0.5f); var b3 = new Vector3(-0.5f, 0, 0.5f);
            var t0 = new Vector3(-s, 1, -s); var t1 = new Vector3(s, 1, -s);
            var t2 = new Vector3(s, 1, s); var t3 = new Vector3(-s, 1, s);
            var v = new List<Vector3>(); var t = new List<int>();
            void Tri(Vector3 p, Vector3 q, Vector3 r) { int i = v.Count; v.Add(p); v.Add(q); v.Add(r); t.Add(i); t.Add(i + 1); t.Add(i + 2); }
            void Quad(Vector3 p, Vector3 q, Vector3 r, Vector3 w) { Tri(p, q, r); Tri(p, r, w); }
            Quad(b0, t0, t1, b1);
            Quad(b1, t1, t2, b2);
            Quad(b2, t2, t3, b3);
            Quad(b3, t3, t0, b0);
            Quad(t0, t3, t2, t1);
            Quad(b0, b1, b2, b3);
            m = Crear(k, v, t);
            mallas[k] = m;
            return m;
        }

        static Mesh Crear(string nombre, List<Vector3> v, List<int> t)
        {
            var m = new Mesh { name = nombre };
            m.SetVertices(v);
            m.SetTriangles(t, 0);
            // los triángulos se escribieron en sentido horario visto desde fuera para Unity
            m.RecalculateNormals();
            m.RecalculateBounds();
            return m;
        }

        public static Font Fuente
        {
            get
            {
                if (fuente == null) fuente = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
                return fuente;
            }
        }

        public static void QuitarSombras(GameObject g)
        {
            foreach (var r in g.GetComponentsInChildren<Renderer>())
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }
    }
}
