using System.Linq;
using System;
using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Iconos en 3D para la interfaz: monta el edificio, la tropa o el objeto con las mismas piezas del juego,
    /// lo fotografía con una cámara aparte (fondo transparente, luz de estudio) y guarda la imagen.
    /// Se piden desde OnGUI y se hacen unas pocas por fotograma, así que aparecen al momento sin tirones.
    /// </summary>
    public class Miniaturas : MonoBehaviour
    {
        public static Miniaturas I { get; private set; }
        public const int Capa = 30;
        const int Tam = 192;

        Camera cam;
        Light luz, relleno;
        RenderTexture rtAA, rt;
        Transform raiz;
        readonly Dictionary<string, Texture2D> cache = new Dictionary<string, Texture2D>();
        readonly Queue<(string clave, Func<Transform, GameObject> crear, float inclinacion)> cola = new Queue<(string, Func<Transform, GameObject>, float)>();
        readonly HashSet<string> pedidas = new HashSet<string>();
        bool sinGraficos;

        void Awake()
        {
            I = this;
            sinGraficos = SystemInfo.graphicsDeviceType == UnityEngine.Rendering.GraphicsDeviceType.Null;
            if (sinGraficos) return;
            raiz = new GameObject("Miniaturas").transform;
            raiz.position = new Vector3(0, -800, 0);
            var gc = new GameObject("CamaraMiniaturas");
            gc.transform.SetParent(raiz, false);
            cam = gc.AddComponent<Camera>();
            cam.enabled = false;
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0, 0, 0, 0);
            cam.cullingMask = 1 << Capa;
            cam.fieldOfView = 24;
            cam.nearClipPlane = 0.1f;
            cam.farClipPlane = 300f;
            cam.allowHDR = false;
            rtAA = new RenderTexture(Tam, Tam, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
            rt = new RenderTexture(Tam, Tam, 0, RenderTextureFormat.ARGB32);
            cam.targetTexture = rtAA;

            luz = new GameObject("LuzMiniaturas").AddComponent<Light>();
            luz.transform.SetParent(raiz, false);
            luz.type = LightType.Directional;
            luz.cullingMask = 1 << Capa;
            luz.color = new Color(1f, 0.95f, 0.86f);
            luz.intensity = 1.15f;
            luz.shadows = LightShadows.None;
            luz.transform.rotation = Quaternion.Euler(42, 10, 0);
            relleno = new GameObject("RellenoMiniaturas").AddComponent<Light>();
            relleno.transform.SetParent(raiz, false);
            relleno.type = LightType.Directional;
            relleno.cullingMask = 1 << Capa;
            relleno.color = new Color(0.75f, 0.82f, 1f);
            relleno.intensity = 0.45f;
            relleno.shadows = LightShadows.None;
            relleno.transform.rotation = Quaternion.Euler(20, 160, 0);
        }

        /// <summary>
        /// Devuelve la miniatura si ya está hecha; si no, la encarga y devuelve null (se dibuja en un fotograma o dos).
        /// «inclinacion»: grados de la cámara (30 = como en el juego; 8 = casi de frente, para los objetos planos).
        /// </summary>
        public Texture2D Pedir(string clave, Func<Transform, GameObject> crear, float inclinacion = 30f)
        {
            if (sinGraficos) return null;
            if (cache.TryGetValue(clave, out var t)) return t;
            if (pedidas.Add(clave)) cola.Enqueue((clave, crear, inclinacion));
            return null;
        }

        // ── la vista «viva»: un solo modelo que gira, para la ficha de detalle ──
        string vivoClave;
        Func<Transform, GameObject> vivoCrear;
        float vivoIncl, vivoPedido, vivoAngulo, vivoRadio;
        Transform vivoPivote;
        RenderTexture vivoAA, vivoRT;
        bool vivoListo;

        /// <summary>
        /// El modelo girando sobre sí mismo (se vuelve a dibujar en cada fotograma mientras se siga pidiendo).
        /// Devuelve null el primer fotograma, mientras se monta.
        /// </summary>
        public Texture Vivo(string clave, Func<Transform, GameObject> crear, float inclinacion = 22f)
        {
            if (sinGraficos) return null;
            vivoPedido = Time.unscaledTime;
            if (vivoClave != clave)
            {
                QuitarVivo();
                vivoClave = clave; vivoCrear = crear; vivoIncl = inclinacion; vivoAngulo = 0f; vivoTresCuartos = false;
            }
            return vivoListo ? vivoRT : null;
        }

        public Texture VivoEdificio(Civilizacion civ, TipoEdificio t, int nivel)
        {
            nivel = Mathf.Clamp(nivel, 1, t.NivelMaximo);
            return Vivo("e/" + civ.id + "/" + t.tipo + "/" + nivel, padre =>
            {
                var arq = new Arquitecto(civ, 11);
                return t.EsMuro ? arq.Muro(nivel, true, false, padre, t.tipo) : arq.Edificio(t, nivel, false, padre);
            }, 26f);
        }

        public Texture VivoTropa(Civilizacion civ, TipoTropa t)
        {
            var tex = Vivo("t/" + civ.id + "/" + t.id, padre =>
            {
                ModeloHeroe.SinSorteo = true;
                try { return ModeloTropa.Crear(t, civ, padre); }
                finally { ModeloHeroe.SinSorteo = false; }
            }, APie(t) ? 8f : 14f);
            vivoTresCuartos = true;
            return tex;
        }
        public Texture VivoPocion(Pocion p) => Vivo("p/" + p.id, padre => FrascoDe(padre, p), 12f);

        void QuitarVivo()
        {
            if (vivoPivote != null) Destroy(vivoPivote.gameObject);
            vivoPivote = null; vivoClave = null; vivoListo = false;
        }

        void MontarVivo()
        {
            vivoPivote = new GameObject("Vivo").transform;
            vivoPivote.SetParent(raiz, false);
            vivoPivote.localPosition = new Vector3(-400, 0, -400); // detrás de la cámara de las miniaturas
            var go = vivoCrear(vivoPivote);
            if (go == null) { vivoCrear = null; return; }
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = Capa;
            var rs = go.GetComponentsInChildren<Renderer>().Where(r => r.enabled).ToArray();   // (sin las marcas ocultas: su caja vacía está en el origen del mundo)
            if (rs.Length == 0) return;
            Reposo(go, false);
            var b = rs[0].bounds;
            foreach (var r in rs) { b.Encapsulate(r.bounds); r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
            go.transform.position += vivoPivote.position - b.center;
            vivoRadio = Mathf.Max(0.3f, b.extents.magnitude);
            if (vivoAA == null)
            {
                vivoAA = new RenderTexture(384, 384, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
                vivoRT = new RenderTexture(384, 384, 0, RenderTextureFormat.ARGB32);
            }
        }

        bool vivoTresCuartos;

        void DibujarVivo()
        {
            vivoAngulo += Time.unscaledDeltaTime * 32f;
            // las tropas: de tres cuartos, girando despacio a un lado y a otro (dando la vuelta entera se veían casi siempre
            // de lado o de espaldas); lo demás, la vuelta entera
            float giro = vivoTresCuartos ? 225f - GiroTresCuartos + Mathf.Sin(vivoAngulo * 0.035f) * 38f : vivoAngulo;
            vivoPivote.localRotation = Quaternion.Euler(0, giro, 0);
            cam.targetTexture = vivoAA;
            cam.transform.rotation = Quaternion.Euler(vivoIncl, 45, 0);
            float d = vivoRadio / Mathf.Sin(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) * 0.95f;
            cam.transform.position = vivoPivote.position - cam.transform.forward * d;
            cam.Render();
            Graphics.Blit(vivoAA, vivoRT);
            cam.targetTexture = rtAA;
            vivoListo = true;
        }

        void LateUpdate()
        {
            if (sinGraficos) return;
            bool vivo = vivoClave != null && Time.unscaledTime - vivoPedido < 0.3f;
            if (vivoClave != null && !vivo) QuitarVivo();
            if (cola.Count == 0 && colaRetratos.Count == 0 && !vivo) return;
            // las demás luces y el ambiente de la escena no deben teñir los iconos
            var luces = FindObjectsByType<Light>(FindObjectsSortMode.None);
            var mascaras = new int[luces.Length];
            for (int i = 0; i < luces.Length; i++)
            {
                mascaras[i] = luces[i].cullingMask;
                if (luces[i] != luz && luces[i] != relleno) luces[i].cullingMask &= ~(1 << Capa);
            }
            var modo = RenderSettings.ambientMode;
            var cielo = RenderSettings.ambientSkyColor; var ecuador = RenderSettings.ambientEquatorColor; var suelo = RenderSettings.ambientGroundColor;
            bool niebla = RenderSettings.fog;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = new Color(0.55f, 0.55f, 0.6f);
            RenderSettings.ambientEquatorColor = new Color(0.42f, 0.4f, 0.38f);
            RenderSettings.ambientGroundColor = new Color(0.2f, 0.18f, 0.16f);
            RenderSettings.fog = false;
            try
            {
                if (vivo)
                {
                    try
                    {
                        if (vivoPivote == null && vivoCrear != null) MontarVivo();
                        if (vivoPivote != null) DibujarVivo();
                    }
                    catch (Exception ex) { Debug.LogWarning("[SoE] Vista viva: " + ex.Message); vivoCrear = null; }
                }
                for (int n = 0; n < 2 && colaRetratos.Count > 0; n++)
                {
                    var (clave, civ, tt) = colaRetratos.Dequeue();
                    try { cache[clave] = FotografiarTropa(civ, tt); }
                    catch (Exception ex) { Debug.LogWarning("[SoE] Retrato «" + clave + "»: " + ex.Message); cache[clave] = null; }
                }
                for (int n = 0; n < 4 && cola.Count > 0; n++)
                {
                    var (clave, crear, incl) = cola.Dequeue();
                    try { cache[clave] = Fotografiar(crear, incl); }
                    catch (Exception ex) { Debug.LogWarning("[SoE] Miniatura «" + clave + "»: " + ex.Message); cache[clave] = null; }
                }
            }
            finally
            {
                for (int i = 0; i < luces.Length; i++) if (luces[i] != null) luces[i].cullingMask = mascaras[i];
                RenderSettings.ambientMode = modo;
                RenderSettings.ambientSkyColor = cielo; RenderSettings.ambientEquatorColor = ecuador; RenderSettings.ambientGroundColor = suelo;
                RenderSettings.fog = niebla;
            }
        }

        Texture2D Fotografiar(Func<Transform, GameObject> crear, float inclinacion)
        {
            var go = crear(raiz);
            if (go == null) return null;
            go.transform.localPosition = Vector3.zero;
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = Capa;
            var rs = go.GetComponentsInChildren<Renderer>().Where(r => r.enabled).ToArray();   // (sin las marcas ocultas: su caja vacía está en el origen del mundo)
            if (rs.Length == 0) { DestroyImmediate(go); return null; }
            var b = rs[0].bounds;
            foreach (var r in rs) { b.Encapsulate(r.bounds); r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; }
            float radio = Mathf.Max(0.3f, b.extents.magnitude);
            cam.transform.rotation = Quaternion.Euler(inclinacion, 45, 0);
            float d = radio / Mathf.Sin(cam.fieldOfView * 0.5f * Mathf.Deg2Rad) * 0.98f;
            cam.transform.position = b.center - cam.transform.forward * d;
            cam.Render();
            Graphics.Blit(rtAA, rt);
            var antes = RenderTexture.active;
            RenderTexture.active = rt;
            var tex = new Texture2D(Tam, Tam, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            tex.ReadPixels(new Rect(0, 0, Tam, Tam), 0, 0);
            tex.Apply();
            RenderTexture.active = antes;
            DestroyImmediate(go);
            return tex;
        }

        // ───────────────────────── lo que se puede fotografiar ─────────────────────────

        public Texture2D Edificio(Civilizacion civ, TipoEdificio t, int nivel)
        {
            nivel = Mathf.Clamp(nivel, 1, t.NivelMaximo);
            return Pedir("e/" + civ.id + "/" + t.tipo + "/" + nivel, padre =>
            {
                var arq = new Arquitecto(civ, 11);
                return t.EsMuro ? arq.Muro(nivel, true, false, padre, t.tipo) : arq.Edificio(t, nivel, false, padre);
            });
        }

        public Texture2D Tropa(Civilizacion civ, TipoTropa t)
        {
            if (sinGraficos) return null;
            string clave = "t/" + civ.id + "/" + t.id;
            if (cache.TryGetValue(clave, out var tex)) return tex;
            if (pedidasRetrato.Add(clave)) colaRetratos.Enqueue((clave, civ, t));
            return null;
        }

        // ── el retrato de la tarjeta de una tropa: de tres cuartos, de cerca y con buena luz (como las cartas de los juegos de
        //    estrategia): las tropas a pie de la cabeza a medio muslo; las criaturas, monturas, carros y barcos, enteros ──
        const int RetratoAncho = 448, RetratoAlto = 300;
        RenderTexture retratoAA, retratoRT;
        readonly Queue<(string clave, Civilizacion civ, TipoTropa t)> colaRetratos = new Queue<(string, Civilizacion, TipoTropa)>();
        readonly HashSet<string> pedidasRetrato = new HashSet<string>();
        /// <summary>Cuánto se gira la figura respecto a la cámara (0 = de frente): tres cuartos, el lado del arma hacia delante.</summary>
        const float GiroTresCuartos = 34f;

        static bool APie(TipoTropa t) => t.forma == "infante" || t.forma == "sacerdote" || (t.heroe && t.forma != "barco" && t.forma != "jinete" && t.forma != "bestia");

        /// <summary>Pone la figura en su pose de reposo (si no, la foto la saca en la pose del modelo, con los brazos tiesos).</summary>
        static void Reposo(GameObject go, bool congelar = true)
        {
            foreach (var a in go.GetComponentsInChildren<Animador>(true)) { a.Muestra("reposo", 0.35f); a.Congelado = congelar; }
        }

        Texture2D FotografiarTropa(Civilizacion civ, TipoTropa t)
        {
            ModeloHeroe.SinSorteo = true;
            GameObject go;
            try { go = ModeloTropa.Crear(t, civ, raiz); }
            finally { ModeloHeroe.SinSorteo = false; }
            if (go == null) return null;
            go.transform.localPosition = Vector3.zero;
            // la cámara mira hacia +x +z (desde −x −z); la figura mira hacia +z: girada para verla de tres cuartos
            go.transform.localRotation = Quaternion.Euler(0, 225f - GiroTresCuartos, 0);
            foreach (var tr in go.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = Capa;
            Reposo(go);
            var rs = go.GetComponentsInChildren<Renderer>().Where(r => r.enabled).ToArray();
            if (rs.Length == 0) { DestroyImmediate(go); return null; }
            foreach (var r in rs) r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);

            if (retratoAA == null)
            {
                retratoAA = new RenderTexture(RetratoAncho, RetratoAlto, 24, RenderTextureFormat.ARGB32) { antiAliasing = 8 };
                retratoRT = new RenderTexture(RetratoAncho, RetratoAlto, 0, RenderTextureFormat.ARGB32);
            }
            bool aPie = APie(t);
            float incl = aPie ? 7f : t.forma == "barco" ? 20f : 13f;
            var giroCam = Quaternion.Euler(incl, 45, 0);
            Vector3 fw = giroCam * Vector3.forward, up = giroCam * Vector3.up, rt_ = giroCam * Vector3.right;
            // lo que se encuadra: a pie, desde lo alto de la cabeza (no la punta de la lanza) hasta medio muslo
            float alto = b.size.y;
            float yArriba = b.max.y, yAbajo = b.min.y;
            Transform cabeza = null;
            if (aPie)
            {
                cabeza = go.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Cabeza");
                float altoFig = ModeloHeroe.AlturaTropaModelo * ModeloTropa.EscalaDe(t);
                float yPies = go.transform.position.y;
                float yCab = cabeza != null ? cabeza.position.y : yPies + altoFig;
                yArriba = yCab + (yCab - yPies) * 0.1f;
                yAbajo = yPies + (yCab - yPies) * 0.40f;
            }
            // el centro horizontal: el del cuerpo (las armas largas se salen por los lados, no descentran)
            Vector3 centro = new Vector3(b.center.x, (yArriba + yAbajo) * 0.5f, b.center.z);
            if (aPie) { var p0 = go.transform.position; centro.x = p0.x; centro.z = p0.z; }
            // tamaño que hay que meter en el cuadro (en el plano de la cámara)
            float hNecesaria, wNecesaria;
            if (aPie) { hNecesaria = (yArriba - yAbajo) * 1.04f; wNecesaria = 0; }
            else
            {
                // las 8 esquinas de la caja proyectadas en el plano de la cámara
                float minU = 1e9f, maxU = -1e9f, minV = 1e9f, maxV = -1e9f;
                for (int i = 0; i < 8; i++)
                {
                    var c = new Vector3((i & 1) == 0 ? b.min.x : b.max.x, (i & 2) == 0 ? b.min.y : b.max.y, (i & 4) == 0 ? b.min.z : b.max.z) - b.center;
                    float u = Vector3.Dot(c, rt_), v = Vector3.Dot(c, up);
                    minU = Mathf.Min(minU, u); maxU = Mathf.Max(maxU, u); minV = Mathf.Min(minV, v); maxV = Mathf.Max(maxV, v);
                }
                wNecesaria = (maxU - minU) * 0.86f; hNecesaria = (maxV - minV) * 0.86f;
                centro = b.center + rt_ * ((maxU + minU) * 0.5f) + up * ((maxV + minV) * 0.5f);
            }
            float fov = 22f;
            float aspecto = (float)RetratoAncho / RetratoAlto;
            float tanV = Mathf.Tan(fov * 0.5f * Mathf.Deg2Rad);
            float dist = Mathf.Max(hNecesaria * 0.5f / tanV, wNecesaria * 0.5f / (tanV * aspecto)) + b.extents.magnitude * 0.3f;
            var fovAntes = cam.fieldOfView;
            cam.fieldOfView = fov;
            cam.aspect = aspecto;
            cam.transform.rotation = giroCam;
            cam.transform.position = centro - fw * dist;
            cam.targetTexture = retratoAA;
            // luces de retrato: principal alta por la izquierda, relleno suave y un contraluz que recorta la silueta
            var rotLuz = luz.transform.rotation; float intLuz = luz.intensity, intRel = relleno.intensity;
            luz.transform.rotation = Quaternion.Euler(32, 45 - 38, 0); luz.intensity = 1.35f;
            relleno.intensity = 0.55f;
            var contra = new GameObject("Contraluz").AddComponent<Light>();
            contra.transform.SetParent(raiz, false);
            contra.type = LightType.Directional; contra.cullingMask = 1 << Capa; contra.shadows = LightShadows.None;
            contra.color = new Color(1f, 0.9f, 0.72f); contra.intensity = 0.9f;
            contra.transform.rotation = Quaternion.Euler(18, 45 + 160, 0);
            try
            {
                cam.Render();
                Graphics.Blit(retratoAA, retratoRT);
                var antes = RenderTexture.active;
                RenderTexture.active = retratoRT;
                var tex = new Texture2D(RetratoAncho, RetratoAlto, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
                tex.ReadPixels(new Rect(0, 0, RetratoAncho, RetratoAlto), 0, 0);
                tex.Apply();
                RenderTexture.active = antes;
                return tex;
            }
            finally
            {
                Destroy(contra.gameObject);
                luz.transform.rotation = rotLuz; luz.intensity = intLuz; relleno.intensity = intRel;
                cam.fieldOfView = fovAntes; cam.ResetAspect(); cam.targetTexture = rtAA;
                DestroyImmediate(go);
            }
        }

        public Texture2D Pocion(Pocion p) => Pedir("p/" + p.id, padre => FrascoDe(padre, p), 14f);

        /// <summary>El icono del recurso (dibujado por código: moneda, manzana, troncos, bloque de mármol).</summary>
        public Texture2D Recurso(Recurso r) => Iconos.Get(r == Dominios.Recurso.Oro ? "oro" : r == Dominios.Recurso.Comida ? "comida" : r == Dominios.Recurso.Madera ? "madera" : "marmol")
                                               ?? Pedir("r/" + r, padre => ObjetoRecurso(padre, r), 26f);

        /// <summary>Iconos de objetos: espadas, martillo, libro, pergamino, copa, engranaje, nota, saco, matraz.</summary>
        public Texture2D Objeto(string que) => Iconos.Get(que) ?? Pedir("o/" + que, padre => ObjetoIcono(padre, que), 10f);

        // ───────────────────────── objetos ─────────────────────────

        static GameObject Raiz(Transform padre, string nombre, bool deFrente = false)
        {
            var g = new GameObject(nombre);
            g.transform.SetParent(padre, false);
            if (deFrente) g.transform.localRotation = Quaternion.Euler(10, 45, 0); // el plano XY mira a la cámara
            return g;
        }

        /// <summary>El frasco modelado de la poción (EfectosPocion), o el de siempre si no está.</summary>
        static GameObject FrascoDe(Transform padre, Pocion p)
        {
            var g = Raiz(padre, "Frasco", true);
            var m = EfectosPocion.Frasco(p, g.transform, 1.75f);
            if (m != null)
            {
                m.transform.localRotation = Quaternion.Euler(0, 200f, 0);
                return g;
            }
            UnityEngine.Object.DestroyImmediate(g);
            return Frasco(padre, p.Color, p.efecto);
        }

        static GameObject Frasco(Transform padre, Color c, string efecto)
        {
            var g = Raiz(padre, "Frasco", true);
            var t = g.transform;
            var vidrio = new Color(0.85f, 0.92f, 0.98f);
            Visual.Esfera(t, new Vector3(0, 0.55f, 0), 1.1f, c, 0.85f, c * 0.55f);
            Visual.Esfera(t, new Vector3(-0.2f, 0.78f, -0.42f), 0.28f, Color.Lerp(c, Color.white, 0.8f), 0.9f, Color.white * 0.4f);
            Visual.Cilindro(t, new Vector3(0, 1.0f, 0), 0.36f, 0.5f, vidrio);
            Visual.Cilindro(t, new Vector3(0, 1.45f, 0), 0.44f, 0.12f, vidrio);
            Visual.Cilindro(t, new Vector3(0, 1.5f, 0), 0.3f, 0.28f, new Color(0.55f, 0.38f, 0.2f));
            // burbujas
            Visual.Esfera(t, new Vector3(0.22f, 0.5f, -0.5f), 0.14f, Color.Lerp(c, Color.white, 0.5f), 0.6f, c);
            Visual.Esfera(t, new Vector3(-0.1f, 0.35f, -0.52f), 0.1f, Color.Lerp(c, Color.white, 0.5f), 0.6f, c);
            if (efecto == "fuego") Visual.Cono(t, new Vector3(0, 1.7f, 0), 0.35f, 0.5f, new Color(1f, 0.6f, 0.1f), 8);
            return g;
        }

        static GameObject ObjetoRecurso(Transform padre, Recurso r)
        {
            var g = Raiz(padre, "Recurso");
            var t = g.transform;
            switch (r)
            {
                case Dominios.Recurso.Oro:
                {
                    var oro = new Color(1f, 0.78f, 0.2f);
                    for (int i = 0; i < 6; i++) Visual.Cilindro(t, new Vector3(0, i * 0.17f, 0), 1f, 0.15f, Visual.Variar(oro, (i % 2) * 0.04f));
                    for (int i = 0; i < 4; i++) Visual.Cilindro(t, new Vector3(0.75f, i * 0.17f, -0.35f), 1f, 0.15f, oro);
                    Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(-0.6f, 0.35f, -0.6f), new Vector3(1f, 0.075f, 1f), oro, Quaternion.Euler(70, 20, 0));
                    break;
                }
                case Dominios.Recurso.Comida:
                {
                    Visual.Primitiva(PrimitiveType.Capsule, t, new Vector3(0, 0.35f, 0), new Vector3(0.75f, 0.75f, 0.75f), new Color(0.82f, 0.52f, 0.22f), Quaternion.Euler(0, 0, 90));
                    for (int i = 0; i < 3; i++)
                        Visual.Cubo(t, new Vector3(-0.35f + i * 0.35f, 0.7f, 0), new Vector3(0.06f, 0.06f, 0.5f), new Color(0.95f, 0.75f, 0.4f));
                    Visual.Esfera(t, new Vector3(0.6f, 0.3f, -0.55f), 0.6f, new Color(0.85f, 0.15f, 0.12f), 0.5f);
                    Visual.Esfera(t, new Vector3(-0.55f, 0.28f, -0.6f), 0.55f, new Color(0.55f, 0.75f, 0.2f), 0.5f);
                    for (int i = 0; i < 5; i++)
                        Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(0.65f + i * 0.06f, 0.6f, 0.45f), new Vector3(0.05f, 0.6f, 0.05f), new Color(0.92f, 0.78f, 0.3f), Quaternion.Euler(0, 0, -10 + i * 6));
                    break;
                }
                case Dominios.Recurso.Madera:
                {
                    var madera = new Color(0.55f, 0.36f, 0.2f);
                    var corte = new Color(0.9f, 0.75f, 0.5f);
                    Vector3[] pos = { new Vector3(-0.45f, 0.3f, 0), new Vector3(0.45f, 0.3f, 0), new Vector3(0, 0.82f, 0) };
                    foreach (var p in pos)
                    {
                        Visual.Primitiva(PrimitiveType.Cylinder, t, p, new Vector3(0.6f, 0.9f, 0.6f), madera, Quaternion.Euler(90, 0, 0));
                        Visual.Primitiva(PrimitiveType.Cylinder, t, p + new Vector3(0, 0, -0.9f), new Vector3(0.52f, 0.02f, 0.52f), corte, Quaternion.Euler(90, 0, 0));
                    }
                    break;
                }
                default:
                {
                    var blanco = new Color(0.93f, 0.93f, 0.95f);
                    Visual.Cubo(t, new Vector3(-0.35f, 0.3f, 0), new Vector3(0.8f, 0.6f, 0.8f), blanco, 10);
                    Visual.Cubo(t, new Vector3(0.5f, 0.25f, -0.2f), new Vector3(0.7f, 0.5f, 0.7f), Visual.Variar(blanco, -0.05f), -15);
                    Visual.Cubo(t, new Vector3(0.05f, 0.85f, 0.05f), new Vector3(0.65f, 0.5f, 0.65f), Visual.Variar(blanco, 0.02f), 30);
                    break;
                }
            }
            return g;
        }

        static GameObject ObjetoIcono(Transform padre, string que)
        {
            var g = Raiz(padre, que, true);
            var t = g.transform;
            var acero = new Color(0.82f, 0.85f, 0.9f);
            var oro = new Color(1f, 0.78f, 0.25f);
            var cuero = new Color(0.45f, 0.26f, 0.13f);
            switch (que)
            {
                case "espadas":
                    foreach (float a in new[] { -38f, 38f })
                    {
                        var e = new GameObject("Espada").transform;
                        e.SetParent(t, false);
                        e.localRotation = Quaternion.Euler(0, 0, a);
                        Visual.Cubo(e, new Vector3(0, 0.75f, 0), new Vector3(0.2f, 1.7f, 0.06f), acero);
                        Visual.Cono(e, new Vector3(0, 1.6f, 0), 0.2f, 0.25f, acero, 4);
                        Visual.Cubo(e, new Vector3(0, -0.15f, 0), new Vector3(0.75f, 0.14f, 0.14f), oro);
                        Visual.Cubo(e, new Vector3(0, -0.45f, 0), new Vector3(0.14f, 0.5f, 0.14f), cuero);
                        Visual.Esfera(e, new Vector3(0, -0.75f, 0), 0.22f, oro, 0.6f);
                    }
                    break;
                case "martillo":
                {
                    var m = new GameObject("Martillo").transform;
                    m.SetParent(t, false);
                    m.localRotation = Quaternion.Euler(0, 0, 32);
                    Visual.Cubo(m, new Vector3(0, 0, 0), new Vector3(0.18f, 1.8f, 0.18f), new Color(0.6f, 0.4f, 0.22f));
                    Visual.Cubo(m, new Vector3(0, 0.85f, 0), new Vector3(0.95f, 0.42f, 0.42f), new Color(0.5f, 0.52f, 0.56f));
                    Visual.Cubo(m, new Vector3(0, 0.85f, 0), new Vector3(1.0f, 0.12f, 0.46f), oro);
                    break;
                }
                case "libro":
                    Visual.Cubo(t, new Vector3(0, 0, 0.05f), new Vector3(1.3f, 1.6f, 0.3f), new Color(0.55f, 0.12f, 0.1f));
                    Visual.Cubo(t, new Vector3(0.05f, 0, -0.02f), new Vector3(1.2f, 1.5f, 0.28f), new Color(0.95f, 0.9f, 0.78f));
                    Visual.Cubo(t, new Vector3(0, 0, -0.12f), new Vector3(1.3f, 1.6f, 0.06f), new Color(0.6f, 0.14f, 0.1f));
                    Visual.Cubo(t, new Vector3(0, 0, -0.16f), new Vector3(0.6f, 0.6f, 0.03f), oro);
                    break;
                case "pergamino":
                    Visual.Cubo(t, new Vector3(0, 0, 0), new Vector3(1.2f, 1.4f, 0.04f), new Color(0.93f, 0.85f, 0.65f));
                    Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(0, 0.72f, 0), new Vector3(0.3f, 0.7f, 0.3f), new Color(0.88f, 0.78f, 0.56f), Quaternion.Euler(0, 0, 90));
                    Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(0, -0.72f, 0), new Vector3(0.3f, 0.7f, 0.3f), new Color(0.88f, 0.78f, 0.56f), Quaternion.Euler(0, 0, 90));
                    for (int i = 0; i < 4; i++) Visual.Cubo(t, new Vector3(0, 0.38f - i * 0.22f, -0.03f), new Vector3(0.85f, 0.05f, 0.02f), new Color(0.45f, 0.35f, 0.25f));
                    Visual.Esfera(t, new Vector3(0.3f, -0.45f, -0.08f), 0.38f, new Color(0.75f, 0.1f, 0.08f), 0.5f);
                    break;
                case "copa":
                    Visual.Cilindro(t, new Vector3(0, -0.8f, 0), 0.9f, 0.15f, oro);
                    Visual.Cilindro(t, new Vector3(0, -0.7f, 0), 0.25f, 0.6f, oro);
                    Visual.Esfera(t, new Vector3(0, 0.2f, 0), 1.2f, oro, 0.7f);
                    Visual.Cilindro(t, new Vector3(0, 0.3f, 0), 1.15f, 0.5f, oro);
                    Visual.Esfera(t, new Vector3(0, 0.25f, -0.55f), 0.3f, new Color(0.8f, 0.15f, 0.15f), 0.8f);
                    break;
                case "engranaje":
                {
                    var hierro = new Color(0.6f, 0.62f, 0.66f);
                    Visual.Primitiva(PrimitiveType.Cylinder, t, Vector3.zero, new Vector3(1.3f, 0.12f, 1.3f), hierro, Quaternion.Euler(90, 0, 0));
                    for (int i = 0; i < 8; i++)
                    {
                        float a = i * 45;
                        Visual.Primitiva(PrimitiveType.Cube, t, Quaternion.Euler(0, 0, a) * new Vector3(0, 0.75f, 0), new Vector3(0.32f, 0.35f, 0.24f), hierro, Quaternion.Euler(0, 0, a));
                    }
                    Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(0, 0, -0.1f), new Vector3(0.45f, 0.14f, 0.45f), new Color(0.3f, 0.3f, 0.33f), Quaternion.Euler(90, 0, 0));
                    break;
                }
                case "nota":
                    Visual.Primitiva(PrimitiveType.Sphere, t, new Vector3(-0.3f, -0.6f, 0), new Vector3(0.65f, 0.48f, 0.3f), oro, Quaternion.Euler(0, 0, 25));
                    Visual.Cubo(t, new Vector3(0, 0.15f, 0), new Vector3(0.1f, 1.5f, 0.1f), oro);
                    Visual.Primitiva(PrimitiveType.Cube, t, new Vector3(0.25f, 0.75f, 0), new Vector3(0.5f, 0.12f, 0.1f), oro, Quaternion.Euler(0, 0, -30));
                    break;
                case "saco":
                {
                    var tela = new Color(0.72f, 0.58f, 0.38f);
                    Visual.Esfera(t, new Vector3(0, -0.2f, 0), 1.5f, tela);
                    Visual.Cilindro(t, new Vector3(0, 0.45f, 0), 0.5f, 0.35f, Visual.Variar(tela, -0.08f));
                    Visual.Cilindro(t, new Vector3(0, 0.45f, 0), 0.56f, 0.08f, new Color(0.45f, 0.3f, 0.15f));
                    for (int i = 0; i < 4; i++)
                        Visual.Primitiva(PrimitiveType.Cylinder, t, new Vector3(-0.4f + i * 0.27f, -0.75f, -0.75f), new Vector3(0.55f, 0.06f, 0.55f), oro, Quaternion.Euler(80, 0, i * 15));
                    break;
                }
                case "barco":
                {
                    var madera = new Color(0.5f, 0.32f, 0.18f);
                    Visual.Cubo(t, new Vector3(0, -0.5f, 0), new Vector3(1.6f, 0.4f, 0.4f), madera);
                    Visual.Primitiva(PrimitiveType.Cube, t, new Vector3(0.9f, -0.4f, 0), new Vector3(0.45f, 0.45f, 0.38f), madera, Quaternion.Euler(0, 0, 45));
                    Visual.Cubo(t, new Vector3(0, 0.3f, 0), new Vector3(0.08f, 1.5f, 0.08f), madera);
                    Visual.Cubo(t, new Vector3(0, 0.4f, -0.05f), new Vector3(1.0f, 0.9f, 0.04f), new Color(0.95f, 0.92f, 0.85f));
                    Visual.Cubo(t, new Vector3(0, 1.1f, 0), new Vector3(0.35f, 0.2f, 0.04f), new Color(0.8f, 0.15f, 0.12f));
                    break;
                }
                case "castillo":
                {
                    var piedra = new Color(0.78f, 0.74f, 0.66f);
                    Visual.Cubo(t, new Vector3(0, -0.3f, 0), new Vector3(1.6f, 0.9f, 0.5f), piedra);
                    foreach (float x in new[] { -0.75f, 0.75f })
                    {
                        Visual.Cubo(t, new Vector3(x, 0, 0), new Vector3(0.5f, 1.5f, 0.55f), Visual.Variar(piedra, -0.05f));
                        Visual.Cono(t, new Vector3(x, 0.75f, 0), 0.7f, 0.6f, new Color(0.65f, 0.2f, 0.15f), 4);
                    }
                    Visual.Cubo(t, new Vector3(0, -0.45f, -0.27f), new Vector3(0.4f, 0.6f, 0.04f), new Color(0.3f, 0.2f, 0.12f));
                    break;
                }
                default: // matraz
                    return Frasco(padre, new Color(0.7f, 0.35f, 0.95f), "");
            }
            return g;
        }
    }
}
