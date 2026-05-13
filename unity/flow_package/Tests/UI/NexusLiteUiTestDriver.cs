using NUnit.Framework;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace NexusLite.Workflow.Tests.UI
{
    public static class NexusLiteUiTestDriver
    {
        public static void Click(GameObject root, string path)
        {
            var target = Find(root, path);
            var button = target.GetComponent<Button>();
            Assert.NotNull(button, $"Button not found: {path}");
            Assert.IsTrue(button.interactable, $"Button is not interactable: {path}");
            button.onClick.Invoke();
        }

        public static void PointerClick(GameObject root, string path)
        {
            var target = Find(root, path);
            var eventData = new PointerEventData(EventSystem.current)
            {
                button = PointerEventData.InputButton.Left
            };
            ExecuteEvents.Execute(target.gameObject, eventData, ExecuteEvents.pointerDownHandler);
            ExecuteEvents.Execute(target.gameObject, eventData, ExecuteEvents.pointerUpHandler);
            ExecuteEvents.Execute(target.gameObject, eventData, ExecuteEvents.pointerClickHandler);
        }

        private static Transform Find(GameObject root, string path)
        {
            var target = root.transform.Find(path);
            Assert.NotNull(target, $"UI node not found: {path}");
            return target;
        }
    }
}
