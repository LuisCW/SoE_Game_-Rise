using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEngine;
using UnityEngine.Networking;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// La cuenta del jugador y sus partidas en la nube (la API de Servidor/, en Vercel, con MongoDB Atlas detrás).
    ///
    /// El juego sigue guardando en archivos como siempre; con sesión iniciada, esos archivos van a una carpeta propia de la
    /// cuenta (cuentas/&lt;id&gt;) y cada guardado se sube a la nube, agrupado (como mucho uno cada <see cref="Intervalo"/> s por
    /// civilización, y al volver al menú o al salir). Al entrar se descargan las partidas de la cuenta; si la copia de este
    /// equipo es más reciente (jugada sin conexión), se sube esa. Cada cuenta puede tener una partida de cada civilización.
    ///
    /// La dirección del servidor: «-servidor URL», o un servidor.txt junto al .exe, o Resources/Datos/servidor.txt.
    /// Sin cuenta (o con «-autoprueba», «-datos» o «-sinconexion») se juega como antes, solo en este equipo.
    /// </summary>
    public class Nube : MonoBehaviour
    {
        public static Nube I { get; private set; }
        public static string Url { get; private set; }
        public static string Usuario { get; private set; }
        public static string UsuarioId { get; private set; }
        static string token;

        /// <summary>Hay sesión: las partidas se guardan en la nube.</summary>
        public static bool Activa => !string.IsNullOrEmpty(token);
        /// <summary>El jugador ha elegido jugar sin cuenta (o es una prueba automática).</summary>
        public static bool SinCuenta { get; private set; }
        /// <summary>Descargando las partidas de la cuenta: hasta que acabe no se puede abrir ninguna.</summary>
        public static bool Sincronizando { get; private set; }
        /// <summary>Una petición de cuenta en curso (entrar o registrarse).</summary>
        public static bool Ocupado { get; private set; }
        /// <summary>El menú pide entrar o registrarse.</summary>
        public static bool PideCuenta => !Activa && !SinCuenta;
        /// <summary>Una línea para el menú: cómo va la sincronización.</summary>
        public static string Estado { get; private set; } = "";
        public static bool EstadoError { get; private set; }
        /// <summary>Guardados o borrados aún sin subir (para la prueba «-pruebanube»).</summary>
        public static int Pendientes => I == null ? 0 : I.cola.Count + (I.enviando ? 1 : 0);

        const float Intervalo = 30f;
        const string ClaveToken = "SoE_Nube_Token", ClaveUsuario = "SoE_Nube_Usuario", ClaveId = "SoE_Nube_Id";

        struct Operacion { public bool borrar; public string civ, json; }
        readonly List<Operacion> cola = new List<Operacion>();
        bool enviando, saliendo, puedeSalir;
        float siguienteEnvio, esperaFallo;

        // ───────────────────────── arranque ─────────────────────────

        void Awake()
        {
            I = this;
            Url = LeerUrl();
            var args = Environment.GetCommandLineArgs();
            if (Array.IndexOf(args, "-autoprueba") >= 0 || Array.IndexOf(args, "-sinconexion") >= 0 || Partida.Carpeta != null)
            {
                SinCuenta = true;
                return;
            }
            Application.wantsToQuit += AntesDeSalir;
            token = PlayerPrefs.GetString(ClaveToken, "");
            if (Activa)
            {
                Usuario = PlayerPrefs.GetString(ClaveUsuario, "");
                UsuarioId = PlayerPrefs.GetString(ClaveId, "");
                Abrir();
            }
        }

        static string LeerUrl()
        {
            string u = Juego.Argumento("-servidor");
            try
            {
                var junto = Path.Combine(Path.GetDirectoryName(Application.dataPath) ?? "", "servidor.txt");
                if (string.IsNullOrEmpty(u) && File.Exists(junto)) u = File.ReadAllText(junto);
            }
            catch { }
            if (string.IsNullOrEmpty(u)) u = Resources.Load<TextAsset>("Datos/servidor")?.text;
            return (u ?? "").Trim().TrimEnd('/');
        }

        /// <summary>La carpeta de las partidas de la cuenta, y la descarga desde la nube.</summary>
        void Abrir()
        {
            var dir = Path.Combine(Application.persistentDataPath, "cuentas", UsuarioId);
            Directory.CreateDirectory(dir);
            Partida.Carpeta = dir;
            StartCoroutine(Sincronizar());
        }

        // ───────────────────────── cuenta ─────────────────────────

        [Serializable] class PeticionCuenta { public string usuario, correo, clave; }
        [Serializable] class RespuestaCuenta { public string token; public DatosUsuario usuario; public string error; }
        [Serializable] class DatosUsuario { public string id, usuario, correo; }
        [Serializable] class RespuestaError { public string error; }

        /// <summary>Entra (correo == null) o crea la cuenta. «hecho» recibe null si fue bien o el mensaje de error.</summary>
        public void Cuenta(string usuario, string correo, string clave, Action<string> hecho)
        {
            if (Ocupado) return;
            StartCoroutine(PedirCuenta(usuario, correo, clave, hecho));
        }

        IEnumerator PedirCuenta(string usuario, string correo, string clave, Action<string> hecho)
        {
            if (string.IsNullOrEmpty(Url)) { hecho("El juego no sabe la dirección del servidor (falta servidor.txt)."); yield break; }
            Ocupado = true;
            bool registro = correo != null;
            var cuerpo = JsonUtility.ToJson(new PeticionCuenta { usuario = usuario, correo = correo, clave = clave });
            using (var r = Peticion(registro ? "registro" : "entrar", "POST", cuerpo, false))
            {
                yield return r.SendWebRequest();
                Ocupado = false;
                if (r.result != UnityWebRequest.Result.Success)
                {
                    hecho(MensajeError(r));
                    yield break;
                }
                var resp = JsonUtility.FromJson<RespuestaCuenta>(r.downloadHandler.text);
                token = resp.token;
                Usuario = resp.usuario.usuario;
                UsuarioId = resp.usuario.id;
                PlayerPrefs.SetString(ClaveToken, token);
                PlayerPrefs.SetString(ClaveUsuario, Usuario);
                PlayerPrefs.SetString(ClaveId, UsuarioId);
                PlayerPrefs.Save();
                SinCuenta = false;
                hecho(null);
                Abrir();
            }
        }

        /// <summary>Jugar sin cuenta: las partidas de siempre, solo en este equipo.</summary>
        public void JugarSinCuenta()
        {
            SinCuenta = true;
            Partida.Carpeta = null;
            Estado = "Sin cuenta: las partidas se guardan solo en este equipo.";
            EstadoError = false;
        }

        /// <summary>Volver a la pantalla de la cuenta (desde «sin cuenta», o cerrando la sesión).</summary>
        public void CerrarSesion()
        {
            if (Activa && cola.Count > 0) StartCoroutine(Vaciar());   // lo pendiente se sube antes con el token de ahora
            else Olvidar();
        }

        IEnumerator Vaciar()
        {
            float hasta = Time.unscaledTime + 8f;
            siguienteEnvio = 0; esperaFallo = 0;
            while ((cola.Count > 0 || enviando) && Time.unscaledTime < hasta) yield return null;
            Olvidar();
        }

        void Olvidar()
        {
            token = null; Usuario = null; UsuarioId = null;
            cola.Clear();
            PlayerPrefs.DeleteKey(ClaveToken);
            PlayerPrefs.DeleteKey(ClaveUsuario);
            PlayerPrefs.DeleteKey(ClaveId);
            PlayerPrefs.Save();
            SinCuenta = false;
            Partida.Carpeta = null;
            Estado = "";
        }

        // ───────────────────────── partidas ─────────────────────────

        [Serializable] class ListaPartidas { public PartidaRemota[] partidas; }
        [Serializable] class PartidaRemota { public string civ, datosTexto; public double ultimaHora; }
        [Serializable] class Cabecera { public string civ; public double ultimaHora; }

        IEnumerator Sincronizar()
        {
            Sincronizando = true;
            Fijar("Descargando tus dominios…", false);
            using (var r = Peticion("partidas?completas=1&texto=1", "GET", null, true))
            {
                yield return r.SendWebRequest();
                if (r.result != UnityWebRequest.Result.Success)
                {
                    Sincronizando = false;
                    if (r.responseCode == 401) { Olvidar(); Fijar("La sesión ha caducado: vuelve a entrar.", true); yield break; }
                    Fijar("Sin conexión con la nube: juegas con la copia de este equipo. " + MensajeError(r), true);
                    yield break;
                }
                var remotas = JsonUtility.FromJson<ListaPartidas>(r.downloadHandler.text)?.partidas ?? new PartidaRemota[0];
                var vistas = new HashSet<string>();
                int bajadas = 0, subidas = 0;
                foreach (var p in remotas)
                {
                    if (string.IsNullOrEmpty(p.civ) || string.IsNullOrEmpty(p.datosTexto)) continue;
                    vistas.Add(p.civ);
                    var local = LeerCabecera(Partida.Ruta(p.civ));
                    if (local != null && local.ultimaHora > p.ultimaHora + 1)
                    {
                        Subir(p.civ, File.ReadAllText(Partida.Ruta(p.civ)));
                        subidas++;
                    }
                    else
                    {
                        File.WriteAllText(Partida.Ruta(p.civ), p.datosTexto);
                        bajadas++;
                    }
                }
                // las de este equipo que la nube no tiene (jugadas sin conexión con la sesión abierta)
                foreach (var f in Directory.GetFiles(Partida.Carpeta, "partida_*.json"))
                {
                    var cab = LeerCabecera(f);
                    if (cab == null || string.IsNullOrEmpty(cab.civ) || vistas.Contains(cab.civ)) continue;
                    Subir(cab.civ, File.ReadAllText(f));
                    subidas++;
                }
                Sincronizando = false;
                Fijar(remotas.Length == 0 && subidas == 0 ? "Cuenta lista: funda tu primer dominio."
                      : "Dominios al día en la nube" + (subidas > 0 ? " (" + subidas + " subidos desde este equipo)." : "."), false);
            }
        }

        static Cabecera LeerCabecera(string ruta)
        {
            try { return File.Exists(ruta) ? JsonUtility.FromJson<Cabecera>(File.ReadAllText(ruta)) : null; }
            catch { return null; }
        }

        /// <summary>Partida.Guardar acaba de escribir esta partida: a la cola de subida (se queda solo la última).</summary>
        public static void Guardada(string civ, string json)
        {
            if (I == null || !Activa || Sincronizando) return;
            I.Subir(civ, json);
        }

        /// <summary>La partida se ha borrado («Empezar de nuevo»): también en la nube.</summary>
        public static void Borrada(string civ)
        {
            if (I == null || !Activa) return;
            I.cola.RemoveAll(o => o.civ == civ);
            I.cola.Add(new Operacion { borrar = true, civ = civ });
        }

        /// <summary>Sube ya lo pendiente (al volver al menú).</summary>
        public static void Ya()
        {
            if (I != null) I.siguienteEnvio = 0;
        }

        void Subir(string civ, string json)
        {
            int i = cola.FindIndex(o => o.civ == civ && !o.borrar);
            var op = new Operacion { civ = civ, json = json };
            if (i >= 0) cola[i] = op; else cola.Add(op);
        }

        void Update()
        {
            if (enviando || cola.Count == 0 || !Activa || Time.unscaledTime < esperaFallo) return;
            // los borrados van enseguida; los guardados, agrupados
            if (!cola[0].borrar && Time.unscaledTime < siguienteEnvio && !saliendo) return;
            StartCoroutine(Enviar(cola[0]));
        }

        IEnumerator Enviar(Operacion op)
        {
            enviando = true;
            using (var r = op.borrar ? Peticion("partidas/" + op.civ, "DELETE", null, true)
                                     : Peticion("partidas/" + op.civ, "PUT", op.json, true))
            {
                yield return r.SendWebRequest();
                enviando = false;
                if (r.result == UnityWebRequest.Result.Success)
                {
                    // si mientras tanto llegó un guardado más nuevo de la misma civilización, ese se queda en la cola
                    int i = cola.FindIndex(o => o.civ == op.civ && o.borrar == op.borrar && ReferenceEquals(o.json, op.json));
                    if (i >= 0) cola.RemoveAt(i);
                    if (!op.borrar) siguienteEnvio = Time.unscaledTime + Intervalo;
                    Fijar("Guardado en la nube · " + DateTime.Now.ToString("HH:mm"), false);
                }
                else if (r.responseCode == 401)
                {
                    Olvidar();
                    Fijar("La sesión ha caducado: tu progreso sigue en este equipo; vuelve a entrar para subirlo.", true);
                }
                else if (r.responseCode == 400 || r.responseCode == 404 || r.responseCode == 413)
                {
                    cola.Remove(op);    // la nube no la acepta: reintentar no sirve
                    Fijar("La nube rechazó un guardado: " + MensajeError(r), true);
                }
                else
                {
                    esperaFallo = Time.unscaledTime + 15f;
                    Fijar("Sin conexión con la nube: se reintentará. Tu progreso sigue guardado en este equipo.", true);
                }
            }
        }

        /// <summary>Al cerrar el juego, se espera (unos segundos como mucho) a que suba lo pendiente.</summary>
        bool AntesDeSalir()
        {
            if (puedeSalir || !Activa) return true;
            var j = Juego.Instancia;
            if (j != null && j.Partida != null && j.Modo != Modo.Batalla) j.Partida.Guardar();
            if (cola.Count == 0 && !enviando) return true;
            if (!saliendo) StartCoroutine(SalirCuandoSuba());
            return false;
        }

        IEnumerator SalirCuandoSuba()
        {
            saliendo = true;
            esperaFallo = 0;
            Fijar("Guardando en la nube antes de salir…", false);
            float hasta = Time.unscaledTime + 6f;
            while ((cola.Count > 0 || enviando) && Time.unscaledTime < hasta) yield return null;
            puedeSalir = true;
            Application.Quit();
        }

        // ───────────────────────── red ─────────────────────────

        UnityWebRequest Peticion(string ruta, string metodo, string cuerpo, bool conToken)
        {
            var r = new UnityWebRequest(Url + "/api/" + ruta, metodo) { downloadHandler = new DownloadHandlerBuffer(), timeout = 20 };
            if (cuerpo != null)
            {
                r.uploadHandler = new UploadHandlerRaw(Encoding.UTF8.GetBytes(cuerpo));
                r.SetRequestHeader("Content-Type", "application/json");
            }
            if (conToken && Activa) r.SetRequestHeader("Authorization", "Bearer " + token);
            return r;
        }

        static string MensajeError(UnityWebRequest r)
        {
            try
            {
                var e = JsonUtility.FromJson<RespuestaError>(r.downloadHandler?.text ?? "");
                if (!string.IsNullOrEmpty(e?.error)) return e.error;
            }
            catch { }
            if (r.result == UnityWebRequest.Result.ConnectionError) return "No hay conexión con el servidor.";
            return "Error " + r.responseCode + ".";
        }

        static void Fijar(string texto, bool error) { Estado = texto; EstadoError = error; }
    }
}
