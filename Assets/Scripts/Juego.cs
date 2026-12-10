using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    public enum Modo { Menu, Ciudad, Colocando, Batalla, Resultado }

    /// <summary>
    /// Controlador principal. Crea la cámara, la luz y la interfaz, y lleva el estado:
    /// menú → base (ciudad o puerto: construir, entrenar, investigar) → batalla (atacar o defender) → resultado.
    /// </summary>
    public class Juego : MonoBehaviour
    {
        public static Juego Instancia { get; private set; }

        public Catalogo Cat { get; private set; }
        public Modo Modo { get; private set; } = Modo.Menu;
        public Partida Partida { get; private set; }
        /// <summary>La base que se está viendo: la ciudad o el puerto.</summary>
        public Base Ciudad { get; private set; }
        public VistaCiudad Vista { get; private set; }
        public CamaraCiudad Cam { get; private set; }
        public Batalla Batalla { get; private set; }
        public ResultadoBatalla Resultado { get; private set; }
        public Edificio Seleccionado { get; private set; }
        public Partida Rival { get; private set; }
        public string TropaElegida;
        public string TipoColocando { get; private set; }
        public Edificio Moviendo { get; private set; }
        public bool ColocacionValida { get; private set; }
        public readonly List<(string texto, float hasta)> Avisos = new List<(string, float)>();

        Light sol;
        AudioSource musica, musica2;
        AudioClip[] pistas;
        string listaMusica;
        const float VolumenMusica = 0.35f, Fundido = 2.5f;
        GameObject fantasma, marcoFantasma;
        Vector2Int celdaFantasma = new Vector2Int(-99, -99);
        int semillaRival;
        float siguienteTic, siguienteGuardado, siguienteDespliegue;
        Vector2 ratonInicio, ratonAnterior;
        bool pulsando, arrastrando;

        void Awake()
        {
            Instancia = this;
            Application.targetFrameRate = 60;
            Cat = Catalogo.Cargar();
            var arg = Argumento("-datos");
            if (!string.IsNullOrEmpty(arg)) { System.IO.Directory.CreateDirectory(arg); Partida.Carpeta = arg; }
            Partida.TraerPartidasAntiguas();
            gameObject.AddComponent<Nube>();   // la cuenta y las partidas en la nube (después de fijar la carpeta de -datos)

            var camGo = new GameObject("Camara");
            camGo.tag = "MainCamera";
            var cam = camGo.AddComponent<Camera>();
            cam.clearFlags = CameraClearFlags.SolidColor;
            cam.fieldOfView = 40;
            cam.nearClipPlane = 0.3f;
            cam.farClipPlane = 400f;
            camGo.AddComponent<AudioListener>();
            Cam = camGo.AddComponent<CamaraCiudad>();
            Cam.FuenteZona = ZonaOcupada;
            Cam.VerParcela = () => Modo == Modo.Colocando;

            var solGo = new GameObject("Sol");
            sol = solGo.AddComponent<Light>();
            sol.type = LightType.Directional;
            sol.shadows = LightShadows.Soft;
            sol.shadowStrength = 0.65f;
            solGo.transform.rotation = Quaternion.Euler(48, -35, 0);
            QualitySettings.shadowDistance = 90;
            // de cerca se ven los detalles: bordes suavizados, texturas nítidas en ángulo y sombras finas
            QualitySettings.antiAliasing = 4;
            QualitySettings.anisotropicFiltering = AnisotropicFiltering.ForceEnable;
            QualitySettings.shadowResolution = ShadowResolution.VeryHigh;
            QualitySettings.shadowCascades = 4;

            // dos fuentes para fundir una pista con la siguiente
            bool mudo = PlayerPrefs.GetInt("SoE_Silencio", 0) == 1;
            musica = gameObject.AddComponent<AudioSource>();
            musica2 = gameObject.AddComponent<AudioSource>();
            foreach (var m in new[] { musica, musica2 }) { m.loop = false; m.volume = 0; m.mute = mudo; m.playOnAwake = false; }

            cam.cullingMask &= ~(1 << Miniaturas.Capa); // la capa de los iconos 3D solo la ve su cámara
            gameObject.AddComponent<Miniaturas>();
            gameObject.AddComponent<Interfaz>();
            AmbienteMenu();
        }

        public static string Argumento(string nombre)
        {
            var args = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(args, nombre);
            return i >= 0 && i + 1 < args.Length ? args[i + 1] : null;
        }

        // ───────────────────────── ambiente ─────────────────────────

        void AmbienteMenu()
        {
            Camera.main.backgroundColor = new Color(0.08f, 0.07f, 0.06f);
            RenderSettings.fog = false;
            Musica("Menu");
        }

        void Ambiente(Civilizacion civ)
        {
            Color cielo, luz, equ;
            float niebla;
            switch (civ.estilo)
            {
                case "celta": cielo = new Color(0.62f, 0.68f, 0.72f); luz = new Color(0.95f, 0.95f, 0.92f); equ = new Color(0.5f, 0.55f, 0.55f); niebla = 0.010f; break;
                case "nordico": cielo = new Color(0.7f, 0.76f, 0.82f); luz = new Color(0.92f, 0.94f, 1f); equ = new Color(0.55f, 0.58f, 0.62f); niebla = 0.008f; break;
                case "persa": cielo = new Color(0.86f, 0.74f, 0.6f); luz = new Color(1f, 0.9f, 0.75f); equ = new Color(0.7f, 0.55f, 0.42f); niebla = 0.006f; break;
                case "nilotico": cielo = new Color(0.78f, 0.82f, 0.86f); luz = new Color(1f, 0.94f, 0.8f); equ = new Color(0.7f, 0.62f, 0.48f); niebla = 0.005f; break;
                default: cielo = new Color(0.66f, 0.78f, 0.9f); luz = new Color(1f, 0.95f, 0.85f); equ = new Color(0.6f, 0.6f, 0.55f); niebla = 0.005f; break;
            }
            Camera.main.backgroundColor = cielo;
            sol.color = luz;
            sol.intensity = civ.estilo == "celta" ? 0.8f : civ.estilo == "persa" || civ.estilo == "nilotico" ? 0.82f : 0.9f;
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            RenderSettings.ambientSkyColor = Color.Lerp(cielo, Color.white, 0.1f) * 0.55f;
            RenderSettings.ambientEquatorColor = equ * 0.5f;
            RenderSettings.ambientGroundColor = civ.Suelo * 0.3f;
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogColor = cielo;
            RenderSettings.fogDensity = niebla;
        }

        // ───────────────────────── música ─────────────────────────
        // Las pistas están en Resources/Musica y se llaman «Lista_Nombre»: Menu, Ciudad, Batalla, Asedio, Victoria y Derrota.
        // En cada lista suenan una tras otra, en orden aleatorio y fundidas; Victoria y Derrota suenan una vez y
        // luego vuelve la música de la base.

        /// <summary>Pasa a la lista de música pedida (si ya suena, no hace nada).</summary>
        void Musica(string lista)
        {
            if (lista == listaMusica && musica.isPlaying) return;
            listaMusica = lista;
            SiguientePista();
        }

        public string PistaActual => musica != null && musica.clip != null ? musica.clip.name : null;

        AudioClip[] Pistas(string lista)
        {
            if (pistas == null) pistas = Resources.LoadAll<AudioClip>("Musica");
            return pistas.Where(c => c.name.StartsWith(lista + "_", System.StringComparison.Ordinal)).ToArray();
        }

        void SiguientePista()
        {
            var l = Pistas(listaMusica);
            if (l.Length == 0) return;
            var actual = musica.clip;
            var otras = l.Where(c => c != actual).ToArray();
            var clip = otras.Length > 0 ? otras[Random.Range(0, otras.Length)] : l[0];
            // la que sonaba se apaga en la otra fuente y la nueva entra poco a poco
            var t = musica; musica = musica2; musica2 = t;
            musica.clip = clip;
            musica.volume = 0;
            musica.Play();
        }

        void ActualizarMusica()
        {
            if (musica == null) return;
            float paso = Time.unscaledDeltaTime * VolumenMusica / Fundido;
            musica.volume = Mathf.MoveTowards(musica.volume, VolumenMusica, paso);
            musica2.volume = Mathf.MoveTowards(musica2.volume, 0, paso);
            if (musica2.isPlaying && musica2.volume <= 0) musica2.Stop();
            if (musica.clip == null) return;
            bool acaba = musica.isPlaying ? musica.time >= musica.clip.length - Fundido : musica.volume >= VolumenMusica && !musica.mute;
            if (!acaba) return;
            if (listaMusica == "Victoria" || listaMusica == "Derrota") listaMusica = Modo == Modo.Menu ? "Menu" : "Ciudad";
            SiguientePista();
        }

        public bool Silencio
        {
            get => musica.mute;
            set { musica.mute = musica2.mute = value; PlayerPrefs.SetInt("SoE_Silencio", value ? 1 : 0); }
        }

        public void Avisar(string texto)
        {
            Avisos.Add((texto, Time.unscaledTime + 3.5f));
            if (Avisos.Count > 5) Avisos.RemoveAt(0);
        }

        // ───────────────────────── menú y bases ─────────────────────────

        public void Fundar(string civId)
        {
            var civ = Cat.Civ(civId);
            Partida = Partida.Nueva(Cat, civ);
            if (Nube.Activa) Partida.senor = Nube.Usuario;   // el nombre del perfil, el de la cuenta (se puede cambiar)
            Partida.Guardar();
            EntrarBase("ciudad");
            Avisar("Bienvenido a " + Partida.nombre + ". Construye, entrena y conquista.");
        }

        public void Continuar(string civId)
        {
            var p = Partida.Cargar(Cat, civId);
            if (p == null) { Avisar("No se pudo abrir la partida guardada."); return; }
            Partida = p;
            var avisos = Partida.Actualizar(Reloj.Ahora);
            EntrarBase("ciudad");
            if (avisos.Count > 0) Avisar("Mientras no estabas: " + string.Join(" ", avisos.Take(3)));
        }

        int SemillaBase => (Partida.civ + Ciudad.tipo).GetHashCode() & 0xffff;

        /// <summary>Pasa a ver la ciudad o el puerto. El puerto se funda la primera vez que se visita.</summary>
        public bool EntrarBase(string tipo)
        {
            if (tipo == "puerto" && Partida.puerto == null)
            {
                if (!Partida.PuertoDisponible) { Avisar("El puerto se abre con " + Partida.ciudad.NombreCentro + " nivel " + Partida.CentroPuerto + "."); return false; }
                Partida.AbrirPuerto(Reloj.Ahora);
                Partida.Guardar();
                Avisar("Fundado el puerto: " + Partida.puerto.nombre + ". Tiene sus propios constructores y su propia flota.");
            }
            CancelarColocacion();
            Seleccionar(null);
            Ciudad = Partida.BaseDe(tipo);
            if (Vista != null) Destroy(Vista.gameObject);
            var go = new GameObject(Ciudad.EsPuerto ? "Puerto" : "Ciudad");
            Vista = go.AddComponent<VistaCiudad>();
            Vista.Iniciar(Ciudad, SemillaBase);
            Ambiente(Ciudad.Civ);
            CentrarCamara(34);
            Modo = Modo.Ciudad;
            Musica("Ciudad");
            return true;
        }

        public void CambiarBase() => EntrarBase(Ciudad.EsPuerto ? "ciudad" : "puerto");

        /// <summary>
        /// La parte de la base que la cámara encuadra de lejos: sus edificios más un margen para seguir construyendo (o para
        /// desplegar las tropas), con un mínimo de 14×14 casillas y sin salir de la parcela.
        /// </summary>
        Rect ZonaOcupada()
        {
            var b = Batalla != null ? Batalla.Defensor : Ciudad;
            var todo = new Rect(0, 0, Base.Tam, Base.Tam);
            if (b == null || b.edificios == null || b.edificios.Count == 0) return todo;
            float x0 = float.MaxValue, z0 = float.MaxValue, x1 = float.MinValue, z1 = float.MinValue;
            foreach (var e in b.edificios)
            {
                int t = b.cat != null ? Mathf.Max(1, b.T(e).tamano) : 3;
                x0 = Mathf.Min(x0, e.x); z0 = Mathf.Min(z0, e.y);
                x1 = Mathf.Max(x1, e.x + t); z1 = Mathf.Max(z1, e.y + t);
            }
            const float margen = 2f, minimo = 14f;
            x0 -= margen; z0 -= margen; x1 += margen; z1 += margen;
            float ex = Mathf.Max(0, minimo - (x1 - x0)) * 0.5f, ez = Mathf.Max(0, minimo - (z1 - z0)) * 0.5f;
            x0 -= ex; x1 += ex; z0 -= ez; z1 += ez;
            // en el puerto el mar (al sur) es parte del juego: por ahí llegan y despliegan los barcos
            if (b.EsPuerto) z0 = 0;
            // dentro de la parcela, desplazando si se sale por un lado
            if (x0 < 0) { x1 -= x0; x0 = 0; }
            if (z0 < 0) { z1 -= z0; z0 = 0; }
            if (x1 > Base.Tam) { x0 -= x1 - Base.Tam; x1 = Base.Tam; }
            if (z1 > Base.Tam) { z0 -= z1 - Base.Tam; z1 = Base.Tam; }
            x0 = Mathf.Max(0, x0); z0 = Mathf.Max(0, z0);
            return Rect.MinMaxRect(x0, z0, x1, z1);
        }

        /// <summary>Encuadra la zona ocupada de la base en la pantalla, como en Clash (la distancia ya no se usa: se calcula).</summary>
        void CentrarCamara(float distancia) => Cam.Encuadrar();

        public void VolverAlMenu()
        {
            CancelarColocacion();
            if (Partida != null) Partida.Guardar();
            Nube.Ya();
            if (Vista != null) Destroy(Vista.gameObject);
            if (Batalla != null) Destroy(Batalla.gameObject);
            Vista = null;
            Batalla = null;
            Ciudad = null;
            Partida = null;
            Seleccionado = null;
            Modo = Modo.Menu;
            AmbienteMenu();
        }

        void Update()
        {
            ActualizarMusica();
            if (Partida != null && Time.unscaledTime >= siguienteTic)
            {
                siguienteTic = Time.unscaledTime + 0.5f;
                foreach (var a in Partida.Actualizar(Reloj.Ahora)) Avisar(a);
                if (Vista != null && Vista.gameObject.activeSelf) Vista.Sincronizar();
                if (Time.unscaledTime >= siguienteGuardado) { siguienteGuardado = Time.unscaledTime + 10; Partida.Guardar(); }
            }
            Avisos.RemoveAll(a => a.hasta < Time.unscaledTime);
            Teclado();
            Raton();
            if (Modo == Modo.Colocando) ActualizarFantasma();
        }

        void OnApplicationPause(bool pausa) { if (pausa && Partida != null) Partida.Guardar(); }
        void OnApplicationQuit() { if (Partida != null && Modo != Modo.Batalla) Partida.Guardar(); }

        void Teclado()
        {
            if (GUIUtility.keyboardControl != 0) return;   // escribiendo en un campo de texto (la cuenta, el nombre)
            if (Input.GetKeyDown(KeyCode.M)) Silencio = !Silencio;
            if (Input.GetKeyDown(KeyCode.Escape))
            {
                if (Modo == Modo.Colocando) CancelarColocacion();
                else if (Modo == Modo.Ciudad && Seleccionado != null) Seleccionar(null);
                else if (Modo == Modo.Batalla && Batalla != null && Batalla.Estado == EstadoBatalla.Preparando) VolverDeBatalla();
            }
            if (Modo == Modo.Batalla && Batalla != null)
            {
                var ids = Batalla.Disponibles.Keys.ToList();
                for (int i = 0; i < Mathf.Min(9, ids.Count); i++)
                    if (Input.GetKeyDown(KeyCode.Alpha1 + i)) TropaElegida = ids[i];
                if (Input.GetKeyDown(KeyCode.H))
                    foreach (var h in Batalla.Heroes) if (Batalla.UsarHabilidad(h)) break;
            }
        }

        void Raton()
        {
            Vector2 pos = Input.mousePosition;
            if (Input.GetMouseButtonDown(0) && !Interfaz.RatonSobreUI)
            {
                pulsando = true;
                arrastrando = false;
                ratonInicio = ratonAnterior = pos;
                siguienteDespliegue = Time.unscaledTime + 0.35f;
                if (Modo == Modo.Batalla) Desplegar(pos, true);
            }
            if (pulsando && Input.GetMouseButton(0))
            {
                if (!arrastrando && (pos - ratonInicio).magnitude > 8f * Mathf.Max(1f, Screen.height / 900f)) arrastrando = true;
                if (arrastrando) Cam.Arrastrar(ratonAnterior, pos);
                else if (Modo == Modo.Batalla && Time.unscaledTime >= siguienteDespliegue)
                {
                    siguienteDespliegue = Time.unscaledTime + 0.12f;
                    Desplegar(pos, false);
                }
                ratonAnterior = pos;
            }
            if (pulsando && Input.GetMouseButtonUp(0))
            {
                pulsando = false;
                if (!arrastrando) Clic(pos);
            }
        }

        bool Celda(Vector2 pantalla, out Vector2Int celda)
        {
            celda = default;
            if (!Cam.Suelo(pantalla, out Vector3 p)) return false;
            celda = new Vector2Int(Mathf.FloorToInt(p.x), Mathf.FloorToInt(p.z));
            return true;
        }

        void Clic(Vector2 pantalla)
        {
            if (!Celda(pantalla, out Vector2Int c)) return;
            switch (Modo)
            {
                case Modo.Ciudad:
                {
                    var e = Ciudad.En(c.x, c.y);
                    if (e != null && Ciudad.T(e).categoria == "recurso" && e.almacenado >= 1 && !e.EnObra)
                    {
                        Recolectar(e);
                        Seleccionar(e);
                    }
                    else Seleccionar(e == Seleccionado ? null : e);
                    break;
                }
                case Modo.Colocando:
                    ConfirmarColocacion();
                    break;
            }
        }

        // ───────────────────────── selección y acciones ─────────────────────────

        public void Seleccionar(Edificio e)
        {
            Seleccionado = e;
            if (Vista != null) Vista.Seleccionar(e);
        }

        public void Recolectar(Edificio e)
        {
            var t = Ciudad.T(e);
            var r = t.Produce ?? Recurso.Oro;
            double v = Ciudad.Recolectar(e);
            if (v > 0) Avisar("+" + Texto.Num(v) + " " + Texto.Recurso(r));
            else if (e.almacenado >= 1) Avisar("No cabe más " + Texto.Recurso(r) + ": mejora o construye almacenes.");
        }

        public void RecolectarTodo()
        {
            var suma = new double[4];
            foreach (var e in Ciudad.edificios.Where(e => Ciudad.T(e).categoria == "recurso" && Ciudad.T(e).Produce != null))
                suma[(int)Ciudad.T(e).Produce.Value] += Ciudad.Recolectar(e);
            var partes = new List<string>();
            for (int i = 0; i < 4; i++) if (suma[i] >= 1) partes.Add(Texto.Num(suma[i]) + " " + Texto.Recurso((Recurso)i));
            if (partes.Count > 0) Avisar("Recogido: " + string.Join(", ", partes) + ".");
            else Avisar("No hay nada que recoger (o los almacenes están llenos).");
        }

        public void Mejorar(Edificio e)
        {
            string motivo = Ciudad.MotivoNoMejorar(e);
            if (motivo != null) { Avisar(motivo); return; }
            Ciudad.Mejorar(e, Reloj.Ahora);
            Vista.Sincronizar();
            Avisar(e.EnObra ? "Obras iniciadas: " + Ciudad.T(e).nombre + "." : Ciudad.T(e).nombre + " mejorado.");
            Partida.Guardar();
        }

        public void Entrenar(TipoTropa t, int veces)
        {
            int hechas = 0;
            string motivo = null;
            for (int i = 0; i < veces; i++)
            {
                motivo = Ciudad.MotivoNoEntrenar(t);
                if (motivo != null) break;
                Ciudad.Entrenar(t, Reloj.Ahora);
                hechas++;
            }
            if (hechas == 0 && motivo != null) Avisar(motivo);
        }

        public void MejorarTropa(TipoTropa t)
        {
            string motivo = Partida.MotivoNoMejorarTropa(t, Reloj.Ahora);
            if (motivo != null) { Avisar(motivo); return; }
            int siguiente = Partida.NivelTropa(t.id) + 1;
            Partida.MejorarTropa(t, Reloj.Ahora);
            Avisar((t.heroe ? "Entrenamiento de " : "Mejora de ") + t.nombre + " al nivel " + siguiente + " iniciado.");
            Partida.Guardar();
        }

        public void Destilar(Pocion p, int veces = 1)
        {
            int hechas = 0;
            string motivo = null;
            for (int i = 0; i < veces; i++)
            {
                motivo = Partida.MotivoNoDestilar(p);
                if (motivo != null) break;
                Partida.Destilar(p, Reloj.Ahora);
                hechas++;
            }
            if (hechas == 0 && motivo != null) Avisar(motivo);
            else Partida.Guardar();
        }

        public void MejorarPocion(Pocion p)
        {
            string motivo = Partida.MotivoNoMejorarPocion(p);
            if (motivo != null) { Avisar(motivo); return; }
            int siguiente = Partida.NivelTropa(p.id) + 1;
            Partida.MejorarPocion(p, Reloj.Ahora);
            Avisar("Mejora de " + p.nombre + " al nivel " + siguiente + " iniciada.");
            Partida.Guardar();
        }

        /// <summary>¿Lo elegido para lanzar en la batalla es una poción?</summary>
        public bool EligiendoPocion => Batalla != null && TropaElegida != null && Batalla.Pociones.ContainsKey(TropaElegida);

        public void Investigar(Investigacion i)
        {
            string motivo = Partida.MotivoNoInvestigar(i);
            if (motivo != null) { Avisar(motivo); return; }
            Partida.Investigar(i, Reloj.Ahora);
            Avisar("Investigando: " + i.nombre + ".");
            Partida.Guardar();
        }

        public void Promulgar(Edicto e)
        {
            string motivo = Partida.MotivoNoPromulgar(e);
            if (motivo != null) { Avisar(motivo); return; }
            Partida.Promulgar(e);
            Avisar("Edicto aprobado: " + e.nombre + ".");
            Partida.Guardar();
        }

        public void Derogar(Edicto e)
        {
            Partida.Derogar(e.id);
            Partida.Guardar();
        }

        // ───────────────────────── colocación ─────────────────────────

        public void EmpezarColocar(string tipo)
        {
            string motivo = Ciudad.MotivoNoConstruir(tipo);
            if (motivo != null) { Avisar(motivo); return; }
            CancelarColocacion();
            TipoColocando = tipo;
            Moviendo = null;
            Seleccionar(null);
            CrearFantasma(Ciudad.T(tipo), 1);
            Modo = Modo.Colocando;
        }

        public void EmpezarMover(Edificio e)
        {
            CancelarColocacion();
            Moviendo = e;
            TipoColocando = e.tipo;
            CrearFantasma(Ciudad.T(e), e.nivel);
            var obj = Vista.Objeto(e.id);
            if (obj != null) obj.SetActive(false);
            Modo = Modo.Colocando;
        }

        Color ColorOcupado(int x, int y) =>
            (Ciudad.En(x, y) is Edificio e && e != Moviendo) || Ciudad.Agua(x, y) ? new Color(0.9f, 0.2f, 0.1f, 0.18f) : new Color(1, 1, 1, 0.05f);

        void CrearFantasma(TipoEdificio t, int nivel)
        {
            var arq = new Arquitecto(Ciudad.Civ, 5);
            fantasma = t.EsMuro ? arq.Muro(nivel, false, false, Vista.transform, t.tipo) : arq.Edificio(t, nivel, false, Vista.transform);
            Visual.QuitarSombras(fantasma);
            marcoFantasma = Vista.Marco(t.tamano, Color.green);
            celdaFantasma = new Vector2Int(-99, -99);
            Vista.MostrarZona(ColorOcupado);
        }

        void ActualizarFantasma()
        {
            if (fantasma == null) return;
            var t = Ciudad.T(TipoColocando);
            if (!Interfaz.RatonSobreUI && Celda(Input.mousePosition, out Vector2Int c))
            {
                var nueva = new Vector2Int(c.x - (t.tamano - 1) / 2, c.y - (t.tamano - 1) / 2);
                if (nueva != celdaFantasma)
                {
                    celdaFantasma = nueva;
                    ColocacionValida = Ciudad.Libre(nueva.x, nueva.y, t.tamano, Moviendo != null ? Moviendo.id : -1);
                    var centro = new Vector3(nueva.x + t.tamano * 0.5f, 0, nueva.y + t.tamano * 0.5f);
                    fantasma.transform.localPosition = centro + Vector3.up * 0.05f;
                    marcoFantasma.transform.localPosition = centro;
                    foreach (var r in marcoFantasma.GetComponentsInChildren<Renderer>())
                    {
                        var col = ColocacionValida ? new Color(0.3f, 1f, 0.3f) : new Color(1f, 0.25f, 0.2f);
                        r.sharedMaterial = Visual.Mat(col, 0.2f, col * 0.8f);
                    }
                }
            }
        }

        /// <summary>Coloca el edificio en la casilla del fantasma (o en la indicada).</summary>
        public bool ConfirmarColocacion(Vector2Int? celda = null)
        {
            if (Modo != Modo.Colocando) return false;
            var c = celda ?? celdaFantasma;
            var t = Ciudad.T(TipoColocando);
            if (Moviendo != null)
            {
                if (!Ciudad.Mover(Moviendo, c.x, c.y)) { Avisar("No cabe ahí."); return false; }
                var e = Moviendo;
                var obj = Vista.Objeto(e.id);
                if (obj != null) obj.SetActive(true);
                Moviendo = null;
                CancelarColocacion();
                Vista.Refrescar(e);
                Seleccionar(e);
                Partida.Guardar();
                return true;
            }
            if (!Ciudad.Libre(c.x, c.y, t.tamano)) { Avisar(Ciudad.EsPuerto && Ciudad.Agua(c.x, c.y) ? "No se puede construir en el agua." : "No cabe ahí."); return false; }
            var nuevo = Ciudad.Construir(TipoColocando, c.x, c.y, Reloj.Ahora);
            if (nuevo == null) { Avisar(Ciudad.MotivoNoConstruir(TipoColocando) ?? "No se puede construir."); return false; }
            Vista.Sincronizar();
            Partida.Guardar();
            // los muros se colocan seguidos, como al trazar una muralla
            if (t.EsMuro && Ciudad.MotivoNoConstruir(t.tipo) == null)
            {
                celdaFantasma = new Vector2Int(-99, -99);
                Vista.MostrarZona(ColorOcupado);
                return true;
            }
            CancelarColocacion();
            if (!t.EsMuro) Seleccionar(nuevo);
            return true;
        }

        public void CancelarColocacion()
        {
            if (fantasma != null) Destroy(fantasma);
            if (marcoFantasma != null) Destroy(marcoFantasma);
            fantasma = marcoFantasma = null;
            if (Moviendo != null)
            {
                var obj = Vista != null ? Vista.Objeto(Moviendo.id) : null;
                if (obj != null) obj.SetActive(true);
                Moviendo = null;
            }
            TipoColocando = null;
            if (Vista != null) Vista.OcultarZona();
            if (Modo == Modo.Colocando) Modo = Modo.Ciudad;
        }

        // ───────────────────────── batallas ─────────────────────────

        /// <summary>Tropas de la base actual listas para atacar, con los héroes que estén disponibles.</summary>
        public Dictionary<string, int> EjercitoDisponible()
        {
            var ejercito = Ciudad.ejercito.Where(c => c.n > 0).ToDictionary(c => c.id, c => c.n);
            foreach (var h in Ciudad.Heroes) if (Partida.HeroeDisponible(h, Reloj.Ahora)) ejercito[h.id] = 1;
            return ejercito;
        }

        /// <summary>
        /// Busca una base rival del mismo tipo que la actual (ciudad contra ciudad, puerto contra puerto) y la muestra
        /// para explorarla. La batalla empieza al desplegar la primera tropa; hasta entonces se puede pasar a la siguiente o volver.
        /// </summary>
        public void BuscarRival(string civForzada = null, int nivelForzado = 0)
        {
            var ejercito = EjercitoDisponible();
            if (ejercito.Values.Sum() == 0)
            {
                Avisar(Ciudad.EsPuerto ? "No tienes flota. Constrúyela en el astillero." : "No tienes tropas. Entrénalas en el cuartel.");
                return;
            }
            if (Batalla != null && Batalla.Estado != EstadoBatalla.Preparando) return;

            CancelarColocacion();
            Seleccionar(null);
            if (Batalla != null) { Destroy(Batalla.gameObject); Batalla = null; }
            semillaRival = Random.Range(1, int.MaxValue);
            var rng = new System.Random(semillaRival);
            var civs = Cat.Civs.Where(c => c.id != Partida.civ).ToList();
            var civ = civForzada != null ? Cat.Civ(civForzada) : civs[rng.Next(civs.Count)];
            int tope = Ciudad.EsPuerto ? 5 : 7;
            int nivel = nivelForzado > 0 ? nivelForzado : Mathf.Clamp(Ciudad.NivelCentro + rng.Next(-1, 2), 1, tope);
            Rival = GeneradorCiudad.Generar(Cat, civ, Ciudad.tipo, nivel, semillaRival);
            // el rival también tiene su ejército en los campamentos (solo se ve: no defiende; defienden sus héroes)
            var baseRival = Rival.BaseDe(Ciudad.tipo);
            if (baseRival.ejercito.Count == 0)
                foreach (var kv in GeneradorCiudad.Ejercito(Cat, Rival, Ciudad.tipo, nivel, semillaRival + 1))
                    if (Cat.Tropa(kv.Key) is TipoTropa tt && !tt.heroe) baseRival.ejercito.Add(new CantidadTropa { id = kv.Key, n = kv.Value });
            EmpezarBatalla(Rival.BaseDe(Ciudad.tipo), Partida, ejercito, true, semillaRival);
        }

        /// <summary>Otra civilización ataca la base actual con un ejército de su nivel.</summary>
        public void Asedio(string civForzada = null)
        {
            CancelarColocacion();
            Seleccionar(null);
            int semilla = Random.Range(1, int.MaxValue);
            var rng = new System.Random(semilla);
            var civs = Cat.Civs.Where(c => c.id != Partida.civ).ToList();
            var civ = civForzada != null ? Cat.Civ(civForzada) : civs[rng.Next(civs.Count)];
            var atacante = GeneradorCiudad.Generar(Cat, civ, Ciudad.tipo, Ciudad.NivelCentro, semilla);
            var ejercito = GeneradorCiudad.Ejercito(Cat, atacante, Ciudad.tipo, Ciudad.NivelCentro, semilla);
            EmpezarBatalla(Ciudad, atacante, ejercito, false, SemillaBase);
            Avisar(Ciudad.EsPuerto ? "¡La flota de " + civ.nombre + " ataca " + Ciudad.nombre + "!" : "¡" + civ.nombre + " asedia " + Ciudad.nombre + "!");
        }

        void EmpezarBatalla(Base defensor, Partida atacante, Dictionary<string, int> ejercito, bool jugadorAtaca, int semilla)
        {
            var go = new GameObject("Batalla");
            Batalla = go.AddComponent<Batalla>();
            Batalla.Iniciar(Cat, defensor, atacante, ejercito, jugadorAtaca, semilla);
            if (jugadorAtaca) foreach (var kv in Partida.PocionesListas()) Batalla.Pociones[kv.Key] = kv.Value;
            Batalla.AlTerminar += AlTerminarBatalla;
            Batalla.AlAviso += Avisar;
            Vista.gameObject.SetActive(false);
            Ambiente(defensor.Civ);
            Cam.Encuadrar(0.15f, 0.085f, 0.8f); // abajo quedan las tarjetas de las tropas
            TropaElegida = Batalla.Disponibles.Keys.FirstOrDefault();
            if (jugadorAtaca) Batalla.Vista.MostrarZona(Batalla.ColorZona);
            Modo = Modo.Batalla;
            Musica(jugadorAtaca ? "Batalla" : "Asedio");
        }

        void Desplegar(Vector2 pantalla, bool avisar)
        {
            if (Batalla == null || !Batalla.JugadorAtaca || Interfaz.RatonSobreUI) return;
            if (EligiendoPocion)
            {
                // las pociones se lanzan de una en una (un clic, una poción) y en cualquier sitio
                if (!avisar) return;
                if (Batalla.Pociones[TropaElegida] <= 0) { Avisar("No quedan pociones de ese tipo."); return; }
                if (Cam.Suelo(pantalla, out Vector3 punto)) Batalla.LanzarPocion(TropaElegida, punto);
                if (Batalla.Pociones[TropaElegida] <= 0) TropaElegida = Batalla.Disponibles.Where(kv => kv.Value > 0).Select(kv => kv.Key).FirstOrDefault() ?? TropaElegida;
                return;
            }
            if (string.IsNullOrEmpty(TropaElegida) || !Batalla.Disponibles.ContainsKey(TropaElegida) || Batalla.Disponibles[TropaElegida] <= 0)
            {
                TropaElegida = Batalla.Disponibles.Where(kv => kv.Value > 0).Select(kv => kv.Key).FirstOrDefault();
                if (TropaElegida == null) return;
            }
            if (!Celda(pantalla, out Vector2Int c)) return;
            if (!Batalla.Desplegar(TropaElegida, c.x, c.y) && avisar)
                Avisar(Batalla.PuedeDesplegar(c.x, c.y) ? "No quedan tropas de ese tipo." :
                       Batalla.EsPuerto ? "En el puerto se despliega en el agua, lejos de los muelles." : "No puedes desplegar en la zona roja, tan cerca de los edificios.");
        }

        void AlTerminarBatalla(ResultadoBatalla r)
        {
            var defensor = Batalla.Defensor;
            bool propia = defensor == Ciudad;
            r.rival = propia ? Batalla.CivAtacante.nombre : defensor.nombre;
            r.civRival = propia ? Batalla.CivAtacante.id : defensor.P.civ;
            r.nivelRival = defensor.NivelCentro;
            double ahora = Reloj.Ahora;
            string donde = Ciudad.EsPuerto ? "el puerto" : "la ciudad";
            if (r.jugadorAtaca)
            {
                foreach (var kv in r.usadas)
                {
                    var t = Cat.Tropa(kv.Key);
                    if (t != null && t.heroe) continue;
                    Ciudad.QuitarTropas(kv.Key, kv.Value);
                }
                foreach (var h in r.heroesCaidos) Partida.Heroe(h).listoEn = ahora + Partida.RecuperacionHeroe;
                Partida.GastarPociones(r.pocionesUsadas);
                float extra = 1f + Mathf.Max(-0.5f, Partida.Mod("botin"));
                for (int i = 0; i < 4; i++)
                {
                    var rec = (Recurso)i;
                    double antes = Partida.Cantidad(rec);
                    Partida.Sumar(rec, r.botin[i] * extra);
                    int entra = Mathf.RoundToInt((float)(Partida.Cantidad(rec) - antes));
                    if (entra < r.botin[i] * extra - 1) r.lleno = true;
                    r.botin[i] = entra;
                }
                r.gloria = r.Victoria ? 8 * r.estrellas + Mathf.Max(0, (r.nivelRival - Ciudad.NivelCentro) * 4) : -Mathf.Min(6, Partida.gloria);
                if (r.Victoria) Partida.victorias++; else Partida.derrotas++;
                Partida.Anotar((r.Victoria ? "Victoria" : "Derrota") + (Ciudad.EsPuerto ? " naval" : "") + " contra " + r.rival + ": " + r.estrellas + "★, " +
                               Mathf.RoundToInt(r.porcentaje) + " %, botín: " + TextoBotin(r) + ".");
            }
            else
            {
                for (int i = 0; i < 4; i++) Partida.Sumar((Recurso)i, -r.botin[i]);
                r.gloria = r.Victoria ? -Mathf.Min(5 * r.estrellas, Partida.gloria) : 10;
                if (r.Victoria) Partida.defensasPerdidas++; else Partida.defensasGanadas++;
                var d = new Defensa { civ = r.civAtacante, atacante = r.rival + (string.IsNullOrEmpty(r.senorAtacante) ? "" : " · " + r.senorAtacante), baseTipo = r.baseTipo,
                                      estrellas = r.estrellas, porcentaje = Mathf.FloorToInt(r.porcentaje) };
                for (int i = 0; i < 4; i++) d.botin[i] = r.botin[i];
                foreach (var kv in r.ejercito) d.tropas.Add(new NivelId { id = kv.Key, n = kv.Value });
                foreach (var kv in r.perdidas) d.caidas.Add(new NivelId { id = kv.Key, n = kv.Value });
                Partida.AnotarDefensa(d);
                Partida.Anotar("Ataque de " + r.rival + " contra " + donde + ": " +
                               (r.Victoria ? "cayó (" + r.estrellas + "★, " + Mathf.RoundToInt(r.porcentaje) + " %)" : "resistió") + ".");
            }
            Partida.gloria = Mathf.Max(0, Partida.gloria + r.gloria);
            Partida.Guardar();
            Resultado = r;
            Modo = Modo.Resultado;
            Musica((r.jugadorAtaca ? r.Victoria : !r.Victoria) ? "Victoria" : "Derrota");
        }

        public static string TextoBotin(ResultadoBatalla r)
        {
            var partes = new List<string>();
            for (int i = 0; i < 4; i++) if (r.botin[i] > 0) partes.Add(Texto.Num(r.botin[i]) + " " + Texto.Recurso((Recurso)i));
            return partes.Count == 0 ? "nada" : string.Join(", ", partes);
        }

        public void TerminarBatalla()
        {
            if (Batalla != null) Batalla.Terminar();
        }

        public void VolverDeBatalla()
        {
            if (Batalla != null) Destroy(Batalla.gameObject);
            Batalla = null;
            Rival = null;
            Resultado = null;
            Time.timeScale = 1f;
            Vista.gameObject.SetActive(true);
            Vista.Sincronizar();
            Ambiente(Ciudad.Civ);
            CentrarCamara(34);
            Modo = Modo.Ciudad;
            Musica("Ciudad");
        }
    }
}
