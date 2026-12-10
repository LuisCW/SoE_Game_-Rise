// Edificios modelados por código en Blender (Herramientas/blender_imperial.py): una malla y un material por edificio.
// La 2.ª UV dice qué textura lleva cada cara, el color de vértice es el tinte y su alfa, la oclusión (rincones).
Shader "SoE/Edificio"
{
    Properties
    {
        _Color ("Color", Color) = (1,1,1,1)
        _Colores ("Texturas", 2DArray) = "" {}
        _Relieves ("Relieves", 2DArray) = "" {}
        _Oscuro ("Rincones", Range(0,1)) = 0.36
        _Sucio ("Suciedad al pie", Range(0,1)) = 0.38
        _AltoSucio ("Alto de la suciedad", Float) = 0.32
        _Manchas ("Manchas y variación de tono", Range(0,1)) = 0.22
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" }
        LOD 200
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows vertex:vert nolightmap nodynlightmap addshadow
        #pragma target 3.5
        #pragma multi_compile_instancing

        UNITY_DECLARE_TEX2DARRAY(_Colores);
        UNITY_DECLARE_TEX2DARRAY(_Relieves);
        fixed4 _Color;
        half _Oscuro, _Sucio, _AltoSucio, _Manchas;
        float4 _Param[40];      // por textura: lisura, metal, emisión, relieve

        struct Input
        {
            float4 sitio;       // xy: textura; z: cuál; w: oclusión
            float3 tinte;
            float4 local;       // xyz: posición en el modelo (y = altura sobre su base: el FBX lleva el eje ya horneado); w: normal.y
            float3 worldPos;
        };

        // ruido de valor 3D barato, para manchas grandes que no se repiten con la textura
        float hash3(float3 p) { p = frac(p * 0.3183099 + 0.1); p *= 17.0; return frac(p.x * p.y * p.z * (p.x + p.y + p.z)); }
        float ruido(float3 x)
        {
            float3 i = floor(x), f = frac(x); f = f * f * (3 - 2 * f);
            return lerp(lerp(lerp(hash3(i), hash3(i + float3(1,0,0)), f.x), lerp(hash3(i + float3(0,1,0)), hash3(i + float3(1,1,0)), f.x), f.y),
                        lerp(lerp(hash3(i + float3(0,0,1)), hash3(i + float3(1,0,1)), f.x), lerp(hash3(i + float3(0,1,1)), hash3(i + float3(1,1,1)), f.x), f.y), f.z);
        }

        void vert (inout appdata_full v, out Input o)
        {
            UNITY_INITIALIZE_OUTPUT(Input, o);
            o.sitio = float4(v.texcoord.xy, v.texcoord1.x, v.color.a);
            o.tinte = v.color.rgb;
            o.local = float4(v.vertex.xyz, v.normal.y);
        }

        void surf (Input IN, inout SurfaceOutputStandard o)
        {
            int k = (int)(IN.sitio.z + 0.5);
            float4 par = _Param[k];
            float2 uv = IN.sitio.xy;
            float t = _Time.y;
            uv += (k == 12) ? float2(0.02, 0.013) * t + 0.015 * sin(t * 0.9 + uv.yx * 7) : float2(0, 0);       // el agua se mece
            uv -= (k == 13) ? float2(0.0, 0.9) * t : float2(0, 0);                                             // el fuego sube
            fixed4 c = UNITY_SAMPLE_TEX2DARRAY(_Colores, float3(uv, k));
            // follaje recortado (30 ramas, 31 agujas): el alfa es la máscara de las hojas (también en la sombra: addshadow)
            if (k == 30 || k == 31) { clip(c.a - 0.5); c.a = 0.35; }
            float3 n = UNITY_SAMPLE_TEX2DARRAY(_Relieves, float3(uv, k)).xyz * 2 - 1;
            n.xy *= par.w;
            o.Normal = normalize(n);
            half ao = IN.sitio.w;
            fixed3 alb = c.rgb * 1.26 * IN.tinte * _Color.rgb;
            // desgaste: ni en metales, agua, fuego ni brillos
            half gasta = (k == 8 || k == 9 || k == 12 || k == 13 || k == 17) ? 0 : 1;
            float3 wp = IN.worldPos;
            half macro = ruido(wp * 0.9) * 0.65 + ruido(wp * 3.1) * 0.35;                      // manchas de tono grandes
            half churre = ruido(float3(wp.x * 6.0, wp.y * 0.8, wp.z * 6.0));                   // chorretones verticales
            half pie = saturate(1 - IN.local.y / _AltoSucio);
            pie = pie * pie * (0.75 + 0.5 * ruido(wp * 4.0)) * lerp(1, 0.25, saturate(IN.local.w * 1.4));      // los suelos, mucho menos
            alb *= lerp(1, lerp(0.86, 1.07, macro) * lerp(1, 0.9, churre * churre), _Manchas * gasta * 4.5);
            alb = lerp(alb, alb * fixed3(0.62, 0.58, 0.5), saturate(pie * _Sucio * gasta * 1.8));
            o.Albedo = saturate(alb * lerp(1 - _Oscuro, 1, ao));
            o.Occlusion = lerp(0.6, 1, ao);
            o.Smoothness = c.a * par.x * (1 - pie * 0.5 * gasta);
            o.Metallic = par.y;
            half lat = (k == 13) ? 0.9 + 0.14 * sin(t * 11 + IN.sitio.x * 5) + 0.08 * sin(t * 23) : 1;
            o.Emission = alb * (par.z * lat + 0.08 * ao * (1 - par.y));      // un poco de luz propia: las caras en sombra no se apagan
            o.Alpha = 1;
        }
        ENDCG
    }
    FallBack "Diffuse"
}
