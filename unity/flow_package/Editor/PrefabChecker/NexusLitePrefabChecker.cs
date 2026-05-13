using System.IO;
using UnityEditor;
using UnityEngine;

namespace NexusLite.Workflow.Editor.PrefabChecker
{
    public static class NexusLitePrefabChecker
    {
        public static void CheckAll()
        {
            var prefabFiles = Directory.Exists("Assets/Game/UI")
                ? Directory.GetFiles("Assets/Game/UI", "*.prefab", SearchOption.AllDirectories)
                : new string[0];

            foreach (var prefabFile in prefabFiles)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabFile);
                if (prefab == null)
                {
                    throw new FileLoadException($"Prefab failed to load: {prefabFile}");
                }
            }

            Debug.Log($"NexusLite prefab check passed. prefab_count={prefabFiles.Length}");
        }
    }
}
