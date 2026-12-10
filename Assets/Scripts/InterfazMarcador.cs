using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// El marcador de la batalla (arriba en el centro) y los botones de velocidad y terminar:
    /// el panel entra con un rebote; el reloj de arena gira y, en los últimos segundos, late en rojo con cada segundo;
    /// cada estrella entra girando desde grande con un destello y chispas, y un cartel dice por qué se ganó
    /// (50 %, el centro o destrucción total); la barra del porcentaje se llena con suavidad, con un brillo que la recorre,
    /// marcas en el 50 % y el 100 % y el número que salta cuando sube.
    /// </summary>
    public partial class Interfaz
    {
        struct Chispa { public Vector2 p, v; public float nace, vida, tam, giro; }

        Batalla marcBatalla;
        float marcInicio, marcPct, marcPctSalto = -99f, marcUltimoSeg = -1, marcSegSalto = -99f;
        int marcEstrellas, marcPctEntero;
        bool marc50, marcCentro, marcTotal;
        readonly float[] marcEstrellaT = { -99f, -99f, -99f };
        readonly bool[] marcChispa = new bool[3];
        string marcCartel; float marcCartelT = -99f;
        readonly List<Chispa> chispas = new List<Chispa>();

        void Marcador(Batalla b, string queBase)
        {
            float t = Time.unscaledTime;
            bool repintar = Event.current.type == EventType.Repaint;
            bool ataca = b.JugadorAtaca;
            if (marcBatalla != b)
            {
                marcBatalla = b; marcInicio = t; marcEstrellas = b.Estrellas; marcPct = b.Porcentaje; marcPctEntero = Mathf.FloorToInt(b.Porcentaje);
                marc50 = b.Porcentaje >= 50; marcCentro = b.CentroDestruido; marcTotal = b.Porcentaje >= 100;
                for (int i = 0; i < 3; i++) { marcEstrellaT[i] = -99f; marcChispa[i] = true; }
                marcCartel = null; chispas.Clear(); marcUltimoSeg = -1;
            }

            // el panel baja desde arriba al empezar
            float ent = Rebote((t - marcInicio) / 0.55f);
            var rt = new Rect(W * 0.5f - 210, Mathf.Lerp(-130, 8, ent), 420, 104);
            Caja(rt);
            if (repintar) Redondo(new Rect(rt.x + 10, rt.y + 10, 132, rt.height - 20), new Color(0, 0, 0, 0.28f), 10);

            // ── el reloj ──
            bool prep = b.Estado == EstadoBatalla.Preparando;
            float resta = Mathf.Max(0, b.TiempoRestante);
            int seg = Mathf.CeilToInt(resta);
            if (seg != marcUltimoSeg) { if (marcUltimoSeg >= 0 && seg <= 10 && !prep) marcSegSalto = t; marcUltimoSeg = seg; }
            var reloj = new Rect(rt.x + 14, rt.y + 14, 40, 40);
            var antM = GUI.matrix;
            float giro = prep ? Mathf.Sin(t * 2f) * 8f : 0f;
            // el reloj de arena da la vuelta cada segundo (giro corto y suave)
            if (!prep)
            {
                float fr = 1f - (resta - Mathf.Floor(resta));           // 0 al empezar el segundo
                float k = Mathf.Clamp01(fr / 0.25f);
                giro = (seg % 2 == 0 ? 0f : 180f) + Mathf.SmoothStep(-180f, 0f, k);
            }
            Transformar(reloj.center, giro, 1, 1);
            Icono(reloj, Ic("reloj"));
            GUI.matrix = antM;
            bool urgente = !prep && seg <= 30;
            var sT = new GUIStyle(sTitulo) { fontSize = prep ? 16 : 30, alignment = TextAnchor.MiddleCenter, wordWrap = false };
            if (urgente) sT.normal.textColor = Color.Lerp(new Color(1f, 0.32f, 0.22f), new Color(1f, 0.9f, 0.85f), seg <= 10 ? Mathf.PingPong(t * 3f, 1f) : 0.25f);
            string tiempo = prep ? "Explora" : seg / 60 + ":" + (seg % 60).ToString("00");
            var rTiempo = new Rect(rt.x + 10, rt.y + 54, 132, 40);
            float salto = 1f + 0.35f * Mathf.Clamp01(1f - (t - marcSegSalto) / 0.3f);
            Transformar(rTiempo.center, 0, salto, salto);
            Contorno(rTiempo, tiempo, sT, new Color(0.1f, 0.05f, 0.02f, 0.9f), 1.4f);
            GUI.matrix = antM;
            if (prep) GUI.Label(new Rect(reloj.xMax + 2, reloj.y + 2, 90, 36), "<size=12>" + (queBase == "puerto" ? "el puerto" : "la ciudad") + "</size>", new GUIStyle(sPeq) { alignment = TextAnchor.MiddleLeft });
            else GUI.Label(new Rect(reloj.xMax + 2, reloj.y + 2, 90, 36), "<size=12>" + (urgente ? "¡Se acaba!" : "quedan") + "</size>",
                           new GUIStyle(sPeq) { alignment = TextAnchor.MiddleLeft, normal = { textColor = urgente ? new Color(1f, 0.55f, 0.4f) : new Color(0.85f, 0.78f, 0.62f) } });

            // ── estrellas nuevas: por qué ──
            bool n50 = b.Porcentaje >= 50, nCentro = b.CentroDestruido, nTotal = b.Porcentaje >= 100;
            while (marcEstrellas < b.Estrellas && marcEstrellas < 3)
            {
                int i = marcEstrellas++;
                marcEstrellaT[i] = t;
                marcChispa[i] = false;
                string motivo = nTotal && !marcTotal ? "¡Destrucción total!" : nCentro && !marcCentro ? (b.Defensor.NombreCentro + " ha caído") : "50 % destruido";
                if (nTotal && !marcTotal) marcTotal = true; else if (nCentro && !marcCentro) marcCentro = true; else marc50 = true;
                marcCartel = (ataca ? "¡Estrella! · " : "El enemigo gana una estrella · ") + motivo;
                marcCartelT = t;
            }
            marc50 |= n50; marcCentro |= nCentro; marcTotal |= nTotal;

            // ── las tres estrellas ──
            float zx = rt.x + 156, zw = rt.xMax - 14 - zx;
            float est = 46;
            for (int i = 0; i < 3; i++)
            {
                var c = new Vector2(zx + zw * (i + 0.5f) / 3f, rt.y + 32 + (i == 1 ? -3 : 2));
                float tam = est * (i == 1 ? 1.12f : 0.95f);
                bool llena = i < marcEstrellas;
                if (!llena)
                {
                    if (repintar) GUI.DrawTexture(new Rect(c.x - tam * 0.45f, c.y - tam * 0.45f, tam * 0.9f, tam * 0.9f), texEstrellaOff);
                    continue;
                }
                float k = (t - marcEstrellaT[i]) / 0.6f;
                float s = k >= 1 ? 1f : Mathf.LerpUnclamped(2.8f, 1f, Rebote(k));
                float ang = k >= 1 ? 0f : (1f - Mathf.Clamp01(k)) * -220f;
                float a = Mathf.Clamp01(k * 4f + 0.2f);
                // destello: un aro de luz que se abre y se apaga
                float kb = (t - marcEstrellaT[i] - 0.25f) / 0.7f;
                if (kb > 0 && kb < 1) Halo(new Rect(c.x - tam * (0.8f + 2.2f * kb), c.y - tam * (0.8f + 2.2f * kb), tam * (1.6f + 4.4f * kb), tam * (1.6f + 4.4f * kb)),
                                           ataca ? new Color(1f, 0.85f, 0.35f, 0.75f * (1 - kb)) : new Color(1f, 0.35f, 0.25f, 0.75f * (1 - kb)));
                if (k >= 0.4f && !marcChispa[i] && repintar) { marcChispa[i] = true; Chispas(c, ataca); }
                Halo(new Rect(c.x - tam * 0.95f, c.y - tam * 0.95f, tam * 1.9f, tam * 1.9f), new Color(1f, 0.85f, 0.3f, 0.3f + 0.1f * Mathf.Sin(t * 3f + i)));
                Transformar(c, ang, s, s);
                var antC = GUI.color;
                GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * a);
                if (repintar) GUI.DrawTexture(new Rect(c.x - tam / 2, c.y - tam / 2, tam, tam), texEstrella);
                GUI.color = antC;
                GUI.matrix = antM;
                // un brillo que cruza la estrella de vez en cuando
                float fb = ((t + i * 0.7f) % 4f) / 0.5f;
                if (fb < 1 && k >= 1) Halo(new Rect(c.x - tam * 0.3f + tam * (fb - 0.5f) * 0.6f, c.y - tam * 0.45f, tam * 0.6f, tam * 0.6f), new Color(1, 1, 0.9f, 0.6f * Mathf.Sin(fb * Mathf.PI)));
            }

            // ── la barra del porcentaje ──
            if (repintar) marcPct = Mathf.MoveTowards(marcPct, b.Porcentaje, Mathf.Max(12f, Mathf.Abs(b.Porcentaje - marcPct) * 5f) * Time.unscaledDeltaTime);
            int pe = Mathf.FloorToInt(b.Porcentaje);
            if (pe > marcPctEntero) { marcPctEntero = pe; marcPctSalto = t; }
            var rb = new Rect(zx + 4, rt.y + 66, zw - 8, 22);
            Dibujar(sBarra, rb);
            float f = Mathf.Clamp01(marcPct / 100f);
            var relleno = new Rect(rb.x + 2, rb.y + 2, Mathf.Max(0, (rb.width - 4) * f), rb.height - 4);
            if (relleno.width > 1)
            {
                Color c0 = ataca ? new Color(1f, 0.55f, 0.12f) : new Color(0.85f, 0.2f, 0.12f), c1 = ataca ? new Color(1f, 0.86f, 0.3f) : new Color(1f, 0.45f, 0.25f);
                Dibujar(sRelleno, relleno, Color.Lerp(c0, c1, f));
                if (repintar) Rellenar(new Rect(relleno.x + 2, relleno.y + 1, relleno.width - 4, 3), new Color(1, 1, 1, 0.3f));
                // brillo que recorre el relleno
                float fase = (t % 2.2f) / 1.1f;
                if (fase < 1 && repintar)
                {
                    GUI.BeginClip(relleno);
                    var antC = GUI.color;
                    float bx = Mathf.Lerp(-40, relleno.width + 10, fase);
                    for (int k = 0; k < 6; k++)
                    {
                        GUI.color = new Color(1, 1, 1, 0.08f * (6 - Mathf.Abs(k - 3)) * antC.a);
                        GUI.DrawTexture(new Rect(bx + k * 5, 0, 5, relleno.height), texBlanco);
                    }
                    GUI.color = antC;
                    GUI.EndClip();
                }
                // el borde del avance chisporrotea mientras sube
                if (marcPct < b.Porcentaje - 0.3f) Halo(new Rect(relleno.xMax - 14, relleno.center.y - 14, 28, 28), new Color(1f, 0.9f, 0.5f, 0.8f));
            }
            // marcas del 50 % y del 100 %: una estrellita que se enciende al pasarla
            foreach (var (fr, ok) in new[] { (0.5f, marcPct >= 50), (1f, marcPct >= 100) })
            {
                float mx = rb.x + 2 + (rb.width - 4) * fr;
                if (repintar && fr < 1) Rellenar(new Rect(mx - 1, rb.y + 3, 2, rb.height - 6), new Color(0.1f, 0.05f, 0.02f, 0.6f));
                var ms = new Rect(mx - 9, rb.y - 9, 18, 18);
                if (repintar) GUI.DrawTexture(ms, ok ? texEstrella : texEstrellaOff);
            }
            float sp = 1f + 0.3f * Mathf.Clamp01(1f - (t - marcPctSalto) / 0.25f);
            Transformar(rb.center, 0, sp, sp);
            Contorno(rb, Mathf.FloorToInt(marcPct) + " %", new GUIStyle(sTextoC) { fontSize = 15, fontStyle = FontStyle.Bold, normal = { textColor = Color.white } }, new Color(0.15f, 0.07f, 0.02f, 0.95f), 1.3f);
            GUI.matrix = antM;

            // ── el cartel de la última estrella, debajo del panel ──
            float kc = (t - marcCartelT) / 2.6f;
            if (marcCartel != null && kc < 1)
            {
                float aparece = Rebote(Mathf.Clamp01(kc * 2.6f / 0.35f));
                float alfa = kc > 0.8f ? 1f - (kc - 0.8f) / 0.2f : 1f;
                var sc = new GUIStyle(sTitulo) { fontSize = 22, alignment = TextAnchor.MiddleCenter, wordWrap = false, normal = { textColor = ataca ? new Color(1f, 0.9f, 0.55f) : new Color(1f, 0.6f, 0.5f) } };
                float cw = sc.CalcSize(new GUIContent(marcCartel)).x + 100;
                var rc = new Rect(W * 0.5f - cw / 2, H * 0.27f, cw, 46);
                Transformar(rc.center, 0, aparece, aparece);
                var antC = GUI.color;
                GUI.color = new Color(antC.r, antC.g, antC.b, antC.a * alfa);
                Redondo(rc, ataca ? new Color(0.22f, 0.12f, 0.02f, 0.92f) : new Color(0.3f, 0.05f, 0.03f, 0.92f), 14);
                Redondo(new Rect(rc.x + 2, rc.y + 2, rc.width - 4, 2), new Color(1f, 0.85f, 0.4f, 0.5f), 1);
                if (repintar) { GUI.DrawTexture(new Rect(rc.x + 8, rc.y + 6, 34, 34), texEstrella); GUI.DrawTexture(new Rect(rc.xMax - 42, rc.y + 6, 34, 34), texEstrella); }
                Contorno(rc, marcCartel, sc, new Color(0.08f, 0.03f, 0.01f, 0.95f), 1.3f);
                GUI.color = antC;
                GUI.matrix = antM;
            }

            DibujarChispas();
        }

        void Chispas(Vector2 c, bool ataca)
        {
            for (int i = 0; i < 14; i++)
            {
                float a = Random.Range(0f, Mathf.PI * 2f), v = Random.Range(90f, 230f);
                chispas.Add(new Chispa { p = c, v = new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * v + Vector2.up * -60f, nace = Time.unscaledTime, vida = Random.Range(0.5f, 0.9f), tam = Random.Range(7f, 15f), giro = Random.Range(-400f, 400f) });
            }
        }

        void DibujarChispas()
        {
            if (Event.current.type != EventType.Repaint || chispas.Count == 0) return;
            float t = Time.unscaledTime, dt = Time.unscaledDeltaTime;
            var antM = GUI.matrix;
            var antC = GUI.color;
            for (int i = chispas.Count - 1; i >= 0; i--)
            {
                var ch = chispas[i];
                float k = (t - ch.nace) / ch.vida;
                if (k >= 1) { chispas.RemoveAt(i); continue; }
                ch.v += Vector2.up * 380f * dt;
                ch.v *= 1f - 1.5f * dt;
                ch.p += ch.v * dt;
                chispas[i] = ch;
                float s = ch.tam * (1f - k * 0.6f);
                Transformar(ch.p, ch.giro * (t - ch.nace), 1, 1);
                GUI.color = new Color(1, 1, 1, antC.a * (1f - k));
                GUI.DrawTexture(new Rect(ch.p.x - s / 2, ch.p.y - s / 2, s, s), texEstrella);
                GUI.matrix = antM;
            }
            GUI.color = antC;
        }

        /// <summary>Abajo a la derecha, durante la batalla: velocidad (botón redondo) y terminar (botón rojo), en una fila.</summary>
        void BotonesBatalla(Batalla b, bool ataca)
        {
            var rTerm = new Rect(W - 222, H - 76, 208, 58);
            var rVel = new Rect(rTerm.x - 78, H - 80, 64, 64);
            bool rapido = velocidad > 1;
            if (BotonRedondo(rVel, null, "Velocidad", rapido ? texRedondoOro : null, rapido))
            {
                velocidad = velocidad >= 3 ? 1 : velocidad + 1;
                Time.timeScale = velocidad;
            }
            // dentro del botón: «×N» y unas flechas que corren más cuanto más rápido
            var sv = new GUIStyle(sTitulo) { fontSize = 22, alignment = TextAnchor.MiddleCenter, wordWrap = false, normal = { textColor = rapido ? new Color(0.35f, 0.18f, 0.02f) : Color.white } };
            Contorno(new Rect(rVel.x, rVel.y + 21, rVel.width, 30), "×" + velocidad, sv, rapido ? new Color(1f, 0.95f, 0.8f, 0.6f) : new Color(0.1f, 0.05f, 0.02f, 0.9f), rapido ? 0.8f : 1.3f);
            if (Event.current.type == EventType.Repaint)
            {
                float fase = (Time.unscaledTime * (0.8f + velocidad * 0.6f)) % 1f;
                var cf = rapido ? new Color(0.45f, 0.25f, 0.03f, 0.9f) : new Color(1f, 0.92f, 0.7f, 0.85f);
                for (int k = 0; k < velocidad + 1; k++)
                {
                    float x = rVel.x + 18 + k * 9 + fase * 4;
                    float y = rVel.y + 17;
                    Flecha(new Rect(x, y - 4, 8, 8), cf);
                }
            }
            string txt = ataca ? "Terminar batalla" : "Terminar";
            if (Boton(rTerm, txt, true, Ajustado(sBotonGrande, txt, rTerm.width))) j.TerminarBatalla();
        }

        /// <summary>El mismo estilo de botón con la letra justa para que el texto quepa en una línea.</summary>
        GUIStyle Ajustado(GUIStyle s, string txt, float ancho)
        {
            var st = new GUIStyle(s);
            var et = new GUIStyle(sEtiquetaBoton);
            int fs = st.fontSize;
            while (fs > 11) { et.fontSize = fs; if (et.CalcSize(new GUIContent(txt)).x <= ancho - 28) break; fs--; }
            st.fontSize = fs;
            return st;
        }

        /// <summary>Un triangulito que apunta a la derecha (para el botón de velocidad).</summary>
        void Flecha(Rect r, Color c)
        {
            for (int i = 0; i < 4; i++)
            {
                float h = r.height * (1f - i / 4f);
                Rellenar(new Rect(r.x + i * r.width / 4f, r.center.y - h / 2, r.width / 4f + 0.5f, h), c);
            }
        }
    }
}
