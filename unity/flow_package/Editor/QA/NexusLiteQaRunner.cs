using System.IO;
using NexusLite.Workflow.Runtime.UI;
using UnityEditor;
using UnityEngine;

namespace NexusLite.Workflow.Editor.QA
{
    public static class NexusLiteQaRunner
    {
        public static void RunAll()
        {
            var specFiles = Directory.Exists("Assets/Game/Tests")
                ? Directory.GetFiles("Assets/Game/Tests", "*.ui_test.json", SearchOption.AllDirectories)
                : new string[0];

            foreach (var specFile in specFiles)
            {
                if (new FileInfo(specFile).Length == 0)
                {
                    throw new InvalidDataException($"Empty QA spec: {specFile}");
                }
            }

            var prefabs = Directory.Exists("Assets/Game/UI")
                ? Directory.GetFiles("Assets/Game/UI", "*.prefab", SearchOption.AllDirectories)
                : new string[0];
            foreach (var prefabFile in prefabs)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabFile);
                if (prefab == null)
                {
                    throw new FileLoadException($"QA prefab failed to load: {prefabFile}");
                }
                if (prefab.GetComponent<NexusLiteUiBinding>() == null)
                {
                    throw new InvalidDataException($"QA prefab missing binding: {prefabFile}");
                }
            }

            AssetDatabase.Refresh();
            Debug.Log($"NexusLite QA runner finished. spec_count={specFiles.Length}, prefab_count={prefabs.Length}");
        }
    }
}
