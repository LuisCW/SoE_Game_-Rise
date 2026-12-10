using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// La primera vez que se abre el proyecto crea Assets/Escenas/Dominios.unity con el objeto
    /// «Juego», la añade a Build Settings y crea los materiales base. Todo lo demás se
    /// construye por código al pulsar Play.
    /// </summary>
    [InitializeOnLoad]
    static class ConfigurarProyecto
    {
        const string RutaEscena = "Assets/Escenas/Dominios.unity";

        static ConfigurarProyecto()
        {
            EditorApplication.delayCall += () =>
            {
                if (EditorApplication.isPlayingOrWillChangePlaymode || Application.isBatchMode) return;
                AsegurarMateriales();
                if (!File.Exists(RutaEscena) && !SessionState.GetBool("SoE_Dominios_Escena", false))
                {
                    SessionState.SetBool("SoE_Dominios_Escena", true);
                    CrearEscena();
                }
            };
        }

        [MenuItem("Sombras de un Imperio/Crear o reparar la escena")]
        public static void CrearEscena()
        {
            if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            AsegurarMateriales();
            Directory.CreateDirectory("Assets/Escenas");
            var escena = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            new GameObject("Juego").AddComponent<Juego>();
            EditorSceneManager.SaveScene(escena, RutaEscena);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(RutaEscena, true) };
            AssetDatabase.SaveAssets();
            Debug.Log("[SoE] Escena creada en " + RutaEscena + ". Pulsa Play para jugar.");
        }

        /// <summary>
        /// Compila el juego en Builds/Windows/SoE_Dominios.exe. Por línea de comandos:
        /// -executeMethod SombrasDeUnImperio.Dominios.Editor.ConfigurarProyecto.CompilarWindows
        /// </summary>
        [MenuItem("Sombras de un Imperio/Compilar para Windows")]
        public static void CompilarWindows()
        {
            AsegurarMateriales();
            if (!File.Exists(RutaEscena)) CrearEscena();
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(RutaEscena, true) };
            PlayerSettings.productName = "Sombras de un Imperio - Dominios";
            PlayerSettings.companyName = "Sombras de un Imperio";
            PlayerSettings.fullScreenMode = FullScreenMode.Windowed;
            PlayerSettings.defaultScreenWidth = 1600;
            PlayerSettings.defaultScreenHeight = 900;
            PlayerSettings.resizableWindow = true;
            var opciones = new BuildPlayerOptions
            {
                scenes = new[] { RutaEscena },
                locationPathName = "Builds/Windows/SoE_Dominios.exe",
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.None,
            };
            var informe = BuildPipeline.BuildPlayer(opciones);
            Debug.Log("[SoE] Compilación: " + informe.summary.result + ", " + informe.summary.totalErrors + " errores, " +
                      (informe.summary.totalSize / (1024 * 1024)) + " MB.");
            if (Application.isBatchMode)
                EditorApplication.Exit(informe.summary.result == UnityEditor.Build.Reporting.BuildResult.Succeeded ? 0 : 1);
        }

        /// <summary>
        /// Crea Resources/Materiales/Base.mat, BaseEmision.mat y Transparente.mat. Visual los usa de
        /// plantilla; así los shaders entran en la compilación (si no, todo se vería magenta).
        /// </summary>
        public static void AsegurarMateriales()
        {
            const string carpeta = "Assets/Resources/Materiales";
            Directory.CreateDirectory(carpeta);
            bool creado = false;
            var estandar = Shader.Find("Standard");
            foreach (var nombre in new[] { "Base", "BaseEmision", "Transparente" })
            {
                string ruta = carpeta + "/" + nombre + ".mat";
                if (AssetDatabase.LoadAssetAtPath<Material>(ruta) != null) continue;
                var m = new Material(nombre == "Transparente" ? Shader.Find("Sprites/Default") : estandar);
                if (nombre == "BaseEmision")
                {
                    m.EnableKeyword("_EMISSION");
                    m.SetColor("_EmissionColor", Color.white);
                    m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
                }
                AssetDatabase.CreateAsset(m, ruta);
                creado = true;
            }
            if (creado) AssetDatabase.SaveAssets();
        }

        [MenuItem("Sombras de un Imperio/Abrir carpeta de datos (JSON)")]
        static void AbrirDatos() => EditorUtility.RevealInFinder("Assets/Resources/Datos/civilizaciones.json");

        [MenuItem("Sombras de un Imperio/Abrir carpeta de partidas guardadas")]
        static void AbrirPartidas() => EditorUtility.RevealInFinder(Application.persistentDataPath);
    }
}
