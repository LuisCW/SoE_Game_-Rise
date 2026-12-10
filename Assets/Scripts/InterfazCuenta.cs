using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// La cuenta en el menú: entrar o crear una cuenta (las partidas se guardan en la nube, ver <see cref="Nube"/>) o jugar
    /// sin cuenta; y, ya dentro, una placa con el usuario, cómo va el guardado y el botón para cerrar la sesión.
    /// </summary>
    public partial class Interfaz
    {
        bool cuentaRegistro;
        string cuentaUsuario = "", cuentaCorreo = "", cuentaClave = "", cuentaClave2 = "", cuentaMensaje = "";
        bool cuentaMensajeError;
        GUIStyle sCampoCuenta;

        static readonly string[] CamposEntrar = { "cuentaUsuario", "cuentaClave" };
        static readonly string[] CamposRegistro = { "cuentaUsuario", "cuentaCorreo", "cuentaClave", "cuentaClave2" };

        void EstiloCampoCuenta()
        {
            if (sCampoCuenta != null) return;
            sCampoCuenta = new GUIStyle(sPildora) { fontSize = 19, alignment = TextAnchor.MiddleLeft, wordWrap = false, clipping = TextClipping.Clip, richText = false, padding = new RectOffset(16, 16, 0, 0) };
            sCampoCuenta.font = Visual.Fuente;
            sCampoCuenta.normal.textColor = Crema;
            sCampoCuenta.focused.background = sTarjetaSel.normal.background;
            sCampoCuenta.focused.textColor = Color.white;
            sCampoCuenta.hover.background = sPildora.normal.background;
            sCampoCuenta.hover.textColor = Color.white;
        }

        /// <summary>El panel de entrar o registrarse (o, mientras se descargan las partidas, el aviso).</summary>
        void PanelCuenta()
        {
            EstiloCampoCuenta();
            var nube = Nube.I;
            float pw = 540, ph = Nube.Sincronizando ? 200 : cuentaRegistro ? 560 : 440;
            var r = new Rect(W * 0.5f - pw / 2, 160, pw, ph);
            Caja(r);
            float x = r.x + 40, w = pw - 80, y = r.y + 26;

            if (Nube.Sincronizando)
            {
                Sombreado(new Rect(r.x, y + 10, pw, 40), "Hola, " + Nube.Usuario, new GUIStyle(sTitulo) { fontSize = 24, alignment = TextAnchor.MiddleCenter, normal = { textColor = Dorado } });
                string puntos = new string('.', 1 + (int)(Time.unscaledTime * 2) % 3);
                GUI.Label(new Rect(r.x, y + 70, pw, 30), "Descargando tus dominios de la nube" + puntos, new GUIStyle(sTextoC) { fontSize = 17 });
                return;
            }

            // las pestañas
            float tw = w / 2 - 4;
            if (Boton(new Rect(x, y, tw, 44), "Entrar", true, cuentaRegistro ? sBoton : sBotonSel)) CambiarPestanaCuenta(false);
            if (Boton(new Rect(x + tw + 8, y, tw, 44), "Crear cuenta", true, cuentaRegistro ? sBotonSel : sBoton)) CambiarPestanaCuenta(true);
            y += 62;

            var campos = cuentaRegistro ? CamposRegistro : CamposEntrar;
            TeclasCuenta(campos);
            var sEtiqueta = new GUIStyle(sOro) { fontSize = 14, padding = new RectOffset(4, 0, 0, 0) };
            GUI.Label(new Rect(x, y, w, 20), cuentaRegistro ? "Nombre de usuario" : "Usuario o correo", sEtiqueta);
            cuentaUsuario = Campo(new Rect(x, y + 22, w, 46), "cuentaUsuario", cuentaUsuario, cuentaRegistro ? 24 : 190, false);
            y += 80;
            if (cuentaRegistro)
            {
                GUI.Label(new Rect(x, y, w, 20), "Correo", sEtiqueta);
                cuentaCorreo = Campo(new Rect(x, y + 22, w, 46), "cuentaCorreo", cuentaCorreo, 190, false);
                y += 80;
            }
            GUI.Label(new Rect(x, y, w, 20), "Contraseña" + (cuentaRegistro ? " (6 caracteres o más)" : ""), sEtiqueta);
            cuentaClave = Campo(new Rect(x, y + 22, w, 46), "cuentaClave", cuentaClave, 128, true);
            y += 80;
            if (cuentaRegistro)
            {
                GUI.Label(new Rect(x, y, w, 20), "Repite la contraseña", sEtiqueta);
                cuentaClave2 = Campo(new Rect(x, y + 22, w, 46), "cuentaClave2", cuentaClave2, 128, true);
                y += 80;
            }

            y += 6;
            string texto = Nube.Ocupado ? "Un momento…" : cuentaRegistro ? "Crear cuenta" : "Entrar";
            if (Boton(new Rect(x, y, w, 54), texto, !Nube.Ocupado, sBotonGrande)) EnviarCuenta();
            y += 62;
            string msg = !string.IsNullOrEmpty(cuentaMensaje) ? cuentaMensaje : Nube.EstadoError ? Nube.Estado : "";
            bool err = !string.IsNullOrEmpty(cuentaMensaje) ? cuentaMensajeError : Nube.EstadoError;
            if (!string.IsNullOrEmpty(msg))
                GUI.Label(new Rect(x - 20, y, w + 40, 40), msg, new GUIStyle(sTextoC) { fontSize = 15, normal = { textColor = err ? new Color(1f, 0.55f, 0.45f) : new Color(0.6f, 0.95f, 0.55f) } });

            // fuera del panel: jugar sin cuenta
            var rs = new Rect(W * 0.5f - 170, r.yMax + 18, 340, 40);
            if (Boton(rs, "Jugar sin cuenta", true, new GUIStyle(sBoton) { fontSize = 15 })) { nube?.JugarSinCuenta(); cuentaMensaje = ""; }
            GUI.Label(new Rect(W * 0.5f - 300, rs.yMax + 4, 600, 22), "Sin cuenta, el progreso se guarda solo en este equipo.", new GUIStyle(sPeq) { alignment = TextAnchor.MiddleCenter });
        }

        string Campo(Rect r, string nombre, string valor, int max, bool clave)
        {
            Registrar(r);
            GUI.SetNextControlName(nombre);
            return clave ? GUI.PasswordField(r, valor, '•', max, sCampoCuenta) : GUI.TextField(r, valor, max, sCampoCuenta);
        }

        /// <summary>Tab pasa al campo siguiente y Enter envía.</summary>
        void TeclasCuenta(string[] campos)
        {
            var ev = Event.current;
            if (ev.type != EventType.KeyDown) return;
            string foco = GUI.GetNameOfFocusedControl();
            if (ev.keyCode == KeyCode.Tab || ev.character == '\t')
            {
                int i = System.Array.IndexOf(campos, foco);
                int n = ev.shift ? (i <= 0 ? campos.Length - 1 : i - 1) : (i + 1) % campos.Length;
                GUI.FocusControl(campos[n]);
                ev.Use();
            }
            else if ((ev.keyCode == KeyCode.Return || ev.keyCode == KeyCode.KeypadEnter || ev.character == '\n') && System.Array.IndexOf(campos, foco) >= 0)
            {
                ev.Use();
                if (!Nube.Ocupado) EnviarCuenta();
            }
        }

        void CambiarPestanaCuenta(bool registro)
        {
            cuentaRegistro = registro;
            cuentaMensaje = "";
            cuentaClave = cuentaClave2 = "";
            GUI.FocusControl("cuentaUsuario");
        }

        void EnviarCuenta()
        {
            var nube = Nube.I;
            if (nube == null) return;
            string u = cuentaUsuario.Trim(), c = cuentaCorreo.Trim();
            if (u.Length == 0 || cuentaClave.Length == 0) { MensajeCuenta("Escribe tu usuario y tu contraseña.", true); return; }
            if (cuentaRegistro)
            {
                if (u.Length < 3) { MensajeCuenta("El nombre de usuario debe tener al menos 3 caracteres.", true); return; }
                if (!c.Contains("@") || !c.Contains(".")) { MensajeCuenta("Escribe un correo válido.", true); return; }
                if (cuentaClave.Length < 6) { MensajeCuenta("La contraseña debe tener al menos 6 caracteres.", true); return; }
                if (cuentaClave != cuentaClave2) { MensajeCuenta("Las contraseñas no coinciden.", true); return; }
            }
            MensajeCuenta("", false);
            GUI.FocusControl(null);
            nube.Cuenta(u, cuentaRegistro ? c : null, cuentaClave, error =>
            {
                if (error != null) { MensajeCuenta(error, true); return; }
                cuentaClave = cuentaClave2 = "";
                j.Avisar(cuentaRegistro ? "Cuenta creada. ¡Bienvenido, " + Nube.Usuario + "!" : "Hola de nuevo, " + Nube.Usuario + ".");
            });
        }

        void MensajeCuenta(string texto, bool error) { cuentaMensaje = texto; cuentaMensajeError = error; }

        /// <summary>Arriba a la izquierda del menú: quién eres, cómo va el guardado, y cerrar la sesión (o entrar).</summary>
        void PlacaCuenta()
        {
            var r = new Rect(14, 14, 330, 74);
            Caja(r, sPildora);
            var ico = Iconos.Get(Nube.Activa ? "corona" : "castillo");
            if (ico != null) Icono(new Rect(r.x + 8, r.y + 10, 40, 40), ico);
            float tx = r.x + 56;
            string quien = Nube.Activa ? Nube.Usuario : "Sin cuenta";
            Contorno(new Rect(tx, r.y + 6, 160, 28), quien, new GUIStyle(sTitulo) { fontSize = 17, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = Dorado } }, Oscuro, 1.2f);
            string estado = Nube.Activa ? (string.IsNullOrEmpty(Nube.Estado) ? "Progreso guardado en la nube" : Nube.Estado) : "Progreso solo en este equipo";
            GUI.Label(new Rect(tx, r.y + 34, r.width - 64, 36), estado,
                      new GUIStyle(sPeq) { fontSize = 12, wordWrap = true, normal = { textColor = Nube.EstadoError ? new Color(1f, 0.6f, 0.5f) : new Color(0.85f, 0.8f, 0.7f) } });
            if (Boton(new Rect(r.xMax - 118, r.y + 6, 110, 30), Nube.Activa ? "Cerrar sesión" : "Iniciar sesión", true, new GUIStyle(sBoton) { fontSize = 12 }))
            {
                civFicha = null;
                cuentaMensaje = "";
                Nube.I?.CerrarSesion();
            }
        }
    }
}
