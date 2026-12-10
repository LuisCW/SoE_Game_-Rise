using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Los paneles hechos de tarjetas (como en Clash): cada tropa, bestia, héroe, poción, edificio, investigación y
    /// edicto es una tarjeta con su imagen y pocos números con icono. Al pulsar la tarjeta se abre su ficha: la imagen
    /// grande (el modelo 3D girando o el retrato), qué hace, todos sus datos con lo que gana al subir de nivel y la
    /// acción. Todo entra con una pequeña animación.
    /// </summary>
    public partial class Interfaz
    {
        // ───────────────────────── piezas comunes ─────────────────────────

        enum Clic { Nada, Ficha, Accion, Accion2 }

        /// <summary>Un dato con icono: «♥ 1.200 → 1.344».</summary>
        struct Dato
        {
            public Texture2D icono;
            public string nombre, valor, siguiente;
            public Dato(Texture2D icono, string nombre, string valor, string siguiente = null)
            {
                this.icono = icono; this.nombre = nombre; this.valor = valor; this.siguiente = siguiente;
            }
        }

        class Tarjeta
        {
            public string titulo, etiqueta, nota, insignia, estado, motivo, bloqueo, accion, accion2, tiempo, progresoTxt;
            public Texture imagen;
            public Texture2D retrato;
            public Color tinte = new Color(1f, 0.85f, 0.5f), colorInsignia = new Color(0.85f, 0.15f, 0.1f), colorProgreso = new Color(0.45f, 0.6f, 0.95f);
            public int nivel;
            public float foto = 0.42f, progreso = -1;
            public List<Dato> datos = new List<Dato>();
            public Costo coste;
            public bool puede = true, bloqueada, elegida;
            public GUIStyle estilo, fondo;
        }

        class Ficha
        {
            public string titulo, subtitulo, texto, extraTitulo, extra, accion, accion2, tiempo, motivo, estado, bloqueo, progresoTxt;
            public Texture imagen;
            public Texture2D retrato;
            public Color tinte = new Color(1f, 0.85f, 0.5f), colorProgreso = new Color(0.45f, 0.6f, 0.95f);
            public List<(Texture2D icono, string texto)> chips = new List<(Texture2D, string)>();
            public List<Dato> datos = new List<Dato>();
            public Costo coste;
            public bool puede = true, puede2 = true, bloqueada;
            public float progreso = -1;
            public Action alPulsar, alPulsar2;
            public GUIStyle estilo, estilo2;
        }

        Func<Ficha> fichaFuente;
        float fichaDesde, tarjetasDesde;
        bool centrarProgreso;
        Texture2D texFranja;
        GUIStyle sCampo;
        Edificio selVisto;
        float selDesde;
        Vector2 scrollPerfil;

        static readonly Color Verdoso = new Color(0.55f, 1f, 0.5f);
        static readonly Color Oscuro = new Color(0.1f, 0.05f, 0.02f, 0.92f);
        static readonly string[] Ligas = { "Bronce", "Plata", "Oro", "Amatista", "Rubí", "Obsidiana" };
        static string NombreLiga(int l) => "Liga de " + Ligas[Mathf.Clamp(l, 0, Ligas.Length - 1)];

        static Texture2D Ic(string nombre) => Iconos.Get(nombre);

        /// <summary>Abre la ficha de detalle. Se vuelve a armar en cada fotograma, así refleja lo que cambia (colas, barras…).</summary>
        void AbrirFicha(Func<Ficha> f) { fichaFuente = f; fichaDesde = Time.unscaledTime; }

        /// <summary>Para la prueba automática: abre la ficha de una tropa, de un héroe o del centro.</summary>
        public void AbrirFichaPrueba(string que)
        {
            var c = j.Ciudad;
            if (que == "tropa") { var t = c.Tropas.First(); AbrirFicha(() => FichaTropa(t, "entrenar")); }
            else if (que == "heroe") { var h = c.Heroes.First(); AbrirFicha(() => FichaTropa(h, "heroe")); }
            else { var e = j.Seleccionado ?? c.edificios.First(x => c.T(x).EsCentro); AbrirFicha(() => FichaEdificio(c.T(e), e, c)); }
        }

        public bool FichaAbierta => fichaFuente != null;
        public void CerrarFicha() => fichaFuente = null;

        /// <summary>Lo que va de 0 a 1 cuando entra el elemento i (entran en cascada).</summary>
        float Entrada(int i) => Mathf.Clamp01((Time.unscaledTime - tarjetasDesde - 0.06f - Mathf.Min(i, 14) * 0.03f) / 0.3f);

        /// <summary>Gira y escala alrededor de un punto (en coordenadas de la GUI, también dentro de recortes y listas).</summary>
        static void Transformar(Vector2 piv, float angulo, float sx, float sy)
        {
            // una escala 0 deja la matriz sin inversa y Unity la rechaza: nunca por debajo de 0,01
            if (Mathf.Abs(sx) < 0.01f) sx = 0.01f;
            if (Mathf.Abs(sy) < 0.01f) sy = 0.01f;
            Vector2 s = GUIUtility.GUIToScreenPoint(piv);
            GUI.matrix = Matrix4x4.TRS(s, Quaternion.Euler(0, 0, angulo), new Vector3(sx, sy, 1)) * Matrix4x4.TRS(-s, Quaternion.identity, Vector3.one) * GUI.matrix;
        }

        /// <summary>Un rectángulo redondeado de color (o una imagen con las esquinas redondeadas).</summary>
        void Redondo(Rect r, Color c, float radio, Texture tex = null, ScaleMode modo = ScaleMode.StretchToFill)
        {
            if (Event.current.type != EventType.Repaint) return;
            var g = GUI.color;
            GUI.DrawTexture(r, tex ?? texBlanco, modo, true, 0, new Color(c.r * g.r, c.g * g.g, c.b * g.b, c.a * g.a), 0, radio);
        }

        /// <summary>Texto con contorno oscuro en 8 direcciones y sombra abajo (como las letras de los juegos de móvil).</summary>
        void Contorno(Rect r, string texto, GUIStyle s, Color borde, float g = 1.5f)
        {
            if (string.IsNullOrEmpty(texto)) return;
            if (Event.current.type == EventType.Repaint)
            {
                var c = new GUIStyle(s);
                c.normal.textColor = borde;
                string limpio = Etiquetas.Replace(texto, "");
                GUI.Label(new Rect(r.x + g * 0.4f, r.y + g * 1.7f, r.width, r.height), limpio, c);
                for (int i = 0; i < 8; i++)
                {
                    float a = i * Mathf.PI / 4f;
                    GUI.Label(new Rect(r.x + Mathf.Cos(a) * g, r.y + Mathf.Sin(a) * g, r.width, r.height), limpio, c);
                }
            }
            GUI.Label(r, texto, s);
        }

        /// <summary>El destello que cruza de vez en cuando los botones principales.</summary>
        void Brillo(Rect r)
        {
            float fase = ((Time.unscaledTime + r.x * 0.0021f + r.y * 0.0013f) % 3.6f) / 0.8f;
            if (fase >= 1f || r.width < 20) return;
            if (texFranja == null) texFranja = Piel.Franja();
            var clip = new Rect(r.x + 4, r.y + 3, r.width - 8, r.height - 11);
            GUI.BeginClip(clip);
            var antM = GUI.matrix;
            var antC = GUI.color;
            float bw = Mathf.Max(24, clip.height * 0.8f);
            float x = Mathf.Lerp(-bw * 2f, clip.width + bw, fase);
            Transformar(new Vector2(x + bw / 2, clip.height / 2), 20f, 1, 1);
            GUI.color = new Color(1, 1, 1, 0.42f * antC.a);
            GUI.DrawTexture(new Rect(x, -clip.height, bw, clip.height * 3), texFranja);
            GUI.matrix = antM;
            GUI.color = antC;
            GUI.EndClip();
        }

        /// <summary>El fondo oscuro de una foto, con un halo del color de la pieza.</summary>
        void FondoFoto(Rect r, Color tinte, bool apagado, float radio = 9)
        {
            Redondo(r, new Color(0.06f, 0.045f, 0.035f, 0.92f), radio);
            Redondo(new Rect(r.x + 2, r.y + 2, r.width - 4, r.height * 0.5f), new Color(1, 1, 1, 0.035f), radio);
            Halo(new Rect(r.x + r.width * 0.05f, r.y, r.width * 0.9f, r.height), new Color(tinte.r, tinte.g, tinte.b, apagado ? 0.07f : 0.33f));
        }

        /// <summary>Dibuja la imagen de una pieza: el retrato recortado (si lo hay) o la foto 3D/el icono, sin deformar.</summary>
        void Foto(Rect r, Texture imagen, Texture2D retrato, bool apagado, float radio = 9, float vaiven = 0)
        {
            if (Event.current.type != EventType.Repaint) return;
            var g = GUI.color;
            var col = apagado ? new Color(0.42f * g.r, 0.42f * g.g, 0.42f * g.b, g.a) : g;
            if (retrato != null)
            {
                GUI.DrawTexture(r, Encuadre(retrato, r.width / Mathf.Max(1, r.height)), ScaleMode.StretchToFill, true, 0, col, 0, radio);
                return;
            }
            if (imagen == null) return;
            var ant = GUI.color;
            if (imagen.width > imagen.height * 1.2f)
            {
                // un retrato de tropa (de tres cuartos, Miniaturas.Tropa): llena el cuadro; si sobra alto, se recorta por abajo
                if (apagado) col = new Color(0.62f * g.r, 0.62f * g.g, 0.62f * g.b, g.a);
                GUI.color = col;
                float ai = (float)imagen.width / imagen.height, ar = r.width / Mathf.Max(1f, r.height);
                Rect tc = ar > ai ? new Rect(0, 1f - ai / ar, 1, ai / ar) : new Rect((1f - ar / ai) * 0.5f, 0, ar / ai, 1);
                GUI.DrawTextureWithTexCoords(r, imagen, tc, true);
                GUI.color = ant;
                return;
            }
            GUI.color = col;
            GUI.DrawTexture(new Rect(r.x, r.y + vaiven, r.width, r.height), imagen, ScaleMode.ScaleToFit);
            GUI.color = ant;
        }

        readonly Dictionary<(Texture2D, int), Texture> encuadres = new Dictionary<(Texture2D, int), Texture>();

        /// <summary>Un retrato recortado a la proporción pedida, quedándose con la parte de arriba (la cara).</summary>
        Texture Encuadre(Texture2D tex, float aspecto)
        {
            var clave = (tex, Mathf.RoundToInt(aspecto * 100));
            if (encuadres.TryGetValue(clave, out var t) && t != null) return t;
            float ta = (float)tex.width / tex.height;
            float sx = 1, sy = 1;
            if (ta > aspecto) sx = aspecto / ta; else sy = ta / aspecto;
            int w = 480, h = Mathf.Clamp(Mathf.RoundToInt(480 / aspecto), 96, 900);
            var rt = new RenderTexture(w, h, 0, RenderTextureFormat.ARGB32) { wrapMode = TextureWrapMode.Clamp };
            rt.Create();
            Graphics.Blit(tex, rt, new Vector2(sx, sy), new Vector2((1f - sx) * 0.5f, (1f - sy) * 0.86f));
            encuadres[clave] = rt;
            return rt;
        }

        float AnchoChip(string texto, int tam, bool icono = true)
        {
            var s = new GUIStyle(sTexto) { fontSize = tam, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
            return s.CalcSize(new GUIContent(texto)).x + (icono ? tam + 18 : 0) + 18;
        }

        /// <summary>Una pastilla con icono y texto corto.</summary>
        void Chip(Rect r, Texture2D icono, string texto, int tam = 13, GUIStyle fondo = null)
        {
            Dibujar(fondo ?? sPildora, r);
            float x = r.x + 9;
            if (icono != null)
            {
                float t = r.height - 6;
                Icono(new Rect(x - 2, r.y + 3, t, t), icono);
                x += t + 2;
            }
            GUI.Label(new Rect(x, r.y, r.xMax - x - 6, r.height), texto,
                      new GUIStyle(sTexto) { fontSize = tam, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(0, 0, 0, 1) });
        }

        /// <summary>El coste y el tiempo en una línea, centrados.</summary>
        void CosteYTiempo(Rect r, Costo coste, string tiempo, int tam = 13)
        {
            var sT = new GUIStyle(sPeq) { fontSize = tam, wordWrap = false, padding = new RectOffset(0, 0, 0, 0), alignment = TextAnchor.MiddleLeft };
            float wt = string.IsNullOrEmpty(tiempo) ? 0 : sT.CalcSize(new GUIContent(tiempo)).x + tam + 10;
            if (coste == null || coste.Vacio)
            {
                if (wt > 0)
                {
                    float x0 = r.center.x - wt / 2;
                    Icono(new Rect(x0, r.center.y - (tam + 4) / 2f, tam + 4, tam + 4), Ic("reloj"));
                    GUI.Label(new Rect(x0 + tam + 6, r.y, wt, r.height), tiempo, sT);
                }
                return;
            }
            // medir el coste dibujándolo fuera de la vista no vale en IMGUI: se calcula igual que Coste()
            var s = new GUIStyle(sTexto) { fontSize = tam, fontStyle = FontStyle.Bold, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
            float icono = tam + 6, wc = -10;
            foreach (Recurso rec in Enum.GetValues(typeof(Recurso)))
                if (coste[rec] > 0) wc += icono + 2 + s.CalcSize(new GUIContent(Texto.Num(coste[rec]))).x + 10;
            float total = wc + (wt > 0 ? wt + 10 : 0);
            float x = r.center.x - total / 2;
            Coste(new Rect(x, r.y, wc + 4, r.height), coste, tam);
            if (wt > 0)
            {
                x += wc + 12;
                Icono(new Rect(x, r.center.y - (tam + 4) / 2f, tam + 4, tam + 4), Ic("reloj"));
                GUI.Label(new Rect(x + tam + 6, r.y, wt, r.height), tiempo, sT);
            }
        }

        // ───────────────────────── la tarjeta ─────────────────────────

        Clic DibujarTarjeta(Rect r0, Tarjeta t, int indice)
        {
            float k = Entrada(indice);
            if (k <= 0) return Clic.Nada;
            var ev = Event.current;
            float ahora = Time.unscaledTime;
            bool encima = r0.Contains(ev.mousePosition) && fichaFuente == null;
            float lift = encima ? 5 : 0;
            var r = new Rect(r0.x, r0.y + (1f - Rebote(k)) * 34f - lift, r0.width, r0.height);
            var antC = GUI.color;
            GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * Mathf.Clamp01(k * 1.7f));
            var res = Clic.Nada;

            if (encima) Halo(new Rect(r.x - 22, r.y - 20, r.width + 44, r.height + 40), new Color(t.tinte.r, t.tinte.g, t.tinte.b, t.bloqueada ? 0.12f : 0.34f));
            Dibujar(t.bloqueada ? sTarjetaOff : t.elegida || encima ? sTarjetaSel : t.fondo ?? sTarjeta, r);

            // la foto
            float fh = Mathf.Round(r.height * t.foto);
            var foto = new Rect(r.x + 7, r.y + 7, r.width - 14, fh);
            FondoFoto(foto, t.tinte, t.bloqueada);
            float vaiven = encima ? Mathf.Sin(ahora * 5f) * 2.5f : 0f;
            if (t.retrato != null) Foto(new Rect(foto.x + 3, foto.y + 3, foto.width - 6, foto.height - 6), null, t.retrato, t.bloqueada, 8);
            else if (t.imagen != null && t.imagen.width > t.imagen.height * 1.2f)
                Foto(new Rect(foto.x + 3, foto.y + 3, foto.width - 6, foto.height - 6), t.imagen, null, t.bloqueada, 8, vaiven);
            else Foto(new Rect(foto.x + 8, foto.y + 6, foto.width - 16, foto.height - 10), t.imagen, null, t.bloqueada, 8, vaiven);
            if (t.bloqueada)
            {
                Rellenar(foto, new Color(0, 0, 0, t.imagen != null && t.imagen.width > t.imagen.height * 1.2f ? 0.1f : 0.25f));
                Icono(new Rect(foto.center.x - 26, foto.center.y - 28, 52, 52), Ic("candado"));
            }
            if (t.nivel > 0 && !t.bloqueada)
            {
                var nr = new Rect(foto.x + 5, foto.yMax - 27, 54, 23);
                Redondo(nr, new Color(0.05f, 0.03f, 0.02f, 0.85f), 11);
                Contorno(nr, "<b>Nv " + t.nivel + "</b>", new GUIStyle(sTextoC) { fontSize = 13, padding = new RectOffset(0, 0, 0, 1), normal = { textColor = Dorado } }, Oscuro, 1f);
            }
            if (!string.IsNullOrEmpty(t.insignia)) Insignia(new Vector2(foto.xMax - 16, foto.y + 14), t.insignia, t.colorInsignia);
            var ri = new Rect(foto.x + 5, foto.y + 5, 22, 22);
            var antI = GUI.color;
            GUI.color = new Color(antI.r, antI.g, antI.b, antI.a * (encima ? 1f : 0.55f));
            Icono(ri, Ic("info"));
            GUI.color = antI;

            // nombre y etiqueta
            float y = foto.yMax + 4;
            var sNom = new GUIStyle(sTitulo) { fontSize = 15, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(4, 4, 0, 0) };
            while (sNom.fontSize > 10 && sNom.CalcSize(new GUIContent(t.titulo)).x > r.width - 10) sNom.fontSize--;
            if (t.bloqueada) sNom.normal.textColor = new Color(0.7f, 0.66f, 0.6f);
            Contorno(new Rect(r.x + 4, y, r.width - 8, 24), t.titulo, sNom, Oscuro, 1.2f);
            y += 23;
            if (!string.IsNullOrEmpty(t.etiqueta))
            {
                GUI.Label(new Rect(r.x + 6, y, r.width - 12, 18), t.etiqueta,
                          new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(2, 2, 0, 0) });
                y += 19;
            }

            // los datos: icono y número (y en verde lo del nivel siguiente)
            int nd = Mathf.Min(3, t.datos.Count);
            if (nd > 0)
            {
                bool conSig = t.datos.Take(nd).Any(d => d.siguiente != null);
                float cw = (r.width - 12) / nd;
                for (int i = 0; i < nd; i++)
                {
                    var d = t.datos[i];
                    var cr = new Rect(r.x + 6 + i * cw, y + 2, cw, conSig ? 38 : 26);
                    var sv = new GUIStyle(sTexto) { fontSize = 14, fontStyle = FontStyle.Bold, wordWrap = false, padding = new RectOffset(0, 0, 0, 0), alignment = TextAnchor.MiddleLeft };
                    float wv = Mathf.Min(cw - 26, sv.CalcSize(new GUIContent(Etiquetas.Replace(d.valor ?? "", ""))).x);
                    float x0 = cr.center.x - (22 + wv) / 2;
                    Icono(new Rect(x0, cr.y + 1, 22, 22), d.icono);
                    Contorno(new Rect(x0 + 24, cr.y, cw - 24, 24), d.valor, sv, Oscuro, 1f);
                    if (d.siguiente != null)
                        GUI.Label(new Rect(cr.x, cr.y + 22, cw, 16), "→ " + d.siguiente,
                                  new GUIStyle(sVerde) { fontSize = 11, alignment = TextAnchor.MiddleCenter, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) });
                }
                y += conSig ? 42 : 30;
            }

            // la parte de abajo: botón, barra, estado o el motivo del bloqueo
            var br = new Rect(r.x + 10, r.yMax - 46, r.width - 20, 38);
            bool motivoVisible = t.motivo != null && t.motivo.IndexOf("Falta", StringComparison.Ordinal) < 0;
            if (!string.IsNullOrEmpty(t.nota) && !motivoVisible && !t.bloqueada && y < br.y - 50)
            {
                var sn = new GUIStyle(sTexto) { fontSize = 12, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
                float wn = Mathf.Min(r.width - 20, sn.CalcSize(new GUIContent(t.nota)).x + 40);
                Chip(new Rect(r.center.x - wn / 2, y + 2, wn, 24), Ic("rayo"), t.nota, 12, sTarjetaPocion);
            }
            if (t.bloqueada)
            {
                GUI.Label(new Rect(r.x + 8, r.yMax - 54, r.width - 16, 48), t.bloqueo,
                          new GUIStyle(sRojo) { fontSize = 12, alignment = TextAnchor.MiddleCenter });
            }
            else if (t.progreso >= 0)
            {
                Barra(br, t.progreso, t.colorProgreso, t.progresoTxt);
            }
            else if (t.accion != null)
            {
                CosteYTiempo(new Rect(r.x + 4, br.y - 24, r.width - 8, 22), t.coste, t.tiempo);
                if (motivoVisible)
                    GUI.Label(new Rect(r.x + 6, br.y - 44, r.width - 12, 20), t.motivo,
                              new GUIStyle(sRojo) { fontSize = 11, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });
                var st = t.estilo ?? sBotonVerde;
                if (t.accion2 != null)
                {
                    float w1 = Mathf.Round(br.width * 0.56f);
                    if (Boton(new Rect(br.x, br.y, w1, br.height), t.accion, t.puede, st)) res = Clic.Accion;
                    if (Boton(new Rect(br.x + w1 + 6, br.y, br.width - w1 - 6, br.height), t.accion2, t.puede, st)) res = Clic.Accion2;
                }
                else if (Boton(br, t.accion, t.puede, st)) res = Clic.Accion;
            }
            else if (!string.IsNullOrEmpty(t.estado))
            {
                Contorno(br, t.estado, new GUIStyle(sVerde) { alignment = TextAnchor.MiddleCenter, fontSize = 14 }, Oscuro, 1f);
            }

            // la tarjeta entera abre la ficha (va al final: los botones de dentro ganan el clic)
            if (GUI.Button(r0, GUIContent.none, GUIStyle.none) && res == Clic.Nada) res = Clic.Ficha;
            GUI.color = antC;
            return res;
        }

        delegate void Celda(Rect r, int i);

        int Columnas(float ancho, float anchoMin, float sep = 12) => Mathf.Max(1, Mathf.FloorToInt((ancho + sep) / (anchoMin + sep)));

        float AltoCeldas(float ancho, int n, float anchoMin, float alto, float sep = 12) =>
            Mathf.CeilToInt(n / (float)Columnas(ancho, anchoMin, sep)) * (alto + sep);

        void Celdas(float y0, float ancho, int n, float anchoMin, float alto, Celda dibujar, float sep = 12)
        {
            int cols = Columnas(ancho, anchoMin, sep);
            float cw = (ancho - sep * (cols - 1)) / cols;
            for (int i = 0; i < n; i++) dibujar(new Rect((i % cols) * (cw + sep), y0 + (i / cols) * (alto + sep), cw, alto), i);
        }

        /// <summary>Una rejilla de tarjetas con barra de desplazamiento.</summary>
        void Rejilla(Rect vista, ref Vector2 scroll, int n, float anchoMin, float alto, Celda dibujar)
        {
            float ancho = vista.width - 22;
            scroll = GUI.BeginScrollView(vista, scroll, new Rect(0, 0, ancho, AltoCeldas(ancho, n, anchoMin, alto) + 16));
            Celdas(10, ancho, n, anchoMin, alto, dibujar);
            GUI.EndScrollView();
        }

        /// <summary>Cabecera de sección: una línea con icono y título.</summary>
        void Seccion(Rect r, Texture2D icono, string titulo, Color color)
        {
            Rellenar(new Rect(r.x, r.yMax - 3, r.width, 2), new Color(color.r, color.g, color.b, 0.6f));
            Icono(new Rect(r.x, r.y, r.height, r.height), icono);
            Contorno(new Rect(r.x + r.height + 6, r.y, r.width - r.height - 6, r.height), titulo,
                     new GUIStyle(sTitulo) { fontSize = 18, wordWrap = false, normal = { textColor = color } }, Oscuro, 1.2f);
        }

        // ───────────────────────── datos con icono ─────────────────────────

        string ClaseTxt(TipoTropa t)
        {
            switch (t.clase)
            {
                case "criatura": return t.vuela ? "Criatura voladora" : "Criatura";
                case "bestiaMarina": return "Bestia marina";
                case "barco": return "Barco";
                case "transporte": return "Transporte";
                case "curandero": return "Curandero";
                case "asedio": return "Asedio";
                case "caballeria": return "Caballería";
                case "distancia": return "A distancia";
                default: return "Infantería";
            }
        }

        string ObjetivoTxt(TipoTropa t)
        {
            switch (t.objetivo)
            {
                case "defensas": return "Va a por las defensas";
                case "recursos": return "Va a por los recursos";
                case "muros": return "Va a por las murallas";
                case "aliados": return "Cura a los aliados";
                case "costa": return "Desembarca tropas";
                default: return "Ataca lo más cercano";
            }
        }

        static string NombreCategoria(TipoEdificio t)
        {
            switch (t.categoria)
            {
                case "centro": return "Centro";
                case "recurso": return "Recurso";
                case "almacen": return "Almacén";
                case "militar": return "Ejército";
                case "defensa": return "Defensa";
                case "muro": return "Muralla";
                default: return "Especial";
            }
        }

        int NivelDe(TipoTropa t) => Mathf.Max(1, j.Partida.NivelTropa(t.id));

        List<Dato> DatosTropa(TipoTropa t, bool conSiguiente, bool todo = false)
        {
            var p = j.Partida;
            int n = NivelDe(t);
            bool sig = conSiguiente && n < t.nivelMaximo;
            float f0 = t.Factor(n), f1 = t.Factor(n + 1);
            float mv = 1f + p.ModVida(t), md = 1f + p.ModDano(t);
            var l = new List<Dato> { new Dato(Ic("corazon"), "Vida", Texto.Num(t.vida * f0 * mv), sig ? Texto.Num(t.vida * f1 * mv) : null) };
            if (t.cura > 0) l.Add(new Dato(Ic("mas"), "Cura por segundo", Mathf.RoundToInt(t.cura * f0).ToString(), sig ? Mathf.RoundToInt(t.cura * f1).ToString() : null));
            else if (t.dano > 0) l.Add(new Dato(Ic("espada"), "Daño por segundo", Mathf.RoundToInt(t.dano * f0 * md).ToString(), sig ? Mathf.RoundToInt(t.dano * f1 * md).ToString() : null));
            if (!t.heroe) l.Add(new Dato(Ic("casco"), "Espacio que ocupa", t.espacio.ToString()));
            else l.Add(new Dato(Ic("estrellaOro"), "Nivel máximo", t.nivelMaximo.ToString()));
            if (!todo) return l;
            if (t.dano > 0 || t.cura > 0) l.Add(new Dato(Ic("diana"), "Alcance", t.alcance.ToString("0.#")));
            l.Add(new Dato(Ic("bota"), "Velocidad", t.velocidad.ToString("0.#")));
            if (t.salpicadura > 0) l.Add(new Dato(Ic("rayo"), "Daño en área (radio)", t.salpicadura.ToString("0.#")));
            if (t.auraDano > 0) l.Add(new Dato(Ic("corona"), "Aura: daño de los cercanos", "+" + Mathf.RoundToInt(t.auraDano * 100) + " %"));
            if (t.multRecursos > 1.01f) l.Add(new Dato(Ic("saco"), "Daño a recursos", "×" + t.multRecursos.ToString("0.#")));
            if (t.multMuros > 1.01f) l.Add(new Dato(Ic("martillo"), "Daño a murallas", "×" + t.multMuros.ToString("0.#")));
            if (!string.IsNullOrEmpty(t.carga) && t.cargaN > 0) l.Add(new Dato(Ic("ancla"), "Lleva a bordo", t.cargaN + " × " + j.Cat.Nombre(t.carga)));
            return l;
        }

        List<Dato> DatosEdificio(TipoEdificio t, int nivel, bool conSiguiente)
        {
            var p = j.Partida;
            nivel = Mathf.Clamp(nivel, 1, t.NivelMaximo);
            var a = t.Nivel(nivel);
            var b = conSiguiente && nivel < t.NivelMaximo ? t.Nivel(nivel + 1) : null;
            string S(int va, int vb) => b != null && vb != va ? Texto.Num(vb) : null;
            var l = new List<Dato>();
            switch (t.categoria)
            {
                case "recurso":
                    l.Add(new Dato(IconoRecurso(t.Produce ?? Recurso.Oro), "Producción por minuto", Texto.Num(a.produccion), S(a.produccion, b?.produccion ?? 0)));
                    l.Add(new Dato(Ic("saco"), "Acumula hasta", Texto.Num(a.capacidad), S(a.capacidad, b?.capacidad ?? 0)));
                    break;
                case "almacen":
                    l.Add(new Dato(t.guarda != null && t.guarda.Length > 0 ? IconoRecurso(Texto.ParseRecurso(t.guarda[0])) : Ic("saco"), "Capacidad", Texto.Num(a.capacidad), S(a.capacidad, b?.capacidad ?? 0)));
                    break;
                case "centro":
                    l.Add(new Dato(Ic("saco"), "Guarda de cada recurso", Texto.Num(a.capacidad), S(a.capacidad, b?.capacidad ?? 0)));
                    break;
                case "militar":
                    if (a.capacidad > 0) l.Add(new Dato(Ic("casco"), "Espacio para el ejército", Texto.Num(a.capacidad), S(a.capacidad, b?.capacidad ?? 0)));
                    break;
                case "defensa":
                    l.Add(new Dato(Ic("espada"), "Daño por disparo", Texto.Num(a.dano), S(a.dano, b?.dano ?? 0)));
                    l.Add(new Dato(Ic("diana"), "Alcance", (t.alcance * (1f + p.Mod("alcance"))).ToString("0.#")));
                    break;
                default:
                    if (t.tipo == Partida.TipoAlquimia) l.Add(new Dato(Ic("matraz"), "Espacio de pociones", Texto.Num(a.capacidad), S(a.capacidad, b?.capacidad ?? 0)));
                    break;
            }
            if (t.EsMuro)
            {
                float m = 1f + p.Mod("vida:muro");
                l.Add(new Dato(Ic("escudo"), "Vida", Texto.Num(a.vida * m), b != null && b.vida != a.vida ? Texto.Num(b.vida * m) : null));
            }
            else l.Add(new Dato(Ic("corazon"), "Vida", Texto.Num(a.vida), S(a.vida, b?.vida ?? 0)));
            if (t.EsDefensa) l.Add(new Dato(Ic("reloj"), "Dispara cada", t.cadencia.ToString("0.#") + " s"));
            return l;
        }

        static Texture2D IconoEfecto(string efecto)
        {
            switch (efecto)
            {
                case "fuego": return Ic("rayo");
                case "cura": return Ic("corazon");
                case "furia": return Ic("espadas");
                case "hielo": return Ic("reloj");
                case "acido": return Ic("martillo");
                case "niebla": return Ic("escudo");
                default: return Ic("matraz");
            }
        }

        static string NombreEfecto(string efecto)
        {
            switch (efecto)
            {
                case "fuego": return "Daño en el área";
                case "cura": return "Cura por segundo (de la vida)";
                case "furia": return "Más daño y velocidad";
                case "hielo": return "Congela durante";
                case "acido": return "Corroe de la vida";
                case "niebla": return "Oculta a tus tropas durante";
                default: return "Efecto";
            }
        }

        static string TipoEfecto(string efecto)
        {
            switch (efecto)
            {
                case "fuego": return "Daño en área";
                case "cura": return "Sanación";
                case "furia": return "Furia";
                case "hielo": return "Congelación";
                case "acido": return "Corrosión";
                case "niebla": return "Ocultación";
                default: return "Poción";
            }
        }

        static string EfectoCorto(Pocion p, int nivel)
        {
            float f = p.Factor(nivel);
            switch (p.efecto)
            {
                case "fuego": return Texto.Num(p.valor * f);
                case "cura": return Mathf.RoundToInt(p.valor * f * 100) + " %";
                case "furia": return "+" + Mathf.RoundToInt(p.valor * f * 100) + " %";
                case "hielo": return (p.valor * f).ToString("0.#") + " s";
                case "acido": return Mathf.RoundToInt(Mathf.Min(0.8f, p.valor * f) * 100) + " %";
                case "niebla": return (p.duracion * (1f + (f - 1f) * 0.5f)).ToString("0.#") + " s";
                default: return "";
            }
        }

        /// <summary>Lo que hace una poción a un nivel, en pocas palabras (lo usa también la batalla).</summary>
        static string EfectoPocion(Pocion p, int nivel)
        {
            float f = p.Factor(nivel);
            switch (p.efecto)
            {
                case "fuego": return "Daño " + Texto.Num(p.valor * f) + " en área";
                case "cura": return "Cura " + Mathf.RoundToInt(p.valor * f * 100) + " %/s · " + p.duracion.ToString("0") + " s";
                case "furia": return "+" + Mathf.RoundToInt(p.valor * f * 100) + " % daño y velocidad · " + p.duracion.ToString("0") + " s";
                case "hielo": return "Congela " + (p.valor * f).ToString("0.#") + " s";
                case "acido": return "Corroe " + Mathf.RoundToInt(Mathf.Min(0.8f, p.valor * f) * 100) + " % de la vida";
                case "niebla": return "Oculta " + (p.duracion * (1f + (f - 1f) * 0.5f)).ToString("0.#") + " s";
                default: return p.efecto;
            }
        }

        List<Dato> DatosPocion(Pocion pc, int n, bool conSiguiente, bool todo = false)
        {
            bool sig = conSiguiente && n < pc.nivelMaximo;
            var l = new List<Dato>
            {
                new Dato(IconoEfecto(pc.efecto), NombreEfecto(pc.efecto), EfectoCorto(pc, n), sig ? EfectoCorto(pc, n + 1) : null),
                new Dato(Ic("diana"), "Radio", pc.radio.ToString("0.#")),
                new Dato(Ic("matraz"), "Espacio que ocupa", pc.espacio.ToString()),
            };
            if (todo && pc.duracion > 0 && (pc.efecto == "cura" || pc.efecto == "furia")) l.Add(new Dato(Ic("reloj"), "Duración", pc.duracion.ToString("0") + " s"));
            return l;
        }

        Texture2D IconoMod(Modificador m)
        {
            var p = m.tipo.Split(':');
            string sub = p.Length > 1 ? p[1] : "";
            switch (p[0])
            {
                case "produccion": return sub == "todas" || sub == "" ? Ic("saco") : IconoRecurso(Texto.ParseRecurso(sub));
                case "produccionPuerto": return Ic("ancla");
                case "almacen":
                case "botin": return Ic("saco");
                case "entrenamiento": return Ic("reloj");
                case "espacio": return Ic("casco");
                case "dano": return Ic("espada");
                case "vida": return sub == "muro" || sub == "defensa" ? Ic("escudo") : Ic("corazon");
                case "alcance": return Ic("diana");
                case "heroe": return Ic("corona");
                case "danoMuros": return Ic("martillo");
                default: return Ic("estrellaOro");
            }
        }

        static string ValorMod(Modificador m, bool color = true)
        {
            string v = Texto.Pct(m.valor);
            if (!color) return v;
            return m.valor >= 0 ? "<color=#8cf27f>" + v + "</color>" : "<color=#ff7a66>" + v + "</color>";
        }

        static string NombreMod(Modificador m)
        {
            string s = Texto.Mod(m), v = " " + Texto.Pct(m.valor);
            s = s.EndsWith(v, StringComparison.Ordinal) ? s.Substring(0, s.Length - v.Length) : s;
            return s.Length > 0 ? char.ToUpper(s[0]) + s.Substring(1) : s;
        }

        List<Dato> DatosMods(Modificador[] ms) =>
            (ms ?? new Modificador[0]).Select(m => new Dato(IconoMod(m), NombreMod(m), ValorMod(m))).ToList();

        // ───────────────────────── fichas de detalle ─────────────────────────

        Ficha FichaTropa(TipoTropa t, string modo)
        {
            var p = j.Partida;
            var c = p.BaseDe(t.@base) ?? j.Ciudad;
            var civ = p.Civ;
            double ahora = Reloj.Ahora;
            int n = NivelDe(t);
            var f = new Ficha { titulo = t.nombre, texto = t.descripcion };
            if (t.heroe) { f.retrato = Retrato(t.id); f.tinte = Dorado; }
            if (t.EsCriatura) f.tinte = new Color(0.55f, 0.95f, 0.6f);
            if (f.retrato == null) f.imagen = (Texture)Miniaturas.I?.VivoTropa(civ, t) ?? Miniaturas.I?.Tropa(civ, t);
            string que = t.heroe ? "Héroe" : t.EsCriatura ? "Bestia" : t.naval ? "Flota" : "Tropa";
            f.subtitulo = que + " · " + ClaseTxt(t) + " · nivel " + n + " de " + t.nivelMaximo;
            f.chips.Add((Ic("diana"), ObjetivoTxt(t)));
            if (t.vuela) f.chips.Add((Ic("flecha"), "Vuela: pasa sobre las murallas"));
            else if (t.ignoraMuros) f.chips.Add((Ic("bota"), "Salta las murallas"));
            if (t.anfibio) f.chips.Add((Ic("ancla"), "Anfibia: sale a tierra"));
            if (!t.heroe) f.chips.Add((IconoRecurso(t.Pago), "Se paga con " + Texto.Recurso(t.Pago)));
            f.datos = DatosTropa(t, modo != "entrenar", true);
            if (t.habilidad != null) { f.extraTitulo = "Habilidad · " + t.habilidad.nombre; f.extra = t.habilidad.descripcion; }

            if (!p.Desbloqueada(t))
            {
                f.bloqueada = true;
                f.bloqueo = t.heroe ? "Llega con " + c.NombreCentro + " " + t.centro
                                    : "Se desbloquea con " + c.T(t.edificio).nombre + " nivel " + t.nivelEdificio + " (" + c.NombreCentro + " " + p.CentroDesbloqueo(t) + ")";
                return f;
            }
            if (modo == "entrenar" && c == j.Ciudad)
            {
                string m = c.MotivoNoEntrenar(t);
                f.coste = c.CosteEntrenar(t); f.tiempo = Texto.Tiempo(c.TiempoEntrenamiento(t)) + " cada una";
                f.accion = "Entrenar +1"; f.accion2 = "+5"; f.puede = f.puede2 = m == null; f.motivo = m;
                f.alPulsar = () => j.Entrenar(t, 1); f.alPulsar2 = () => j.Entrenar(t, 5);
                f.estado = "Listas: " + c.NumTropas(t.id);
            }
            else if (modo == "mejorar" && c == j.Ciudad)
            {
                if (n >= t.nivelMaximo) f.estado = "Nivel máximo";
                else if (p.MejoraEn(c.tipo) == t.id)
                {
                    f.progreso = 1f - (float)((p.FinMejoraEn(c.tipo) - ahora) / Mathf.Max(1, t.TiempoMejora(n + 1)));
                    f.progresoTxt = "Nivel " + (n + 1) + " en " + Texto.Tiempo(p.FinMejoraEn(c.tipo) - ahora);
                }
                else
                {
                    string m = p.MotivoNoMejorarTropa(t, ahora);
                    f.coste = t.CosteMejora(n + 1); f.tiempo = Texto.Tiempo(t.TiempoMejora(n + 1));
                    f.accion = "Mejorar a nivel " + (n + 1); f.puede = m == null; f.motivo = m;
                    f.alPulsar = () => j.MejorarTropa(t);
                }
            }
            else if (modo == "heroe" && c == j.Ciudad)
            {
                var est = p.Heroe(t.id);
                if (est.finMejora > 0)
                {
                    f.progreso = 1f - (float)((est.finMejora - ahora) / Mathf.Max(1, t.TiempoMejora(est.nivel + 1)));
                    f.progresoTxt = "Nivel " + (est.nivel + 1) + " en " + Texto.Tiempo(est.finMejora - ahora);
                    f.colorProgreso = new Color(0.95f, 0.7f, 0.3f);
                }
                else if (est.nivel < t.nivelMaximo)
                {
                    string m = p.MotivoNoMejorarHeroe(t, ahora);
                    f.coste = t.CosteMejora(est.nivel + 1); f.tiempo = Texto.Tiempo(t.TiempoMejora(est.nivel + 1));
                    f.accion = "Entrenar a nivel " + (est.nivel + 1); f.puede = m == null; f.motivo = m;
                    f.alPulsar = () => j.MejorarTropa(t);
                }
                else f.estado = "Nivel máximo";
                f.chips.Insert(0, (Ic("corona"), p.EstadoDeHeroe(t, ahora)));
                f.chips.Add((Ic("martillo"), "Entrenarlo ocupa un constructor"));
            }
            return f;
        }

        /// <summary>Lo que trae subir un edificio al nivel siguiente, aparte de los números.</summary>
        List<string> Novedades(Base c, TipoEdificio t, int nivelNuevo)
        {
            var l = new List<string>();
            if (c == null) return l;
            if (t.tipo == Partida.TipoLaboratorio(c.tipo)) l.Add("Tus tropas podrán subir hasta el nivel " + (nivelNuevo + 1));
            if (t.tipo == Partida.TipoAlquimia)
                foreach (var pc in j.Cat.Pociones.Where(x => x.nivelTaller == nivelNuevo)) l.Add("Abre la poción " + pc.nombre);
            foreach (var x in c.Tropas.Where(x => x.edificio == t.tipo && x.nivelEdificio == nivelNuevo)) l.Add("Desbloquea " + x.nombre);
            if (t.EsCentro)
            {
                foreach (var h in c.Heroes.Where(x => x.centro == nivelNuevo)) l.Add("Llega el héroe " + h.nombre);
                var nuevos = j.Cat.TiposTienda(c.tipo).Select(x => c.T(x)).Where(x => x.Maximo(nivelNuevo) > 0 && x.Maximo(nivelNuevo - 1) == 0).Select(x => x.nombre).ToList();
                if (nuevos.Count > 0) l.Add("Edificios nuevos: " + string.Join(", ", nuevos));
                if (!c.EsPuerto && nivelNuevo == Partida.CentroPuerto) l.Add("Se abre el puerto");
            }
            return l;
        }

        Ficha FichaEdificio(TipoEdificio t, Edificio e, Base c)
        {
            var p = j.Partida;
            var civ = p.Civ;
            int nivel = e != null ? Mathf.Max(1, e.nivel) : 1;
            var f = new Ficha { titulo = t.nombre, texto = t.descripcion };
            f.imagen = (Texture)Miniaturas.I?.VivoEdificio(civ, t, nivel) ?? Miniaturas.I?.Edificio(civ, t, nivel);
            f.subtitulo = NombreCategoria(t) + " · " + (e != null ? (e.nivel == 0 ? "en construcción" : "nivel " + e.nivel) + " de " + t.NivelMaximo : "hasta nivel " + t.NivelMaximo);
            f.chips.Add((Ic("castillo"), t.tamano + "×" + t.tamano + " casillas"));
            if (c != null && !t.EsCentro) f.chips.Add((Ic("martillo"), "Tienes " + c.Cuenta(t.tipo) + " de " + t.Maximo(c.NivelCentro)));
            if (t.salpicadura > 0) f.chips.Add((Ic("rayo"), t.proyectil == "pulso" ? "Golpea a todos alrededor" : "Daño en área"));
            if (t.ralentiza > 0) f.chips.Add((Ic("reloj"), "Frena un " + Mathf.RoundToInt(t.ralentiza * 100) + " %"));
            if (t.acumula > 0) f.chips.Add((Ic("espada"), "El daño crece sobre el mismo blanco"));
            if (t.alcanceMin > 0) f.chips.Add((Ic("diana"), "No dispara a menos de " + t.alcanceMin.ToString("0.#")));
            if (t.EsDefensa && !t.aire) f.chips.Add((Ic("cerrar"), "No alcanza a lo que vuela"));
            if (t.categoria == "almacen" || t.EsCentro) f.chips.Add((Ic("saco"), "Los recursos son comunes a ciudad y puerto"));
            if (t.EsMuro) f.chips.Add((Ic("bota"), "Lo que vuela pasa por encima"));
            f.datos = DatosEdificio(t, nivel, e != null);
            if (e != null && e.nivel > 0 && c != null && t.categoria == "recurso")
                f.datos.Insert(0, new Dato(Ic("saco"), "Acumulado ahora", Texto.Num(e.almacenado)));

            if (c == null) return f;
            if (e == null)
            {
                if (c.NivelCentro < t.desbloqueaCentro) { f.bloqueada = true; f.bloqueo = "Se abre con " + c.NombreCentro + " " + t.desbloqueaCentro; return f; }
                if (c != j.Ciudad) return f;
                string m = c.MotivoNoConstruir(t.tipo);
                f.coste = c.CosteCompra(t); f.tiempo = Texto.Tiempo(t.Nivel(1).tiempo);
                f.accion = "Construir"; f.puede = m == null; f.motivo = m;
                f.alPulsar = () => { fichaFuente = null; Abierto = Panel.Ninguno; j.EmpezarColocar(t.tipo); };
                return f;
            }
            if (e.nivel < t.NivelMaximo)
            {
                var nov = Novedades(c, t, e.nivel + 1);
                if (nov.Count > 0) { f.extraTitulo = "Al subir a nivel " + (e.nivel + 1); f.extra = "• " + string.Join("\n• ", nov); }
            }
            if (e.EnObra)
            {
                double resta = e.finObra - Reloj.Ahora;
                f.progreso = (float)(1 - resta / Mathf.Max(1, t.Nivel(e.nivel + 1).tiempo));
                f.progresoTxt = "En obras · " + Texto.Tiempo(resta);
                f.colorProgreso = new Color(0.45f, 0.85f, 0.3f);
            }
            else if (e.nivel < t.NivelMaximo)
            {
                var sig = t.Nivel(e.nivel + 1);
                string m = c.MotivoNoMejorar(e);
                f.coste = sig.coste; f.tiempo = Texto.Tiempo(sig.tiempo);
                f.accion = "Mejorar a nivel " + (e.nivel + 1); f.puede = m == null; f.motivo = m;
                f.alPulsar = () => j.Mejorar(e);
            }
            else f.estado = "Nivel máximo";
            return f;
        }

        Ficha FichaPocion(Pocion pc, string modo)
        {
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            int n = Mathf.Max(1, p.NivelTropa(pc.id));
            var f = new Ficha { titulo = pc.nombre, texto = pc.descripcion, tinte = pc.Color };
            f.imagen = (Texture)Miniaturas.I?.VivoPocion(pc) ?? Miniaturas.I?.Pocion(pc);
            f.subtitulo = "Poción de alquimia · nivel " + n + " de " + pc.nivelMaximo;
            f.chips.Add((Ic("matraz"), "Se destila en " + p.NombreAlquimia));
            f.chips.Add((Ic("espadas"), "Se lanza en los ataques y se gasta"));
            f.chips.Add((Ic("yunque"), "Se mejora en " + p.NombreLaboratorio("ciudad")));
            f.datos = DatosPocion(pc, n, modo == "mejorar", true);
            f.datos.Add(new Dato(Ic("reloj"), "Tiempo de destilado", Texto.Tiempo(pc.tiempo)));
            if (!p.PocionAbierta(pc)) { f.bloqueada = true; f.bloqueo = "Se abre con " + p.NombreAlquimia + " nivel " + pc.nivelTaller; return f; }
            if (j.Ciudad.EsPuerto) return f;
            if (modo == "destilar")
            {
                string m = p.MotivoNoDestilar(pc);
                f.coste = pc.coste; f.tiempo = Texto.Tiempo(pc.tiempo);
                f.accion = "Destilar"; f.accion2 = "+3"; f.puede = f.puede2 = m == null; f.motivo = m;
                f.alPulsar = () => j.Destilar(pc); f.alPulsar2 = () => j.Destilar(pc, 3);
                f.estado = "Listas: " + p.NumPociones(pc.id);
            }
            else if (modo == "mejorar")
            {
                if (n >= pc.nivelMaximo) f.estado = "Nivel máximo";
                else if (p.MejoraEn("ciudad") == pc.id)
                {
                    f.progreso = 1f - (float)((p.FinMejoraEn("ciudad") - ahora) / Mathf.Max(1, pc.TiempoMejora(n + 1)));
                    f.progresoTxt = "Nivel " + (n + 1) + " en " + Texto.Tiempo(p.FinMejoraEn("ciudad") - ahora);
                    f.colorProgreso = new Color(0.75f, 0.45f, 0.95f);
                }
                else
                {
                    string m = p.MotivoNoMejorarPocion(pc);
                    f.coste = pc.CosteMejora(n + 1); f.tiempo = Texto.Tiempo(pc.TiempoMejora(n + 1));
                    f.accion = "Mejorar a nivel " + (n + 1); f.puede = m == null; f.motivo = m;
                    f.alPulsar = () => j.MejorarPocion(pc);
                }
            }
            return f;
        }

        static readonly Color[] ColorRama = { new Color(0.95f, 0.45f, 0.3f), new Color(0.45f, 0.65f, 1f), new Color(0.55f, 0.95f, 0.5f), new Color(0.9f, 0.75f, 0.4f) };

        Color ColorDeRama(string rama)
        {
            var ramas = j.Cat.Investigaciones.Select(i => i.rama).Distinct().ToList();
            return ColorRama[Mathf.Max(0, ramas.IndexOf(rama)) % ColorRama.Length];
        }

        Ficha FichaInvestigacion(Investigacion inv)
        {
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            var f = new Ficha { titulo = inv.nombre, texto = inv.descripcion, tinte = ColorDeRama(inv.rama) };
            f.imagen = inv.efectos != null && inv.efectos.Length > 0 ? IconoMod(inv.efectos[0]) : Ic("libro");
            f.subtitulo = "Investigación · rama " + inv.rama + " · " + p.ciudad.NombreCentro + " " + inv.centro;
            f.chips.Add((Ic("libro"), "En la " + j.Cat.Tipo(p.Civ, "biblioteca").nombre));
            f.chips.Add((Ic("castillo"), "Vale para la ciudad y el puerto"));
            if (!string.IsNullOrEmpty(inv.requiere))
            {
                var req = j.Cat.Investigacion(inv.requiere);
                f.chips.Add((Ic(p.Investigado(inv.requiere) ? "estrellaOro" : "candado"), "Antes: " + req?.nombre));
            }
            f.datos = DatosMods(inv.efectos);
            if (p.Investigado(inv.id)) { f.estado = "Investigada"; return f; }
            if (p.investigando == inv.id)
            {
                f.progreso = 1f - (float)((p.finInvestigacion - ahora) / Mathf.Max(1, inv.tiempo));
                f.progresoTxt = Texto.Tiempo(p.finInvestigacion - ahora);
                return f;
            }
            string m = p.MotivoNoInvestigar(inv);
            bool bloq = p.ciudad.NivelCentro < inv.centro || (!string.IsNullOrEmpty(inv.requiere) && !p.Investigado(inv.requiere));
            if (bloq) { f.bloqueada = true; f.bloqueo = m; return f; }
            f.coste = inv.coste; f.tiempo = Texto.Tiempo(inv.tiempo);
            f.accion = "Investigar"; f.puede = m == null; f.motivo = m;
            f.alPulsar = () => j.Investigar(inv);
            return f;
        }

        Ficha FichaEdicto(Edicto e)
        {
            var p = j.Partida;
            bool activo = p.edictos.Contains(e.id);
            var f = new Ficha { titulo = e.nombre, texto = e.descripcion, imagen = Ic("pergamino"), tinte = activo ? Verdoso : Dorado };
            f.subtitulo = "Edicto del " + p.Civ.consejo + " · " + p.ciudad.NombreCentro + " " + e.centro;
            f.chips.Add((Ic("pergamino"), "Huecos: " + p.edictos.Count + " de " + p.HuecosEdictos));
            f.chips.Add((Ic("castillo"), "Vale para la ciudad y el puerto"));
            if (activo) f.chips.Insert(0, (Ic("estrellaOro"), "En vigor"));
            f.datos = DatosMods(e.efectos);
            if (activo)
            {
                f.accion = "Derogar"; f.estilo = new GUIStyle(sBotonGrande) { fontSize = 17 };
                f.alPulsar = () => j.Derogar(e);
                return f;
            }
            if (p.ciudad.NivelCentro < e.centro) { f.bloqueada = true; f.bloqueo = "Se abre con " + p.ciudad.NombreCentro + " " + e.centro; return f; }
            string m = p.MotivoNoPromulgar(e);
            f.coste = new Costo { oro = p.CostePromulgar };
            f.accion = "Aprobar"; f.puede = m == null; f.motivo = m;
            f.alPulsar = () => j.Promulgar(e);
            return f;
        }

        /// <summary>La ficha de detalle, encima de todo, con su animación de entrada.</summary>
        void DibujarFicha()
        {
            if (fichaFuente == null) return;
            Ficha f;
            try { f = fichaFuente(); }
            catch (Exception ex) { Debug.LogWarning("[SoE] Ficha: " + ex.Message); f = null; }
            if (f == null) { fichaFuente = null; return; }
            var ev = Event.current;
            if (ev.type == EventType.KeyDown && ev.keyCode == KeyCode.Escape) { fichaFuente = null; ev.Use(); return; }

            float ahora = Time.unscaledTime;
            float k = Mathf.Clamp01((ahora - fichaDesde) / 0.32f);
            Registrar(new Rect(0, 0, W, H));
            Rellenar(new Rect(0, 0, W, H), new Color(0, 0, 0, 0.55f * Mathf.Clamp01(k * 3)));
            float w = Mathf.Min(1000, W - 60), h = 590;
            var r = new Rect(W * 0.5f - w / 2, H * 0.5f - h / 2 - 6, w, h);

            var antM = GUI.matrix;
            var antC = GUI.color;
            float e = Rebote(k);
            // se «da la vuelta» como una carta: crece de lado y un poco de alto
            Transformar(r.center, 0, Mathf.Lerp(0.25f, 1f, e), Mathf.Lerp(0.82f, 1f, e));
            GUI.color = new Color(1, 1, 1, Mathf.Clamp01(k * 2.5f));
            bool cerrar = false;

            Caja(r);
            // la imagen grande, a la izquierda
            var ir = new Rect(r.x + 22, r.y + 46, 360, r.height - 68);
            FondoFoto(ir, f.tinte, f.bloqueada, 12);
            Halo(new Rect(ir.x - 10, ir.y + ir.height * 0.1f, ir.width + 20, ir.width + 20), new Color(f.tinte.r, f.tinte.g, f.tinte.b, 0.18f + 0.08f * Mathf.Sin(ahora * 2f)));
            if (f.retrato != null) Foto(new Rect(ir.x + 4, ir.y + 4, ir.width - 8, ir.height - 8), null, f.retrato, f.bloqueada, 10);
            else if (f.imagen is RenderTexture)
                Foto(new Rect(ir.x, ir.y + (ir.height - ir.width) * 0.4f, ir.width, ir.width), f.imagen, null, f.bloqueada);
            else
            {
                // una imagen fija (icono o foto): flota despacio
                float lado = f.imagen is Texture2D t2 && t2.width <= 128 ? 220 : ir.width - 20;
                Foto(new Rect(ir.center.x - lado / 2, ir.center.y - lado / 2 - 20, lado, lado), f.imagen, null, f.bloqueada, 0, Mathf.Sin(ahora * 1.8f) * 6f);
            }
            if (f.bloqueada) Icono(new Rect(ir.center.x - 40, ir.yMax - 110, 80, 80), Ic("candado"));

            // la cinta con el nombre y el botón de cerrar
            var et = new GUIStyle(sCinta) { fontSize = 24 };
            float tw = Mathf.Min(w - 140, et.CalcSize(new GUIContent(f.titulo)).x + 40);
            var rc = new Rect(r.center.x - tw / 2, r.y - 28, tw, 60);
            Dibujar(sCinta, rc, Color.Lerp(f.tinte, new Color(0.78f, 0.17f, 0.11f), 0.55f));
            Contorno(new Rect(rc.x + 20, rc.y, rc.width - 40, rc.height - 4), f.titulo, new GUIStyle(sEtiquetaBoton) { fontSize = 22 }, Oscuro, 1.8f);
            var rx = new Rect(r.xMax - 30, r.y - 16, 46, 46);
            if (BotonRedondo(rx, null, null, Ic("cerrar"))) cerrar = true;

            // la columna de la derecha
            float x0 = ir.xMax + 26, cw = r.xMax - 24 - x0;
            float y = r.y + 40;
            GUI.Label(new Rect(x0, y, cw, 24), f.subtitulo, new GUIStyle(sOro) { fontSize = 15, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(0, 0, 0, 0) });
            y += 30;
            // las pastillas
            float cx = x0;
            for (int i = 0; i < f.chips.Count; i++)
            {
                float wc = Mathf.Min(cw, AnchoChip(f.chips[i].texto, 13));
                if (cx + wc > x0 + cw) { cx = x0; y += 32; }
                Chip(new Rect(cx, y, wc, 28), f.chips[i].icono, f.chips[i].texto, 13);
                cx += wc + 6;
            }
            if (f.chips.Count > 0) y += 38;
            if (!string.IsNullOrEmpty(f.texto))
            {
                var sd = new GUIStyle(sTexto) { fontSize = 15, padding = new RectOffset(0, 0, 0, 0) };
                float hd = Mathf.Min(96, sd.CalcHeight(new GUIContent(f.texto), cw));
                GUI.Label(new Rect(x0, y, cw, hd), f.texto, sd);
                y += hd + 12;
            }
            // los datos, en dos columnas
            float dw = (cw - 10) / 2, dh = 44;
            for (int i = 0; i < f.datos.Count; i++)
            {
                var d = f.datos[i];
                float ki = Mathf.Clamp01((ahora - fichaDesde - 0.12f - i * 0.04f) / 0.25f);
                var dr = new Rect(x0 + (i % 2) * (dw + 10) + (1f - ki) * 30f, y + (i / 2) * (dh + 6), dw, dh);
                var antD = GUI.color;
                GUI.color = new Color(antD.r, antD.g, antD.b, antD.a * ki);
                Dibujar(sPildora, dr);
                Icono(new Rect(dr.x + 6, dr.y + 5, 34, 34), d.icono);
                GUI.Label(new Rect(dr.x + 46, dr.y + 2, dw - 50, 18), d.nombre, new GUIStyle(sPeq) { fontSize = 12, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(0, 0, 0, 0) });
                var sv = new GUIStyle(sTexto) { fontSize = 17, fontStyle = FontStyle.Bold, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
                Contorno(new Rect(dr.x + 46, dr.y + 19, dw - 50, 22), d.valor, sv, Oscuro, 1f);
                if (d.siguiente != null)
                {
                    float wv = sv.CalcSize(new GUIContent(Etiquetas.Replace(d.valor ?? "", ""))).x;
                    GUI.Label(new Rect(dr.x + 50 + wv, dr.y + 19, dw - 54 - wv, 22), "→ " + d.siguiente,
                              new GUIStyle(sVerde) { fontSize = 16, wordWrap = false, clipping = TextClipping.Clip, padding = new RectOffset(0, 0, 0, 0) });
                }
                GUI.color = antD;
            }
            y += Mathf.CeilToInt(f.datos.Count / 2f) * (dh + 6) + 6;
            if (!string.IsNullOrEmpty(f.extra))
            {
                var sx = new GUIStyle(sPeq) { fontSize = 13, padding = new RectOffset(0, 0, 0, 0) };
                float hx = Mathf.Min(r.yMax - 96 - y - 34, sx.CalcHeight(new GUIContent(f.extra), cw - 24));
                if (hx > 14)
                {
                    var xr = new Rect(x0, y, cw, hx + 34);
                    Dibujar(sTarjetaPocion, xr);
                    GUI.Label(new Rect(xr.x + 12, xr.y + 4, cw - 24, 22), f.extraTitulo, new GUIStyle(sOro) { fontSize = 14, padding = new RectOffset(0, 0, 0, 0) });
                    GUI.Label(new Rect(xr.x + 12, xr.y + 26, cw - 24, hx), f.extra, sx);
                }
            }

            // abajo: la acción
            var ar = new Rect(x0, r.yMax - 78, cw, 56);
            bool motivoVisible = f.motivo != null && f.motivo.IndexOf("Falta", StringComparison.Ordinal) < 0;
            if (f.bloqueada)
                Contorno(ar, f.bloqueo, new GUIStyle(sRojo) { fontSize = 16, alignment = TextAnchor.MiddleCenter }, Oscuro, 1f);
            else if (f.progreso >= 0)
                Barra(new Rect(ar.x, ar.y + 10, ar.width, 36), f.progreso, f.colorProgreso, f.progresoTxt);
            else if (f.accion != null)
            {
                float bw = f.accion2 != null ? 210 : 260;
                var b1 = new Rect(ar.xMax - bw - (f.accion2 != null ? 96 : 0), ar.y + 2, bw, 52);
                if (Boton(b1, f.accion, f.puede, f.estilo ?? sBotonVerde, Ic(f.accion.StartsWith("Mejorar") || f.accion.StartsWith("Entrenar a") ? "flecha" : null)) && f.alPulsar != null) f.alPulsar();
                if (f.accion2 != null && Boton(new Rect(ar.xMax - 90, ar.y + 2, 90, 52), f.accion2, f.puede2, f.estilo2 ?? f.estilo ?? sBotonVerde) && f.alPulsar2 != null) f.alPulsar2();
                var izq = new Rect(ar.x, ar.y, b1.x - ar.x - 10, ar.height);
                CosteYTiempo(new Rect(izq.x, izq.y + (motivoVisible || f.estado != null ? 2 : 14), izq.width, 28), f.coste, f.tiempo, 15);
                if (motivoVisible)
                    GUI.Label(new Rect(izq.x, izq.y + 30, izq.width, 24), f.motivo, new GUIStyle(sRojo) { fontSize = 13, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });
                else if (f.estado != null)
                    GUI.Label(new Rect(izq.x, izq.y + 30, izq.width, 24), f.estado, new GUIStyle(sVerde) { fontSize = 14, alignment = TextAnchor.MiddleCenter });
            }
            else if (!string.IsNullOrEmpty(f.estado))
                Contorno(ar, f.estado, new GUIStyle(sVerde) { fontSize = 18, alignment = TextAnchor.MiddleCenter }, Oscuro, 1.2f);

            GUI.matrix = antM;
            GUI.color = antC;
            // un clic fuera la cierra; dentro no hace nada (y no llega a lo de debajo)
            if (GUI.Button(new Rect(0, 0, W, H), GUIContent.none, GUIStyle.none) && !r.Contains(ev.mousePosition)) cerrar = true;
            if (cerrar) fichaFuente = null;
        }

        // ───────────────────────── construir ─────────────────────────

        void Tienda()
        {
            var c = j.Ciudad;
            var r = Ventana("Construir en " + c.nombre, Mathf.Min(1280, W - 40), 710);
            var cats = new List<(string id, string nombre, string icono)>
            {
                ("todo", "Todo", "estrellaOro"), ("recurso", "Recursos", "oro"), ("defensa", "Defensas", "escudo"), ("militar", "Ejército", "espadas"), ("otro", "Otros", "engranaje"),
            };
            float tx = r.x + 20;
            foreach (var ct in cats)
            {
                if (Boton(new Rect(tx, r.y + 30, 160, 46), ct.nombre, true, categoriaTienda == ct.id ? sBotonSel : sBoton, Ic(ct.icono)))
                { categoriaTienda = ct.id; scrollTienda = Vector2.zero; tarjetasDesde = Time.unscaledTime; }
                tx += 168;
            }
            bool Entra(TipoEdificio t)
            {
                switch (categoriaTienda)
                {
                    case "recurso": return t.categoria == "recurso" || t.categoria == "almacen";
                    case "defensa": return t.categoria == "defensa" || t.categoria == "muro";
                    case "militar": return t.categoria == "militar";
                    case "otro": return t.categoria != "recurso" && t.categoria != "almacen" && t.categoria != "defensa" && t.categoria != "muro" && t.categoria != "militar";
                    default: return true;
                }
            }
            var tipos = j.Cat.TiposTienda(c.tipo).Select(x => c.T(x)).Where(Entra).ToList();
            var vista = new Rect(r.x + 10, r.y + 84, r.width - 20, r.height - 92);
            Rejilla(vista, ref scrollTienda, tipos.Count, 214, 304, (cr, i) =>
            {
                var t = tipos[i];
                string motivo = c.MotivoNoConstruir(t.tipo);
                int cuenta = c.Cuenta(t.tipo), max = t.Maximo(c.NivelCentro);
                var k = new Tarjeta
                {
                    titulo = t.nombre, etiqueta = NombreCategoria(t) + " · " + t.tamano + "×" + t.tamano, imagen = Miniaturas.I?.Edificio(c.Civ, t, 1),
                    insignia = cuenta + "/" + max, colorInsignia = cuenta >= max ? new Color(0.45f, 0.42f, 0.4f) : new Color(0.2f, 0.55f, 0.2f),
                    datos = DatosEdificio(t, 1, false), coste = c.CosteCompra(t), tiempo = Texto.Tiempo(t.Nivel(1).tiempo),
                    accion = "Construir", puede = motivo == null, motivo = motivo,
                    bloqueada = c.NivelCentro < t.desbloqueaCentro, bloqueo = "Se abre con " + c.NombreCentro + " " + t.desbloqueaCentro,
                };
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) { Abierto = Panel.Ninguno; j.EmpezarColocar(t.tipo); }
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaEdificio(t, null, c));
            });
        }

        // ───────────────────────── ejército ─────────────────────────

        Tarjeta TarjetaTropa(TipoTropa t)
        {
            var k = new Tarjeta { titulo = t.nombre, etiqueta = ClaseTxt(t), nivel = NivelDe(t), imagen = Miniaturas.I?.Tropa(j.Partida.Civ, t) };
            if (t.heroe) { k.retrato = Retrato(t.id); k.tinte = Dorado; }
            if (t.EsCriatura) k.tinte = new Color(0.55f, 0.95f, 0.6f);
            return k;
        }

        /// <summary>La tira de la cola (de tropas o de pociones), con la primera llenándose y la × para quitar.</summary>
        void Cola(Rect colaR, List<string> cola, Func<string, Texture> foto, float progreso, Color color, Action<int> quitar, string vacia, string cabecera, GUIStyle fondo)
        {
            GUI.Box(colaR, GUIContent.none, fondo);
            if (cola.Count == 0)
            {
                GUI.Label(new Rect(colaR.x + 14, colaR.y, colaR.width - 28, colaR.height), vacia, new GUIStyle(sPeq) { alignment = TextAnchor.MiddleLeft });
                return;
            }
            GUI.Label(new Rect(colaR.x + 12, colaR.y + 2, 520, 20), cabecera, new GUIStyle(sPeq) { fontSize = 12 });
            var grupos = new List<(string id, int n)>();
            foreach (var id in cola)
                if (grupos.Count > 0 && grupos[grupos.Count - 1].id == id) grupos[grupos.Count - 1] = (id, grupos[grupos.Count - 1].n + 1);
                else grupos.Add((id, 1));
            float gx = colaR.x + 12;
            int indice = 0;
            for (int g = 0; g < grupos.Count && gx < colaR.xMax - 60; g++)
            {
                var br = new Rect(gx, colaR.y + 22, 48, 48);
                float s = g == 0 ? 1f + 0.03f * Mathf.Sin(Time.unscaledTime * 6f) : 1f;
                var antM = GUI.matrix;
                if (g == 0) Transformar(br.center, 0, s, s);
                Dibujar(g == 0 ? sTarjetaSel : sTarjeta, br);
                Icono(new Rect(br.x + 3, br.y + 2, 42, 42), foto(grupos[g].id) as Texture2D);
                if (g == 0) Barra(new Rect(br.x, br.yMax - 8, br.width, 8), progreso, color);
                GUI.matrix = antM;
                Contorno(new Rect(br.x, br.y - 1, br.width - 3, 18), "<b>×" + grupos[g].n + "</b>", new GUIStyle(sTexto) { fontSize = 12, alignment = TextAnchor.UpperRight, padding = new RectOffset(0, 0, 0, 0) }, Oscuro, 1f);
                var rx = new Rect(br.xMax - 10, br.y + 20, 20, 20);
                int quitarDesde = indice;
                Icono(rx, Ic("cerrar"));
                if (GUI.Button(rx, GUIContent.none, GUIStyle.none)) { quitar(quitarDesde); break; }
                indice += grupos[g].n;
                gx += 58;
            }
        }

        void Ejercito()
        {
            var c = j.Ciudad;
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            var r = Ventana((c.EsPuerto ? "Flota de " : "Ejército de ") + c.nombre, Mathf.Min(1280, W - 40), 710);
            var tropas = c.Tropas;

            Icono(new Rect(r.x + 16, r.y + 28, 48, 48), Ic("casco"));
            Barra(new Rect(r.x + 66, r.y + 38, 360, 28), (c.EspacioEjercito + c.EspacioCola) / (float)Mathf.Max(1, c.CapacidadEjercito), new Color(0.45f, 0.8f, 0.3f),
                  c.EspacioEjercito + " listos + " + c.EspacioCola + " en cola / " + c.CapacidadEjercito);
            Chip(new Rect(r.x + 440, r.y + 38, 300, 28), Ic("yunque"), "Mejoras en " + p.NombreLaboratorio(c.tipo), 13);
            Cola(new Rect(r.x + 16, r.y + 76, r.width - 32, 74), c.cola, id => Miniaturas.I?.Tropa(c.Civ, j.Cat.Tropa(id)), (float)c.ProgresoCola(ahora),
                 new Color(0.45f, 0.85f, 0.3f), i => c.QuitarDeCola(i), "La cola está vacía: pulsa +1 o +5 en una tarjeta.",
                 "Entrenando (" + c.cola.Count + ") · termina en " + Texto.Tiempo(c.FinCola(ahora)), sTarjeta);

            var vista = new Rect(r.x + 10, r.y + 154, r.width - 20, r.height - 162);
            Rejilla(vista, ref scrollEjercito, tropas.Count, 214, 304, (cr, i) =>
            {
                var t = tropas[i];
                var k = TarjetaTropa(t);
                k.datos = DatosTropa(t, false);
                int listos = c.NumTropas(t.id);
                if (listos > 0) { k.insignia = "×" + listos; k.colorInsignia = new Color(0.2f, 0.55f, 0.2f); }
                k.bloqueada = !p.Desbloqueada(t);
                k.bloqueo = c.T(t.edificio).nombre + " nivel " + t.nivelEdificio + "\n(" + c.NombreCentro + " " + p.CentroDesbloqueo(t) + ")";
                string motivo = c.MotivoNoEntrenar(t);
                k.coste = c.CosteEntrenar(t); k.tiempo = Texto.Tiempo(c.TiempoEntrenamiento(t));
                k.accion = "+1"; k.accion2 = "+5"; k.puede = motivo == null; k.motivo = motivo;
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) j.Entrenar(t, 1);
                else if (clic == Clic.Accion2) j.Entrenar(t, 5);
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaTropa(t, "entrenar"));
            });
        }

        void Heroes()
        {
            var c = j.Ciudad;
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            var r = Ventana("Héroes de " + c.nombre, Mathf.Min(1180, W - 40), 680);
            var heroes = c.Heroes;
            float cx = r.x + 18;
            foreach (var (ic, txt) in new[] { ("corona", "Uno por batalla"), ("rayo", "Habilidad: su botón o la tecla H"), ("reloj", "Si cae, " + Texto.Tiempo(p.RecuperacionHeroe) + " para volver"), ("martillo", "Entrenar ocupa un constructor") })
            {
                float wc = AnchoChip(txt, 13);
                Chip(new Rect(cx, r.y + 36, wc, 30), Ic(ic), txt, 13);
                cx += wc + 8;
            }
            var vista = new Rect(r.x + 10, r.y + 76, r.width - 20, r.height - 84);
            Rejilla(vista, ref scrollHeroes, heroes.Count, 250, 420, (cr, i) =>
            {
                var h = heroes[i];
                bool abierto = p.Desbloqueada(h);
                var k = TarjetaTropa(h);
                k.foto = 0.56f;
                k.datos = DatosTropa(h, false);
                k.nota = h.habilidad?.nombre;
                k.bloqueada = !abierto; k.bloqueo = "Llega con " + c.NombreCentro + " " + h.centro;
                if (abierto)
                {
                    var est = p.Heroe(h.id);
                    k.nivel = est.nivel;
                    k.etiqueta = p.EstadoDeHeroe(h, ahora);
                    if (est.finMejora > 0)
                    {
                        k.progreso = 1f - (float)((est.finMejora - ahora) / Mathf.Max(1, h.TiempoMejora(est.nivel + 1)));
                        k.progresoTxt = "Nv " + (est.nivel + 1) + " · " + Texto.Tiempo(est.finMejora - ahora);
                        k.colorProgreso = new Color(0.95f, 0.7f, 0.3f);
                    }
                    else if (est.nivel < h.nivelMaximo)
                    {
                        string m = p.MotivoNoMejorarHeroe(h, ahora);
                        k.accion = "Entrenar"; k.puede = m == null; k.motivo = m;
                        k.coste = h.CosteMejora(est.nivel + 1); k.tiempo = Texto.Tiempo(h.TiempoMejora(est.nivel + 1));
                    }
                    else k.estado = "Nivel máximo";
                }
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) j.MejorarTropa(h);
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaTropa(h, "heroe"));
            });
        }

        /// <summary>Cuando aún no hay edificio: su foto, para qué sirve y el botón de construirlo.</summary>
        void SinEdificio(Rect r, TipoEdificio t, string texto, Color tinte)
        {
            var c = j.Ciudad;
            var foto = new Rect(r.x + 30, r.y + 50, 260, 260);
            FondoFoto(foto, tinte, false, 14);
            Foto(new Rect(foto.x + 10, foto.y + 10, foto.width - 20, foto.height - 20), Miniaturas.I?.Edificio(c.Civ, t, 1), null, false, 0, Mathf.Sin(Time.unscaledTime * 1.8f) * 4f);
            float x = foto.xMax + 30, w = r.xMax - 30 - x;
            Contorno(new Rect(x, r.y + 50, w, 34), t.nombre, new GUIStyle(sTitulo) { fontSize = 26, wordWrap = false }, Oscuro, 1.4f);
            GUI.Label(new Rect(x, r.y + 92, w, 110), texto, new GUIStyle(sTexto) { fontSize = 16 });
            if (c.Cuenta(t.tipo, true) > 0) return;
            if (c.tipo != t.@base) { Chip(new Rect(x, r.y + 210, 300, 32), Ic("castillo"), "Se construye en la " + (t.@base == "puerto" ? "puerto" : "ciudad"), 14); return; }
            string m = c.MotivoNoConstruir(t.tipo);
            CosteYTiempo(new Rect(x, r.y + 210, 320, 28), c.CosteCompra(t), Texto.Tiempo(t.Nivel(1).tiempo), 15);
            if (Boton(new Rect(x, r.y + 244, 320, 54), "Construir", m == null, sBotonVerde, Ic("martillo"))) { Abierto = Panel.Ninguno; j.EmpezarColocar(t.tipo); }
            if (m != null) GUI.Label(new Rect(x, r.y + 302, 420, 26), m, sRojo);
        }

        // ───────────────────────── academia / arsenal (el «laboratorio») ─────────────────────────

        void Laboratorio()
        {
            var c = j.Ciudad;
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            string nombreLab = p.NombreLaboratorio(c.tipo);
            var r = Ventana(nombreLab + " · " + c.nombre, Mathf.Min(1280, W - 40), 710);
            string tipoLab = Partida.TipoLaboratorio(c.tipo);
            if (c.Cuenta(tipoLab, true) == 0)
            {
                var tl = c.T(tipoLab);
                SinEdificio(r, tl, "Aquí se mejoran " + (c.EsPuerto ? "los barcos y las bestias marinas" : "las tropas, las criaturas y las pociones") +
                            ", de una en una. Se abre con " + c.NombreCentro + " " + tl.desbloqueaCentro + ".", new Color(0.5f, 0.65f, 1f));
                return;
            }
            string idEnCurso = p.MejoraEn(c.tipo);
            bool enObras = c.edificios.Any(e => e.tipo == tipoLab && e.EnObra);
            Chip(new Rect(r.x + 18, r.y + 36, 260, 30), Ic("yunque"), nombreLab + " nivel " + p.NivelLaboratorio(c.tipo), 14);
            Chip(new Rect(r.x + 286, r.y + 36, 220, 30), Ic("flecha"), "Mejoras hasta nivel " + p.TopeLaboratorio(c.tipo), 14);
            if (enObras) Chip(new Rect(r.x + 514, r.y + 36, 200, 30), Ic("martillo"), "<color=#ff7a66>Ahora en obras</color>", 14);
            var cursoR = new Rect(r.x + 18, r.y + 74, r.width - 36, 30);
            if (!string.IsNullOrEmpty(idEnCurso))
            {
                int ne = p.NivelTropa(idEnCurso);
                float total = j.Cat.Tropa(idEnCurso)?.TiempoMejora(ne + 1) ?? j.Cat.Pocion(idEnCurso)?.TiempoMejora(ne + 1) ?? 1;
                Barra(cursoR, 1f - (float)((p.FinMejoraEn(c.tipo) - ahora) / Mathf.Max(1, total)), new Color(0.4f, 0.55f, 0.95f),
                      "Mejorando " + j.Cat.Nombre(idEnCurso) + " a nivel " + (ne + 1) + " · " + Texto.Tiempo(p.FinMejoraEn(c.tipo) - ahora));
            }
            else GUI.Label(cursoR, "<color=#b8ad98>Ahora no se mejora nada: elige una tarjeta.</color>", sTextoC);

            var tropas = c.Tropas.OrderBy(t => p.Desbloqueada(t) ? 0 : 1).ThenBy(t => p.CentroDesbloqueo(t)).ToList();
            var pociones = c.EsPuerto ? new List<Pocion>() : j.Cat.Pociones;
            var vista = new Rect(r.x + 10, r.y + 110, r.width - 20, r.height - 118);
            float ancho = vista.width - 22, alto = 296;
            float hT = AltoCeldas(ancho, tropas.Count, 214, alto), hP = AltoCeldas(ancho, pociones.Count, 214, alto);
            float yPoc = 10 + hT + (pociones.Count > 0 ? 44 : 0);
            scrollLab = GUI.BeginScrollView(vista, scrollLab, new Rect(0, 0, ancho, yPoc + hP + 10));
            Celdas(10, ancho, tropas.Count, 214, alto, (cr, i) =>
            {
                var t = tropas[i];
                int n = NivelDe(t), tope = p.TopeTropa(t);
                var k = TarjetaTropa(t);
                k.datos = DatosTropa(t, true);
                k.elegida = idEnCurso == t.id;
                k.etiqueta = "Nv " + n + " de " + t.nivelMaximo + (tope < t.nivelMaximo ? " · ahora hasta " + Mathf.Max(1, tope) : "");
                k.bloqueada = !p.Desbloqueada(t); k.bloqueo = c.T(t.edificio).nombre + " nivel " + t.nivelEdificio;
                if (n >= t.nivelMaximo) k.estado = "Nivel máximo";
                else if (k.elegida)
                {
                    k.progreso = 1f - (float)((p.FinMejoraEn(c.tipo) - ahora) / Mathf.Max(1, t.TiempoMejora(n + 1)));
                    k.progresoTxt = "Nv " + (n + 1) + " · " + Texto.Tiempo(p.FinMejoraEn(c.tipo) - ahora);
                }
                else
                {
                    string m = p.MotivoNoMejorarTropa(t, ahora);
                    k.accion = "Mejorar"; k.puede = m == null; k.motivo = m;
                    k.coste = t.CosteMejora(n + 1); k.tiempo = Texto.Tiempo(t.TiempoMejora(n + 1));
                }
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) j.MejorarTropa(t);
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaTropa(t, "mejorar"));
            });
            if (pociones.Count > 0)
            {
                Seccion(new Rect(0, yPoc - 40, ancho, 30), Ic("matraz"), "Pociones", new Color(0.86f, 0.74f, 1f));
                Celdas(yPoc, ancho, pociones.Count, 214, alto, (cr, i) =>
                {
                    var pc = pociones[i];
                    int n = Mathf.Max(1, p.NivelTropa(pc.id));
                    var k = new Tarjeta
                    {
                        titulo = pc.nombre, nivel = n, imagen = Miniaturas.I?.Pocion(pc), tinte = pc.Color, fondo = sTarjetaPocion,
                        etiqueta = "Nv " + n + " de " + pc.nivelMaximo + " · ahora hasta " + Mathf.Max(1, p.TopePocion(pc)),
                        datos = DatosPocion(pc, n, true), elegida = idEnCurso == pc.id,
                        bloqueada = !p.PocionAbierta(pc), bloqueo = p.NombreAlquimia + " nivel " + pc.nivelTaller,
                    };
                    if (n >= pc.nivelMaximo) k.estado = "Nivel máximo";
                    else if (k.elegida)
                    {
                        k.progreso = 1f - (float)((p.FinMejoraEn(c.tipo) - ahora) / Mathf.Max(1, pc.TiempoMejora(n + 1)));
                        k.progresoTxt = "Nv " + (n + 1) + " · " + Texto.Tiempo(p.FinMejoraEn(c.tipo) - ahora);
                        k.colorProgreso = new Color(0.75f, 0.45f, 0.95f);
                    }
                    else
                    {
                        string m = p.MotivoNoMejorarPocion(pc);
                        k.accion = "Mejorar"; k.puede = m == null; k.motivo = m;
                        k.coste = pc.CosteMejora(n + 1); k.tiempo = Texto.Tiempo(pc.TiempoMejora(n + 1));
                    }
                    var clic = DibujarTarjeta(cr, k, tropas.Count + i);
                    if (clic == Clic.Accion) j.MejorarPocion(pc);
                    else if (clic == Clic.Ficha) AbrirFicha(() => FichaPocion(pc, "mejorar"));
                });
            }
            GUI.EndScrollView();
        }

        // ───────────────────────── alquimia (el equivalente a los hechizos) ─────────────────────────

        void Alquimia()
        {
            var p = j.Partida;
            var c = p.ciudad;
            double ahora = Reloj.Ahora;
            string nombre = p.NombreAlquimia;
            var r = Ventana(nombre, Mathf.Min(1280, W - 40), 710);
            var tt = c.T(Partida.TipoAlquimia);
            if (c.Cuenta(Partida.TipoAlquimia, true) == 0)
            {
                SinEdificio(r, tt, "La alquimia viene de Eryndhal, el reino de los oráculos. Aquí se destilan pociones que se lanzan en los ataques: fuego, sanación, furia, escarcha… " +
                            "Se gastan al usarlas, como los hechizos. Se abre con " + c.NombreCentro + " " + tt.desbloqueaCentro + ".", new Color(0.75f, 0.5f, 1f));
                return;
            }
            int cap = p.CapacidadPociones, listas = p.EspacioPociones, enCola = p.EspacioColaPociones;
            bool enObras = c.edificios.Any(e => e.tipo == Partida.TipoAlquimia && e.EnObra);
            Icono(new Rect(r.x + 16, r.y + 28, 48, 48), Ic("matraz"));
            Barra(new Rect(r.x + 66, r.y + 38, 380, 28), (listas + enCola) / (float)Mathf.Max(1, cap), new Color(0.75f, 0.45f, 0.95f), listas + " listas + " + enCola + " en cola / " + cap);
            Chip(new Rect(r.x + 460, r.y + 38, 260, 28), Ic("espadas"), "Van contigo a cada ataque", 13);
            Chip(new Rect(r.x + 728, r.y + 38, 280, 28), Ic("yunque"), "Mejóralas en " + p.NombreLaboratorio("ciudad"), 13);
            if (enObras) Chip(new Rect(r.x + 1016, r.y + 38, Mathf.Max(120, r.xMax - 1032 - r.x), 28), Ic("martillo"), "<color=#ff7a66>En obras</color>", 13);
            Cola(new Rect(r.x + 16, r.y + 76, r.width - 32, 74), p.colaPociones, id => Miniaturas.I?.Pocion(j.Cat.Pocion(id)), (float)p.ProgresoPocion(ahora),
                 new Color(0.8f, 0.5f, 1f), i => { p.QuitarDeColaPociones(i, ahora); p.Guardar(); }, "No se destila nada: pulsa «Destilar» en una tarjeta.",
                 "Destilando (" + p.colaPociones.Count + ") · la primera termina en " + Texto.Tiempo(p.finPocion - ahora), sTarjetaPocion);

            var lista = j.Cat.Pociones;
            var vista = new Rect(r.x + 10, r.y + 154, r.width - 20, r.height - 162);
            Rejilla(vista, ref scrollAlquimia, lista.Count, 214, 304, (cr, i) =>
            {
                var pc = lista[i];
                int n = Mathf.Max(1, p.NivelTropa(pc.id));
                string motivo = p.MotivoNoDestilar(pc);
                int listasDe = p.NumPociones(pc.id);
                var k = new Tarjeta
                {
                    titulo = pc.nombre, etiqueta = TipoEfecto(pc.efecto), nivel = n, imagen = Miniaturas.I?.Pocion(pc), tinte = pc.Color, fondo = sTarjetaPocion,
                    insignia = listasDe > 0 ? "×" + listasDe : null, colorInsignia = new Color(0.55f, 0.25f, 0.8f),
                    datos = DatosPocion(pc, n, false), coste = pc.coste, tiempo = Texto.Tiempo(pc.tiempo),
                    accion = "Destilar", accion2 = "+3", puede = motivo == null, motivo = motivo,
                    bloqueada = !p.PocionAbierta(pc), bloqueo = "Se abre con " + nombre + " nivel " + pc.nivelTaller,
                };
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) j.Destilar(pc);
                else if (clic == Clic.Accion2) j.Destilar(pc, 3);
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaPocion(pc, "destilar"));
            });
        }

        // ───────────────────────── investigación en árbol ─────────────────────────

        void Investigacion()
        {
            var p = j.Partida;
            double ahora = Reloj.Ahora;
            var biblio = j.Cat.Tipo(p.Civ, "biblioteca");
            var r = Ventana("Investigación · " + biblio.nombre, Mathf.Min(1280, W - 40), 720);
            bool hayBiblioteca = p.ciudad.Cuenta("biblioteca", true) > 0;
            float cx = r.x + 18;
            var chips = new List<(string, string)>();
            if (!hayBiblioteca) chips.Add(("candado", "<color=#ff7a66>Construye la " + biblio.nombre + "</color>"));
            chips.Add(("libro", "Una a la vez"));
            chips.Add(("castillo", "Vale para ciudad y puerto"));
            chips.Add(("flecha", "Cada fila pide un nivel más del " + p.ciudad.NombreCentro));
            foreach (var (ic, txt) in chips)
            {
                float wc = AnchoChip(Etiquetas.Replace(txt, ""), 13);
                Chip(new Rect(cx, r.y + 34, wc, 30), Ic(ic), txt, 13);
                cx += wc + 8;
            }
            var todas = j.Cat.Investigaciones;
            var ramas = todas.Select(i => i.rama).Distinct().ToList();
            var colDe = new Dictionary<string, float>();
            var ramaInicio = new List<float>();
            var ramaFin = new List<float>();
            float hoja = 0;
            float Colocar(Investigacion inv)
            {
                var hijos = todas.Where(x => x.requiere == inv.id).ToList();
                float x0 = hijos.Count == 0 ? hoja++ : hijos.Select(Colocar).Average();
                colDe[inv.id] = x0;
                return x0;
            }
            foreach (var rm in ramas)
            {
                ramaInicio.Add(hoja);
                foreach (var raiz in todas.Where(i => i.rama == rm && string.IsNullOrEmpty(i.requiere))) Colocar(raiz);
                ramaFin.Add(hoja);
                hoja += 0.25f;
            }
            float totalCols = hoja - 0.25f;
            int cMin = todas.Min(i => i.centro), cMax = todas.Max(i => i.centro);
            float margen = 78, nh = 150, gap = 34;
            var vista = new Rect(r.x + 10, r.y + 112, r.width - 20, r.height - 120);
            float paso = Mathf.Max(176, (vista.width - 24 - margen) / totalCols);
            float nw = paso - 14;
            float contenidoW = margen + totalCols * paso;
            float X(string id) => margen + colDe[id] * paso;
            float Y(int centro) => (centro - cMin) * (nh + gap) + 8;

            for (int k = 0; k < ramas.Count; k++)
            {
                float x0 = vista.x + margen + ramaInicio[k] * paso - scrollInvestigacion.x, x1 = vista.x + margen + ramaFin[k] * paso - 14 - scrollInvestigacion.x;
                var hr = new Rect(x0, r.y + 72, x1 - x0, 38);
                Dibujar(sCinta, hr, Color.Lerp(ColorRama[k % ColorRama.Length], Color.white, 0.15f));
                Contorno(hr, ramas[k], new GUIStyle(sEtiquetaBoton) { fontSize = 17 }, Oscuro, 1.4f);
            }

            scrollInvestigacion = GUI.BeginScrollView(vista, scrollInvestigacion, new Rect(0, 0, contenidoW, Y(cMax) + nh + 14));
            for (int cn = cMin; cn <= cMax; cn++)
            {
                bool abierto = p.ciudad.NivelCentro >= cn;
                Rellenar(new Rect(0, Y(cn) - 6, contenidoW, nh + 12), abierto ? new Color(1f, 0.9f, 0.6f, 0.04f) : new Color(0, 0, 0, 0.18f));
                var d = new Rect(8, Y(cn) + nh / 2 - 30, 60, 60);
                var antD = GUI.color;
                if (!abierto) GUI.color = new Color(0.45f, 0.45f, 0.45f, antD.a);
                GUI.DrawTexture(d, texRedondoOro);
                GUI.color = antD;
                Contorno(new Rect(d.x, d.y - 3, d.width, d.height), "<b>" + cn + "</b>", new GUIStyle(sGrande) { fontSize = 26, normal = { textColor = Color.white } }, Oscuro, 1.4f);
                if (!abierto) Icono(new Rect(d.xMax - 22, d.yMax - 24, 24, 24), Ic("candado"));
            }
            foreach (var inv in todas.Where(i => !string.IsNullOrEmpty(i.requiere) && colDe.ContainsKey(i.requiere)))
            {
                var padre = j.Cat.Investigacion(inv.requiere);
                var col = p.Investigado(padre.id) ? Dorado : new Color(0.38f, 0.35f, 0.3f);
                float px = X(padre.id) + nw / 2, py = Y(padre.centro) + nh;
                float hx = X(inv.id) + nw / 2, hy = Y(inv.centro);
                float my = hy - gap / 2;
                Rellenar(new Rect(px - 2, py, 4, my - py + 2), col);
                Rellenar(new Rect(Mathf.Min(px, hx) - 2, my - 2, Mathf.Abs(hx - px) + 4, 4), col);
                Rellenar(new Rect(hx - 2, my, 4, hy - my), col);
            }
            int idx = 0;
            foreach (var inv in todas)
            {
                var cr0 = new Rect(X(inv.id), Y(inv.centro), nw, nh);
                float k = Entrada(idx++ / 2);
                if (k <= 0) continue;
                bool hecha = p.Investigado(inv.id);
                string motivo = p.MotivoNoInvestigar(inv);
                bool bloqueada = !hecha && (p.ciudad.NivelCentro < inv.centro || (!string.IsNullOrEmpty(inv.requiere) && !p.Investigado(inv.requiere)));
                bool encima = cr0.Contains(Event.current.mousePosition) && fichaFuente == null;
                var cr = new Rect(cr0.x, cr0.y + (1f - Rebote(k)) * 24f - (encima ? 4 : 0), nw, nh);
                var antC = GUI.color;
                GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * Mathf.Clamp01(k * 1.7f));
                var color = ColorDeRama(inv.rama);
                if (p.investigando == inv.id) Halo(new Rect(cr.x - 22, cr.y - 22, cr.width + 44, cr.height + 44), new Color(0.5f, 0.6f, 1f, 0.3f + 0.15f * Mathf.Sin(Time.unscaledTime * 3f)));
                else if (encima) Halo(new Rect(cr.x - 18, cr.y - 18, cr.width + 36, cr.height + 36), new Color(color.r, color.g, color.b, 0.3f));
                Dibujar(hecha ? sTarjetaSel : bloqueada ? sTarjetaOff : sTarjeta, cr);
                var ir = new Rect(cr.x + 6, cr.y + 6, 46, 46);
                FondoFoto(ir, color, bloqueada, 8);
                Foto(new Rect(ir.x + 4, ir.y + 4, 38, 38), inv.efectos != null && inv.efectos.Length > 0 ? IconoMod(inv.efectos[0]) : Ic("libro"), null, bloqueada);
                if (hecha) Icono(new Rect(ir.xMax - 18, ir.yMax - 18, 22, 22), Ic("estrellaOro"));
                if (bloqueada) Icono(new Rect(ir.xMax - 18, ir.yMax - 18, 22, 22), Ic("candado"));
                GUI.Label(new Rect(cr.x + 56, cr.y + 4, nw - 60, 46), "<b>" + inv.nombre + "</b>",
                          new GUIStyle(sOro) { fontSize = 13, alignment = TextAnchor.MiddleLeft, padding = new RectOffset(0, 0, 0, 0) });
                float ex = cr.x + 8;
                foreach (var m in (inv.efectos ?? new Modificador[0]).Take(3))
                {
                    var sv = new GUIStyle(sTexto) { fontSize = 12, fontStyle = FontStyle.Bold, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
                    float wv = sv.CalcSize(new GUIContent(Texto.Pct(m.valor))).x;
                    if (ex + wv + 24 > cr.xMax - 4) break;
                    Icono(new Rect(ex, cr.y + 56, 20, 20), IconoMod(m));
                    GUI.Label(new Rect(ex + 21, cr.y + 56, wv + 4, 20), ValorMod(m), sv);
                    ex += wv + 30;
                }
                if (hecha) Contorno(new Rect(cr.x + 6, cr.yMax - 34, nw - 12, 28), "Investigada", new GUIStyle(sVerde) { alignment = TextAnchor.MiddleCenter, fontSize = 14 }, Oscuro, 1f);
                else if (p.investigando == inv.id)
                    Barra(new Rect(cr.x + 6, cr.yMax - 34, nw - 12, 28), 1f - (float)((p.finInvestigacion - ahora) / Mathf.Max(1, inv.tiempo)), new Color(0.45f, 0.55f, 0.95f), Texto.Tiempo(p.finInvestigacion - ahora));
                else if (bloqueada)
                    GUI.Label(new Rect(cr.x + 6, cr.yMax - 44, nw - 12, 40), motivo, new GUIStyle(sRojo) { fontSize = 11, alignment = TextAnchor.MiddleCenter });
                else
                {
                    CosteYTiempo(new Rect(cr.x + 2, cr.y + 80, nw - 4, 22), inv.coste, Texto.Tiempo(inv.tiempo), 12);
                    bool falta = motivo != null && motivo.IndexOf("Falta", StringComparison.Ordinal) >= 0;
                    if (motivo == null || falta)
                    {
                        if (Boton(new Rect(cr.x + 8, cr.yMax - 42, nw - 16, 36), "Investigar", motivo == null, new GUIStyle(sBotonVerde) { fontSize = 14 })) j.Investigar(inv);
                    }
                    else GUI.Label(new Rect(cr.x + 6, cr.yMax - 44, nw - 12, 40), motivo, new GUIStyle(sRojo) { fontSize = 11, alignment = TextAnchor.MiddleCenter });
                }
                if (GUI.Button(cr0, GUIContent.none, GUIStyle.none)) AbrirFicha(() => FichaInvestigacion(inv));
                GUI.color = antC;
            }
            GUI.EndScrollView();
        }

        // ───────────────────────── política ─────────────────────────

        void Politica()
        {
            var p = j.Partida;
            var r = Ventana("Política · " + p.Civ.consejo, Mathf.Min(1280, W - 40), 710);
            int huecos = p.HuecosEdictos;
            // los huecos, como pergaminos (llenos los que tienen edicto, con candado los que faltan por abrir)
            GUI.Label(new Rect(r.x + 18, r.y + 30, 90, 44), "Huecos", new GUIStyle(sOro) { fontSize = 16 });
            for (int i = 0; i < 3; i++)
            {
                var hr = new Rect(r.x + 100 + i * 52, r.y + 28, 46, 46);
                FondoFoto(hr, i < p.edictos.Count ? Verdoso : Dorado, i >= huecos, 10);
                var antH = GUI.color;
                if (i >= p.edictos.Count) GUI.color = new Color(antH.r, antH.g, antH.b, antH.a * 0.3f);
                Icono(new Rect(hr.x + 5, hr.y + 5, 36, 36), Ic("pergamino"));
                GUI.color = antH;
                if (i >= huecos) Icono(new Rect(hr.x + 11, hr.y + 11, 24, 24), Ic("candado"));
            }
            Chip(new Rect(r.x + 270, r.y + 34, 250, 32), IconoRecurso(Recurso.Oro), "Aprobar: " + Texto.Num(p.CostePromulgar) + " · derogar: gratis", 13);
            Chip(new Rect(r.x + 528, r.y + 34, 270, 32), Ic("castillo"), "Más huecos con el centro a 4 y 6", 13);
            // lo que está en vigor, en pastillas
            var efectos = p.EfectosActivos();
            float cx = r.x + 18, cy = r.y + 82;
            GUI.Label(new Rect(cx, cy, 90, 28), "En vigor", new GUIStyle(sOro) { fontSize = 15 });
            cx += 86;
            if (efectos.Count == 0) GUI.Label(new Rect(cx, cy, 300, 28), "<color=#b8ad98>nada</color>", sTexto);
            foreach (var ef in efectos)
            {
                float wc = AnchoChip(Etiquetas.Replace(ef, ""), 12, false);
                if (cx + wc > r.xMax - 18) { cx = r.x + 104; cy += 30; if (cy > r.y + 120) break; }
                Chip(new Rect(cx, cy, wc, 26), null, ef, 12);
                cx += wc + 6;
            }
            var lista = j.Cat.Edictos;
            float top = cy + 36;
            var vista = new Rect(r.x + 10, top, r.width - 20, r.yMax - top - 8);
            Rejilla(vista, ref scrollPolitica, lista.Count, 230, 292, (cr, i) =>
            {
                var e = lista[i];
                bool activo = p.edictos.Contains(e.id);
                string m = p.MotivoNoPromulgar(e);
                var k = new Tarjeta
                {
                    titulo = e.nombre, etiqueta = activo ? "En vigor" : p.ciudad.NombreCentro + " " + e.centro, imagen = Ic("pergamino"),
                    tinte = activo ? Verdoso : Dorado, elegida = activo, foto = 0.36f, datos = DatosMods(e.efectos),
                    bloqueada = p.ciudad.NivelCentro < e.centro, bloqueo = "Se abre con " + p.ciudad.NombreCentro + " " + e.centro,
                };
                if (activo) { k.accion = "Derogar"; k.estilo = new GUIStyle(sBotonGrande) { fontSize = 15 }; }
                else { k.accion = "Aprobar"; k.puede = m == null; k.motivo = m; k.coste = new Costo { oro = p.CostePromulgar }; }
                var clic = DibujarTarjeta(cr, k, i);
                if (clic == Clic.Accion) { if (activo) j.Derogar(e); else j.Promulgar(e); }
                else if (clic == Clic.Ficha) AbrirFicha(() => FichaEdicto(e));
            });
        }

        // ───────────────────────── progreso: qué trae cada nivel del centro ─────────────────────────

        /// <summary>El nivel más alto que puede tener un edificio con el centro a nivel <paramref name="centro"/>.</summary>
        static int NivelMaxCon(TipoEdificio t, int centro)
        {
            int m = 0;
            for (int n = 1; n <= t.NivelMaximo; n++) if (t.CentroPara(n) <= centro) m = n;
            return m;
        }

        class Hito
        {
            public Texture imagen;
            public Texture2D retrato;
            public string nombre, insignia, insignia2;
            public Color tinte = new Color(1f, 0.85f, 0.5f);
            public Func<Ficha> ficha;
        }

        class NivelProg
        {
            public int nivel;
            public List<Hito> nuevos = new List<Hito>(), mejoras = new List<Hito>();
            public List<(Texture2D icono, string texto)> chips = new List<(Texture2D, string)>();
        }

        List<NivelProg> ArmarProgreso(string bt)
        {
            var p = j.Partida;
            var cat = j.Cat;
            var civ = p.Civ;
            var b = p.BaseDe(bt);
            var mini = Miniaturas.I;
            var centroT = cat.Tipo(civ, cat.TipoCentro(bt));
            var tipos = cat.TiposTienda(bt).Select(x => cat.Tipo(civ, x)).ToList();
            string tipoCons = bt == "puerto" ? "constructorPuerto" : "constructor";
            var tropas = cat.TropasDe(civ, bt).Where(t => !t.heroe).ToList();
            var heroes = cat.HeroesDe(civ, bt);
            var taller = cat.Tipo(civ, Partida.TipoAlquimia);
            var cons = cat.Tipo(civ, tipoCons);
            var lista = new List<NivelProg>();
            for (int nv = 1; nv <= centroT.NivelMaximo; nv++)
            {
                var np = new NivelProg { nivel = nv };
                foreach (var t in tipos.Where(t => t.tipo != tipoCons && t.Maximo(nv) > 0 && (nv == 1 || t.Maximo(nv - 1) == 0)))
                    np.nuevos.Add(new Hito { imagen = mini?.Edificio(civ, t, 1), nombre = t.nombre, ficha = () => FichaEdificio(t, null, b) });
                foreach (var t in tropas.Where(t => p.CentroDesbloqueo(t) == nv))
                    np.nuevos.Add(new Hito { imagen = mini?.Tropa(civ, t), nombre = t.nombre, tinte = new Color(0.55f, 0.95f, 0.5f), ficha = () => FichaTropa(t, "ver") });
                if (bt == "ciudad")
                    foreach (var pc in cat.Pociones.Where(pc => NivelMaxCon(taller, nv) >= pc.nivelTaller && (nv == 1 || NivelMaxCon(taller, nv - 1) < pc.nivelTaller)))
                        np.nuevos.Add(new Hito { imagen = mini?.Pocion(pc), nombre = pc.nombre, tinte = pc.Color, ficha = () => FichaPocion(pc, "ver") });
                foreach (var h in heroes.Where(h => h.centro == nv))
                    np.nuevos.Add(new Hito { retrato = Retrato(h.id), imagen = mini?.Tropa(civ, h), nombre = h.nombre, tinte = Dorado, ficha = () => FichaTropa(h, "ver") });
                if (bt == "ciudad" && nv == Partida.CentroPuerto)
                    np.nuevos.Add(new Hito { imagen = Ic("barco"), nombre = "El puerto", tinte = new Color(0.45f, 0.7f, 1f) });
                if (nv > 1)
                {
                    foreach (var t in tipos.Prepend(centroT).Where(t => t.tipo != tipoCons && t.Maximo(nv) > 0 && (t.EsCentro || t.Maximo(nv - 1) > 0)))
                    {
                        int a = NivelMaxCon(t, nv - 1), z = NivelMaxCon(t, nv);
                        bool masNivel = z > a && a > 0;
                        bool masCuenta = !t.EsCentro && t.Maximo(nv) > t.Maximo(nv - 1);
                        if (!masNivel && !masCuenta) continue;
                        np.mejoras.Add(new Hito { imagen = mini?.Edificio(civ, t, Mathf.Max(1, z)), nombre = t.nombre, insignia = masNivel ? "Nv " + z : null, insignia2 = masCuenta ? "×" + t.Maximo(nv) : null, ficha = () => FichaEdificio(t, null, b) });
                    }
                    foreach (var h in heroes.Where(h => h.centro < nv))
                        np.mejoras.Add(new Hito { retrato = Retrato(h.id), imagen = mini?.Tropa(civ, h), nombre = h.nombre, insignia = "Nv " + Mathf.Min(h.nivelMaximo, (nv - h.centro + 1) * 3), ficha = () => FichaTropa(h, "ver") });
                    if (tropas.Any(t => p.CentroDesbloqueo(t) < nv)) np.chips.Add((Ic("yunque"), "Tus tropas: +1 nivel en " + p.NombreLaboratorio(bt)));
                }
                if (cons.Maximo(nv) > (nv == 1 ? 0 : cons.Maximo(nv - 1))) np.chips.Add((Ic("martillo"), "Hasta " + cons.Maximo(nv) + " constructores"));
                if (bt == "ciudad")
                {
                    var invs = cat.Investigaciones.Where(i => i.centro == nv).Select(i => i.nombre).ToList();
                    if (invs.Count > 0) np.chips.Add((Ic("libro"), string.Join(", ", invs)));
                    int hue = nv >= 6 ? 3 : nv >= 4 ? 2 : nv >= 2 ? 1 : 0, hueAnt = nv - 1 >= 6 ? 3 : nv - 1 >= 4 ? 2 : nv - 1 >= 2 ? 1 : 0;
                    if (hue > hueAnt) np.chips.Add((Ic("pergamino"), hue + (hue == 1 ? " hueco" : " huecos") + " de edictos"));
                }
                lista.Add(np);
            }
            return lista;
        }

        /// <summary>Una casilla de la línea de tiempo: la imagen (y su nombre debajo si es grande). Al pulsarla, su ficha.</summary>
        void DibujarHito(Rect r, Hito h, bool grande, bool apagado)
        {
            bool encima = r.Contains(Event.current.mousePosition) && fichaFuente == null && h.ficha != null;
            var foto = grande ? new Rect(r.x, r.y - (encima ? 3 : 0), r.width, r.width) : new Rect(r.x, r.y - (encima ? 2 : 0), r.width, r.height);
            if (encima) Halo(new Rect(foto.x - 14, foto.y - 14, foto.width + 28, foto.height + 28), new Color(h.tinte.r, h.tinte.g, h.tinte.b, 0.4f));
            FondoFoto(foto, h.tinte, apagado, grande ? 10 : 7);
            if (h.retrato != null) Foto(new Rect(foto.x + 3, foto.y + 3, foto.width - 6, foto.height - 6), null, h.retrato, apagado, grande ? 8 : 6);
            else Foto(new Rect(foto.x + 4, foto.y + 4, foto.width - 8, foto.height - 8), h.imagen, null, apagado, 0, encima ? Mathf.Sin(Time.unscaledTime * 5f) * 2f : 0f);
            if (grande)
                GUI.Label(new Rect(r.x - 4, foto.yMax + 1, r.width + 8, r.height - r.width - 1), h.nombre,
                          new GUIStyle(sTextoC) { fontSize = 11, wordWrap = true, clipping = TextClipping.Clip, alignment = TextAnchor.UpperCenter, padding = new RectOffset(0, 0, 0, 0) });
            if (h.insignia != null)
            {
                var ir = new Rect(foto.x + 2, foto.yMax - 17, foto.width - 4, 16);
                Redondo(ir, new Color(0.05f, 0.03f, 0.02f, 0.85f), 8);
                GUI.Label(ir, "<b>" + h.insignia + "</b>", new GUIStyle(sTextoC) { fontSize = 11, padding = new RectOffset(0, 0, 0, 0), normal = { textColor = Dorado } });
            }
            if (h.insignia2 != null) Insignia(new Vector2(foto.xMax - 6, foto.y + 6), h.insignia2, new Color(0.2f, 0.45f, 0.8f), false);
            if (h.ficha != null && GUI.Button(r, new GUIContent("", h.nombre), GUIStyle.none)) AbrirFicha(h.ficha);
        }

        /// <summary>Coloca (y si <paramref name="dibujar"/>, dibuja) el contenido de un nivel. Devuelve su alto.</summary>
        float FilaNivel(float y, float ancho, NivelProg np, bool apagado, bool dibujar)
        {
            float x0 = 108, x1 = ancho - 12;
            float cy = y + 10, x = x0;
            if (np.nuevos.Count > 0)
            {
                foreach (var h in np.nuevos)
                {
                    if (x + 92 > x1) { x = x0; cy += 128; }
                    if (dibujar) DibujarHito(new Rect(x, cy, 92, 122), h, true, apagado);
                    x += 100;
                }
                cy += 128;
            }
            if (np.mejoras.Count > 0)
            {
                x = x0;
                foreach (var h in np.mejoras)
                {
                    if (x + 54 > x1) { x = x0; cy += 60; }
                    if (dibujar) DibujarHito(new Rect(x, cy, 54, 54), h, false, apagado);
                    x += 60;
                }
                cy += 62;
            }
            if (np.chips.Count > 0)
            {
                x = x0;
                foreach (var ch in np.chips)
                {
                    float w = Mathf.Min(AnchoChip(ch.texto, 13), x1 - x0);
                    if (x + w > x1) { x = x0; cy += 32; }
                    if (dibujar) Chip(new Rect(x, cy, w, 28), ch.icono, ch.texto, 13);
                    x += w + 6;
                }
                cy += 34;
            }
            if (np.nuevos.Count + np.mejoras.Count + np.chips.Count == 0)
            {
                if (dibujar) GUI.Label(new Rect(x0, cy, 300, 30), "<color=#b8ad98>Nada nuevo</color>", sTexto);
                cy += 34;
            }
            return Mathf.Max(92, cy - y + 4);
        }

        void Progreso()
        {
            var p = j.Partida;
            var cat = j.Cat;
            if (string.IsNullOrEmpty(baseProgreso)) baseProgreso = j.Ciudad.tipo;
            string bt = baseProgreso;
            var centroT = cat.Tipo(p.Civ, cat.TipoCentro(bt));
            var b = p.BaseDe(bt);
            int actual = b != null ? b.NivelCentro : 0;
            var r = Ventana("Progreso · " + centroT.nombre, Mathf.Min(1280, W - 40), 710);
            if (Boton(new Rect(r.xMax - 316, r.y + 30, 146, 44), "Ciudad", true, bt == "ciudad" ? sBotonSel : null, Ic("castillo"))) { baseProgreso = "ciudad"; centrarProgreso = true; tarjetasDesde = Time.unscaledTime; }
            if (Boton(new Rect(r.xMax - 164, r.y + 30, 146, 44), "Puerto", true, bt == "puerto" ? sBotonSel : null, Ic("ancla"))) { baseProgreso = "puerto"; centrarProgreso = true; tarjetasDesde = Time.unscaledTime; }
            float cx = r.x + 18;
            var leyenda = new List<(string, string)>
            {
                (b == null ? "candado" : "estrellaOro", b == null ? "<color=#ff7a66>Se abre con " + p.ciudad.NombreCentro + " " + Partida.CentroPuerto + "</color>" : "Ahora: " + centroT.nombre + " " + actual),
                ("mas", "Grandes: lo nuevo"),
                ("flecha", "Pequeñas: más o mejores"),
            };
            foreach (var (ic, txt) in leyenda)
            {
                float wc = AnchoChip(Etiquetas.Replace(txt, ""), 13);
                Chip(new Rect(cx, r.y + 36, wc, 30), Ic(ic), txt, 13);
                cx += wc + 8;
            }

            var filas = ArmarProgreso(bt);
            var vista = new Rect(r.x + 10, r.y + 82, r.width - 20, r.height - 90);
            float ancho = vista.width - 22;
            var altos = filas.Select(f => FilaNivel(0, ancho, f, false, false)).ToList();
            float total = altos.Sum() + filas.Count * 10;
            if (centrarProgreso)
            {
                centrarProgreso = false;
                float yAct = 0;
                for (int i = 0; i < filas.Count && filas[i].nivel < Mathf.Max(1, actual); i++) yAct += altos[i] + 10;
                scrollProgreso = new Vector2(0, Mathf.Max(0, yAct - 12));
            }
            scrollProgreso = GUI.BeginScrollView(vista, scrollProgreso, new Rect(0, 0, ancho, total));
            float y = 0;
            for (int i = 0; i < filas.Count; i++)
            {
                var f = filas[i];
                float alto = altos[i];
                // solo se dibuja lo que se ve
                if (y + alto >= scrollProgreso.y - 20 && y <= scrollProgreso.y + vista.height + 20)
                {
                    bool hecho = f.nivel <= actual, ahoraEs = f.nivel == actual;
                    float k = Entrada(Mathf.Max(0, i - Mathf.Max(0, actual - 2)));
                    var antC = GUI.color;
                    GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * k);
                    var cr = new Rect(0, y, ancho, alto);
                    GUI.Box(cr, GUIContent.none, ahoraEs ? sTarjetaSel : hecho ? sTarjeta : sTarjetaOff);
                    Rellenar(new Rect(cr.x + 46, cr.y - (f.nivel > 1 ? 10 : 0), 4, cr.height + (f.nivel < centroT.NivelMaximo ? 10 : 0)), hecho ? Dorado : new Color(0.35f, 0.32f, 0.28f));
                    var disco = new Rect(cr.x + 16, cr.y + 12, 64, 64);
                    if (ahoraEs) Halo(new Rect(disco.x - 18, disco.y - 18, disco.width + 36, disco.height + 36), new Color(1f, 0.85f, 0.4f, 0.4f + 0.15f * Mathf.Sin(Time.unscaledTime * 3f)));
                    var antD = GUI.color;
                    if (!hecho) GUI.color = new Color(0.45f, 0.45f, 0.45f, antD.a);
                    GUI.DrawTexture(disco, texRedondoOro);
                    GUI.color = antD;
                    Contorno(new Rect(disco.x, disco.y - 4, disco.width, disco.height), "<b>" + f.nivel + "</b>", new GUIStyle(sGrande) { fontSize = 28, normal = { textColor = Color.white } }, Oscuro, 1.6f);
                    if (ahoraEs) Contorno(new Rect(cr.x + 6, disco.yMax + 2, 86, 22), "<b>ahora</b>", new GUIStyle(sVerde) { alignment = TextAnchor.MiddleCenter }, Oscuro, 1f);
                    else if (!hecho) Icono(new Rect(disco.xMax - 22, disco.yMax - 22, 26, 26), Ic("candado"));
                    FilaNivel(y, ancho, f, !hecho, true);
                    GUI.color = antC;
                }
                y += alto + 10;
            }
            GUI.EndScrollView();
            // el nombre de lo que tiene el ratón encima
            if (!string.IsNullOrEmpty(GUI.tooltip))
            {
                var m = Event.current.mousePosition;
                float wt = AnchoChip(GUI.tooltip, 13, false);
                Chip(new Rect(Mathf.Min(m.x + 14, W - wt - 10), m.y + 18, wt, 28), null, GUI.tooltip, 13);
            }
        }

        // ───────────────────────── perfil del jugador ─────────────────────────

        void Perfil()
        {
            var p = j.Partida;
            var civ = p.Civ;
            var r = Ventana("Perfil del señor", Mathf.Min(1120, W - 40), 660);
            float ahora = Time.unscaledTime;

            // el retrato (se elige entre los héroes que tienen imagen, o el emblema de la civilización)
            var ar = new Rect(r.x + 28, r.y + 44, 260, 320);
            Halo(new Rect(ar.x - 30, ar.y - 30, ar.width + 60, ar.height + 60), new Color(civ.Estandarte.r, civ.Estandarte.g, civ.Estandarte.b, 0.35f));
            Dibujar(sTarjetaSel, ar);
            var dentro = new Rect(ar.x + 6, ar.y + 6, ar.width - 12, ar.height - 12);
            var opciones = new List<string> { null };
            opciones.AddRange(j.Cat.HeroesDe(civ, "ciudad").Concat(j.Cat.HeroesDe(civ, "puerto")).Where(h => Retrato(h.id) != null).Select(h => h.id));
            var tex = string.IsNullOrEmpty(p.avatar) ? null : Retrato(p.avatar);
            if (tex != null) Foto(dentro, null, tex, false, 10);
            else
            {
                FondoFoto(dentro, civ.Estandarte, false, 10);
                Redondo(new Rect(dentro.center.x - 90, dentro.center.y - 110, 180, 180), civ.Estandarte, 90);
                Foto(new Rect(dentro.center.x - 70, dentro.center.y - 92, 140, 140), Ic("castillo"), null, false, 0, Mathf.Sin(ahora * 1.6f) * 3f);
                Contorno(new Rect(dentro.x, dentro.yMax - 70, dentro.width, 30), civ.nombre, new GUIStyle(sTitulo) { fontSize = 18, alignment = TextAnchor.MiddleCenter, wordWrap = false }, Oscuro, 1.2f);
            }
            int idx = Mathf.Max(0, opciones.IndexOf(p.avatar));
            if (opciones.Count > 1)
            {
                if (BotonRedondo(new Rect(ar.x - 16, ar.center.y - 22, 44, 44), Ic("flecha"), null, null, false, null, true, -90))
                { p.avatar = opciones[(idx + opciones.Count - 1) % opciones.Count]; p.Guardar(); }
                if (BotonRedondo(new Rect(ar.xMax - 28, ar.center.y - 22, 44, 44), Ic("flecha"), null, null, false, null, true, 90))
                { p.avatar = opciones[(idx + 1) % opciones.Count]; p.Guardar(); }
            }
            GUI.Label(new Rect(ar.x, ar.yMax + 4, ar.width, 20), opciones.Count > 1 ? "Cambia el retrato con las flechas" : "Retratos: cuando los héroes tengan imagen",
                      new GUIStyle(sPeq) { fontSize = 11, alignment = TextAnchor.MiddleCenter });

            // el nombre, que se puede cambiar
            if (sCampo == null)
            {
                sCampo = new GUIStyle(sPildora) { fontSize = 18, alignment = TextAnchor.MiddleLeft, wordWrap = false, clipping = TextClipping.Clip, richText = false, padding = new RectOffset(16, 16, 0, 0) };
                sCampo.font = fTitulo ?? Visual.Fuente;
                sCampo.normal.textColor = Crema;
                sCampo.focused.background = sTarjetaSel.normal.background;
                sCampo.focused.textColor = Color.white;
                sCampo.hover.background = sPildora.normal.background;
                sCampo.hover.textColor = Color.white;
            }
            GUI.Label(new Rect(ar.x, ar.yMax + 30, ar.width, 20), "Tu nombre", new GUIStyle(sOro) { fontSize = 13, padding = new RectOffset(4, 0, 0, 0) });
            var nr = new Rect(ar.x, ar.yMax + 52, ar.width, 44);
            Registrar(nr);
            string antes = p.senor ?? "";
            GUI.SetNextControlName("nombrePerfil");
            string nuevo = GUI.TextField(nr, antes, 28, sCampo);
            if (nuevo != antes) { p.senor = nuevo; p.Guardar(); }
            if (string.IsNullOrEmpty(nuevo) && GUI.GetNameOfFocusedControl() != "nombrePerfil")
                GUI.Label(new Rect(nr.x + 16, nr.y, nr.width - 30, nr.height), "<color=#8a7f6c>" + p.NombreJugador + "</color>", new GUIStyle(sTexto) { fontSize = 16, padding = new RectOffset(0, 0, 0, 0) });

            // a la derecha: el nivel de experiencia, la liga y las marcas
            float x0 = ar.xMax + 36, cw = r.xMax - 28 - x0;
            int nivel = p.NivelJugador, xp = p.Experiencia, xa = Partida.XpPara(nivel), xb = Partida.XpPara(nivel + 1);
            var est = new Rect(x0, r.y + 40, 96, 96);
            float lat = 1f + 0.03f * Mathf.Sin(ahora * 2.4f);
            var antM = GUI.matrix;
            Transformar(est.center, 0, lat, lat);
            Halo(new Rect(est.x - 20, est.y - 20, est.width + 40, est.height + 40), new Color(0.4f, 0.65f, 1f, 0.35f));
            Icono(est, Ic("estrella"));
            Contorno(new Rect(est.x, est.y + 4, est.width, est.height), "<b>" + nivel + "</b>", new GUIStyle(sGrande) { fontSize = 32, normal = { textColor = Color.white } }, Oscuro, 2f);
            GUI.matrix = antM;
            Contorno(new Rect(est.xMax + 16, est.y + 4, cw - 112, 36), p.NombreJugador, new GUIStyle(sTitulo) { fontSize = 26, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = Crema } }, Oscuro, 1.6f);
            GUI.Label(new Rect(est.xMax + 16, est.y + 40, cw - 112, 20), civ.nombre + " · " + p.Rango, new GUIStyle(sOro) { fontSize = 14, padding = new RectOffset(0, 0, 0, 0) });
            Barra(new Rect(est.xMax + 16, est.y + 64, cw - 112, 26), (xp - xa) / (float)Mathf.Max(1, xb - xa), new Color(0.35f, 0.65f, 1f), "Experiencia " + Texto.Num(xp) + " / " + Texto.Num(xb));

            // la liga
            var lr = new Rect(x0, r.y + 150, cw, 126);
            Dibujar(sTarjeta, lr);
            int liga = p.Liga;
            var li = new Rect(lr.x + 14, lr.y + 8, 110, 110);
            Halo(new Rect(li.x - 14, li.y - 14, li.width + 28, li.height + 28), new Color(1f, 0.85f, 0.45f, 0.25f + 0.1f * Mathf.Sin(ahora * 2f)));
            Foto(li, Ic("liga" + liga), null, false, 0, Mathf.Sin(ahora * 1.7f) * 3f);
            Contorno(new Rect(li.xMax + 14, lr.y + 12, cw - 150, 34), NombreLiga(liga), new GUIStyle(sTitulo) { fontSize = 24, wordWrap = false }, Oscuro, 1.4f);
            Icono(new Rect(li.xMax + 14, lr.y + 48, 30, 30), Ic("copa"));
            Contorno(new Rect(li.xMax + 48, lr.y + 46, 200, 34), "<b>" + p.gloria + "</b> de gloria", new GUIStyle(sTexto) { fontSize = 18, wordWrap = false }, Oscuro, 1.2f);
            var um = Partida.UmbralesGloria;
            bool tope = liga >= um.Length - 1;
            float fg = tope ? 1f : (p.gloria - um[liga]) / (float)(um[liga + 1] - um[liga]);
            Barra(new Rect(li.xMax + 14, lr.y + 86, cw - 160, 24), fg, new Color(0.95f, 0.7f, 0.25f),
                  tope ? "La liga más alta" : "Faltan " + (um[liga + 1] - p.gloria) + " para la " + NombreLiga(liga + 1));

            // las marcas, en baldosas
            var marcas = new List<(string icono, string valor, string nombre)>
            {
                ("espadas", p.victorias.ToString(), "Victorias"),
                ("cerrar", p.derrotas.ToString(), "Derrotas"),
                ("escudo", p.defensasGanadas.ToString(), "Defensas resistidas"),
                ("castillo", p.defensasPerdidas.ToString(), "Defensas perdidas"),
                ("martillo", p.Bases.Sum(bb => bb.edificios.Count(e => !bb.T(e).EsMuro)).ToString(), "Edificios"),
                ("casco", j.Cat.TropasDe(civ, "ciudad").Concat(j.Cat.TropasDe(civ, "puerto")).Count(t => !t.heroe && p.Desbloqueada(t)).ToString(), "Tropas y bestias"),
                ("corona", j.Cat.HeroesDe(civ, "ciudad").Concat(j.Cat.HeroesDe(civ, "puerto")).Count(h => p.Desbloqueada(h)).ToString(), "Héroes"),
                ("libro", p.investigado.Count + "/" + j.Cat.Investigaciones.Count, "Investigaciones"),
            };
            float mw = (cw - 3 * 10) / 4, mh = 96;
            for (int i = 0; i < marcas.Count; i++)
            {
                float k = Entrada(i);
                var mr = new Rect(x0 + (i % 4) * (mw + 10), r.y + 290 + (i / 4) * (mh + 10) + (1f - Rebote(k)) * 20f, mw, mh);
                var antC = GUI.color;
                GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * k);
                Dibujar(sTarjeta, mr);
                Icono(new Rect(mr.x + 10, mr.y + 14, 46, 46), Ic(marcas[i].icono));
                Contorno(new Rect(mr.x + 62, mr.y + 12, mw - 68, 44), "<b>" + marcas[i].valor + "</b>", new GUIStyle(sGrande) { fontSize = 28, alignment = TextAnchor.MiddleLeft, normal = { textColor = Color.white } }, Oscuro, 1.4f);
                GUI.Label(new Rect(mr.x + 8, mr.y + 62, mw - 16, 28), marcas[i].nombre, new GUIStyle(sPeq) { fontSize = 13, alignment = TextAnchor.MiddleCenter, wordWrap = false, clipping = TextClipping.Clip });
                GUI.color = antC;
            }
            // la bonificación de la civilización
            var br = new Rect(x0, r.y + 506, cw, 52);
            Dibujar(sTarjetaPocion, br);
            Icono(new Rect(br.x + 10, br.y + 8, 36, 36), Ic("estrellaOro"));
            GUI.Label(new Rect(br.x + 54, br.y + 2, cw - 64, 48), "<b>" + civ.nombre + ":</b> " + civ.bonificacion.texto, new GUIStyle(sTexto) { fontSize = 14 });
        }

        // ───────────────────────── panel del edificio seleccionado ─────────────────────────

        void PanelEdificio()
        {
            var e = j.Seleccionado;
            if (e == null || Abierto != Panel.Ninguno) { selVisto = null; return; }
            var c = j.Ciudad;
            var t = c.T(e);
            double ahora = Reloj.Ahora;
            if (e != selVisto) { selVisto = e; selDesde = Time.unscaledTime; }
            float k = Rebote(Mathf.Clamp01((Time.unscaledTime - selDesde) / 0.26f));
            float pw = Mathf.Min(1000, W - 360);
            var r = new Rect(W * 0.5f - pw * 0.5f, H - 130 - 172 + (1f - k) * 50f, pw, 164);
            var antC = GUI.color;
            GUI.color = new Color(1, 1, 1, Mathf.Clamp01(k * 2f));
            Caja(r);
            var foto = new Rect(r.x + 10, r.y + 10, 144, 144);
            FondoFoto(foto, new Color(1f, 0.85f, 0.5f), false, 10);
            Foto(new Rect(foto.x + 6, foto.y + 6, foto.width - 12, foto.height - 12), Miniaturas.I?.Edificio(c.Civ, t, Mathf.Max(1, e.nivel)), null, false, 0, Mathf.Sin(Time.unscaledTime * 1.6f) * 2f);
            float x = foto.xMax + 16, derecha = r.xMax - 300;

            // nombre y nivel
            var sNom = new GUIStyle(sTitulo) { fontSize = 22, wordWrap = false };
            float wn = Mathf.Min(derecha - x - 110, sNom.CalcSize(new GUIContent(t.nombre)).x + 6);
            Contorno(new Rect(x, r.y + 8, wn, 32), t.nombre, new GUIStyle(sNom) { clipping = TextClipping.Clip }, Oscuro, 1.4f);
            string nv = e.nivel == 0 ? "en obras" : "Nv " + e.nivel + (e.EnObra ? " → " + (e.nivel + 1) : "");
            float wnv = AnchoChip(nv, 14, false);
            Chip(new Rect(x + wn + 10, r.y + 11, wnv, 26), null, "<b>" + nv + "</b>", 14);

            // datos con icono (en verde, lo que gana al mejorar)
            float cx = x;
            foreach (var d in DatosEdificio(t, Mathf.Max(1, e.nivel), !e.EnObra && e.nivel < t.NivelMaximo).Take(4))
            {
                string txt = d.valor + (d.siguiente != null ? "  <color=#8cf27f>→ " + d.siguiente + "</color>" : "");
                float wc = AnchoChip(Etiquetas.Replace(txt, ""), 14);
                if (cx + wc > derecha - 10) break;
                Chip(new Rect(cx, r.y + 46, wc, 30), d.icono, "<b>" + txt + "</b>", 14);
                cx += wc + 6;
            }
            if (t.categoria == "recurso" && e.nivel > 0)
            {
                string txt = Texto.Num(e.almacenado) + " acumulado";
                float wc = AnchoChip(txt, 13);
                if (cx + wc <= derecha - 10) Chip(new Rect(cx, r.y + 46, wc, 30), Ic("saco"), txt, 13);
            }

            // botones redondos, como los de Clash al tocar un edificio
            var acciones = new List<(string icono, string rotulo, Action hacer, string insignia)> { ("info", "Info", () => AbrirFicha(() => FichaEdificio(t, j.Seleccionado ?? e, c)), null) };
            if (t.categoria == "recurso" && e.nivel > 0) acciones.Add((t.Produce.HasValue ? null : "saco", "Recoger", () => j.Recolectar(e), e.almacenado >= 1 ? Texto.Num(e.almacenado) : null));
            if (t.categoria == "militar" && e.nivel > 0 && (e.tipo == "cuartel" || e.tipo == "guarida" || e.tipo == "astillero")) acciones.Add(("casco", "Entrenar", () => Abierto = Panel.Ejercito, null));
            if (e.tipo == "biblioteca" && e.nivel > 0) acciones.Add(("libro", "Investigar", () => Abierto = Panel.Investigacion, null));
            if (e.tipo == Partida.TipoLaboratorio(c.tipo) && e.nivel > 0) acciones.Add(("yunque", "Mejoras", () => Abierto = Panel.Laboratorio, null));
            if (e.tipo == Partida.TipoAlquimia && e.nivel > 0) acciones.Add(("matraz", "Pociones", () => Abierto = Panel.Alquimia, null));
            if (t.EsCentro && !c.EsPuerto) acciones.Add(("pergamino", "Política", () => Abierto = Panel.Politica, null));
            if (t.EsCentro) acciones.Add(("castillo", "Progreso", () => { baseProgreso = c.tipo; Abierto = Panel.Progreso; }, null));
            acciones.Add(("bota", "Mover", () => j.EmpezarMover(e), null));
            float bx = x + 4;
            foreach (var a in acciones)
            {
                if (bx + 50 > derecha) break;
                var ic = a.icono != null ? Ic(a.icono) : IconoRecurso(t.Produce ?? Recurso.Oro);
                if (BotonRedondo(new Rect(bx, r.y + 86, 50, 50), ic, a.rotulo, null, false, a.insignia)) a.hacer();
                bx += 78;
            }

            // a la derecha: mejorar
            var mr = new Rect(r.xMax - 286, r.y + 14, 270, 140);
            if (e.EnObra)
            {
                double resta = e.finObra - ahora;
                Icono(new Rect(mr.center.x - 30, mr.y + 6, 60, 60), Ic("martillo"));
                Barra(new Rect(mr.x, mr.y + 76, mr.width, 32), (float)(1 - resta / Mathf.Max(1, t.Nivel(e.nivel + 1).tiempo)), new Color(0.45f, 0.85f, 0.3f), "Obras · " + Texto.Tiempo(resta));
            }
            else if (e.nivel < t.NivelMaximo)
            {
                var n = t.Nivel(e.nivel + 1);
                string motivo = c.MotivoNoMejorar(e);
                GUI.Label(new Rect(mr.x, mr.y, mr.width, 20), "Nivel " + (e.nivel + 1) + " · " + Texto.Tiempo(n.tiempo), new GUIStyle(sPeq) { fontSize = 13, alignment = TextAnchor.MiddleCenter });
                if (Boton(new Rect(mr.x, mr.y + 22, mr.width, 56), "Mejorar", motivo == null, sBotonVerde, Ic("flecha"))) j.Mejorar(e);
                CosteYTiempo(new Rect(mr.x, mr.y + 82, mr.width, 24), n.coste, null, 15);
                if (motivo != null && motivo.IndexOf("Falta", StringComparison.Ordinal) < 0)
                    GUI.Label(new Rect(mr.x - 20, mr.y + 106, mr.width + 30, 34), motivo, new GUIStyle(sRojo) { fontSize = 12, alignment = TextAnchor.UpperCenter });
            }
            else
            {
                Icono(new Rect(mr.center.x - 32, mr.y + 14, 64, 64), Ic("corona"));
                Contorno(new Rect(mr.x, mr.y + 82, mr.width, 30), "Nivel máximo", new GUIStyle(sOro) { alignment = TextAnchor.MiddleCenter, fontSize = 18 }, Oscuro, 1.2f);
            }
            if (BotonRedondo(new Rect(r.xMax - 26, r.y - 14, 44, 44), null, null, Ic("cerrar"))) j.Seleccionar(null);
            GUI.color = antC;
        }
    }
}
