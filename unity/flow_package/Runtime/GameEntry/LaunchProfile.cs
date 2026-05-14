using System;

namespace NexusLite.Workflow.Runtime.GameEntry
{
    [Serializable]
    public class LaunchProfile
    {
        public string module_id;
        public string entry_ui;
        public string prefab_path;
        public string transport;
        public string qa_spec;
        public bool run_qa_on_start;
    }
}
