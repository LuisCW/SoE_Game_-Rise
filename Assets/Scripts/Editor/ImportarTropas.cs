using UnityEditor;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// Ajustes de importación de las tropas modeladas por código (Resources/Modelos/Tropas, de Herramientas/blender_tropas.py):
    /// con el esqueleto de los héroes (lo mueve el Animador por código: sin clips ni avatar, huesos como objetos), sin materiales
    /// (llevan el de los edificios, o el de los héroes si traen texturas horneadas) y con las normales y el color por vértice del archivo.
    /// </summary>
    class ImportarTropas : AssetPostprocessor
    {
        const string Carpeta = "Assets/Resources/Modelos/Tropas/";
        const string CarpetaMonturas = "Assets/Resources/Modelos/Monturas/";   // las monturas (blender_monturas.py), igual
        const string CarpetaCriaturas = "Assets/Resources/Modelos/Criaturas/"; // solo sus texturas horneadas
        public override uint GetVersion() => 4;

        /// <summary>Las texturas horneadas por detalle_figuras.py (como las de los héroes): color, normales y metal/lisura.</summary>
        void OnPreprocessTexture()
        {
            string ruta = assetPath.Replace('\\', '/');
            if (!ruta.StartsWith(Carpeta) && !ruta.StartsWith(CarpetaMonturas) && !ruta.StartsWith(CarpetaCriaturas)) return;
            var ti = (TextureImporter)assetImporter;
            string nombre = System.IO.Path.GetFileNameWithoutExtension(assetPath);
            ti.maxTextureSize = 2048;
            ti.anisoLevel = 4;
            ti.mipmapEnabled = true;
            ti.textureCompression = TextureImporterCompression.CompressedHQ;
            if (nombre.EndsWith("_normal")) ti.textureType = TextureImporterType.NormalMap;
            else if (nombre.EndsWith("_metal"))
            {
                ti.textureType = TextureImporterType.Default;
                ti.sRGBTexture = false;
                ti.alphaSource = TextureImporterAlphaSource.FromInput;
            }
            else
            {
                ti.textureType = TextureImporterType.Default;
                ti.alphaSource = TextureImporterAlphaSource.None;
            }
        }

        void OnPreprocessModel()
        {
            string ruta = assetPath.Replace('\\', '/');
            if (!ruta.StartsWith(Carpeta) && !ruta.StartsWith(CarpetaMonturas)) return;
            var mi = (ModelImporter)assetImporter;
            mi.importAnimation = false;
            mi.animationType = ModelImporterAnimationType.Generic;
            mi.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            mi.optimizeGameObjects = false;
            mi.isReadable = true;       // los dedos buscan los vértices del arma para cerrarse sobre ella
            mi.materialImportMode = ModelImporterMaterialImportMode.None;
            mi.importBlendShapes = true;     // las caras de cada soldado (formas Cara_1…Cara_n)
            mi.importBlendShapeNormals = ModelImporterNormals.Calculate;
            mi.importCameras = false;
            mi.importLights = false;
            mi.generateSecondaryUV = false;
            mi.importNormals = ModelImporterNormals.Import;
            mi.importTangents = ModelImporterTangents.CalculateMikk;
            mi.meshCompression = ModelImporterMeshCompression.Off;
        }
    }
}
