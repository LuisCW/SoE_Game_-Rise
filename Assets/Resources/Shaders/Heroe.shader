// Cuerpo y ropa de los héroes con modelo del autor (blender_heroe_juego.py): el color base horneado, el relieve del
// modelo alto (mapa de normales), el metal y la lisura (R y A de _MetalTex) y dos toques para que se lean a la escala
// de la base: una luz propia muy suave (los paños oscuros de la legión no se vuelven negros) y una luz de borde.
Shader "SoE/Heroe"
{
    Properties
    {
        _MainTex ("Color", 2D) = "white" {}
        _BumpMap ("Normales", 2D) = "bump" {}
        _Relieve ("Relieve", Range(0, 2)) = 1
        _MetalTex ("Metal (R) y lisura (A)", 2D) = "black" {}
        _Metal ("Metal", Range(0, 1)) = 0.55
        _Lisura ("Lisura", Range(0, 1)) = 0.62
        _Luz ("Luz propia", Range(0, 0.5)) = 0.16
        _Piel ("Luz de la piel", Range(0, 0.6)) = 0.22
        _Borde ("Luz de borde", Range(0, 1)) = 0.12
        _Brilla ("Brillo propio (B de _MetalTex)", Range(0, 4)) = 0
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 300
        Cull Off            // capas y faldones: también se ven por el reverso
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows
        #pragma target 3.0

        sampler2D _MainTex, _BumpMap, _MetalTex;
        half _Relieve, _Metal, _Lisura, _Luz, _Borde, _Piel, _Brilla;

        struct Input
        {
            float2 uv_MainTex;
            float3 viewDir;
            fixed cara : VFACE;
        };

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 c = tex2D(_MainTex, IN.uv_MainTex);
            fixed4 m = tex2D(_MetalTex, IN.uv_MainTex);
            o.Albedo = c.rgb;
            o.Normal = UnpackScaleNormal(tex2D(_BumpMap, IN.uv_MainTex), _Relieve);
            o.Normal.z *= IN.cara > 0 ? 1 : -1;
            o.Metallic = m.r * _Metal;
            o.Smoothness = m.a * _Lisura;
            half borde = pow(1 - saturate(abs(dot(normalize(IN.viewDir), o.Normal))), 3);
            // piel: la luz que la atraviesa, cálida (si no, en sombra y con el cielo azul se ve gris)
            half piel = smoothstep(0.12, 0.58, c.r) * smoothstep(0.0, 0.14, c.r - c.b) * (1 - m.r);
            o.Emission = c.rgb * (_Luz + borde * _Borde) + c.rgb * half3(1.0, 0.72, 0.6) * piel * _Piel + c.rgb * m.b * _Brilla;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
