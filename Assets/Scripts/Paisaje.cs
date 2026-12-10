using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// El paisaje que rodea una base, con las piezas de Blender de su civilización (Herramientas/blender_paisaje.py →
    /// Resources/Modelos/Edificios/paisaje_&lt;estilo&gt;.fbx). La parcela queda llana; alrededor, un terreno con lomas que
    /// suben hacia el bosque, el cauce del río (Avalorn, Nekhar) o la costa (puerto), y por capas: matas, flores y piedras
    /// junto a la parcela, el bosque (o el palmeral, o el desierto) más lejos y las montañas al fondo. Cada civilización
    /// pone además lo suyo: el puente y el corro de piedras de Avalorn, los rebaños y las piedras rúnicas de Nordmark, los
    /// jardines en terrazas de Zahar, las pirámides, falucas y papiros de Nekhar, el acueducto, viñas y olivares del Imperio.
    /// (Propuesta, no canon: qué lleva cada tierra.) Si no hay piezas para el estilo, VistaCiudad dibuja el de siempre.
    /// </summary>
    public class Paisaje
    {
        readonly Transform raiz;
        readonly Base b;
        readonly Civilizacion civ;
        readonly string estilo;
        readonly System.Random rng;
        readonly int T;
        readonly List<string> piezas;
        readonly float ox, oz;
        readonly bool puerto, rio;
        readonly float anchoRio, lomas, borde;
        readonly List<(Vector2 c, float r)> ocupado = new List<(Vector2, float)>();
        readonly List<(List<Vector2> pts, float ancho, bool losas)> caminos = new List<(List<Vector2>, float, bool)>();
        float zPuente = float.NaN;

        public static bool Hay(Civilizacion civ) => ModeloEdificio.PiezasPaisaje(civ.estilo).Count > 0;

        /// <summary>Ancho del río que corre al oeste de la ciudad (0 si no hay río).</summary>
        public static float AnchoRio(Civilizacion civ, bool puerto) =>
            puerto ? 0 : civ.estilo == "nilotico" ? 9f : civ.estilo == "celta" ? 3.5f : 0f;

        /// <summary>El eje del río (x), al oeste de la parcela.</summary>
        public static float EjeRio(float ancho) => -4f - ancho * 0.5f;

        public Paisaje(Transform raiz, Base b, int semilla)
        {
            this.raiz = raiz; this.b = b; civ = b.Civ; estilo = civ.estilo;
            rng = new System.Random(semilla * 13 + 5);
            T = Base.Tam;
            piezas = ModeloEdificio.PiezasPaisaje(estilo);
            ox = R(0, 100); oz = R(0, 100);
            puerto = b.EsPuerto;
            anchoRio = AnchoRio(civ, puerto);
            rio = anchoRio > 0;
            switch (estilo)
            {
                case "nordico": lomas = 3.4f; borde = 6f; break;
                case "celta": lomas = 2.6f; borde = 5f; break;
                case "imperial": lomas = 2.4f; borde = 5f; break;
                case "persa": lomas = 2.2f; borde = 7f; break;
                default: lomas = 0.5f; borde = 1.2f; break;        // el valle del Hapet: llano
            }
        }

        float R(float a, float c) => a + (float)rng.NextDouble() * (c - a);
        static float S(float a, float c, float x) { float t = Mathf.Clamp01((x - a) / (c - a)); return t * t * (3 - 2 * t); }

        float RioX => EjeRio(anchoRio);

        /// <summary>Distancia a la parcela (0 dentro).</summary>
        public float Fuera(float x, float z)
        {
            float dx = Mathf.Max(0, Mathf.Max(-x, x - T)), dz = Mathf.Max(0, Mathf.Max(-z, z - T));
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        float Ruido(float x, float z) =>
            Mathf.PerlinNoise(ox + x * 0.035f, oz + z * 0.035f) * 0.65f + Mathf.PerlinNoise(ox * 1.7f + x * 0.11f, oz * 1.3f + z * 0.11f) * 0.35f;

        /// <summary>La altura del terreno: llano en la parcela y su orla, lomas más allá y el cauce del río y la costa por debajo.</summary>
        public float Altura(float x, float z)
        {
            float d = Fuera(x, z);
            if (d <= 0) return -0.05f;
            float h = lomas * S(2.5f, 22f, d) * (0.2f + 1.15f * Ruido(x, z))
                    + borde * S(24f, 70f, d) * (0.5f + 0.9f * Ruido(z + 57f, x - 31f));
            if (rio)
            {
                float dr = Mathf.Abs(x - RioX), semi = anchoRio * 0.5f;
                h *= S(semi + 0.5f, semi + 10f, dr);
                h = Mathf.Lerp(-0.55f, h, S(semi - 0.8f, semi + 1.0f, dr));
            }
            if (puerto)
            {
                h *= S(13f, 24f, z);
                h = Mathf.Lerp(-0.8f, h, S(9.5f, 12.6f, z));
            }
            h *= S(0.2f, 3.5f, d);
            return h - 0.05f;
        }

        public void Crear()
        {
            Caminos();
            Terreno();
            var cosas = new GameObject("Paisaje").transform;
            cosas.SetParent(raiz, false);
            Especiales(cosas);
            Cerca(cosas);
            Bosque(cosas);
            Pasto(cosas);
            Montanas(cosas);
            StaticBatchingUtility.Combine(cosas.gameObject);
        }

        // ───────────────────────── terreno ─────────────────────────

        void Terreno()
        {
            const float lado = 280f;
            const int N = 176;                  // vértices por lado
            const int LT = 1024;                // texturas de color y de mezcla (≈ 0,27 casillas por píxel: los caminos salen nítidos)
            float x0 = T * 0.5f - lado * 0.5f, z0 = T * 0.5f - lado * 0.5f;
            var alturas = new float[N * N];
            var vs = new Vector3[N * N];
            var uv = new Vector2[N * N];
            for (int j = 0; j < N; j++)
                for (int i = 0; i < N; i++)
                {
                    float x = x0 + lado * i / (N - 1), z = z0 + lado * j / (N - 1);
                    float h = Altura(x, z);
                    alturas[j * N + i] = h;
                    vs[j * N + i] = new Vector3(x, h, z);
                    uv[j * N + i] = new Vector2((float)i / (N - 1), (float)j / (N - 1));
                }
            var tris = new int[(N - 1) * (N - 1) * 6];
            int k = 0;
            for (int j = 0; j < N - 1; j++)
                for (int i = 0; i < N - 1; i++)
                {
                    int a = j * N + i;
                    tris[k++] = a; tris[k++] = a + N; tris[k++] = a + 1;
                    tris[k++] = a + 1; tris[k++] = a + N; tris[k++] = a + N + 1;
                }
            var malla = new Mesh { name = "Terreno" };
            malla.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            malla.vertices = vs; malla.uv = uv; malla.triangles = tris;
            malla.RecalculateNormals();
            malla.RecalculateTangents();        // para el relieve de las texturas de detalle
            malla.RecalculateBounds();

            // pendiente en cada vértice (subida por casilla)
            float paso = lado / (N - 1);
            var pendiente = new float[N * N];
            for (int j = 0; j < N; j++)
                for (int i = 0; i < N; i++)
                {
                    float dx = alturas[j * N + Mathf.Min(i + 1, N - 1)] - alturas[j * N + Mathf.Max(i - 1, 0)];
                    float dz = alturas[Mathf.Min(j + 1, N - 1) * N + i] - alturas[Mathf.Max(j - 1, 0) * N + i];
                    pendiente[j * N + i] = Mathf.Sqrt(dx * dx + dz * dz) / (2 * paso);
                }
            float Rejilla(float[] campo, float wx, float wz)
            {
                float fi = Mathf.Clamp((wx - x0) / paso, 0, N - 1.001f), fj = Mathf.Clamp((wz - z0) / paso, 0, N - 1.001f);
                int i0 = (int)fi, j0 = (int)fj; float tx = fi - i0, tz = fj - j0;
                float a0 = Mathf.Lerp(campo[j0 * N + i0], campo[j0 * N + i0 + 1], tx);
                float a1 = Mathf.Lerp(campo[(j0 + 1) * N + i0], campo[(j0 + 1) * N + i0 + 1], tx);
                return Mathf.Lerp(a0, a1, tz);
            }

            // los caminos, a la resolución de la textura: distancia a cada uno, en medios anchos (1 = el borde)
            var enCamino = new float[LT * LT];
            var deLosas = new bool[LT * LT];
            for (int i = 0; i < enCamino.Length; i++) enCamino[i] = 99f;
            float ppu = LT / lado;
            foreach (var (pts, ancho, losas) in caminos)
                for (int s = 0; s + 1 < pts.Count; s++)
                {
                    Vector2 pa = pts[s], pb = pts[s + 1];
                    float margen = ancho * 0.9f + 0.5f;
                    int xa = Mathf.Max(0, (int)((Mathf.Min(pa.x, pb.x) - margen - x0) * ppu)), xb = Mathf.Min(LT - 1, (int)((Mathf.Max(pa.x, pb.x) + margen - x0) * ppu) + 1);
                    int ya = Mathf.Max(0, (int)((Mathf.Min(pa.y, pb.y) - margen - z0) * ppu)), yb = Mathf.Min(LT - 1, (int)((Mathf.Max(pa.y, pb.y) + margen - z0) * ppu) + 1);
                    var ab = pb - pa; float l2 = Mathf.Max(ab.sqrMagnitude, 1e-4f);
                    for (int y = ya; y <= yb; y++)
                        for (int x = xa; x <= xb; x++)
                        {
                            var q = new Vector2(x0 + (x + 0.5f) / ppu, z0 + (y + 0.5f) / ppu);
                            float t = Mathf.Clamp01(Vector2.Dot(q - pa, ab) / l2);
                            float dn = (q - (pa + ab * t)).magnitude / (ancho * 0.5f);
                            int id = y * LT + x;
                            if (dn < enCamino[id]) { enCamino[id] = dn; deLosas[id] = losas; }
                        }
                }

            // el color de cada zona y el reparto de las capas de detalle
            var px = new Color[LT * LT];
            var pesos = new float[LT * LT * Suelo.Capas];
            Color claro = civ.Suelo, manchas = civ.Suelo2;
            bool seco = estilo == "persa" || estilo == "nilotico";
            Color sombraBosque = Color.Lerp(Visual.Variar(civ.Suelo2, -0.14f), new Color(0.12f, 0.16f, 0.1f), seco ? 0.08f : 0.3f);
            Color alto = estilo == "nordico" ? new Color(0.36f, 0.38f, 0.34f) : estilo == "persa" ? new Color(0.72f, 0.58f, 0.42f)
                       : estilo == "nilotico" ? new Color(0.86f, 0.72f, 0.5f) : Color.Lerp(civ.Suelo2, new Color(0.5f, 0.48f, 0.38f), 0.45f);
            Color arena = Color.Lerp(new Color(0.86f, 0.79f, 0.6f), civ.Camino, 0.3f);
            Color limo = new Color(0.36f, 0.42f, 0.24f);
            // un tercer tono en manchas grandes (hierba agostada; en lo seco, tierra más roja): el prado no es de un solo verde
            Color tercero = seco ? Visual.Variar(Color.Lerp(civ.Suelo, new Color(0.7f, 0.5f, 0.36f), 0.35f), -0.03f)
                                 : Color.Lerp(civ.Suelo, new Color(0.64f, 0.62f, 0.34f), 0.4f);
            var colCapa = new Color[Suelo.Capas];
            colCapa[Suelo.Tierra] = Color.Lerp(civ.Camino, new Color(0.45f, 0.34f, 0.24f), seco ? 0.3f : 0.55f);
            colCapa[Suelo.Arena] = arena;
            colCapa[Suelo.Roca] = estilo == "nordico" ? new Color(0.47f, 0.48f, 0.46f) : estilo == "persa" ? new Color(0.68f, 0.56f, 0.45f)
                                : estilo == "nilotico" ? new Color(0.78f, 0.64f, 0.46f) : new Color(0.58f, 0.56f, 0.5f);
            // en lo seco, tierra pisada más oscura que la arena: si no, el camino no se ve
            colCapa[Suelo.Camino] = seco ? Color.Lerp(civ.Camino, new Color(0.52f, 0.42f, 0.3f), 0.5f) : Visual.Variar(civ.Camino, -0.03f);
            colCapa[Suelo.Hojarasca] = Color.Lerp(sombraBosque, new Color(0.40f, 0.30f, 0.19f), 0.5f);
            colCapa[Suelo.Nieve] = new Color(0.92f, 0.94f, 0.97f);
            colCapa[Suelo.Losas] = Color.Lerp(civ.Camino, new Color(0.66f, 0.64f, 0.6f), 0.4f);
            float hMax = lomas + borde * 1.4f;
            var w = new float[Suelo.Capas];
            for (int y = 0; y < LT; y++)
                for (int x = 0; x < LT; x++)
                {
                    float wx = x0 + (x + 0.5f) * lado / LT, wz = z0 + (y + 0.5f) * lado / LT;
                    float n = Mathf.PerlinNoise(ox + wx * 0.07f, oz + wz * 0.07f) * 0.6f + Mathf.PerlinNoise(ox + wx * 0.3f, oz + wz * 0.3f) * 0.4f;
                    var c = Color.Lerp(claro, manchas, S(0.3f, 0.75f, n));
                    float gm = Mathf.PerlinNoise(ox * 0.5f + wx * 0.02f, oz * 0.5f + wz * 0.02f);
                    c = Color.Lerp(c, tercero, S(0.52f, 0.72f, gm) * 0.6f);
                    float d = Fuera(wx, wz);
                    float h = Rejilla(alturas, wx, wz), pend = Rejilla(pendiente, wx, wz);
                    c = Color.Lerp(c, alto, Mathf.Clamp01(h / hMax) * 0.55f);
                    float bosque = S(5f, 22f, d + (n - 0.5f) * 8f);
                    c = Color.Lerp(c, sombraBosque, bosque * (seco ? 0.35f : 0.4f));
                    float calvas = S(0.6f, 0.76f, Mathf.PerlinNoise(oz + wx * 0.09f, ox + wz * 0.09f));

                    System.Array.Clear(w, 0, w.Length);
                    switch (estilo)
                    {
                        case "persa":       // estepa: hierba rala sobre tierra
                            w[Suelo.Hierba] = 0.55f * (1 - S(18f, 40f, d) * 0.5f); w[Suelo.Tierra] = 0.45f + 0.6f * calvas + S(18f, 40f, d) * 0.4f; break;
                        case "nilotico":    // desierto, con la tierra asomando
                            w[Suelo.Arena] = 1f; w[Suelo.Tierra] = 0.25f + 0.5f * calvas; break;
                        case "imperial":
                            w[Suelo.Hierba] = 1f; w[Suelo.Tierra] = 0.75f * calvas; break;
                        default:
                            w[Suelo.Hierba] = 1f; w[Suelo.Tierra] = 0.55f * calvas; break;
                    }
                    if (!seco)
                    {
                        w[Suelo.Hojarasca] = bosque * 0.85f;
                        w[Suelo.Hierba] *= 1 - bosque * 0.6f;
                    }
                    float roca = S(0.32f, 0.75f, pend + (n - 0.5f) * 0.15f) + (estilo == "nilotico" ? 0 : S(hMax * 0.55f, hMax * 0.95f, h) * 0.5f);
                    w[Suelo.Roca] = roca * (estilo == "nordico" ? 1.4f : 1f);
                    if (estilo == "nordico") w[Suelo.Nieve] = S(6.8f, 8.8f, h + (n - 0.5f) * 3f) * 2f;
                    if (rio)
                    {
                        float dr = Mathf.Abs(wx - RioX), semi = anchoRio * 0.5f;
                        if (estilo == "nilotico")
                        {
                            float vega = 1 - S(semi + 2f, semi + 14f + n * 6f, dr);      // la vega verde del Hapet
                            c = Color.Lerp(c, limo, vega);
                            w[Suelo.Hierba] += vega * 1.6f; w[Suelo.Tierra] += vega * 0.5f; w[Suelo.Arena] *= 1 - vega;
                        }
                        float orilla = 1 - S(semi + 0.2f, semi + 1.4f, dr);
                        w[Suelo.Arena] += orilla * 2.2f; w[Suelo.Tierra] += orilla * (seco ? 0 : 1f);
                        w[Suelo.Hierba] *= 1 - orilla; w[Suelo.Hojarasca] *= 1 - orilla;
                    }
                    if (puerto)
                    {
                        float playa = 1 - S(12.2f, 14.2f, wz);
                        w[Suelo.Arena] += playa * 3f; w[Suelo.Hierba] *= 1 - playa; w[Suelo.Hojarasca] *= 1 - playa;
                    }
                    int id = y * LT + x;
                    float cam = 1 - S(0.7f, 1.15f, enCamino[id] + (n - 0.5f) * 0.35f);
                    if (cam > 0)
                    {
                        for (int i = 0; i < Suelo.Capas; i++) w[i] *= 1 - cam;
                        w[deLosas[id] ? Suelo.Losas : Suelo.Camino] += cam * 1.5f;
                    }
                    // el color: el de cada capa, por su peso (la hierba lleva el de la zona)
                    colCapa[Suelo.Hierba] = c;
                    float suma = 0; Color mezcla = Color.black;
                    for (int i = 0; i < Suelo.Capas; i++) { suma += w[i]; mezcla += colCapa[i] * w[i]; pesos[id * Suelo.Capas + i] = w[i]; }
                    if (seco) { mezcla += c * 0.35f * suma; suma *= 1.35f; }     // en lo seco, la arena y la tierra cogen el tono de la zona
                    px[id] = suma > 0 ? mezcla / suma : c;
                }
            var tex = new Texture2D(LT, LT, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear, anisoLevel = 4, name = "TerrenoColor" };
            tex.SetPixels(px);
            tex.Apply(true, true);

            var g = new GameObject("Terreno");
            g.transform.SetParent(raiz, false);
            g.AddComponent<MeshFilter>().sharedMesh = malla;
            var r = g.AddComponent<MeshRenderer>();
            Material mat = null;
            if (Suelo.Hay)
            {
                Suelo.Mapas(pesos, LT, LT, out var m1, out var m2);
                mat = Suelo.Material(tex, m1, m2);
            }
            r.sharedMaterial = mat != null ? mat : Visual.MatTextura(tex);
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = true;
        }

        // ───────────────────────── caminos ─────────────────────────

        /// <summary>
        /// Los caminos que salen de la ciudad: el principal por delante (en Zahar, entre los cipreses; en el Imperio, la
        /// calzada enlosada con su miliario), otro hacia el este, una senda al norte donde no estorban las terrazas ni el
        /// acueducto, y al oeste el que cruza el puente de Avalorn o baja a la orilla del Hapet. En el puerto, a los lados y
        /// tierra adentro. Se pintan en el suelo y se reservan: ni árboles ni piedras encima. (Propuesta, no canon.)
        /// </summary>
        void Caminos()
        {
            bool losas = estilo == "imperial";
            float ancho = estilo == "imperial" ? 2.4f : estilo == "nordico" ? 1.7f : 2.0f;
            if (rio && estilo == "celta") zPuente = R(T * 0.3f, T * 0.7f);
            bool norte = estilo != "persa" && estilo != "imperial";
            if (!puerto)
            {
                Camino(new Vector2(T * 0.5f, -0.2f), new Vector2(0, -1), 72, ancho, losas, 20f);
                Camino(new Vector2(T + 0.2f, T * 0.5f), new Vector2(1, 0), 66, ancho * 0.85f, losas, 6f);
                if (norte) Camino(new Vector2(T * 0.5f, T + 0.2f), new Vector2(0, 1), 60, 1.3f, false, 4f);
                if (!float.IsNaN(zPuente)) Camino(new Vector2(-0.2f, zPuente), new Vector2(-1, 0), 60, ancho * 0.85f, false, 16f, true);
                else if (rio) Camino(new Vector2(-0.2f, T * 0.5f), new Vector2(-1, 0), 4f, 1.8f, false, 99f);
                else Camino(new Vector2(-0.2f, T * 0.5f), new Vector2(-1, 0), 60, ancho * 0.85f, losas, 6f);
            }
            else
            {
                if (norte) Camino(new Vector2(T * 0.5f, T + 0.2f), new Vector2(0, 1), 66, ancho, losas, 8f);
                Camino(new Vector2(T + 0.2f, 27f), new Vector2(1, 0), 64, ancho * 0.9f, losas, 6f);
                Camino(new Vector2(-0.2f, 27f), new Vector2(-1, 0), 64, ancho * 0.9f, losas, 6f);
            }
        }

        /// <summary>Un camino desde «a» hacia «dir», recto los primeros «recto» y luego serpenteando un poco.</summary>
        void Camino(Vector2 a, Vector2 dir, float largo, float ancho, bool losas, float recto, bool cruzaRio = false)
        {
            var pts = new List<Vector2> { a };
            var p = a;
            float ang0 = Mathf.Atan2(dir.y, dir.x), sem = R(0, 100);
            for (float s = 2f; s <= largo + 0.01f; s += 2f)
            {
                float giro = (Mathf.PerlinNoise(sem + s * 0.03f, sem * 0.7f) - 0.5f) * 1.9f * S(recto, recto + 14f, s);
                p += new Vector2(Mathf.Cos(ang0 + giro), Mathf.Sin(ang0 + giro)) * 2f;
                if (Fuera(p.x, p.y) <= 0) break;
                if (puerto && p.y < 14f) break;
                if (rio && !cruzaRio && Mathf.Abs(p.x - RioX) < anchoRio * 0.5f + 0.8f) break;
                if (Mathf.Abs(p.x - T * 0.5f) > 130 || Mathf.Abs(p.y - T * 0.5f) > 130) break;
                pts.Add(p);
            }
            if (pts.Count < 2) return;
            caminos.Add((pts, ancho, losas));
            foreach (var q in pts) Reservar(q.x, q.y, ancho * 0.5f + 0.7f);
        }

        // ───────────────────────── piezas ─────────────────────────

        IEnumerable<string> Con(string prefijo) => piezas.Where(p => p.StartsWith(prefijo));
        bool Tiene(string prefijo) => piezas.Any(p => p.StartsWith(prefijo));

        /// <summary>Una pieza al azar de las que empiezan por el prefijo; los pesos favorecen las que contienen una clave.</summary>
        string Elegir(string prefijo, params (string clave, float peso)[] pesos)
        {
            var lista = Con(prefijo).ToList();
            if (lista.Count == 0) return null;
            var w = lista.Select(p =>
            {
                if (pesos.Length == 0) return 1f;
                float s = 0; foreach (var (c, pe) in pesos) if (p.Contains(c)) s += pe;
                return s;
            }).ToArray();
            float tot = w.Sum();
            if (tot <= 0) return null;
            float t = R(0, tot);
            for (int i = 0; i < lista.Count; i++) { t -= w[i]; if (t <= 0) return lista[i]; }
            return lista[lista.Count - 1];
        }

        GameObject Poner(Transform padre, string nombre, float x, float z, float giro, float esc, bool sombra, float y = float.NaN, float escY = -1)
        {
            if (nombre == null) return null;
            var g = new GameObject(nombre);
            g.transform.SetParent(padre, false);
            g.transform.localPosition = new Vector3(x, float.IsNaN(y) ? Altura(x, z) - 0.04f : y, z);
            g.transform.localRotation = Quaternion.Euler(0, giro, 0);
            g.transform.localScale = new Vector3(esc, escY < 0 ? esc : escY, esc);
            if (ModeloEdificio.PiezaPaisaje(g.transform, estilo, nombre, sombra) == null) { Object.Destroy(g); return null; }
            return g;
        }

        void Reservar(float x, float z, float r) => ocupado.Add((new Vector2(x, z), r));

        bool Libre(float x, float z, float holgura)
        {
            if (x > -holgura && x < T + holgura && z > -holgura && z < T + holgura) return false;
            foreach (var (c, r) in ocupado) if ((new Vector2(x, z) - c).sqrMagnitude < r * r) return false;
            if (puerto && z < 13.2f) return false;
            if (rio && Mathf.Abs(x - RioX) < anchoRio * 0.5f + 0.7f) return false;
            return true;
        }

        /// <summary>Un sitio libre al azar a una distancia de la parcela entre dMin y dMax (null si no se encuentra).</summary>
        Vector2? Sitio(float dMin, float dMax, float radio, int intentos = 40)
        {
            for (int i = 0; i < intentos; i++)
            {
                float x = R(-dMax, T + dMax), z = R(-dMax, T + dMax);
                float d = Fuera(x, z);
                if (d < dMin || d > dMax || !Libre(x, z, 0.8f)) continue;
                return new Vector2(x, z);
            }
            return null;
        }

        void PonerVarias(Transform p, string nombre, int n, float dMin, float dMax, float radio, float escMin = 0.9f, float escMax = 1.15f, bool recto = false)
        {
            for (int i = 0; i < n; i++)
            {
                var s = Sitio(dMin, dMax, radio);
                if (s == null) continue;
                float giro = recto ? 90f * rng.Next(4) + R(-6, 6) : R(0, 360);
                if (Poner(p, nombre, s.Value.x, s.Value.y, giro, R(escMin, escMax), true) != null) Reservar(s.Value.x, s.Value.y, radio);
            }
        }

        // ───────────────────────── lo propio de cada tierra ─────────────────────────

        void Especiales(Transform p)
        {
            float semi = anchoRio * 0.5f;
            switch (estilo)
            {
                case "celta":
                    if (!float.IsNaN(zPuente))
                    {
                        float zp = zPuente;
                        Poner(p, "Puente_1", RioX, zp, 0, 1.15f, true, -0.05f);
                        Reservar(RioX, zp, 4f);
                        Orillas(p, "Juncos_", 34);
                    }
                    if (puerto) Acantilados(p, 1.0f);
                    if (Tiene("Monumento_circulo"))
                    {
                        float x = T + 10, z = puerto ? T + 8 : -9;
                        Poner(p, "Monumento_circulo", x, z, R(0, 360), 1.1f, true); Reservar(x, z, 5f);
                    }
                    Cercado(p, "Muro_1", 4f, 4, 6, 20, "Rebano_ovejas");
                    break;
                case "nordico":
                    PonerVarias(p, "Piedra_runica", 3, 4, 10, 1.4f);
                    PonerVarias(p, "Pajar_1", 5, 4, 13, 1.2f, 0.9f, 1.2f);
                    Cercado(p, "Cerca_1", 4f, 2, 6, 18, "Rebano_ovejas");
                    Cercado(p, "Cerca_1", 4f, 2, 6, 18, "Rebano_vacas");
                    break;
                case "persa":
                    // los jardines en terrazas de Shadraz, escalonados detrás de la ciudad
                    for (int fila = 0; fila < 2; fila++)
                        for (float x = -14 + fila * 3.75f; x < T + 15; x += 7.5f)
                        {
                            float z = T + 8f + fila * 4.6f;
                            float y = Mathf.Min(Altura(x - 3.4f, z - 1.5f), Altura(x + 3.4f, z - 1.5f), Altura(x, z)) - 0.1f;
                            Poner(p, "Terraza_1", x, z, 0, 1f, true, y);
                            Reservar(x, z, 4.2f);
                        }
                    if (!puerto)
                        for (float z = -3.5f; z > -18; z -= 2.6f)
                            foreach (float s in new[] { -1f, 1f })
                            {
                                float x = T * 0.5f + s * 3.2f;
                                Poner(p, "Arbol_cipres_1", x, z, R(0, 360), R(0.9f, 1.05f), true); Reservar(x, z, 0.9f);
                            }
                    PonerVarias(p, "Arbol_chinar_1", 4, 3, 9, 2.2f, 0.9f, 1.1f);
                    break;
                case "nilotico":
                    {
                        var lista = puerto
                            ? new[] { (new Vector2(-8, T + 8), 10f), (new Vector2(-17, T - 1), 6.5f) }
                            : new[] { (new Vector2(T + 8, -8), 10f), (new Vector2(T - 1, -17), 6.5f), (new Vector2(T + 17, 2), 5.5f) };
                        foreach (var (c, tam) in lista)
                        {
                            Poner(p, "Monumento_piramide", c.x, c.y, 0, tam / 10f, false, -0.06f);
                            Reservar(c.x, c.y, tam * 0.78f + 2.5f);
                            Reservar(c.x, c.y - tam * 0.5f - 2f, 3f);
                        }
                        foreach (var c in puerto ? new[] { new Vector2(T + 3.5f, T * 0.6f) } : new[] { new Vector2(T + 3.5f, -3.5f), new Vector2(T + 3.5f, T * 0.4f) })
                        {
                            Poner(p, "Monumento_obelisco", c.x, c.y, 0, 1f, true); Reservar(c.x, c.y, 1.2f);
                        }
                        if (rio)
                        {
                            // el palmeral de la orilla de enfrente, espeso; en la de acá, unas pocas palmeras y los cigoñales
                            for (int i = 0; i < 160; i++)
                            {
                                float x = RioX - semi - R(0.8f, 9f), z = R(-46, T + 46);
                                if (!Libre(x, z, 0.8f)) continue;
                                Poner(p, Elegir("Arbol_palmera"), x, z, R(0, 360), R(0.85f, 1.25f), Fuera(x, z) < 14f);
                                Reservar(x, z, 1.1f);
                            }
                            for (int i = 0; i < 14; i++)
                            {
                                float x = R(-3.0f, -1.4f), z = R(-30, T + 30);
                                if (!Libre(x, z, 0.8f)) continue;
                                Poner(p, Elegir("Arbol_palmera"), x, z, R(0, 360), R(0.8f, 1.1f), true); Reservar(x, z, 1.4f);
                            }
                            foreach (float z in new[] { T * 0.22f, T * 0.74f })
                            {
                                Poner(p, "Shaduf_1", RioX + semi + 0.9f, z, 90, 1.1f, true); Reservar(RioX + semi + 0.9f, z, 1.5f);
                            }
                            foreach (float z in new[] { T * 0.1f, T * 0.48f, T * 0.85f, T + 14f })
                                Poner(p, "Barca_faluca", RioX + R(-semi * 0.4f, semi * 0.4f), z, rng.Next(2) * 180 + R(-8, 8), 1.2f, true, -0.1f);
                            Orillas(p, "Juncos_", 60);
                        }
                        // dunas y cerros testigo en el desierto
                        for (int i = 0; i < 26; i++)
                        {
                            var s = Sitio(26, 75, 8f);
                            if (s == null) continue;
                            if (rio && s.Value.x < RioX - semi - 9f && s.Value.x > RioX - semi - 30f) continue;
                            Poner(p, Elegir("Duna_"), s.Value.x, s.Value.y, R(0, 360), R(0.9f, 1.5f), false, Altura(s.Value.x, s.Value.y) - 0.3f);
                            Reservar(s.Value.x, s.Value.y, 7f);
                        }
                        for (int i = 0; i < 5; i++)
                        {
                            var s = Sitio(55, 90, 12f);
                            if (s != null) Poner(p, "Monte_mesa", s.Value.x, s.Value.y, R(0, 360), R(0.8f, 1.3f), false, Altura(s.Value.x, s.Value.y) - 0.5f);
                        }
                    }
                    break;
                case "imperial":
                    Acueducto(p, T + 15f);
                    if (puerto) Acantilados(p, 0.95f);
                    PonerVarias(p, "Vina_1", 5, 5, 15, 2.4f, 0.95f, 1.1f, true);
                    for (int g = 0; g < 3; g++)        // olivares en cuadrícula
                    {
                        var s = Sitio(6, 18, 5f);
                        if (s == null) continue;
                        float giro = R(-10, 10);
                        var rot = Quaternion.Euler(0, giro, 0);
                        for (int a = -1; a <= 1; a++)
                            for (int c = -1; c <= 1; c++)
                            {
                                var o = rot * new Vector3(a * 2.6f, 0, c * 2.6f);
                                float x = s.Value.x + o.x, z = s.Value.y + o.z;
                                if (Fuera(x, z) < 1.5f) continue;
                                Poner(p, Elegir("Arbol_olivo"), x, z, R(0, 360), R(0.9f, 1.1f), true);
                            }
                        Reservar(s.Value.x, s.Value.y, 4.6f);
                    }
                    if (!puerto)
                    {
                        for (float z = -3.5f; z > -18; z -= 2.7f)
                            foreach (float s in new[] { -1f, 1f })
                            {
                                float x = T * 0.5f + s * 2.8f;
                                Poner(p, Elegir("Arbol_cipres"), x, z, R(0, 360), R(0.95f, 1.1f), true); Reservar(x, z, 0.9f);
                            }
                        Poner(p, "Miliario_1", T * 0.5f + 1.6f, -2.4f, 0, 1f, true); Reservar(T * 0.5f + 1.6f, -2.4f, 0.8f);
                    }
                    break;
            }
        }

        /// <summary>
        /// Campos cercados (con muro de piedra seca o con cerca de varas): un rectángulo de tramos con una entrada, y el ganado
        /// dentro si se pide. Mejor que tramos sueltos al azar, que parecían tiras caídas.
        /// </summary>
        void Cercado(Transform p, string pieza, float largo, int n, float dMin, float dMax, string dentro)
        {
            if (!Tiene(pieza)) return;
            for (int k = 0; k < n; k++)
            {
                int na = 2 + rng.Next(2), nf = 2;
                float w = na * largo, f = nf * largo;
                float giro = 90f * rng.Next(4) + R(-8, 8);
                var rot = Quaternion.Euler(0, giro, 0);
                Vector2? sitio = null;
                for (int t = 0; t < 30 && sitio == null; t++)
                {
                    var s = Sitio(dMin, dMax, 0);
                    if (s == null) continue;
                    bool ok = true;
                    foreach (var (a, c) in new[] { (-0.55f, -0.55f), (0.55f, -0.55f), (0.55f, 0.55f), (-0.55f, 0.55f), (0f, 0f) })
                    {
                        var q = rot * new Vector3(a * w, 0, c * f);
                        if (!Libre(s.Value.x + q.x, s.Value.y + q.z, 1.2f)) { ok = false; break; }
                    }
                    if (ok) sitio = s;
                }
                if (sitio == null) continue;
                var o = sitio.Value;
                int puerta = rng.Next(na);
                for (int lado = 0; lado < 4; lado++)
                {
                    bool largoX = lado % 2 == 0;
                    int tramos = largoX ? na : nf;
                    float sgn = lado < 2 ? -1 : 1;
                    for (int i = 0; i < tramos; i++)
                    {
                        if (lado == 0 && i == puerta) continue;      // la entrada
                        float u = (i + 0.5f) * largo - (tramos * largo) * 0.5f;
                        var loc = largoX ? new Vector3(u, 0, sgn * f * 0.5f) : new Vector3(sgn * w * 0.5f, 0, u);
                        var q = rot * loc;
                        Poner(p, pieza, o.x + q.x, o.y + q.z, giro + (largoX ? 0 : 90) + R(-3, 3), 1f, true);
                    }
                }
                if (dentro != null && Tiene(dentro)) Poner(p, dentro, o.x, o.y, R(0, 360), 1f, true);
                Reservar(o.x, o.y, Mathf.Max(w, f) * 0.62f + 0.6f);
            }
        }

        /// <summary>Matojos de juncos o papiros a lo largo de las dos orillas del río.</summary>
        void Orillas(Transform p, string prefijo, int n)
        {
            float semi = anchoRio * 0.5f;
            for (int i = 0; i < n; i++)
            {
                float lado = rng.Next(2) == 0 ? -1 : 1;
                float x = RioX + lado * (semi + R(-0.35f, 0.25f)), z = R(-40, T + 40);
                bool hueco = true;
                foreach (var (c, r) in ocupado) if ((new Vector2(x, z) - c).sqrMagnitude < r * r) hueco = false;
                if (!hueco) continue;
                Poner(p, Elegir(prefijo), x, z, R(0, 360), R(0.8f, 1.3f), Fuera(x, z) < 12f, -0.12f);
            }
        }

        /// <summary>Lienzos de acantilado a los lados de la bahía del puerto, mirando al mar.</summary>
        void Acantilados(Transform p, float esc)
        {
            if (!Tiene("Acantilado_")) return;
            // lienzos de 12 casillas cada 9: se solapan y la altura baja en las juntas, como cabos y calas
            var xs = new List<float>();
            for (float x = -6.5f; x > -52; x -= 9f) { xs.Add(x); xs.Add(T - x); }
            foreach (float x in xs)
            {
                float e = esc * R(0.95f, 1.2f);
                Poner(p, Elegir("Acantilado_"), x, 12.4f, R(-6, 6), e, Mathf.Abs(x - T * 0.5f) < 35f, -0.05f);
                Reservar(x, 14.5f, 6f);
            }
        }

        /// <summary>El acueducto, de lado a lado detrás de la ciudad: cada tramo apoya en el suelo y arriba van todos a nivel.</summary>
        void Acueducto(Transform p, float z)
        {
            if (!Tiene("Acueducto_")) return;
            const float largo = 6f, alto = 3.66f;
            var xs = new List<float>();
            for (float x = -52f; x < T + 52f; x += largo) xs.Add(x + largo * 0.5f);
            float cima = xs.Max(x => Mathf.Max(Altura(x - 2.5f, z), Altura(x + 2.5f, z))) + alto * 0.85f;
            foreach (float x in xs)
            {
                float y = Mathf.Min(Altura(x - 2.5f, z), Altura(x + 2.5f, z), Altura(x, z)) - 0.15f;
                Poner(p, "Acueducto_1", x, z, 0, 1f, Fuera(x, z) < 30f, y, Mathf.Max(0.6f, (cima - y) / alto));
            }
            for (float x = -52f; x < T + 52f; x += 2f) Reservar(x, z, 1.6f);
        }

        // ───────────────────────── capas de alrededor ─────────────────────────

        void Cerca(Transform p)
        {
            bool seco = estilo == "persa" || estilo == "nilotico";
            for (int i = 0; i < 460; i++)
            {
                float x = R(-13, T + 13), z = R(-13, T + 13);
                float d = Fuera(x, z);
                if (d > 11f || !Libre(x, z, 0.9f)) continue;
                // las flores salen a manchas (un prado florido aquí, nada allá)
                bool prado = Mathf.PerlinNoise(oz + x * 0.12f, ox + z * 0.12f) > (seco ? 0.66f : 0.55f);
                double t = rng.NextDouble();
                string nombre = prado && t < 0.7 ? Elegir("Flores_") : t < 0.62 ? Elegir("Mata_") : t < 0.93 ? "Roca_1" : Tiene("Tocon_") ? Elegir("Tocon_") : "Roca_1";
                if (nombre == null) continue;
                Poner(p, nombre, x, z, R(0, 360), R(0.75f, 1.25f), true);
                Reservar(x, z, 0.6f);
            }
        }

        /// <summary>
        /// Matas de hierba de briznas (Hierba_*) por todo lo cercano, a rodales: el suelo deja de verse liso. Sin sombra
        /// (son muchas y bajas) y sin reservar sitio. Más densas donde el ruido lo dice y al pie del bosque.
        /// </summary>
        void Pasto(Transform p)
        {
            if (!Tiene("Hierba_")) return;
            bool seco = estilo == "persa" || estilo == "nilotico";
            int n = seco ? 900 : 1700;
            for (int i = 0; i < n; i++)
            {
                float x = R(-28, T + 28), z = R(-28, T + 28);
                float d = Fuera(x, z);
                if (d < 0.6f || d > 27f || !Libre(x, z, 0.6f)) continue;
                float rodal = Mathf.PerlinNoise(oz + x * 0.09f + 13f, ox + z * 0.09f - 7f);
                if (rng.NextDouble() > S(0.3f, 0.7f, rodal) * 0.9f + 0.08f) continue;
                string nombre = Elegir("Hierba_", ("Hierba_1", 1.6f), ("Hierba_2", rodal > 0.6f ? 1.4f : 0.5f), ("Hierba_seca", 1f));
                Poner(p, nombre, x, z, R(0, 360), R(0.8f, 1.35f), false);
            }
        }

        void Bosque(Transform p)
        {
            float densidad = estilo switch { "nordico" => 1.0f, "celta" => 0.95f, "imperial" => 0.7f, "persa" => 0.4f, _ => 0.12f };
            for (int i = 0; i < 2600; i++)
            {
                float x = R(-50, T + 50), z = R(-50, T + 50);
                if (!Libre(x, z, 2.4f)) continue;
                float d = Fuera(x, z);
                // los árboles crecen en bosquecillos con claros entre medias (no repartidos por igual), y el bosque se
                // cierra al alejarse
                float claros = Mathf.PerlinNoise(ox * 0.3f + x * 0.07f, oz * 0.3f + z * 0.07f);
                float dens = Mathf.Min(1f, S(1.5f, 13f, d) * 0.55f + S(0.3f, 0.6f, claros) * S(2.5f, 8f, d) * 0.75f) * (d > 48 ? 0 : 1);
                if (rng.NextDouble() > dens * densidad + 0.03f) continue;
                float h = Altura(x, z);
                string nombre;
                if (rng.NextDouble() < 0.08) nombre = Elegir("Roca_");
                else nombre = estilo switch
                {
                    "nordico" => Elegir("Arbol_", ("abeto_", 4f), ("abetonieve", d > 22 || h > 3f ? 5f : 0.2f), ("abedul", d < 18 ? 2.5f : 0.6f)),
                    "celta" => Elegir("Arbol_", ("roble", 3f), ("haya", 2f), ("pino", d > 20 || h > 2.5f ? 4f : 1f), ("abedul", 1f)),
                    "persa" => Elegir("Arbol_", ("cipres", 3f), ("almendro", 2f), ("chinar", 1f), ("granado", 1f)),
                    "imperial" => Elegir("Arbol_", ("pinonero", 3f), ("cipres", 2f), ("encina", 3f), ("olivo", d < 16 ? 1.5f : 0.3f)),
                    _ => Elegir("Arbol_", ("acacia", 3f), ("sicomoro", 1f), ("palmera", 1f)),
                };
                float esc = R(0.85f, 1.25f) * (1f + Mathf.Clamp01((d - 10f) / 30f) * 0.45f);
                Poner(p, nombre, x, z, R(0, 360), esc, d < 14f);
                Reservar(x, z, nombre != null && nombre.StartsWith("Roca") ? 1.4f : 0.9f);
            }
        }

        void Montanas(Transform p)
        {
            if (!Tiene("Monte_")) return;
            int n = 24;
            for (int i = 0; i < n; i++)
            {
                float a = i / (float)n * Mathf.PI * 2 + R(-0.1f, 0.1f);
                float d = R(95, 125);
                float x = T * 0.5f + Mathf.Cos(a) * d, z = T * 0.5f + Mathf.Sin(a) * d;
                if (puerto && z < 0) continue;
                Poner(p, Elegir("Monte_", ("Monte_1", 1f), ("Monte_2", 1f), ("Monte_3", 1f)), x, z, R(0, 360), R(0.9f, 1.4f), false, -1.2f);
            }
        }
    }
}
