using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Lo que comparten la base y la batalla sobre la guarnición (como en Clash):
    /// - los héroes que defienden la base (los desbloqueados que no están entrenando ni recuperándose), cada uno en su puesto
    ///   junto al centro (el almirante, en el agua frente a la capitanía): en casa pasean por allí y en un ataque salen a
    ///   por los atacantes que se acercan;
    /// - el reparto de las tropas entrenadas entre los campamentos (y los barcos entre las dársenas) y dónde se coloca cada
    ///   figura, para verlas formadas.
    /// </summary>
    public static class Guardia
    {
        /// <summary>Los héroes de esta base que la defienden ahora.</summary>
        public static List<TipoTropa> Defensores(Base b, double ahora)
        {
            if (b?.P == null) return new List<TipoTropa>();
            return b.Heroes.Where(t => b.P.HeroeDisponible(t, ahora)).ToList();
        }

        /// <summary>
        /// El puesto del héroe número <paramref name="i"/>: delante del centro, luego a su derecha, a su izquierda y detrás
        /// (en la casilla libre más cercana a cada sitio). Los héroes navales, en el agua más cercana al centro, con agua
        /// alrededor para que el barco no toque los muelles.
        /// </summary>
        public static Vector3 Puesto(Base b, TipoTropa t, int i)
        {
            int T = Base.Tam;
            var c = b.Centro;
            int tam = c != null ? b.T(c).tamano : 2;
            Vector2Int esquina = c != null ? new Vector2Int(c.x, c.y) : new Vector2Int(T / 2 - 1, T / 2 - 1);
            var cc = new Vector2(esquina.x + tam * 0.5f, esquina.y + tam * 0.5f);
            if (t.naval)
            {
                Vector2Int? mejor = null;
                float md = float.MaxValue;
                for (int x = 1; x < T - 1; x++)
                    for (int y = 1; y < T - 1; y++)
                    {
                        if (!AguaAbierta(b, x, y)) continue;
                        float d = (new Vector2(x + 0.5f, y + 0.5f) - cc).sqrMagnitude + i * 3f * Mathf.Abs(x + 0.5f - cc.x);
                        if (d < md) { md = d; mejor = new Vector2Int(x, y); }
                    }
                return mejor.HasValue ? new Vector3(mejor.Value.x + 0.5f, 0, mejor.Value.y + 0.5f) : new Vector3(cc.x, 0, 4f);
            }
            Vector2 objetivo;
            switch (i % 4)
            {
                case 0: objetivo = new Vector2(cc.x - 0.5f, esquina.y - 1.5f); break;          // delante (sur)
                case 1: objetivo = new Vector2(esquina.x + tam + 1.5f, cc.y - 0.5f); break;   // derecha (este)
                case 2: objetivo = new Vector2(esquina.x - 1.5f, cc.y - 0.5f); break;          // izquierda (oeste)
                default: objetivo = new Vector2(cc.x - 0.5f, esquina.y + tam + 1.5f); break;   // detrás (norte)
            }
            int ox = Mathf.FloorToInt(objetivo.x), oy = Mathf.FloorToInt(objetivo.y);
            // primero un sitio con hueco alrededor (el héroe es grande y se montaría sobre el edificio de al lado)
            for (int r = 0; r < 8; r++)
                for (int dx = -r; dx <= r; dx++)
                    for (int dy = -r; dy <= r; dy++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) != r) continue;
                        int x = ox + dx, y = oy + dy;
                        if (ConHueco(b, x, y)) return new Vector3(x + 0.5f, 0, y + 0.5f);
                    }
            for (int r = 0; r < 8; r++)
                for (int dx = -r; dx <= r; dx++)
                    for (int dy = -r; dy <= r; dy++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) != r) continue;
                        int x = ox + dx, y = oy + dy;
                        if (LibreEnTierra(b, x, y)) return new Vector3(x + 0.5f, 0, y + 0.5f);
                    }
            return new Vector3(cc.x, 0, esquina.y - 1f);
        }

        /// <summary>La casilla y sus ocho vecinas, libres y en tierra.</summary>
        public static bool ConHueco(Base b, int x, int y)
        {
            for (int dx = -1; dx <= 1; dx++)
                for (int dy = -1; dy <= 1; dy++)
                    if (!LibreEnTierra(b, x + dx, y + dy)) return false;
            return true;
        }

        public static bool LibreEnTierra(Base b, int x, int y) =>
            x >= 1 && y >= 1 && x < Base.Tam - 1 && y < Base.Tam - 1 && !b.Agua(x, y) && b.En(x, y) == null;

        /// <summary>Agua con agua alrededor (para que un barco quepa sin tocar la orilla ni los muelles).</summary>
        public static bool AguaAbierta(Base b, int x, int y)
        {
            for (int dx = -1; dx <= 1; dx++)
                for (int dy = -1; dy <= 1; dy++)
                {
                    int nx = x + dx, ny = y + dy;
                    if (nx < 0 || ny < 0 || nx >= Base.Tam || ny >= Base.Tam) return false;
                    if (!b.Agua(nx, ny) || b.En(nx, ny) != null) return false;
                }
            return true;
        }

        // ───────────────────────── la guarnición de los campamentos ─────────────────────────

        /// <summary>Las figuras de los campamentos se ven a esta escala de la de batalla (si no, cabrían tres por campamento).</summary>
        public const float EscalaCampamento = 0.55f;
        /// <summary>Y los barcos de las dársenas, a esta (el barco de batalla es más largo que la dársena).</summary>
        public const float EscalaDarsena = 0.42f;
        public const int MaxFigurasPorCampamento = 24;

        /// <summary>
        /// Reparte las tropas entrenadas entre los campamentos (o las dársenas) según su capacidad: primero las grandes, como
        /// se llenan en Clash. Devuelve, por edificio, la lista de tropas que se ven en él.
        /// </summary>
        public static Dictionary<int, List<TipoTropa>> Repartir(Base b)
        {
            var r = new Dictionary<int, List<TipoTropa>>();
            if (b?.P == null) return r;
            var campos = b.edificios.Where(e => e.nivel > 0 && b.T(e).categoria == "militar" && b.T(e).Nivel(e.nivel).capacidad > 0)
                          .OrderBy(e => e.id).ToList();
            if (campos.Count == 0) return r;
            float extra = 1f + b.P.Mod("espacio");
            var libre = campos.ToDictionary(e => e.id, e => b.T(e).Nivel(e.nivel).capacidad * extra);
            foreach (var e in campos) r[e.id] = new List<TipoTropa>();
            var unidades = new List<TipoTropa>();
            foreach (var c in b.ejercito)
            {
                var t = b.cat.Tropa(c.id);
                if (t == null || t.heroe) continue;
                for (int i = 0; i < c.n; i++) unidades.Add(t);
            }
            foreach (var t in unidades.OrderByDescending(t => t.espacio).ThenBy(t => t.id))
            {
                // al campamento con más hueco que todavía la admita (si no cabe en ninguno, al de más hueco)
                var e = campos.Where(x => libre[x.id] >= t.espacio).OrderByDescending(x => libre[x.id]).FirstOrDefault()
                        ?? campos.OrderByDescending(x => libre[x.id]).First();
                libre[e.id] -= t.espacio;
                if (r[e.id].Count < MaxFigurasPorCampamento) r[e.id].Add(t);
            }
            return r;
        }

        /// <summary>Radio que ocupa una figura en el campamento (en casillas, ya a la escala del campamento).</summary>
        public static float Radio(TipoTropa t)
        {
            float f;
            switch (t.forma)
            {
                case "gigante": case "elefante": case "carro": case "insecto": f = 2.0f; break;
                case "jinete": case "centauro": case "minotauro": case "bestia": case "alado": case "grifo": case "ariete": f = 1.55f; break;
                case "serpiente": case "kraken": f = 1.8f; break;
                default: f = 1f; break;
            }
            return 0.24f * f * Mathf.Max(0.8f, t.tamano);
        }

        /// <summary>
        /// Coloca las figuras en la explanada del campamento (en coordenadas del edificio, 4×4 con el centro en 0): en filas
        /// desde delante (−z) hacia atrás, sin pisar la hoguera ni las tiendas del fondo. Devuelve una posición por figura (o
        /// null si ya no cabe).
        /// </summary>
        public static List<Vector3?> Formacion(List<TipoTropa> tropas, float lado, Vector3 hoguera, float radioHoguera, float fondo)
        {
            var puestas = new List<(Vector2 p, float r)>();
            var res = new List<Vector3?>();
            float m = lado * 0.5f - 0.12f;
            foreach (var t in tropas)
            {
                float r = Radio(t);
                Vector3? sitio = null;
                for (float z = -m + r; z <= fondo - r && sitio == null; z += 0.08f)
                {
                    // de dentro hacia fuera en cada fila, alternando lados: queda centrado
                    for (int k = 0; k < 60 && sitio == null; k++)
                    {
                        float x = (k % 2 == 0 ? 1 : -1) * (k + 1) / 2 * 0.08f;
                        if (Mathf.Abs(x) > m - r) continue;
                        var p = new Vector2(x, z);
                        if ((p - new Vector2(hoguera.x, hoguera.z)).magnitude < radioHoguera + r) continue;
                        bool choca = false;
                        foreach (var q in puestas) if ((q.p - p).magnitude < q.r + r + 0.04f) { choca = true; break; }
                        if (!choca) sitio = new Vector3(x, 0, z);
                    }
                }
                if (sitio.HasValue) puestas.Add((new Vector2(sitio.Value.x, sitio.Value.z), r));
                res.Add(sitio);
            }
            return res;
        }
    }

    /// <summary>
    /// Un héroe en su base: pasea despacio alrededor de su puesto (el barco del almirante, a la deriva), se para a mirar y
    /// sigue. No pisa los edificios: «libre» dice qué sitios puede pisar.
    /// </summary>
    public class Paseante : MonoBehaviour
    {
        public Vector3 puesto;
        public float radio = 1.8f, velocidad = 0.8f;
        public bool naval;
        public Func<Vector3, bool> libre;
        Transform cuerpo;
        Vector3 destino;
        float espera, fase;
        readonly System.Random rng = new System.Random();

        void Start()
        {
            cuerpo = transform.Find("Cuerpo");
            if (GetComponentInChildren<Animador>() != null) cuerpo = null;   // con esqueleto anda de verdad (lo anima el Animador)
            destino = transform.localPosition;
            espera = (float)rng.NextDouble() * 2f;
            fase = (float)rng.NextDouble() * 6f;
        }

        void Update()
        {
            float dt = Time.deltaTime;
            var pos = transform.localPosition;
            pos.y = 0;
            if (espera > 0)
            {
                espera -= dt;
                if (espera <= 0) ElegirDestino(pos);
            }
            else
            {
                var d = destino - pos;
                d.y = 0;
                float paso = velocidad * dt;
                if (d.magnitude <= paso) { pos = destino; espera = 1.5f + (float)rng.NextDouble() * 3.5f; }
                else
                {
                    var sig = pos + d.normalized * paso;
                    if (libre == null || libre(sig)) pos = sig;
                    else espera = 0.6f;
                    transform.localRotation = Quaternion.Slerp(transform.localRotation, Quaternion.LookRotation(d.normalized), 1f - Mathf.Exp(-6f * dt));
                    fase += dt * velocidad * 6f;
                }
            }
            float y = naval ? -0.05f + Mathf.Sin(Time.time * 1.6f + fase) * 0.04f : 0f;
            transform.localPosition = new Vector3(pos.x, y, pos.z);
            if (cuerpo != null)
            {
                bool anda = espera <= 0 && !naval;
                cuerpo.localPosition = new Vector3(0, anda ? Mathf.Abs(Mathf.Sin(fase)) * 0.05f : 0, 0);
            }
        }

        void ElegirDestino(Vector3 desde)
        {
            for (int k = 0; k < 12; k++)
            {
                float a = (float)rng.NextDouble() * Mathf.PI * 2f, r = (float)Math.Sqrt(rng.NextDouble()) * radio;
                var p = puesto + new Vector3(Mathf.Cos(a) * r, 0, Mathf.Sin(a) * r);
                if (libre != null && (!libre(p) || !libre((p + desde) * 0.5f))) continue;
                destino = p;
                return;
            }
            destino = puesto;
        }
    }

    /// <summary>Una tropa formada en su campamento: respira, de vez en cuando gira un poco la cabeza… y vuelve a su sitio.</summary>
    public class Reposo : MonoBehaviour
    {
        Transform cuerpo;
        float fase, giro, giroObj, siguiente;
        Quaternion base0;
        public bool flota;

        void Start()
        {
            cuerpo = transform.Find("Cuerpo");
            if (GetComponentInChildren<Animador>() != null) cuerpo = null;   // ya respira con su esqueleto
            fase = UnityEngine.Random.value * 6f;
            base0 = transform.localRotation;
            siguiente = Time.time + UnityEngine.Random.Range(2f, 8f);
        }

        void Update()
        {
            if (Time.time >= siguiente)
            {
                giroObj = UnityEngine.Random.value < 0.5f ? 0 : UnityEngine.Random.Range(-28f, 28f);
                siguiente = Time.time + UnityEngine.Random.Range(3f, 9f);
            }
            giro = Mathf.Lerp(giro, giroObj, 1f - Mathf.Exp(-2.5f * Time.deltaTime));
            transform.localRotation = base0 * Quaternion.Euler(0, giro, 0);
            if (cuerpo != null)
            {
                float s = Mathf.Sin(Time.time * (flota ? 1.4f : 1.9f) + fase);
                cuerpo.localPosition = new Vector3(0, flota ? s * 0.025f : (s * 0.5f + 0.5f) * 0.012f, 0);
            }
        }
    }
}
