using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace NexusLite.Workflow.Runtime.UI
{
    public class NexusLiteDemoPanelController : MonoBehaviour
    {
        private TMP_InputField nameInput;
        private TMP_Text statusText;
        private Button startButton;

        private void Awake()
        {
            var binding = GetComponent<NexusLiteUiBinding>();
            if (binding == null)
            {
                return;
            }

            foreach (var entry in binding.Entries)
            {
                var target = transform.Find(entry.path);
                if (target == null)
                {
                    continue;
                }

                if (entry.field == "nameInput")
                {
                    nameInput = target.GetComponent<TMP_InputField>();
                }
                else if (entry.field == "statusText")
                {
                    statusText = target.GetComponent<TMP_Text>();
                }
                else if (entry.field == "startButton")
                {
                    startButton = target.GetComponent<Button>();
                }
            }

            if (startButton != null)
            {
                startButton.onClick.AddListener(OnStartClicked);
            }
        }

        private void OnStartClicked()
        {
            if (statusText == null)
            {
                return;
            }

            var playerName = nameInput != null ? nameInput.text.Trim() : string.Empty;
            statusText.text = string.IsNullOrEmpty(playerName)
                ? "Please enter a name"
                : $"Started: {playerName}";
        }
    }
}
