using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// «-escaparate -datos DIR -cuentas DIR -capturas DIR»: prepara las cuentas de demostración y las capturas de la presentación.
    ///  - Cuenta maxeada: las cinco civilizaciones con la ciudad (centro 7) y el puerto (capitanía 5) completos, todo al nivel
    ///    máximo, tropas, héroes y pociones al tope, todas las investigaciones, edictos, tesoro lleno, campamentos llenos y gloria
    ///    de la liga de Obsidiana. Se escribe en «cuentas/maestro/&lt;civ&gt;.json».
    ///  - Cuenta principiante: una ciudad del Imperio recién fundada, en «cuentas/novato/imperio.json».
    /// Los JSON son lo mismo que el juego sube a la nube (Partida en JsonUtility); Servidor/cuentas_demo.js los sube.
    /// Exige «-datos» (una carpeta aparte): así la nube queda apagada y las partidas del jugador no se tocan.
    /// </summary>
    public class Escaparate : MonoBehaviour
    {
        Juego j;
        Interfaz ui;
        string capturas, cuentas;
        int errores;

        public const string UsuarioMaestro = "maestro_asterra", UsuarioNovato = "novato_asterra";

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Arrancar()
        {
            if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-escaparate") < 0) return;
            if (Partida.Carpeta == null) { Debug.LogError("[SoE-Escaparate] hace falta -datos con una carpeta aparte"); Application.Quit(1); return; }
            var j = Object.FindAnyObjectByType<Juego>();
            if (j != null) j.gameObject.AddComponent<Escaparate>();
        }

        void Start()
        {
            j = GetComponent<Juego>();
            ui = GetComponent<Interfaz>();
            capturas = Juego.Argumento("-capturas") ?? Path.Combine(Partida.Carpeta, "Capturas");
            cuentas = Juego.Argumento("-cuentas") ?? Path.Combine(Partida.Carpeta, "Cuentas");
            Directory.CreateDirectory(capturas);
            Directory.CreateDirectory(Path.Combine(cuentas, "maestro"));
            Directory.CreateDirectory(Path.Combine(cuentas, "novato"));
            Application.logMessageReceived += (msg, pila, tipo) =>
            {
                if (tipo == LogType.Exception || tipo == LogType.Error) { errores++; Debug.Log("[SoE-Escaparate] ERROR: " + msg + "\n" + pila); }
            };
            foreach (var civ in j.Cat.Civs) Partida.Borrar(civ.id);
            StartCoroutine(Correr());
        }

        void Info(string s) => Debug.Log("[SoE-Escaparate] " + s);
        IEnumerator Esperar(float s) { yield return new WaitForSecondsRealtime(s); }

        IEnumerator Capturar(string nombre)
        {
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(capturas, nombre + ".png"));
            yield return new WaitForSecondsRealtime(0.4f);
        }

        static void Escribir(string ruta, Partida p) => File.WriteAllText(ruta, JsonUtility.ToJson(p, true));

        // ───────────────────────── las partidas ─────────────────────────

        /// <summary>Todos los edificios de la base al nivel más alto que permite su centro (el centro, al máximo).</summary>
        static void Maximizar(Base b, double ahora)
        {
            var centro = b.Centro;
            if (centro != null) centro.nivel = b.T(centro).NivelMaximo;
            int nc = b.NivelCentro;
            // lo que falte de cada tipo (el generador a veces deja un productor menos); las murallas ya rodean el núcleo
            foreach (var tipo in b.cat.TiposTienda(b.tipo))
            {
                if (tipo == "muro" || tipo == "muroPuerto") continue;
                var t = b.T(tipo);
                if (nc < t.desbloqueaCentro) continue;
                int faltan = t.Maximo(nc) - b.edificios.Count(e => e.tipo == tipo);
                for (int i = 0; i < faltan; i++)
                {
                    if (!b.HuecoCercano(Base.Tam / 2, b.EsPuerto ? 33 : Base.Tam / 2, t.tamano, out int x, out int y)) break;
                    b.Agregar(tipo, x, y, 1, ahora);
                }
            }
            foreach (var e in b.edificios)
            {
                var t = b.T(e);
                int lv = 1;
                for (int n = 1; n <= t.NivelMaximo; n++) if (t.EsCentro || t.CentroPara(n) <= nc) lv = n;
                if (!t.EsCentro) e.nivel = lv;
                e.finObra = 0;
                e.ultimo = ahora;
                e.almacenado = t.categoria == "recurso" ? t.Nivel(e.nivel).capacidad * 0.85 : 0;
            }
            b.siguienteId = b.edificios.Max(e => e.id) + 1;
        }

        /// <summary>Llena los campamentos con el ejército que usaría la máquina y completa el espacio que sobre.</summary>
        static void LlenarEjercito(Partida p, Base b, int semilla)
        {
            b.ejercito.Clear();
            b.cola.Clear();
            foreach (var kv in GeneradorCiudad.Ejercito(p.cat, p, b.tipo, b.NivelCentro, semilla))
            {
                var t = p.cat.Tropa(kv.Key);
                if (t == null || t.heroe || !p.Desbloqueada(t)) continue;
                b.ejercito.Add(new CantidadTropa { id = kv.Key, n = kv.Value });
            }
            while (b.EspacioEjercito > b.CapacidadEjercito && b.ejercito.Count > 0)
            {
                var mayor = b.ejercito.OrderByDescending(c => c.n).First();
                if (--mayor.n <= 0) b.ejercito.Remove(mayor);
            }
            var relleno = p.cat.TropasDe(p.Civ, b.tipo).Where(t => !t.heroe && p.Desbloqueada(t)).OrderBy(t => t.espacio).FirstOrDefault();
            if (relleno == null) return;
            var c0 = b.ejercito.FirstOrDefault(c => c.id == relleno.id);
            if (c0 == null) { c0 = new CantidadTropa { id = relleno.id, n = 0 }; b.ejercito.Add(c0); }
            while (b.EspacioEjercito + relleno.espacio <= b.CapacidadEjercito) c0.n++;
            b.ejercito.RemoveAll(c => c.n <= 0);
        }

        Partida Maxeada(Civilizacion civ, int semilla)
        {
            var cat = j.Cat;
            double ahora = Reloj.Ahora;
            var p = Partida.Nueva(cat, civ);
            p.senor = UsuarioMaestro;

            var gc = GeneradorCiudad.Generar(cat, civ, "ciudad", 7, semilla).ciudad;
            p.ciudad.edificios = gc.edificios;
            Maximizar(p.ciudad, ahora);
            p.AbrirPuerto(ahora);
            var gp = GeneradorCiudad.Generar(cat, civ, "puerto", 5, semilla + 1).puerto;
            p.puerto.edificios = gp.edificios;
            Maximizar(p.puerto, ahora);
            p.Enlazar(cat);

            // tropas, héroes y pociones al tope
            p.nivelesTropa.Clear();
            foreach (var t in cat.TropasDe(civ, "ciudad").Concat(cat.TropasDe(civ, "puerto")))
            {
                if (t.heroe) continue;
                int tope = Mathf.Max(1, Mathf.Min(p.TopeTropa(t), p.TopeLaboratorio(t.@base)));
                p.nivelesTropa.Add(new NivelId { id = t.id, n = tope });
            }
            foreach (var t in cat.HeroesDe(civ, "ciudad").Concat(cat.HeroesDe(civ, "puerto")))
            {
                var h = p.Heroe(t.id);
                h.nivel = Mathf.Max(1, p.TopeTropa(t));
                h.listoEn = 0; h.finMejora = 0;
            }
            foreach (var po in cat.Pociones) p.nivelesTropa.Add(new NivelId { id = po.id, n = Mathf.Max(1, p.TopePocion(po)) });

            // todas las investigaciones y los edictos que caben
            p.investigado = cat.Investigaciones.Select(i => i.id).ToList();
            p.investigando = null; p.finInvestigacion = 0;
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso))) p.tesoro[r] = p.Capacidad(r);
            foreach (var e in cat.Edictos) if (p.edictos.Count < p.HuecosEdictos) p.Promulgar(e);

            // pociones listas hasta llenar el taller, una de cada por turnos
            p.pociones.Clear(); p.colaPociones.Clear();
            var abiertas = cat.Pociones.Where(p.PocionAbierta).ToList();
            for (bool algo = true; algo && abiertas.Count > 0;)
            {
                algo = false;
                foreach (var po in abiertas)
                {
                    if (p.EspacioPociones + po.espacio > p.CapacidadPociones) continue;
                    var n = p.pociones.FirstOrDefault(x => x.id == po.id);
                    if (n == null) p.pociones.Add(n = new NivelId { id = po.id, n = 0 });
                    n.n++;
                    algo = true;
                }
            }

            LlenarEjercito(p, p.ciudad, 11 + semilla);
            LlenarEjercito(p, p.puerto, 23 + semilla);

            // tesoro lleno y una trayectoria de veterano
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso))) p.tesoro[r] = p.Capacidad(r);
            p.gloria = 1650 + semilla % 7 * 35;
            p.victorias = 412 + semilla % 13; p.derrotas = 37;
            p.defensasGanadas = 268; p.defensasPerdidas = 41;
            p.avatar = cat.HeroesDe(civ, "ciudad").FirstOrDefault()?.id;
            p.Anotar("Cuenta de demostración: todo al máximo.");
            p.ultimaHora = ahora;
            return p;
        }

        Partida Novata()
        {
            var p = Partida.Nueva(j.Cat, j.Cat.Civ("imperio"));
            p.senor = UsuarioNovato;
            p.ultimaHora = Reloj.Ahora;
            return p;
        }

        // ───────────────────────── el recorrido ─────────────────────────

        IEnumerator Correr()
        {
            yield return Esperar(1.5f);
            Info("pantalla " + Screen.width + "×" + Screen.height + ", capturas en " + capturas);

            // ── la cuenta principiante ──
            var nov = Novata();
            Escribir(Path.Combine(cuentas, "novato", "imperio.json"), nov);
            nov.Guardar();
            yield return Capturar("p00_menu_principiante");
            j.Continuar("imperio");
            yield return Esperar(2.5f);
            yield return Capturar("p01_principiante_ciudad");
            ui.Abierto = Interfaz.Panel.Tienda;
            yield return Esperar(1.2f);
            yield return Capturar("p02_principiante_tienda");
            ui.Abierto = Interfaz.Panel.Ninguno;
            j.VolverAlMenu();
            yield return Esperar(0.5f);
            Partida.Borrar("imperio");

            // ── la cuenta maxeada: las cinco civilizaciones ──
            int s = 0;
            foreach (var civ in j.Cat.Civs)
            {
                var p = Maxeada(civ, 4000 + 97 * s++);
                Escribir(Path.Combine(cuentas, "maestro", civ.id + ".json"), p);
                p.Guardar();
                Info(civ.id + ": ciudad " + p.ciudad.edificios.Count + " edificios (centro " + p.ciudad.NivelCentro + "), puerto " + p.puerto.edificios.Count +
                     " (capitanía " + p.puerto.NivelCentro + "), ejército " + p.ciudad.EspacioEjercito + "/" + p.ciudad.CapacidadEjercito +
                     ", flota " + p.puerto.EspacioEjercito + "/" + p.puerto.CapacidadEjercito + ", pociones " + p.EspacioPociones + "/" + p.CapacidadPociones +
                     ", investigaciones " + p.investigado.Count + ", edictos " + p.edictos.Count + ", nivel " + p.NivelJugador + ", liga " + p.Liga);
            }
            j.VolverAlMenu();
            yield return Esperar(1f);
            yield return Capturar("p03_menu_maestro");
            foreach (var (civ, sec) in new[] { ("imperio", "historia"), ("nordmark", "ejercito"), ("zahar", "gobierno") })
            {
                ui.AbrirFichaCivPrueba(civ, sec);
                yield return Esperar(1.4f);
                yield return Capturar("p04_civ_" + civ);
            }
            ui.CerrarFichaCiv();

            // cada civilización: ciudad entera, detalle y puerto
            foreach (var civ in j.Cat.Civs)
            {
                j.VolverAlMenu();
                j.Continuar(civ.id);
                yield return Esperar(3f);
                j.Cam.Encuadrar();
                yield return Esperar(1.5f);
                yield return Capturar("p10_" + civ.id + "_ciudad");
                j.Cam.Centrar(new Vector3(20, 0, 20), 15);
                yield return Esperar(1.5f);
                yield return Capturar("p11_" + civ.id + "_detalle");
                j.EntrarBase("puerto");
                yield return Esperar(3f);
                j.Cam.Encuadrar();
                yield return Esperar(1.5f);
                yield return Capturar("p12_" + civ.id + "_puerto");
            }

            // el Imperio de cerca y sus paneles
            j.VolverAlMenu();
            j.Continuar("imperio");
            yield return Esperar(3f);
            j.Cam.Encuadrar();
            j.Cam.Zoom(0f);
            yield return Esperar(1.5f);
            yield return Capturar("p20_imperio_cerca");
            var campo = j.Ciudad.edificios.FirstOrDefault(e => e.tipo == "campamento");
            if (campo != null) { j.Cam.Ir(j.Vista.CentroDe(campo), 0.12f); yield return Esperar(2f); yield return Capturar("p21_campamento"); }
            var casa = Guardia.Defensores(j.Ciudad, Reloj.Ahora);
            if (casa.Count > 0) { j.Cam.Ir(Guardia.Puesto(j.Ciudad, casa[0], 0), 0.1f); yield return Esperar(3f); yield return Capturar("p22_heroes_en_casa"); }
            j.Cam.Encuadrar();
            yield return Esperar(1f);

            foreach (var (panel, nombre) in new[] { (Interfaz.Panel.Ejercito, "p30_ejercito"), (Interfaz.Panel.Heroes, "p31_heroes"),
                                                    (Interfaz.Panel.Laboratorio, "p32_academia"), (Interfaz.Panel.Investigacion, "p33_investigacion"),
                                                    (Interfaz.Panel.Politica, "p34_politica"), (Interfaz.Panel.Alquimia, "p35_alquimia"),
                                                    (Interfaz.Panel.Tienda, "p36_tienda"), (Interfaz.Panel.Progreso, "p37_progreso"),
                                                    (Interfaz.Panel.Perfil, "p38_perfil") })
            {
                ui.Abierto = panel;
                yield return Esperar(1.3f);
                yield return Capturar(nombre);
                if (panel == Interfaz.Panel.Ejercito) { ui.AbrirFichaPrueba("tropa"); yield return Esperar(1.5f); yield return Capturar("p30b_ficha_tropa"); ui.CerrarFicha(); }
                if (panel == Interfaz.Panel.Heroes) { ui.AbrirFichaPrueba("heroe"); yield return Esperar(1.5f); yield return Capturar("p31b_ficha_heroe"); ui.CerrarFicha(); }
            }
            ui.Abierto = Interfaz.Panel.Ninguno;

            // un ataque a una ciudad de Nordmark
            j.BuscarRival("nordmark", 7);
            yield return Esperar(2.5f);
            yield return Capturar("p40_explorando");
            yield return Batallar(j.Batalla, false, "p41_batalla", "p42_resultado");

            // un ataque naval
            j.EntrarBase("puerto");
            yield return Esperar(2f);
            j.BuscarRival("zahar", 5);
            yield return Esperar(2.5f);
            yield return Capturar("p43_puerto_rival");
            yield return Batallar(j.Batalla, true, "p44_batalla_naval", "p45_resultado_naval");

            // un asedio a la ciudad: los héroes salen a defenderla
            j.EntrarBase("ciudad");
            yield return Esperar(2f);
            foreach (var h in j.Partida.heroes) h.listoEn = 0;
            j.Asedio("zahar");
            yield return Esperar(0.5f);
            if (j.Batalla != null)
            {
                Time.timeScale = 2.5f;
                float t0 = Time.realtimeSinceStartup;
                while (Time.realtimeSinceStartup - t0 < 40 && j.Batalla.Estado == EstadoBatalla.EnCurso && !j.Batalla.Guardias.Any(g => g.rival != null)) yield return null;
                yield return new WaitForSecondsRealtime(2.5f);
                Time.timeScale = 1f;
                var activo = j.Batalla.Guardias.FirstOrDefault(g => g.rival != null && !g.muerta) ?? j.Batalla.Guardias.FirstOrDefault(g => !g.muerta);
                if (activo != null) { j.Cam.Ir(activo.pos, 0.2f); yield return Esperar(1.2f); }
                yield return Capturar("p46_asedio_heroes");
                j.Cam.Encuadrar();
                yield return Esperar(1.2f);
                yield return Capturar("p47_asedio");
                j.TerminarBatalla();
                yield return Esperar(0.5f);
                j.VolverDeBatalla();
            }

            j.VolverAlMenu();
            Info("Fin: " + errores + " errores.");
            Application.Quit(errores > 0 ? 1 : 0);
        }

        IEnumerator Batallar(Batalla b, bool naval, string captura, string capturaFin)
        {
            if (b == null) { Debug.LogError("[SoE-Escaparate] no hay batalla"); yield break; }
            b.AutoHabilidades = true;
            Time.timeScale = 2f;
            int Orden(TipoTropa t) => t.heroe ? 5 : t.clase == "curandero" ? 4 : t.objetivo == "defensas" || t.vida >= 500 ? 0 : t.clase == "distancia" ? 2 : 1;
            var ids = b.Disponibles.Keys.Select(id => j.Cat.Tropa(id)).Where(t => t != null).OrderBy(Orden).Select(t => t.id).ToList();
            var celdas = new List<Vector2Int>();
            if (naval) { for (int y = 3; y <= 7; y += 2) for (int x = 4; x <= 36; x += 2) celdas.Add(new Vector2Int(x, y)); }
            else
                for (int x = 0; x < Base.Tam; x++)
                    for (int y = 0; y < Base.Tam; y++)
                        if ((y < 3 || x > Base.Tam - 4) && b.PuedeDesplegar(x, y)) celdas.Add(new Vector2Int(x, y));
            celdas = celdas.Where(q => b.PuedeDesplegar(q.x, q.y)).ToList();
            if (celdas.Count > 0)
            {
                int k = 0;
                foreach (var id in ids)
                {
                    int intentos = 0;
                    while (b.Disponibles.TryGetValue(id, out int quedan) && quedan > 0 && intentos++ < 80)
                    {
                        var q = celdas[(k * 7) % celdas.Count];
                        b.Desplegar(id, q.x, q.y);
                        k++;
                        yield return new WaitForSeconds(0.1f);
                    }
                    yield return new WaitForSeconds(0.5f);
                }
            }
            // a mitad de la batalla, de cerca sobre el frente
            float t0 = Time.time;
            bool hecha = false;
            while (b.Estado != EstadoBatalla.Terminada && Time.time - t0 < 180)
            {
                if (!hecha && Time.time - t0 > 22)
                {
                    hecha = true;
                    Time.timeScale = 0.3f;
                    j.Cam.Centrar(new Vector3(20, 0, naval ? 15 : 18), 22);
                    yield return Esperar(1.2f);
                    yield return Capturar(captura);
                    Time.timeScale = 2f;
                }
                yield return null;
            }
            if (b.Estado != EstadoBatalla.Terminada) j.TerminarBatalla();
            Time.timeScale = 1f;
            yield return Esperar(2f);
            yield return Capturar(capturaFin);
            j.VolverDeBatalla();
            yield return Esperar(1f);
        }
    }
}
