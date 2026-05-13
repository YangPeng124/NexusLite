using UnityEditor;
using UnityEngine;

namespace NexusLite.Workflow.Editor.WorkflowMenu
{
    public static class NexusLiteWorkflowMenu
    {
        [MenuItem("NexusLite/Refresh Assets")]
        public static void RefreshAssets()
        {
            AssetDatabase.Refresh();
            Debug.Log("NexusLite assets refreshed.");
        }

        [MenuItem("NexusLite/Prefab/Build From UI Json")]
        public static void BuildPrefabFromUiJson()
        {
            PrefabBuilder.NexusLitePrefabBuilder.BuildAll();
        }

        [MenuItem("NexusLite/Prefab/Check Prefabs")]
        public static void CheckPrefabs()
        {
            PrefabChecker.NexusLitePrefabChecker.CheckAll();
        }

        [MenuItem("NexusLite/Scene/Build Bootstrap")]
        public static void BuildBootstrapScene()
        {
            Bootstrap.NexusLiteBootstrapSceneBuilder.Build();
        }
    }
}
