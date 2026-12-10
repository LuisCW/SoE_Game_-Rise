using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Prueba automática. Se activa con «-autoprueba»: recorre el juego con las mismas funciones
    /// que usan los botones (fundar, construir, mejorar, entrenar, investigar, aprobar edictos, abrir el puerto,
    /// atacar ciudades y puertos, defender, guardar y cargar), guarda capturas y se cierra.
    /// Opciones: «-capturas &lt;carpeta&gt;» y «-datos &lt;carpeta&gt;» (las partidas de la prueba van ahí).
    /// </summary>
    public class AutoPrueba : MonoBehaviour
    {
        Juego j;
        Interfaz ui;
        string carpeta;
        int errores, fallos;
        readonly HashSet<string> capturas = new HashSet<string>();
        float velocidadPrueba = 4f;
        ResultadoBatalla ultimo;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Arrancar()
        {
            if (!System.Environment.GetCommandLineArgs().Contains("-autoprueba")) return;
            var j = Object.FindAnyObjectByType<Juego>();
            if (j != null) j.gameObject.AddComponent<AutoPrueba>();
        }

        void Start()
        {
            j = GetComponent<Juego>();
            ui = GetComponent<Interfaz>();
            carpeta = Juego.Argumento("-capturas") ?? Path.Combine(Application.persistentDataPath, "Capturas");
            Directory.CreateDirectory(carpeta);
            Application.logMessageReceived += (msg, pila, tipo) =>
            {
                if (tipo == LogType.Exception || tipo == LogType.Error) { errores++; Debug.Log("[SoE-Prueba] ERROR: " + msg + "\n" + pila); }
            };
            foreach (var civ in j.Cat.Civs) Partida.Borrar(civ.id);
            StartCoroutine(Prueba());
        }

        void Comprobar(bool cond, string que)
        {
            if (!cond) fallos++;
            Debug.Log("[SoE-Prueba] " + (cond ? "OK   " : "FALLO ") + que);
        }

        void Info(string que) => Debug.Log("[SoE-Prueba] INFO  " + que);

        bool Poner(string tipo, int x, int y)
        {
            var c = j.Ciudad;
            int tam = c.T(tipo).tamano;
            if (!c.HuecoCercano(x, y, tam, out int rx, out int ry)) return false;
            j.EmpezarColocar(tipo);
            bool ok = j.ConfirmarColocacion(new Vector2Int(rx, ry));
            if (!ok) j.CancelarColocacion();
            return ok;
        }

        void Llenar() { foreach (Recurso r in System.Enum.GetValues(typeof(Recurso))) j.Partida.tesoro[r] = j.Partida.Capacidad(r); }

        IEnumerator Pasar(double segundos)
        {
            Reloj.Adelanto += segundos;
            yield return Esperar(1.2f);
        }

        IEnumerator Prueba()
        {
            yield return new WaitForSeconds(1f);
            if (System.Environment.GetCommandLineArgs().Contains("-equilibrio"))
            {
                yield return gameObject.AddComponent<Equilibrio>().Correr(j, carpeta);
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            if (System.Environment.GetCommandLineArgs().Contains("-vistas"))
            {
                yield return Vistas();
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            if (System.Environment.GetCommandLineArgs().Contains("-animaciones"))
            {
                yield return Animaciones();
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            if (System.Environment.GetCommandLineArgs().Contains("-paisajes"))
            {
                yield return VistasPaisaje();
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            if (System.Environment.GetCommandLineArgs().Contains("-efectos"))
            {
                yield return VistasEfectos();
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            if (System.Environment.GetCommandLineArgs().Contains("-edificios"))
            {
                yield return VistasEdificios();
                Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores.");
                Application.Quit(errores > 0 ? 1 : 0);
                yield break;
            }
            yield return Capturar("01_menu");
            // la ficha de cada civilización, en distintas secciones
            foreach (var (civ, sec, nom) in new[] { ("imperio", "historia", "01b_civ_imperio_historia"), ("avalorn", "clanes", "01c_civ_avalorn_clanes"),
                                                     ("nordmark", "ejercito", "01d_civ_nordmark_ejercito"), ("zahar", "gobierno", "01e_civ_zahar_gobierno"),
                                                     ("imperio", "casas", "01f_civ_imperio_casas") })
            {
                ui.AbrirFichaCivPrueba(civ, sec);
                yield return Esperar(1.2f);
                yield return Capturar(nom);
            }
            ui.CerrarFichaCiv();

            // ── 1. Ciudad del Imperio desde cero ──
            j.Fundar("imperio");
            yield return Esperar(1f);
            var p = j.Partida;
            var c = j.Ciudad;
            Comprobar(!c.EsPuerto && c.edificios.Count == 6 && c.NivelCentro == 1, "ciudad nueva: centro, 2 constructores, mina, granja y aserradero (" + c.edificios.Count + ")");
            Comprobar(p.Cantidad(Recurso.Oro) > 0 && p.Cantidad(Recurso.Comida) > 0 && p.Cantidad(Recurso.Madera) > 0,
                      "recursos iniciales: " + string.Join(", ", System.Enum.GetValues(typeof(Recurso)).Cast<Recurso>().Select(r => Texto.Num(p.Cantidad(r)) + " " + Texto.Recurso(r))));
            Comprobar(j.EntrarBase("puerto") == false && j.Ciudad == c, "el puerto está cerrado con el centro a nivel 1");
            yield return Capturar("02_imperio_nueva");

            j.EmpezarColocar("cuartel");
            Comprobar(j.Modo == Modo.Colocando, "modo colocar");
            j.CancelarColocacion();
            Comprobar(Poner("cuartel", 20, 11), "cuartel colocado");
            var cuartel = c.edificios.Last();
            Comprobar(cuartel.tipo == "cuartel" && cuartel.EnObra && cuartel.nivel == 0, "cuartel en construcción");
            Comprobar(Poner("campamento", 27, 11), "campamento colocado");
            Comprobar(c.ConstructoresLibres == 0, "constructores ocupados");
            Comprobar(c.MotivoNoConstruir("torre") != null, "sin constructores no se puede construir otra cosa");
            j.EmpezarColocar("muro");
            for (int x = 10; x < 16; x++) j.ConfirmarColocacion(new Vector2Int(x, 31));
            j.CancelarColocacion();
            Comprobar(c.Cuenta("muro") == 6, "6 tramos de muralla trazados");
            yield return Esperar(0.6f);
            yield return Capturar("03_en_obras");

            yield return Pasar(90);
            Comprobar(cuartel.nivel == 1 && !cuartel.EnObra, "cuartel terminado al pasar el tiempo");
            var aserradero = c.edificios.First(e => e.tipo == "aserradero");
            Comprobar(aserradero.almacenado > 10, "el aserradero ha producido madera (" + Mathf.RoundToInt((float)aserradero.almacenado) + ")");
            double maderaAntes = p.Cantidad(Recurso.Madera);
            j.RecolectarTodo();
            Comprobar(p.Cantidad(Recurso.Madera) > maderaAntes, "recoger todo suma madera");

            j.Seleccionar(cuartel);
            yield return Esperar(0.4f);
            yield return Capturar("04_panel_edificio");
            ui.AbrirFichaPrueba("edificio");
            yield return Esperar(1.0f);
            Comprobar(ui.FichaAbierta, "la ficha de detalle del edificio se abre");
            yield return Capturar("04b_ficha_edificio");
            ui.CerrarFicha();
            j.Seleccionar(null);
            Comprobar(Poner("almacenOro", 9, 12), "tesoro colocado");
            Comprobar(Poner("almacen", 9, 26), "almacén de madera y mármol colocado");
            yield return Pasar(120);
            Llenar();
            string motivo = c.MotivoNoMejorar(c.Centro);
            Comprobar(motivo == null, "se puede mejorar el centro" + (motivo != null ? " (" + motivo + ")" : ""));
            j.Mejorar(c.Centro);
            yield return Pasar(c.T(c.Centro).Nivel(2).tiempo + 5);
            Comprobar(c.NivelCentro == 2, "centro a nivel 2");
            Comprobar(p.PuertoDisponible, "el puerto ya se puede abrir");

            // ejército y mejoras de tropa
            var legionario = j.Cat.Tropa("legionario");
            Llenar();
            j.Entrenar(legionario, 5);
            Comprobar(c.cola.Count == 5, "5 legionarios en cola");
            Comprobar(p.TopeTropa(legionario) == 2, "con el centro a 2 los legionarios llegan a nivel 2");
            Comprobar(p.MotivoNoMejorarTropa(legionario, Reloj.Ahora)?.StartsWith("Construye") == true, "sin academia no se mejoran tropas");
            ui.Abierto = Interfaz.Panel.Ejercito;
            yield return Esperar(1.0f);
            yield return Capturar("05_ejercito");
            ui.AbrirFichaPrueba("tropa");
            yield return Esperar(1.0f);
            Comprobar(ui.FichaAbierta, "la ficha de la tropa se abre sobre el panel");
            yield return Capturar("05e_ficha_tropa");
            ui.CerrarFicha();
            ui.Abierto = Interfaz.Panel.Ninguno;
            Comprobar(Poner("laboratorio", 30, 18), "academia colocada");
            yield return Pasar(c.T("laboratorio").Nivel(1).tiempo + 5);
            Llenar();
            Comprobar(p.TopeLaboratorio("ciudad") == 2, "la academia a nivel 1 deja llegar a nivel 2");
            j.MejorarTropa(legionario);
            Comprobar(p.mejoraTropa == "legionario", "mejora de legionarios iniciada en la academia");
            Comprobar(p.MotivoNoMejorarTropa(j.Cat.Tropa("sagitario"), Reloj.Ahora) != null, "solo una mejora de tropa a la vez");
            var lab = c.edificios.First(e => e.tipo == "laboratorio");
            Comprobar(c.MotivoNoMejorar(lab) != null, "la academia no se amplía mientras mejora una tropa");
            ui.Abierto = Interfaz.Panel.Laboratorio;
            yield return Esperar(1.0f);
            yield return Capturar("05b_academia");
            ui.Abierto = Interfaz.Panel.Progreso;
            yield return Esperar(1.0f);
            yield return Capturar("05c_progreso");
            ui.Abierto = Interfaz.Panel.Ninguno;
            yield return Pasar(legionario.TiempoMejora(2) + 5);
            Comprobar(p.NivelTropa("legionario") == 2 && string.IsNullOrEmpty(p.mejoraTropa), "legionarios a nivel 2");
            Comprobar(c.NumTropas("legionario") == 5, "legionarios entrenados");

            // investigación
            Comprobar(Poner("biblioteca", 30, 26), "biblioteca colocada");
            yield return Pasar(c.T("biblioteca").Nivel(1).tiempo + 5);
            Llenar();
            var inv = j.Cat.Investigaciones.First(i => i.centro <= 2 && string.IsNullOrEmpty(i.requiere));
            float antes = p.Mod(inv.efectos[0].tipo);
            j.Investigar(inv);
            Comprobar(p.investigando == inv.id, "investigando " + inv.nombre);
            ui.Abierto = Interfaz.Panel.Investigacion;
            yield return Esperar(1.0f);
            yield return Capturar("06_investigacion");
            yield return Pasar(inv.tiempo + 5);
            Comprobar(p.Investigado(inv.id) && p.Mod(inv.efectos[0].tipo) > antes, inv.nombre + " investigada: " + Texto.Mod(inv.efectos[0]));

            // política
            Comprobar(p.HuecosEdictos == 1, "un hueco de edicto con el centro a 2");
            var edicto = j.Cat.Edictos.First(e => e.centro <= 2);
            j.Promulgar(edicto);
            Comprobar(p.edictos.Contains(edicto.id), "edicto aprobado: " + edicto.nombre);
            var otro = j.Cat.Edictos.First(e => e.centro <= 2 && e.id != edicto.id);
            Comprobar(p.MotivoNoPromulgar(otro) != null, "no caben más edictos que huecos");
            ui.Abierto = Interfaz.Panel.Politica;
            yield return Esperar(1.0f);
            yield return Capturar("07_politica");
            ui.Abierto = Interfaz.Panel.Heroes;
            yield return Esperar(1.0f);
            yield return Capturar("08_heroes");
            ui.Abierto = Interfaz.Panel.Tienda;
            yield return Esperar(1.0f);
            yield return Capturar("09_tienda");
            ui.Abierto = Interfaz.Panel.Ninguno;

            // ── 2. El puerto ──
            Comprobar(j.EntrarBase("puerto") && j.Ciudad.EsPuerto, "puerto fundado");
            yield return Esperar(1f);
            var pu = j.Ciudad;
            Comprobar(pu.edificios.Count == 6 && pu.NivelCentro == 1, "puerto nuevo: capitanía, 2 constructores, pesquería, lonja y maderero");
            Comprobar(!pu.Libre(5, 5, 2), "no se puede construir en el agua");
            yield return Capturar("10_puerto_nuevo");
            Comprobar(Poner("astillero", 6, 14), "astillero colocado");
            Comprobar(Poner("darsena", 29, 14), "dársena colocada");
            yield return Pasar(150);
            Llenar();
            var liburna = j.Cat.Tropa("liburna");
            Comprobar(pu.CapacidadEjercito > 0, "la dársena da espacio a la flota: " + pu.CapacidadEjercito);
            j.Entrenar(liburna, 3);
            yield return Pasar(120);
            Comprobar(pu.NumTropas("liburna") == 3, "3 liburnas en la dársena");
            Comprobar(c.NumTropas("legionario") == 5, "el ejército de la ciudad sigue aparte");
            ui.Abierto = Interfaz.Panel.Ejercito;
            yield return Esperar(0.5f);
            yield return Capturar("11_flota");
            ui.Abierto = Interfaz.Panel.Ninguno;
            j.CambiarBase();
            Comprobar(!j.Ciudad.EsPuerto, "vuelta a la ciudad");

            // ── 3. Cada civilización con su ciudad y su puerto ──
            foreach (var civ in j.Cat.Civs)
            {
                j.VolverAlMenu();
                if (civ.id == "imperio") j.Continuar(civ.id); else j.Fundar(civ.id);
                yield return Esperar(0.5f);
                Completar(j.Ciudad, civ, 5);
                yield return Esperar(0.8f);
                j.Cam.Encuadrar();
                yield return Esperar(0.8f);
                yield return Capturar("20_ciudad_" + civ.id);
                j.Cam.Centrar(new Vector3(20, 0, 20), 17);
                yield return Esperar(0.8f);
                yield return Capturar("21_detalle_" + civ.id);
                if (civ.id == "imperio") { yield return HojaPalacio(civ); yield return HojaModelos(); yield return HojasEdificios(civ); }
                j.EntrarBase("puerto");
                yield return Esperar(0.5f);
                Completar(j.Ciudad, civ, 4);
                yield return Esperar(0.8f);
                j.Cam.Encuadrar();
                yield return Esperar(0.8f);
                yield return Capturar("22_puerto_" + civ.id);
                j.Cam.Centrar(new Vector3(20, 0, 19), 19);
                yield return Esperar(0.8f);
                yield return Capturar("23_muelle_" + civ.id);
            }

            // ── 4. Ataques a ciudades: el Imperio contra cada civilización ──
            j.VolverAlMenu();
            j.Continuar("imperio");
            p = j.Partida;
            c = j.Ciudad;
            foreach (var h in c.Heroes) Comprobar(p.Desbloqueada(h) == (h.centro <= c.NivelCentro), "héroe " + h.nombre + (h.centro <= c.NivelCentro ? " disponible" : " aún bloqueado"));
            var draven = j.Cat.Tropa("draven");
            Llenar();
            int libresAntes = c.ConstructoresLibres;
            j.MejorarTropa(draven);
            Comprobar(p.Heroe("draven").finMejora > 0 && !p.HeroeDisponible(draven, Reloj.Ahora), "Draven entrena y no puede luchar mientras");
            Comprobar(c.ConstructoresLibres == libresAntes - 1, "entrenar a Draven ocupa un constructor (" + libresAntes + " → " + c.ConstructoresLibres + ")");
            ui.Abierto = Interfaz.Panel.Heroes;
            yield return Esperar(1.0f);
            yield return Capturar("24_heroes_retratos");
            ui.AbrirFichaPrueba("heroe");
            yield return Esperar(1.0f);
            yield return Capturar("24b_ficha_heroe");
            ui.CerrarFicha();
            ui.Abierto = Interfaz.Panel.Ninguno;
            yield return Pasar(draven.TiempoMejora(2) + 5);
            Comprobar(p.NivelTropa("draven") == 2 && p.HeroeDisponible(draven, Reloj.Ahora), "Draven a nivel 2");

            // alquimia: el taller destila pociones (como la fábrica de hechizos) y se gastan al lanzarlas
            Comprobar(p.NivelAlquimia > 0, "la ciudad tiene " + p.NombreAlquimia + " (nivel " + p.NivelAlquimia + ", espacio " + p.CapacidadPociones + ")");
            var fuego = j.Cat.Pocion("fuegoAlquimico");
            Comprobar(fuego != null && j.Cat.Pociones.Count == 6, "6 pociones en el catálogo");
            p.pociones.Clear(); p.colaPociones.Clear();
            Llenar();
            j.Destilar(fuego, 2);
            Comprobar(p.colaPociones.Count == 2, "2 fuegos alquímicos en la cola");
            double oroCola = p.Cantidad(Recurso.Oro);
            p.QuitarDeColaPociones(1, Reloj.Ahora);
            Comprobar(p.colaPociones.Count == 1 && p.Cantidad(Recurso.Oro) > oroCola, "quitar una poción de la cola devuelve lo que costó");
            Llenar();
            j.Destilar(fuego, 40);
            int capPoc = p.CapacidadPociones;
            Comprobar(p.EspacioColaPociones == capPoc && p.MotivoNoDestilar(fuego) != null, "la cola se llena hasta el espacio del taller (" + p.EspacioColaPociones + "/" + capPoc + ")");
            ui.Abierto = Interfaz.Panel.Alquimia;
            yield return Esperar(1.0f);
            yield return Capturar("05d_alquimia");
            ui.Abierto = Interfaz.Panel.Ninguno;
            yield return Pasar(fuego.tiempo * p.colaPociones.Count + 5);
            Comprobar(p.colaPociones.Count == 0 && p.NumPociones(fuego.id) == capPoc / fuego.espacio, "pociones destiladas: " + p.NumPociones(fuego.id) + " fuegos alquímicos listos");
            Comprobar(p.MotivoNoMejorarPocion(fuego) == null || p.MotivoNoMejorarPocion(fuego).Length > 0, "la mejora de pociones responde: " + (p.MotivoNoMejorarPocion(fuego) ?? "se puede"));
            j.Cam.Encuadrar();
            yield return Esperar(0.8f);
            yield return Capturar("25_hud_ciudad");
            j.Cam.Zoom(0f);
            yield return Esperar(0.8f);
            yield return Capturar("25b_zoom_cerca");
            j.Cam.Zoom(1f);
            yield return Esperar(0.8f);
            yield return Capturar("25c_zoom_lejos");
            j.Cam.Encuadrar();
            Comprobar(p.NivelJugador > 1 && p.Experiencia >= Partida.XpPara(p.NivelJugador), "nivel de experiencia " + p.NivelJugador + " (" + p.Experiencia + " de experiencia), liga " + p.Liga);
            ui.Abierto = Interfaz.Panel.Perfil;
            yield return Esperar(1.0f);
            yield return Capturar("26_perfil");
            ui.Abierto = Interfaz.Panel.Ninguno;
            // tropas al nivel que permite el centro, como tendría un jugador que las mejora
            foreach (var t in j.Cat.TropasDe(p.Civ, "ciudad").Concat(j.Cat.TropasDe(p.Civ, "puerto")).Where(t => !t.heroe))
            {
                p.nivelesTropa.RemoveAll(x => x.id == t.id);
                p.nivelesTropa.Add(new NivelId { id = t.id, n = Mathf.Max(1, p.TopeTropa(t)) });
            }
            int n = 0;
            foreach (var rival in j.Cat.Civs.Where(x => x.id != "imperio"))
            {
                EjercitoDe(c, n);
                j.BuscarRival(rival.id, c.NivelCentro);
                Comprobar(j.Modo == Modo.Batalla && j.Batalla.Estado == EstadoBatalla.Preparando, "explorando " + j.Rival.ciudad.nombre + " (" + rival.nombre + ")");
                if (n == 0)
                {
                    yield return Esperar(0.8f);
                    yield return Capturar("30_explorando");
                    j.BuscarRival(rival.id, c.NivelCentro);
                    Comprobar(j.Batalla.Estado == EstadoBatalla.Preparando, "siguiente ciudad");
                }
                int pocAntes = p.pociones.Sum(x => x.n);
                if (n == 0) Comprobar(j.Batalla.Pociones.Values.Sum() == pocAntes && pocAntes > 0, "las pociones listas van al ataque (" + pocAntes + ")");
                yield return Batallar(n == 0 ? "31_batalla" : null, n == 0 ? "32_resultado" : null, "ciudad contra " + rival.nombre, false);
                if (n == 0) Comprobar(ultimo.pocionesUsadas.Values.Sum() > 0 && p.pociones.Sum(x => x.n) == pocAntes - ultimo.pocionesUsadas.Values.Sum(),
                                      "las pociones lanzadas se gastan (" + ultimo.pocionesUsadas.Values.Sum() + " de " + pocAntes + ")");
                Comprobar(c.ejercito.Sum(x => x.n) == 0, "las tropas enviadas se gastan");
                n++;
            }

            // ── 5. Ataques navales: la flota del Imperio contra puertos ──
            j.EntrarBase("puerto");
            var puerto = j.Ciudad;
            n = 0;
            foreach (var rival in new[] { "nordmark", "zahar" })
            {
                EjercitoDe(puerto, n);
                j.BuscarRival(rival, puerto.NivelCentro);
                Comprobar(j.Modo == Modo.Batalla && j.Batalla.EsPuerto, "explorando el puerto " + j.Rival.puerto.nombre);
                if (n == 0) { yield return Esperar(0.8f); yield return Capturar("40_puerto_explorando"); }
                yield return Batallar(n == 0 ? "41_batalla_naval" : null, n == 0 ? "42_resultado_naval" : null, "puerto contra " + j.Cat.Civ(rival).nombre, true);
                n++;
            }

            // ── 6. Defensas: cada civilización asedia la ciudad del Imperio (equilibrio entre civilizaciones) ──
            j.CambiarBase();
            n = 0;
            foreach (var rival in j.Cat.Civs.Where(x => x.id != "imperio"))
            {
                j.Asedio(rival.id);
                Comprobar(j.Modo == Modo.Batalla && !j.Batalla.JugadorAtaca, "asedio de " + rival.nombre + " con " + j.Batalla.Disponibles.Values.Sum() + " unidades");
                yield return Batallar(n == 0 ? "50_asedio" : null, n == 0 ? "51_asedio_resultado" : null, "asedio de " + rival.nombre, false);
                n++;
            }
            j.CambiarBase();
            j.Asedio("avalorn");
            Comprobar(j.Batalla.EsPuerto && !j.Batalla.JugadorAtaca, "ataque naval al puerto del Imperio");
            yield return Batallar("52_defensa_puerto", null, "ataque naval de Avalorn", false);
            Comprobar(j.Partida.defensas.Count >= 5 && j.Partida.defensas[0].tropas.Count > 0, "registro de defensas: " + j.Partida.defensas.Count + " ataques con su ejército");
            ui.AbrirDefensasPrueba();
            yield return Esperar(1.0f);
            yield return Capturar("53_registro_defensas");
            ui.Abierto = Interfaz.Panel.Ninguno;

            // ── 7. Guardar y cargar ──
            j.CambiarBase();
            p = j.Partida;
            int ed = p.ciudad.edificios.Count, edP = p.puerto.edificios.Count, gloria = p.gloria, inves = p.investigado.Count;
            string edictos = string.Join(",", p.edictos);
            j.VolverAlMenu();
            yield return Esperar(0.5f);
            yield return Capturar("60_menu_con_partidas");
            j.Continuar("imperio");
            var q = j.Partida;
            Comprobar(q.ciudad.edificios.Count == ed && q.puerto != null && q.puerto.edificios.Count == edP && q.gloria == gloria &&
                      q.investigado.Count == inves && string.Join(",", q.edictos) == edictos && q.NivelTropa("legionario") == p.NivelTropa("legionario") && q.NivelTropa("draven") == 2,
                      "guardar y cargar conserva ciudad, puerto, gloria, investigaciones, edictos y niveles (" + ed + "+" + edP + " edificios, gloria " + gloria + ")");

            Debug.Log("[SoE-Prueba] Fin: " + fallos + " comprobaciones fallidas, " + errores + " errores. Capturas en " + carpeta);
            Application.Quit(fallos + errores > 0 ? 1 : 0);
        }

        IEnumerator Batallar(string captura, string capturaFin, string que, bool naval)
        {
            var b = j.Batalla;
            b.AutoHabilidades = true;
            yield return Esperar(0.3f);
            Time.timeScale = velocidadPrueba;
            if (b.JugadorAtaca) yield return DesplegarTodo(b, naval);
            if (b.JugadorAtaca && b.Pociones.Count > 0)
            {
                // las pociones, sobre las defensas
                var defensas = b.Objetivos.Where(o => o.t.categoria == "defensa").ToList();
                int k = 0;
                foreach (var id in b.Pociones.Keys.ToList())
                    while (b.Pociones[id] > 0 && k < 30)
                    {
                        j.TropaElegida = id;
                        var o = defensas.Count > 0 ? defensas[k % defensas.Count].centro : new Vector3(20, 0, 20);
                        b.LanzarPocion(id, o);
                        k++;
                        yield return new WaitForSeconds(0.5f);
                    }
                j.TropaElegida = b.Disponibles.Keys.FirstOrDefault();
            }
            float t0 = Time.time;
            while (b.Estado != EstadoBatalla.Terminada && Time.time - t0 < 200)
            {
                if (captura != null && Time.time - t0 > 30 && !capturas.Contains(captura)) { j.Cam.Centrar(new Vector3(20, 0, naval ? 15 : 20), 26); yield return Capturar(captura); }
                // el marcador justo al ganar la primera estrella (la animación de la estrella y su cartel)
                if (captura != null && b.Estrellas >= 1 && !capturas.Contains(captura + "_estrella"))
                {
                    capturas.Add(captura + "_estrella");
                    yield return new WaitForSecondsRealtime(0.5f);
                    yield return Capturar(captura + "_estrella");
                }
                yield return null;
            }
            if (b.Estado != EstadoBatalla.Terminada) j.TerminarBatalla();
            yield return Esperar(0.3f);
            var r = j.Resultado;
            ultimo = r;
            int usadas = r.usadas.Values.Sum(), perdidas = r.perdidas.Values.Sum();
            Comprobar(r != null && j.Modo == Modo.Resultado, que + ": " + r.estrellas + "★, " + Mathf.RoundToInt(r.porcentaje) + " %, botín " + Juego.TextoBotin(r) +
                      ", gloria " + r.gloria + (b.JugadorAtaca ? ", perdidas " + perdidas + " de " + usadas : "") +
                      (r.heroesCaidos.Count > 0 ? ", caídos: " + string.Join(", ", r.heroesCaidos) : "") +
                      ", habilidades usadas " + b.Heroes.Count(h => h.habilidadUsada) + "/" + b.Heroes.Count);
            if (capturaFin != null) { yield return Esperar(1.8f); yield return Capturar(capturaFin); }
            Time.timeScale = 1f;
            j.VolverDeBatalla();
            foreach (var h in j.Partida.heroes) h.listoEn = 0; // para la siguiente prueba
        }

        /// <summary>Copia la distribución de una base generada del nivel pedido (para las capturas).</summary>
        void Completar(Base c, Civilizacion civ, int nivel)
        {
            var g = GeneradorCiudad.Generar(j.Cat, civ, c.tipo, nivel, 1234 + civ.id.Length);
            var b = g.BaseDe(c.tipo);
            c.edificios = b.edificios;
            c.siguienteId = b.edificios.Max(e => e.id) + 1;
            foreach (var e in c.edificios) { e.finObra = 0; e.ultimo = Reloj.Ahora; }
            // uno en obras para verlo
            var obra = c.edificios.FirstOrDefault(e => c.T(e).categoria == "almacen" && e.nivel > 1);
            if (obra != null) { obra.nivel--; obra.finObra = Reloj.Ahora + 300; }
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso))) j.Partida.tesoro[r] = j.Partida.Capacidad(r) * 0.6;
            j.Partida.Guardar();
            j.Vista.Sincronizar();
        }

        /// <summary>El mismo ejército que usaría la máquina con el espacio de esta base (80 %).</summary>
        void EjercitoDe(Base c, int semilla)
        {
            c.ejercito.Clear();
            foreach (var kv in GeneradorCiudad.Ejercito(j.Cat, j.Partida, c.tipo, c.NivelCentro, 77 + semilla))
                if (!j.Cat.Tropa(kv.Key).heroe) c.ejercito.Add(new CantidadTropa { id = kv.Key, n = kv.Value });
            Info("ejército de " + c.nombre + " (" + c.EspacioEjercito + " de espacio): " + string.Join(", ", c.ejercito.Select(x => x.n + " " + j.Cat.Tropa(x.id).nombre)));
        }

        void EjercitoCiudad(Base c)
        {
            c.ejercito.Clear();
            c.ejercito.Add(new CantidadTropa { id = "legionario", n = 16 });
            c.ejercito.Add(new CantidadTropa { id = "sagitario", n = 10 });
            c.ejercito.Add(new CantidadTropa { id = "halcon", n = 4 });
            c.ejercito.Add(new CantidadTropa { id = "ariete", n = 3 });
            c.ejercito.Add(new CantidadTropa { id = "medico", n = 2 });
            c.ejercito.Add(new CantidadTropa { id = "grifo", n = 2 });
            c.ejercito.Add(new CantidadTropa { id = "minotauro", n = 2 });
        }

        void EjercitoPuerto(Base c)
        {
            c.ejercito.Clear();
            c.ejercito.Add(new CantidadTropa { id = "liburna", n = 5 });
            c.ejercito.Add(new CantidadTropa { id = "trirreme", n = 3 });
            c.ejercito.Add(new CantidadTropa { id = "desembarco", n = 3 });
            c.ejercito.Add(new CantidadTropa { id = "sirena", n = 3 });
            c.ejercito.Add(new CantidadTropa { id = "leviatan", n = 1 });
        }

        IEnumerator DesplegarTodo(Batalla b, bool naval)
        {
            // primero lo que aguanta, luego el daño, los curanderos y al final los héroes
            int Orden(TipoTropa t) => t.heroe ? 5 : t.clase == "curandero" ? 4 : t.objetivo == "defensas" || t.vida >= 500 ? 0 : t.clase == "distancia" ? 2 : 1;
            var ids = b.Disponibles.Keys.Select(id => j.Cat.Tropa(id)).OrderBy(Orden).Select(t => t.id).ToList();
            var celdas = new List<Vector2Int>();
            if (naval) { for (int y = 3; y <= 7; y += 2) for (int x = 4; x <= 36; x += 2) celdas.Add(new Vector2Int(x, y)); }
            else { for (int x = 8; x <= 32; x++) celdas.Add(new Vector2Int(x, 1)); for (int y = 8; y <= 30; y += 2) celdas.Add(new Vector2Int(38, y)); }
            celdas = celdas.Where(q => b.PuedeDesplegar(q.x, q.y)).ToList();
            if (celdas.Count == 0 && !naval) // la ciudad al azar puede tapar esas casillas: cualquier borde libre, como la IA
                for (int x = 0; x < Base.Tam; x++)
                    for (int y = 0; y < Base.Tam; y++)
                        if ((x < 3 || y < 3 || x > Base.Tam - 4 || y > Base.Tam - 4) && b.PuedeDesplegar(x, y)) celdas.Add(new Vector2Int(x, y));
            if (celdas.Count == 0) { Comprobar(false, "no hay sitio para desplegar"); yield break; }
            int k = 0;
            foreach (var id in ids)
            {
                var t = j.Cat.Tropa(id);
                int intentos = 0;
                while (b.Disponibles.TryGetValue(id, out int quedan) && quedan > 0 && intentos++ < 80)
                {
                    // la caballería entra por el este; el resto por el sur, repartido
                    // (con menos de 6 casillas libres el índice de la caballería salía negativo y la prueba se caía)
                    var q = celdas[(t.clase == "caballeria" && !naval ? celdas.Count - 1 - (k % Mathf.Min(6, celdas.Count)) : (k * 7) % celdas.Count)];
                    b.Desplegar(id, q.x, q.y);
                    k++;
                    yield return new WaitForSeconds(0.12f);
                }
                yield return new WaitForSeconds(0.8f);
            }
        }

        IEnumerator Esperar(float s) { yield return new WaitForSecondsRealtime(s); }

        /// <summary>
        /// «-vistas»: solo las capturas de la cámara (base nueva y base completa, encuadre inicial, zoom lejos y cerca)
        /// y Aria y Nyssa de pie en la ciudad, de cerca, para revisar la escala y el detalle sin pasar toda la prueba.
        /// </summary>
        IEnumerator Vistas()
        {
            j.Fundar(Juego.Argumento("-civ") ?? "imperio");
            yield return Esperar(1.2f);
            yield return Capturar("v01_nueva_inicial");
            j.Cam.Zoom(1f);
            yield return Esperar(1f);
            yield return Capturar("v02_nueva_lejos");
            j.Cam.Zoom(0f);
            yield return Esperar(1f);
            yield return Capturar("v03_nueva_cerca");

            // los héroes del autor y dos tropas de primitivas al lado, junto al centro
            var raiz = new GameObject("PruebaHeroes").transform;
            var civ = j.Partida.Civ;
            // en el hueco libre al sur del centro (entre el aserradero y la granja), mirando a la cámara
            Vector3 junto = new Vector3(22.5f, 0, 11.5f);
            string[] ids = (Juego.Argumento("-heroes") ?? "aria,nyssa").Split(',');   // «-heroes a,b»: los que se retratan
            int k = 0;
            foreach (var id in ids.Concat(j.Ciudad.Tropas.Take(2).Select(t => t.id)).Append("alrik"))
            {
                var t = j.Cat.Tropa(id);
                if (t == null) continue;
                var g = ModeloTropa.Crear(t, civ, raiz);
                g.transform.position = junto + new Vector3(k * 1.7f, 0, -k * 1.7f) * 1.15f;
                g.transform.rotation = Quaternion.Euler(0, 225, 0);
                k++;
            }
            var cam = j.Cam;
            cam.Ir(junto + new Vector3(1.6f, 0, -1.2f), 0f);
            yield return Esperar(1.2f);
            yield return Capturar("v04_heroes_cerca");
            cam.Ir(junto + new Vector3(1.6f, 0, -1.2f), 0.2f);
            yield return Esperar(1.2f);
            yield return Capturar("v05_heroes_medio");

            // retratos: cuerpo entero, espalda y cara, con una cámara propia
            var gRet = new GameObject("CamaraRetrato");
            var camRet = gRet.AddComponent<Camera>();
            camRet.CopyFrom(Camera.main);
            camRet.depth = 50; camRet.fieldOfView = 22f; camRet.nearClipPlane = 0.05f;
            foreach (var id in ids)
            {
                var hero = raiz.Cast<Transform>().FirstOrDefault(x => x.GetComponentsInChildren<Transform>(true).Any(y => y.name == id));
                if (hero == null) continue;
                var cab = hero.GetComponentsInChildren<Transform>(true).First(x => x.name == "Cabeza").position;
                float alto = cab.y - hero.position.y;
                foreach (var (nombre, ang, dist, mira) in new[] { ("frente", 25f, 3.6f, 0.52f), ("espalda", 180f, 3.6f, 0.52f), ("cara", 25f, 0.95f, 0.9f) })
                {
                    var dir = Quaternion.Euler(0, 225 + ang, 0) * Vector3.forward;
                    var centro = hero.position + Vector3.up * alto * mira;
                    gRet.transform.position = centro + dir * alto * dist + Vector3.up * alto * 0.1f * dist;
                    gRet.transform.LookAt(centro);
                    yield return Esperar(0.4f);
                    yield return Capturar("v05_" + id + "_" + nombre);
                }
            }
            Destroy(gRet);
            yield return HojaModelos();
            Destroy(raiz.gameObject);

            Completar(j.Ciudad, civ, 5);
            yield return Esperar(0.8f);
            j.Cam.Encuadrar();
            yield return Esperar(1f);
            yield return Capturar("v06_completa_inicial");
            j.Cam.Zoom(1f);
            yield return Esperar(1f);
            yield return Capturar("v07_completa_lejos");
            j.Cam.Zoom(0f);
            yield return Esperar(1f);
            yield return Capturar("v08_completa_cerca");
            Info("DistMin " + j.Cam.DistMin.ToString("0.0") + " DistMax " + j.Cam.DistMax.ToString("0.0") + " DistParcela " + j.Cam.DistParcela.ToString("0.0"));

            // la guarnición: las tropas formadas en un campamento y los héroes paseando junto al centro
            EjercitoDe(j.Ciudad, 0);
            j.Vista.Sincronizar();
            yield return Esperar(0.8f);
            var campo = j.Ciudad.edificios.FirstOrDefault(e => e.tipo == "campamento" && e.nivel > 0);
            Comprobar(campo != null && j.Vista.transform.Find("Guarnicion/Guarnicion #" + campo.id)?.childCount > 0, "las tropas entrenadas se ven en el campamento");
            if (campo != null)
            {
                j.Cam.Ir(j.Vista.CentroDe(campo), 0.12f);
                yield return Esperar(1.2f);
                yield return Capturar("v08b_campamento");
            }
            var heroesCasa = Guardia.Defensores(j.Ciudad, Reloj.Ahora);
            Comprobar(heroesCasa.Count > 0 && j.Vista.transform.Find("Heroes")?.childCount == heroesCasa.Count,
                      "los héroes disponibles pasean por la ciudad: " + string.Join(", ", heroesCasa.Select(h => h.nombre)));
            if (heroesCasa.Count > 0)
            {
                j.Cam.Ir(Guardia.Puesto(j.Ciudad, heroesCasa[0], 0), 0.1f);
                yield return Esperar(2.5f);
                yield return Capturar("v08c_heroes_en_casa");
            }

            // un asedio: los héroes salen a defender
            j.Asedio("zahar");
            yield return Esperar(0.5f);
            Comprobar(j.Batalla != null && j.Batalla.Guardias.Count == heroesCasa.Count, "los héroes defienden la ciudad en el asedio: " + (j.Batalla?.Guardias.Count ?? 0));
            if (j.Batalla != null)
            {
                Time.timeScale = 3f;
                float tA = Time.realtimeSinceStartup;
                while (Time.realtimeSinceStartup - tA < 50 && j.Batalla.Estado == EstadoBatalla.EnCurso && !j.Batalla.Guardias.Any(g => g.rival != null)) yield return null;
                Time.timeScale = 1f;
                var activo = j.Batalla.Guardias.FirstOrDefault(g => g.rival != null && !g.muerta) ?? j.Batalla.Guardias.FirstOrDefault(g => !g.muerta);
                Comprobar(j.Batalla.Guardias.Any(g => g.rival != null || g.muerta), "un héroe defensor ha salido a por los atacantes");
                if (activo != null) { j.Cam.Ir(activo.pos, 0.15f); yield return Esperar(1.0f); }
                yield return Capturar("v08d_heroes_defienden");
                j.TerminarBatalla();
                yield return Esperar(0.5f);
                var r = j.Batalla.Resultado;
                Info("asedio: guardias " + string.Join(",", r.guardias) + ", caídos " + string.Join(",", r.guardiasCaidos) + ", " + r.estrellas + "★");
                j.VolverDeBatalla();
                yield return Esperar(0.8f);
            }

            // explorar una ciudad rival: la zona ocupada es la del defensor
            EjercitoDe(j.Ciudad, 0);
            j.BuscarRival("nordmark", 5);
            yield return Esperar(1.2f);
            Comprobar(j.Modo == Modo.Batalla, "explorando un rival");
            yield return Capturar("v09_batalla_inicial");
            j.Cam.Zoom(1f);
            yield return Esperar(1f);
            yield return Capturar("v10_batalla_lejos");
            j.VolverAlMenu();
        }

        /// <summary>
        /// «-animaciones»: hojas de contacto de cada animación de los héroes con esqueleto (anim_&lt;id&gt;_&lt;estado&gt;.png: arriba de
        /// lado, abajo de tres cuartos; de izquierda a derecha, el tiempo) y capturas de los mismos héroes en una batalla de verdad
        /// (anim_batalla_*.png). Con «-animacion marcha,ataque» solo esas. Las poses salen de Animaciones.json junto al .exe si
        /// existe (se puede retocar y volver a lanzar sin compilar).
        /// </summary>
        IEnumerator Animaciones()
        {
            j.Fundar(Juego.Argumento("-civ") ?? "imperio");
            yield return Esperar(1.2f);
            // fuera los héroes que pasean por la ciudad: Aria «de casa» se ponía encima de la de la prueba
            j.Vista.MostrarHeroes = false;
            j.Vista.Sincronizar();
            yield return null;
            var raiz = new GameObject("PruebaAnimaciones").transform;
            string[] ids = (Juego.Argumento("-heroes") ?? "aria,nyssa").Split(',');
            var solo = (Juego.Argumento("-animacion") ?? "").Split(',').Where(x => x.Length > 0).ToArray();
            Vector3 sitio = new Vector3(22.5f, 0, 11.5f);
            var gc = new GameObject("CamaraAnimaciones");
            var cam = gc.AddComponent<Camera>();
            cam.CopyFrom(Camera.main);
            cam.enabled = false; cam.fieldOfView = 20f; cam.nearClipPlane = 0.05f;
            // «-animGrande»: fotogramas al doble de tamaño (para ver manos y muñecas); «-animFotogramas N»: N fotogramas por clip
            int W = System.Environment.GetCommandLineArgs().Contains("-animGrande") ? 440 : 220, H = W * 14 / 11;
            var rt = new RenderTexture(W, H, 24) { antiAliasing = 4 };
            var leer = new Texture2D(W, H, TextureFormat.RGB24, false);
            // filas de cada hoja: lado (desde su derecha), tres (tres cuartos), frente, izquierda, espalda, arriba
            var vistas = (Juego.Argumento("-animVistas") ?? "lado,tres,frente,arriba").Split(',').Where(x => x.Length > 0).ToArray();
            var estados = new (string nombre, string que, int n, float vel)[]
            {
                ("reposo", "reposo", 6, 0f), ("marcha", "marcha", 8, 0.5f), ("carrera", "marcha", 8, 1.9f), ("guardia", "guardia", 2, 0f),
                ("ataque", "ataque", 10, 0f), ("golpeado", "golpeado", 5, 0f), ("morir", "morir", 8, 0f),
            };
            if (int.TryParse(Juego.Argumento("-animFotogramas") ?? "", out int nf) && nf > 1)
                for (int i = 0; i < estados.Length; i++) if (estados[i].n > 2) estados[i].n = nf;
            foreach (var id in ids)
            {
                var t = j.Cat.Tropa(id);
                if (t == null) continue;
                var g = ModeloTropa.Crear(t, j.Partida.Civ, raiz);
                g.transform.position = sitio;
                g.transform.rotation = Quaternion.identity;
                yield return null;
                var an = g.GetComponentInChildren<Animador>();
                // las criaturas de cuatro patas sin jinete: solo su AnimadorMontura
                var bm = an == null ? g.GetComponentInChildren<AnimadorMontura>() : null;
                if (bm != null)
                {
                    yield return HojasBestia(id, g, bm, sitio, gc, cam, rt, leer, W, H, vistas, solo);
                    Destroy(g); continue;
                }
                Comprobar(an != null, id + " tiene esqueleto y Animador");
                if (an == null) { Destroy(g); continue; }
                an.Congelado = true;
                float alto = g.GetComponentsInChildren<Transform>(true).First(x => x.name == "Cabeza").position.y - sitio.y;
                // con montura: la montura se congela también y sigue al jinete (paso, galope, embestida, caída); el encuadre, el de todo
                var am = g.GetComponentInChildren<AnimadorMontura>();
                if (am != null)
                {
                    am.Congelado = true;
                    var bb = new Bounds(sitio, Vector3.zero);
                    foreach (var r in g.GetComponentsInChildren<Renderer>()) bb.Encapsulate(r.bounds);
                    alto = Mathf.Max(alto, bb.max.y - sitio.y) * 1.25f;
                    am.Muestra("reposo", 0);
                }
                an.Muestra("reposo", 0f);
                yield return null;
                Cruces(an, g.transform, alto);   // la primera medida de las muñecas es la de referencia (reposo)
                Info(id + " huesos en reposo:\n" + an.Diagnostico());
                Info("agarre " + id + ":" + an.AgarreInfo);
                an.Muestra("guardia", 0.5f);
                Info(id + " huesos en guardia:\n" + an.Diagnostico());
                foreach (var e in estados)
                {
                    if (solo.Length > 0 && !solo.Contains(e.nombre)) continue;
                    int nv = vistas.Length;
                    var hoja = new Texture2D(W * e.n, H * nv, TextureFormat.RGB24, false);
                    var cruces = new System.Text.StringBuilder();
                    for (int i = 0; i < e.n; i++)
                    {
                        float u = e.n == 1 ? 0.5f : e.que == "marcha" || e.que == "reposo" ? i / (float)e.n : i / (float)(e.n - 1);
                        an.Muestra(e.que, u, e.vel);
                        am?.Muestra(e.nombre == "marcha" ? "paso" : e.nombre == "carrera" ? "galope" : e.que == "ataque" ? "ataque" : e.que == "morir" ? "caida" : "reposo", u);
                        yield return null;
                        cruces.Append(Cruces(an, g.transform, alto)).Append(i < e.n - 1 ? " | " : "");
                        for (int v = 0; v < nv; v++)
                        {
                            // al caer, la cámara sigue a la cadera (cae hacia atrás o de costado: con un desplazamiento fijo se salía del encuadre)
                            var pelv = an.HuesoT(Hueso.pelvis);
                            var centro = sitio + Vector3.up * alto * 0.5f + (e.que == "morir" && pelv != null ? Vector3.ProjectOnPlane(pelv.position - sitio, Vector3.up) : Vector3.zero);
                            bool deMano = vistas[v].StartsWith("mano");
                            if (deMano)
                            {
                                // «manoD»/«manoI»: la mano derecha/izquierda de cerca, desde fuera y algo por delante; «manoDf»/«manoIf»,
                                // de frente; «manoDd»/«manoId», desde dentro (la palma de la mano que va pegada al cuerpo); «manoDe»/«manoIe», desde el dorso
                                bool der = vistas[v].StartsWith("manoD");
                                var hb = an.HuesoT(der ? Hueso.hand_r : Hueso.hand_l);
                                var dd = Dedo(hb, der ? "_r" : "_l");
                                Vector3 cm = hb == null ? centro : dd != null ? Vector3.LerpUnclamped(hb.position, dd.position, 1.25f) : hb.position;
                                float fuera = der ? 1f : -1f;
                                // «manoDe»/«manoIe»: desde el dorso (la mano que embraza el escudo: por delante, el escudo la tapa)
                                Vector3 dir = vistas[v].EndsWith("e") ? -an.Palma(der ? 1 : 0) + g.transform.up * 0.35f - fuera * g.transform.right * 0.3f
                                    : vistas[v].EndsWith("f") ? g.transform.forward + Vector3.up * 0.2f
                                    : vistas[v].EndsWith("d") ? -fuera * g.transform.right + g.transform.forward * 0.7f + Vector3.up * 0.2f
                                    : fuera * g.transform.right + g.transform.forward * 0.6f + Vector3.up * 0.25f;
                                gc.transform.position = cm + dir.normalized * alto * 0.6f;
                                gc.transform.LookAt(cm);
                            }
                            else if (vistas[v] == "arriba")
                            {
                                gc.transform.position = centro + Vector3.up * alto * 4.2f;
                                gc.transform.LookAt(centro, Vector3.forward);
                            }
                            else
                            {
                                float ang = vistas[v] == "tres" ? 35f : vistas[v] == "frente" ? 0f : vistas[v] == "izquierda" ? -90f : vistas[v] == "espalda" ? 180f : 90f;
                                var dir = Quaternion.Euler(0, ang, 0) * Vector3.forward;
                                gc.transform.position = centro + dir * alto * 4.2f + Vector3.up * alto * 0.35f;
                                gc.transform.LookAt(centro);
                            }
                            // lo que quede entre la cámara y la figura (un edificio delante) no se pinta
                            cam.nearClipPlane = deMano ? alto * 0.3f : alto * 3f;
                            cam.targetTexture = rt;
                            cam.Render();
                            RenderTexture.active = rt;
                            leer.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                            RenderTexture.active = null;
                            hoja.SetPixels(i * W, (nv - 1 - v) * H, W, H, leer.GetPixels());
                        }
                    }
                    Info("cruces " + id + " " + e.nombre + ": " + cruces);
                    // la mano que embraza el escudo no debe meterse en él en ninguna postura (sí se tolera al caer muerto)
                    if (e.que != "morir" && cruces.ToString().Contains(" m") || cruces.ToString().Contains(" M!"))
                        Comprobar(e.que == "morir" || !cruces.ToString().Contains(" M!"), id + " " + e.nombre + ": la mano izquierda no atraviesa el escudo");
                    hoja.Apply();
                    File.WriteAllBytes(Path.Combine(carpeta, "anim_" + id + "_" + e.nombre + ".png"), hoja.EncodeToPNG());
                    Destroy(hoja);
                }
                // en movimiento de verdad: anda en círculo un par de segundos (la marcha la saca de lo que se mueve)
                an.Congelado = false;
                if (am != null) am.Congelado = false;
                float t0 = Time.time;
                while (Time.time - t0 < 2.5f)
                {
                    float a = (Time.time - t0) * 0.6f;
                    g.transform.position = sitio + new Vector3(Mathf.Sin(a), 0, Mathf.Cos(a) - 1) * 2.5f;
                    g.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Cos(a), 0, -Mathf.Sin(a)));
                    yield return null;
                }
                Destroy(g);
            }
            Destroy(gc); rt.Release();
            Destroy(raiz.gameObject);
            j.Vista.MostrarHeroes = true;
            if (solo.Length > 0 && !solo.Contains("batalla")) yield break;

            // en una batalla: los héroes solos contra una ciudad pequeña (andan, pelean y, si caen, caen)
            EjercitoDe(j.Ciudad, 0);
            j.BuscarRival("nordmark", 3);
            yield return Esperar(1.5f);
            var b = j.Batalla;
            Comprobar(b != null, "batalla para ver las animaciones");
            if (b == null) yield break;
            int k = 0;
            foreach (var id in ids)
            {
                if (j.Cat.Tropa(id) == null) continue;
                b.Disponibles[id] = 1;
                for (int x = 18 + k * 3; x < 40; x++)
                    if (b.PuedeDesplegar(x, 1)) { b.Desplegar(id, x, 1); break; }
                k++;
            }
            float inicio = Time.time;
            int foto = 0;
            var vistos = new HashSet<string>();
            while (Time.time - inicio < 40f && b.Estado == EstadoBatalla.EnCurso && foto < 10)
            {
                var h = b.Heroes.FirstOrDefault(x => !x.muerta && x.go != null) ?? b.Heroes.FirstOrDefault();
                if (h != null && h.go != null) j.Cam.Ir(h.pos, 0.16f);
                yield return Esperar(0.25f);
                float tt = Time.time - inicio;
                string fase = h == null ? "fin" : h.muerta ? "cae" : h.objetivo != null && h.objetivo.Distancia(h.pos) <= h.t.alcance + 0.3f ? "pelea" : "anda";
                if (tt > 1.5f && (!vistos.Contains(fase) || tt > 4f * foto))
                {
                    vistos.Add(fase);
                    yield return Capturar("anim_batalla_" + (foto++).ToString("00") + "_" + fase);
                }
            }
            Info("batalla de animaciones: " + string.Join(", ", b.Heroes.Select(x => x.t.id + (x.muerta ? " (caído)" : ""))));
            j.TerminarBatalla();
            yield return Esperar(0.5f);
            j.VolverAlMenu();
        }

        /// <summary>
        /// Cuánto se acercan los brazos al cuerpo y el arco a las piernas, en una pose: «R0.8» = el antebrazo derecho llega al
        /// 80 % del contorno del torso (menos de 1 es que lo atraviesa; el torso se toma como un óvalo algo más estrecho que el
        /// de verdad), «c» = lo mismo con la cabeza, «a» = el arco con las piernas. Se marcan con «!» los que atraviesan.
        /// </summary>
        static string Cruces(Animador an, Transform fig, float alto)
        {
            Transform H(Hueso h) => an.HuesoT(h);
            var pel = H(Hueso.pelvis); var cue = H(Hueso.neck_01); var ual = H(Hueso.upperarm_l); var uar = H(Hueso.upperarm_r);
            var cab = H(Hueso.head);
            if (pel == null || cue == null || ual == null || uar == null) return "?";
            Vector3 p0 = pel.position, p1 = cue.position;
            Vector3 der = uar.position - ual.position;
            float hombros = der.magnitude;
            float ra = 0.42f * hombros, rb = 0.3f * hombros;
            var tope = fig.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Cabeza");
            float Torso(Vector3 q)
            {
                Vector3 eje = p1 - p0;
                float t = Vector3.Dot(q - p0, eje) / eje.sqrMagnitude;
                if (t < -0.05f || t > 1.0f) return 9f;
                Vector3 c = p0 + eje * Mathf.Clamp01(t);
                Vector3 up = eje.normalized;
                Vector3 x = Vector3.ProjectOnPlane(der, up).normalized, z = Vector3.Cross(x, up);
                Vector3 d = q - c;
                return Mathf.Sqrt(Mathf.Pow(Vector3.Dot(d, x) / ra, 2) + Mathf.Pow(Vector3.Dot(d, z) / rb, 2));
            }
            float Cabeza(Vector3 q)
            {
                if (cab == null || tope == null) return 9f;
                Vector3 v = tope.position - cab.position;
                return (q - (cab.position + v * 0.3f)).magnitude / (v.magnitude * 0.75f);
            }
            string Brazo(Hueso codo, Hueso mano, string n)
            {
                var a = H(codo); var b = H(mano);
                if (a == null || b == null) return "";
                Vector3 dir = b.position - a.position;
                float mt = 9, mc = 9;
                foreach (float k in new[] { 0f, 0.5f, 1f, 1.35f })
                {
                    Vector3 q = a.position + dir * k;
                    mt = Mathf.Min(mt, Torso(q)); mc = Mathf.Min(mc, Cabeza(q));
                }
                return string.Format("{0}{1:0.0}{2}/c{3:0.0}{4}", n, mt, mt < 1 ? "!" : "", mc, mc < 1 ? "!" : "");
            }
            string s = Brazo(Hueso.lowerarm_l, Hueso.hand_l, "L") + " " + Brazo(Hueso.lowerarm_r, Hueso.hand_r, "R");
            // el arco (sus palas y puntas) contra las piernas
            var arco = fig.GetComponentsInChildren<CuerdaArco>(true).FirstOrDefault();
            if (arco != null)
            {
                var puntos = arco.GetComponentsInChildren<Transform>(true).Where(x => x.name.StartsWith("Pala_") || x.name.StartsWith("Punta_"))
                                 .Select(x => x.position).ToList();
                puntos.Add(arco.transform.TransformPoint(arco.arriba)); puntos.Add(arco.transform.TransformPoint(arco.abajo));
                float rp = 0.05f * alto, md = 9;
                foreach (var (h1, h2) in new[] { (Hueso.thigh_l, Hueso.calf_l), (Hueso.calf_l, Hueso.foot_l), (Hueso.thigh_r, Hueso.calf_r), (Hueso.calf_r, Hueso.foot_r) })
                {
                    var A = H(h1); var B = H(h2);
                    if (A == null || B == null) continue;
                    foreach (var q in puntos)
                    {
                        Vector3 ab = B.position - A.position;
                        float t = Mathf.Clamp01(Vector3.Dot(q - A.position, ab) / ab.sqrMagnitude);
                        md = Mathf.Min(md, (q - (A.position + ab * t)).magnitude / rp);
                    }
                }
                s += string.Format(" a{0:0.0}{1}", md, md < 1 ? "!" : "");
            }
            // la muñeca: cuánto se dobla la mano respecto al antebrazo (grados), y cuánto más que en reposo; una muñeca de verdad
            // no pasa de ~70° doblada ni de ~30° de lado: más allá parece rota
            s += " m" + Muneca(an, Hueso.lowerarm_l, Hueso.hand_l, "_l") + "/" + Muneca(an, Hueso.lowerarm_r, Hueso.hand_r, "_r");
            // la lanza contra el escudo
            s += Escudo(an, fig, alto);
            // los brazos (brazo y antebrazo enteros) contra la malla del tronco
            s += " t" + BrazoMalla(an, fig, alto, Hueso.upperarm_l, Hueso.lowerarm_l, Hueso.hand_l) + "/" + BrazoMalla(an, fig, alto, Hueso.upperarm_r, Hueso.lowerarm_r, Hueso.hand_r);
            return s;
        }

        /// <summary>
        /// Cuánto se mete un brazo en el tronco, con la malla de verdad (pecho, armadura): por puntos a lo largo del brazo y del
        /// antebrazo, el vértice del tronco más cercano y su normal dicen si el punto está fuera o dentro. Devuelve la menor
        /// distancia firmada del eje del hueso a la superficie, en centésimas de altura, menos el grueso del brazo (~3 cm por
        /// altura): negativa = el brazo atraviesa el tronco (marcada «!»).
        /// </summary>
        static string BrazoMalla(Animador an, Transform fig, float alto, Hueso h0, Hueso h1, Hueso h2)
        {
            Transform a = an.HuesoT(h0), b = an.HuesoT(h1), c = an.HuesoT(h2);
            if (a == null || b == null || c == null) return "?";
            var tronco = new HashSet<Hueso> { Hueso.spine_01, Hueso.spine_02, Hueso.spine_03 };   // sin la pelvis: la falda y el cinto envuelven la mano que cuelga
            var pos = new List<Vector3>(); var nor = new List<Vector3>(); var origen = new List<string>();
            foreach (var smr in fig.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                var m = smr.sharedMesh;
                if (m == null || !m.isReadable || smr.name.EndsWith("_Arma") || smr.name.Contains("Pelo") || smr.name.Contains("Capa")) continue;
                var bs = smr.bones; var bp = m.bindposes; var bw = m.boneWeights; var vs = m.vertices; var ns = m.normals;
                var esTronco = new bool[bs.Length];
                for (int i = 0; i < bs.Length; i++) { var h = bs[i] != null ? Animador.Normalizar(bs[i].name) : null; esTronco[i] = h.HasValue && tronco.Contains(h.Value); }
                var mats = new Matrix4x4[bs.Length];
                for (int i = 0; i < bs.Length; i++) if (bs[i] != null) mats[i] = bs[i].localToWorldMatrix * bp[i];
                for (int i = 0; i < vs.Length && i < bw.Length; i++)
                {
                    int bi = bw[i].boneIndex0;
                    if (!esTronco[bi] || bw[i].weight0 < 0.7f) continue;
                    pos.Add(mats[bi].MultiplyPoint3x4(vs[i])); origen.Add(smr.name + ":" + bs[bi].name);
                    nor.Add(ns.Length > i ? mats[bi].MultiplyVector(ns[i]).normalized : Vector3.up);
                }
            }
            if (pos.Count < 100) return "?";
            float grueso = 0.03f * alto;
            // la mitad baja del brazo (la de arriba está pegada al hombro y a la hombrera por fuerza) y el antebrazo entero
            string diag = "";
            float Peor(Vector3 p0, Vector3 p1, int desde)
            {
                float peor = 9f;
                for (int k = desde; k <= 10; k++)
                {
                    Vector3 q = Vector3.Lerp(p0, p1, k / 10f);
                    int mejor = -1; float dm = float.MaxValue;
                    for (int i = 0; i < pos.Count; i++) { float d = (pos[i] - q).sqrMagnitude; if (d < dm) { dm = d; mejor = i; } }
                    float f = (Vector3.Dot(q - pos[mejor], nor[mejor]) - grueso) / alto;
                    if (f < peor) { peor = f; if (diagBrazo && f < -0.02f) diag = "[" + (desde == 1 ? "ant" : "brz") + k + Rel(fig, q, alto, an.HuesoT(Hueso.neck_01).position) + origen[mejor] + "]"; }
                }
                return peor;
            }
            float pb = Peor(a.position, b.position, 6), pa = Peor(b.position, c.position, 1);
            if (diagBrazo)
            {
                var nuca = an.HuesoT(Hueso.neck_01).position;
                diag += "{h" + Rel(fig, a.position, alto, nuca) + " c" + Rel(fig, b.position, alto, nuca) + " m" + Rel(fig, c.position, alto, nuca)
                     + string.Format(" L{0:0.00}+{1:0.00}}}", (b.position - a.position).magnitude / alto, (c.position - b.position).magnitude / alto);
            }
            return string.Format("{0:0},{1:0}{2}", pb * 100, pa * 100, Mathf.Min(pb, pa) < -0.02f ? "!" : "") + diag;
        }

        static readonly Dictionary<Transform, float> munecaReposo = new Dictionary<Transform, float>();

        /// <summary>El dedo corazón (o el primer hijo con «middle»/«index») de una mano, para saber hacia dónde apunta.</summary>
        static Transform Dedo(Transform mano, string lado)
        {
            if (mano == null) return null;
            foreach (var n in new[] { "middle", "index", "ring" })
                foreach (Transform c in mano)
                    if (c.name.ToLower().Contains(n)) return c;
            return mano.childCount > 0 ? mano.GetChild(0) : null;
        }

        static string Muneca(Animador an, Hueso codo, Hueso mano, string lado)
        {
            var b = an.HuesoT(codo); var m = an.HuesoT(mano); var d = Dedo(m, lado);
            if (b == null || m == null || d == null) return "?";
            float ang = Vector3.Angle(m.position - b.position, d.position - m.position);
            if (!munecaReposo.ContainsKey(m)) munecaReposo[m] = ang;   // la primera medida es la del reposo
            float extra = ang - munecaReposo[m];
            return string.Format("{0:0}{1}", extra, Mathf.Abs(extra) > 55 ? "!" : "");
        }

        /// <summary>
        /// Si la figura lleva escudo (vértices de la malla pesados a la mano izquierda, lejos de ella) y un arma colgada de la mano
        /// derecha («Arma»), cuánto se acerca el asta al disco del escudo: « e0.12» (en alturas de la figura) o « E!» si lo atraviesa.
        /// </summary>
        static string Escudo(Animador an, Transform fig, float alto)
        {
            // el arma: con esqueleto es una malla con piel «<id>_Arma» (pesada a la mano); sin él, cuelga del pivote «Arma»
            var armaPiel = fig.GetComponentsInChildren<SkinnedMeshRenderer>(true).FirstOrDefault(x => x.name.EndsWith("_Arma"));
            var arma = fig.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == "Arma");
            var mano = an.HuesoT(Hueso.hand_l);
            if (mano == null) return "";
            // el escudo: los vértices cuyo hueso principal es la mano izquierda y que están a más de 6 cm de ella
            var pts = new List<Vector3>();
            foreach (var smr in fig.GetComponentsInChildren<SkinnedMeshRenderer>(true))
            {
                if (smr == armaPiel) continue;
                // el escudo va pesado al antebrazo (el brazal) o a la mano: sus vértices, lejos de la línea del antebrazo
                var codoT = an.HuesoT(Hueso.lowerarm_l);
                int hb = System.Array.IndexOf(smr.bones, mano), hc = codoT != null ? System.Array.IndexOf(smr.bones, codoT) : -1;
                if ((hb < 0 && hc < 0) || smr.sharedMesh == null) continue;
                // la posición de cada vértice con la matriz de su hueso (BakeMesh no respeta la escala del esqueleto)
                var vs = smr.sharedMesh.vertices; var bw = smr.sharedMesh.boneWeights; var bp = smr.sharedMesh.bindposes;
                Vector3 e0 = codoT != null ? codoT.position : mano.position, e1v = mano.position - e0;
                for (int i = 0; i < vs.Length && i < bw.Length; i++)
                {
                    int bi = bw[i].boneIndex0;
                    if ((bi != hb && bi != hc) || bw[i].weight0 < 0.6f) continue;
                    var p = (smr.bones[bi].localToWorldMatrix * bp[bi]).MultiplyPoint3x4(vs[i]);
                    float tt = e1v.sqrMagnitude > 0 ? Mathf.Clamp01(Vector3.Dot(p - e0, e1v) / e1v.sqrMagnitude) : 0;
                    if ((p - (e0 + e1v * tt)).magnitude > 0.07f * alto) pts.Add(p);
                }
            }
            if (pts.Count < 50) return " e?" + pts.Count + "/" + string.Join(",", fig.GetComponentsInChildren<SkinnedMeshRenderer>(true).Select(x => x.name + ":" + System.Array.IndexOf(x.bones, mano)));
            Vector3 c = Vector3.zero; foreach (var p in pts) c += p; c /= pts.Count;
            // la normal del disco: el eje de menos varianza (iteración de potencias sobre la inversa aproximada: el producto de los dos mayores)
            Vector3 e1 = Principal(pts, c, Vector3.zero);
            Vector3 e2 = Principal(pts, c, e1);
            Vector3 n = Vector3.Cross(e1, e2).normalized;
            // el radio: el percentil 95 (una correa o un remache sueltos no agrandan el disco)
            var radios = pts.Select(p => Vector3.ProjectOnPlane(p - c, n).magnitude).OrderBy(x => x).ToList();
            float R = radios[(int)(radios.Count * 0.95f)];
            string sMano = ManoEscudo(an, mano, pts, c, n, R, alto);
            if (arma == null && armaPiel == null) return sMano;
            // el asta: los extremos de la malla del arma a lo largo de su eje mayor
            var av = new List<Vector3>();
            if (armaPiel != null)
            {
                var vs = armaPiel.sharedMesh.vertices; var bw = armaPiel.sharedMesh.boneWeights; var bp = armaPiel.sharedMesh.bindposes;
                for (int i = 0; i < vs.Length && i < bw.Length; i++)
                {
                    var b = armaPiel.bones[bw[i].boneIndex0];
                    if (b != null) av.Add((b.localToWorldMatrix * bp[bw[i].boneIndex0]).MultiplyPoint3x4(vs[i]));
                }
            }
            else
                foreach (var mf in arma.GetComponentsInChildren<MeshFilter>(true))
                    if (mf.sharedMesh != null) foreach (var v in mf.sharedMesh.vertices) av.Add(mf.transform.TransformPoint(v));
            if (av.Count < 2) return "";
            Vector3 ac = Vector3.zero; foreach (var p in av) ac += p; ac /= av.Count;
            Vector3 ax = Principal(av, ac, Vector3.zero);
            float lo = float.MaxValue, hi = float.MinValue;
            foreach (var p in av) { float t = Vector3.Dot(p - ac, ax); lo = Mathf.Min(lo, t); hi = Mathf.Max(hi, t); }
            Vector3 a0 = ac + ax * lo, a1 = ac + ax * hi;
            float d0 = Vector3.Dot(a0 - c, n), d1 = Vector3.Dot(a1 - c, n);
            if (Mathf.Sign(d0) != Mathf.Sign(d1))
            {
                Vector3 q = Vector3.Lerp(a0, a1, d0 / (d0 - d1));
                float r = (q - c).magnitude;
                if (r < R) return sMano + string.Format(" E!{0:0.00}", (R - r) / alto) + Diag();   // cuánto por dentro del borde
            }
            float best = 9;
            for (int i = 0; i <= 40; i++)
            {
                Vector3 q = Vector3.Lerp(a0, a1, i / 40f);
                float dz = Vector3.Dot(q - c, n), rr = Vector3.ProjectOnPlane(q - c, n).magnitude;
                best = Mathf.Min(best, rr <= R ? Mathf.Abs(dz) : Mathf.Sqrt(dz * dz + (rr - R) * (rr - R)));
            }
            return sMano + string.Format(" e{0:0.00}", best / alto) + Diag();
            string Diag() => !diagEscudo ? "" : string.Format("[R{0:0.00} c{1} n{2} a{3}-{4} mR{5}]", R / alto,
                Rel(fig, c, alto), Rel(fig, c + n * alto, alto, c), Rel(fig, a0, alto), Rel(fig, a1, alto), Rel(fig, an.HuesoT(Hueso.hand_r).position, alto));
        }

        /// <summary>
        /// La mano que embraza el escudo contra su espalda: de la muñeca, cada falange y la punta de cada dedo, la holgura hasta la
        /// espalda del escudo que tiene delante (los vértices del escudo a menos de 4 cm de ella, vista de frente), menos lo que mide
        /// el dedo de grueso. « m0.012» (en alturas de la figura) o « M!0.010» si la mano se mete en el escudo (cuánto).
        /// </summary>
        static string ManoEscudo(Animador an, Transform mano, List<Vector3> pts, Vector3 c, Vector3 n, float R, float alto)
        {
            var codo = an.HuesoT(Hueso.lowerarm_l);
            Vector3 u = n * Mathf.Sign(Vector3.Dot((codo != null ? codo.position : mano.position) - c, n));   // del escudo hacia el brazo
            if (u.sqrMagnitude < 0.5f) u = n;
            var puntos = new List<Vector3> { mano.position };
            foreach (var t in mano.GetComponentsInChildren<Transform>(true))
            {
                if (t == mano || t.GetComponent<Renderer>() != null) continue;
                puntos.Add(t.position);
                if (t.childCount == 0 && t.parent != null && t.parent != mano) puntos.Add(t.position + (t.position - t.parent.position) * 0.8f);   // la yema
            }
            float cerca = 0.04f * alto / 1.7f, grueso = 0.009f * alto / 1.7f, peor = float.MaxValue;
            foreach (var p in puntos)
            {
                if (Vector3.ProjectOnPlane(p - c, n).magnitude > R) continue;     // no está delante del escudo
                float g = float.MaxValue;
                foreach (var q in pts)
                    if (Vector3.ProjectOnPlane(q - p, n).magnitude < cerca) g = Mathf.Min(g, Vector3.Dot(p - q, u));
                if (g < float.MaxValue) peor = Mathf.Min(peor, g - grueso);
            }
            if (peor == float.MaxValue) return "";
            return peor < 0 ? string.Format(" M!{0:0.000}", -peor / alto) : string.Format(" m{0:0.000}", peor / alto);
        }

        static bool diagEscudo = System.Environment.GetCommandLineArgs().Contains("-diagEscudo");
        static bool diagBrazo = System.Environment.GetCommandLineArgs().Contains("-diagBrazo");
        static string Rel(Transform fig, Vector3 p, float alto, Vector3? desde = null)
        {
            var q = (fig.InverseTransformPoint(p) - (desde.HasValue ? fig.InverseTransformPoint(desde.Value) : Vector3.zero)) * fig.lossyScale.y / alto;
            return string.Format("({0:0.00},{1:0.00},{2:0.00})", q.x, q.y, q.z);
        }

        /// <summary>Eje de más varianza de una nube de puntos, perpendicular a <paramref name="quitar"/> (si no es cero).</summary>
        static Vector3 Principal(List<Vector3> pts, Vector3 c, Vector3 quitar)
        {
            Vector3 v = new Vector3(0.3f, 0.8f, 0.5f);
            for (int it = 0; it < 30; it++)
            {
                if (quitar != Vector3.zero) v = Vector3.ProjectOnPlane(v, quitar);
                Vector3 w = Vector3.zero;
                foreach (var p in pts) { var d = p - c; if (quitar != Vector3.zero) d = Vector3.ProjectOnPlane(d, quitar); w += d * Vector3.Dot(d, v); }
                if (w.sqrMagnitude < 1e-12f) break;
                v = w.normalized;
            }
            return v;
        }

        /// <summary>«-edificios»: los edificios modelados en Blender (una hoja por tipo con todos sus niveles) y la ciudad y el puerto completos,
        /// de lejos y de cerca, con los fotogramas por segundo.</summary>
        IEnumerator VistasEdificios()
        {
            j.Fundar(Juego.Argumento("-civ") ?? "imperio");
            yield return Esperar(1.2f);
            yield return Capturar("e01_nueva_inicial");
            yield return HojasEdificios(j.Partida.Civ);
            foreach (var tipoBase in new[] { "ciudad", "puerto" })
            {
                if (tipoBase != "ciudad") { j.EntrarBase(tipoBase); yield return Esperar(0.5f); }
                int nivel = int.TryParse(Juego.Argumento("-nivel"), out var nv) ? nv : tipoBase == "ciudad" ? 7 : 5;
                Completar(j.Ciudad, j.Partida.Civ, nivel);
                if (tipoBase == "ciudad") EjercitoDe(j.Ciudad, 0);
                yield return Esperar(0.8f);
                j.Cam.Encuadrar();
                yield return Esperar(1.5f);
                int f0 = Time.frameCount; float t0 = Time.realtimeSinceStartup;
                while (Time.realtimeSinceStartup - t0 < 4f) yield return null;
                Info(tipoBase + ": " + ((Time.frameCount - f0) / (Time.realtimeSinceStartup - t0)).ToString("0.0") + " fotogramas por segundo");
                int fuegos = FindObjectsByType<Fuego>(FindObjectsSortMode.None).Length;
                Info(tipoBase + ": " + fuegos + " fuegos vivos (el mayor, de radio " + Fuego.MayorRadio.ToString("0.000") + ")");
                if (tipoBase == "ciudad") Comprobar(fuegos > 0, "la ciudad tiene fuegos vivos (hogueras, braseros, antorchas): " + fuegos);
                yield return Capturar("e02_" + tipoBase + "_inicial");
                j.Cam.Zoom(1f);
                yield return Esperar(1f);
                yield return Capturar("e03_" + tipoBase + "_lejos");
                var hechos = new HashSet<string>();
                int k = 0;
                var medio = j.Ciudad.edificios.First(e => j.Ciudad.T(e).EsCentro);
                foreach (var e in j.Ciudad.edificios.OrderBy(e => e.tipo).ThenByDescending(e => (j.Vista.CentroDe(e) - j.Vista.CentroDe(medio)).sqrMagnitude))
                {
                    if (j.Ciudad.T(e).EsMuro || !hechos.Add(e.tipo)) continue;
                    j.Cam.Ir(j.Vista.CentroDe(e), 0.08f);
                    yield return Esperar(0.9f);
                    yield return Capturar("e04_" + tipoBase + "_" + (k++).ToString("00") + "_" + e.tipo);
                }
                // el fuego vivo más grande, de cerca (la hoguera del campamento, un brasero, el faro…)
                var fuego = FindObjectsByType<Fuego>(FindObjectsSortMode.None).OrderByDescending(f => f.radio * f.transform.lossyScale.x).FirstOrDefault();
                if (fuego != null)
                {
                    // las tropas formadas en el campamento lo tapan: se apartan un momento (también los paseantes)
                    var tapan = FindObjectsByType<Reposo>(FindObjectsSortMode.None).Select(x => x.gameObject)
                        .Concat(FindObjectsByType<Paseante>(FindObjectsSortMode.None).Select(x => x.gameObject)).Where(x => x.activeSelf).ToList();
                    foreach (var x in tapan) x.SetActive(false);
                    j.Cam.Ir(fuego.transform.position, 0f);
                    yield return Esperar(1.2f);
                    yield return Capturar("e05_" + tipoBase + "_fuego");
                    foreach (var x in tapan) if (x != null) x.SetActive(true);
                }
            }
        }

        /// <summary>«-efectos»: de cerca, en una batalla, los proyectiles modelados (flechas, virotes, piedras, ollas, fuego, orbes),
        /// las seis pociones (el frasco que cae, la zona, la escarcha, el ácido) y las ruinas de los edificios destruidos.</summary>
        IEnumerator VistasEfectos()
        {
            string civ = Juego.Argumento("-civ") ?? "imperio";
            j.Fundar("imperio");
            yield return Esperar(0.8f);
            Completar(j.Ciudad, j.Partida.Civ, 7);
            EjercitoDe(j.Ciudad, 0);
            j.BuscarRival(civ, 7);
            var b = j.Batalla;
            Comprobar(b != null && b.Estado == EstadoBatalla.Preparando, "batalla contra " + civ);
            if (b == null) yield break;
            b.AutoHabilidades = true;
            yield return Esperar(1f);
            // las defensas más cercanas al borde sur, por donde entran
            var defensas = b.Objetivos.Where(o => o.EsDefensa && !o.EsMuro).OrderBy(o => o.centro.z + Mathf.Abs(o.centro.x - 20) * 0.5f).ToList();
            Comprobar(defensas.Count > 0, defensas.Count + " defensas");
            if (defensas.Count == 0) yield break;
            Info("defensas: " + string.Join(", ", defensas.Take(8).Select(o => o.t.tipo + "@" + o.centro.ToString("0"))));
            // las pociones, una a una, cada una sobre una defensa
            b.Pociones.Clear();
            foreach (var pc in j.Cat.Pociones) b.Pociones[pc.id] = 1;
            int k = 0;
            foreach (var pc in j.Cat.Pociones)
            {
                var o = defensas[k % defensas.Count];
                j.Cam.Centrar(o.centro, 9f);
                yield return Esperar(0.3f);
                Comprobar(b.LanzarPocion(pc.id, o.centro), "lanza " + pc.id);
                // (cae en 0,5 s desde 11 de alto: a los 0,32 s aún iba tapado por el rótulo y el marcador; a los 0,42, a media torre)
                yield return new WaitForSeconds(0.42f);
                yield return Capturar("fx1_" + (k + 1) + "_" + pc.id + "_cae");
                yield return new WaitForSeconds(0.5f);
                yield return Capturar("fx1_" + (k + 1) + "_" + pc.id + "_rompe");
                yield return new WaitForSeconds(1.6f);
                yield return Capturar("fx1_" + (k + 1) + "_" + pc.id + "_zona");
                k++;
            }
            // las tropas que disparan: arqueros, jinetes arqueros, magos, curanderos, jabalineros, y quien aguante delante
            var tiro = new[] { ("legionario", 8), ("sagitario", 6), ("arqueroLargo", 4), ("arqueroDesierto", 3), ("arqueroCaballo", 3), ("jabalinero", 3),
                               ("magoFuego", 2), ("medico", 1), ("druida", 1), ("skald", 1), ("sacerdote", 1) };
            foreach (var (id, n) in tiro) if (j.Cat.Tropa(id) != null) b.Disponibles[id] = n;
            var d0 = defensas[0];
            int x0 = Mathf.Clamp(Mathf.RoundToInt(d0.centro.x), 6, Base.Tam - 7);
            var celdas = new List<Vector2Int>();
            for (int y = 0; y < 4; y++) for (int x = x0 - 6; x <= x0 + 6; x++) if (b.PuedeDesplegar(x, y)) celdas.Add(new Vector2Int(x, y));
            Comprobar(celdas.Count > 0, celdas.Count + " casillas para desplegar junto a " + d0.t.tipo);
            int q = 0;
            foreach (var (id, n) in tiro)
                for (int i = 0; i < n && celdas.Count > 0; i++, q++) { var c = celdas[(q * 5) % celdas.Count]; b.Desplegar(id, c.x, c.y); }
            for (int f = 0; f < 8; f++)
            {
                yield return new WaitForSeconds(f == 0 ? 6f : 2.5f);
                // la cámara, entre las tropas y la defensa que más cerca tienen
                var u = b.Unidades.Where(x => x.vida > 0).OrderBy(x => (x.pos - d0.centro).sqrMagnitude).FirstOrDefault();
                var cen = u != null ? Vector3.Lerp(u.pos, d0.centro, 0.5f) : d0.centro;
                j.Cam.Centrar(cen, f % 2 == 0 ? 8f : 12f);
                yield return Esperar(0.05f);
                yield return Capturar("fx2_tiros_" + f);
            }
            // que avance la batalla, y las ruinas de lo destruido, de cerca
            Time.timeScale = velocidadPrueba;
            float t0 = Time.time;
            while (b.Estado != EstadoBatalla.Terminada && Time.time - t0 < 70 && b.Objetivos.Count(o => o.destruido && !o.EsMuro) < 8) yield return null;
            Time.timeScale = 1f;
            yield return new WaitForSeconds(2.5f);
            var hechos = new HashSet<int>();
            int r = 0;
            foreach (var o in b.Objetivos.Where(o => o.destruido).OrderByDescending(o => o.tam))
            {
                if (!hechos.Add(o.EsMuro ? -1 : o.tam) || r >= 6) continue;
                j.Cam.Centrar(o.centro, 4f + o.tam * 1.6f);
                yield return Esperar(0.6f);
                yield return Capturar("fx3_ruina_" + (r++) + "_" + o.t.tipo + "_" + o.tam);
            }
            Comprobar(r > 0, r + " ruinas fotografiadas");
            if (b.Estado != EstadoBatalla.Terminada) j.TerminarBatalla();
            yield return Esperar(0.5f);
        }

        /// <summary>«-paisajes»: el paisaje de alrededor de la ciudad y del puerto (las piezas de Blender de la civilización), con la
        /// base llena: de lejos, como al entrar, y de cerca en los cuatro bordes adonde llega la cámara.</summary>
        IEnumerator VistasPaisaje()
        {
            j.Fundar(Juego.Argumento("-civ") ?? "imperio");
            yield return Esperar(1.2f);
            Comprobar(Paisaje.Hay(j.Partida.Civ), "hay piezas de paisaje para el estilo " + j.Partida.Civ.estilo);
            j.Vista.MostrarHeroes = false;
            int T = Base.Tam;
            foreach (var tipoBase in new[] { "ciudad", "puerto" })
            {
                if (tipoBase != "ciudad") { j.EntrarBase(tipoBase); yield return Esperar(0.5f); }
                Completar(j.Ciudad, j.Partida.Civ, tipoBase == "ciudad" ? 7 : 5);
                yield return Esperar(0.8f);
                Comprobar(j.Vista.transform.Find("Terreno") != null && j.Vista.transform.Find("Paisaje")?.childCount > 50,
                          "el paisaje de " + tipoBase + " está puesto (" + (j.Vista.transform.Find("Paisaje")?.childCount ?? 0) + " piezas)");
                Comprobar(j.Vista.transform.Find("Terreno")?.GetComponent<Renderer>()?.sharedMaterial?.shader.name == "SoE/Suelo"
                          && j.Vista.transform.Find("Rejilla")?.GetComponent<Renderer>()?.sharedMaterial?.shader.name == "SoE/Suelo",
                          "el suelo de " + tipoBase + " (terreno y parcela) lleva las texturas de detalle");
                j.Cam.Encuadrar();
                yield return Esperar(1.5f);
                int f0 = Time.frameCount; float t0 = Time.realtimeSinceStartup;
                while (Time.realtimeSinceStartup - t0 < 4f) yield return null;
                Info(tipoBase + ": " + ((Time.frameCount - f0) / (Time.realtimeSinceStartup - t0)).ToString("0.0") + " fotogramas por segundo");
                yield return Capturar("p1_" + tipoBase + "_inicial");
                j.Cam.Zoom(1f);
                yield return Esperar(1f);
                yield return Capturar("p2_" + tipoBase + "_lejos");
                var puntos = new[] { ("oeste", new Vector3(-6, 0, T * 0.5f)), ("sur", new Vector3(T * 0.5f, 0, -6)), ("este", new Vector3(T + 6, 0, T * 0.4f)), ("norte", new Vector3(T * 0.5f, 0, T + 6)) };
                foreach (var (nombre, q) in puntos)
                {
                    j.Cam.Ir(q, 0.3f);
                    yield return Esperar(1f);
                    yield return Capturar("p3_" + tipoBase + "_" + nombre);
                }
            }
        }

        IEnumerator HojasEdificios(Civilizacion civ)
        {
            // «especial» no está en la lista general: cada civilización tiene el suyo
            foreach (var tipo in j.Cat.Edificios.Select(e => e.tipo).Append("especial"))
            {
                var t = civ.especial == null && tipo == "especial" ? null : j.Cat.Tipo(civ, tipo);
                int niveles = t == null ? 0 : ModeloEdificio.Niveles(civ.estilo, t);
                if (niveles == 0) continue;
                Comprobar(niveles == t.NivelMaximo, t.nombre + " tiene modelo para sus " + t.NivelMaximo + " niveles (" + niveles + ")");
                var fotos = new Texture2D[t.NivelMaximo];
                float t0 = Time.realtimeSinceStartup;
                while (Time.realtimeSinceStartup - t0 < 20)
                {
                    bool todas = true;
                    for (int n = 1; n <= fotos.Length; n++) { fotos[n - 1] = Miniaturas.I?.Edificio(civ, t, n); todas &= fotos[n - 1] != null; }
                    if (todas) break;
                    yield return null;
                }
                Comprobar(fotos.All(f => f != null), "miniaturas de " + t.nombre);
                Hoja(fotos, "e00_" + t.tipo + ".png");
            }
        }

        /// <summary>Los siete niveles del Palacio Imperial (el modelo de Blender) en una hoja, con sus miniaturas.</summary>
        IEnumerator HojaPalacio(Civilizacion civ)
        {
            var t = j.Cat.Tipo(civ, "centro");
            var fotos = new Texture2D[ModeloPalacio.Niveles];
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 20)
            {
                bool todas = true;
                for (int n = 1; n <= fotos.Length; n++) { fotos[n - 1] = Miniaturas.I?.Edificio(civ, t, n); todas &= fotos[n - 1] != null; }
                if (todas) break;
                yield return null;
            }
            Comprobar(fotos.All(f => f != null), "el Palacio Imperial de Blender tiene sus " + fotos.Length + " niveles");
            Hoja(fotos, "21b_palacio_niveles.png");
        }

        /// <summary>Los modelos hechos en Blender que son tropas: Aria y Nyssa (del autor) y el grifo.</summary>
        IEnumerator HojaModelos()
        {
            var tropas = new[] { "aria", "nyssa", "grifo" }.Select(id => j.Cat.Tropa(id)).Where(t => t != null).ToArray();
            var fotos = new Texture2D[tropas.Length];
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 20)
            {
                bool todas = true;
                for (int i = 0; i < tropas.Length; i++) { fotos[i] = Miniaturas.I?.Tropa(j.Cat.Civ(tropas[i].civ), tropas[i]); todas &= fotos[i] != null; }
                if (todas) break;
                yield return null;
            }
            Comprobar(ModeloHeroe.Tiene("aria") && ModeloHeroe.Tiene("nyssa"), "Aria y Nyssa tienen el modelo del autor");
            Comprobar(fotos.Length == 3 && fotos.All(f => f != null), "las miniaturas de Aria, Nyssa y el grifo");
            Hoja(fotos, "08b_modelos_blender.png");
            yield return HojaTropas();
            yield return HojaMonturas();
            yield return HojaDe(t => t.forma == "barco" || t.forma == "ariete", "08e_barcos_y_asedio.png", "barcos y máquinas de asedio");
            yield return HojaDe(t => t.forma == "carro" || ((t.forma != "jinete" && t.forma != "elefante" && t.forma != "barco") && ModeloMontura.Tiene(t.id)), "08f_carros_y_criaturas.png", "carros y criaturas");
        }

        /// <summary>Las hojas de animación de una criatura de cuatro patas sin jinete (mantícora, esfinge, cocodrilo, makara, caballos
        /// de agua): reposo, paso, galope, ataque, caída y, si vuela, el vuelo; con la cámara fija en su caja de reposo.</summary>
        IEnumerator HojasBestia(string id, GameObject g, AnimadorMontura am, Vector3 sitio, GameObject gc, Camera cam, RenderTexture rt, Texture2D leer,
                                int W, int H, string[] vistas, string[] solo)
        {
            am.Congelado = true;
            am.Muestra("reposo", 0);
            yield return null;
            var bb = new Bounds(sitio, Vector3.zero);
            foreach (var r in g.GetComponentsInChildren<Renderer>()) bb.Encapsulate(r.bounds);
            float alto = Mathf.Max(bb.size.y, bb.size.x * 0.75f, bb.size.z * 0.75f);
            Info(id + ": caja " + bb.size.ToString("F2") + (am.Vuela ? " (vuela)" : ""));
            var estados = new List<(string nombre, string que, int n)> { ("reposo", "reposo", 6), ("marcha", "paso", 8), ("carrera", "galope", 8), ("ataque", "ataque", 10), ("morir", "caida", 8) };
            if (am.Vuela) estados.Add(("vuelo", "vuelo", 8));
            foreach (var e in estados)
            {
                if (solo.Length > 0 && !solo.Contains(e.nombre)) continue;
                int nv = vistas.Length;
                var hoja = new Texture2D(W * e.n, H * nv, TextureFormat.RGB24, false);
                for (int i = 0; i < e.n; i++)
                {
                    bool ciclo = e.que == "paso" || e.que == "galope" || e.que == "reposo" || e.que == "vuelo";
                    am.Muestra(e.que, ciclo ? i / (float)e.n : i / (float)(e.n - 1));
                    yield return null;
                    for (int v = 0; v < nv; v++)
                    {
                        var centro = new Vector3(bb.center.x, sitio.y + bb.size.y * 0.5f, bb.center.z);
                        if (vistas[v] == "arriba")
                        {
                            gc.transform.position = centro + Vector3.up * alto * 4.2f;
                            gc.transform.LookAt(centro, Vector3.forward);
                        }
                        else
                        {
                            float ang = vistas[v] == "tres" ? 35f : vistas[v] == "frente" ? 0f : vistas[v] == "izquierda" ? -90f : vistas[v] == "espalda" ? 180f : 90f;
                            var dir = Quaternion.Euler(0, ang, 0) * Vector3.forward;
                            gc.transform.position = centro + dir * alto * 4.2f + Vector3.up * alto * 0.35f;
                            gc.transform.LookAt(centro);
                        }
                        cam.nearClipPlane = alto * 3f;
                        cam.targetTexture = rt;
                        cam.Render();
                        RenderTexture.active = rt;
                        leer.ReadPixels(new Rect(0, 0, W, H), 0, 0);
                        RenderTexture.active = null;
                        hoja.SetPixels(i * W, (nv - 1 - v) * H, W, H, leer.GetPixels());
                    }
                }
                hoja.Apply();
                File.WriteAllBytes(Path.Combine(carpeta, "anim_" + id + "_" + e.nombre + ".png"), hoja.EncodeToPNG());
                Destroy(hoja);
            }
        }

        /// <summary>La caballería y el elefante (blender_monturas.py + sus jinetes de blender_tropas.py): con montura y jinete.</summary>
        /// <summary>Una hoja de miniaturas de las tropas (no héroes) que cumplan «cual»: comprueba que todas tienen modelo y foto.</summary>
        IEnumerator HojaDe(System.Func<TipoTropa, bool> cual, string archivo, string que)
        {
            var tropas = j.Cat.Tropas.Where(t => !t.heroe && cual(t)).ToArray();
            if (tropas.Length == 0) { Comprobar(false, "no hay " + que); yield break; }
            var fotos = new Texture2D[tropas.Length];
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 40)
            {
                bool todas = true;
                for (int i = 0; i < tropas.Length; i++) if (fotos[i] == null) { fotos[i] = Miniaturas.I?.Tropa(j.Cat.Civ(tropas[i].civ), tropas[i]); todas &= fotos[i] != null; }
                if (todas) break;
                yield return null;
            }
            Info(que + ": " + string.Join(", ", tropas.Select(t => t.id)));
            Comprobar(fotos.All(f => f != null), "las miniaturas de " + que + " (" + tropas.Length + ")");
            Hoja(fotos, archivo);
        }

        IEnumerator HojaMonturas()
        {
            var tropas = j.Cat.Tropas.Where(t => !t.heroe && (t.forma == "jinete" || t.forma == "elefante")).ToArray();
            var sin = tropas.Where(t => !ModeloMontura.Tiene(t.id) || !ModeloHeroe.TieneTropa(t.id)).Select(t => t.id).ToArray();
            Comprobar(sin.Length == 0, "las " + tropas.Length + " tropas montadas tienen montura y jinete" + (sin.Length > 0 ? " (faltan: " + string.Join(", ", sin) + ")" : ""));
            Comprobar(ModeloHeroe.TieneTropa("elefante_arquero"), "los arqueros de la torre del elefante tienen modelo");
            var fotos = new Texture2D[tropas.Length];
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 30)
            {
                bool todas = true;
                for (int i = 0; i < tropas.Length; i++) if (fotos[i] == null) { fotos[i] = Miniaturas.I?.Tropa(j.Cat.Civ(tropas[i].civ), tropas[i]); todas &= fotos[i] != null; }
                if (todas) break;
                yield return null;
            }
            Comprobar(fotos.All(f => f != null), "las miniaturas de las tropas montadas");
            Hoja(fotos, "08d_tropas_montadas.png");
        }

        /// <summary>Las tropas a pie modeladas por código (blender_tropas.py): todas con modelo, en dos hojas de miniaturas.</summary>
        IEnumerator HojaTropas()
        {
            var tropas = j.Cat.Tropas.Where(t => !t.heroe && (t.forma == "infante" || t.forma == "sacerdote")).ToArray();
            var sin = tropas.Where(t => !ModeloHeroe.TieneTropa(t.id)).Select(t => t.id).ToArray();
            Comprobar(sin.Length == 0, "las " + tropas.Length + " tropas a pie tienen modelo" + (sin.Length > 0 ? " (faltan: " + string.Join(", ", sin) + ")" : ""));
            var fotos = new Texture2D[tropas.Length];
            float t0 = Time.realtimeSinceStartup;
            while (Time.realtimeSinceStartup - t0 < 30)
            {
                bool todas = true;
                for (int i = 0; i < tropas.Length; i++) if (fotos[i] == null) { fotos[i] = Miniaturas.I?.Tropa(j.Cat.Civ(tropas[i].civ), tropas[i]); todas &= fotos[i] != null; }
                if (todas) break;
                yield return null;
            }
            Comprobar(fotos.All(f => f != null), "las miniaturas de las tropas a pie");
            int mitad = (fotos.Length + 1) / 2;
            Hoja(fotos.Take(mitad).ToArray(), "08c_tropas_pie_1.png");
            Hoja(fotos.Skip(mitad).ToArray(), "08c_tropas_pie_2.png");
        }

        void Hoja(Texture2D[] fotos, string archivo)
        {
            if (fotos.Length == 0 || fotos.Any(f => f == null)) return;
            // en rejilla (hasta 5 por fila: los retratos de las tropas son grandes y rectangulares)
            int w = fotos[0].width, h = fotos[0].height;
            int cols = Mathf.Min(5, fotos.Length), filas = (fotos.Length + cols - 1) / cols;
            var hoja = new Texture2D(w * cols, h * filas, TextureFormat.RGBA32, false);
            var fondo = new Color32(48, 38, 28, 255);
            var px = new Color32[hoja.width * hoja.height];
            for (int i = 0; i < px.Length; i++) px[i] = fondo;
            hoja.SetPixels32(px);
            for (int n = 0; n < fotos.Length; n++)
            {
                try
                {
                    if (fotos[n].width != w || fotos[n].height != h) continue;
                    int x0 = (n % cols) * w, y0 = (filas - 1 - n / cols) * h;
                    var src = fotos[n].GetPixels();
                    var dst = hoja.GetPixels(x0, y0, w, h);
                    for (int i = 0; i < src.Length; i++) dst[i] = Color.Lerp(dst[i], new Color(src[i].r, src[i].g, src[i].b, 1), src[i].a);
                    hoja.SetPixels(x0, y0, w, h, dst);
                }
                catch (System.Exception e) { Debug.LogWarning("[SoE-Prueba] miniatura no legible: " + e.Message); }
            }
            hoja.Apply();
            File.WriteAllBytes(Path.Combine(carpeta, archivo), hoja.EncodeToPNG());
        }

        IEnumerator Capturar(string nombre)
        {
            capturas.Add(nombre);
            yield return new WaitForEndOfFrame();
            ScreenCapture.CaptureScreenshot(Path.Combine(carpeta, nombre + ".png"));
            yield return new WaitForSecondsRealtime(0.3f);
        }
    }
}
