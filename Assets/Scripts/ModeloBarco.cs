using System.Linq;
using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Los barcos modelados por código (Herramientas/blender_barcos.py): Resources/Modelos/Edificios/Barcos/&lt;id&gt;.fbx, con el
    /// material de los edificios (texturas, tinte por vértice y oclusión). Del FBX: «Casco» (todo lo fijo), un objeto por remo
    /// («remo_I_3», con el origen en el escálamo) y los timones, que mueve <see cref="AnimadorBarco"/>, y las marcas «Frente»
    /// (hacia dónde mira la proa), «Flota» (la línea de flotación) y «Arma» (donde dispara la tripulación: la batalla la busca por el nombre).
    /// </summary>
    public static class ModeloBarco
    {
        static readonly Dictionary<string, GameObject> cache = new Dictionary<string, GameObject>();

        static GameObject Cargar(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (!cache.TryGetValue(id, out var g))
                cache[id] = g = Resources.Load<GameObject>("Modelos/Edificios/Barcos/" + id) ?? Resources.Load<GameObject>("Modelos/Edificios/Asedio/" + id);
            return g;
        }

        /// <summary>El largo en el juego (en unidades), según el tipo: algo más que los barcos de cubos de antes.</summary>
        /// (Con <see cref="ModeloTropa.EscalaBarco"/> 2,5 y su tamaño: una lancha mide unas 1,5 tropas de largo; una trirreme, 3.)
        static float Largo(TipoTropa t) => t.forma == "ariete" ? 1.15f : t.id == "trirreme" ? 1.95f : t.arma switch
        {
            "lancha" => 1.15f,
            "transporte" => 1.4f,
            "insignia" => 1.6f,
            _ => 1.55f,
        };

        public static bool Crear(TipoTropa t, Transform cuerpo)
        {
            // los barcos y las máquinas de asedio (el ariete: Modelos/Edificios/Asedio, con el tronco «Arma» y las ruedas)
            if (t == null || (t.forma != "barco" && t.forma != "ariete")) return false;
            bool naval = t.forma == "barco";
            // los almirantes: el barco grande de guerra de su pueblo, con el héroe de pie en cubierta
            string idBarco = t.heroe && BarcoDeHeroe.TryGetValue(t.id, out var bh) ? bh : t.id;
            var fbx = Cargar(idBarco);
            if (fbx == null) return false;
            var cont = new GameObject("Barco").transform;
            cont.SetParent(cuerpo, false);
            var inst = Object.Instantiate(fbx, cont, false).transform;
            inst.name = t.id;
            var todos = inst.GetComponentsInChildren<Transform>(true);
            Transform Marca(string n) => todos.FirstOrDefault(x => x.name == n);
            var frente = Marca("Frente");
            if (frente == null) { Object.Destroy(cont.gameObject); return false; }
            // de cara a +z, y del largo que toca (la marca «Frente» está a un largo de casco del centro)
            Vector3 d = cont.InverseTransformPoint(frente.position) - cont.InverseTransformPoint(inst.position);
            float largoModelo = d.magnitude; d.y = 0;
            var giro = Quaternion.Euler(0, -Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 0);
            inst.localRotation = giro * inst.localRotation;
            float k = Largo(t) / Mathf.Max(1e-4f, largoModelo);
            inst.localScale = inst.localScale * k;
            // hundido hasta la línea de flotación: la batalla pone los barcos a −0,05 y el agua está a +0,012
            var flota = Marca("Flota");
            if (flota != null && naval) inst.localPosition -= new Vector3(0, cont.InverseTransformPoint(flota.position).y - 0.062f / Mathf.Max(1e-4f, cont.lossyScale.y), 0);

            var mat = ModeloEdificio.Material;
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                if (r.name == "Frente" || r.name == "Flota" || (naval && r.name == "Arma")) { r.enabled = false; continue; }
                r.sharedMaterial = mat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            }
            AnimadorBarco.Poner(cont, inst).Naval = naval;
            if (t.heroe && naval) AlmiranteEnCubierta(t, inst, Marca);
            return true;
        }

        /// <summary>Qué barco lleva cada almirante (propuesta: el mayor de guerra de su pueblo).</summary>
        static readonly Dictionary<string, string> BarcoDeHeroe = new Dictionary<string, string>
        {
            { "lauren", "trirreme" }, { "aren", "galeraAvalorn" }, { "magnus", "drakkar" }, { "mehran", "naveFuego" }, { "zainab", "naveHapet" },
        };

        /// <summary>Lo que mide el almirante, en partes de la distancia del centro del barco a la proa (algo más que un tripulante:
        /// que se le vea al mando).</summary>
        const float ParteDelBarco = 0.42f;

        /// <summary>
        /// El almirante, de pie en cubierta (su figura de Tropas/&lt;id&gt;.fbx, o la del autor): en la marca «Arma» (donde dispara la
        /// tripulación), algo hacia popa, colgado del casco para que cabecee con él y mirando a proa.
        /// </summary>
        static void AlmiranteEnCubierta(TipoTropa t, Transform inst, System.Func<string, Transform> Marca)
        {
            if (!ModeloHeroe.TieneTropa(t.id)) return;
            var arma = Marca("Arma");
            var casco = Marca("Casco") ?? inst;
            var frente = Marca("Frente");
            var sitio = new GameObject("Almirante").transform;
            sitio.SetParent(casco, false);
            Vector3 pos = arma != null ? arma.position : inst.position;
            if (frente != null)
            {
                var haciaProa = frente.position - inst.position; haciaProa.y = 0;
                pos -= haciaProa * 0.25f;              // hacia popa: la proa es de los que disparan
                sitio.rotation = Quaternion.LookRotation(haciaProa.normalized, Vector3.up);
            }
            sitio.position = pos;
            sitio.localScale = new Vector3(1f / Mathf.Max(1e-5f, casco.lossyScale.x), 1f / Mathf.Max(1e-5f, casco.lossyScale.y), 1f / Mathf.Max(1e-5f, casco.lossyScale.z));
            // (Jinete: la figura a «unidades por metro» fijas, de pie, con los pies en el sitio; la figura mide ~1,8 m.
            //  De alto, una fracción de lo que va del centro del barco a la marca «Frente»: no depende de la escala del FBX)
            float dProa = frente != null ? Vector3.ProjectOnPlane(frente.position - inst.position, Vector3.up).magnitude : 1f;
            float upm = dProa * ParteDelBarco / 1.8f;
            ModeloHeroe.Jinete(t, t.id, sitio, upm, false, "basico");
        }
    }

    /// <summary>
    /// Mueve un barco modelado: los remos bogan cuando avanza (la pala entra a proa, tira hacia popa, sale y vuelve por el aire)
    /// y descansan algo alzados cuando está quieto; los timones se mecen; el casco cabecea y balancea con las olas.
    /// </summary>
    public class AnimadorBarco : MonoBehaviour
    {
        class R { public Transform t; public Quaternion restLocal, restModel; public float lado, desfase; }
        readonly List<R> remos = new List<R>(), timones = new List<R>(), ruedas = new List<R>();
        /// <summary>En el agua (cabecea y balancea); en tierra, las ruedas ruedan lo que avanza.</summary>
        public bool Naval = true;
        float giroRuedas, radioRueda = 0.2f;
        Transform casco; Quaternion cascoRest;
        float fase, tiempo, vel, wRema, semilla;
        Vector3 ultima; bool primera = true;

        public static AnimadorBarco Poner(Transform cont, Transform modelo)
        {
            var a = cont.gameObject.AddComponent<AnimadorBarco>();
            a.casco = modelo; a.cascoRest = modelo.localRotation;
            foreach (var t in modelo.GetComponentsInChildren<Transform>(true))
            {
                bool remo = t.name.StartsWith("remo_"), timon = t.name.StartsWith("timon_"), rueda = t.name.StartsWith("rueda_");
                if (!remo && !timon && !rueda) continue;
                var p = cont.InverseTransformPoint(t.position);
                var r = new R { t = t, restLocal = t.localRotation, restModel = Quaternion.Inverse(cont.rotation) * t.rotation, lado = Mathf.Sign(p.x) };
                if (rueda) { a.ruedas.Add(r); a.radioRueda = Mathf.Max(0.02f, p.y); continue; }
                // los de cada banda, todos a una; las bancadas de abajo, un pelo atrasadas
                r.desfase = p.y * 0.4f;
                (remo ? a.remos : a.timones).Add(r);
            }
            a.semilla = Random.value * 10f;
            return a;
        }

        static void Gira(R r, Quaternion q) => r.t.localRotation = r.restLocal * (Quaternion.Inverse(r.restModel) * q * r.restModel);

        void LateUpdate()
        {
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            tiempo += dt;
            Vector3 d = transform.position - ultima; d.y = 0; ultima = transform.position;
            float vi = primera ? 0 : d.magnitude / dt / Mathf.Max(1e-5f, transform.lossyScale.y);
            primera = false;
            if (vi > 30f) vi = 0;
            vel = Mathf.Lerp(vel, vi, 1f - Mathf.Exp(-4f * dt));
            wRema = Mathf.MoveTowards(wRema, Mathf.InverseLerp(0.05f, 0.25f, vel), dt * 1.5f);
            fase = Mathf.Repeat(fase + dt * Mathf.Lerp(0.35f, 0.8f, wRema), 1f);

            foreach (var r in remos)
            {
                float p = Mathf.Repeat(fase + r.desfase, 1f);
                // la palada: 0–0,55 en el agua (de proa a popa), luego fuera del agua y de vuelta
                float barre, alza;
                if (p < 0.55f) { float s = p / 0.55f; barre = Mathf.Lerp(-22f, 22f, Mathf.SmoothStep(0, 1, s)); alza = 0; }
                else { float s = (p - 0.55f) / 0.45f; barre = Mathf.Lerp(22f, -22f, Mathf.SmoothStep(0, 1, s)); alza = 9f * Mathf.Sin(Mathf.PI * s); }
                // quietos: alzados, apenas se mecen
                float barreQ = 2f * Mathf.Sin(tiempo * 0.8f + semilla + r.desfase * 3f), alzaQ = 12f;
                barre = Mathf.Lerp(barreQ, barre, wRema); alza = Mathf.Lerp(alzaQ, alza, wRema);
                Gira(r, Quaternion.AngleAxis(r.lado * barre, Vector3.up) * Quaternion.AngleAxis(r.lado * alza, Vector3.forward));
            }
            foreach (var r in timones)
                Gira(r, Quaternion.AngleAxis(3f * Mathf.Sin(tiempo * 0.6f + semilla), Vector3.up));

            if (ruedas.Count > 0)
            {
                giroRuedas = Mathf.Repeat(giroRuedas + d.magnitude / Mathf.Max(1e-5f, transform.lossyScale.y) / radioRueda * Mathf.Rad2Deg, 360f);
                foreach (var r in ruedas) Gira(r, Quaternion.AngleAxis(giroRuedas, Vector3.right));
            }
            if (!Naval)
            {   // en tierra: traquetea un poco al rodar
                float tq = wRema * (0.5f * Mathf.Sin(tiempo * 9f + semilla) + 0.3f * Mathf.Sin(tiempo * 13.7f));
                casco.localRotation = Quaternion.Euler(tq, 0, tq * 0.6f) * cascoRest;
                return;
            }
            // las olas: balanceo y cabeceo lentos (más al avanzar, el cabeceo)
            float rol = 1.6f * Mathf.Sin(tiempo * 0.9f + semilla) + 0.7f * Mathf.Sin(tiempo * 1.7f + semilla * 2f);
            float cab = (0.8f + 0.6f * wRema) * Mathf.Sin(tiempo * 1.2f + semilla * 0.5f);
            casco.localRotation = Quaternion.Euler(cab, 0, rol) * cascoRest;
        }
    }
}
