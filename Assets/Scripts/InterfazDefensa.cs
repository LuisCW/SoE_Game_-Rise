using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Lo que ve el defensor: durante un asedio o un ataque naval, una tira con el ejército enemigo (cuántas tropas de
    /// cada tipo esperan, cuántas luchan y cuántas han caído); en el resultado, con qué te atacaron; y en la crónica, el
    /// registro de defensas con cada ataque sufrido, como el de Clash.
    /// </summary>
    public partial class Interfaz
    {
        bool cronicaDefensas;

        /// <summary>Para la prueba automática: abre la crónica en la pestaña de defensas.</summary>
        public void AbrirDefensasPrueba() { Abierto = Panel.Cronica; cronicaDefensas = true; }
        Vector2 scrollDefensas;

        /// <summary>La foto de una tropa enemiga: el retrato si es un héroe con imagen, si no su figura 3D.</summary>
        Texture FotoTropa(Civilizacion civ, TipoTropa t, out bool retrato)
        {
            var r = t.heroe ? Retrato(t.id) : null;
            retrato = r != null;
            if (retrato) return r;
            return civ != null ? Miniaturas.I?.Tropa(civ, t) : null;
        }

        /// <summary>Abajo, durante la defensa: el ejército del atacante tipo por tipo.</summary>
        void EjercitoEnemigo(Batalla b)
        {
            var filas = b.ResumenAtacante();
            if (filas.Count == 0) return;
            float bw = 90, bh = 116, sep = 6;
            float total = filas.Count * (bw + sep) - sep;
            float hueco = W - 316 - 20;                 // a la derecha están los botones de velocidad y terminar
            if (total > hueco) { bw = Mathf.Max(64, (hueco + sep) / filas.Count - sep); bh = bw * 1.29f; total = filas.Count * (bw + sep) - sep; }
            float x0 = Mathf.Max(10, Mathf.Min(W * 0.5f - total * 0.5f - 110, W - 316 - total));
            var civ = b.CivAtacante;

            // cabecera: de quién es el ejército y la leyenda de los números
            var cab = new Rect(x0, H - bh - 50, Mathf.Max(total, 420), 30);
            Registrar(cab);
            Redondo(cab, new Color(0.1f, 0.03f, 0.02f, 0.82f), 12);
            Icono(new Rect(cab.x + 6, cab.y + 2, 26, 26), Ic("espadas"));
            int quedan = filas.Sum(f => f.reserva + f.campo), caidas = filas.Sum(f => f.caidas);
            GUI.Label(new Rect(cab.x + 38, cab.y, cab.width - 44, cab.height),
                      "<b>Ejército de " + civ.nombre + "</b>   <size=12><color=#d8ccb4>×  por desplegar   ·   </color><color=#ffd27a>en el campo</color><color=#d8ccb4>   ·   </color><color=#ff8a70>caídas</color>" +
                      "<color=#d8ccb4>   —   quedan " + quedan + ", caídas " + caidas + "</color></size>",
                      new GUIStyle(sTexto) { fontSize = 14, wordWrap = false, alignment = TextAnchor.MiddleLeft, padding = new RectOffset(0, 0, 0, 0) });

            string encimaTxt = null;
            Rect encimaR = default;
            for (int i = 0; i < filas.Count; i++)
            {
                var f = filas[i];
                var r = new Rect(x0 + i * (bw + sep), H - bh - 14, bw, bh);
                Registrar(r);
                bool vivas = f.reserva + f.campo > 0;
                bool encima = r.Contains(Event.current.mousePosition);
                if (f.campo > 0) Halo(new Rect(r.x - 14, r.y - 14, r.width + 28, r.height + 28), new Color(1f, 0.35f, 0.2f, 0.22f + 0.1f * Mathf.Sin(Time.unscaledTime * 3 + i)));
                Dibujar(f.t.heroe ? sTarjetaSel : sTarjeta, r, encima ? new Color(1.15f, 1.1f, 1.1f) : new Color(1f, 0.82f, 0.78f));
                var fr = new Rect(r.x + 4, r.y + 4, r.width - 8, r.height - 30);
                FondoFoto(fr, new Color(0.9f, 0.25f, 0.15f), !vivas, 7);
                var foto = FotoTropa(civ, f.t, out bool esRetrato);
                var ant = GUI.color;
                if (!vivas) GUI.color = new Color(0.4f, 0.4f, 0.4f, ant.a);
                if (foto != null && Event.current.type == EventType.Repaint)
                    GUI.DrawTexture(new Rect(fr.x + 2, fr.y + 2, fr.width - 4, fr.height - 4), foto, esRetrato ? ScaleMode.ScaleAndCrop : ScaleMode.ScaleToFit);
                GUI.color = ant;
                // por desplegar, arriba a la izquierda
                Sombreado(new Rect(r.x + 6, r.y + 2, r.width - 12, 24), "<b>" + (f.reserva > 0 ? "×" + f.reserva : "—") + "</b>",
                          new GUIStyle(sTexto) { fontSize = 18, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) }, 1.5f);
                // en el campo y caídas, como dos pastillas al pie de la foto
                float py = fr.yMax - 22;
                if (f.campo > 0)
                {
                    var pc = new Rect(fr.x + 2, py, fr.width * 0.5f - 3, 20);
                    Redondo(pc, new Color(0.35f, 0.24f, 0.02f, 0.92f), 9);
                    GUI.Label(pc, "<b>" + f.campo + "</b>", new GUIStyle(sTextoC) { fontSize = 12, padding = new RectOffset(0, 0, 0, 0), normal = { textColor = new Color(1f, 0.85f, 0.45f) } });
                }
                if (f.caidas > 0)
                {
                    var pm = new Rect(fr.xMax - fr.width * 0.5f + 1, py, fr.width * 0.5f - 3, 20);
                    Redondo(pm, new Color(0.4f, 0.05f, 0.03f, 0.92f), 9);
                    GUI.Label(pm, "<b>† " + f.caidas + "</b>", new GUIStyle(sTextoC) { fontSize = 12, padding = new RectOffset(0, 0, 0, 0), normal = { textColor = new Color(1f, 0.6f, 0.5f) } });
                }
                var nr = new Rect(r.x + 4, r.yMax - 25, r.width - 8, 21);
                Dibujar(sPildora, nr);
                var sN = new GUIStyle(sTextoC) { fontSize = 11, wordWrap = false, padding = new RectOffset(2, 2, 0, 0) };
                string rot = f.t.nombre;
                while (rot.Length > 4 && sN.CalcSize(new GUIContent(rot)).x > nr.width - 4) rot = rot.Substring(0, rot.Length - 2) + "…";
                GUI.Label(nr, rot, sN);
                if (encima)
                {
                    encimaR = r;
                    encimaTxt = "<b>" + f.t.nombre + "</b>  <size=12><color=#d8ccb4>" + ClaseTxt(f.t) + " · Nv " + Mathf.Max(1, b.Atacante.NivelTropa(f.t.id)) + "</color></size>\n" +
                                "<size=13>Trajo " + f.total + ": " + f.reserva + " por desplegar, " + f.campo + " en el campo, " + f.caidas + " caídas.</size>" +
                                (string.IsNullOrEmpty(f.t.descripcion) ? "" : "\n<size=12><i>" + f.t.descripcion + "</i></size>");
                }
            }
            // la ficha rápida de la tropa bajo el ratón
            if (encimaTxt != null)
            {
                var s = new GUIStyle(sTexto) { fontSize = 15, wordWrap = true };
                float w = 340, h = s.CalcHeight(new GUIContent(encimaTxt), w - 24) + 18;
                var tr = new Rect(Mathf.Clamp(encimaR.center.x - w / 2, 10, W - w - 10), encimaR.y - 56 - h, w, h);
                Caja(tr);
                GUI.Label(new Rect(tr.x + 12, tr.y + 8, w - 24, h - 12), encimaTxt, s);
            }
        }

        /// <summary>En el resultado de una defensa: una fila con las tropas del atacante (cuántas trajo y cuántas cayeron).</summary>
        float FilaEjercitoResultado(Rect r, ResultadoBatalla res)
        {
            if (res.ejercito.Count == 0) return 0;
            var civ = j.Cat.Civ(res.civAtacante);
            GUI.Label(new Rect(r.x, r.y, r.width, 22), "Te atacaron con", sOro);
            var ids = res.ejercito.Keys.ToList();
            float cw = Mathf.Min(70, (r.width + 6) / ids.Count - 6);
            for (int i = 0; i < ids.Count; i++)
            {
                var t = j.Cat.Tropa(ids[i]);
                if (t == null) continue;
                var c = new Rect(r.x + i * (cw + 6), r.y + 24, cw, cw);
                Dibujar(t.heroe ? sTarjetaSel : sTarjeta, c);
                var foto = FotoTropa(civ, t, out bool esRetrato);
                if (foto != null && Event.current.type == EventType.Repaint)
                    GUI.DrawTexture(new Rect(c.x + 4, c.y + 4, c.width - 8, c.height - 8), foto, esRetrato ? ScaleMode.ScaleAndCrop : ScaleMode.ScaleToFit);
                Sombreado(new Rect(c.x + 4, c.y + 1, c.width - 6, 20), "<b>×" + res.ejercito[ids[i]] + "</b>", new GUIStyle(sTexto) { fontSize = 14, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) }, 1.3f);
                res.perdidas.TryGetValue(ids[i], out int caidas);
                if (caidas > 0)
                    Sombreado(new Rect(c.x, c.yMax - 20, c.width - 4, 18), "<b>†" + caidas + "</b>",
                              new GUIStyle(sTexto) { fontSize = 12, alignment = TextAnchor.LowerRight, wordWrap = false, padding = new RectOffset(0, 0, 0, 0), normal = { textColor = new Color(1f, 0.55f, 0.45f) } }, 1.2f);
            }
            return 24 + cw + 4;
        }

        /// <summary>La pestaña «Defensas» de la crónica: cada ataque sufrido con su ejército.</summary>
        void RegistroDefensas(Rect vista)
        {
            var p = j.Partida;
            if (p.defensas.Count == 0)
            {
                GUI.Label(new Rect(vista.x, vista.y + 30, vista.width, 60),
                          "Aún no te ha atacado nadie.\n<size=13><color=#c8bca4>Con «Simular un asedio» (o «Simular un ataque» en el puerto) otra civilización ataca tu base y el ataque queda aquí.</color></size>",
                          new GUIStyle(sTextoC) { fontSize = 16 });
                return;
            }
            float alto = 128, ancho = vista.width - 22;
            scrollDefensas = GUI.BeginScrollView(vista, scrollDefensas, new Rect(0, 0, ancho, p.defensas.Count * (alto + 8) + 6));
            for (int i = 0; i < p.defensas.Count; i++)
            {
                var d = p.defensas[i];
                var civ = j.Cat.Civ(d.civ);
                var r = new Rect(0, 4 + i * (alto + 8), ancho, alto);
                Dibujar(sTarjeta, r, d.Cayo ? new Color(1f, 0.8f, 0.76f) : new Color(0.82f, 0.95f, 0.85f));
                // el escudo de la civilización con las estrellas que se llevaron
                var esc = new Rect(r.x + 10, r.y + 10, 76, 76);
                var antC = GUI.color;
                GUI.color = civ != null ? civ.Estandarte : Color.gray;
                if (Event.current.type == EventType.Repaint) GUI.DrawTexture(esc, texDisco);
                GUI.color = antC;
                if (civ != null) Icono(new Rect(esc.x + 4, esc.y + 4, esc.width - 8, esc.height - 8), Miniaturas.I?.Edificio(civ, j.Cat.Tipo(civ, "centro"), 3));
                Estrellas(new Rect(r.x + 6, r.y + 88, 84, 30), d.estrellas);
                // quién, cuándo y cómo acabó
                string estado = d.Cayo ? "<color=#ff8a70><b>" + (d.baseTipo == "puerto" ? "El puerto cayó" : "La ciudad cayó") + "</b></color>  " + d.estrellas + "★ · " + d.porcentaje + " %"
                                       : "<color=#9fe07a><b>¡Resistió!</b></color>  " + d.porcentaje + " % destruido";
                GUI.Label(new Rect(r.x + 98, r.y + 6, ancho - 110, 24), "<b>" + (civ != null ? civ.nombre : d.civ) + "</b>  <size=13><color=#d8ccb4>" + d.atacante + " · " + d.fecha + " · " +
                          (d.baseTipo == "puerto" ? "ataque naval" : "asedio") + "</color></size>", new GUIStyle(sTexto) { fontSize = 17, wordWrap = false, clipping = TextClipping.Clip });
                GUI.Label(new Rect(r.x + 98, r.y + 28, 360, 22), estado, new GUIStyle(sTexto) { fontSize = 14, wordWrap = false });
                // lo que se llevaron
                float bx = r.x + 98;
                for (int k = 0; k < 4; k++)
                {
                    if (d.botin == null || k >= d.botin.Length || d.botin[k] <= 0) continue;
                    Icono(new Rect(bx, r.y + 50, 22, 22), IconoRecurso((Recurso)k));
                    var sb = new GUIStyle(sTexto) { fontSize = 13, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) };
                    string txt = "−" + Texto.Num(d.botin[k]);
                    GUI.Label(new Rect(bx + 24, r.y + 51, 80, 20), txt, sb);
                    bx += 34 + sb.CalcSize(new GUIContent(txt)).x;
                }
                // las tropas con que vinieron
                float tx = r.x + 98, ty = r.y + 76, tam = 46;
                foreach (var tr in d.tropas)
                {
                    var t = j.Cat.Tropa(tr.id);
                    if (t == null || tx + tam > r.xMax - 8) continue;
                    var c = new Rect(tx, ty, tam, tam);
                    Redondo(c, new Color(0.06f, 0.045f, 0.035f, 0.85f), 7);
                    var foto = FotoTropa(civ, t, out bool esRetrato);
                    if (foto != null && Event.current.type == EventType.Repaint)
                        GUI.DrawTexture(new Rect(c.x + 2, c.y + 2, c.width - 4, c.height - 4), foto, esRetrato ? ScaleMode.ScaleAndCrop : ScaleMode.ScaleToFit);
                    Sombreado(new Rect(c.x + 3, c.y, c.width - 4, 16), "<b>×" + tr.n + "</b>", new GUIStyle(sTexto) { fontSize = 12, wordWrap = false, padding = new RectOffset(0, 0, 0, 0) }, 1.1f);
                    int caidas = d.caidas?.Where(x => x.id == tr.id).Sum(x => x.n) ?? 0;
                    if (caidas > 0)
                        Sombreado(new Rect(c.x, c.yMax - 16, c.width - 2, 15), "<b>†" + caidas + "</b>",
                                  new GUIStyle(sTexto) { fontSize = 11, alignment = TextAnchor.LowerRight, wordWrap = false, padding = new RectOffset(0, 0, 0, 0), normal = { textColor = new Color(1f, 0.55f, 0.45f) } }, 1.1f);
                    tx += tam + 5;
                }
            }
            GUI.EndScrollView();
        }
    }
}
