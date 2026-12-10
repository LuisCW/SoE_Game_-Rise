using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Dibuja una ciudad: el terreno con el clima de su civilización, la decoración de alrededor y
    /// los edificios. Sincronizar() rehace solo los edificios que han cambiado.
    /// La casilla (x, y) ocupa en el mundo el cuadrado [x, x+1] × [y, y+1].
    /// </summary>
    public class VistaCiudad : MonoBehaviour
    {
        public Base Ciudad { get; private set; }
        Arquitecto arq;
        Transform raizEdificios;
        readonly Dictionary<int, GameObject> objetos = new Dictionary<int, GameObject>();
        readonly Dictionary<int, string> firmas = new Dictionary<int, string>();
        readonly Dictionary<int, GameObject> iconos = new Dictionary<int, GameObject>();
        /// <summary>Edificios destruidos en batalla (se dibujan como ruinas).</summary>
        public readonly HashSet<int> Destruidos = new HashSet<int>();
        public bool MostrarIconos = true;
        /// <summary>Los héroes que defienden la base, paseando junto al centro (en la batalla, en cambio, luchan: ahí no se dibujan).</summary>
        public bool MostrarHeroes = true;
        Transform raizHeroes, raizGuarnicion;
        string firmaHeroes;
        readonly Dictionary<int, GameObject> guarniciones = new Dictionary<int, GameObject>();
        readonly Dictionary<int, string> firmasGuarnicion = new Dictionary<int, string>();

        GameObject zona;
        Texture2D texZona;
        GameObject seleccion;
        int idSeleccion = -1;

        public static Vector3 Celda(int x, int y) => new Vector3(x + 0.5f, 0, y + 0.5f);

        public Vector3 CentroDe(Edificio e)
        {
            float t = Ciudad.T(e).tamano;
            return new Vector3(e.x + t * 0.5f, 0, e.y + t * 0.5f);
        }

        public void Iniciar(Base c, int semilla)
        {
            Ciudad = c;
            arq = new Arquitecto(c.Civ, semilla);
            CrearTerreno(semilla);
            raizEdificios = new GameObject("Edificios").transform;
            raizEdificios.SetParent(transform, false);
            Sincronizar();
        }

        // ───────────────────────── terreno ─────────────────────────

        void CrearTerreno(int semilla)
        {
            var civ = Ciudad.Civ;
            var rng = new System.Random(semilla * 7 + 3);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            int T = Base.Tam;

            // con las piezas de Blender de su civilización, el paisaje lo hace Paisaje (terreno con relieve y todo lo de alrededor)
            bool conPaisaje = Paisaje.Hay(civ);
            // llanura exterior con textura (como el prado de Clash): hierba con manchas que se oscurece hacia el bosque
            if (!conPaisaje)
            {
                const int LT = 256;
                const float lado = 260f;
                var texL = new Texture2D(LT, LT, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
                var pxL = new Color[LT * LT];
                float lx = R(0, 100), ly = R(0, 100);
                Color claro = Visual.Variar(civ.Suelo, -0.03f), manchas = Visual.Variar(civ.Suelo2, -0.02f);
                Color bosque = Color.Lerp(Visual.Variar(civ.Suelo2, -0.16f), new Color(0.12f, 0.16f, 0.1f), civ.estilo == "persa" || civ.estilo == "nilotico" ? 0.1f : 0.35f);
                for (int y = 0; y < LT; y++)
                    for (int x = 0; x < LT; x++)
                    {
                        float wx = T * 0.5f - lado * 0.5f + (x + 0.5f) * lado / LT, wz = T * 0.5f - lado * 0.5f + (y + 0.5f) * lado / LT;
                        float n = Mathf.PerlinNoise(lx + wx * 0.06f, ly + wz * 0.06f) * 0.65f + Mathf.PerlinNoise(lx + wx * 0.25f, ly + wz * 0.25f) * 0.35f;
                        var c = Color.Lerp(claro, manchas, Mathf.SmoothStep(0.3f, 0.8f, n));
                        // distancia a la parcela
                        float dx = Mathf.Max(0, Mathf.Max(-wx, wx - T)), dz = Mathf.Max(0, Mathf.Max(-wz, wz - T));
                        float dist = Mathf.Sqrt(dx * dx + dz * dz);
                        c = Color.Lerp(c, bosque, Mathf.SmoothStep(5f, 22f, dist + (n - 0.5f) * 6f) * 0.85f);
                        pxL[y * LT + x] = c;
                    }
                texL.SetPixels(pxL);
                texL.Apply();
                var fuera = GameObject.CreatePrimitive(PrimitiveType.Quad);
                fuera.name = "Llanura";
                Destroy(fuera.GetComponent<Collider>());
                fuera.transform.SetParent(transform, false);
                fuera.transform.localPosition = new Vector3(T * 0.5f, -0.05f, T * 0.5f);
                fuera.transform.localRotation = Quaternion.Euler(90, 0, 0);
                fuera.transform.localScale = new Vector3(lado, lado, 1);
                fuera.GetComponent<Renderer>().sharedMaterial = Visual.MatTextura(texL);
                fuera.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            // rejilla con textura
            int ppc = 8;
            var tex = new Texture2D(T * ppc, T * ppc, TextureFormat.RGB24, true) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            var px = new Color[tex.width * tex.height];
            // las capas de detalle del suelo (SoE/Suelo): hierba con calvas de tierra; en lo seco, más tierra; arena en la orilla
            var pesos = new float[tex.width * tex.height * Suelo.Capas];
            string est = civ.estilo;
            float ox = R(0, 100), oy = R(0, 100);
            for (int y = 0; y < tex.height; y++)
                for (int x = 0; x < tex.width; x++)
                {
                    float n = Mathf.PerlinNoise(ox + x * 0.035f, oy + y * 0.035f) * 0.7f + Mathf.PerlinNoise(ox + x * 0.2f, oy + y * 0.2f) * 0.3f;
                    var c = Color.Lerp(civ.Suelo, civ.Suelo2, Mathf.SmoothStep(0.25f, 0.85f, n) * 0.55f);
                    int cx = x / ppc, cy = y / ppc;
                    bool linea = x % ppc == 0 || y % ppc == 0;
                    if (Ciudad.EsPuerto)
                    {
                        float orilla = DistanciaOrilla(x / (float)ppc, y / (float)ppc);
                        if (Ciudad.Agua(cx, cy))
                        {
                            c = Color.Lerp(AguaClara, AguaHonda, Mathf.Clamp01(orilla / 6f) * 0.85f + n * 0.15f);
                            linea = false;
                        }
                        else if (orilla < 1.2f) c = Color.Lerp(Arena(civ), c, Mathf.Clamp01(orilla - 0.2f));
                    }
                    if (linea) c = Visual.Variar(c, -0.018f);
                    px[y * tex.width + x] = c;
                    int pi = (y * tex.width + x) * Suelo.Capas;
                    float calva = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.6f, 0.78f, Mathf.PerlinNoise(oy + x * 0.02f, ox + y * 0.02f)));
                    if (est == "nilotico") { pesos[pi + Suelo.Tierra] = 0.6f + calva; pesos[pi + Suelo.Arena] = 0.5f; }
                    else if (est == "persa") { pesos[pi + Suelo.Tierra] = 0.5f + calva; pesos[pi + Suelo.Hierba] = 0.6f; }
                    else { pesos[pi + Suelo.Hierba] = 1f; pesos[pi + Suelo.Tierra] = calva * 0.5f; }
                    if (Ciudad.EsPuerto)
                    {
                        float orilla = Ciudad.Agua(cx, cy) ? 0 : DistanciaOrilla(x / (float)ppc, y / (float)ppc);
                        float playa = 1 - Mathf.Clamp01(orilla - 0.2f);
                        if (playa > 0) for (int q = 0; q < Suelo.Capas; q++) pesos[pi + q] *= 1 - playa;
                        pesos[pi + Suelo.Arena] += playa * 2f;
                    }
                }
            tex.SetPixels(px);
            tex.Apply();
            var suelo = GameObject.CreatePrimitive(PrimitiveType.Quad);
            suelo.name = "Rejilla";
            Destroy(suelo.GetComponent<Collider>());
            suelo.transform.SetParent(transform, false);
            suelo.transform.localPosition = new Vector3(T * 0.5f, 0.0f, T * 0.5f);
            suelo.transform.localRotation = Quaternion.Euler(90, 0, 0);
            suelo.transform.localScale = new Vector3(T, T, 1);
            Material matSuelo = null;
            if (Suelo.Hay)
            {
                Suelo.Mapas(pesos, tex.width, tex.height, out var m1, out var m2);
                matSuelo = Suelo.Material(tex, m1, m2);
            }
            suelo.GetComponent<Renderer>().sharedMaterial = matSuelo != null ? matSuelo : Visual.MatTextura(tex);

            // borde de la parcela
            var borde = Visual.Variar(civ.Camino, -0.1f);
            // en el puerto el borde solo rodea la tierra: sobre el mar no se dibuja
            float z0 = Ciudad.EsPuerto ? 12.4f : 0f;
            if (!Ciudad.EsPuerto) Visual.Cubo(transform, new Vector3(T * 0.5f, 0.02f, -0.15f), new Vector3(T + 0.6f, 0.06f, 0.3f), borde);
            Visual.Cubo(transform, new Vector3(T * 0.5f, 0.02f, T + 0.15f), new Vector3(T + 0.6f, 0.06f, 0.3f), borde);
            Visual.Cubo(transform, new Vector3(-0.15f, 0.02f, (z0 + T) * 0.5f), new Vector3(0.3f, 0.06f, T - z0), borde);
            Visual.Cubo(transform, new Vector3(T + 0.15f, 0.02f, (z0 + T) * 0.5f), new Vector3(0.3f, 0.06f, T - z0), borde);

            var deco = new GameObject("Decoracion").transform;
            deco.SetParent(transform, false);
            float anchoRio = Paisaje.AnchoRio(civ, Ciudad.EsPuerto);
            bool rio = anchoRio > 0;
            // con el paisaje de Blender, el agua es viva (se mece y brilla) en vez de un plano liso
            bool aguaViva = conPaisaje && CrearAgua(transform, anchoRio);

            if (Ciudad.EsPuerto)
            {
                if (!aguaViva)
                {
                    var mar = Visual.Cubo(deco, new Vector3(T * 0.5f, -0.02f, 12f - 60f), new Vector3(240, 0.04f, 120), AguaHonda);
                    mar.name = "Mar";
                    mar.GetComponent<Renderer>().sharedMaterial = Visual.Mat(AguaHonda, 0.85f);
                }
                var playa = Visual.Cubo(deco, new Vector3(T * 0.5f, -0.015f, 12.4f), new Vector3(240, 0.03f, 1.0f), Arena(civ));
                playa.name = "Playa";
                // muelles a los lados de la dársena y amarres
                var tabla = Visual.Variar(civ.Madera, 0.12f);
                foreach (float xm in new[] { 16.4f, 23.6f })
                {
                    Visual.Cubo(deco, new Vector3(xm, 0.12f, 18.5f), new Vector3(0.7f, 0.08f, 12f), tabla);
                    for (int i = 0; i < 6; i++) Visual.Cilindro(deco, new Vector3(xm + (xm < 20 ? 0.3f : -0.3f), -0.2f, 13.5f + i * 2f), 0.16f, 0.5f, civ.Madera);
                }
                // embarcaderos al fondo de las calas
                Visual.Cubo(deco, new Vector3(3.4f, 0.12f, 22.5f), new Vector3(0.7f, 0.08f, 6f), tabla);
                Visual.Cubo(deco, new Vector3(36.6f, 0.12f, 22.5f), new Vector3(0.7f, 0.08f, 6f), tabla);
                // boyas
                for (int i = 0; i < 6; i++)
                    Visual.Esfera(deco, new Vector3(3 + i * 6.8f, 0.05f, 1.2f + (i % 2) * 1.5f), 0.35f, i % 2 == 0 ? new Color(0.85f, 0.2f, 0.15f) : Color.white);
            }

            // río Hapet (Nekhar) o arroyo (Avalorn) al oeste
            if (rio && !aguaViva)
            {
                var agua = new Color(0.22f, 0.45f, 0.62f);
                // con relieve, el cauce va hundido: el agua un poco más ancha, para que llegue a las orillas
                Visual.Cubo(deco, new Vector3(Paisaje.EjeRio(anchoRio), conPaisaje ? -0.12f : -0.02f, T * 0.5f), new Vector3(anchoRio + (conPaisaje ? 1.2f : 0), 0.06f, 300), agua)
                    .GetComponent<Renderer>().sharedMaterial = Visual.Mat(agua, 0.85f);
                if (!conPaisaje) Visual.Cubo(deco, new Vector3(-4 + 0.3f, -0.01f, T * 0.5f), new Vector3(0.8f, 0.06f, 220), Visual.Variar(civ.Suelo2, 0.05f));
            }
            if (conPaisaje)
            {
                new Paisaje(transform, Ciudad, semilla).Crear();
                foreach (var r in deco.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                StaticBatchingUtility.Combine(deco.gameObject);
                return;
            }

            // alrededores, por capas como en Clash: matas, flores y piedras junto a la parcela; un bosque espeso más lejos
            float rioA = rio ? (civ.estilo == "nilotico" ? 9 : 3.5f) : 0;
            // monumentos de cada civilización, a un lado de la parcela: donde se ven enteros con el encuadre normal
            var monumentos = new List<(Vector3 pos, float radio)>();
            if (civ.estilo == "nilotico")
            {
                var piedraP = new Color(0.86f, 0.74f, 0.52f);
                var lista = Ciudad.EsPuerto
                    ? new[] { (new Vector3(-8, 0, T + 8), 10f), (new Vector3(-17, 0, T - 1), 6.5f) }
                    : new[] { (new Vector3(T + 8, 0, -8), 10f), (new Vector3(T - 1, 0, -17), 6.5f), (new Vector3(T + 17, 0, 2), 5.5f) };
                foreach (var (pos, tam) in lista)
                {
                    float alto = tam * 0.62f;
                    Visual.Cono(deco, pos, tam, alto, piedraP, 4, 45);
                    Visual.Cono(deco, pos + Vector3.up * alto * 0.84f, tam * 0.16f, alto * 0.16f, new Color(1f, 0.82f, 0.3f), 4, 45);
                    Visual.Cubo(deco, pos + new Vector3(0, 0.02f, 0), new Vector3(tam * 0.85f, 0.04f, tam * 0.85f), Visual.Variar(piedraP, -0.12f), 45);
                    monumentos.Add((pos, tam * 0.75f + 1.5f));
                }
            }
            bool Prohibido(Vector3 q, float holgura)
            {
                if (q.x > -holgura && q.x < T + holgura && q.z > -holgura && q.z < T + holgura) return true;
                foreach (var m in monumentos) if (new Vector2(q.x - m.pos.x, q.z - m.pos.z).magnitude < m.radio) return true;
                if (Ciudad.EsPuerto && q.z < 13.5f) return true;
                if (rio && q.x < -2 && q.x > -6.5f - rioA) return true;
                return false;
            }
            float Fuera(Vector3 q)
            {
                float dx = Mathf.Max(0, Mathf.Max(-q.x, q.x - T)), dz = Mathf.Max(0, Mathf.Max(-q.z, q.z - T));
                return Mathf.Sqrt(dx * dx + dz * dz);
            }
            bool seco = civ.estilo == "persa" || civ.estilo == "nilotico";
            Color[] flores = civ.estilo == "nordico" ? new[] { new Color(0.85f, 0.85f, 0.95f), new Color(0.6f, 0.65f, 0.9f) }
                           : seco ? new[] { new Color(0.95f, 0.75f, 0.3f), new Color(0.9f, 0.45f, 0.35f) }
                                  : new[] { new Color(0.95f, 0.9f, 0.4f), new Color(0.9f, 0.4f, 0.45f), new Color(0.95f, 0.95f, 0.95f), new Color(0.6f, 0.45f, 0.85f) };
            Color mata = seco ? new Color(0.52f, 0.55f, 0.3f) : Visual.Variar(civ.Suelo2, -0.1f);
            // 1) cerca del borde: matas, macizos de flores, alguna piedra y algún tocón. Menos y más grandes que antes:
            //    cientos de motas y piedrecitas diminutas solo ensuciaban la vista de lejos
            for (int i = 0; i < 260; i++)
            {
                var q = new Vector3(R(-10, T + 10), 0, R(-10, T + 10));
                if (Prohibido(q, 0.8f) || Fuera(q) > 9f) continue;
                double tirada = rng.NextDouble();
                if (tirada < 0.6)
                    Visual.Primitiva(PrimitiveType.Sphere, deco, q, new Vector3(R(0.7f, 1.4f), R(0.35f, 0.6f), R(0.6f, 1.2f)), Visual.Variar(mata, R(-0.05f, 0.05f)));
                else if (tirada < 0.78)
                {
                    var fc = flores[rng.Next(flores.Length)];
                    Visual.Primitiva(PrimitiveType.Sphere, deco, q, new Vector3(0.9f, 0.3f, 0.8f), Visual.Variar(mata, 0.03f));
                    for (int k = 0; k < 6; k++) Visual.Esfera(deco, q + new Vector3(R(-0.38f, 0.38f), 0.14f, R(-0.32f, 0.32f)), 0.17f, fc);
                }
                else if (tirada < 0.9) arq.Roca(deco, q, R(0.45f, 0.8f));
                else
                {
                    Visual.Cilindro(deco, q, R(0.3f, 0.45f), 0.22f, civ.Madera);
                    Visual.Cilindro(deco, q + Vector3.up * 0.21f, 0.26f, 0.02f, Visual.Variar(civ.Madera, 0.2f));
                }
            }
            // 2) árboles sueltos que se van juntando hasta formar el bosque que cierra el escenario
            for (int i = 0; i < 1400; i++)
            {
                var q = new Vector3(R(-46, T + 46), 0, R(-46, T + 46));
                if (Prohibido(q, 3f)) continue;
                float d = Fuera(q);
                float dens = Mathf.SmoothStep(3f, 16f, d) * (d > 44 ? 0 : 1);
                if (rng.NextDouble() > dens * (seco ? 0.55f : 0.9f) + 0.04f) continue;
                if (rng.NextDouble() < 0.86) arq.Arbol(deco, q, R(0.85f, 1.6f) * (1f + Mathf.Clamp01((d - 10f) / 30f) * 0.5f));
                else arq.Roca(deco, q, R(0.6f, 1.6f));
            }
            // detalles por clima
            for (int i = 0; i < 40; i++)
            {
                var pos = new Vector3(R(-30, T + 30), 0, R(-30, T + 30));
                if (pos.x > -2 && pos.x < T + 2 && pos.z > -2 && pos.z < T + 2) continue;
                if (Ciudad.EsPuerto && pos.z < 13) continue;
                if (civ.estilo == "nordico")
                    Visual.Primitiva(PrimitiveType.Sphere, deco, pos, new Vector3(R(2, 6), 0.12f, R(2, 5)), new Color(0.92f, 0.94f, 0.96f));
                else if (civ.estilo == "persa" || civ.estilo == "nilotico")
                    Visual.Primitiva(PrimitiveType.Sphere, deco, pos + Vector3.down * 0.2f, new Vector3(R(3, 8), R(0.6f, 1.4f), R(3, 6)), Visual.Variar(civ.Suelo2, R(-0.05f, 0.05f)));
            }
            // montañas lejanas
            for (int i = 0; i < 26; i++)
            {
                float a = i / 26f * Mathf.PI * 2 + R(-0.1f, 0.1f);
                float d = R(85, 110);
                var pos = new Vector3(T * 0.5f + Mathf.Cos(a) * d, -1, T * 0.5f + Mathf.Sin(a) * d);
                if (Ciudad.EsPuerto && pos.z < 0) continue;
                float h = R(18, 38);
                Color mc = civ.estilo == "persa" || civ.estilo == "nilotico" ? new Color(0.62f, 0.48f, 0.36f) : new Color(0.42f, 0.46f, 0.5f);
                if (civ.estilo == "nilotico")
                {
                    // en el desierto, dunas bajas: unos conos lejanos parecían pirámides cortadas por el borde de la pantalla
                    Visual.Primitiva(PrimitiveType.Sphere, deco, pos, new Vector3(R(40, 60), R(5, 10), R(30, 45)), Visual.Variar(civ.Suelo2, R(-0.04f, 0.04f)));
                    continue;
                }
                Visual.Cono(deco, pos, R(30, 50), h, mc, 7, R(0, 60));
                if (civ.estilo != "nilotico")
                    Visual.Cono(deco, pos + Vector3.up * h * 0.62f, R(30, 50) * 0.38f * 1.0f, h * 0.38f, new Color(0.94f, 0.95f, 0.97f), 7, R(0, 60));
            }
            foreach (var r in deco.GetComponentsInChildren<Renderer>()) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            // miles de piezas quietas: se juntan en lotes para que no pesen
            StaticBatchingUtility.Combine(deco.gameObject);
        }

        /// <summary>
        /// El agua viva (con el material de los edificios: la textura 12 se mece y brilla): las casillas de agua del puerto, el
        /// mar de fuera y el río, más clara junto a la orilla. Tapa el agua pintada en la rejilla. False si no hay material.
        /// </summary>
        bool CrearAgua(Transform padre, float anchoRio)
        {
            var mat = ModeloEdificio.Material;
            if (mat == null) return false;
            int T = Base.Tam;
            var vs = new List<Vector3>(); var cols = new List<Color>(); var uv0 = new List<Vector2>(); var uv1 = new List<Vector2>(); var tris = new List<int>();
            void Quad(float x0, float z0, float x1, float z1, float y, Func<float, float, float> hondo)
            {
                int b = vs.Count;
                foreach (var (x, z) in new[] { (x0, z0), (x1, z0), (x1, z1), (x0, z1) })
                {
                    vs.Add(new Vector3(x, y, z));
                    var c = Color.Lerp(AguaClara, AguaHonda, hondo(x, z)); c.a = 1;
                    cols.Add(c); uv0.Add(new Vector2(x, z) * 0.55f); uv1.Add(new Vector2(12, 0));
                }
                tris.AddRange(new[] { b, b + 3, b + 2, b, b + 2, b + 1 });
            }
            if (Ciudad.EsPuerto)
            {
                for (int cy = 0; cy < T; cy++)
                    for (int cx = 0; cx < T; cx++)
                        if (Ciudad.Agua(cx, cy)) Quad(cx, cy, cx + 1, cy + 1, 0.012f, (x, z) => Mathf.Clamp01(DistanciaOrilla(x, z) / 6f) * 0.85f);
                const float costa = 12.4f, paso = 4f;
                for (float z = -150; z < costa - 0.01f; z = Mathf.Min(costa, z + paso))
                {
                    float z1 = Mathf.Min(costa, z + paso);
                    for (float x = -150; x < T + 150; x += paso)
                    {
                        float x1 = x + paso;
                        if (x1 > 0 && x < T && z1 > 0)
                        {
                            // sobre la parcela solo lo que queda fuera de ella (lo de dentro son casillas)
                            if (x < 0) Quad(x, z, 0, z1, 0.012f, (a, c) => Mathf.Clamp01((costa - c) / 6f) * 0.85f);
                            if (x1 > T) Quad(T, z, x1, z1, 0.012f, (a, c) => Mathf.Clamp01((costa - c) / 6f) * 0.85f);
                            if (z < 0) Quad(Mathf.Max(0, x), z, Mathf.Min(T, x1), 0, 0.012f, (a, c) => Mathf.Clamp01((costa - c) / 6f) * 0.85f);
                            continue;
                        }
                        Quad(x, z, x1, z1, 0.012f, (a, c) => Mathf.Clamp01((costa - c) / 6f) * 0.85f);
                    }
                }
            }
            if (anchoRio > 0)
            {
                float eje = Paisaje.EjeRio(anchoRio), semi = anchoRio * 0.5f + 0.7f;
                float[] xs = { eje - semi, eje - semi * 0.45f, eje + semi * 0.45f, eje + semi };
                for (float z = -150; z < T + 150; z += 5f)
                    for (int i = 0; i < 3; i++)
                        Quad(xs[i], z, xs[i + 1], z + 5f, -0.1f, (x, c) => Mathf.Clamp01((semi - Mathf.Abs(x - eje)) / semi) * 0.6f);
            }
            if (vs.Count == 0) return true;
            var malla = new Mesh { name = "Agua", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            malla.SetVertices(vs); malla.SetColors(cols); malla.SetUVs(0, uv0); malla.SetUVs(1, uv1); malla.SetTriangles(tris, 0);
            var normales = new Vector3[vs.Count];
            for (int i = 0; i < normales.Length; i++) normales[i] = Vector3.up;
            malla.normals = normales;
            malla.RecalculateTangents();
            malla.RecalculateBounds();
            var g = new GameObject("Agua");
            g.transform.SetParent(padre, false);
            g.AddComponent<MeshFilter>().sharedMesh = malla;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            r.receiveShadows = true;
            return true;
        }

        static readonly Color AguaClara = new Color(0.30f, 0.58f, 0.66f);
        static readonly Color AguaHonda = new Color(0.14f, 0.32f, 0.48f);
        static Color Arena(Civilizacion civ) => Color.Lerp(new Color(0.86f, 0.79f, 0.6f), civ.Camino, 0.3f);

        /// <summary>Distancia (en casillas) del punto a la orilla más cercana.</summary>
        float DistanciaOrilla(float fx, float fy)
        {
            bool enAgua = Ciudad.Agua(Mathf.FloorToInt(fx), Mathf.FloorToInt(fy));
            float md = 8f;
            int x0 = Mathf.FloorToInt(fx), y0 = Mathf.FloorToInt(fy);
            for (int dx = -6; dx <= 6; dx++)
                for (int dy = -6; dy <= 6; dy++)
                {
                    int x = x0 + dx, y = y0 + dy;
                    if (x < 0 || y < 0 || x >= Base.Tam || y >= Base.Tam) continue;
                    if (Ciudad.Agua(x, y) == enAgua) continue;
                    float cx = Mathf.Clamp(fx, x, x + 1), cy = Mathf.Clamp(fy, y, y + 1);
                    md = Mathf.Min(md, Mathf.Sqrt((fx - cx) * (fx - cx) + (fy - cy) * (fy - cy)));
                }
            return md;
        }

        // ───────────────────────── edificios ─────────────────────────

        bool EsMuroVivo(int x, int y)
        {
            var e = Ciudad.En(x, y);
            return e != null && Ciudad.T(e).EsMuro && !Destruidos.Contains(e.id) && e.x == x && e.y == y;
        }

        string Firma(Edificio e)
        {
            if (Destruidos.Contains(e.id)) return "ruina";
            string f = e.x + "," + e.y + "," + e.nivel + "," + (e.EnObra ? 1 : 0);
            if (Ciudad.T(e).EsMuro) f += "," + (EsMuroVivo(e.x + 1, e.y) ? 1 : 0) + (EsMuroVivo(e.x, e.y + 1) ? 1 : 0);
            return f;
        }

        public void Sincronizar()
        {
            var vivos = new HashSet<int>();
            foreach (var e in Ciudad.edificios)
            {
                vivos.Add(e.id);
                string f = Firma(e);
                string ant;
                if (firmas.TryGetValue(e.id, out ant) && ant == f && objetos.ContainsKey(e.id)) continue;
                Rehacer(e, f);
            }
            foreach (var id in objetos.Keys.Where(k => !vivos.Contains(k)).ToList())
            {
                Destroy(objetos[id]);
                objetos.Remove(id);
                firmas.Remove(id);
                QuitarIcono(id);
            }
            if (idSeleccion >= 0 && !objetos.ContainsKey(idSeleccion)) Seleccionar(null);
            else if (idSeleccion >= 0) Seleccionar(Ciudad.edificios.FirstOrDefault(x => x.id == idSeleccion));
            SincronizarHeroes();
            SincronizarGuarnicion();
        }

        // ───────────────────────── la guarnición: héroes y tropas formadas ─────────────────────────

        /// <summary>Los héroes que defienden la base pasean junto a su puesto (el almirante, en el agua).</summary>
        void SincronizarHeroes()
        {
            if (raizHeroes == null) { raizHeroes = new GameObject("Heroes").transform; raizHeroes.SetParent(transform, false); }
            var lista = MostrarHeroes ? Guardia.Defensores(Ciudad, Reloj.Ahora) : new List<TipoTropa>();
            var c = Ciudad.Centro;
            string f = string.Join(",", lista.Select(h => h.id)) + "|" + (c != null ? c.x + "," + c.y : "-") + "|" + Ciudad.edificios.Count;
            if (f == firmaHeroes) return;
            firmaHeroes = f;
            foreach (Transform h in raizHeroes) Destroy(h.gameObject);
            for (int i = 0; i < lista.Count; i++)
            {
                var t = lista[i];
                var puesto = Guardia.Puesto(Ciudad, t, i);
                var g = ModeloTropa.Crear(t, Ciudad.Civ, raizHeroes);
                g.name = "Heroe " + t.id;
                g.transform.localPosition = puesto;
                g.transform.localRotation = Quaternion.Euler(0, 180, 0);
                var pa = g.AddComponent<Paseante>();
                pa.puesto = puesto;
                pa.naval = t.naval;
                pa.velocidad = t.naval ? 0.3f : 0.7f;
                pa.radio = t.naval ? 1.3f : 1.9f;
                var b = Ciudad;
                pa.libre = t.naval
                    ? (Func<Vector3, bool>)(q => Guardia.AguaAbierta(b, Mathf.FloorToInt(q.x), Mathf.FloorToInt(q.z)))
                    : (q => Guardia.ConHueco(b, Mathf.FloorToInt(q.x), Mathf.FloorToInt(q.z)));
            }
        }

        /// <summary>
        /// Las tropas entrenadas, formadas en los campamentos, y los barcos amarrados en las dársenas (se rehace solo el
        /// campamento cuyo contenido ha cambiado).
        /// </summary>
        void SincronizarGuarnicion()
        {
            if (raizGuarnicion == null) { raizGuarnicion = new GameObject("Guarnicion").transform; raizGuarnicion.SetParent(transform, false); }
            var reparto = Guardia.Repartir(Ciudad);
            foreach (var id in guarniciones.Keys.Where(k => !reparto.ContainsKey(k)).ToList())
            {
                Destroy(guarniciones[id]); guarniciones.Remove(id); firmasGuarnicion.Remove(id);
            }
            foreach (var kv in reparto)
            {
                var e = Ciudad.edificios.FirstOrDefault(x => x.id == kv.Key);
                if (e == null) continue;
                bool caido = Destruidos.Contains(e.id);
                string f = e.x + "," + e.y + "," + e.nivel + (caido ? "x" : "") + ":" + string.Join(",", kv.Value.Select(t => t.id));
                if (firmasGuarnicion.TryGetValue(e.id, out var ant) && ant == f && guarniciones.ContainsKey(e.id)) continue;
                if (guarniciones.TryGetValue(e.id, out var viejo)) Destroy(viejo);
                firmasGuarnicion[e.id] = f;
                var g = new GameObject("Guarnicion #" + e.id);
                g.transform.SetParent(raizGuarnicion, false);
                g.transform.localPosition = CentroDe(e);
                guarniciones[e.id] = g;
                if (!caido) Formar(g.transform, Ciudad.T(e), kv.Value);
            }
        }

        void Formar(Transform raiz, TipoEdificio te, List<TipoTropa> tropas)
        {
            var civ = Ciudad.Civ;
            if (te.Forma == "darsena")
            {
                // los barcos, de mayor a menor, en los atraques; cada uno se encoge hasta caber en el suyo
                for (int i = 0; i < tropas.Count && i < Arquitecto.AtraquesDarsena.Length; i++)
                {
                    var t = tropas[i];
                    var g = ModeloTropa.Crear(t, civ, raiz);
                    g.transform.localScale *= Guardia.EscalaDarsena;
                    Encajar(g, Arquitecto.HuecoAtraque(i));
                    g.transform.localPosition = Arquitecto.AtraquesDarsena[i] + Vector3.up * 0.02f;
                    g.transform.localRotation = Quaternion.Euler(0, 180, 0);
                    g.AddComponent<Reposo>().flota = true;
                }
                return;
            }
            float lado = te.tamano;
            var sitios = Guardia.Formacion(tropas, lado, Arquitecto.HogueraCampamento, Arquitecto.RadioHoguera, Arquitecto.FondoCampamento);
            for (int i = 0; i < tropas.Count; i++)
            {
                if (!sitios[i].HasValue) continue;
                var g = ModeloTropa.Crear(tropas[i], civ, raiz);
                g.transform.localScale *= Guardia.EscalaCampamento;
                g.transform.localPosition = sitios[i].Value;
                g.transform.localRotation = Quaternion.Euler(0, 180, 0);
                g.AddComponent<Reposo>();
            }
        }

        /// <summary>Encoge una figura (si hace falta) para que quepa en un hueco de largo × ancho (en casillas).</summary>
        static void Encajar(GameObject g, Vector2 hueco)
        {
            var rs = g.GetComponentsInChildren<Renderer>();
            if (rs.Length == 0) return;
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            float largo = Mathf.Max(b.size.z, 0.01f), ancho = Mathf.Max(b.size.x, 0.01f);
            float k = Mathf.Min(1f, hueco.x / largo, hueco.y / ancho);
            if (k < 1f) g.transform.localScale *= k;
        }

        void Rehacer(Edificio e, string firma)
        {
            GameObject viejo;
            if (objetos.TryGetValue(e.id, out viejo)) Destroy(viejo);
            var t = Ciudad.T(e);
            GameObject g;
            if (firma == "ruina")
                g = arq.Ruinas(raizEdificios, t.tamano, t.EsMuro, e.id);
            else if (t.EsMuro)
                g = arq.Muro(e.nivel, EsMuroVivo(e.x + 1, e.y), EsMuroVivo(e.x, e.y + 1), raizEdificios, e.tipo);
            else
                g = arq.Edificio(t, e.nivel, e.EnObra, raizEdificios);
            g.transform.localPosition = CentroDe(e);
            g.name = t.nombre + " #" + e.id;
            objetos[e.id] = g;
            firmas[e.id] = firma;
        }

        /// <summary>Fuerza a redibujar un edificio (por ejemplo, al destruirse en batalla).</summary>
        public void Refrescar(Edificio e)
        {
            firmas.Remove(e.id);
            // los muros vecinos cambian de forma
            if (Ciudad.T(e).EsMuro)
                foreach (var v in new[] { Ciudad.En(e.x - 1, e.y), Ciudad.En(e.x, e.y - 1) })
                    if (v != null) firmas.Remove(v.id);
            Sincronizar();
        }

        public GameObject Objeto(int id) { GameObject g; return objetos.TryGetValue(id, out g) ? g : null; }

        // ───────────────────────── iconos de recolección ─────────────────────────

        void Update()
        {
            if (Ciudad == null) return;
            float t = Time.time;
            foreach (var e in Ciudad.edificios)
            {
                var tipo = Ciudad.T(e);
                if (tipo.categoria != "recurso") continue;
                bool mostrar = MostrarIconos && e.nivel > 0 && !Destruidos.Contains(e.id) &&
                               e.almacenado >= Mathf.Max(5, tipo.Nivel(e.nivel).capacidad * 0.1f);
                GameObject ic;
                iconos.TryGetValue(e.id, out ic);
                if (mostrar && ic == null)
                {
                    ic = new GameObject("Icono");
                    ic.transform.SetParent(transform, false);
                    var rec = tipo.Produce ?? Recurso.Oro;
                    if (rec == Recurso.Madera)
                    {
                        var m = new Color(0.55f, 0.36f, 0.2f);
                        for (int k = 0; k < 3; k++)
                            Visual.Primitiva(PrimitiveType.Cylinder, ic.transform, new Vector3((k - 1) * 0.2f + (k == 1 ? 0 : 0), k == 1 ? 0.18f : 0, 0), new Vector3(0.22f, 0.32f, 0.22f), m, Quaternion.Euler(0, 0, 90), 0.1f, m * 0.2f);
                    }
                    else if (rec == Recurso.Marmol)
                    {
                        var mb = new Color(0.95f, 0.94f, 0.9f);
                        Visual.Primitiva(PrimitiveType.Cube, ic.transform, Vector3.zero, new Vector3(0.55f, 0.4f, 0.4f), mb, Quaternion.Euler(10, 30, 0), 0.4f, mb * 0.25f);
                    }
                    else if (rec == Recurso.Oro)
                    {
                        // moneda de canto dorado
                        Visual.Primitiva(PrimitiveType.Cylinder, ic.transform, Vector3.zero, new Vector3(0.7f, 0.05f, 0.7f), new Color(0.75f, 0.52f, 0.1f), Quaternion.Euler(90, 0, 0), 0.7f);
                        Visual.Primitiva(PrimitiveType.Cylinder, ic.transform, new Vector3(0, 0, -0.03f), new Vector3(0.55f, 0.05f, 0.55f), new Color(1f, 0.8f, 0.25f), Quaternion.Euler(90, 0, 0), 0.8f, new Color(0.35f, 0.25f, 0.05f));
                    }
                    else
                    {
                        // saco de grano atado
                        var saco = new Color(0.82f, 0.68f, 0.42f);
                        Visual.Primitiva(PrimitiveType.Sphere, ic.transform, new Vector3(0, -0.05f, 0), new Vector3(0.6f, 0.55f, 0.5f), saco, null, 0.1f, saco * 0.15f);
                        Visual.Primitiva(PrimitiveType.Cylinder, ic.transform, new Vector3(0, 0.24f, 0), new Vector3(0.2f, 0.06f, 0.2f), new Color(0.45f, 0.3f, 0.15f));
                        Visual.Primitiva(PrimitiveType.Sphere, ic.transform, new Vector3(0, 0.36f, 0), new Vector3(0.3f, 0.18f, 0.3f), new Color(0.95f, 0.85f, 0.45f));
                    }
                    Visual.QuitarSombras(ic);
                    iconos[e.id] = ic;
                }
                else if (!mostrar && ic != null) QuitarIcono(e.id);
                if (ic != null)
                {
                    ic.transform.localPosition = CentroDe(e) + Vector3.up * (2.6f + Mathf.Sin(t * 3 + e.id) * 0.15f);
                    var cam = Camera.main;
                    if (cam != null) ic.transform.rotation = Quaternion.LookRotation(ic.transform.position - cam.transform.position);
                }
            }
            if (seleccion != null)
            {
                float a = 0.5f + 0.5f * Mathf.Sin(t * 5);
                seleccion.transform.localScale = Vector3.one * (1f + a * 0.03f);
            }
        }

        void QuitarIcono(int id)
        {
            GameObject ic;
            if (iconos.TryGetValue(id, out ic)) { Destroy(ic); iconos.Remove(id); }
        }

        // ───────────────────────── selección y zonas ─────────────────────────

        public void Seleccionar(Edificio e)
        {
            if (seleccion != null) Destroy(seleccion);
            seleccion = null;
            idSeleccion = e != null ? e.id : -1;
            if (e == null) return;
            int t = Ciudad.T(e).tamano;
            seleccion = Marco(t, new Color(1f, 0.85f, 0.3f));
            seleccion.transform.localPosition = CentroDe(e);
        }

        public GameObject Marco(int tam, Color c)
        {
            var g = new GameObject("Marco");
            g.transform.SetParent(transform, false);
            float s = tam * 0.5f + 0.05f, h = 0.08f, w = 0.1f;
            Visual.Primitiva(PrimitiveType.Cube, g.transform, new Vector3(0, h, -s), new Vector3(tam + 0.2f, 0.05f, w), c, null, 0.2f, c * 0.8f);
            Visual.Primitiva(PrimitiveType.Cube, g.transform, new Vector3(0, h, s), new Vector3(tam + 0.2f, 0.05f, w), c, null, 0.2f, c * 0.8f);
            Visual.Primitiva(PrimitiveType.Cube, g.transform, new Vector3(-s, h, 0), new Vector3(w, 0.05f, tam + 0.2f), c, null, 0.2f, c * 0.8f);
            Visual.Primitiva(PrimitiveType.Cube, g.transform, new Vector3(s, h, 0), new Vector3(w, 0.05f, tam + 0.2f), c, null, 0.2f, c * 0.8f);
            Visual.QuitarSombras(g);
            return g;
        }

        /// <summary>Colorea casillas de la rejilla (zona de despliegue, huella al colocar…).</summary>
        public void MostrarZona(Func<int, int, Color> color)
        {
            int T = Base.Tam;
            if (zona == null)
            {
                texZona = new Texture2D(T, T, TextureFormat.RGBA32, false) { filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
                zona = GameObject.CreatePrimitive(PrimitiveType.Quad);
                zona.name = "Zona";
                Destroy(zona.GetComponent<Collider>());
                zona.transform.SetParent(transform, false);
                zona.transform.localPosition = new Vector3(T * 0.5f, 0.03f, T * 0.5f);
                zona.transform.localRotation = Quaternion.Euler(90, 0, 0);
                zona.transform.localScale = new Vector3(T, T, 1);
                var m = Visual.MatTransparente(Color.white);
                m.mainTexture = texZona;
                zona.GetComponent<Renderer>().sharedMaterial = m;
                zona.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            var px = new Color[T * T];
            for (int y = 0; y < T; y++)
                for (int x = 0; x < T; x++)
                    px[y * T + x] = color(x, y);
            texZona.SetPixels(px);
            texZona.Apply();
            zona.SetActive(true);
        }

        public void OcultarZona()
        {
            if (zona != null) zona.SetActive(false);
        }
    }
}
