// Pelo de los héroes (blender_heroe_juego.py): mechones planos con una textura de hebras (A = transparencia, recortada y
// suavizada con el MSAA) y color por vértice (raíz más oscura, puntas más claras). Las normales de los mechones apuntan
// hacia fuera de la cabeza, así que se iluminan como un volumen por las dos caras. El brillo es anisótropo
// (Kajiya-Kay): sigue la dirección de la hebra, que es la V de la UV. Sin textura (el volumen interior) no hay brillo
// de hebra: se pone _Brillo a 0.
Shader "SoE/Pelo"
{
    Properties
    {
        _MainTex ("Hebras (A = transparencia)", 2D) = "white" {}
        _Color ("Tinte", Color) = (0.82,0.78,0.76,1)
        _Cutoff ("Corte", Range(0, 1)) = 0.35
        _Glossiness ("Lisura", Range(0, 1)) = 0.08
        _Brillo ("Brillo de la hebra", Range(0, 2)) = 0.38
        _Luz ("Luz propia", Range(0, 0.5)) = 0.06
    }
    SubShader
    {
        Tags { "RenderType"="TransparentCutout" "Queue"="AlphaTest" }
        LOD 200
        Cull Off
        AlphaToMask On
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows alphatest:_Cutoff addshadow vertex:vert
        #pragma target 3.0

        sampler2D _MainTex;
        fixed4 _Color;
        half _Glossiness, _Brillo, _Luz;

        struct Input
        {
            float2 uv_MainTex;
            float4 color : COLOR;
            float3 hebra;
            float3 worldPos;
            float3 worldNormal;
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.hebra = UnityObjectToWorldDir(cross(v.normal, v.tangent.xyz) * v.tangent.w);
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            fixed4 t = tex2D(_MainTex, IN.uv_MainTex);
            o.Albedo = IN.color.rgb * t.rgb * _Color.rgb;
            o.Alpha = t.a;
            o.Metallic = 0;
            o.Smoothness = _Glossiness;
            float3 L = normalize(_WorldSpaceLightPos0.xyz);
            float3 V = normalize(_WorldSpaceCameraPos - IN.worldPos);
            float3 N = normalize(IN.worldNormal);
            float3 T = IN.hebra;
            float lt = length(T);
            T = lt > 1e-4 ? T / lt : N;
            // dos lóbulos: uno blanco y fino, y otro del color del pelo, más ancho y desplazado hacia la punta
            float3 H = normalize(L + V);
            float t1 = dot(normalize(T + N * 0.08), H);
            float t2 = dot(normalize(T - N * 0.12), H);
            float s1 = pow(sqrt(saturate(1 - t1 * t1)), 110);
            float s2 = pow(sqrt(saturate(1 - t2 * t2)), 28);
            float luz = saturate(dot(N, L) * 0.6 + 0.4);
            o.Emission = _LightColor0.rgb * (s1 * 0.16 + s2 * 0.55 * IN.color.rgb * 2.2) * _Brillo * luz + o.Albedo * _Luz;
        }
        ENDCG
    }
    FallBack "Legacy Shaders/Transparent/Cutout/VertexLit"
}
