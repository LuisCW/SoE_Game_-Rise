using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>Los huesos que entiende el animador (nombres del esqueleto de los modelos del autor, como el maniquí de Unreal).</summary>
    public enum Hueso
    {
        pelvis, spine_01, spine_02, spine_03, neck_01, head,
        clavicle_l, upperarm_l, lowerarm_l, hand_l,
        clavicle_r, upperarm_r, lowerarm_r, hand_r,
        thigh_l, calf_l, foot_l, ball_l,
        thigh_r, calf_r, foot_r, ball_r,
    }

    // ───────────────────────── datos (Resources/Datos/animaciones.json) ─────────────────────────

    [Serializable] public class HuesoGiro { public string n; public float[] r; }

    /// <summary>
    /// Una pose: giros de huesos en grados, en los ejes de la figura (x = a su derecha, y = arriba, z = hacia delante) y
    /// medidas en alturas de la figura (1 = de los pies a lo alto de la cabeza). Ver el README de la skill.
    /// </summary>
    [Serializable]
    public class PoseDatos
    {
        public HuesoGiro[] h;
        public float[] cadera;   // desplazamiento de la pelvis (y todo lo de encima)
        public float[] pieL, pieR;   // desplazamiento del tobillo (las piernas se resuelven con IK)
        public float[] giro;     // giro de toda la figura sobre los pies (para caer)
        public float[] mover;    // desplazamiento de toda la figura
        public float[] manoL, manoR; // IK de la mano: x, y, z (respecto al cuello, ya animado) y peso
        public float[] codoL, codoR; // hacia dónde sale el codo con la IK (dirección en la figura)
        // 0 = la mano lleva su giro absoluto en la figura (el arma queda donde se dice); 1 = sigue al antebrazo con la muñeca
        // como en reposo (el giro de la mano es un retoque de la muñeca): para la mano que no lleva arma o tira de la cuerda
        public float libreL, libreR;
        // los dedos: [cierre, pulgar, gancho]. cierre 1 = la mano cerrada en su arma (hasta tocarla), 0 = como en el modelo,
        // -1 = abierta del todo; pulgar 1 = rodea el asta; gancho 1 = índice, corazón y anular en gancho (la cuerda del arco)
        public float[] dedosL, dedosR;
        // la mano sigue la recta del antebrazo (muñeca recta) con la línea de los nudillos (del meñique al índice) hacia esa
        // dirección de la figura: [x, y, z, peso]. La de la cuerda del arco: [0, 1, 0] (como al dar la mano). Con IK, el
        // destino de esa mano pasa a ser el gancho de los dedos (donde va la cuerda), no la muñeca
        public float[] nudillosL, nudillosR;
        // giro absoluto de la mano (el de hand_l/hand_r, o el del arma que empuña) sin IK: 0–1
        public float absL, absR;
    }

    [Serializable] public class ClaveDatos { public float t; public PoseDatos pose; }

    [Serializable]
    public class ClipDatos
    {
        public float dur = 1f;
        public float impacto = 0.5f;   // fracción del clip en la que llega el golpe (o sale la flecha)
        public ClaveDatos[] claves;
    }

    [Serializable]
    public class EstiloDatos
    {
        public string id;
        public string[] armas;           // valores de TipoTropa.arma que usan este estilo
        public float brazoL = 1f, brazoR = 1f;   // cuánto balancea cada brazo al andar (0 = lleva algo delante)
        public float[] dedosL, dedosR;   // el agarre de cada mano, siempre (también al caer): [cierre, pulgar, gancho]
        public PoseDatos reposo;         // retoque de la pose de reposo (fuera de combate: cómo lleva el arma al estar y al andar)
        public PoseDatos guardia;        // en combate (se suma a lo demás)
        public ClipDatos ataque, golpeado, morir;
    }

    [Serializable]
    public class MarchaDatos
    {
        public float zancadaMin = 0.5f, zancadaPorVel = 0.45f, zancadaMax = 1.35f;   // largo del ciclo (dos pasos), en alturas
        public float apoyo = 0.6f, apoyoCarrera = 0.42f;   // fracción del ciclo con el pie en el suelo
        public float alzada = 0.05f, alzadaCarrera = 0.1f; // cuánto se levanta el pie
        public float bote = 0.012f, boteCarrera = 0.03f;   // sube y baja la cadera
        public float flexion = 0.012f, flexionCarrera = 0.04f;   // cuánto baja la cadera al andar (rodillas dobladas)
        public float balanceo = 0.012f;                   // lado a lado
        public float giroCadera = 6f, caidaCadera = 3f;   // grados
        public float inclinacion = 3f, inclinacionCarrera = 11f;
        public float brazos = 20f, brazosCarrera = 34f, codo = 10f, codoCarrera = 70f;
        public float velCarrera = 1.0f, velCarreraPlena = 1.7f;   // en alturas por segundo
        public float talon = 24f;                          // grados que se levanta el talón al despegar
    }

    [Serializable]
    public class AnimacionesDatos
    {
        public MarchaDatos marcha = new MarchaDatos();
        public EstiloDatos[] estilos;
    }

    // ───────────────────────── poses ─────────────────────────

    /// <summary>Una pose en números: 3 giros por hueso y 5 vectores (cadera, pies, giro y desplazamiento de la figura).</summary>
    public class Pose
    {
        public const int N = 22;
        public const int Cadera = N * 3, PieL = N * 3 + 3, PieR = N * 3 + 6, Giro = N * 3 + 9, Mover = N * 3 + 12;
        // IK de las manos: destino (premultiplicado por el peso), peso (en x; en y, «libre» premultiplicado) y codo (premultiplicado)
        public const int ManoL = N * 3 + 15, PesoL = N * 3 + 18, CodoL = N * 3 + 21, ManoR = N * 3 + 24, PesoR = N * 3 + 27, CodoR = N * 3 + 30;
        public const int DedosL = N * 3 + 33, DedosR = N * 3 + 36;   // cierre, pulgar y gancho de cada mano
        public const int NudL = N * 3 + 39, NudR = N * 3 + 43;   // dirección de los nudillos (premultiplicada) y peso
        public const int AbsL = N * 3 + 47, AbsR = N * 3 + 48;
        public const int L = N * 3 + 49;
        public readonly float[] v = new float[L];

        public void Limpiar() => Array.Clear(v, 0, L);
        public void Copiar(Pose o) => Array.Copy(o.v, v, L);
        public void Sumar(Pose o, float w) { if (w == 0) return; for (int i = 0; i < L; i++) v[i] += o.v[i] * w; }
        public Vector3 Rot(int h) => new Vector3(v[h * 3], v[h * 3 + 1], v[h * 3 + 2]);
        public Vector3 Vec(int k) => new Vector3(v[k], v[k + 1], v[k + 2]);
        public void Gira(Hueso h, float x, float y, float z) { int i = (int)h * 3; v[i] += x; v[i + 1] += y; v[i + 2] += z; }
        public void Pon(int k, float x, float y, float z) { v[k] += x; v[k + 1] += y; v[k + 2] += z; }

        public static Pose De(PoseDatos d)
        {
            var p = new Pose();
            if (d == null) return p;
            if (d.h != null)
                foreach (var g in d.h)
                {
                    if (g == null || g.r == null || !Enum.TryParse(g.n, true, out Hueso h)) continue;
                    for (int k = 0; k < 3 && k < g.r.Length; k++) p.v[(int)h * 3 + k] = g.r[k];
                }
            void V(float[] a, int k) { if (a != null) for (int i = 0; i < 3 && i < a.Length; i++) p.v[k + i] = a[i]; }
            V(d.cadera, Cadera); V(d.pieL, PieL); V(d.pieR, PieR); V(d.giro, Giro); V(d.mover, Mover);
            V(d.dedosL, DedosL); V(d.dedosR, DedosR);
            void Nud(float[] a, int k)
            {
                if (a == null || a.Length < 3) return;
                float w = a.Length > 3 ? a[3] : 1f;
                for (int i = 0; i < 3; i++) p.v[k + i] = a[i] * w;
                p.v[k + 3] = w;
            }
            Nud(d.nudillosL, NudL); Nud(d.nudillosR, NudR);
            p.v[AbsL] = d.absL; p.v[AbsR] = d.absR;
            void M(float[] a, float[] codo, float libre, int k, int kw, int kc)
            {
                if (a == null || a.Length < 3) return;
                float w = a.Length > 3 ? a[3] : 1f;
                for (int i = 0; i < 3; i++) p.v[k + i] = a[i] * w;
                p.v[kw] = w;
                p.v[kw + 1] = Mathf.Clamp01(libre) * w;
                if (codo != null) for (int i = 0; i < 3 && i < codo.Length; i++) p.v[kc + i] = codo[i] * w;
            }
            M(d.manoL, d.codoL, d.libreL, ManoL, PesoL, CodoL); M(d.manoR, d.codoR, d.libreR, ManoR, PesoR, CodoR);
            return p;
        }
    }

    /// <summary>Un clip de claves, interpolado con curvas suaves (Catmull-Rom con tiempos desiguales).</summary>
    public class Clip
    {
        public float dur, impacto;
        readonly float[] t;
        readonly Pose[] p;

        public Clip(ClipDatos d)
        {
            dur = Mathf.Max(0.05f, d.dur); impacto = Mathf.Clamp01(d.impacto);
            var cl = d.claves ?? new ClaveDatos[0];
            Array.Sort(cl, (a, b) => a.t.CompareTo(b.t));
            t = new float[cl.Length]; p = new Pose[cl.Length];
            for (int i = 0; i < cl.Length; i++) { t[i] = Mathf.Clamp01(cl[i].t); p[i] = Pose.De(cl[i].pose); }
        }

        /// <summary>Escribe en <paramref name="o"/> la pose en la fracción <paramref name="u"/> (0–1) del clip.</summary>
        public void Evaluar(float u, Pose o)
        {
            o.Limpiar();
            int n = t.Length;
            if (n == 0) return;
            if (n == 1 || u <= t[0]) { o.Copiar(p[0]); return; }
            if (u >= t[n - 1]) { o.Copiar(p[n - 1]); return; }
            int k = 0;
            while (k < n - 2 && u > t[k + 1]) k++;
            int a = Mathf.Max(0, k - 1), b = k, c = k + 1, d = Mathf.Min(n - 1, k + 2);
            float t0 = t[a], t1 = t[b], t2 = t[c], t3 = t[d];
            float h = Mathf.Max(1e-4f, t2 - t1), s = (u - t1) / h;
            float s2 = s * s, s3 = s2 * s;
            float h00 = 2 * s3 - 3 * s2 + 1, h10 = s3 - 2 * s2 + s, h01 = -2 * s3 + 3 * s2, h11 = s3 - s2;
            var va = p[a].v; var vb = p[b].v; var vc = p[c].v; var vd = p[d].v;
            float da = Mathf.Max(1e-4f, t2 - t0), dd = Mathf.Max(1e-4f, t3 - t1);
            for (int i = 0; i < Pose.L; i++)
            {
                // tangentes de Catmull-Rom; en los extremos, cero (el clip arranca y acaba quieto)
                float m1 = a == b ? 0 : (vc[i] - va[i]) / da * h;
                float m2 = d == c ? 0 : (vd[i] - vb[i]) / dd * h;
                o.v[i] = h00 * vb[i] + h10 * m1 + h01 * vc[i] + h11 * m2;
            }
        }
    }

    /// <summary>Las animaciones cargadas: Resources/Datos/animaciones.json, o «Animaciones.json» junto al .exe (se relee al cambiar).</summary>
    public static class Animaciones
    {
        public class Estilo
        {
            public EstiloDatos d;
            public Pose reposo, guardia;
            public Clip ataque, golpeado, morir;
        }

        static AnimacionesDatos datos;
        static Dictionary<string, Estilo> porArma, porId;
        static Estilo defecto;
        static DateTime fecha;
        static float revisado;
        public static int Version { get; private set; }

        static string RutaExterna => Path.Combine(Application.dataPath, "..", "Animaciones.json");

        public static MarchaDatos Marcha { get { Revisar(); return datos.marcha ?? (datos.marcha = new MarchaDatos()); } }

        public static Estilo De(TipoTropa t, string estilo = null)
        {
            Revisar();
            if (!string.IsNullOrEmpty(estilo) && porId.TryGetValue(estilo, out var e)) return e;
            // un héroe con escudo, primero el estilo que lo lleva («espada+escudo»: Adrian y su scutum); si no hay, el del arma
            // sola. Solo héroes: a ellos AsentarEscudo les pone asa y el giro absoluto de la mano es el del escudo; las tropas
            // llevan el escudo de otra manera y siguen con el estilo del arma.
            if (t != null && t.heroe && t.escudo && !string.IsNullOrEmpty(t.arma) && porArma.TryGetValue(t.arma + "+escudo", out e)) return e;
            if (t != null && !string.IsNullOrEmpty(t.arma) && porArma.TryGetValue(t.arma, out e)) return e;
            return defecto;
        }

        static bool Hay(ClipDatos c) => c != null && c.claves != null && c.claves.Length > 0;

        static void Revisar()
        {
            if (datos != null && Time.realtimeSinceStartup - revisado < 1f) return;
            revisado = Time.realtimeSinceStartup;
            string texto = null;
            try
            {
                if (File.Exists(RutaExterna))
                {
                    var f = File.GetLastWriteTimeUtc(RutaExterna);
                    if (datos != null && f == fecha) return;
                    fecha = f;
                    texto = File.ReadAllText(RutaExterna);
                }
            }
            catch (Exception e) { Debug.LogWarning("[SoE] Animaciones.json: " + e.Message); }
            if (texto == null && datos != null) return;
            if (texto == null) texto = Resources.Load<TextAsset>("Datos/animaciones")?.text;
            AnimacionesDatos nuevo = null;
            try { nuevo = string.IsNullOrEmpty(texto) ? null : JsonUtility.FromJson<AnimacionesDatos>(texto); }
            catch (Exception e) { Debug.LogWarning("[SoE] animaciones.json no se puede leer: " + e.Message); }
            if (nuevo == null) { if (datos != null) return; nuevo = new AnimacionesDatos(); }
            datos = nuevo;
            porArma = new Dictionary<string, Estilo>(); porId = new Dictionary<string, Estilo>();
            defecto = null;
            foreach (var d in datos.estilos ?? new EstiloDatos[0])
            {
                var e = new Estilo
                {
                    d = d, reposo = Pose.De(d.reposo), guardia = Pose.De(d.guardia),
                    // (JsonUtility nunca deja un campo de clase a null: un clip sin claves es «no definido» y se hereda del básico)
                    ataque = Hay(d.ataque) ? new Clip(d.ataque) : null,
                    golpeado = Hay(d.golpeado) ? new Clip(d.golpeado) : null,
                    morir = Hay(d.morir) ? new Clip(d.morir) : null,
                };
                if (!string.IsNullOrEmpty(d.id)) porId[d.id] = e;
                if (d.armas != null) foreach (var a in d.armas) porArma[a] = e;
                if (d.id == "basico") defecto = e;
            }
            if (defecto == null) defecto = new Estilo { d = new EstiloDatos { id = "basico" }, reposo = new Pose(), guardia = new Pose() };
            foreach (var e in porId.Values)
            {
                // lo que un estilo no define, del básico
                if (e.ataque == null) e.ataque = defecto.ataque;
                if (e.golpeado == null) e.golpeado = defecto.golpeado;
                if (e.morir == null) e.morir = defecto.morir;
            }
            Version++;
            if (Version > 1) Debug.Log("[SoE] animaciones recargadas");
        }
    }

    // ───────────────────────── el animador ─────────────────────────

    /// <summary>
    /// Anima una figura con huesos sin clips de Unity: cada fotograma compone una pose (reposo que respira, marcha según lo
    /// que se ha movido de verdad, guardia en combate, el clip de ataque sincronizado con el golpe del juego, el de recibir un
    /// golpe y el de caer) y la aplica a los huesos. Las piernas se resuelven con IK de dos huesos para que los pies pisen
    /// el suelo y no patinen. Va en el contenedor «Modelo» de la figura (mira a +z, los pies en el origen, mide 1).
    /// Sirve para cualquier esqueleto con los nombres de <see cref="Hueso"/> (o los de Mixamo y Rigify, ver Normalizar);
    /// los huesos que falten se saltan.
    /// </summary>
    public class Animador : MonoBehaviour
    {
        class B
        {
            public Transform t;
            public Quaternion restLocal, restModel;
            public Vector3 restLocalPos, restModelPos;
        }

        readonly B[] huesos = new B[Pose.N];
        TipoTropa tipo;
        string estiloForzado;
        Animaciones.Estilo estilo;
        int version = -1;

        // estado
        Vector3 ultimaPos;
        bool primera = true;
        float vel, fase, wMarcha, wCombate, tiempo, semilla;
        float combateHasta = -1;
        float tAtaque = -1, escalaAtaque = 1, tGolpeado = -1, fuerzaGolpeado, tMorir = -1;
        Action alMorir;
        float muertoDesde = -1;
        readonly Pose pose = new Pose(), tmp = new Pose();
        bool piernasIK;
        float largoPierna = 0.45f;
        Vector3 rodillaL, rodillaR;   // hacia dónde se doblan las rodillas (en la figura)

        /// <summary>Si la figura tiene los huesos mínimos para animarse (pelvis y muslos), le pone un animador.</summary>
        public static Animador Poner(Transform modelo, TipoTropa t, string estilo = null)
        {
            var mapa = Mapear(modelo);
            if (mapa[(int)Hueso.pelvis] == null) return null;
            var a = modelo.gameObject.AddComponent<Animador>();
            a.Iniciar(mapa, t, estilo);
            return a;
        }

        static readonly Dictionary<string, Hueso> alias = new Dictionary<string, Hueso>(StringComparer.Ordinal)
        {
            // Mixamo
            {"Hips", Hueso.pelvis}, {"Spine", Hueso.spine_01}, {"Spine1", Hueso.spine_02}, {"Spine2", Hueso.spine_03}, {"Neck", Hueso.neck_01}, {"Head", Hueso.head},
            {"LeftShoulder", Hueso.clavicle_l}, {"LeftArm", Hueso.upperarm_l}, {"LeftForeArm", Hueso.lowerarm_l}, {"LeftHand", Hueso.hand_l},
            {"RightShoulder", Hueso.clavicle_r}, {"RightArm", Hueso.upperarm_r}, {"RightForeArm", Hueso.lowerarm_r}, {"RightHand", Hueso.hand_r},
            {"LeftUpLeg", Hueso.thigh_l}, {"LeftLeg", Hueso.calf_l}, {"LeftFoot", Hueso.foot_l}, {"LeftToeBase", Hueso.ball_l},
            {"RightUpLeg", Hueso.thigh_r}, {"RightLeg", Hueso.calf_r}, {"RightFoot", Hueso.foot_r}, {"RightToeBase", Hueso.ball_r},
            // Rigify (huesos DEF-)
            {"spine", Hueso.pelvis}, {"spine.001", Hueso.spine_01}, {"spine.002", Hueso.spine_02}, {"spine.003", Hueso.spine_03}, {"spine.004", Hueso.neck_01}, {"spine.006", Hueso.head},
            {"shoulder.L", Hueso.clavicle_l}, {"upper_arm.L", Hueso.upperarm_l}, {"forearm.L", Hueso.lowerarm_l}, {"hand.L", Hueso.hand_l},
            {"shoulder.R", Hueso.clavicle_r}, {"upper_arm.R", Hueso.upperarm_r}, {"forearm.R", Hueso.lowerarm_r}, {"hand.R", Hueso.hand_r},
            {"thigh.L", Hueso.thigh_l}, {"shin.L", Hueso.calf_l}, {"foot.L", Hueso.foot_l}, {"toe.L", Hueso.ball_l},
            {"thigh.R", Hueso.thigh_r}, {"shin.R", Hueso.calf_r}, {"foot.R", Hueso.foot_r}, {"toe.R", Hueso.ball_r},
        };

        /// <summary>El nombre de un hueso en los nombres del animador (quita «mixamorig:», «DEF-»…), o null.</summary>
        public static Hueso? Normalizar(string nombre)
        {
            string n = nombre;
            int dos = n.LastIndexOf(':'); if (dos >= 0) n = n.Substring(dos + 1);
            if (n.StartsWith("DEF-")) n = n.Substring(4);
            if (Enum.TryParse(n, false, out Hueso h) && Enum.IsDefined(typeof(Hueso), h) && h.ToString() == n) return h;
            if (alias.TryGetValue(n, out h)) return h;
            return null;
        }

        static Transform[] Mapear(Transform raiz)
        {
            var m = new Transform[Pose.N];
            foreach (var x in raiz.GetComponentsInChildren<Transform>(true))
            {
                var h = Normalizar(x.name);
                if (h.HasValue && m[(int)h.Value] == null) m[(int)h.Value] = x;
            }
            return m;
        }

        void Iniciar(Transform[] mapa, TipoTropa t, string est)
        {
            tipo = t; estiloForzado = est;
            semilla = UnityEngine.Random.value * 100f;
            for (int i = 0; i < Pose.N; i++)
            {
                var x = mapa[i];
                if (x == null) continue;
                huesos[i] = new B
                {
                    t = x, restLocal = x.localRotation, restLocalPos = x.localPosition,
                    restModel = Quaternion.Inverse(transform.rotation) * x.rotation,
                    restModelPos = transform.InverseTransformPoint(x.position),
                };
            }
            piernasIK = Tiene(Hueso.thigh_l) && Tiene(Hueso.calf_l) && Tiene(Hueso.foot_l) && Tiene(Hueso.thigh_r) && Tiene(Hueso.calf_r) && Tiene(Hueso.foot_r);
            if (piernasIK)
            {
                largoPierna = (P(Hueso.calf_l) - P(Hueso.thigh_l)).magnitude + (P(Hueso.foot_l) - P(Hueso.calf_l)).magnitude;
                rodillaL = Rodilla(Hueso.thigh_l, Hueso.calf_l, Hueso.foot_l);
                rodillaR = Rodilla(Hueso.thigh_r, Hueso.calf_r, Hueso.foot_r);
            }
            ultimaPos = transform.position;
            IniciarDedos();
        }

        /// <summary>Para las pruebas: cada hueso, dónde está (en la figura) y cuánto ha girado respecto al reposo.</summary>
        public string Diagnostico()
        {
            var sb = new System.Text.StringBuilder();
            var piel = new HashSet<Transform>();
            foreach (var smr in GetComponentsInChildren<SkinnedMeshRenderer>(true)) foreach (var b in smr.bones) if (b != null) piel.Add(b);
            for (int i = 0; i < Pose.N; i++)
            {
                var b = huesos[i];
                if (b == null) { sb.Append(((Hueso)i) + " FALTA\n"); continue; }
                var ahora = Quaternion.Inverse(transform.rotation) * b.t.rotation;
                sb.Append(string.Format("{0} piel={1} reposo={2} ahora={3} giro={4:0.0} pose={5} escala={6}\n", (Hueso)i, piel.Contains(b.t),
                    b.restModelPos.ToString("0.000"), transform.InverseTransformPoint(b.t.position).ToString("0.000"),
                    Quaternion.Angle(ahora, b.restModel), pose.Rot(i).ToString("0"), b.t.lossyScale.ToString("0.000")));
            }
            return sb.ToString();
        }

        bool Tiene(Hueso h) => huesos[(int)h] != null;
        Vector3 P(Hueso h) => huesos[(int)h].restModelPos;

        Vector3 Rodilla(Hueso a, Hueso b, Hueso c)
        {
            // la rodilla se dobla hacia delante: la dirección de la rodilla respecto a la recta cadera-tobillo, con algo de «delante»
            Vector3 pa = P(a), pb = P(b), pc = P(c);
            Vector3 eje = (pc - pa).normalized;
            Vector3 r = (pb - pa) - Vector3.Dot(pb - pa, eje) * eje;
            // la del reposo (así en reposo la pierna no se tuerce); si la pierna está recta, hacia delante
            if (r.sqrMagnitude <= 1e-6f) return Vector3.forward;
            // una rodilla nunca se dobla hacia atrás: si en el reposo del modelo queda por detrás de la recta (la pierna
            // trasera de una zancada, una rodilla «bloqueada», como la izquierda de Adrian), la IK la doblaba al revés y la
            // pierna parecía dislocada al andar. Del reposo solo se toma hacia qué lado se abre, nunca hacia atrás
            r.Normalize();
            r.z = Mathf.Max(r.z, 0f);
            return (r + Vector3.forward * 1.2f).normalized;
        }

        // ───────── lo que llama el juego ─────────

        /// <summary>El combate sigue: quedan <paramref name="paraGolpe"/> segundos para el próximo golpe (la recarga).</summary>
        public void Combate(float paraGolpe, float cadencia)
        {
            if (tMorir >= 0) return;
            AlCombate?.Invoke(paraGolpe, cadencia);
            combateHasta = Time.time + 1.2f;
            var e = Estilo();
            if (e.ataque == null || tAtaque >= 0) return;
            escalaAtaque = Mathf.Min(1f, cadencia * 0.95f / e.ataque.dur);
            float hasta = e.ataque.impacto * e.ataque.dur * escalaAtaque;   // segundos del principio al golpe
            if (paraGolpe > 0 && paraGolpe <= hasta) tAtaque = hasta - paraGolpe;
        }

        /// <summary>Acaba de golpear (o disparar): el clip llega a su impacto ahora.</summary>
        public void Golpe(float cadencia)
        {
            if (tMorir >= 0) return;
            AlGolpe?.Invoke(cadencia);
            combateHasta = Time.time + 1.6f;
            var e = Estilo();
            if (e.ataque == null) return;
            float hasta;
            if (tAtaque < 0)
            {
                // primer golpe sin preparación: empieza casi en el impacto
                escalaAtaque = Mathf.Min(1f, cadencia * 0.95f / e.ataque.dur);
                hasta = e.ataque.impacto * e.ataque.dur * escalaAtaque;
                tAtaque = Mathf.Max(0, hasta - Mathf.Min(0.12f, hasta));
            }
            else
            {
                hasta = e.ataque.impacto * e.ataque.dur * escalaAtaque;
                if (tAtaque < hasta) tAtaque = Mathf.Max(tAtaque, hasta - 0.04f);
            }
        }

        /// <summary>Recibe un golpe de <paramref name="fuerza"/> (fracción de la vida, 0–1).</summary>
        public void Herido(float fuerza)
        {
            if (tMorir >= 0 || (tGolpeado >= 0 && tGolpeado < 0.25f)) return;
            if (Estilo().golpeado == null) return;
            tGolpeado = 0; fuerzaGolpeado = Mathf.Clamp(0.45f + fuerza * 4f, 0.45f, 1f);
        }

        /// <summary>Cae; cuando acaba (y se ha hundido en el suelo) llama a <paramref name="fin"/>.</summary>
        public void Morir(Action fin)
        {
            if (tMorir >= 0) return;
            tMorir = 0; alMorir = fin; tAtaque = -1;
        }

        public bool Muriendo => tMorir >= 0;

        Animaciones.Estilo Estilo()
        {
            if (estilo == null || version != Animaciones.Version)
            {
                estilo = Animaciones.De(tipo, estiloForzado);
                version = Animaciones.Version;
            }
            return estilo;
        }

        // ───────── cada fotograma ─────────

        /// <summary>Para las pruebas: pone el reloj del animador en un instante dado (sin moverse).</summary>
        public void Muestra(string que, float u, float velocidad = 0)
        {
            var e = Estilo();
            tAtaque = tGolpeado = tMorir = -1; muertoDesde = -1;
            vel = velocidad; wMarcha = velocidad > 0.05f && !Montado ? 1 : 0; wCombate = 0; tiempo = u * 7.3f;
            fase = 0;
            switch (que)
            {
                case "marcha": fase = u; break;
                case "guardia": wCombate = 1; break;
                case "ataque": wCombate = 1; escalaAtaque = 1; tAtaque = u * (e.ataque?.dur ?? 1); break;
                case "golpeado": wCombate = 1; tGolpeado = u * (e.golpeado?.dur ?? 1); fuerzaGolpeado = 1; break;
                case "morir": tMorir = u * (e.morir?.dur ?? 1); break;
            }
            Componer(0);
            Aplicar();
        }

        public bool Congelado;   // las pruebas fijan la pose con Muestra
        /// <summary>
        /// Va montado (un jinete en su caballo, los de la torre del elefante): no anda aunque se mueva (lo lleva la montura),
        /// las piernas se quedan como están en el reposo del modelo (sentado, o de pie en la torre) y la cadera no se desplaza:
        /// solo se mueve de cintura para arriba. Al caer, sí: se va de lado y cae.
        /// </summary>
        public bool Montado;
        /// <summary>Avisos para quien va con él (la montura y los demás de la torre del elefante golpean a la vez).</summary>
        public event Action<float, float> AlCombate;
        public event Action<float> AlGolpe;

        void LateUpdate()
        {
            if (Congelado) return;
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            tiempo += dt;
            // la velocidad de verdad (lo que se ha movido la figura), en alturas de la figura por segundo
            Vector3 d = transform.position - ultimaPos; d.y = 0;
            ultimaPos = transform.position;
            float escala = Mathf.Max(1e-4f, transform.lossyScale.y);
            float vi = primera ? 0 : d.magnitude / dt / escala;
            primera = false;
            if (vi > 8f) vi = 0;   // un salto (la colocaron de golpe)
            if (tMorir >= 0 || Montado) vi = 0;
            vel = Mathf.Lerp(vel, vi, 1f - Mathf.Exp(-8f * dt));
            var m = Animaciones.Marcha;
            float objetivoMarcha = Mathf.InverseLerp(0.04f, 0.16f, vel);
            wMarcha = Mathf.MoveTowards(wMarcha, objetivoMarcha, dt * 4f);
            if (vel > 0.01f)
            {
                float zancada = Mathf.Clamp(m.zancadaMin + m.zancadaPorVel * vel, m.zancadaMin, m.zancadaMax);
                fase = Mathf.Repeat(fase + vel * dt / zancada, 1f);
            }
            // al caer suelta la guardia (si no, las manos se quedaban clavadas delante del cuello mientras se desploma)
            wCombate = Mathf.MoveTowards(wCombate, Time.time < combateHasta && tMorir < 0 ? 1f : 0f, dt * 3f);

            var e = Estilo();
            if (tAtaque >= 0)
            {
                tAtaque += dt;   // segundos reales; el clip dura dur·escala (se acelera si la cadencia es más corta)
                if (e.ataque == null || tAtaque >= e.ataque.dur * escalaAtaque) tAtaque = -1;
            }
            if (tGolpeado >= 0) { tGolpeado += dt; if (e.golpeado == null || tGolpeado >= e.golpeado.dur) tGolpeado = -1; }
            if (tMorir >= 0)
            {
                tMorir += dt;
                float durM = e.morir?.dur ?? 1f;
                if (tMorir >= durM && muertoDesde < 0) muertoDesde = Time.time;
                if (muertoDesde >= 0)
                {
                    tMorir = durM;
                    // un momento en el suelo y se hunde
                    float s = Time.time - muertoDesde - 1.2f;
                    if (s > 0) transform.localPosition = new Vector3(0, -s * 0.25f, 0);
                    if (s > 1.4f) { var f = alMorir; alMorir = null; f?.Invoke(); enabled = false; return; }
                }
            }
            Componer(dt);
            Aplicar();
        }

        void Componer(float dt)
        {
            var e = Estilo();
            var m = Animaciones.Marcha;
            pose.Limpiar();
            // el retoque del reposo (cómo lleva el arma fuera de combate) deja paso a la guardia
            pose.Sumar(e.reposo, 1f - wCombate);
            // las manos: el agarre de cada una (siempre, también al caer); lo demás se suma encima
            Base(e.d.dedosL, Pose.DedosL); Base(e.d.dedosR, Pose.DedosR);
            float libreL = Libre(e.d.dedosL), libreR = Libre(e.d.dedosR);

            // reposo: respira, carga el peso de un pie a otro, mira alrededor
            float wR = 1f - wMarcha;
            if (wR > 0)
            {
                float b = Mathf.Sin(tiempo * 2f * Mathf.PI / 3.6f + semilla);
                float c = Mathf.Sin(tiempo * 2f * Mathf.PI / 7.3f + semilla * 0.7f) * (1f - 0.6f * wCombate);
                float mira = (Mathf.PerlinNoise(semilla, tiempo * 0.12f) - 0.5f) * 2f * (1f - 0.7f * wCombate);
                float cabeceo = (Mathf.PerlinNoise(semilla + 3f, tiempo * 0.1f) - 0.5f) * 2f;
                pose.Gira(Hueso.spine_02, -0.8f * b * wR, 0, 0);
                pose.Gira(Hueso.spine_03, -1.2f * b * wR, 0, 0);
                pose.Gira(Hueso.clavicle_l, 0, 0, -1.2f * b * wR);
                pose.Gira(Hueso.clavicle_r, 0, 0, 1.2f * b * wR);
                pose.Pon(Pose.Cadera, 0.009f * c * wR, -0.002f * Mathf.Abs(c) * wR, 0);
                pose.Gira(Hueso.pelvis, 0, 0, -1.6f * c * wR);
                pose.Gira(Hueso.spine_01, 0, 0, 1.1f * c * wR);
                pose.Gira(Hueso.spine_03, 0, 0, 0.6f * c * wR);
                pose.Gira(Hueso.neck_01, 2f * cabeceo * wR, 7f * mira * wR, 0);
                pose.Gira(Hueso.head, 2f * cabeceo * wR, 9f * mira * wR, 0);
                pose.Gira(Hueso.upperarm_l, 1.5f * b * wR, 0, 0);
                pose.Gira(Hueso.upperarm_r, 1.5f * b * wR, 0, 0);

                // la postura (fija, distinta en cada uno): nadie está de pie tieso y simétrico. El peso en una pierna (la cadera
                // se va hacia ella y baja del otro lado), la otra suelta, con la rodilla floja y el pie algo adelantado y abierto;
                // el tronco compensa, los hombros caen, los codos se doblan un poco y la cabeza se ladea. Se va con la guardia.
                float wP = wR * (1f - wCombate) * (Montado ? 0f : 1f);
                if (wP > 0)
                {
                    float lado = Mathf.Repeat(semilla, 2f) < 1f ? 1f : -1f;          // a qué pierna carga (+1: la derecha)
                    float k = 0.65f + 0.35f * Mathf.Repeat(semilla * 7.31f, 1f);       // cuánto
                    pose.Pon(Pose.Cadera, 0.016f * lado * k * wP, -0.007f * k * wP, 0);
                    pose.Gira(Hueso.pelvis, 0, 3f * lado * k * wP, 4.5f * lado * k * wP);
                    pose.Gira(Hueso.spine_01, 0, -1.5f * lado * k * wP, -2.5f * lado * k * wP);
                    pose.Gira(Hueso.spine_03, 1.5f * wP, -1.5f * lado * k * wP, -1.8f * lado * k * wP);
                    pose.Gira(Hueso.head, 0, 0, 2.5f * lado * k * wP);
                    // el pie de la pierna suelta: adelantado y abierto
                    pose.Pon(lado > 0 ? Pose.PieL : Pose.PieR, -0.012f * lado * k * wP, 0, 0.035f * k * wP);
                    // hombros caídos y codos sueltos (en las manos libres, los brazos además se acercan al cuerpo)
                    pose.Gira(Hueso.clavicle_l, 0, 0, 2.5f * wP);
                    pose.Gira(Hueso.clavicle_r, 0, 0, -2.5f * wP);
                    pose.Gira(Hueso.upperarm_l, -2f * wP, 0, 3.5f * libreL * wP);
                    pose.Gira(Hueso.upperarm_r, -2f * wP, 0, -3.5f * libreR * wP);
                    pose.Gira(Hueso.lowerarm_l, -9f * libreL * wP, 0, 0);
                    pose.Gira(Hueso.lowerarm_r, -9f * libreR * wP, 0, 0);
                }
                // los dedos de una mano libre tampoco están quietos del todo
                float dd = Mathf.Sin(tiempo * 2f * Mathf.PI / 4.7f + semilla * 1.3f);
                pose.v[Pose.DedosL] += 0.06f * dd * wR * libreL;
                pose.v[Pose.DedosR] -= 0.06f * dd * wR * libreR;
            }

            // marcha
            if (wMarcha > 0) Marchar(e, m, wMarcha);

            // guardia
            if (wCombate > 0) pose.Sumar(e.guardia, wCombate * (1f - 0.5f * wMarcha));

            // ataque, golpe recibido, caída (se suman a todo lo anterior)
            if (tAtaque >= 0 && e.ataque != null)
            {
                float u = tAtaque / (e.ataque.dur * escalaAtaque);
                e.ataque.Evaluar(u, tmp);
                float w = Mathf.Clamp01(Mathf.Min(u / 0.06f, (1f - u) / 0.08f) + 0.0f);
                pose.Sumar(tmp, Mathf.Clamp01(w * 1.5f));
            }
            if (tGolpeado >= 0 && e.golpeado != null)
            {
                float ug = tGolpeado / e.golpeado.dur;
                e.golpeado.Evaluar(ug, tmp);
                pose.Sumar(tmp, fuerzaGolpeado);
                // del susto, las manos libres se abren y las que llevan algo aprietan
                float env = Mathf.Sin(Mathf.PI * Mathf.Clamp01(ug * 1.4f)) * fuerzaGolpeado;
                pose.v[Pose.DedosL] += env * (-0.55f * libreL + 0.08f * (1f - libreL)); pose.v[Pose.DedosL + 1] -= env * 0.3f * libreL;
                pose.v[Pose.DedosR] += env * (-0.55f * libreR + 0.08f * (1f - libreR)); pose.v[Pose.DedosR + 1] -= env * 0.3f * libreR;
            }
            if (tMorir >= 0 && e.morir != null)
            {
                float um = Mathf.Clamp01(tMorir / e.morir.dur);
                e.morir.Evaluar(um, tmp);
                pose.Sumar(tmp, 1);
                // al caer, las manos libres se abren por reflejo y luego quedan flojas (medio cerradas); las del arma se aflojan
                float reflejo = Mathf.Sin(Mathf.PI * Mathf.Clamp01((um - 0.05f) / 0.4f));
                float flojo = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.45f, 0.9f, um));
                pose.v[Pose.DedosL] += libreL * (-0.55f * reflejo + 0.25f * flojo) - (1f - libreL) * 0.3f * flojo;
                pose.v[Pose.DedosR] += libreR * (-0.55f * reflejo + 0.25f * flojo) - (1f - libreR) * 0.3f * flojo;
                pose.v[Pose.DedosL + 1] -= libreL * 0.3f * reflejo + (1f - libreL) * 0.3f * flojo;
                pose.v[Pose.DedosR + 1] -= libreR * 0.3f * reflejo + (1f - libreR) * 0.3f * flojo;
            }
        }

        void Base(float[] a, int k) { if (a != null) for (int i = 0; i < 3 && i < a.Length; i++) pose.v[k + i] += a[i]; }
        /// <summary>1 si la mano no lleva nada (su cierre de base es 0), 0 si va cerrada en un arma.</summary>
        static float Libre(float[] a) => 1f - Mathf.Clamp01(a != null && a.Length > 0 ? a[0] : 0f);

        void Marchar(Animaciones.Estilo e, MarchaDatos m, float w)
        {
            float k = Mathf.InverseLerp(m.velCarrera, m.velCarreraPlena, vel);        // 0 = andar, 1 = correr
            float zancada = Mathf.Clamp(m.zancadaMin + m.zancadaPorVel * vel, m.zancadaMin, m.zancadaMax);
            float apoyo = Mathf.Lerp(m.apoyo, m.apoyoCarrera, k);
            float alzada = Mathf.Lerp(m.alzada, m.alzadaCarrera, k) * Mathf.Clamp01(0.5f + vel);
            float dos = 2f * Mathf.PI * fase;
            float combate = 1f - 0.7f * wCombate;

            // pies (el tobillo; las piernas se doblan solas con la IK)
            Pie(Pose.PieL, Hueso.foot_l, fase, zancada, apoyo, alzada, k, m, w);
            Pie(Pose.PieR, Hueso.foot_r, Mathf.Repeat(fase + 0.5f, 1f), zancada, apoyo, alzada, k, m, w);

            // cadera: baja en los apoyos dobles y sube a mitad del paso; se balancea sobre el pie que apoya
            float bote = Mathf.Lerp(m.bote, m.boteCarrera, k);
            float flex = Mathf.Lerp(m.flexion, m.flexionCarrera, k);
            // al andar, lo más bajo es el apoyo doble (fase 0 y 0,5); al correr no lo hay: lo más bajo es la mitad del apoyo y lo
            // más alto, el vuelo entre un pie y otro
            float dosBote = dos - 2f * Mathf.PI * (k * apoyo * 0.5f);
            pose.Pon(Pose.Cadera, -m.balanceo * Mathf.Sin(dos) * (1f - 0.5f * k) * w, (-flex - bote * Mathf.Cos(2f * dosBote)) * w, 0);
            float giroC = m.giroCadera * Mathf.Cos(dos) * w;
            pose.Gira(Hueso.pelvis, 0, giroC, -m.caidaCadera * Mathf.Sin(dos) * w);
            // el tronco gira al revés que la cadera y se inclina hacia delante (más al correr)
            float incl = Mathf.Lerp(m.inclinacion, m.inclinacionCarrera, k) * w;
            pose.Gira(Hueso.spine_01, incl * 0.4f, -giroC * 0.6f, m.caidaCadera * 0.6f * Mathf.Sin(dos) * w);
            pose.Gira(Hueso.spine_02, incl * 0.3f, -giroC * 0.5f, 0);
            pose.Gira(Hueso.spine_03, incl * 0.3f - 1.5f * bote / 0.012f * Mathf.Cos(2f * dos) * 0.3f * w, -giroC * 0.5f, 0);
            pose.Gira(Hueso.neck_01, -incl * 0.4f, giroC * 0.3f, 0);
            pose.Gira(Hueso.head, -incl * 0.4f, giroC * 0.3f, 0);
            // brazos: al revés que las piernas; el codo se dobla más cuando el brazo va delante
            float br = Mathf.Lerp(m.brazos, m.brazosCarrera, k) * w * combate;
            float codo = Mathf.Lerp(m.codo, m.codoCarrera, k) * w;
            float sL = Mathf.Cos(dos), sR = -Mathf.Cos(dos);            // + = el brazo va atrás
            float bL = e.d.brazoL, bR = e.d.brazoR;
            pose.Gira(Hueso.upperarm_l, br * sL * bL, 0, -2f * w);
            pose.Gira(Hueso.upperarm_r, br * sR * bR, 0, 2f * w);
            pose.Gira(Hueso.lowerarm_l, -(codo + 0.6f * br * Mathf.Max(0, -sL)) * bL, 0, 0);
            pose.Gira(Hueso.lowerarm_r, -(codo + 0.6f * br * Mathf.Max(0, -sR)) * bR, 0, 0);
            // las manos libres: al andar se sueltan y la muñeca se queda algo atrás en el balanceo (no va rígida); al correr se
            // cierran a medio puño, como las de un corredor
            float lL = Libre(e.d.dedosL), lR = Libre(e.d.dedosR);
            float cierre = (0.1f + 0.4f * k) * w, onda = 0.08f * w * Mathf.Sin(dos + 0.6f);
            pose.v[Pose.DedosL] += (cierre + onda) * lL; pose.v[Pose.DedosL + 1] += 0.35f * k * w * lL;
            pose.v[Pose.DedosR] += (cierre - onda) * lR; pose.v[Pose.DedosR + 1] += 0.35f * k * w * lR;
            pose.Gira(Hueso.hand_l, 0.3f * br * bL * Mathf.Sin(dos) * lL, 0, 0);
            pose.Gira(Hueso.hand_r, -0.3f * br * bR * Mathf.Sin(dos) * lR, 0, 0);
        }

        void Pie(int k, Hueso pie, float f, float zancada, float apoyo, float alzada, float carrera, MarchaDatos m, float w)
        {
            float z, y = 0, inclinaPie;
            // lo que el pie recorre bajo el cuerpo mientras pisa = lo que avanza la figura en ese tiempo (fracción de apoyo del
            // ciclo); si recorriera el ciclo entero iría más rápido que el suelo (patina) y abriría las piernas en tijera al correr
            float recorrido = zancada * apoyo;
            if (f < apoyo)
            {
                // en el suelo: va de delante a atrás a la velocidad de la figura; al final se levanta el talón
                float u = f / apoyo;
                z = recorrido * 0.5f * (1f - 2f * u);
                float talon = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0.62f, 1f, u));
                inclinaPie = m.talon * talon;
                y = talon * 0.04f;
            }
            else
            {
                // en el aire: vuelve adelante describiendo un arco, con la punta hacia arriba antes de apoyar
                float u = (f - apoyo) / (1f - apoyo);
                float s = u * u * (3f - 2f * u);
                z = recorrido * (-0.5f + s);
                // al correr el talón sube detrás nada más despegar (la pierna se recoge) y la rodilla pasa por delante
                y = alzada * Mathf.Sin(Mathf.PI * Mathf.Pow(u, Mathf.Lerp(0.8f, 0.45f, carrera))) + 0.04f * (1f - Mathf.Clamp01(u * 4f));
                inclinaPie = u < 0.45f ? Mathf.Lerp(m.talon, -14f, u / 0.45f) : Mathf.Lerp(-14f, -4f, (u - 0.45f) / 0.55f);
            }
            pose.Pon(k, 0, y * w, z * w);
            pose.Gira(pie, inclinaPie * w, 0, 0);
            if (pie == Hueso.foot_l) pose.Gira(Hueso.ball_l, -Mathf.Max(0, inclinaPie) * 0.6f * w, 0, 0);
            else pose.Gira(Hueso.ball_r, -Mathf.Max(0, inclinaPie) * 0.6f * w, 0, 0);
        }

        // ───────── aplicar la pose a los huesos ─────────

        void Aplicar()
        {
            if (!agarreHecho) PrepararAgarre();
            var raizRot = Quaternion.Euler(pose.Vec(Pose.Giro));
            bool quieto = Montado && tMorir < 0;   // montado: ni la figura ni la cadera se desplazan (hasta que cae)
            if (muertoDesde < 0) transform.localPosition = quieto ? Vector3.zero : pose.Vec(Pose.Mover);
            transform.localRotation = raizRot;

            for (int i = 0; i < Pose.N; i++)
            {
                var b = huesos[i];
                if (b == null) continue;
                var q = Quaternion.Euler(pose.Rot(i));
                // giro en los ejes de la figura, alrededor de la articulación: conjugado por la orientación de reposo del hueso
                b.t.localRotation = b.restLocal * (Quaternion.Inverse(b.restModel) * q * b.restModel);
            }
            var pel = huesos[(int)Hueso.pelvis];
            if (pel != null)
            {
                pel.t.localPosition = pel.restLocalPos;
                pel.t.position = transform.TransformPoint(pel.restModelPos + (quieto ? Vector3.zero : pose.Vec(Pose.Cadera)));
            }
            Brazo(0, Hueso.upperarm_l, Hueso.lowerarm_l, Hueso.hand_l, Pose.ManoL, Pose.PesoL, Pose.CodoL, new Vector3(-0.6f, -0.5f, -0.3f));
            Brazo(1, Hueso.upperarm_r, Hueso.lowerarm_r, Hueso.hand_r, Pose.ManoR, Pose.PesoR, Pose.CodoR, new Vector3(0.6f, -0.5f, -0.3f));
            if (piernasIK && !Montado)
            {
                Pierna(Hueso.thigh_l, Hueso.calf_l, Hueso.foot_l, pose.Vec(Pose.PieL), rodillaL);
                Pierna(Hueso.thigh_r, Hueso.calf_r, Hueso.foot_r, pose.Vec(Pose.PieR), rodillaR);
            }
            AplicarDedos();
        }

        /// <summary>Peso de la IK de la mano derecha en este fotograma (el arco tensa la cuerda con él).</summary>
        /// Al caer no: la caída lleva las manos con IK a los costados y la cuerda se iba con la mano derecha.
        public float TensionR => tMorir >= 0 ? 0f : Mathf.Clamp01(pose.v[Pose.PesoR]);
        public Transform ManoDerecha => huesos[(int)Hueso.hand_r]?.t;
        /// <summary>Hacia dónde mira la palma de la mano (0 izquierda, 1 derecha), en el mundo.</summary>
        public Vector3 Palma(int lado) { var m = Mano(lado); return m != null ? m.rotation * palmaLocal[lado] : Vector3.forward; }
        /// <summary>Dónde va la cuerda del arco: en el gancho de los dedos de la mano derecha (las articulaciones de la punta
        /// del índice y el corazón), o en la mano si el esqueleto no trae dedos.</summary>
        public Vector3 PuntoCuerda
        {
            get
            {
                var m = ManoDerecha;
                if (m == null) return transform.position;
                if (!conDedos[1] || !dedoOk[1, 1] || !dedoOk[1, 2]) return m.position;
                float largo = (dedoT[1, 2, 0].position - m.position).magnitude;
                return (dedoT[1, 1, 2].position + dedoT[1, 2, 2].position) * 0.5f + m.rotation * palmaLocal[1] * (0.08f * largo);
            }
        }
        /// <summary>El hueso (para las pruebas), o null si la figura no lo tiene.</summary>
        public Transform HuesoT(Hueso h) => huesos[(int)h]?.t;

        void Brazo(int lado, Hueso hA, Hueso hB, Hueso hC, int kM, int kW, int kC, Vector3 codoDefecto)
        {
            float w = pose.v[kW];
            int kn = lado == 0 ? Pose.NudL : Pose.NudR;
            float wn = pose.v[kn + 3], wa = Mathf.Clamp01(pose.v[lado == 0 ? Pose.AbsL : Pose.AbsR]);
            bool nudillos = wn > 0.001f && conDedos[lado];
            if (w <= 0.001f && wa <= 0.001f && !nudillos) { LimitarMuneca(lado); return; }
            var A = huesos[(int)hA]; var Bb = huesos[(int)hB]; var C = huesos[(int)hC];
            var cuello = huesos[(int)Hueso.neck_01] ?? huesos[(int)Hueso.spine_03];
            if (A == null || Bb == null || C == null || cuello == null) return;
            float wc = Mathf.Min(1f, w), wnc = Mathf.Clamp01(wn);
            Vector3 nud = nudillos ? pose.Vec(kn) / wn : Vector3.up;
            float libre = 1f;
            if (w > 0.001f)
            {
                Vector3 off = pose.Vec(kM) / w, codo = pose.Vec(kC) / w;
                if (codo.sqrMagnitude < 1e-6f) codo = codoDefecto;
                libre = Mathf.Clamp01(pose.v[kW + 1] / w);
                Vector3 meta = cuello.t.position + transform.TransformVector(off);
                // de la pose de los brazos a la IK en línea recta (al entrar en guardia, al soltar la cuerda…) la mano cruzaba el
                // pecho: el camino se desvía por fuera del cuerpo
                meta = FueraDelCuerpo(Vector3.Lerp(C.t.position, meta, wc));
                Vector3 polo = transform.TransformDirection(codo.normalized);
                DosHuesos(A, Bb, C, meta, polo);
                if (nudillos)
                {
                    // el destino es el gancho de los dedos (la cuerda), no la muñeca: con la mano ya orientada, la muñeca va detrás
                    for (int it = 0; it < 2; it++)
                    {
                        var r = OrientNudillos(lado, Bb, C, nud);
                        Vector3 gancho = r * ganchoRel[lado] * transform.lossyScale.y;
                        DosHuesos(A, Bb, C, meta - gancho * wnc, polo);
                    }
                }
            }
            // la mano: tras la IK sigue al antebrazo con su muñeca (natural); con giro absoluto, orientada en los ejes de la figura
            // (el arco queda vertical aunque el brazo se mueva). Se mezcla desde la natural de DESPUÉS de la IK: desde la de
            // antes, la mano se quedaba con la orientación vieja mientras el antebrazo cambiaba y la muñeca se doblaba de más.
            // Si la mano empuña un arma (el arco, el escudo), el giro absoluto es el del arma: la mano gira alrededor de ella
            var natural = C.t.rotation;
            var orient = empunada[lado] != null ? Quaternion.Inverse(empunaLocal[lado]) : C.restModel;
            var absoluta = transform.rotation * Quaternion.Euler(pose.Rot((int)hC)) * orient;
            var final = natural;
            if (w > 0.001f) final = Quaternion.Slerp(natural, absoluta, wc * (1f - libre));
            if (wa > 0.001f) final = Quaternion.Slerp(final, absoluta, wa);
            if (nudillos) final = Quaternion.Slerp(final, OrientNudillos(lado, Bb, C, nud), wnc);
            // el giro alrededor del antebrazo se reparte: la mitad lo hace el antebrazo (el cúbito y el radio giran a lo largo
            // de él); si lo hacía todo la muñeca, la piel se retorcía en ella
            Torcer(Bb, C, natural, final);
            C.t.rotation = final;
            LimitarMuneca(lado);
        }

        // Lo que puede una muñeca de verdad: doblarse hacia la palma o hacia atrás (~70°), de lado (~30°) y casi nada de
        // torsión (la hacen el cúbito y el radio, a lo largo del antebrazo; la piel aguanta algo en la muñeca).
        const float MunecaFlexion = 70f, MunecaLado = 30f, MunecaTorsion = 50f;

        /// <summary>
        /// Deja la muñeca dentro de lo que puede doblarse. Mide la mano respecto a la «mano recta» (la del reposo respecto al
        /// antebrazo ya colocado): la torsión que pase de <see cref="MunecaTorsion"/> la hace el antebrazo, y el doblez se
        /// recorta a una elipse (flexión × desviación). Sin esto, un giro absoluto que el brazo no permite (el escudo de
        /// Adrian mirando al frente, la espada en la guardia) doblaba la muñeca hasta parecer dislocada.
        /// </summary>
        void LimitarMuneca(int lado)
        {
            if (!conDedos[lado]) return;
            var Bb = huesos[(int)(lado == 0 ? Hueso.lowerarm_l : Hueso.lowerarm_r)];
            var C = huesos[(int)(lado == 0 ? Hueso.hand_l : Hueso.hand_r)];
            if (Bb == null || C == null) return;
            Vector3 a = C.t.position - Bb.t.position;
            if (a.sqrMagnitude < 1e-10f) return;
            a.Normalize();
            var deseada = C.t.rotation;
            var recta = Bb.t.rotation * C.restLocal;
            var d = deseada * Quaternion.Inverse(recta);
            if (d.w < 0) d = new Quaternion(-d.x, -d.y, -d.z, -d.w);
            // d = doblez · torsión (la torsión, alrededor del antebrazo)
            float pr = d.x * a.x + d.y * a.y + d.z * a.z;
            var tw = new Quaternion(a.x * pr, a.y * pr, a.z * pr, d.w);
            float m = Mathf.Sqrt(tw.x * tw.x + tw.y * tw.y + tw.z * tw.z + tw.w * tw.w);
            tw = m < 1e-6f ? Quaternion.identity : new Quaternion(tw.x / m, tw.y / m, tw.z / m, tw.w / m);
            var sw = d * Quaternion.Inverse(tw);
            bool cambio = false;
            // la torsión de más, al antebrazo (la mano, hija suya, se vuelve a poner donde iba)
            float ta = 2f * Mathf.Atan2(pr / Mathf.Max(m, 1e-6f), tw.w) * Mathf.Rad2Deg;
            if (ta > 180f) ta -= 360f; else if (ta < -180f) ta += 360f;
            if (Mathf.Abs(ta) > MunecaTorsion)
            {
                float exceso = ta - Mathf.Sign(ta) * MunecaTorsion;
                Bb.t.rotation = Quaternion.AngleAxis(exceso, a) * Bb.t.rotation;
                tw = Quaternion.AngleAxis(Mathf.Sign(ta) * MunecaTorsion, a);
                recta = Bb.t.rotation * C.restLocal;
                cambio = true;
            }
            // el doblez: flexión alrededor de la línea de los nudillos, desviación alrededor de la normal de la palma
            sw.ToAngleAxis(out float ang, out Vector3 eje);
            if (ang > 180f) ang -= 360f;
            if (Mathf.Abs(ang) > 1e-3f && eje.sqrMagnitude > 1e-8f)
            {
                Vector3 latW = (Bb.t.rotation * C.restLocal) * latLocal[lado];
                Vector3 palW = (Bb.t.rotation * C.restLocal) * palmaLocal[lado];
                float f = ang * Vector3.Dot(eje, latW), dv = ang * Vector3.Dot(eje, palW);
                float e = (f / MunecaFlexion) * (f / MunecaFlexion) + (dv / MunecaLado) * (dv / MunecaLado);
                if (e > 1f) { sw = Quaternion.AngleAxis(ang / Mathf.Sqrt(e), eje); cambio = true; }
            }
            // d = doblez · torsión, con la torsión alrededor del mismo eje que la que pasó al antebrazo: conmutan
            if (cambio) C.t.rotation = sw * tw * recta;
        }

        /// <summary>La mano en la recta del antebrazo, con los nudillos (del meñique al índice) hacia <paramref name="nud"/> (en la figura).</summary>
        Quaternion OrientNudillos(int lado, B Bb, B C, Vector3 nud)
        {
            Vector3 f = (C.t.position - Bb.t.position).normalized;
            Vector3 up = Vector3.ProjectOnPlane(transform.TransformDirection(nud), f);
            if (up.sqrMagnitude < 1e-8f || f.sqrMagnitude < 1e-8f) return C.t.rotation;
            return Quaternion.LookRotation(f, up.normalized) * Quaternion.Inverse(Quaternion.LookRotation(fwLocal[lado], latLocal[lado]));
        }

        /// <summary>Pasa al antebrazo la mitad del giro de la mano alrededor de él (de <paramref name="antes"/> a <paramref name="despues"/>).</summary>
        static void Torcer(B Bb, B C, Quaternion antes, Quaternion despues)
        {
            Vector3 a = C.t.position - Bb.t.position;
            if (a.sqrMagnitude < 1e-10f) return;
            a.Normalize();
            var d = despues * Quaternion.Inverse(antes);
            float pr = d.x * a.x + d.y * a.y + d.z * a.z;
            var tw = new Quaternion(a.x * pr, a.y * pr, a.z * pr, d.w);
            float m = Mathf.Sqrt(tw.x * tw.x + tw.y * tw.y + tw.z * tw.z + tw.w * tw.w);
            if (m < 1e-6f) return;
            if (tw.w < 0) m = -m;
            tw = new Quaternion(tw.x / m, tw.y / m, tw.z / m, tw.w / m);
            Bb.t.rotation = Quaternion.Slerp(Quaternion.identity, tw, 0.5f) * Bb.t.rotation;
        }

        /// <summary>
        /// Si un punto (el destino de una mano) cae dentro del tronco, lo saca a su contorno. El tronco es un óvalo a lo largo
        /// de la columna (de la pelvis al cuello, ya animados), de ancho y fondo según los hombros, más el grueso de la mano.
        /// </summary>
        Vector3 FueraDelCuerpo(Vector3 q)
        {
            var pel = huesos[(int)Hueso.pelvis]; var cue = huesos[(int)Hueso.neck_01] ?? huesos[(int)Hueso.spine_03];
            var hl = huesos[(int)Hueso.upperarm_l]; var hr = huesos[(int)Hueso.upperarm_r];
            if (pel == null || cue == null || hl == null || hr == null) return q;
            Vector3 p0 = pel.t.position, p1 = cue.t.position, eje = p1 - p0;
            if (eje.sqrMagnitude < 1e-8f) return q;
            float t = Vector3.Dot(q - p0, eje) / eje.sqrMagnitude;
            if (t < -0.1f || t > 1f) return q;
            Vector3 up = eje.normalized;
            Vector3 der = Vector3.ProjectOnPlane(hr.t.position - hl.t.position, up);
            float hombros = der.magnitude;
            if (hombros < 1e-5f) return q;
            Vector3 x = der / hombros, z = Vector3.Cross(x, up);
            float mano = 0.13f * hombros;   // el grueso de la mano y la ropa
            float ra = 0.5f * hombros + mano, rb = 0.36f * hombros + mano;
            // el centro del óvalo, algo adelantado (el pecho está delante de la columna)
            Vector3 c = p0 + eje * Mathf.Clamp01(t) + z * (0.08f * hombros);
            Vector3 d = q - c;
            float dx = Vector3.Dot(d, x) / ra, dz = Vector3.Dot(d, z) / rb;
            float e = Mathf.Sqrt(dx * dx + dz * dz);
            if (e >= 1f) return q;
            if (e < 1e-4f) { dz = 1; e = 1; }   // en el eje: hacia delante
            return q + x * (dx / e - dx) * ra + z * (dz / e - dz) * rb;
        }

        /// <summary>IK de la pierna: el tobillo va a su sitio (el de reposo más el desplazamiento) y el pie se orienta solo.</summary>
        void Pierna(Hueso hA, Hueso hB, Hueso hC, Vector3 desp, Vector3 rodilla)
        {
            var A = huesos[(int)hA]; var Bb = huesos[(int)hB]; var C = huesos[(int)hC];
            DosHuesos(A, Bb, C, transform.TransformPoint(C.restModelPos + desp), transform.TransformDirection(rodilla));
            // el pie, con su giro en los ejes de la figura (no hereda el de la pierna: así pisa plano)
            C.t.rotation = transform.rotation * Quaternion.Euler(pose.Rot((int)hC)) * C.restModel;
        }

        /// <summary>IK analítica de dos huesos (muslo-pantorrilla o brazo-antebrazo), con la articulación del medio hacia <paramref name="polo"/>.</summary>
        static void DosHuesos(B A, B Bb, B C, Vector3 meta, Vector3 polo)
        {
            Vector3 a = A.t.position, b = Bb.t.position, c = C.t.position;
            float la = (b - a).magnitude, lb = (c - b).magnitude;
            if (la < 1e-5f || lb < 1e-5f) return;
            Vector3 at = meta - a;
            if (at.sqrMagnitude < 1e-10f) return;
            float dist = Mathf.Clamp(at.magnitude, Mathf.Abs(la - lb) + 1e-3f, (la + lb) * 0.9995f);
            // 1) la articulación del medio: el ángulo que hace falta para esa distancia
            float angB = Mathf.Acos(Mathf.Clamp((la * la + lb * lb - dist * dist) / (2 * la * lb), -1f, 1f));
            Vector3 u = (a - b).normalized;
            Vector3 v = (c - b) - Vector3.Dot(c - b, u) * u;
            if (v.sqrMagnitude < 1e-8f) v = -polo - Vector3.Dot(-polo, u) * u;
            v.Normalize();
            Vector3 deseada = u * Mathf.Cos(angB) + v * Mathf.Sin(angB);
            Bb.t.rotation = Quaternion.FromToRotation(c - b, deseada) * Bb.t.rotation;
            // 2) el primer hueso apunta el extremo a la meta
            c = C.t.position;
            A.t.rotation = Quaternion.FromToRotation(c - a, at) * A.t.rotation;
            // 3) la articulación del medio hacia el polo (gira la cadena entera alrededor de la recta a-meta)
            b = Bb.t.position;
            Vector3 eje = at.normalized;
            Vector3 kb = Vector3.ProjectOnPlane(b - a, eje), kp = Vector3.ProjectOnPlane(polo, eje);
            if (kb.sqrMagnitude > 1e-8f && kp.sqrMagnitude > 1e-8f)
                A.t.rotation = Quaternion.AngleAxis(Vector3.SignedAngle(kb, kp, eje), eje) * A.t.rotation;
        }

        // ───────── los dedos y el agarre ─────────
        // Cada mano: 5 dedos (0 pulgar, 1 índice, 2 corazón, 3 anular, 4 meñique) de 3 falanges. Los cuatro dedos se doblan
        // como bisagras sobre un eje perpendicular al dedo y a la palma, medido en el reposo (sirve para cualquier esqueleto).
        // Al cerrar la mano en su arma, cada dedo se dobla hasta tocarla (primero todo el dedo; cuando la falange de la base
        // toca, siguen las otras dos), como una mano de verdad: no atraviesa el asta ni se queda en el aire.

        static readonly string[] NombreDedo = { "thumb", "index", "middle", "ring", "pinky" };
        // flexión de cada articulación (nudillo, medio, punta), en grados respecto a la recta del metacarpiano: el puño (hasta
        // donde se cierra si no toca nada), la mano en un asta (si no hay arma que medir) y el gancho de la cuerda del arco
        static readonly float[,] Puno = { { 0, 0, 0 }, { 80, 100, 70 }, { 85, 100, 70 }, { 88, 100, 70 }, { 90, 100, 65 } };
        static readonly float[,] Asta = { { 0, 0, 0 }, { 45, 80, 50 }, { 50, 85, 50 }, { 55, 85, 50 }, { 60, 85, 45 } };
        static readonly float[,] Gancho = { { 0, 0, 0 }, { 12, 75, 45 }, { 12, 80, 45 }, { 18, 75, 45 }, { 55, 80, 45 } };
        // el pulgar: cuánto gira cada falange respecto al reposo al rodear un asta, y hasta dónde llega como mucho
        static readonly float[] PulgarAsta = { 20, 15, 25 }, PulgarMax = { 40, 35, 55 };

        readonly Transform[,,] dedoT = new Transform[2, 5, 3];
        readonly Quaternion[,,] dedoRep = new Quaternion[2, 5, 3];
        readonly Vector3[,,] dedoEje = new Vector3[2, 5, 3];   // eje de flexión, en los ejes locales de la falange
        readonly float[,,] dedoFlex = new float[2, 5, 3];      // flexión de reposo (el pulgar: 0, se mide desde el reposo)
        readonly float[,,] dedoTope = new float[2, 5, 3];      // flexión con la mano cerrada en su arma (o en un asta)
        readonly bool[,] dedoOk = new bool[2, 5];
        readonly bool[] conDedos = new bool[2];
        readonly Vector3[] palmaLocal = new Vector3[2];
        readonly Vector3[] fwLocal = { Vector3.forward, Vector3.forward }, latLocal = { Vector3.up, Vector3.up };
        readonly Vector3[] ganchoRel = new Vector3[2];         // del hueso de la mano al gancho de los dedos (en la mano, por altura)
        readonly Vector3[] astaPos = new Vector3[2], astaDir = new Vector3[2];   // el asta que empuña cada mano (en la mano)        // hacia dónde mira la palma (donde se cierran los dedos), en la mano
        bool agarreHecho;
        // el arma que empuña cada mano por un asta que cruza la palma (el arco), su orientación respecto a la mano y su grueso
        readonly Transform[] empunada = new Transform[2];
        readonly Quaternion[] empunaLocal = new Quaternion[2];
        readonly float[] radioAsta = new float[2];
        static readonly Dictionary<string, float[,,]> agarres = new Dictionary<string, float[,,]>();

        /// <summary>Para las pruebas: cuántos dedos de cada mano tocan su arma al cerrarse y con qué.</summary>
        public string AgarreInfo { get; private set; } = "";
        string notaArma = "";

        Transform Mano(int l) => huesos[(int)(l == 0 ? Hueso.hand_l : Hueso.hand_r)]?.t;

        /// <summary>Si el hueso es una falange (thumb_01_l, LeftHandIndex2, DEF-f_ring.03.R…): lado (0 izq.), dedo y falange.</summary>
        public static bool NormalizarDedo(string nombre, out int lado, out int dedo, out int falange)
        {
            lado = dedo = falange = -1;
            string n = nombre;
            int dos = n.LastIndexOf(':'); if (dos >= 0) n = n.Substring(dos + 1);
            if (n.StartsWith("DEF-")) n = n.Substring(4);
            string s = n.ToLowerInvariant();
            if (s.EndsWith("_l") || s.EndsWith(".l")) lado = 0;
            else if (s.EndsWith("_r") || s.EndsWith(".r")) lado = 1;
            else if (s.StartsWith("lefthand")) lado = 0;
            else if (s.StartsWith("righthand")) lado = 1;
            if (lado < 0) return false;
            for (int k = 0; k < 5; k++) if (s.Contains(NombreDedo[k])) { dedo = k; break; }
            if (dedo < 0) return false;
            for (int i = s.Length - 1; i >= 0; i--)
                if (char.IsDigit(s[i])) { int d = s[i] - '0'; if (d >= 1 && d <= 3) falange = d - 1; break; }
            return falange >= 0;
        }

        void IniciarDedos()
        {
            foreach (var x in GetComponentsInChildren<Transform>(true))
            {
                if (!NormalizarDedo(x.name, out int l, out int d, out int f) || dedoT[l, d, f] != null) continue;
                var mano = Mano(l);
                if (mano != null && x != mano && x.IsChildOf(mano)) dedoT[l, d, f] = x;
            }
            for (int l = 0; l < 2; l++)
            {
                var mano = Mano(l);
                if (mano == null) continue;
                for (int d = 0; d < 5; d++) dedoOk[l, d] = dedoT[l, d, 0] != null && dedoT[l, d, 1] != null && dedoT[l, d, 2] != null;
                if (!dedoOk[l, 1] || !dedoOk[l, 2] || !dedoOk[l, 4]) continue;
                conDedos[l] = true;
                Vector3 h = mano.position;
                Vector3 fw = dedoT[l, 2, 0].position - h, lat = dedoT[l, 1, 0].position - dedoT[l, 4, 0].position;
                Vector3 palma = Vector3.Cross(fw, lat).normalized * (l == 1 ? 1f : -1f);
                // en reposo los dedos están algo doblados hacia la palma: si salen doblados hacia atrás, la palma está al otro lado
                if (MedirDedos(l, h, palma) < -5f) { palma = -palma; MedirDedos(l, h, palma); }
                palmaLocal[l] = Quaternion.Inverse(mano.rotation) * palma;
                fwLocal[l] = Quaternion.Inverse(mano.rotation) * fw.normalized;
                latLocal[l] = Vector3.ProjectOnPlane(Quaternion.Inverse(mano.rotation) * lat.normalized, fwLocal[l]).normalized;
                // el gancho de los dedos (donde va la cuerda): entre las segundas falanges del índice y el corazón, algo hacia la palma
                Vector3 gancho = (dedoT[l, 1, 1].position + dedoT[l, 2, 1].position) * 0.5f + palma * (0.12f * fw.magnitude);
                ganchoRel[l] = Quaternion.Inverse(mano.rotation) * (gancho - h) / Mathf.Max(1e-5f, transform.lossyScale.y);
                AsentarArmaPiel(l);
                AsentarEscudo(l);
                if (!dedoOk[l, 0]) continue;
                // el pulgar se dobla hacia la palma y hacia el meñique (cruza la palma); la base, además, se opone (va delante)
                Vector3 menique = -lat.normalized;
                for (int f = 0; f < 3; f++)
                {
                    var t = dedoT[l, 0, f];
                    Vector3 dir = DirFalange(l, 0, f);
                    Vector3 hacia = f == 0 ? (palma + menique * 0.6f).normalized : (palma * 0.6f + menique).normalized;
                    Vector3 eje = Vector3.Cross(dir, hacia);
                    if (eje.sqrMagnitude < 1e-8f) eje = Vector3.Cross(dir, palma);
                    dedoEje[l, 0, f] = Quaternion.Inverse(t.rotation) * eje.normalized;
                    dedoRep[l, 0, f] = t.localRotation;
                    dedoFlex[l, 0, f] = 0;
                }
            }
        }

        /// <summary>Hacia dónde va una falange (la última no tiene hijo: lleva en sus ejes la misma dirección que la anterior).</summary>
        Vector3 DirFalange(int l, int d, int f)
        {
            var t = dedoT[l, d, f];
            if (f < 2) return (dedoT[l, d, f + 1].position - t.position).normalized;
            var p = dedoT[l, d, f - 1];
            return (t.rotation * (Quaternion.Inverse(p.rotation) * (t.position - p.position))).normalized;
        }

        /// <summary>Mide el eje y la flexión de reposo de los cuatro dedos; devuelve lo que se doblan las dos falanges de la punta.</summary>
        float MedirDedos(int l, Vector3 h, Vector3 palma)
        {
            float suma = 0;
            for (int d = 1; d < 5; d++)
            {
                if (!dedoOk[l, d]) continue;
                Vector3 antes = (dedoT[l, d, 0].position - h).normalized;   // el metacarpiano
                Vector3 eje = Vector3.Cross(antes, palma).normalized;
                for (int f = 0; f < 3; f++)
                {
                    var t = dedoT[l, d, f];
                    Vector3 dir = DirFalange(l, d, f);
                    float a = Vector3.SignedAngle(Vector3.ProjectOnPlane(antes, eje), Vector3.ProjectOnPlane(dir, eje), eje);
                    dedoFlex[l, d, f] = a;
                    dedoEje[l, d, f] = Quaternion.Inverse(t.rotation) * eje;
                    dedoRep[l, d, f] = t.localRotation;
                    if (f > 0) suma += a;
                    antes = dir;
                }
            }
            return suma;
        }

        /// <summary>
        /// La mano <paramref name="lado"/> (0 izquierda, 1 derecha) empuña <paramref name="arma"/> por su origen, con el asta a lo
        /// largo de su +y (el arco: vertical en sus ejes, mirando a +z). La cuelga de la mano con el asta cruzando la palma a la
        /// altura de los nudillos, del índice al talón de la mano, como se agarra de verdad; con IK, el giro absoluto de esa mano
        /// pasa a ser el del arma (la mano gira alrededor de la empuñadura). Llamar con la figura en reposo.
        /// </summary>
        public void Empunar(int lado, Transform arma, float radio = 0)
        {
            var mano = Mano(lado);
            if (mano == null || !conDedos[lado] || arma == null) return;
            Vector3 h = mano.position, k = Vector3.zero;
            int n = 0;
            for (int d = 1; d < 5; d++) if (dedoOk[lado, d]) { k += dedoT[lado, d, 0].position; n++; }
            k /= n;
            Vector3 palma = mano.rotation * palmaLocal[lado];
            Vector3 fw = dedoT[lado, 2, 0].position - h;
            float largo = fw.magnitude;
            fw /= largo;
            Vector3 lat = (dedoT[lado, 1, 0].position - dedoT[lado, 4, 0].position).normalized;
            Vector3 eje = (lat + fw * 0.35f).normalized;
            float r = radio > 0 ? radio : 0.2f * largo;
            arma.SetParent(mano, true);
            arma.position = Vector3.Lerp(h, k, 0.82f) + palma * (0.17f * largo + r);
            arma.rotation = Quaternion.LookRotation(Vector3.ProjectOnPlane(fw, eje).normalized, eje);
            empunada[lado] = arma; empunaLocal[lado] = arma.localRotation; radioAsta[lado] = r;
            astaPos[lado] = mano.InverseTransformPoint(arma.position);
            astaDir[lado] = Quaternion.Inverse(mano.rotation) * arma.up;
            agarreHecho = false;
        }

        /// <summary>El punto de la palma por donde pasa el eje de un asta de radio <paramref name="r"/> agarrada con esa mano.</summary>
        Vector3 PuntoAgarre(int l, float r, out float largo)
        {
            var mano = Mano(l);
            Vector3 h = mano.position, k = Vector3.zero;
            int n = 0;
            for (int d = 1; d < 5; d++) if (dedoOk[l, d]) { k += dedoT[l, d, 0].position; n++; }
            k /= n;
            largo = (dedoT[l, 2, 0].position - h).magnitude;
            return Vector3.Lerp(h, k, 0.82f) + mano.rotation * palmaLocal[l] * (0.17f * largo + r);
        }

        /// <summary>
        /// Un arma con piel que lleva esta mano («&lt;id&gt;_Arma», toda pesada a la mano: la lanza de Aria) se desplaza, sin
        /// girarla, hasta que su asta pasa por la palma. En el modelo del autor el asta pasa por delante de los dedos y la mano
        /// no la puede rodear. Se cambia la bindpose de la mano en una copia de la malla (solo esta figura).
        /// </summary>
        void AsentarArmaPiel(int l)
        {
            var mano = Mano(l);
            foreach (var smr in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!smr.name.EndsWith("_Arma")) continue;
                var m = smr.sharedMesh;
                if (m == null || !m.isReadable) continue;
                var bs = smr.bones; var bp = m.bindposes; var bw = m.boneWeights; var vs = m.vertices;
                int hb = Array.IndexOf(bs, mano);
                if (hb < 0 || hb >= bp.Length || bw.Length != vs.Length) continue;
                int mios = 0;
                foreach (var b in bw) if (b.boneIndex0 == hb && b.weight0 > 0.95f) mios++;
                if (mios == 0) continue;   // es de la otra mano
                if (mios < bw.Length * 0.9f) { notaArma += " [" + smr.name + ": no es rígida de la mano, " + mios + "/" + bw.Length + "]"; continue; }
                var M = mano.localToWorldMatrix * bp[hb];
                Vector3 g0 = PuntoAgarre(l, 0, out float largo);
                // la superficie del asta cerca de la mano (los vértices no valen: el asta son triángulos largos): su eje (la
                // dirección principal) y su radio
                var w = new Vector3[vs.Length]; var todos = new bool[vs.Length];
                for (int i = 0; i < vs.Length; i++) { w[i] = M.MultiplyPoint3x4(vs[i]); todos[i] = true; }
                var cerca = new List<Vector3>();
                Muestrear(w, todos, m.triangles, g0, 1.5f * largo, 0.08f * largo, cerca);
                if (cerca.Count < 8) { notaArma += " [" + smr.name + ": nada cerca de la palma]"; continue; }
                Vector3 c = Vector3.zero; foreach (var p in cerca) c += p; c /= cerca.Count;
                Vector3 u = Vector3.up;
                for (int it = 0; it < 30; it++)
                {
                    Vector3 s = Vector3.zero;
                    foreach (var p in cerca) { var q = p - c; s += q * Vector3.Dot(q, u); }
                    if (s.sqrMagnitude < 1e-16f) break;
                    u = s.normalized;
                }
                float r = 0; foreach (var p in cerca) r += Vector3.ProjectOnPlane(p - c, u).magnitude; r /= cerca.Count;
                if (r > 0.6f * largo) { notaArma += " [" + smr.name + ": no es un asta]"; continue; }
                Vector3 desp = Vector3.ProjectOnPlane(PuntoAgarre(l, r, out _) - c, u);
                if (desp.magnitude > 1.2f * largo) { notaArma += " [" + smr.name + ": el asta está demasiado lejos]"; continue; }
                // un modelo que ya trae la mano cerrada sobre el puño (Adrian): el asta pasa entre las falanges de en medio.
                // El punto de agarre, pensado para una mano medio abierta, quedaba lejos y la espada se iba 9 cm fuera del
                // puño (los dedos se cerraban sobre el aire y la mano se veía hecha una pelota)
                if (desp.magnitude > 0.6f * largo)
                {
                    Vector3 fal = Vector3.zero; int nf = 0;
                    for (int d = 1; d < 5; d++) if (dedoOk[l, d]) { fal += dedoT[l, d, 1].position; nf++; }
                    if (nf > 0)
                    {
                        fal /= nf;
                        float dEje = Vector3.ProjectOnPlane(fal - c, u).magnitude;
                        if (dEje < 0.5f * largo)
                        {
                            notaArma += string.Format(" [{0} ya empuñada en el modelo: el asta, a {1:0.00} manos de los dedos]", smr.name, dEje / largo);
                            continue;
                        }
                    }
                }
                var copia = Instantiate(m);
                copia.name = m.name;
                bp[hb] = mano.worldToLocalMatrix * Matrix4x4.Translate(desp) * mano.localToWorldMatrix * bp[hb];
                copia.bindposes = bp;
                smr.sharedMesh = copia;
                float cm = 170f / Mathf.Max(1e-4f, transform.lossyScale.y);   // la figura mide 1 en su contenedor; Aria, unos 1,70 m
                notaArma += string.Format(" [{0} movida {1:0.0} cm hasta la palma; asta de {2:0.0} cm]", smr.name, desp.magnitude * cm, 2f * r * cm);
            }
        }

        /// <summary>
        /// Un escudo que va en la malla del cuerpo, pesado entero a esta mano (el de Aria), pero sin asa: en el modelo cuelga
        /// junto a la mano abierta, sin tocarla. Se le pone un asa de embrazadura central (una barra detrás del centro, como los
        /// escudos de legionario) y se coloca el escudo delante del puño: la mano empuña el asa con los nudillos hacia el escudo
        /// y el antebrazo a lo largo de su espalda. Se mueven los vértices del escudo en una copia de la malla (solo esta
        /// figura). Con IK o con «absL», el giro absoluto de la mano es el del escudo (hacia delante = hacia donde mira su cara,
        /// arriba = su arriba de siempre).
        /// </summary>
        void AsentarEscudo(int l)
        {
            var mano = Mano(l);
            float largo = (dedoT[l, 2, 0].position - mano.position).magnitude;
            Vector3 h = mano.position;
            foreach (var smr in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (smr.name.EndsWith("_Arma")) continue;
                var m = smr.sharedMesh;
                if (m == null || !m.isReadable) continue;
                var bs = smr.bones; var bw = m.boneWeights; var vs = m.vertices; var bp = m.bindposes;
                int hb = Array.IndexOf(bs, mano);
                if (hb < 0 || hb >= bp.Length || bw.Length != vs.Length) continue;
                var solo = new bool[vs.Length];
                int ns = 0;
                for (int i = 0; i < vs.Length; i++) if (bw[i].boneIndex0 == hb && bw[i].weight0 > 0.95f) { solo[i] = true; ns++; }
                if (ns < 100) continue;
                var M = mano.localToWorldMatrix * bp[hb];
                // piezas: los trozos de malla unidos que solo mueve la mano (la piel de la mano está unida al brazo: no cuenta)
                var padre = new int[vs.Length];
                for (int i = 0; i < padre.Length; i++) padre[i] = i;
                int Raiz(int x) { while (padre[x] != x) { padre[x] = padre[padre[x]]; x = padre[x]; } return x; }
                var tri = m.triangles;
                for (int t = 0; t + 2 < tri.Length; t += 3)
                {
                    int a = tri[t], b = tri[t + 1], c = tri[t + 2];
                    if (!solo[a] || !solo[b] || !solo[c]) continue;
                    padre[Raiz(b)] = Raiz(a); padre[Raiz(c)] = Raiz(a);
                }
                var w = new Vector3[vs.Length];
                var piezas = new Dictionary<int, List<int>>();
                for (int i = 0; i < vs.Length; i++)
                {
                    if (!solo[i]) continue;
                    w[i] = M.MultiplyPoint3x4(vs[i]);
                    int r = Raiz(i);
                    if (!piezas.TryGetValue(r, out var lst)) piezas[r] = lst = new List<int>();
                    lst.Add(i);
                }
                // las grandes (más de 2,5 manos de ancho) son el escudo
                var grandes = new List<int>();
                var cenPieza = new Dictionary<int, Vector3>();
                foreach (var kv in piezas)
                {
                    Vector3 lo = Vector3.one * 1e9f, hi = -lo, cen = Vector3.zero;
                    foreach (int i in kv.Value) { lo = Vector3.Min(lo, w[i]); hi = Vector3.Max(hi, w[i]); cen += w[i]; }
                    cenPieza[kv.Key] = cen / kv.Value.Count;
                    if ((hi - lo).magnitude > 2.5f * largo) grandes.AddRange(kv.Value);
                }
                if (grandes.Count < 50) continue;
                // el disco: centro, normal (la dirección de menos grosor) y radio
                Vector3 c0 = Vector3.zero;
                foreach (int i in grandes) c0 += w[i];
                c0 /= grandes.Count;
                Vector3 u1 = Principal(grandes, w, c0, Vector3.right, Vector3.zero);
                Vector3 u2 = Principal(grandes, w, c0, Vector3.up, u1);
                Vector3 n = Vector3.Cross(u1, u2).normalized;
                if (Vector3.Dot(n, c0 - h) < 0) n = -n;   // la cara mira lejos de la mano
                float radio = 0;
                foreach (int i in grandes) radio = Mathf.Max(radio, Vector3.ProjectOnPlane(w[i] - c0, n).magnitude);
                // y las piezas pequeñas que están en el escudo (el umbo, los remaches), no las de junto a la mano (una pulsera)
                // (la piel de los nudillos también está pesada solo a la mano: si se movía con el escudo, salían pinchos de piel)
                var esc = new HashSet<int>(grandes);
                int sueltas = 0;
                foreach (var kv in piezas)
                {
                    if (esc.Contains(kv.Value[0])) continue;
                    Vector3 cp = cenPieza[kv.Key] - c0;
                    if (Vector3.ProjectOnPlane(cp, n).magnitude > radio * 1.05f || Mathf.Abs(Vector3.Dot(cp, n)) > 0.3f * radio) continue;
                    float dm = float.MaxValue;
                    foreach (int i in kv.Value)
                    {
                        dm = Mathf.Min(dm, (w[i] - h).magnitude);
                        for (int d = 0; d < 5; d++)
                            for (int f = 0; f < 3; f++)
                                if (dedoT[l, d, f] != null) dm = Mathf.Min(dm, (w[i] - dedoT[l, d, f].position).magnitude);
                    }
                    if (dm > 0.8f * largo) { foreach (int i in kv.Value) esc.Add(i); sueltas++; }
                }
                // el escudo es abombado: la espalda del centro (donde va el asa) queda por delante del borde, que se echa atrás.
                // Lo que sobresale por detrás de su centro, en el medio y en todo el escudo
                float fondoC = float.MinValue, fondo = float.MinValue;
                foreach (int i in esc)
                {
                    float b = Vector3.Dot(c0 - w[i], n);
                    fondo = Mathf.Max(fondo, b);
                    if (Vector3.ProjectOnPlane(w[i] - c0, n).magnitude < 1.2f * largo) fondoC = Mathf.Max(fondoC, b);
                }
                if (fondoC == float.MinValue) fondoC = fondo;
                Vector3 arriba = Vector3.ProjectOnPlane(transform.up, n);
                if (arriba.sqrMagnitude < 1e-6f) arriba = Vector3.ProjectOnPlane(transform.forward, n);
                var antes = Quaternion.LookRotation(n, arriba.normalized);
                // dónde va: el asta (vertical en el escudo) cruzando la palma; el escudo delante del puño, con sitio para los dedos
                Vector3 palma = mano.rotation * palmaLocal[l];
                Vector3 fw = (dedoT[l, 2, 0].position - h).normalized;
                Vector3 lat = (dedoT[l, 1, 0].position - dedoT[l, 4, 0].position).normalized;
                float rBar = 0.16f * largo;
                Vector3 g = PuntoAgarre(l, rBar, out _);
                Vector3 eje = Vector3.ProjectOnPlane((lat + fw * 0.35f).normalized, palma).normalized;
                // la cara del escudo, hacia donde mira la palma; su arriba, hacia la muñeca: con el brazo colgando y la palma
                // hacia delante, el escudo queda derecho delante del muslo; en guardia, delante con el brazo bajado
                var despues = Quaternion.LookRotation(palma, Vector3.ProjectOnPlane(-fw, palma).normalized);
                // el centro de la espalda, a un dedo de holgura del asa (sitio para los nudillos); y el borde, sin meterse en el
                // antebrazo, que va por detrás del asa (su eje, a 0,33 manos; su piel, unas 0,35 más allá)
                float dist = Mathf.Max(rBar + 0.3f * largo + fondoC, fondo + 0.07f * largo);
                float aTabla = dist - fondoC;   // del asa a la espalda del escudo, en el centro: lo que miden los tacos
                Vector3 c1 = g + palma * dist;
                var rt = despues * Quaternion.Inverse(antes);
                var Mi = M.inverse;
                var copia = Instantiate(m);
                copia.name = m.name;
                var nv = copia.vertices; var nn = copia.normals; var tg = copia.tangents;
                bool hayN = nn != null && nn.Length == nv.Length, hayT = tg != null && tg.Length == nv.Length;
                foreach (int i in esc)
                {
                    nv[i] = Mi.MultiplyPoint3x4(c1 + rt * (w[i] - c0));
                    if (hayN) nn[i] = Mi.MultiplyVector(rt * M.MultiplyVector(nn[i])).normalized;
                    if (hayT)
                    {
                        Vector3 t3 = Mi.MultiplyVector(rt * M.MultiplyVector(new Vector3(tg[i].x, tg[i].y, tg[i].z))).normalized;
                        tg[i] = new Vector4(t3.x, t3.y, t3.z, tg[i].w);
                    }
                }
                copia.vertices = nv;
                if (hayN) copia.normals = nn;
                if (hayT) copia.tangents = tg;
                copia.RecalculateBounds();
                smr.sharedMesh = copia;
                smr.updateWhenOffscreen = true;
                // el marco del escudo (el giro absoluto de la mano es el suyo) y el asta para los dedos
                var marco = new GameObject("MarcoEscudo").transform;
                marco.SetParent(mano, false);
                marco.position = c1; marco.rotation = despues;
                empunada[l] = marco; empunaLocal[l] = marco.localRotation;
                astaPos[l] = mano.InverseTransformPoint(g); astaDir[l] = Quaternion.Inverse(mano.rotation) * eje; radioAsta[l] = rBar;
                // el asa: una barra de madera forrada de cuero y dos tacos que la sujetan a la espalda del escudo
                float esc1 = Mathf.Max(1e-5f, mano.lossyScale.y);
                var cuero = new Color(0.27f, 0.17f, 0.1f);
                float largoBarra = 1.5f * largo;
                var asa = new GameObject("AsaEscudo").transform;
                asa.SetParent(mano, false);
                asa.position = g; asa.rotation = Quaternion.LookRotation(palma, eje);
                Visual.Primitiva(PrimitiveType.Cylinder, asa, Vector3.zero, new Vector3(2 * rBar, largoBarra * 0.5f, 2 * rBar) / esc1, cuero, null, 0.15f);
                for (int s = -1; s <= 1; s += 2)
                    Visual.Primitiva(PrimitiveType.Cube, asa, new Vector3(0, s * largoBarra * 0.5f, aTabla * 0.5f) / esc1,
                                     new Vector3(1.6f * rBar, 1.6f * rBar, aTabla) / esc1, cuero, null, 0.15f);
                float cm = 170f / Mathf.Max(1e-4f, transform.lossyScale.y);
                notaArma += string.Format(" [escudo en {0}: asa de embrazadura central, {1:0} cm de diámetro, movido {2:0} cm, {3} piezas sueltas]",
                                          smr.name, 2 * radio * cm, (c1 - c0).magnitude * cm, sueltas);
                return;
            }
        }

        /// <summary>La dirección de más extensión de unos puntos (sin la componente <paramref name="quitar"/>).</summary>
        static Vector3 Principal(List<int> idx, Vector3[] w, Vector3 c, Vector3 inicio, Vector3 quitar)
        {
            Vector3 u = Vector3.ProjectOnPlane(inicio, quitar).normalized;
            if (u.sqrMagnitude < 1e-6f) u = Vector3.ProjectOnPlane(Vector3.forward, quitar).normalized;
            for (int it = 0; it < 40; it++)
            {
                Vector3 s = Vector3.zero;
                foreach (int i in idx) { var q = Vector3.ProjectOnPlane(w[i] - c, quitar); s += q * Vector3.Dot(q, u); }
                if (s.sqrMagnitude < 1e-16f) break;
                u = Vector3.ProjectOnPlane(s, quitar).normalized;
            }
            return u;
        }

        /// <summary>Calcula una vez (con la figura en reposo) hasta dónde se cierra cada dedo en el arma que lleva.</summary>
        void PrepararAgarre()
        {
            agarreHecho = true;
            for (int l = 0; l < 2; l++)
                for (int d = 0; d < 5; d++)
                    for (int f = 0; f < 3; f++)
                        dedoTope[l, d, f] = d == 0 ? PulgarAsta[f] : Asta[d, f];
            if (!conDedos[0] && !conDedos[1]) return;
            string clave = (tipo != null ? tipo.id : name) + "|" + (empunada[0] != null) + (empunada[1] != null);
            if (agarres.TryGetValue(clave, out var guardado)) { Array.Copy(guardado, dedoTope, dedoTope.Length); return; }
            // los dedos en su reposo (por si ya se habían movido)
            for (int l = 0; l < 2; l++)
                for (int d = 0; d < 5; d++)
                    if (dedoOk[l, d]) for (int f = 0; f < 3; f++) dedoT[l, d, f].localRotation = dedoRep[l, d, f];
            var sb = new System.Text.StringBuilder();
            for (int l = 0; l < 2; l++)
            {
                if (!conDedos[l]) continue;
                var mano = Mano(l);
                float largo = (dedoT[l, 2, 0].position - mano.position).magnitude;
                var puntos = new List<Vector3>();
                var astas = new List<(Vector3 a, Vector3 b, float r)>();
                PuntosArma(mano, largo, puntos);
                if (empunada[l] != null)
                {
                    Vector3 c = mano.TransformPoint(astaPos[l]), u = mano.rotation * astaDir[l];
                    astas.Add((c - u * largo, c + u * largo, radioAsta[l]));
                }
                sb.Append(l == 0 ? " izquierda: " : " derecha: ");
                if (puntos.Count == 0 && astas.Count == 0) { sb.Append("sin arma"); continue; }
                int tocan = 0;
                for (int d = 0; d < 5; d++) if (dedoOk[l, d] && Envolver(l, d, largo, puntos, astas)) tocan++;
                sb.Append(tocan).Append("/5 dedos tocan el arma (").Append(puntos.Count).Append(" puntos de malla, ")
                  .Append(astas.Count).Append(" asta) nudillos ");
                for (int d = 1; d < 5; d++) sb.Append(dedoTope[l, d, 0].ToString("0")).Append(d < 4 ? "," : "");
            }
            AgarreInfo = sb.ToString() + notaArma;
            var copia = new float[2, 5, 3];
            Array.Copy(dedoTope, copia, dedoTope.Length);
            agarres[clave] = copia;
        }

        /// <summary>
        /// Puntos de la superficie de las armas con piel que lleva esta mano («&lt;id&gt;_Arma», pesada al hueso de la mano), cerca
        /// de ella. Con la posición de cada vértice por la matriz de su hueso (BakeMesh no respeta la escala del esqueleto).
        /// </summary>
        void PuntosArma(Transform mano, float largo, List<Vector3> res)
        {
            Vector3 h = mano.position;
            float R = 2.4f * largo, paso = 0.06f * largo;
            foreach (var smr in GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (!smr.name.EndsWith("_Arma")) continue;
                var m = smr.sharedMesh;
                if (m == null || !m.isReadable) continue;
                var bs = smr.bones; var bp = m.bindposes; var bw = m.boneWeights; var vs = m.vertices; var tri = m.triangles;
                if (bw.Length != vs.Length) continue;
                var w = new Vector3[vs.Length];
                var mio = new bool[vs.Length];
                for (int i = 0; i < vs.Length; i++)
                {
                    int bi = bw[i].boneIndex0;
                    if (bi < 0 || bi >= bs.Length || bi >= bp.Length || bs[bi] != mano) continue;
                    w[i] = (bs[bi].localToWorldMatrix * bp[bi]).MultiplyPoint3x4(vs[i]);
                    mio[i] = true;
                }
                Muestrear(w, mio, tri, h, R, paso, res);
            }
        }

        /// <summary>Puntos repartidos (cada <paramref name="paso"/>) por los triángulos marcados, a menos de R del centro.</summary>
        static void Muestrear(Vector3[] w, bool[] mio, int[] tri, Vector3 h, float R, float paso, List<Vector3> res)
        {
            for (int t = 0; t + 2 < tri.Length; t += 3)
            {
                int i0 = tri[t], i1 = tri[t + 1], i2 = tri[t + 2];
                if (!mio[i0] || !mio[i1] || !mio[i2]) continue;
                Vector3 a = w[i0], b = w[i1], c = w[i2], cen = (a + b + c) / 3f;
                float rad = Mathf.Sqrt(Mathf.Max((a - cen).sqrMagnitude, Mathf.Max((b - cen).sqrMagnitude, (c - cen).sqrMagnitude)));
                if ((cen - h).magnitude - rad > R) continue;
                float lado = Mathf.Max((b - a).magnitude, Mathf.Max((c - a).magnitude, (c - b).magnitude));
                int n = Mathf.Clamp(Mathf.CeilToInt(lado / paso), 1, 300);
                for (int i = 0; i <= n; i++)
                    for (int j = 0; i + j <= n; j++)
                    {
                        Vector3 p = a + (b - a) * (i / (float)n) + (c - a) * (j / (float)n);
                        if ((p - h).sqrMagnitude < R * R) res.Add(p);
                    }
            }
        }

        /// <summary>
        /// Cierra el dedo desde abierto (flexión 0) hacia el puño: todas las falanges a la vez hasta que una toca el arma; esa y
        /// las de antes se quedan y las siguientes siguen cerrándose. Guarda la flexión final en dedoTope; false si no toca nada.
        /// </summary>
        bool Envolver(int l, int d, float largo, List<Vector3> puntos, List<(Vector3 a, Vector3 b, float r)> astas)
        {
            float rf = (d == 0 ? 0.12f : 0.1f) * largo;
            var ang = new float[3]; var fin = new float[3];
            for (int f = 0; f < 3; f++) fin[f] = d == 0 ? PulgarMax[f] : Puno[d, f];
            var seg = new Vector3[4];
            Simular(l, d, ang, seg);
            // lo que ya toca el dedo abierto (el arma pegada al dedo en el modelo) no cuenta; y solo lo que está a su alcance
            float alcance = (seg[1] - seg[0]).magnitude + (seg[2] - seg[1]).magnitude + (seg[3] - seg[2]).magnitude + 2f * rf;
            var mis = new List<Vector3>();
            foreach (var p in puntos)
                if ((p - seg[0]).sqrMagnitude < alcance * alcance && DistCadena(seg, p) > rf * 1.2f) mis.Add(p);
            var misAstas = new List<(Vector3 a, Vector3 b, float r)>();
            foreach (var a in astas)
            {
                bool toca = false;
                for (int k = 0; k < 3; k++) if (DistSegSeg(seg[k], seg[k + 1], a.a, a.b) < rf + a.r) toca = true;
                if (!toca) misAstas.Add(a);
            }
            if (mis.Count == 0 && misAstas.Count == 0) return false;
            const int N = 40;
            var fijo = new bool[3];
            var prueba = new float[3];
            bool toco = false;
            for (int it = 0; it < N * 3; it++)
            {
                bool mueve = false;
                for (int f = 0; f < 3; f++)
                {
                    prueba[f] = fijo[f] ? ang[f] : Mathf.MoveTowards(ang[f], fin[f], Mathf.Abs(fin[f]) / N);
                    if (prueba[f] != ang[f]) mueve = true;
                }
                if (!mueve) break;
                Simular(l, d, prueba, seg);
                int k = Choque(seg, mis, misAstas, rf);
                if (k < 0) { Array.Copy(prueba, ang, 3); continue; }
                toco = true;
                for (int f = 0; f <= k; f++) fijo[f] = true;
                if (fijo[0] && fijo[1] && fijo[2]) break;
            }
            if (!toco) return false;
            for (int f = 0; f < 3; f++) dedoTope[l, d, f] = ang[f];
            return true;
        }

        /// <summary>Las articulaciones y la punta de un dedo con esas flexiones (desde su reposo actual).</summary>
        void Simular(int l, int d, float[] flex, Vector3[] seg)
        {
            Vector3 p0 = dedoT[l, d, 0].position, p1 = dedoT[l, d, 1].position, p2 = dedoT[l, d, 2].position;
            seg[0] = p0; seg[1] = p1; seg[2] = p2; seg[3] = p2 + DirFalange(l, d, 2) * ((p2 - p1).magnitude * 0.95f);
            Vector3 e0 = dedoT[l, d, 0].rotation * dedoEje[l, d, 0], e1 = dedoT[l, d, 1].rotation * dedoEje[l, d, 1],
                    e2 = dedoT[l, d, 2].rotation * dedoEje[l, d, 2];
            var ejes = new[] { e0, e1, e2 };
            for (int f = 0; f < 3; f++)
            {
                var q = Quaternion.AngleAxis(flex[f] - dedoFlex[l, d, f], ejes[f]);
                for (int k = f + 1; k < 4; k++) seg[k] = seg[f] + q * (seg[k] - seg[f]);
                for (int k = f + 1; k < 3; k++) ejes[k] = q * ejes[k];
            }
        }

        /// <summary>La falange más cercana a la mano que toca el arma (0–2), o −1.</summary>
        static int Choque(Vector3[] seg, List<Vector3> puntos, List<(Vector3 a, Vector3 b, float r)> astas, float rf)
        {
            for (int k = 0; k < 3; k++)
            {
                foreach (var p in puntos) if (DistSeg(seg[k], seg[k + 1], p) < rf) return k;
                foreach (var a in astas) if (DistSegSeg(seg[k], seg[k + 1], a.a, a.b) < rf + a.r) return k;
            }
            return -1;
        }

        static float DistCadena(Vector3[] seg, Vector3 p)
        {
            float m = float.MaxValue;
            for (int k = 0; k < 3; k++) m = Mathf.Min(m, DistSeg(seg[k], seg[k + 1], p));
            return m;
        }

        static float DistSeg(Vector3 a, Vector3 b, Vector3 p)
        {
            Vector3 ab = b - a;
            float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(1e-12f, ab.sqrMagnitude));
            return (a + ab * t - p).magnitude;
        }

        /// <summary>Distancia entre dos segmentos (los puntos más cercanos de cada uno).</summary>
        static float DistSegSeg(Vector3 p1, Vector3 q1, Vector3 p2, Vector3 q2)
        {
            Vector3 d1 = q1 - p1, d2 = q2 - p2, r = p1 - p2;
            float a = Vector3.Dot(d1, d1), e = Vector3.Dot(d2, d2), f = Vector3.Dot(d2, r);
            float s, t;
            if (a <= 1e-12f && e <= 1e-12f) return r.magnitude;
            if (a <= 1e-12f) { s = 0; t = Mathf.Clamp01(f / e); }
            else
            {
                float c = Vector3.Dot(d1, r);
                if (e <= 1e-12f) { t = 0; s = Mathf.Clamp01(-c / a); }
                else
                {
                    float b = Vector3.Dot(d1, d2), den = a * e - b * b;
                    s = den > 1e-12f ? Mathf.Clamp01((b * f - c * e) / den) : 0;
                    t = (b * s + f) / e;
                    if (t < 0) { t = 0; s = Mathf.Clamp01(-c / a); }
                    else if (t > 1) { t = 1; s = Mathf.Clamp01((b - c) / a); }
                }
            }
            return (p1 + d1 * s - (p2 + d2 * t)).magnitude;
        }

        /// <summary>Pone los dedos según el cierre, el pulgar y el gancho de la pose (las falanges giran sobre su bisagra).</summary>
        void AplicarDedos()
        {
            for (int l = 0; l < 2; l++)
            {
                if (!conDedos[l]) continue;
                int k = l == 0 ? Pose.DedosL : Pose.DedosR;
                float c = Mathf.Clamp(pose.v[k], -1f, 1f), pu = Mathf.Clamp(pose.v[k + 1], -0.6f, 1f), g = Mathf.Clamp01(pose.v[k + 2]);
                for (int d = 0; d < 5; d++)
                {
                    if (!dedoOk[l, d]) continue;
                    for (int f = 0; f < 3; f++)
                    {
                        float giro;
                        if (d == 0) giro = pu * dedoTope[l, 0, f];
                        else
                        {
                            float rep = dedoFlex[l, d, f];
                            float fl = c >= 0 ? rep + c * (dedoTope[l, d, f] - rep) : rep * (1f + c);
                            fl += g * (1f - Mathf.Max(0, c)) * (Gancho[d, f] - rep);
                            giro = fl - rep;
                        }
                        dedoT[l, d, f].localRotation = dedoRep[l, d, f] * Quaternion.AngleAxis(giro, dedoEje[l, d, f]);
                    }
                }
            }
        }
    }
}
