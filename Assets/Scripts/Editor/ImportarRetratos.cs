using UnityEditor;
using UnityEngine;

namespace SombrasDeUnImperio.Dominios.Editor
{
    /// <summary>
    /// Ajustes de importación de los recursos propios del juego:
    /// - Retratos (Resources/Retratos) e ilustraciones (Resources/Ilustraciones): tal cual, sin escalar a potencia de dos,
    ///   sin mipmaps y sin comprimir, para que se vean nítidos en la interfaz.
    /// - Iconos (Resources/Iconos): con transparencia y mipmaps (se dibujan a muchos tamaños).
    /// - Música (Resources/Musica): en streaming y comprimida, para no descomprimir minutos de audio en memoria.
    /// </summary>
    public class ImportarRetratos : AssetPostprocessor
    {
        public override uint GetVersion() => 3;

        void OnPreprocessTexture()
        {
            string ruta = assetPath.Replace('\\', '/');
            bool retrato = ruta.Contains("/Resources/Retratos/"), ilustracion = ruta.Contains("/Resources/Ilustraciones/"), icono = ruta.Contains("/Resources/Iconos/");
            if (!retrato && !ilustracion && !icono) return;
            var ti = (TextureImporter)assetImporter;
            ti.textureType = TextureImporterType.Default;
            ti.npotScale = TextureImporterNPOTScale.None;
            ti.mipmapEnabled = icono;
            ti.alphaIsTransparency = true;
            ti.textureCompression = TextureImporterCompression.Uncompressed;
            ti.wrapMode = TextureWrapMode.Clamp;
            ti.filterMode = icono ? FilterMode.Trilinear : FilterMode.Bilinear;
            ti.maxTextureSize = ilustracion ? 2048 : icono ? 256 : 1024;
        }

        void OnPreprocessAudio()
        {
            if (!assetPath.Replace('\\', '/').Contains("/Resources/Musica/")) return;
            var ai = (AudioImporter)assetImporter;
            var s = ai.defaultSampleSettings;
            s.loadType = AudioClipLoadType.Streaming;
            s.compressionFormat = AudioCompressionFormat.Vorbis;
            s.quality = 0.6f;
            ai.defaultSampleSettings = s;
            ai.loadInBackground = true;
        }
    }
}
