// Partículas del fuego (Fuego.cs): llamas, chispas, resplandor y humo con un solo sombreador.
// Mezcla premultiplicada: con _Cubre = 0 la partícula solo suma luz (llamas, chispas); con _Cubre = 1 tapa lo de detrás (humo).
Shader "SoE/Particula"
{
    Properties
    {
        _MainTex ("Textura", 2D) = "white" {}
        _Cubre ("Cubre (0 suma luz, 1 tapa)", Range(0,1)) = 0
        _Brillo ("Brillo", Float) = 1
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend One OneMinusSrcAlpha
        ZWrite Off
        Cull Off
        Lighting Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #include "UnityCG.cginc"

            sampler2D _MainTex;
            float4 _MainTex_ST;
            half _Cubre, _Brillo;

            struct appdata { float4 vertex : POSITION; fixed4 color : COLOR; float2 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; fixed4 color : COLOR; float2 uv : TEXCOORD0; UNITY_FOG_COORDS(1) };

            v2f vert (appdata v)
            {
                v2f o;
                o.pos = UnityObjectToClipPos(v.vertex);
                o.color = v.color;
                o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                UNITY_TRANSFER_FOG(o, o.pos);
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                fixed4 t = tex2D(_MainTex, i.uv);
                half a = t.a * i.color.a;
                fixed4 c = fixed4(t.rgb * i.color.rgb * a * _Brillo, a * _Cubre);
                UNITY_APPLY_FOG_COLOR(i.fogCoord, c, fixed4(0, 0, 0, 0));
                return c;
            }
            ENDCG
        }
    }
}
