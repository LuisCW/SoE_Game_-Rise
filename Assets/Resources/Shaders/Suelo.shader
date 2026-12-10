// El suelo de la ciudad y del paisaje: el color de cada zona (_MainTex, pintado en el juego) por el detalle de hasta 8 capas
// (Resources/Suelo, de Herramientas/texturas_suelo.py: hierba, tierra, arena, roca, camino, hojarasca, nieve, losas), que
// se reparten según dos mapas de mezcla (_Mezcla1: capas 0–3, _Mezcla2: 4–7). Las capas se juntan por su altura (alfa):
// donde se encuentran, asoma la más alta, como la hierba entre las piedras, en vez de un fundido borroso. El detalle va en
// coordenadas del mundo y se toma también a otra escala girada, para que no se note la repetición.
Shader "SoE/Suelo"
{
    Properties
    {
        _MainTex ("Color de las zonas", 2D) = "white" {}
        _Mezcla1 ("Capas 0-3", 2D) = "red" {}
        _Mezcla2 ("Capas 4-7", 2D) = "black" {}
        _Detalles ("Detalles", 2DArray) = "" {}
        _Relieves ("Relieves", 2DArray) = "" {}
        _Escala ("Casillas por repetición", Float) = 3.2
        _Fuerza ("Relieve", Range(0, 2)) = 1
        _Corte ("Mezcla por altura", Range(0.02, 1)) = 0.22
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows nolightmap nodynlightmap
        #pragma target 3.5

        sampler2D _MainTex, _Mezcla1, _Mezcla2;
        UNITY_DECLARE_TEX2DARRAY(_Detalles);
        UNITY_DECLARE_TEX2DARRAY(_Relieves);
        float _Escala, _Fuerza, _Corte;

        struct Input
        {
            float2 uv_MainTex;
            float3 worldPos;
        };

        // por capa: lisura
        static const float Lisura[8] = { 0.10, 0.06, 0.10, 0.22, 0.10, 0.08, 0.40, 0.24 };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float4 m1 = tex2D(_Mezcla1, IN.uv_MainTex);
            float4 m2 = tex2D(_Mezcla2, IN.uv_MainTex);
            float w[8] = { m1.r, m1.g, m1.b, m1.a, m2.r, m2.g, m2.b, m2.a };
            float2 uv = IN.worldPos.xz / _Escala;
            float2 uv2 = float2(uv.x * 0.8 - uv.y * 0.6, uv.x * 0.6 + uv.y * 0.8) * 0.29 + 0.37;

            float4 c[8];
            float h[8];
            float tope = 0;
            [unroll] for (int i = 0; i < 8; i++)
            {
                c[i] = UNITY_SAMPLE_TEX2DARRAY(_Detalles, float3(uv, i));
                float3 c2 = UNITY_SAMPLE_TEX2DARRAY(_Detalles, float3(uv2, i)).rgb;
                c[i].rgb *= lerp(1, dot(c2, float3(0.3, 0.55, 0.15)) * 1.25, 0.4);      // la otra escala rompe la repetición
                h[i] = w[i] + c[i].a * 0.5 * saturate(w[i] * 12);
                tope = max(tope, h[i]);
            }
            float suma = 0.0001;
            float3 det = 0, n = 0;
            float lisura = 0;
            [unroll] for (int j = 0; j < 8; j++)
            {
                float p = max(h[j] - tope + _Corte, 0) * saturate(w[j] * 12);
                suma += p;
                det += c[j].rgb * p;
                lisura += Lisura[j] * p;
                n += (UNITY_SAMPLE_TEX2DARRAY(_Relieves, float3(uv, j)).xyz * 2 - 1) * p;
            }
            det /= suma; lisura /= suma; n /= suma;
            n.xy *= _Fuerza;
            o.Normal = normalize(n);
            o.Albedo = saturate(tex2D(_MainTex, IN.uv_MainTex).rgb * det * 1.25);
            o.Smoothness = lisura;
            o.Metallic = 0;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
