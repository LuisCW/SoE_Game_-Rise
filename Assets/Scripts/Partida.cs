using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>Hora del juego en segundos (UTC). «Adelanto» permite saltar tiempo en las pruebas.</summary>
    public static class Reloj
    {
        static readonly DateTime Epoca = new DateTime(2020, 1, 1, 0, 0, 0, DateTimeKind.Utc);
        public static double Adelanto;
        public static double Ahora => (DateTime.UtcNow - Epoca).TotalSeconds + Adelanto;
    }

    [Serializable]
    public class Edificio
    {
        public int id;
        public string tipo;
        public int x, y;             // esquina inferior izquierda en la rejilla
        public int nivel;            // 0 = en construcción por primera vez
        public double finObra;       // 0 = sin obra
        public double almacenado;    // productores
        public double ultimo;        // última vez que produjo

        public bool EnObra => finObra > 0;
    }

    [Serializable] public class CantidadTropa { public string id; public int n; }
    [Serializable] public class NivelId { public string id; public int n; }

    /// <summary>Un ataque sufrido (el «registro de defensas» de Clash): quién vino, con qué tropas y cómo acabó.</summary>
    [Serializable]
    public class Defensa
    {
        public string fecha, civ, atacante, baseTipo;
        public int estrellas, porcentaje;
        public int[] botin = new int[4];
        public List<NivelId> tropas = new List<NivelId>();   // con qué vinieron
        public List<NivelId> caidas = new List<NivelId>();   // cuántas cayeron
        public bool Cayo => estrellas > 0;
    }

    [Serializable]
    public class EstadoHeroe
    {
        public string id;
        public int nivel = 1;
        public double listoEn;     // recuperándose hasta entonces
        public double finMejora;   // mejorando hasta entonces (0 = no)
    }

    /// <summary>
    /// Una partida de una civilización: el tesoro (común a la ciudad y al puerto), la gloria, los niveles de las tropas,
    /// los héroes, las investigaciones, los edictos y las dos bases, que se construyen y se atacan por separado.
    /// </summary>
    [Serializable]
    public class Partida
    {
        public int version = 2;
        public string civ, nombre, senor;
        public string avatar;               // retrato elegido para el perfil (id de un héroe) o null: el emblema
        public Recursos tesoro = new Recursos();
        public int gloria, victorias, derrotas, defensasGanadas, defensasPerdidas;
        public Base ciudad, puerto;
        public List<NivelId> nivelesTropa = new List<NivelId>();
        public string mejoraTropa;          // mejora en curso en la academia de la ciudad
        public double finMejoraTropa;
        public string mejoraFlota;          // mejora en curso en el arsenal del puerto
        public double finMejoraFlota;
        public List<EstadoHeroe> heroes = new List<EstadoHeroe>();
        public List<string> investigado = new List<string>();
        public string investigando;
        public double finInvestigacion;
        public List<string> edictos = new List<string>();
        public List<NivelId> pociones = new List<NivelId>();        // pociones listas (id → cuántas)
        public List<string> colaPociones = new List<string>();      // destilándose, en orden
        public double finPocion;                                   // cuándo termina la primera de la cola
        public double ultimaHora;
        public List<string> registro = new List<string>();
        public List<Defensa> defensas = new List<Defensa>();

        [NonSerialized] public Catalogo cat;
        [NonSerialized] public Civilizacion Civ;

        public const int CentroPuerto = 2; // nivel del centro de la ciudad que abre el puerto

        // ───────────────────────── creación y guardado ─────────────────────────

        public static Partida Nueva(Catalogo cat, Civilizacion civ)
        {
            var p = new Partida { civ = civ.id, nombre = civ.ciudad };
            p.tesoro.oro = 1000; p.tesoro.comida = 1000; p.tesoro.madera = 1000;
            p.ciudad = Base.Nueva("ciudad", civ.ciudad);
            p.Enlazar(cat);
            p.ciudad.Poblar(Reloj.Ahora);
            p.ultimaHora = Reloj.Ahora;
            p.Anotar("Fundada " + p.nombre + ".");
            return p;
        }

        public void Enlazar(Catalogo c)
        {
            cat = c;
            Civ = c.Civ(civ);
            if (tesoro == null) tesoro = new Recursos();
            if (nivelesTropa == null) nivelesTropa = new List<NivelId>();
            if (heroes == null) heroes = new List<EstadoHeroe>();
            if (investigado == null) investigado = new List<string>();
            if (edictos == null) edictos = new List<string>();
            if (registro == null) registro = new List<string>();
            if (defensas == null) defensas = new List<Defensa>();
            if (pociones == null) pociones = new List<NivelId>();
            if (colaPociones == null) colaPociones = new List<string>();
            colaPociones.RemoveAll(id => c.Pocion(id) == null);
            ciudad?.Enlazar(this);
            puerto?.Enlazar(this);
            if (puerto != null && puerto.ReubicarFueraDelAgua() > 0) Anotar("El puerto se ha ampliado mar adentro: algunos edificios se han trasladado.");
            int movidos = (ciudad?.ReubicarSolapados() ?? 0) + (puerto?.ReubicarSolapados() ?? 0);
            if (movidos > 0) Anotar("Los edificios emblemáticos ahora son más grandes: " + movidos + " edificios se han movido para dejarles sitio.");
        }

        public static string Carpeta;
        static string Dir => Carpeta ?? Application.persistentDataPath;

        /// <summary>
        /// El juego se llamaba «Ciudades de Asterra»: sus partidas estaban en otra carpeta. La primera vez se copian aquí.
        /// </summary>
        public static void TraerPartidasAntiguas()
        {
            if (Carpeta != null) return;
            try
            {
                var nueva = Application.persistentDataPath;
                var vieja = Path.Combine(Path.GetDirectoryName(nueva) ?? "", "Sombras de un Imperio - Ciudades");
                if (!Directory.Exists(vieja) || Directory.GetFiles(nueva, "partida_*.json").Length > 0) return;
                foreach (var f in Directory.GetFiles(vieja, "*.json"))
                {
                    var destino = Path.Combine(nueva, Path.GetFileName(f));
                    if (!File.Exists(destino)) File.Copy(f, destino);
                }
                Debug.Log("[SoE] Partidas copiadas desde " + vieja);
            }
            catch (Exception ex) { Debug.LogWarning("[SoE] No se pudieron traer las partidas antiguas: " + ex.Message); }
        }
        public static string Ruta(string civId) => Path.Combine(Dir, "partida_" + civId + ".json");
        static string RutaAntigua(string civId) => Path.Combine(Dir, "ciudad_" + civId + ".json");
        public static bool Existe(string civId) => File.Exists(Ruta(civId)) || File.Exists(RutaAntigua(civId));

        public static Partida Cargar(Catalogo cat, string civId)
        {
            try
            {
                Partida p;
                if (File.Exists(Ruta(civId))) p = JsonUtility.FromJson<Partida>(File.ReadAllText(Ruta(civId)));
                else p = DesdeAntigua(cat, JsonUtility.FromJson<CiudadAntigua>(File.ReadAllText(RutaAntigua(civId))));
                p.Enlazar(cat);
                return p;
            }
            catch (Exception ex)
            {
                Debug.LogWarning("[SoE] No se pudo cargar la partida: " + ex.Message);
                return null;
            }
        }

        public void Guardar()
        {
            try
            {
                var json = JsonUtility.ToJson(this, true);
                File.WriteAllText(Ruta(civ), json);
                Nube.Guardada(civ, json);   // con sesión iniciada, también a la nube
            }
            catch (Exception ex) { Debug.LogWarning("[SoE] No se pudo guardar: " + ex.Message); }
        }

        public static void Borrar(string civId)
        {
            try
            {
                if (File.Exists(Ruta(civId))) File.Delete(Ruta(civId));
                if (File.Exists(RutaAntigua(civId))) File.Delete(RutaAntigua(civId));
                Nube.Borrada(civId);
            }
            catch (Exception ex) { Debug.LogWarning("[SoE] " + ex.Message); }
        }

        /// <summary>Partidas de la primera versión (solo ciudad, oro y grano).</summary>
        [Serializable]
        class CiudadAntigua
        {
            public string civ, nombre, senor;
            public double oro, grano;
            public int gloria, victorias, derrotas, defensasGanadas, defensasPerdidas;
            public List<Edificio> edificios;
            public List<CantidadTropa> ejercito;
            public List<string> cola;
            public double colaInicio;
            public int siguienteId = 1;
            public double ultimaHora;
            public List<string> registro;
        }

        static Partida DesdeAntigua(Catalogo cat, CiudadAntigua a)
        {
            var p = new Partida
            {
                civ = a.civ, nombre = a.nombre, senor = a.senor, gloria = a.gloria, victorias = a.victorias, derrotas = a.derrotas,
                defensasGanadas = a.defensasGanadas, defensasPerdidas = a.defensasPerdidas, ultimaHora = a.ultimaHora,
                registro = a.registro ?? new List<string>(),
            };
            p.tesoro.oro = a.oro; p.tesoro.comida = a.grano; p.tesoro.madera = 1000;
            p.ciudad = new Base
            {
                tipo = "ciudad", nombre = a.nombre, edificios = a.edificios ?? new List<Edificio>(),
                ejercito = a.ejercito ?? new List<CantidadTropa>(), cola = a.cola ?? new List<string>(),
                colaInicio = a.colaInicio, siguienteId = a.siguienteId,
            };
            p.Anotar("La ciudad se ha pasado a la nueva versión: ahora hay comida, madera, mármol y puerto.");
            return p;
        }

        public void Anotar(string texto)
        {
            registro.Insert(0, DateTime.Now.ToString("dd/MM HH:mm") + "  " + texto);
            if (registro.Count > 40) registro.RemoveAt(registro.Count - 1);
        }

        // ───────────────────────── bases y recursos ─────────────────────────

        public Base BaseDe(string tipo) => tipo == "puerto" ? puerto : ciudad;
        public IEnumerable<Base> Bases { get { if (ciudad != null) yield return ciudad; if (puerto != null) yield return puerto; } }

        public bool PuertoDisponible => ciudad != null && ciudad.NivelCentro >= CentroPuerto;

        public Base AbrirPuerto(double ahora)
        {
            if (puerto != null || !PuertoDisponible) return puerto;
            puerto = Base.Nueva("puerto", Civ.puerto);
            puerto.Enlazar(this);
            puerto.Poblar(ahora);
            Anotar("Fundado el puerto: " + puerto.nombre + ".");
            return puerto;
        }

        public double Cantidad(Recurso r) => tesoro[r];

        public double Capacidad(Recurso r)
        {
            double c = Bases.Sum(b => b.CapacidadPropia(r));
            return c * (1f + Mod("almacen"));
        }

        public void Sumar(Recurso r, double v) => tesoro[r] = Math.Min(Capacidad(r), Math.Max(0, tesoro[r] + v));
        public void Sumar(Costo c, float signo = 1)
        {
            foreach (Recurso r in Enum.GetValues(typeof(Recurso))) if (c[r] != 0) Sumar(r, signo * c[r]);
        }

        public bool Alcanza(Costo c)
        {
            foreach (Recurso r in Enum.GetValues(typeof(Recurso))) if (tesoro[r] < c[r]) return false;
            return true;
        }

        /// <summary>«Falta oro y madera», o null si alcanza.</summary>
        public string Falta(Costo c)
        {
            var f = new List<string>();
            foreach (Recurso r in Enum.GetValues(typeof(Recurso))) if (tesoro[r] < c[r]) f.Add(Texto.Recurso(r));
            if (f.Count == 0) return null;
            return "Falta " + string.Join(" y ", f);
        }

        public bool Pagar(Costo c)
        {
            if (!Alcanza(c)) return false;
            foreach (Recurso r in Enum.GetValues(typeof(Recurso))) tesoro[r] -= c[r];
            return true;
        }

        // ───────────────────────── modificadores ─────────────────────────

        /// <summary>Suma de la ventaja de la civilización, las investigaciones y los edictos, en tanto por uno.</summary>
        public float Mod(string tipo)
        {
            float v = Civ.Mod(tipo);
            foreach (var id in investigado)
            {
                var i = cat.Investigacion(id);
                if (i?.efectos != null) v += i.efectos.Where(e => e.tipo == tipo).Sum(e => e.valor) / 100f;
            }
            foreach (var id in edictos)
            {
                var e = cat.Edicto(id);
                if (e?.efectos != null) v += e.efectos.Where(x => x.tipo == tipo).Sum(x => x.valor) / 100f;
            }
            return v;
        }

        /// <summary>Lista de todos los efectos activos (para el panel de la ciudad).</summary>
        public List<string> EfectosActivos()
        {
            var suma = new Dictionary<string, float>();
            void Add(Modificador[] ms) { if (ms != null) foreach (var m in ms) { suma.TryGetValue(m.tipo, out var v); suma[m.tipo] = v + m.valor; } }
            Add(Civ.bonificacion?.modificadores);
            foreach (var id in investigado) Add(cat.Investigacion(id)?.efectos);
            foreach (var id in edictos) Add(cat.Edicto(id)?.efectos);
            return suma.Where(kv => Mathf.Abs(kv.Value) > 0.01f).Select(kv => Texto.Mod(new Modificador { tipo = kv.Key, valor = kv.Value })).ToList();
        }

        public float ModDano(TipoTropa t) => Mod("dano:" + (t.heroe ? "heroe" : t.clase)) + Mod("dano:todas");
        public float ModVida(TipoTropa t) => Mod("vida:" + (t.heroe ? "heroe" : t.clase)) + Mod("vida:todas");

        // ───────────────────────── niveles de tropas ─────────────────────────

        public int NivelTropa(string id)
        {
            var t = cat.Tropa(id);
            if (t != null && t.heroe) return Heroe(id).nivel;
            var n = nivelesTropa.FirstOrDefault(x => x.id == id);
            return n != null ? n.n : 1;
        }

        public int CentroDesbloqueo(TipoTropa t)
        {
            if (t.heroe) return t.centro;
            var b = BaseDe(t.@base);
            var tipo = cat.Tipo(Civ, t.edificio);
            return tipo.CentroPara(Mathf.Min(t.nivelEdificio, tipo.NivelMaximo));
        }

        /// <summary>El nivel más alto al que puede llegar la tropa con el centro de su base como está ahora.</summary>
        public int TopeTropa(TipoTropa t)
        {
            var b = BaseDe(t.@base);
            int nc = b != null ? b.NivelCentro : 1;
            if (t.heroe) return Mathf.Clamp((nc - t.centro + 1) * 3, 0, t.nivelMaximo);
            return Mathf.Clamp(nc - CentroDesbloqueo(t) + 1, 0, t.nivelMaximo);
        }

        public bool Desbloqueada(TipoTropa t)
        {
            var b = BaseDe(t.@base);
            if (b == null) return false;
            if (t.heroe) return b.NivelCentro >= t.centro;
            return b.NivelEdificioMax(t.edificio) >= t.nivelEdificio;
        }

        // ───────────────────────── academia y arsenal (los «laboratorios») ─────────────────────────

        /// <summary>El edificio donde se mejoran las tropas de cada base: la academia en la ciudad, el arsenal en el puerto.</summary>
        public static string TipoLaboratorio(string baseTipo) => baseTipo == "puerto" ? "tallerNaval" : "laboratorio";

        public string NombreLaboratorio(string baseTipo) => cat.Tipo(Civ, TipoLaboratorio(baseTipo)).nombre;

        /// <summary>Nivel de la academia (o del arsenal) de esa base; 0 si no hay.</summary>
        public int NivelLaboratorio(string baseTipo)
        {
            var b = BaseDe(baseTipo);
            return b == null ? 0 : b.NivelEdificioMax(TipoLaboratorio(baseTipo));
        }

        /// <summary>Hasta qué nivel deja subir la academia a las tropas (nivel de la academia + 1).</summary>
        public int TopeLaboratorio(string baseTipo) => NivelLaboratorio(baseTipo) + 1;

        public string MejoraEn(string baseTipo) => baseTipo == "puerto" ? mejoraFlota : mejoraTropa;
        public double FinMejoraEn(string baseTipo) => baseTipo == "puerto" ? finMejoraFlota : finMejoraTropa;

        void FijarMejora(string baseTipo, string id, double fin)
        {
            if (baseTipo == "puerto") { mejoraFlota = id; finMejoraFlota = fin; }
            else { mejoraTropa = id; finMejoraTropa = fin; }
        }

        public bool LaboratorioOcupado(string baseTipo) => !string.IsNullOrEmpty(MejoraEn(baseTipo));

        public string MotivoNoMejorarTropa(TipoTropa t, double ahora)
        {
            if (t.heroe) return MotivoNoMejorarHeroe(t, ahora);
            if (!Desbloqueada(t)) return "Aún no está desbloqueada";
            int n = NivelTropa(t.id);
            if (n >= t.nivelMaximo) return "Nivel máximo";
            if (n >= TopeTropa(t)) return "Mejora el " + BaseDe(t.@base).NombreCentro + " para subirla más";
            var b = BaseDe(t.@base);
            string lab = TipoLaboratorio(t.@base);
            if (b.Cuenta(lab, true) == 0) return "Construye: " + NombreLaboratorio(t.@base);
            if (n >= TopeLaboratorio(t.@base)) return "Mejora " + NombreLaboratorio(t.@base) + " a nivel " + n;
            if (b.edificios.Any(e => e.tipo == lab && e.EnObra)) return NombreLaboratorio(t.@base) + " está en obras";
            if (LaboratorioOcupado(t.@base)) return "Ya se está mejorando " + cat.Nombre(MejoraEn(t.@base));
            return Falta(t.CosteMejora(n + 1));
        }

        public bool MejorarTropa(TipoTropa t, double ahora)
        {
            if (t.heroe) return MejorarHeroe(t, ahora);
            if (MotivoNoMejorarTropa(t, ahora) != null) return false;
            int n = NivelTropa(t.id);
            Pagar(t.CosteMejora(n + 1));
            FijarMejora(t.@base, t.id, ahora + t.TiempoMejora(n + 1));
            return true;
        }

        // ───────────────────────── héroes ─────────────────────────

        public EstadoHeroe Heroe(string id)
        {
            var h = heroes.FirstOrDefault(x => x.id == id);
            if (h == null) heroes.Add(h = new EstadoHeroe { id = id });
            return h;
        }

        public bool HeroeDisponible(TipoTropa t, double ahora)
        {
            if (!Desbloqueada(t)) return false;
            var h = Heroe(t.id);
            return ahora >= h.listoEn && h.finMejora <= 0;
        }

        public string EstadoDeHeroe(TipoTropa t, double ahora)
        {
            if (!Desbloqueada(t)) return "Se desbloquea con " + cat.Tipo(Civ, cat.TipoCentro(t.@base)).nombre + " nivel " + t.centro;
            var h = Heroe(t.id);
            if (h.finMejora > 0) return "Entrenando: nivel " + (h.nivel + 1) + " en " + Texto.Tiempo(h.finMejora - ahora);
            if (ahora < h.listoEn) return "Recuperándose: " + Texto.Tiempo(h.listoEn - ahora);
            return "Listo para luchar";
        }

        public string MotivoNoMejorarHeroe(TipoTropa t, double ahora)
        {
            if (!Desbloqueada(t)) return "Aún no está desbloqueado";
            var h = Heroe(t.id);
            if (h.finMejora > 0) return "Ya está entrenando";
            if (h.nivel >= t.nivelMaximo) return "Nivel máximo";
            if (h.nivel >= TopeTropa(t)) return "Mejora el " + BaseDe(t.@base).NombreCentro + " para subirlo más";
            var f = Falta(t.CosteMejora(h.nivel + 1));
            if (f != null) return f;
            if (BaseDe(t.@base).ConstructoresLibres <= 0) return "Todos los constructores están ocupados (entrenar a un héroe ocupa uno)";
            return null;
        }

        public bool MejorarHeroe(TipoTropa t, double ahora)
        {
            if (MotivoNoMejorarHeroe(t, ahora) != null) return false;
            var h = Heroe(t.id);
            Pagar(t.CosteMejora(h.nivel + 1));
            h.finMejora = ahora + t.TiempoMejora(h.nivel + 1);
            return true;
        }

        public float RecuperacionHeroe => 120f / (1f + Mathf.Max(0, Mod("heroe")));

        // ───────────────────────── investigaciones ─────────────────────────

        public bool Investigado(string id) => investigado.Contains(id);

        public string MotivoNoInvestigar(Investigacion i)
        {
            if (Investigado(i.id)) return "Ya investigada";
            if (ciudad.Cuenta("biblioteca", true) == 0) return "Construye la " + cat.Tipo(Civ, "biblioteca").nombre;
            if (ciudad.NivelCentro < i.centro) return "Necesita " + ciudad.NombreCentro + " nivel " + i.centro;
            if (!string.IsNullOrEmpty(i.requiere) && !Investigado(i.requiere)) return "Antes: " + cat.Investigacion(i.requiere)?.nombre;
            if (!string.IsNullOrEmpty(investigando)) return "Ya se está investigando " + cat.Investigacion(investigando)?.nombre;
            return Falta(i.coste);
        }

        public bool Investigar(Investigacion i, double ahora)
        {
            if (MotivoNoInvestigar(i) != null) return false;
            Pagar(i.coste);
            investigando = i.id;
            finInvestigacion = ahora + i.tiempo;
            return true;
        }

        // ───────────────────────── alquimia ─────────────────────────

        public const string TipoAlquimia = "alquimia";
        public string NombreAlquimia => cat.Tipo(Civ, TipoAlquimia).nombre;
        public int NivelAlquimia => ciudad != null ? ciudad.NivelEdificioMax(TipoAlquimia) : 0;

        /// <summary>Espacio para pociones (listas más en la cola), según el nivel del taller.</summary>
        public int CapacidadPociones
        {
            get
            {
                int n = NivelAlquimia;
                return n <= 0 ? 0 : cat.Tipo(Civ, TipoAlquimia).Nivel(n).capacidad;
            }
        }

        public int NumPociones(string id) => pociones.FirstOrDefault(x => x.id == id)?.n ?? 0;
        public int EspacioPociones => pociones.Sum(x => (cat.Pocion(x.id)?.espacio ?? 0) * x.n);
        public int EspacioColaPociones => colaPociones.Sum(id => cat.Pocion(id)?.espacio ?? 0);
        public bool PocionAbierta(Pocion p) => NivelAlquimia >= p.nivelTaller;

        void SumarPocion(string id, int n)
        {
            var x = pociones.FirstOrDefault(q => q.id == id);
            if (x == null) pociones.Add(x = new NivelId { id = id, n = 0 });
            x.n = Mathf.Max(0, x.n + n);
            if (x.n == 0) pociones.Remove(x);
        }

        /// <summary>Gasta las pociones lanzadas en una batalla.</summary>
        public void GastarPociones(Dictionary<string, int> usadas)
        {
            foreach (var kv in usadas) SumarPocion(kv.Key, -kv.Value);
        }

        /// <summary>Las pociones listas para llevar a un ataque (id → cuántas).</summary>
        public Dictionary<string, int> PocionesListas() => pociones.Where(x => x.n > 0).ToDictionary(x => x.id, x => x.n);

        public string MotivoNoDestilar(Pocion p)
        {
            if (ciudad.Cuenta(TipoAlquimia, true) == 0) return "Construye: " + NombreAlquimia;
            if (!PocionAbierta(p)) return "Mejora " + NombreAlquimia + " a nivel " + p.nivelTaller;
            if (ciudad.edificios.Any(e => e.tipo == TipoAlquimia && e.EnObra)) return NombreAlquimia + " está en obras";
            if (EspacioPociones + EspacioColaPociones + p.espacio > CapacidadPociones) return "No queda espacio para pociones";
            return Falta(p.coste);
        }

        public bool Destilar(Pocion p, double ahora)
        {
            if (MotivoNoDestilar(p) != null) return false;
            Pagar(p.coste);
            if (colaPociones.Count == 0) finPocion = ahora + p.tiempo;
            colaPociones.Add(p.id);
            return true;
        }

        /// <summary>Saca una poción de la cola y devuelve lo que costó.</summary>
        public void QuitarDeColaPociones(int i, double ahora)
        {
            if (i < 0 || i >= colaPociones.Count) return;
            var p = cat.Pocion(colaPociones[i]);
            colaPociones.RemoveAt(i);
            if (p != null) foreach (Recurso r in Enum.GetValues(typeof(Recurso))) tesoro[r] += p.coste[r];
            if (i == 0) finPocion = colaPociones.Count > 0 ? ahora + (cat.Pocion(colaPociones[0])?.tiempo ?? 0) : 0;
        }

        public double ProgresoPocion(double ahora)
        {
            if (colaPociones.Count == 0) return 0;
            float t = cat.Pocion(colaPociones[0])?.tiempo ?? 1;
            return Mathf.Clamp01(1f - (float)((finPocion - ahora) / Mathf.Max(1f, t)));
        }

        /// <summary>Hasta qué nivel puede subir una poción: el centro y la academia ponen el tope.</summary>
        public int TopePocion(Pocion p) =>
            Mathf.Clamp(Mathf.Min(ciudad.NivelCentro - p.centro + 1, TopeLaboratorio("ciudad")), 0, p.nivelMaximo);

        public string MotivoNoMejorarPocion(Pocion p)
        {
            if (!PocionAbierta(p)) return "Aún no se puede destilar";
            int n = NivelTropa(p.id);
            if (n >= p.nivelMaximo) return "Nivel máximo";
            if (n >= ciudad.NivelCentro - p.centro + 1) return "Mejora el " + ciudad.NombreCentro + " para subirla más";
            string lab = TipoLaboratorio("ciudad");
            if (ciudad.Cuenta(lab, true) == 0) return "Construye: " + NombreLaboratorio("ciudad");
            if (n >= TopeLaboratorio("ciudad")) return "Mejora " + NombreLaboratorio("ciudad") + " a nivel " + n;
            if (ciudad.edificios.Any(e => e.tipo == lab && e.EnObra)) return NombreLaboratorio("ciudad") + " está en obras";
            if (LaboratorioOcupado("ciudad")) return "Ya se está mejorando " + cat.Nombre(MejoraEn("ciudad"));
            return Falta(p.CosteMejora(n + 1));
        }

        public bool MejorarPocion(Pocion p, double ahora)
        {
            if (MotivoNoMejorarPocion(p) != null) return false;
            int n = NivelTropa(p.id);
            Pagar(p.CosteMejora(n + 1));
            FijarMejora("ciudad", p.id, ahora + p.TiempoMejora(n + 1));
            return true;
        }

        // ───────────────────────── política ─────────────────────────

        public int HuecosEdictos { get { int c = ciudad.NivelCentro; return c >= 6 ? 3 : c >= 4 ? 2 : c >= 2 ? 1 : 0; } }
        public int CostePromulgar => 250 * ciudad.NivelCentro;

        public string MotivoNoPromulgar(Edicto e)
        {
            if (edictos.Contains(e.id)) return "Ya está en vigor";
            if (HuecosEdictos == 0) return "El " + Civ.consejo + " se reúne con el centro a nivel 2";
            if (ciudad.NivelCentro < e.centro) return "Necesita " + ciudad.NombreCentro + " nivel " + e.centro;
            if (edictos.Count >= HuecosEdictos) return "No quedan huecos: deroga otro edicto";
            if (tesoro.oro < CostePromulgar) return "Falta oro";
            return null;
        }

        public bool Promulgar(Edicto e)
        {
            if (MotivoNoPromulgar(e) != null) return false;
            tesoro.oro -= CostePromulgar;
            edictos.Add(e.id);
            Anotar("El " + Civ.consejo + " aprueba: " + e.nombre + ".");
            return true;
        }

        public void Derogar(string id)
        {
            if (edictos.Remove(id)) Anotar("Derogado: " + cat.Edicto(id)?.nombre + ".");
        }

        // ───────────────────────── tiempo ─────────────────────────

        public List<string> Actualizar(double ahora)
        {
            var avisos = new List<string>();
            foreach (var b in Bases) avisos.AddRange(b.Actualizar(ahora));
            foreach (var bt in new[] { "ciudad", "puerto" })
            {
                string id = MejoraEn(bt);
                if (string.IsNullOrEmpty(id) || ahora < FinMejoraEn(bt)) continue;
                var n = nivelesTropa.FirstOrDefault(x => x.id == id);
                if (n == null) nivelesTropa.Add(n = new NivelId { id = id, n = 1 });
                n.n++;
                string msg = cat.Nombre(id) + " sube a nivel " + n.n + ".";
                avisos.Add(msg); Anotar(msg);
                FijarMejora(bt, null, 0);
            }
            foreach (var h in heroes)
            {
                if (h.finMejora > 0 && ahora >= h.finMejora)
                {
                    h.finMejora = 0; h.nivel++;
                    string msg = cat.Tropa(h.id)?.nombre + " sube a nivel " + h.nivel + ".";
                    avisos.Add(msg); Anotar(msg);
                }
            }
            // alquimia: la cola avanza aunque el juego esté cerrado
            while (colaPociones.Count > 0 && ahora >= finPocion)
            {
                var pc = cat.Pocion(colaPociones[0]);
                colaPociones.RemoveAt(0);
                if (pc != null)
                {
                    SumarPocion(pc.id, 1);
                    avisos.Add(pc.nombre + " lista.");
                }
                if (colaPociones.Count > 0) finPocion += cat.Pocion(colaPociones[0])?.tiempo ?? 0;
                else finPocion = 0;
            }
            if (!string.IsNullOrEmpty(investigando) && ahora >= finInvestigacion)
            {
                investigado.Add(investigando);
                string msg = "Investigación terminada: " + cat.Investigacion(investigando)?.nombre + ".";
                avisos.Add(msg); Anotar(msg);
                investigando = null; finInvestigacion = 0;
            }
            ultimaHora = ahora;
            return avisos;
        }

        public string Rango
        {
            get
            {
                if (gloria >= 1200) return "Leyenda de Asterra";
                if (gloria >= 800) return "Señor de la guerra";
                if (gloria >= 500) return "Comandante";
                if (gloria >= 250) return "Capitán";
                if (gloria >= 100) return "Veterano";
                return "Recluta";
            }
        }

        // ───────────────────────── perfil del jugador ─────────────────────────

        public static readonly int[] UmbralesGloria = { 0, 100, 250, 500, 800, 1200 };

        /// <summary>La liga (0 a 5), según la gloria, como las ligas de trofeos de Clash.</summary>
        public int Liga => UmbralesGloria.Count(u => gloria >= u) - 1;

        /// <summary>Anota un ataque sufrido en el registro de defensas (se guardan los 30 últimos).</summary>
        public void AnotarDefensa(Defensa d)
        {
            d.fecha = DateTime.Now.ToString("dd/MM HH:mm");
            defensas.Insert(0, d);
            if (defensas.Count > 30) defensas.RemoveAt(defensas.Count - 1);
        }

        public string NombreJugador => string.IsNullOrEmpty(senor) ? "Señor de " + nombre : senor;

        /// <summary>
        /// La experiencia se calcula a partir de lo hecho (no se guarda aparte): niveles de los edificios, de las tropas
        /// y de los héroes, investigaciones, victorias y defensas.
        /// </summary>
        public int Experiencia
        {
            get
            {
                int xp = 0;
                foreach (var b in new[] { ciudad, puerto })
                    if (b != null)
                        foreach (var e in b.edificios)
                            xp += e.nivel * (cat != null && b.T(e).EsMuro ? 1 : 6);
                xp += nivelesTropa.Sum(x => Mathf.Max(0, x.n - 1) * 12);
                xp += heroes.Sum(h => Mathf.Max(0, h.nivel - 1) * 20);
                xp += investigado.Count * 30 + victorias * 10 + defensasGanadas * 5;
                return xp;
            }
        }

        /// <summary>Experiencia total que pide el nivel n.</summary>
        public static int XpPara(int n) => n <= 1 ? 0 : Mathf.RoundToInt(30 * Mathf.Pow(n - 1, 1.6f) / 5) * 5;

        public int NivelJugador
        {
            get
            {
                int xp = Experiencia, n = 1;
                while (n < 200 && XpPara(n + 1) <= xp) n++;
                return n;
            }
        }
    }

    /// <summary>Una base: la ciudad o el puerto. Cada una tiene sus edificios, sus constructores y su ejército.</summary>
    [Serializable]
    public class Base
    {
        public const int Tam = 40;

        public string tipo = "ciudad";
        public string nombre;
        public List<Edificio> edificios = new List<Edificio>();
        public List<CantidadTropa> ejercito = new List<CantidadTropa>();
        public List<string> cola = new List<string>();
        public double colaInicio;
        public int siguienteId = 1;

        [NonSerialized] public Partida P;
        [NonSerialized] public Catalogo cat;
        [NonSerialized] public Civilizacion Civ;

        public bool EsPuerto => tipo == "puerto";

        public static Base Nueva(string tipo, string nombre) => new Base { tipo = tipo, nombre = nombre };

        public void Enlazar(Partida p)
        {
            P = p; cat = p.cat; Civ = p.Civ;
            if (edificios == null) edificios = new List<Edificio>();
            if (ejercito == null) ejercito = new List<CantidadTropa>();
            if (cola == null) cola = new List<string>();
            if (string.IsNullOrEmpty(tipo)) tipo = "ciudad";
        }

        /// <summary>Los edificios con los que empieza una base nueva.</summary>
        public void Poblar(double ahora)
        {
            int m = Tam / 2 - 2;
            if (!EsPuerto)
            {
                Agregar("centro", m - 2, m - 2, 1, ahora);      // 8×8, centrado
                Agregar("constructor", m - 4, m + 5, 1, ahora);
                Agregar("constructor", m + 6, m + 5, 1, ahora);
                Agregar("mina", m - 5, m - 1, 1, ahora);
                Agregar("granja", m + 6, m - 1, 1, ahora);
                Agregar("aserradero", m, m - 5, 1, ahora);
            }
            else
            {
                Agregar("capitania", m - 1, 32, 1, ahora);      // 6×6
                Agregar("constructorPuerto", m - 5, 35, 1, ahora);
                Agregar("constructorPuerto", m + 7, 35, 1, ahora);
                Agregar("pesqueria", 10, 13, 1, ahora);
                Agregar("lonja", 26, 13, 1, ahora);
                Agregar("maderero", 9, 31, 1, ahora);
            }
        }

        public Edificio Agregar(string t, int x, int y, int nivel, double ahora)
        {
            var e = new Edificio { id = siguienteId++, tipo = t, x = x, y = y, nivel = nivel, ultimo = ahora };
            edificios.Add(e);
            return e;
        }

        // ───────────────────────── consultas ─────────────────────────

        public TipoEdificio T(Edificio e) => cat.Tipo(Civ, e.tipo);
        public TipoEdificio T(string t) => cat.Tipo(Civ, t);

        public string TipoCentro => cat.TipoCentro(tipo);
        public string TipoConstructor => EsPuerto ? "constructorPuerto" : "constructor";
        public string NombreCentro => T(TipoCentro).nombre;
        public Edificio Centro => edificios.FirstOrDefault(e => e.tipo == TipoCentro);
        public int NivelCentro => Mathf.Max(1, Centro != null ? Centro.nivel : 1);
        public int Cuenta(string t, bool soloTerminados = false) => edificios.Count(e => e.tipo == t && (!soloTerminados || e.nivel > 0));
        public int NivelEdificioMax(string t) => edificios.Where(e => e.tipo == t).Select(e => e.nivel).DefaultIfEmpty(0).Max();

        public double CapacidadPropia(Recurso r)
        {
            double cap = 0;
            foreach (var e in edificios)
            {
                if (e.nivel <= 0) continue;
                var t = T(e);
                if ((t.EsCentro || t.categoria == "almacen") && t.Guarda(r)) cap += t.Nivel(e.nivel).capacidad;
            }
            return cap;
        }

        public int Constructores => edificios.Count(e => e.tipo == TipoConstructor && e.nivel > 0);
        /// <summary>Obras en curso más héroes de esta base entrenando: entrenar a un héroe ocupa un constructor.</summary>
        public int ConstructoresOcupados => edificios.Count(e => e.EnObra) + HeroesEntrenando;
        public int HeroesEntrenando => P != null ? P.heroes.Count(h => h.finMejora > 0 && cat.Tropa(h.id)?.@base == tipo) : 0;
        public int ConstructoresLibres => Constructores - ConstructoresOcupados;

        public int CapacidadEjercito => Mathf.RoundToInt(edificios.Where(e => e.nivel > 0 && T(e).categoria == "militar")
                                                 .Sum(e => T(e).Nivel(e.nivel).capacidad) * (1f + P.Mod("espacio")));
        public int Espacio(string id) { var t = cat.Tropa(id); return t != null ? t.espacio : 0; }
        public int EspacioEjercito => ejercito.Sum(c => Espacio(c.id) * c.n);
        public int EspacioCola => cola.Sum(Espacio);
        public int NumTropas(string id) { var c = ejercito.FirstOrDefault(x => x.id == id); return c != null ? c.n : 0; }

        public List<TipoTropa> Tropas => cat.TropasDe(Civ, tipo).Where(t => !t.heroe).ToList();
        public List<TipoTropa> Heroes => cat.HeroesDe(Civ, tipo);

        public float Produccion(Edificio e)
        {
            var t = T(e);
            if (t.categoria != "recurso" || e.nivel <= 0 || t.Produce == null) return 0;
            float m = P.Mod("produccion:" + Texto.ParseRecurso(t.produce).ToString().ToLower()) + P.Mod("produccion:todas");
            if (EsPuerto) m += P.Mod("produccionPuerto");
            return t.Nivel(e.nivel).produccion * Mathf.Max(0.1f, 1f + m);
        }

        public float TiempoEntrenamiento(TipoTropa t) => t.tiempo / Mathf.Max(0.2f, 1f + P.Mod("entrenamiento"));

        // ───────────────────────── rejilla ─────────────────────────

        /// <summary>
        /// Agua del puerto (algo más de la mitad del mapa): el mar al sur, una dársena ancha que entra hasta el fondo
        /// y se abre en una dársena interior, y dos calas largas a los lados. Ocho de cada diez casillas de tierra
        /// quedan al alcance de las galeras, así que los barcos siguen teniendo blancos cuando cae la primera línea.
        /// </summary>
        public static bool AguaPuerto(int x, int y)
        {
            if (y < 12) return true;                                  // mar abierto
            if (x >= 16 && x <= 23 && y < 30) return true;            // dársena
            if (x >= 13 && x <= 26 && y >= 25 && y < 30) return true; // dársena interior
            if (x >= 3 && x <= 8 && y < 27) return true;              // cala del oeste
            if (x >= 31 && x <= 36 && y < 27) return true;            // cala del este
            return false;
        }

        /// <summary>
        /// Los puertos guardados con el mapa antiguo (menos agua) pueden tener edificios donde ahora hay mar:
        /// se trasladan al hueco libre más cercano.
        /// </summary>
        public int ReubicarFueraDelAgua()
        {
            if (!EsPuerto) return 0;
            int movidos = 0;
            foreach (var e in edificios.ToList())
            {
                int tam = T(e).tamano;
                bool moja = false;
                for (int i = 0; i < tam && !moja; i++) for (int j = 0; j < tam && !moja; j++) if (Agua(e.x + i, e.y + j)) moja = true;
                if (!moja) continue;
                edificios.Remove(e);
                if (HuecoCercano(e.x, Mathf.Max(e.y, 12), tam, out int rx, out int ry)) { e.x = rx; e.y = ry; edificios.Add(e); movidos++; }
                else if (!T(e).EsMuro) { HuecoCercano(20, 33, tam, out rx, out ry); e.x = rx; e.y = ry; edificios.Add(e); movidos++; }
            }
            return movidos;
        }
        public bool Agua(int x, int y) => EsPuerto && AguaPuerto(x, y);

        /// <summary>
        /// Las partidas guardadas antes de que los edificios emblemáticos crecieran (el centro de 4×4 a 6×6, etc.) pueden tener
        /// edificios que ahora se pisan o se salen de la parcela. Se colocan de mayor a menor: el que cabe se queda; el que no,
        /// prueba primero a crecer hacia los cuatro lados (centrado donde estaba) y si no, va al hueco libre más cercano.
        /// </summary>
        public int ReubicarSolapados()
        {
            if (cat == null || edificios.Count == 0) return 0;
            var todos = edificios.OrderByDescending(e => T(e).tamano).ThenBy(e => e.id).ToList();
            var orden = edificios.ToList();
            edificios = new List<Edificio>();
            int movidos = 0;
            foreach (var e in todos)
            {
                int tam = T(e).tamano;
                if (!Libre(e.x, e.y, tam))
                {
                    int rx, ry;
                    bool ok = false;
                    // centrado: el que crece de t a tam se desplaza (tam - t) / 2 hacia atrás; se prueban los desplazamientos cortos
                    foreach (var (dx, dy) in new[] { (-1, -1), (-2, -2), (-1, 0), (0, -1), (-2, -1), (-1, -2), (-3, -3), (1, 0), (0, 1), (1, 1) })
                        if (Libre(e.x + dx, e.y + dy, tam)) { e.x += dx; e.y += dy; ok = true; break; }
                    if (!ok && HuecoCercano(e.x, e.y, tam, out rx, out ry)) { e.x = rx; e.y = ry; ok = true; }
                    if (!ok) continue;                    // no cabe en ningún sitio (no debería pasar): se pierde
                    movidos++;
                }
                edificios.Add(e);
            }
            // se conserva el orden original de la lista (los ids y el orden de dibujo no cambian)
            edificios = orden.Where(edificios.Contains).ToList();
            return movidos;
        }

        public bool Dentro(int x, int y, int tam) => x >= 1 && y >= 1 && x + tam <= Tam - 1 && y + tam <= Tam - 1;

        public bool Libre(int x, int y, int tam, int ignorar = -1)
        {
            if (!Dentro(x, y, tam)) return false;
            if (EsPuerto)
                for (int i = 0; i < tam; i++) for (int j = 0; j < tam; j++) if (Agua(x + i, y + j)) return false;
            foreach (var e in edificios)
            {
                if (e.id == ignorar) continue;
                int t = T(e).tamano;
                if (x < e.x + t && x + tam > e.x && y < e.y + t && y + tam > e.y) return false;
            }
            return true;
        }

        public Edificio En(int cx, int cy)
        {
            foreach (var e in edificios)
            {
                int t = T(e).tamano;
                if (cx >= e.x && cx < e.x + t && cy >= e.y && cy < e.y + t) return e;
            }
            return null;
        }

        public bool HuecoCercano(int x, int y, int tam, out int rx, out int ry)
        {
            for (int r = 0; r < Tam; r++)
                for (int dx = -r; dx <= r; dx++)
                    for (int dy = -r; dy <= r; dy++)
                    {
                        if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) != r) continue;
                        if (Libre(x + dx, y + dy, tam)) { rx = x + dx; ry = y + dy; return true; }
                    }
            rx = ry = 0;
            return false;
        }

        // ───────────────────────── tiempo ─────────────────────────

        public List<string> Actualizar(double ahora)
        {
            var avisos = new List<string>();
            foreach (var e in edificios)
            {
                if (e.EnObra && ahora >= e.finObra)
                {
                    e.finObra = 0;
                    e.nivel++;
                    e.ultimo = ahora;
                    string msg = T(e).nombre + (e.nivel == 1 ? " construido." : " mejorado a nivel " + e.nivel + ".");
                    avisos.Add(msg);
                    P.Anotar(msg);
                }
                var t = T(e);
                if (t.categoria == "recurso")
                {
                    if (e.nivel > 0 && !e.EnObra)
                    {
                        double dt = Math.Max(0, ahora - e.ultimo);
                        e.almacenado = Math.Min(t.Nivel(e.nivel).capacidad, e.almacenado + Produccion(e) * dt / 60.0);
                    }
                    e.ultimo = ahora;
                }
            }

            // la cola avanza aunque el juego esté cerrado; se para si el edificio que entrena está en obras
            while (cola.Count > 0)
            {
                var t = cat.Tropa(cola[0]);
                if (t != null && !PuedeEntrenarAhora(t)) { colaInicio = ahora; break; }
                double fin = colaInicio + (t != null ? TiempoEntrenamiento(t) : 0);
                if (ahora < fin) break;
                cola.RemoveAt(0);
                colaInicio = fin;
                if (t == null) continue;
                var c = ejercito.FirstOrDefault(x => x.id == t.id);
                if (c == null) ejercito.Add(c = new CantidadTropa { id = t.id });
                c.n++;
            }
            if (cola.Count == 0) colaInicio = ahora;
            return avisos;
        }

        bool PuedeEntrenarAhora(TipoTropa t) => edificios.Any(e => e.tipo == t.edificio && e.nivel >= t.nivelEdificio && !e.EnObra)
                                               || edificios.Any(e => e.tipo == t.edificio && e.nivel > t.nivelEdificio);

        public double ProgresoCola(double ahora)
        {
            if (cola.Count == 0) return 0;
            var t = cat.Tropa(cola[0]);
            float tt = t != null ? TiempoEntrenamiento(t) : 1;
            return tt <= 0 ? 1 : Mathf.Clamp01((float)((ahora - colaInicio) / tt));
        }

        public double FinCola(double ahora)
        {
            double fin = colaInicio;
            foreach (var id in cola) { var t = cat.Tropa(id); if (t != null) fin += TiempoEntrenamiento(t); }
            return Math.Max(0, fin - ahora);
        }

        // ───────────────────────── acciones ─────────────────────────

        public Costo CosteCompra(TipoEdificio t)
        {
            int n = Cuenta(t.tipo);
            if (t.costesCompra != null && t.costesCompra.Length > 0)
                return Costo.De(Recurso.Oro, t.costesCompra[Mathf.Clamp(n, 0, t.costesCompra.Length - 1)]);
            return t.Nivel(1).coste;
        }

        public string MotivoNoConstruir(string t)
        {
            var tp = T(t);
            if (NivelCentro < tp.desbloqueaCentro) return "Necesita " + NombreCentro + " nivel " + tp.desbloqueaCentro;
            int max = tp.Maximo(NivelCentro);
            if (Cuenta(t) >= max)
                return max == 0 ? "Necesita " + NombreCentro + " nivel " + tp.desbloqueaCentro
                                : "Máximo " + max + " con " + NombreCentro + " a nivel " + NivelCentro;
            var f = P.Falta(CosteCompra(tp));
            if (f != null) return f;
            if (tp.Nivel(1).tiempo > 0 && ConstructoresLibres <= 0) return "Todos los constructores están ocupados";
            return null;
        }

        public Edificio Construir(string t, int x, int y, double ahora)
        {
            var tp = T(t);
            if (MotivoNoConstruir(t) != null || !Libre(x, y, tp.tamano)) return null;
            P.Pagar(CosteCompra(tp));
            int tiempo = tp.Nivel(1).tiempo;
            var e = Agregar(t, x, y, tiempo > 0 ? 0 : 1, ahora);
            if (tiempo > 0) e.finObra = ahora + tiempo;
            else P.Anotar(tp.nombre + " construido.");
            return e;
        }

        public string MotivoNoMejorar(Edificio e)
        {
            var t = T(e);
            if (e.EnObra) return "Ya está en obras";
            if (e.nivel >= t.NivelMaximo) return "Nivel máximo";
            if (e.tipo == Partida.TipoLaboratorio(tipo) && P.LaboratorioOcupado(tipo))
                return "Espera a que termine la mejora de " + cat.Nombre(P.MejoraEn(tipo));
            int req = t.CentroPara(e.nivel + 1);
            if (!t.EsCentro && NivelCentro < req) return "Necesita " + NombreCentro + " nivel " + req;
            if (t.EsCentro && EsPuerto && e.nivel + 1 > P.ciudad.NivelCentro)
                return "Necesita " + P.ciudad.NombreCentro + " nivel " + (e.nivel + 1);
            var n = t.Nivel(e.nivel + 1);
            var f = P.Falta(n.coste);
            if (f != null) return f + " (" + n.coste + ")";
            if (n.tiempo > 0 && ConstructoresLibres <= 0) return "Todos los constructores están ocupados";
            return null;
        }

        public bool Mejorar(Edificio e, double ahora)
        {
            if (MotivoNoMejorar(e) != null) return false;
            var t = T(e);
            var n = t.Nivel(e.nivel + 1);
            P.Pagar(n.coste);
            if (t.categoria == "recurso") Actualizar(ahora);
            if (n.tiempo > 0) e.finObra = ahora + n.tiempo;
            else { e.nivel++; P.Anotar(t.nombre + " mejorado a nivel " + e.nivel + "."); }
            return true;
        }

        public bool Mover(Edificio e, int x, int y)
        {
            if (!Libre(x, y, T(e).tamano, e.id)) return false;
            e.x = x; e.y = y;
            return true;
        }

        public double Recolectar(Edificio e)
        {
            var t = T(e);
            if (t.categoria != "recurso" || t.Produce == null) return 0;
            var r = t.Produce.Value;
            double hueco = P.Capacidad(r) - P.Cantidad(r);
            double v = Math.Floor(Math.Min(hueco, e.almacenado));
            if (v <= 0) return 0;
            e.almacenado -= v;
            P.Sumar(r, v);
            return v;
        }

        public Costo CosteEntrenar(TipoTropa t) => Costo.De(t.Pago, t.CosteEn(P.NivelTropa(t.id)));

        public string MotivoNoEntrenar(TipoTropa t)
        {
            if (t.heroe) return "Los héroes no se entrenan";
            var ed = T(t.edificio);
            if (Cuenta(t.edificio) == 0) return "Construye: " + ed.nombre;
            if (NivelEdificioMax(t.edificio) < t.nivelEdificio) return "Necesita " + ed.nombre + " nivel " + t.nivelEdificio;
            var f = P.Falta(CosteEntrenar(t));
            if (f != null) return f;
            if (EspacioEjercito + EspacioCola + t.espacio > CapacidadEjercito)
                return EsPuerto ? "Las dársenas están llenas" : "Los campamentos están llenos";
            return null;
        }

        public bool Entrenar(TipoTropa t, double ahora)
        {
            if (MotivoNoEntrenar(t) != null) return false;
            P.Pagar(CosteEntrenar(t));
            if (cola.Count == 0) colaInicio = ahora;
            cola.Add(t.id);
            return true;
        }

        public bool QuitarDeCola(int indice)
        {
            if (indice < 0 || indice >= cola.Count) return false;
            var t = cat.Tropa(cola[indice]);
            if (t != null) P.Sumar(CosteEntrenar(t));
            cola.RemoveAt(indice);
            if (indice == 0) colaInicio = Reloj.Ahora;
            return true;
        }

        public void QuitarTropas(string id, int n)
        {
            var c = ejercito.FirstOrDefault(x => x.id == id);
            if (c == null) return;
            c.n = Mathf.Max(0, c.n - n);
            if (c.n == 0) ejercito.Remove(c);
        }

        // ───────────────────────── botín ─────────────────────────

        /// <summary>
        /// Lo que se puede saquear de esta base, por edificio: una parte del tesoro (repartida por los almacenes
        /// de esta base según su capacidad) y una parte de lo que los productores tienen sin recoger.
        /// </summary>
        public Dictionary<int, float[]> RepartoBotin(float fraccionAlmacen = 0.2f, float fraccionProduccion = 0.6f)
        {
            var r = new Dictionary<int, float[]>();
            foreach (var e in edificios) r[e.id] = new float[4];
            foreach (Recurso rec in Enum.GetValues(typeof(Recurso)))
            {
                var lista = edificios.Where(e => (T(e).EsCentro || T(e).categoria == "almacen") && T(e).Guarda(rec)).ToList();
                double capPropia = lista.Sum(e => (double)Mathf.Max(1, T(e).Nivel(Mathf.Max(1, e.nivel)).capacidad));
                double capTotal = Math.Max(1, P.Bases.Sum(b => b.CapacidadPropia(rec)));
                double aqui = P.Cantidad(rec) * Math.Min(1, capPropia / capTotal);
                foreach (var e in lista)
                    r[e.id][(int)rec] += (float)(aqui * fraccionAlmacen * Mathf.Max(1, T(e).Nivel(Mathf.Max(1, e.nivel)).capacidad) / capPropia);
            }
            foreach (var e in edificios)
            {
                var t = T(e);
                if (t.categoria != "recurso" || t.Produce == null) continue;
                r[e.id][(int)t.Produce.Value] += (float)(e.almacenado * fraccionProduccion);
            }
            return r;
        }
    }
}
