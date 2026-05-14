using System.IO;
using NexusLite.Workflow.Runtime.UI;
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
                CheckBindings(prefab, prefabFile);
            }

            Debug.Log($"NexusLite prefab check passed. prefab_count={prefabFiles.Length}");
        }

        private static void CheckBindings(GameObject prefab, string prefabFile)
        {
            var binding = prefab.GetComponent<NexusLiteUiBinding>();
            if (binding == null)
            {
                throw new InvalidDataException($"Prefab missing NexusLiteUiBinding: {prefabFile}");
            }

            foreach (var entry in binding.Entries)
            {
                if (string.IsNullOrWhiteSpace(entry.field) || string.IsNullOrWhiteSpace(entry.path))
                {
                    throw new InvalidDataException($"Prefab has empty binding entry: {prefabFile}");
                }
                var target = prefab.transform.Find(entry.path);
                if (target == null)
                {
                    throw new InvalidDataException($"Prefab binding path not found: {prefabFile} -> {entry.path}");
                }
            }
        }
    }
}
