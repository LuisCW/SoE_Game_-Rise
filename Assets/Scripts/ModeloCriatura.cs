using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Las criaturas modeladas en Blender (por ahora el grifo del Imperio): Resources/Modelos/Criaturas/&lt;id&gt;.fbx, hecho por
    /// Herramientas/blender_grifo.py. Como los héroes, trae las marcas Pies, Cabeza y Frente para ponerlo de pie, a su tamaño y
    /// mirando hacia +z. Las alas (Ala_L, Ala_R) y la cola (Cola) vienen aparte con el origen en la articulación: un
    /// <see cref="Aleteo"/> las mueve. Los materiales se reconocen por el nombre (Criatura_Pelaje, Criatura_Plumas…).
    /// </summary>
    public static class ModeloCriatura
    {
        /// <summary>Altura (de los pies a lo alto de la cabeza) de cada criatura antes de la escala de la tropa.</summary>
        static readonly Dictionary<string, float> Altura = new Dictionary<string, float> { { "grifo", 0.66f } };

        static readonly Dictionary<string, GameObject> cache = new Dictionary<string, GameObject>();
        static readonly Dictionary<string, Material> mats = new Dictionary<string, Material>();

        static GameObject Cargar(string id)
        {
            if (!Altura.ContainsKey(id)) return null;
            if (!cache.TryGetValue(id, out var g))
            {
                g = Resources.Load<GameObject>("Modelos/Criaturas/" + id);
                cache[id] = g;
            }
            return g;
        }

        public static bool Crear(TipoTropa t, Transform cuerpo)
        {
            var fbx = Cargar(t.id);
            if (fbx == null) return false;
            var cont = new GameObject("Modelo").transform;
            cont.SetParent(cuerpo, false);
            var inst = Object.Instantiate(fbx, cont, false).transform;
            inst.name = t.id;
            var todos = inst.GetComponentsInChildren<Transform>(true);
            Transform Marca(string n) => todos.FirstOrDefault(x => x.name == n);
            Vector3 Local(Transform x) => cont.InverseTransformPoint(x.position);
            var pies = Marca("Pies"); var cabeza = Marca("Cabeza"); var frente = Marca("Frente");
            if (pies == null || cabeza == null) { Object.Destroy(cont.gameObject); return false; }
            Vector3 pP = Local(pies), pC = Local(cabeza);
            Vector3 d = frente != null ? Local(frente) - pP : Vector3.forward;
            d.y = 0;
            var giro = Quaternion.Euler(0, -Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 0);
            float k = Altura[t.id] / Mathf.Max(0.001f, pC.y - pP.y);
            inst.localRotation = giro * inst.localRotation;
            inst.localScale = inst.localScale * k;
            inst.localPosition = -(giro * (pP * k));

            // con texturas propias horneadas (detalle_figuras.py), un material como el de los héroes; si no, uno por parte
            var tex = Resources.Load<Texture2D>("Modelos/Criaturas/" + t.id + "_color");
            var propio = tex != null ? ModeloHeroe.MatCuerpo(t.id, tex, "Criaturas") : null;
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                r.sharedMaterials = r.sharedMaterials.Select(m => propio ?? Mat(m != null ? m.name : "")).ToArray();
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            }

            var al = cont.gameObject.AddComponent<Aleteo>();
            al.Preparar(cont, Marca("Ala_L"), Marca("Ala_R"), Marca("Cola"));
            return true;
        }

        /// <summary>El material de una parte según el nombre que trae del FBX («Criatura_Pelaje», «Criatura_Plumas.001»…).</summary>
        static Material Mat(string nombre)
        {
            string clave = nombre.Replace(" (Instance)", "");
            int i = clave.IndexOf('_');
            if (i >= 0) clave = clave.Substring(i + 1);
            i = clave.IndexOf('.');
            if (i >= 0) clave = clave.Substring(0, i);
            if (mats.TryGetValue(clave, out var m) && m != null) return m;
            Texture2D pelo = TexturasProcedurales.Una("ruido_criatura", () => TexturasProcedurales.Ruido(0.22f, 8));
            switch (clave)
            {
                case "Pelaje":      m = TexturasProcedurales.Material("Grifo_Pelaje", new Color(0.66f, 0.45f, 0.22f), pelo, 3f, 0.08f); break;
                case "Pelaje2":     m = Visual.Mat(new Color(0.42f, 0.26f, 0.11f), 0.08f); break;
                case "Vientre":     m = TexturasProcedurales.Material("Grifo_Vientre", new Color(0.84f, 0.7f, 0.47f), pelo, 3f, 0.08f); break;
                case "Plumas":      m = Visual.Mat(new Color(0.95f, 0.92f, 0.84f), 0.12f); break;
                case "PlumaClara":  m = TexturasProcedurales.Material("Grifo_PlumaClara", new Color(0.8f, 0.58f, 0.3f), pelo, 3f, 0.1f); break;
                case "PlumaOscura": m = Visual.Mat(new Color(0.32f, 0.2f, 0.1f), 0.1f); break;
                case "PlumaPunta":  m = Visual.Mat(new Color(0.94f, 0.87f, 0.68f), 0.1f); break;
                case "Pico":        m = Visual.Mat(new Color(0.97f, 0.72f, 0.18f), 0.4f); break;
                case "Escamas":     m = Visual.Mat(new Color(0.88f, 0.66f, 0.24f), 0.3f); break;
                case "Garras":      m = Visual.Mat(new Color(0.1f, 0.08f, 0.07f), 0.5f); break;
                case "Ojo":         m = Visual.Mat(new Color(0.03f, 0.02f, 0.02f), 0.8f); break;
                case "Iris":        m = Visual.Mat(new Color(1f, 0.62f, 0.08f), 0.6f, new Color(0.35f, 0.18f, 0f)); break;
                default:            m = Visual.Mat(new Color(0.6f, 0.45f, 0.3f)); break;
            }
            m.name = "Criatura_" + clave;
            mats[clave] = m;
            return m;
        }
    }

    /// <summary>
    /// Bate las alas (giro sobre el eje de delante atrás, desde el hombro) y balancea la cola. Las alas se reconocen por el
    /// lado en que están, así que no importa cómo haya girado el FBX al importarse.
    /// </summary>
    public class Aleteo : MonoBehaviour
    {
        Transform cont, alaA, alaB, cola;
        Quaternion baseA, baseB, baseCola;
        float ladoA, ladoB, fase;
        /// <summary>Golpes de ala por segundo y amplitud (grados).</summary>
        public float ritmo = 1.6f, amplitud = 34f;

        public void Preparar(Transform contenedor, Transform a, Transform b, Transform c)
        {
            cont = contenedor; alaA = a; alaB = b; cola = c;
            if (alaA != null) { baseA = alaA.localRotation; ladoA = Mathf.Sign(cont.InverseTransformPoint(alaA.position).x); }
            if (alaB != null) { baseB = alaB.localRotation; ladoB = Mathf.Sign(cont.InverseTransformPoint(alaB.position).x); }
            if (cola != null) baseCola = cola.localRotation;
            fase = Random.value * 10f;
        }

        void Update()
        {
            if (cont == null) return;
            float t = Time.time * ritmo * Mathf.PI * 2f + fase;
            // el golpe hacia abajo es más rápido que la subida
            float s = Mathf.Sin(t);
            float ang = (s > 0 ? s : s * 0.75f) * amplitud + 4f;
            Girar(alaA, baseA, ladoA, ang);
            Girar(alaB, baseB, ladoB, ang);
            if (cola != null)
            {
                Vector3 arriba = cola.parent.InverseTransformDirection(cont.up);
                Vector3 lado = cola.parent.InverseTransformDirection(cont.right);
                cola.localRotation = Quaternion.AngleAxis(Mathf.Sin(t * 0.37f) * 16f, arriba) * Quaternion.AngleAxis(Mathf.Sin(t * 0.5f) * 6f, lado) * baseCola;
            }
        }

        void Girar(Transform ala, Quaternion b, float lado, float ang)
        {
            if (ala == null) return;
            Vector3 eje = ala.parent.InverseTransformDirection(cont.forward);
            ala.localRotation = Quaternion.AngleAxis(ang * lado, eje) * b;
        }
    }
}
