using System.IO;
using NexusLite.Workflow.Runtime.GameEntry;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace NexusLite.Workflow.Editor.GameEntry
{
    public static class NexusLiteGameEntryBuilder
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

            var entry = canvasGo.AddComponent<GameEntryController>();
            var root = new GameObject("UIRoot", typeof(RectTransform));
            root.transform.SetParent(canvasGo.transform, false);
            var rect = root.GetComponent<RectTransform>();
            rect.anchorMin = Vector2.zero;
            rect.anchorMax = Vector2.one;
            rect.offsetMin = Vector2.zero;
            rect.offsetMax = Vector2.zero;
            var serialized = new SerializedObject(entry);
            serialized.FindProperty("uiRoot").objectReferenceValue = rect;
            serialized.ApplyModifiedPropertiesWithoutUndo();

            new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));

            EditorSceneManager.SaveScene(scene, "Assets/Game/Scenes/GameEntry.unity");
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
            Debug.Log("NexusLite GameEntry scene built: Assets/Game/Scenes/GameEntry.unity");
        }
    }
}
