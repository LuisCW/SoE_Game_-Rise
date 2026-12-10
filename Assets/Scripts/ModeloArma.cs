using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Las armas modeladas en Blender (Herramientas/blender_arco.py): Resources/Modelos/Armas/&lt;id&gt;.fbx. Hoy, los arcos
    /// (arco_largo, arco_recurvo, arco_simple) y la flecha. Un arco trae un esqueleto (Empunadura → Pala_Arriba_1..3 →
    /// Punta_Arriba, y lo mismo abajo) que <see cref="CuerdaArco"/> dobla al tensar, y las marcas Frente (hacia el blanco) y
    /// Apoyo (por donde pasa la flecha). La flecha trae Culatin y Punta. Los materiales se reconocen por el nombre (Arma_Madera…).
    /// Para un arco nuevo: añade un tipo en blender_arco.py y su id aquí, en <see cref="ArcoDe"/>.
    /// </summary>
    public static class ModeloArma
    {
        static readonly Dictionary<string, GameObject> cache = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

        /// <summary>El modelo de arco que usa cada valor de «arma» de tropas.json.</summary>
        public static string ArcoDe(string arma) => arma == "arcoLargo" ? "arco_largo" : arma == "arcoSimple" ? "arco_simple" : "arco_recurvo";

        static GameObject Cargar(string id)
        {
            if (!cache.TryGetValue(id, out var g)) { g = Resources.Load<GameObject>("Modelos/Armas/" + id); cache[id] = g; }
            return g;
        }

        static Transform Buscar(Transform raiz, string n) => raiz.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == n);

        /// <summary>
        /// Pone el arco <paramref name="id"/> bajo <paramref name="p"/>: la empuñadura en el origen, vertical (+y), mirando a +z y
        /// de <paramref name="alto"/> de punta a punta. Devuelve su cuerda, o null si no hay modelo (el juego pone el de primitivas).
        /// </summary>
        public static CuerdaArco Arco(Transform p, string id, float alto)
        {
            var fbx = Cargar(id);
            if (fbx == null) return null;
            var inst = Object.Instantiate(fbx, p, false).transform;
            inst.name = id;
            var arriba = Buscar(inst, "Punta_Arriba"); var abajo = Buscar(inst, "Punta_Abajo");
            var empu = Buscar(inst, "Empunadura"); var frente = Buscar(inst, "Frente"); var apoyo = Buscar(inst, "Apoyo");
            if (arriba == null || abajo == null || empu == null) { Object.Destroy(inst.gameObject); return null; }
            // orientar con las marcas (no depende de cómo exporte los ejes Blender)
            Vector3 L(Transform x) => p.InverseTransformPoint(x.position);
            Vector3 up = L(arriba) - L(abajo);
            Vector3 fw = frente != null ? L(frente) - L(empu) : Vector3.forward;
            fw = Vector3.ProjectOnPlane(fw, up);
            if (fw.sqrMagnitude < 1e-8f) fw = Vector3.forward;
            inst.localRotation = Quaternion.Inverse(Quaternion.LookRotation(fw, up)) * inst.localRotation;
            inst.localScale *= alto / Mathf.Max(1e-4f, up.magnitude);
            inst.localPosition -= L(empu);
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                r.sharedMaterials = r.sharedMaterials.Select(m => Mat(m != null ? m.name : "")).ToArray();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                if (r is SkinnedMeshRenderer s)
                {
                    s.updateWhenOffscreen = true;
                    var b = s.localBounds; b.Expand(b.size.magnitude * 0.3f); s.localBounds = b;
                }
            }

            var c = p.gameObject.AddComponent<CuerdaArco>();
            c.puntaArriba = arriba; c.puntaAbajo = abajo; c.apoyo = apoyo;
            c.arriba = L(arriba); c.abajo = L(abajo); c.empunadura = Vector3.zero;
            c.Palas(Enumerable.Range(1, 3).Select(i => Buscar(inst, "Pala_Arriba_" + i)).ToArray(),
                    Enumerable.Range(1, 3).Select(i => Buscar(inst, "Pala_Abajo_" + i)).ToArray());
            // la cuerda: dos tramos finos de las puntas al culatín
            var cuerda = new Color(0.9f, 0.88f, 0.8f);
            c.tramo1 = Visual.Primitiva(PrimitiveType.Cylinder, p, Vector3.zero, Vector3.one * 0.004f, cuerda).transform;
            c.tramo2 = Visual.Primitiva(PrimitiveType.Cylinder, p, Vector3.zero, Vector3.one * 0.004f, cuerda).transform;
            foreach (var t in new[] { c.tramo1, c.tramo2 }) { Object.Destroy(t.GetComponent<Collider>()); t.name = "Cuerda"; }
            c.grosorCuerda = 0.004f;
            c.flecha = Flecha(p, out bool uniforme);
            c.flechaUniforme = uniforme;
            c.largoFlecha = alto * 0.5f + 0.12f;
            c.Colocar((c.arriba + c.abajo) * 0.5f, 0);
            return c;
        }

        /// <summary>Una flecha de largo 1 a lo largo de +z, con el culatín en el origen (la del FBX o una de primitivas).</summary>
        public static Transform Flecha(Transform padre, out bool uniforme)
        {
            var f = new GameObject("Flecha").transform; f.SetParent(padre, false);
            var fbx = Cargar("flecha");
            uniforme = false;
            if (fbx != null)
            {
                var inst = Object.Instantiate(fbx, f, false).transform;
                var cul = Buscar(inst, "Culatin"); var pun = Buscar(inst, "Punta");
                if (cul != null && pun != null)
                {
                    Vector3 L(Transform x) => f.InverseTransformPoint(x.position);
                    Vector3 d = L(pun) - L(cul);
                    inst.localRotation = Quaternion.FromToRotation(d, Vector3.forward) * inst.localRotation;
                    inst.localScale /= Mathf.Max(1e-4f, d.magnitude);
                    inst.localPosition -= L(cul);
                    foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
                        r.sharedMaterials = r.sharedMaterials.Select(m => Mat(m != null ? m.name : "")).ToArray();
                    uniforme = true;
                    return f;
                }
                Object.Destroy(inst.gameObject);
            }
            var madera = new Color(0.42f, 0.27f, 0.14f);
            Visual.Primitiva(PrimitiveType.Cylinder, f, new Vector3(0, 0, 0.5f), new Vector3(0.012f, 0.5f, 0.012f), madera, Quaternion.Euler(90, 0, 0));
            Visual.Primitiva(PrimitiveType.Cube, f, new Vector3(0, 0, 0.98f), new Vector3(0.022f, 0.022f, 0.08f), new Color(0.6f, 0.6f, 0.62f), Quaternion.Euler(0, 0, 45));
            return f;
        }

        /// <summary>El material de una pieza según el nombre que trae del FBX («Arma_Madera», «Arma_Bronce.001»…).</summary>
        static Material Mat(string nombre)
        {
            string clave = nombre.Replace(" (Instance)", "");
            int i = clave.IndexOf('_'); if (i >= 0) clave = clave.Substring(i + 1);
            i = clave.IndexOf('.'); if (i >= 0) clave = clave.Substring(0, i);
            if (mats.TryGetValue(clave, out var m) && m != null) return m;
            Material Base(Color c, float brillo, float metal = 0, bool vetas = false)
            {
                var x = new Material(Visual.Mat(c, brillo)) { name = "Arma_" + clave };
                if (x.HasProperty("_Metallic")) x.SetFloat("_Metallic", metal);
                if (vetas)
                {
                    // vetas a lo largo de la pala (la UV v va a lo largo, u alrededor)
                    x.mainTexture = TexturasProcedurales.Una("vetas_arma", () => TexturasProcedurales.Nueva((u, v) =>
                    {
                        float s = Mathf.Sin((u * 9f + Mathf.PerlinNoise(u * 4f, v * 2f) * 1.6f) * Mathf.PI * 2f);
                        float k = 0.86f + 0.14f * (0.5f + 0.5f * s) + (Mathf.PerlinNoise(u * 30f, v * 3f) - 0.5f) * 0.08f;
                        return new Color(k, k, k, 1);
                    }));
                    x.mainTextureScale = new Vector2(1, 0.6f);
                }
                return x;
            }
            switch (clave)
            {
                case "Madera":       m = Base(new Color(0.56f, 0.27f, 0.11f), 0.25f, 0, true); break;
                case "MaderaClara":  m = Base(new Color(0.82f, 0.62f, 0.36f), 0.25f, 0, true); break;
                case "MaderaOscura": m = Base(new Color(0.27f, 0.14f, 0.07f), 0.35f, 0, true); break;
                case "MaderaFlecha": m = Base(new Color(0.78f, 0.62f, 0.4f), 0.15f, 0, true); break;
                case "Cuero":        m = Base(new Color(0.27f, 0.15f, 0.08f), 0.12f); break;
                case "CueroRojo":    m = Base(new Color(0.5f, 0.1f, 0.06f), 0.15f); break;
                case "Cuerno":       m = Base(new Color(0.13f, 0.1f, 0.08f), 0.55f); break;
                case "Hueso":        m = Base(new Color(0.88f, 0.83f, 0.7f), 0.35f); break;
                case "Bronce":       m = Base(new Color(0.8f, 0.55f, 0.25f), 0.6f, 0.8f); break;
                case "Acero":        m = Base(new Color(0.7f, 0.71f, 0.74f), 0.6f, 0.8f); break;
                case "Pluma":        m = Base(new Color(0.93f, 0.91f, 0.86f), 0.05f); break;
                case "PlumaRoja":    m = Base(new Color(0.66f, 0.14f, 0.08f), 0.05f); break;
                default:             m = Base(new Color(0.5f, 0.35f, 0.2f), 0.2f); break;
            }
            mats[clave] = m;
            return m;
        }
    }
}
