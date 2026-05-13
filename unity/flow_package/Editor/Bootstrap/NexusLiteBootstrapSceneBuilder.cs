using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace NexusLite.Workflow.Editor.Bootstrap
{
    public static class NexusLiteBootstrapSceneBuilder
    {
        public static void Build()
        {
            Directory.CreateDirectory("Assets/Game/Scenes");
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var canvasGo = new GameObject("Canvas", typeof(Canvas), typeof(CanvasScaler), typeof(GraphicRaycaster));
            var canvas = canvasGo.GetComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            var scaler = canvasGo.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1080f, 1920f);

            var eventSystem = new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            eventSystem.transform.SetParent(null);

            var prefabs = Directory.Exists("Assets/Game/UI")
                ? Directory.GetFiles("Assets/Game/UI", "*.prefab", SearchOption.AllDirectories)
                : new string[0];
            foreach (var prefabPath in prefabs)
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
                if (prefab == null)
                {
                    continue;
                }

                var instance = PrefabUtility.InstantiatePrefab(prefab) as GameObject;
                if (instance == null)
                {
                    continue;
                }
                instance.transform.SetParent(canvasGo.transform, false);
                instance.name = Path.GetFileNameWithoutExtension(prefabPath);
            }

            EditorSceneManager.SaveScene(scene, "Assets/Game/Scenes/Bootstrap.unity");
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log($"NexusLite bootstrap scene built. prefab_count={prefabs.Length}");
        }
    }
}
