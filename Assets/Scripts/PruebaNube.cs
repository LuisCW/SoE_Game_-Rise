using System.Collections;
using System.IO;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Prueba de la cuenta y la nube con el juego de verdad: «-pruebanube [-servidor URL]». Crea una cuenta al azar, funda dos
    /// civilizaciones (Imperio y Zahar), espera a que se suban, cierra la sesión, borra la copia local, vuelve a entrar y
    /// comprueba que las dos partidas bajan de la nube. Escribe «[SoE-Nube] OK/FALLO …» en el log y cierra el juego.
    /// </summary>
    public class PruebaNube : MonoBehaviour
    {
        int fallos;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Arrancar()
        {
            if (System.Array.IndexOf(System.Environment.GetCommandLineArgs(), "-pruebanube") < 0) return;
            new GameObject("PruebaNube").AddComponent<PruebaNube>();
        }

        void Comprobar(bool c, string que) { Debug.Log("[SoE-Nube] " + (c ? "OK     " : "FALLO  ") + que); if (!c) fallos++; }

        IEnumerator Esperar(System.Func<bool> hasta, float max)
        {
            float t = Time.unscaledTime + max;
            while (!hasta() && Time.unscaledTime < t) yield return null;
        }

        IEnumerator Start()
        {
            yield return null;
            var j = Juego.Instancia;
            Debug.Log("[SoE-Nube] servidor " + Nube.Url);
            if (Nube.Activa) { Nube.I.CerrarSesion(); yield return Esperar(() => !Nube.Activa, 10); }
            Comprobar(Nube.PideCuenta, "sin sesión, el menú pide la cuenta");

            string u = "beta_" + Random.Range(100000, 999999), clave = "prueba123";
            string error = "pendiente";
            Nube.I.Cuenta(u, u + "@prueba.soe", clave, e => error = e);
            yield return Esperar(() => error != "pendiente", 40);
            Comprobar(error == null && Nube.Activa, "registro de " + u + (error != null ? ": " + error : ""));
            yield return Esperar(() => !Nube.Sincronizando, 40);
            Comprobar(Partida.Carpeta != null && Partida.Carpeta.Contains("cuentas"), "carpeta de la cuenta " + Partida.Carpeta);

            foreach (var civ in new[] { "imperio", "zahar" })
            {
                j.Fundar(civ);
                yield return new WaitForSecondsRealtime(1.5f);
                Comprobar(j.Partida != null && j.Partida.senor == u, civ + ": fundada a nombre de " + j.Partida?.senor);
                j.VolverAlMenu();
                yield return Esperar(() => Nube.Pendientes == 0, 60);
                Comprobar(Nube.Pendientes == 0 && !Nube.EstadoError, civ + ": subida (" + Nube.Estado + ")");
            }

            string carpeta = Partida.Carpeta;
            Nube.I.CerrarSesion();
            yield return Esperar(() => !Nube.Activa, 15);
            Comprobar(!Nube.Activa && Partida.Carpeta == null, "sesión cerrada");
            foreach (var f in Directory.GetFiles(carpeta, "partida_*.json")) File.Delete(f);

            error = "pendiente";
            Nube.I.Cuenta(u.ToUpperInvariant(), null, clave, e => error = e);
            yield return Esperar(() => error != "pendiente", 40);
            Comprobar(error == null, "entrar otra vez (con mayúsculas)" + (error != null ? ": " + error : ""));
            yield return Esperar(() => !Nube.Sincronizando, 40);
            Comprobar(Partida.Existe("imperio") && Partida.Existe("zahar"), "las dos partidas bajan de la nube");
            j.Continuar("zahar");
            yield return new WaitForSecondsRealtime(1f);
            Comprobar(j.Partida != null && j.Partida.civ == "zahar" && j.Partida.senor == u, "se abre la de Zahar descargada");
            j.VolverAlMenu();
            yield return Esperar(() => Nube.Pendientes == 0, 60);

            Debug.Log("[SoE-Nube] " + (fallos == 0 ? "TODO BIEN" : fallos + " FALLOS") + " (usuario " + u + ")");
            Nube.I.CerrarSesion();
            yield return Esperar(() => !Nube.Activa, 15);
            Application.Quit(fallos == 0 ? 0 : 1);
        }
    }
}
