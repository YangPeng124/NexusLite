using System.IO;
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

            AssetDatabase.Refresh();
            Debug.Log($"NexusLite QA runner finished. spec_count={specFiles.Length}");
        }
    }
}
