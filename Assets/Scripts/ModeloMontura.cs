using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// La caballería y el elefante modelados por código: la montura de Resources/Modelos/Monturas/&lt;id&gt;.fbx
    /// (Herramientas/blender_monturas.py), animada por <see cref="AnimadorMontura"/>, con su jinete encima: la tropa de
    /// Resources/Modelos/Tropas/&lt;id&gt;.fbx, sentada (blender_tropas.py la hace ya en postura de montar), con la pelvis en la
    /// marca «Silla» y su Animador en modo montado (solo se mueve de cintura para arriba). El elefante lleva al conductor en el
    /// cuello (Tropas/elefante) y dos arqueros de pie en la torre (Tropas/elefante_arquero), que disparan cuando el elefante golpea.
    /// Montura y jinetes van a la misma escala, en metros de verdad: un hombre de 1,8 m mide lo que una tropa a pie.
    /// </summary>
    public static class ModeloMontura
    {
        /// <summary>Unidades por metro: las de las tropas a pie (0,95 de alto por 1,8 m de hombre).</summary>
        const float UnidadesPorMetro = 0.95f / 1.8f;
        /// <summary>El elefante, algo menor que de verdad: con su torre tapaba media base.</summary>
        const float EscalaElefante = 0.8f;
        /// <summary>Las criaturas sin jinete, a su tamaño de verdad salvo estas (el cocodrilo y la makara, de más de 4 m, tapaban
        /// la base; la mantícora y la esfinge, con las alas abiertas, igual).</summary>
        static readonly Dictionary<string, float> EscalaCriatura = new Dictionary<string, float>
        { { "cocodrilo", 0.6f }, { "makara", 0.6f }, { "manticora", 0.8f }, { "esfinge", 0.8f } };   // (y luego ×1,3 por míticas)

        static readonly Dictionary<string, GameObject> cache = new Dictionary<string, GameObject>();

        static GameObject Cargar(string id)
        {
            if (string.IsNullOrEmpty(id)) return null;
            if (!cache.TryGetValue(id, out var g)) cache[id] = g = Resources.Load<GameObject>("Modelos/Monturas/" + id);
            return g;
        }

        public static bool Tiene(string id) => Cargar(id) != null;

        /// <summary>El caballo de cada héroe jinete (propuesta: el del retrato de Farid es castaño, como el de los arqueros a caballo).</summary>
        static readonly Dictionary<string, string> MonturaDeHeroe = new Dictionary<string, string> { { "cyrus", "catafracto" }, { "farid", "arqueroCaballo" } };

        /// <summary>Pone la montura y sus jinetes bajo <paramref name="cuerpo"/>. Devuelve false si la tropa no tiene montura modelada.</summary>
        public static bool Crear(TipoTropa t, Transform cuerpo)
        {
            // la caballería, el elefante y las criaturas de cuatro patas (con o sin jinete): las que tengan modelo en Monturas
            // los héroes jinetes (Cyrus, Farid): el caballo de una caballería de su civilización, con su figura sentada encima
            // (Tropas/<id>.fbx, hecha en la postura de montar por blender_tropas.py --heroes)
            string idMontura = t == null ? null : t.heroe ? (t.forma == "jinete" && MonturaDeHeroe.TryGetValue(t.id, out var mh) ? mh : null) : t.id;
            if (t == null || idMontura == null) return false;
            if (t.heroe && !ModeloHeroe.TieneTropa(t.id)) return false;
            var fbx = Cargar(idMontura);
            if (fbx == null) return false;
            bool ele = t.forma == "elefante";
            float k = UnidadesPorMetro * (ele ? EscalaElefante : EscalaCriatura.TryGetValue(t.id, out var ec) ? ec : 1f);

            var cont = new GameObject("Montura").transform;
            cont.SetParent(cuerpo, false);
            var inst = Object.Instantiate(fbx, cont, false).transform;
            inst.name = t.id;
            var marcas = inst.GetComponentsInChildren<Transform>(true);
            Transform Marca(string n) => marcas.FirstOrDefault(x => x.name == n);
            Vector3 Local(Transform x) => cont.InverseTransformPoint(x.position);
            var pies = Marca("Pies"); var frente = Marca("Frente");
            if (pies == null) { Object.Destroy(cont.gameObject); return false; }
            Vector3 pP = Local(pies);
            Vector3 d = frente != null ? Local(frente) - pP : Vector3.forward; d.y = 0;
            var giro = Quaternion.Euler(0, -Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 0);
            inst.localRotation = giro * inst.localRotation;
            inst.localScale = inst.localScale * k;
            inst.localPosition = -(giro * (pP * k));

            // con texturas propias (detalle_figuras.py) si las hay, como los héroes; si no, el material de los edificios
            var tex = Resources.Load<Texture2D>("Modelos/Monturas/" + idMontura + "_color");
            var mat = tex != null ? ModeloHeroe.MatCuerpo(idMontura, tex, "Monturas") : ModeloEdificio.Material;
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                r.sharedMaterial = mat;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            }
            foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var b = smr.localBounds; b.Expand(b.size.magnitude * 0.5f); smr.localBounds = b;
                smr.updateWhenOffscreen = true;
            }
            var andar = t.forma switch
            {
                "elefante" => AnimadorMontura.Andar.Elefante,
                "cocodrilo" => AnimadorMontura.Andar.Reptil,
                "insecto" => AnimadorMontura.Andar.Insecto,
                "serpiente" => AnimadorMontura.Andar.Serpiente,
                "kraken" => AnimadorMontura.Andar.Kraken,
                _ => AnimadorMontura.Andar.Caballo,
            };
            var am = AnimadorMontura.Poner(cont, inst, andar, k);
            am.Vuela = t.vuela;
            // sin jinete (las criaturas): la batalla la anima por su AnimadorMontura (ataca, muere)
            if (Marca("Silla") == null && Marca("Conductor") == null) return true;

            // los jinetes: cuelgan del cuerpo de la montura (suben y bajan con ella) en su marca, mirando adelante
            // (en los carros, de la raíz: la caja va fija a ella, no al lomo de los caballos)
            var lomo = (t.forma == "carro" ? Marca("raiz") : null) ?? am.Hueso("cuerpo") ?? cont;
            Transform Sitio(string marca, string nombre)
            {
                var m = Marca(marca);
                if (m == null) return null;
                var s = new GameObject(nombre).transform;
                s.SetParent(lomo, false);
                s.position = m.position;
                s.rotation = cont.rotation;
                s.localScale = new Vector3(1f / Mathf.Max(1e-5f, lomo.lossyScale.x), 1f / Mathf.Max(1e-5f, lomo.lossyScale.y), 1f / Mathf.Max(1e-5f, lomo.lossyScale.z));
                s.localScale = Vector3.Scale(s.localScale, cont.lossyScale);
                return s;
            }

            Animador jinete;
            if (!ele)
            {
                var silla = Sitio("Silla", "Jinete");
                jinete = silla != null ? ModeloHeroe.Jinete(t, t.id, silla, k, true) : null;
            }
            else
            {
                var sc = Sitio("Conductor", "Conductor");
                jinete = sc != null ? ModeloHeroe.Jinete(t, "elefante", sc, k, true, "basico") : null;
                var arqueros = new List<Animador>();
                foreach (var n in new[] { "Torre_1", "Torre_2" })
                {
                    var st = Sitio(n, "Arquero");
                    var a = st != null ? ModeloHeroe.Jinete(ArqueroTorre(t), "elefante_arquero", st, k, false, "arco") : null;
                    if (a != null) arqueros.Add(a);
                }
                // golpean todos a la vez: el elefante pisotea y los de la torre disparan
                if (jinete != null)
                {
                    jinete.AlCombate += (para, cad) => { foreach (var a in arqueros) if (a != null) a.Combate(para, cad); };
                    jinete.AlGolpe += cad => { foreach (var a in arqueros) if (a != null) a.Golpe(cad); };
                }
            }
            if (jinete != null)
            {
                am.Jinete = jinete;
                jinete.AlGolpe += cad => am.Atacar(cad);
            }
            return true;
        }

        static TipoTropa arqueroTorre;
        /// <summary>Los arqueros de la torre: una copia de la tropa del elefante con arco (para que el modelo cuelgue el arco de la mano).</summary>
        static TipoTropa ArqueroTorre(TipoTropa t)
        {
            if (arqueroTorre == null || arqueroTorre.civ != t.civ)
            {
                arqueroTorre = (TipoTropa)System.Activator.CreateInstance(typeof(TipoTropa));
                foreach (var f in typeof(TipoTropa).GetFields()) f.SetValue(arqueroTorre, f.GetValue(t));
                arqueroTorre.id = "elefante_arquero"; arqueroTorre.arma = "arco"; arqueroTorre.forma = "infante";
            }
            return arqueroTorre;
        }
    }
}
