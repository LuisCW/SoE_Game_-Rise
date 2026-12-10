using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Los héroes con modelo propio del autor (Aria y Nyssa, hechos en Blender), en su versión ligera para el juego:
    /// Resources/Modelos/Heroes/&lt;id&gt;.fbx y &lt;id&gt;_color.png, preparados por Herramientas/blender_heroe_juego.py.
    /// El FBX trae marcas vacías: Pies, Cabeza y Frente (para ponerlo de pie, a su altura y mirando hacia +z, como las demás
    /// figuras) y Mano_L / Mano_R. Si trae su arma (la lanza de Aria) se cuelga de un pivote «Arma» en la mano, que el juego
    /// mueve al atacar; si el héroe usa un arma que el modelo no trae (el arco de Nyssa), se le pone en la mano.
    /// </summary>
    public static class ModeloHeroe
    {
        /// <summary>
        /// Altura de la figura (de los pies a lo alto de la cabeza) antes de la escala de la tropa. Algo más que las figuras
        /// de primitivas (0.84): estas tienen la cabeza grande y los modelos del autor, proporciones reales, así que a la
        /// misma altura se veían menudos.
        /// </summary>
        const float Altura = 1.0f;
        /// <summary>
        /// Las tropas modeladas (Resources/Modelos/Tropas, de Herramientas/blender_tropas.py): con el mismo esqueleto que los
        /// héroes (las anima el mismo Animador) y algo más bajas que ellos, que además crecen con <see cref="ModeloTropa.EscalaHeroe"/>.
        /// </summary>
        const float AlturaTropa = 0.95f;
        /// <summary>La altura (en unidades de su padre) a la que queda una tropa modelada.</summary>
        public const float AlturaTropaModelo = AlturaTropa;

        static readonly Dictionary<string, (GameObject fbx, Texture2D tex)> cache = new Dictionary<string, (GameObject, Texture2D)>();
        static readonly Dictionary<string, Material> matPelo = new Dictionary<string, Material>();
        static Material matPeloBase;
        static readonly Dictionary<string, Material> matCuerpo = new Dictionary<string, Material>();

        public static bool Tiene(string id) => Cargar(id).fbx != null;
        public static bool TieneTropa(string id) => Cargar(id, "Tropas").fbx != null;

        static (GameObject fbx, Texture2D tex) Cargar(string id, string carpeta = "Heroes")
        {
            if (string.IsNullOrEmpty(id)) return (null, null);
            string clave = carpeta + "/" + id;
            if (!cache.TryGetValue(clave, out var c))
            {
                // (las tropas y monturas con detalle traen sus texturas horneadas como los héroes; las de antes, ninguna)
                c = (Resources.Load<GameObject>("Modelos/" + clave), Resources.Load<Texture2D>("Modelos/" + clave + "_color"));
                cache[clave] = c;
            }
            return c;
        }

        /// <summary>
        /// Una cara distinta para cada soldado: las tropas traen formas Cara_1…Cara_n (blender_tropas.py: otra nariz, otra boca,
        /// otro mentón, otros pómulos…); se mezclan dos al azar en proporción al azar, así no hay dos soldados iguales.
        /// </summary>
        /// <summary>Las caras: todas las formas Cara_n a 0 (el FBX las trae puestas al 100 %: sumadas, la cara salía hinchada) y,
        /// si <paramref name="sorteo"/>, dos de ellas mezcladas al azar.</summary>
        static void CaraAlAzar(Transform inst, bool sorteo = true)
        {
            foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var m = smr.sharedMesh;
                if (m == null || m.blendShapeCount == 0) continue;
                var caras = new List<int>();
                for (int i = 0; i < m.blendShapeCount; i++) if (m.GetBlendShapeName(i).StartsWith("Cara_")) caras.Add(i);
                if (caras.Count == 0) continue;
                foreach (int i in caras) smr.SetBlendShapeWeight(i, 0f);
                if (!sorteo) continue;
                int a = caras[Random.Range(0, caras.Count)], b = caras[Random.Range(0, caras.Count)];
                float t = Random.value;
                smr.SetBlendShapeWeight(a, 100f * (a == b ? Random.Range(0.3f, 1f) : 1f - t));
                if (b != a) smr.SetBlendShapeWeight(b, 100f * t);
            }
        }

        /// <summary>Pone el modelo del héroe bajo <paramref name="cuerpo"/>. Devuelve false si no tiene modelo.</summary>
        public static bool Crear(TipoTropa t, Transform cuerpo) => Crear(t, cuerpo, false);

        /// <summary>
        /// Pone la tropa modelada por código (Resources/Modelos/Tropas/&lt;id&gt;.fbx) bajo <paramref name="cuerpo"/>: todas sus
        /// piezas llevan el material de los edificios (texturas en matriz y tinte por vértice). Devuelve false si no la hay.
        /// </summary>
        public static bool CrearTropa(TipoTropa t, Transform cuerpo) => Crear(t, cuerpo, true);

        static bool Crear(TipoTropa t, Transform cuerpo, bool tropa) => Figura(t, cuerpo, tropa) != null;

        /// <summary>
        /// Un jinete (o uno de la torre del elefante): la tropa modelada <paramref name="id"/>, a la escala fija
        /// <paramref name="unidadesPorMetro"/> (la de su montura) y con la pelvis en el origen de <paramref name="sitio"/> (la silla)
        /// o con los pies (de pie en la torre). Lo anima su Animador en modo montado, con el estilo dado. Devuelve el Animador.
        /// </summary>
        public static Animador Jinete(TipoTropa t, string id, Transform sitio, float unidadesPorMetro, bool sentado, string estilo = null)
        {
            var cont = Figura(t, sitio, true, id, unidadesPorMetro, sentado, estilo);
            var a = cont != null ? cont.GetComponent<Animador>() : null;
            if (a != null) a.Montado = true;
            return a;
        }

        /// <summary>Qué parte de las filas de una tropa mixta son mujeres (las que tienen &lt;id&gt;_mujer.fbx).</summary>
        const float ParteMujeres = 0.45f;
        /// <summary>Las mujeres, algo más bajas (los cuerpos se normalizan a la misma altura).</summary>
        const float AlturaMujer = 0.95f;

        /// <summary>Si la tropa tiene también mujeres en sus filas (Modelos/Tropas/&lt;id&gt;_mujer.fbx).</summary>
        public static bool TieneMujeres(string id) => Cargar(id + "_mujer", "Tropas").fbx != null;

        /// <summary>Para las miniaturas y las fichas: siempre el mismo soldado (sin sorteo de hombre o mujer ni de cara).</summary>
        public static bool SinSorteo;

        static Transform Figura(TipoTropa t, Transform cuerpo, bool tropa, string id = null, float escalaFija = 0, bool enPelvis = false, string estilo = null)
        {
            // las tropas mixtas: cada soldado es hombre o mujer al azar
            bool mujer = false;
            if (tropa && id == null && !SinSorteo && Random.value < ParteMujeres && TieneMujeres(t.id)) { id = t.id + "_mujer"; mujer = true; }
            var (fbx, tex) = Cargar(id ?? t.id, tropa ? "Tropas" : "Heroes");
            // los héroes sin modelo del autor: su figura hecha por código (blender_tropas.py --heroes, con la cara de su retrato),
            // en Tropas/, con sus texturas horneadas y a la altura de héroe
            bool heroeGenerado = false;
            if (fbx == null && !tropa && t.heroe && id == null && t.forma != "barco")
            {
                (fbx, tex) = Cargar(t.id, "Tropas");
                if (fbx != null) { tropa = true; heroeGenerado = true; }
            }
            if (fbx == null) return null;
            var cont = new GameObject("Modelo").transform;
            cont.SetParent(cuerpo, false);
            var inst = Object.Instantiate(fbx, cont, false).transform;
            inst.name = t.id;
            Transform Marca(string n) => inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == n);
            Vector3 Local(Transform x) => cont.InverseTransformPoint(x.position);
            var pies = Marca("Pies"); var cabeza = Marca("Cabeza"); var frente = Marca("Frente");
            if (pies == null || cabeza == null) { Object.Destroy(cont.gameObject); return null; }
            Vector3 pP = Local(pies), pC = Local(cabeza);
            var pelvisT = enPelvis ? inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "pelvis") : null;
            Vector3 d = frente != null ? Local(frente) - pP : Vector3.forward;
            d.y = 0;
            var giro = Quaternion.Euler(0, -Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg, 0);
            // (el FBX se importa en metros: con escala fija, «escalaFija» unidades por metro, la de su montura)
            float k = escalaFija > 0 ? escalaFija : (tropa && !heroeGenerado ? AlturaTropa * (mujer ? AlturaMujer : 1f) : Altura) / Mathf.Max(0.001f, pC.y - pP.y);
            Vector3 origen = pelvisT != null ? Local(pelvisT) : pP;
            inst.localRotation = giro * inst.localRotation;
            inst.localScale = inst.localScale * k;
            inst.localPosition = -(giro * (origen * k));
            // (las posiciones de las marcas se vuelven a leer ya colocadas)

            // materiales: el cuerpo con sus texturas horneadas (color, normales, metal); el pelo, los mechones con la textura
            // de hebras y el volumen interior que tapa los huecos, los dos con color por vértice
            foreach (var r in inst.GetComponentsInChildren<Renderer>(true))
            {
                if (tropa)
                {
                    // con texturas propias (detalle_figuras.py), como los héroes; si no, el material de los edificios
                    r.sharedMaterial = tex != null ? MatCuerpo(id ?? t.id, tex, "Tropas") : ModeloEdificio.Material;
                    r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
                    continue;
                }
                bool peloBase = r.name.EndsWith("_PeloBase") || r.sharedMaterials.Any(m => m != null && m.name.Contains("PeloBase"));
                bool pelo = !peloBase && (r.name.EndsWith("_Pelo") || r.sharedMaterials.Any(m => m != null && m.name.Contains("Pelo")));
                r.sharedMaterial = peloBase ? MatPeloBase() : pelo ? MatPelo(t.id) : MatCuerpo(t.id, tex);
                // los mechones no hacen sombra (la hace el volumen interior): los del flequillo oscurecían la cara
                r.shadowCastingMode = pelo ? UnityEngine.Rendering.ShadowCastingMode.Off : UnityEngine.Rendering.ShadowCastingMode.On;
            }

            // con esqueleto (FBX de blender_heroe_juego.py desde el 27-11-2026): lo mueve el Animador. La deformación se calcula
            // siempre: si no, Unity la salta cuando la cámara principal no la ve y las miniaturas y la ficha (otra cámara)
            // mostraban una pose vieja. Los límites se agrandan para que no desaparezca al estirarse (una estocada, la caída)
            bool conHuesos = false;
            foreach (var smr in inst.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                conHuesos = true;
                var b = smr.localBounds; b.Expand(b.size.magnitude * 0.6f); smr.localBounds = b;
                smr.updateWhenOffscreen = true;
            }
            if (tropa) CaraAlAzar(inst, !SinSorteo && !heroeGenerado);
            Animador anim = conHuesos ? Animador.Poner(cont, t, estilo) : null;

            // el arma del modelo: cuelga de un pivote en la mano, sin giro propio (el juego lo inclina al golpear)
            var armaModelo = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name.EndsWith("_Arma"));
            if (anim != null && armaModelo != null && armaModelo.GetComponent<SkinnedMeshRenderer>() != null)
            {
                // la lleva la mano con su peso: nada que hacer
            }
            else if (armaModelo != null)
            {
                var piv = new GameObject("Arma").transform;
                piv.SetParent(cont, false);
                piv.localPosition = cont.InverseTransformPoint(armaModelo.position);
                armaModelo.SetParent(piv, true);
            }
            else if (t.arma == "arcoLargo" || t.arma == "arco")
            {
                var mano = Marca("Mano_L") ?? Marca("Mano_R");
                // con esqueleto se llama «Arco» (si se llamara «Arma», la batalla lo giraría además de la mano)
                var piv = new GameObject(anim != null ? "Arco" : "Arma").transform;
                piv.SetParent(cont, false);
                piv.localPosition = mano != null ? cont.InverseTransformPoint(mano.position) : new Vector3(-0.2f, 0.4f, 0.05f);
                float alto = t.arma == "arcoLargo" ? 0.84f : 0.6f;
                var cuerda = ModeloArma.Arco(piv, ModeloArma.ArcoDe(t.arma), alto) ?? Arco(piv, alto);
                var huesoMano = inst.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => Animador.Normalizar(x.name) == Hueso.hand_l);
                if (anim != null && huesoMano != null)
                {
                    piv.SetParent(huesoMano, true);
                    // la empuñadura cruzando la palma, a la altura de los nudillos (si el esqueleto trae dedos): los dedos la rodean
                    anim.Empunar(0, piv);
                    cuerda.animador = anim;
                }
            }
            return cont;
        }


        /// <summary>Un arco largo de madera (dos palas curvas, la empuñadura de cuero y la cuerda), vertical en la mano.</summary>
        static CuerdaArco Arco(Transform p, float alto)
        {
            var madera = new Color(0.42f, 0.27f, 0.14f);
            var cuero = new Color(0.22f, 0.13f, 0.07f);
            var cuerda = new Color(0.92f, 0.9f, 0.82f);
            const int tramos = 7;
            float curva = alto * 0.12f;
            Vector3 Punto(float s) => new Vector3(0, s * alto * 0.5f, curva * (1f - s * s));   // s de −1 (abajo) a 1 (arriba); se curva hacia delante
            for (int i = 0; i < tramos * 2; i++)
            {
                float s0 = -1f + i / (float)tramos, s1 = -1f + (i + 1) / (float)tramos;
                Vector3 a = Punto(s0), b = Punto(s1);
                float grosor = 0.026f * (1f - 0.5f * Mathf.Abs((s0 + s1) * 0.5f));
                var g = Visual.Primitiva(PrimitiveType.Cylinder, p, (a + b) * 0.5f, new Vector3(grosor, (b - a).magnitude * 0.5f, grosor), madera,
                                         Quaternion.FromToRotation(Vector3.up, b - a));
                g.name = "Pala";
            }
            Visual.Primitiva(PrimitiveType.Cylinder, p, Punto(0), new Vector3(0.034f, alto * 0.06f, 0.034f), cuero);
            // la cuerda en dos tramos (de cada punta al culatín), que se tensan con la mano derecha; y la flecha encocada
            var c = p.gameObject.AddComponent<CuerdaArco>();
            c.arriba = Punto(1); c.abajo = Punto(-1); c.empunadura = Punto(0);
            c.tramo1 = Visual.Primitiva(PrimitiveType.Cylinder, p, Vector3.zero, Vector3.one * 0.005f, cuerda).transform;
            c.tramo2 = Visual.Primitiva(PrimitiveType.Cylinder, p, Vector3.zero, Vector3.one * 0.005f, cuerda).transform;
            var flecha = new GameObject("Flecha").transform; flecha.SetParent(p, false);
            Visual.Primitiva(PrimitiveType.Cylinder, flecha, new Vector3(0, 0, 0.5f), new Vector3(0.012f, 0.5f, 0.012f), madera, Quaternion.Euler(90, 0, 0));
            Visual.Primitiva(PrimitiveType.Cube, flecha, new Vector3(0, 0, 0.98f), new Vector3(0.022f, 0.022f, 0.08f), new Color(0.6f, 0.6f, 0.62f), Quaternion.Euler(0, 0, 45));
            c.flecha = flecha; c.largoFlecha = 0.5f;
            c.Colocar(Vector3.zero, 0);
            return c;
        }

        /// <summary>Los mechones: la textura de hebras &lt;id&gt;_pelo.png (A = transparencia) con brillo a lo largo de la hebra.</summary>
        static Material MatPelo(string id)
        {
            if (matPelo.TryGetValue(id, out var m) && m != null) return m;
            var sh = Resources.Load<Shader>("Shaders/Pelo") ?? Shader.Find("SoE/Pelo");
            m = sh != null ? new Material(sh) : Visual.Mat(new Color(0.5f, 0.15f, 0.05f));
            m.name = "Heroe_Pelo_" + id;
            var tex = Resources.Load<Texture2D>("Modelos/Heroes/" + id + "_pelo");
            if (tex != null) m.mainTexture = tex;
            else if (m.HasProperty("_Cutoff")) m.SetFloat("_Cutoff", 0f);   // modelo antiguo (sin textura de hebras)
            matPelo[id] = m;
            return m;
        }

        /// <summary>El volumen interior del pelo: opaco, sin textura ni brillo de hebra.</summary>
        static Material MatPeloBase()
        {
            if (matPeloBase != null) return matPeloBase;
            var sh = Resources.Load<Shader>("Shaders/Pelo") ?? Shader.Find("SoE/Pelo");
            matPeloBase = sh != null ? new Material(sh) : Visual.Mat(new Color(0.4f, 0.12f, 0.04f));
            matPeloBase.name = "Heroe_PeloBase";
            if (matPeloBase.HasProperty("_Cutoff")) matPeloBase.SetFloat("_Cutoff", 0f);
            if (matPeloBase.HasProperty("_Brillo")) matPeloBase.SetFloat("_Brillo", 0f);
            if (matPeloBase.HasProperty("_Glossiness")) matPeloBase.SetFloat("_Glossiness", 0.15f);
            return matPeloBase;
        }

        /// <summary>
        /// El cuerpo: SoE/Heroe con &lt;id&gt;_color, &lt;id&gt;_normal y &lt;id&gt;_metal (si no están, solo el color, como
        /// los modelos antiguos).
        /// </summary>
        public static Material MatCuerpo(string id, Texture2D tex, string carpeta = "Heroes")
        {
            string clave = carpeta + "/" + id;
            if (matCuerpo.TryGetValue(clave, out var m) && m != null) return m;
            var sh = Resources.Load<Shader>("Shaders/Heroe") ?? Shader.Find("SoE/Heroe");
            if (sh != null && tex != null)
            {
                m = new Material(sh) { mainTexture = tex };
                var nrm = Resources.Load<Texture2D>("Modelos/" + carpeta + "/" + id + "_normal");
                var met = Resources.Load<Texture2D>("Modelos/" + carpeta + "/" + id + "_metal");
                if (nrm != null) m.SetTexture("_BumpMap", nrm);
                if (met != null) m.SetTexture("_MetalTex", met);
                else m.SetFloat("_Lisura", 0.2f);
                // las figuras horneadas por detalle_figuras.py: B del _metal = brillo propio (el fuego del mago)
                if (carpeta != "Heroes") m.SetFloat("_Brilla", 2.5f);
            }
            else
            {
                m = tex != null ? Visual.MatTextura(tex) : Visual.Mat(new Color(0.5f, 0.45f, 0.4f));
                if (m.HasProperty("_Glossiness")) m.SetFloat("_Glossiness", 0.18f);
            }
            m.name = (carpeta == "Heroes" ? "Heroe_" : "Figura_") + id;
            matCuerpo[clave] = m;
            return m;
        }
    }

    /// <summary>
    /// La cuerda del arco: dos tramos de las puntas al culatín. Si la figura está tensando (la IK de la mano derecha del
    /// Animador tiene peso), el culatín va a esa mano y aparece la flecha encocada, apuntando por el reposaflechas. Con un arco
    /// de Blender (<see cref="ModeloArma"/>) las palas se doblan según lo que se tensa y la cuerda sigue a las puntas.
    /// </summary>
    [DefaultExecutionOrder(50)]   // después del Animador
    public class CuerdaArco : MonoBehaviour
    {
        public Vector3 arriba, abajo, empunadura;      // en reposo, en el espacio del arco
        public Transform tramo1, tramo2, flecha;
        public Transform puntaArriba, puntaAbajo, apoyo;   // las del modelo (si las hay: se mueven al doblarse)
        public float largoFlecha = 0.7f, grosorCuerda = 0.005f;
        public bool flechaUniforme;
        public Animador animador;
        /// <summary>Cuánto se dobla cada hueso de pala (grados) a plena tensión.</summary>
        public float flexion = 7f;

        Transform[] palas;
        Quaternion[] palasReposo;
        Vector3[] palasEje;
        float[] palasSigno;
        float tension;

        public void Palas(Transform[] arr, Transform[] ab)
        {
            var l = new List<Transform>(); var sg = new List<float>();
            foreach (var x in arr) if (x != null) { l.Add(x); sg.Add(1); }
            foreach (var x in ab) if (x != null) { l.Add(x); sg.Add(-1); }
            palas = l.ToArray(); palasSigno = sg.ToArray();
            palasReposo = palas.Select(x => x.localRotation).ToArray();
            // el eje de giro: el de lado a lado del arco, en los ejes de cada hueso
            palasEje = palas.Select(x => (Quaternion.Inverse(x.rotation) * transform.TransformDirection(Vector3.right)).normalized).ToArray();
            // hacia qué lado gira cada pala para que la punta vaya hacia el arquero (−z): se prueba
            for (int i = 0; i < palas.Length; i++)
            {
                var punta = palasSigno[i] > 0 ? puntaArriba : puntaAbajo;
                if (punta == null) continue;
                float z0 = transform.InverseTransformPoint(punta.position).z;
                palas[i].localRotation = palasReposo[i] * Quaternion.AngleAxis(5f, palasEje[i]);
                float z1 = transform.InverseTransformPoint(punta.position).z;
                palas[i].localRotation = palasReposo[i];
                palasSigno[i] = z1 < z0 ? 1f : -1f;
            }
        }

        Vector3 Arriba => puntaArriba != null ? transform.InverseTransformPoint(puntaArriba.position) : arriba;
        Vector3 Abajo => puntaAbajo != null ? transform.InverseTransformPoint(puntaAbajo.position) : abajo;

        void LateUpdate()
        {
            float w = animador != null ? animador.TensionR : 0;
            var mano = animador != null ? animador.ManoDerecha : null;
            Vector3 reposo = (arriba + abajo) * 0.5f + new Vector3(0, 0, -0.005f);
            Vector3 culatin = reposo;
            float largo = (arriba - abajo).magnitude;
            if (mano != null && w > 0.01f)
            {
                // la cuerda va en el gancho de los dedos (antes, en la muñeca: la flecha salía de ella)
                Vector3 m = transform.InverseTransformPoint(animador.PuntoCuerda);
                // no más allá de lo que da de sí la cuerda (si la mano está lejos, se queda en su sitio)
                if ((m - reposo).magnitude < largo * 0.75f) culatin = Vector3.Lerp(reposo, m, Mathf.SmoothStep(0, 1, w));
            }
            // las palas se doblan según lo que se ha tensado (hacia atrás, lejos del blanco)
            float objetivo = Mathf.Clamp01(Mathf.Max(0, reposo.z - culatin.z) / (largo * 0.45f));
            tension = Mathf.MoveTowards(tension, objetivo, Time.deltaTime * (objetivo > tension ? 3f : 14f));   // al soltar, de golpe
            if (palas != null)
                for (int i = 0; i < palas.Length; i++)
                    palas[i].localRotation = palasReposo[i] * Quaternion.AngleAxis(palasSigno[i] * flexion * tension, palasEje[i]);
            Colocar(culatin, w);
        }

        public void Colocar(Vector3 culatin, float w)
        {
            Vector3 a = Arriba, b = Abajo;
            Tramo(tramo1, a, culatin);
            Tramo(tramo2, b, culatin);
            if (flecha == null) return;
            Vector3 hacia = apoyo != null ? transform.InverseTransformPoint(apoyo.position) : empunadura;
            bool ver = w > 0.6f && (culatin - hacia).magnitude > 0.05f;
            flecha.gameObject.SetActive(ver);
            if (!ver) return;
            Vector3 dir = (hacia - culatin).normalized;
            flecha.localPosition = culatin;
            flecha.localRotation = Quaternion.LookRotation(dir, Vector3.up);
            flecha.localScale = flechaUniforme ? Vector3.one * largoFlecha : new Vector3(1, 1, largoFlecha);
        }

        void Tramo(Transform t, Vector3 a, Vector3 b)
        {
            if (t == null) return;
            Vector3 d = b - a;
            t.localPosition = (a + b) * 0.5f;
            t.localRotation = Quaternion.FromToRotation(Vector3.up, d.sqrMagnitude > 1e-8f ? d : Vector3.up);
            t.localScale = new Vector3(grosorCuerda, d.magnitude * 0.5f, grosorCuerda);
        }
    }
}
