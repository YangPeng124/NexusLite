using System.IO;
using UnityEditor;
using UnityEngine;

namespace NexusLite.Workflow.Editor.PrefabBuilder
{
    public static class NexusLitePrefabBuilder
    {
        public static void BuildAll()
        {
            var jsonFiles = Directory.Exists("Assets/Game/UI")
                ? Directory.GetFiles("Assets/Game/UI", "*.ui.json", SearchOption.AllDirectories)
                : new string[0];
            foreach (var jsonFile in jsonFiles)
            {
                BuildPlaceholderPrefab(jsonFile);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"NexusLite prefab build finished. ui_json_count={jsonFiles.Length}");
        }

        private static void BuildPlaceholderPrefab(string jsonPath)
        {
            var moduleId = new DirectoryInfo(Path.GetDirectoryName(jsonPath) ?? string.Empty).Name;
            var prefabName = Path.GetFileNameWithoutExtension(Path.GetFileNameWithoutExtension(jsonPath));
            var outputDir = $"Assets/Game/UI/{moduleId}";
            var outputPath = $"{outputDir}/{prefabName}.prefab";

            Directory.CreateDirectory(outputDir);

            var root = new GameObject(prefabName);
            root.AddComponent<RectTransform>();
            PrefabUtility.SaveAsPrefabAsset(root, outputPath);
            Object.DestroyImmediate(root);
        }
    }
}
