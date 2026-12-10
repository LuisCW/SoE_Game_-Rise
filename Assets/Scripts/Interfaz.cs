using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// La interfaz, en IMGUI, diseñada a 1600×900 y escalada a la pantalla. No usa imágenes de fuera: la piel
    /// (botones con relieve, paneles biselados, cintas, estrellas) la genera <see cref="Piel"/> y los iconos son
    /// fotos en 3D de las propias piezas del juego (<see cref="Miniaturas"/>). Letra de títulos: Cinzel (OFL).
    /// </summary>
    public partial class Interfaz : MonoBehaviour
    {
        public static bool RatonSobreUI { get; private set; }

        const float AltoDiseno = 900f;
        public enum Panel { Ninguno, Tienda, Ejercito, Heroes, Investigacion, Politica, Cronica, Laboratorio, Progreso, Alquimia, Perfil }
        public Panel Abierto = Panel.Ninguno;
        Panel panelVisto = Panel.Ninguno;
        float panelDesde;

        Juego j;
        float escala = 1f;
        float W => Screen.width / escala;
        float H => AltoDiseno;
        readonly List<Rect> zonasUI = new List<Rect>();
        bool estilos;
        GUIStyle sPanel, sBoton, sBotonGrande, sBotonSel, sBotonOff, sBotonVerde, sTexto, sTextoC, sTitulo, sGrande, sPeq, sOro, sRojo, sVerde,
                 sTarjeta, sTarjetaSel, sTarjetaOff, sTarjetaPocion, sCinta, sCintaAzul, sSombra, sPildora, sBarra, sRelleno, sEtiquetaBoton;
        Texture2D texFondo, texBlanco, texEscudo, texVignette, texHalo, texEstrella, texEstrellaOff, texDisco;
        Texture2D texRedondo, texRedondoHover, texRedondoRojo, texRedondoOro, texRedondoVerde, texRedondoAzul;
        Texture2D[] texRecurso;
        Font fTitulo;
        string civConfirmar;
        float velocidad = 1f;
        Vector2 scrollTienda, scrollCronica, scrollEjercito, scrollInvestigacion, scrollPolitica, scrollHeroes, scrollLab, scrollProgreso, scrollAlquimia;
        string baseProgreso;
        string categoriaTienda = "todo";
        readonly Dictionary<string, Texture2D> retratos = new Dictionary<string, Texture2D>();
        // números que suben poco a poco y «+N» que flotan al recoger
        readonly double[] mostrado = new double[4];
        readonly double[] ultimo = { -1, -1, -1, -1 };
        readonly List<(int rec, string texto, float t0)> flotantes = new List<(int, string, float)>();
        float resultadoDesde = -1;

        static readonly Color Dorado = new Color(0.98f, 0.8f, 0.36f);
        static readonly Color Crema = new Color(0.96f, 0.92f, 0.84f);
        static readonly Color[] ColorRecurso =
        {
            new Color(0.98f, 0.76f, 0.15f), new Color(0.86f, 0.45f, 0.3f), new Color(0.62f, 0.42f, 0.24f), new Color(0.85f, 0.86f, 0.9f),
        };

        void Awake() { j = GetComponent<Juego>(); }

        // ───────────────────────── estilos ─────────────────────────

        static Texture2D Circulo(Color c, Color borde, int tam = 32)
        {
            var t = new Texture2D(tam, tam, TextureFormat.RGBA32, false) { filterMode = FilterMode.Bilinear, wrapMode = TextureWrapMode.Clamp };
            float r = tam * 0.5f;
            for (int y = 0; y < tam; y++)
                for (int x = 0; x < tam; x++)
                {
                    float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(r, r));
                    var col = d > r ? Color.clear : d > r - 3 ? borde : Color.Lerp(c, Color.white, Mathf.Clamp01((r - d) / r * 0.35f));
                    if (d > r - 1 && d <= r) col.a = r - d;
                    t.SetPixel(x, y, col);
                }
            t.Apply();
            return t;
        }

        GUIStyle Estilo(Texture2D fondo, int tamLetra, Color color, TextAnchor anc = TextAnchor.MiddleLeft, bool negrita = false, RectOffset borde = null)
        {
            var s = new GUIStyle
            {
                font = Visual.Fuente, fontSize = tamLetra, alignment = anc, wordWrap = true, richText = true,
                padding = new RectOffset(8, 8, 4, 4), border = borde ?? new RectOffset(4, 4, 4, 4),
                fontStyle = negrita ? FontStyle.Bold : FontStyle.Normal,
            };
            s.normal.textColor = color;
            s.normal.background = fondo;
            return s;
        }

        GUIStyle EstiloBoton(Piel.Diseno d, int tamLetra, Color texto)
        {
            var normal = Piel.Caja(d, 48, 53, out var borde);
            var hover = Piel.Caja(Piel.Aclarar(d, 0.14f), 48, 53, out _);
            var activo = Piel.Caja(Piel.Apretar(d), 48, 53, out _);
            var s = Estilo(normal, tamLetra, texto, TextAnchor.MiddleCenter, true, borde);
            s.font = fTitulo ?? Visual.Fuente;
            s.wordWrap = false;
            s.padding = new RectOffset(6, 6, 2, 7);
            s.hover.background = hover; s.hover.textColor = Color.white;
            s.active.background = activo; s.active.textColor = Dorado;
            s.contentOffset = Vector2.zero;
            return s;
        }

        void CrearEstilos()
        {
            if (estilos) return;
            estilos = true;
            texBlanco = Texture2D.whiteTexture;
            fTitulo = Resources.Load<Font>("Fuentes/Cinzel");

            // paneles y tarjetas
            var dPanel = new Piel.Diseno
            {
                arriba = new Color(0.2f, 0.16f, 0.12f), abajo = new Color(0.1f, 0.08f, 0.065f), radio = 16, borde = 3,
                bordeArriba = new Color(1f, 0.88f, 0.55f), bordeAbajo = new Color(0.58f, 0.4f, 0.16f),
                contorno = new Color(0.05f, 0.03f, 0.02f), grosorContorno = 2, brillo = 0.06f, alfa = 0.97f,
            };
            var panel = Piel.Caja(dPanel, 96, 96, out var bPanel);
            var dTarjeta = new Piel.Diseno
            {
                arriba = new Color(0.27f, 0.21f, 0.16f), abajo = new Color(0.16f, 0.125f, 0.095f), radio = 11, borde = 1.6f,
                bordeArriba = new Color(0.66f, 0.52f, 0.3f), bordeAbajo = new Color(0.36f, 0.26f, 0.14f),
                contorno = new Color(0.05f, 0.035f, 0.025f), grosorContorno = 1.4f, brillo = 0.1f, alfa = 1,
            };
            var tarjeta = Piel.Caja(dTarjeta, 64, 64, out var bTarjeta);
            var dSel = dTarjeta;
            dSel.arriba = new Color(0.38f, 0.28f, 0.13f); dSel.abajo = new Color(0.22f, 0.15f, 0.07f); dSel.borde = 3;
            dSel.bordeArriba = new Color(1f, 0.93f, 0.6f); dSel.bordeAbajo = new Color(0.85f, 0.6f, 0.22f); dSel.brillo = 0.16f;
            var tarjetaSel = Piel.Caja(dSel, 64, 64, out var bSel);
            var dOff = dTarjeta;
            dOff.arriba = new Color(0.17f, 0.16f, 0.15f); dOff.abajo = new Color(0.11f, 0.105f, 0.1f);
            dOff.bordeArriba = new Color(0.36f, 0.34f, 0.32f); dOff.bordeAbajo = new Color(0.22f, 0.21f, 0.2f); dOff.brillo = 0.04f;
            var tarjetaOff = Piel.Caja(dOff, 64, 64, out var bOff);
            var dPoc = dTarjeta;
            dPoc.arriba = new Color(0.3f, 0.17f, 0.38f); dPoc.abajo = new Color(0.16f, 0.08f, 0.22f);
            dPoc.bordeArriba = new Color(0.86f, 0.7f, 1f); dPoc.bordeAbajo = new Color(0.45f, 0.28f, 0.6f);
            var tarjetaPoc = Piel.Caja(dPoc, 64, 64, out var bPoc);
            var dPildora = new Piel.Diseno
            {
                arriba = new Color(0.12f, 0.1f, 0.08f), abajo = new Color(0.06f, 0.05f, 0.04f), radio = 14, borde = 1.6f,
                bordeArriba = new Color(0.85f, 0.7f, 0.4f), bordeAbajo = new Color(0.45f, 0.32f, 0.15f),
                contorno = new Color(0, 0, 0), grosorContorno = 1.2f, brillo = 0.08f, alfa = 0.9f,
            };
            var pildora = Piel.Caja(dPildora, 48, 48, out var bPildora);
            var dBarra = new Piel.Diseno
            {
                arriba = new Color(0.03f, 0.025f, 0.02f), abajo = new Color(0.1f, 0.085f, 0.07f), radio = 7, borde = 1,
                bordeArriba = new Color(0.05f, 0.04f, 0.03f), bordeAbajo = new Color(0.4f, 0.32f, 0.2f),
                contorno = new Color(0, 0, 0, 1), grosorContorno = 1, brillo = 0, alfa = 0.9f,
            };
            var barra = Piel.Caja(dBarra, 32, 24, out var bBarra);
            var dRelleno = new Piel.Diseno
            {
                arriba = new Color(1f, 1f, 1f), abajo = new Color(0.62f, 0.62f, 0.62f), radio = 6, borde = 0,
                bordeArriba = Color.white, bordeAbajo = Color.white, contorno = new Color(0.25f, 0.25f, 0.25f), grosorContorno = 0.8f, brillo = 0.45f, alfa = 1,
            };
            var relleno = Piel.Caja(dRelleno, 28, 20, out var bRelleno);
            var sombra = Piel.Sombra(96, 18, 14, out var bSombra);
            var cinta = Piel.Cinta(256, 72, new Color(0.78f, 0.17f, 0.11f), new Color(0.44f, 0.07f, 0.04f), new Color(1f, 0.84f, 0.42f), out var bCinta);
            var cintaAzul = Piel.Cinta(256, 72, new Color(0.25f, 0.42f, 0.75f), new Color(0.1f, 0.18f, 0.42f), new Color(1f, 0.84f, 0.42f), out _);

            sPanel = Estilo(panel, 15, Crema, TextAnchor.UpperLeft, false, bPanel);
            sTarjeta = Estilo(tarjeta, 15, Crema, TextAnchor.UpperLeft, false, bTarjeta);
            sTarjetaSel = Estilo(tarjetaSel, 15, Crema, TextAnchor.UpperLeft, false, bSel);
            sTarjetaOff = Estilo(tarjetaOff, 15, Crema, TextAnchor.UpperLeft, false, bOff);
            sTarjetaPocion = Estilo(tarjetaPoc, 15, Crema, TextAnchor.UpperLeft, false, bPoc);
            sPildora = Estilo(pildora, 15, Crema, TextAnchor.MiddleLeft, false, bPildora);
            sBarra = Estilo(barra, 13, Color.white, TextAnchor.MiddleCenter, true, bBarra);
            sRelleno = Estilo(relleno, 13, Color.white, TextAnchor.MiddleCenter, true, bRelleno);
            sSombra = Estilo(sombra, 13, Color.white, TextAnchor.MiddleCenter, false, bSombra);
            sCinta = Estilo(cinta, 26, Color.white, TextAnchor.MiddleCenter, true, bCinta);
            sCinta.font = fTitulo ?? Visual.Fuente; sCinta.wordWrap = false; sCinta.padding = new RectOffset(bCinta.left, bCinta.right, 0, 3);
            sCintaAzul = new GUIStyle(sCinta); sCintaAzul.normal.background = cintaAzul;

            // botones: piedra y oro (normal), rojo (atacar), verde (confirmar), dorado (elegido), gris (apagado)
            sBoton = EstiloBoton(Piel.Boton(new Color(0.55f, 0.42f, 0.27f), new Color(0.33f, 0.23f, 0.13f), new Color(0.17f, 0.11f, 0.06f)), 15, Crema);
            sBotonGrande = EstiloBoton(Piel.Boton(new Color(0.95f, 0.36f, 0.2f), new Color(0.62f, 0.12f, 0.06f), new Color(0.32f, 0.05f, 0.02f)), 21, Color.white);
            sBotonVerde = EstiloBoton(Piel.Boton(new Color(0.55f, 0.82f, 0.3f), new Color(0.24f, 0.5f, 0.12f), new Color(0.11f, 0.27f, 0.05f)), 15, Color.white);
            sBotonSel = EstiloBoton(Piel.Boton(new Color(1f, 0.86f, 0.42f), new Color(0.82f, 0.55f, 0.16f), new Color(0.45f, 0.28f, 0.06f)), 15, new Color(0.25f, 0.13f, 0.03f));
            sBotonSel.hover.textColor = new Color(0.2f, 0.1f, 0.02f);
            var dGris = Piel.Boton(new Color(0.36f, 0.35f, 0.34f), new Color(0.22f, 0.21f, 0.2f), new Color(0.12f, 0.12f, 0.12f), 11, 0.2f);
            dGris.bordeArriba = new Color(0.6f, 0.58f, 0.55f); dGris.bordeAbajo = new Color(0.32f, 0.3f, 0.28f);
            sBotonOff = EstiloBoton(dGris, 15, new Color(0.68f, 0.66f, 0.62f));
            sBotonOff.hover = sBotonOff.normal; sBotonOff.active = sBotonOff.normal;
            sEtiquetaBoton = new GUIStyle { font = fTitulo ?? Visual.Fuente, fontSize = 13, fontStyle = FontStyle.Bold, alignment = TextAnchor.MiddleCenter, richText = true, wordWrap = false };
            sEtiquetaBoton.normal.textColor = Color.white;

            sTexto = Estilo(null, 15, Crema);
            sTextoC = Estilo(null, 15, Crema, TextAnchor.MiddleCenter);
            sTitulo = Estilo(null, 22, Dorado, TextAnchor.MiddleLeft, true);
            sTitulo.font = fTitulo ?? Visual.Fuente;
            sGrande = Estilo(null, 46, Dorado, TextAnchor.MiddleCenter, true);
            sGrande.font = fTitulo ?? Visual.Fuente;
            sPeq = Estilo(null, 13, new Color(0.84f, 0.8f, 0.72f));
            sOro = Estilo(null, 15, Dorado, TextAnchor.MiddleLeft, true);
            sRojo = Estilo(null, 14, new Color(1f, 0.48f, 0.4f));
            sVerde = Estilo(null, 15, new Color(0.6f, 0.96f, 0.52f), TextAnchor.MiddleLeft, true);

            // botones redondos del HUD
            texRedondo = Piel.Circulo(128, new Color(0.5f, 0.38f, 0.24f), new Color(0.26f, 0.18f, 0.1f), new Color(1f, 0.9f, 0.6f), new Color(0.6f, 0.42f, 0.16f), 3, 7, new Color(0.14f, 0.09f, 0.05f));
            texRedondoHover = Piel.Circulo(128, new Color(0.62f, 0.49f, 0.32f), new Color(0.34f, 0.24f, 0.14f), new Color(1f, 0.95f, 0.75f), new Color(0.7f, 0.5f, 0.2f), 3, 7, new Color(0.14f, 0.09f, 0.05f));
            texRedondoRojo = Piel.Circulo(160, new Color(0.98f, 0.38f, 0.2f), new Color(0.6f, 0.1f, 0.05f), new Color(1f, 0.9f, 0.55f), new Color(0.7f, 0.45f, 0.15f), 4, 9, new Color(0.3f, 0.04f, 0.02f));
            texRedondoOro = Piel.Circulo(160, new Color(1f, 0.84f, 0.4f), new Color(0.78f, 0.5f, 0.14f), new Color(1f, 0.96f, 0.75f), new Color(0.6f, 0.38f, 0.1f), 4, 9, new Color(0.4f, 0.24f, 0.05f));
            texRedondoVerde = Piel.Circulo(64, new Color(0.55f, 0.85f, 0.3f), new Color(0.22f, 0.5f, 0.1f), new Color(1f, 0.95f, 0.7f), new Color(0.4f, 0.5f, 0.2f), 2, 4, new Color(0.1f, 0.25f, 0.05f));
            texRedondoAzul = Piel.Circulo(128, new Color(0.38f, 0.62f, 0.95f), new Color(0.14f, 0.3f, 0.62f), new Color(0.9f, 0.95f, 1f), new Color(0.3f, 0.4f, 0.6f), 3, 7, new Color(0.06f, 0.12f, 0.3f));
            texHalo = Piel.Halo();
            texEstrella = Piel.Estrella(96, new Color(1f, 0.92f, 0.45f), new Color(0.95f, 0.6f, 0.1f), new Color(0.55f, 0.3f, 0.02f));
            texEstrellaOff = Piel.Estrella(96, new Color(0.38f, 0.36f, 0.34f), new Color(0.22f, 0.21f, 0.2f), new Color(0.1f, 0.1f, 0.1f));
            texDisco = Circulo(Color.white, Color.white, 64);

            texFondo = Resources.Load<Texture2D>("Imagenes/Fondo");
            texRecurso = new[]
            {
                Circulo(new Color(0.95f, 0.72f, 0.15f), new Color(0.6f, 0.42f, 0.08f)),
                Circulo(new Color(0.78f, 0.45f, 0.28f), new Color(0.45f, 0.22f, 0.1f)),
                Circulo(new Color(0.55f, 0.36f, 0.2f), new Color(0.3f, 0.18f, 0.08f)),
                Circulo(new Color(0.92f, 0.92f, 0.9f), new Color(0.55f, 0.55f, 0.55f)),
            };
            texEscudo = Circulo(new Color(0.55f, 0.15f, 0.12f), Dorado);
            texVignette = Piel.Degradado(new Color(0.05f, 0.04f, 0.03f, 0.35f), new Color(0.05f, 0.04f, 0.03f, 0.95f));

            // barras de desplazamiento a juego (la piel de Unity por defecto es gris)
            var sk = GUI.skin;
            var guia = Piel.Caja(new Piel.Diseno
            {
                arriba = new Color(0.05f, 0.04f, 0.03f), abajo = new Color(0.1f, 0.08f, 0.06f), radio = 6, borde = 1,
                bordeArriba = new Color(0.04f, 0.03f, 0.02f), bordeAbajo = new Color(0.35f, 0.27f, 0.16f), contorno = Color.black, grosorContorno = 1, alfa = 0.85f,
            }, 16, 32, out var bGuia);
            var pomo = Piel.Caja(Piel.Boton(new Color(0.85f, 0.66f, 0.36f), new Color(0.55f, 0.38f, 0.17f), new Color(0.3f, 0.2f, 0.08f), 5, 0.4f), 14, 32, out var bPomo);
            sk.verticalScrollbar.normal.background = guia; sk.verticalScrollbar.border = bGuia; sk.verticalScrollbar.fixedWidth = 14;
            sk.verticalScrollbarThumb.normal.background = pomo; sk.verticalScrollbarThumb.border = bPomo; sk.verticalScrollbarThumb.fixedWidth = 14;
            sk.horizontalScrollbar.normal.background = guia; sk.horizontalScrollbar.border = bGuia; sk.horizontalScrollbar.fixedHeight = 14;
            sk.horizontalScrollbarThumb.normal.background = pomo; sk.horizontalScrollbarThumb.border = bPomo; sk.horizontalScrollbarThumb.fixedHeight = 14;
        }

        // ───────────────────────── utilidades ─────────────────────────

        Rect Registrar(Rect r) { zonasUI.Add(r); return r; }

        void Caja(Rect r, GUIStyle s = null)
        {
            Registrar(r);
            if (Event.current.type == EventType.Repaint && (s == null || s == sPanel))
                sSombra.Draw(new Rect(r.x - 10, r.y - 4, r.width + 20, r.height + 20), false, false, false, false);
            GUI.Box(r, GUIContent.none, s ?? sPanel);
        }

        static readonly Regex Etiquetas = new Regex("<color=[^>]*>|</color>");

        /// <summary>Texto con sombra (se lee sobre cualquier fondo).</summary>
        void Sombreado(Rect r, string texto, GUIStyle s, float dist = 1.6f)
        {
            if (Event.current.type == EventType.Repaint)
            {
                var sombra = new GUIStyle(s);
                sombra.normal.textColor = new Color(0, 0, 0, 0.75f);
                var limpio = Etiquetas.Replace(texto, "");
                GUI.Label(new Rect(r.x + dist * 0.6f, r.y + dist, r.width, r.height), limpio, sombra);
            }
            GUI.Label(r, texto, s);
        }

        /// <summary>
        /// Botón con relieve: la cara se hunde al apretarlo (y el texto baja con ella), letras con contorno, icono opcional
        /// y, en los botones principales (verde y rojo), un destello que los cruza de vez en cuando.
        /// </summary>
        bool Boton(Rect r, string texto, bool activo = true, GUIStyle s = null, Texture2D icono = null)
        {
            Registrar(r);
            var st = !activo ? sBotonOff : s ?? sBoton;
            var ev = Event.current;
            bool encima = activo && r.Contains(ev.mousePosition);
            bool apretado = encima && Input.GetMouseButton(0);
            if (encima && ev.type == EventType.Repaint) Halo(new Rect(r.x - 16, r.y - 14, r.width + 32, r.height + 30), new Color(1f, 0.85f, 0.5f, 0.3f));
            bool clic = GUI.Button(r, GUIContent.none, st);
            if (ev.type == EventType.Repaint)
            {
                bool principal = activo && (st.normal.background == sBotonGrande.normal.background || st.normal.background == sBotonVerde.normal.background);
                if (principal && !apretado) Brillo(r);
                bool claro = st.normal.background == sBotonSel.normal.background || st == sBotonOff;
                var et = new GUIStyle(sEtiquetaBoton) { fontSize = st.fontSize, wordWrap = r.height > 50 && icono == null };
                et.normal.textColor = encima ? st.hover.textColor : st.normal.textColor;
                // apretado, la cara baja lo que medía el labio: el texto baja con ella
                float baja = apretado ? Mathf.Min(5f, r.height * 0.1f) : 0f;
                var area = new Rect(r.x + 5, r.y - 2 + baja, r.width - 10, r.height - 5);
                if (icono != null)
                {
                    float tam = Mathf.Min(r.height - 12, 34);
                    float tw = string.IsNullOrEmpty(texto) ? 0 : et.CalcSize(new GUIContent(texto)).x;
                    float total = tam + (tw > 0 ? 6 + tw : 0);
                    float x0 = Mathf.Max(r.x + 6, r.center.x - total / 2);
                    var antC = GUI.color;
                    if (!activo) GUI.color = new Color(0.6f, 0.6f, 0.6f, antC.a);
                    GUI.DrawTexture(new Rect(x0, area.center.y - tam / 2 - 1, tam, tam), icono, ScaleMode.ScaleToFit);
                    GUI.color = antC;
                    area = new Rect(x0 + tam + 6, area.y, r.xMax - 6 - (x0 + tam + 6), area.height);
                    et.alignment = TextAnchor.MiddleLeft;
                }
                Contorno(area, texto, et, claro ? new Color(1f, 0.95f, 0.8f, 0.35f) : new Color(0.12f, 0.05f, 0.02f, 0.92f), claro ? 0.8f : 1.6f);
            }
            return clic && activo;
        }

        void Rellenar(Rect r, Color c)
        {
            var ant = GUI.color;
            GUI.color = new Color(c.r, c.g, c.b, c.a * ant.a);
            GUI.DrawTexture(r, texBlanco);
            GUI.color = ant;
        }

        void Dibujar(GUIStyle s, Rect r, Color? tinte = null)
        {
            if (Event.current.type != EventType.Repaint) return;
            var ant = GUI.backgroundColor;
            if (tinte.HasValue) GUI.backgroundColor = tinte.Value;
            s.Draw(r, false, false, false, false);
            GUI.backgroundColor = ant;
        }

        void Barra(Rect r, float frac, Color c, string texto = null)
        {
            Dibujar(sBarra, r);
            frac = Mathf.Clamp01(frac);
            if (frac > 0.001f)
            {
                float w = Mathf.Max(Mathf.Min(r.height - 2, r.width - 2), (r.width - 2) * frac);
                Dibujar(sRelleno, new Rect(r.x + 1, r.y + 1, w, r.height - 2), c);
            }
            if (texto != null) Sombreado(r, texto, new GUIStyle(sTextoC) { fontStyle = FontStyle.Bold, fontSize = Mathf.Clamp(Mathf.RoundToInt(r.height * 0.55f), 11, 16) });
        }

        void Icono(Rect r, Texture2D t) { if (t != null) GUI.DrawTexture(r, t, ScaleMode.ScaleToFit); }

        /// <summary>Icono 3D de un recurso (o el círculo de color mientras se fotografía).</summary>
        Texture2D IconoRecurso(Recurso r) => Miniaturas.I?.Recurso(r) ?? texRecurso[(int)r];

        void Halo(Rect r, Color c)
        {
            if (Event.current.type != EventType.Repaint) return;
            var ant = GUI.color;
            GUI.color = new Color(c.r, c.g, c.b, c.a * ant.a);
            GUI.DrawTexture(r, texHalo);
            GUI.color = ant;
        }

        /// <summary>Insignia (pastilla redonda con un número) que late un poco para llamar la atención.</summary>
        void Insignia(Vector2 centro, string texto, Color color, bool late = true)
        {
            var st = new GUIStyle(sTextoC) { fontSize = 13, fontStyle = FontStyle.Bold, padding = new RectOffset(0, 0, 0, 1), wordWrap = false };
            float alto = 24, ancho = Mathf.Max(alto, st.CalcSize(new GUIContent(texto)).x + 12);
            var antM = GUI.matrix;
            if (late) { float s = 1f + 0.07f * Mathf.Sin(Time.unscaledTime * 4.5f); Transformar(centro, 0, s, s); }
            var r = new Rect(centro.x - ancho / 2, centro.y - alto / 2, ancho, alto);
            Redondo(new Rect(r.x - 2, r.y - 2, r.width + 4, r.height + 4), new Color(0.08f, 0.04f, 0.02f), (alto + 4) / 2);
            Redondo(r, color, alto / 2);
            Redondo(new Rect(r.x + 3, r.y + 2, r.width - 6, r.height * 0.45f), new Color(1, 1, 1, 0.28f), alto * 0.22f);
            Contorno(r, texto, st, new Color(0.1f, 0.04f, 0.02f, 0.85f), 1f);
            GUI.matrix = antM;
        }

        /// <summary>
        /// Botón redondo con icono y rótulo debajo (como los del HUD de Clash): crece al pasar el ratón, se encoge al
        /// apretarlo, el icono se mece y puede girar (<paramref name="giro"/>) o latir (<paramref name="latido"/>).
        /// </summary>
        bool BotonRedondo(Rect r, Texture2D icono, string rotulo, Texture2D fondo = null, bool elegido = false, string insignia = null, bool activo = true,
                          float giro = 0, bool latido = false)
        {
            Registrar(new Rect(r.x, r.y, r.width, r.height + 18));
            var ev = Event.current;
            bool encima = activo && r.Contains(ev.mousePosition);
            bool apretado = encima && Input.GetMouseButton(0);
            float t = Time.unscaledTime;
            float s = apretado ? 0.92f : encima ? 1.08f : 1f;
            if (latido && !encima) s *= 1f + 0.05f * (0.5f + 0.5f * Mathf.Sin(t * 5f));
            var rr = new Rect(r.center.x - r.width * s / 2, r.center.y - r.height * s / 2, r.width * s, r.height * s);
            if (ev.type == EventType.Repaint)
            {
                if (elegido || encima) Halo(new Rect(rr.x - rr.width * 0.3f, rr.y - rr.height * 0.3f, rr.width * 1.6f, rr.height * 1.6f), new Color(1f, 0.85f, 0.45f, elegido ? 0.55f : 0.35f));
                else if (latido) Halo(new Rect(rr.x - rr.width * 0.3f, rr.y - rr.height * 0.3f, rr.width * 1.6f, rr.height * 1.6f), new Color(0.6f, 1f, 0.45f, 0.18f + 0.14f * Mathf.Sin(t * 5f)));
                var ant = GUI.color;
                if (!activo) GUI.color = new Color(0.5f, 0.5f, 0.5f, ant.a);
                GUI.DrawTexture(rr, fondo ?? (encima ? texRedondoHover : texRedondo));
                if (icono != null)
                {
                    float m = rr.width * 0.15f;
                    float vaiven = encima ? Mathf.Sin(t * 7f) * rr.height * 0.03f : 0f;
                    var ri = new Rect(rr.x + m, rr.y + m * 0.75f + vaiven, rr.width - 2 * m, rr.height - 2 * m);
                    var antM = GUI.matrix;
                    float ang = giro + (encima ? Mathf.Sin(t * 9f) * 4f : 0f);
                    if (Mathf.Abs(ang) > 0.01f) Transformar(ri.center, ang, 1, 1);
                    GUI.DrawTexture(ri, icono, ScaleMode.ScaleToFit);
                    GUI.matrix = antM;
                }
                GUI.color = ant;
            }
            bool clic = GUI.Button(r, GUIContent.none, GUIStyle.none);
            if (!string.IsNullOrEmpty(rotulo))
            {
                var et = new GUIStyle(sEtiquetaBoton) { fontSize = r.width >= 100 ? 17 : 12 };
                float rw = Mathf.Max(r.width + 22, et.CalcSize(new GUIContent(rotulo)).x + 18);
                var rl = new Rect(r.center.x - rw / 2, r.yMax - 8, rw, r.width >= 100 ? 30 : 22);
                Dibujar(sPildora, rl);
                Contorno(rl, rotulo, et, new Color(0.1f, 0.05f, 0.02f, 0.9f), 1.2f);
            }
            if (!string.IsNullOrEmpty(insignia)) Insignia(new Vector2(rr.xMax - rr.width * 0.12f, rr.y + rr.height * 0.12f), insignia, new Color(0.85f, 0.15f, 0.1f));
            return clic && activo;
        }

        /// <summary>Un coste con los iconos de cada recurso; en rojo lo que falta. Devuelve el ancho usado.</summary>
        float Coste(Rect r, Costo c, int tam = 14, bool centrado = false)
        {
            if (c == null || c.Vacio) { GUI.Label(r, "gratis", new GUIStyle(sVerde) { fontSize = tam }); return 40; }
            var s = new GUIStyle(sTexto) { fontSize = tam, fontStyle = FontStyle.Bold, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
            float icono = tam + 6;
            var partes = new List<(Recurso r, string txt, float w)>();
            foreach (Recurso rec in System.Enum.GetValues(typeof(Recurso)))
            {
                if (c[rec] <= 0) continue;
                string txt = Texto.Num(c[rec]);
                partes.Add((rec, txt, s.CalcSize(new GUIContent(txt)).x));
            }
            float total = partes.Sum(p => icono + 2 + p.w + 10) - 10;
            float x = centrado ? r.center.x - total / 2 : r.x;
            foreach (var p in partes)
            {
                Icono(new Rect(x, r.center.y - icono / 2, icono, icono), IconoRecurso(p.r));
                x += icono + 2;
                s.normal.textColor = j.Partida.Cantidad(p.r) < c[p.r] ? new Color(1f, 0.45f, 0.38f) : Crema;
                GUI.Label(new Rect(x, r.y, p.w + 4, r.height), p.txt, s);
                x += p.w + 10;
            }
            return total;
        }

        /// <summary>
        /// Retrato de un héroe. Primero busca «Retratos/&lt;id&gt;.png» junto al juego (así se pueden añadir sin recompilar)
        /// y luego Assets/Resources/Retratos. Si no hay, null: se dibuja el marco vacío.
        /// </summary>
        public Texture2D Retrato(string id)
        {
            if (retratos.TryGetValue(id, out var t)) return t;
            t = null;
            try
            {
                string ruta = System.IO.Path.Combine(Application.dataPath, "..", "Retratos", id + ".png");
                if (System.IO.File.Exists(ruta))
                {
                    t = new Texture2D(2, 2, TextureFormat.RGBA32, false);
                    if (!t.LoadImage(System.IO.File.ReadAllBytes(ruta))) t = null;
                }
            }
            catch { t = null; }
            if (t == null) t = Resources.Load<Texture2D>("Retratos/" + id);
            retratos[id] = t;
            return t;
        }

        /// <summary>Marco dorado con el retrato del héroe, o vacío («retrato pendiente») si aún no tiene imagen.</summary>
        void MarcoRetrato(Rect r, TipoTropa h, bool apagado = false)
        {
            Dibujar(sTarjetaSel, r);
            var dentro = new Rect(r.x + 4, r.y + 4, r.width - 8, r.height - 8);
            Rellenar(dentro, new Color(0.13f, 0.1f, 0.08f));
            var tex = Retrato(h.id);
            if (tex != null)
            {
                var ant = GUI.color;
                if (apagado) GUI.color = new Color(0.45f, 0.45f, 0.45f);
                GUI.DrawTexture(dentro, tex, ScaleMode.ScaleAndCrop);
                GUI.color = ant;
            }
            else
            {
                var m = Miniaturas.I?.Tropa(j.Partida != null ? j.Partida.Civ : j.Cat.Civs[0], h);
                if (m != null)
                {
                    var ant = GUI.color;
                    GUI.color = new Color(1, 1, 1, 0.35f);
                    GUI.DrawTexture(dentro, m, ScaleMode.ScaleToFit);
                    GUI.color = ant;
                }
                GUI.Label(dentro, "<size=11><color=#b5a88f>Retrato\npendiente</color></size>", new GUIStyle(sTextoC) { alignment = TextAnchor.LowerCenter });
            }
        }

        static string Hex(Color c) => ColorUtility.ToHtmlStringRGB(c);

        string Rojo(string s) => "<color=#ff7a66>" + s + "</color>";

        /// <summary>Un coste en texto: «1.200 oro · 300 mármol», en rojo lo que falta.</summary>
        string CosteTxt(Costo c)
        {
            if (c == null || c.Vacio) return "gratis";
            var p = new List<string>();
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso)))
            {
                if (c[r] <= 0) continue;
                string s = "<b>" + Texto.Num(c[r]) + "</b> " + Texto.Recurso(r);
                p.Add(j.Partida.Cantidad(r) < c[r] ? Rojo(s) : s);
            }
            return string.Join(" · ", p);
        }

        static string CosteTxtPlano(Costo c)
        {
            if (c == null || c.Vacio) return "gratis";
            var p = new List<string>();
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso))) if (c[r] > 0) p.Add(Texto.Num(c[r]) + " " + Texto.Recurso(r));
            return string.Join(" · ", p);
        }

        static float Rebote(float t)
        {
            // «ease out back»: se pasa un poco y vuelve
            const float c1 = 1.70158f, c3 = c1 + 1f;
            t = Mathf.Clamp01(t) - 1f;
            return 1f + c3 * t * t * t + c1 * t * t;
        }

        // ───────────────────────── OnGUI ─────────────────────────

        void OnGUI()
        {
            CrearEstilos();
            escala = Screen.height / AltoDiseno;
            GUI.matrix = Matrix4x4.Scale(new Vector3(escala, escala, 1));
            if (Event.current.type == EventType.Layout) zonasUI.Clear();
            if (Abierto != panelVisto)
            {
                panelVisto = Abierto;
                panelDesde = tarjetasDesde = Time.unscaledTime;
                fichaFuente = null;
                if (Abierto == Panel.Progreso) centrarProgreso = true;
            }
            if (j.Modo != Modo.Ciudad) fichaFuente = null;
            if (j.Modo != Modo.Resultado) resultadoDesde = -1;
            else if (resultadoDesde < 0) resultadoDesde = Time.unscaledTime;

            switch (j.Modo)
            {
                case Modo.Menu: Menu(); break;
                case Modo.Ciudad:
                    // con una ficha abierta, los clics y las teclas solo le llegan a ella (lo de debajo solo se pinta)
                    if (fichaFuente == null || Event.current.type == EventType.Repaint) { BarrasObra(); HudCiudad(); PanelEdificio(); PanelAbierto(); }
                    DibujarFicha();
                    break;
                case Modo.Colocando: HudCiudad(); Colocacion(); break;
                case Modo.Batalla: HudBatalla(); break;
                case Modo.Resultado: HudBatalla(); ResultadoBatalla(); break;
            }
            Avisos();

            if (Event.current.type == EventType.Repaint)
            {
                var m = new Vector2(Input.mousePosition.x / escala, (Screen.height - Input.mousePosition.y) / escala);
                RatonSobreUI = zonasUI.Any(z => z.Contains(m)) || j.Modo == Modo.Menu || j.Modo == Modo.Resultado ||
                               (j.Modo == Modo.Ciudad && Abierto != Panel.Ninguno);
            }
        }

        /// <summary>Los avisos, como tarjetas que bajan desde arriba y se desvanecen.</summary>
        void Avisos()
        {
            if (j.Modo == Modo.Menu) return;
            // con un panel abierto, solo el último y entre la ventana y la fila de botones (así no tapa el título)
            bool panel = j.Modo == Modo.Ciudad && (Abierto != Panel.Ninguno || fichaFuente != null);
            float y = panel ? H - 146 : j.Modo == Modo.Batalla || j.Modo == Modo.Resultado ? 126 : 70;
            var s = new GUIStyle(sTextoC) { fontSize = 16, fontStyle = FontStyle.Bold };
            int desde = panel ? Mathf.Max(0, j.Avisos.Count - 1) : 0;
            float ahora = Time.unscaledTime;
            for (int i = j.Avisos.Count - 1; i >= desde; i--)
            {
                var (texto, hasta) = j.Avisos[i];
                float vida = ahora - (hasta - 3.5f);
                float entra = Mathf.Clamp01(vida / 0.25f), sale = Mathf.Clamp01((hasta - ahora) / 0.5f);
                float w = Mathf.Min(680, s.CalcSize(new GUIContent(texto)).x + 60);
                var r = new Rect(W * 0.5f - w / 2, y - (1f - Rebote(entra)) * 30f, w, 38);
                var ant = GUI.color;
                GUI.color = new Color(1, 1, 1, Mathf.Min(entra, sale));
                Dibujar(sPildora, r);
                Sombreado(r, texto, s);
                GUI.color = ant;
                y += 42;
            }
        }

        // ───────────────────────── menú ─────────────────────────

        void Menu()
        {
            // con la ficha de una civilización abierta, lo de debajo solo se pinta (los clics son para la ficha)
            if (civFicha == null || Event.current.type == EventType.Repaint)
            {
                if (texFondo != null)
                {
                    float asp = (float)texFondo.width / texFondo.height;
                    float w = Mathf.Max(W, H * asp), h = w / asp;
                    GUI.DrawTexture(new Rect((W - w) * 0.5f, (H - h) * 0.5f, w, h), texFondo);
                }
                GUI.DrawTexture(new Rect(0, 0, W, H), texVignette);
                Halo(new Rect(W * 0.5f - 420, -60, 840, 220), new Color(1f, 0.8f, 0.4f, 0.25f));
                Sombreado(new Rect(0, 20, W, 70), "SOMBRAS DE UN IMPERIO", new GUIStyle(sGrande) { fontSize = 56 }, 3f);
                Sombreado(new Rect(0, 86, W, 30), "DOMINIOS DE ASTERRA", new GUIStyle(sGrande) { fontSize = 22, normal = { textColor = Crema } }, 1.5f);
                bool cuenta = Nube.PideCuenta || Nube.Sincronizando;
                GUI.Label(new Rect(0, 114, W, 24), cuenta ? "Entra con tu cuenta o crea una: tu progreso se guardará en la nube"
                          : "Elige una civilización: pulsa su tarjeta para conocer su historia, o funda su ciudad", new GUIStyle(sTextoC) { fontSize = 15 });

                if (cuenta) { civFicha = null; PanelCuenta(); }
                else { TarjetasCivilizaciones(); PlacaCuenta(); }

                GUI.Label(new Rect(20, H - 46, W - 420, 24),
                    "Arrastra para mover la cámara · rueda: zoom · clic derecho o Q/E: girar · WASD: desplazar · M: música · Esc: cancelar", sPeq);
                GUI.Label(new Rect(20, H - 24, W - 420, 20),
                    "<size=11><color=#a89c86>Iconos: game-icons.net (Lorc, Delapouite), CC BY 3.0 · Fuentes: Cinzel y Alegreya Sans (SIL OFL)</color></size>", sPeq);
                if (BotonRedondo(new Rect(W - 140, H - 70, 50, 50), Miniaturas.I?.Objeto("nota"), null, null, !j.Silencio)) j.Silencio = !j.Silencio;
                if (Boton(new Rect(W - 80, H - 62, 70, 40), "Salir")) Application.Quit();
            }
            FichaCivilizacion();
        }

        // ───────────────────────── base (ciudad o puerto) ─────────────────────────

        void HudCiudad()
        {
            var c = j.Ciudad;
            var p = j.Partida;
            var civ = c.Civ;
            var mini = Miniaturas.I;
            double ahora = Reloj.Ahora;

            // ── arriba a la izquierda: el perfil, como en Clash (estrella con el nivel, nombre y experiencia; liga y gloria) ──
            var oscuro = new Color(0.1f, 0.05f, 0.02f, 0.92f);
            var zonaPerfil = new Rect(4, 2, 352, 126);
            bool sobrePerfil = j.Modo == Modo.Ciudad && zonaPerfil.Contains(Event.current.mousePosition);
            if (sobrePerfil) Halo(new Rect(zonaPerfil.x - 20, zonaPerfil.y - 10, zonaPerfil.width + 40, zonaPerfil.height + 20), new Color(0.5f, 0.7f, 1f, 0.2f));
            int nivelJ = p.NivelJugador, xp = p.Experiencia, xa = Partida.XpPara(nivelJ), xb = Partida.XpPara(nivelJ + 1);
            var placa = new Rect(48, 12, 300, 58);
            Caja(placa, sPildora);
            Contorno(new Rect(placa.x + 38, placa.y + 3, 254, 26), p.NombreJugador,
                     new GUIStyle(sTitulo) { fontSize = 17, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = Crema } }, oscuro, 1.2f);
            Barra(new Rect(placa.x + 40, placa.y + 31, 250, 18), (xp - xa) / (float)Mathf.Max(1, xb - xa), new Color(0.35f, 0.65f, 1f), Texto.Num(xp) + " / " + Texto.Num(xb));
            var est = new Rect(2, 2, 80, 80);
            Registrar(est);
            float lat = 1f + 0.035f * Mathf.Sin(Time.unscaledTime * 2.2f);
            var antM0 = GUI.matrix;
            Transformar(est.center, 0, lat, lat);
            Halo(new Rect(est.x - 12, est.y - 12, est.width + 24, est.height + 24), new Color(0.4f, 0.65f, 1f, 0.3f));
            Icono(est, Iconos.Get("estrella"));
            Contorno(new Rect(est.x, est.y + 4, est.width, est.height), "<b>" + nivelJ + "</b>",
                     new GUIStyle(sGrande) { fontSize = nivelJ >= 100 ? 22 : 28, normal = { textColor = Color.white } }, oscuro, 1.8f);
            GUI.matrix = antM0;
            // la liga y la gloria
            var pg = new Rect(56, 80, 260, 36);
            Caja(pg, sPildora);
            Icono(new Rect(8, 72, 54, 54), Iconos.Get("liga" + p.Liga));
            Icono(new Rect(pg.x + 22, pg.y + 4, 28, 28), Iconos.Get("copa"));
            Contorno(new Rect(pg.x + 54, pg.y, 80, pg.height), "<b>" + p.gloria + "</b>", new GUIStyle(sTexto) { fontSize = 18, wordWrap = false, padding = new RectOffset(0, 0, 0, 1) }, oscuro, 1.2f);
            GUI.Label(new Rect(pg.x + 120, pg.y, pg.width - 130, pg.height), NombreLiga(p.Liga),
                      new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleRight, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) });
            if (j.Modo == Modo.Ciudad && GUI.Button(zonaPerfil, GUIContent.none, GUIStyle.none)) Abierto = Abierto == Panel.Perfil ? Panel.Ninguno : Panel.Perfil;
            // la base en la que estás, con el nivel de su centro
            var pb = new Rect(14, 126, 300, 34);
            Caja(pb, sPildora);
            Icono(new Rect(pb.x + 4, pb.y - 3, 40, 40), Iconos.Get(c.EsPuerto ? "ancla" : "castillo"));
            Contorno(new Rect(pb.x + 46, pb.y, 190, pb.height), c.nombre, new GUIStyle(sTitulo) { fontSize = 15, wordWrap = false, clipping = TextClipping.Clip, normal = { textColor = Dorado } }, oscuro, 1f);
            var pn = new Rect(pb.xMax - 70, pb.y + 5, 62, 24);
            Redondo(pn, new Color(0.05f, 0.03f, 0.02f, 0.8f), 12);
            GUI.Label(pn, "<b>Nv " + c.NivelCentro + "</b>", new GUIStyle(sTextoC) { fontSize = 13, padding = new RectOffset(0, 0, 0, 1) });

            // ── arriba en el centro: constructores, ejército y pociones ──
            var pildoras = new List<(Texture2D icono, string texto, string tip)>
            {
                (mini?.Objeto("martillo"), "<b>" + c.ConstructoresLibres + "/" + c.Constructores + "</b>", "constructores"),
                (c.Tropas.Count > 0 ? mini?.Tropa(civ, c.Tropas[0]) : null, "<b>" + c.EspacioEjercito + "/" + c.CapacidadEjercito + "</b>" + (c.cola.Count > 0 ? "<size=11> +" + c.EspacioCola + "</size>" : ""), c.EsPuerto ? "flota" : "ejército"),
            };
            if (!c.EsPuerto && p.NivelAlquimia > 0)
                pildoras.Add((mini?.Objeto("matraz"), "<b>" + p.EspacioPociones + "/" + p.CapacidadPociones + "</b>" + (p.colaPociones.Count > 0 ? "<size=11> +" + p.EspacioColaPociones + "</size>" : ""), "pociones"));
            float pw = 176, px0 = W * 0.5f - pildoras.Count * (pw + 10) * 0.5f + 5;
            for (int i = 0; i < pildoras.Count; i++)
            {
                var pr = new Rect(px0 + i * (pw + 10), 14, pw, 44);
                Caja(pr, sPildora);
                Icono(new Rect(pr.x - 8, pr.y - 6, 54, 54), pildoras[i].icono);
                Sombreado(new Rect(pr.x + 48, pr.y + 2, pw - 50, 26), pildoras[i].texto, new GUIStyle(sTexto) { fontSize = 18, wordWrap = false });
                GUI.Label(new Rect(pr.x + 48, pr.y + 24, pw - 50, 18), pildoras[i].tip, new GUIStyle(sPeq) { fontSize = 11 });
                if (i == 0 && j.Modo == Modo.Ciudad)
                {
                    var mas = new Rect(pr.xMax - 34, pr.y + 7, 30, 30);
                    if (BotonRedondo(mas, null, null, texRedondoVerde))
                    {
                        // comprar una casa de constructores más (las hay hasta 5 en la ciudad y 3 en el puerto, según el centro)
                        string motivo = c.MotivoNoConstruir(c.TipoConstructor);
                        if (motivo == null) { Abierto = Panel.Ninguno; j.EmpezarColocar(c.TipoConstructor); }
                        else j.Avisar("Otro constructor: " + motivo + " (" + CosteTxtPlano(c.CosteCompra(c.T(c.TipoConstructor))) + ")");
                    }
                    Sombreado(mas, "<b>+</b>", new GUIStyle(sTextoC) { fontSize = 22, padding = new RectOffset(0, 0, 0, 3) }, 1.2f);
                }
            }

            // ── arriba a la derecha: los recursos, en columna, como en Clash ──
            for (int i = 0; i < 4; i++) Recurso_(new Rect(W - 268, 14 + i * 46, 230, 36), (Recurso)i);

            if (j.Modo != Modo.Ciudad) return;

            if (BotonRedondo(new Rect(W - 60, 206, 46, 46), mini?.Objeto("engranaje"), null)) j.VolverAlMenu();
            if (BotonRedondo(new Rect(W - 116, 206, 46, 46), mini?.Objeto("nota"), null, null, !j.Silencio)) j.Silencio = !j.Silencio;
            GUI.Label(new Rect(W - 130, 254, 130, 18), "menú · música", new GUIStyle(sPeq) { fontSize = 10, alignment = TextAnchor.MiddleCenter });

            // ── ir a la otra base ──
            string otra = c.EsPuerto ? "Ir a la ciudad" : p.puerto != null ? "Ir al puerto" : "Fundar el puerto";
            bool puede = c.EsPuerto || p.PuertoDisponible;
            var rOtra = new Rect(14, 168, 220, 46);
            if (Boton(rOtra, otra, puede, new GUIStyle(sBoton) { fontSize = 14 }, Iconos.Get(c.EsPuerto ? "castillo" : "barco"))) { Abierto = Panel.Ninguno; j.CambiarBase(); }
            if (!puede) GUI.Label(new Rect(rOtra.xMax + 6, rOtra.y, 220, 44), "Con " + p.ciudad.NombreCentro + " nivel " + Partida.CentroPuerto, sPeq);

            // ── trabajos en curso: tarjetitas con su barra ──
            var curso = new List<(string texto, float frac, Color color)>();
            foreach (var bt in new[] { "ciudad", "puerto" })
                if (p.LaboratorioOcupado(bt))
                {
                    string id = p.MejoraEn(bt);
                    float total = j.Cat.Tropa(id)?.TiempoMejora(p.NivelTropa(id) + 1) ?? j.Cat.Pocion(id)?.TiempoMejora(p.NivelTropa(id) + 1) ?? 1;
                    curso.Add(("Mejorando " + j.Cat.Nombre(id) + " · " + Texto.Tiempo(p.FinMejoraEn(bt) - ahora), 1f - (float)((p.FinMejoraEn(bt) - ahora) / Mathf.Max(1, total)), new Color(0.45f, 0.6f, 0.95f)));
                }
            if (!string.IsNullOrEmpty(p.investigando))
            {
                var inv = j.Cat.Investigacion(p.investigando);
                curso.Add(("Investigando " + inv?.nombre + " · " + Texto.Tiempo(p.finInvestigacion - ahora), 1f - (float)((p.finInvestigacion - ahora) / Mathf.Max(1, inv?.tiempo ?? 1)), new Color(0.55f, 0.5f, 0.95f)));
            }
            foreach (var h in p.heroes.Where(h => h.finMejora > 0))
            {
                var th = j.Cat.Tropa(h.id);
                curso.Add((th?.nombre + " entrena · " + Texto.Tiempo(h.finMejora - ahora), 1f - (float)((h.finMejora - ahora) / Mathf.Max(1, th?.TiempoMejora(h.nivel + 1) ?? 1)), new Color(0.95f, 0.7f, 0.3f)));
            }
            if (p.colaPociones.Count > 0)
                curso.Add(("Destilando " + j.Cat.Nombre(p.colaPociones[0]) + (p.colaPociones.Count > 1 ? " (+" + (p.colaPociones.Count - 1) + ")" : "") + " · " + Texto.Tiempo(p.finPocion - ahora),
                           (float)p.ProgresoPocion(ahora), new Color(0.8f, 0.45f, 0.95f)));
            for (int i = 0; i < curso.Count; i++)
                Barra(new Rect(14, 222 + i * 26, 330, 22), curso[i].frac, curso[i].color, curso[i].texto);

            // ── abajo: atacar (izquierda), construir (derecha) y la fila de botones redondos ──
            float t = Time.unscaledTime;
            var rAtacar = new Rect(18, H - 160, 128, 128);
            Halo(new Rect(rAtacar.x - 40, rAtacar.y - 40, rAtacar.width + 80, rAtacar.height + 80), new Color(1f, 0.45f, 0.2f, 0.25f + 0.15f * Mathf.Sin(t * 3f)));
            // las espadas se mecen como si estuvieran listas para el golpe
            float vaiven = Mathf.Sin(t * 2.6f) * 7f + (Mathf.Repeat(t, 4f) < 0.35f ? Mathf.Sin(Mathf.Repeat(t, 4f) / 0.35f * Mathf.PI * 3f) * 10f : 0f);
            if (BotonRedondo(rAtacar, Iconos.Get("espadas"), "¡Atacar!", texRedondoRojo, false, null, true, vaiven)) { Abierto = Panel.Ninguno; j.BuscarRival(); }
            if (BotonRedondo(new Rect(176, H - 100, 62, 62), Iconos.Get(c.EsPuerto ? "ancla" : "escudo"), c.EsPuerto ? "Simular ataque" : "Simular asedio"))
            { Abierto = Panel.Ninguno; j.Asedio(); }
            if (BotonRedondo(new Rect(W - 146, H - 160, 128, 128), Iconos.Get("martillo"), "Construir", texRedondoOro, Abierto == Panel.Tienda, null, true, Mathf.Sin(t * 1.7f) * 5f - 8f))
                Abierto = Abierto == Panel.Tienda ? Panel.Ninguno : Panel.Tienda;

            var botones = new List<(Texture2D icono, string rotulo, Panel panel, string insignia)>
            {
                (Iconos.Get(c.EsPuerto ? "barco" : "casco"), c.EsPuerto ? "Flota" : "Ejército", Panel.Ejercito, c.cola.Count > 0 ? c.cola.Count.ToString() : null),
                (Iconos.Get("yunque"), c.EsPuerto ? "Arsenal" : "Academia", Panel.Laboratorio, null),
                (c.Heroes.Count > 0 ? (Retrato(c.Heroes[0].id) ?? Iconos.Get("corona")) : Iconos.Get("corona"), "Héroes", Panel.Heroes, null),
            };
            if (!c.EsPuerto)
                botones.Add((Iconos.Get("matraz"), "Alquimia", Panel.Alquimia, p.EspacioPociones > 0 ? p.pociones.Sum(x => x.n).ToString() : null));
            botones.Add((Iconos.Get("libro"), "Investigar", Panel.Investigacion, null));
            botones.Add((Iconos.Get("pergamino"), "Política", Panel.Politica, null));
            botones.Add((Iconos.Get("castillo"), "Progreso", Panel.Progreso, null));
            botones.Add((Iconos.Get("pluma"), "Crónica", Panel.Cronica, null));
            botones.Add((Iconos.Get("saco"), "Recoger", Panel.Ninguno, null));
            bool hayQueRecoger = c.edificios.Any(e => e.nivel > 0 && e.almacenado >= 1 && c.T(e).categoria == "recurso");
            float bt0 = 240, bt1 = W - 170, paso = Mathf.Min(96, (bt1 - bt0) / botones.Count);
            float tb = Mathf.Min(70, paso - 18);
            float bx = (bt0 + bt1) * 0.5f - paso * botones.Count * 0.5f;
            for (int i = 0; i < botones.Count; i++)
            {
                var b = botones[i];
                var r = new Rect(bx + i * paso + (paso - tb) / 2, H - tb - 32, tb, tb);
                bool elegido = b.panel != Panel.Ninguno && Abierto == b.panel;
                bool retrato = b.panel == Panel.Heroes && c.Heroes.Count > 0 && Retrato(c.Heroes[0].id) != null;
                if (retrato)
                {
                    // el retrato del primer héroe, recortado en círculo dentro del botón
                    if (BotonRedondo(r, null, b.rotulo, null, elegido, b.insignia)) Abierto = Abierto == b.panel ? Panel.Ninguno : b.panel;
                    Recorte(new Rect(r.x + r.width * 0.13f, r.y + r.height * 0.1f, r.width * 0.74f, r.height * 0.74f), b.icono);
                    continue;
                }
                if (!BotonRedondo(r, b.icono, b.rotulo, null, elegido, b.insignia, true, 0, b.panel == Panel.Ninguno && hayQueRecoger)) continue;
                if (b.panel == Panel.Ninguno) j.RecolectarTodo();
                else Abierto = Abierto == b.panel ? Panel.Ninguno : b.panel;
            }

            // los atajos no valen mientras se escribe (el nombre del perfil)
            if (Event.current.type == EventType.KeyDown && GUIUtility.keyboardControl == 0)
            {
                if (Event.current.keyCode == KeyCode.B) { Abierto = Abierto == Panel.Tienda ? Panel.Ninguno : Panel.Tienda; Event.current.Use(); }
                else if (Event.current.keyCode == KeyCode.T) { Abierto = Abierto == Panel.Ejercito ? Panel.Ninguno : Panel.Ejercito; Event.current.Use(); }
                else if (Event.current.keyCode == KeyCode.Escape && Abierto != Panel.Ninguno) { Abierto = Panel.Ninguno; Event.current.Use(); }
            }
        }

        /// <summary>Dibuja la cara de un retrato recortada en círculo (retratos en botones redondos).</summary>
        void Recorte(Rect r, Texture2D tex, bool vivo = true)
        {
            if (tex == null || Event.current.type != EventType.Repaint) return;
            float rad = Mathf.Min(r.width, r.height) * 0.5f;
            var col = vivo ? new Color(1, 1, 1, GUI.color.a) : new Color(0.45f, 0.45f, 0.45f, GUI.color.a);
            GUI.DrawTexture(r, Cara(tex), ScaleMode.StretchToFill, true, 0, col, Vector4.zero, new Vector4(rad, rad, rad, rad));
        }

        readonly Dictionary<Texture2D, Texture> caras = new Dictionary<Texture2D, Texture>();

        /// <summary>La parte de arriba de un retrato (la cara), cuadrada. Se copia en la GPU: los retratos no tienen por qué ser legibles.</summary>
        Texture Cara(Texture2D tex)
        {
            if (caras.TryGetValue(tex, out var t) && t != null) return t;
            int lado = Mathf.Min(tex.width, tex.height);
            float sx = (float)lado / tex.width, sy = (float)lado / tex.height;
            var rt = new RenderTexture(256, 256, 0, RenderTextureFormat.ARGB32) { wrapMode = TextureWrapMode.Clamp };
            rt.Create();
            Graphics.Blit(tex, rt, new Vector2(sx, sy), new Vector2((1f - sx) * 0.5f, 1f - sy));
            caras[tex] = rt;
            return rt;
        }

        void Recurso_(Rect r, Recurso rec)
        {
            int i = (int)rec;
            double v = j.Partida.Cantidad(rec), cap = j.Partida.Capacidad(rec);
            // número que sube poco a poco y «+N» flotante cuando entra algo
            if (Event.current.type == EventType.Repaint)
            {
                if (ultimo[i] >= 0 && v - ultimo[i] >= 1 && j.Modo == Modo.Ciudad) flotantes.Add((i, "+" + Texto.Num(v - ultimo[i]), Time.unscaledTime));
                ultimo[i] = v;
                mostrado[i] = mostrado[i] <= 0 || System.Math.Abs(v - mostrado[i]) < 1 ? v : mostrado[i] + (v - mostrado[i]) * Mathf.Clamp01(Time.unscaledDeltaTime * 8f);
            }
            Registrar(r);
            bool lleno = v >= cap && cap > 0;
            Barra(r, (float)(cap > 0 ? v / cap : 0), lleno ? new Color(0.95f, 0.35f, 0.22f) : ColorRecurso[i]);
            Sombreado(new Rect(r.x + 10, r.y, r.width - 50, r.height), "<b>" + Texto.Num(mostrado[i]) + "</b>",
                      new GUIStyle(sTexto) { fontSize = 19, alignment = TextAnchor.MiddleRight, wordWrap = false }, 1.6f);
            GUI.Label(new Rect(r.x + 10, r.yMax - 2, r.width - 50, 14), (lleno ? "lleno · " : "máx. ") + Corto(cap),
                      new GUIStyle(sPeq) { fontSize = 10, alignment = TextAnchor.UpperRight });
            Icono(new Rect(r.xMax - 34, r.center.y - 30, 60, 60), IconoRecurso(rec));
            for (int k = flotantes.Count - 1; k >= 0; k--)
            {
                var f = flotantes[k];
                float edad = Time.unscaledTime - f.t0;
                if (edad > 1.4f) { flotantes.RemoveAt(k); continue; }
                if (f.rec != i) continue;
                var ant = GUI.color;
                GUI.color = new Color(1, 1, 1, 1f - edad / 1.4f);
                Sombreado(new Rect(r.x - 130, r.y - edad * 26, 120, r.height), "<b>" + f.texto + "</b>",
                          new GUIStyle(sVerde) { fontSize = 18, alignment = TextAnchor.MiddleRight }, 1.5f);
                GUI.color = ant;
            }
        }

        static string Corto(double v) => v >= 100000 ? Mathf.RoundToInt((float)(v / 1000)) + " k" : Texto.Num(v);

        void BarrasObra()
        {
            var cam = Camera.main;
            var c = j.Ciudad;
            double ahora = Reloj.Ahora;
            foreach (var e in c.edificios)
            {
                if (!e.EnObra) continue;
                var t = c.T(e);
                var p = cam.WorldToScreenPoint(j.Vista.CentroDe(e) + Vector3.up * (2.2f + t.tamano * 0.3f));
                if (p.z < 0) continue;
                var g = new Vector2(p.x / escala, (Screen.height - p.y) / escala);
                double total = t.Nivel(e.nivel + 1).tiempo;
                double resta = e.finObra - ahora;
                Barra(new Rect(g.x - 58, g.y - 11, 116, 20), (float)(1 - resta / Mathf.Max(1, (float)total)), new Color(0.45f, 0.85f, 0.3f), Texto.Tiempo(resta));
                Icono(new Rect(g.x - 80, g.y - 18, 32, 32), Miniaturas.I?.Objeto("martillo"));
            }
        }

        // ───────────────────────── paneles ─────────────────────────

        void PanelAbierto()
        {
            if (Abierto == Panel.Ninguno) return;
            // velo oscuro y la ventana que aparece con un pequeño rebote
            Rellenar(new Rect(0, 0, W, H), new Color(0, 0, 0, 0.35f * Mathf.Clamp01((Time.unscaledTime - panelDesde) / 0.15f)));
            float k = Mathf.Clamp01((Time.unscaledTime - panelDesde) / 0.24f);
            float s = Mathf.Lerp(0.86f, 1f, Rebote(k));
            var antM = GUI.matrix;
            var antC = GUI.color;
            var piv = new Vector3(W * 0.5f, H * 0.45f, 0);
            GUI.matrix = antM * Matrix4x4.TRS(piv, Quaternion.identity, new Vector3(s, s, 1)) * Matrix4x4.TRS(-piv, Quaternion.identity, Vector3.one);
            GUI.color = new Color(1, 1, 1, Mathf.Clamp01(k * 2.5f));
            switch (Abierto)
            {
                case Panel.Tienda: Tienda(); break;
                case Panel.Ejercito: Ejercito(); break;
                case Panel.Heroes: Heroes(); break;
                case Panel.Investigacion: Investigacion(); break;
                case Panel.Politica: Politica(); break;
                case Panel.Cronica: Cronica(); break;
                case Panel.Laboratorio: Laboratorio(); break;
                case Panel.Progreso: Progreso(); break;
                case Panel.Alquimia: Alquimia(); break;
                case Panel.Perfil: Perfil(); break;
            }
            GUI.matrix = antM;
            GUI.color = antC;
        }

        /// <summary>Ventana con sombra, cinta de título y botón redondo de cerrar.</summary>
        Rect Ventana(string titulo, float w, float h)
        {
            var r = new Rect(W * 0.5f - w * 0.5f, 104, w, Mathf.Min(h, H - 104 - 150));
            Caja(r);
            var et = new GUIStyle(sCinta) { fontSize = 24 };
            float tw = Mathf.Min(w - 120, et.CalcSize(new GUIContent(titulo)).x + 30);
            var rc = new Rect(r.center.x - tw / 2, r.y - 26, tw, 60);
            Dibujar(sCinta, rc);
            Sombreado(new Rect(rc.x + 20, rc.y, rc.width - 40, rc.height - 4), titulo, new GUIStyle(sEtiquetaBoton) { fontSize = Mathf.Min(24, Mathf.RoundToInt(24 * (w - 120) / Mathf.Max(1, et.CalcSize(new GUIContent(titulo)).x + 30))) }, 2f);
            var rx = new Rect(r.xMax - 30, r.y - 16, 48, 48);
            if (BotonRedondo(rx, null, null, Iconos.Get("cerrar"))) Abierto = Panel.Ninguno;
            return new Rect(r.x, r.y + 8, r.width, r.height - 8);
        }

        void Cronica()
        {
            var p = j.Partida;
            var r = Ventana("Crónica de " + p.nombre, 820, 600);
            var marcas = new[] { ("Victorias", p.victorias.ToString(), new Color(0.55f, 0.9f, 0.4f)), ("Derrotas", p.derrotas.ToString(), new Color(1f, 0.5f, 0.4f)),
                                 ("Defensas resistidas", p.defensasGanadas.ToString(), new Color(0.5f, 0.75f, 1f)), ("Defensas perdidas", p.defensasPerdidas.ToString(), new Color(1f, 0.65f, 0.4f)),
                                 ("Gloria", p.gloria + "", Dorado) };
            float mw = (r.width - 40) / marcas.Length;
            for (int i = 0; i < marcas.Length; i++)
            {
                var mr = new Rect(r.x + 20 + i * mw, r.y + 38, mw - 8, 62);
                Dibujar(sTarjeta, mr);
                Sombreado(new Rect(mr.x, mr.y + 2, mr.width, 34), "<b>" + marcas[i].Item2 + "</b>", new GUIStyle(sGrande) { fontSize = 26, normal = { textColor = marcas[i].Item3 } }, 1.4f);
                GUI.Label(new Rect(mr.x, mr.y + 36, mr.width, 22), marcas[i].Item1, new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleCenter });
            }
            GUI.Label(new Rect(r.x + 20, r.y + 104, 300, 24), "Rango: <b>" + p.Rango + "</b>", sOro);
            // pestañas: la crónica de siempre y el registro de defensas
            if (Boton(new Rect(r.xMax - 360, r.y + 104, 160, 30), "Crónica", true, !cronicaDefensas ? sBotonSel : new GUIStyle(sBoton) { fontSize = 14 })) cronicaDefensas = false;
            if (Boton(new Rect(r.xMax - 192, r.y + 104, 172, 30), "Defensas (" + p.defensas.Count + ")", true, cronicaDefensas ? sBotonSel : new GUIStyle(sBoton) { fontSize = 14 }, Iconos.Get("escudo"))) cronicaDefensas = true;
            var vista = new Rect(r.x + 10, r.y + 140, r.width - 20, r.height - 150);
            if (cronicaDefensas) { RegistroDefensas(vista); return; }
            scrollCronica = GUI.BeginScrollView(vista, scrollCronica, new Rect(0, 0, vista.width - 20, p.registro.Count * 28 + 10));
            for (int i = 0; i < p.registro.Count; i++)
            {
                if (i % 2 == 0) Rellenar(new Rect(0, i * 28, vista.width - 24, 28), new Color(1f, 0.9f, 0.7f, 0.04f));
                GUI.Label(new Rect(6, i * 28, vista.width - 34, 28), p.registro[i], sTexto);
            }
            GUI.EndScrollView();
        }

        void Colocacion()
        {
            var c = j.Ciudad;
            var t = c.T(j.TipoColocando);
            var r = new Rect(W * 0.5f - 380, H - 130, 760, 112);
            Caja(r);
            Icono(new Rect(r.x + 8, r.y + 6, 100, 100), Miniaturas.I?.Edificio(c.Civ, t, 1));
            string que = j.Moviendo != null ? "Mover " + t.nombre : "Colocar " + t.nombre;
            GUI.Label(new Rect(r.x + 116, r.y + 6, r.width - 280, 30), que, new GUIStyle(sTitulo) { fontSize = 20, wordWrap = false });
            if (j.Moviendo == null) Coste(new Rect(r.x + 116, r.y + 36, 400, 22), c.CosteCompra(t), 14);
            GUI.Label(new Rect(r.x + 116, r.y + 60, r.width - 280, 44),
                      t.EsMuro && j.Moviendo == null ? "Haz clic en las casillas para trazar la muralla. Esc o «Terminar» para acabar."
                                                    : "Mueve el ratón y haz clic donde quieras ponerlo. Verde: cabe · rojo: ocupado" + (c.EsPuerto ? " o agua." : "."), sPeq);
            if (Boton(new Rect(r.xMax - 150, r.y + 34, 136, 46), t.EsMuro && j.Moviendo == null ? "Terminar" : "Cancelar", true, t.EsMuro && j.Moviendo == null ? sBotonVerde : null)) j.CancelarColocacion();
        }

        // ───────────────────────── batalla ─────────────────────────

        void HudBatalla()
        {
            var b = j.Batalla;
            if (b == null) return;
            var cam = Camera.main;
            var mini = Miniaturas.I;

            if (Event.current.type == EventType.Repaint)
                foreach (var (pos, frac, enemigo) in b.Barras())
                {
                    var p = cam.WorldToScreenPoint(pos);
                    if (p.z < 0) continue;
                    var g = new Vector2(p.x / escala, (Screen.height - p.y) / escala);
                    var col = Color.Lerp(new Color(0.9f, 0.2f, 0.15f), new Color(0.3f, 0.85f, 0.3f), frac);
                    float w = 32;
                    Rellenar(new Rect(g.x - w * 0.5f - 1, g.y - 1, w + 2, 7), new Color(0, 0, 0, 0.75f));
                    Rellenar(new Rect(g.x - w * 0.5f, g.y, w * frac, 5), enemigo ? new Color(0.95f, 0.3f, 0.2f) : col);
                    Rellenar(new Rect(g.x - w * 0.5f, g.y, w * frac, 2), new Color(1, 1, 1, 0.3f));
                }

            var def = b.Defensor;
            bool ataca = b.JugadorAtaca;
            string queBase = def.EsPuerto ? "puerto" : "ciudad";

            // arriba a la izquierda: a quién se ataca
            var rq = new Rect(52, 14, 380, 76);
            Caja(rq, sPildora);
            var esc = new Rect(10, 8, 84, 84);
            Registrar(esc);
            GUI.DrawTexture(esc, texRedondoRojo);
            var ant0 = GUI.color;
            GUI.color = (ataca ? def.Civ : b.CivAtacante).Estandarte;
            GUI.DrawTexture(new Rect(esc.x + 12, esc.y + 10, esc.width - 24, esc.height - 26), texDisco);
            GUI.color = ant0;
            Sombreado(new Rect(esc.x, esc.y + 4, esc.width, 56), "<b>" + def.NivelCentro + "</b>", new GUIStyle(sGrande) { fontSize = 32, normal = { textColor = Color.white } }, 2f);
            if (ataca)
            {
                GUI.Label(new Rect(rq.x + 50, rq.y + 4, 330, 30), def.nombre, new GUIStyle(sTitulo) { fontSize = 20, wordWrap = false });
                GUI.Label(new Rect(rq.x + 50, rq.y + 32, 330, 20), def.Civ.nombre + " · " + def.P.senor, new GUIStyle(sPeq) { wordWrap = false });
                GUI.Label(new Rect(rq.x + 50, rq.y + 50, 330, 20), def.NombreCentro + " nivel " + def.NivelCentro, new GUIStyle(sOro) { fontSize = 13 });
            }
            else
            {
                GUI.Label(new Rect(rq.x + 50, rq.y + 4, 330, 30), (def.EsPuerto ? "Ataque naval de " : "Asedio de ") + b.CivAtacante.nombre, new GUIStyle(sTitulo) { fontSize = 19, wordWrap = false });
                GUI.Label(new Rect(rq.x + 50, rq.y + 32, 330, 20), "Tus defensas protegen " + def.nombre + ".", sPeq);
                int quedan = b.Disponibles.Values.Sum() + b.Unidades.Count(u => !u.muerta);
                GUI.Label(new Rect(rq.x + 50, rq.y + 50, 330, 20), "Enemigos restantes: " + quedan, new GUIStyle(sOro) { fontSize = 13 });
            }

            // arriba en el centro: tiempo, estrellas y porcentaje (InterfazMarcador.cs)
            Marcador(b, queBase);

            // arriba a la derecha: el botín, con sus iconos
            GUI.Label(new Rect(W - 262, 6, 250, 18), ataca ? "Botín conseguido / disponible" : "Botín que se llevan", new GUIStyle(sPeq) { fontSize = 12, alignment = TextAnchor.MiddleRight });
            for (int i = 0; i < 4; i++)
            {
                var pr = new Rect(W - 248, 26 + i * 40, 216, 32);
                Caja(pr, sPildora);
                Sombreado(new Rect(pr.x + 8, pr.y, pr.width - 40, pr.height), "<b>" + Texto.Num(b.Botin[i]) + "</b><size=12><color=#c8bca4> / " + Texto.Num(b.BotinTotal[i]) + "</color></size>",
                          new GUIStyle(sTexto) { fontSize = 17, alignment = TextAnchor.MiddleRight, wordWrap = false }, 1.4f);
                Icono(new Rect(pr.xMax - 28, pr.center.y - 24, 48, 48), IconoRecurso((Recurso)i));
            }

            if (j.Modo != Modo.Batalla) return;

            if (ataca)
            {
                // tarjetas de tropas (con su foto 3D) y luego las pociones, en morado
                var ids = b.Disponibles.Keys.ToList();
                var pocs = b.Pociones.Keys.ToList();
                float bw = 96, bh = 112, sep = 6;
                float total = ids.Count * (bw + sep) + (pocs.Count > 0 ? 16 + pocs.Count * (bw + sep) : 0);
                float x0 = Mathf.Max(10, Mathf.Min(W * 0.5f - total * 0.5f - 110, W - 316 - total));
                float x = x0;
                for (int i = 0; i < ids.Count; i++)
                {
                    var t = j.Cat.Tropa(ids[i]);
                    int n = b.Disponibles[ids[i]];
                    bool sel = j.TropaElegida == ids[i];
                    var br = new Rect(x, H - bh - 12 - (sel ? 10 : 0), bw, bh);
                    x += bw + sep;
                    if (TarjetaBatalla(br, t.heroe && Retrato(t.id) != null ? Retrato(t.id) : mini?.Tropa(def.EsPuerto ? b.CivAtacante : j.Partida.Civ, t), t.nombre, n,
                                       "Nv " + j.Partida.NivelTropa(t.id), sel, t.heroe ? sTarjetaSel : sTarjeta, (i + 1).ToString(), t.heroe && Retrato(t.id) != null) && n > 0)
                        j.TropaElegida = ids[i];
                }
                if (pocs.Count > 0) x += 16;
                foreach (var id in pocs)
                {
                    var pc = j.Cat.Pocion(id);
                    if (pc == null) continue;
                    int n = b.Pociones[id];
                    bool sel = j.TropaElegida == id;
                    var br = new Rect(x, H - bh - 12 - (sel ? 10 : 0), bw, bh);
                    x += bw + sep;
                    if (TarjetaBatalla(br, mini?.Pocion(pc), pc.nombre, n, "Nv " + Mathf.Max(1, j.Partida.NivelTropa(id)), sel, sTarjetaPocion, null, false) && n > 0)
                        j.TropaElegida = id;
                }
                // habilidades de los héroes desplegados: botones redondos con su retrato
                float hx = x0;
                foreach (var h in b.Heroes)
                {
                    if (h.t.habilidad == null) continue;
                    var hr = new Rect(hx, H - bh - 96, 64, 64);
                    bool puede = b.PuedeUsarHabilidad(h);
                    if (puede) Halo(new Rect(hr.x - 22, hr.y - 22, hr.width + 44, hr.height + 44), new Color(1f, 0.85f, 0.3f, 0.35f + 0.2f * Mathf.Sin(Time.unscaledTime * 4f)));
                    string rot = h.muerta ? "ha caído" : h.habilidadUsada ? "usada" : h.t.habilidad.nombre + " (H)";
                    var ic = Retrato(h.t.id);
                    if (BotonRedondo(hr, ic == null ? mini?.Tropa(j.Partida.Civ, h.t) : null, rot, puede ? texRedondoOro : null, false, null, puede)) b.UsarHabilidad(h);
                    if (ic != null) Recorte(new Rect(hr.x + hr.width * 0.14f, hr.y + hr.height * 0.1f, hr.width * 0.72f, hr.height * 0.72f), ic, puede);
                    hx += 150;
                }
            }
            else EjercitoEnemigo(b);

            if (b.Estado == EstadoBatalla.Preparando)
            {
                string sig = def.EsPuerto ? "Siguiente puerto" : "Siguiente ciudad";
                if (Boton(new Rect(W - 236, H - 140, 222, 58), sig, true, Ajustado(sBotonGrande, sig, 222))) j.BuscarRival();
                if (Boton(new Rect(W - 236, H - 74, 222, 50), "Volver a casa", true, Ajustado(sBoton, "Volver a casa", 222))) j.VolverDeBatalla();
            }
            else
            {
                BotonesBatalla(b, ataca);
            }
            if (ataca && b.Estado == EstadoBatalla.Preparando)
            {
                string ayuda = def.EsPuerto
                    ? "Elige un barco o una bestia y haz clic en el agua para soltarlo. Los transportes desembarcan tropas en la orilla."
                    : "Elige una tropa abajo y haz clic fuera de la zona roja para desplegarla. Mantén pulsado para soltar varias.";
                if (b.Pociones.Count > 0) ayuda += " Las pociones (en morado) se lanzan en cualquier sitio.";
                var s = new GUIStyle(sTextoC) { fontSize = 14 };
                float w = Mathf.Min(W - 40, s.CalcSize(new GUIContent(ayuda)).x + 40);
                var ra = new Rect(W * 0.5f - w / 2, 122, w, 30);
                Dibujar(sPildora, ra);
                GUI.Label(ra, ayuda, s);
            }
            else if (j.EligiendoPocion)
            {
                var pc = j.Cat.Pocion(j.TropaElegida);
                var s = new GUIStyle(sTextoC) { fontSize = 14 };
                string txt = "Haz clic donde quieras lanzar " + pc?.nombre + " · " + (pc != null ? EfectoPocion(pc, Mathf.Max(1, j.Partida.NivelTropa(pc.id))) : "");
                float w = Mathf.Min(W - 40, s.CalcSize(new GUIContent(txt)).x + 40);
                var ra = new Rect(W * 0.5f - w / 2, 122, w, 30);
                Dibujar(sPildora, ra, new Color(0.85f, 0.7f, 1f));
                GUI.Label(ra, txt, s);
            }
        }

        /// <summary>Una tarjeta de despliegue: foto, cuántas quedan, nivel y nombre. Sube un poco si está elegida.</summary>
        bool TarjetaBatalla(Rect br, Texture2D foto, string nombre, int n, string nivel, bool sel, GUIStyle fondo, string tecla, bool retrato)
        {
            Registrar(new Rect(br.x, br.y, br.width, br.height + 12));
            bool encima = br.Contains(Event.current.mousePosition);
            if (sel) Halo(new Rect(br.x - 18, br.y - 18, br.width + 36, br.height + 36), new Color(1f, 0.85f, 0.4f, 0.45f));
            Dibujar(sel ? sTarjetaSel : fondo, br, encima && !sel ? new Color(1.15f, 1.15f, 1.15f) : (Color?)null);
            var ant = GUI.color;
            if (n <= 0) GUI.color = new Color(0.35f, 0.35f, 0.35f, ant.a);
            var fr = new Rect(br.x + 4, br.y + 4, br.width - 8, br.height - 30);
            if (foto != null) GUI.DrawTexture(fr, foto, retrato ? ScaleMode.ScaleAndCrop : ScaleMode.ScaleToFit);
            GUI.color = ant;
            // número grande arriba a la izquierda y nivel abajo
            Sombreado(new Rect(br.x + 6, br.y + 2, br.width - 12, 26), "<b>" + (n > 0 ? "×" + n : "—") + "</b>", new GUIStyle(sTexto) { fontSize = 20, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) }, 1.6f);
            if (tecla != null) GUI.Label(new Rect(br.x + 4, br.y + 4, br.width - 10, 18), "<size=11><color=#d8ccb4>" + tecla + "</color></size>", new GUIStyle(sTexto) { alignment = TextAnchor.UpperRight, padding = new RectOffset(0, 0, 0, 0) });
            var nr = new Rect(br.x + 4, br.yMax - 26, br.width - 8, 22);
            Dibujar(sPildora, nr);
            var sN = new GUIStyle(sTextoC) { fontSize = 11, wordWrap = false, padding = new RectOffset(2, 2, 0, 0) };
            string rot = nombre;
            while (rot.Length > 4 && sN.CalcSize(new GUIContent(rot)).x > nr.width - 4) rot = rot.Substring(0, rot.Length - 2) + "…";
            GUI.Label(nr, rot, sN);
            var lv = new Rect(br.xMax - 40, br.yMax - 46, 38, 18);
            Dibujar(sPildora, lv, new Color(0.7f, 0.85f, 1f));
            GUI.Label(lv, "<b>" + nivel + "</b>", new GUIStyle(sTextoC) { fontSize = 10, padding = new RectOffset(0, 0, 0, 0) });
            return GUI.Button(br, GUIContent.none, GUIStyle.none);
        }

        void Estrellas(Rect r, int n, float desde = -1)
        {
            float w = r.width / 3;
            for (int i = 0; i < 3; i++)
            {
                bool llena = i < n;
                float s = 1f;
                if (llena && desde >= 0)
                {
                    // aparecen una tras otra, con un rebote
                    float k = (Time.unscaledTime - desde - 0.35f - i * 0.4f) / 0.35f;
                    if (k < 0) llena = false;
                    else s = Rebote(k) * 1f;
                }
                float tam = Mathf.Min(w, r.height) * (i == 1 ? 1.15f : 0.95f) * s;
                var c = new Vector2(r.x + w * (i + 0.5f), r.center.y + (i == 1 ? -tam * 0.08f : tam * 0.04f));
                var rr = new Rect(c.x - tam / 2, c.y - tam / 2, tam, tam);
                if (llena) Halo(new Rect(rr.x - tam * 0.3f, rr.y - tam * 0.3f, tam * 1.6f, tam * 1.6f), new Color(1f, 0.85f, 0.3f, 0.35f));
                GUI.DrawTexture(llena ? rr : new Rect(c.x - Mathf.Min(w, r.height) * 0.45f, c.y - Mathf.Min(w, r.height) * 0.45f, Mathf.Min(w, r.height) * 0.9f, Mathf.Min(w, r.height) * 0.9f),
                                llena ? texEstrella : texEstrellaOff);
            }
        }

        void ResultadoBatalla()
        {
            var res = j.Resultado;
            if (res == null) return;
            Rellenar(new Rect(0, 0, W, H), new Color(0, 0, 0, 0.5f));
            float k = Mathf.Clamp01((Time.unscaledTime - resultadoDesde) / 0.3f);
            float s = Mathf.Lerp(0.8f, 1f, Rebote(k));
            var antM = GUI.matrix;
            var piv = new Vector3(W * 0.5f, H * 0.5f, 0);
            GUI.matrix = antM * Matrix4x4.TRS(piv, Quaternion.identity, new Vector3(s, s, 1)) * Matrix4x4.TRS(-piv, Quaternion.identity, Vector3.one);

            var r = new Rect(W * 0.5f - 340, H * 0.5f - 230, 680, 500);
            bool bien = res.jugadorAtaca ? res.Victoria : !res.Victoria;
            Halo(new Rect(r.x - 120, r.y - 160, r.width + 240, 360), bien ? new Color(1f, 0.8f, 0.35f, 0.4f) : new Color(0.8f, 0.2f, 0.15f, 0.35f));
            Caja(r);
            string queBase = res.baseTipo == "puerto" ? "EL PUERTO" : "LA CIUDAD";
            string titulo = res.jugadorAtaca ? (res.Victoria ? "¡VICTORIA!" : "DERROTA") : (res.Victoria ? queBase + " HA CAÍDO" : "¡" + queBase + " RESISTE!");
            var rc = new Rect(r.center.x - 260, r.y - 40, 520, 84);
            Dibujar(bien ? sCinta : sCinta, rc, bien ? (Color?)null : new Color(0.55f, 0.55f, 0.6f));
            Sombreado(new Rect(rc.x + 30, rc.y, rc.width - 60, rc.height - 6), titulo, new GUIStyle(sEtiquetaBoton) { fontSize = 34 }, 2.4f);
            Estrellas(new Rect(r.center.x - 150, r.y + 50, 300, 100), res.estrellas, resultadoDesde);
            Sombreado(new Rect(r.x, r.y + 150, r.width, 34), "<b>" + Mathf.FloorToInt(res.porcentaje) + " %</b>" + (res.centroDestruido ? "  <size=15>centro destruido</size>" : ""),
                      new GUIStyle(sGrande) { fontSize = 26, normal = { textColor = Crema } }, 1.6f);

            // botín con iconos
            GUI.Label(new Rect(r.x + 30, r.y + 190, 200, 24), res.jugadorAtaca ? "Botín" : "Perdido", sOro);
            for (int i = 0; i < 4; i++)
            {
                var pr = new Rect(r.x + 30 + i * 156, r.y + 216, 148, 38);
                Dibujar(sPildora, pr);
                Icono(new Rect(pr.x - 6, pr.center.y - 22, 44, 44), IconoRecurso((Recurso)i));
                Sombreado(new Rect(pr.x + 36, pr.y, pr.width - 42, pr.height), "<b>" + Texto.Num(res.botin != null && i < res.botin.Length ? res.botin[i] : 0) + "</b>",
                          new GUIStyle(sTexto) { fontSize = 18, alignment = TextAnchor.MiddleRight, wordWrap = false }, 1.4f);
            }
            var lineas = new List<string>
            {
                (res.jugadorAtaca ? "Contra " : "Atacantes: ") + "<b>" + res.rival + "</b>" +
                (res.lleno ? " <size=13><color=#ff7a66>(los almacenes están llenos: el resto se pierde)</color></size>" : ""),
                "Gloria: <b>" + (res.gloria >= 0 ? "+" : "") + res.gloria + "</b> (ahora " + j.Partida.gloria + ", " + j.Partida.Rango + ")",
            };
            if (res.jugadorAtaca && res.usadas.Count > 0)
                lineas.Add("Enviadas: " + string.Join(", ", res.usadas.Select(kv => kv.Value + " " + j.Cat.Nombre(kv.Key))));
            if (res.jugadorAtaca && res.pocionesUsadas.Count > 0)
                lineas.Add("<color=#d6b8ff>Pociones:</color> " + string.Join(", ", res.pocionesUsadas.Select(kv => kv.Value + " " + j.Cat.Nombre(kv.Key))));
            if (res.jugadorAtaca && res.heroesCaidos.Count > 0)
                lineas.Add("Caídos: " + string.Join(", ", res.heroesCaidos.Select(h => j.Cat.Tropa(h)?.nombre)) + ". Se recuperan en " + Texto.Tiempo(j.Partida.RecuperacionHeroe) + ".");
            float yl = r.y + 264;
            if (!res.jugadorAtaca) yl += FilaEjercitoResultado(new Rect(r.x + 30, yl, r.width - 60, 100), res) + 6;
            GUI.Label(new Rect(r.x + 30, yl, r.width - 60, r.yMax - 76 - yl), string.Join("\n", lineas), new GUIStyle(sTexto) { fontSize = 15 });
            if (Boton(new Rect(r.x + r.width * 0.5f - 140, r.yMax - 70, 280, 56), res.baseTipo == "puerto" ? "Volver al puerto" : "Volver a la ciudad", true, sBotonVerde.fontSize > 0 ? new GUIStyle(sBotonVerde) { fontSize = 20 } : null))
                j.VolverDeBatalla();
            GUI.matrix = antM;
        }
    }
}
