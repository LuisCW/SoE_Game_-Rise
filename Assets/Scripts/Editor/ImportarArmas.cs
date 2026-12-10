using UnityEditor;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// Las armas modeladas (Resources/Modelos/Armas, de Herramientas/blender_arco.py): los arcos traen huesos en las palas que
    /// dobla el juego por código, así que van sin clips ni avatar y con los huesos como objetos.
    /// </summary>
    class ImportarArmas : AssetPostprocessor
    {
        const string Carpeta = "Assets/Resources/Modelos/Armas/";

        void OnPreprocessModel()
        {
            if (!assetPath.Replace('\\', '/').StartsWith(Carpeta)) return;
            var mi = (ModelImporter)assetImporter;
            mi.importAnimation = false;
            mi.animationType = ModelImporterAnimationType.Generic;
            mi.avatarSetup = ModelImporterAvatarSetup.NoAvatar;
            mi.optimizeGameObjects = false;
            mi.importBlendShapes = false;
            mi.importCameras = false;
            mi.importLights = false;
        }
    }
}
