using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// El menú de las civilizaciones: tarjetas sencillas (imagen, nombre, ciudad, lema y una frase) y, al pulsar una, su
    /// ficha a pantalla completa con sub-tarjetas a la izquierda (Historia, Casas o Clanes, Lugares, Ejército, Gobierno)
    /// y a la derecha el texto y las tarjetas de cada casa, clan o lugar. Las imágenes salen de la carpeta
    /// «Ilustraciones» (junto al .exe o en Resources): si falta una, se ve el hueco con el nombre del archivo que espera.
    /// </summary>
    public partial class Interfaz
    {
        string civFicha, seccionCiv;
        float civFichaDesde, seccionDesde;
        Vector2 scrollCiv;
        readonly Dictionary<string, Texture2D> ilustraciones = new Dictionary<string, Texture2D>();

        /// <summary>Para la prueba automática: abre la ficha de una civilización en una sección.</summary>
        public void AbrirFichaCivPrueba(string civ, string seccion) { civFicha = civ; seccionCiv = seccion; civFichaDesde = seccionDesde = Time.unscaledTime; scrollCiv = Vector2.zero; }
        public void CerrarFichaCiv() => civFicha = null;

        /// <summary>
        /// Una ilustración por nombre («imperio_historia», «avalorn_redoak»…): primero en la carpeta «Ilustraciones» junto al
        /// ejecutable (.png o .jpg, sin recompilar), después en Resources/Ilustraciones.
        /// </summary>
        public Texture2D Ilustracion(string nombre)
        {
            if (string.IsNullOrEmpty(nombre)) return null;
            if (ilustraciones.TryGetValue(nombre, out var t)) return t;
            t = null;
            try
            {
                foreach (var ext in new[] { ".png", ".jpg", ".jpeg" })
                {
                    string ruta = Path.Combine(Application.dataPath, "..", "Ilustraciones", nombre + ext);
                    if (!File.Exists(ruta)) continue;
                    t = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                    if (t.LoadImage(File.ReadAllBytes(ruta))) break;
                    t = null;
                }
            }
            catch { t = null; }
            if (t == null) t = Resources.Load<Texture2D>("Ilustraciones/" + nombre);
            ilustraciones[nombre] = t;
            return t;
        }

        /// <summary>Una imagen en su marco, recortada a la proporción del hueco; si falta, el hueco con el archivo que se espera.</summary>
        void HuecoImagen(Rect r, string nombre, Color tinte, Texture2D icono, float radio = 10, bool mostrarNombre = true)
        {
            var tex = Ilustracion(nombre);
            if (tex != null)
            {
                if (Event.current.type == EventType.Repaint)
                    GUI.DrawTexture(r, Encuadre(tex, r.width / Mathf.Max(1, r.height)), ScaleMode.StretchToFill, true, 0, GUI.color, 0, radio);
                return;
            }
            Redondo(r, new Color(0.07f, 0.05f, 0.04f, 0.9f), radio);
            Redondo(new Rect(r.x + 3, r.y + 3, r.width - 6, r.height - 6), new Color(tinte.r, tinte.g, tinte.b, 0.08f), radio - 2);
            // un marco de puntos, como un hueco que espera su imagen
            if (Event.current.type == EventType.Repaint)
            {
                var c = new Color(tinte.r, tinte.g, tinte.b, 0.35f);
                for (float x = r.x + 10; x < r.xMax - 10; x += 14) { Rellenar(new Rect(x, r.y + 6, 7, 2), c); Rellenar(new Rect(x, r.yMax - 8, 7, 2), c); }
                for (float y = r.y + 10; y < r.yMax - 10; y += 14) { Rellenar(new Rect(r.x + 6, y, 2, 7), c); Rellenar(new Rect(r.xMax - 8, y, 2, 7), c); }
            }
            float ti = Mathf.Min(r.height * 0.42f, 64);
            var antC = GUI.color;
            GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * 0.45f);
            Icono(new Rect(r.center.x - ti / 2, r.center.y - ti / 2 - (mostrarNombre && r.height > 80 ? 12 : 0), ti, ti), icono ?? Ic("pluma"));
            GUI.color = antC;
            if (mostrarNombre && r.height > 80)
                GUI.Label(new Rect(r.x + 8, r.center.y + ti / 2 - 6, r.width - 16, 34),
                          "<size=12><color=#c8bca4>Imagen pendiente</color></size>\n<size=11><color=#8f846f>Ilustraciones/" + nombre + ".png</color></size>",
                          new GUIStyle(sTextoC) { wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(0, 0, 0, 0) });
        }

        // ───────────────────────── las tarjetas del menú ─────────────────────────

        void TarjetasCivilizaciones()
        {
            var civs = j.Cat.Civs;
            float sep = 16;
            float ancho = Mathf.Min(280, (W - 60) / civs.Count - sep);
            float alto = 520;
            float total = civs.Count * (ancho + sep) - sep;
            float x0 = (W - total) * 0.5f, y0 = 160;
            bool tapada = civFicha != null;
            for (int i = 0; i < civs.Count; i++)
            {
                var civ = civs[i];
                var cr = j.Cat.Cronica(civ.id);
                var r0 = new Rect(x0 + i * (ancho + sep), y0, ancho, alto);
                float k = Mathf.Clamp01((Time.unscaledTime - 0.1f - i * 0.07f) / 0.35f);
                bool encima = !tapada && r0.Contains(Event.current.mousePosition);
                var r = new Rect(r0.x, r0.y + (1 - Rebote(k)) * 40 - (encima ? 6 : 0), r0.width, r0.height);
                var antC = GUI.color;
                GUI.color = new Color(1, 1, 1, Mathf.Clamp01(k * 1.6f));
                if (encima) Halo(new Rect(r.x - 30, r.y - 30, r.width + 60, r.height + 60), new Color(1f, 0.8f, 0.4f, 0.22f));
                Caja(r, encima ? sTarjetaSel : sTarjeta);

                // la portada: la ilustración si la hay; si no, el palacio en 3D sobre el color de su estandarte
                var fr = new Rect(r.x + 10, r.y + 10, r.width - 20, 230);
                var portada = Ilustracion(civ.id + "_portada");
                if (portada != null) HuecoImagen(fr, civ.id + "_portada", civ.Acento, null, 10);
                else
                {
                    FondoFoto(fr, Color.Lerp(civ.Estandarte, civ.Acento, 0.5f), false, 10);
                    var foto = Miniaturas.I?.Edificio(civ, j.Cat.Tipo(civ, "centro"), 5);
                    float v = encima ? Mathf.Sin(Time.unscaledTime * 4) * 3 : 0;
                    Icono(new Rect(fr.x + 6, fr.y + 6 + v, fr.width - 12, fr.height - 14), foto);
                }
                // el nombre en una cinta
                var cint = new Rect(r.x - 10, fr.yMax - 22, r.width + 20, 50);
                Dibujar(sCinta, cint, Color.Lerp(civ.Estandarte, Color.white, 0.25f));
                var sNom = new GUIStyle(sEtiquetaBoton) { fontSize = 22 };
                while (sNom.fontSize > 14 && sNom.CalcSize(new GUIContent(civ.nombre)).x > cint.width - 70) sNom.fontSize--;
                Sombreado(new Rect(cint.x, cint.y, cint.width, cint.height - 4), civ.nombre, sNom, 1.8f);

                float y = cint.yMax + 2;
                var sCiudad = new GUIStyle(sOro) { fontSize = 17, alignment = TextAnchor.MiddleCenter, wordWrap = false };
                while (sCiudad.fontSize > 11 && sCiudad.CalcSize(new GUIContent(civ.ciudad)).x > r.width - 16) sCiudad.fontSize--;
                GUI.Label(new Rect(r.x + 8, y, r.width - 16, 24), "<b>" + civ.ciudad + "</b>", sCiudad);
                GUI.Label(new Rect(r.x + 8, y + 22, r.width - 16, 20), "<i>" + civ.titulo + "</i>", new GUIStyle(sPeq) { alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });
                Rellenar(new Rect(r.center.x - 50, y + 46, 100, 1), new Color(Dorado.r, Dorado.g, Dorado.b, 0.5f));
                string resumen = cr != null ? cr.resumen : civ.descripcion;
                GUI.Label(new Rect(r.x + 14, y + 52, r.width - 28, 66), resumen, new GUIStyle(sPeq) { fontSize = 13, alignment = TextAnchor.UpperCenter });
                GUI.Label(new Rect(r.x + 8, y + 118, r.width - 16, 22), "<i>«" + civ.lema + "»</i>", new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = new Color(0.85f, 0.78f, 0.62f) } });

                // los botones: conocer la civilización y fundar o continuar
                bool existe = Partida.Existe(civ.id);
                var rb = new Rect(r.x + 12, r.yMax - 58, r.width - 24, 46);
                if (!tapada)
                {
                    if (Boton(new Rect(rb.x, rb.y - 42, rb.width, 36), "Conocer", true, new GUIStyle(sBoton) { fontSize = 15 }, Ic("libro"))) AbrirFichaCiv(civ.id);
                    if (existe ? Boton(rb, "Continuar", true, sBotonVerde) : Boton(rb, "Fundar", true, sBotonGrande))
                    {
                        if (existe) j.Continuar(civ.id); else j.Fundar(civ.id);
                    }
                    // el resto de la tarjeta abre la ficha
                    if (GUI.Button(new Rect(r0.x, r0.y, r0.width, r0.height - 110), GUIContent.none, GUIStyle.none)) AbrirFichaCiv(civ.id);
                }
                else
                {
                    Dibujar(sBoton, new Rect(rb.x, rb.y - 42, rb.width, 36));
                    Dibujar(existe ? sBotonVerde : sBotonGrande, rb);
                }
                if (existe) Insignia(new Vector2(r.xMax - 14, r.y + 14), "★", new Color(0.25f, 0.6f, 0.2f), false);
                GUI.color = antC;
            }
        }

        void AbrirFichaCiv(string civ)
        {
            civFicha = civ;
            seccionCiv = "historia";
            civFichaDesde = seccionDesde = Time.unscaledTime;
            scrollCiv = Vector2.zero;
            civConfirmar = null;
        }

        // ───────────────────────── la ficha de la civilización ─────────────────────────

        struct Pestana { public string id, titulo, sub; public Texture2D icono; }

        List<Pestana> PestanasCiv(Civilizacion civ, CronicaCiv cr)
        {
            var l = new List<Pestana>();
            if (cr?.secciones != null)
                foreach (var s in cr.secciones)
                    l.Add(new Pestana { id = s.id, titulo = s.titulo, icono = Ic(s.icono ?? "pergamino"), sub = s.fichas != null && s.fichas.Length > 0 && s.id != "historia" ? s.fichas.Length + " tarjetas" : "Crónica" });
            l.Add(new Pestana { id = "ejercito", titulo = "Ejército y flota", icono = Ic("espadas"), sub = "Tropas, criaturas y héroes" });
            l.Add(new Pestana { id = "gobierno", titulo = "Gobierno y ventaja", icono = Ic("pergamino"), sub = civ.consejo });
            return l;
        }

        void FichaCivilizacion()
        {
            if (civFicha == null) return;
            var civ = j.Cat.Civ(civFicha);
            var cr = j.Cat.Cronica(civ.id);
            var ev = Event.current;
            if (ev.type == EventType.KeyDown && ev.keyCode == KeyCode.Escape) { civFicha = null; ev.Use(); return; }

            float k = Mathf.Clamp01((Time.unscaledTime - civFichaDesde) / 0.25f);
            Rellenar(new Rect(0, 0, W, H), new Color(0, 0, 0, 0.6f * k));
            var antM = GUI.matrix;
            float s = Mathf.Lerp(0.9f, 1f, Rebote(k));
            var piv = new Vector3(W * 0.5f, H * 0.5f, 0);
            GUI.matrix = antM * Matrix4x4.TRS(piv, Quaternion.identity, new Vector3(s, s, 1)) * Matrix4x4.TRS(-piv, Quaternion.identity, Vector3.one);

            float pw = Mathf.Min(1500, W - 60), ph = H - 70;
            var r = new Rect((W - pw) * 0.5f, 40, pw, ph);
            // un clic fuera la cierra
            if (ev.type == EventType.MouseDown && !r.Contains(ev.mousePosition)) { civFicha = null; ev.Use(); GUI.matrix = antM; return; }
            Caja(r);
            var rc = new Rect(r.center.x - 260, r.y - 24, 520, 58);
            Dibujar(sCinta, rc, Color.Lerp(civ.Estandarte, Color.white, 0.3f));
            Sombreado(new Rect(rc.x + 20, rc.y, rc.width - 40, rc.height - 4), civ.nombre, new GUIStyle(sEtiquetaBoton) { fontSize = 26 }, 2f);
            if (BotonRedondo(new Rect(r.xMax - 30, r.y - 16, 48, 48), null, null, Iconos.Get("cerrar"))) { civFicha = null; GUI.matrix = antM; return; }

            // ── columna izquierda: portada, lema, pestañas y el botón de fundar ──
            float lw = 300;
            var izq = new Rect(r.x + 18, r.y + 40, lw, r.height - 58);
            var portada = new Rect(izq.x, izq.y, lw, 170);
            if (Ilustracion(civ.id + "_portada") != null) HuecoImagen(portada, civ.id + "_portada", civ.Acento, null);
            else
            {
                FondoFoto(portada, Color.Lerp(civ.Estandarte, civ.Acento, 0.5f), false);
                Icono(new Rect(portada.x + 10, portada.y + 4, portada.width - 20, portada.height - 8), Miniaturas.I?.Edificio(civ, j.Cat.Tipo(civ, "centro"), 5));
            }
            var sCab = new GUIStyle(sOro) { fontSize = 16, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip };
            string cab = "<b>" + civ.ciudad + "</b>";
            while (sCab.fontSize > 11 && sCab.CalcSize(new GUIContent(civ.ciudad)).x > lw - 8) sCab.fontSize--;
            GUI.Label(new Rect(izq.x, portada.yMax + 4, lw, 22), cab, sCab);
            GUI.Label(new Rect(izq.x, portada.yMax + 26, lw, 20), "<i>«" + civ.lema + "»</i>", new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });

            var pest = PestanasCiv(civ, cr);
            if (!pest.Any(p => p.id == seccionCiv)) seccionCiv = pest[0].id;
            float py = portada.yMax + 54, phh = 58;
            float hueco = izq.yMax - 120 - py;
            if (pest.Count * (phh + 6) > hueco) phh = Mathf.Max(40, hueco / pest.Count - 6);
            for (int i = 0; i < pest.Count; i++)
            {
                var p = pest[i];
                var pr = new Rect(izq.x, py + i * (phh + 6), lw, phh);
                bool sel = p.id == seccionCiv, enc = pr.Contains(ev.mousePosition);
                if (sel) Halo(new Rect(pr.x - 16, pr.y - 12, pr.width + 32, pr.height + 24), new Color(civ.Acento.r, civ.Acento.g, civ.Acento.b, 0.3f));
                Dibujar(sel ? sTarjetaSel : sTarjeta, new Rect(pr.x + (sel ? 8 : 0), pr.y, pr.width - (sel ? 8 : 0), pr.height), enc && !sel ? new Color(1.12f, 1.12f, 1.12f) : (Color?)null);
                float ic = pr.height - 16;
                Icono(new Rect(pr.x + (sel ? 18 : 10), pr.y + 8, ic, ic), p.icono);
                float tx = pr.x + (sel ? 26 : 18) + ic;
                Contorno(new Rect(tx, pr.y + 4, pr.xMax - tx - 8, 26), p.titulo, new GUIStyle(sTitulo) { fontSize = 16, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = sel ? Dorado : Crema } }, Oscuro, 1.1f);
                if (phh >= 50) GUI.Label(new Rect(tx, pr.y + 28, pr.xMax - tx - 8, 20), p.sub, new GUIStyle(sPeq) { fontSize = 12, wordWrap = false, clipping = TextClipping.Clip });
                if (GUI.Button(pr, GUIContent.none, GUIStyle.none) && !sel) { seccionCiv = p.id; seccionDesde = Time.unscaledTime; scrollCiv = Vector2.zero; }
            }

            bool existe = Partida.Existe(civ.id);
            var rb = new Rect(izq.x, izq.yMax - 56, lw, 54);
            if (existe)
            {
                if (Boton(new Rect(rb.x, rb.y, lw * 0.58f, rb.height), "Continuar", true, sBotonVerde)) { civFicha = null; j.Continuar(civ.id); }
                string t2 = civConfirmar == civ.id ? "¿Seguro? Se borra" : "Empezar de nuevo";
                if (Boton(new Rect(rb.x + lw * 0.58f + 6, rb.y + 8, lw * 0.42f - 6, rb.height - 12), t2, true, new GUIStyle(sBoton) { fontSize = 12 }))
                {
                    if (civConfirmar == civ.id) { civConfirmar = null; civFicha = null; Partida.Borrar(civ.id); j.Fundar(civ.id); }
                    else civConfirmar = civ.id;
                }
            }
            else
            {
                var sFun = new GUIStyle(sBotonGrande) { wordWrap = false };
                string tf = "Fundar " + civ.ciudad;
                while (sFun.fontSize > 12 && sFun.CalcSize(new GUIContent(tf)).x > lw - 24) sFun.fontSize--;
                if (sFun.CalcSize(new GUIContent(tf)).x > lw - 24) tf = "Fundar";
                if (Boton(rb, tf, true, sFun)) { civFicha = null; j.Fundar(civ.id); }
            }
            if (civFicha == null) { GUI.matrix = antM; return; }

            // ── a la derecha, la sección elegida ──
            var der = new Rect(izq.xMax + 22, r.y + 40, r.xMax - izq.xMax - 40, r.height - 58);
            Rellenar(new Rect(der.x - 12, der.y, 1, der.height), new Color(Dorado.r, Dorado.g, Dorado.b, 0.25f));
            float ka = Mathf.Clamp01((Time.unscaledTime - seccionDesde) / 0.22f);
            var antC = GUI.color;
            GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * ka);
            var sec = cr?.secciones?.FirstOrDefault(x => x.id == seccionCiv);
            if (sec != null) SeccionCiv(der, civ, sec);
            else if (seccionCiv == "ejercito") EjercitoCiv(der, civ);
            else GobiernoCiv(der, civ);
            GUI.color = antC;
            GUI.matrix = antM;
        }

        /// <summary>Una sección escrita: la ilustración ancha arriba, el texto y las tarjetas de sus casas, clanes o lugares.</summary>
        void SeccionCiv(Rect der, Civilizacion civ, SeccionCronica sec)
        {
            float ancho = der.width - 22;
            var sT = new GUIStyle(sTexto) { fontSize = 16, wordWrap = true };
            float hImg = Mathf.Round(Mathf.Min(260, ancho * 0.3f));
            float hTxt = string.IsNullOrEmpty(sec.texto) ? 0 : sT.CalcHeight(new GUIContent(sec.texto), ancho - 8) + 10;
            int n = sec.fichas?.Length ?? 0;
            float anchoMin = 270, altoF = 250;
            float hFichas = n > 0 ? 44 + AltoCeldas(ancho, n, anchoMin, altoF, 14) : 0;
            float total = hImg + 50 + hTxt + hFichas + 10;
            scrollCiv = GUI.BeginScrollView(der, scrollCiv, new Rect(0, 0, ancho, total));
            HuecoImagen(new Rect(0, 0, ancho, hImg), civ.id + "_" + sec.id, civ.Acento, Ic(sec.icono ?? "pergamino"), 12);
            Seccion(new Rect(0, hImg + 12, ancho, 32), Ic(sec.icono ?? "pergamino"), sec.titulo, Dorado);
            float y = hImg + 52;
            if (hTxt > 0) { GUI.Label(new Rect(4, y, ancho - 8, hTxt), sec.texto, sT); y += hTxt; }
            if (n > 0)
            {
                y += 8;
                GUI.Label(new Rect(4, y, ancho, 26), "<b>" + (sec.id == "historia" ? "Para saber más" : sec.titulo) + "</b>  <size=12><color=#c8bca4>· " + n + "</color></size>", new GUIStyle(sOro) { fontSize = 16 });
                y += 34;
                Celdas(y, ancho, n, anchoMin, altoF, (cr, i) => FichaCivTarjeta(cr, civ, sec.fichas[i], sec, i), 14);
            }
            GUI.EndScrollView();
        }

        /// <summary>La tarjeta de una casa, un clan o un lugar: su imagen (o el hueco), nombre, lema o cargo y unas líneas.</summary>
        void FichaCivTarjeta(Rect r, Civilizacion civ, FichaCronica f, SeccionCronica sec, int i)
        {
            float k = Mathf.Clamp01((Time.unscaledTime - seccionDesde - 0.05f - Mathf.Min(i, 12) * 0.035f) / 0.3f);
            if (k <= 0) return;
            r.y += (1 - Rebote(k)) * 24;
            bool encima = r.Contains(Event.current.mousePosition);
            if (encima) Halo(new Rect(r.x - 16, r.y - 14, r.width + 32, r.height + 28), new Color(civ.Acento.r, civ.Acento.g, civ.Acento.b, 0.25f));
            Dibujar(encima ? sTarjetaSel : sTarjeta, r);
            HuecoImagen(new Rect(r.x + 7, r.y + 7, r.width - 14, 96), civ.id + "_" + f.id, civ.Acento, Ic(sec.icono ?? "escudo"), 8);
            if (f.propuesta)
            {
                var pr = new Rect(r.xMax - 92, r.y + 12, 80, 20);
                Redondo(pr, new Color(0.35f, 0.2f, 0.55f, 0.92f), 9);
                GUI.Label(pr, "<b>propuesta</b>", new GUIStyle(sTextoC) { fontSize = 11, padding = new RectOffset(0, 0, 0, 0) });
            }
            var sN = new GUIStyle(sTitulo) { fontSize = 17, wordWrap = false, clipping = TextClipping.Clip, alignment = TextAnchor.MiddleLeft };
            while (sN.fontSize > 12 && sN.CalcSize(new GUIContent(f.nombre)).x > r.width - 20) sN.fontSize--;
            Contorno(new Rect(r.x + 10, r.y + 106, r.width - 20, 26), f.nombre, sN, Oscuro, 1.1f);
            if (!string.IsNullOrEmpty(f.subtitulo))
                GUI.Label(new Rect(r.x + 10, r.y + 130, r.width - 20, 20), f.subtitulo, new GUIStyle(sOro) { fontSize = 13, wordWrap = false, clipping = TextClipping.Clip });
            GUI.Label(new Rect(r.x + 10, r.y + 152, r.width - 20, r.height - 158), f.texto, new GUIStyle(sPeq) { fontSize = 13, wordWrap = true, clipping = TextClipping.Clip });
        }

        /// <summary>El ejército de la civilización: tarjetas con la figura 3D (o el retrato) de cada tropa, criatura, héroe y barco.</summary>
        void EjercitoCiv(Rect der, Civilizacion civ)
        {
            float ancho = der.width - 22;
            var ciudad = j.Cat.TropasDe(civ, "ciudad").ToList();
            var puerto = j.Cat.TropasDe(civ, "puerto").ToList();
            var grupos = new List<(string titulo, Texture2D icono, List<TipoTropa> l)>
            {
                ("Tropas del cuartel", Ic("espadas"), ciudad.Where(t => !t.heroe && !t.EsCriatura).ToList()),
                ("Criaturas de la guarida", Ic("rayo"), ciudad.Where(t => t.EsCriatura).ToList()),
                ("Héroes", Ic("corona"), ciudad.Where(t => t.heroe).ToList()),
                ("Flota y bestias del mar", Ic("barco"), puerto.Where(t => !t.heroe).ToList()),
                ("Almirante", Ic("ancla"), puerto.Where(t => t.heroe).ToList()),
            };
            grupos.RemoveAll(g => g.l.Count == 0);
            float anchoMin = 190, altoT = 236;
            float total = grupos.Sum(g => 44 + AltoCeldas(ancho, g.l.Count, anchoMin, altoT, 12)) + 10;
            scrollCiv = GUI.BeginScrollView(der, scrollCiv, new Rect(0, 0, ancho, total));
            float y = 0;
            int idx = 0;
            foreach (var g in grupos)
            {
                Seccion(new Rect(0, y, ancho, 30), g.icono, g.titulo, Dorado);
                y += 42;
                var lista = g.l;
                int base0 = idx;
                Celdas(y, ancho, lista.Count, anchoMin, altoT, (rc, i) => TarjetaTropaCiv(rc, civ, lista[i], base0 + i), 12);
                y += AltoCeldas(ancho, lista.Count, anchoMin, altoT, 12) + 2;
                idx += lista.Count;
            }
            GUI.EndScrollView();
        }

        void TarjetaTropaCiv(Rect r, Civilizacion civ, TipoTropa t, int i)
        {
            float k = Mathf.Clamp01((Time.unscaledTime - seccionDesde - 0.05f - Mathf.Min(i, 14) * 0.03f) / 0.3f);
            if (k <= 0) return;
            r.y += (1 - Rebote(k)) * 24;
            bool encima = r.Contains(Event.current.mousePosition);
            if (encima) Halo(new Rect(r.x - 14, r.y - 12, r.width + 28, r.height + 24), new Color(civ.Acento.r, civ.Acento.g, civ.Acento.b, 0.25f));
            Dibujar(t.heroe ? sTarjetaSel : encima ? sTarjetaSel : sTarjeta, r);
            var fr = new Rect(r.x + 6, r.y + 6, r.width - 12, 112);
            FondoFoto(fr, t.heroe ? Dorado : civ.Acento, false, 8);
            var ret = t.heroe ? Retrato(t.id) : null;
            if (ret != null) Foto(new Rect(fr.x + 2, fr.y + 2, fr.width - 4, fr.height - 4), null, ret, false, 7);
            else Icono(new Rect(fr.x + 6, fr.y + 4, fr.width - 12, fr.height - 8), Miniaturas.I?.Tropa(civ, t));
            var sN = new GUIStyle(sTitulo) { fontSize = 15, wordWrap = false, clipping = TextClipping.Clip, alignment = TextAnchor.MiddleCenter };
            while (sN.fontSize > 11 && sN.CalcSize(new GUIContent(t.nombre)).x > r.width - 12) sN.fontSize--;
            Contorno(new Rect(r.x + 6, fr.yMax + 2, r.width - 12, 24), t.nombre, sN, Oscuro, 1.1f);
            string clase = ClaseTxt(t) + (t.heroe && t.habilidad != null ? " · " + t.habilidad.nombre : "");
            GUI.Label(new Rect(r.x + 6, fr.yMax + 24, r.width - 12, 18), clase, new GUIStyle(sOro) { fontSize = 12, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });
            GUI.Label(new Rect(r.x + 8, fr.yMax + 44, r.width - 16, r.height - fr.height - 50), t.descripcion, new GUIStyle(sPeq) { fontSize = 12, wordWrap = true, clipping = TextClipping.Clip });
        }

        /// <summary>El gobierno, la ventaja de la civilización, su defensa propia y los nombres de sus edificios.</summary>
        void GobiernoCiv(Rect der, Civilizacion civ)
        {
            float ancho = der.width - 22;
            var nombres = civ.nombres ?? new NombreLocal[0];
            float anchoMin = 250, altoN = 92;
            float total = 330 + AltoCeldas(ancho, nombres.Length, anchoMin, altoN, 10) + 20;
            scrollCiv = GUI.BeginScrollView(der, scrollCiv, new Rect(0, 0, ancho, total));
            float cw = (ancho - 24) / 3;
            var cartas = new List<(string titulo, string valor, string texto, Texture2D icono)>
            {
                ("Gobierno", civ.consejo, "Aprueba los edictos de la política: hasta tres a la vez (centro 2, 4 y 6).", Ic("pergamino")),
                ("Ventaja", "Bonificación propia", civ.bonificacion?.texto, Ic("estrellaOro")),
                ("Defensa propia", civ.especial?.nombre, civ.especial?.descripcion, Ic("escudo")),
            };
            for (int i = 0; i < cartas.Count; i++)
            {
                var c = cartas[i];
                var r = new Rect(i * (cw + 12), 0, cw, 290);
                Dibujar(sTarjeta, r);
                var fr = new Rect(r.x + 7, r.y + 7, r.width - 14, 120);
                if (i == 2 && civ.especial != null)
                {
                    FondoFoto(fr, civ.Acento, false, 8);
                    Icono(new Rect(fr.x + 10, fr.y + 4, fr.width - 20, fr.height - 8), Miniaturas.I?.Edificio(civ, j.Cat.Tipo(civ, "especial"), 1));
                }
                else HuecoImagen(fr, civ.id + "_" + (i == 0 ? "gobierno" : "ventaja"), civ.Acento, c.icono, 8, false);
                Contorno(new Rect(r.x + 10, fr.yMax + 6, r.width - 20, 26), c.titulo, new GUIStyle(sTitulo) { fontSize = 17, wordWrap = false }, Oscuro, 1.1f);
                GUI.Label(new Rect(r.x + 10, fr.yMax + 32, r.width - 20, 20), "<b>" + c.valor + "</b>", new GUIStyle(sOro) { fontSize = 14, wordWrap = false, clipping = TextClipping.Clip });
                GUI.Label(new Rect(r.x + 10, fr.yMax + 54, r.width - 20, r.height - fr.height - 60), c.texto, new GUIStyle(sPeq) { fontSize = 13, wordWrap = true });
            }
            Seccion(new Rect(0, 304, ancho, 30), Ic("martillo"), "Sus edificios", Dorado);
            Celdas(344, ancho, nombres.Length, anchoMin, altoN, (r, i) =>
            {
                var nl = nombres[i];
                Dibujar(sTarjeta, r);
                var t = j.Cat.Tipo(civ, nl.tipo);
                var fr = new Rect(r.x + 6, r.y + 6, 80, r.height - 12);
                FondoFoto(fr, civ.Acento, false, 7);
                if (t != null) Icono(new Rect(fr.x + 2, fr.y + 2, fr.width - 4, fr.height - 4), Miniaturas.I?.Edificio(civ, t, 2));
                GUI.Label(new Rect(fr.xMax + 8, r.y + 6, r.xMax - fr.xMax - 14, 22), "<b>" + nl.nombre + "</b>", new GUIStyle(sTexto) { fontSize = 14, wordWrap = false, clipping = TextClipping.Clip });
                GUI.Label(new Rect(fr.xMax + 8, r.y + 28, r.xMax - fr.xMax - 14, r.height - 32), nl.descripcion, new GUIStyle(sPeq) { fontSize = 11, wordWrap = true, clipping = TextClipping.Clip });
            }, 10);
            GUI.EndScrollView();
        }
    }
}
