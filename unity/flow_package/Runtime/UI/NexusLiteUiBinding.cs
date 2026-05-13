using System;
using System.Collections.Generic;
using UnityEngine;

namespace NexusLite.Workflow.Runtime.UI
{
    public class NexusLiteUiBinding : MonoBehaviour
    {
        [SerializeField] private List<Entry> entries = new List<Entry>();

        public IReadOnlyList<Entry> Entries => entries;

        public void SetEntries(IEnumerable<Entry> nextEntries)
        {
            entries = new List<Entry>(nextEntries);
        }

        [Serializable]
        public class Entry
        {
            public string field;
            public string path;
            public string type;
        }
    }
}
