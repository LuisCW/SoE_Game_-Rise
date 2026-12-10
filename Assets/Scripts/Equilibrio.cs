using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Banco de pruebas de equilibrio. Lo arranca AutoPrueba con «-equilibrio»; «-modo» elige qué se mide:
    ///
    /// · tropas: valor de cada tropa por espacio. A un ejército base se le suma la misma cantidad de espacio de la
    ///   tropa que se prueba y se mide cuánta vida de edificios destruye de más, comparado con sumar infantería básica.
    ///   Así cuentan solos el daño en área (contra edificios juntos y muros), las defensas de área contra las tropas
    ///   amontonadas, las curas en área, el alcance, los objetivos preferidos, etc.
    /// · heroes: cada héroe y almirante con su habilidad y sin ella, sobre el mismo ejército base.
    /// · civs: cada civilización ataca a las demás con un ejército completo, en la ciudad y en el puerto.
    /// · todo: las tres cosas.
    ///
    /// Las batallas son reproducibles (paso fijo y semilla) y van muy aceleradas. Los resultados se escriben en
    /// «equilibrio_&lt;modo&gt;.csv» en la carpeta de «-capturas» y los analiza Herramientas/analizar_equilibrio.py.
    /// Opciones: «-civs imperio,zahar» (solo esas atacan), «-capas 3» (bases distintas contra las que se prueba),
    /// «-reps 2» (cada batalla se repite con otro azar y otro punto de despliegue, para que el ruido no engañe).
    /// </summary>
    public class Equilibrio : MonoBehaviour
    {
        public const int NivelCiudad = 6, NivelPuerto = 5;
        Catalogo cat;
        string carpeta;
        int capas = 3, reps = 2;
        StreamWriter csv;
        int hechas;
        float inicio;

        public IEnumerator Correr(Juego j, string carpetaSalida)
        {
            cat = j.Cat;
            carpeta = carpetaSalida;
            string modo = Juego.Argumento("-modo") ?? "todo";
            int.TryParse(Juego.Argumento("-capas") ?? "3", out capas);
            capas = Mathf.Clamp(capas, 1, 4);
            int.TryParse(Juego.Argumento("-reps") ?? "2", out reps);
            reps = Mathf.Clamp(reps, 1, 6);
            var filtro = Juego.Argumento("-civs");
            // «-sinGuardias»: las bases rivales sin héroes defensores (para comparar con las mediciones anteriores)
            Batalla.HeroesDefienden = !System.Environment.GetCommandLineArgs().Contains("-sinGuardias");
            var atacantes = cat.Civs.Where(c => filtro == null || filtro.Split(',').Contains(c.id)).ToList();
            inicio = Time.realtimeSinceStartup;
            Time.timeScale = 1f;

            if (modo == "tropas" || modo == "todo")
            {
                Abrir("tropas" + Sufijo(filtro));
                foreach (var civ in atacantes) { yield return Tropas(civ, "ciudad", NivelCiudad); yield return Tropas(civ, "puerto", NivelPuerto); }
                csv.Close();
            }
            if (modo == "heroes" || modo == "todo")
            {
                Abrir("heroes" + Sufijo(filtro));
                foreach (var civ in atacantes) { yield return Heroes(civ, "ciudad", 7); yield return Heroes(civ, "puerto", NivelPuerto); }
                csv.Close();
            }
            if (modo == "civs" || modo == "todo")
            {
                Abrir("civs" + Sufijo(filtro));
                foreach (var civ in atacantes) { yield return Civs(civ, "ciudad", 5); yield return Civs(civ, "puerto", 4); }
                csv.Close();
            }
            Debug.Log("[SoE-Equilibrio] " + hechas + " batallas en " + Mathf.RoundToInt(Time.realtimeSinceStartup - inicio) + " s.");
        }

        static string Sufijo(string filtro) => string.IsNullOrEmpty(filtro) ? "" : "_" + filtro.Replace(',', '_');

        void Abrir(string nombre)
        {
            csv = new StreamWriter(Path.Combine(carpeta, "equilibrio_" + nombre + ".csv"), false, new System.Text.UTF8Encoding(false));
            csv.WriteLine("modo;civ;base;nivel;config;prueba;espacio;defensor;semilla;porcentaje;estrellas;centro;vidaDestruida;vidaTotal;" +
                          "danoPrueba;danoHabilidad;naval0;naval1;naval2;navalOcioso;navalTotal;usadas;perdidas;segundos");
            csv.Flush();
        }

        // ───────────────────────── partidas de prueba ─────────────────────────

        /// <summary>Partida atacante con su centro al nivel pedido y todas las tropas y héroes al tope que permite.</summary>
        Partida Atacante(Civilizacion civ, string baseTipo, int nivel)
        {
            var p = GeneradorCiudad.Generar(cat, civ, baseTipo, nivel, 999);
            p.nivelesTropa.Clear();
            foreach (var t in cat.TropasDe(civ, baseTipo))
            {
                int tope = Mathf.Max(1, p.TopeTropa(t));
                if (t.heroe) p.Heroe(t.id).nivel = tope;
                else p.nivelesTropa.Add(new NivelId { id = t.id, n = tope });
            }
            // las tropas que desembarcan los transportes son de la ciudad: también al tope del puerto
            foreach (var t in cat.TropasDe(civ, baseTipo).Where(t => !string.IsNullOrEmpty(t.carga)))
                if (cat.Tropa(t.carga) is TipoTropa c && p.nivelesTropa.All(x => x.id != c.id))
                    p.nivelesTropa.Add(new NivelId { id = c.id, n = Mathf.Max(1, Mathf.Min(c.nivelMaximo, nivel)) });
            return p;
        }

        /// <summary>Bases rivales (civilización y trazado) y, para cada una, las repeticiones.</summary>
        List<(Civilizacion civ, int semilla, int rep)> Defensores(Civilizacion atac)
        {
            var otras = cat.Civs.Where(c => c.id != atac.id).ToList();
            int i0 = cat.Civs.IndexOf(atac);
            var r = new List<(Civilizacion, int, int)>();
            for (int k = 0; k < capas; k++)
                for (int q = 0; q < reps; q++) r.Add((otras[(i0 + k) % otras.Count], 4100 + k * 37, q));
            return r;
        }

        static int Orden(TipoTropa t) => t.heroe ? 5 : t.clase == "curandero" ? 4 : t.objetivo == "defensas" || t.vida >= 500 ? 0 : t.Distancia ? 2 : 1;

        /// <summary>Juega una batalla entera y escribe una fila.</summary>
        IEnumerator Jugar(string modo, Civilizacion civ, string baseTipo, int nivel, string config, string prueba, Partida atac,
                          Dictionary<string, int> ejercito, Civilizacion def, int semilla, bool habilidades, int rep = 0)
        {
            var rival = GeneradorCiudad.Generar(cat, def, baseTipo, nivel, semilla);
            var go = new GameObject("Batalla de prueba");
            var b = go.AddComponent<Batalla>();
            b.Iniciar(cat, rival.BaseDe(baseTipo), atac, ejercito, true, semilla + 7919 * rep);
            b.AutoHabilidades = habilidades;
            b.PasoFijo = 0.05f;
            b.PasosPorFrame = 400;
            b.Vista.gameObject.SetActive(false);

            // despliegue: lo que aguanta primero, luego el daño, los curanderos y los héroes, repartido por un lado
            var celdas = new List<Vector2Int>();
            if (baseTipo == "puerto") { for (int x = 3; x <= 37; x += 2) for (int y = 3; y <= 7; y += 2) celdas.Add(new Vector2Int(x, y)); }
            else for (int x = 6; x <= 34; x++) celdas.Add(new Vector2Int(x, 1));
            celdas = celdas.Where(q => b.PuedeDesplegar(q.x, q.y)).ToList();
            float t = 0;
            int k = 0;
            foreach (var g in ejercito.Where(kv => kv.Value > 0).GroupBy(kv => Orden(cat.Tropa(kv.Key))).OrderBy(g => g.Key))
            {
                foreach (var kv in g)
                    for (int i = 0; i < kv.Value; i++) { b.Programar(t, kv.Key, celdas[(k * 7 + i + rep * 5) % celdas.Count]); k++; t += 0.08f; }
                t += 1.5f;
            }

            while (b.Estado != EstadoBatalla.Terminada) yield return null;
            var r = b.Resultado;
            float danoPrueba = 0, danoHab = 0;
            foreach (var kv in b.DanoPor)
            {
                if (kv.Key.StartsWith("hab:")) danoHab += kv.Value;
                else if (prueba != null && kv.Key == prueba) danoPrueba += kv.Value;
            }
            int espacio = ejercito.Sum(kv => cat.Tropa(kv.Key).espacio * kv.Value);
            var inv = CultureInfo.InvariantCulture;
            csv.WriteLine(string.Join(";", new[]
            {
                modo, civ.id, baseTipo, nivel.ToString(), config, prueba ?? "", espacio.ToString(), def.id, (semilla * 10 + rep).ToString(),
                r.porcentaje.ToString("0.0", inv), r.estrellas.ToString(), r.centroDestruido ? "1" : "0",
                b.VidaDestruida.ToString("0", inv), b.VidaTotal.ToString("0", inv), danoPrueba.ToString("0", inv), danoHab.ToString("0", inv),
                b.DanoNavalMinuto[0].ToString("0", inv), b.DanoNavalMinuto[1].ToString("0", inv), b.DanoNavalMinuto[2].ToString("0", inv),
                b.NavalOcioso.ToString("0.0", inv), b.NavalTotal.ToString("0.0", inv),
                r.usadas.Values.Sum().ToString(), r.perdidas.Values.Sum().ToString(), b.Segundos.ToString("0.0", inv),
            }));
            csv.Flush();
            hechas++;
            if (hechas % 10 == 0) Debug.Log("[SoE-Equilibrio] " + hechas + " batallas (" + Mathf.RoundToInt(Time.realtimeSinceStartup - inicio) + " s)");
            Destroy(go);
            yield return null;
        }

        static void Sumar(Dictionary<string, int> d, string id, int n) { if (n <= 0) return; d.TryGetValue(id, out int v); d[id] = v + n; }

        // ───────────────────────── modos ─────────────────────────

        IEnumerator Tropas(Civilizacion civ, string baseTipo, int nivel)
        {
            var atac = Atacante(civ, baseTipo, nivel);
            var tropas = cat.TropasDe(civ, baseTipo).Where(t => !t.heroe && atac.CentroDesbloqueo(t) <= nivel).ToList();
            int cap = GeneradorCiudad.EspacioDeNivel(cat, civ, baseTipo, nivel);
            int ds = Mathf.RoundToInt(cap * 0.3f);
            // ejército base mixto, como uno de verdad (un tanque y de todo un poco) al 45 % del espacio: así una
            // tropa vale por lo que añade a un ejército normal y no solo por aguantar delante de tropas pequeñas
            var mezcla = GeneradorCiudad.Ejercito(cat, atac, baseTipo, nivel, 2024 + civ.id.Length)
                                        .Where(kv => !cat.Tropa(kv.Key).heroe)
                                        .ToDictionary(kv => kv.Key, kv => Mathf.Max(1, Mathf.RoundToInt(kv.Value * 0.45f / 0.8f)));

            foreach (var (def, semilla, rep) in Defensores(civ))
            {
                yield return Jugar("tropas", civ, baseTipo, nivel, "base", null, atac, new Dictionary<string, int>(mezcla), def, semilla, false, rep);
                foreach (var t in tropas)
                {
                    var e = new Dictionary<string, int>(mezcla);
                    Sumar(e, t.id, Mathf.Max(1, Mathf.RoundToInt(ds / (float)t.espacio)));
                    yield return Jugar("tropas", civ, baseTipo, nivel, "mas", t.id, atac, e, def, semilla, false, rep);
                }
            }
        }

        IEnumerator Heroes(Civilizacion civ, string baseTipo, int nivel)
        {
            var atac = Atacante(civ, baseTipo, nivel);
            var heroes = cat.HeroesDe(civ, baseTipo);
            foreach (var (def, semilla, rep) in Defensores(civ))
            {
                var base0 = GeneradorCiudad.Ejercito(cat, atac, baseTipo, nivel, 555)
                                           .Where(kv => !cat.Tropa(kv.Key).heroe)
                                           .ToDictionary(kv => kv.Key, kv => Mathf.Max(1, Mathf.RoundToInt(kv.Value * 0.6f)));
                yield return Jugar("heroes", civ, baseTipo, nivel, "base", null, atac, new Dictionary<string, int>(base0), def, semilla, false, rep);
                foreach (var h in heroes)
                {
                    var e = new Dictionary<string, int>(base0) { [h.id] = 1 };
                    yield return Jugar("heroes", civ, baseTipo, nivel, "sin", h.id, atac, e, def, semilla, false, rep);
                    e = new Dictionary<string, int>(base0) { [h.id] = 1 };
                    yield return Jugar("heroes", civ, baseTipo, nivel, "con", h.id, atac, e, def, semilla, true, rep);
                }
            }
        }

        IEnumerator Civs(Civilizacion civ, string baseTipo, int nivel)
        {
            var atac = Atacante(civ, baseTipo, nivel);
            foreach (var def in cat.Civs.Where(c => c.id != civ.id))
                for (int s = 0; s < 2 * reps; s++)
                {
                    var e = GeneradorCiudad.Ejercito(cat, atac, baseTipo, nivel, 300 + s * 11 + def.id.Length)
                                           .ToDictionary(kv => kv.Key, kv => cat.Tropa(kv.Key).heroe ? 1 : Mathf.RoundToInt(kv.Value / 0.8f));
                    yield return Jugar("civs", civ, baseTipo, nivel, "completo", null, atac, e, def, 7000 + s * 13, true);
                }
        }
    }
}
