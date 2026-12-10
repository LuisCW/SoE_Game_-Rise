using UnityEditor;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// Ajustes de importación de los edificios modelados (Resources/Modelos/Edificios): mallas sin materiales ni animación, con las
    /// normales del archivo, y texturas todas del mismo tamaño y formato, que el juego junta en una matriz (ModeloEdificio).
    /// </summary>
    class ImportarEdificios : AssetPostprocessor
    {
        const string Carpeta = "Assets/Resources/Modelos/Edificios/";
        const string CarpetaSuelo = "Assets/Resources/Suelo/";       // las texturas de detalle del suelo (SoE/Suelo), igual
        public override uint GetVersion() => 4;      // 3: texturas a 1024 (fotos CC0); 4: follaje recortado (30, 31)

        void OnPreprocessModel()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(Carpeta)) return;
            var mi = (ModelImporter)assetImporter;
            mi.materialImportMode = ModelImporterMaterialImportMode.None;
            mi.animationType = ModelImporterAnimationType.None;
            mi.importAnimation = false;
            mi.importBlendShapes = false;
            mi.importCameras = false;
            mi.importLights = false;
            mi.isReadable = false;
            mi.generateSecondaryUV = false;
            mi.importNormals = ModelImporterNormals.Import;
            mi.importTangents = ModelImporterTangents.CalculateMikk;
            mi.meshCompression = ModelImporterMeshCompression.Off;
        }

        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(Carpeta)) return;
            var ti = (TextureImporter)assetImporter;
            bool relieve = System.IO.Path.GetFileNameWithoutExtension(assetPath).EndsWith("_n");
            ti.textureType = TextureImporterType.Default;
            ti.sRGBTexture = !relieve;
            ti.alphaSource = relieve ? TextureImporterAlphaSource.None : TextureImporterAlphaSource.FromInput;
            ti.alphaIsTransparency = false;
            ti.mipmapEnabled = true;
            ti.streamingMipmaps = false;
            ti.wrapMode = TextureWrapMode.Repeat;
            ti.maxTextureSize = 1024;
            ti.isReadable = false;
            // el follaje recortado: que las hojas no se deshagan en los mipmaps (a lo lejos, el árbol se quedaría pelado)
            string nom = System.IO.Path.GetFileName(assetPath);
            bool recorte = !relieve && (nom.StartsWith("30_") || nom.StartsWith("31_"));
            ti.mipMapsPreserveCoverage = recorte;
            if (recorte) ti.alphaTestReferenceValue = 0.5f;
            var sa = ti.GetPlatformTextureSettings("Standalone");
            sa.overridden = true;
            sa.maxTextureSize = 1024;
            sa.format = relieve ? TextureImporterFormat.DXT1 : TextureImporterFormat.DXT5;
            ti.SetPlatformTextureSettings(sa);
        }
    }
}
