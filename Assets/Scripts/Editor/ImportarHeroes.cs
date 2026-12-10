using UnityEditor;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// Ajustes de importación de las texturas de los héroes modelados (Resources/Modelos/Heroes, de blender_heroe_juego.py):
    /// a 4096 (la cara tiene su propio trozo de textura y a 2048 se perdía), el mapa de normales como tal, el de metal/lisura
    /// en lineal y la textura del pelo con mipmaps que conservan la cobertura (si no, los mechones se vuelven ralos de lejos).
    /// </summary>
    class ImportarHeroes : AssetPostprocessor
    {
        const string Carpeta = "Assets/Resources/Modelos/Heroes/";

        /// <summary>Los FBX de los héroes: con esqueleto (lo mueve el Animador por código), sin clips ni avatar.</summary>
        void OnPreprocessModel()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(Carpeta)) return;
            var mi = (ModelImporter)assetImporter;
            mi.importAnimation = false;
            mi.animationType = ModelImporterAnimationType.Generic;
            mi.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            mi.optimizeGameObjects = false;   // el Animador necesita los huesos como objetos
            mi.isReadable = true;   // la prueba de animaciones mide la malla (el escudo contra la lanza)
            mi.importBlendShapes = false;
            mi.importCameras = false;
            mi.importLights = false;
        }

        void OnPreprocessTexture()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(Carpeta)) return;
            var ti = (TextureImporter)assetImporter;
            string nombre = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            ti.maxTextureSize = 4096;
            ti.anisoLevel = 4;
            ti.mipmapEnabled = true;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            if (nombre.EndsWith("_normal"))
            {
                ti.textureType = TextureImporterType.NormalMap;
            }
            else if (nombre.EndsWith("_metal"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
            }
            else if (nombre.EndsWith("_pelo"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
                ti.alphaIsTransparency = true;
                ti.mipMapsPreserveCoverage = true;
                ti.alphaTestReferenceValue = 0.35f;
                ti.wrapMode = UnityEngine.TextureWrapMode.Clamp;
            }
            else
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = true;
            }
        }
    }
}
