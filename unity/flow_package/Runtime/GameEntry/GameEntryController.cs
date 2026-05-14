using System.IO;
#if UNITY_EDITOR
using UnityEditor;
#endif
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace NexusLite.Workflow.Runtime.GameEntry
{
    public class GameEntryController : MonoBehaviour
    {
        [SerializeField] private RectTransform uiRoot;
        [SerializeField] private string launchProfilePath = "Assets/Game/LaunchProfiles/current.json";

        private void Awake()
        {
            EnsureUiRoot();
            var profile = LoadProfile();
            if (profile == null || string.IsNullOrWhiteSpace(profile.prefab_path))
            {
                return;
            }
            LoadPrefab(profile.prefab_path);
        }

        private void EnsureUiRoot()
        {
            if (uiRoot == null)
            {
                var root = new GameObject("UIRoot", typeof(RectTransform));
                root.transform.SetParent(transform, false);
                uiRoot = root.GetComponent<RectTransform>();
                uiRoot.anchorMin = Vector2.zero;
                uiRoot.anchorMax = Vector2.one;
                uiRoot.offsetMin = Vector2.zero;
                uiRoot.offsetMax = Vector2.zero;
            }

            if (FindObjectOfType<EventSystem>() == null)
            {
                new GameObject("EventSystem", typeof(EventSystem), typeof(StandaloneInputModule));
            }
        }

        private LaunchProfile LoadProfile()
        {
            if (!File.Exists(launchProfilePath))
            {
                return null;
            }
            return JsonUtility.FromJson<LaunchProfile>(File.ReadAllText(launchProfilePath));
        }

        private void LoadPrefab(string prefabPath)
        {
#if UNITY_EDITOR
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
#else
            var prefab = Resources.Load<GameObject>(prefabPath);
#endif
            if (prefab == null)
            {
                return;
            }
            Instantiate(prefab, uiRoot);
        }
    }
}
