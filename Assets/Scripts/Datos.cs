using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    public enum Recurso { Oro, Comida, Madera, Marmol }

    /// <summary>Un precio en los cuatro recursos.</summary>
    [Serializable]
    public class Costo
    {
        public int oro, comida, madera, marmol;

        public int this[Recurso r] => r == Recurso.Oro ? oro : r == Recurso.Comida ? comida : r == Recurso.Madera ? madera : marmol;
        public bool Vacio => oro + comida + madera + marmol == 0;

        public static Costo De(Recurso r, int v)
        {
            var c = new Costo();
            switch (r)
            {
                case Recurso.Oro: c.oro = v; break;
                case Recurso.Comida: c.comida = v; break;
                case Recurso.Madera: c.madera = v; break;
                default: c.marmol = v; break;
            }
            return c;
        }

        public Costo Por(float f) => new Costo
        {
            oro = Mathf.RoundToInt(oro * f), comida = Mathf.RoundToInt(comida * f),
            madera = Mathf.RoundToInt(madera * f), marmol = Mathf.RoundToInt(marmol * f),
        };

        public override string ToString()
        {
            var p = new List<string>();
            foreach (Recurso r in Enum.GetValues(typeof(Recurso)))
                if (this[r] > 0) p.Add(Texto.Num(this[r]) + " " + Texto.Recurso(r));
            return p.Count == 0 ? "gratis" : string.Join(" · ", p);
        }
    }

    /// <summary>Cantidades de los cuatro recursos (el tesoro de una partida o lo que guarda una base rival).</summary>
    [Serializable]
    public class Recursos
    {
        public double oro, comida, madera, marmol;

        public double this[Recurso r]
        {
            get => r == Recurso.Oro ? oro : r == Recurso.Comida ? comida : r == Recurso.Madera ? madera : marmol;
            set
            {
                switch (r)
                {
                    case Recurso.Oro: oro = value; break;
                    case Recurso.Comida: comida = value; break;
                    case Recurso.Madera: madera = value; break;
                    default: marmol = value; break;
                }
            }
        }
    }

    /// <summary>Un efecto con número: «produccion:oro +20 %», «dano:infanteria +10 %», «vida:muro +25 %»…</summary>
    [Serializable]
    public class Modificador
    {
        public string tipo;
        public float valor; // en tanto por ciento
    }

    [Serializable]
    public class NivelEdificio
    {
        public int centro = -1;      // nivel del centro necesario (-1 = el propio nivel)
        public Costo coste = new Costo();
        public int tiempo;           // segundos de construcción
        public int vida;
        public int produccion;       // por minuto (productores)
        public int capacidad;        // almacenes, productores, centro y campamentos
        public int dano;             // defensas
    }

    [Serializable]
    public class NombreLocal
    {
        public string tipo;
        public string nombre;
        public string descripcion;
    }

    [Serializable]
    public class TipoEdificio
    {
        public string tipo;
        public string @base = "ciudad"; // ciudad o puerto
        public string nombre;
        public string descripcion;
        public string forma;            // geometría que usa (por defecto, el propio tipo)
        public int tamano = 3;
        public string categoria;        // centro, recurso, almacen, militar, defensa, muro, otro
        public string produce;          // oro / comida / madera / marmol
        public string[] guarda;         // recursos que guarda
        public int desbloqueaCentro = 1;
        public int[] maximos;           // cuántos se pueden tener según el nivel del centro
        public int[] costesCompra;      // si existe, oro para comprar el n-ésimo (constructores)
        public float alcance, alcanceMin, cadencia = 1f, salpicadura, ralentiza, acumula;
        public bool aire = true;        // si las defensas alcanzan a las tropas voladoras
        public string proyectil;
        public NivelEdificio[] niveles;

        public bool EsDefensa => categoria == "defensa";
        public bool EsMuro => categoria == "muro";
        public bool EsCentro => categoria == "centro";
        public int NivelMaximo => niveles.Length;
        public string Forma => string.IsNullOrEmpty(forma) ? tipo : forma;
        public Recurso? Produce => string.IsNullOrEmpty(produce) ? (Recurso?)null : Texto.ParseRecurso(produce);
        public bool Guarda(Recurso r) => guarda != null && guarda.Any(g => Texto.ParseRecurso(g) == r);

        public NivelEdificio Nivel(int n) => niveles[Mathf.Clamp(n, 1, niveles.Length) - 1];

        public int CentroPara(int n)
        {
            var c = Nivel(n).centro;
            return c >= 0 ? c : n;
        }

        public int Maximo(int nivelCentro)
        {
            if (maximos == null || maximos.Length == 0) return 1;
            return maximos[Mathf.Clamp(nivelCentro, 1, maximos.Length) - 1];
        }

        public TipoEdificio Copia() => (TipoEdificio)MemberwiseClone();
    }

    [Serializable]
    public class Bonificacion
    {
        public string texto;
        public Modificador[] modificadores;
    }

    /// <summary>Una tarjeta de la historia de una civilización: una casa, un clan, un lugar…</summary>
    [Serializable]
    public class FichaCronica
    {
        public string id, nombre, subtitulo, texto;
        public bool propuesta;    // ampliación de la Biblia aún no confirmada en el manuscrito
    }

    /// <summary>Una sección de la historia (Historia, Casas, Clanes, Lugares…), con su texto y sus tarjetas.</summary>
    [Serializable]
    public class SeccionCronica
    {
        public string id, titulo, icono, texto;
        public FichaCronica[] fichas;
    }

    /// <summary>La historia de una civilización, para el menú (Resources/Datos/cronicas.json, escrito a mano desde el canon).</summary>
    [Serializable]
    public class CronicaCiv
    {
        public string civ, resumen;
        public SeccionCronica[] secciones;
    }

    [Serializable] public class ListaCronicas { public CronicaCiv[] cronicas; }

    [Serializable]
    public class Civilizacion
    {
        public string id, nombre, ciudad, puerto, titulo, estilo, lema, descripcion, decoracion, consejo;
        public Bonificacion bonificacion;
        public string colorSuelo, colorSuelo2, colorCamino, colorPiedra, colorPiedra2, colorTecho, colorMadera,
                      colorAcento, colorEstandarte, colorTropa, colorTropa2, colorPiel, colorVela;
        public string[] lugares, puertos, senores;
        public NombreLocal[] nombres;
        public TipoEdificio especial;

        public Color C(string hex)
        {
            Color c;
            return !string.IsNullOrEmpty(hex) && ColorUtility.TryParseHtmlString(hex, out c) ? c : Color.magenta;
        }

        public Color Suelo => C(colorSuelo);
        public Color Suelo2 => C(colorSuelo2);
        public Color Camino => C(colorCamino);
        public Color Piedra => C(colorPiedra);
        public Color Piedra2 => C(colorPiedra2);
        public Color Techo => C(colorTecho);
        public Color Madera => C(colorMadera);
        public Color Acento => C(colorAcento);
        public Color Estandarte => C(colorEstandarte);
        public Color Tropa => C(colorTropa);
        public Color Tropa2 => C(colorTropa2);
        public Color Piel => C(colorPiel);
        public Color Vela => string.IsNullOrEmpty(colorVela) ? Estandarte : C(colorVela);

        /// <summary>Bonificación propia de la civilización, en tanto por uno.</summary>
        public float Mod(string tipo)
        {
            if (bonificacion?.modificadores == null) return 0;
            return bonificacion.modificadores.Where(m => m.tipo == tipo).Sum(m => m.valor) / 100f;
        }
    }

    /// <summary>Habilidad activa de un héroe (se usa una vez por batalla).</summary>
    [Serializable]
    public class Habilidad
    {
        public string nombre, descripcion;
        public string tipo;          // escudo, furia, aura, golpe, lluvia, invocar, curar
        public float valor;          // daño (golpe/lluvia), fracción (escudo, furia, aura) o cura
        public float duracion;
        public float radio;
        public float cura;           // fracción de vida que recuperan los afectados
        public float alcanceExtra;   // furia: alcance de más
        public float roboVida;       // furia: fracción del daño que cura
        public string invoca;        // invocar: id de la tropa
        public int cantidad;
    }

    [Serializable]
    public class TipoTropa
    {
        public string id, civ, nombre, descripcion;
        public string @base = "ciudad";       // ciudad o puerto
        public string clase = "infanteria";   // infanteria, distancia, caballeria, asedio, curandero, criatura, barco, transporte, bestiaMarina
        public string edificio = "cuartel";   // edificio que la entrena (cuartel, guarida, astillero)
        public int nivelEdificio = 1;         // nivel de ese edificio que la desbloquea
        public int centro;                    // héroes: nivel del centro que los desbloquea
        public bool heroe, invocada;          // invocada: solo aparece con habilidades o transportes
        public string forma = "infante";
        public string arma;
        public bool escudo, casco, vuela, naval, anfibio, ignoraMuros;
        public string pelo, colorPropio;
        public float tamano = 1f;
        public float vida, dano, cura, cadencia = 1f, alcance = 0.8f, salpicadura, velocidad = 1.5f;
        public int espacio = 1, coste, tiempo;
        public string recurso = "comida";     // con qué se paga el entrenamiento
        public string objetivo = "cualquiera"; // cualquiera, defensas, recursos, muros, aliados, costa
        public float multRecursos = 1f, multMuros = 1f;
        public float mejora = 0.12f;          // crecimiento de vida y daño por nivel
        public int nivelMaximo = 7;
        public string carga;                  // transporte: tropa que desembarca
        public int cargaN;
        public float auraDano, auraRadio;     // aura pasiva (héroes)
        public Habilidad habilidad;

        public bool Distancia => alcance >= 2f;
        public Recurso Pago => Texto.ParseRecurso(recurso);
        public bool EsCriatura => clase == "criatura" || clase == "bestiaMarina";

        /// <summary>Multiplicador de vida y daño en el nivel n.</summary>
        public float Factor(int n) => Mathf.Pow(1f + mejora, Mathf.Max(0, n - 1));
        public int CosteEn(int n) => Mathf.RoundToInt(coste * (1f + 0.12f * (n - 1)));

        /// <summary>Lo que cuesta subirla del nivel n-1 al n.</summary>
        public Costo CosteMejora(int n)
        {
            if (heroe)
                return new Costo { oro = Mathf.RoundToInt(1500 * Mathf.Pow(n, 1.45f) / 50) * 50, comida = Mathf.RoundToInt(600 * Mathf.Pow(n, 1.45f) / 50) * 50 };
            float baseC = Mathf.Max(30, coste) * (espacio >= 4 ? 18 : 28) * Mathf.Pow(n - 1, 1.55f);
            int v = Mathf.RoundToInt(baseC / 50) * 50;
            return EsCriatura ? new Costo { oro = v, marmol = v / 4 } : naval ? new Costo { madera = v / 2, oro = v / 2 } : new Costo { oro = v };
        }

        public int TiempoMejora(int n) => heroe ? 30 * n : Mathf.RoundToInt(18 * Mathf.Pow(n - 1, 1.5f));
    }

    [Serializable]
    public class Investigacion
    {
        public string id, nombre, rama, descripcion, requiere;
        public int centro;
        public Costo coste = new Costo();
        public int tiempo;
        public Modificador[] efectos;
    }

    [Serializable]
    public class Edicto
    {
        public string id, nombre, descripcion;
        public int centro;
        public Modificador[] efectos;
    }

    [Serializable] class ListaCivs { public Civilizacion[] civilizaciones; }
    [Serializable] class ListaEdificios { public TipoEdificio[] edificios; }
    [Serializable] class ListaTropas { public TipoTropa[] tropas; }
    [Serializable] class ListaInvestigaciones { public Investigacion[] investigaciones; }
    [Serializable] class ListaEdictos { public Edicto[] edictos; }
    [Serializable] class ListaPociones { public Pocion[] pociones; }

    /// <summary>
    /// Una poción de alquimia (los «hechizos» de Clash): se destila en el taller de alquimia de la ciudad y se lanza
    /// en cualquier punto del mapa durante un ataque. Efectos: fuego, cura, furia, hielo, acido, niebla.
    /// </summary>
    [Serializable]
    public class Pocion
    {
        public string id, nombre, descripcion, efecto, color;
        public int nivelTaller = 1, espacio = 1, tiempo = 40, centro = 3, nivelMaximo = 5;
        public float radio = 3, valor, duracion;
        public Costo coste = new Costo();

        /// <summary>Cada nivel hace la poción un 15 % más fuerte (o más larga).</summary>
        public float Factor(int n) => 1f + 0.15f * Mathf.Max(0, n - 1);

        public Color Color
        {
            get { return ColorUtility.TryParseHtmlString("#" + color, out var c) ? c : new Color(0.8f, 0.5f, 1f); }
        }

        public Costo CosteMejora(int n)
        {
            float b = (coste.oro + coste.comida + coste.marmol) * 7f * Mathf.Pow(Mathf.Max(1, n - 1), 1.5f);
            return new Costo { oro = Mathf.RoundToInt(b * 0.7f / 50) * 50, marmol = Mathf.RoundToInt(b * 0.3f / 50) * 50 };
        }

        public int TiempoMejora(int n) => Mathf.RoundToInt(25 * Mathf.Pow(Mathf.Max(1, n - 1), 1.5f));
    }

    /// <summary>Todo el contenido del juego, leído de Resources/Datos/*.json.</summary>
    public class Catalogo
    {
        public readonly List<Civilizacion> Civs = new List<Civilizacion>();
        public readonly List<TipoEdificio> Edificios = new List<TipoEdificio>();
        public readonly List<TipoTropa> Tropas = new List<TipoTropa>();
        public readonly List<Investigacion> Investigaciones = new List<Investigacion>();
        public readonly List<Edicto> Edictos = new List<Edicto>();
        public readonly List<Pocion> Pociones = new List<Pocion>();
        public readonly List<CronicaCiv> Cronicas = new List<CronicaCiv>();
        public CronicaCiv Cronica(string civ) => Cronicas.FirstOrDefault(c => c.civ == civ);
        readonly Dictionary<string, TipoEdificio> cacheTipos = new Dictionary<string, TipoEdificio>();

        public static Catalogo Cargar()
        {
            var c = new Catalogo();
            c.Civs.AddRange(Leer<ListaCivs>("civilizaciones").civilizaciones);
            c.Edificios.AddRange(Leer<ListaEdificios>("edificios").edificios);
            c.Tropas.AddRange(Leer<ListaTropas>("tropas").tropas);
            c.Investigaciones.AddRange(Leer<ListaInvestigaciones>("investigaciones").investigaciones);
            c.Edictos.AddRange(Leer<ListaEdictos>("edictos").edictos);
            c.Pociones.AddRange(Leer<ListaPociones>("pociones").pociones);
            try { c.Cronicas.AddRange(Leer<ListaCronicas>("cronicas").cronicas ?? new CronicaCiv[0]); }
            catch (Exception ex) { Debug.LogWarning("[SoE] Sin crónicas: " + ex.Message); }
            return c;
        }

        static T Leer<T>(string nombre)
        {
            // «-contenido <carpeta>»: lee los JSON de esa carpeta (para probar el equilibrio sin recompilar)
            var dir = Juego.Argumento("-contenido");
            if (!string.IsNullOrEmpty(dir) && System.IO.File.Exists(System.IO.Path.Combine(dir, nombre + ".json")))
                return JsonUtility.FromJson<T>(System.IO.File.ReadAllText(System.IO.Path.Combine(dir, nombre + ".json")));
            var t = Resources.Load<TextAsset>("Datos/" + nombre);
            if (t == null) throw new Exception("Falta Resources/Datos/" + nombre + ".json");
            return JsonUtility.FromJson<T>(t.text);
        }

        public Civilizacion Civ(string id) => Civs.FirstOrDefault(c => c.id == id) ?? Civs[0];

        /// <summary>Tipos que aparecen en la tienda de una base, en orden.</summary>
        public IEnumerable<string> TiposTienda(string baseTipo)
        {
            foreach (var e in Edificios)
            {
                if (e.@base != baseTipo || e.EsCentro) continue;
                yield return e.tipo;
                if (e.tipo == "catapulta") yield return "especial";
            }
        }

        public string TipoCentro(string baseTipo) => baseTipo == "puerto" ? "capitania" : "centro";

        /// <summary>El tipo de edificio con el nombre y los datos propios de la civilización.</summary>
        public TipoEdificio Tipo(Civilizacion civ, string tipo)
        {
            string clave = civ.id + "/" + tipo;
            TipoEdificio t;
            if (cacheTipos.TryGetValue(clave, out t)) return t;
            if (tipo == "especial") { t = civ.especial.Copia(); t.@base = "ciudad"; }
            else
            {
                var base_ = Edificios.FirstOrDefault(e => e.tipo == tipo);
                if (base_ == null) throw new Exception("Tipo de edificio desconocido: " + tipo);
                t = base_.Copia();
                var local = civ.nombres?.FirstOrDefault(n => n.tipo == tipo);
                if (local != null)
                {
                    if (!string.IsNullOrEmpty(local.nombre)) t.nombre = local.nombre;
                    if (!string.IsNullOrEmpty(local.descripcion)) t.descripcion = local.descripcion;
                }
            }
            cacheTipos[clave] = t;
            return t;
        }

        public List<TipoTropa> TropasDe(Civilizacion civ, string baseTipo) =>
            Tropas.Where(t => t.civ == civ.id && t.@base == baseTipo && !t.invocada).ToList();
        public TipoTropa Tropa(string id) => Tropas.FirstOrDefault(t => t.id == id);
        public List<TipoTropa> HeroesDe(Civilizacion civ, string baseTipo) =>
            Tropas.Where(t => t.civ == civ.id && t.heroe && t.@base == baseTipo).OrderBy(t => t.centro).ToList();
        public Investigacion Investigacion(string id) => Investigaciones.FirstOrDefault(i => i.id == id);
        public Edicto Edicto(string id) => Edictos.FirstOrDefault(e => e.id == id);
        public Pocion Pocion(string id) => Pociones.FirstOrDefault(p => p.id == id);
        /// <summary>Nombre de una tropa o de una poción.</summary>
        public string Nombre(string id) => Tropa(id)?.nombre ?? Pocion(id)?.nombre ?? id;
    }

    public static class Texto
    {
        public static string Num(double n)
        {
            n = Math.Floor(n);
            return n.ToString("#,0", System.Globalization.CultureInfo.GetCultureInfo("es-ES"));
        }

        public static string Tiempo(double segundos)
        {
            if (segundos <= 0) return "al instante";
            int s = Mathf.CeilToInt((float)segundos);
            if (s < 60) return s + " s";
            if (s < 3600) return (s / 60) + " min" + (s % 60 > 0 ? " " + (s % 60) + " s" : "");
            return (s / 3600) + " h " + ((s % 3600) / 60) + " min";
        }

        public static string Recurso(Recurso r) =>
            r == Dominios.Recurso.Oro ? "oro" : r == Dominios.Recurso.Comida ? "comida" : r == Dominios.Recurso.Madera ? "madera" : "mármol";

        public static Recurso ParseRecurso(string s)
        {
            switch (s)
            {
                case "comida": case "grano": return Dominios.Recurso.Comida;
                case "madera": return Dominios.Recurso.Madera;
                case "marmol": case "mármol": return Dominios.Recurso.Marmol;
                default: return Dominios.Recurso.Oro;
            }
        }

        public static string Pct(float v) => (v >= 0 ? "+" : "−") + Mathf.RoundToInt(Mathf.Abs(v)) + " %";

        /// <summary>Texto legible de un modificador.</summary>
        public static string Mod(Modificador m)
        {
            string que;
            var p = m.tipo.Split(':');
            string sub = p.Length > 1 ? p[1] : "";
            switch (p[0])
            {
                case "produccion": que = sub == "todas" ? "producción de todo" : "producción de " + Recurso(ParseRecurso(sub)); break;
                case "produccionPuerto": que = "producción del puerto"; break;
                case "almacen": que = "capacidad de los almacenes"; break;
                case "botin": que = "botín"; break;
                case "entrenamiento": que = "velocidad de entrenamiento"; break;
                case "espacio": que = "espacio en los campamentos"; break;
                case "dano": que = "daño de " + Clase(sub); break;
                case "vida": que = "vida de " + Clase(sub); break;
                case "alcance": que = "alcance de las defensas"; break;
                case "heroe": que = "recuperación de los héroes"; break;
                case "danoMuros": que = "daño contra murallas"; break;
                default: que = m.tipo; break;
            }
            return que + " " + Pct(m.valor);
        }

        public static string Clase(string c)
        {
            switch (c)
            {
                case "infanteria": return "la infantería";
                case "distancia": return "las tropas a distancia";
                case "caballeria": return "la caballería";
                case "asedio": return "las tropas de asedio";
                case "curandero": return "los curanderos";
                case "criatura": return "las criaturas";
                case "barco": return "los barcos";
                case "bestiaMarina": return "las bestias marinas";
                case "heroe": return "los héroes";
                case "muro": return "las murallas";
                case "defensa": return "las defensas";
                case "todas": return "todas las tropas";
                default: return c;
            }
        }
    }
}
