// Sombreador triplanar para modelos sin coordenadas UV (los modelos de Blender hechos por código): proyecta la textura
// desde los tres ejes del objeto y las mezcla según la normal, con brillo, metal y emisión propios. Trabaja en el
// espacio del objeto (con su escala), así la textura no resbala cuando el modelo gira o se mueve.
Shader "SoE/Triplanar"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _MainTex ("Textura", 2D) = "white" {}
        _Escala ("Unidades por repetición", Float) = 4
        _Glossiness ("Brillo", Range(0,1)) = 0.4
        _Metallic ("Metal", Range(0,1)) = 0
        _Mezcla ("Nitidez de la mezcla", Range(1,16)) = 6
        _Emision ("Emisión", Color) = (0,0,0,0)
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert
        #pragma target 3.0

        sampler2D _MainTex;
        fixed4 _Color, _Emision;
        half _Glossiness, _Metallic, _Escala, _Mezcla;

        struct Input
        {
            float3 posObj;
            float3 normObj;
        };

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            float3 esc = float3(length(unity_ObjectToWorld._m00_m10_m20), length(unity_ObjectToWorld._m01_m11_m21), length(unity_ObjectToWorld._m02_m12_m22));
            o.posObj = v.vertex.xyz * esc;
            o.normObj = v.normal;
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            float3 n = abs(normalize(IN.normObj));
            n = pow(n, _Mezcla);
            n /= (n.x + n.y + n.z);
            float3 p = IN.posObj / max(_Escala, 0.0001);
            fixed4 cx = tex2D(_MainTex, p.zy);
            fixed4 cy = tex2D(_MainTex, p.xz);
            fixed4 cz = tex2D(_MainTex, p.xy);
            fixed4 c = (cx * n.x + cy * n.y + cz * n.z) * _Color;
            o.Albedo = c.rgb;
            o.Metallic = _Metallic;
            o.Smoothness = _Glossiness * c.a;
            o.Emission = _Emision.rgb;
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
