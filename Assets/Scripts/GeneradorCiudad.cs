using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Crea bases rivales (ciudades y puertos) para atacar y ejércitos para los asedios.
    /// En la ciudad, el núcleo (centro, almacenes y defensas) queda dentro de un anillo de murallas y los
    /// productores, cuarteles y campamentos fuera. En el puerto, las defensas vigilan la orilla y la capitanía
    /// queda tierra adentro, lejos del alcance de los barcos: hace falta desembarcar para llegar a ella.
    /// </summary>
    public static class GeneradorCiudad
    {
        /// <summary>Partida rival con una sola base del tipo pedido, sus recursos y sus tropas al nivel que toca.</summary>
        public static Partida Generar(Catalogo cat, Civilizacion civ, string baseTipo, int nivel, int semilla)
        {
            var rng = new System.Random(semilla);
            bool puerto = baseTipo == "puerto";
            nivel = Mathf.Clamp(nivel, 1, puerto ? 5 : 7);
            var lugares = puerto && civ.puertos != null && civ.puertos.Length > 0 ? civ.puertos : civ.lugares;
            var p = new Partida
            {
                civ = civ.id,
                nombre = lugares != null && lugares.Length > 0 ? lugares[rng.Next(lugares.Length)] : civ.ciudad,
                senor = civ.senores != null && civ.senores.Length > 0 ? civ.senores[rng.Next(civ.senores.Length)] : "",
            };
            var b = Base.Nueva(baseTipo, p.nombre);
            if (puerto) p.puerto = b; else p.ciudad = b;
            if (puerto) p.ciudad = new Base { tipo = "ciudad", nombre = civ.ciudad }; // solo para los niveles del centro
            p.Enlazar(cat);
            if (puerto) p.ciudad.Agregar("centro", 0, 0, Mathf.Min(7, nivel + 2), Reloj.Ahora);
            double ahora = Reloj.Ahora;

            int Nivel(string tipo)
            {
                var t = b.T(tipo);
                int max = 0;
                for (int n = 1; n <= t.NivelMaximo; n++) if (t.CentroPara(n) <= nivel) max = n;
                max = Mathf.Max(1, max);
                return rng.Next(Mathf.Max(1, max - 1), max + 1);
            }

            bool Colocar(string tipo, int cx, int cy, int separacion, System.Func<int, int, bool> permitido = null)
            {
                var t = b.T(tipo);
                for (int r = 0; r < Base.Tam; r++)
                {
                    var anillo = new List<Vector2Int>();
                    for (int dx = -r; dx <= r; dx++)
                        for (int dy = -r; dy <= r; dy++)
                            if (Mathf.Max(Mathf.Abs(dx), Mathf.Abs(dy)) == r) anillo.Add(new Vector2Int(dx, dy));
                    foreach (var d in anillo.OrderBy(_ => rng.Next()))
                    {
                        int x = cx + d.x - t.tamano / 2, y = cy + d.y - t.tamano / 2;
                        if (separacion > 0 && !b.Libre(x - separacion, y - separacion, t.tamano + separacion * 2)) continue;
                        if (!b.Libre(x, y, t.tamano)) continue;
                        if (permitido != null && !permitido(x, y)) continue;
                        b.Agregar(tipo, x, y, t.EsCentro ? nivel : Nivel(tipo), ahora);
                        return true;
                    }
                }
                return false;
            }

            // como Colocar, pero si no cabe con separación prueba pegado a los demás y, como último recurso, en cualquier
            // hueco de la parcela (con los edificios emblemáticos más grandes, en las bases altas el sitio se aprieta)
            bool ColocarComoSea(string tipo, int cx, int cy, int separacion, System.Func<int, int, bool> permitido = null)
            {
                if (Colocar(tipo, cx, cy, separacion, permitido)) return true;
                if (separacion > 0 && Colocar(tipo, cx, cy, 0, permitido)) return true;
                if (permitido != null && Colocar(tipo, cx, cy, 0)) return true;
                Debug.LogWarning("[SoE] GeneradorCiudad: no cabe " + tipo + " en " + civ.id + " " + baseTipo + " nivel " + nivel);
                return false;
            }

            int Cuantos(string tipo)
            {
                var t = b.T(tipo);
                return nivel < t.desbloqueaCentro ? 0 : t.Maximo(nivel);
            }

            int mx = Base.Tam / 2, my = puerto ? 37 : Base.Tam / 2;
            Colocar(b.TipoCentro, mx, my, 0);

            // núcleo amurallado
            var nucleo = new List<string>();
            var defensasNucleo = puerto ? new[] { "torrePuerto", "almacenPuerto" } : new[] { "torre", "catapulta", "especial", "almacenOro", "almacenGrano", "almacen" };
            foreach (var tipo in defensasNucleo) for (int i = 0; i < Cuantos(tipo); i++) nucleo.Add(tipo);
            var fuera = new List<string>();
            if (!puerto)
            {
                int torresFuera = nucleo.Count(x => x == "torre") > 2 ? 1 : 0;
                foreach (var tipo in nucleo.OrderBy(_ => rng.Next()))
                {
                    if (tipo == "torre" && torresFuera > 0) { torresFuera--; fuera.Add(tipo); continue; }
                    ColocarComoSea(tipo, mx + rng.Next(-2, 3), my + rng.Next(-2, 3), 1);
                }
            }
            else
            {
                // en el puerto, la mitad de las torres y todas las balistas y faros miran al mar
                int torres = nucleo.Count(x => x == "torrePuerto");
                foreach (var tipo in nucleo.OrderBy(_ => rng.Next()))
                {
                    if (tipo == "torrePuerto" && torres-- > (nucleo.Count(x => x == "torrePuerto") + 1) / 2) { fuera.Add(tipo); continue; }
                    ColocarComoSea(tipo, mx + rng.Next(-2, 3), my + rng.Next(-1, 2), 1);
                }
                for (int i = 0; i < Cuantos("balista"); i++) fuera.Add("balista");
                for (int i = 0; i < Cuantos("faro"); i++) fuera.Add("faro");
            }

            string tipoMuro = puerto ? "muroPuerto" : "muro";
            int x0 = b.edificios.Min(e => e.x) - 2, y0 = b.edificios.Min(e => e.y) - 2;
            int x1 = b.edificios.Max(e => e.x + b.T(e).tamano) + 1, y1 = b.edificios.Max(e => e.y + b.T(e).tamano) + 1;
            int muros = b.T(tipoMuro).Maximo(nivel);
            int nivelMuro = Nivel(tipoMuro);
            var perimetro = new List<Vector2Int>();
            for (int x = x0; x <= x1; x++) { perimetro.Add(new Vector2Int(x, y0)); perimetro.Add(new Vector2Int(x, y1)); }
            for (int y = y0 + 1; y < y1; y++) { perimetro.Add(new Vector2Int(x0, y)); perimetro.Add(new Vector2Int(x1, y)); }
            perimetro = perimetro.OrderBy(q => Mathf.Atan2(q.y - my, q.x - mx)).ToList();
            int inicio = puerto ? perimetro.FindIndex(q => q.y == y0) : rng.Next(perimetro.Count); // el puerto cierra primero el lado del mar
            if (inicio < 0) inicio = 0;
            for (int i = 0; i < perimetro.Count && muros > 0; i++)
            {
                var q = perimetro[(inicio + i) % perimetro.Count];
                if (!b.Libre(q.x, q.y, 1)) continue;
                b.Agregar(tipoMuro, q.x, q.y, nivelMuro, ahora);
                muros--;
            }

            bool FueraDelMuro(int x, int y) => x + 3 < x0 || y + 3 < y0 || x > x1 + 1 || y > y1 + 1;
            if (!puerto)
            {
                foreach (var tipo in fuera) ColocarComoSea(tipo, mx + rng.Next(-12, 13), my + rng.Next(-12, 13), 1, FueraDelMuro);
                foreach (var tipo in new[] { "mina", "granja", "aserradero", "cantera", "cuartel", "guarida", "campamento", "biblioteca", "laboratorio", "alquimia", "constructor" })
                {
                    int n = Cuantos(tipo);
                    if (b.T(tipo).categoria == "recurso") n = Mathf.Max(1, n - rng.Next(2));
                    if (nivel < b.T(tipo).desbloqueaCentro) n = 0;
                    for (int i = 0; i < n; i++)
                    {
                        float a = (float)rng.NextDouble() * Mathf.PI * 2;
                        int r = 9 + rng.Next(6);
                        ColocarComoSea(tipo, mx + Mathf.RoundToInt(Mathf.Cos(a) * r), my + Mathf.RoundToInt(Mathf.Sin(a) * r), 1, FueraDelMuro);
                    }
                }
            }
            else
            {
                // defensas de la orilla: en los espigones entre las calas y la dársena, a los lados de la dársena
                // y al fondo de las calas. Los faros, a la entrada de la dársena.
                var orilla = new List<Vector2Int> { new Vector2Int(11, 14), new Vector2Int(28, 14), new Vector2Int(11, 21), new Vector2Int(28, 21),
                                                    new Vector2Int(10, 27), new Vector2Int(29, 27), new Vector2Int(5, 29), new Vector2Int(34, 29) };
                orilla = orilla.OrderBy(_ => rng.Next()).ToList();
                int k = 0;
                foreach (var tipo in fuera.OrderBy(t => t == "faro" ? 0 : t == "balista" ? 1 : 2))
                {
                    var q = tipo == "faro" ? new Vector2Int(rng.Next(2) == 0 ? 14 : 25, 13) : orilla[k++ % orilla.Count];
                    ColocarComoSea(tipo, q.x, q.y, 1, FueraDelMuro);
                }
                // lo que vive del mar, junto al agua; lo demás, tierra adentro
                foreach (var tipo in new[] { "astillero", "darsena", "pesqueria", "lonja", "maderero", "canteraCostera", "tallerNaval", "constructorPuerto" })
                {
                    int n = Cuantos(tipo);
                    if (b.T(tipo).categoria == "recurso") n = Mathf.Max(1, n - rng.Next(2));
                    bool costa = tipo == "astillero" || tipo == "darsena" || tipo == "pesqueria" || tipo == "lonja";
                    for (int i = 0; i < n; i++)
                    {
                        int x = costa ? (rng.Next(2) == 0 ? rng.Next(10, 15) : rng.Next(25, 30)) : rng.Next(3, 37);
                        int y = costa ? 13 + rng.Next(12) : 31 + rng.Next(7);
                        ColocarComoSea(tipo, x, y, 1, FueraDelMuro);
                    }
                }
            }

            // recursos guardados y tropas al nivel que permite su centro
            foreach (Recurso r in System.Enum.GetValues(typeof(Recurso)))
                p.tesoro[r] = b.CapacidadPropia(r) * (0.35 + rng.NextDouble() * 0.45);
            foreach (var e in b.edificios.Where(e => b.T(e).categoria == "recurso"))
                e.almacenado = b.T(e).Nivel(e.nivel).capacidad * (0.3 + rng.NextDouble() * 0.6);
            foreach (var t in cat.TropasDe(civ, baseTipo).Concat(cat.HeroesDe(civ, baseTipo)))
            {
                int tope = Mathf.Max(1, p.TopeTropa(t));
                if (t.heroe) p.Heroe(t.id).nivel = tope;
                else p.nivelesTropa.Add(new NivelId { id = t.id, n = Mathf.Max(1, tope - rng.Next(2)) });
            }
            return p;
        }

        /// <summary>Espacio de ejército que tiene una base de cierto nivel con todo construido.</summary>
        public static int EspacioDeNivel(Catalogo cat, Civilizacion civ, string baseTipo, int nivel)
        {
            int total = 0;
            foreach (var e in cat.Edificios.Where(x => x.@base == baseTipo && x.categoria == "militar"))
            {
                var t = cat.Tipo(civ, e.tipo);
                int n = nivel < t.desbloqueaCentro ? 0 : t.Maximo(nivel);
                int lv = 0;
                for (int k = 1; k <= t.NivelMaximo; k++) if (t.CentroPara(k) <= nivel) lv = k;
                if (lv > 0) total += n * t.Nivel(lv).capacidad;
            }
            return total;
        }

        /// <summary>Ejército de la máquina para asediar una base de cierto nivel.</summary>
        public static Dictionary<string, int> Ejercito(Catalogo cat, Partida atacante, string baseTipo, int nivel, int semilla)
        {
            var rng = new System.Random(semilla);
            var civ = atacante.Civ;
            int espacio = Mathf.RoundToInt(EspacioDeNivel(cat, civ, baseTipo, nivel) * 0.8f);
            var tropas = cat.TropasDe(civ, baseTipo).Where(t => !t.heroe && atacante.CentroDesbloqueo(t) <= nivel).ToList();
            var r = new Dictionary<string, int>();
            if (tropas.Count == 0) return r;
            var tanque = tropas.Where(t => t.objetivo == "defensas" || t.EsCriatura || t.vida >= 400).OrderBy(_ => rng.Next()).FirstOrDefault();
            if (tanque != null && espacio >= tanque.espacio * 2)
            {
                int n = Mathf.Max(1, espacio / 3 / tanque.espacio);
                r[tanque.id] = n;
                espacio -= n * tanque.espacio;
            }
            int vueltas = 0;
            while (espacio > 0 && vueltas++ < 300)
            {
                var t = tropas[rng.Next(tropas.Count)];
                if (t.espacio > espacio) { if (tropas.All(x => x.espacio > espacio)) break; continue; }
                r.TryGetValue(t.id, out int v); r[t.id] = v + 1;
                espacio -= t.espacio;
            }
            foreach (var h in cat.HeroesDe(civ, baseTipo)) if (h.centro <= nivel) r[h.id] = 1;
            return r;
        }
    }
}
