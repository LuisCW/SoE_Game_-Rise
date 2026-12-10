using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    public enum EstadoBatalla { Preparando, EnCurso, Terminada }

    public class ResultadoBatalla
    {
        public bool jugadorAtaca;
        public string baseTipo = "ciudad";
        public string rival, civRival;
        public int nivelRival;
        public int estrellas;
        public float porcentaje;
        public bool centroDestruido;
        public bool lleno; // parte del botín no cupo en los almacenes
        public readonly int[] botin = new int[4];
        public int gloria;
        public readonly Dictionary<string, int> usadas = new Dictionary<string, int>();
        public readonly Dictionary<string, int> pocionesUsadas = new Dictionary<string, int>();
        public readonly Dictionary<string, int> perdidas = new Dictionary<string, int>();
        public readonly HashSet<string> heroesCaidos = new HashSet<string>();
        /// <summary>Los héroes del defensor que salieron a defender la base y los que cayeron.</summary>
        public readonly List<string> guardias = new List<string>();
        public readonly HashSet<string> guardiasCaidos = new HashSet<string>();
        /// <summary>El ejército con el que empezó el atacante (id → cantidad), para ver con qué te atacaron.</summary>
        public readonly Dictionary<string, int> ejercito = new Dictionary<string, int>();
        public string civAtacante, senorAtacante;
        public bool Victoria => estrellas > 0;
        public int Botin(Recurso r) => botin[(int)r];
        public int BotinTotal => botin.Sum();
    }

    /// <summary>Un edificio durante la batalla.</summary>
    public class Objetivo
    {
        public Edificio e;
        public TipoEdificio t;
        public float vida, vidaMax, dano;
        public bool destruido;
        public int x, y, tam;
        public Vector3 centro;
        public float[] botin = new float[4], tomado = new float[4];
        public float alcance, alcanceMin, recarga, acumulado;
        public float distAgua = 999f; // del borde del edificio al agua más cercana (puerto)
        public float heladoHasta;     // escarcha: no dispara hasta entonces
        public Unidad blanco;
        public bool EsMuro => t.EsMuro;
        public bool EsDefensa => t.EsDefensa;
        public bool EsRecurso => t.categoria == "recurso" || t.categoria == "almacen" || t.categoria == "centro";

        public float Distancia(Vector3 p)
        {
            float dx = Mathf.Max(x - p.x, 0, p.x - (x + tam));
            float dz = Mathf.Max(y - p.z, 0, p.z - (y + tam));
            return Mathf.Sqrt(dx * dx + dz * dz);
        }
    }

    public class Unidad
    {
        public TipoTropa t;
        public Civilizacion civ;
        public int nivel = 1;
        public float vida, vidaMax, dps, recarga;
        public Vector3 pos, desvio;
        public Objetivo objetivo, bloqueo;
        public Unidad aliado;
        public List<Vector2Int> ruta;
        public int paso;
        public float lentoHasta, factorLento = 1f;
        public float esperaRuta;
        public bool muerta, ociosa, habilidadUsada, descargado, retirada, extra;
        public float escudoHasta, escudo, furiaHasta, furia, roboVida;
        public float ocultoHasta;     // niebla de los oráculos: las defensas no la ven
        public GameObject go;
        public Transform cuerpo, arma;
        public Quaternion armaReposo = Quaternion.identity;   // la rotación del arma en reposo (el tronco del ariete modelado)
        public Animador anim;   // héroes con esqueleto: los anima él (marcha, guardia, ataques, caída)
        public AnimadorMontura bestia;   // criaturas de cuatro patas sin jinete (mantícora, cocodrilo…): las anima ella
        public float fase, golpe;
        public Vector3 mira = Vector3.forward;
        public Vector2Int? puntoCosta;
        // los héroes del defensor
        public bool defensor, avisado;
        public Vector3 puesto;
        public Unidad rival;
        public float buscar;
        public bool Lenta(float ahora) => ahora < lentoHasta;
        public bool Vuela => t.vuela;
        public bool Naval => t.naval;
    }

    class Proyectil
    {
        public Vector3 desde, hasta;
        public Unidad blancoU;
        public Objetivo blancoO;
        public float t, dur, arco, dano, salpicadura, ralentiza;
        public bool contraUnidades;
        public Unidad autor;
        public GameObject go;
        public string tipo;
        public bool modelado;       // con modelo y efectos de ModeloProyectil (si no, la figura de siempre)
    }

    /// <summary>
    /// Simula un ataque contra una base (ciudad o puerto). Sirve para los dos sentidos: el jugador ataca
    /// (despliega con clics) o la base del jugador es asediada (despliega la máquina).
    /// En el puerto las tropas se sueltan en el agua: los barcos solo navegan y bombardean la orilla,
    /// los transportes desembarcan infantería y las bestias marinas salen a tierra.
    /// </summary>
    public class Batalla : MonoBehaviour
    {
        public const float Duracion = 180f;
        const float CosteMuro = 9f;

        public Base Defensor { get; private set; }
        public Partida Atacante { get; private set; }
        public Civilizacion CivAtacante => Atacante.Civ;
        public VistaCiudad Vista { get; private set; }
        public EstadoBatalla Estado { get; private set; }
        public bool JugadorAtaca { get; private set; }
        public bool EsPuerto => Defensor.EsPuerto;
        public float TiempoRestante { get; private set; } = Duracion;
        public float Porcentaje { get; private set; }
        public int Estrellas { get; private set; }
        public bool CentroDestruido { get; private set; }
        public readonly float[] Botin = new float[4];
        public readonly float[] BotinTotal = new float[4];
        public ResultadoBatalla Resultado { get; private set; }
        public event Action<ResultadoBatalla> AlTerminar;
        public event Action<string> AlAviso;

        /// <summary>Pociones que quedan por lanzar (id → cantidad).</summary>
        public readonly Dictionary<string, int> Pociones = new Dictionary<string, int>();

        /// <summary>Una poción lanzada: cae como un frasco y deja una zona con su efecto.</summary>
        class Zona
        {
            public Pocion p;
            public float f, inicio, fin, siguiente;
            public int golpes;
            public bool activa, nueva;      // nueva: con el frasco modelado y los efectos de EfectosPocion
            public Vector3 pos, desde;
            public GameObject frasco, aro;
        }
        readonly List<Zona> zonas = new List<Zona>();

        /// <summary>Tropas que quedan por desplegar (id → cantidad).</summary>
        public readonly Dictionary<string, int> Disponibles = new Dictionary<string, int>();
        public readonly List<Unidad> Unidades = new List<Unidad>();
        public readonly List<Objetivo> Objetivos = new List<Objetivo>();
        public readonly List<Unidad> Heroes = new List<Unidad>();
        /// <summary>
        /// Los héroes del defensor (los que tiene disponibles en esa base): esperan en su puesto, junto al centro, y salen a
        /// por los atacantes que se acercan, como los héroes de Clash cuando defienden. Las defensas no les disparan.
        /// </summary>
        public readonly List<Unidad> Guardias = new List<Unidad>();
        /// <summary>Si los héroes del defensor defienden (las pruebas de equilibrio pueden quitarlo con «-sinGuardias»).</summary>
        public static bool HeroesDefienden = true;
        /// <summary>A qué distancia de su puesto un héroe defensor ve venir a un atacante, y hasta dónde lo persigue.</summary>
        public const float RadioAlerta = 9f, RadioPersecucion = 12f;
        readonly List<Proyectil> proyectiles = new List<Proyectil>();
        readonly List<(float t, string id, Vector2Int celda)> planIA = new List<(float, string, Vector2Int)>();
        Objetivo[,] mapa;
        bool[,] prohibido, agua;
        int contables, destruidos;
        float reloj;
        Catalogo cat;
        ResultadoBatalla res;
        System.Random rng = new System.Random();
        System.Random rngHab = new System.Random();

        // ── para las pruebas de equilibrio ──
        /// <summary>Pasos de simulación por fotograma (las pruebas aceleran sin perder precisión).</summary>
        public int PasosPorFrame = 1;
        /// <summary>Si es &gt; 0, cada paso dura esto (simulación reproducible).</summary>
        public float PasoFijo;
        /// <summary>Daño hecho a los edificios por cada tipo de tropa (id), y por las habilidades («hab:» + id del héroe).</summary>
        public readonly Dictionary<string, float> DanoPor = new Dictionary<string, float>();
        /// <summary>Daño de los barcos (y del almirante) en cada minuto de la batalla.</summary>
        public readonly float[] DanoNavalMinuto = new float[3];
        /// <summary>Segundos-barco que los barcos pasaron sin blanco y segundos-barco en total.</summary>
        public float NavalOcioso, NavalTotal;
        public float Segundos => reloj;
        public float VidaDestruida => Objetivos.Where(o => !o.EsMuro).Sum(o => o.vidaMax - o.vida);
        public float VidaTotal => Objetivos.Where(o => !o.EsMuro).Sum(o => o.vidaMax);

        /// <summary>Despliegue programado (como el de la máquina en los asedios).</summary>
        public void Programar(float t, string id, Vector2Int celda)
        {
            planIA.Add((t, id, celda));
            if (Estado == EstadoBatalla.Preparando) Estado = EstadoBatalla.EnCurso;
        }

        // ───────────────────────── preparación ─────────────────────────

        public void Iniciar(Catalogo catalogo, Base defensor, Partida atacante, Dictionary<string, int> ejercito, bool jugadorAtaca, int semilla)
        {
            cat = catalogo;
            rng = new System.Random(semilla);
            rngHab = new System.Random(semilla * 31 + 7);
            Defensor = defensor;
            Atacante = atacante;
            JugadorAtaca = jugadorAtaca;
            res = new ResultadoBatalla { jugadorAtaca = jugadorAtaca, baseTipo = defensor.tipo };

            var go = new GameObject("Base en batalla");
            go.transform.SetParent(transform, false);
            Vista = go.AddComponent<VistaCiudad>();
            Vista.MostrarIconos = false;
            Vista.MostrarHeroes = false;
            Vista.Iniciar(defensor, semilla);

            foreach (var kv in ejercito) if (kv.Value > 0) { Disponibles[kv.Key] = kv.Value; res.ejercito[kv.Key] = kv.Value; }
            res.civAtacante = atacante.civ;
            res.senorAtacante = atacante.senor;

            int T = Base.Tam;
            mapa = new Objetivo[T, T];
            agua = new bool[T, T];
            for (int x = 0; x < T; x++) for (int y = 0; y < T; y++) agua[x, y] = defensor.Agua(x, y);

            var dp = defensor.P;
            var botin = defensor.RepartoBotin(jugadorAtaca ? 0.2f : 0.15f, 0.6f);
            float modAlcance = dp.Mod("alcance");
            float modMuro = dp.Mod("vida:muro"), modDef = dp.Mod("vida:defensa"), modDanoDef = dp.Mod("dano:defensa");
            foreach (var e in defensor.edificios)
            {
                if (e.nivel <= 0) continue; // los que están en construcción no cuentan
                var t = defensor.T(e);
                var n = t.Nivel(e.nivel);
                float mv = t.EsMuro ? modMuro : t.EsDefensa ? modDef : 0;
                var o = new Objetivo
                {
                    e = e, t = t, x = e.x, y = e.y, tam = t.tamano,
                    vidaMax = n.vida * Mathf.Max(0.3f, 1f + mv),
                    dano = n.dano * (1f + modDanoDef),
                    centro = new Vector3(e.x + t.tamano * 0.5f, 0, e.y + t.tamano * 0.5f),
                    alcance = t.alcance * (1f + modAlcance),
                    alcanceMin = t.alcanceMin,
                    recarga = 0.5f + (float)rng.NextDouble() * 0.5f,
                };
                if (botin.TryGetValue(e.id, out var b)) o.botin = b;
                o.vida = o.vidaMax;
                Objetivos.Add(o);
                for (int i = 0; i < o.tam; i++)
                    for (int j = 0; j < o.tam; j++)
                        mapa[o.x + i, o.y + j] = o;
                if (!o.EsMuro) contables++;
                for (int r = 0; r < 4; r++) BotinTotal[r] += o.botin[r];
            }

            if (EsPuerto)
                foreach (var o in Objetivos)
                    for (int x = 0; x < T; x++) for (int y = 0; y < T; y++)
                            if (agua[x, y]) o.distAgua = Mathf.Min(o.distAgua, o.Distancia(new Vector3(x + 0.5f, 0, y + 0.5f)));

            prohibido = new bool[T, T];
            foreach (var o in Objetivos)
                for (int i = o.x - 1; i <= o.x + o.tam; i++)
                    for (int j = o.y - 1; j <= o.y + o.tam; j++)
                        if (i >= 0 && j >= 0 && i < T && j < T) prohibido[i, j] = true;
            if (EsPuerto) // en el puerto solo se despliega en el agua
                for (int x = 0; x < T; x++) for (int y = 0; y < T; y++) if (!agua[x, y]) prohibido[x, y] = true;

            if (HeroesDefienden) CrearGuardias(defensor);

            Estado = jugadorAtaca ? EstadoBatalla.Preparando : EstadoBatalla.EnCurso;
            if (!jugadorAtaca) PlanificarIA();
        }

        void CrearGuardias(Base b)
        {
            var dp = b.P;
            if (dp == null) return;
            var lista = Guardia.Defensores(b, Reloj.Ahora);
            for (int i = 0; i < lista.Count; i++)
            {
                var t = lista[i];
                var puesto = Guardia.Puesto(b, t, i);
                int nivel = dp.NivelTropa(t.id);
                float f = t.Factor(nivel);
                var u = new Unidad
                {
                    t = t, civ = b.Civ, nivel = nivel, pos = puesto, puesto = puesto, defensor = true, mira = Vector3.back,
                    vidaMax = t.vida * f * Mathf.Max(0.3f, 1f + dp.ModVida(t)),
                    dps = t.dano * f * Mathf.Max(0.3f, 1f + dp.ModDano(t)),
                    fase = (float)rng.NextDouble() * 6f, buscar = (float)rng.NextDouble() * 0.4f,
                };
                u.vida = u.vidaMax;
                u.go = ModeloTropa.Crear(t, b.Civ, transform);
                u.go.transform.position = puesto;
                u.go.transform.rotation = Quaternion.LookRotation(Vector3.back);
                u.cuerpo = u.go.transform.Find("Cuerpo");
                u.arma = u.go.GetComponentsInChildren<Transform>().FirstOrDefault(x => x.name == "Arma");
                if (u.arma != null) u.armaReposo = u.arma.localRotation;
                u.anim = u.go.GetComponentInChildren<Animador>();
                if (u.anim == null) u.bestia = u.go.GetComponentInChildren<AnimadorMontura>();
                Guardias.Add(u);
                res.guardias.Add(t.id);
            }
        }

        public bool PuedeDesplegar(int x, int y) =>
            x >= 0 && y >= 0 && x < Base.Tam && y < Base.Tam && !prohibido[x, y];

        public Color ColorZona(int x, int y) =>
            prohibido[x, y] ? (EsPuerto && !agua[x, y] && mapa[x, y] == null ? new Color(0.9f, 0.15f, 0.1f, 0.10f) : new Color(0.9f, 0.15f, 0.1f, 0.22f))
                            : new Color(1, 1, 1, 0.0f);

        // ───────────────────────── despliegue ─────────────────────────

        public bool Desplegar(string id, int cx, int cy)
        {
            if (Estado == EstadoBatalla.Terminada) return false;
            if (!Disponibles.TryGetValue(id, out int n) || n <= 0) return false;
            if (!PuedeDesplegar(cx, cy)) return false;
            var t = cat.Tropa(id);
            if (t == null) return false;
            Disponibles[id] = n - 1;
            res.usadas.TryGetValue(id, out int usadas);
            res.usadas[id] = usadas + 1;
            var u = CrearUnidad(t, new Vector3(cx + 0.5f, 0, cy + 0.5f), Atacante.NivelTropa(id));
            if (t.heroe) Heroes.Add(u);
            if (Estado == EstadoBatalla.Preparando) Estado = EstadoBatalla.EnCurso;
            return true;
        }

        Unidad CrearUnidad(TipoTropa t, Vector3 pos, int nivel, bool extra = false)
        {
            float f = t.Factor(nivel);
            var u = new Unidad
            {
                t = t, civ = CivAtacante, nivel = nivel, pos = pos, extra = extra,
                vidaMax = t.vida * f * Mathf.Max(0.3f, 1f + Atacante.ModVida(t)),
                dps = t.dano * f * Mathf.Max(0.3f, 1f + Atacante.ModDano(t)),
                desvio = new Vector3((float)rng.NextDouble() - 0.5f, 0, (float)rng.NextDouble() - 0.5f) * 0.45f,
                fase = (float)rng.NextDouble() * 6f,
            };
            u.vida = u.vidaMax;
            u.go = ModeloTropa.Crear(t, CivAtacante, transform);
            u.go.transform.position = pos;
            u.cuerpo = u.go.transform.Find("Cuerpo");
            u.arma = u.go.GetComponentsInChildren<Transform>().FirstOrDefault(x => x.name == "Arma");
            if (u.arma != null) u.armaReposo = u.arma.localRotation;
            u.anim = u.go.GetComponentInChildren<Animador>();
            if (u.anim == null) u.bestia = u.go.GetComponentInChildren<AnimadorMontura>();
            Unidades.Add(u);
            Efecto(pos + Vector3.up * 0.2f, agua[Celda(pos).x, Celda(pos).y] ? new Color(0.75f, 0.85f, 0.95f) : new Color(0.8f, 0.75f, 0.6f), 0.6f, 0.35f);
            return u;
        }

        static Vector2Int Celda(Vector3 p) => new Vector2Int(Mathf.Clamp(Mathf.FloorToInt(p.x), 0, Base.Tam - 1), Mathf.Clamp(Mathf.FloorToInt(p.z), 0, Base.Tam - 1));

        void PlanificarIA()
        {
            int T = Base.Tam;
            var celdas = new List<Vector2Int>();
            for (int x = 0; x < T; x++)
                for (int y = 0; y < T; y++)
                    if (PuedeDesplegar(x, y) && (EsPuerto ? y < 4 : (x < 3 || y < 3 || x > T - 4 || y > T - 4))) celdas.Add(new Vector2Int(x, y));
            if (celdas.Count == 0) return;
            int lados = 1 + rng.Next(3);
            var puntos = Enumerable.Range(0, lados).Select(_ => celdas[rng.Next(celdas.Count)]).ToList();
            float tiempo = 1.5f;
            var orden = Disponibles.OrderByDescending(kv =>
            {
                var t = cat.Tropa(kv.Key);
                return t.heroe ? 1 : t.objetivo == "defensas" ? 3 : t.objetivo == "muros" ? 2 : t.cura > 0 ? -1 : 0;
            }).ToList();
            foreach (var kv in orden)
            {
                for (int i = 0; i < kv.Value; i++)
                {
                    var p = puntos[(i + kv.Key.Length) % puntos.Count];
                    var c = celdas.OrderBy(q => (q - p).sqrMagnitude + rng.Next(6)).First();
                    planIA.Add((tiempo, kv.Key, c));
                    tiempo += 0.25f;
                }
                tiempo += 2.5f;
            }
        }

        // ───────────────────────── alquimia ─────────────────────────

        /// <summary>Lanza una poción en un punto del mapa (en cualquier sitio, también sobre los edificios).</summary>
        public bool LanzarPocion(string id, Vector3 punto)
        {
            if (Estado == EstadoBatalla.Terminada) return false;
            if (!Pociones.TryGetValue(id, out int n) || n <= 0) return false;
            var p = cat.Pocion(id);
            if (p == null) return false;
            punto.x = Mathf.Clamp(punto.x, 0, Base.Tam); punto.z = Mathf.Clamp(punto.z, 0, Base.Tam); punto.y = 0;
            Pociones[id] = n - 1;
            res.pocionesUsadas.TryGetValue(id, out int u);
            res.pocionesUsadas[id] = u + 1;
            if (Estado == EstadoBatalla.Preparando) Estado = EstadoBatalla.EnCurso;
            const float caida = 0.5f;
            var z = new Zona
            {
                p = p, f = p.Factor(Atacante.NivelTropa(id)), pos = punto, inicio = reloj + caida, siguiente = reloj + caida,
                desde = punto + new Vector3(-2.5f, 11f, -2.5f),
            };
            z.fin = z.inicio + Mathf.Max(p.efecto == "hielo" ? p.valor * z.f : p.duracion * (p.efecto == "fuego" ? 1f : 1f + (z.f - 1f) * 0.5f), 0.3f);
            // el frasco
            z.frasco = EfectosPocion.FrascoQueCae(p, transform);
            z.nueva = z.frasco != null;
            if (!z.nueva)
            {
                z.frasco = new GameObject("Frasco");
                z.frasco.transform.SetParent(transform, false);
                Visual.Esfera(z.frasco.transform, Vector3.zero, 0.55f, p.Color, 0.6f, p.Color * 0.8f);
                Visual.Cilindro(z.frasco.transform, new Vector3(0, 0.2f, 0), 0.2f, 0.3f, new Color(0.85f, 0.9f, 0.95f));
                Visual.Cilindro(z.frasco.transform, new Vector3(0, 0.48f, 0), 0.22f, 0.1f, new Color(0.45f, 0.3f, 0.15f));
            }
            Visual.QuitarSombras(z.frasco);
            z.frasco.transform.position = z.desde;
            zonas.Add(z);
            AlAviso?.Invoke(p.nombre);
            return true;
        }

        void ActualizarZonas(float dt)
        {
            for (int i = zonas.Count - 1; i >= 0; i--)
            {
                var z = zonas[i];
                if (reloj < z.inicio)
                {
                    float k = 1f - (z.inicio - reloj) / 0.5f;
                    if (z.frasco != null)
                    {
                        z.frasco.transform.position = Vector3.Lerp(z.desde, z.pos + Vector3.up * 0.3f, k * k);
                        z.frasco.transform.Rotate(z.nueva ? new Vector3(0.3f, 0.2f, 1f) : Vector3.forward, 540 * dt);
                    }
                    continue;
                }
                if (!z.activa) Activar(z);
                var p = z.p;
                float r = p.radio;
                switch (p.efecto)
                {
                    case "fuego":
                        while (z.golpes < 4 && reloj >= z.siguiente)
                        {
                            z.golpes++;
                            z.siguiente += 0.3f;
                            foreach (var o in Objetivos)
                                if (!o.destruido && o.Distancia(z.pos) <= r) Danar(o, p.valor * z.f / 4f * (o.EsMuro ? 0.3f : 1f), null, "pocion:" + p.id);
                            var d = new Vector3((float)rngHab.NextDouble() - 0.5f, 0, (float)rngHab.NextDouble() - 0.5f) * r;
                            if (z.nueva) ModeloProyectil.Estallido(transform, z.pos + d * 0.8f, 0.7f);
                            else
                            {
                                Efecto(z.pos + d + Vector3.up * 0.5f, new Color(1f, 0.5f, 0.1f), r * 1.1f, 0.4f);
                                Efecto(z.pos + Vector3.up * 0.15f, new Color(1f, 0.75f, 0.2f), r * 2f, 0.35f, true);
                            }
                        }
                        break;
                    case "cura":
                        foreach (var u in Unidades)
                            if (!u.muerta && Dist2D(u.pos, z.pos) <= r) u.vida = Mathf.Min(u.vidaMax, u.vida + u.vidaMax * p.valor * z.f * dt);
                        break;
                    case "furia":
                        foreach (var u in Unidades)
                            if (!u.muerta && Dist2D(u.pos, z.pos) <= r)
                            {
                                if (reloj >= u.furiaHasta) u.furia = 0;
                                u.furiaHasta = Mathf.Max(u.furiaHasta, reloj + 0.3f);
                                u.furia = Mathf.Max(u.furia, p.valor * z.f);
                            }
                        break;
                    case "niebla":
                        foreach (var u in Unidades)
                            if (!u.muerta && Dist2D(u.pos, z.pos) <= r) u.ocultoHasta = reloj + 0.25f;
                        break;
                }
                if (reloj >= z.fin && (p.efecto != "fuego" || z.golpes >= 4))
                {
                    if (z.aro != null)
                    {
                        if (z.nueva) EfectosPocion.Terminar(z.aro);
                        else z.aro.AddComponent<Desvanecer>().Iniciar(0.4f, false);
                    }
                    zonas.RemoveAt(i);
                }
            }
        }

        void Activar(Zona z)
        {
            z.activa = true;
            if (z.frasco != null) Destroy(z.frasco);
            var p = z.p;
            var c = p.Color;
            if (z.nueva)
            {
                EfectosPocion.Romper(p, z.pos, transform);
                z.aro = EfectosPocion.Zona(p, z.pos, p.radio, z.fin - reloj, transform);
                if (p.efecto == "acido") z.aro = null;      // se apaga sola
            }
            else
            {
                Efecto(z.pos + Vector3.up * 0.4f, Color.Lerp(c, Color.white, 0.3f), 1.6f, 0.3f);
                Efecto(z.pos + Vector3.up * 0.1f, c, p.radio * 2f, 0.5f, true);
            }
            // la zona, un disco del color de la poción mientras dura
            if (p.efecto != "acido" && !z.nueva)
            {
                z.aro = Visual.Primitiva(PrimitiveType.Cylinder, transform, z.pos + Vector3.up * 0.06f, new Vector3(p.radio * 2f, 0.02f, p.radio * 2f), c);
                z.aro.GetComponent<Renderer>().sharedMaterial = Visual.MatTransparente(new Color(c.r, c.g, c.b, p.efecto == "niebla" ? 0.4f : 0.28f));
                z.aro.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                if (p.efecto == "niebla" || p.efecto == "cura")
                    for (int k = 0; k < 7; k++)
                    {
                        var d = new Vector3((float)rngHab.NextDouble() - 0.5f, 0, (float)rngHab.NextDouble() - 0.5f) * p.radio * 1.3f;
                        float tn = 1.2f + (float)rngHab.NextDouble() * 1.0f;
                        var nube = Visual.Primitiva(PrimitiveType.Sphere, transform, z.pos + d + Vector3.up * 0.45f, new Vector3(tn, tn * 0.55f, tn), c);
                        nube.GetComponent<Renderer>().sharedMaterial = Visual.MatTransparente(new Color(c.r, c.g, c.b, 0.25f));
                        nube.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                        nube.AddComponent<Desvanecer>().Iniciar(z.fin - reloj + 0.3f, false);
                    }
            }
            switch (p.efecto)
            {
                case "hielo":
                    foreach (var o in Objetivos)
                        if (!o.destruido && o.EsDefensa && o.Distancia(z.pos) <= p.radio)
                        {
                            o.heladoHasta = reloj + p.valor * z.f;
                            o.blanco = null;
                            if (z.nueva && EfectosPocion.Hielo(transform, o.centro, o.tam, p.valor * z.f) != null) continue;
                            var hielo = Visual.Primitiva(PrimitiveType.Cube, transform, o.centro + Vector3.up * 1.2f, new Vector3(o.tam * 0.85f, 2.6f, o.tam * 0.85f), c);
                            hielo.GetComponent<Renderer>().sharedMaterial = Visual.MatTransparente(new Color(0.75f, 0.92f, 1f, 0.45f));
                            hielo.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                            hielo.AddComponent<Desvanecer>().Iniciar(p.valor * z.f, false);
                        }
                    break;
                case "acido":
                    foreach (var o in Objetivos)
                        if (!o.destruido && o.Distancia(z.pos) <= p.radio)
                        {
                            float frac = Mathf.Min(0.8f, p.valor * z.f * (o.EsMuro ? 4f : 1f));
                            Danar(o, o.vidaMax * frac, null, "pocion:" + p.id);
                            if (z.nueva) ModeloProyectil.Corroer(transform, o.centro, o.tam, c);
                        }
                    for (int k = 0; k < 6 && !z.nueva; k++)
                    {
                        var d = new Vector3((float)rngHab.NextDouble() - 0.5f, 0, (float)rngHab.NextDouble() - 0.5f) * p.radio * 1.5f;
                        Efecto(z.pos + d + Vector3.up * 0.2f, c, 1.4f, 0.7f);
                    }
                    break;
            }
        }

        // ───────────────────────── habilidades de los héroes ─────────────────────────

        public bool PuedeUsarHabilidad(Unidad h) => h != null && !h.muerta && !h.habilidadUsada && h.t.habilidad != null && Estado == EstadoBatalla.EnCurso;

        public bool UsarHabilidad(Unidad h)
        {
            if (!PuedeUsarHabilidad(h)) return false;
            var hb = h.t.habilidad;
            h.habilidadUsada = true;
            float f = 1f + 0.06f * (h.nivel - 1); // la habilidad crece con el nivel del héroe
            float radio = Mathf.Max(hb.radio, 0.1f);
            var cerca = Unidades.Where(a => !a.muerta && Dist2D(a.pos, h.pos) <= radio).ToList();
            switch (hb.tipo)
            {
                case "escudo":
                    foreach (var a in cerca)
                    {
                        a.escudoHasta = reloj + hb.duracion; a.escudo = Mathf.Clamp01(hb.valor);
                        a.vida = Mathf.Min(a.vidaMax, a.vida + a.vidaMax * hb.cura * f);
                    }
                    Efecto(h.pos + Vector3.up * 0.3f, new Color(0.95f, 0.85f, 0.4f), radio * 2f, 0.6f, true);
                    break;
                case "furia":
                    foreach (var a in cerca) { a.furiaHasta = reloj + hb.duracion; a.furia = hb.valor * f; }
                    h.roboVida = hb.roboVida;
                    Efecto(h.pos + Vector3.up * 0.3f, new Color(1f, 0.35f, 0.2f), radio * 2f, 0.6f, true);
                    break;
                case "curar":
                    foreach (var a in cerca) a.vida = Mathf.Min(a.vidaMax, a.vida + a.vidaMax * hb.cura * f);
                    Efecto(h.pos + Vector3.up * 0.3f, new Color(0.4f, 1f, 0.6f), radio * 2f, 0.6f, true);
                    break;
                case "golpe":
                    {
                        var o = h.objetivo != null && !h.objetivo.destruido ? h.objetivo : Objetivos.Where(x => !x.destruido && !x.EsMuro).OrderBy(x => x.Distancia(h.pos)).FirstOrDefault();
                        if (o != null)
                        {
                            Danar(o, hb.valor * f, null, "hab:" + h.t.id);
                            if (hb.radio > 0)
                                foreach (var v in Objetivos) if (v != o && !v.destruido && v.Distancia(o.centro) <= hb.radio + o.tam * 0.5f) Danar(v, hb.valor * f * 0.5f, null, "hab:" + h.t.id);
                            Efecto(o.centro + Vector3.up * 0.6f, new Color(1f, 0.9f, 0.5f), o.tam * 1.4f, 0.5f);
                        }
                        break;
                    }
                case "lluvia":
                    {
                        var o = h.objetivo != null && !h.objetivo.destruido ? h.objetivo : Objetivos.Where(x => !x.destruido && !x.EsMuro).OrderBy(x => x.Distancia(h.pos)).FirstOrDefault();
                        if (o != null)
                        {
                            var centro = o.centro;
                            for (int i = 0; i < 14; i++)
                            {
                                var dest = centro + new Vector3((float)rngHab.NextDouble() - 0.5f, 0, (float)rngHab.NextDouble() - 0.5f) * radio * 1.6f;
                                Disparar(dest + new Vector3(-2f, 9f, -2f), dest, null, null, 0, 0, 0, false, h.Naval && h.t.id != "mehran" ? ProyectilDe(h.t) : h.t.id == "mehran" ? "fuego" : ProyectilDe(h.t), null, 18f + i);
                            }
                            foreach (var v in Objetivos) if (!v.destruido && v.Distancia(centro) <= radio) Danar(v, hb.valor * f, null, "hab:" + h.t.id);
                            Efecto(centro + Vector3.up * 0.2f, new Color(1f, 0.6f, 0.2f), radio * 2f, 0.6f, true);
                        }
                        break;
                    }
                case "invocar":
                    {
                        var t = cat.Tropa(hb.invoca);
                        if (t != null)
                        {
                            int nivel = Atacante.NivelTropa(t.id);
                            for (int i = 0; i < Mathf.Max(1, hb.cantidad); i++)
                            {
                                var p = h.pos + new Vector3((float)rngHab.NextDouble() - 0.5f, 0, (float)rngHab.NextDouble() - 0.5f) * 2f * radio;
                                if (!t.naval && !t.anfibio && EsPuerto && agua[Celda(p).x, Celda(p).y]) p = PuntoDeCosta(p);
                                CrearUnidad(t, p, nivel, true);
                            }
                        }
                        break;
                    }
            }
            AlAviso?.Invoke(h.t.nombre + ": " + hb.nombre);
            return true;
        }

        // ───────────────────────── bucle ─────────────────────────

        void Update()
        {
            for (int k = 0; k < Mathf.Max(1, PasosPorFrame); k++)
            {
                if (Estado != EstadoBatalla.EnCurso) return;
                Paso(PasoFijo > 0 ? PasoFijo : Mathf.Min(Time.deltaTime, 0.1f));
            }
        }

        void Paso(float dt)
        {
            reloj += dt;
            TiempoRestante -= dt;

            for (int i = planIA.Count - 1; i >= 0; i--)
                if (reloj >= planIA[i].t)
                {
                    var p = planIA[i];
                    planIA.RemoveAt(i);
                    Desplegar(p.id, p.celda.x, p.celda.y);
                }
            // la máquina usa las habilidades cuando el héroe está herido o al rato de llegar
            if (!JugadorAtaca || AutoHabilidades)
                foreach (var h in Heroes)
                    if (PuedeUsarHabilidad(h) && (h.vida < h.vidaMax * 0.55f || (h.objetivo != null && h.objetivo.Distancia(h.pos) < h.t.alcance + 1.5f && rng.NextDouble() < dt * 0.2)))
                        UsarHabilidad(h);

            ActualizarZonas(dt);
            for (int i = 0; i < Unidades.Count; i++) { var u = Unidades[i]; if (!u.muerta) ActualizarUnidad(u, dt); }
            foreach (var g in Guardias) if (!g.muerta) ActualizarGuardia(g, dt);
            foreach (var u in Unidades)
                if (!u.muerta && u.Naval && u.t.clase != "transporte") { NavalTotal += dt; if (u.ociosa || u.objetivo == null) NavalOcioso += dt; }
            foreach (var o in Objetivos) if (!o.destruido && o.EsDefensa) ActualizarDefensa(o, dt);
            ActualizarProyectiles(dt);
            AnimarUnidades(dt);

            for (int i = Unidades.Count - 1; i >= 0; i--)
                if (Unidades[i].muerta && Unidades[i].go == null && !Heroes.Contains(Unidades[i])) Unidades.RemoveAt(i);

            bool activas = Unidades.Any(u => !u.muerta && !u.ociosa);
            bool quedan = Disponibles.Values.Any(v => v > 0) || planIA.Count > 0 || zonas.Count > 0;
            if (TiempoRestante <= 0 || destruidos >= contables || (!activas && !quedan && proyectiles.Count == 0))
                Terminar();
        }

        /// <summary>En la prueba automática, el jugador usa las habilidades como la máquina.</summary>
        public bool AutoHabilidades;

        /// <summary>Una línea del ejército atacante: cuántas trajo, cuántas quedan por desplegar, cuántas luchan y cuántas han caído.</summary>
        public struct FilaEjercito
        {
            public TipoTropa t;
            public int total, reserva, campo, caidas;
        }

        /// <summary>El ejército del atacante tipo por tipo (también las tropas que desembarcan de los transportes).</summary>
        public List<FilaEjercito> ResumenAtacante()
        {
            var filas = new List<FilaEjercito>();
            var vistos = new HashSet<string>();
            foreach (var kv in res.ejercito)
            {
                var t = cat.Tropa(kv.Key);
                if (t == null) continue;
                vistos.Add(t.id);
                Disponibles.TryGetValue(t.id, out int quedan);
                res.perdidas.TryGetValue(t.id, out int caidas);
                filas.Add(new FilaEjercito { t = t, total = kv.Value, reserva = quedan, caidas = caidas, campo = Unidades.Count(u => u.t == t && !u.muerta && !u.extra) });
            }
            foreach (var g in Unidades.Where(u => !u.extra && !vistos.Contains(u.t.id)).GroupBy(u => u.t))
            {
                res.perdidas.TryGetValue(g.Key.id, out int caidas);
                filas.Add(new FilaEjercito { t = g.Key, total = g.Count(), campo = g.Count(u => !u.muerta), caidas = caidas });
            }
            return filas;
        }

        public void Terminar()
        {
            if (Estado == EstadoBatalla.Terminada) return;
            Estado = EstadoBatalla.Terminada;
            res.estrellas = Estrellas;
            res.porcentaje = Porcentaje;
            res.centroDestruido = CentroDestruido;
            for (int r = 0; r < 4; r++) res.botin[r] = Mathf.FloorToInt(Botin[r]);
            Resultado = res;
            AlTerminar?.Invoke(res);
        }

        // ───────────────────────── tropas ─────────────────────────

        static float Dist2D(Vector3 a, Vector3 b) { a.y = b.y = 0; return Vector3.Distance(a, b); }

        bool Alcanzable(Unidad u, Objetivo o) => !u.Naval || o.distAgua <= u.t.alcance + 0.2f;

        Objetivo ElegirObjetivo(Unidad u)
        {
            IEnumerable<Objetivo> vivos = Objetivos.Where(o => !o.destruido && Alcanzable(u, o));
            IEnumerable<Objetivo> pref = null;
            switch (u.t.objetivo)
            {
                case "defensas": pref = vivos.Where(o => o.EsDefensa); break;
                case "recursos": pref = vivos.Where(o => o.EsRecurso); break;
                case "muros":
                    {
                        // solo las murallas que se interponen: las que están más cerca que el edificio más cercano
                        var ed = vivos.Where(o => !o.EsMuro).OrderBy(o => o.Distancia(u.pos)).FirstOrDefault();
                        float dEd = ed != null ? ed.Distancia(u.pos) : float.MaxValue;
                        pref = vivos.Where(o => o.EsMuro && o.Distancia(u.pos) < dEd - 0.5f);
                        break;
                    }
            }
            Objetivo mejor = null;
            if (pref != null) mejor = pref.OrderBy(o => o.Distancia(u.pos)).FirstOrDefault();
            if (mejor == null) mejor = vivos.Where(o => !o.EsMuro).OrderBy(o => o.Distancia(u.pos)).FirstOrDefault();
            return mejor;
        }

        float Velocidad(Unidad u) => u.t.velocidad * (u.Lenta(reloj) ? u.factorLento : 1f) * (reloj < u.furiaHasta ? 1.3f : 1f);

        void ActualizarUnidad(Unidad u, float dt)
        {
            u.recarga -= dt;
            u.golpe = Mathf.Max(0, u.golpe - dt * 4f);
            float vel = Velocidad(u);

            if (u.t.cura > 0) { ActualizarCurandero(u, dt, vel); return; }
            if (u.t.clase == "transporte") { ActualizarTransporte(u, dt, vel); return; }
            if (Guardias.Count > 0 && PelearConGuardia(u, dt, vel)) return;

            if (u.objetivo == null || u.objetivo.destruido)
            {
                u.objetivo = ElegirObjetivo(u);
                u.bloqueo = null;
                u.ruta = null;
                u.ociosa = u.objetivo == null;
                if (u.objetivo == null) return;
            }

            float alcance = Mathf.Max(u.t.alcance, 0.6f);
            if (u.objetivo.Distancia(u.pos) <= alcance + 0.25f)
            {
                Atacar(u, u.objetivo);
                return;
            }
            if (u.Vuela)
            {
                // lo que vuela va en línea recta, por encima de las murallas
                var dir = PuntoDe(u.objetivo, u.pos) - u.pos; dir.y = 0;
                u.pos += dir.normalized * Mathf.Min(vel * dt, dir.magnitude);
                if (dir.sqrMagnitude > 0.0001f) u.mira = dir.normalized;
                u.fase += dt * vel * 6f;
                return;
            }
            if (u.bloqueo != null)
            {
                if (u.bloqueo.destruido) { u.bloqueo = null; u.ruta = null; }
                else { Atacar(u, u.bloqueo); return; }
            }
            if (u.ruta == null || u.paso >= u.ruta.Count)
            {
                if (u.esperaRuta > 0) { u.esperaRuta -= dt; return; }
                var meta = u.objetivo;
                u.ruta = Ruta(u, p => meta.Distancia(p), meta, alcance + 0.2f);
                u.paso = 0;
                if (u.ruta == null)
                {
                    u.esperaRuta = 0.5f;
                    if (u.Naval) { u.objetivo = null; u.ociosa = true; } // un barco no llega: busca otra cosa
                    return;
                }
                if (u.ruta.Count == 0)
                {
                    var dir = PuntoDe(u.objetivo, u.pos) - u.pos; dir.y = 0;
                    if (!u.Naval || agua[Celda(u.pos + dir.normalized * 0.3f).x, Celda(u.pos + dir.normalized * 0.3f).y])
                        u.pos += dir.normalized * Mathf.Min(vel * dt, dir.magnitude);
                    if (dir.sqrMagnitude > 0.0001f) u.mira = dir.normalized;
                    u.fase += dt * vel * 6f;
                    u.ruta = null;
                    return;
                }
            }
            Avanzar(u, dt, vel);
        }

        void Avanzar(Unidad u, float dt, float vel)
        {
            var celda = u.ruta[u.paso];
            var ocupa = mapa[celda.x, celda.y];
            if (ocupa != null && !ocupa.destruido && ocupa != u.objetivo)
            {
                u.bloqueo = ocupa;
                return;
            }
            var destino = new Vector3(celda.x + 0.5f, 0, celda.y + 0.5f) + (u.paso == u.ruta.Count - 1 ? u.desvio : u.desvio * 0.5f);
            var d = destino - u.pos;
            d.y = 0;
            float paso = vel * dt;
            if (d.magnitude <= paso) { u.pos = destino; u.paso++; }
            else u.pos += d.normalized * paso;
            if (d.sqrMagnitude > 0.0001f) u.mira = d.normalized;
            u.fase += dt * vel * 6f;
        }

        /// <summary>El transporte navega hasta la orilla más cercana, desembarca su carga y se retira.</summary>
        void ActualizarTransporte(Unidad u, float dt, float vel)
        {
            if (u.descargado) return;
            if (u.puntoCosta == null)
            {
                u.puntoCosta = CeldaDeCosta(u.pos);
                if (u.puntoCosta == null) { u.ociosa = true; return; }
                var meta = new Vector3(u.puntoCosta.Value.x + 0.5f, 0, u.puntoCosta.Value.y + 0.5f);
                u.ruta = Ruta(u, p => Dist2D(p, meta), null, 0.6f);
                u.paso = 0;
            }
            var objetivo = new Vector3(u.puntoCosta.Value.x + 0.5f, 0, u.puntoCosta.Value.y + 0.5f);
            if (u.ruta != null && u.paso < u.ruta.Count) { Avanzar(u, dt, vel); return; }
            if (Dist2D(u.pos, objetivo) > 0.4f && u.ruta != null && u.ruta.Count > 0)
            {
                var d = objetivo - u.pos; d.y = 0;
                u.pos += d.normalized * Mathf.Min(vel * dt, d.magnitude);
                return;
            }
            // desembarco
            u.descargado = true;
            var t = cat.Tropa(u.t.carga);
            if (t != null)
            {
                var tierra = PuntoDeCosta(u.pos);
                for (int i = 0; i < u.t.cargaN; i++)
                {
                    var p = tierra + new Vector3((float)rng.NextDouble() - 0.5f, 0, (float)rng.NextDouble() - 0.5f) * 1.2f;
                    var c = Celda(p);
                    if (agua[c.x, c.y] || (mapa[c.x, c.y] != null && !mapa[c.x, c.y].destruido)) p = tierra;
                    CrearUnidad(t, p, u.nivel, true);
                }
            }
            u.ociosa = true;
            u.retirada = true;
            if (u.go != null) { var g = u.go; u.go = null; Destroy(g, 0.05f); }
            u.muerta = true; // se retira: no cuenta como pérdida
        }

        /// <summary>La casilla de agua con tierra libre al lado más cercana.</summary>
        Vector2Int? CeldaDeCosta(Vector3 desde)
        {
            int T = Base.Tam;
            Vector2Int? mejor = null;
            float md = float.MaxValue;
            for (int x = 0; x < T; x++)
                for (int y = 0; y < T; y++)
                {
                    if (!agua[x, y]) continue;
                    bool costa = false;
                    for (int d = 0; d < 4 && !costa; d++)
                    {
                        int nx = x + DX[d], ny = y + DY[d];
                        if (nx >= 0 && ny >= 0 && nx < T && ny < T && !agua[nx, ny] && mapa[nx, ny] == null) costa = true;
                    }
                    if (!costa) continue;
                    // prefiere la orilla cercana a los edificios
                    float dist = Dist2D(desde, new Vector3(x + 0.5f, 0, y + 0.5f));
                    if (dist < md) { md = dist; mejor = new Vector2Int(x, y); }
                }
            return mejor;
        }

        Vector3 PuntoDeCosta(Vector3 p)
        {
            int T = Base.Tam;
            var c = Celda(p);
            for (int r = 1; r < T; r++)
                for (int dx = -r; dx <= r; dx++)
                    for (int dy = -r; dy <= r; dy++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) != r) continue;
                        int x = c.x + dx, y = c.y + dy;
                        if (x < 0 || y < 0 || x >= T || y >= T || agua[x, y]) continue;
                        if (mapa[x, y] != null && !mapa[x, y].destruido) continue;
                        return new Vector3(x + 0.5f, 0, y + 0.5f);
                    }
            return p;
        }

        void ActualizarCurandero(Unidad u, float dt, float vel)
        {
            if (u.aliado == null || u.aliado.muerta || u.recarga < -2f)
            {
                var candidatos = Unidades.Where(a => !a.muerta && a != u && a.t.cura <= 0 && !a.Naval).ToList();
                u.aliado = candidatos.OrderBy(a => (a.vida / a.vidaMax) * 10f + Dist2D(a.pos, u.pos) * 0.15f).FirstOrDefault();
                u.recarga = Mathf.Max(u.recarga, 0);
            }
            if (u.aliado == null) { u.ociosa = !Unidades.Any(a => !a.muerta && a.t.cura <= 0); return; }
            u.ociosa = false;
            float d = Dist2D(u.aliado.pos, u.pos);
            if (d > u.t.alcance * 0.8f)
            {
                var dir = (u.aliado.pos - u.pos); dir.y = 0;
                var sig = u.pos + dir.normalized * Mathf.Min(vel * dt, d);
                if (!EsPuerto || !agua[Celda(sig).x, Celda(sig).y]) u.pos = sig;
                u.mira = dir.normalized;
                u.fase += dt * vel * 6f;
            }
            if (u.recarga <= 0 && d <= u.t.alcance)
            {
                u.recarga = u.t.cadencia;
                bool alguien = false;
                float cura = u.t.cura * u.t.Factor(u.nivel);
                foreach (var a in Unidades)
                {
                    if (a.muerta || a.t.cura > 0 || Dist2D(a.pos, u.aliado.pos) > Mathf.Max(1f, u.t.salpicadura)) continue;
                    if (a.vida < a.vidaMax) alguien = true;
                    a.vida = Mathf.Min(a.vidaMax, a.vida + cura * u.t.cadencia);
                }
                if (alguien)
                {
                    u.golpe = 1f;
                    u.anim?.Golpe(u.t.cadencia);
                    Efecto(u.aliado.pos + Vector3.up * 0.4f, new Color(0.4f, 1f, 0.6f), Mathf.Max(1f, u.t.salpicadura) * 1.6f, 0.35f, true);
                }
            }
        }

        float Aura(Unidad u)
        {
            float a = 0;
            foreach (var h in Heroes)
                if (!h.muerta && h != u && h.t.auraDano > 0 && Dist2D(h.pos, u.pos) <= h.t.auraRadio) a = Mathf.Max(a, h.t.auraDano);
            return a;
        }

        string ProyectilDe(TipoTropa t)
        {
            if (t.forma == "sirena") return "canto";
            var propio = ModeloProyectil.De(t);
            if (propio != null && ModeloProyectil.Hay) return propio;
            if (t.arma == "baston" || t.arma == "fuego" || t.id.Contains("Fuego") || t.forma == "serpiente" || t.id == "mehran") return "fuego";
            if (t.naval && t.salpicadura > 0) return "piedra";
            if (t.arma == "jabalina") return "jabalina";
            return "flecha";
        }

        void Atacar(Unidad u, Objetivo o)
        {
            var dir = o.centro - u.pos; dir.y = 0;
            if (dir.sqrMagnitude > 0.001f) u.mira = dir.normalized;
            u.anim?.Combate(u.recarga, u.t.cadencia);
            if (u.recarga > 0) return;
            u.recarga = u.t.cadencia;
            u.golpe = 1f;
            u.anim?.Golpe(u.t.cadencia);
            u.bestia?.Atacar(u.t.cadencia);
            float dano = u.dps * u.t.cadencia * (1f + Aura(u) + (reloj < u.furiaHasta ? u.furia : 0));
            if (o.EsMuro) dano *= u.t.multMuros * (1f + Atacante.Mod("danoMuros"));
            if (o.EsRecurso) dano *= u.t.multRecursos;
            if (u.roboVida > 0 && reloj < u.furiaHasta) u.vida = Mathf.Min(u.vidaMax, u.vida + dano * u.roboVida);
            if (u.t.Distancia)
            {
                var punto = PuntoDe(o, u.pos);
                float alto = u.Vuela ? 1.8f : 0.6f * ModeloTropa.EscalaDe(u.t);
                Disparar(u.pos + Vector3.up * alto, punto + Vector3.up * 0.5f, null, o, dano, u.t.salpicadura, 0, false, ProyectilDe(u.t), u,
                         u.Naval && u.t.salpicadura > 0 ? 10f : 14f);
            }
            else
            {
                Danar(o, dano, u);
                if (u.t.salpicadura > 0)
                    foreach (var v in Objetivos)
                        if (v != o && !v.destruido && v.Distancia(u.pos + u.mira * u.t.alcance) <= u.t.salpicadura) Danar(v, dano * 0.6f, u);
            }
        }

        static Vector3 PuntoDe(Objetivo o, Vector3 desde)
        {
            return new Vector3(Mathf.Clamp(desde.x, o.x + 0.3f, o.x + o.tam - 0.3f), 0, Mathf.Clamp(desde.z, o.y + 0.3f, o.y + o.tam - 0.3f));
        }

        void Danar(Objetivo o, float dano, Unidad autor = null, string fuente = null)
        {
            if (o.destruido || dano <= 0) return;
            float antes = o.vida;
            o.vida = Mathf.Max(0, o.vida - dano);
            // el daño real (lo que se quita de vida) se apunta a quien lo hizo; a los muros se cuenta sin el multiplicador
            float hecho = antes - o.vida;
            if (o.EsMuro && autor != null && autor.t.multMuros > 1) hecho /= autor.t.multMuros;
            string quien = fuente ?? autor?.t.id;
            if (quien != null) { DanoPor.TryGetValue(quien, out float d); DanoPor[quien] = d + hecho; }
            if (autor != null && autor.Naval) DanoNavalMinuto[Mathf.Clamp((int)(reloj / 60f), 0, 2)] += hecho;
            float frac = (antes - o.vida) / o.vidaMax;
            for (int r = 0; r < 4; r++)
            {
                float b = o.vida <= 0 ? o.botin[r] - o.tomado[r] : Mathf.Min(o.botin[r] * frac, o.botin[r] - o.tomado[r]);
                o.tomado[r] += b;
                Botin[r] += b;
            }
            if (o.vida <= 0) Destruir(o);
        }

        void Destruir(Objetivo o)
        {
            o.destruido = true;
            o.blanco = null;
            Vista.Destruidos.Add(o.e.id);
            Vista.Refrescar(o.e);
            if (ModeloProyectil.Hay) ModeloProyectil.Derrumbe(transform, o.centro, o.tam, o.EsMuro);
            else Efecto(o.centro + Vector3.up * 0.5f, new Color(0.45f, 0.42f, 0.4f), o.tam * 1.3f, 0.8f);
            if (!o.EsMuro)
            {
                destruidos++;
                Porcentaje = contables == 0 ? 100 : 100f * destruidos / contables;
                if (o.t.EsCentro) CentroDestruido = true;
                int est = 0;
                if (Porcentaje >= 50) est++;
                if (CentroDestruido) est++;
                if (destruidos >= contables) est++;
                Estrellas = est;
            }
            foreach (var u in Unidades) { if (o.EsMuro && u.bloqueo == null) u.esperaRuta = 0; if (u.Naval && u.ociosa) u.ociosa = false; }
        }

        // ───────────────────────── rutas (A*) ─────────────────────────

        List<Vector2Int> Ruta(Unidad u, Func<Vector3, float> distMeta, Objetivo meta, float alcance)
        {
            var ini = Celda(u.pos);
            var ruta = AEstrella(ini, u, distMeta, meta, alcance, false);
            if (ruta == null && !u.Naval) ruta = AEstrella(ini, u, distMeta, meta, alcance, true);
            return ruta;
        }

        readonly float[] coste = new float[Base.Tam * Base.Tam];
        readonly int[] previo = new int[Base.Tam * Base.Tam];
        readonly bool[] cerrado = new bool[Base.Tam * Base.Tam];
        static readonly int[] DX = { 1, -1, 0, 0, 1, 1, -1, -1 };
        static readonly int[] DY = { 0, 0, 1, -1, 1, -1, 1, -1 };

        /// <summary>
        /// A* sobre la rejilla. Los muros se pueden atravesar (rompiéndolos) con un coste alto.
        /// Con «forzar», también los demás edificios, por si la meta está encerrada.
        /// Los barcos solo navegan por el agua y las tropas de a pie no entran en ella; lo anfibio va por los dos.
        /// </summary>
        List<Vector2Int> AEstrella(Vector2Int ini, Unidad u, Func<Vector3, float> distMeta, Objetivo meta, float alcance, bool forzar)
        {
            int T = Base.Tam;
            for (int i = 0; i < coste.Length; i++) { coste[i] = float.MaxValue; previo[i] = -1; cerrado[i] = false; }
            var abiertos = new MonticuloMin();
            int s = ini.y * T + ini.x;
            coste[s] = 0;
            abiertos.Meter(s, H(ini.x, ini.y, distMeta, alcance));
            int expandidos = 0;
            while (abiertos.Cuenta > 0)
            {
                int c = abiertos.Sacar();
                if (cerrado[c]) continue;
                cerrado[c] = true;
                int cx = c % T, cy = c / T;
                if (distMeta(new Vector3(cx + 0.5f, 0, cy + 0.5f)) <= alcance && (!u.Naval || agua[cx, cy]))
                {
                    var r = new List<Vector2Int>();
                    for (int k = c; k != s && k >= 0; k = previo[k]) r.Add(new Vector2Int(k % T, k / T));
                    r.Reverse();
                    return r;
                }
                if (++expandidos > T * T * 2) break;
                for (int d = 0; d < 8; d++)
                {
                    int nx = cx + DX[d], ny = cy + DY[d];
                    if (nx < 0 || ny < 0 || nx >= T || ny >= T) continue;
                    float extra = CosteCelda(nx, ny, u, meta, forzar);
                    if (extra < 0) continue;
                    if (d >= 4 && (CosteCelda(cx + DX[d], cy, u, meta, forzar) != 0 || CosteCelda(cx, cy + DY[d], u, meta, forzar) != 0)) continue;
                    int n = ny * T + nx;
                    float g = coste[c] + (d >= 4 ? 1.414f : 1f) + extra;
                    if (g < coste[n])
                    {
                        coste[n] = g;
                        previo[n] = c;
                        abiertos.Meter(n, g + H(nx, ny, distMeta, alcance));
                    }
                }
            }
            return null;
        }

        /// <summary>0 = libre, &gt;0 = hay que romper algo, &lt;0 = no se puede pasar.</summary>
        float CosteCelda(int x, int y, Unidad u, Objetivo meta, bool forzar)
        {
            if (u.Naval) return agua[x, y] ? 0 : -1;
            if (agua[x, y] && !u.t.anfibio) return -1;
            var o = mapa[x, y];
            if (o == null || o.destruido) return 0;
            if (u.defensor) return forzar ? (o.EsMuro ? 4f : 20f) : -1;   // los suyos: los rodea (si no hay más remedio, pasa)
            if (o == meta) return -1;
            if (o.EsMuro) return CosteMuro * (0.5f + o.vida / 1000f);
            return forzar ? 25f : -1;
        }

        static float H(int x, int y, Func<Vector3, float> distMeta, float alcance) => Mathf.Max(0, distMeta(new Vector3(x + 0.5f, 0, y + 0.5f)) - alcance);

        class MonticuloMin
        {
            readonly List<(int id, float p)> d = new List<(int, float)>();
            public int Cuenta => d.Count;
            public void Meter(int id, float p)
            {
                d.Add((id, p));
                int i = d.Count - 1;
                while (i > 0)
                {
                    int pa = (i - 1) / 2;
                    if (d[pa].p <= d[i].p) break;
                    (d[pa], d[i]) = (d[i], d[pa]);
                    i = pa;
                }
            }
            public int Sacar()
            {
                var r = d[0].id;
                d[0] = d[d.Count - 1];
                d.RemoveAt(d.Count - 1);
                int i = 0;
                while (true)
                {
                    int l = i * 2 + 1, m = i;
                    if (l < d.Count && d[l].p < d[m].p) m = l;
                    if (l + 1 < d.Count && d[l + 1].p < d[m].p) m = l + 1;
                    if (m == i) break;
                    (d[m], d[i]) = (d[i], d[m]);
                    i = m;
                }
                return r;
            }
        }

        // ───────────────────────── los héroes del defensor ─────────────────────────

        /// <summary>Si el héroe defensor puede atacar a esa unidad (los de cuerpo a cuerpo no llegan al aire ni al agua).</summary>
        bool PuedeAtacarA(Unidad g, Unidad u)
        {
            if (u.muerta || u.retirada || reloj < u.ocultoHasta) return false;
            bool enAgua = agua[Celda(u.pos).x, Celda(u.pos).y];
            if (g.t.Distancia) return true;
            if (u.Vuela) return false;
            if (g.Naval) return enAgua;
            return !enAgua || g.t.anfibio;
        }

        void ActualizarGuardia(Unidad g, float dt)
        {
            g.recarga -= dt;
            g.golpe = Mathf.Max(0, g.golpe - dt * 4f);
            float vel = g.t.velocidad * (g.Lenta(reloj) ? g.factorLento : 1f);
            if (g.rival != null && (!PuedeAtacarA(g, g.rival) || Dist2D(g.rival.pos, g.puesto) > RadioPersecucion)) g.rival = null;
            g.buscar -= dt;
            if (g.buscar <= 0)
            {
                // cada poco mira si hay alguien más cerca (el que le pega, el que se acerca al puesto…)
                g.buscar = 0.4f;
                float alcance = Mathf.Max(g.t.alcance, 0.6f);
                Unidad mejor = null;
                float md = float.MaxValue;
                foreach (var u in Unidades)
                {
                    if (!PuedeAtacarA(g, u)) continue;
                    float dPuesto = Dist2D(u.pos, g.puesto), d = Dist2D(u.pos, g.pos);
                    if (dPuesto > RadioAlerta && d > alcance + 1f) continue;
                    if (dPuesto > RadioPersecucion) continue;
                    float pref = d + (u == g.rival ? -0.8f : 0) + (u.t.heroe ? -0.5f : 0);
                    if (pref < md) { md = pref; mejor = u; }
                }
                if (mejor != g.rival) { g.rival = mejor; g.ruta = null; }
                if (mejor != null && !g.avisado)
                {
                    g.avisado = true;
                    AlAviso?.Invoke(g.t.nombre + " sale a defender " + (EsPuerto ? "el puerto" : "la ciudad"));
                }
            }
            if (g.rival != null)
            {
                var r = g.rival;
                float alcance = Mathf.Max(g.t.alcance, 0.6f) + (r.Naval || r.t.tamano > 1.1f ? 0.4f : 0f);
                float d = Dist2D(r.pos, g.pos);
                if (d <= alcance + 0.25f) { GolpearUnidad(g, r); return; }
                MoverGuardia(g, r.pos, alcance, dt, vel);
                return;
            }
            // sin enemigos: vuelve a su puesto y mira hacia el atacante más cercano
            if (Dist2D(g.pos, g.puesto) > 0.35f) MoverGuardia(g, g.puesto, 0.1f, dt, vel * 0.8f);
            else
            {
                var amenaza = Unidades.Where(u => !u.muerta && !u.retirada).OrderBy(u => Dist2D(u.pos, g.pos)).FirstOrDefault();
                var dir = amenaza != null ? amenaza.pos - g.pos : Vector3.back;
                dir.y = 0;
                if (dir.sqrMagnitude > 0.01f) g.mira = Vector3.Slerp(g.mira, dir.normalized, 1f - Mathf.Exp(-2f * dt));
            }
        }

        /// <summary>El héroe defensor camina hacia un punto por la rejilla (rodea sus propios edificios y murallas).</summary>
        void MoverGuardia(Unidad g, Vector3 meta, float alcance, float dt, float vel)
        {
            g.esperaRuta -= dt;
            if (g.ruta == null || g.paso >= g.ruta.Count || g.esperaRuta <= 0)
            {
                g.esperaRuta = 0.6f;
                g.ruta = Ruta(g, p => Dist2D(p, meta), null, alcance + 0.2f);
                g.paso = 0;
                if (g.ruta == null || g.ruta.Count == 0)
                {
                    // ya está al lado (o no hay camino): se acerca en línea recta si el suelo lo permite
                    g.ruta = null;
                    var dir = meta - g.pos; dir.y = 0;
                    var sig = g.pos + dir.normalized * Mathf.Min(vel * dt, dir.magnitude);
                    if (PuedePisar(g, sig)) g.pos = sig;
                    if (dir.sqrMagnitude > 0.0001f) g.mira = dir.normalized;
                    g.fase += dt * vel * 6f;
                    return;
                }
            }
            var celda = g.ruta[g.paso];
            var destino = new Vector3(celda.x + 0.5f, 0, celda.y + 0.5f);
            var d = destino - g.pos; d.y = 0;
            float paso = vel * dt;
            if (d.magnitude <= paso) { g.pos = destino; g.paso++; }
            else g.pos += d.normalized * paso;
            if (d.sqrMagnitude > 0.0001f) g.mira = d.normalized;
            g.fase += dt * vel * 6f;
        }

        bool PuedePisar(Unidad u, Vector3 p)
        {
            var c = Celda(p);
            if (u.Naval) return agua[c.x, c.y];
            if (agua[c.x, c.y] && !u.t.anfibio) return false;
            var o = mapa[c.x, c.y];
            return o == null || o.destruido;
        }

        /// <summary>Un golpe (o un disparo) de una unidad contra otra: del héroe defensor a un atacante, o al revés.</summary>
        void GolpearUnidad(Unidad a, Unidad b)
        {
            var dir = b.pos - a.pos; dir.y = 0;
            if (dir.sqrMagnitude > 0.001f) a.mira = dir.normalized;
            a.anim?.Combate(a.recarga, a.t.cadencia);
            if (a.recarga > 0) return;
            a.recarga = a.t.cadencia;
            a.golpe = 1f;
            a.anim?.Golpe(a.t.cadencia);
            a.bestia?.Atacar(a.t.cadencia);
            float dano = a.dps * a.t.cadencia * (a.defensor ? 1f : 1f + Aura(a) + (reloj < a.furiaHasta ? a.furia : 0));
            if (a.t.Distancia)
            {
                float alto = a.Vuela ? 1.8f : 0.6f * ModeloTropa.EscalaDe(a.t);
                // contra el héroe defensor, sin salpicadura (la salpicadura de un proyectil «contra unidades» daña a los atacantes)
                float salp = a.defensor ? a.t.salpicadura : 0f;
                Disparar(a.pos + Vector3.up * alto, b.pos + Vector3.up * (b.Vuela ? 1.5f : 0.4f), salp > 0 ? null : b, null, dano, salp, 0, true,
                         ProyectilDe(a.t), null, a.Naval && a.t.salpicadura > 0 ? 10f : 14f);
            }
            else
            {
                DanarUnidad(b, dano, 0);
                if (a.defensor && a.t.salpicadura > 0)
                    foreach (var v in Unidades)
                        if (v != b && !v.muerta && Dist2D(v.pos, b.pos) <= a.t.salpicadura) DanarUnidad(v, dano * 0.6f, 0);
            }
        }

        /// <summary>
        /// Un atacante con un héroe defensor encima (o que le está pegando) le planta cara en vez de seguir con los edificios.
        /// Devuelve true si este paso lo ha dedicado a eso.
        /// </summary>
        bool PelearConGuardia(Unidad u, float dt, float vel)
        {
            float alcance = Mathf.Max(u.t.alcance, 0.6f);
            Unidad mejor = null;
            float md = float.MaxValue;
            foreach (var g in Guardias)
            {
                if (g.muerta) continue;
                bool gEnAgua = agua[Celda(g.pos).x, Celda(g.pos).y];
                bool llega = u.t.Distancia || u.Vuela || (gEnAgua ? (u.Naval || u.t.anfibio) : !u.Naval);
                if (!llega) continue;
                float d = Dist2D(g.pos, u.pos);
                float radio = g.rival == u ? alcance + 2.5f : alcance + 1.1f;
                if (u.Naval) radio = alcance + 0.3f;   // los barcos no persiguen: disparan si lo tienen a tiro
                if (d > radio) continue;
                if (d < md) { md = d; mejor = g; }
            }
            if (mejor == null) return false;
            float dAlc = alcance + (mejor.Naval || mejor.t.tamano > 1.1f ? 0.4f : 0f);
            if (md <= dAlc + 0.25f) { GolpearUnidad(u, mejor); return true; }
            var dir = mejor.pos - u.pos; dir.y = 0;
            var sig = u.pos + dir.normalized * Mathf.Min(vel * dt, dir.magnitude);
            if (!u.Vuela && !PuedePisar(u, sig)) return false;
            u.pos = sig;
            u.mira = dir.normalized;
            u.fase += dt * vel * 6f;
            return true;
        }

        // ───────────────────────── defensas ─────────────────────────

        void ActualizarDefensa(Objetivo o, float dt)
        {
            if (reloj < o.heladoHasta) return; // congelada por la escarcha
            o.recarga -= dt;
            var b = o.blanco;
            if (b != null && (b.muerta || !EnAlcance(o, b))) { o.blanco = null; o.acumulado = 0; }
            if (o.blanco == null)
            {
                Unidad mejor = null;
                float md = float.MaxValue;
                foreach (var u in Unidades)
                {
                    if (u.muerta || !EnAlcance(o, u)) continue;
                    float d = Dist2D(u.pos, o.centro);
                    if (d < md) { md = d; mejor = u; }
                }
                if (mejor != o.blanco) o.acumulado = 0;
                o.blanco = mejor;
            }
            if (o.blanco == null || o.recarga > 0) return;
            o.recarga = o.t.cadencia;
            float dano = o.dano;
            var alto = o.centro + Vector3.up * (1.6f + o.tam * 0.25f);
            switch (o.t.proyectil)
            {
                case "pulso":
                    foreach (var u in Unidades)
                        if (!u.muerta && EnAlcance(o, u)) DanarUnidad(u, dano, o.t.ralentiza);
                    if (ModeloProyectil.Hay) ModeloProyectil.Pulso(transform, o.centro, o.alcance);
                    else Efecto(o.centro + Vector3.up * 0.3f, new Color(0.35f, 0.95f, 0.75f), o.alcance * 2f, 0.45f, true);
                    break;
                case "rayo":
                    o.acumulado = Mathf.Min(o.acumulado + o.t.acumula, 3f);
                    DanarUnidad(o.blanco, dano * (1f + o.acumulado), 0);
                    Rayo(o.centro + Vector3.up * 3.6f, o.blanco.pos + Vector3.up * (o.blanco.Vuela ? 1.8f : 0.4f), 0.04f + o.acumulado * 0.05f);
                    ModeloProyectil.Chispazo(transform, o.blanco.pos + Vector3.up * (o.blanco.Vuela ? 1.8f : 0.4f), o.centro + Vector3.up * 3.6f, 0.5f + o.acumulado * 0.4f);
                    break;
                default:
                    float vel = o.t.proyectil == "piedra" ? 9f : o.t.proyectil == "fuego" ? 11f : 22f;
                    var destino = o.blanco.pos + Vector3.up * (o.blanco.Vuela ? 1.5f : 0);
                    if (o.t.salpicadura > 0) destino += new Vector3((float)rng.NextDouble() - 0.5f, 0, (float)rng.NextDouble() - 0.5f) * 0.6f;
                    Disparar(alto, destino + Vector3.up * 0.3f, o.t.salpicadura > 0 ? null : o.blanco, null, dano, o.t.salpicadura, o.t.ralentiza, true, o.t.proyectil, null, vel);
                    break;
            }
        }

        bool EnAlcance(Objetivo o, Unidad u)
        {
            if (u.Vuela && !o.t.aire) return false;
            if (reloj < u.ocultoHasta) return false; // dentro de la niebla de los oráculos
            float d = Dist2D(u.pos, o.centro);
            return d <= o.alcance && d >= o.alcanceMin;
        }

        void DanarUnidad(Unidad u, float dano, float ralentiza)
        {
            if (u.muerta) return;
            if (reloj < u.escudoHasta) dano *= 1f - u.escudo;
            u.vida -= dano;
            if (ralentiza > 0) { u.lentoHasta = reloj + 1.6f; u.factorLento = 1f - ralentiza; }
            if (u.vida > 0) u.anim?.Herido(dano / Mathf.Max(1f, u.vidaMax));
            if (u.vida <= 0 && u.defensor)
            {
                u.muerta = true;
                res.guardiasCaidos.Add(u.t.id);
                Efecto(u.pos + Vector3.up * 0.3f, u.Naval ? new Color(0.5f, 0.4f, 0.3f) : new Color(0.6f, 0.15f, 0.1f), u.Naval ? 1.4f : 0.9f, 0.5f);
                AlAviso?.Invoke(u.t.nombre + " ha caído defendiendo " + (EsPuerto ? "el puerto" : "la ciudad"));
                Retirar(u);
                return;
            }
            if (u.vida <= 0)
            {
                u.muerta = true;
                if (!u.extra)
                {
                    res.perdidas.TryGetValue(u.t.id, out int n); res.perdidas[u.t.id] = n + 1;
                }
                if (u.t.heroe) res.heroesCaidos.Add(u.t.id);
                Efecto(u.pos + Vector3.up * 0.3f, u.Naval ? new Color(0.5f, 0.4f, 0.3f) : new Color(0.6f, 0.15f, 0.1f), u.Naval ? 1.4f : 0.7f, 0.4f);
                Retirar(u);
            }
        }

        /// <summary>Quita la figura de una unidad caída: la que tiene esqueleto cae y se hunde antes de desaparecer.</summary>
        void Retirar(Unidad u)
        {
            var go = u.go;
            u.go = null;
            if (go == null) return;
            if (u.anim != null && !u.anim.Muriendo) u.anim.Morir(() => { if (go != null) Destroy(go); });
            else if (u.bestia != null && !u.bestia.Muriendo) u.bestia.Morir(() => { if (go != null) Destroy(go); });
            else Destroy(go);
        }

        // ───────────────────────── proyectiles y efectos ─────────────────────────

        void Disparar(Vector3 desde, Vector3 hasta, Unidad blancoU, Objetivo blancoO, float dano, float salpicadura, float ralentiza,
                      bool contraUnidades, string tipo, Unidad autor, float velocidad = 14f)
        {
            float dist = Vector3.Distance(desde, hasta);
            var p = new Proyectil
            {
                desde = desde, hasta = hasta, blancoU = blancoU, blancoO = blancoO, dano = dano, salpicadura = salpicadura,
                ralentiza = ralentiza, contraUnidades = contraUnidades, autor = autor,
                dur = Mathf.Max(0.12f, dist / velocidad), arco = tipo == "piedra" ? dist * 0.35f : tipo == "fuego" ? dist * 0.2f : dist * 0.06f,
            };
            p.tipo = tipo;
            var g = ModeloProyectil.Hay ? ModeloProyectil.Crear(tipo, transform) : null;
            if (g != null)
            {
                p.modelado = true;
                g.transform.position = desde;
                p.go = g;
                proyectiles.Add(p);
                return;
            }
            g = new GameObject("Proyectil");
            g.transform.SetParent(transform, false);
            switch (tipo)
            {
                case "piedra":
                    Visual.Esfera(g.transform, Vector3.zero, 0.35f, new Color(0.5f, 0.48f, 0.45f));
                    break;
                case "fuego":
                    Visual.Esfera(g.transform, Vector3.zero, 0.38f, new Color(1f, 0.5f, 0.1f), 0.1f, new Color(1f, 0.45f, 0.05f) * 2.5f);
                    break;
                case "canto":
                    Visual.Esfera(g.transform, Vector3.zero, 0.3f, new Color(0.5f, 0.9f, 1f), 0.1f, new Color(0.3f, 0.8f, 1f) * 2f);
                    break;
                case "cuervo":
                    Visual.Primitiva(PrimitiveType.Sphere, g.transform, Vector3.zero, new Vector3(0.16f, 0.12f, 0.3f), new Color(0.06f, 0.06f, 0.08f));
                    Visual.Cubo(g.transform, Vector3.zero, new Vector3(0.45f, 0.02f, 0.1f), new Color(0.06f, 0.06f, 0.08f));
                    break;
                case "virote":
                    Visual.Cubo(g.transform, Vector3.zero, new Vector3(0.06f, 0.06f, 0.7f), new Color(0.3f, 0.22f, 0.12f));
                    break;
                case "jabalina":
                    Visual.Cubo(g.transform, Vector3.zero, new Vector3(0.04f, 0.04f, 0.6f), new Color(0.45f, 0.3f, 0.17f));
                    break;
                default:
                    Visual.Cubo(g.transform, Vector3.zero, new Vector3(0.03f, 0.03f, 0.45f), new Color(0.35f, 0.25f, 0.14f));
                    break;
            }
            Visual.QuitarSombras(g);
            g.transform.position = desde;
            p.go = g;
            proyectiles.Add(p);
        }

        void ActualizarProyectiles(float dt)
        {
            for (int i = proyectiles.Count - 1; i >= 0; i--)
            {
                var p = proyectiles[i];
                if (p.blancoU != null && !p.blancoU.muerta) p.hasta = p.blancoU.pos + Vector3.up * (p.blancoU.Vuela ? 1.8f : 0.4f);
                float antes = p.t;
                p.t += dt / p.dur;
                var pos = Posicion(p, Mathf.Min(1, p.t));
                var prev = Posicion(p, antes);
                if (p.go != null)
                {
                    p.go.transform.position = pos;
                    if ((pos - prev).sqrMagnitude > 1e-6f) p.go.transform.rotation = Quaternion.LookRotation(pos - prev);
                }
                if (p.t < 1) continue;
                Impacto(p);
                if (p.modelado)
                {
                    var dir = pos - prev;
                    bool clavar = !p.contraUnidades && (p.blancoO != null || p.blancoU == null);
                    ModeloProyectil.Impacto(p.tipo, p.hasta, dir, transform, clavar);
                }
                if (p.go != null) Destroy(p.go);
                proyectiles.RemoveAt(i);
            }
        }

        static Vector3 Posicion(Proyectil p, float t) => Vector3.Lerp(p.desde, p.hasta, t) + Vector3.up * p.arco * 4f * t * (1 - t);

        void Impacto(Proyectil p)
        {
            if (p.contraUnidades)
            {
                if (p.salpicadura > 0)
                {
                    foreach (var u in Unidades)
                        if (!u.muerta && Dist2D(u.pos, p.hasta) <= p.salpicadura && (!u.Vuela || p.hasta.y > 1f)) DanarUnidad(u, p.dano, p.ralentiza);
                    if (!p.modelado) Efecto(new Vector3(p.hasta.x, 0.2f, p.hasta.z), new Color(1f, 0.6f, 0.2f), p.salpicadura * 2f, 0.35f);
                }
                else if (p.blancoU != null) DanarUnidad(p.blancoU, p.dano, p.ralentiza);
            }
            else if (p.blancoO != null)
            {
                Danar(p.blancoO, p.dano, p.autor);
                if (p.salpicadura > 0)
                {
                    foreach (var o in Objetivos)
                        if (o != p.blancoO && !o.destruido && o.Distancia(p.hasta) <= p.salpicadura) Danar(o, p.dano * 0.6f, p.autor);
                    if (!p.modelado) Efecto(p.hasta, new Color(1f, 0.55f, 0.15f), p.salpicadura * 2f, 0.35f);
                }
            }
        }

        void Rayo(Vector3 a, Vector3 b, float grosor)
        {
            var g = new GameObject("Rayo");
            g.transform.SetParent(transform, false);
            var lr = g.AddComponent<LineRenderer>();
            lr.useWorldSpace = true;
            lr.positionCount = 2;
            lr.SetPosition(0, a);
            lr.SetPosition(1, b);
            lr.startWidth = grosor * 1.5f;
            lr.endWidth = grosor;
            lr.sharedMaterial = Visual.MatTransparente(new Color(1f, 0.9f, 0.45f, 0.9f));
            lr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            g.AddComponent<Desvanecer>().Iniciar(0.25f, false);
        }

        void Efecto(Vector3 pos, Color c, float tam, float dur, bool anillo = false)
        {
            GameObject g;
            if (anillo)
            {
                g = Visual.Primitiva(PrimitiveType.Cylinder, transform, pos, new Vector3(0.2f, 0.02f, 0.2f), c);
                g.GetComponent<Renderer>().sharedMaterial = Visual.MatTransparente(new Color(c.r, c.g, c.b, 0.45f));
            }
            else
            {
                g = Visual.Primitiva(PrimitiveType.Sphere, transform, pos, Vector3.one * 0.2f, c);
                g.GetComponent<Renderer>().sharedMaterial = Visual.MatTransparente(new Color(c.r, c.g, c.b, 0.6f));
            }
            g.GetComponent<Renderer>().shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            g.AddComponent<Desvanecer>().Iniciar(dur, true, tam, anillo);
        }

        // ───────────────────────── animación ─────────────────────────

        void AnimarUnidades(float dt)
        {
            foreach (var u in Unidades.Concat(Guardias))
            {
                if (u.go == null) continue;
                u.pos.x = Mathf.Clamp(u.pos.x, 0.1f, Base.Tam - 0.1f);
                u.pos.z = Mathf.Clamp(u.pos.z, 0.1f, Base.Tam - 0.1f);
                var c = Celda(u.pos);
                float y = 0;
                if (u.Vuela) y = 1.6f + Mathf.Sin(u.fase * 0.5f) * 0.1f;
                else if (agua[c.x, c.y]) y = u.Naval ? -0.05f + Mathf.Sin(reloj * 1.6f + u.fase) * 0.04f : -0.25f;
                u.go.transform.position = new Vector3(u.pos.x, y, u.pos.z);
                var rotObj = Quaternion.LookRotation(u.mira, Vector3.up);
                u.go.transform.rotation = Quaternion.Slerp(u.go.transform.rotation, rotObj, 1f - Mathf.Exp(-(u.Naval ? 4f : 12f) * dt));
                if (u.anim != null || u.bestia != null) continue;   // el resto lo hace su Animador
                if (u.cuerpo != null)
                {
                    float bote = u.Naval ? 0 : Mathf.Abs(Mathf.Sin(u.fase)) * 0.05f;
                    u.cuerpo.localPosition = new Vector3(0, bote, u.Naval ? 0 : u.golpe * 0.12f);
                }
                // (el tronco del ariete modelado cuelga de las vigas: se echa atrás y golpea, sin dar la vuelta)
                if (u.arma != null) u.arma.localRotation = u.armaReposo * Quaternion.Euler(u.golpe * (u.t.forma == "ariete" && u.arma.childCount == 0 && u.arma.GetComponent<MeshFilter>() != null ? 26f : 70f), 0, 0);
            }
        }

        // ───────────────────────── barras de vida (para la interfaz) ─────────────────────────

        public IEnumerable<(Vector3 pos, float frac, bool enemigo)> Barras()
        {
            foreach (var o in Objetivos)
                if (!o.destruido && o.vida < o.vidaMax && !o.EsMuro)
                    yield return (o.centro + Vector3.up * (1.6f + o.tam * 0.45f), o.vida / o.vidaMax, !JugadorAtaca);
            foreach (var o in Objetivos)
                if (!o.destruido && o.vida < o.vidaMax && o.EsMuro)
                    yield return (o.centro + Vector3.up * 1.1f, o.vida / o.vidaMax, !JugadorAtaca);
            foreach (var u in Unidades)
                if (!u.muerta && u.go != null && (u.vida < u.vidaMax || u.t.heroe))
                    yield return (u.go.transform.position + Vector3.up * ModeloTropa.EscalaDe(u.t) * AlturaForma(u.t), u.vida / u.vidaMax, JugadorAtaca);
            foreach (var u in Guardias)
                if (!u.muerta && u.go != null)
                    yield return (u.go.transform.position + Vector3.up * ModeloTropa.EscalaDe(u.t) * AlturaForma(u.t), u.vida / u.vidaMax, !JugadorAtaca);
        }

        static float AlturaForma(TipoTropa t)
        {
            switch (t.forma)
            {
                case "gigante": case "elefante": return 1.9f;
                case "barco": return 1.5f;
                case "kraken": case "serpiente": case "minotauro": case "centauro": return 1.3f;
                default: return 0.95f;
            }
        }
    }

    /// <summary>Hace crecer y desvanecerse un objeto y lo destruye al terminar.</summary>
    public class Desvanecer : MonoBehaviour
    {
        float dur, t, tamFinal;
        bool crecer, plano;
        Material mat;
        Color c0;

        public void Iniciar(float duracion, bool crece, float tam = 1f, bool esPlano = false)
        {
            dur = duracion; crecer = crece; tamFinal = tam; plano = esPlano;
            var r = GetComponent<Renderer>();
            if (r != null) { mat = r.sharedMaterial; c0 = mat.color; }
        }

        void Update()
        {
            t += Time.deltaTime / Mathf.Max(0.01f, dur);
            if (crecer)
            {
                float s = Mathf.Lerp(0.2f, tamFinal, 1f - (1f - t) * (1f - t));
                transform.localScale = plano ? new Vector3(s, 0.02f, s) : Vector3.one * s;
            }
            if (mat != null) { var c = c0; c.a = c0.a * (1f - t); mat.color = c; }
            if (t >= 1f) Destroy(gameObject);
        }

        void OnDestroy() { if (mat != null) Destroy(mat); }
    }
}
