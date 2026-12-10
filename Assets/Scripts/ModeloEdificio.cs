using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Los edificios modelados en Blender (Herramientas/blender_edificios_imperio.py): Resources/Modelos/Edificios/&lt;estilo&gt;_&lt;tipo&gt;.fbx,
    /// con una malla por nivel (Nivel_1…; las murallas, Poste_n y Tramo_n), más Huella (un cuadrado de 2×2 casillas: centro y escala)
    /// y Frente (dónde está la fachada). Todos comparten un solo material (SoE/Edificio) con las texturas en una matriz,
    /// así que cada edificio se pinta de una vez. Si falta el modelo, se dibuja con primitivas como siempre.
    /// </summary>
    public static class ModeloEdificio
    {
        const string Carpeta = "Modelos/Edificios/";
        const float LadoHuella = 2f;

        class Plantilla { public Mesh malla; public Vector3 pos, esc; public Quaternion rot; }

        static readonly Dictionary<string, Dictionary<string, Plantilla>> modelos = new Dictionary<string, Dictionary<string, Plantilla>>();
        static Material material;

        // por textura (ver MATERIALES en blender_imperial.py): lisura, metal, emisión, relieve
        static readonly Vector4[] Parametros =
        {
            new Vector4(.55f, 0, 0, .8f),  new Vector4(.35f, 0, 0, 1f),   new Vector4(.4f, 0, 0, .7f),   new Vector4(.6f, 0, 0, .9f),     // mármol, sillar, estuco, teja
            new Vector4(.6f, 0, 0, .9f),   new Vector4(.45f, 0, 0, .9f),  new Vector4(.4f, 0, 0, 1f),    new Vector4(.5f, 0, 0, .9f),     // madera, losas, tierra, roca
            new Vector4(.9f, .85f, .06f, .5f), new Vector4(.85f, .7f, 0, .6f), new Vector4(.4f, 0, 0, .7f), new Vector4(.6f, 0, 0, .9f),  // oro, metal, tela, hoja
            new Vector4(.95f, 0, -.12f, .6f), new Vector4(0, 0, .95f, 0),  new Vector4(.4f, 0, 0, .9f),   new Vector4(.4f, 0, 0, .9f),     // agua, fuego, paja, ladrillo
            new Vector4(.6f, 0, 0, .3f),   new Vector4(.7f, 0, .6f, .2f), new Vector4(.3f, 0, 0, .8f),   new Vector4(.5f, 0, 0, .8f),     // liso, brillo, hierba, lona
            new Vector4(.88f, 0, 0, .6f),  new Vector4(.35f, 0, 0, 1f),   new Vector4(.3f, 0, 0, 1f),    new Vector4(.4f, 0, 0, 1f),      // azulejo, jeroglífico, mampostería, troncos
            new Vector4(.45f, 0, 0, .7f),  new Vector4(.35f, 0, 0, .3f),  new Vector4(.8f, .8f, 0, .9f), new Vector4(.15f, 0, 0, .8f),    // cuero, piel, malla, pelaje
            new Vector4(.7f, .3f, 0, .9f), new Vector4(.25f, 0, 0, .7f),                                                                   // escamas, plumas
            new Vector4(.35f, 0, 0, .7f),  new Vector4(.3f, 0, 0, .6f),   new Vector4(.25f, 0, 0, 1f),                                     // ramas y agujas (recortadas), corteza
        };

        /// <summary>El edificio del tipo y nivel pedidos, con el centro de su huella en el origen de <paramref name="padre"/>; null si no está modelado.</summary>
        public static GameObject Crear(Transform padre, string estilo, TipoEdificio t, int nivel)
        {
            var m = Modelo(estilo, t);
            if (m == null) return null;
            int n = Mathf.Max(1, nivel);
            while (n > 1 && !m.ContainsKey("Nivel_" + n)) n--;
            if (!m.TryGetValue("Nivel_" + n, out var pl)) return null;
            var g = Poner(padre, pl, t.tipo + " (Blender) " + n);
            Guardias(padre, m, "Nivel_" + n, estilo);
            Fuegos(padre, m, "Nivel_" + n);
            return g;
        }

        // Los guardias de los edificios: el FBX trae una marca por guardia (Guardia_<pieza>_<k>_<arma>, de blender_imperial.py:
        // origen en los pies, +Z hacia donde mira, escala = altura) y aquí se pone la tropa de la civilización con su modelo y su
        // animación de reposo. Arco o jabalina: el arquero; lo demás, el infante.
        static readonly Dictionary<string, (string arquero, string infante)> TropaGuardia = new Dictionary<string, (string, string)>
        {
            { "imperial", ("sagitario", "legionario") }, { "celta", ("arqueroLargo", "lanceroReal") }, { "nordico", ("jabalinero", "huscarle") },
            { "persa", ("inmortal", "inmortal") }, { "nilotico", ("arqueroDesierto", "soldadoRio") },
        };

        /// <summary>Cuánto más grandes que su marca se ponen los guardias (torres, puertas, campamentos).</summary>
        const float AumentoGuardias = 1.6f;

        /// <summary>Cuántos guardias se han puesto (para la prueba automática).</summary>
        public static int GuardiasPuestos { get; private set; }

        static void Guardias(Transform padre, Dictionary<string, Plantilla> m, string pieza, string estilo)
        {
            var cat = Juego.Instancia != null ? Juego.Instancia.Cat : null;
            if (cat == null || !TropaGuardia.TryGetValue(estilo, out var par)) return;
            string pref = "Guardia_" + pieza + "_";
            foreach (var kv in m)
            {
                if (!kv.Key.StartsWith(pref, System.StringComparison.Ordinal)) continue;
                string arma = kv.Key.Substring(kv.Key.LastIndexOf('_') + 1);
                var t = cat.Tropa(arma == "arco" || arma == "jabalina" ? par.arquero : par.infante);
                if (t == null) continue;
                var pl = kv.Value;
                var sitio = new GameObject("Guardia " + t.id).transform;
                sitio.SetParent(padre, false);
                sitio.localPosition = pl.pos;
                var delante = pl.rot * Vector3.forward; delante.y = 0;
                sitio.localRotation = delante.sqrMagnitude > 1e-4f ? Quaternion.LookRotation(delante.normalized, Vector3.up) : Quaternion.identity;
                // (más grandes que la marca: a la altura del modelo se veían diminutos junto a las tropas de verdad)
                sitio.localScale = Vector3.one * (pl.esc.y * AumentoGuardias / ModeloHeroe.AlturaTropaModelo);
                if (!ModeloHeroe.CrearTropa(t, sitio)) { Object.Destroy(sitio.gameObject); continue; }
                // quietos en su puesto: no hace falta deformarlos cuando no se ven
                foreach (var smr in sitio.GetComponentsInChildren<SkinnedMeshRenderer>(true)) smr.updateWhenOffscreen = false;
                GuardiasPuestos++;
            }
        }

        // Los fuegos: el FBX trae una marca por llama (Fuego_<pieza>_<k>: origen en la base de la llama, escala = su radio) y aquí
        // se enciende el fuego vivo (Fuego.cs).
        static void Fuegos(Transform padre, Dictionary<string, Plantilla> m, string pieza)
        {
            string pref = "Fuego_" + pieza + "_";
            foreach (var kv in m)
                if (kv.Key.StartsWith(pref, System.StringComparison.Ordinal))
                    Fuego.Crear(padre, kv.Value.pos, kv.Value.esc.y);
        }

        /// <summary>Un tramo de muralla: el pilar y, hacia +x y +z, el lienzo hasta el pilar vecino. False si no está modelada.</summary>
        public static bool CrearMuro(Transform padre, string estilo, string tipo, int nivel, bool haciaX, bool haciaZ)
        {
            var m = Cargar(estilo + "_" + tipo) ?? Cargar(estilo + "_muro");
            if (m == null) return false;
            int n = Mathf.Max(1, nivel);
            while (n > 1 && !m.ContainsKey("Poste_" + n)) n--;
            if (!m.TryGetValue("Poste_" + n, out var poste) || !m.TryGetValue("Tramo_" + n, out var tramo)) return false;
            Poner(padre, poste, "Poste");
            if (haciaX) Poner(padre, tramo, "Tramo");
            if (haciaZ)
            {
                var giro = new GameObject("TramoZ").transform;
                giro.SetParent(padre, false);
                giro.localRotation = Quaternion.Euler(0, -90, 0);      // +x → +z
                Poner(giro, tramo, "Tramo");
            }
            return true;
        }

        /// <summary>Cuántos niveles trae el modelo (0 si no hay).</summary>
        public static int Niveles(string estilo, TipoEdificio t)
        {
            var m = Modelo(estilo, t);
            return m == null ? 0 : m.Keys.Count(k => k.StartsWith(t.EsMuro ? "Poste_" : "Nivel_"));
        }

        /// <summary>El material compartido (texturas en matriz: UV1.x = cuál, color de vértice = tinte); null si faltan las texturas.
        /// Lo usa también el agua del paisaje (textura 12, que se mece).</summary>
        public static Material Material => Pintura();

        /// <summary>Los nombres de las piezas del paisaje de un estilo (paisaje_&lt;estilo&gt;.fbx, de blender_paisaje.py); vacía si no hay.</summary>
        public static List<string> PiezasPaisaje(string estilo)
        {
            var m = Cargar("paisaje_" + estilo);
            return m == null ? new List<string>() : m.Keys.OrderBy(k => k, System.StringComparer.Ordinal).ToList();
        }

        /// <summary>Una pieza del paisaje con su base en el origen de <paramref name="padre"/> (1 unidad = 1 casilla).</summary>
        public static GameObject PiezaPaisaje(Transform padre, string estilo, string nombre, bool sombra)
        {
            var m = Cargar("paisaje_" + estilo);
            if (m == null || !m.TryGetValue(nombre, out var pl)) return null;
            var g = Poner(padre, pl, nombre);
            if (!sombra) g.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            return g;
        }

        /// <summary>Una pieza suelta de un FBX de esta carpeta (proyectiles.fbx, pociones.fbx, ruinas…), con su sitio, giro y
        /// escala relativos al origen de <paramref name="padre"/> (1 unidad = 1 casilla); null si no está.</summary>
        public static GameObject Pieza(Transform padre, string archivo, string nombre)
        {
            var m = Cargar(archivo);
            if (m == null || !m.TryGetValue(nombre, out var pl)) return null;
            return Poner(padre, pl, nombre);
        }

        /// <summary>Como Pieza, y además enciende sus fuegos vivos (marcas Fuego_&lt;nombre&gt;_k), como en los edificios.</summary>
        public static GameObject PiezaConFuegos(Transform padre, string archivo, string nombre)
        {
            var m = Cargar(archivo);
            if (m == null || !m.TryGetValue(nombre, out var pl)) return null;
            var g = Poner(padre, pl, nombre);
            Fuegos(padre, m, nombre);
            return g;
        }

        /// <summary>Si el archivo tiene esa pieza.</summary>
        public static bool TienePieza(string archivo, string nombre)
        {
            var m = Cargar(archivo);
            return m != null && m.ContainsKey(nombre);
        }

        /// <summary>La caja de una pieza, en las unidades del modelo ya normalizado.</summary>
        public static Bounds Caja(string archivo, string nombre)
        {
            var m = Cargar(archivo);
            if (m == null || !m.TryGetValue(nombre, out var pl)) return new Bounds();
            var b = pl.malla.bounds;
            return new Bounds(pl.pos + pl.rot * Vector3.Scale(b.center, pl.esc), Vector3.Scale(b.size, pl.esc));
        }

        static Dictionary<string, Plantilla> Modelo(string estilo, TipoEdificio t) =>
            Cargar(estilo + "_" + t.tipo) ?? (t.Forma != t.tipo ? Cargar(estilo + "_" + t.Forma) : null);

        static GameObject Poner(Transform padre, Plantilla pl, string nombre)
        {
            var g = new GameObject(nombre);
            g.transform.SetParent(padre, false);
            g.transform.localPosition = pl.pos;
            g.transform.localRotation = pl.rot;
            g.transform.localScale = pl.esc;
            g.AddComponent<MeshFilter>().sharedMesh = pl.malla;
            var r = g.AddComponent<MeshRenderer>();
            r.sharedMaterial = Pintura();
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.On;
            r.receiveShadows = true;
            return g;
        }

        static Dictionary<string, Plantilla> Cargar(string archivo)
        {
            if (modelos.TryGetValue(archivo, out var hecho)) return hecho;
            Dictionary<string, Plantilla> res = null;
            var prefab = Resources.Load<GameObject>(Carpeta + archivo);
            if (prefab != null && Pintura() != null)
            {
                var inst = Object.Instantiate(prefab, Vector3.zero, Quaternion.identity);
                var filtros = inst.GetComponentsInChildren<MeshFilter>(true);
                var h = filtros.FirstOrDefault(m => m.name.StartsWith("Huella"));
                var f = filtros.FirstOrDefault(m => m.name.StartsWith("Frente"));
                if (h == null) Debug.LogWarning("[SoE] Al modelo " + archivo + " le falta la Huella.");
                else
                {
                    var hb = h.GetComponent<Renderer>().bounds;
                    var centro = new Vector3(hb.center.x, hb.min.y, hb.center.z);
                    float giro = 0;
                    if (f != null)
                    {
                        var d = f.GetComponent<Renderer>().bounds.center - hb.center;
                        giro = 180f - Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;      // la fachada hacia −Z
                    }
                    float k = LadoHuella / Mathf.Max(0.0001f, Mathf.Max(hb.size.x, hb.size.z));
                    var norm = Matrix4x4.TRS(Vector3.zero, Quaternion.Euler(0, giro, 0), Vector3.one * k) * Matrix4x4.Translate(-centro);
                    res = new Dictionary<string, Plantilla>();
                    foreach (var mf in filtros)
                    {
                        if (mf == h || mf == f || mf.sharedMesh == null) continue;
                        // (las marcas de los guardias, Guardia_*, se guardan igual: Guardias() lee su sitio, giro y escala)
                        var m = norm * mf.transform.localToWorldMatrix;
                        res[mf.name.Split('.')[0]] = new Plantilla { malla = mf.sharedMesh, pos = m.GetColumn(3), rot = m.rotation, esc = m.lossyScale };
                    }
                }
                Object.DestroyImmediate(inst);
            }
            modelos[archivo] = res;
            return res;
        }

        static Material Pintura()
        {
            if (material != null) return material;
            var sombreador = Resources.Load<Shader>("Shaders/Edificio");
            var texs = Resources.LoadAll<Texture2D>(Carpeta + "Texturas");
            var colores = texs.Where(x => !x.name.EndsWith("_n")).OrderBy(x => x.name, System.StringComparer.Ordinal).ToArray();
            var relieves = texs.Where(x => x.name.EndsWith("_n")).OrderBy(x => x.name, System.StringComparer.Ordinal).ToArray();
            if (sombreador == null || colores.Length == 0 || colores.Length != relieves.Length)
            {
                Debug.LogWarning("[SoE] Faltan el sombreador o las texturas de los edificios.");
                return null;
            }
            material = new Material(sombreador) { name = "Edificios", enableInstancing = true };
            material.SetTexture("_Colores", Juntar(colores));
            material.SetTexture("_Relieves", Juntar(relieves));
            var par = new Vector4[40];
            for (int i = 0; i < par.Length; i++) par[i] = i < Parametros.Length ? Parametros[i] : new Vector4(.3f, 0, 0, .5f);
            material.SetVectorArray("_Param", par);
            foreach (var x in texs) Resources.UnloadAsset(x);
            return material;
        }

        /// <summary>Una matriz de texturas con las sueltas (todas del mismo tamaño y formato: lo asegura ImportarEdificios).</summary>
        static Texture2DArray Juntar(Texture2D[] t)
        {
            var a = new Texture2DArray(t[0].width, t[0].height, t.Length, t[0].format, t[0].mipmapCount, false)
            { wrapMode = TextureWrapMode.Repeat, filterMode = FilterMode.Trilinear, anisoLevel = 4, name = "Edificios" };
            for (int i = 0; i < t.Length; i++)
            {
                if (t[i].width != a.width || t[i].format != a.format) { Debug.LogWarning("[SoE] La textura " + t[i].name + " no casa con las demás."); continue; }
                Graphics.CopyTexture(t[i], 0, a, i);
            }
            return a;
        }
    }
}
