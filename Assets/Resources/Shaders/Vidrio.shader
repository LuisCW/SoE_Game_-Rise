// Vidrio y hielo (frascos de las pociones, cristales de la Escarcha): transparente, con el brillo del sol, borde de Fresnel
// que se vuelve opaco y un poco de color propio. _Alfa: cuánto deja ver (0 invisible, 1 lo normal), para fundirse.
Shader "SoE/Vidrio"
{
    Properties
    {
        _Color ("Tinte", Color) = (0.9, 0.96, 1, 0.18)
        _Borde ("Color del borde", Color) = (0.85, 0.95, 1, 0.85)
        _Brillo ("Brillo especular", Float) = 1.4
        _Dureza ("Dureza del brillo", Float) = 90
        _Facetas ("Facetas (hielo)", Range(0,1)) = 0
        _Alfa ("Alfa", Range(0,1)) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Pass
        {
            Tags { "LightMode"="ForwardBase" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Back
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"
            #include "UnityLightingCommon.cginc"

            fixed4 _Color, _Borde;
            half _Brillo, _Dureza, _Facetas, _Alfa;

            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; };
            struct v2f { float4 pos : SV_POSITION; float3 n : TEXCOORD0; float3 w : TEXCOORD1; UNITY_FOG_COORDS(2) };

            v2f vert (appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.n = UnityObjectToWorldNormal(v.normal);
                o.w = mul(unity_ObjectToWorld, v.vertex).xyz;
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float3 n = normalize(i.n);
                float3 v = normalize(_WorldSpaceCameraPos - i.w);
                float3 l = normalize(_WorldSpaceLightPos0.xyz);
                float3 h = normalize(l + v);
                float fres = pow(1 - saturate(dot(n, v)), 3);
                float dif = saturate(dot(n, l)) * 0.5 + 0.5;
                float spec = pow(saturate(dot(n, h)), _Dureza) * _Brillo;
                // el hielo: cada faceta con su propio brillo, como si refractara
                float fac = frac(sin(dot(floor(n * 4.0), float3(12.9898, 78.233, 37.719))) * 43758.5453);
                float3 amb = ShadeSH9(float4(n, 1));
                float3 c = _Color.rgb * (amb * 0.8 + _LightColor0.rgb * dif * 0.45) * (1 + _Facetas * (fac - 0.4) * 0.6);
                c = lerp(c, _Borde.rgb * (amb + _LightColor0.rgb * 0.5), fres * _Borde.a);
                c += _LightColor0.rgb * spec;
                float a = saturate(_Color.a + fres * _Borde.a * 0.7 + spec * 0.8 + _Facetas * fac * 0.15) * _Alfa;
                fixed4 r = fixed4(c, a);
                UNITY_APPLY_FOG(i.fogCoord, r);
                return r;
            }
            ENDCG
        }
    }
}
