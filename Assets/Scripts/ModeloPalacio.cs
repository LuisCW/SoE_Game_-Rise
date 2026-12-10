using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// El Palacio Imperial (el centro del Imperio) modelado en Blender: Resources/Modelos/PalacioImperial.fbx, hecho por
    /// Herramientas/blender_palacio.py, con una versión por nivel (Palacio_1 … Palacio_7). Cada nivel trae además
    /// Huella_n (un cuadrado de 3,8 casillas en el suelo: dice dónde está el centro y la escala) y Frente_n (un cubito
    /// delante: dice hacia dónde mira la fachada), así da igual cómo haya girado o escalado el FBX al importarse.
    /// El modelo no trae UV: se viste con materiales triplanares y texturas hechas por código, con los colores de la civilización.
    /// </summary>
    public static class ModeloPalacio
    {
        public const int Niveles = 7;
        const float Huella = 3.8f;

        class Plantilla
        {
            public Mesh malla;
            public string[] claves;
            public Vector3 pos, esc;
            public Quaternion rot;
        }

        static Plantilla[] niveles;
        static bool cargado;
        static readonly Dictionary<string, Material> materiales = new Dictionary<string, Material>();

        /// <summary>Crea el palacio del nivel pedido bajo <paramref name="padre"/> (origen = centro de la huella, a ras de suelo).
        /// Devuelve null si el modelo no está.</summary>
        public static GameObject Crear(Transform padre, int nivel, Civilizacion civ)
        {
            Cargar();
            if (niveles == null) return null;
            var pl = niveles[Mathf.Clamp(nivel, 1, Niveles) - 1];
            if (pl == null) return null;
            var g = new GameObject("Palacio (Blender) " + nivel);
            g.transform.SetParent(padre, false);
            g.transform.localPosition = pl.pos;
            g.transform.localRotation = pl.rot;
            g.transform.localScale = pl.esc;
            g.AddComponent<MeshFilter>().sharedMesh = pl.malla;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterials = pl.claves.Select(c => Mat(c, civ)).ToArray();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            r.receiveShadows = true;
            return g;
        }

        static void Cargar()
        {
            if (cargado) return;
            cargado = true;
            var prefab = Resources.Load<GameObject>("Modelos/PalacioImperial");
            if (prefab == null) { Debug.LogWarning("[SoE] Falta Resources/Modelos/PalacioImperial.fbx: el palacio se dibuja con primitivas."); return; }
            var inst = Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
            var filtros = inst.GetComponentsInChildren<MeshFilter>(true);
            MeshFilter Busca(string n) => filtros.FirstOrDefault(m => m.name == n) ?? filtros.FirstOrDefault(m => m.name.StartsWith(n + "."));
            niveles = new Plantilla[Niveles];
            for (int n = 1; n <= Niveles; n++)
            {
                var p = Busca("Palacio_" + n);
                var h = Busca("Huella_" + n);
                var f = Busca("Frente_" + n);
                if (p == null || h == null) { Debug.LogWarning("[SoE] Al palacio de Blender le falta el nivel " + n); continue; }
                var hb = h.GetComponent<Renderer>().bounds;
                var centro = new Vector3(hb.center.x, hb.min.y, hb.center.z);
                float giro = 0;
                if (f != null)
                {
                    var d = f.GetComponent<Renderer>().bounds.center - hb.center;
                    d.y = 0;
                    giro = 180f - Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;   // la fachada hacia −Z, como los demás edificios
                }
                float k = Huella / Mathf.Max(0.0001f, Mathf.Max(hb.size.x, hb.size.z));
                var m = Matrix4x4.TRS(Vector3.zero, Quaternion.Euler(0, giro, 0), Vector3.one * k) * Matrix4x4.Translate(-centro) * p.transform.localToWorldMatrix;
                niveles[n - 1] = new Plantilla
                {
                    malla = p.sharedMesh,
                    claves = p.GetComponent<Renderer>().sharedMaterials.Select(Clave).ToArray(),
                    pos = m.GetColumn(3),
                    rot = m.rotation,
                    esc = m.lossyScale,
                };
            }
            Object.DestroyImmediate(inst);
        }

        /// <summary>«Palacio_Marmol.001 (Instance)» → «Marmol».</summary>
        static string Clave(Material m)
        {
            if (m == null) return "Marmol";
            string n = m.name.Replace(" (Instance)", "");
            int i = n.IndexOf("Palacio_", System.StringComparison.Ordinal);
            string c = i >= 0 ? n.Substring(i + 8) : n;
            int fin = c.IndexOfAny(new[] { ' ', '.' });
            return fin > 0 ? c.Substring(0, fin) : c;
        }

        static Material Mat(string clave, Civilizacion civ)
        {
            string id = (civ != null ? civ.id : "-") + "/" + clave;
            if (materiales.TryGetValue(id, out var hecho) && hecho != null) return hecho;
            Color Hex(string h) { ColorUtility.TryParseHtmlString(h, out var x); return x; }
            Color piedra = civ != null ? civ.Piedra : Hex("#ece7dc");
            Color piedra2 = civ != null ? civ.Piedra2 : Hex("#cdc5b4");
            Color techo = civ != null ? civ.Techo : Hex("#b8862e");
            Color camino = civ != null ? civ.Camino : Hex("#d8d0bc");
            Color estandarte = civ != null ? civ.Estandarte : Hex("#151515");
            Texture2D marmol = TexturasProcedurales.Una("marmol", () => TexturasProcedurales.Marmol(0.2f));
            Texture2D marmol2 = TexturasProcedurales.Una("marmol2", () => TexturasProcedurales.Marmol(0.14f, true));
            Texture2D tejas = TexturasProcedurales.Una("tejas", TexturasProcedurales.Tejas);
            Texture2D losas = TexturasProcedurales.Una("losas", () => TexturasProcedurales.Losas(4, 0.035f));
            Texture2D ruido = TexturasProcedurales.Una("ruido", () => TexturasProcedurales.Ruido(0.14f, 6));
            Texture2D ruidoFuerte = TexturasProcedurales.Una("ruido2", () => TexturasProcedurales.Ruido(0.3f, 16));
            Material m;
            switch (clave)
            {
                case "Marmol": m = TexturasProcedurales.Material(id, Color.Lerp(piedra, Color.white, 0.25f), marmol, 1.6f, 0.55f); break;
                case "Marmol2": m = TexturasProcedurales.Material(id, piedra2, marmol2, 1.3f, 0.4f); break;
                case "Estuco": m = TexturasProcedurales.Material(id, Color.Lerp(piedra2, Hex("#e6c99a"), 0.5f), ruido, 1.2f, 0.1f); break;
                case "Teja": m = TexturasProcedurales.Material(id, Color.Lerp(techo, Hex("#bf5638"), 0.9f), tejas, 0.42f, 0.3f); break;
                case "Plomo": m = TexturasProcedurales.Material(id, Hex("#8e99a3"), ruido, 1f, 0.6f, 0.55f); break;
                case "Oro": m = TexturasProcedurales.Material(id, Hex("#f5c451"), null, 1f, 0.78f, 1f); break;
                case "Bronce": m = TexturasProcedurales.Material(id, Hex("#8a5a2b"), null, 1f, 0.6f, 0.9f); break;
                case "Negro": m = TexturasProcedurales.Material(id, Color.Lerp(estandarte, Color.black, 0.2f), ruido, 0.5f, 0.3f); break;
                case "Madera": m = TexturasProcedurales.Material(id, Hex("#6b4a2c"), ruidoFuerte, 0.4f, 0.15f); break;
                case "Losas": m = TexturasProcedurales.Material(id, Color.Lerp(camino, Color.white, 0.1f), losas, 1.1f, 0.3f); break;
                case "Hierba": m = TexturasProcedurales.Material(id, Hex("#5f8a35"), ruidoFuerte, 0.8f, 0.05f); break;
                case "Cipres": m = TexturasProcedurales.Material(id, Hex("#2f5224"), ruidoFuerte, 0.4f, 0.1f); break;
                case "Agua": m = TexturasProcedurales.Material(id, Hex("#3a7f99"), null, 1f, 0.95f); break;
                case "Fuego": m = TexturasProcedurales.Material(id, Hex("#ffb347"), null, 1f, 0f, 0f, new Color(1.6f, 0.75f, 0.15f)); break;
                default: m = TexturasProcedurales.Material(id, piedra, marmol, 1.6f, 0.4f); break;
            }
            materiales[id] = m;
            return m;
        }
    }
}
