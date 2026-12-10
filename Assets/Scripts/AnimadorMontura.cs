using System;
using System.Collections.Generic;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Anima por código una montura o una criatura de cuatro patas de Resources/Modelos/Monturas (Herramientas/blender_monturas.py):
    /// el caballo y los felinos al paso y al galope, el elefante a su paso lento, los reptiles (cocodrilo, makara) reptando con
    /// las patas abiertas y el cuerpo ondulando; la cabeza que cabecea con la marcha, la cola, y en el elefante la trompa y las
    /// orejas. Va en el contenedor (mirando hacia +z): mide lo que se mueve para saber a qué paso va. Cuando cae el jinete (o
    /// muere la criatura, si no lleva jinete), se desploma de lado.
    ///
    /// Huesos: cuerpo, cuello, cabeza, cola, pata_DI/DD/TI/TD_1..3 (delantera/trasera, izquierda/derecha, de arriba abajo);
    /// el elefante, además, trompa_1..4 y oreja_I / oreja_D; las criaturas, cola_1..n (la cola en cadena), ala_I / ala_I_2 /
    /// ala_D / ala_D_2 (hombro→muñeca, muñeca→punta) y mandibula. Los giros se dan en los ejes de la montura (x a su derecha,
    /// y arriba, z delante), alrededor de cada articulación, como en el Animador de las figuras. Los lados (alas, patas de los
    /// reptiles) se reconocen por dónde está cada hueso, no por el nombre.
    ///
    /// También los insectos (seis patas: pata_MI / pata_MD en medio; marchan en trípode; pinza_I / pinza_D), las serpientes
    /// (cola_1..n es todo el cuerpo detrás del cuello: una onda lo recorre al reptar; se echan atrás y golpean) y el kraken
    /// (brazo_A_1..n, los brazos en cadena alrededor del manto: se enroscan, ondulan y azotan).
    /// </summary>
    public class AnimadorMontura : MonoBehaviour
    {
        public enum Andar { Caballo, Elefante, Reptil, Insecto, Serpiente, Kraken }

        class B { public Transform t; public Quaternion restLocal, restModel; public Vector3 restModelPos; public float lado; }

        readonly Dictionary<string, B> huesos = new Dictionary<string, B>();
        readonly List<B> cola = new List<B>();
        // las ruedas de los carros (huesos «rueda_*» en el eje): ruedan lo que avanza el carro; el radio es su altura
        readonly List<B> ruedas = new List<B>();
        float giroRuedas;
        Andar andar;
        bool elefante => andar == Andar.Elefante;
        bool reptil => andar == Andar.Reptil;
        bool insecto => andar == Andar.Insecto;
        bool serpiente => andar == Andar.Serpiente;
        bool kraken => andar == Andar.Kraken;
        bool sinGalope => andar != Andar.Caballo;
        // los brazos del kraken: la cadena de cada uno y hacia dónde sale (en horizontal, en los ejes del modelo)
        readonly List<List<B>> brazos = new List<List<B>>();
        readonly List<Vector3> dirBrazo = new List<Vector3>();
        bool colaAlzada;        // la cola de escorpión: sube por encima del lomo (golpea hacia delante)
        float unidadesPorMetro = 1f;   // del contenedor (para medir la velocidad en metros de verdad)
        float vel, fase, tiempo, semilla, wMarcha, kGalope, kVuelo;
        Vector3 ultimaPos; bool primera = true;
        float tAtaque = -1, durAtaque = 0.7f;
        float tCaida = -1, muertoDesde = -1, alturaCaida;
        Action alMorir;
        Quaternion rotRaiz; Vector3 posRaiz;
        /// <summary>El jinete que manda (si cae, la montura se desploma).</summary>
        public Animador Jinete;
        /// <summary>Vuela (mantícora, esfinge): en el aire recoge las patas y bate las alas.</summary>
        public bool Vuela;
        public bool Congelado;
        public bool Muriendo => tCaida >= 0;

        public static AnimadorMontura Poner(Transform cont, Transform modelo, bool esElefante, float unidadesPorMetro) =>
            Poner(cont, modelo, esElefante ? Andar.Elefante : Andar.Caballo, unidadesPorMetro);

        public static AnimadorMontura Poner(Transform cont, Transform modelo, Andar andar, float unidadesPorMetro)
        {
            var a = cont.gameObject.AddComponent<AnimadorMontura>();
            a.andar = andar; a.unidadesPorMetro = unidadesPorMetro;
            foreach (var t in modelo.GetComponentsInChildren<Transform>(true))
            {
                if (a.huesos.ContainsKey(t.name)) continue;
                if (t.name == "cuerpo" || t.name == "cuello" || t.name == "cabeza" || t.name == "cola" || t.name == "mandibula" || t.name.StartsWith("pata_") ||
                    t.name.StartsWith("trompa_") || t.name.StartsWith("oreja_") || t.name.StartsWith("cola_") || t.name.StartsWith("ala_") ||
                    t.name.StartsWith("pinza_") || t.name.StartsWith("brazo_") || t.name.StartsWith("rueda_"))
                {
                    var p = cont.InverseTransformPoint(t.position);
                    a.huesos[t.name] = new B
                    {
                        t = t, restLocal = t.localRotation, restModel = Quaternion.Inverse(cont.rotation) * t.rotation,
                        restModelPos = p, lado = Mathf.Abs(p.x) < 1e-4f ? 0 : Mathf.Sign(p.x)
                    };
                }
            }
            for (int i = 1; a.huesos.TryGetValue("cola_" + i, out var c); i++) a.cola.Add(c);
            foreach (var kv in a.huesos) if (kv.Key.StartsWith("rueda_")) a.ruedas.Add(kv.Value);
            if (a.cola.Count > 1 && andar != Andar.Serpiente)
                a.colaAlzada = a.cola[a.cola.Count - 1].restModelPos.y > a.cola[0].restModelPos.y + 0.3f * unidadesPorMetro;
            for (int k = 1; a.huesos.ContainsKey("brazo_" + k + "_1"); k++)
            {
                var cadena = new List<B>();
                for (int i = 1; a.huesos.TryGetValue("brazo_" + k + "_" + i, out var b); i++) cadena.Add(b);
                var d = cadena[cadena.Count - 1].restModelPos - cadena[0].restModelPos; d.y = 0;
                a.brazos.Add(cadena); a.dirBrazo.Add(d.sqrMagnitude > 1e-8f ? d.normalized : Vector3.forward);
            }
            a.semilla = UnityEngine.Random.value * 10f;
            a.rotRaiz = cont.localRotation; a.posRaiz = cont.localPosition;
            return a;
        }

        public Transform Hueso(string n) => huesos.TryGetValue(n, out var b) ? b.t : null;

        /// <summary>Embiste, pisotea, muerde o pica (lo llama el jinete al golpear, o la batalla si va sin jinete).</summary>
        public void Atacar(float cadencia)
        {
            if (tCaida >= 0) return;
            durAtaque = Mathf.Clamp(cadencia * 0.8f, 0.5f, elefante ? 1.3f : 0.9f);
            tAtaque = 0;
        }

        /// <summary>Muere (la criatura sin jinete): se desploma, se queda un momento en el suelo, se hunde y llama a <paramref name="fin"/>.</summary>
        public void Morir(Action fin)
        {
            if (tCaida >= 0) return;
            tCaida = 0; tAtaque = -1; alMorir = fin;
            alturaCaida = Mathf.Max(0, transform.position.y);
        }

        /// <summary>Para las pruebas: la pose en un instante dado. que = «reposo», «paso», «galope», «ataque», «caida» o «vuelo».</summary>
        public void Muestra(string que, float u)
        {
            tAtaque = -1; tCaida = -1; tiempo = u * 5.1f; kVuelo = 0; alturaCaida = 0;
            switch (que)
            {
                case "paso": wMarcha = 1; kGalope = 0; fase = u; break;
                case "galope": wMarcha = 1; kGalope = sinGalope ? 0 : 1; fase = u; break;
                case "ataque": wMarcha = 0; tAtaque = u * durAtaque; break;
                case "caida": wMarcha = 0; tCaida = u * 1.4f; break;
                case "vuelo": wMarcha = 0; kVuelo = 1; tiempo = u / 1.4f; break;
                default: wMarcha = 0; break;
            }
            Aplicar();
        }

        void LateUpdate()
        {
            if (Congelado) return;
            float dt = Time.deltaTime;
            if (dt <= 0) return;
            tiempo += dt;
            Vector3 d = transform.position - ultimaPos; d.y = 0;
            ultimaPos = transform.position;
            float vi = primera ? 0 : d.magnitude / dt / Mathf.Max(1e-5f, transform.lossyScale.y * unidadesPorMetro);
            primera = false;
            if (vi > 30f) vi = 0;    // la colocaron de golpe
            if (tCaida >= 0) vi = 0;
            vel = Mathf.Lerp(vel, vi, 1f - Mathf.Exp(-6f * dt));
            wMarcha = Mathf.MoveTowards(wMarcha, Mathf.InverseLerp(0.08f, 0.3f, vel), dt * 3f);
            // al galope en cuanto va deprisa (en el juego todo va más despacio que de verdad: el trote no se distinguiría)
            kGalope = sinGalope ? 0 : Mathf.MoveTowards(kGalope, Mathf.InverseLerp(0.75f, 1.15f, vel), dt * 2f);
            // en el aire (la batalla sube a las que vuelan): recoge las patas y bate las alas
            kVuelo = Mathf.MoveTowards(kVuelo, Vuela && tCaida < 0 && transform.position.y > 0.8f ? 1f : 0f, dt * 2.5f);
            float zancada = elefante ? 0.95f : reptil ? 0.9f : insecto ? 0.6f : serpiente ? 1.5f : kraken ? 1.3f : Mathf.Lerp(1.0f, 1.9f, kGalope);
            fase = Mathf.Repeat(fase + vel * dt / zancada, 1f);
            if (tAtaque >= 0) { tAtaque += dt; if (tAtaque >= durAtaque) tAtaque = -1; }
            if (Jinete != null && Jinete.Muriendo && tCaida < 0) tCaida = 0;
            if (tCaida >= 0)
            {
                tCaida += dt;
                if (alMorir != null && tCaida > 1.4f && muertoDesde < 0) muertoDesde = Time.time;
            }
            Aplicar();
            if (ruedas.Count > 0 && tCaida < 0)
            {
                float r = Mathf.Max(0.05f, ruedas[0].restModelPos.y);
                giroRuedas = Mathf.Repeat(giroRuedas - d.magnitude / Mathf.Max(1e-5f, transform.lossyScale.y) / r * Mathf.Rad2Deg, 360f);
                foreach (var b in ruedas) Gira(b, Rot(giroRuedas));
            }
            // sin jinete: un momento en el suelo, se hunde y se va
            if (muertoDesde >= 0)
            {
                float s = Time.time - muertoDesde - 1.2f;
                if (s > 0)
                {
                    float alto = huesos.TryGetValue("cuerpo", out var c2) ? c2.restModelPos.y : 1f;
                    transform.localPosition += rotRaiz * Vector3.Scale(transform.localScale, new Vector3(0, -alto * 0.5f * s, 0));
                }
                if (s > 1.4f) { var f = alMorir; alMorir = null; f?.Invoke(); enabled = false; }
            }
        }

        static Quaternion Rot(float adelante, float giro = 0, float lado = 0) => Quaternion.Euler(-adelante, giro, lado);

        void Gira(string n, Quaternion q)
        {
            if (!huesos.TryGetValue(n, out var b)) return;
            Gira(b, q);
        }

        static void Gira(B b, Quaternion q) => b.t.localRotation = b.restLocal * (Quaternion.Inverse(b.restModel) * q * b.restModel);

        float Lado(string n) => huesos.TryGetValue(n, out var b) ? b.lado : 0;

        // el ciclo de una pata: u = su fase; duty = fracción en el suelo; A = cuánto va adelante y atrás; F = cuánto se dobla
        static void Ciclo(float u, float duty, float A, float F, out float arriba, out float flex)
        {
            if (u < duty) { float s = u / duty; arriba = A * (1f - 2f * s); flex = 0; }
            else
            {
                float s = (u - duty) / (1f - duty);
                arriba = -A + 2f * A * Mathf.SmoothStep(0, 1, s);
                flex = F * Mathf.Sin(Mathf.PI * s);
            }
        }

        static readonly string[] Patas = { "DI", "DD", "TI", "TD" };
        // paso: secuencia lateral (trasera izq., delantera izq., trasera der., delantera der.); galope: con la mano izquierda;
        // los reptiles, en diagonal (delantera izquierda con trasera derecha)
        static readonly float[] FasePaso = { 0.25f, 0.75f, 0f, 0.5f }, FaseGalope = { 0.5f, 0.38f, 0.1f, 0f }, FaseReptil = { 0f, 0.5f, 0.5f, 0f };
        // los insectos, en trípode: delantera y trasera de un lado con la de en medio del otro
        static readonly string[] Patas6 = { "DI", "DD", "MI", "MD", "TI", "TD" };
        static readonly float[] FaseInsecto = { 0f, 0.5f, 0.5f, 0f, 0f, 0.5f };

        void Aplicar()
        {
            float w = wMarcha, k = kGalope, kv = kVuelo;
            float dos = 2f * Mathf.PI * fase;
            float respira = Mathf.Sin(tiempo * 2f * Mathf.PI / (elefante ? 4.5f : 3.2f) + semilla);
            float mira = (Mathf.PerlinNoise(semilla, tiempo * 0.15f) - 0.5f) * 2f * (1f - w);
            // el aleteo: el golpe hacia abajo, más rápido que la subida
            float tAla = tiempo * 2f * Mathf.PI * 1.4f + semilla;
            float sAla = Mathf.Sin(tAla), aleteo = sAla > 0 ? sAla : sAla * 0.75f;
            // el golpe (0..1..0) y la boca (se abre deprisa, aguanta y se cierra de golpe)
            float ua = tAtaque >= 0 ? Mathf.Clamp01(tAtaque / durAtaque) : -1;
            float e = ua >= 0 ? Mathf.Sin(Mathf.PI * ua) : 0;
            float boca = ua < 0 ? 0 : ua < 0.55f ? Mathf.SmoothStep(0, 1, ua / 0.45f) : 1f - Mathf.SmoothStep(0, 1, (ua - 0.55f) / 0.15f);

            // patas
            float a0i, f0i;
            if (serpiente || kraken) { }
            else if (reptil || insecto)
            {
                // con las patas abiertas: el muslo va adelante y atrás girando en horizontal y se levanta de lado
                var nombres = insecto ? Patas6 : Patas; var fases = insecto ? FaseInsecto : FaseReptil;
                for (int i = 0; i < nombres.Length; i++)
                {
                    string n = "pata_" + nombres[i] + "_";
                    float lado = Lado(n + "1");
                    if (lado == 0) continue;
                    if (insecto) Ciclo(Mathf.Repeat(fase + fases[i], 1f), 0.52f, 18f, 30f, out a0i, out f0i);
                    else Ciclo(Mathf.Repeat(fase + fases[i], 1f), 0.6f, 22f, 26f, out a0i, out f0i);
                    float a0 = a0i, f0 = f0i;
                    float giro = a0 * w * -lado, alza = f0 * w;
                    // en el aire (no vuelan, pero por si acaso) o quieto: la pata en su sitio
                    Gira(n + "1", Rot(0, giro, lado * alza));
                    Gira(n + "2", Rot(-0.3f * alza, -giro * 0.4f, -lado * 0.5f * alza));
                    Gira(n + "3", Rot(0.4f * alza));
                }
            }
            else
            {
                float dutyP = elefante ? 0.66f : 0.62f, aP = elefante ? 11f : 17f, fP = elefante ? 26f : 50f;
                for (int i = 0; i < 4; i++)
                {
                    bool del = i < 2;
                    Ciclo(Mathf.Repeat(fase + FasePaso[i], 1f), dutyP, aP, fP, out float a0, out float f0);
                    Ciclo(Mathf.Repeat(fase + FaseGalope[i], 1f), 0.36f, 30f, 85f, out float a1, out float f1);
                    float arriba = Mathf.Lerp(a0, a1, k) * w, flex = Mathf.Lerp(f0, f1, k) * w;
                    string n = "pata_" + Patas[i] + "_";
                    float r1, r2, r3;
                    if (del) { r1 = arriba + 0.15f * flex; r2 = -flex; r3 = -0.5f * flex; }       // la rodilla de delante se dobla hacia atrás
                    else { r1 = arriba - 0.2f * flex; r2 = 0.55f * flex; r3 = -0.6f * flex; }      // el corvejón
                    if (kv > 0)
                    {
                        // en vuelo: las manos recogidas bajo el pecho, las patas de atrás estiradas hacia atrás
                        float b = 0.12f * Mathf.Sin(tAla - 0.8f);
                        if (del) { r1 = Mathf.Lerp(r1, 55f + 8f * b, kv); r2 = Mathf.Lerp(r2, -100f, kv); r3 = Mathf.Lerp(r3, -30f, kv); }
                        else { r1 = Mathf.Lerp(r1, -50f + 8f * b, kv); r2 = Mathf.Lerp(r2, 35f, kv); r3 = Mathf.Lerp(r3, -25f, kv); }
                    }
                    Gira(n + "1", Rot(r1)); Gira(n + "2", Rot(r2)); Gira(n + "3", Rot(r3));
                }
            }

            // el cuerpo: sube y baja (dos veces por ciclo al paso, una al galope) y se mece al galope; el reptil ondula de lado
            float bote = Mathf.Lerp(0.012f * Mathf.Cos(2f * dos), 0.05f * Mathf.Cos(dos - 1.2f), k) * w + 0.004f * respira;
            float cabeceoC = Mathf.Lerp(0, 4f * Mathf.Sin(dos - 0.6f), k) * w;
            float ladeo = elefante ? 2.2f * Mathf.Sin(dos) * w : 0;
            float onda = reptil ? 7f * Mathf.Sin(dos * 2f) * w : serpiente ? 14f * Mathf.Sin(dos * 2f) * w + 4f * Mathf.Sin(tiempo * 0.9f + semilla) * (1f - w) : 0;
            if (insecto || serpiente || kraken) bote *= 0.25f;
            if (kv > 0) { bote = Mathf.Lerp(bote, -0.03f * aleteo, kv); cabeceoC = Mathf.Lerp(cabeceoC, -4f + 2f * aleteo, kv); }
            if (huesos.TryGetValue("cuerpo", out var cu))
            {
                float sube = kraken ? 0.04f * Mathf.Sin(tiempo * 1.6f + semilla) + 0.03f * Mathf.Sin(dos * 2f) * w : 0;
                cu.t.position = transform.TransformPoint(cu.restModelPos + new Vector3(0, bote * (reptil ? 0.3f : 1f) + sube * unidadesPorMetro, 0));
                Gira("cuerpo", Rot(cabeceoC, onda, ladeo));
            }
            // cuello y cabeza: cabecea con la marcha; quieta, mira alrededor (el reptil, contra la onda del cuerpo)
            float cabeceo = Mathf.Lerp(4f * Mathf.Cos(2f * dos + 0.8f), 11f * Mathf.Cos(dos + 0.4f), k) * w;
            if (reptil || insecto) cabeceo *= 0.3f;
            // la serpiente alzada se mece como una cobra
            float meceS = serpiente ? 7f * Mathf.Sin(tiempo * 1.3f + semilla) * (1f - 0.5f * w) - 1.4f * onda : 0;
            if (serpiente) cabeceo = 3f * Mathf.Sin(tiempo * 1.1f + semilla + 1f);
            Gira("cuello", Rot(-cabeceo - 1.5f * respira + (sinGalope ? 0 : 8f * k * w) + 6f * kv, 14f * mira - 1.2f * onda + meceS, 0));
            Gira("cabeza", Rot(cabeceo * 0.5f - 4f * kv, 10f * mira - 0.8f * onda, 0));
            // la cola: se balancea; al galope se levanta
            float colaL = Mathf.Sin(tiempo * 2f * Mathf.PI / 2.3f + semilla) * (8f + 6f * (1f - w)) + 6f * Mathf.Sin(dos) * w;
            Gira("cola", Rot(-18f * k * w, colaL, 0));
            // la cola en cadena: una onda que baja por ella (el reptil, al andar, ondula con el cuerpo); la de escorpión, alzada,
            // apenas se mece y tiembla
            for (int i = 0; i < cola.Count; i++)
            {
                float fi = i + 1;
                float lado = Mathf.Sin(tiempo * 2f * Mathf.PI / 2.6f - fi * 0.55f + semilla) * (colaAlzada ? 3f : 4f + 1.5f * fi) * (1f - 0.6f * w);
                if (reptil) lado += 9f * Mathf.Sin(dos * 2f - fi * 0.7f) * w;      // la onda del cuerpo sigue por la cola
                if (serpiente)        // la onda que recorre todo el cuerpo: al reptar, ancha; quieta, apenas una ese que respira
                    lado = 16f * Mathf.Sin(dos * 2f - fi * 0.62f) * w + 6f * Mathf.Sin(tiempo * 0.9f - fi * 0.5f + semilla) * (1f - w);
                float alza = colaAlzada ? 0.5f * Mathf.Sin(tiempo * 9f + fi) : (kv > 0 ? 4f * kv : 0) - (reptil || serpiente ? 0 : 3f * k * w);
                Gira(cola[i], Rot(alza, lado, 0));
            }

            // las alas: medio plegadas al reposo, respirando; en el aire, aleteando (la punta, con algo de retraso)
            foreach (var L in new[] { "I", "D" })
            {
                if (!huesos.TryGetValue("ala_" + L, out var a1)) continue;
                float lado = a1.lado;
                float alzaSuelo = 3f * respira + 4f * Mathf.Sin(dos * 2f) * w + 28f * e;
                float alzaAire = 38f * aleteo;
                float a = Mathf.Lerp(alzaSuelo, alzaAire, kv);
                float p = Mathf.Lerp(2f * respira + 10f * e, 26f * Mathf.Sin(tAla - 0.5f), kv);
                Gira(a1, Rot(0, -lado * 6f * kv, lado * a));
                Gira("ala_" + L + "_2", Rot(0, 0, lado * p));
            }

            // la boca
            if (huesos.ContainsKey("mandibula"))
                Gira("mandibula", Rot(-(1.5f + 1.5f * respira) - (reptil ? 38f : 30f) * boca));

            // las pinzas del insecto: se abren y cierran despacio; al golpear, se abren de golpe y cierran
            if (huesos.TryGetValue("pinza_I", out var pzI))
            {
                float ab = 4f + 4f * Mathf.Max(0, Mathf.Sin(tiempo * 2.4f + semilla)) + 26f * boca;
                Gira(pzI, Rot(0, pzI.lado * ab, 0));      // +y gira la punta hacia +x: la izquierda (x<0) se abre con giro negativo
                if (huesos.TryGetValue("pinza_D", out var pzD)) Gira(pzD, Rot(0, pzD.lado * ab, 0));
            }

            // los brazos del kraken: se enroscan (la punta más) y se mecen de lado; al andar, una onda que los recorre
            for (int a = 0; a < brazos.Count; a++)
            {
                Vector3 d = dirBrazo[a], eje = Vector3.Cross(d, Vector3.up);
                float desfase = a * 1.7f + semilla;
                for (int j = 0; j < brazos[a].Count; j++)
                {
                    float fj = j + 1;
                    float enrosca = (3f + 2.5f * fj) * (0.6f + 0.4f * Mathf.Sin(tiempo * 1.3f + desfase - fj * 0.7f)) + 9f * Mathf.Sin(dos * 2f + desfase - fj * 0.8f) * w;
                    float mece = 7f * Mathf.Sin(tiempo * 0.9f + desfase * 1.3f - fj * 0.6f) + 10f * Mathf.Sin(dos * 2f + desfase - fj * 0.6f) * w;
                    Gira(brazos[a][j], Quaternion.AngleAxis(enrosca, eje) * Quaternion.AngleAxis(mece, Vector3.up));
                }
            }

            if (elefante)
            {
                // la trompa: una onda que baja por ella y se mece de lado
                float lado = (Mathf.PerlinNoise(semilla + 5f, tiempo * 0.3f) - 0.5f) * 30f;
                for (int i = 1; i <= 4; i++)
                {
                    float o = Mathf.Sin(tiempo * 2f * Mathf.PI / 3.1f - i * 0.7f + semilla) * (5f + 2f * i) + 4f * Mathf.Sin(dos - i * 0.5f) * w;
                    Gira("trompa_" + i, Rot(o, lado * (0.2f + 0.15f * i), 0));
                }
                // las orejas: se abren y se cierran despacio
                float or = 8f + 12f * Mathf.Max(0, Mathf.Sin(tiempo * 2f * Mathf.PI / 2.6f + semilla));
                Gira("oreja_I", Rot(0, -or, 0));
                Gira("oreja_D", Rot(0, or, 0));
            }

            // el golpe: el caballo y los felinos embisten y se alzan de manos (el felino abre la boca y tira el zarpazo);
            // el elefante se alza y barre con la trompa; el reptil se lanza con la boca abierta y da un coletazo; la cola de
            // escorpión pica por encima del lomo
            if (tAtaque >= 0)
            {
                if (elefante)
                {
                    Gira("cuerpo", Rot(10f * e));
                    Gira("pata_DI_1", Rot(28f * e)); Gira("pata_DI_2", Rot(-40f * e));
                    Gira("pata_DD_1", Rot(10f * e));
                    for (int i = 1; i <= 4; i++) Gira("trompa_" + i, Rot(-25f * e, 15f * Mathf.Sin(Mathf.PI * 2f * ua), 0));
                    Gira("oreja_I", Rot(0, -28f * e, 0)); Gira("oreja_D", Rot(0, 28f * e, 0));
                }
                else if (reptil)
                {
                    Gira("cuerpo", Rot(3f * e));
                    Gira("cuello", Rot(8f * e, 6f * Mathf.Sin(Mathf.PI * 2f * ua), 0));
                    Gira("cabeza", Rot(10f * boca));
                    for (int i = 0; i < cola.Count; i++) Gira(cola[i], Rot(0, 22f * Mathf.Sin(Mathf.PI * 2f * ua - i * 0.5f) * e, 0));
                }
                else if (serpiente)
                {
                    // se echa atrás y golpea hacia delante con la boca abierta
                    float atras = ua < 0.45f ? Mathf.SmoothStep(0, 1, ua / 0.45f) : 1f - Mathf.SmoothStep(0, 1, (ua - 0.45f) / 0.2f);
                    float golpe = ua < 0.45f ? 0 : Mathf.Sin(Mathf.PI * (ua - 0.45f) / 0.55f);
                    Gira("cuello", Rot(-22f * atras + 30f * golpe, meceS * (1f - e), 0));
                    Gira("cabeza", Rot(-12f * atras + 14f * golpe + 8f * boca));
                    for (int i = 0; i < Mathf.Min(4, cola.Count); i++) Gira(cola[i], Rot(0, 10f * Mathf.Sin(Mathf.PI * 2f * ua - i * 0.6f) * e, 0));
                }
                else if (insecto)
                {
                    Gira("cuerpo", Rot(6f * e));
                    Gira("cabeza", Rot(-8f * e + 12f * boca));
                }
                else if (kraken)
                {
                    // los dos brazos de delante se alzan y azotan
                    float alzar = ua < 0.5f ? Mathf.SmoothStep(0, 1, ua / 0.5f) : 1f - Mathf.SmoothStep(0, 1, (ua - 0.5f) / 0.25f);
                    float azote = ua < 0.5f ? 0 : Mathf.Sin(Mathf.PI * (ua - 0.5f) / 0.5f);
                    for (int a = 0; a < brazos.Count; a++)
                    {
                        if (dirBrazo[a].z < 0.55f) continue;
                        Vector3 eje = Vector3.Cross(dirBrazo[a], Vector3.up);
                        for (int j = 0; j < brazos[a].Count; j++)
                            Gira(brazos[a][j], Quaternion.AngleAxis((j == 0 ? 45f : 12f) * alzar - (j == 0 ? 20f : 14f) * azote, eje));
                    }
                }
                else if (kv < 0.5f)
                {
                    Gira("cuerpo", Rot(7f * e));
                    Gira("cuello", Rot(-18f * e)); Gira("cabeza", Rot(14f * e));
                    Gira("pata_DI_1", Rot(30f * e)); Gira("pata_DI_2", Rot(-60f * e));
                    Gira("pata_DD_1", Rot(18f * e)); Gira("pata_DD_2", Rot(-35f * e));
                }
                if (colaAlzada)
                    for (int i = 0; i < cola.Count; i++) Gira(cola[i], Rot(-(10f + 6f * i) * Mathf.Sin(Mathf.PI * Mathf.Clamp01(ua * 1.3f)), 0, 0));
            }

            // la caída: dobla las patas, baja y se va de lado (si volaba, cae hasta el suelo)
            if (tCaida >= 0)
            {
                float u = Mathf.SmoothStep(0, 1, Mathf.Clamp01(tCaida / 1.3f));
                foreach (var p in insecto ? Patas6 : Patas)
                {
                    bool del = p[0] == 'D';
                    if (insecto) { Gira("pata_" + p + "_1", Rot(0, 0, -Lado("pata_" + p + "_1") * 30f * u)); Gira("pata_" + p + "_2", Rot(0, 0, Lado("pata_" + p + "_1") * 50f * u)); continue; }
                    if (reptil) { Gira("pata_" + p + "_1", Rot(0, 0, Lado("pata_" + p + "_1") * 20f * u)); continue; }
                    Gira("pata_" + p + "_1", Rot((del ? 35f : -30f) * u));
                    Gira("pata_" + p + "_2", Rot((del ? -80f : 70f) * u));
                }
                if (serpiente) { Gira("cuello", Rot(55f * u)); Gira("cabeza", Rot(15f * u)); }
                else { Gira("cuello", Rot(-25f * u)); Gira("cabeza", Rot(20f * u)); }
                if (huesos.ContainsKey("mandibula")) Gira("mandibula", Rot(-12f * u));
                for (int a = 0; a < brazos.Count; a++)       // los brazos, flojos sobre el suelo
                {
                    Vector3 eje = Vector3.Cross(dirBrazo[a], Vector3.up);
                    for (int j = 0; j < brazos[a].Count; j++) Gira(brazos[a][j], Quaternion.AngleAxis(-(j == 0 ? 10f : 4f) * u, eje));
                }
                foreach (var L in new[] { "I", "D" })
                    if (huesos.TryGetValue("ala_" + L, out var a1)) { Gira(a1, Rot(0, 0, -a1.lado * 25f * u)); Gira("ala_" + L + "_2", Rot(0, 0, -a1.lado * 20f * u)); }
                float alto = huesos.TryGetValue("cuerpo", out var c2) ? c2.restModelPos.y : 1f;
                // el reptil, ya tumbado, apenas se ladea; los demás caen de costado
                // el reptil y el kraken, ya en el suelo, apenas se ladean; la serpiente se vuelca; los demás caen de costado
                float vuelca = reptil || kraken ? 20f : insecto ? 80f : serpiente ? 70f : 75f;
                float baja = reptil || kraken ? 0.2f : insecto ? 0.25f : serpiente ? 0.15f : 0.45f;
                transform.localRotation = rotRaiz * Quaternion.Euler(0, 0, vuelca * u);
                transform.localPosition = posRaiz + rotRaiz * Vector3.Scale(transform.localScale, new Vector3(0, -alto * baja * u, 0));
                if (alturaCaida > 0.3f)
                {
                    // cae desde el aire hasta el suelo (y = 0 en la batalla)
                    float g = Mathf.Clamp01(tCaida / 0.9f);
                    transform.position -= Vector3.up * alturaCaida * g * g;
                }
            }
            else { transform.localRotation = rotRaiz; transform.localPosition = posRaiz; }
        }
    }
}
