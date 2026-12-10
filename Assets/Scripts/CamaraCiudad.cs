using System;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios
{
    /// <summary>
    /// Cámara isométrica: arrastrar con el botón izquierdo mueve la vista (lo decide Juego),
    /// la rueda acerca y aleja, el botón derecho (o Q/E) gira y WASD/flechas desplazan.
    ///
    /// Rangos del zoom:
    /// - de lejos, como mucho la ZONA OCUPADA de la base (los edificios más un margen para seguir construyendo), no la
    ///   parcela entera: en una base nueva o media la parcela de 40×40 era casi toda césped vacío y los edificios quedaban
    ///   diminutos. La zona crece sola al construir; mientras se coloca un edificio se puede alejar hasta la parcela entera;
    /// - de cerca, una distancia fija (DistanciaCerca) en la que un edificio llena media pantalla y los héroes se ven
    ///   con detalle, con la cámara más baja para verlos de frente.
    /// </summary>
    public class CamaraCiudad : MonoBehaviour
    {
        public Vector3 Pivote = new Vector3(20, 0, 20);
        public float Distancia = 34f;
        public float Giro = 45f;
        public float Inclinacion = 52f;
        public float DistMin = 9f, DistMax = 60f;
        /// <summary>Distancia del zoom más cercano (unidades = casillas).</summary>
        public float DistanciaCerca = 8.5f;
        /// <summary>Distancia a la que cabe la parcela entera (el tope mientras se coloca un edificio).</summary>
        public float DistParcela { get; private set; } = 60f;
        /// <summary>Inclinación con el zoom: de lejos se ve la base desde arriba y de cerca la cámara baja, como en Clash.</summary>
        public float InclinacionLejos = 52f, InclinacionCerca = 34f;
        /// <summary>Al entrar en una base, qué parte de la distancia máxima se usa (1 = la zona entera). Se entra ya cerca, para ver los detalles sin tener que acercarse.</summary>
        public float ZoomInicial = 0.62f;
        /// <summary>Zona ocupada (x, z en casillas) que debe caber de lejos. La da Juego: los edificios de la base que se ve.</summary>
        public Func<Rect> FuenteZona;
        /// <summary>Si devuelve true, se deja alejar hasta la parcela entera (al colocar un edificio).</summary>
        public Func<bool> VerParcela;
        bool calculando;
        public bool Bloqueada;

        Camera cam;
        Vector3 pivoteObjetivo;
        float distObjetivo, giroObjetivo;
        Rect zona = new Rect(0, 0, Base.Tam, Base.Tam);
        float siguienteRevision;

        void Awake()
        {
            cam = GetComponent<Camera>();
            pivoteObjetivo = Pivote;
            distObjetivo = Distancia;
            giroObjetivo = Giro;
        }

        // encuadre «como en Clash»: la zona ocupada llena la pantalla entre las barras del HUD
        float margenAbajo = 0.085f, margenArriba = 0.085f;
        int anchoVisto, altoVisto;
        bool encuadrada;

        static Rect Parcela => new Rect(0, 0, Base.Tam, Base.Tam);

        /// <summary>
        /// Coloca la cámara para que la zona ocupada de la base llene la pantalla, dejando libres la barra de arriba y la de
        /// abajo. El zoom máximo hacia fuera queda en ese encuadre.
        /// </summary>
        public void Encuadrar(float abajo = 0.13f, float arriba = 0.1f, float inicial = -1f)
        {
            if (cam == null) cam = GetComponent<Camera>();
            margenAbajo = abajo; margenArriba = arriba;
            encuadrada = true;
            anchoVisto = Screen.width; altoVisto = Screen.height;
            Giro = giroObjetivo = 45f;
            zona = LeerZona();
            float d = CalcularRangos(out Vector3 piv);
            Pivote = pivoteObjetivo = piv;
            float k = inicial > 0 ? inicial : ZoomInicial;
            distObjetivo = Distancia = Mathf.Clamp(d * k, DistMin, DistMax);
            Aplicar();
        }

        Rect LeerZona()
        {
            var z = FuenteZona != null ? FuenteZona() : Parcela;
            if (z.width <= 0 || z.height <= 0) z = Parcela;
            return z;
        }

        /// <summary>Calcula DistMax (la zona), DistParcela y DistMin; devuelve DistMax y el pivote que centra la zona.</summary>
        float CalcularRangos(out Vector3 pivote)
        {
            var guardaP = Pivote; var guardaD = Distancia; var guardaG = Giro;
            calculando = true;
            Giro = 45f;
            DistParcela = Ajustar(Parcela, false, out _);
            float d = Ajustar(zona, true, out pivote);
            calculando = false;
            Pivote = guardaP; Distancia = guardaD; Giro = guardaG;
            DistMax = d;
            DistMin = Mathf.Min(DistanciaCerca, d * 0.6f);
            return d;
        }

        /// <summary>La distancia a la que cabe el rectángulo r (y el pivote que lo centra en vertical entre las barras).</summary>
        float Ajustar(Rect r, bool esquinasRecortadas, out Vector3 pivote)
        {
            Pivote = new Vector3(r.center.x, 0, r.center.y);
            float d = 34f;
            for (int vuelta = 0; vuelta < 4; vuelta++)
            {
                d = DistanciaQueCabe(r, esquinasRecortadas);
                Distancia = d; Aplicar();
                // centra en vertical la caja que ocupa la zona en pantalla
                Limites(r, esquinasRecortadas, out float yMin, out float yMax);
                float objetivo = (margenAbajo + 1f - margenArriba) * 0.5f, actual = (yMin + yMax) * 0.5f;
                if (Mathf.Abs(actual - objetivo) < 0.002f) break;
                if (Suelo(cam.ViewportToScreenPoint(new Vector3(0.5f, actual)), out Vector3 a) && Suelo(cam.ViewportToScreenPoint(new Vector3(0.5f, objetivo)), out Vector3 b))
                    Pivote += a - b;
                Aplicar();
            }
            pivote = Pivote;
            return d;
        }

        // puntos que deben caber, a ras de suelo y a la altura de los tejados. Con las esquinas recortadas (la zona ocupada)
        // se usan los puntos de un octógono: en la vista isométrica las esquinas del rombo, arriba y abajo, casi nunca
        // tienen nada y se pueden salir un poco de la pantalla a cambio de ver los edificios más grandes.
        static readonly Vector3[] Puntos = new Vector3[16];
        int nPuntos;

        void Preparar(Rect r, bool recortar)
        {
            float m = 1f;
            float x0 = r.xMin - m, x1 = r.xMax + m, z0 = r.yMin - m, z1 = r.yMax + m;
            nPuntos = 0;
            foreach (float h in new[] { 0f, 1.6f })
            {
                if (!recortar)
                {
                    Puntos[nPuntos++] = new Vector3(x0, h, z0); Puntos[nPuntos++] = new Vector3(x1, h, z0);
                    Puntos[nPuntos++] = new Vector3(x0, h, z1); Puntos[nPuntos++] = new Vector3(x1, h, z1);
                }
                else
                {
                    const float c = 0.2f;
                    float ax = (x1 - x0) * c, az = (z1 - z0) * c;
                    Puntos[nPuntos++] = new Vector3(x0 + ax, h, z0); Puntos[nPuntos++] = new Vector3(x1 - ax, h, z0);
                    Puntos[nPuntos++] = new Vector3(x1, h, z0 + az); Puntos[nPuntos++] = new Vector3(x1, h, z1 - az);
                    Puntos[nPuntos++] = new Vector3(x1 - ax, h, z1); Puntos[nPuntos++] = new Vector3(x0 + ax, h, z1);
                    Puntos[nPuntos++] = new Vector3(x0, h, z1 - az); Puntos[nPuntos++] = new Vector3(x0, h, z0 + az);
                }
            }
        }

        void Limites(Rect r, bool recortar, out float yMin, out float yMax)
        {
            Preparar(r, recortar);
            yMin = float.MaxValue; yMax = float.MinValue;
            for (int i = 0; i < nPuntos; i++)
            {
                var v = cam.WorldToViewportPoint(Puntos[i]);
                if (v.z <= 0) { yMin = -1; yMax = 2; return; }
                yMin = Mathf.Min(yMin, v.y); yMax = Mathf.Max(yMax, v.y);
            }
        }

        bool Cabe(Rect r, bool recortar)
        {
            Aplicar();
            Limites(r, recortar, out float yMin, out float yMax);
            if (yMin < margenAbajo || yMax > 1f - margenArriba) return false;
            for (int i = 0; i < nPuntos; i++)
            {
                var v = cam.WorldToViewportPoint(Puntos[i]);
                if (v.x < 0.01f || v.x > 0.99f) return false;
            }
            return true;
        }

        float DistanciaQueCabe(Rect r, bool recortar)
        {
            float lo = 4f, hi = 250f;
            for (int i = 0; i < 28; i++)
            {
                float mid = (lo + hi) * 0.5f;
                Distancia = mid;
                if (Cabe(r, recortar)) hi = mid; else lo = mid;
            }
            return hi;
        }

        public void Centrar(Vector3 p, float dist)
        {
            encuadrada = false;
            pivoteObjetivo = Pivote = p;
            distObjetivo = Distancia = dist;
            Aplicar();
        }

        public void Mover(Vector3 delta) => pivoteObjetivo += delta;

        /// <summary>Lleva la vista a un punto con un zoom relativo (0 = lo más cerca, 1 = lo más lejos), sin perder el encuadre.</summary>
        public void Ir(Vector3 punto, float rel)
        {
            pivoteObjetivo = Pivote = new Vector3(punto.x, 0, punto.z);
            Zoom(rel);
        }

        /// <summary>Pone el zoom entre el más cercano (0) y el más lejano (1), sin moverse del sitio.</summary>
        public void Zoom(float rel)
        {
            distObjetivo = Distancia = Mathf.Lerp(DistMin, DistMax, Mathf.Clamp01(rel));
            Aplicar();
        }

        /// <summary>
        /// Si la zona ocupada ha cambiado (se ha construido algo más lejos), recalcula los rangos sin mover la vista;
        /// si se estaba en el zoom más lejano, se sigue en él.
        /// </summary>
        void RevisarZona()
        {
            var z = LeerZona();
            if (Mathf.Abs(z.xMin - zona.xMin) < 0.5f && Mathf.Abs(z.xMax - zona.xMax) < 0.5f &&
                Mathf.Abs(z.yMin - zona.yMin) < 0.5f && Mathf.Abs(z.yMax - zona.yMax) < 0.5f) return;
            bool alFondo = distObjetivo >= DistMax - 0.5f;
            zona = z;
            CalcularRangos(out _);
            if (alFondo) distObjetivo = DistMax;
        }

        void LateUpdate()
        {
            // si cambia el tamaño de la ventana, se vuelve a encuadrar (el zoom guarda su proporción)
            if (encuadrada && (Screen.width != anchoVisto || Screen.height != altoVisto) && Screen.width > 0 && Screen.height > 0)
            {
                float rel = distObjetivo / Mathf.Max(1f, DistMax);
                var piv = pivoteObjetivo;
                Encuadrar(margenAbajo, margenArriba, rel);
                pivoteObjetivo = Pivote = piv;
            }
            if (encuadrada && Time.unscaledTime >= siguienteRevision)
            {
                siguienteRevision = Time.unscaledTime + 0.5f;
                RevisarZona();
            }
            float tope = encuadrada && VerParcela != null && VerParcela() ? Mathf.Max(DistMax, DistParcela) : DistMax;
            if (!Bloqueada)
            {
                float dt = Time.unscaledDeltaTime;
                float rueda = Input.mouseScrollDelta.y;
                if (Mathf.Abs(rueda) > 0.01f && !Interfaz.RatonSobreUI) distObjetivo *= Mathf.Pow(0.88f, rueda);
                if (Input.GetKey(KeyCode.Equals) || Input.GetKey(KeyCode.KeypadPlus)) distObjetivo *= 1f - dt;
                if (Input.GetKey(KeyCode.Minus) || Input.GetKey(KeyCode.KeypadMinus)) distObjetivo *= 1f + dt;
                distObjetivo = Mathf.Clamp(distObjetivo, DistMin, tope);

                if (Input.GetMouseButton(1)) giroObjetivo += Input.GetAxisRaw("Mouse X") * 3f;
                if (Input.GetKey(KeyCode.Q)) giroObjetivo -= 90f * dt;
                if (Input.GetKey(KeyCode.E)) giroObjetivo += 90f * dt;

                var mov = Vector3.zero;
                if (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow)) mov += Vector3.forward;
                if (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow)) mov += Vector3.back;
                if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) mov += Vector3.left;
                if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) mov += Vector3.right;
                if (mov != Vector3.zero)
                    pivoteObjetivo += Quaternion.Euler(0, Giro, 0) * mov.normalized * distObjetivo * 0.9f * dt;
            }
            else distObjetivo = Mathf.Clamp(distObjetivo, DistMin, tope);
            pivoteObjetivo.x = Mathf.Clamp(pivoteObjetivo.x, -6, Base.Tam + 6);
            pivoteObjetivo.z = Mathf.Clamp(pivoteObjetivo.z, -6, Base.Tam + 6);
            float k = 1f - Mathf.Exp(-12f * Time.unscaledDeltaTime);
            Pivote = Vector3.Lerp(Pivote, pivoteObjetivo, k);
            Distancia = Mathf.Lerp(Distancia, distObjetivo, k);
            Giro = Mathf.LerpAngle(Giro, giroObjetivo, k);
            Aplicar();
        }

        void Aplicar()
        {
            float incl = Inclinacion;
            if (encuadrada && !calculando && DistMax > DistMin)
                incl = Mathf.Lerp(InclinacionCerca, InclinacionLejos, Mathf.SmoothStep(0, 1, Mathf.InverseLerp(DistMin, DistMax, Distancia)));
            else if (calculando) incl = InclinacionLejos;
            var rot = Quaternion.Euler(incl, Giro, 0);
            transform.position = Pivote - rot * Vector3.forward * Distancia;
            transform.rotation = rot;
        }

        /// <summary>Punto del suelo (y = 0) bajo una posición de pantalla.</summary>
        public bool Suelo(Vector2 pantalla, out Vector3 punto)
        {
            if (cam == null) cam = GetComponent<Camera>();
            var rayo = cam.ScreenPointToRay(pantalla);
            var plano = new Plane(Vector3.up, Vector3.zero);
            float d;
            if (plano.Raycast(rayo, out d)) { punto = rayo.GetPoint(d); return true; }
            punto = Vector3.zero;
            return false;
        }

        /// <summary>Arrastra la vista para que el punto de suelo bajo «antes» quede bajo «ahora».</summary>
        public void Arrastrar(Vector2 antes, Vector2 ahora)
        {
            Vector3 a, b;
            if (Suelo(antes, out a) && Suelo(ahora, out b))
            {
                pivoteObjetivo += a - b;
                Pivote += a - b;
            }
        }
    }
}
